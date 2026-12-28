"""Model-response diagnostics: usage and finish reasons, unrecognized fields, and retries that cannot help.

Adapter tests use the fictional subprocess runner; engine tests use a scripted model on a real Git
project. No real model or private runner is involved.
"""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from rockflow.core import LocalRunner, Settings, Stop, TemporaryFailure
from rockflow.engine import Engine
from rockflow.git import GitRepo
from rockflow.model import finish_reason, load_model, usage_counts
from rockflow.troubleshooting import bundle
from rockflow.workspace import task_status

FIXTURES = Path(__file__).parent / "fixtures"
PLAN = json.dumps({"summary": "Raise the font size", "steps": ["Edit the stylesheet."], "paths": ["web/site.css"],
                   "checks": []})


class HelperTests(unittest.TestCase):
    def test_usage_shapes_are_normalized_or_described(self):
        for usage, counts in (
                ({"input_tokens": 5, "output_tokens": 2, "total_tokens": 7}, {"input_tokens": 5, "output_tokens": 2,
                                                                              "total_tokens": 7}),
                ({"prompt_tokens": 5, "completion_tokens": 2}, {"input_tokens": 5, "output_tokens": 2}),
                ({"inputTokens": 5, "outputTokens": 2, "totalTokens": 7}, {"input_tokens": 5, "output_tokens": 2,
                                                                          "total_tokens": 7}),
                ({"promptTokenCount": 5, "candidatesTokenCount": 2}, {"input_tokens": 5, "output_tokens": 2}),
                ('{"output_tokens": "12"}', {"output_tokens": 12}),
                ({"output_tokens": 12.0, "input_tokens": True}, {"output_tokens": 12})):
            with self.subTest(usage=usage):
                self.assertEqual(usage_counts(usage), (counts, None))
        self.assertEqual(usage_counts({"tokens": {"in": 3}, "cost": 0.1}), ({}, {"type": "dict", "keys": ["cost", "tokens"]}))
        self.assertEqual(usage_counts([3, 2]), ({}, {"type": "list"}))
        self.assertEqual(usage_counts("not json"), ({}, {"type": "str"}))
        self.assertEqual(usage_counts(None), ({}, None))

    def test_finish_reasons_are_compared_case_insensitively_and_odd_ones_reported(self):
        self.assertEqual(finish_reason("MAX_TOKENS"), ("max_tokens", None))
        self.assertEqual(finish_reason("End_Turn"), ("end_turn", None))
        self.assertEqual(finish_reason("SAFETY_HOLD"), (None, "SAFETY_HOLD"))
        self.assertEqual(finish_reason({"type": "length"}), (None, "<dict>"))
        self.assertEqual(finish_reason("a" * 80), (None, "<str>"))  # Long or unusual text is not copied.
        self.assertEqual(finish_reason(None), (None, None))


class AdapterTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.config = self.root / "runner.json"
        self.runner = self.root / "runner.py"
        shutil.copyfile(FIXTURES / "fake_runner.py", self.runner)

    def model(self, fields):
        self.config.write_text(json.dumps({"mode": "provider_meta", "fields": fields}))
        return load_model("rockflow.subprocess_adapter:SubprocessModel", {
            "interpreter": sys.executable, "runner": str(self.runner), "config_path": str(self.config),
            "models": {"plan": "planner", "implement": "implementer", "review": "reviewer", "weekly": "weekly"}})

    def test_normal_completion_records_usage_and_finish_reason(self):
        model = self.model({"finish_reason": "STOP", "usage": {"inputTokens": 40, "outputTokens": 9}})
        self.assertEqual(model.complete("plan", "plan", {}), '{"ok":true}')
        call = model.last_call
        self.assertEqual((call["category"], call["finish_reason"], call["usage"]),
                         ("ok", "stop", {"input_tokens": 40, "output_tokens": 9}))
        for field in ("unrecognized_fields", "usage_unrecognized", "finish_reason_unrecognized"):
            self.assertNotIn(field, call)

    def test_unrecognized_diagnostics_are_reported_by_name_not_value(self):
        model = self.model({"stop_reason": "end_turn", "token_usage": {"out": 9}, "usage": {"tokens": {"out": 9}},
                            "finish_reason": "SAFETY_HOLD"})
        model.complete("plan", "plan", {})
        call = model.last_call
        self.assertEqual(call["unrecognized_fields"], ["stop_reason", "token_usage"])
        self.assertEqual(call["usage_unrecognized"], {"type": "dict", "keys": ["tokens"]})
        self.assertEqual(call["finish_reason_unrecognized"], "SAFETY_HOLD")
        self.assertNotIn("usage", call)
        self.assertNotIn("end_turn", json.dumps(call))  # Field names only; their values are not copied.

    def test_explicit_output_limit_stops_with_its_cause(self):
        for reason in ("length", "MAX_TOKENS", "max_output_tokens"):
            with self.subTest(reason):
                model = self.model({"finish_reason": reason, "text": '{"partial": "secret'})
                with self.assertRaises(Stop) as caught:
                    model.complete("plan", "plan", {})
                self.assertEqual(caught.exception.category, "output_limit")
                self.assertIn("output token limit", str(caught.exception))
                self.assertIn("runner's own configuration", str(caught.exception))
                self.assertNotIn("secret", str(model.last_call))

    def test_incomplete_output_names_what_the_runner_did_or_did_not_report(self):
        cases = (({"complete": False}, "reported no finish_reason"),
                 ({"complete": False, "finish_reason": "PAUSED"}, "finish_reason PAUSED is not one RockFlow recognizes"))
        for fields, message in cases:
            with self.subTest(fields=fields):
                with self.assertRaisesRegex(Stop, message):
                    self.model(fields).complete("plan", "plan", {})


class ScriptedReplies:
    """Plans with scripted raw replies and transport metadata; other roles complete a stylesheet change."""
    label = "scripted diagnostics model"

    def __init__(self, plans):
        self.plans = list(plans)  # (reply or exception, last_call extras)
        self.plan_calls = []
        self.last_call = None

    def complete(self, role, system, context):
        self.last_call = {"role": role, "category": "ok"}
        if role in ("plan", "implement") and not context["observations"]:
            return {"inspect": {"reads": ["web/site.css"]}}
        if role == "plan":
            self.plan_calls.append(context.get("response_error", ""))
            reply, extras = self.plans.pop(0) if self.plans else (PLAN, {})
            self.last_call.update(extras)
            if isinstance(reply, Exception):
                raise reply
            return reply
        if role == "implement":
            return {"summary": "Raise the font size", "edits": [{"path": "web/site.css", "old": "14px", "new": "16px"}]}
        if role == "review":
            return {"verdict": "pass", "summary": "Only the stylesheet changed.", "findings": []}
        raise AssertionError(role)


class EngineTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        app = root / "app"
        (app / "web").mkdir(parents=True)
        (app / "web" / "site.css").write_text(".summary { font-size: 14px; }\n")
        repo = GitRepo(app)
        repo.init("main")
        repo.git("config", "user.name", "Diagnostics Test")
        repo.git("config", "user.email", "diagnostics@example.invalid")
        repo.git("add", ".")
        repo.git("commit", "-m", "Start")
        self.root = root

    def run_plan(self, plans, invalid_responses=5):
        model = ScriptedReplies(plans)
        settings = Settings.parse({"repo": "app", "storage": "runs", "base": "main", "ask_about_tests": False, "write": ["*"], "corrections": 0,
                                   "checks": [], "budgets": {"invalid_responses": invalid_responses}}, self.root)
        state = Engine(settings, model, LocalRunner()).change("Make the order summary easier to scan")
        return state, model

    def test_runner_failures_reach_studio_and_details_with_only_safe_evidence(self):
        marker = "SENSITIVE_FIXTURE_MARKER"
        config = self.root / "runner.json"
        adapter = "rockflow.subprocess_adapter:SubprocessModel"
        options = {"interpreter": sys.executable, "runner": str((FIXTURES / "fake_runner.py").resolve()),
                   "config_path": str(config), "timeout": 1,
                   "models": dict.fromkeys(("plan", "implement", "review", "weekly"), "fixture")}
        settings = Settings.parse({"repo": "app", "storage": "runs", "base": "main", "ask_about_tests": False, "write": ["*"], "checks": [],
                                   "adapter": adapter, "model_options": options}, self.root)
        cases = (
            ("process_failure", 1, {}, "process",
             ("without usable provider error details", "exit 1", "Cause unknown", "local logs")),
            ("provider_meta", 1, {"status_code": 401}, "process", ("provider", "authentication", "HTTP 401", "exit 1")),
            ("provider_meta", 0, {"status_code": 501}, "runner_failure", ("provider", "HTTP 501", "Cause unknown", "local logs")),
            # A status that is temporary by definition is retried within the budget, then stops with its cause.
            ("provider_meta", 0, {"status_code": 500}, "temporary_failure", ("provider", "HTTP 500", "internal server error")),
            ("provider_meta", 0, {"status_code": 529}, "temporary_failure", ("provider", "HTTP 529", "overloaded")),
            ("provider_meta", 0, {"status_code": 504}, "temporary_failure", ("provider", "HTTP 504", "gateway timed out")),
            ("provider_meta", 1, {"error": {"code": "permission_denied", "message": marker}},
             "process", ("provider", "permission", "exit 1")),
            ("provider_meta", 1, {"status_code": 429}, "rate_limit", ("provider", "rate limit", "HTTP 429", "exit 1")),
            ("timeout", None, {}, "local_deadline", ("RockFlow", "deadline", "1 s")),
        )
        for mode, exit_code, fields, category, expected in cases:
            with self.subTest(mode=mode, fields=fields):
                config.write_text(json.dumps({"mode": mode, "exit": exit_code, "stderr": marker,
                                              "fields": {"success": False, "text": marker, "error": marker,
                                                         "provider_model": marker, marker: marker, **fields}}))
                engine = Engine(settings, load_model(adapter, options), LocalRunner())
                with patch.object(Engine, "pause", staticmethod(lambda seconds: None)):  # The wait is not slept here.
                    state = engine.change("Make the order summary easier to scan")
                directory = engine.status_path(state["id"]).parent
                events = (directory / "events.jsonl").read_text()
                calls = [row for row in map(json.loads, events.splitlines()) if row["stage"] == "model_transport"]
                self.assertEqual(len(calls), 2 if category == "temporary_failure" else 1)
                self.assertEqual((state["status"], state["failure_category"]), ("blocked", category))
                self.assertEqual(calls[-1].get("exit_code"), exit_code)
                status = task_status({"turn": {"status": "dispatched"}, "run": state})["detail"]
                for display in (status, bundle(state)):
                    for word in ("plan", "s elapsed", *expected):
                        self.assertIn(word, display)
                    self.assertNotIn(marker, display)
                    if mode != "timeout":
                        self.assertNotIn("runner deadline", display)
                report = bundle(state, run_directory=directory)
                self.assertEqual(report.count("Model call "), len(calls))
                self.assertIn("Last recorded activity:", report)
                self.assertIn("transport: " + calls[-1]["category"], report)
                self.assertNotIn(marker, report)
                self.assertNotIn(marker, events)
                self.assertNotIn(marker, (directory / "run.json").read_text())

    def test_normal_completion_totals_usage_in_any_supported_shape(self):
        state, model = self.run_plan([(PLAN, {"finish_reason": "END_TURN", "usage": {"inputTokens": 30, "outputTokens": 8}})])
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(len(model.plan_calls), 1)
        self.assertEqual(state["token_usage"], {"input_tokens": 30, "output_tokens": 8})

        report = bundle(state, run_directory=self.root / "runs" / "runs" / state["id"])
        rows = [line for line in report.splitlines() if "Model call " in line]
        self.assertEqual(len(rows), state["model_calls"])
        measured = next(row for row in rows if "finish: end_turn" in row)
        self.assertIn("plan", measured)
        self.assertIn("input 30, output 8, total not available", measured)
        self.assertIn("input not available, output not available, total not available", rows[-1])
        self.assertIn("review", rows[-1])
        self.assertIn("Local source inspection", report)

    def test_malformed_json_after_a_normal_finish_is_not_called_truncation(self):
        state, model = self.run_plan([('{"summary": oops}', {"finish_reason": "stop"})] * 2, invalid_responses=2)
        self.assertEqual((state["status"], state["failure_category"]), ("blocked", "malformed_json"))
        self.assertIn("normal finish, so the reply was invalid JSON rather than cut off", state["error"])

    def test_varied_incomplete_json_uses_the_retries_and_explains_the_unconfirmed_cause(self):
        replies = [('{"summary": "Raise the font', {}), ('{"summary": "Raise the font size", "steps": [', {}),
                   ('{"summary": "Raise', {})]
        state, model = self.run_plan(replies, invalid_responses=3)
        self.assertEqual(len(model.plan_calls), 3)  # Different replies: the configured retries are used.
        self.assertEqual(state["failure_category"], "likely_truncation")
        self.assertIn("reported no finish_reason, so an output limit could not be confirmed", state["error"])
        self.assertIn("Return a shorter, complete JSON object", model.plan_calls[1])

    def test_identical_incomplete_json_is_not_requested_again(self):
        state, model = self.run_plan([('{"summary": "Raise the font', {})] * 5)
        self.assertEqual(len(model.plan_calls), 2)  # Not 5: the same reply came back.
        self.assertEqual(state["failure_category"], "likely_truncation")
        self.assertIn("same reply again, so another identical call cannot succeed", state["error"])

    def test_a_confirmed_output_limit_gets_one_shorter_attempt_then_stops(self):
        replies = [('{"summary": "Raise the font', {"finish_reason": "length"}),
                   ('{"summary": "Raise the font size", "steps": ["Edit', {"finish_reason": "MAX_TOKENS"})] * 3
        state, model = self.run_plan(replies)
        self.assertEqual(len(model.plan_calls), 2)
        self.assertEqual(state["failure_category"], "output_limit")
        self.assertIn("output token limit (finish_reason length)", model.plan_calls[1])
        self.assertIn("Ask for a smaller step", state["error"])
        report = bundle(state, run_directory=self.root / "runs" / "runs" / state["id"])
        self.assertIn("finish: max_tokens", report)
        self.assertIn("Last recorded activity: Model reply rejected (output_limit)", report)
        self.assertNotIn("timeout", report)
        self.assertEqual(state["model_diagnostic"]["finish_reason"], "MAX_TOKENS")  # As the adapter reported it.

    def test_an_adapter_reported_output_limit_is_not_retried(self):
        state, model = self.run_plan([(Stop("Provider reported that the model output token limit was reached",
                                            category="output_limit"), {"finish_reason": "length"})])
        self.assertEqual((len(model.plan_calls), state["failure_category"]), (1, "output_limit"))

    def test_a_recoverable_transport_failure_is_still_retried(self):
        state, model = self.run_plan([(TemporaryFailure("Runner timed out"), {})])
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(len(model.plan_calls), 2)


if __name__ == "__main__":
    unittest.main()
