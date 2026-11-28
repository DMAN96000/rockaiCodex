import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rockflow.__main__ import main
from rockflow.core import Stop, load, save
from rockflow.git import GitRepo
from example.conversations.demo import current, setup
from example.conversations.scripted import ASSESS, DIRECT, HISTORY, IMPLEMENT, TRANSFER, UNKNOWN, JourneyModel


class ConversationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.configs = setup(self.root)

    def talk(self, message=None, name=None, *, code=0, fresh=False):
        args = ["--session", str(self.root / "conversation")]
        if name:
            args.extend(["--config", str(self.configs[name])])
        args.append("talk")
        if fresh:
            args.append("--new")
        if message:
            args.append(message)
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            status = main(args)
        self.assertEqual(status, code, output.getvalue())
        return output.getvalue()

    def test_second_recommendation_controls_actual_diff_after_restart(self):
        self.assertIn("Recommendation 2:", self.talk(ASSESS, "tracker"))
        self.assertIn("Recommendation 2:", self.talk())
        self.talk("Implement the second recommendation")
        state = current(self.root)
        self.assertIn("Mark only missing", state["trigger"]["prior_analysis"]["selected_recommendation"])
        self.assertEqual(state["attempts"][-1]["checks"][0]["name"], "missing-only")
        self.assertEqual(state["attempts"][-1]["checks"][0]["tests_run"], 1)

    def test_explicit_second_cannot_be_silently_replaced_or_turned_into_direct_change(self):
        self.talk(ASSESS, "tracker")
        for wrong in ({"action": "followup", "target": "tracker", "recommendation": 1},
                      {"action": "change", "target": "tracker"}):
            with patch.object(JourneyModel, "complete", return_value=wrong):
                self.assertIn("explicit recommendation", self.talk("Implement the second recommendation", code=1))
            self.talk(ASSESS, "tracker", fresh=True)
        self.assertFalse(GitRepo(self.root / "tracker").output("branch", "--list", "rockflow/*"))

    def test_clarification_survives_restart_and_preserves_original_message(self):
        self.talk(ASSESS, "tracker")
        actual = JourneyModel.complete

        def ask(model, role, system, context):
            if role == "intake":
                if not context["clarifications"]:
                    return {"question": "Do you want the compact option?"}
                return {"action": "followup", "target": "tracker", "recommendation": 2}
            return actual(model, role, system, context)

        with patch.object(JourneyModel, "complete", ask):
            self.assertIn("compact option", self.talk("Implement one of these", code=2))
            self.assertIn("compact option", self.talk(code=2))
            self.talk("Yes")
        state = current(self.root)
        self.assertEqual(state["request"], "Implement one of these")
        self.assertEqual(state["answers"][0]["answer"], "Yes")

    def test_named_target_mismatch_stops_then_explicit_selection_reuses_request(self):
        self.talk(HISTORY, "history")
        self.assertIn("Select its config", self.talk(TRANSFER, code=2))
        self.assertFalse(GitRepo(self.root / "history").output("branch", "--list", "rockflow/*"))
        self.talk("continue", "tranche")
        target = current(self.root)
        self.assertEqual(target["files_modified"], ["reviewer.py"])
        self.assertIn("R31", str(target["trigger"]["prior_analysis"]["findings"]))
        self.assertEqual(target["attempts"][-1]["checks"][0]["tests_run"], 3)

    def test_cross_project_source_drift_stops_before_target_worktree(self):
        self.talk(HISTORY, "history")
        repo = GitRepo(self.root / "history")
        (self.root / "history" / "history.csv").write_text("withdrawn\n")
        repo.git("commit", "-am", "Withdraw records")
        self.assertIn("source revision changed", self.talk(TRANSFER, "tranche", code=1))
        self.assertIn("source revision changed", self.talk(code=2))
        # Keep the scripted evidence valid for the refreshed analysis.
        repo.git("revert", "--no-edit", "HEAD")
        self.talk("refresh")
        refreshed = current(self.root)
        self.assertEqual((refreshed["base"], refreshed["request"]), (repo.head("main"), HISTORY))
        self.assertFalse(GitRepo(self.root / "tranche").output("branch", "--list", "rockflow/*"))

    def test_insufficient_evidence_cannot_seed_change(self):
        self.talk(UNKNOWN, "history")
        self.assertIn("no supported findings", self.talk(TRANSFER, "tranche", code=1))
        self.assertFalse(GitRepo(self.root / "tranche").output("branch", "--list", "rockflow/*"))

    def test_analysis_retry_reuses_pinned_base_after_source_advance(self):
        actual = JourneyModel.complete

        def broken(model, role, system, context):
            if role == "analysis":
                raise Stop("Adapter offline")
            return actual(model, role, system, context)

        with patch.object(JourneyModel, "complete", broken):
            self.talk(ASSESS, "tracker", code=2)
        old = current(self.root)
        GitRepo(self.root / "tracker").git("commit", "--allow-empty", "-m", "Advance")
        self.talk("continue")
        recovered = current(self.root)
        self.assertEqual((recovered["retry_of"], recovered["base"]), (old["id"], old["base"]))
        self.assertEqual(recovered["status"], "analyzed")

    def test_retry_after_edit_keeps_old_candidate_and_new_checks(self):
        actual = JourneyModel.complete

        def broken(model, role, system, context):
            if role == "review":
                raise Stop("Reviewer offline")
            return actual(model, role, system, context)

        with patch.object(JourneyModel, "complete", broken):
            self.talk(DIRECT, "tracker", code=2)
        old = current(self.root)
        diff = (Path(old["checkout"]).parent / "candidate.diff").read_bytes()
        self.talk("continue")
        new = current(self.root)
        self.assertEqual(new["trigger"]["retry_of"], old["id"])
        self.assertEqual(new["base"], old["base"])
        self.assertEqual((Path(old["checkout"]).parent / "candidate.diff").read_bytes(), diff)
        self.assertNotEqual(old["checkout"], new["checkout"])
        self.assertEqual(new["attempts"][-1]["checks"][0]["tests_run"], 2)

    def test_malformed_intake_recovers_before_any_edit(self):
        actual = JourneyModel.complete
        calls = []

        def partial(model, role, system, context):
            if role == "intake":
                calls.append(context)
                if len(calls) == 1:
                    return {"action": "change"}
            return actual(model, role, system, context)
        with patch.object(JourneyModel, "complete", partial):
            self.talk(DIRECT, "tracker")
        self.assertIn("response_error", calls[1])
        self.assertEqual(current(self.root)["verification"], "behavioral")

    def test_new_config_cannot_redirect_existing_session_silently(self):
        self.talk(ASSESS, "tracker")
        path = self.configs["tracker"]
        config = load(path)
        config["repo"] = "tranche"
        save(path, config)
        self.assertIn("configuration changed", self.talk(IMPLEMENT, code=1))
        self.assertFalse(GitRepo(self.root / "tranche").output("branch", "--list", "rockflow/*"))

    def test_no_behavioral_check_does_not_report_verified_completion(self):
        actual = JourneyModel.complete

        def missing(model, role, system, context):
            if role == "review":
                return {"verdict": "pass", "findings": [], "summary": "Scripted review"}
            reply = actual(model, role, system, context)
            if role == "plan" and "checks" in reply:
                reply["checks"] = []
            return reply
        with patch.object(JourneyModel, "complete", missing):
            self.assertIn("Behavior remains unverified", self.talk(DIRECT, "tracker", code=2))
        self.assertEqual(current(self.root)["verification"], "no_checks")

    def test_explicit_analysis_only_cannot_be_routed_to_a_write(self):
        actual = JourneyModel.complete

        def deliberate_misroute(model, role, system, context):
            if role == "intake":
                return {"action": "change", "target": "tracker"}
            return actual(model, role, system, {**context, "request": ASSESS})
        with patch.object(JourneyModel, "complete", deliberate_misroute):
            self.talk("Analysis only. Assess the blocker view.", "tracker")
        self.assertEqual(current(self.root)["status"], "analyzed")
        self.assertFalse(GitRepo(self.root / "tracker").output("branch", "--list", "rockflow/*"))

    def test_cross_project_intake_gets_only_option_count_before_handoff(self):
        self.talk(HISTORY, "history")
        actual = JourneyModel.complete
        contexts = []

        def capture(model, role, system, context):
            if role == "intake":
                contexts.append(context)
            return actual(model, role, system, context)

        with patch.object(JourneyModel, "complete", capture):
            self.talk(TRANSFER, "tranche")
        self.assertEqual(contexts[0]["recommendation_count"], 1)
        self.assertEqual(contexts[0]["recommendations"], [])
        self.assertIsNone(contexts[0]["assessment_request"])
        self.assertIn("R31", str(current(self.root)["trigger"]["prior_analysis"]["findings"]))
