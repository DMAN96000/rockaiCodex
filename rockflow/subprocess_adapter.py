"""Host-neutral request/response adapter for an approved model runner."""
from collections.abc import Mapping
import copy
from pathlib import Path
from email.utils import parsedate_to_datetime
import importlib
import json
import os
import re
import runpy
import stat
import tempfile
import time
from datetime import datetime, timedelta, timezone

from . import attachments as screenshots
from .attachments import CAPABILITY as PNG_ATTACHMENTS, MAX_BYTES, SIZE_CAPABILITY as PNG_MAX_BYTES
from .core import CONTEXT_BYTES_UNSTATED, Stop, TemporaryFailure, capture, number, object_keys, text
from .model import (BYTES_PER_TOKEN, CANCELLED_FINISHES, FAILED_FINISHES, JSON_FENCE, MAX_SENT_BYTES, OUTPUT_LIMIT_FINISHES, ROLES, diagnostic_label, finish_reason, json_object,
                    response_shape, role_timeouts, unused_reply, usage_counts)
from .troubleshooting import (ERROR_CLASSES, PROVIDER_CAUSES, REQUEST_ID, RUNNER_FAILURES, TEMPORARY_CODES, TEMPORARY_STATES,
                              TRANSIENT_STATUS, subprocess_failure)


REQUEST_FIELDS = ("model_label", "prompt", "main_file", "config_path", "attachments", "max_output_tokens", "api_type")
RESPONSE_FIELDS = ("success", "complete", "text", "error", "status_code", "usage", "retry_after", "finish_reason",
                   "provider_model", "request_id", "limits")
# The ranges this adapter accepts for max_output_tokens and timeout, also as per-model overrides.
OUTPUT_TOKEN_RANGE = (1, 2000000)
TIMEOUT_RANGE = (1, 900)
CONTEXT_WINDOW_RANGE = (1000, 100000000)
_PROVIDER_MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/@+-]{0,119}")
RATE_LIMIT = re.compile(r"\b(?:429|\w*RateLimitError|rate[ _-]?limit(?:ed|ing|[ _-](?:error|exceeded))?)\b", re.IGNORECASE)
# A number in arbitrary console output is no evidence of a rate limit, and words there are weak evidence: they count
# only when the response names no other status or cause, and are recorded as what they are (console_text).
CONSOLE_RATE_LIMIT = re.compile(r"\bHTTP(?:/\d(?:\.\d)?)?\s+429\b|\b429 (?:Client Error|Too Many Requests)\b|\b(?:\w*RateLimitError|"
                                r"rate[ _-]?limit(?:ed|ing|[ _-](?:error|exceeded|reached)))\b", re.IGNORECASE)
RATE_LIMIT_REPORT = re.compile(
    r"\b(?:(?P<http>HTTP(?:/\d(?:\.\d)?)?\s+429|429 (?:Client Error|Too Many Requests))|\w*RateLimitError|rate_limit_(?:error|exceeded))\b", re.I)
_ERROR_LINE = re.compile(r"^(?:[A-Za-z_]\w*\.)*([A-Za-z]+)(?::|\s*$)", re.MULTILINE)


def _states_an_error(error):
    """Whether a runner's error field says anything. Empty in whatever shape is no error."""
    if isinstance(error, (dict, list)):
        return any(map(_states_an_error, error.values() if isinstance(error, dict) else error))
    return bool(error)


class SubprocessModel:
    label = "subprocess model runner"
    normalizes_json_fence = True

    def __init__(self, options):
        object_keys(options, ("interpreter", "runner", "models"), (
            "config_path", "request_argument", "response_argument", "timeout", "role_timeouts", "max_output_tokens", "context_window",
            "max_context_bytes",
            "max_request_bytes", "max_response_bytes", "request_fields", "response_fields", "environment_provider",
            "api_types", PNG_ATTACHMENTS, PNG_MAX_BYTES, MAX_SENT_BYTES, "limit_group",
        ))
        self.interpreter = self._path(options, "interpreter")
        if not os.access(self.interpreter, os.X_OK):
            raise Stop("Runner interpreter must be executable")
        self.runner = self._path(options, "runner")
        # Optional: a runner that reads no configuration file is sent no config_path field at all.
        self.config = self._path(options, "config_path") if "config_path" in options else None
        self.request_argument = self._argument(options.get("request_argument", "--request"))
        self.response_argument = self._argument(options.get("response_argument", "--response"))
        if self.request_argument == self.response_argument:
            raise Stop("Request and response arguments must be distinct")
        models = object_keys(options["models"], ("plan", "implement", "review", "weekly"), ("analysis", "intake"))
        self.models = {role: text(label, "Model label", 120) for role, label in models.items()}
        for role in ("analysis", "intake"):
            self.models.setdefault(role, self.models["plan"])
        if any(not label.isprintable() for label in self.models.values()):
            raise Stop("Model labels must contain only printable characters")
        self.timeout = number(options.get("timeout", 240), *TIMEOUT_RANGE, "Runner timeout")
        self.timeouts = role_timeouts(options, self.timeout, *TIMEOUT_RANGE)
        limits = options.get("max_output_tokens", {})
        if isinstance(limits, dict):
            object_keys(limits, (), ROLES)
            self.tokens = {role: number(limit, *OUTPUT_TOKEN_RANGE, "Runner output tokens")
                           for role, limit in limits.items()}
        else:
            self.tokens = dict.fromkeys(ROLES, number(limits, *OUTPUT_TOKEN_RANGE, "Runner output tokens"))
        # Optional: the context window, in tokens, of the models named above. Unknown unless it is stated.
        self.window = (number(options["context_window"], *CONTEXT_WINDOW_RANGE, "Context window")
                       if "context_window" in options else None)
        self._room_for_output()
        # Optional: the API types the configured runner accepts for a named model. Without it, the dashboard
        # cannot offer API types for this connection and the adapter forwards whatever an entry names.
        self.api_types = None
        if "api_types" in options:
            types = options["api_types"]
            if (not isinstance(types, list) or not 1 <= len(types) <= 20 or len(set(map(str, types))) != len(types)
                    or any(not isinstance(item, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}", item)
                           for item in types)):
                raise Stop("api_types must list 1 to 20 distinct API type names")
            self.api_types = list(types)
        # Optional and off unless set: this connection's runner accepts one PNG screenshot with an analysis request.
        self.png_attachments = options.get(PNG_ATTACHMENTS, False)
        if type(self.png_attachments) is not bool:
            raise Stop("png_attachments must be true or false")
        self.png_max_bytes = number(options.get(PNG_MAX_BYTES, MAX_BYTES), 1, MAX_BYTES, "png_max_bytes")
        # Optional: the largest request the provider takes, as sent. Unknown unless it is stated.
        self.max_sent_bytes = (number(options[MAX_SENT_BYTES], 1, 1000000000, "max_sent_bytes") if MAX_SENT_BYTES in options else None)
        # Optional: connections that name the same group share the provider's waits and remaining quota, whatever model they use.
        self.limit_group = text(options["limit_group"], "limit_group", 80) if "limit_group" in options else None
        if self.limit_group and not self.limit_group.isprintable():
            raise Stop("limit_group must be one line of printable text")
        self.account = str(options.get("environment_provider"))
        self.stated_limits = {key: number(options[key], 1, 10000000, label) for key, label in (
            ("max_context_bytes", "Context byte limit"), ("max_request_bytes", "Combined request byte limit")) if key in options}
        self._byte_limits()
        self.response_limit = number(options.get("max_response_bytes", 1000000), 1, 10000000, "Response byte limit")
        self.request_fields = self._fields(options.get("request_fields", {}), REQUEST_FIELDS)
        self.response_fields = self._fields(options.get("response_fields", {}), RESPONSE_FIELDS)
        self.environment_provider = None
        if "environment_provider" in options:
            self.environment_provider = self._provider(options["environment_provider"])
        self.call_count = 0
        self.last_call = None
        self.api_type = None

    def capabilities(self):
        """What a named model may set here: the declared API types, and the override ranges this adapter accepts."""
        declared = {"max_output_tokens": list(OUTPUT_TOKEN_RANGE), "timeout": list(TIMEOUT_RANGE),
                    "context_window": list(CONTEXT_WINDOW_RANGE)}
        if self.api_types is not None:
            declared["api_types"] = list(self.api_types)
        if self.png_attachments:
            declared[PNG_ATTACHMENTS] = True
            declared[PNG_MAX_BYTES] = self.png_max_bytes
        if self.max_sent_bytes is not None:
            declared[MAX_SENT_BYTES] = self.max_sent_bytes
        return declared

    def limit_source(self, role):
        """The group the owner stated, or this runner with its configuration, its environment and the model it sends."""
        return json.dumps(["group", self.limit_group] if self.limit_group else
                          [str(self.runner), str(self.config), self.account, self.models.get(role)])

    def for_model(self, entry):
        """An adapter that sends one user-selected model identifier for every role.

        The runner receives the identifier (the entry's `deployment`) as model_label and, only for a
        selected model, the entry's api_type. An entry's max_output_tokens or timeout replaces the
        configured value for every role of tasks with this model; without them the configured values
        apply unchanged. The prompts, roles and the separate review call are unchanged.
        """
        bound = copy.copy(self)
        bound.models = dict.fromkeys(self.models, entry["deployment"])
        bound.api_type = entry["api_type"]
        if "max_output_tokens" in entry:
            bound.tokens = dict.fromkeys(ROLES, number(entry["max_output_tokens"], *OUTPUT_TOKEN_RANGE,
                                                       "Output capacity override"))
        if "timeout" in entry:
            bound.timeout = number(entry["timeout"], *TIMEOUT_RANGE, "Timeout override")
            bound.timeouts = dict.fromkeys(ROLES, bound.timeout)
        # The configured window is that of the configured models. Another model's is unknown unless its entry states it.
        bound.window = (number(entry["context_window"], *CONTEXT_WINDOW_RANGE, "Context window")
                        if "context_window" in entry else None)
        bound._room_for_output()
        bound._byte_limits()
        bound.label = f"{entry['name']} via subprocess model runner"
        bound.call_count, bound.last_call = 0, None
        return bound

    def _room_for_output(self):
        if self.window is not None and any(limit >= self.window for limit in self.tokens.values()):
            raise Stop("The output token limit leaves no room for a request in the model's context window")

    def _byte_limits(self):
        """The largest context and request sent. The defaults grow with a stated window; a stated limit never does."""
        room = max(CONTEXT_BYTES_UNSTATED, min(9000000, (self.window or 0) * BYTES_PER_TOKEN))
        self.context_limit = self.stated_limits.get("max_context_bytes", room)
        self.request_limit = self.stated_limits.get("max_request_bytes", room + 44000)

    def input_capacity(self, role, system_bytes):
        """The context bytes there is room for in the stated window beside the instructions and the reserved answer.

        The answer reserves the role's max_output_tokens, or a quarter of the window when none is set. None when the
        window was not stated: it is never guessed from a model name or from an earlier failure.
        """
        if self.window is None:
            return None
        room = self.window - self.tokens[role] if role in self.tokens else self.window * 3 // 4
        return max(1, room * BYTES_PER_TOKEN - system_bytes)

    @staticmethod
    def _path(options, key):
        value = text(options[key], "Runner " + key, 4096)
        try:
            path = Path(value).expanduser()
            if path.is_absolute():
                target = path.resolve(strict=True)
                if target.is_file() and os.access(target, os.R_OK):
                    # Executing the venv entry point preserves its Python environment.
                    return path.parent.resolve(strict=True) / path.name if key == "interpreter" else target
        except (OSError, RuntimeError, ValueError):
            pass
        raise Stop(f"Runner {key} must resolve to a readable absolute file")

    @staticmethod
    def _argument(value):
        if not isinstance(value, str) or not re.fullmatch(r"--[A-Za-z][A-Za-z0-9-]{0,63}", value):
            raise Stop("Runner file arguments must be long option names")
        return value

    @staticmethod
    def _fields(overrides, keys):
        object_keys(overrides, (), keys)
        result = {key: text(overrides.get(key, key), "Runner field name", 80) for key in keys}
        if len(set(result.values())) != len(keys):
            raise Stop("Runner field names must be distinct")
        return result

    def _provider(self, reference):
        module, separator, name = text(reference, "Environment provider", 4096).rpartition(":")
        file = Path(module)
        qualified = all(part.isidentifier() for part in module.split("."))
        if not separator or not name.isidentifier() or not (qualified or (file.is_absolute() and file.suffix == ".py")):
            raise Stop("Environment provider must use module:callable or /absolute/file.py:callable")
        try:
            if qualified:
                try:
                    provider = getattr(importlib.import_module(module), name)
                except ModuleNotFoundError as exc:
                    if exc.name != module or "." in module:
                        raise
                    file = self.runner.parent / (module + ".py")
            if file.is_absolute():
                provider = runpy.run_path(str(file))[name]
        except Exception:
            raise Stop("Could not load runner environment provider") from None
        if not callable(provider):
            raise Stop("Runner environment provider must be callable")
        return provider

    def _environment(self):
        """The approved provider returns a complete child environment."""
        if self.environment_provider is None:
            return None
        try:
            values = self.environment_provider()
            if not isinstance(values, Mapping):
                raise ValueError()
            result = dict(values)
            if any(
                not isinstance(k, str) or not k or "=" in k or "\0" in k
                or not isinstance(v, str) or "\0" in v
                for k, v in result.items()
            ):
                raise ValueError()
            return result
        except Exception:
            raise Stop("Runner environment provider failed") from None

    def complete(self, role, system, context, attachments=()):
        """attachments: at most one PNG screenshot, as bytes, for a connection that sets png_attachments.

        It is checked again here, written under this adapter's own file name beside the request in the private
        directory of this one call, and named to the runner as {"path", "mime_type"}. Nothing of it is kept on
        the adapter or in last_call, which records only how many came with the call.
        """
        self.call_count += 1
        started = time.monotonic()
        model = self.models.get(role)
        timeout = self.timeouts.get(role, self.timeout)
        category = "process"
        exit_code = None
        metadata = {}
        images = tuple(attachments) if isinstance(attachments, (list, tuple)) else (attachments,)

        def fail(kind, message):
            nonlocal category, metadata
            category = kind
            # A declined, filtered or cancelled reply says so itself, also when its runner then failed.
            named = message if kind == "incomplete" and unused_reply(metadata.get("finish_reason")) else ""
            if kind in RUNNER_FAILURES or kind == "request_size" or named:
                # On transport failure even a short, valid-looking provider label can contain private data.
                metadata = {key: metadata[key] for key in (
                    "deadline_seconds", "status_code", "provider_code",
                    "rate_limit_report", "usage", "finish_reason", "retry_at", "response_state", "provider_error", "error_classes", "request_id",
                    "context_bytes", "request_bytes", "sent_bytes", "max_output_tokens", "ended_with_error") if key in metadata}
                if exit_code is not None:
                    metadata["exit_code"] = exit_code
                metadata["elapsed_seconds"] = round(time.monotonic() - started, 3)
                message = named or subprocess_failure(dict(metadata, role=role, category=kind)) or message
            if kind in TEMPORARY_STATES:
                raise TemporaryFailure(message)
            raise Stop(message, category=kind)

        def rate_limit(report, console=False):
            match = RATE_LIMIT_REPORT.search(report)
            if match:
                metadata["rate_limit_report"] = "http_429" if match["http"] else "named_error"
            elif console:
                metadata["rate_limit_report"] = "console_text"
            fail("rate_limit", "Model runner reported a rate limit.")

        try:
            if model is None:
                fail("routing", "No runner model is mapped for this role")
            if images:  # Refused before any file or process exists, and never sent without it.
                if not self.png_attachments:
                    fail("attachment", screenshots.UNSUPPORTED)
                if len(images) > 1:
                    fail("attachment", screenshots.ONLY_ONE)
                try:
                    screenshots.png(images[0])
                    screenshots.within(images[0], self.png_max_bytes)
                except Stop as exc:
                    fail("attachment", str(exc))
            category = "request"
            body = json.dumps({"role": role, "context": context}, ensure_ascii=True, allow_nan=False).encode("utf-8")
            if len(body) > self.context_limit:
                fail("request_size", "Runner context exceeds its configured byte limit")
            with tempfile.TemporaryDirectory(prefix="rockflow-runner-") as temp:
                directory = Path(temp).resolve()
                main_file, request, response = (directory / name for name in ("context.json", "request.json", "response.json"))
                # The file name is this adapter's own: nothing the operator's file was called reaches the runner.
                staged = [(directory / f"attachment-{number}.png", data) for number, data in enumerate(images, 1)]
                fields = dict(
                    model_label=model, prompt=system + f"\n\nRole: {role}\nRead the JSON context in the main file.",
                    main_file=str(main_file), config_path=str(self.config),
                    attachments=[{"path": str(path), "mime_type": screenshots.MIME} for path, _ in staged],
                )
                if self.config is None:
                    del fields["config_path"]
                if role in self.tokens:
                    fields["max_output_tokens"] = self.tokens[role]
                if self.api_type:
                    fields["api_type"] = self.api_type
                payload = json.dumps({self.request_fields[key]: value for key, value in fields.items()},
                                     ensure_ascii=True).encode("utf-8")
                metadata.update(context_bytes=len(body), request_bytes=len(body) + len(payload))
                if role in self.tokens:
                    metadata["max_output_tokens"] = self.tokens[role]
                if len(body) + len(payload) > self.request_limit:
                    fail("request_size", "Runner request and context exceed the combined byte limit")
                if self.max_sent_bytes is not None or images:
                    # As a runner sends it: the context as text inside the request, and each image as base64.
                    pictures = sum(map(screenshots.base64_bytes, images))
                    sent = metadata["sent_bytes"] = len(payload) + len(json.dumps(body.decode("ascii"))) + pictures
                    if self.max_sent_bytes is not None and sent > self.max_sent_bytes:
                        fail("request_size", f"This request would have {sent:,} bytes" + (
                            f", {pictures:,} of them the screenshot" if images else "") + ", and this project's model connection "
                            f"takes at most {self.max_sent_bytes:,} bytes. Nothing was sent. " + (
                                "Attach a smaller screenshot or ask about less at once." if images else "Split the task into smaller steps."))
                for path, data in ((main_file, body), (request, payload), (response, b""), *staged):
                    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                    with os.fdopen(fd, "wb") as stream:
                        stream.write(data)
                category = "environment"
                env = self._environment()
                category = "process"
                result = capture(
                    [str(self.interpreter), str(self.runner), self.request_argument, str(request),
                     self.response_argument, str(response)],
                    directory, timeout, env,
                )
                if result.error:
                    metadata["deadline_seconds"] = timeout
                    fail("timeout", f"Model runner timed out after {timeout} seconds")
                exit_code = result.code
                category = "response"
                try:
                    if result.code == 0:
                        data = self._response(response, fail)
                    else:
                        data, metadata["response_state"] = self._failed_response(response)
                except Stop:
                    if CONSOLE_RATE_LIMIT.search(result.output):
                        rate_limit(result.output, console=True)
                    raise
                error = data.get(self.response_fields["error"])
                code = data.get(self.response_fields["status_code"])
                # Diagnostics in a shape RockFlow does not read are reported by name, never silently dropped.
                unknown = sorted(set(data) - set(self.response_fields.values()))
                if unknown:
                    metadata["unrecognized_fields"] = [diagnostic_label(key) for key in unknown[:12]]
                counts, odd_usage = usage_counts(data.get(self.response_fields["usage"]))
                if counts:
                    metadata["usage"] = counts
                if odd_usage:
                    metadata["usage_unrecognized"] = odd_usage
                if type(code) in (str, int) and re.fullmatch(r"[1-5]\d\d", str(code)):
                    metadata["status_code"] = int(code)
                reason, odd_reason = finish_reason(data.get(self.response_fields["finish_reason"]))
                if reason:
                    metadata["finish_reason"] = reason
                if odd_reason:
                    metadata["finish_reason_unrecognized"] = odd_reason
                stated = data.get(self.response_fields["limits"])
                if isinstance(stated, dict):  # What the provider says is left, and for how long. Whole numbers only.
                    left = {key: stated[key] for key in ("requests_remaining", "tokens_remaining", "reset_seconds")
                            if type(stated.get(key)) is int and 0 <= stated[key] < 10 ** 12}
                    if "reset_seconds" in left and len(left) > 1:
                        metadata["reported_limits"] = left
                delay = data.get(self.response_fields["retry_after"])
                if type(delay) in (str, int, float) and re.fullmatch(r"\d{1,7}(?:\.\d{1,6})?", str(delay)):
                    metadata["retry_at"] = (datetime.now(timezone.utc) + timedelta(seconds=float(delay))).isoformat()
                elif isinstance(delay, str) and len(delay) <= 80:
                    try:
                        deadline = parsedate_to_datetime(delay)
                        if deadline.tzinfo is not None:
                            metadata["retry_at"] = deadline.astimezone(timezone.utc).isoformat()
                    except (ValueError, OverflowError, TypeError):
                        pass
                raw_reply = data.get(self.response_fields["text"])
                if isinstance(raw_reply, str):
                    metadata["response"] = response_shape(raw_reply)
                provider_model = data.get(self.response_fields["provider_model"])
                if provider_model is not None:  # The model name the provider reports; a plain name only.
                    metadata["provider_model"] = (provider_model if isinstance(provider_model, str)
                                                  and _PROVIDER_MODEL.fullmatch(provider_model)
                                                  else f"<{type(provider_model).__name__}>")
                success = data.get(self.response_fields["success"]) is True
                if success and (_states_an_error(error) or reason in FAILED_FINISHES):
                    # A stream can end in an error after part of the reply arrived. That part is no answer, however whole it looks.
                    # A status alone says less: it can be that of an earlier attempt the runner made itself.
                    success, metadata["ended_with_error"] = False, True
                # The type is the more general of the two: it speaks only where there is no code.
                error_info = (error.get("code") or error.get("type") if isinstance(error, dict) else error) or ""
                request_id = data.get(self.response_fields["request_id"])
                if isinstance(request_id, str) and re.fullmatch(REQUEST_ID, request_id):
                    metadata["request_id"] = request_id
                if not success and isinstance(error_info, str) and (error_info in PROVIDER_CAUSES or error_info in TEMPORARY_CODES):
                    metadata["provider_code"] = error_info
                if not success:  # Whether the runner passed on a provider error at all, and never its text.
                    metadata["provider_error"] = ("recognized" if "provider_code" in metadata else
                                                  "unrecognized" if error else "absent")
                # Before any status is read: beside a reply that was declined or filtered, a temporary one is no reason to ask again.
                # A cancelled one is asked again only when the provider names a cause of its own that is temporary.
                stopped = reason in CANCELLED_FINISHES and "provider_code" not in metadata
                if unused_reply(reason) and (stopped or reason not in FAILED_FINISHES):
                    fail("incomplete", unused_reply(reason))
                if not success and re.search(r"insufficient_quota|billing_hard_limit_reached|quota exhausted",
                                             str(error_info), re.I):
                    fail("quota_exhausted", "Model provider quota exhausted. Resume after restoring quota.")
                if code in (429, "429") or (not success and isinstance(error_info, str) and RATE_LIMIT.search(error_info)):
                    rate_limit((error_info if isinstance(error_info, str) else "") + "\n" + result.output)
                if (not success and "provider_code" not in metadata and "status_code" not in metadata
                        # An error with a code of its own names another cause. Beside a vague one only a named rate limit
                        # counts, and loose words only where the runner reported no error at all.
                        and not (isinstance(error, dict) and error.get("code"))
                        and (RATE_LIMIT_REPORT if error else CONSOLE_RATE_LIMIT).search(result.output)):
                    rate_limit(result.output, console=True)
                if not success and metadata.get("provider_code") == "context_length_exceeded":
                    fail("context_limit", "Provider rejected the request for exceeding its context window.")
                if not success and (metadata.get("status_code") == 413 or metadata.get("provider_code") == "request_too_large"):
                    fail("request_size", "The model provider refused this request as too large. It is not sent again as it is. " + (
                        "Attach a smaller screenshot or ask about less at once." if images else "Split the task into smaller steps.")
                        + " If you know the provider's limit, state it as max_sent_bytes in the connection's model options.")
                if (not success and metadata.get("status_code") in TRANSIENT_STATUS
                        and metadata.get("provider_code") not in PROVIDER_CAUSES
                        and result.code >= 0):
                    # The provider said so itself, with a status that is temporary by definition. A runner that died
                    # from a signal, a named permanent cause, or a failure without such a status is never read this way.
                    fail("provider_unavailable", "Model provider was temporarily unavailable.")
                if result.code != 0:
                    if metadata.get("provider_error") == "absent":
                        named = [name for name in _ERROR_LINE.findall(result.output) if name in ERROR_CLASSES]
                        if named:
                            metadata["error_classes"] = list(dict.fromkeys(named))[:3]
                    fail("process", f"Model runner exited with code {result.code}")
                if reason in OUTPUT_LIMIT_FINISHES:
                    # Not retried: the same request cannot fit more output. Nothing here raises the limit.
                    fail("output_limit", f"Provider reported that the model output token limit was reached "
                                         f"(finish_reason {reason}). Ask for a smaller step, or raise the output "
                                         "limit in the runner's own configuration if the provider allows it.")
                if not success:
                    fail("runner_failure", "Model runner reported failure")
                if data.get(self.response_fields["complete"]) is not True:
                    fail("incomplete", "Model runner did not report complete output" + (
                        f" (finish_reason {odd_reason} is not one RockFlow recognizes)" if odd_reason else
                        "" if reason else "; it reported no finish_reason, so the cause is unknown"))
                reply = data.get(self.response_fields["text"])
                if not isinstance(reply, str) or not reply.strip():
                    if metadata.get("usage", {}).get("output_tokens"):
                        fail("response", f"The model returned an empty reply although it used {metadata['usage']['output_tokens']} output "
                                         "tokens, most likely on reasoning. Raise the output limit or lower the reasoning setting in "
                                         "the runner's own configuration.")
                    fail("response", "Model runner returned empty or non-text output")
                if images:
                    # The runner was handed the staged file's path and its model may repeat it, in full or as
                    # seen from this directory, where the runner works. The directory is gone when the call
                    # returns, so whatever names the file is taken out before the reply is used.
                    reply = screenshots.without_path(reply, directory.name, [path.name for path, _ in staged])
                fence = JSON_FENCE.fullmatch(reply)
                category = "ok"
                return fence[1] if fence else reply
        except (OSError, ValueError, RecursionError):
            fail(category, "Model runner request, process, or response could not be handled")
        finally:
            self.last_call = {
                "role": role if role in ROLES else "unknown", "model_label": model,
                "call_count": self.call_count, "elapsed_seconds": round(time.monotonic() - started, 3),
                "category": category, **metadata,
            }
            if self.api_type:
                self.last_call["api_type"] = self.api_type
            if images:
                self.last_call["attachments"] = len(images)  # A count only: never a name, a path or the bytes.

    def _response(self, path, fail):
        try:
            info = path.lstat()
        except FileNotFoundError:
            fail("response", "Model runner response file is missing")
        if not stat.S_ISREG(info.st_mode) or info.st_size == 0:
            fail("response", "Model runner response file is empty or nonregular")
        if info.st_size > self.response_limit:
            fail("response_size", "Model runner response exceeds its configured byte limit")
        with path.open("rb") as stream:
            raw = stream.read(self.response_limit + 1)
        if len(raw) > self.response_limit:
            fail("response_size", "Model runner response exceeds its configured byte limit")
        try:
            # Reuse the duplicate-key rules without imposing the model text limit on the envelope.
            return json_object(raw.decode("utf-8"), max_chars=self.response_limit)
        except (Stop, UnicodeError):
            fail("response", "Model runner response file is malformed")

    def _failed_response(self, path):
        """(what a runner that exited with an error wrote, the state its response file was in). A state is not a cause."""
        try:
            info = path.lstat()
            state = "not_regular" if not stat.S_ISREG(info.st_mode) else "empty" if info.st_size == 0 else (
                "too_large" if info.st_size > self.response_limit else "malformed")
        except FileNotFoundError:
            return {}, "missing"
        except OSError:
            return {}, "unreadable"

        def reject(kind, message):
            raise Stop(message)

        try:
            return self._response(path, reject), "readable"
        except Stop:
            return {}, state
        except OSError:
            return {}, "unreadable"
