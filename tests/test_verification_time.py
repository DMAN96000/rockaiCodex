"""What a check that runs out of time leaves behind, and what it never becomes.

The unittest runs, Git and the local runner are real, in temporary fictional projects. Model replies are scripted.
A partial run is a diagnosis: which tests completed, how long they took, which one was running. It is never a result,
never the implementer's to correct while nothing says the candidate is slower, and it never costs the candidate.
"""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from rockflow.core import Check, LocalRunner, Result
from rockflow.workspace import live_stage, task_status
from test_check_discovery import DISCOVER, Case
import test_protected_expectations as pinned
from test_resume_blocked import Stopped

HANGS = ("import time, unittest\n\n\nclass Order(unittest.TestCase):\n    def test_a_first(self):\n        pass\n\n"
         "    def test_b_second(self):\n        \"\"\"Has a description.\"\"\"\n\n"
         "    def test_c_waits(self):\n        time.sleep(60)\n\n    def test_d_never(self):\n        pass\n")
REQUEST = pinned.UnchangedFailures.REQUEST
IVY = dict(path=pinned.SOURCE, old="    return text.capitalize()\n",
           new='    return text.capitalize().replace("Ivy", "IVY")\n')
TEST = pinned.UnchangedFailures.TEST


class PartialRuns(Case):
    def timed_out(self, **check):
        engine = self.project({"tests/test_order.py": HANGS},
                              dict(dict(argv=DISCOVER + ["-s", "tests"], timeout=3), **check))
        report = engine.validate_checks()
        return report["checks"][0], self.root / "runs" / "check-runs"

    def test_a_check_out_of_time_says_what_completed_and_what_was_running(self):
        row, runs = self.timed_out()
        self.assertEqual((row["result"], row["code"]), ("timed_out", None))
        partial = row["partial_run"]
        self.assertEqual((partial["completed"], partial["last_completed"], partial["running"]),
                         (2, "test_order.Order.test_b_second", "test_order.Order.test_c_waits"))
        self.assertGreaterEqual(partial["elapsed_seconds"], 3)
        self.assertIn("2 tests had completed", row["error"])
        self.assertIn("test_order.Order.test_c_waits", row["error"])
        kept, = runs.glob("*/partial-*.json")
        self.assertEqual(json.loads(kept.read_text())["completed"],
                         {"test_order.Order.test_a_first": "ok", "test_order.Order.test_b_second": "ok"})

    def test_a_partial_run_supplies_no_evidence(self):
        row, _ = self.timed_out()
        self.assertEqual((row["output"], row["tests_run"], row["inventory_complete"], row["unittest_outcomes"],
                          row["verified"]), ("", None, False, {}, False))
        self.assertNotIn("test_counts", row)

    def test_a_hidden_check_names_no_test(self):
        row, runs = self.timed_out(visibility="hidden", baseline=False)
        self.assertEqual(set(row["partial_run"]), {"completed", "elapsed_seconds"})
        self.assertNotIn("test_order", json.dumps(row["partial_run"]) + row["error"])
        self.assertEqual(list(runs.glob("*/partial-*.json")), [])

    def test_a_command_that_is_not_unittest_only_reports_its_time(self):
        row, _ = self.timed_out(argv=["{python}", "-c", "import time; print('x', flush=True); time.sleep(60)"], timeout=1)
        self.assertEqual((row["result"], row["output"]), ("timed_out", ""))
        self.assertNotIn("partial_run", row)

    def test_the_time_limit_still_ends_the_whole_process_group(self):
        source = "import subprocess, sys, time\nsubprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\ntime.sleep(60)\n"
        result = LocalRunner().run(Check("sleep", (sys.executable, "-c", source), "static", timeout=1),
                                   self.root / "app" if (self.root / "app").mkdir() is None else None)
        self.assertEqual((result.code, result.stopped, result.output), (None, "timeout", ""))


class Progress(Case):
    """What a person sees while a long check runs. An estimate is given only where the same tests were measured."""

    def test_a_running_check_reports_its_tests_and_time(self):
        with patch("rockflow.engine.PROGRESS_SECONDS", 1):
            row = self.project({"tests/test_order.py": HANGS}, dict(argv=DISCOVER + ["-s", "tests"], timeout=4)
                               ).validate_checks()["checks"][0]
        self.assertEqual(row["result"], "timed_out")
        events = [json.loads(line) for line in next((self.root / "runs" / "check-runs").glob("*/events.jsonl")).read_text().splitlines()]
        shown = [event for event in events if event["stage"] == "check_progress"]
        self.assertGreaterEqual(len(shown), 2)
        self.assertEqual((shown[-1]["done"], shown[-1]["timeout"]), (2, 4))
        self.assertNotIn("remaining_seconds", shown[-1])
        self.assertNotIn("total", shown[-1])

    def test_the_estimate_is_the_measured_time_of_the_same_tests(self):
        engine = self.project({"tests/test_order.py": HANGS}, dict(argv=DISCOVER + ["-s", "tests"]))
        notes, clock = [], [0.0]
        record = SimpleNamespace(state=dict(base="b", baseline_checks={"check-1": dict(
            inventory_complete=True, elapsed_seconds=60, unittest_outcomes=dict.fromkeys("abcd"))}),
            note=lambda stage, **details: notes.append(details), ended=lambda: False)
        with patch("rockflow.engine.time.monotonic", lambda: clock[0]):
            progress = engine._progress(record, "candidate", engine.cfg.checks[0])
            for clock[0] in (20.0, 22.0, 90.0):
                progress(b"test_a (test_order.Order) ... ok\n")
        self.assertEqual([(n["done"], n["total"], n.get("remaining_seconds")) for n in notes], [(1, 4, 40), (1, 4, None)])

    def test_the_dashboard_says_how_far_a_check_is(self):
        for details, said in (
                (dict(done=812, total=1445, elapsed_seconds=320, remaining_seconds=250),
                 "Running the checks · 812 of 1,445 tests · 5m 20s elapsed · about 4m 10s left"),
                (dict(done=1, elapsed_seconds=9), "Running the checks · 1 test · 9s elapsed"),
                (dict(elapsed_seconds=70), "Running the checks · 1m 10s elapsed")):
            with self.subTest(said=said):
                (self.root / "events.jsonl").write_text(json.dumps(dict(details, stage="check_progress")) + "\n")
                self.assertEqual(live_stage({}, self.root), ("checking", said))


class OutOfTime(Stopped):
    """One small change in the fictional nursery project, whose suite runs out of time on one of the two versions."""
    corrections = 3

    def stop_on(self, wanted, elapsed=0.0, times=1):
        """The real runner, except that the numbered whole-suite runs in `wanted` run out of time."""
        actual, self.runs, clock = LocalRunner.run, [], [0.0]

        def limited(runner, check, snapshot, **options):
            self.runs.append(check.argv)
            clock[0] += elapsed
            options.pop("progress", None)
            if len(self.runs) in wanted:
                clock[0] += check.timeout
                return Result(None, "", f"Timed out after {check.timeout} seconds", stopped="timeout",
                              partial="test_a (test_tags.Tags) ... ok\ntest_b (test_tags.Tags) ... ")
            return actual(runner, check, snapshot, **options)

        for patcher in (patch.object(LocalRunner, "run", limited),
                        patch("rockflow.engine.time.monotonic", lambda: clock[0])):
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_an_original_out_of_time_stops_before_the_implementer_is_asked(self):
        self.stop_on({1})
        self.use(IVY, TEST)
        blocked = self.ws.send(self.chat, REQUEST)
        self.assertEqual((blocked["status"], blocked["failure_category"]), ("blocked", "verification"), blocked.get("error"))
        self.assertEqual((self.model.implement_calls, blocked["attempts"]), (0, []))
        for said in ("original code", "test_tags.Tags.test_b", "Nothing was implemented", "time limit"):
            self.assertIn(said, blocked["error"])
        self.assertTrue(task_status(self.ws.view(self.chat)["turns"][-1])["continuable"])
        pending = self.ws.send(self.chat, "continue")
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.assertEqual(self.model.implement_calls, 1)

    def candidate(self, wanted, elapsed):
        self.stop_on(wanted, elapsed)
        self.use(IVY, TEST)
        pending = self.ws.send(self.chat, REQUEST)
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        return self.ws.send(self.chat, f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")

    def test_a_candidate_out_of_time_is_kept_and_not_sent_back_to_the_implementer(self):
        """The original needed most of the limit too, so nothing says this change is what ran out of time."""
        blocked = self.candidate({2}, elapsed=110.0)
        self.assertEqual((blocked["status"], blocked["failure_category"]), ("blocked", "verification"), blocked.get("error"))
        self.assertEqual(self.model.implement_calls, 1)
        self.assertIn("neither passed nor failed", blocked["error"])
        self.assertIn("test_tags.Tags.test_b", blocked["error"])
        self.assertNotIn(blocked["checkpoint"], blocked.get("failed_trees", {}))
        self.assertFalse(blocked.get("commit"))
        self.assertTrue(self.ws.engine("nursery").candidate_report(blocked["id"])["source"]["recoverable"])

        ready = self.ws.send(self.chat, "continue")

        self.assertEqual((ready["status"], ready["id"]), ("ready", blocked["id"]), ready.get("error"))
        self.assertEqual(ready["candidate_tree"], blocked["checkpoint"])  # The same source, checked in full.
        self.assertEqual(self.model.implement_calls, 1)
        self.assertEqual(ready["attempts"][-1]["checks"][0]["result"], "passed")

    def test_a_candidate_far_slower_than_its_original_is_the_implementers_to_correct(self):
        """The original finished well inside the limit: the measurement itself points at the change."""
        self.candidate({2}, elapsed=5.0)
        self.assertGreater(self.model.implement_calls, 1)

    def test_a_check_never_measured_on_the_original_goes_to_the_implementer_as_before(self):
        engine = self.ws.engine("nursery")
        row = dict(name="script", result="timed_out", timeout=60)
        self.assertEqual(engine._out_of_time([row], {}), [])
        self.assertEqual(engine._out_of_time([row], {"script": dict(code=0, elapsed_seconds=50)}), [row])


if __name__ == "__main__":
    unittest.main()
