"""Numbers that show how a model request grew and what stopped a call that failed temporarily, and nothing else.

A scripted in-process model, the real subprocess adapter with the fictional runner, and the Codex bridge with a
fictional executable stand in for a provider. The engine, Git and the adapters are real; no real model or provider is
called, and the waits between retries are recorded, not slept.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from rockflow.core import LocalRunner, Settings, TemporaryFailure
from rockflow.engine import Engine
from rockflow.model import CodexModel, load_model
from rockflow.troubleshooting import bundle
from test_model_diagnostics import PLAN
from test_transient_recovery import ADAPTER, MARKER, REQUEST, Project

SENTINEL = "FICTIONAL_CONTEXT_SENTINEL_4471"  # Text of a file the model reads: it is context, never a diagnostic.
TIMEOUT = {"category": "timeout", "deadline_seconds": 240, "elapsed_seconds": 240.0}
UNAVAILABLE = {"category": "provider_unavailable", "status_code": 503}
INVALID = '{"summary": "Raise the font size", "steps": ['
EDITS = {1: ("14px", "16px"), 2: ("16px", "18px")}
# The retry-row keys b89e90d already wrote. Everything a temporary failure decides is in them.
OLD_KEYS = ("role", "call", "attempt", "cause", "status_code", "wait_seconds", "outcome", "retries", "limit")


class Paged:
    """Plans after reading two pages of source; the plan calls that carry both pages follow a script.

    Each scripted outcome is an exception to raise with the transport facts to report, or a raw reply. A reviewer
    that blocks once makes the engine ask for a second implementation attempt.
    """
    label = "scripted paging model"

    def __init__(self, outcomes=(), pause=0, block_once=False):
        self.outcomes = list(outcomes)
        self.pause = pause
        self.block = block_once
        self.last_call = None
        self.contexts = []
        self.attempt = 1

    def complete(self, role, system, context):
        self.last_call = {"role": role, "category": "ok"}
        self.contexts.append((role, json.dumps(context, ensure_ascii=True)))
        pages = len(context["observations"])
        if role == "plan":
            if pages < 2:
                return {"inspect": {"reads": [("web/site.css", "web/notes.txt")[pages]]}}
            if self.outcomes:
                reply, extras = self.outcomes.pop(0)
                self.last_call.update(extras)
                if isinstance(reply, Exception):
                    time.sleep(self.pause)  # The call takes a moment before it fails, as a real one does.
                    raise reply
                return reply
            return PLAN
        if role == "implement":
            if not pages:
                return {"inspect": {"reads": ["web/site.css"]}}
            old, new = EDITS[self.attempt]
            return {"summary": "Raise the font size", "edits": [{"path": "web/site.css", "old": old, "new": new}]}
        if role == "review":
            if self.block:
                self.block, self.attempt = False, 2
                return {"verdict": "block", "summary": "The size is still small.",
                        "findings": [{"path": "web/site.css", "issue": "The summary text is still hard to scan."}]}
            if self.attempt == 2:
                return {"verdict": "pass", "summary": "The size is larger.", "findings": [], "assessments": [
                    {"id": "F1", "resolved": True, "evidence": "The stylesheet now sets a larger size."}]}
            return {"verdict": "pass", "summary": "Only the stylesheet changed.", "findings": []}
        raise AssertionError(role)


class Diagnostics(Project):
    def setUp(self):
        super().setUp()
        (self.root / "app" / "web" / "notes.txt").write_text("Fictional notes on the order summary. " + SENTINEL + "\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Add notes")
        self.base = self.repo.head("main")

    def settings(self, retries=None, model_options=None, corrections=0):
        raw = {"repo": "app", "storage": "runs", "base": "main", "ask_about_tests": False, "write": ["*"], "corrections": corrections, "checks": []}
        if retries is not None:
            raw["budgets"] = {"temporary_retries": retries}
        if model_options:
            raw.update(adapter=ADAPTER, model_options=model_options)
        return Settings.parse(raw, self.root)

    def run_model(self, model, retries=None, corrections=0):
        self.engine = Engine(self.settings(retries, corrections=corrections), model, LocalRunner())
        state = self.engine.change(REQUEST)
        self.directory = self.engine.status_path(state["id"]).parent
        self.events = [json.loads(line) for line in (self.directory / "events.jsonl").read_text().splitlines()]
        return state

    def model_calls(self, role):
        return [event for event in self.events if event["stage"] == "model_call" and event["role"] == role]

    def activity(self, state, number):
        """The bundle's activity line for the run's model call with this number."""
        lines = bundle(state, run_directory=self.directory).splitlines()
        return next(line for line in lines if line.startswith(f"- Model call {number} ("))

    def assert_private(self, state):
        for text in (bundle(state, run_directory=self.directory), (self.directory / "events.jsonl").read_text(),
                     (self.directory / "run.json").read_text()):
            self.assertNotIn(SENTINEL, text)
            self.assertNotIn(MARKER, text)


class Growth(Diagnostics):
    def test_a_paged_request_that_failed_and_recovered_shows_its_growth_and_place(self):
        model = Paged([(TemporaryFailure("Provider unavailable"), UNAVAILABLE)], pause=0.05)
        state = self.run_model(model, retries=1)
        self.assertEqual(state["status"], "ready", state.get("error"))

        plan = self.model_calls("plan")
        self.assertEqual([(e["request_call"], e["retry"], e["correction"], e["observation_pages"]) for e in plan],
                         [(1, 0, 0, 0), (2, 0, 0, 1), (3, 0, 0, 2), (4, 1, 0, 2)])
        pages = [e["observation_bytes"] for e in plan]
        context = [e["context_bytes"] for e in plan]
        self.assertTrue(pages[0] == 0 < pages[1] < pages[2] == pages[3], pages)  # The retry resends the same pages.
        self.assertTrue(context[0] < context[1] < context[2] and context[3] > pages[3], context)
        self.assertFalse(any("attempt" in e for e in plan))  # Planning serves no candidate attempt yet.
        # The implementation and its review both serve the first candidate attempt.
        self.assertEqual([e.get("attempt") for e in self.model_calls("implement") + self.model_calls("review")], [1, 1])
        # The sentinel reached the model as source text, and the size recorded is the size of what was sent.
        sent = [text for role, text in model.contexts if role == "plan"]
        self.assertEqual([SENTINEL in text for text in sent], [False, False, True, True])
        self.assertEqual([len(text) for text in sent], context)

        failed, recovered = state["model_retries"]
        elapsed = failed.pop("elapsed_seconds")
        self.assertGreaterEqual(failed.pop("waited_seconds"), 0)  # The wait itself is replaced in these tests.
        self.assertTrue(type(elapsed) is float and 0.05 <= elapsed < 60, elapsed)  # Measured by the engine.
        self.assertEqual(failed, {"role": "plan", "call": 3, "attempt": 1, "cause": "provider_unavailable",
                                  "status_code": 503, "wait_seconds": 2, "outcome": "retried",
                                  "retries": 0, "limit": 1, "stopped_by": "provider_reported"})
        self.assertEqual(recovered, {"role": "plan", "call": 4, "outcome": "recovered", "retries": 1})
        self.assertEqual(self.waits, [2])
        event, = [e for e in self.events if e["stage"] == "temporary_failure"]
        self.assertEqual((event["stopped_by"], event["elapsed_seconds"]), ("provider_reported", elapsed))

        self.assertEqual(self.activity(state, 3).split(" | ", 1)[1],
                         f"request call 3, retry 0, correction 0 | context: {context[2]} bytes, 2 observation pages "
                         f"({pages[2]} bytes) | transport: provider_unavailable | elapsed: not available | finish: not available | "
                         f"tokens: input not available, output not available, total not available | "
                         f"stopped by: provider-reported failure | engine elapsed: {elapsed:.3f} s")
        retried = self.activity(state, 4)
        self.assertIn(f"| request call 4, retry 1, correction 0 | context: {context[3]} bytes, 2 observation pages "
                      f"({pages[3]} bytes) | transport: ok |", retried)
        self.assertNotIn("stopped by", retried)
        self.assertIn("| request call 1, retry 0, correction 0, attempt 1 | ", self.activity(state, 5))
        self.assert_private(state)
        self.assertEqual(self.repo.head("main"), self.base)

    def test_a_grown_request_that_met_the_local_deadline_is_sent_once(self):
        """The same pages under the same deadline would stop the same way: the call is not repeated."""
        model = Paged([(TemporaryFailure("Model runner timed out"), TIMEOUT)] * 3, pause=0.05)
        state = self.run_model(model, retries=2)
        self.assertEqual((state["status"], state["failure_category"]), ("blocked", "local_deadline"))
        self.assertEqual([(e["request_call"], e["retry"], e["observation_pages"]) for e in self.model_calls("plan")],
                         [(1, 0, 0), (2, 0, 1), (3, 0, 2)])
        failed, = state["model_retries"]
        elapsed = failed.pop("elapsed_seconds")
        self.assertEqual(failed, {"role": "plan", "call": 3, "attempt": 1, "cause": "timeout", "outcome": "deadline",
                                  "retries": 0, "limit": 2, "deadline_seconds": 240, "stopped_by": "local_deadline"})
        event, = [e for e in self.events if e["stage"] == "temporary_failure"]
        self.assertEqual((event["stopped_by"], event["deadline_seconds"], event["elapsed_seconds"], event["will_retry"]),
                         ("local_deadline", 240, elapsed, False))
        self.assertTrue(self.activity(state, 3).endswith(
            f" | stopped by: local deadline | deadline: 240 s | engine elapsed: {elapsed:.3f} s"))
        report = bundle(state, run_directory=self.directory)
        self.assertIn("cause: timeout | not retried: the same request would meet the same deadline\n"
                      "Final cause: timeout at plan | automatic retries used: 0 of 2\n", report)
        self.assertEqual(self.waits, [])
        self.assert_private(state)
        self.assertEqual(self.repo.head("main"), self.base)

    def test_a_correction_and_a_second_candidate_attempt_are_numbered(self):
        model = Paged([(INVALID, {})], block_once=True)
        state = self.run_model(model, corrections=1)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual([attempt["review"]["verdict"] for attempt in state["attempts"]], ["block", "pass"])
        self.assertEqual([(e["request_call"], e["retry"], e["correction"]) for e in self.model_calls("plan")],
                         [(1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 0, 1)])
        self.assertEqual([(e["request_call"], e["attempt"]) for e in self.model_calls("implement")],
                         [(1, 1), (1, 2)])
        self.assertEqual([e["attempt"] for e in self.model_calls("review")], [1, 2])
        self.assertNotIn("model_retries", state)
        self.assert_private(state)


class Classification(Diagnostics):
    def test_a_provider_reported_failure_is_not_a_local_deadline(self):
        # A deadline beside a provider-reported failure is not what stopped the call: it is not recorded.
        model = Paged([(TemporaryFailure("Provider unavailable"), dict(UNAVAILABLE, deadline_seconds=240))])
        state = self.run_model(model, retries=1)
        self.assertEqual(state["status"], "ready", state.get("error"))
        failed = state["model_retries"][0]
        self.assertEqual((failed["cause"], failed["status_code"], failed["wait_seconds"], failed["stopped_by"]),
                         ("provider_unavailable", 503, 2, "provider_reported"))
        self.assertNotIn("deadline_seconds", failed)
        self.assertEqual(self.waits, [2])
        line = self.activity(state, 3)
        self.assertTrue(line.endswith(" | stopped by: provider-reported failure | engine elapsed: "
                                      f"{failed['elapsed_seconds']:.3f} s"), line)
        self.assertIn("transport: provider_unavailable", line)

    def test_an_unreported_cause_is_named_as_such(self):
        state = self.run_model(Paged([(TemporaryFailure("Runner stopped"), {})]), retries=1)
        self.assertEqual(state["status"], "ready", state.get("error"))
        failed = state["model_retries"][0]
        self.assertEqual((failed["cause"], failed["stopped_by"]), ("temporary_failure", "not_reported"))
        self.assertNotIn("deadline_seconds", failed)
        self.assertIn(" | stopped by: cause not reported by the adapter | engine elapsed: ", self.activity(state, 3))

    def test_only_a_plausible_number_of_seconds_is_kept_as_the_deadline(self):
        for deadline in ("240", True, 0, -1, 86401, float("nan"), [240], MARKER):
            with self.subTest(deadline=deadline):
                model = Paged([(TemporaryFailure("Model runner timed out"), dict(TIMEOUT, deadline_seconds=deadline))])
                state = self.run_model(model, retries=1)
                failed = state["model_retries"][0]
                self.assertEqual((failed["cause"], failed["stopped_by"]), ("timeout", "local_deadline"))
                self.assertNotIn("deadline_seconds", failed)
                line = self.activity(state, 3)
                self.assertNotIn("| deadline:", line)
                # The adapter's own transport facts stay in the private event log as before; none reach the record
                # of the retry, its event or the bundle.
                event, = [e for e in self.events if e["stage"] == "temporary_failure"]
                for text in (json.dumps(state["model_retries"]), json.dumps(event), bundle(state, run_directory=self.directory)):
                    self.assertNotIn(MARKER, text)

    def test_a_provider_unavailable_status_from_the_real_runner_is_provider_reported(self):
        state = self.run_with_provider(dict(count=1, roles=["plan"], fields={"status_code": 503}))
        self.assertEqual(state["status"], "ready", state.get("error"))
        failed = state["model_retries"][0]
        self.assertEqual((failed["cause"], failed["status_code"], failed["stopped_by"]),
                         ("provider_unavailable", 503, "provider_reported"))
        self.assertNotIn("deadline_seconds", failed)
        self.assertEqual(self.waits, [2])
        line = self.activity(state, 1)  # The runner failed the first call of the plan.
        self.assertIn("request call 1, retry 0, correction 0 | context: ", line)
        self.assertIn("transport: provider_unavailable | ", line)
        self.assertIn(" | stopped by: provider-reported failure | engine elapsed: ", line)
        self.assert_no_secret(state)


class LocalDeadlines(Diagnostics):
    """The deadlines RockFlow itself enforces on a model call, from the adapters that enforce them."""

    def subprocess_options(self, **extra):
        self.config.write_text(json.dumps({"mode": "timeout"}))
        return {"interpreter": sys.executable, "runner": str(self.runner), "config_path": str(self.config),
                "models": dict.fromkeys(("plan", "implement", "review", "weekly"), "fixture"), **extra}

    def test_the_subprocess_runner_deadline_is_recorded_when_the_runner_is_stopped(self):
        model = load_model(ADAPTER, self.subprocess_options(timeout=1))
        state = self.run_model(model, retries=1)
        self.assertEqual((state["status"], state["failure_category"]), ("blocked", "local_deadline"))
        rows = state["model_retries"]
        self.assertEqual([(row["outcome"], row["cause"], row["stopped_by"], row["deadline_seconds"]) for row in rows],
                         [("deadline", "timeout", "local_deadline", 1)])
        self.assertTrue(all(1 <= row["elapsed_seconds"] < 9 for row in rows), rows)
        self.assertEqual(self.waits, [])
        self.assertIn(" | stopped by: local deadline | deadline: 1 s | engine elapsed: ", self.activity(state, 1))

    def test_a_per_model_timeout_override_is_the_deadline_recorded(self):
        model = load_model(ADAPTER, self.subprocess_options(timeout=30)).for_model(
            {"name": "Fictional model", "deployment": "fixture", "api_type": None, "timeout": 1})
        state = self.run_model(model, retries=0)
        self.assertEqual((state["status"], state["failure_category"]), ("blocked", "local_deadline"))
        row, = state["model_retries"]
        self.assertEqual((row["outcome"], row["deadline_seconds"], row["stopped_by"]), ("deadline", 1, "local_deadline"))
        self.assertTrue(1 <= row["elapsed_seconds"] < 9, row)

    def fake_codex(self):
        directory = self.root / "bin"
        directory.mkdir()
        codex = directory / "codex"
        codex.write_text(f"#!{sys.executable}\n"
                         "import os, sys, time\n"
                         "if os.environ.get('FAKE_CODEX_SLOW'):\n"
                         "    time.sleep(10)\n"
                         "out = sys.argv[sys.argv.index('-o') + 1]\n"
                         "sys.stdin.read()\n"
                         "open(out, 'w').write('{\"ok\": true}')\n")
        codex.chmod(0o700)
        return patch.dict(os.environ, {"PATH": str(directory) + os.pathsep + os.environ.get("PATH", "")})

    def test_the_codex_bridge_reports_its_own_deadline(self):
        with self.fake_codex():
            model = CodexModel({"timeout": 1})
            self.assertEqual(model.complete("plan", "Fictional instructions", {"note": SENTINEL}), '{"ok": true}')
            self.assertIsNone(model.last_call)
            with patch.dict(os.environ, {"FAKE_CODEX_SLOW": "1"}):
                with self.assertRaises(TemporaryFailure):
                    model.complete("plan", "Fictional instructions", {"note": SENTINEL})
                elapsed = model.last_call.pop("elapsed_seconds")
                self.assertTrue(1 <= elapsed < 9, elapsed)
                self.assertEqual(model.last_call, {"role": "plan", "category": "timeout", "deadline_seconds": 1})
                state = self.run_model(model, retries=0)
            # A later call that completes carries no facts from the one that was stopped.
            model.complete("plan", "Fictional instructions", {})
            self.assertIsNone(model.last_call)
        self.assertEqual((state["status"], state["failure_category"]), ("blocked", "local_deadline"))
        row, = state["model_retries"]
        self.assertEqual((row["cause"], row["outcome"], row["deadline_seconds"], row["stopped_by"]),
                         ("timeout", "deadline", 1, "local_deadline"))
        self.assertIn(" | transport: timeout | elapsed: ", self.activity(state, 1))
        self.assertIn(" | stopped by: local deadline | deadline: 1 s | engine elapsed: ", self.activity(state, 1))
        self.assert_private(state)


class RetryBehavior(Diagnostics):
    """What is retried, with which waits and outcomes: as b89e90d, except that a local deadline is never retried."""

    def rows(self, state):
        return [{key: row[key] for key in OLD_KEYS if key in row} for row in state.get("model_retries", [])]

    def test_scripted_failures_are_retried_by_their_reported_cause(self):
        cases = (
            ("two provider failures, then an answer", [(TemporaryFailure("unavailable"), UNAVAILABLE)] * 2, 2, "ready", [2, 5],
             [{"role": "plan", "call": 3, "attempt": 1, "cause": "provider_unavailable", "status_code": 503,
               "wait_seconds": 2, "outcome": "retried", "retries": 0, "limit": 2},
              {"role": "plan", "call": 4, "attempt": 2, "cause": "provider_unavailable", "status_code": 503,
               "wait_seconds": 5, "outcome": "retried", "retries": 1, "limit": 2},
              {"role": "plan", "call": 5, "outcome": "recovered", "retries": 2}]),
            ("a local deadline, with retries left", [(TemporaryFailure("timed out"), TIMEOUT)], 2, "blocked", [],
             [{"role": "plan", "call": 3, "attempt": 1, "cause": "timeout", "outcome": "deadline", "retries": 0, "limit": 2}]),
            ("a provider failure, then a local deadline",
             [(TemporaryFailure("unavailable"), UNAVAILABLE), (TemporaryFailure("timed out"), TIMEOUT)], 2, "blocked", [2],
             [{"role": "plan", "call": 3, "attempt": 1, "cause": "provider_unavailable", "status_code": 503,
               "wait_seconds": 2, "outcome": "retried", "retries": 0, "limit": 2},
              {"role": "plan", "call": 4, "attempt": 2, "cause": "timeout", "outcome": "deadline", "retries": 1, "limit": 2}]),
            ("an unreported cause without retries", [(TemporaryFailure("stopped"), {})], 0, "blocked", [],
             [{"role": "plan", "call": 3, "attempt": 1, "cause": "temporary_failure", "outcome": "exhausted",
               "retries": 0, "limit": 0}]),
        )
        for name, outcomes, retries, status, waits, rows in cases:
            with self.subTest(name):
                self.waits.clear()
                state = self.run_model(Paged(outcomes), retries=retries)
                self.assertEqual(state["status"], status, state.get("error"))
                self.assertEqual((self.waits, self.rows(state)), (waits, rows))
                calls = [event["role"] for event in self.events if event["stage"] == "model_call"]
                plans = 2 + len(rows)  # Two pages, then each failed call and the one that answered.
                self.assertEqual(calls, ["plan"] * plans + (["implement", "review"] if status == "ready" else []))

    def test_a_real_runner_timeout_is_not_retried(self):
        self.config.write_text(json.dumps({"mode": "timeout"}))
        model = load_model(ADAPTER, {"interpreter": sys.executable, "runner": str(self.runner),
                                     "config_path": str(self.config), "timeout": 1,
                                     "models": dict.fromkeys(("plan", "implement", "review", "weekly"), "fixture")})
        state = self.run_model(model, retries=1)
        self.assertEqual((state["status"], state["failure_category"]), ("blocked", "local_deadline"))
        self.assertEqual((self.waits, self.rows(state)), ([], [
            {"role": "plan", "call": 1, "attempt": 1, "cause": "timeout", "outcome": "deadline", "retries": 0, "limit": 1}]))
        self.assertEqual([event["role"] for event in self.events if event["stage"] == "model_call"], ["plan"])


if __name__ == "__main__":
    unittest.main()
