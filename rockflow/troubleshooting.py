"""Share-safe troubleshooting evidence at the engine's adapter boundary."""
from collections import Counter
from datetime import datetime
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import json
import os
import re
import sys

from .core import CHECK_COUNT_SOURCES, TEST_COUNTS
from .model import ROLES, finish_reason, usage_counts

COMPLETED = ("ready", "blocked", "no_change", "analyzed")
ADAPTERS = ("subprocess", "Codex CLI", "custom")
ABSENT = object()
NOT_RETAINED = "not retained"
UNKNOWN = "not available"
NA = "not applicable"
EFFECTIVE_DIFF = "effective base to reviewed tree"
PRIOR_DIFF = "prior candidate to reviewed tree"
RUNNER_FAILURES = ("timeout", "process", "runner_failure", "rate_limit", "quota_exhausted", "context_limit",
                   "provider_unavailable")
# Provider answers that are temporary by definition. A status outside this table is never retried on its own.
TRANSIENT_STATUS = {408: "request timed out", 500: "internal server error", 502: "bad gateway", 503: "service unavailable",
                    504: "gateway timed out", 529: "overloaded"}
# Transport states an adapter reports for a failure it identified as temporary. Of these only provider_unavailable is
# retried: a timeout is the adapter's own deadline, and the same request would meet it again.
TEMPORARY_STATES = ("timeout", "provider_unavailable")

# What a runner that exited with an error left in its response file. "readable" says nothing more was wrong with it.
RESPONSE_STATES = {"missing": "no response file", "empty": "empty response file", "not_regular": "response file is not a plain file",
                   "too_large": "response file over its limit", "malformed": "malformed response file",
                   "unreadable": "unreadable response file"}

# Only these runner-reported codes carry a provider-specific explanation.
PROVIDER_CAUSES = {
    "invalid_api_key": "authentication failed", "permission_denied": "permission denied",
    "rate_limit_exceeded": "rate limited", "rate_limit_error": "rate limited",
    "insufficient_quota": "quota exhausted", "billing_hard_limit_reached": "quota exhausted",
    "context_length_exceeded": "context window exceeded",
    "authentication_error": "authentication failed", "permission_error": "permission denied",
    "content_filter": "stopped by the provider's content filter", "content_policy_violation": "stopped by the provider's content filter",
    "model_not_found": "model not found", "DeploymentNotFound": "model deployment not found",
    "request_too_large": "request too large",
    "unsupported_parameter": "the model does not accept a setting of the request",
    "unsupported_value": "the model does not accept a setting of the request",
}
# Codes for a failure of the moment. They explain one. Only a status of TRANSIENT_STATUS lets the call be sent again.
TEMPORARY_CODES = {"overloaded_error": "overloaded", "server_error": "internal server error", "api_error": "internal server error",
                   "timeout_error": "request timed out"}
# Public names of common errors a crashed runner may print. Only a name from here is ever kept, and nothing beside it.
ERROR_CLASSES = ("ConnectionError", "APIConnectionError", "ConnectTimeout", "ReadTimeout", "APITimeoutError", "SSLError", "ProxyError",
                 "ConnectionRefusedError", "ConnectionResetError", "TimeoutError", "ModuleNotFoundError", "ImportError", "FileNotFoundError",
                 "PermissionError", "JSONDecodeError", "UnicodeDecodeError", "UnicodeEncodeError", "KeyError", "TypeError", "ValueError",
                 "AttributeError", "MemoryError", "AuthenticationError", "PermissionDeniedError", "BadRequestError", "NotFoundError",
                 "InternalServerError")
REQUEST_ID = r"[A-Za-z0-9_-]{8,100}"


def _source_digest(root):
    """Fingerprint the Python source tree of the imported package, independent of its location."""
    def unreadable(error):
        raise error

    digest = sha256()
    try:
        names = [Path(parent, name).relative_to(root).as_posix()
                 for parent, _, files in os.walk(root, onerror=unreadable)
                 for name in files if name.endswith(".py")]
        if not names:
            return None
        for name in sorted(names):
            digest.update(name.encode("utf-8") + b"\0")
            digest.update(sha256((root / name).read_bytes()).digest())
    except (OSError, UnicodeError):
        return None
    return digest.hexdigest()


# Capture this process's package at import. Rendering a saved run uses only its recorded identities.
SOURCE_SHA256 = _source_digest(Path(__file__).resolve().parent)


def runtime_identity(adapter):
    try:
        release = version("rockflow")
    except PackageNotFoundError:
        release = None
    return {
        "rockflow": release if _matches(release, r"[0-9]{1,4}(?:\.[0-9]{1,4}){1,3}") else None,
        "source_sha256": SOURCE_SHA256,
        "python": ".".join(map(str, sys.version_info[:3])),
        "adapter": {"rockflow.subprocess_adapter:SubprocessModel": "subprocess",
                    "rockflow.model:CodexModel": "Codex CLI"}.get(adapter, "custom"),
    }


def review_input(call, system, payload, tree, correction_base):
    """Summarize the exact arguments to complete() after context compaction."""
    prior = payload.get("prior_change") or {}
    parent = payload.get("target_base")
    base = prior.get("configured_base") or parent
    candidate = prior.get("commit")
    selected = payload.get("selected_option") or {}
    # Each engine-owned slot has a known origin even when two ranges yield identical patches.
    ranges = [
        (PRIOR_DIFF if candidate and parent != base else EFFECTIVE_DIFF, parent, payload.get("diff")),
        (EFFECTIVE_DIFF, base, selected.get("whole_diff")),
        ("correction", correction_base, payload.get("correction_diff")),
    ]
    diffs = []
    for scope, start, patch in ranges:
        if not patch:
            continue
        files = added = removed = 0
        in_hunk = False
        for line in patch.split("\n"):
            if line.startswith("diff --git "):
                files += 1
                in_hunk = False
            elif line.startswith("@@ "):
                in_hunk = True
            elif in_hunk:
                added += line.startswith("+")
                removed += line.startswith("-")
        diffs.append(dict(scope=scope, start=start, files=files, added=added, removed=removed,
                          partial=patch.endswith("\n[remaining diff omitted]")))
    return dict(call=call, effective_base=base, prior_candidate=candidate, reviewed_tree=tree, diffs=diffs,
                prompt_sha256=sha256(system.encode("utf-8")).hexdigest(),
                payload_sha256=sha256(json.dumps(payload, ensure_ascii=True, separators=(",", ":")).encode("ascii")).hexdigest(),
                source_sha256=SOURCE_SHA256, result="prepared")


def _matches(value, pattern):
    return isinstance(value, str) and re.fullmatch(pattern, value)


def _missing(value):
    return NOT_RETAINED if value is ABSENT else UNKNOWN


def _safe(value, pattern):
    return value if _matches(value, pattern) else _missing(value)


def _fixed(value, choices):
    return value if isinstance(value, str) and value in choices else _missing(value)


def _id(value):
    return _safe(value, r"[0-9a-f]{40}(?:[0-9a-f]{24})?")


def _run_id(value):
    return _safe(value, r"[0-9]{8}-[0-9]{6}-[0-9a-f]{10}|weekly-[0-9a-f]{24}")


def _timestamp(value):
    if _matches(value, r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\+00:00"):
        try:
            return datetime.fromisoformat(value).isoformat(timespec="seconds")
        except ValueError:
            pass
    return _missing(value)


def _integer(value, minimum=0):
    return str(value) if type(value) is int and minimum <= value <= 999999999 else _missing(value)


def _check_id(value):
    return _safe(value, r"check-[1-9][0-9]{0,3}")


def _check_ids(values):
    if not isinstance(values, list):
        return _missing(values)
    return ", ".join(map(_check_id, values)) or "none"


def _check_line(label, row):
    invoked = row.get("runner_invoked", ABSENT)
    invocation = "runner called" if invoked is True else "runner not called" if invoked is False else _missing(invoked)
    # Older check rows had no invocation or count metadata. A current runner may provide only some counts.
    missing_count = ABSENT if invoked is ABSENT else None
    source = _fixed(row.get("count_source", missing_count), CHECK_COUNT_SOURCES)
    counts = row.get("test_counts") or {}
    if source not in CHECK_COUNT_SOURCES or not isinstance(counts, dict):
        counts = {}
    count_text = ", ".join(f"{key} {_integer(counts.get(key, missing_count))}" for key in TEST_COUNTS)
    exit_code = _integer(row.get("code", ABSENT), minimum=-999999999)
    error = " | check error" if row.get("error") else ""
    return (f"- {label} {_check_id(row.get('check_id', ABSENT))} | {invocation} | exit {exit_code}{error} | "
            f"{count_text} | counts source: {source}")


def subprocess_failure(call):
    """One shareable failure line for the built-in runner, from typed transport facts alone."""
    if not isinstance(call, dict) or call.get("category") not in RUNNER_FAILURES:
        return ""
    code, http = call.get("exit_code"), call.get("status_code")
    code = code if type(code) is int and -(2**31) <= code < 2**32 else None
    http = http if type(http) is int and 100 <= http <= 599 else None
    fields = [_fixed(call.get("role"), ROLES)]
    elapsed = call.get("elapsed_seconds")
    if type(elapsed) in (int, float) and 0 <= elapsed < 1e8:
        fields.append(f"{elapsed:.3f} s elapsed")
    if code is not None:
        fields.append(f"exit {code}")
    if http is not None:
        fields.append(f"HTTP {http}")
    provider_code = call.get("provider_code")
    cause = {**TEMPORARY_CODES, **PROVIDER_CAUSES}.get(provider_code) if isinstance(provider_code, str) else None
    unknown = " Cause unknown. Check the approved runner's local logs."
    advice = ""
    if call["category"] == "timeout":
        message = "RockFlow timed out at its runner deadline"
        limit = call.get("deadline_seconds")
        if type(limit) is int and 1 <= limit <= 900:
            fields.append(f"{limit} s deadline")
    elif cause or (http is not None and http >= 400):
        message = "Runner reported a provider failure"
        cause = cause or {401: "authentication failed", 403: "access denied", 429: "rate limited", **TRANSIENT_STATUS}.get(http)
        if cause:
            fields.append(cause)
        else:
            advice = unknown
    elif call["category"] == "rate_limit" and call.get("rate_limit_report") in ("http_429", "named_error"):
        message = "Model runner reported a rate limit"
        if http is None and call["rate_limit_report"] == "http_429":
            fields.append("HTTP 429")
    elif call["category"] == "rate_limit" and call.get("rate_limit_report") == "console_text":
        message = "Model runner's console output mentions a rate limit, and it reported no provider status"
    elif code is not None:
        message = "Model runner exited" if code else "Model runner reported failure"
        message += (" with a provider error RockFlow does not recognize" if call.get("provider_error") == "unrecognized"
                    else " without usable provider error details")
        state = call.get("response_state")
        if isinstance(state, str) and state in RESPONSE_STATES:
            fields.append(RESPONSE_STATES[state])
        named = call.get("error_classes")
        named = [name for name in named if name in ERROR_CLASSES][:3] if isinstance(named, list) else []
        if named:
            fields.append("its output names " + ", ".join(named))
        advice = unknown
    else:
        return ""
    if call.get("ended_with_error") is True:
        fields.append("the part of the reply that had arrived was not used")
    if _matches(call.get("request_id"), REQUEST_ID):
        fields.append(f"request id {call['request_id']}")
    return f"{message} ({', '.join(fields)})." + advice


_MODEL_STOPS = {"model", "invalid_response", "malformed_json", "likely_truncation", "output_limit", "response_size", "temporary_failure", "local_deadline",
                "rate_limit", "quota_exhausted", *RUNNER_FAILURES}
_SETUP_STOPS = {"mandatory_pytest", "check_input_missing", "check_to_add", "no_tests_collected", "original_suite_unresolved", "unrun_tests", "ui_probe_missing"}
_PLACE_STOPS = {"check_program_missing", "ui_probe_unavailable", "missing_module"}


def stop_kind(run):
    """Where the cause of a stop lies, from the recorded category and code alone. "" when those do not say: nothing is guessed from words."""
    if run.get("status") != "blocked":
        return ""
    category, code = run.get("failure_category"), (run.get("blocker") or {}).get("code")
    last = (run.get("attempts") or [{}])[-1]
    if code in _SETUP_STOPS:
        return "The project's test setup, not the change."
    if code in _PLACE_STOPS or category in ("environment", "git_tool"):
        return "This computer or its environment, not the change."
    if category in _MODEL_STOPS:
        return "The model or its connection, not the change."
    if category == "target_moved":
        return "The target branch moved. The change itself was not found wrong."
    if category in ("budget", "unchanged_failure", "review", "verification"):
        rows = last.get("checks") or ()
        if (last.get("review") or {}).get("verdict") == "block":
            return "The change itself: the independent review found something. Its tests passed."
        if any(type(row.get("code")) is int and row["code"] != 0 and not row.get("error") for row in rows):
            return "The change itself: a check failed on it."
        if category == "unchanged_failure" and run.get("blocking_findings"):
            return "The change itself: the correction did not settle what the independent review found."
        if code == "repeated":
            return "The change itself: the correction did not change what failed."
    return ""


def recorded_runner_failure(run):
    call = run.get("model_diagnostic")
    if (run.get("runtime_identity") or {}).get("adapter") != "subprocess" or not isinstance(call, dict):
        return ""
    category = call.get("category")
    recorded = {"provider_unavailable": ("temporary_failure",),
                "timeout": ("local_deadline", "temporary_failure")}  # The second in runs recorded by earlier builds.
    if run.get("failure_category") not in recorded.get(category, (category,)):
        return ""  # A later stop can have a different cause.
    if category == "process" and "exit_code" not in call:
        # Earlier adapters kept the exit code and deadline only in fixed RockFlow messages.
        match = re.fullmatch(r"Model runner exited with code (-?[0-9]{1,10})", str(run.get("error", "")))
        if match:
            call = dict(call, exit_code=int(match[1]))
    elif category == "timeout" and "deadline_seconds" not in call:
        match = re.fullmatch(r"Model runner timed out after ([0-9]{1,3}) seconds", str(run.get("error", "")))
        if match:
            call = dict(call, deadline_seconds=int(match[1]))
    return subprocess_failure(call)


# Event details include private inputs. Render only fixed activity labels and typed transport facts.
_LOCAL_STEPS = {
    "routing": "Routing request", "dispatched": "Request dispatched", "started": "Starting local work",
    "git": "Local Git operation started", "git_result": "Local Git operation finished",
    "inspection": "Local source inspection", "inspection_failed": "Local source inspection failed",
    "planned": "Plan recorded", "edit_start": "Applying edits locally", "candidate": "Candidate staged",
    "tests_collected": "Tests listed, none run", "check_again": "Run again with printed text kept apart", "baseline_reused": "Earlier result of the original used",
    "environment_changed": "Checks run with something else now: earlier results dropped",
    "baseline_not_reusable": "Earlier result of the original not usable",
    "check_progress": "Local check running", "verification_unfinished": "Local check ran out of time",
    "excerpts_released": "Excerpts the model no longer needs left out", "reads_supplied": "Known evidence supplied",
    "reply_unwrapped": "Text around the reply set aside",
    "waiting": "Waiting for a place another task holds", "waited": "The place was free: going on",
    "check_start": "Local check started", "check_result": "Local check finished",
    "reviewed": "Review recorded", "finalizing": "Saving reviewed candidate",
}
_TRANSPORT_STATES = RUNNER_FAILURES + ("ok", "output_limit", "incomplete", "response", "response_size",
                                       "request_size", "request", "environment", "routing", "attachment")


_FIELD_PATH = re.compile(r"[a-z_]{1,20}(?:\[[0-9]{1,2}\])?(?:\.[a-z_]{1,20}(?:\[[0-9]{1,2}\])?){0,3}")
_CORRECTIONS = {"fields": "the named fields only", "whole_reply": "the whole reply"}


def _transport_line(event):
    finish, _ = finish_reason(event.get("finish_reason"))
    usage, _ = usage_counts(event.get("usage"))
    tokens = ", ".join(f"{name} {_integer(usage.get(name + '_tokens'))}" for name in ("input", "output", "total"))
    category = _fixed(event.get("category"), _TRANSPORT_STATES)
    elapsed = event.get("elapsed_seconds")
    duration = f"{elapsed:.3f} s" if type(elapsed) in (int, float) and 0 <= elapsed < 1e8 else UNKNOWN
    code = event.get("exit_code")
    exit_text = f" | exit {code}" if type(code) is int and -(2**31) <= code < 2**32 else ""
    return f"transport: {category}{exit_text} | elapsed: {duration} | finish: {finish or UNKNOWN} | tokens: {tokens}"


def _call_numbers(event):
    """Where a model call stands in its request and how much context it carried. Numbers only; "" for older logs."""
    if type(event.get("request_call")) is not int:
        return ""
    place = [f"request call {_integer(event['request_call'], 1)}", f"retry {_integer(event.get('retry'))}",
             f"correction {_integer(event.get('correction'))}"]
    if "attempt" in event:
        place.append(f"attempt {_integer(event['attempt'], 1)}")
    return (", ".join(place) + f" | context: {_integer(event.get('context_bytes'))} bytes, "
            f"{_integer(event.get('observation_pages'))} observation pages ({_integer(event.get('observation_bytes'))} bytes) | ")


# What stopped a call that failed temporarily, as the engine classified it from the adapter's typed facts.
_STOPPED_BY = {"local_deadline": "local deadline", "provider_reported": "provider-reported failure",
               "not_reported": "cause not reported by the adapter"}


def _stop_facts(event):
    stopped = event.get("stopped_by")
    if not isinstance(stopped, str) or stopped not in _STOPPED_BY:
        return ""
    facts = f" | stopped by: {_STOPPED_BY[stopped]}"
    deadline = event.get("deadline_seconds")
    if type(deadline) in (int, float) and 0 < deadline <= 86400:
        facts += f" | deadline: {deadline:g} s"
    elapsed = event.get("elapsed_seconds")
    if type(elapsed) in (int, float) and 0 <= elapsed < 1e8:
        facts += f" | engine elapsed: {elapsed:.3f} s"
    return facts


def _activity(directory):
    """Summarize one turn or run log in order. A retry starts its own row."""
    lines = []
    last = NOT_RETAINED
    pending = None
    number = 0
    try:
        with (Path(directory) / "events.jsonl").open("rb") as stream:
            for line in stream:
                event = json.loads(line)
                if not isinstance(event, dict) or not isinstance(event.get("stage"), str):
                    raise ValueError("Invalid event")
                stage = event["stage"]
                if event.get("beside"):
                    continue  # The original's checks beside a model call are no answer to it. See time_spent.
                at = _timestamp(event.get("time"))
                role = _fixed(event.get("role"), ROLES)
                step = _LOCAL_STEPS.get(stage)
                if stage == "model_call":
                    number += 1
                    kind = ", field repair" if event.get("field_repair") else ""
                    prefix = f"- Model call {number} ({role}{kind}) at {at} | " + _call_numbers(event)
                    pending = [len(lines), role, prefix, "transport metadata not available", ""]
                    lines.append(prefix + pending[3])
                    step = f"Waiting for model reply ({role})"
                elif stage == "model_transport":
                    if pending:
                        index, call_role, prefix, _, facts = pending
                        if "role" not in event or role == call_role:
                            pending[3] = _transport_line(event)
                            lines[index] = prefix + pending[3] + facts
                    step = "Model transport recorded (" + _fixed(event.get("category"), _TRANSPORT_STATES) + ")"
                elif stage == "model_result":
                    step = f"Model reply validated ({role})"
                elif stage == "invalid_response":
                    reason = _fixed(event.get("category"), ("output_limit", "likely_truncation", "malformed_json"))
                    step = f"Model reply rejected ({reason})"
                    field = event.get("correction_field")
                    if isinstance(field, str) and _FIELD_PATH.fullmatch(field):
                        step += f" | field: {field}"
                    scope = _CORRECTIONS.get(event.get("correction_scope")) if isinstance(
                        event.get("correction_scope"), str) else None
                    if scope:
                        step += f" | correction covers: {scope}"
                        lines.append(f"- {step} at {at}")
                elif stage == "field_repair":
                    step = f"Field repair requested ({role})"
                elif stage in ("model_failed", "temporary_failure"):
                    step = "Local inspection failed" if event.get("operation") == "inspection" else "Model call failed"
                    if stage == "temporary_failure" and event.get("operation") == "model" and pending:
                        pending[4] = _stop_facts(event)
                        lines[pending[0]] = pending[2] + pending[3] + pending[4]
                if step:
                    last = f"{step} at {at}"
                    if stage in _LOCAL_STEPS and stage not in ("git", "git_result"):
                        lines.append(f"- {last}")
                # The engine may log the exception immediately before the adapter's finally block.
                if stage not in ("model_call", "model_failed", "temporary_failure", "waiting", "waited"):
                    pending = None
    except (OSError, ValueError, RecursionError):
        lines.append("Event history incomplete or unavailable.")
    return [f"Last recorded activity: {last}", *lines]


def _spent(seconds):
    seconds = round(seconds)
    return f"{seconds // 60}m {seconds % 60}s" if seconds >= 60 else f"{seconds}s"


def time_spent(directory, base):
    """Where a run's time went, in one line, from the times in its event log. "" when the log cannot be read."""
    try:
        with (Path(directory) / "events.jsonl").open("rb") as stream:
            return _time_spent(stream, base)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError):
        return ""


def _time_spent(lines, base):
    names = {"plan": "planning", "implement": "writing", "review": "review"}
    spent, first, last = Counter(), None, None
    calling = waiting = stopped = overlap = ended = None
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue  # A crash can cut a line short.
        at, stage = datetime.fromisoformat(event["time"]), event["stage"]
        first, last = first or at, at
        if stage == "check_result" and event.get("elapsed_seconds"):
            spent["original" if event.get("tree") == base else "candidate"] += event.get("ran_seconds", event["elapsed_seconds"])
        if event.get("beside"):
            ended = at if stage == "check_result" else None
            continue
        if stage == "original_beside":
            overlap = overlap or at
        elif overlap and stage in ("original_wait", "original_measured"):
            spent["overlap"] += max(0, ((ended or at) - overlap).total_seconds())
            overlap = None
        if calling and stage != "waiting":
            spent[names.get(calling[0], "other model calls")] += (at - calling[1]).total_seconds()
            calling = None
        if stage == "model_call":
            calling = event.get("role"), at
        elif stage == "waiting":
            limited = str(event.get("waiting_for")).endswith(("_per_minute", "provider_wait"))
            calling, waiting = None, (at, event.get("role"), "waiting for " + ("a rate limit" if limited else "another project"))
        elif stage == "waited" and waiting:
            spent[waiting[2]] += (at - waiting[0]).total_seconds()
            calling, waiting = (waiting[1], at) if waiting[1] else None, None
        if stopped:  # The operator was asked, or decided when to go on. That is not the run's time.
            spent["stopped"] += (at - stopped).total_seconds()
        stopped = at if stage in ("needs_input", "blocked", "interrupted") else None
        overlap = None if stopped else overlap
    spent["overlap"] = min(spent["overlap"], spent["original"])  # A check that was ended has no time of its own.
    if first is None:
        return ""
    parts = [f"Time: {_spent((last - first).total_seconds() - spent['stopped'])} in all"]
    for key, label in (*((name, name) for name in names.values()), ("other model calls",) * 2, ("original", "original's checks"),
                       ("candidate", "candidate's checks"), ("waiting for another project",) * 2, ("waiting for a rate limit",) * 2):
        if spent[key]:
            parts.append(f"{label} {_spent(spent[key])}" + (
                f", {_spent(spent['overlap'])} of it while the change was written" if key == "original" and spent["overlap"] else ""))
    return " | ".join(parts)


_RETRY_OUTCOMES = {"retried": "retried", "planned": "retry planned, not sent",
                   "exhausted": "not retried: retry limit reached",
                   "later": "not retried: the provider asked to wait longer than RockFlow waits by itself",
                   "deadline": "not retried: the same request would meet the same deadline",
                   "budget": "not retried: no model calls left for this step", "recovered": "completed"}


def model_retries(run):
    """Each temporary model failure, whether it was retried, and how the last one ended. Typed facts only: a role,
    a fixed transport state, an HTTP status, counts and seconds. Never an adapter's own message."""
    rows = run.get("model_retries")
    if not isinstance(rows, list) or not rows:
        return []
    lines = ["Temporary model failures and retries"]
    final = None
    for row in rows[-24:]:
        if not isinstance(row, dict):
            continue
        role = _fixed(row.get("role"), ROLES)
        outcome = row.get("outcome")
        call = f"- {role} | model call {_integer(row.get('call'), 1)}"
        if outcome == "recovered":
            lines.append(f"{call} | completed after {_integer(row.get('retries'), 1)} retried temporary failure(s)")
            final = None
            continue
        http = row.get("status_code")
        cause = _fixed(row.get("cause"), TEMPORARY_STATES + ("temporary_failure", "rate_limit"))
        cause += f" (HTTP {http})" if type(http) is int and 100 <= http <= 599 else ""
        wait = row.get("wait_seconds")
        waited, real = "", row.get("waited_seconds")
        if outcome in ("retried", "planned") and type(wait) in (int, float) and 0 < wait <= 300:
            waited = f" | waited {wait:g} s"  # A retry goes out only once its wait is over.
            if outcome == "planned":
                real = round(real, 1) if type(real) in (int, float) and 0 <= real <= 3600 else 0
                waited = f" | waited {min(real, wait):g} s of {wait:g} s"
        lines.append(f"{call} | attempt {_integer(row.get('attempt'), 1)} | cause: {cause}{waited} | "
                     + _RETRY_OUTCOMES.get(outcome if isinstance(outcome, str) else "", NOT_RETAINED))
        final = (role, cause, row)
    if final and final[2].get("outcome") in ("exhausted", "budget", "deadline", "later"):
        role, cause, row = final
        used = f"automatic retries used: {_integer(row.get('retries'))} of {_integer(row.get('limit'))}"
        if run.get("status") == "blocked" and run.get("failure_category") in ("temporary_failure", "local_deadline"):
            lines.append(f"Final cause: {cause} at {role} | {used}")
        else:
            # The run went on after it, or stopped later for another reason. It is not what the run ended on.
            lines.append(f"Last temporary failure: {cause} at {role} | {used} | the run went on after it")
    return lines


def bundle(run, *, turn_directory=None, run_directory=None):
    """Render only typed identifiers, fixed labels, timestamps and numerical evidence."""
    runtime = run.get("runtime_identity") or {}
    release = runtime.get("rockflow", ABSENT)
    python = runtime.get("python", ABSENT)
    status = _fixed(run.get("status"), COMPLETED + ("running", "interrupted", "needs_input", "finalizing"))
    if status == "ready" and (run.get("acceptance") or {}).get("status") == "accepted":
        status = "accepted"
    trigger = run.get("trigger") or {}
    prior = trigger.get("prior_change") or {}
    previous = prior or run.get("previous_candidate")
    retry = trigger.get("retry_of", run.get("retry_of"))
    no_candidate = run.get("kind") == "analysis" or status == "no_change"
    tree = run.get("candidate_tree") or run.get("checkpoint")
    lines = [
        "RockFlow troubleshooting bundle v1",
        f"Run: {_run_id(run.get('id'))} | started: {_timestamp(run.get('created'))} | outcome: {status}",
        f"Run-start RockFlow package version: {_safe(release, r'[0-9]{1,4}(?:[.][0-9]{1,4}){1,3}')} | "
        f"Python: {_safe(python, r'[0-9]{1,3}[.][0-9]{1,3}[.][0-9]{1,3}')} | "
        f"adapter: {_fixed(runtime.get('adapter', ABSENT), ADAPTERS)}",
        f"Run-start RockFlow source SHA-256: {_safe(runtime.get('source_sha256', ABSENT), '[0-9a-f]{64}')}",
        f"Effective base: {_id(prior.get('configured_base', run.get('base')))} | "
        f"prior candidate: {_id(previous.get('commit')) if previous is not None else NA}",
        f"Candidate commit: {NA if no_candidate else _id(run.get('commit'))} | tree: {NA if no_candidate else _id(tree)}",
        f"Retry of: {NA if retry is None else _run_id(retry)}",
    ]
    for label, directory in (("Turn activity", turn_directory), ("Run activity", run_directory)):
        if directory is not None:
            lines.extend(("", label, *_activity(directory)))
    spent = time_spent(run_directory, run.get("base")) if run_directory is not None else ""
    if spent:
        lines.append(spent)
    if status == "blocked":
        diagnostic = recorded_runner_failure(run)
        if diagnostic:
            lines.append(diagnostic)
    retried = model_retries(run)
    if retried:
        lines.extend(("", *retried))
    lines.extend(("", "Review input passed by RockFlow to the model adapter"))
    review_calls = run.get("review_calls")
    if not review_calls:
        lines.append("None. Verdict: not applicable" if review_calls == [] else "Review input and call-bound verdict: not retained")
    elif "runtime_identity" not in run:
        lines.append("Review input before this run was resumed: not retained")
    for call in review_calls or ():
        outcome = _fixed(call.get("result"), ("prepared", "temporary failure", "adapter error", "invalid reply",
                                              "inspection", "verdict"))
        verdict = _fixed(call.get("verdict"), ("clear", "stop") if call.get("stage") == "before_first_run" else ("pass", "block"))
        if outcome in ("inspection", "invalid reply", "temporary failure", "adapter error"):
            verdict = NA
        previous_commit = call.get("prior_candidate", ABSENT)
        lines.append(f"- Call {_integer(call.get('call'), 1)} | {outcome} | verdict: {verdict} | "
                     f"base: {_id(call.get('effective_base'))} | "
                     f"prior: {NA if previous_commit is None else _id(previous_commit)} | "
                     f"reviewed tree: {_id(call.get('reviewed_tree'))}" + (" | before the first run" if call.get("stage") == "before_first_run" else ""))
        lines.append(f"  Review RockFlow source SHA-256: {_safe(call.get('source_sha256', ABSENT), '[0-9a-f]{64}')}")
        if call.get("adapter_verdict") in ("pass", "block"):
            lines.append(f"  Adapter reply verdict: {call['adapter_verdict']}")
        scopes = {diff.get("scope") for diff in call.get("diffs") or ()}
        shown = " and ".join(scope for scope in (EFFECTIVE_DIFF, PRIOR_DIFF) if scope in scopes)
        lines.append("  Diff ranges: " + ((shown or "neither") if "diffs" in call else NOT_RETAINED))
        for diff in call.get("diffs") or ():
            scope = _fixed(diff.get("scope"), (EFFECTIVE_DIFF, PRIOR_DIFF, "correction"))
            partial = " (partial)" if diff.get("partial") is True else ""
            lines.append(f"  {scope} from {_id(diff.get('start'))}{partial} | {_integer(diff.get('files'))} files, "
                         f"+{_integer(diff.get('added'))} / -{_integer(diff.get('removed'))} lines")
        for name in ("prompt", "payload"):
            digest = call.get(f"{name}_sha256", ABSENT)
            lines.append(f"  {name} SHA-256: {_safe(digest, '[0-9a-f]{64}')}")

    requested = run.get("requested_check_ids") or {}
    missing_ids = None if "runtime_identity" in run else ABSENT
    no_plan = "runtime_identity" in run and not run.get("plan") and not requested
    lines.append("")
    for key, label in (("plan", "Checks requested in latest plan"), ("selected", "Checks selected for candidate"),
                       ("baseline", "Checks selected for baseline")):
        lines.append(f"{label}: {NA if no_plan else _check_ids(requested.get(key, missing_ids))}")
    lines.append("Check results")
    check_lines = [_check_line("Baseline", row) for row in (run.get("baseline_checks") or {}).values()]
    for attempt in run.get("attempts", []):
        number = _integer(attempt.get("number"), 1)
        check_lines.extend(_check_line(f"Candidate attempt {number}", row) for row in attempt.get("checks", []))
        for comparison in (attempt.get("proof") or {}).get("comparisons", []):
            check_lines.append(_check_line(f"Baseline comparison, attempt {number}", comparison["baseline_with_tests"]))
            check_lines.append(_check_line(f"Candidate comparison, attempt {number}", comparison["candidate"]))
    lines.extend(check_lines or ["None recorded." if "requested_check_ids" in run or "runtime_identity" in run else NOT_RETAINED])
    return "\n".join(lines) + "\n"
