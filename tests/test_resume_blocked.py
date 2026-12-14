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
from pathlib import Path
from unittest.mock import patch

from rockflow import protected_expectations
from rockflow.core import LocalRunner, Stop
from rockflow.dashboard import view
from rockflow.workspace import Workspace, task_status
from test_protected_expectations import (ADDED, AFTER, BEFORE, EDIT, EXPECTATION_EDIT, HARNESS, NEW_ASSERTION,
                                         OLD_ASSERTION, PROTECTED, REQUEST, REQUESTED, SOURCE, SOURCE_EDIT, LabelProject,
                                         Model)
from test_verification_workflow import approval


class Unavailable(Model):
    """The scripted implementer, with a reviewer that cannot be reached for its first `outages` calls."""

    def __init__(self, edits, outages=1, **options):
        super().__init__(edits, **options)
        self.outages, self.review_calls = outages, 0

    def complete(self, role, system, ctx):
        if role == "review":
            self.review_calls += 1
            if self.review_calls <= self.outages:
                raise Stop("Reviewer offline")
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
        started = [e["tree"] for e in self.events(ready) if e["stage"] == "check_start"]
        self.assertIn(ready["candidate_tree"], started)  # The changed candidate was checked itself, not assumed.
        self.assert_target_unchanged()

    def test_the_operator_stages_the_missing_edit_and_continue_goes_to_the_approval(self):
        """The blocker asked for one edit. Staged by hand, it is that decision, not another implementation."""
        self.use(SOURCE_EDIT)
        blocked = self.ws.send(self.chat, REQUEST)
        self.assertEqual((blocked["status"], blocked["blocker"]["code"]), ("blocked", "edit_not_staged"))
        # The file is in the write scope but outside this plan: staged there, it is refused and changes nothing.
        self.stage_in_checkout(blocked, PROTECTED, (self.repo.root / PROTECTED).read_text().replace(
            OLD_ASSERTION, NEW_ASSERTION))
        with self.assertRaisesRegex(Stop, "Staged changes extend outside the plan"):
            self.ws.send(self.chat, "continue")
        still = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertEqual((still["status"], still["blocker"]["code"], still["checkpoint"]),
                         ("blocked", "edit_not_staged", blocked["checkpoint"]))
        self.assertNotIn("resume", still)
        self.assert_nothing_ran(still)
        self.assert_target_unchanged()

    def test_a_dirty_checkout_is_refused_and_the_blocker_stays(self):
        blocked = self.reviewed_offline()
        (Path(blocked["checkout"]) / SOURCE).write_text(AFTER + "# unstaged\n")
        with self.assertRaisesRegex(Stop, "unstaged or untracked changes"):
            self.ws.send(self.chat, "continue")
        still = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertEqual((still["status"], still["id"]), ("blocked", blocked["id"]))
        self.assertIn("Reviewer offline", still["error"])
        self.assertEqual(still["approved_expectation"], blocked["approved_expectation"])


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

        pending = self.ws.send(self.chat, "continue")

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
