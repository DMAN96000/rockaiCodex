import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from rockflow.core import Stop
from rockflow.model import json_object, load_model
from rockflow.subprocess_adapter import SubprocessModel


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
            "process_failure": ("exited with code 7", "process"),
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

        for mode in ("rate", "rate_process", "rate_without_response", "process_failure"):
            with self.subTest(mode=mode):
                with patch.object(SubprocessModel, "_provider", return_value=provider):
                    model = self.model(mode, environment_provider="fake:provider")
                with self.assertRaisesRegex(Stop, "429" if "rate" in mode else "exited") as error:
                    model.complete("weekly", "private system prompt", {"secret_source": "private context"})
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
        self.assertEqual(self.assert_clean()["max_output_tokens"], 8000)
        for fields, category in [
            ({"success": False, "status_code": 429, "retry_after": 120}, "rate_limit"),
            ({"success": False, "error": {"code": "rate_limit_exceeded"}, "retry_after": 30}, "rate_limit"),
            ({"success": False, "status_code": 429, "error": {"code": "insufficient_quota"}}, "quota_exhausted"),
            ({"finish_reason": "length", "text": "secret partial content"}, "likely_truncation"),
        ]:
            model = self.model("provider_meta", {"fields": fields})
            with self.assertRaises(Stop) as caught:
                model.complete("plan", "plan", {})
            self.assertEqual(caught.exception.category, category)
            if category == "rate_limit":
                self.assertIn("retry_at", model.last_call)
            if category == "likely_truncation":
                self.assertEqual(model.last_call["response"]["characters"], len(fields["text"]))
            self.assertNotIn("secret partial content", str(model.last_call))
            self.assertNotIn("usage", model.last_call)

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

    def test_configured_and_inner_limits(self):
        for opt, message in (("max_context_bytes", "context"), ("max_request_bytes", "combined")):
            with self.subTest(opt=opt):
                model = self.model("ok", **{opt: 30})
                with self.assertRaisesRegex(Stop, message):
                    model.complete("plan", "long instructions" * 20, {"é": "é" * 100})
                self.assertFalse(self.trace.exists())
        for mode, options in (("oversized", {}), ("ok", {"max_response_bytes": 20})):
            with self.subTest(mode=mode), self.assertRaisesRegex(Stop, "limit"):
                self.model(mode, **options).complete("plan", "instructions", {})
            self.assert_clean()
