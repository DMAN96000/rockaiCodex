import base64
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from rockflow import attachments
from rockflow.core import Stop, TemporaryFailure
from rockflow.model import json_object, load_model, model_object
from rockflow.subprocess_adapter import SubprocessModel

from synthetic_png import png

PNG = png(text="PRIVATE_FIXTURE_MARKER")


class SubprocessAdapterTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.config = self.root / "runner config.json"
        self.trace = self.root / "fake.trace"
        self.runner = self.root / "runner; literal.py"
        shutil.copyfile(Path(__file__).parent / "fixtures/fake_runner.py", self.runner)
        self.options = {
            "interpreter": sys.executable, "runner": str(self.runner), "config_path": str(self.config),
            "models": {"plan": "planner", "implement": "implementer", "review": "reviewer", "weekly": "weekly"},
        }

    def model(self, mode, scenario=None, **options):
        self.config.write_text(json.dumps({"mode": mode, "record": str(self.trace), **(scenario or {})}))
        return load_model("rockflow.subprocess_adapter:SubprocessModel", {**self.options, **options})

    def assert_clean(self):
        trace = json.loads(self.trace.read_text())
        for key in ("request", "response", "context_file"):
            self.assertFalse(Path(trace[key]).exists())
            self.assertFalse(Path(trace[key]).parent.exists())
        return trace

    def test_success_literal_paths_and_fresh_role_routing(self):
        model = self.model("ok")
        self.assertEqual(json_object(model.complete("plan", "instructions", {"observations": [1]})), {"ok": True})
        first = self.assert_clean()
        self.assertEqual(first["label"], "planner")
        self.assertEqual(first["context"], {"role": "plan", "context": {"observations": [1]}})
        model.complete("review", "independent instructions", {"diff": "+a", "checks": [{"code": 0}]})
        second = self.assert_clean()
        self.assertEqual(second["context"]["context"], {"diff": "+a", "checks": [{"code": 0}]})
        self.assertEqual(second["label"], "reviewer")
        self.assertNotEqual(first["request"], second["request"])
        self.assertEqual(model.last_call["category"], "ok")
        self.assertEqual(model.last_call["call_count"], 2)
        self.assertGreaterEqual(model.last_call["elapsed_seconds"], 0)

    def test_analysis_defaults_to_plan_model_and_can_be_overridden(self):
        model = self.model("ok")
        model.complete("analysis", "inspect", {})
        self.assertEqual(self.assert_clean()["label"], "planner")
        options = {**self.options["models"], "analysis": "analyst"}
        model = self.model("ok", models=options)
        model.complete("analysis", "inspect", {})
        self.assertEqual(self.assert_clean()["label"], "analyst")

    def test_selected_model_sends_its_deployment_for_every_role_and_its_api_type(self):
        model = self.model("ok")
        bound = model.for_model({"name": "Birch", "api_type": "dialogue-v2", "deployment": "birch-std-r4"})
        self.assertEqual(bound.label, "Birch via subprocess model runner")
        for role in ("intake", "analysis", "plan", "implement", "review"):
            bound.complete(role, "instructions", {"observations": []})
            trace = self.assert_clean()
            self.assertEqual((trace["label"], trace["api_type"]), ("birch-std-r4", "dialogue-v2"), role)
        model.complete("plan", "instructions", {})
        trace = self.assert_clean()
        self.assertEqual(trace["label"], "planner")  # The project's adapter is unchanged.
        self.assertNotIn("api_type", trace)  # Existing runner requests keep their fields.
        self.assertEqual(model.label, "subprocess model runner")

    def test_guidance_reaches_the_runner_in_the_prompt_and_the_context_file_is_unchanged(self):
        from rockflow import subprocess_adapter
        from rockflow.guidance import analysis_suffix
        from rockflow.engine import RELEASE, SOURCE_MAP
        from rockflow.model import COMMON, ROLES
        real, sent = subprocess_adapter.capture, []

        def spy(argv, *args, **kwargs):  # Read what the runner is given, before the adapter removes its files.
            request = json.loads(Path(argv[argv.index("--request") + 1]).read_text(encoding="utf-8"))
            sent.append((request["prompt"], Path(request["main_file"]).read_bytes()))
            return real(argv, *args, **kwargs)

        plain = COMMON + "\n\n" + ROLES["analysis"] + SOURCE_MAP + RELEASE
        context = {"request": "Review the method.", "observations": []}
        model = self.model("ok")
        with patch.object(subprocess_adapter, "capture", spy):
            model.complete("analysis", plain, context)
            model.complete("analysis", plain + analysis_suffix(["methodology-review"]), context)
        (plain_prompt, plain_file), (guided_prompt, guided_file) = sent
        tail = "\n\nRole: analysis\nRead the JSON context in the main file."
        self.assertEqual(plain_prompt, plain + tail)
        self.assertEqual(guided_prompt, plain + analysis_suffix(["methodology-review"]) + tail)
        self.assertIn("Methodology review.", guided_prompt)
        self.assertEqual(plain_file, guided_file)
        self.assertEqual(self.assert_clean()["context"], {"role": "analysis", "context": context})
        self.assertEqual(model.last_call["category"], "ok")

    def test_intake_defaults_to_plan_model_and_can_be_overridden(self):
        for overrides, expected in (({}, "planner"), ({"intake": "router"}, "router")):
            model = self.model("ok", models={**self.options["models"], **overrides})
            model.complete("intake", "route", {"message": "Assess my project"})
            self.assertEqual(self.assert_clean()["label"], expected)

    def test_configurable_flags_and_field_mapping(self):
        model = self.model(
            "ok", {"response_text_key": "answer"},
            request_argument="--input-file", response_argument="--output-file",
            request_fields={"model_label": "deployment"}, response_fields={"text": "answer"},
        )
        self.assertEqual(json_object(model.complete("implement", "instructions", {})), {"ok": True})
        self.assertEqual(self.assert_clean()["label"], "implementer")

    def test_partial_or_invalid_envelopes_fail_closed(self):
        cases = {
            "incomplete": ("complete output", "incomplete"),
            "missing": ("is missing", "response"), "empty": ("is empty", "response"),
            "malformed": ("malformed", "response"), "runner_failure": ("reported failure", "runner_failure"),
            "process_failure": ("exit 7", "process"),
            "wrong_types": ("reported failure", "runner_failure"), "empty_text": ("non-text", "response"),
        }
        for mode, (message, category) in cases.items():
            with self.subTest(mode=mode):
                model = self.model(mode)
                with self.assertRaisesRegex(Stop, message):
                    model.complete("plan", "instructions", {})
                self.assertEqual(model.last_call["category"], category)
                self.assert_clean()

    def test_whole_fence_only_and_strict_inner_json(self):
        self.assertEqual(json_object(self.model("fenced").complete("plan", "instructions", {})), {"ok": True})
        for mode, message in (("inline", "valid JSON"), ("duplicate", "duplicate JSON keys")):
            with self.subTest(mode=mode), self.assertRaisesRegex(Stop, message):
                json_object(self.model(mode).complete("plan", "instructions", {}))

    def test_rate_limits_and_sanitized_environment_injection(self):
        def provider():
            return {**os.environ, "FAKE_RUNNER_SECRET": "never-report-this-token"}

        for mode in ("rate", "rate_process", "rate_qualified", "rate_without_response", "process_failure"):
            with self.subTest(mode=mode):
                with patch.object(SubprocessModel, "_provider", return_value=provider):
                    model = self.model(mode, environment_provider="fake:provider")
                with self.assertRaisesRegex(Stop, "rate limit" if "rate" in mode else "exited") as error:
                    model.complete("weekly", "private system prompt", {"secret_source": "private context"})
                self.assertEqual("HTTP 429" in str(error.exception), mode in ("rate", "rate_without_response"))
                combined = str(error.exception) + repr(model.last_call)
                for secret in ("never-report-this-token", "private system prompt", "private context"):
                    self.assertNotIn(secret, combined)
                self.assertEqual(model.last_call["model_label"], "weekly")
                self.assert_clean()

    def test_role_limits_provider_usage_retry_time_and_quota(self):
        model = self.model("provider_meta", {"fields": {"usage": {"prompt_tokens": 11, "completion_tokens": 9}}},
                           max_output_tokens={"implement": 12345})
        model.complete("implement", "edit", {})
        self.assertEqual(self.assert_clean()["max_output_tokens"], 12345)
        self.assertEqual(model.last_call["usage"], {"input_tokens": 11, "output_tokens": 9})
        model.complete("plan", "plan", {})
        self.assertNotIn("max_output_tokens", self.assert_clean())
        for fields, category in [
            ({"success": False, "status_code": 429, "retry_after": 120}, "rate_limit"),
            ({"success": False, "error": {"code": "rate_limit_exceeded"}, "retry_after": 30}, "rate_limit"),
            ({"success": False, "status_code": 429, "error": {"code": "insufficient_quota"}}, "quota_exhausted"),
            ({"success": False, "error": {"code": "context_length_exceeded"}}, "context_limit"),
            ({"finish_reason": "length", "text": "secret partial content"}, "output_limit"),
        ]:
            model = self.model("provider_meta", {"fields": fields})
            with self.assertRaises(Stop) as caught:
                model.complete("plan", "plan", {})
            self.assertEqual(caught.exception.category, category)
            if category == "rate_limit":
                self.assertIn("retry_at", model.last_call)
            if category == "output_limit":
                self.assertEqual(model.last_call["response"]["characters"], len(fields["text"]))
            self.assertNotIn("secret partial content", str(model.last_call))
            self.assertNotIn("usage", model.last_call)

    def failure(self, mode, options=None, **settings):
        """(message, category, what the adapter recorded) of one failed call. Nothing private is in any of it."""
        model = self.model(mode, dict({"stderr": "/private/place/token-3f9a"}, **(options or {})), **settings)
        with self.assertRaises(Stop) as caught:
            model.complete("plan", "private prompt", {"text": "private context"})
        shown = str(caught.exception) + json.dumps(model.last_call)
        for private in ("token-3f9a", "/private", "private-fixture-value", "private prompt", "private context", "private provider"):
            self.assertNotIn(private, shown)
        return str(caught.exception), caught.exception.category, model.last_call

    def test_a_failed_runner_says_what_state_its_response_file_was_in(self):
        for mode, state, words in (("missing", "missing", "no response file"), ("empty", "empty", "empty response file"),
                                   ("malformed", "malformed", "malformed response file"),
                                   ("oversized", "too_large", "response file over its limit")):
            with self.subTest(mode=mode):
                message, category, call = self.failure(mode, {"exit": 1}, max_response_bytes=500)
                self.assertEqual((category, call["response_state"], call["exit_code"]), ("process", state, 1))
                self.assertIn(words, message)
                self.assertIn("Cause unknown", message)  # The state of a file is not a cause.
                self.assertNotIn("usage", call)  # Not reported is never recorded as zero.

    def test_a_provider_error_rockflow_cannot_name_is_reported_as_present_and_unrecognized(self):
        fields = {"success": False, "error": {"code": "private provider code", "message": "private provider text"}}
        message, category, call = self.failure("provider_meta", {"exit": 1, "fields": fields})
        self.assertEqual((category, call["response_state"], call["provider_error"]), ("process", "readable", "unrecognized"))
        self.assertIn("a provider error RockFlow does not recognize", message)
        for fields, expected in (({"success": False}, "absent"),
                                 ({"success": False, "error": {"code": "context_length_exceeded"}}, "recognized")):
            self.assertEqual(self.failure("provider_meta", {"exit": 1, "fields": fields})[2]["provider_error"], expected)

    def test_a_failure_records_what_was_sent_in_numbers(self):
        call = self.failure("empty", {"exit": 1}, max_output_tokens={"plan": 4096})[2]
        self.assertEqual(call["max_output_tokens"], 4096)
        self.assertGreater(call["context_bytes"], len("private context"))
        self.assertGreater(call["request_bytes"], call["context_bytes"])
        self.assertNotIn("max_output_tokens", self.failure("empty", {"exit": 1})[2])  # None was set, so none is claimed.

    def test_each_reported_cause_keeps_its_own_category(self):
        for status, code, category in ((401, None, "process"), (403, None, "process"), (429, None, "rate_limit"),
                                       (503, None, "provider_unavailable"), (504, None, "provider_unavailable"),
                                       (400, "context_length_exceeded", "context_limit")):
            with self.subTest(status=status):
                fields = {"success": False, "status_code": status, **({"error": {"code": code}} if code else {})}
                model = self.model("provider_meta", {"exit": 1, "fields": fields, "stderr": "Scanned 429 records"})
                with self.assertRaises(Stop):
                    model.complete("plan", "p", {})
                self.assertEqual((model.last_call["category"], model.last_call["status_code"]), (category, status))

    def test_a_number_on_the_console_is_not_a_rate_limit_and_words_there_are_weak_evidence(self):
        for text, category, report in (("Scanned 429 records", "process", None), ("HTTP 429", "rate_limit", "http_429"),
                                       ("HTTPError: 429 Client Error: Too Many Requests", "rate_limit", "http_429"),
                                       ("sdk.RateLimitError", "rate_limit", "named_error"),
                                       ("rate limit reached", "rate_limit", "console_text")):
            with self.subTest(text=text):
                _, found, call = self.failure("process_failure", {"exit": 1, "stderr": text})
                self.assertEqual((found, call.get("rate_limit_report")), (category, report))

    def test_words_on_the_console_do_not_replace_an_error_the_runner_did_report(self):
        fields = {"success": False, "error": {"code": "SomethingUnlisted"}}
        _, category, call = self.failure("provider_meta", {"exit": 1, "fields": fields, "stderr": "client-side rate limiting on"})
        self.assertEqual((category, call["provider_error"]), ("process", "unrecognized"))
        _, category, call = self.failure("provider_meta", {"exit": 1, "fields": fields, "stderr": "sdk.RateLimitError: Error code: 429"})
        self.assertEqual((category, call["provider_error"]), ("process", "unrecognized"))  # It named a cause of its own.
        for text, report in (("sdk.RateLimitError: Error code: 429", "named_error"), ("HTTP/1.1 429 Too Many Requests", "http_429")):
            found = self.failure("provider_meta", {"exit": 1, "fields": {"success": False, "error": "Request failed"}, "stderr": text})
            self.assertEqual((found[1], found[2]["rate_limit_report"]), ("rate_limit", report))

    def test_a_provider_error_is_named_by_its_code_or_else_by_its_type(self):
        for error, words in (
                ({"code": "content_filter"}, "content filter"), ({"code": "model_not_found"}, "not found"),
                ({"code": "DeploymentNotFound"}, "not found"), ({"type": "request_too_large"}, "too large"),
                ({"code": "unsupported_parameter"}, "does not accept"), ({"type": "authentication_error"}, "authentication failed"),
                ({"code": "", "type": "permission_error"}, "permission denied")):
            with self.subTest(error):
                message, _, call = self.failure("provider_meta", {"exit": 1, "fields": {"success": False, "error": error}})
                self.assertIn(words, message)
                self.assertNotIn("Cause unknown", message)
                self.assertEqual(call["provider_error"], "recognized")
        for error in ({"type": "invalid_request_error"}, {"code": "made_up_code", "type": "authentication_error"}):
            with self.subTest(error):  # Too general to be a cause; and a code that is not known is not explained by its type.
                message, _, call = self.failure("provider_meta", {"exit": 1, "fields": {"success": False, "error": error}})
                self.assertIn("Cause unknown", message)
                self.assertEqual(call["provider_error"], "unrecognized")

    def test_a_named_overload_is_said_and_still_tried_again(self):
        fields = {"success": False, "status_code": 529, "error": {"type": "overloaded_error"}}
        model = self.model("provider_meta", {"exit": 1, "fields": fields})
        with self.assertRaises(TemporaryFailure) as caught:
            model.complete("plan", "instructions", {})
        self.assertIn("overloaded", str(caught.exception))
        message, category, _ = self.failure("provider_meta", {"exit": 1, "fields": dict(fields, status_code=None)})
        self.assertEqual(category, "process")  # Without a status nothing says that the same request may be sent again.
        self.assertIn("overloaded", message)

    def test_a_reply_the_provider_ended_or_left_empty_says_why(self):
        for fields, words in (
                ({"complete": False, "finish_reason": "content_filter"}, "content filter"),
                ({"complete": False, "finish_reason": "refusal"}, "declined"),
                ({"text": "", "finish_reason": "content_filter"}, "content filter"),
                ({"text": "", "finish_reason": "stop", "usage": {"output_tokens": 900}}, "900 output tokens")):
            with self.subTest(fields):
                self.assertIn(words, self.failure("provider_meta", {"fields": fields})[0])

    def test_a_plain_request_id_is_kept_and_anything_else_is_not(self):
        failed = {"success": False, "status_code": 501}
        message, _, call = self.failure("provider_meta", {"exit": 1, "fields": dict(failed, request_id="req_0123456789abcdef")})
        self.assertIn("request id req_0123456789abcdef", message)
        for other in ("short", "has a space in it", "x" * 101, 12345678, "https://host.example/12345678"):
            with self.subTest(other):
                message, _, call = self.failure("provider_meta", {"exit": 1, "fields": dict(failed, request_id=other)})
                self.assertNotIn("request_id", call)
                self.assertNotIn("request id", message)

    def test_limits_a_runner_reports_are_kept_as_plain_numbers_only(self):
        for given, kept in (({"requests_remaining": 3, "reset_seconds": 20, "account": "private"}, {"requests_remaining": 3, "reset_seconds": 20}),
                            ({"requests_remaining": 3}, None), ({"tokens_remaining": "9", "reset_seconds": 5}, None), ("9", None)):
            with self.subTest(given):
                model = self.model("provider_meta", {"fields": {"text": "{}", "limits": given}})
                model.complete("plan", "instructions", {})
                self.assertEqual(model.last_call.get("reported_limits"), kept)

    def test_a_crash_names_common_error_classes_and_never_a_message(self):
        trace = ("Traceback (most recent call last):\n  File \"private_place.py\", line 1\nConnectionError: private-host.example\n\n"
                 "During handling\nsdk.errors.APIConnectionError: secret text\nPrivateNamedError: more\nhttplib.ReadTimeout\nTimeoutError\n")
        message, category, call = self.failure("process_failure", {"exit": 1, "stderr": trace})
        self.assertEqual((category, call["error_classes"]), ("process", ["ConnectionError", "APIConnectionError", "ReadTimeout"]))
        self.assertIn("ConnectionError, APIConnectionError, ReadTimeout", message)
        for private in ("private", "secret", "sdk", "PrivateNamed"):
            self.assertNotIn(private, message + json.dumps(call.get("error_classes")))

    def test_console_numbers_do_not_establish_a_provider_status_or_cause(self):
        model = self.model("process_failure", {"exit": 1, "stderr": "Scanned 429 records. Check credentials."})
        with self.assertRaises(Stop) as caught:
            model.complete("intake", "private prompt", {})
        self.assertIn("exit 1", str(caught.exception))
        self.assertIn("Cause unknown", str(caught.exception))
        for unsupported in ("HTTP", "rate limit", "credentials", "auth"):
            self.assertNotIn(unsupported, str(caught.exception))

    def test_provider_resolves_without_shell_setup(self):
        hook = self.root / "private_pilot_env.py"
        hook.write_text("def environment():\n    return {'PILOT_ENV': 'loaded'}\n")
        for reference in (hook.stem, str(hook)):
            with self.subTest(reference=reference):
                model = self.model("needs_provider", environment_provider=reference + ":environment")
                self.assertEqual(json_object(model.complete("review", "review", {})), {"ok": True})

    def test_automatic_capacity_and_explicit_scalar(self):
        long_review = '{"ok":true}' + ' ' * 240000
        model = self.model("provider_meta", {"fields": {"text": long_review}})
        reply = model.complete("review", "review", {})
        self.assertEqual(model_object(reply, max_chars=model.response_limit), {"ok": True})
        self.assertNotIn("max_output_tokens", self.assert_clean())
        model = self.model("ok", max_output_tokens=64000)
        model.complete("review", "review", {})
        self.assertEqual(self.assert_clean()["max_output_tokens"], 64000)

    def test_timeout_cleans_up(self):
        model = self.model("timeout", timeout=1)
        with self.assertRaisesRegex(Stop, "timed out"):
            model.complete("plan", "instructions", {})
        self.assertEqual(model.last_call["category"], "timeout")
        self.assert_clean()

    def test_invalid_options_missing_executable_and_unknown_role(self):
        self.model("ok")
        for options in (
            {"interpreter": str(self.root / "missing")},
            {"models": {"plan": "planner"}},
            {"request_argument": "--request;anything"},
            {"request_fields": {"prompt": "model_label"}},
        ):
            with self.subTest(options=options), self.assertRaises(Stop):
                SubprocessModel({**self.options, **options})
        model = self.model("ok")
        with self.assertRaisesRegex(Stop, "mapped for this role"):
            model.complete("unknown", "instructions", {})
        self.assertEqual(model.last_call["category"], "routing")
        self.assertFalse(self.trace.exists())
        vanished = self.root / "interpreter"
        shutil.copyfile(sys.executable, vanished)
        vanished.chmod(0o700)
        model = self.model("ok", interpreter=str(vanished))
        vanished.unlink()
        with self.assertRaisesRegex(Stop, "could not be handled"):
            model.complete("plan", "instructions", {})
        self.assertEqual(model.last_call["category"], "process")

    # ------------------------------------------------------------------ one PNG screenshot
    def spy(self, sent):
        """Read what the runner is given, before the adapter removes its files."""
        from rockflow import subprocess_adapter
        real = subprocess_adapter.capture

        def capture(argv, cwd, *args, **kwargs):
            request = Path(argv[argv.index("--request") + 1])
            sent.append((json.loads(request.read_text(encoding="utf-8")), request.parent,
                         sorted(path.name for path in request.parent.iterdir())))
            return real(argv, cwd, *args, **kwargs)

        return patch.object(subprocess_adapter, "capture", capture)

    def test_a_png_is_staged_under_rockflows_own_name_and_described_to_the_runner(self):
        model = self.model("ok", png_attachments=True)
        self.assertEqual(model.complete("analysis", "instructions", {"request": "What is shown?"}, attachments=[PNG]),
                         '{"ok":true}')
        trace = self.assert_clean()
        directory = Path(trace["request"]).parent
        staged = directory / "attachment-1.png"
        self.assertEqual(trace["attachments"], [{"path": str(staged), "mime_type": "image/png"}])
        [seen] = trace["attachment_files"]
        self.assertEqual(base64.b64decode(seen["base64"]), PNG)  # The exact bytes, read by the runner itself.
        self.assertEqual((seen["name"], seen["mode"], seen["size"]), ("attachment-1.png", 0o600, len(PNG)))
        self.assertFalse(staged.exists())
        self.assertEqual(model.last_call["category"], "ok")
        self.assertEqual(model.last_call["attachments"], 1)

    def test_the_staged_png_is_removed_after_every_kind_of_failure(self):
        for mode, options, category in (("process_failure", {}, "process"), ("runner_failure", {}, "runner_failure"),
                                        ("malformed", {}, "response"), ("timeout", {"timeout": 1}, "timeout")):
            with self.subTest(mode=mode):
                if self.trace.exists():
                    self.trace.unlink()
                model = self.model(mode, png_attachments=True, **options)
                with self.assertRaises(Stop):
                    model.complete("analysis", "instructions", {}, attachments=[PNG])
                trace = self.assert_clean()
                self.assertEqual(trace["attachment_files"][0]["size"], len(PNG))  # It was there for the runner.
                self.assertEqual(model.last_call["category"], category)
                self.assertFalse(list(Path(tempfile.gettempdir()).glob("rockflow-runner-*/attachment-1.png")))

    def test_an_attachment_that_cannot_be_sent_is_refused_before_any_file_or_process_exists(self):
        from rockflow import subprocess_adapter
        cases = (
            ({}, [PNG], attachments.UNSUPPORTED),
            ({"png_attachments": False}, [PNG], attachments.UNSUPPORTED),
            ({"png_attachments": True}, [PNG, PNG], attachments.ONLY_ONE),
            ({"png_attachments": True}, [b"PRIVATE_FIXTURE_MARKER not an image"], attachments.NOT_PNG),
            ({"png_attachments": True}, [PNG[:-4]], attachments.DAMAGED),
            ({"png_attachments": True}, [png(size=attachments.MAX_BYTES + 1)], attachments.TOO_LARGE),
            ({"png_attachments": True}, [png(declared=(8000, 8000))], attachments.TOO_MANY_PIXELS),
            ({"png_attachments": True}, ["attachment-1.png"], attachments.NOT_PNG),
        )
        for options, images, message in cases:
            with self.subTest(message=message, options=options):
                model = self.model("ok", **options)
                with patch.object(subprocess_adapter, "capture", side_effect=AssertionError("a process was started")), \
                        patch.object(subprocess_adapter.tempfile, "TemporaryDirectory",
                                     side_effect=AssertionError("a directory was created")), \
                        self.assertRaises(Stop) as caught:
                    model.complete("analysis", "instructions", {}, attachments=images)
                self.assertEqual((str(caught.exception), caught.exception.category), (message, "attachment"))
                self.assertEqual(model.last_call["category"], "attachment")
                self.assertFalse(self.trace.exists())

    def test_a_request_without_a_screenshot_is_sent_exactly_as_before(self):
        sent = []
        with self.spy(sent):
            self.model("ok").complete("analysis", "instructions", {"request": "Assess saves"})
            self.model("ok", png_attachments=True).complete("analysis", "instructions", {"request": "Assess saves"})
            self.model("ok", png_attachments=True).complete("analysis", "instructions", {"request": "Assess saves"},
                                                              attachments=())
        requests = [json.loads(json.dumps(request).replace(str(directory), "<request directory>"))
                    for request, directory, _ in sent]
        self.assertEqual(requests[0], requests[1])
        self.assertEqual(requests[0], requests[2])
        self.assertEqual(requests[0]["attachments"], [])
        for _, _, names in sent:
            self.assertEqual(names, ["context.json", "request.json", "response.json"])
        self.assertNotIn("attachments", self.model("ok").last_call or {})

    def test_the_attachments_field_can_be_renamed_like_any_request_field(self):
        sent = []
        model = self.model("ok", png_attachments=True, request_fields={"attachments": "images"})
        with self.spy(sent):
            model.complete("analysis", "instructions", {}, attachments=[PNG])
        [(request, directory, names)] = sent
        self.assertNotIn("attachments", request)
        self.assertEqual(request["images"], [{"path": str(directory / "attachment-1.png"), "mime_type": "image/png"}])
        self.assertEqual(names, ["attachment-1.png", "context.json", "request.json", "response.json"])

    def test_a_reply_that_repeats_the_staged_path_is_returned_without_it(self):
        # A runner can hand the path it was given to its model, and the model can repeat it in what it writes.
        reply = {"summary": "See {staged} and file://{staged} here.", "evidence": ["{staged}"]}
        model = self.model("scripted", {"replies": {"analysis": reply}}, png_attachments=True)
        text = model.complete("analysis", "instructions", {}, attachments=[PNG])
        directory = Path(self.assert_clean()["request"]).parent
        for secret in (str(directory), directory.name, "rockflow-runner-", "attachment-1"):
            self.assertNotIn(secret, text)
        gone = attachments.PATH_REMOVED
        self.assertEqual(json.loads(text), {"summary": f"See {gone} and {gone} here.", "evidence": [gone]})
        # The runner works in the request directory, so its model can name the staged file from there.
        reply = {"summary": "See ./attachment-1.png here.", "evidence": ["./attachment-1.png", "attachment-1.png"]}
        model = self.model("scripted", {"replies": {"analysis": reply}}, png_attachments=True)
        text = model.complete("analysis", "instructions", {}, attachments=[PNG])
        self.assertEqual(json.loads(text), {"summary": f"See {gone} here.", "evidence": [gone, gone]})
        # A long reply with no space in it is read once: the call returns at once.
        model = self.model("scripted", {"replies": {"analysis": {"summary": "x" * 150000}}}, png_attachments=True)
        started = time.monotonic()
        self.assertEqual(json.loads(model.complete("analysis", "instructions", {}, attachments=[PNG])),
                         {"summary": "x" * 150000})
        self.assertLess(time.monotonic() - started, 5)
        # A request without a screenshot is returned exactly as the runner wrote it.
        plain = {"summary": "The folder rockflow-runner-notes/attachment-1.png is tracked, and so is ./attachment-1.png."}
        model = self.model("scripted", {"replies": {"analysis": plain}}, png_attachments=True)
        self.assertEqual(model.complete("analysis", "instructions", {}), json.dumps(plain))

    def test_nothing_of_the_image_stays_on_the_adapter_or_in_its_call_record(self):
        model = self.model("ok", png_attachments=True)
        bound = model.for_model({"name": "Birch", "api_type": "messages", "deployment": "birch-std-r4"})
        for adapter in (model, bound):
            adapter.complete("analysis", "instructions", {}, attachments=[PNG])
            directory = str(Path(self.assert_clean()["request"]).parent)
            held = json.dumps(adapter.last_call) + repr({key: value for key, value in vars(adapter).items()
                                                         if key != "last_call"})
            for secret in ("PRIVATE_FIXTURE_MARKER", directory, "attachment-1", "rockflow-runner-"):
                self.assertNotIn(secret, held)
            self.assertFalse([key for key, value in vars(adapter).items()
                              if isinstance(value, (bytes, bytearray, memoryview))])
        # A later call on the same adapter carries nothing over.
        sent = []
        with self.spy(sent):
            model.complete("analysis", "instructions", {})
        self.assertEqual(sent[0][0]["attachments"], [])
        self.assertNotIn("attachments", model.last_call)

    def test_configured_and_inner_limits(self):
        for opt, message in (("max_context_bytes", "context"), ("max_request_bytes", "combined")):
            with self.subTest(opt=opt):
                model = self.model("ok", **{opt: 30})
                with self.assertRaisesRegex(Stop, message):
                    model.complete("plan", "long instructions" * 20, {"é": "é" * 100})
                self.assertFalse(self.trace.exists())
        for mode, options in (("oversized", {"max_response_bytes": 200000}), ("ok", {"max_response_bytes": 20})):
            with self.subTest(mode=mode), self.assertRaisesRegex(Stop, "limit"):
                self.model(mode, **options).complete("plan", "instructions", {})
            self.assert_clean()


    # config_path is optional. Supplied, it is validated and sent exactly as before; left out, the runner is sent no
    # config_path field at all, under its own name or a configured replacement.
    MINIMAL = ("import json, sys\n"
               "request = json.load(open(sys.argv[2], encoding='utf-8'))\n"
               "assert 'config_path' not in request and 'settings' not in request, sorted(request)\n"
               "json.dump({'success': True, 'complete': True, 'text': '{\"ok\": true}'}, open(sys.argv[4], 'w'))\n")

    def test_without_a_runner_config_no_config_path_is_sent(self):
        minimal = self.root / "minimal runner.py"
        minimal.write_text(self.MINIMAL, encoding="utf-8")
        configured = self.model("ok")
        unconfigured = {key: value for key, value in self.options.items() if key != "config_path"}
        sent = []
        with self.spy(sent):
            configured.complete("analysis", "instructions", {"request": "Assess saves"})
            for fields in ({}, {"request_fields": {"config_path": "settings"}}):
                model = load_model("rockflow.subprocess_adapter:SubprocessModel",
                                   {**unconfigured, "runner": str(minimal), **fields})
                self.assertIsNone(model.config)
                self.assertEqual(json_object(model.complete("analysis", "instructions", {"request": "Assess saves"})),
                                 {"ok": True})
                self.assertEqual(model.last_call["category"], "ok")
        (with_config, _, _), (without, directory, names), (renamed, _, _) = sent
        self.assertEqual(with_config["config_path"], str(self.config.resolve()))
        self.assertEqual(set(with_config) - set(without), {"config_path"})
        self.assertEqual(set(without), {"model_label", "prompt", "main_file", "attachments"})
        self.assertEqual(set(renamed), set(without))
        self.assertEqual((without["model_label"], without["main_file"], without["attachments"]),
                         ("planner", str(directory / "context.json"), []))
        self.assertEqual(without["prompt"], with_config["prompt"])
        self.assertEqual(names, ["context.json", "request.json", "response.json"])

    def test_a_supplied_runner_config_is_still_checked(self):
        for value in ("", "relative.json", str(self.root / "missing.json")):
            with self.subTest(value=value), self.assertRaises(Stop):
                load_model("rockflow.subprocess_adapter:SubprocessModel", {**self.options, "config_path": value})
