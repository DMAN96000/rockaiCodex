"""What RockFlow does less often, and what must be exactly as it was all the same."""
import contextlib
from dataclasses import replace as dataclass_with
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from unittest.mock import patch

from rockflow import capacity, core, engine, suites, troubleshooting
from rockflow.core import LocalRunner, Record, Result, Stop, load, save
from rockflow.workspace import live_stage
from test_check_discovery import PASSING
import test_protected_expectations as pinned
from test_resume_blocked import Stopped
import test_verification_coverage as coverage  # Not its classes: a test found through two modules cannot run by itself.
from test_verification_workflow import approval


class RunRecords(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = Path(folder.name)
        self.record = Record(self.directory, {"id": "one", "attempts": []})

    def events(self):
        return [json.loads(line) for line in (self.directory / "events.jsonl").read_text().splitlines()]

    def test_a_git_command_that_changed_nothing_in_the_run_does_not_rewrite_its_record(self):
        self.record.note("started")
        with mock.patch.object(core, "save", wraps=core.save) as save:
            for _ in range(20):
                self.record.note("git", argv=["git", "status"])
                self.record.note("git_result", command="status", code=0)
        self.assertEqual(save.call_count, 0)
        self.assertEqual(len(self.events()), 41)  # Every command is still an event.

    def test_a_change_made_since_is_on_disk_before_the_next_git_command_runs(self):
        self.record.note("started")
        self.record.state["attempts"].append({"tree": "abc"})
        self.record.note("git", argv=["git", "commit"])
        self.assertEqual(load(self.record.path)["attempts"], [{"tree": "abc"}])

    def test_every_other_stage_is_written(self):
        self.record.note("started")
        self.record.note("check_result", code=0)
        self.assertEqual(load(self.record.path)["stage"], "check_result")

    def test_a_removed_or_replaced_record_is_written_again(self):
        self.record.note("started")
        self.record.path.unlink()
        self.record.note("git", argv=["git", "status"])
        self.assertEqual(load(self.record.path)["id"], "one")


class BesideTheImplementer(Stopped):
    """The original's suite is held back until the scripted implementer is asked, or for as long as a test says."""
    corrections = 1
    IVY, TEST = coverage.Focused.IVY, pinned.UnchangedFailures.TEST

    def setUp(self):
        super().setUp()
        self.release, self.finished = Path(self.config.parent / "release"), []
        actual = LocalRunner.run
        self.original = lambda run: run()

        def held(runner, check, snapshot, progress=None, **options):
            if len(self.ran) == 0:
                self.ran.append(check.name)
                deadline = time.monotonic() + 30
                while not self.release.exists():
                    if progress:
                        progress(b"")  # Raises when nobody waits for this run any more.
                    self.assertLess(time.monotonic(), deadline)
                    time.sleep(0.02)
                result = self.original(lambda: actual(runner, check, snapshot, **options))
                self.finished.append("original")
                return result
            return actual(runner, check, snapshot, progress=progress, **options)

        for patcher in (patch.object(LocalRunner, "run", held), patch.object(engine, "ORIGINAL_SECONDS", 0.05)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def asked(self, *edits, answer=None):
        model, test = self.use(*(edits or (self.IVY, self.TEST))), self
        actual = model.complete

        def complete(role, system, ctx):
            if role == "implement" and ctx["observations"]:
                test.assertEqual(test.finished, [] if not test.release.exists() else test.finished)
                test.release.touch()
                if answer:
                    return answer
            return actual(role, system, ctx)
        model.complete = complete
        return model

    def test_the_implementer_works_while_the_original_runs_and_nothing_of_the_candidate_runs_before_it_is_complete(self):
        model = self.asked()
        pending = self.ws.send(self.chat, pinned.UnchangedFailures.REQUEST)
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.assertEqual(self.finished, ["original"])
        ctx = model.contexts["implement"]
        self.assertEqual(ctx["original_checks_running"]["names"], [pending["selected_checks"][0]["name"]])
        self.assertEqual(ctx["baseline_checks"], [])
        original, = pending["baseline_checks"].values()
        self.assertEqual((original["code"], original["tree"]), (0, self.base))
        self.assert_nothing_ran(pending)
        self.assertIn("original_beside", self.stages(pending))
        ready = self.ws.send(self.chat, approval(pending))
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertNotIn("original_checks_running", model.reviewed[-1])
        self.assertTrue(model.reviewed[-1]["baseline_checks"])

    def test_an_original_out_of_time_stops_before_the_candidate_runs_and_the_candidate_is_kept(self):
        model = self.asked()
        self.original = lambda run: Result(None, "", "Timed out after 60 seconds", stopped="timeout",
                                           partial="test_a (test_tags.Tags) ... ok\ntest_b (test_tags.Tags) ... ")
        blocked = self.ws.send(self.chat, pinned.UnchangedFailures.REQUEST)
        self.assertEqual((blocked["status"], blocked["failure_category"]), ("blocked", "verification"), blocked.get("error"))
        self.assertIn("The candidate is kept as staged", blocked["error"])
        self.assertIn('"workers": 1', blocked["error"])
        self.assertEqual(len(self.ran), 1)  # Only the original, once.
        pending = self.ws.send(self.chat, "continue")
        self.assertEqual((pending["status"], pending["id"]), ("needs_input", blocked["id"]), pending.get("error"))
        self.assertEqual(pending["test_review_tree"], blocked["checkpoint"])
        self.assertEqual(model.implement_calls, 1)  # It was not written again.

    def test_a_question_ends_the_run_of_the_original(self):
        model = self.asked()
        actual = model.complete

        def complete(role, system, ctx):
            return {"question": "Which Ivy?"} if role == "implement" else actual(role, system, ctx)
        model.complete = complete
        pending = self.ws.send(self.chat, pinned.UnchangedFailures.REQUEST)
        self.assertEqual((pending["status"], pending["question"]), ("needs_input", "Which Ivy?"))
        self.assertEqual((self.finished, pending["baseline_checks"]), ([], {}))

    def test_a_failure_of_the_runner_beside_the_implementer_is_reported_in_the_run(self):
        self.asked()

        def broken(run):
            raise OSError("No space left")
        self.original = broken
        blocked = self.ws.send(self.chat, pinned.UnchangedFailures.REQUEST)
        self.assertEqual(blocked["status"], "blocked")
        self.assertIn("OSError", blocked["error"])
        self.assertTrue(blocked["checkpoint"])

    def test_the_page_shows_what_the_run_does_and_then_what_it_waits_for(self):
        events = [dict(stage="model_call", role="implement", time=core.now()),
                  dict(stage="check_progress", beside=True, done=3, elapsed_seconds=70)]

        def shown(*rows):
            (self.config.parent / "events.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
            return live_stage({"attempts": []}, self.config.parent)
        self.assertEqual(shown(dict(stage="original_beside"), *events)[0], "implementing")
        stage, detail = shown(events[0], dict(stage="original_wait"), events[1])
        self.assertEqual(stage, "checking")
        self.assertIn("original", detail)
        self.assertIn("3 tests", detail)
        held = dict(stage="waiting", waiting_for="checks", beside=True)
        began = dict(stage="original_beside")
        self.assertIn("another project", shown(dict(stage="planned"), held)[1])  # Nothing else goes on yet.
        self.assertEqual(shown(held, began)[0], "implementing")
        self.assertIn("another project", shown(held, began, dict(stage="original_wait"), held)[1])
        self.assertEqual(shown(dict(stage="planned"), events[1])[0], "checking")
        record = Record(self.config.parent, {"id": "one", "attempts": []})
        (self.config.parent / "events.jsonl").unlink()
        record.note("original_beside")
        record.note("model_call", role="implement")
        aside = core.Aside(record)
        for _ in range(900):  # Git's own events of a suite of many files would push the rest out of what is read.
            aside.note("git", argv=["git", "x" * 80])
            aside.note("git_result", code=0)
        self.assertEqual(live_stage({"attempts": []}, self.config.parent)[0], "implementing")

    def test_a_long_implementation_keeps_its_stage(self):
        record = Record(self.config.parent, {"id": "one", "attempts": []})
        record.note("original_beside")
        for _ in range(500):  # Its own reading writes many events too, so the mark above is out of what is read.
            record.note("git", argv=["git", "x" * 80])
            record.note("git_result", code=0)
        record.note("model_call", role="implement")
        core.Aside(record).note("check_progress", done=3, elapsed_seconds=70)
        self.assertEqual(live_stage({"attempts": []}, self.config.parent)[0], "implementing")

    def test_what_ended_starts_no_further_check(self):
        aside, seen = core.Aside(Record(self.config.parent, {"id": "one"})), []
        beside = engine._Beside(aside, {}, [("one", lambda record: (seen.append(1), record.end())), ("two", lambda record: seen.append(2))])
        beside.thread.join(5)
        self.assertEqual(seen, [1])


class KeptTestFiles(coverage.Focused):
    """A test file that passed on a tree is not run again for that tree. Everything it depended on must be the same."""
    extra_files = {"tests/test_other.py": PASSING.replace("Counts", "Other"),
                   "tests/test_third.py": PASSING.replace("Counts", "Third")}

    def configure(self, **options):
        super().configure(**dict(dict(focused=[], workers=1), **options))
        raw = load(self.config)
        if raw["checks"][0].get("focused") == []:
            del raw["checks"][0]["focused"]
            save(self.config, raw)

    def limited(self, *stopped):
        """The real runner, except that these started test files run out of time. Numbered over all runs."""
        self.files, self.stopped, actual = [], stopped, LocalRunner.run
        if getattr(actual, "limited", False):
            return

        def run(runner, check, snapshot, **options):
            self.files.append(check.argv[-1] if check.argv[-1].startswith("test_") else next(
                arg for arg in check.argv if arg.startswith("test_")))
            if len(self.files) in self.stopped:
                return Result(None, "", f"Timed out after {check.timeout} seconds", stopped="timeout")
            return actual(runner, check, snapshot, **options)
        run.limited = True
        patcher = patch.object(LocalRunner, "run", run)
        patcher.start()
        self.addCleanup(patcher.stop)

    def start(self):
        self.use(self.IVY, pinned.UnchangedFailures.TEST)
        return self.ws.send(self.chat, pinned.UnchangedFailures.REQUEST)

    def candidate_out_of_time(self):
        self.limited()
        pending = self.start()
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        original = len(self.files)
        self.limited(2)
        with patch.object(engine.Engine, "_out_of_time", lambda engine, rows, baseline: rows):
            blocked = self.ws.send(self.chat, approval(pending))
        self.assertEqual(blocked["status"], "blocked", blocked.get("error"))
        self.assertIn("test files that passed are kept", blocked["error"])
        return blocked, original, list(self.files)

    def test_continue_runs_only_the_files_that_did_not_finish(self):
        blocked, original, first = self.candidate_out_of_time()
        self.limited()
        ready = self.ws.send(self.chat, "continue")
        self.assertEqual((ready["status"], ready["candidate_tree"]), ("ready", blocked["checkpoint"]), ready.get("error"))
        row = ready["attempts"][-1]["checks"][0]
        self.assertEqual(row["files_kept"]["files"], len(first) - 1)
        self.assertLessEqual(row["ran_seconds"], row["elapsed_seconds"])
        self.assertEqual(self.files[0], first[1])
        self.assertFalse(set(self.files) & set(first) - {first[1], "test_requested_label.py"})  # That one is compared too.
        self.assertTrue(row["inventory_complete"])
        self.assertEqual(row["collected"], len(row["unittest_outcomes"]))  # Every test has an outcome of its own.

    def interrupted_after_its_checks(self):
        """(the run stopped with its checks passed because the reviewer was away, its file of kept checks)."""
        self.chat = self.ws.create_conversation("nursery")["id"]
        self.unavailable(self.IVY, pinned.UnchangedFailures.TEST)
        blocked = self.ws.send(self.chat, approval(self.ws.send(self.chat, pinned.UnchangedFailures.REQUEST)))
        self.assertIn("Reviewer offline", blocked["error"])
        return blocked, Path(blocked["checkout"]).parent / "check_results.json"

    def test_an_intact_kept_check_answers_continue(self):
        for options in (None, {}, dict(workers=1, focused=[self.area])):
            with self.subTest(options=options):
                self.configure(**options or {})
                if options is None:  # The whole suite in one process.
                    raw = load(self.config)
                    del raw["checks"][0]["workers"]
                    save(self.config, raw)
                blocked, _ = self.interrupted_after_its_checks()
                if options is not None:
                    self.limited()
                again = self.ws.send(self.chat, "continue")
                self.assertEqual(again["status"], "ready", again.get("error"))
                self.assertIn("check_reused", self.stages(again))
                if options is not None:  # The new test is still compared with the original by itself.
                    self.assertLessEqual(set(self.files), {"test_requested_label.py"})
                self.assertEqual(again["attempts"][-1]["checks"][0]["unittest_outcomes"],
                                 blocked["attempts"][-1]["checks"][0]["unittest_outcomes"])

    def test_a_kept_check_that_is_not_complete_evidence_runs_again(self):
        """Also with a digest that fits: a record must show this very check, complete and passing, by itself."""
        def lose(row):
            row["unittest_outcomes"].popitem()

        def lose_and_count(row):
            lose(row)
            for name in ("tests_run", "collected"):
                row[name] = len(row["unittest_outcomes"])
            row["test_counts"]["passed"] = row["tests_run"]

        def fail(row):
            next(iter(row["unittest_outcomes"].values()))["status"] = "FAIL"
        damages = dict(
            none_run=lambda row: row.update(tests_run=0), lost=lose, lost_and_counted=lose_and_count, failed=fail,
            skipped=lambda row: row.update(tests_skipped=1), counts=lambda row: row["test_counts"].update(passed=0),
            code=lambda row: row.update(code=False), error=lambda row: row.update(error="Stopped"),
            incomplete=lambda row: row.update(inventory_complete=False), command=lambda row: row.update(argv=["true"]),
            check=lambda row: row.update(check_id="other"), tree=lambda row: row.update(tree="0" * 40),
            no_cases=lambda row: row.pop("unittest_outcomes"),
            no_tests=lambda row: (row.pop("unittest_outcomes"), row.update(tests_run=0, inventory_complete=False, test_counts={})),
            result=lambda row: row.update(result="failed"), started=lambda row: row.update(runner_invoked=False))
        for name, damage in dict(damages, environment=None, digest=None).items():
            with self.subTest(name):
                blocked, path = self.interrupted_after_its_checks()
                kept = load(path)
                self.assertTrue(kept)
                for record in kept.values():
                    if name == "environment":
                        record["environment"] = "0" * 64
                    else:
                        (damage or damages["none_run"])(record["outcome"])
                    if name != "digest":
                        record["digest"] = suites.record_digest(record)
                save(path, kept)
                again = self.ws.send(self.chat, "continue")
                self.assertEqual(again["status"], "ready", again.get("error"))
                self.assertNotIn("check_reused", self.stages(again))
                before, after = [run["attempts"][-1]["checks"][0] for run in (blocked, again)]
                for field in ("tests_run", "tests_skipped", "test_counts", "unittest_outcomes", "tree", "argv", "result"):
                    self.assertEqual(after[field], before[field], field)

    def one_process(self):
        self.configure()
        raw = load(self.config)
        del raw["checks"][0]["workers"]
        save(self.config, raw)

    def test_a_suite_in_one_process_that_lost_a_test_runs_again(self):
        self.one_process()
        blocked, path = self.interrupted_after_its_checks()
        kept = load(path)
        for record in kept.values():
            row = record["outcome"]
            row["unittest_outcomes"].popitem()
            row["tests_run"] = row["test_counts"]["passed"] = len(row["unittest_outcomes"])
            record["digest"] = suites.record_digest(record)
        save(path, kept)
        again = self.ws.send(self.chat, "continue")
        self.assertEqual(again["status"], "ready", again.get("error"))
        self.assertNotIn("check_reused", self.stages(again))

    def test_skips_and_expected_failures_do_not_keep_a_whole_suite_from_being_used(self):
        self.extra_files = dict(self.extra_files, **{"tests/test_mixed.py": (
            "import unittest\n\n\n@unittest.skip('later')\nclass Later(unittest.TestCase):\n    def test_a(self):\n        pass\n\n\n"
            "class Mixed(unittest.TestCase):\n    def test_sub(self):\n        \"\"\"Said in words.\"\"\"\n        with self.subTest(1):\n"
            "            pass\n\n    def test_skip(self):\n        self.skipTest('now')\n\n    @unittest.expectedFailure\n"
            "    def test_known(self):\n        self.fail()\n")})
        for name, text in self.extra_files.items():
            (self.repo.root / name).write_text(text)
        self.repo.git("add", ".")
        self.repo.git("commit", "-qm", "Tests of every kind")
        self.base = self.repo.head("main")
        self.one_process()
        self.interrupted_after_its_checks()
        again = self.ws.send(self.chat, "continue")
        self.assertEqual(again["status"], "ready", again.get("error"))
        self.assertIn("check_reused", self.stages(again))

    def test_a_file_nobody_can_read_and_a_full_disk_run_the_check_again(self):
        blocked, path = self.interrupted_after_its_checks()
        path.write_text("[" * 200000)
        again = self.ws.send(self.chat, "continue")
        self.assertEqual(again["status"], "ready", again.get("error"))
        self.interrupted_after_its_checks()
        with patch.object(engine.Engine, "_kept_identity", side_effect=[OSError("No space left"), dict(key="x")]):
            again = self.ws.send(self.chat, "continue")
        self.assertEqual(again["status"], "ready", again.get("error"))

    def test_a_declared_program_that_cannot_be_found_leaves_no_kept_result(self):
        self.configure(reuse_baseline=["a-program-that-is-not-here"])
        self.interrupted_after_its_checks()
        self.limited()
        again = self.ws.send(self.chat, "continue")
        self.assertEqual(again["status"], "ready", again.get("error"))
        self.assertNotIn("check_reused", self.stages(again))
        self.assertTrue(self.files)

    def test_a_damaged_kept_check_runs_again(self):
        for damage in (lambda key: "x", lambda key: {"kept_as": key}):
            self.chat = self.ws.create_conversation("nursery")["id"]
            self.unavailable(self.IVY, pinned.UnchangedFailures.TEST)
            pending = self.ws.send(self.chat, pinned.UnchangedFailures.REQUEST)
            blocked = self.ws.send(self.chat, approval(pending))
            path = Path(blocked["checkout"]).parent / "check_results.json"
            kept = load(path)
            self.assertTrue(kept)
            save(path, {key: damage(key) for key in kept})
            again = self.ws.send(self.chat, "continue")
            self.assertEqual(again["status"], "ready", again.get("error"))
            self.assertNotIn("check_reused", self.stages(again))

    def test_a_kept_file_of_another_tree_is_not_used(self):
        blocked, _, first = self.candidate_out_of_time()
        for path in (Path(blocked["checkout"]).parent / "test_files").glob("*/*.json"):
            kept = load(path)  # As if the folder of another tree or command had been copied here.
            kept["key"] = "0" * 64
            save(path, dict(kept, digest=suites.record_digest(kept)))
        self.limited()
        ready = self.ws.send(self.chat, "continue")
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertNotIn("files_kept", ready["attempts"][-1]["checks"][0])

    def test_an_altered_record_or_another_environment_runs_every_file(self):
        for name in ("altered", "environment"):
            with self.subTest(name):
                self.chat = self.ws.create_conversation("nursery")["id"]
                blocked, _, first = self.candidate_out_of_time()
                kept = list((Path(blocked["checkout"]).parent / "test_files").glob("*/*.json"))
                self.assertTrue(kept)
                fingerprint = LocalRunner.fingerprint
                changed = {}
                if name == "altered":
                    for path in kept:
                        row = load(path)
                        row["row"]["tests_run"] += 1
                        save(path, row)
                else:
                    changed = dict(installed="0" * 64)
                self.limited()
                with patch.object(LocalRunner, "fingerprint", lambda r, c: dict(fingerprint(r, c), **changed)):
                    ready = self.ws.send(self.chat, "continue")
                self.assertEqual(ready["status"], "ready", ready.get("error"))
                self.assertNotIn("files_kept", ready["attempts"][-1]["checks"][0])
                self.assertLessEqual(set(first), set(self.files))

    def accepted(self):
        run = self.ready(self.IVY, pinned.UnchangedFailures.TEST)
        self.assertEqual(run["status"], "ready", run.get("error"))
        preview = self.ws.acceptance("nursery", run["id"], include_diff=True)
        self.ws.accept("nursery", run["id"], run["commit"], preview_id=preview["preview_id"])
        self.chat = self.ws.create_conversation("nursery")["id"]
        self.limited()
        self.use(dict(path=pinned.SOURCE, old='"IVY")', new='"IVY").replace("Oak", "OAK")'), dict(
            path="tests/test_oak.py", old="", new=PASSING.replace("Counts", "Oak")))
        pending = self.ws.send(self.chat, "Add an Oak rule to labels.py that writes Oak in capitals.")
        return run, pending

    def test_after_accept_the_next_original_is_what_the_accepted_candidate_already_showed(self):
        self.configure(reuse_baseline=[])
        run, pending = self.accepted()
        self.assertEqual(self.files, [], pending.get("error"))
        original, = pending["baseline_checks"].values()
        self.assertEqual((original["code"], original["tree"]), (0, run["commit"]))
        self.assertEqual(original["files_kept"]["files"], len(original["groups"]))
        self.assertEqual({row["kept_from"]["run"] for row in original["groups"]}, {run["id"]})

    def test_a_result_put_together_from_kept_files_is_as_old_as_the_oldest_of_them(self):
        self.configure(reuse_baseline=[])
        folder = self.ws.engine("nursery").cfg.storage / "baselines"
        earlier = (datetime.now(timezone.utc) - timedelta(hours=23)).isoformat(timespec="seconds")
        limited = self.limited

        def aged():
            for path in folder.glob("*/*.json"):
                kept = dict(load(path), time=earlier)
                save(path, dict(kept, digest=suites.record_digest(kept)))
            for path in folder.glob("*.json"):
                path.unlink()
            limited()
        with patch.object(self, "limited", aged):
            _, pending = self.accepted()
        self.assertEqual(self.files, [], pending.get("error"))
        self.assertEqual({load(path)["time"] for path in folder.glob("*.json")}, {earlier})  # Not one day more from now.

    def test_a_result_from_before_a_continue_is_not_kept_for_other_runs(self):
        self.configure(reuse_baseline=[], workers=1)
        raw = load(self.config)
        del raw["checks"][0]["workers"]
        save(self.config, raw)
        self.chat = self.ws.create_conversation("nursery")["id"]
        actual = engine.Engine._run_check

        def older(subject, *args, **options):  # What a check kept in the run looks like: observed before this call.
            return dict(actual(subject, *args, **options), observed="2026-01-01T00:00:00+00:00")
        with patch.object(engine.Engine, "_run_check", older):
            run = self.ready(self.IVY, pinned.UnchangedFailures.TEST)
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(list((self.ws.engine("nursery").cfg.storage / "baselines").glob("*.json")), [])

    def test_an_old_folder_that_another_task_removes_first_fails_nothing(self):
        folder, row = self.config.parent / "kept" / "one", dict(code=0, inventory_complete=True, error="", evidence_error="")
        old = folder.parent / "old"
        old.mkdir(parents=True)
        os.utime(old, (0, 0))
        with patch("rockflow.suites.shutil.rmtree", side_effect=FileNotFoundError):
            suites.keep_file([(folder, True, "run")], "tests/test_a.py", row)
        with patch("rockflow.suites.save", side_effect=OSError("No space left on device")):
            suites.keep_file([(folder, True, "run")], "tests/test_a.py", row)

    def test_without_the_owners_reuse_the_next_original_runs(self):
        run, pending = self.accepted()
        self.assertTrue(self.files)

    def test_a_suite_in_one_process_is_kept_after_accept_too(self):
        self.configure(reuse_baseline=[], workers=1)
        raw = load(self.config)
        del raw["checks"][0]["workers"]
        save(self.config, raw)
        self.chat = self.ws.create_conversation("nursery")["id"]
        run, pending = self.accepted()
        self.assertEqual(self.files, [], pending.get("error"))
        original, = pending["baseline_checks"].values()
        self.assertEqual((original["tree"], original["reused_from"]["run"]), (run["commit"], run["id"]))

    def test_a_candidate_is_never_answered_from_another_run(self):
        self.configure(reuse_baseline=[])
        first = self.ready(self.IVY, pinned.UnchangedFailures.TEST)
        self.chat = self.ws.create_conversation("nursery")["id"]
        self.limited()
        second = self.ready(self.IVY, pinned.UnchangedFailures.TEST)
        self.assertEqual(second["candidate_tree"], first["candidate_tree"])
        self.assertNotIn("files_kept", second["attempts"][-1]["checks"][0])
        self.assertLessEqual({"test_labels.py", "test_requested_label.py", "test_other.py"}, set(self.files))


class SharedMachine(unittest.TestCase):
    """One project's long suite and another project's short check, with one place for checks."""

    def test_a_short_check_goes_between_two_test_files_of_a_long_one(self):
        shared, order, noted = capacity.Capacity(poll=0.01, turn_seconds=0), [], []
        ready = threading.Event()

        def short():
            ready.set()
            with shared.check(lambda limit: None):
                order.append("short")
                time.sleep(0.05)

        with shared.check(noted.append) as turn:
            self.assertFalse(turn.wanted())
            other = threading.Thread(target=short)
            other.start()
            ready.wait(5)
            while not turn.wanted():
                time.sleep(0.01)
            order.append("first file")
            paused = turn.give()
            order.append("second file")
        other.join(5)
        self.assertEqual(order, ["first file", "short", "second file"])
        self.assertGreaterEqual(paused, 0.04)  # Not counted against the long check's time limit.
        self.assertEqual(noted, ["checks", None])
        self.assertEqual(shared.in_use()["checks"], 0)

    def test_a_check_keeps_its_place_for_a_while_before_it_is_asked_for_it(self):
        time_now = [0.0]
        shared = capacity.Capacity(clock=lambda: time_now[0], poll=0.01)
        with shared.check(lambda limit: None) as turn:
            other = threading.Thread(target=lambda: shared.check(lambda limit: None).__enter__())
            other.start()
            while not shared._line["checks"]:
                time.sleep(0.01)
            self.assertFalse(turn.wanted())
            time_now[0] = capacity.TURN_SECONDS
            self.assertTrue(turn.wanted())
        other.join(5)

    def test_two_suites_side_by_side_each_keep_their_workers_and_their_time_limit(self):
        """Alone each takes 0.8 seconds of its 1.5. What the other one costs is not counted against it."""
        for turn_seconds in (0, 30):
            shared, found = capacity.Capacity(poll=0.01, turn_seconds=turn_seconds), {}

            def suite(name):
                subject = engine.Engine.__new__(engine.Engine)
                subject.runner = mock.Mock(run=lambda part, snapshot, progress: time.sleep(0.2) or Result(0, "", output_complete=True))
                subject._row = lambda *args, **options: dict(code=0, unittest_outcomes={}, elapsed_seconds=0.2, error="",
                                                             inventory_complete=False)
                repo = mock.Mock(snapshot=lambda tree, folder: contextlib.nullcontext("/"))
                check = core.Check.parse(dict(name="t", argv=["python", "-m", "unittest", "discover"], workers=4,
                                              baseline=True, visibility="visible", kind="behavioral", purpose="p",
                                              applies_when="a", failure_report="f"))
                with shared.check(lambda limit: None) as turn:
                    found[name] = subject._run_groups(repo, mock.Mock(state={}), "tree", dataclass_with(check, timeout=1.5),
                                                      {f"tests/test_{n}.py": ["x"] for n in range(16)},
                                                      lambda *args: None, {}, (), turn)
            both = [threading.Thread(target=suite, args=(name,)) for name in "ab"]
            with patch.object(engine, "replace", lambda subject, **change: subject):  # Once: both threads share it.
                for thread in both:
                    thread.start()
                for thread in both:
                    thread.join(30)
            with self.subTest(turn_seconds=turn_seconds):
                self.assertEqual({name: (result.code, left) for name, (result, left) in found.items()},
                                 {"a": (0, []), "b": (0, [])})

    def test_a_wait_nobody_needs_ends_and_leaves_no_place_taken(self):
        shared, over = capacity.Capacity(poll=0.01), []
        with shared.check(lambda limit: None):
            timer = threading.Timer(0.05, over.append, (True,))
            timer.start()
            with self.assertRaises(Stop), shared.check(lambda limit: None, lambda: bool(over)):
                self.fail("The place was taken")
        self.assertEqual(shared.in_use()["checks"], 0)
        with shared.check(lambda limit: None):
            self.assertEqual(shared.in_use()["checks"], 1)


class FailedFirst(Stopped):
    """A correction that still fails the same tests is told so by those tests, not by the whole suite again."""
    corrections = 3

    def setUp(self):
        super().setUp()
        self.workers(1)

    def workers(self, number):
        raw = load(self.config)
        raw["checks"][0].pop("workers", None)
        raw["checks"][0].update(dict(workers=number) if number else {})
        save(self.config, raw)
        self.chat = self.ws.create_conversation("nursery")["id"]

    WRONG = dict(coverage.Focused.IVY, new='    return text.capitalize().replace("Ivy", "ivy")\n')

    def corrected(self, *rounds, seconds=0):
        self.use(rounds=[[edit] for edit in rounds])
        self.model.rounds[0].append(pinned.UnchangedFailures.TEST)
        with patch.object(engine, "SUITE_SECONDS", seconds):
            state = self.ws.send(self.chat, pinned.UnchangedFailures.REQUEST)
            while state["status"] == "needs_input" and state.get("test_review_tree"):
                state = self.ws.send(self.chat, approval(state))
        return state

    def test_a_suite_in_one_process_runs_whole_because_its_files_can_depend_on_each_other(self):
        for name, text in {
                "registry.py": "PLANTS = []\n",
                "tests/test_aaa.py": "import unittest\nimport registry\n\n\nclass A(unittest.TestCase):\n    def test_a(self):\n"
                                     "        registry.PLANTS.append('fern')\n",
                "tests/test_zdep.py": "import unittest\nimport labels\nimport registry\n\n\nclass Z(unittest.TestCase):\n    def test_z(self):\n"
                                      "        self.assertEqual(labels.format_label(registry.PLANTS[0]), 'Fern')\n"}.items():
            (self.repo.root / name).write_text(text)
        self.repo.git("add", ".")
        self.repo.git("commit", "-qm", "One test needs what another did")
        self.base = self.repo.head("main")
        self.workers(None)
        wrong = dict(self.WRONG, new='    return text.upper().replace("FERN", "fErn")\n')
        right = dict(self.WRONG, old=wrong["new"], new=coverage.Focused.IVY["new"])
        ready = self.corrected(wrong, right)
        self.assertEqual((ready["status"], len(ready["attempts"])), ("ready", 2), ready.get("error"))

    def test_only_the_failed_file_runs_until_it_passes_and_then_the_whole_suite_decides(self):
        still = dict(path=pinned.SOURCE, old='"ivy")', new='"iVy")')
        right = dict(path=pinned.SOURCE, old='"iVy")', new='"IVY")')
        ready = self.corrected(self.WRONG, still, right)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        first, second, third = [attempt["checks"] for attempt in ready["attempts"]]
        self.assertEqual([len(rows) for rows in (first, second, third)], [1, 1, 1])
        self.assertNotIn("narrowed", first[0])
        self.assertEqual(second[0]["narrowed"], ["tests/test_requested_label.py"])
        self.assertLess(len(second[0]["unittest_outcomes"]), len(first[0]["unittest_outcomes"]))
        self.assertNotIn("narrowed", third[0])  # What makes a candidate ready is always the complete check.
        self.assertEqual(len(third[0]["unittest_outcomes"]), len(first[0]["unittest_outcomes"]))
        told = self.model.feedback[2]["failed_checks"][0]
        self.assertIn("still fail", told["coverage"])
        self.assertIn("test_requested_label", told["output"])

    def test_the_other_files_that_failed_are_named_as_not_run_again(self):
        self.use(rounds=[[dict(self.WRONG, new='    return "wrong"\n')], [dict(path=pinned.SOURCE, old='"wrong"', new='"still"')],
                         [dict(path=pinned.SOURCE, old='return "still"', new='return text.capitalize().replace("Ivy", "IVY")')]])
        self.model.rounds[0].append(pinned.UnchangedFailures.TEST)
        with patch.object(engine, "SUITE_SECONDS", 0):
            state = self.ws.send(self.chat, pinned.UnchangedFailures.REQUEST)
            while state["status"] == "needs_input" and state.get("test_review_tree"):
                state = self.ws.send(self.chat, approval(state))
        self.assertEqual(state["status"], "ready", state.get("error"))
        second = state["attempts"][1]["checks"][0]
        self.assertEqual(len(second["narrowed"]), 1)
        self.assertIn("also failed before and were not run again yet", second["coverage"])

    def test_a_quick_suite_runs_whole_as_before(self):
        still = dict(path=pinned.SOURCE, old='"ivy")', new='"iVy")')
        right = dict(path=pinned.SOURCE, old='"iVy")', new='"IVY")')
        ready = self.corrected(self.WRONG, still, right, seconds=60)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertFalse(any("narrowed" in row for attempt in ready["attempts"] for row in attempt["checks"]))


class Widened(coverage.Focused):
    """The first attempt ran an area file by file. The corrected one needs the whole suite, in one process."""
    corrections = 3

    def test_a_correction_whose_complete_check_is_one_process_runs_it(self):
        class Replans(pinned.Model):
            asked, plans = False, 0

            def complete(self, role, system, ctx):
                if role == "plan" and ctx["observations"]:
                    self.contexts[role], self.plans = ctx, self.plans + 1
                    return dict(summary="Add a helper", steps=["Add it"], checks=[], paths=[
                        pinned.SOURCE, "tests/test_shout.py", *(["other.py"] if self.plans > 1 else [])])
                if role == "implement" and ctx["observations"] and self.implement_calls == 1 and not self.asked:
                    self.asked = True
                    return {"replan": "It needs other.py too."}
                return super().complete(role, system, ctx)

        for name, text in {"registry.py": "PLANTS = []\n", "tests/test_aaa.py": PASSING.replace(
                "import unittest\n", "import unittest\nimport registry\n\nregistry.PLANTS.append('fern')\n")}.items():
            (self.repo.root / name).write_text(text)
        self.repo.git("add", ".")
        self.repo.git("commit", "-qm", "One test needs what another did")
        self.base = self.repo.head("main")
        self.configure()
        wrong = dict(path=pinned.SOURCE, old="    return text.capitalize()\n", new="    return 'wrong'\n")
        right = dict(path=pinned.SOURCE, old="    return 'wrong'\n",
                     new="    import registry\n    return text.capitalize() if registry.PLANTS else text\n")
        model = Replans([], rounds=[[wrong, self.HELPER, self.HELPER_TEST], [right, dict(
            path="other.py", old="VALUE = 1\n", new="VALUE = 2\n")]])
        with patch("rockflow.conversation.load_model", return_value=model), patch.object(engine, "SUITE_SECONDS", 0):
            state = self.ws.send(self.chat, self.SHOUT["request"])
            while state["status"] == "needs_input" and state.get("test_review_tree"):
                state = self.ws.send(self.chat, approval(state))
        first, second = [attempt["checks"][0] for attempt in state["attempts"] if attempt.get("checks")][:2]
        self.assertEqual((first["code"], bool(first.get("groups"))), (1, True))
        self.assertEqual((second["code"], "narrowed" in second), (0, False), second["output"])


class TimeSpent(unittest.TestCase):
    def test_each_part_of_a_run_is_named_with_its_time(self):
        def at(second, stage, **details):
            return dict(details, stage=stage, time=f"2026-01-01T00:{second // 60:02}:{second % 60:02}+00:00")
        events = [at(0, "started"), at(0, "model_call", role="plan"), at(60, "model_result", role="plan"),
                  at(60, "check_start", beside=True), at(62, "original_beside"), at(62, "model_call", role="implement"),
                  at(100, "check_progress", beside=True), at(182, "model_result", role="implement"), at(182, "original_wait"),
                  at(660, "check_result", beside=True, tree="b", elapsed_seconds=600.0), at(660, "original_measured"),
                  at(661, "waiting", waiting_for="checks"), at(691, "waited"),
                  at(991, "check_result", tree="c", elapsed_seconds=300.0), at(992, "model_call", role="review"),
                  at(1022, "model_result", role="review"), at(1023, "ready")]
        # The operator's own time does not count.
        asked = [at(1024, "needs_input"), at(3000, "resumed"), at(3001, "model_call", role="review"),
                 at(3001, "waiting", waiting_for="model_requests", role="review"), at(3011, "waited", role="review"),
                 at(3021, "model_result", role="review")]
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "events.jsonl").write_text("".join(json.dumps(row) + "\n" for row in events))
            said = troubleshooting.time_spent(folder, "b")
            Path(folder, "events.jsonl").write_text("".join(json.dumps(row) + "\n" for row in events + asked))
            later = troubleshooting.time_spent(folder, "b")
        self.assertEqual(said, "Time: 17m 3s in all | planning 1m 0s | writing 2m 0s | review 30s | original's checks 10m 0s, "
                               "2m 0s of it while the change was written | candidate's checks 5m 0s | waiting for another project 30s")
        self.assertTrue(later.startswith("Time: 17m 25s in all | "), later)
        self.assertIn("review 40s", later)
        self.assertIn("waiting for another project 40s", later)

    def spent(self, *rows):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "events.jsonl").write_text("".join(
                row if isinstance(row, str) else json.dumps(dict(row, time=f"2026-01-01T00:{row['time'] // 60:02}:{row['time'] % 60:02}+00:00"))
                + "\n" for row in rows))
            return troubleshooting.time_spent(folder, "b")

    def test_an_original_done_before_the_change_was_written_is_counted_beside_it(self):
        def first(at):
            return [dict(time=at, stage="check_start", beside=True), dict(time=at + 20, stage="original_beside"),
                    dict(time=at + 20, stage="model_call", role="implement"),
                    dict(time=at + 100, stage="check_result", beside=True, tree="b", elapsed_seconds=100.0),
                    dict(time=at + 220, stage="model_result"), dict(time=at + 220, stage="original_measured")]
        self.assertEqual(self.spent(*first(0)), "Time: 3m 40s in all | writing 3m 20s | original's checks 1m 40s, "
                                                "1m 20s of it while the change was written")
        self.assertIn("2m 40s of it", self.spent(*first(0), *first(300)))  # A revised plan needed other checks.

    def test_files_kept_from_before_a_continue_are_counted_once(self):
        said = self.spent(dict(time=0, stage="started"), dict(time=1800, stage="check_result", tree="c", elapsed_seconds=1800.0),
                          dict(time=1801, stage="blocked"), dict(time=2000, stage="resumed"),
                          dict(time=2300, stage="check_result", tree="c", elapsed_seconds=1800.0, ran_seconds=300.0))
        self.assertIn("candidate's checks 35m 0s", said)

    def test_the_operators_time_is_no_overlap(self):
        said = self.spent(dict(time=0, stage="original_beside"), dict(time=0, stage="model_call", role="implement"),
                          dict(time=30, stage="needs_input"), dict(time=3000, stage="resumed"),
                          dict(time=3000, stage="original_beside"), dict(time=3000, stage="model_call", role="implement"),
                          dict(time=3080, stage="check_result", beside=True, tree="b", elapsed_seconds=100.0),
                          dict(time=3100, stage="model_result"), dict(time=3100, stage="original_measured"))
        self.assertIn("original's checks 1m 40s, 1m 20s of it", said)

    def test_a_rate_limit_is_not_another_project_and_a_torn_line_hides_nothing_else(self):
        said = self.spent(dict(time=0, stage="started"), '{"torn', "\n",
                          dict(time=1, stage="waiting", waiting_for="tokens_per_minute", role="plan"),
                          dict(time=31, stage="waited", role="plan"), dict(time=41, stage="model_result"))
        self.assertEqual(said, "Time: 41s in all | planning 10s | waiting for a rate limit 30s")
        self.spent(dict(time=0, stage="check_result", tree="b", elapsed_seconds=float("nan")), dict(time=9, stage="ready"))

    def test_a_missing_or_damaged_log_says_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(troubleshooting.time_spent(folder, "b"), "")
            Path(folder, "events.jsonl").write_text("{")
            self.assertEqual(troubleshooting.time_spent(folder, "b"), "")


for _name in [name for name in vars(coverage.Focused) if name.startswith("test_")]:
    setattr(KeptTestFiles, _name, None)  # Focused's own tests run once.
    setattr(Widened, _name, None)


if __name__ == "__main__":
    unittest.main()
