"""Recovery from model failures the provider itself reported as temporary, and nothing else.

A fictional subprocess runner stands in for a provider that fails its first calls. The engine, Git and the
adapter are real; no real model or provider is called, and the waits between retries are recorded, not slept.
"""
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
import json
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from rockflow import capacity, core
from rockflow.capacity import DEFAULTS, SHARED, Capacity
from rockflow.core import LocalRunner, Settings, TemporaryFailure
from rockflow.engine import Engine
from rockflow.git import GitRepo
from rockflow.model import load_model
from rockflow.troubleshooting import bundle, model_retries
from rockflow.workspace import _model_wait, task_status
from test_model_diagnostics import FIXTURES, PLAN, ScriptedReplies

ADAPTER = "rockflow.subprocess_adapter:SubprocessModel"
MARKER = "SENSITIVE_FIXTURE_MARKER"
INSPECT = {"inspect": {"reads": ["web/site.css"]}}
REPLIES = {
    "plan": [INSPECT, json.loads(PLAN)],
    "implement": [INSPECT, {"summary": "Raise the font size",
                            "edits": [{"path": "web/site.css", "old": "14px", "new": "16px"}]}],
    "review": {"verdict": "pass", "summary": "Only the stylesheet changed.", "findings": []},
}
REQUEST = "Make the order summary easier to scan"


class Cancelled(ScriptedReplies):
    """The operator stops the task while the plan is being written."""

    def complete(self, role, system, context):
        if role == "plan" and context["observations"]:
            self.plan_calls.append("")
            raise KeyboardInterrupt
        return super().complete(role, system, context)


class Project(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        app = self.root / "app"
        (app / "web").mkdir(parents=True)
        (app / "web" / "site.css").write_text(".summary { font-size: 14px; }\n")
        self.repo = GitRepo(app)
        self.repo.init("main")
        self.repo.git("config", "user.name", "Recovery Test")
        self.repo.git("config", "user.email", "recovery@example.invalid")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Start")
        self.base = self.repo.head("main")
        self.runner = self.root / "runner.py"
        shutil.copyfile(FIXTURES / "fake_runner.py", self.runner)
        self.config = self.root / "runner.json"
        self.waits = []
        patcher = patch.object(Engine, "pause", staticmethod(self.waits.append))
        patcher.start()
        self.addCleanup(patcher.stop)

    def settings(self, retries=None, model_options=None):
        raw = {"repo": "app", "storage": "runs", "base": "main", "ask_about_tests": False, "write": ["*"], "corrections": 0, "checks": []}
        if retries is not None:
            raw["budgets"] = {"temporary_retries": retries}
        if model_options:
            raw.update(adapter=ADAPTER, model_options=model_options)
        return Settings.parse(raw, self.root)

    def run_with_provider(self, failing=None, retries=None, **runner):
        """One change through the real subprocess adapter. failing: how the fictional provider's first calls fail."""
        options = {"mode": "scripted", "replies": REPLIES, "stderr": MARKER, **runner}
        if failing:
            failing.setdefault("fields", {})
            failing["fields"] = dict({"error": MARKER, "provider_model": MARKER}, **failing["fields"])
            options["fail_first"] = dict(failing, counter=str(self.root / "failed.count"))
        self.config.write_text(json.dumps(options))
        model_options = {"interpreter": sys.executable, "runner": str(self.runner), "config_path": str(self.config),
                         "models": dict.fromkeys(("plan", "implement", "review", "weekly"), "fixture")}
        self.engine = engine = Engine(self.settings(retries, model_options), load_model(ADAPTER, model_options), LocalRunner())
        state = engine.change(REQUEST)
        self.directory = engine.status_path(state["id"]).parent
        self.events = [json.loads(line) for line in (self.directory / "events.jsonl").read_text().splitlines()]
        return state

    def calls(self, stage="model_call"):
        return [event.get("role") for event in self.events if event["stage"] == stage]

    def assert_no_secret(self, state, *texts):
        for text in (*texts, bundle(state, run_directory=self.directory), (self.directory / "events.jsonl").read_text(),
                     (self.directory / "run.json").read_text()):
            self.assertNotIn(MARKER, text)


class Recovery(Project):
    def test_a_temporarily_unavailable_provider_is_retried_and_the_finished_work_is_kept(self):
        """The review call fails once with HTTP 503. Only that call is sent again; planning and the edit are not."""
        state = self.run_with_provider(dict(count=1, roles=["review"], fields={"status_code": 503}))
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(self.waits, [2])
        self.assertEqual(self.calls(), ["plan", "plan", "implement", "review", "review"])
        self.assertEqual((len(self.calls("edit_start")), len(self.calls("candidate"))), (1, 1))
        self.assertEqual(len(state["attempts"]), 1)
        failed, recovered = state["model_retries"]
        elapsed = failed.pop("elapsed_seconds")  # Measured by the engine around the failed call.
        self.assertGreaterEqual(failed.pop("waited_seconds"), 0)  # The wait itself is replaced in these tests.
        self.assertTrue(type(elapsed) is float and 0 <= elapsed < 60, elapsed)
        self.assertEqual(failed, {"role": "review", "call": 4, "attempt": 1, "cause": "provider_unavailable",
                                  "status_code": 503, "wait_seconds": 2, "outcome": "retried", "retries": 0, "limit": 1,
                                  "stopped_by": "provider_reported"})
        self.assertEqual(recovered, {"role": "review", "call": 5, "outcome": "recovered", "retries": 1})
        # Both tries of the review are on record, and only the second one carries a verdict.
        self.assertEqual([(call["result"], call.get("verdict")) for call in state["review_calls"]],
                         [("temporary failure", None), ("verdict", "pass")])
        report = bundle(state, run_directory=self.directory)
        self.assertIn("Temporary model failures and retries\n"
                      "- review | model call 4 | attempt 1 | cause: provider_unavailable (HTTP 503) | waited 2 s | retried\n"
                      "- review | model call 5 | completed after 1 retried temporary failure(s)\n", report)
        self.assertNotIn("Final cause", report)
        self.assertIn("transport: provider_unavailable", report)
        self.assert_no_secret(state)
        # Nothing reached the target branch on the way.
        self.assertEqual(self.repo.head("main"), self.base)

    def test_each_temporary_status_is_retried_whether_or_not_the_runner_exits_cleanly(self):
        for status, exit_code in ((408, 0), (500, 0), (502, 0), (503, 1), (504, 0), (529, 0), (529, 1)):
            with self.subTest(status=status, exit=exit_code):
                self.waits.clear()
                if (self.root / "failed.count").exists():
                    (self.root / "failed.count").unlink()
                state = self.run_with_provider(dict(count=1, roles=["plan"], exit=exit_code, fields={"status_code": status}))
                self.assertEqual(state["status"], "ready", state.get("error"))
                self.assertEqual(self.waits, [2])
                self.assertEqual(state["model_retries"][0]["status_code"], status)

    def reviewed_with(self, exit=0, **fields):
        """One change whose first review call answers with the fixture's whole, passing verdict and these fields."""
        self.waits.clear()
        (self.root / "failed.count").unlink(missing_ok=True)
        fields = dict({"success": True, "complete": True, "status_code": 200, "error": None, "text": json.dumps(REPLIES["review"])}, **fields)
        return self.run_with_provider(dict(count=1, roles=["review"], exit=exit, fields=fields), retries=1)

    def test_a_review_the_model_declined_or_a_filter_ended_never_passes(self):
        """However whole the verdict beside it looks, and whatever status stands there: one call, no retry, not eligible."""
        for reason, words in (("refusal", "declined"), ("REFUSAL", "declined"), ("content_filter", "content filter"),
                              ("SAFETY", "content filter"), ("content-filter", "content filter")):
            for extra in ({}, {"status_code": 503}, {"status_code": 429}, {"status_code": 503, "success": False},
                          {"status_code": 503, "exit": 1}, {"complete": False}, {"text": ""}):
                with self.subTest(reason=reason, **extra):
                    state = self.reviewed_with(finish_reason=reason, **extra)
                    self.assertEqual(state["status"], "blocked")
                    self.assertIn(words, state["error"])
                    self.assertFalse(self.engine.acceptance_status(state["id"])["eligible"])
                    self.assertEqual((self.calls(), self.waits), (["plan", "plan", "implement", "review"], []))
                    self.assertNotIn("model_retries", state)
                    self.assertNotIn("verdict", state["review_calls"][-1])
                    self.assertEqual(self.repo.head("main"), self.base)

    def test_the_engine_uses_no_reply_an_adapter_of_its_own_reports_as_declined_or_failed(self):
        class Own(ScriptedReplies):
            def complete(self, role, system, context):
                reply = super().complete(role, system, context)
                if role == "review":
                    self.last_call["finish_reason"] = reason
                return reply

        for reason, words in (("refusal", "declined"), ("safety", "content filter"), ("cancelled", "did not end by itself")):
            with self.subTest(reason):
                engine = Engine(self.settings(2), Own([(PLAN, {})]), LocalRunner())
                state = engine.change(REQUEST)
                self.assertEqual((state["status"], self.waits), ("blocked", []))
                self.assertIn(words, state["error"])
                self.assertFalse(engine.acceptance_status(state["id"])["eligible"])
                self.assertEqual(len(state["review_calls"]), 1)
                self.assertNotIn("verdict", state["review_calls"][0])

    def test_a_cancelled_review_stops_unless_the_provider_names_a_temporary_cause(self):
        """Someone may have stopped it: a status alone does not say otherwise. Its verdict is never used."""
        for reason in ("cancelled", "canceled", "aborted"):
            for extra in ({}, {"status_code": 503}, {"status_code": 503, "success": False}, {"status_code": 503, "exit": 1}, {"status_code": 429, "retry_after": 1},
                          {"status_code": 503, "error": MARKER}, {"status_code": 503, "error": {"code": "permission_denied"}}):
                with self.subTest(reason=reason, **extra):
                    state = self.reviewed_with(finish_reason=reason, **extra)
                    self.assertEqual((state["status"], self.calls().count("review"), self.waits), ("blocked", 1, []))
                    self.assertFalse(self.engine.acceptance_status(state["id"])["eligible"])
                    self.assertNotIn("model_retries", state)
                    self.assert_no_secret(state, state["error"])
        self.assertIn("cancelled", self.reviewed_with(finish_reason="cancelled", status_code=503)["error"])
        state = self.reviewed_with(finish_reason="cancelled", status_code=529, error={"type": "overloaded_error"})
        self.assertEqual((state["status"], self.calls().count("review"), self.waits), ("ready", 2, [2]), state.get("error"))
        # The verdict is the second call's; the cancelled one left none.
        self.assertEqual([(call["result"], call.get("verdict")) for call in state["review_calls"]],
                         [("temporary failure", None), ("verdict", "pass")])


class AskedToWait(Project):
    """What the provider says about when to come back, on a failure that is retried."""

    def after(self, delay, **options):
        return self.run_with_provider(dict(count=1, roles=["plan"], fields={"status_code": 503, "retry_after": delay}), **options)

    def test_a_longer_stated_wait_is_kept_to(self):
        for delay, waits in ((40, [40]), ("40", [40]), (1, [2]), ("soon", [2]), (-5, [2])):
            with self.subTest(delay):
                self.waits.clear()
                (self.root / "failed.count").unlink(missing_ok=True)
                state = self.after(delay)
                self.assertEqual(state["status"], "ready", state.get("error"))
                self.assertEqual(self.waits, waits)
                self.assertEqual(self.calls(), ["plan", "plan", "plan", "implement", "review"])
                self.assertNotIn("retry_at", state)

    def test_a_date_is_read_like_seconds(self):
        when = datetime.now(timezone.utc) + timedelta(seconds=45)
        self.after(format_datetime(when, usegmt=True))
        self.assertEqual(len(self.waits), 1)
        self.assertTrue(40 <= self.waits[0] <= 46, self.waits)

    def test_a_wait_longer_than_rockflow_waits_stops_with_the_earliest_time(self):
        state = self.run_with_provider(dict(count=1, roles=["review"], fields={"status_code": 503, "retry_after": 120}))
        self.assertEqual((state["status"], self.waits), ("blocked", []))
        self.assertEqual(self.calls(), ["plan", "plan", "implement", "review"])  # Not one request more.
        self.assertIn("asked to wait until " + state["retry_at"], state["error"])
        self.assertEqual(state["model_retries"][-1]["outcome"], "later")
        self.assertIn("asked to wait longer than RockFlow waits by itself", bundle(state, run_directory=self.directory))
        with self.assertRaisesRegex(core.Stop, "asked to wait: resume after"):  # Continue does not come back early.
            self.engine.resume_blocked(state["id"])
        self.assertEqual(self.engine.status(state["id"])["status"], "blocked")
        self.assert_no_secret(state)
        with patch.object(Engine, "check_retry_time", staticmethod(lambda state: None)):  # Two minutes later.
            again = self.engine.resume_blocked(state["id"])
        self.assertEqual(again["status"], "ready", again.get("error"))
        self.assertNotIn("retry_at", again)

    def test_a_permanent_failure_with_a_stated_wait_is_not_retried(self):
        state = self.run_with_provider(dict(count=1, roles=["plan"], fields={"status_code": 401, "retry_after": 1}))
        self.assertEqual((state["status"], self.waits, len(self.calls())), ("blocked", [], 1))


class ShortRateLimit(Project):
    """A rate limit is sat out inside the run only when the provider says for how long, and that is short."""

    def limited(self, delay=20, count=1, roles=("implement",), **options):
        (self.root / "failed.count").unlink(missing_ok=True)
        self.waits.clear()
        SHARED._holds.clear()
        return self.run_with_provider(dict(count=count, roles=list(roles), fields={"status_code": 429, "retry_after": delay}), **options)

    def test_a_short_stated_wait_is_sat_out_and_only_the_failed_call_sent_again(self):
        state = self.limited()
        self.assertEqual((state["status"], self.waits), ("ready", [20]), state.get("error"))
        self.assertEqual(self.calls(), ["plan", "plan", "implement", "implement", "review"])
        self.assertEqual((len(self.calls("edit_start")), len(state["attempts"])), (1, 1))
        self.assertNotIn("retry_at", state)
        failed, recovered = state["model_retries"]
        self.assertEqual((failed["cause"], failed["wait_seconds"], failed["outcome"], recovered["outcome"]),
                         ("rate_limit", 20, "retried", "recovered"))
        self.assertIn("cause: rate_limit (HTTP 429) | waited 20 s | retried", bundle(state, run_directory=self.directory))
        waits = [event.get("waiting_for") for event in self.events if event["stage"] in ("waiting", "waited")]
        self.assertEqual(waits, ["provider_wait", None])
        self.assert_no_secret(state)

    def test_the_tries_count_against_the_same_limit_and_then_the_run_stops_with_the_time(self):
        for retries, sent in ((0, 1), (1, 2), (2, 3)):
            with self.subTest(retries):
                state = self.limited(count=99, retries=retries)
                self.assertEqual((state["status"], state["failure_category"]), ("blocked", "rate_limit"))
                self.assertEqual((self.calls().count("implement"), len(self.waits)), (sent, retries))
                self.assertIn("retry_at", state)
        with self.assertRaisesRegex(core.Stop, "resume after"):
            self.engine.retry(state["id"])

    def test_a_long_or_unstated_wait_stops_at_once(self):
        for delay in (61, None, "soon"):
            with self.subTest(delay):
                state = self.limited(delay)
                self.assertEqual((state["failure_category"], self.waits, self.calls().count("implement")), ("rate_limit", [], 1))
        SHARED.configure(dict(DEFAULTS, automatic_wait_seconds=90))
        self.addCleanup(SHARED.configure, DEFAULTS)
        self.assertEqual((self.limited(61)["status"], self.waits), ("ready", [61]))
        SHARED.configure(dict(DEFAULTS, automatic_wait_seconds=0))
        self.assertEqual((self.limited(1)["status"], self.waits), ("blocked", []))

    def test_a_stop_during_the_wait_sends_nothing_more(self):
        asked = threading.Event()

        def during(seconds):
            asked.set()
            core.checkpoint()

        with patch.object(Engine, "pause", staticmethod(during)), core.stoppable(asked):
            state = self.limited()
        self.assertNotEqual(state["status"], "ready")
        self.assertEqual(self.calls().count("implement"), 1)

    def test_another_task_on_the_same_connection_waits_too_and_no_other_does(self):
        clock, told = [0.0], []
        shared = Capacity(clock=lambda: clock[0], poll=0.01)
        worker = threading.Thread(target=shared.hold, args=("one", 30))
        worker.start()
        worker.join()
        with shared.model(10, told.append, "another"):
            self.assertEqual(told, [])
        threading.Timer(0.1, lambda: clock.__setitem__(0, 31.0)).start()
        with shared.model(10, told.append, "one"):
            self.assertEqual((told, clock[0]), (["provider_wait", None], 31.0))


class ReportedLimits(unittest.TestCase):
    """What a provider says is left, and what the owner states for one model, pace requests before they are sent."""

    def setUp(self):
        self.now, self.told = [0.0], []
        self.shared = Capacity(clock=lambda: self.now[0], poll=0.01)

    def send(self, size=20, source="one", name=None, until=None):
        self.told.clear()
        if until is not None:
            threading.Timer(0.05, lambda: self.now.__setitem__(0, until)).start()
        with self.shared.model(size, self.told.append, source, name):
            return list(self.told), self.now[0]

    def test_nothing_is_sent_to_a_spent_connection_until_its_limit_starts_again(self):
        self.shared.reported("one", dict(requests_remaining=1, tokens_remaining=100, reset_seconds=20))
        self.assertEqual(self.send(), ([], 0.0))
        self.assertEqual(self.send(source="two"), ([], 0.0))
        self.assertEqual(self.send(until=21.0), (["provider_wait", None], 21.0))
        self.shared.reported("one", dict(tokens_remaining=5, reset_seconds=20))
        self.assertEqual(self.send(8), ([], 21.0))
        self.assertEqual(self.send(until=42.0), (["provider_wait", None], 42.0))

    def test_a_request_already_in_line_waits_too_and_holds_nobody_else_up(self):
        """Two requests wait behind one. It learns that its connection is spent. Only the one for another connection goes on."""
        for limit in ("reported", "hold"):
            with self.subTest(limit):
                self.now[0], done = 0.0, []
                shared = Capacity(clock=lambda: self.now[0], poll=0.01)
                shared.configure(dict(DEFAULTS, model_requests=1))

                def send(source, name):
                    with shared.model(20, lambda _: None, source, name):
                        done.append(source)
                with shared.model(20, lambda _: None, "one", "Birch"):
                    threads = []
                    for source, name in (("one", "Birch"), ("two", "Maple")):
                        threads.append(threading.Thread(target=send, args=(source, name)))
                        threads[-1].start()
                        while len(shared._line["model_requests"]) < len(threads):
                            time.sleep(0.005)
                    if limit == "reported":
                        shared.reported("one", dict(requests_remaining=0, reset_seconds=30))
                    else:
                        shared.hold("one", 30)
                threads[1].join(5)
                time.sleep(0.05)
                self.assertEqual(done, ["two"])
                self.now[0] = 61.0
                threads[0].join(5)
                self.assertEqual(done, ["two", "one"])

    def test_a_limit_that_starts_again_much_later_or_none_at_all_holds_nothing_back(self):
        self.shared.reported("one", dict(requests_remaining=0, reset_seconds=3600))
        self.assertEqual(self.send(), ([], 0.0))
        self.shared.reported("one", None)
        self.assertEqual(self.send(), ([], 0.0))

    def test_a_limit_for_one_model_counts_only_its_own_requests(self):
        self.shared.configure(dict(DEFAULTS, per_model={"Birch": {"requests_per_minute": 1}}))
        self.assertEqual(self.send(name="Birch"), ([], 0.0))
        self.assertEqual(self.send(name="Maple"), ([], 0.0))
        self.assertEqual(self.send(name="Birch", until=61.0), (["model_per_minute", None], 61.0))

    def test_the_file_states_them_by_name(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "capacity.json"
            path.write_text(json.dumps({"per_model": {"Birch": {"tokens_per_minute": 5000}}}))
            self.assertEqual(capacity.read(path)["per_model"], {"Birch": {"tokens_per_minute": 5000}})
            for wrong in ([], {"Birch": {"checks": 1}}, {"Birch": {"tokens_per_minute": 0}}):
                path.write_text(json.dumps({"per_model": wrong}))
                with self.subTest(wrong), self.assertRaises(core.Stop):
                    capacity.read(path)


class TextAround(Project):
    def test_a_sentence_around_an_edit_is_set_aside_and_one_around_a_review_is_not(self):
        """The fictional models say a sentence first. The edit is read at once. The review never counts as a pass."""
        edit = "Here is the edit:\n" + json.dumps(REPLIES["implement"][1])
        review = json.dumps(REPLIES["review"]) + "\nOne thing still worries me."
        state = self.run_with_provider(replies=dict(REPLIES, implement=[REPLIES["implement"][0], edit], review=review))
        self.assertEqual(self.calls("edit_start"), [None])
        self.assertEqual(self.calls("reply_unwrapped"), ["implement"])
        self.assertEqual(state["status"], "blocked")
        self.assertIn("review returned invalid", state["error"])


class Exhaustion(Project):
    def test_retries_stop_at_the_limit_and_the_final_cause_is_shown(self):
        state = self.run_with_provider(dict(count=99, fields={"status_code": 503}), retries=2)
        self.assertEqual((state["status"], state["failure_category"]), ("blocked", "temporary_failure"))
        # Three tries of the one call, two bounded waits, and then it stops.
        self.assertEqual(self.calls(), ["plan"] * 3)
        self.assertEqual(self.waits, [2, 5])
        self.assertEqual([(row["attempt"], row["outcome"], row["retries"], row["limit"]) for row in state["model_retries"]],
                         [(1, "retried", 0, 2), (2, "retried", 1, 2), (3, "exhausted", 2, 2)])
        report = bundle(state, run_directory=self.directory)
        self.assertIn("- plan | model call 3 | attempt 3 | cause: provider_unavailable (HTTP 503) | "
                      "not retried: retry limit reached\n"
                      "Final cause: provider_unavailable (HTTP 503) at plan | automatic retries used: 2 of 2\n", report)
        self.assertEqual(report.count("transport: provider_unavailable"), 3)
        status = task_status({"turn": {"status": "dispatched"}, "run": state})
        for word in ("provider failure", "HTTP 503", "service unavailable"):
            self.assertIn(word, status["detail"])
            self.assertIn(word, report)
        self.assertNotIn("Cause unknown", status["detail"])
        self.assertTrue(status["continuable"])
        self.assert_no_secret(state, status["detail"], state["error"])
        self.assertEqual(self.repo.head("main"), self.base)

    def test_a_run_that_went_on_no_longer_names_the_outage_as_its_final_cause(self):
        state = self.run_with_provider(dict(count=2, roles=["review"], fields={"status_code": 503}), retries=1)
        self.assertEqual((state["status"], state["failure_category"]), ("blocked", "temporary_failure"))
        self.assertIn("Final cause: provider_unavailable (HTTP 503) at review | automatic retries used: 1 of 1\n",
                      bundle(state, run_directory=self.directory))

        ready = self.engine.resume_blocked(state["id"])  # The operator continues, and the provider answers.

        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual([row["outcome"] for row in ready["model_retries"]], ["retried", "exhausted"])
        report = bundle(ready, run_directory=self.directory)
        self.assertNotIn("Final cause", report)
        self.assertIn("Last temporary failure: provider_unavailable (HTTP 503) at review | automatic retries used: "
                      "1 of 1 | the run went on after it\n", report)
        self.assert_no_secret(ready, report)

    def test_no_retry_budget_means_no_retry(self):
        state = self.run_with_provider(dict(count=99, fields={"status_code": 503}), retries=0)
        self.assertEqual((state["status"], state["failure_category"]), ("blocked", "temporary_failure"))
        self.assertEqual((self.calls(), self.waits), (["plan"], []))
        self.assertIn("automatic retries used: 0 of 0", bundle(state))


class StoppedBeforeTheRetry(Project):
    """A retry that never happened is not reported as one."""

    def stopped(self, during):
        asked = threading.Event()
        failure = (TemporaryFailure("Provider unavailable"), {"category": "provider_unavailable", "status_code": 529})
        model = ScriptedReplies([failure, (PLAN, {})])
        engine = Engine(self.settings(), model, LocalRunner())
        with patch.object(Engine, "pause", staticmethod(during(asked))), core.stoppable(asked):
            path = engine.status_path(engine.change(REQUEST)["id"])
        self.assertEqual(len(model.plan_calls), 1)
        state = json.loads(path.read_text())
        self.assertEqual(state["status"], "interrupted")
        row, = state["model_retries"]
        self.assertEqual((row["outcome"], row["wait_seconds"]), ("planned", 2))
        report = bundle(state, run_directory=path.parent)
        self.assertNotIn("| retried", report)
        return row, report

    def test_a_stop_during_the_wait(self):
        def during(asked):
            def wait(seconds):
                threading.Timer(0.05, asked.set).start()
                core.pause(seconds)
            return wait
        row, report = self.stopped(during)
        self.assertTrue(0.04 <= row["waited_seconds"] < 1.5, row)
        self.assertRegex(report, r"\(HTTP 529\) \| waited 0(\.\d+)? s of 2 s \| retry planned, not sent")

    def test_a_stop_after_the_wait_and_before_the_call(self):
        def during(asked):
            return lambda seconds: asked.set()
        with patch.object(capacity.SHARED, "_limits", dict(capacity.SHARED._limits, model_requests=1)):
            row, report = self.stopped(during)
        self.assertIn("retry planned, not sent", report)


class NotRetried(Project):
    def test_an_answer_that_carries_a_transient_status_is_an_answer(self):
        """Only a failed response is ever classified. A reply the provider completed is used as it is."""
        state = self.run_with_provider(answer_fields={"status_code": 503}, retries=2)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(self.waits, [])
        self.assertNotIn("model_retries", state)
        self.assertEqual(self.calls("temporary_failure"), [])
        self.assertEqual(self.calls(), ["plan", "plan", "implement", "review"])  # No call was sent twice.

    def test_permanent_unknown_and_cancelled_failures_get_exactly_one_call(self):
        cases = (
            ("authentication", dict(fields={"status_code": 401}), "runner_failure"),
            ("access denied", dict(fields={"status_code": 403}), "runner_failure"),
            ("a named permanent cause beside a temporary status",
             dict(fields={"status_code": 503, "error": {"code": "permission_denied", "message": MARKER}}), "runner_failure"),
            ("invalid key", dict(exit=1, fields={"error": {"code": "invalid_api_key", "message": MARKER}}), "process"),
            ("a named permanent cause beside a server error",
             dict(fields={"status_code": 500, "error": {"code": "permission_denied", "message": MARKER}}), "runner_failure"),
            ("a server error that is not known to be temporary", dict(fields={"status_code": 501}), "runner_failure"),
            ("a bad request", dict(fields={"status_code": 400}), "runner_failure"),
            ("an unknown process failure", dict(exit=3, fields={}), "process"),
            ("a runner stopped by a signal after reporting 503", dict(die=True, fields={"status_code": 503}), "process"),
            ("a rate limit without a stated wait, which waits for the operator", dict(fields={"status_code": 429}), "rate_limit"),
            ("an exhausted quota", dict(fields={"error": {"code": "insufficient_quota"}}), "quota_exhausted"),
        )
        for name, failing, category in cases:
            with self.subTest(name):
                counter = self.root / "failed.count"
                if counter.exists():
                    counter.unlink()
                state = self.run_with_provider(dict(failing, count=99), retries=2)
                self.assertEqual((state["status"], state["failure_category"]), ("blocked", category), state.get("error"))
                self.assertEqual((self.calls(), self.waits), (["plan"], []))
                self.assertNotIn("model_retries", state)
                self.assertNotIn("Temporary model failures", bundle(state, run_directory=self.directory))
                self.assertEqual(counter.read_text(), "1")
                self.assert_no_secret(state, state["error"])

    def test_an_invalid_reply_is_corrected_with_a_changed_request_and_never_as_a_transport_retry(self):
        model = ScriptedReplies([('{"summary": "Raise the font size", "steps": [', {}), (PLAN, {})])
        state = Engine(self.settings(2), model, LocalRunner()).change(REQUEST)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(self.waits, [])
        self.assertNotIn("model_retries", state)
        self.assertEqual(model.plan_calls[0], "")
        self.assertTrue(model.plan_calls[1])  # The second request says what was wrong with the first reply.

    def test_an_unidentified_adapter_error_or_a_cancellation_is_not_retried(self):
        for error, expected in ((ConnectionError("connection reset " + MARKER), "blocked"),
                                (RuntimeError("unknown " + MARKER), "blocked")):
            with self.subTest(type(error).__name__):
                model = ScriptedReplies([(error, {})])
                state = Engine(self.settings(2), model, LocalRunner()).change(REQUEST)
                self.assertEqual((state["status"], state["failure_category"]), (expected, "model"))
                self.assertEqual((len(model.plan_calls), self.waits), (1, []))
                self.assertNotIn("model_retries", state)
                self.assertNotIn(MARKER, state["error"])
        model = Cancelled([])
        state = Engine(self.settings(2), model, LocalRunner()).change(REQUEST)
        self.assertEqual(state["status"], "interrupted")
        self.assertEqual((len(model.plan_calls), self.waits), (1, []))
        self.assertNotIn("model_retries", state)


class AdapterContract(Project):
    """What an in-process adapter reports decides: the engine never guesses that an error was temporary."""

    def test_an_adapter_that_reports_the_provider_unavailable_gets_the_bounded_wait(self):
        failure = (TemporaryFailure("Provider unavailable " + MARKER), {"category": "provider_unavailable", "status_code": 503})
        model = ScriptedReplies([failure, (PLAN, {})])
        engine = Engine(self.settings(), model, LocalRunner())
        state = engine.change(REQUEST)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual((len(model.plan_calls), self.waits), (2, [2]))
        self.assertEqual([row["outcome"] for row in state["model_retries"]], ["retried", "recovered"])
        report = bundle(state, run_directory=engine.status_path(state["id"]).parent)
        self.assertIn("cause: provider_unavailable (HTTP 503) | waited 2 s | retried", report)
        self.assertNotIn(MARKER, report)

    def test_a_temporary_failure_without_a_reported_cause_is_retried_at_once_as_before(self):
        model = ScriptedReplies([(TemporaryFailure("Runner timed out"), {}), (PLAN, {})])
        state = Engine(self.settings(), model, LocalRunner()).change(REQUEST)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual((len(model.plan_calls), self.waits), (2, []))
        self.assertEqual(state["model_retries"][0]["cause"], "temporary_failure")
        self.assertNotIn("status_code", state["model_retries"][0])

    def test_the_retry_rows_render_only_typed_facts(self):
        rows = [{"role": MARKER, "call": MARKER, "attempt": "1; " + MARKER, "cause": MARKER, "status_code": MARKER,
                 "wait_seconds": MARKER, "outcome": MARKER, "retries": MARKER, "limit": MARKER},
                {"role": "plan", "call": 2, "attempt": 2, "cause": "timeout", "outcome": "exhausted", "retries": 1,
                 "limit": 1, "error": MARKER}, MARKER]
        stopped = {"model_retries": rows, "status": "blocked", "failure_category": "temporary_failure"}
        text = "\n".join(model_retries(stopped))
        self.assertNotIn(MARKER, text)
        self.assertIn("Final cause: timeout at plan | automatic retries used: 1 of 1", text)
        # Only a run stopped on it has it as its final cause: not one that finished, or stopped later on something else.
        for later in ({"status": "ready"}, {"status": "analyzed"}, {"status": "blocked", "failure_category": "budget"},
                      {"status": MARKER, "failure_category": MARKER}):
            text = "\n".join(model_retries(dict(later, model_retries=rows)))
            self.assertNotIn("Final cause", text)
            self.assertNotIn(MARKER, text)
            self.assertIn("Last temporary failure: timeout at plan | automatic retries used: 1 of 1 | "
                          "the run went on after it", text)
        self.assertEqual(model_retries({}), [])
        self.assertEqual(model_retries({"model_retries": MARKER}), [])


class WaitingStatus(unittest.TestCase):
    def test_the_status_says_why_it_is_waiting(self):
        events = [{"stage": "model_call", "role": "review"},
                  {"stage": "temporary_failure", "role": "review", "operation": "model", "will_retry": True,
                   "cause": "provider_unavailable", "error": "x"},
                  {"stage": "model_transport", "role": "review", "category": "provider_unavailable", "status_code": 503}]
        self.assertEqual(_model_wait(events), "Retrying after a temporary provider failure")
        self.assertTrue(_model_wait(events + [{"stage": "model_call", "role": "review"}]).startswith(
            "Retrying after a temporary provider failure"))
        events[1]["will_retry"] = False
        self.assertIsNone(_model_wait(events))


if __name__ == "__main__":
    unittest.main()
