"""A blocked candidate goes on where it stopped, is abandoned, or gives way to a revised request.

The fictional nursery project of test_protected_expectations: the operator asks for format_label("fern") to return
"FERN", which a protected assertion pins as "Fern". A candidate stops after its checks (the reviewer is unavailable)
or before them (the protected edit is missing). Continue then uses the same run, checkout, staged tree and records.
What was approved and observed is reused only for the exact tree on the same base; a candidate or a target that
changed keeps none of it.

Model replies are scripted. Git, the unittest runs on the local runner, approvals and acceptance are real and stay
inside the temporary directory.
"""
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

from rockflow import protected_expectations
from rockflow.core import LocalRunner, Result, Stop, TemporaryFailure
from rockflow.dashboard import view
from rockflow.engine import Engine
from rockflow.git import GitRepo
from rockflow.workspace import Workspace, task_status
from test_protected_expectations import (ADDED, AFTER, BEFORE, EDIT, EXPECTATION_EDIT, HARNESS, MODELS,
                                         NEW_ASSERTION, OLD_ASSERTION, PROTECTED, REQUEST, REQUESTED, SOURCE,
                                         SOURCE_EDIT, LabelProject, Model)
from test_verification_workflow import approval


class Unavailable(Model):
    """The scripted implementer, with a reviewer that cannot be reached for its first `outages` calls."""

    def __init__(self, edits, outages=1, failure=None, **options):
        super().__init__(edits, **options)
        self.outages, self.review_calls = outages, 0
        self.failure = failure or (lambda: Stop("Reviewer offline"))

    def complete(self, role, system, ctx):
        if role == "review":
            self.review_calls += 1
            if self.review_calls <= self.outages:
                raise self.failure()
        return super().complete(role, system, ctx)


class BlockedOnce(Model):
    """The scripted implementer, with a reviewer that blocks the first candidate it sees and passes any later one."""

    def complete(self, role, system, ctx):
        if role == "review" and not self.reviewed:
            self.reviewed.append(ctx)
            return dict(verdict="block", summary="The label change is incomplete.", findings=[dict(
                path=SOURCE, issue="Every label is now capitalised, not only the requested one.")])
        if role == "review":
            self.reviewed.append(ctx)
            return dict(verdict="pass", findings=[], summary="The label change matches the request.", assessments=[
                dict(id=finding["id"], resolved=True, evidence="Only the requested label changed.")
                for finding in ctx.get("blocking_findings", ())])
        return super().complete(role, system, ctx)


class Stopped(LabelProject):
    def setUp(self):
        super().setUp()
        self.ran = []  # The check name of every command the local runner really started.
        actual = LocalRunner.run

        def counted(runner, check, snapshot, **options):
            self.ran.append(check.name)
            return actual(runner, check, snapshot, **options)

        patcher = patch.object(LocalRunner, "run", counted)
        patcher.start()
        self.addCleanup(patcher.stop)

    def unavailable(self, *edits, **options):
        self.model = Unavailable(list(edits or (SOURCE_EDIT, EXPECTATION_EDIT)), **options)
        patcher = patch("rockflow.conversation.load_model", return_value=self.model)
        patcher.start()
        self.addCleanup(patcher.stop)

    def reviewed_offline(self):
        """Approved and checked, then stopped because the reviewer could not be reached."""
        self.unavailable()
        pending = self.ws.send(self.chat, REQUEST)
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        blocked = self.approve(pending)
        self.assertEqual(blocked["status"], "blocked", blocked.get("error"))
        self.assertIn("Reviewer offline", blocked["error"])
        self.assertEqual([a["checks"][0]["code"] for a in blocked["attempts"]], [0])
        self.assert_target_unchanged()
        return blocked

    def events(self, run):
        path = Path(run["checkout"]).parent / "events.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()]

    def stages(self, run):
        return [event["stage"] for event in self.events(run)]

    def stage_in_checkout(self, run, path, content):
        checkout = Path(run["checkout"])
        (checkout / path).parent.mkdir(parents=True, exist_ok=True)
        (checkout / path).write_text(content)
        self.repo.git("add", path, cwd=checkout)

    def advance_target(self, path, content):
        (self.repo.root / path).write_text(content)
        self.repo.git("add", path)
        self.repo.git("commit", "-m", "Advance the fictional target")
        return self.repo.head("main")

    def accept(self, run):
        preview = self.ws.acceptance("nursery", run["id"], include_diff=True)
        self.assertTrue(preview["eligible"], preview.get("reason"))
        self.ws.accept("nursery", run["id"], run["commit"], preview_id=preview["preview_id"])
        self.assertEqual(self.repo.head("main"), run["commit"])
        self.assertEqual((self.repo.root / SOURCE).read_text(), AFTER)
        self.assertIn(NEW_ASSERTION, (self.repo.root / PROTECTED).read_text())


class Restart(Stopped):
    def test_continue_after_a_restart_uses_the_same_candidate_approval_and_results(self):
        blocked = self.reviewed_offline()
        diff = (Path(blocked["checkout"]).parent / "candidate.diff").read_bytes()
        before, ran = self.stages(blocked), list(self.ran)
        self.assertEqual(self.model.implement_calls, 1)

        restarted = Workspace(self.ws.home)  # Nothing is held in memory: another process reads the same records.
        self.assertTrue(task_status(restarted.view(self.chat)["turns"][-1])["continuable"])
        ready = restarted.send(self.chat, "continue")

        self.assertEqual(ready["status"], "ready", ready.get("error"))
        # The same run, checkout, tree and diff: nothing was rebuilt and the implementer was not asked again.
        self.assertEqual((ready["id"], ready["checkout"], ready["base"]), (blocked["id"], blocked["checkout"], self.base))
        self.assertEqual(ready["candidate_tree"], blocked["checkpoint"])
        self.assertEqual((Path(ready["checkout"]).parent / "candidate.diff").read_bytes(), diff)
        self.assertEqual(self.model.implement_calls, 1)
        self.assertEqual(ready["trigger"], None)
        # The approval of that exact edit and tree was given once and is the one the proof names.
        stages = self.stages(ready)
        self.assertEqual(stages[:len(before)], before)  # The audit trail is appended to, never rewritten.
        self.assertEqual(stages.count("protected_expectation_approved"), 1)
        self.assertEqual(stages.count("protected_expectation_review"), 1)
        self.assertEqual(ready["approved_expectation"]["digest"],
                         ready["proof_of_fix"]["protected_expectation"]["approval"])
        self.assertEqual(ready["approved_test_tree"], ready["candidate_tree"])
        # The configured suite that passed on this tree was not run again. Only what did not pass is observed again:
        # the revised assertion failing on the original.
        later = self.events(ready)[len(before):]
        self.assertEqual(later[0]["stage"], "git")  # Reading the checkout comes first, then the resume is recorded.
        tree = ready["candidate_tree"]
        suite = next(e["argv"] for e in self.events(ready) if e["stage"] == "check_start" and e["tree"] == tree)
        self.assertIn(tree, [e["tree"] for e in later if e["stage"] == "check_reused"])
        started = [e for e in later if e["stage"] == "check_start"]
        self.assertNotIn((tree, suite), [(e["tree"], e["argv"]) for e in started])
        self.assertNotIn(self.base, [e["tree"] for e in started])  # The original suite's result is the recorded one.
        self.assertNotIn("baseline_rerun", next(e for e in later if e["stage"] == "resumed"))
        self.assertEqual(len(self.ran) - len(ran), len(started))
        # What did run again is the narrowed, observed comparison of the one revised assertion, never reused.
        self.assertTrue(all(e["argv"] != suite for e in started))
        # Both attempts at the review are on record: the one that could not be reached and the one that passed.
        self.assertEqual((self.model.review_calls, len(self.model.reviewed)), (2, 1))
        self.assertEqual(ready["resume"]["count"], 1)
        self.assertEqual(ready["proof_of_fix"]["status"], "requested_examples_demonstrated")
        self.assert_target_unchanged()
        self.accept(ready)

    def test_a_second_outage_stops_again_and_the_next_continue_still_finishes(self):
        self.unavailable(outages=2)
        blocked = self.approve(self.ws.send(self.chat, REQUEST))
        again = self.ws.send(self.chat, "continue")
        self.assertEqual((again["status"], again["id"]), ("blocked", blocked["id"]), again.get("error"))
        ready = self.ws.send(self.chat, "continue")
        self.assertEqual((ready["status"], ready["id"], ready["resume"]["count"]), ("ready", blocked["id"], 2),
                         ready.get("error"))
        self.assertEqual(self.model.implement_calls, 1)
        self.assert_target_unchanged()

    def test_an_unreadable_result_file_reuses_nothing(self):
        blocked = self.reviewed_offline()
        (Path(blocked["checkout"]).parent / "check_results.json").write_text("{not json")
        ran = len(self.ran)
        ready = self.ws.send(self.chat, "continue")
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertNotIn("check_reused", self.stages(ready))
        self.assertGreater(len(self.ran), ran)


class UnfinishedOriginal(Stopped):
    def timed_out_then_continued(self, request, *edits):
        """The original suite times out once, before anything is implemented. Continue observes it again."""
        counted, calls = LocalRunner.run, []

        def timed_out_once(runner, check, snapshot, **options):
            calls.append(snapshot)
            if len(calls) == 1:
                return Result(None, "", "Timed out after 1 seconds")
            return counted(runner, check, snapshot, **options)

        self.use(*edits)
        with patch.object(LocalRunner, "run", timed_out_once):
            blocked = self.ws.send(self.chat, request)
            self.assertEqual((blocked["status"], blocked["failure_category"]), ("blocked", "verification"),
                             blocked.get("error"))
            self.assertIn("Timed out", blocked["error"])
            self.assertIsNone(blocked["baseline_checks"]["regression"]["code"])
            # No result is not a failing original, and nothing for the operator to decide: Continue is offered.
            self.assertNotIn("blocker", blocked)
            self.assertTrue(task_status(self.ws.view(self.chat)["turns"][-1])["continuable"])
            self.assertEqual((self.model.implement_calls, blocked["attempts"]), (0, []))  # No candidate was spent on it.

            pending = self.ws.send(self.chat, "continue")

        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.assertEqual((len(calls), self.model.implement_calls), (2, 1))  # The original again, then one candidate.
        observed = pending["baseline_checks"]["regression"]
        self.assertEqual((observed["tree"], observed["code"], observed["inventory_complete"]), (self.base, 0, True))
        self.assert_target_unchanged()
        return pending

    def test_an_original_suite_run_that_did_not_complete_is_run_again_on_continue(self):
        """A timeout of the original suite is not a result of the original. Kept, it would stop every Continue."""
        strip = dict(path=SOURCE, old="    return text.capitalize()\n", new="    return text.strip().capitalize()\n")
        test = dict(path=ADDED, old="", new=(
            "import unittest\nimport labels\n\n\nclass Strip(unittest.TestCase):\n    def test_strip(self):\n"
            '        self.assertEqual(labels.format_label(" fern "), "Fern")\n'))
        pending = self.timed_out_then_continued("Make format_label strip surrounding whitespace before capitalizing.",
                                                strip, test)
        self.assertIn("Strip.test_strip", pending["question"])  # The ordinary approval of the candidate's new test.

    def test_a_protected_expectation_is_not_called_unverifiable_for_a_timeout(self):
        """The decision blocker is for an original that fails. One that never finished is run again."""
        pending = self.timed_out_then_continued(REQUEST, SOURCE_EDIT, EXPECTATION_EDIT)
        self.assertEqual(pending["protected_expectation_review"]["edit"], EDIT)
        ready = self.approve(pending)
        self.assertEqual(ready["status"], "ready", ready.get("error"))


class OtherBaselineCheck(Stopped):
    """A mandatory baseline check that is not unittest discovery: it has no inventory to cut short."""
    # A regular package, so `tests.test_tags` resolves to the project's own tests. As a namespace package it would
    # lose to any regular `tests` package elsewhere on the interpreter's path, and the original run would fail.
    extra_files = {"tests/__init__.py": ""}
    extra_checks = (dict(name="smoke", kind="behavioral", baseline=True,
                         argv=[sys.executable, "-m", "unittest", "tests.test_tags"]),)

    def test_its_completed_original_run_is_not_taken_for_an_unfinished_one(self):
        blocked = self.reviewed_offline()
        kept = blocked["baseline_checks"]["smoke"]
        self.assertEqual((kept["code"], kept["tree"], kept.get("inventory_complete")), (0, self.base, False))
        before = len(self.events(blocked))

        ready = self.ws.send(self.chat, "continue")

        self.assertEqual(ready["status"], "ready", ready.get("error"))
        later = self.events(ready)[before:]
        self.assertNotIn("baseline_rerun", next(event for event in later if event["stage"] == "resumed"))
        self.assertNotIn(self.base, [event["tree"] for event in later if event["stage"] == "check_start"])
        self.assertEqual(ready["baseline_checks"]["smoke"], kept)


class ChangedCandidate(Stopped):
    def test_a_candidate_changed_in_its_checkout_keeps_no_approval_or_result(self):
        blocked = self.reviewed_offline()
        approved = blocked["approved_expectation"]["digest"]
        self.stage_in_checkout(blocked, SOURCE, AFTER.replace("text.upper()", "text.strip().upper()"))
        ran = len(self.ran)

        pending = self.ws.send(self.chat, "continue")

        # The same run, with the candidate as it now is: shown for a new decision before anything runs on it.
        self.assertEqual((pending["status"], pending["id"]), ("needs_input", blocked["id"]), pending.get("error"))
        self.assertNotEqual(pending["test_review_tree"], blocked["checkpoint"])
        for field in ("approved_test_tree", "approved_check_names", "approved_expectation", "approved_call_observation"):
            self.assertNotIn(field, pending)
        invalidated, = [e for e in self.events(pending) if e["stage"] == "resume_invalidated"]
        self.assertEqual((invalidated["reason"], invalidated["previous"], invalidated["tree"]),
                         ("candidate_changed", blocked["checkpoint"], pending["test_review_tree"]))
        self.assertIn("approved_expectation", invalidated["dropped"])
        self.assertIn("approved_test_tree", invalidated["dropped"])
        self.assertEqual(len(self.ran), ran)  # Nothing ran on the changed candidate.
        self.assertEqual(self.model.implement_calls, 1)  # And nobody was asked to build it again.
        self.assertIn("text.strip().upper()", (Path(pending["checkout"]).parent / "candidate.diff").read_text())
        decision = pending["protected_expectation_review"]
        self.assertNotEqual(decision["digest"], approved)
        # The earlier approval names the earlier tree. It approves nothing here.
        with self.assertRaisesRegex(Stop, "waiting for approval of that exact edit"):
            self.ws.send(self.chat, protected_expectations.reply(dict(decision, digest=approved, tree=blocked["checkpoint"])))
        self.assertEqual(len(self.ran), ran)
        ready = self.ws.send(self.chat, protected_expectations.reply(decision))
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(ready["candidate_tree"], pending["test_review_tree"])
        # The changed candidate was checked itself, not assumed: the configured suite started on its tree, and no
        # result recorded for the earlier tree stood in for it.
        events = self.events(ready)
        suite = next(e["argv"] for e in events if e["stage"] == "check_start" and e["tree"] == blocked["checkpoint"])
        after = events[next(n for n, e in enumerate(events) if e["stage"] == "resume_invalidated"):]
        self.assertIn((ready["candidate_tree"], suite), [(e["tree"], e["argv"]) for e in after if e["stage"] == "check_start"])
        self.assertNotIn("check_reused", [e["stage"] for e in after])
        self.assertEqual(ready["attempts"][-1]["checks"][0]["tree"], ready["candidate_tree"])
        self.assert_target_unchanged()

    def test_the_operator_stages_the_missing_edit_and_continue_goes_to_the_approval(self):
        """The blocker asked for one edit. Staged by hand, it is that decision, not another implementation."""
        self.use(rounds=[[SOURCE_EDIT], [SOURCE_EDIT, EXPECTATION_EDIT]])  # The plan names the protected file.
        blocked = self.ws.send(self.chat, REQUEST)
        self.assertEqual((blocked["status"], blocked["blocker"]["code"]), ("blocked", "edit_not_staged"))
        self.assertIn(PROTECTED, blocked["plan"]["paths"])
        self.stage_in_checkout(blocked, PROTECTED, (self.repo.root / PROTECTED).read_text().replace(
            OLD_ASSERTION, NEW_ASSERTION))

        pending = self.ws.send(self.chat, "continue")

        self.assertEqual((pending["status"], pending["id"]), ("needs_input", blocked["id"]), pending.get("error"))
        self.assertEqual(self.model.implement_calls, 1)  # The staged edit is the candidate. Nobody built another.
        decision = pending["protected_expectation_review"]
        self.assertEqual((decision["edit"], decision["tree"]), (EDIT, pending["test_review_tree"]))
        self.assertNotEqual(pending["test_review_tree"], blocked["checkpoint"])
        self.assertNotIn("blocker", pending)
        self.assert_nothing_ran(pending)  # A hand-staged edit is approved like any other, before anything runs.
        ready = self.approve(pending)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(len(self.model.reviewed), 1)
        self.assert_target_unchanged()
        self.accept(ready)

    def staged_beyond(self, path=None, content=None):
        """A blocked run whose checkout also has a staged file its plan does not name, after Continue."""
        self.use(SOURCE_EDIT)
        blocked = self.ws.send(self.chat, REQUEST)
        self.assertEqual((blocked["status"], blocked["blocker"]["code"]), ("blocked", "edit_not_staged"))
        self.stage_in_checkout(blocked, path or PROTECTED, content or (self.repo.root / PROTECTED).read_text().replace(
            OLD_ASSERTION, NEW_ASSERTION))
        return blocked, self.ws.send(self.chat, "continue")

    def stopped_as_before(self, blocked):
        still = self.ws.view(self.chat)["turns"][-1]["run"]
        for field in ("status", "plan", "checkpoint", "attempts", "blocker", "error"):
            self.assertEqual(*(json.dumps(run.get(field), sort_keys=True, default=str) for run in (still, blocked)), field)
        for field in ("scope_review", "staged_beyond", "plan_additions"):
            self.assertNotIn(field, still)
        self.assert_nothing_ran(still)
        self.assert_target_unchanged()
        return still

    def test_a_yes_adds_exactly_the_shown_file_to_the_same_run(self):
        blocked, asked = self.staged_beyond()
        self.assertEqual((asked["status"], asked["id"], list(asked["plan"]["paths"])), ("needs_input", blocked["id"], list(blocked["plan"]["paths"])))
        self.assertIn(PROTECTED + " (changed)", asked["question"])
        self.assert_nothing_ran(asked)
        self.ws = Workspace(self.ws.home)  # A reload keeps the question.
        self.assertTrue(self.ws.view(self.chat)["turns"][-1]["status"]["scope"])

        pending = self.ws.send(self.chat, "yes")

        self.assertEqual((pending["status"], pending["id"]), ("needs_input", blocked["id"]), pending.get("error"))
        self.assertEqual(pending["plan"]["paths"], [*blocked["plan"]["paths"], PROTECTED])
        self.assertEqual(pending["plan_additions"], [PROTECTED])  # Named to the reviewer and in the result.
        self.assertEqual(self.model.implement_calls, 1)
        self.assert_nothing_ran(pending)  # The yes adds a file. It approves neither the edit nor a run.
        self.assertTrue(pending["protected_expectation_review"])
        ready = self.approve(pending)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(self.model.reviewed[0]["added_files"]["paths"], [PROTECTED])
        self.accept(ready)

    def test_a_deleted_file_is_called_deleted(self):
        self.use(SOURCE_EDIT)
        blocked = self.ws.send(self.chat, REQUEST)
        self.repo.git("rm", "-q", PROTECTED, cwd=Path(blocked["checkout"]))
        try:
            question = self.ws.send(self.chat, "continue")["question"]
        except Stop as exc:  # A protected file is refused before anybody is asked, and named.
            question = str(exc)
        self.assertNotIn("(changed)", question)

    def test_the_question_has_its_two_buttons_at_the_top(self):
        try:
            from streamlit.testing.v1 import AppTest
        except ImportError:
            self.skipTest("needs Streamlit")
        self.staged_beyond()
        with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}):
            page = AppTest.from_file(str(Path(view.__file__).parent / "app.py"), default_timeout=60).run()
            page.button(key="open-" + self.ws.conversation(self.chat)["project"]).click().run()
            self.assertEqual([e.value for e in page.exception], [])
            self.assertEqual([b.label for b in page.button if (b.key or "").startswith("scope-")], ["Yes, add them", "No"])

    def test_any_other_answer_leaves_the_stopped_run_as_it_was(self):
        for answer in ("no", "yes, and also add a helper"):
            with self.subTest(answer):
                blocked, asked = self.staged_beyond()
                self.assertEqual(asked["status"], "needs_input")
                self.ws.send(self.chat, answer)
                self.stopped_as_before(blocked)
                self.assertEqual(self.ws.send(self.chat, "continue")["status"], "needs_input")  # Asked again, not refused.
                self.chat = self.ws.create_conversation(self.ws.conversation(self.chat)["project"])["id"]

    def test_a_yes_covers_only_the_candidate_that_was_shown(self):
        blocked, asked = self.staged_beyond()
        self.stage_in_checkout(blocked, SOURCE, AFTER + "# changed after the question\n")
        with self.assertRaisesRegex(Stop, "changed after the question"):
            self.ws.send(self.chat, "yes")
        self.stopped_as_before(blocked)
        again = self.ws.send(self.chat, "continue")
        self.assertNotEqual(again["scope_review"]["digest"], asked["scope_review"]["digest"])

    def test_a_second_file_is_a_second_question(self):
        blocked, _ = self.staged_beyond("tests/data_one.py", "ONE = 1\n")
        pending = self.ws.send(self.chat, "yes")
        self.stage_in_checkout(blocked, "tests/data_two.py", "TWO = 2\n")
        self.assertEqual(pending["plan"]["paths"], ["labels.py", "tests/data_one.py"])
        # The first yes says nothing about the second file: whatever is asked or refused next, it is not in the plan.
        try:
            self.ws.send(self.chat, "continue")
        except Stop as exc:
            self.assertIn("outside the plan", str(exc))
        run = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertEqual(run["plan"]["paths"], ["labels.py", "tests/data_one.py"])
        self.assert_nothing_ran(run)

    def test_a_file_no_plan_may_name_is_refused_and_changes_nothing(self):
        self.use(SOURCE_EDIT)
        blocked = self.ws.send(self.chat, REQUEST)
        self.stage_in_checkout(blocked, "elsewhere/notes.txt", "outside the write scope\n")
        with self.assertRaisesRegex(Stop, "Staged changes extend outside the plan: elsewhere/notes.txt"):
            self.ws.send(self.chat, "continue")
        self.stopped_as_before(blocked)

    def test_a_dirty_checkout_is_refused_and_the_blocker_stays(self):
        blocked = self.reviewed_offline()
        (Path(blocked["checkout"]) / SOURCE).write_text(AFTER + "# unstaged\n")
        with self.assertRaisesRegex(Stop, "unstaged or untracked changes"):
            self.ws.send(self.chat, "continue")
        still = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertEqual((still["status"], still["id"]), ("blocked", blocked["id"]))
        self.assertIn("Reviewer offline", still["error"])
        self.assertEqual(still["approved_expectation"], blocked["approved_expectation"])

    def test_the_category_of_a_stop_never_makes_an_unstaged_checkout_the_engines(self):
        """A Git step or a provider that failed without writing anything leaves the checkout the operator's."""
        for failure, category, outages in ((lambda: Stop("Git diff exited 2: ", category="git_tool"), "git_tool", 1),
                                           (lambda: TemporaryFailure("Provider unavailable"), "temporary_failure", 2)):
            with self.subTest(category=category), patch.object(Engine, "pause", staticmethod(lambda seconds: None)):
                chat = self.ws.create_conversation("nursery")["id"]
                self.unavailable(outages=outages, failure=failure)
                blocked = self.ws.send(chat, protected_expectations.reply(
                    self.ws.send(chat, REQUEST)["protected_expectation_review"]))
                self.assertEqual((blocked["status"], blocked["failure_category"]), ("blocked", category), blocked.get("error"))
                self.assertNotIn("mid_write", blocked)
                (Path(blocked["checkout"]) / SOURCE).write_text(AFTER + "# the operator's unstaged work\n")
                self.assertEqual(self.ws.engine("nursery").recovery_mode(blocked["id"]), "resume")
                with self.assertRaisesRegex(Stop, "unstaged or untracked changes"):
                    self.ws.send(chat, "continue")
                turns = self.ws.view(chat)["turns"]
                self.assertEqual((len(turns), turns[-1]["run"]["id"], turns[-1]["run"]["status"]),
                                 (1, blocked["id"], "blocked"))


class ChangedBaseline(Stopped):
    def test_a_moved_target_carries_the_changes_and_reuses_no_approval_or_result(self):
        blocked = self.reviewed_offline()
        moved = self.advance_target(HARNESS, "PLANTS = ('fern', 'moss', 'ivy')\n")
        ran = len(self.ran)

        pending = self.ws.send(self.chat, "continue")

        # A new run on the target as it is now. The earlier one stays as it stopped, approval and all.
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.assertNotEqual(pending["id"], blocked["id"])
        self.assertEqual((pending["base"], pending["trigger"]), (moved, {"retry_of": blocked["id"]}))
        earlier = self.ws.engine("nursery").status(blocked["id"])
        self.assertEqual((earlier["status"], earlier["base"], earlier["approved_expectation"]),
                         ("blocked", self.base, blocked["approved_expectation"]))
        # The same changes on the new base, without another implementation.
        self.assertEqual(self.model.implement_calls, 1)
        carried = pending["rebased_from"]
        self.assertEqual((carried["run"], carried["base"], carried["tree"], carried["carried"]),
                         (blocked["id"], self.base, blocked["checkpoint"], pending["test_review_tree"]))
        self.assertEqual(self.repo.git("diff", "--name-only", moved, pending["test_review_tree"]).decode().split(),
                         [SOURCE, PROTECTED])
        invalidated, = [e for e in self.events(pending) if e["stage"] == "resume_invalidated"]
        self.assertEqual((invalidated["reason"], invalidated["previous_base"], invalidated["base"]),
                         ("baseline_moved", self.base, moved))
        # Nothing was approved for this base and candidate, and the original suite was observed on the new base.
        for field in ("approved_test_tree", "approved_expectation", "approved_check_names"):
            self.assertNotIn(field, pending)
        decision = pending["protected_expectation_review"]
        self.assertEqual((decision["edit"], decision["base"]), (EDIT, moved))
        self.assertNotEqual(decision["digest"], blocked["approved_expectation"]["digest"])
        self.assertEqual(pending["baseline_checks"]["regression"]["tree"], moved)
        self.assertIn(moved, [e["tree"] for e in self.events(pending) if e["stage"] == "check_start"])
        self.assertGreater(len(self.ran), ran)
        self.assertNotIn("check_reused", self.stages(pending))
        self.assertFalse(any("checks" in attempt for attempt in pending["attempts"]))
        note = view.approval_notes(pending)[0]  # Said before the approve button, in the operator's words.
        self.assertIn("The target branch moved since the earlier candidate was built", note)
        self.assertIn("The earlier approval and check results were not reused", note)
        with self.assertRaisesRegex(Stop, "waiting for approval of that exact edit"):
            self.ws.send(self.chat, protected_expectations.reply(blocked["approved_expectation"]))
        ready = self.ws.send(self.chat, protected_expectations.reply(decision))
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(self.repo.head(ready["commit"] + "^"), moved)
        self.assertEqual(self.repo.head("main"), moved)  # Still untouched before Accept.
        self.accept(ready)
        self.assertIn("ivy", (self.repo.root / HARNESS).read_text())

    def test_changes_that_no_longer_apply_are_made_again_on_the_new_base(self):
        blocked = self.reviewed_offline()
        retitled = BEFORE.replace("text.capitalize()", "text.title()")
        moved = self.advance_target(SOURCE, retitled)
        self.model.rounds.append([dict(path=SOURCE, old=retitled, new=AFTER), EXPECTATION_EDIT])

        asked = self.ws.send(self.chat, "continue")
        self.assertEqual((asked["status"], asked["rebuild_review"]["files"]), ("needs_input", [SOURCE]), asked.get("error"))
        self.assertEqual(self.model.implement_calls, 1)  # Nothing is made again before the person says so.
        pending = self.ws.send(self.chat, "rebuild it")

        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.assertEqual((pending["base"], pending["rebased_from"]["carried"]), (moved, ""))
        self.assertIn("candidate_not_carried", self.stages(pending))
        self.assertEqual(self.model.implement_calls, 2)
        self.assertIn("do not apply to the new base", self.model.feedback[1]["rebased"])
        self.assertNotIn("approved_expectation", pending)
        ready = self.ws.send(self.chat, protected_expectations.reply(pending["protected_expectation_review"]))
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(self.repo.head("main"), moved)
        self.accept(ready)


    def test_a_candidate_the_review_blocked_is_corrected_before_it_is_carried_to_a_review(self):
        """A moved target gives the diff a new tree. The correction the review asked for is still owed."""
        scoped = AFTER.replace("def format_label(text):\n", "def format_label(text):\n    # Capitals, as requested.\n")
        self.model = BlockedOnce([], rounds=[[SOURCE_EDIT, EXPECTATION_EDIT], [dict(path=SOURCE, old=AFTER, new=scoped)]])
        patcher = patch("rockflow.conversation.load_model", return_value=self.model)
        patcher.start()
        self.addCleanup(patcher.stop)
        blocked = self.approve(self.ws.send(self.chat, REQUEST))
        self.assertEqual((blocked["status"], blocked["failure_category"]), ("blocked", "budget"), blocked.get("error"))
        self.assertEqual((blocked["blocked_trees"], blocked["verify_checkpoint"]), ([blocked["checkpoint"]], False))
        moved = self.advance_target(HARNESS, "PLANTS = ('fern', 'moss', 'ivy')\n")

        pending = self.ws.send(self.chat, "continue")

        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.assertEqual((pending["base"], pending["trigger"]), (moved, {"retry_of": blocked["id"]}))
        carried, = [event for event in self.events(pending) if event["stage"] == "candidate_carried"]
        self.assertIs(carried["correction_owed"], True)
        # The implementer was asked for the correction, with the finding. The carried copy was never reviewed.
        self.assertEqual((self.model.implement_calls, len(self.model.reviewed)), (2, 1))
        self.assertIn("Every label is now capitalised", json.dumps(self.model.feedback[1]))
        self.assertNotEqual(pending["test_review_tree"], carried["tree"])
        self.assertIn(carried["tree"], pending["blocked_trees"])
        self.assertIn("Capitals, as requested", (Path(pending["checkout"]).parent / "candidate.diff").read_text())
        note = view.approval_notes(pending)[0]  # Not "unchanged": what is offered is the corrected candidate.
        self.assertIn("Its changes were carried onto the new base and then corrected", note)
        self.assertNotIn("unchanged", note)
        ready = self.approve(pending)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(len(self.model.reviewed), 2)
        self.assertEqual(ready["candidate_tree"], pending["test_review_tree"])
        self.assertEqual(self.repo.head("main"), moved)

    def test_a_change_staged_by_hand_goes_to_the_moved_target_with_the_candidate(self):
        blocked = self.reviewed_offline()
        self.stage_in_checkout(blocked, SOURCE, AFTER.replace("text.upper()", "text.strip().upper()"))
        staged = self.repo.git("write-tree", cwd=Path(blocked["checkout"])).decode().strip()
        moved = self.advance_target(HARNESS, "PLANTS = ('fern', 'moss', 'ivy')\n")

        pending = self.ws.send(self.chat, "continue")

        self.assertEqual((pending["status"], pending["base"]), ("needs_input", moved), pending.get("error"))
        self.assertNotEqual(pending["id"], blocked["id"])
        earlier = pending["rebased_from"]
        self.assertEqual((earlier["tree"], earlier["changed_from"]), (staged, blocked["checkpoint"]))
        self.assertIn("text.strip().upper()", (Path(pending["checkout"]).parent / "candidate.diff").read_text())
        self.assertEqual([event["reason"] for event in self.events(pending) if event["stage"] == "resume_invalidated"],
                         ["baseline_moved", "candidate_changed"])
        self.assertEqual(self.model.implement_calls, 1)
        self.assertNotIn("approved_expectation", pending)
        self.assertFalse(any("checks" in attempt for attempt in pending["attempts"]))
        note = view.approval_notes(pending)[0]
        self.assertIn("carried onto the new base unchanged. They include what was staged by hand in its checkout", note)

    def test_a_blocked_candidate_the_operator_changed_is_carried_as_the_new_candidate_it_is(self):
        """The review blocked the recorded tree. What the operator staged since is another candidate: nothing the
        review said about the earlier one is owed by it, and it gets its own approval, checks and review."""
        self.model = BlockedOnce([SOURCE_EDIT, EXPECTATION_EDIT])
        patcher = patch("rockflow.conversation.load_model", return_value=self.model)
        patcher.start()
        self.addCleanup(patcher.stop)
        blocked = self.approve(self.ws.send(self.chat, REQUEST))
        self.assertEqual((blocked["status"], blocked["blocked_trees"]), ("blocked", [blocked["checkpoint"]]))
        self.stage_in_checkout(blocked, SOURCE, AFTER.replace("def format_label(text):\n",
                                                              "def format_label(text):\n    # Capitals, by hand.\n"))
        moved = self.advance_target(HARNESS, "PLANTS = ('fern', 'moss', 'ivy')\n")

        pending = self.ws.send(self.chat, "continue")

        self.assertEqual((pending["status"], pending["base"]), ("needs_input", moved), pending.get("error"))
        self.assertEqual((self.model.implement_calls, len(self.model.reviewed)), (1, 1))  # No correction was asked for.
        self.assertFalse(pending.get("blocked_trees"))
        carried, = [event for event in self.events(pending) if event["stage"] == "candidate_carried"]
        self.assertIs(carried["correction_owed"], False)
        self.assertEqual(pending["test_review_tree"], carried["tree"])
        self.assertIn("Capitals, by hand", (Path(pending["checkout"]).parent / "candidate.diff").read_text())
        ready = self.approve(pending)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(len(self.model.reviewed), 2)  # Reviewed itself, on the new base.

    def test_an_unstaged_checkout_is_refused_on_a_moved_target_too(self):
        blocked = self.reviewed_offline()
        (Path(blocked["checkout"]) / SOURCE).write_text(AFTER + "# unstaged\n")
        self.advance_target(HARNESS, "PLANTS = ('fern', 'moss', 'ivy')\n")
        with self.assertRaisesRegex(Stop, "unstaged or untracked changes"):
            self.ws.send(self.chat, "continue")
        turns = self.ws.view(self.chat)["turns"]
        self.assertEqual((len(turns), turns[-1]["run"]["id"], turns[-1]["run"]["status"]), (1, blocked["id"], "blocked"))


class EngineStop(Stopped):
    corrections = 1

    def stopped_while_staging(self):
        """Git failed under the engine after a correction wrote its files: they are in place and were never staged."""
        lower = AFTER.replace("text.upper()", "text.lower()")
        self.use(rounds=[[dict(path=SOURCE, old=BEFORE, new=lower), EXPECTATION_EDIT], [dict(path=SOURCE, old=lower, new=AFTER)]])
        pending = self.ws.send(self.chat, REQUEST)
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        adds, actual = [], GitRepo.git

        def failing(repo, *args, **options):
            if args[0] == "add" and str(options.get("cwd")) == pending["checkout"]:
                adds.append(args)
                if len(adds) == 1:
                    raise Stop("Git add could not complete: no space left on the fictional device", category="git_tool")
            return actual(repo, *args, **options)

        with patch.object(GitRepo, "git", failing):
            blocked = self.approve(pending)
        self.assertEqual((blocked["status"], blocked["failure_category"], blocked.get("mid_write")),
                         ("blocked", "git_tool", True), blocked.get("error"))
        self.assertEqual(self.model.implement_calls, 2)
        return blocked

    def test_a_checkout_the_engine_left_unstaged_is_not_the_operators_to_finish(self):
        """Continue restores the recorded candidate in a separate run."""
        blocked = self.stopped_while_staging()
        checkout = Path(blocked["checkout"])
        self.assertNotEqual(self.repo.git("status", "--porcelain", cwd=checkout), b"")  # Written, never staged.
        engine = self.ws.engine("nursery")
        self.assertEqual(engine.recovery_mode(blocked["id"]), "retry")

        again = self.ws.send(self.chat, "continue")

        self.separate_run(blocked, again)

    def restore_fails(self, blocked, written):
        """Continue while Git still cannot write: the separate run stops while it restores the recorded candidate.

        written: Git put the first file in place before it was refused. Otherwise nothing reached the checkout.
        """
        actual = GitRepo.git

        def failing(repo, *args, **options):
            if args[:3] == ("read-tree", "--reset", "-u") and args[3] == blocked["checkpoint"]:
                if written:
                    content = actual(repo, "show", blocked["checkpoint"] + ":" + SOURCE)
                    (Path(options["cwd"]) / SOURCE).write_bytes(content)
                raise Stop("Git read-tree exited 128: error: unable to write file on the fictional device",
                           category="git_tool")
            return actual(repo, *args, **options)

        with patch.object(GitRepo, "git", failing):
            stopped = self.ws.send(self.chat, "continue")
        self.assertNotEqual(stopped["id"], blocked["id"])
        self.assertEqual((stopped["status"], stopped["failure_category"], stopped["checkpoint"]),
                         ("blocked", "git_tool", blocked["checkpoint"]), stopped.get("error"))
        self.assertNotIn("mid_write", stopped)
        status = self.repo.git("status", "--porcelain", cwd=Path(stopped["checkout"])).decode().split()
        self.assertEqual(status, ["M", SOURCE] if written else [])
        self.assertEqual(self.model.implement_calls, 2)  # The restore asked no model for anything.
        return stopped

    def restored_again(self, written):
        blocked = self.stopped_while_staging()
        stopped = self.restore_fails(blocked, written)
        self.assertEqual(self.ws.engine("nursery").recovery_mode(stopped["id"]), "retry")

        again = self.ws.send(self.chat, "continue")

        # A separate run again, from the candidate that was recorded, which then makes the owed correction.
        self.assertNotEqual(again["id"], stopped["id"])
        self.assertEqual(again["trigger"], {"retry_of": stopped["id"]})
        self.assertEqual(again["status"], "needs_input", again.get("error"))
        self.assertEqual((stopped.get("restoring"), again.get("restoring")), (True, None))
        self.assertEqual(self.model.implement_calls, 3)
        self.assertNotIn("resume_invalidated", self.stages(again))
        self.assertEqual(self.repo.git("diff", "--name-only", blocked["checkpoint"], again["test_review_tree"])
                         .decode().split(), [SOURCE])
        self.assert_target_unchanged()

    def test_a_restore_the_engine_left_half_written_is_made_again(self):
        """The half-restored checkout of the separate run is the engine's too. Continue is not refused over it."""
        self.restored_again(written=True)

    def test_a_restore_that_wrote_nothing_is_not_mistaken_for_an_emptied_candidate(self):
        self.restored_again(written=False)

    def carried_after_a_failed_restore(self, written):
        blocked = self.stopped_while_staging()
        stopped = self.restore_fails(blocked, written)
        moved = self.advance_target(HARNESS, "PLANTS = ('fern', 'moss', 'ivy')\n")
        self.assertEqual(self.ws.engine("nursery").recovery_mode(stopped["id"]), "rebase")

        pending = self.ws.send(self.chat, "continue")

        # The recorded candidate is carried, with the correction it owed. No part of the failed restore is.
        self.assertEqual((pending["status"], pending["base"]), ("needs_input", moved), pending.get("error"))
        carried = pending["rebased_from"]
        self.assertEqual((carried["run"], carried["base"], carried["tree"]), (stopped["id"], self.base, blocked["checkpoint"]))
        self.assertNotIn("changed_from", carried)
        self.assertEqual((stopped.get("restoring"), pending.get("restoring")), (True, None))
        self.assertEqual(self.model.implement_calls, 3)
        self.assertEqual(self.repo.git("diff", "--name-only", moved, pending["test_review_tree"]).decode().split(),
                         [SOURCE, PROTECTED])

    def test_a_half_restored_checkout_is_not_carried_onto_a_moved_target(self):
        self.carried_after_a_failed_restore(written=True)

    def test_a_restore_that_wrote_nothing_is_not_carried_as_an_emptied_candidate(self):
        self.carried_after_a_failed_restore(written=False)

    def test_a_carry_the_engine_could_not_complete_is_made_again(self):
        """The target moved, and Git failed while the candidate was being carried onto it."""
        blocked = self.reviewed_offline()
        moved = self.advance_target(HARNESS, "PLANTS = ('fern', 'moss', 'ivy')\n")
        actual = GitRepo.git

        def failing(repo, *args, **options):
            if args[0] == "apply":
                raise Stop("Git apply exited 128: fatal: unable to write new index file", category="git_tool")
            if args[:4] == ("read-tree", "--reset", "-u", "HEAD"):
                (Path(options["cwd"]) / SOURCE).write_text(AFTER)  # Part of the patch reached the files.
                raise Stop("Git read-tree exited 128: error: unable to write file on the fictional device",
                           category="git_tool")
            return actual(repo, *args, **options)

        with patch.object(GitRepo, "git", failing):
            stopped = self.ws.send(self.chat, "continue")
        self.assertEqual((stopped["status"], stopped["failure_category"], stopped["base"]),
                         ("blocked", "git_tool", moved), stopped.get("error"))
        self.assertNotIn("checkpoint", stopped)
        self.assertEqual(self.ws.engine("nursery").recovery_mode(stopped["id"]), "retry")

        pending = self.ws.send(self.chat, "continue")

        # The same earlier candidate is carried again: nothing is implemented a second time, nothing is inherited.
        self.assertEqual((pending["status"], pending["base"]), ("needs_input", moved), pending.get("error"))
        self.assertEqual(self.model.implement_calls, 1)
        carried = pending["rebased_from"]
        self.assertEqual((carried["run"], carried["base"], carried["tree"], carried["carried"]),
                         (blocked["id"], self.base, blocked["checkpoint"], pending["test_review_tree"]))
        self.assertIn("candidate_carried", self.stages(pending))
        self.assertEqual((stopped.get("restoring"), pending.get("restoring")), (True, None))
        for field in ("approved_test_tree", "approved_expectation", "approved_check_names"):
            self.assertNotIn(field, pending)
        self.assertEqual(self.repo.head("main"), moved)

    def separate_run(self, blocked, again):
        """A separate run from the recorded candidate. The half-written checkout is kept as it was left."""
        self.assertNotEqual(again["id"], blocked["id"])
        self.assertEqual(again["trigger"], {"retry_of": blocked["id"]})
        self.assertNotIn(again["status"], ("blocked", "failed"), again.get("error"))
        self.assertNotEqual(again["checkout"], blocked["checkout"])
        self.assertNotEqual(self.repo.git("status", "--porcelain", cwd=Path(blocked["checkout"])), b"")
        self.assert_target_unchanged()

    def test_a_write_the_operating_system_refused_mid_edit_is_not_the_operators_to_finish(self):
        lower = AFTER.replace("text.upper()", "text.lower()")
        self.use(rounds=[[dict(path=SOURCE, old=BEFORE, new=lower), EXPECTATION_EDIT],
                         [dict(path=SOURCE, old=lower, new=AFTER), dict(path=ADDED, old="", new=REQUESTED)]])
        pending = self.ws.send(self.chat, REQUEST)
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        written, actual = [], os.replace

        def full(source, target, **options):
            if str(target).startswith(pending["checkout"] + os.sep):
                written.append(target)
                if len(written) == 2:  # The first file of the correction is in place. The second is refused.
                    raise OSError(28, "No space left on the fictional device")
            return actual(source, target, **options)

        with patch.object(os, "replace", full):
            blocked = self.approve(pending)
        self.assertEqual((blocked["status"], blocked["failure_category"], blocked.get("mid_write")),
                         ("blocked", "tool", True), blocked.get("error"))
        # The first file was rewritten and never staged: the checkout is no longer the candidate that was checked.
        self.assertEqual(self.repo.git("diff", "--name-only", cwd=Path(blocked["checkout"])).decode().split(), [SOURCE])
        self.assertEqual(self.ws.engine("nursery").recovery_mode(blocked["id"]), "retry")
        self.separate_run(blocked, self.ws.send(self.chat, "continue"))


class Abandoned(Stopped):
    def gone(self, run, stopped):
        self.assertEqual((run["status"], run["stopped"], run["failure_category"]), ("abandoned", stopped, "abandoned"))
        self.assertIn("Nothing was written to the target branch", run["error"])
        for field in ("approved_test_tree", "approved_expectation", "test_review_tree", "protected_expectation_review",
                      "question", "blocker", "commit"):
            self.assertNotIn(field, run)
        engine = self.ws.engine("nursery")
        for refused in (lambda: engine.resume_blocked(run["id"]), lambda: engine.retry(run["id"]),
                        lambda: engine.resume(run["id"], "continue"), lambda: engine.abandon(run["id"])):
            with self.assertRaises(Stop):
                refused()
        self.assertFalse(self.ws.acceptance("nursery", run["id"])["eligible"])
        status = task_status(self.ws.view(self.chat)["turns"][-1])
        self.assertEqual((status["key"], status["continuable"], status["abandoned"]), ("stopped", False, True))
        # Everything is kept to read: the record, its events, the diff and the checkout.
        directory = Path(run["checkout"]).parent
        self.assertTrue((directory / "candidate.diff").read_text().startswith("diff --git"))
        self.assertTrue((Path(run["checkout"]) / SOURCE).exists())
        self.assertEqual(self.stages(run)[-1], "abandoned")
        self.assert_target_unchanged()

    def test_a_blocked_candidate_is_abandoned_without_a_target_write(self):
        blocked = self.reviewed_offline()
        ran, calls = len(self.ran), self.model.review_calls
        self.gone(self.ws.send(self.chat, "abandon"), "blocked")
        self.assertEqual((len(self.ran), self.model.review_calls, self.model.implement_calls), (ran, calls, 1))
        self.assertEqual(self.repo.git("branch", "--list", blocked["branch"]).decode().split()[-1], blocked["branch"])
        self.assertEqual(self.repo.head(blocked["branch"]), self.base)  # No candidate commit was ever made.

    def test_a_candidate_waiting_for_approval_is_abandoned_and_its_approval_approves_nothing(self):
        pending = self.offered()
        reply = protected_expectations.reply(pending["protected_expectation_review"])
        self.gone(self.ws.send(self.chat, "abandon"), "needs_input")
        with self.assertRaises(Stop):
            self.ws.engine("nursery").resume(pending["id"], reply)
        self.assert_nothing_ran(self.ws.engine("nursery").status(pending["id"]))

    def test_the_next_message_after_abandoning_is_a_new_request(self):
        self.use(SOURCE_EDIT)
        blocked = self.ws.send(self.chat, REQUEST)
        self.assertEqual(blocked["blocker"]["code"], "edit_not_staged")
        self.ws.send(self.chat, "abandon")
        self.use(SOURCE_EDIT, EXPECTATION_EDIT)
        pending = self.ws.send(self.chat, REQUEST)  # Not refused as a reply to a pending turn.
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.assertNotEqual(pending["id"], blocked["id"])
        self.assertEqual((pending["trigger"], pending["attempts"]), (None, []))
        self.assertEqual(self.ws.engine("nursery").status(blocked["id"])["status"], "abandoned")
        self.assert_target_unchanged()


class Revised(Stopped):
    IVY = 'labels.format_label("ivy") should return "IVY".'

    def test_a_revised_request_replaces_the_blocked_candidate(self):
        self.use(SOURCE_EDIT)
        blocked = self.ws.send(self.chat, REQUEST)
        self.assertEqual(blocked["blocker"]["code"], "edit_not_staged")
        with self.assertRaisesRegex(Stop, "A turn is pending"):
            self.ws.send(self.chat, self.IVY)  # Free text is still not taken as a reply to a blocked candidate.
        with self.assertRaisesRegex(Stop, "revise: <the revised request>"):
            self.ws.send(self.chat, "revise:")
        self.assertEqual(self.ws.engine("nursery").status(blocked["id"])["status"], "blocked")
        self.use(dict(path=SOURCE, old="    return text.capitalize()\n",
                      new='    return text.capitalize().replace("Ivy", "IVY")\n'),
                 dict(path=ADDED, old="", new=REQUESTED.replace("fern", "ivy").replace("FERN", "IVY")))

        pending = self.ws.send(self.chat, "revise: " + self.IVY)

        self.assertEqual((pending["status"], pending["request"]), ("needs_input", self.IVY), pending.get("error"))
        self.assertNotEqual(pending["id"], blocked["id"])
        # Its own request: no plan, attempt, feedback or approval of the abandoned candidate came along.
        self.assertEqual((pending["trigger"], pending["attempts"], pending["base"]), (None, [], self.base))
        self.assertNotIn("protected_expectation_review", pending)
        self.assertNotIn("pinned_expectation", pending)
        self.assertEqual(self.model.feedback, [None])
        self.assertEqual(self.ws.engine("nursery").status(blocked["id"])["status"], "abandoned")
        self.assertEqual([turn["message"] for turn in self.ws.view(self.chat)["turns"]], [REQUEST, self.IVY])
        ready = self.ws.send(self.chat, approval(pending))
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assert_target_unchanged()


    def test_a_revised_request_that_cannot_start_leaves_the_candidate_standing(self):
        """Abandoning cannot be undone, so what would refuse the revised request refuses it first."""
        class NoPick(Model):
            for_model = None  # A project adapter that cannot run a picked model.

        self.use(SOURCE_EDIT)
        blocked = self.ws.send(self.chat, REQUEST)
        self.assertEqual(blocked["blocker"]["code"], "edit_not_staged")
        patcher = patch("rockflow.conversation.load_model", return_value=NoPick([SOURCE_EDIT]))
        patcher.start()
        self.addCleanup(patcher.stop)
        with self.assertRaisesRegex(Stop, "cannot run a selected model"):
            self.ws.send(self.chat, "revise: " + self.IVY, model=MODELS["models"][0]["name"])
        self.still_standing(blocked)
        # The default setup has no model list, and the adapter itself cannot be loaded here.
        (self.ws.home / "models.json").unlink()
        with patch("rockflow.conversation.load_model", side_effect=Stop("Could not import model adapter")):
            with self.assertRaisesRegex(Stop, "Could not import model adapter"):
                self.ws.send(self.chat, "revise: " + self.IVY)
        self.still_standing(blocked)

    def still_standing(self, blocked):
        still = self.ws.engine("nursery").status(blocked["id"])
        self.assertEqual((still["status"], still["blocker"]["code"]), ("blocked", "edit_not_staged"))
        self.assertEqual([turn["turn"]["message"] for turn in self.ws.view(self.chat)["turns"]], [REQUEST])
        self.assertNotIn("abandoned", self.stages(still))
        self.assertTrue(task_status(self.ws.view(self.chat)["turns"][-1])["continuable"])


class EngineOnly(Stopped):
    def test_retry_still_starts_a_separate_run_from_the_preserved_base(self):
        """The engine operation private callers use is unchanged: a new run, the old base, even when the target moved."""
        blocked = self.reviewed_offline()
        self.advance_target(HARNESS, "PLANTS = ('fern', 'moss', 'ivy')\n")
        engine = self.ws.engine("nursery")
        engine.model = self.model
        self.assertEqual(engine.recovery_mode(blocked["id"]), "rebase")
        retried = engine.retry(blocked["id"])
        self.assertNotEqual(retried["id"], blocked["id"])
        self.assertEqual((retried["base"], retried["trigger"]), (self.base, {"retry_of": blocked["id"]}))
        self.assertNotIn("rebased_from", retried)
        self.assertEqual(retried["status"], "needs_input")  # A new run asks for its own approval, as before.

    def test_a_run_without_a_candidate_is_retried_as_before(self):
        class NoPlan(Model):
            def complete(self, role, system, ctx):
                if role == "plan" and ctx["observations"]:
                    raise Stop("Planner offline")
                return super().complete(role, system, ctx)

        self.model = NoPlan([SOURCE_EDIT, EXPECTATION_EDIT])
        patcher = patch("rockflow.conversation.load_model", return_value=self.model)
        patcher.start()
        self.addCleanup(patcher.stop)
        blocked = self.ws.send(self.chat, REQUEST)
        self.assertEqual(blocked["status"], "blocked")
        engine = self.ws.engine("nursery")
        self.assertEqual(engine.recovery_mode(blocked["id"]), "retry")
        with self.assertRaisesRegex(Stop, "no staged candidate"):
            engine.resume_blocked(blocked["id"])
        again = self.ws.send(self.chat, "continue")
        self.assertEqual((again["status"], again["trigger"]), ("blocked", {"retry_of": blocked["id"]}))
