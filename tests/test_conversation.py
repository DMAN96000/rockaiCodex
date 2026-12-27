import contextlib
import json
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rockflow.__main__ import main
from rockflow.core import Stop, load, save
from rockflow.git import GitRepo
from example.conversations.demo import current, setup
from example.conversations.scripted import (ASSESS, DIRECT, HISTORY, IMPLEMENT, PLANS, TRANSFER, UNKNOWN, JourneyModel,
                                            answer_for, selection_account)


OWNER_ASSUMED = "Assuming every item has an owner (finding 2), add an owner column to view() in tracker.py."
REMOVE_ASSUMED = "Assuming leads read the list every day (finding 2), remove the detail view in tracker.py."
OWNER = "Add an owner column to view() in tracker.py."


from fixture_review import approve_scripted_candidates


class ConversationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        approve_scripted_candidates(self, self.root)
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
            self.assertIn("Question: Do you want the compact option?", self.talk("show"))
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
        self.assertIn("rests on no finding recorded as observed or inferred, so there is no evidence to carry",
                      self.talk(TRANSFER, "tranche", code=1))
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

    def test_continue_after_edit_keeps_the_candidate_its_run_and_its_checks(self):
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
        # The candidate is still staged, so the same run goes on: nothing is rebuilt in another checkout.
        self.assertEqual((new["id"], new["base"], new["checkout"]), (old["id"], old["base"], old["checkout"]))
        self.assertEqual((new["status"], new["trigger"], new["resume"]["count"]), ("ready", None, 1), new.get("error"))
        self.assertEqual((Path(old["checkout"]).parent / "candidate.diff").read_bytes(), diff)
        self.assertEqual(new["candidate_tree"], old["checkpoint"])
        self.assertEqual(new["attempts"][-1]["checks"][0]["tests_run"], 2)

    def test_continue_requires_each_prior_finding_even_after_partial_fix(self):
        config = load(self.configs["tracker"])
        config["corrections"] = 0
        save(self.configs["tracker"], config)
        actual = JourneyModel.complete
        broad = 'r"\\b(missing|requested|wanted)\\b"'
        partial = 'r"\\b(missing|requested)\\b"'
        precise = 'r"^Input requested and missing$"'
        issues = ["No inputs are missing. is not a dependency.", "Wanted is too broad."]
        phase = "initial"

        def simulate(model, role, system, ctx):
            if role == "implement" and ctx["observations"]:
                if phase == "initial":
                    reply = actual(model, role, system, ctx)
                    reply["edits"][-1]["new"] += f"\n\ndef dependency(note):\n    import re\n    return bool(re.search({broad}, note))"
                    return reply
                self.assertEqual([f["issue"] for f in ctx["blocking_findings"]], issues)
                old, new = (partial, precise) if phase in ("fix", "review_error") else (broad, partial)
                edits = [] if phase == "unchanged" else [dict(path="tracker.py", old=old, new=new)]
                self.assertIn(old, ctx["candidate_diff"])
                return dict(summary="Revise the dependency condition.", edits=edits)
            if role == "review":
                if phase == "initial":
                    return dict(verdict="block", summary="False dependency signals.",
                                findings=[dict(path="tracker.py", issue=i) for i in issues])
                self.assertEqual([f["id"] for f in ctx["blocking_findings"]], ["F1", "F2"])
                if phase == "review_error":
                    return '{"verdict":"pa'
                if phase == "partial":
                    self.assertIn(partial, ctx["correction_diff"])
                review = dict(verdict="pass", summary="Reviewed.", findings=[])
                if phase != "partial":
                    review["assessments"] = [dict(id="F1", resolved=True, evidence="Requires the explicit phrase."),
                                             dict(id="F2", resolved=True, evidence="Wanted is absent.")]
                return review
            return actual(model, role, system, ctx)

        repo = GitRepo(self.root / "tracker")
        base = repo.head("main")
        with patch.object(JourneyModel, "complete", simulate):
            self.talk(DIRECT, "tracker", code=2)
            original = current(self.root)
            display = self.talk("show")
            self.assertIn("Reviewer (attempt 1): block", display)
            self.assertIn(issues[0], display)
            for phase, reason in (("unchanged", "identical"), ("partial", "Assess every prior")):
                self.talk("continue", code=2)
                blocked = current(self.root)
                self.assertEqual(blocked["status"], "blocked")
                self.assertIn(reason, blocked["error"])
                self.assertEqual(repo.head(blocked["branch"]), base)
            phase = "review_error"
            self.talk("continue", code=2)
            checked = current(self.root)
            self.assertTrue(checked["verify_checkpoint"])
            phase = "fix"
            self.talk("continue")
            self.assertEqual(current(self.root)["candidate_tree"], checked["checkpoint"])
        final = current(self.root)
        self.assertEqual(repo.head("main"), base)
        self.assertEqual(repo.head(final["commit"] + "^"), base)
        # One run and one checkout throughout. The first attempt's recorded tree still holds what the review blocked.
        self.assertEqual((final["id"], final["checkout"]), (original["id"], original["checkout"]))
        self.assertIn(broad, repo.git("show", original["attempts"][0]["tree"] + ":tracker.py").decode())
        self.assertIn(precise, (Path(final["checkout"]) / "tracker.py").read_text())
        self.assertIn(final["commit"], self.talk("show"))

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

    def test_routing_reply_may_name_guidance_for_an_analysis(self):
        """Intake picks the specialist text by name. Only registry names are kept, and nothing can be written."""
        actual = JourneyModel.complete
        seen = []

        def nominate(model, role, system, context):
            if role == "intake":
                return {"action": "analysis", "guidance": ["methodology-review", "not-a-text", 7]}
            seen.append((system, context))
            return actual(model, role, system, {**context, "request": ASSESS})

        with patch.object(JourneyModel, "complete", nominate):
            shown = self.talk("Is the way this tracker reports blockers sound?", "tracker")
        state = current(self.root)
        self.assertEqual(state["status"], "analyzed")
        self.assertEqual(state["guidance"], ["methodology-review"])
        self.assertIn("Guidance: methodology-review, revision 3 (selected automatically)", shown)
        chosen = state["guidance_selection"]
        self.assertEqual((chosen["source"], [(item["id"], item["revision"], item["role"]) for item in chosen["selected"]]),
                         ("automatic", [("methodology-review", 3, "primary")]))
        self.assertNotIn("selector", chosen)  # The routing call chose it: no second call was made.
        self.assertTrue(seen and all("Methodology review." in system for system, _ in seen))
        self.assertTrue(all("guidance" not in context for _, context in seen))  # The context file is unchanged.
        self.assertFalse(GitRepo(self.root / "tracker").output("branch", "--list", "rockflow/*"))

    def test_one_routing_call_picks_a_short_text_or_none_for_an_everyday_question(self):
        from rockflow import guidance
        actual = JourneyModel.complete
        calls = []

        def route(model, role, system, context):
            calls.append((role, system))
            if role == "intake":
                return {"action": "analysis", "guidance": ["explain-it"] if "come from" in context["message"] else []}
            return actual(model, role, system, {**context, "request": ASSESS})

        with patch.object(JourneyModel, "complete", route):
            shown = self.talk("Where does the status shown in this tracker come from?", "tracker")
            explained, first = current(self.root), list(calls)
            calls.clear()
            quiet = self.talk("What does tracker.py do?", "tracker", fresh=True)
            everyday = current(self.root)
        self.assertEqual((explained["status"], explained["guidance"]), ("analyzed", ["explain-it"]))
        self.assertIn("Guidance: explain-it, revision 1 (selected automatically)", shown)
        self.assertEqual((everyday["status"], everyday["guidance_selection"]), ("analyzed", {"source": "automatic", "selected": []}))
        self.assertNotIn("Guidance:", quiet)
        # The routing call is the only extra one either way, and an everyday question carries no text at all.
        self.assertEqual([role for role, _ in first], ["intake", "analysis", "analysis"])
        self.assertEqual([role for role, _ in calls], ["intake", "analysis", "analysis"])
        suffix = guidance.analysis_suffix(["explain-it"])
        self.assertEqual({system for role, system in first if role == "analysis"},
                         {system + suffix for role, system in calls if role == "analysis"})

    def test_methodology_review_is_guided_and_hands_off_through_the_normal_flow(self):
        from example.conversations.scripted import METHOD
        from rockflow.conversation import project
        from rockflow.memory import read_notes
        repo = GitRepo(self.root / "tracker")
        base = repo.head("main")
        shown = self.talk(METHOD, "tracker")
        review = current(self.root)
        self.assertEqual((review["status"], review["guidance"]), ("analyzed", ["methodology-review"]))
        self.assertEqual(review["verification"], "source_inspection")
        claims = [finding["claim"] for finding in review["analysis"]["findings"]]
        self.assertTrue(claims and all(claim.startswith(("Observed:", "Inferred:", "Assumed:")) for claim in claims))
        self.assertTrue(review["analysis"]["open_questions"][0].startswith("Experiment 1:"))
        for line in ("Guidance: methodology-review", "Recommendation 2: Mark only missing", "Open question: Experiment 1:"):
            self.assertIn(line, shown)
        # Notes are unchanged: findings are leads, and source reading alone verifies nothing.
        notes = read_notes(project(self.configs["tracker"]))
        self.assertEqual(len(notes["hypotheses"]), len(claims))
        self.assertTrue(all(claim in note for claim, note in zip(claims, notes["hypotheses"])))
        self.assertEqual(notes["verified_facts"], [])
        self.assertFalse(repo.output("branch", "--list", "rockflow/*"))
        # Acting on the review is an ordinary change: isolated candidate, executed check, independent review.
        self.talk("Implement the second recommendation")
        change = current(self.root)
        self.assertEqual((change["status"], change["verification"]), ("ready", "behavioral"))
        self.assertNotIn("guidance", change)
        self.assertEqual(change["trigger"]["prior_analysis"]["run_id"], review["id"])
        self.assertIn("Mark only missing", change["trigger"]["prior_analysis"]["selected_recommendation"])
        self.assertEqual([(c["name"], c["code"]) for c in change["attempts"][-1]["checks"]], [("missing-only", 0)])
        self.assertEqual(change["attempts"][-1]["review"]["verdict"], "pass")
        self.assertEqual(repo.head("main"), base)

    def test_a_follow_up_names_one_finding_of_a_review_and_stays_read_only(self):
        from example.conversations.scripted import FOLLOW, METHOD
        repo = GitRepo(self.root / "tracker")
        base = repo.head("main")
        self.talk(METHOD, "tracker")
        review = current(self.root)
        shown = self.talk(FOLLOW)
        answer = current(self.root)
        self.assertEqual((answer["status"], answer["kind"]), ("analyzed", "analysis"))
        self.assertEqual(answer["follow_up"]["focus"], {"run": review["id"], "items": [{"kind": "finding", "number": 3}]})
        self.assertFalse(answer["follow_up"]["source_changed"])
        self.assertIn(f"Follows up on finding 3 of analysis {review['id']}, read at {review['base'][:12]}.", shown)
        # The earlier limit travels with the finding, and the follow-up cites only what it read itself.
        self.assertIn(review["analysis"]["findings"][2]["qualification"], answer["analysis"]["findings"][0]["qualification"])
        self.assertEqual(answer["analysis"]["findings"][0]["evidence"], ["tracker.py"])
        self.assertFalse(repo.output("branch", "--list", "rockflow/*"))
        self.assertEqual(repo.head("main"), base)

    def test_guidance_on_a_routing_reply_never_changes_the_route(self):
        actual = JourneyModel.complete
        systems = []

        def decorate(model, role, system, context):
            reply = actual(model, role, system, context)
            if role == "intake":
                return {**reply, "guidance": ["methodology-review"]}
            systems.append(system)
            return reply

        with patch.object(JourneyModel, "complete", decorate):
            self.talk(DIRECT, "tracker")  # A change: the guidance is dropped and the candidate is built as before.
            change = current(self.root)
            self.assertEqual((change["status"], change["verification"]), ("ready", "behavioral"))
            self.assertNotIn("guidance", change)
            self.assertTrue(systems and not any("Methodology review." in system for system in systems))
            self.talk(ASSESS, "tracker", fresh=True)
        # The numbered-option guard still fires on a follow-up reply that also names guidance.
        wrong = {"action": "followup", "target": "tracker", "recommendation": 1, "guidance": ["methodology-review"]}
        with patch.object(JourneyModel, "complete", side_effect=lambda *args: dict(wrong)):  # A fresh reply each call.
            self.assertIn("explicit recommendation", self.talk("Implement the second recommendation", code=1))
        # A routing question that also names guidance is still just a question.
        ask = {"question": "Which view do you mean?", "guidance": ["methodology-review"]}
        with patch.object(JourneyModel, "complete", side_effect=lambda *args: dict(ask)):
            self.assertIn("Which view do you mean?", self.talk("Tidy the view", "tracker", code=2, fresh=True))
        # Only the change above made a candidate branch.
        self.assertEqual(len(GitRepo(self.root / "tracker").output("branch", "--list", "rockflow/*").splitlines()), 1)

    def test_explicit_analysis_only_fixes_the_action_before_guidance_is_chosen(self):
        """The message alone makes it a read-only analysis. The routing role is then asked which guidance fits,
        and nothing else in its reply is read."""
        actual = JourneyModel.complete
        asked = []

        def misroute(model, role, system, context):
            if role == "intake":
                asked.append((system, dict(context)))
                reply = {"action": "change", "target": "tracker", "recommendation": 1}
                if "defensible" in context["message"]:
                    reply["guidance"] = ["methodology-review", "not-a-text"]
                elif "Trace" in context["message"]:
                    reply["guidance"] = []
                return reply  # The third message gets no list at all.
            return actual(model, role, system, {**context, "request": ASSESS})

        with patch.object(JourneyModel, "complete", misroute):
            self.talk("Analysis only. Is the way this tracker reports blockers defensible?", "tracker")
            guided = current(self.root)
            self.talk("Analysis only. Trace how the tracker shows a blocker. Recommend three approaches and "
                      "explain their tradeoffs.", "tracker", fresh=True)
            plain = current(self.root)
            self.talk("Analysis only. Review the methodology behind the blocker view.", "tracker", fresh=True)
            fallback = current(self.root)
        for state in (guided, plain, fallback):
            self.assertEqual((state["status"], state["kind"]), ("analyzed", "analysis"))
            self.assertNotIn("branch", state)
        # A semantic choice without the keyword, made by the same role that routes ordinary messages.
        self.assertEqual((guided["guidance"], guided["guidance_selection"]["source"]), (["methodology-review"], "automatic"))
        self.assertEqual(guided["guidance_selection"]["selector"]["outcome"], "decided")
        self.assertNotIn("guidance", plain)
        self.assertEqual(plain["guidance_selection"]["source"], "automatic")
        # A reply without a list leaves it to the narrow keyword, as before.
        self.assertEqual((fallback["guidance"], fallback["guidance_selection"]["source"]), (["methodology-review"], "keyword"))
        self.assertEqual(len(asked), 3)  # One small call each, after the action was fixed.
        for system, context in asked:
            self.assertIn("already fixed as a read-only analysis", system)
            self.assertEqual(context["action"], "analysis")
        self.assertFalse(GitRepo(self.root / "tracker").output("branch", "--list", "rockflow/*"))

    def test_the_operators_own_wording_outranks_what_the_routing_reply_names(self):
        actual = JourneyModel.complete

        def route(model, role, system, context):
            if role == "intake":
                reply = {"action": "analysis"}
                if "ordinary" in context["message"]:
                    reply["guidance"] = ["methodology-review"]
                return reply
            return actual(model, role, system, {**context, "request": ASSESS})

        with patch.object(JourneyModel, "complete", route):
            shown = self.talk("Use ordinary source analysis, not a specialist methodology review. How does the tracker "
                              "show a blocker?", "tracker")
            ordinary = current(self.root)
            self.talk("Review how this tracker reports blockers as a measurement problem.", "tracker", fresh=True)
            asked_for = current(self.root)
        # None, said outright, is final: neither the reply's name nor the keyword in the message brings it back.
        self.assertEqual(ordinary["status"], "analyzed")
        self.assertNotIn("guidance", ordinary)
        self.assertEqual(ordinary["guidance_selection"], {"source": "explicit_user", "selected": []})
        self.assertIn("Guidance: none (ordinary analysis, requested in the message)", shown)
        self.assertEqual((asked_for["guidance"], asked_for["guidance_selection"]["source"]),
                         (["methodology-review"], "explicit_user"))
        self.assertFalse(GitRepo(self.root / "tracker").output("branch", "--list", "rockflow/*"))

    def scripted_assessment(self, report, discuss=None, plans=PLANS):
        """The journey model, with the assessment of ASSESS replaced and one more message routed to an analysis."""
        from example.conversations.scripted import assessment, finding, read
        actual = JourneyModel.complete

        def script(model, role, system, context):
            if role == "intake" and context["message"] == discuss:
                return {"action": "analysis"}
            if role == "analysis" and context["request"] == discuss:
                if not context["observations"]:
                    return read("tracker.py")
                return answer_for(assessment("It is still only an assumption: nothing read shows who uses the view.",
                                             [finding("Observed: view() prints a title and a status, and no owner.",
                                                      "tracker.py", "Read again for this follow-up.")],
                                             "Collect one week of who opens the view.", "It takes a week.", "Ask the leads."),
                                  system, plans)
            if role == "analysis" and context["request"] == ASSESS and context["observations"]:
                return answer_for(report, system, plans)
            return actual(model, role, system, context)

        return patch.object(JourneyModel, "complete", script)

    def test_an_assessment_resting_only_on_assumptions_cannot_seed_a_candidate(self):
        from example.conversations.scripted import assessment, finding
        repo = GitRepo(self.root / "tracker")
        base = repo.head("main")
        report = assessment("Nothing was established about who reads this view.",
                            [finding("Assumed: Every item has an owner who reads this view.", "tracker.py",
                                     "Nothing in the source shows it.")],
                            "Show Waiting on beside each item so the lead can see the next dependency.",
                            "Every row gets longer.", "Ask the people who use the view.")
        ask = "What evidence would support that assumption?"
        with self.scripted_assessment(report, ask):
            self.talk(ASSESS, "tracker")
            review = current(self.root)
            self.assertEqual((review["status"], review["next_actions"]["options"]), ("analyzed", ["discuss_or_clarify"]))
            refused = self.talk(IMPLEMENT, code=1)
            self.assertIn("Every finding in that assessment is recorded as an assumption, and an assumption is not evidence "
                          "for a change.", refused)
            session = self.root / "conversation"
            turn = load(session / load(session / "current.json")["turn"] / "run.json")
            self.assertEqual((turn["status"], turn["failure_category"]), ("handoff_stopped", "unsupported"))
            # No candidate: no task branch, no change run, and the base is where it was.
            self.assertFalse(repo.output("branch", "--list", "rockflow/*"))
            self.assertEqual([path.name for path in (self.root / "tracker-runs" / "runs").iterdir()], [review["id"]])
            self.assertEqual(repo.head("main"), base)
            self.assertIn("is recorded as an assumption", self.talk(code=2))  # Showing the turn explains it again.
            # The assumption can still be discussed: the assessment stays in the conversation.
            self.talk(ask)
            answer = current(self.root)
            self.assertEqual((answer["status"], answer["kind"]), ("analyzed", "analysis"))
            self.assertEqual(answer["follow_up"]["focus"], {"run": review["id"], "items": [
                {"kind": "assumption", "number": None, "findings": [1]}]})
        self.assertFalse(repo.output("branch", "--list", "rockflow/*"))

    def test_an_unrelated_observation_does_not_carry_an_option_that_rests_on_an_assumption(self):
        from example.conversations.scripted import assessment, finding
        repo = GitRepo(self.root / "tracker")
        base = repo.head("main")
        report = assessment("The tracker hides the dependency it stores.",
                            [finding("Observed: The view prints only title and status.", "tracker.py", "Read in view()."),
                             finding("Assumed: Every item has an owner who reads this view.", "tracker.py",
                                     "Nothing in the source shows it.")],
                            OWNER_ASSUMED, "Every row gets longer.", "Check populated and legacy rows.")
        report["alternatives"] = ["Mark only missing dependencies in the list and keep populated rows compact."]
        report["support"] = [[2], [1]]  # Each option rests on its own finding: option 1 on the assumption only.
        with self.scripted_assessment(report, plans=dict(PLANS, **{OWNER_ASSUMED: PLANS[OWNER]})):
            self.talk(ASSESS, "tracker")
            review = current(self.root)
            # Proposed as a change, but it rests only on an assumption: its effective action is a discussion.
            self.assertEqual(review["next_actions"]["options"], ["discuss_or_clarify", "implement_change"])
            self.assertEqual(review["published"]["items"][0]["reason_codes"], ["assumption_only_support"])
            refused = self.talk(IMPLEMENT, code=1)  # Recommendation 1, typed outright.
            self.assertIn("Recommendation 1 rests only on findings recorded as assumptions, and an assumption is not "
                          "evidence for a change.", refused)
            self.assertFalse(repo.output("branch", "--list", "rockflow/*"))
            # A recommendation the assessment does support still enters the usual candidate workflow.
            self.talk("Implement the second recommendation")
        change = current(self.root)
        self.assertEqual((change["status"], change["verification"]), ("ready", "behavioral"))
        self.assertEqual(change["trigger"]["prior_analysis"]["run_id"], review["id"])
        self.assertIn("Mark only missing", change["trigger"]["prior_analysis"]["selected_recommendation"])
        self.assertEqual([(check["name"], check["code"]) for check in change["attempts"][-1]["checks"]], [("missing-only", 0)])
        self.assertEqual(change["attempts"][-1]["review"]["verdict"], "pass")
        self.assertEqual(repo.head("main"), base)  # Nothing reaches the base branch without acceptance.

    ASSUMED_ONLY = ("Nothing was established about who reads this view.",
                    [("Assumed: Every item has an owner who reads this view.", "tracker.py", "Nothing in the source shows it.")],
                    "Show Waiting on beside each item so the lead can see the next dependency.",
                    "Every row gets longer.", "Ask the people who use the view.")

    def assumed_only(self):
        from example.conversations.scripted import assessment, finding
        summary, findings, *rest = self.ASSUMED_ONLY
        return assessment(summary, [finding(*item) for item in findings], *rest)

    def test_an_assumption_only_assessment_cannot_seed_a_change_by_any_route(self):
        repo = GitRepo(self.root / "tracker")
        with self.scripted_assessment(self.assumed_only()):
            self.talk(ASSESS, "tracker")
            review = current(self.root)
            output = io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                status = main(["--config", str(self.configs["tracker"]), "change", "Show an owner beside each item.",
                               "--from-analysis", review["id"]])
        self.assertEqual(status, 1, output.getvalue())
        self.assertIn("Every finding in that assessment is recorded as an assumption", output.getvalue())
        self.assertFalse(repo.output("branch", "--list", "rockflow/*"))
        self.assertEqual([path.name for path in (self.root / "tracker-runs" / "runs").iterdir()], [review["id"]])

    def test_an_assumption_only_assessment_is_no_evidence_for_the_change_described_next(self):
        for refused_first in (True, False):
            with self.subTest(refused_first=refused_first):
                with self.scripted_assessment(self.assumed_only()):
                    self.talk(ASSESS, "tracker", fresh=True)
                    review = current(self.root)
                    if refused_first:
                        self.assertIn("is recorded as an assumption", self.talk(IMPLEMENT, code=1))
                    self.talk(DIRECT)  # The operator describes the change, as the refusal advises.
                change = current(self.root)
                self.assertEqual((change["kind"] if "kind" in change else "change", change["status"]), ("change", "ready"),
                                 change.get("error"))
                # The assessment did not ride along as "prior model analysis based on source inspection".
                self.assertNotIn("prior_analysis", change.get("trigger") or {})
                self.assertNotEqual(change["id"], review["id"])
        # An assessment that read something still accompanies a change described after it: tests/test_analysis.py.

    def test_a_refusal_keeps_the_candidate_the_assessment_was_about(self):
        from example.conversations.scripted import assessment, finding, read
        actual = JourneyModel.complete
        ask = "Is the candidate's list honest about what it hides?"
        report = assessment("The candidate marks an item that lacks a dependency.",
                            [finding("Observed: view() marks an item without a dependency.", "tracker.py", "Read in the candidate."),
                             finding("Assumed: Leads read the list every day.", "tracker.py", "Nothing in the source shows it.")],
                            REMOVE_ASSUMED, "The detail is lost.", "Ask the leads.")
        report["alternatives"] = ["Add a legend line to view() in tracker.py."]
        report["support"] = [[2], [1]]
        plans = {REMOVE_ASSUMED: ("implement_change", [("tracker.py", "modify", "Remove the detail view.")],
                                  [("The detail view is gone.", True)])}

        def script(model, role, system, context):
            if role == "intake" and context["message"] == ask:
                return {"action": "analysis"}
            if role == "analysis" and context["request"] == ask:
                return answer_for(report, system, plans) if context["observations"] else read("tracker.py")
            return actual(model, role, system, context)

        self.talk(ASSESS, "tracker")
        self.talk("Implement the second recommendation")
        candidate = current(self.root)
        self.assertEqual(candidate["status"], "ready", candidate.get("error"))
        with patch.object(JourneyModel, "complete", script):
            self.talk(ask)
            about = current(self.root)
            self.assertEqual((about["status"], about["base"]), ("analyzed", candidate["commit"]), about.get("error"))
            self.assertIn("rests only on findings recorded as assumptions", self.talk(IMPLEMENT, code=1))
            self.talk(ask)  # Still about the candidate: the refusal did not drop it.
        session = self.root / "conversation"
        turn = load(session / load(session / "current.json")["turn"] / "run.json")
        self.assertEqual((turn["previous_change"]["id"], turn["source"]["id"]), (candidate["id"], about["id"]))
        again = current(self.root)
        self.assertEqual((again["status"], again["base"]), ("analyzed", candidate["commit"]), again.get("error"))
        self.assertEqual(GitRepo(self.root / "tracker").head("main"), candidate["base"])

    def test_a_turn_routed_before_selections_were_recorded_still_starts(self):
        """Step 1 stored the names a routing reply chose as a list on the turn. Such a turn, continued now before
        its analysis ever started, runs with those names at the revision registered now, and says so."""
        from example.conversations.scripted import METHOD
        import shutil
        self.talk(METHOD, "tracker")
        session = self.root / "conversation"
        turn_path = session / load(session / "current.json")["turn"] / "run.json"
        turn = load(turn_path)
        shutil.rmtree(self.root / "tracker-runs" / "runs" / turn["run"])  # As if the process ended right after routing.
        turn["decision"] = {"action": "analysis", "guidance": ["methodology-review"]}
        save(turn_path, turn)
        self.talk("continue")
        state = current(self.root)
        self.assertEqual((state["status"], state["guidance"]), ("analyzed", ["methodology-review"]))
        chosen = state["guidance_selection"]
        self.assertEqual((chosen["source"], chosen["selected"][0]["revision"]), ("unrecorded", 3))

    def test_refreshed_assessment_keeps_its_guidance(self):
        actual = JourneyModel.complete

        def nominate(model, role, system, context):
            reply = actual(model, role, system, context)
            if role == "intake" and context["message"] == HISTORY:
                return {**reply, "guidance": ["methodology-review"]}
            return reply

        with patch.object(JourneyModel, "complete", nominate):
            self.talk(HISTORY, "history")
        first = current(self.root)
        self.assertEqual(first["guidance"], ["methodology-review"])
        repo = GitRepo(self.root / "history")
        (self.root / "history" / "history.csv").write_text("withdrawn\n")
        repo.git("commit", "-am", "Withdraw records")
        self.assertIn("source revision changed", self.talk(TRANSFER, "tranche", code=1))
        repo.git("revert", "--no-edit", "HEAD")
        from rockflow import guidance
        roles = []

        def watch(model, role, system, context):
            roles.append((role, system))
            return actual(model, role, system, context)

        # A refresh is a new analysis of new source: it keeps what was chosen and what chose it, and takes the
        # text at the revision registered now.
        later = {"revision": 3, "body": "Methodology review. REWRITTEN FOR A LATER RELEASE."}
        with patch.dict(guidance.GUIDANCE["methodology-review"], later), patch.object(JourneyModel, "complete", watch):
            self.talk("refresh")
        refreshed = current(self.root)
        self.assertNotEqual(refreshed["id"], first["id"])
        self.assertEqual((refreshed["request"], refreshed["guidance"]), (HISTORY, ["methodology-review"]))
        chosen = refreshed["guidance_selection"]
        self.assertEqual((chosen["source"], chosen["refreshed_from"], chosen["selected"][0]["revision"]),
                         (first["guidance_selection"]["source"], first["id"], 3))
        self.assertEqual(first["guidance_selection"]["selected"][0]["revision"], 3)
        self.assertEqual({role for role, _ in roles}, {"analysis"})  # No routing call: the record supplied the choice.
        self.assertTrue(all("REWRITTEN FOR A LATER RELEASE" in system for _, system in roles))

    def test_refreshing_an_assessment_recorded_without_guidance_selects_none_anew(self):
        actual = JourneyModel.complete
        self.talk(HISTORY, "history")
        first = current(self.root)
        self.assertNotIn("guidance", first)
        # As a release before selections were recorded left it: no selection at all.
        session = self.root / "conversation"
        turn = load(session / load(session / "current.json")["turn"] / "run.json")
        path = self.root / load(Path(turn["config"]))["storage"] / "runs" / turn["run"] / "run.json"
        save(path, {key: value for key, value in first.items() if key != "guidance_selection"})
        repo = GitRepo(self.root / "history")
        (self.root / "history" / "history.csv").write_text("withdrawn\n")
        repo.git("commit", "-am", "Withdraw records")
        self.assertIn("source revision changed", self.talk(TRANSFER, "tranche", code=1))
        repo.git("revert", "--no-edit", "HEAD")
        roles = []

        def nominate(model, role, system, context):
            roles.append(role)
            reply = actual(model, role, system, context)
            return {**reply, "guidance": ["methodology-review"]} if role == "intake" else reply

        with patch.object(JourneyModel, "complete", nominate):
            self.talk("refresh")
        refreshed = current(self.root)
        self.assertNotEqual(refreshed["id"], first["id"])
        self.assertEqual((refreshed["status"], refreshed["request"]), ("analyzed", HISTORY))
        self.assertNotIn("guidance", refreshed)
        self.assertEqual(refreshed["guidance_selection"], {"source": "unrecorded", "selected": [], "refreshed_from": first["id"]})
        self.assertEqual(set(roles), {"analysis"})  # Nobody was asked: the record's choice of none stands.

    def test_routing_prompt_lists_the_guidance_only_while_the_registry_holds_a_text(self):
        from rockflow import guidance, items
        from rockflow.engine import RELEASE, SOURCE_MAP
        from rockflow.model import COMMON, ROLES
        actual = JourneyModel.complete
        seen = []

        def capture(model, role, system, context):
            seen.append((role, system, sorted(context)))
            reply = actual(model, role, system, context)
            return {**reply, "guidance": ["methodology-review"]} if role == "intake" else reply

        plain = COMMON + "\n\n" + ROLES["intake"]
        with patch.object(JourneyModel, "complete", capture):
            with patch.dict(guidance.GUIDANCE, clear=True):
                self.talk(ASSESS, "tracker")
                self.assertNotIn("guidance", current(self.root))  # Nothing is registered, so nothing can be named.
            self.talk(ASSESS, "tracker", fresh=True)
            self.assertEqual(current(self.root)["guidance"], ["methodology-review"])
        intake = [(system, keys) for role, system, keys in seen if role == "intake"]
        self.assertEqual([system for system, _ in intake], [plain, plain + guidance.intake_suffix()])
        # The routing context is the same either way, apart from the notes the first assessment saved.
        self.assertEqual(intake[0][1], [key for key in intake[1][1] if key != "project_notes"])
        self.assertFalse([key for _, _, keys in seen for key in keys if "guidance" in key])
        analysis = [system for role, system, _ in seen if role == "analysis"]
        plain_analysis = COMMON + "\n\n" + items.PROMPT + SOURCE_MAP + RELEASE  # A new analysis is asked for the contract reply.
        self.assertEqual(analysis, [plain_analysis] * 2
                         + [plain_analysis + guidance.analysis_suffix(["methodology-review"])] * 2)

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

    def test_contract_rejects_incompatible_checks_before_edit(self):
        actual = JourneyModel.complete
        plans = []

        def eager(model, role, system, ctx):
            reply = actual(model, role, system, ctx)
            if role == "plan" and "checks" in reply:
                plans.append(ctx)
                if not ctx.get("response_error"):
                    reply["checks"] = [c["name"] for c in ctx["checks"]]
            return reply

        with patch.object(JourneyModel, "complete", eager):
            self.talk(ASSESS, "tracker")
            assessment = current(self.root)
            self.talk(IMPLEMENT)
        catalog = {c["name"]: c for c in plans[0]["checks"]}
        self.assertIn("alternative acceptance checks", plans[1]["response_error"])
        self.assertIn("missing values Not recorded", catalog["waiting"]["purpose"])
        self.assertEqual(catalog["missing-only"]["visibility"], "contract-only")
        self.assertIn("reopening", catalog["reopened"]["applies_when"])
        self.assertEqual(plans[0]["prior_analysis"]["source_commit"], assessment["base"])
        self.assertEqual(plans[0]["target_project"], str(self.root / "tracker"))
        self.assertEqual(current(self.root)["baseline_checks"].keys(), {"waiting"})

    def test_conflicting_legacy_checks_resume_same_candidate_and_remember_answer(self):
        import sys
        from example.conversations.scripted import VIEW, WAIT_VIEW
        config = load(self.configs["tracker"])
        for check in config["checks"]:
            check.pop("exclusive_group", None)  # Existing config before contracts were annotated.
        config["checks"].append(dict(name="independent", argv=[sys.executable, "-c", "print('PRIVATE HARNESS')"],
                                     kind="static", visibility="hidden", baseline=True))
        save(self.configs["tracker"], config)
        actual = JourneyModel.complete
        partial = """    suffix = " | waiting on: " + item["waiting_on"] if item.get("waiting_on") else ""
    return f"{item['title']} | {item['status']}{suffix}" """
        answer = ("Show populated dependencies and mark missing ones as Not recorded. "
                  "Do not change reopening yet. Only the waiting behavior applies to this request.")
        received = []

        def replay(model, role, system, ctx):
            received.append((role, ctx))
            if role == "implement" and ctx["observations"] and ctx["feedback"]:
                if not ctx["answers"]:
                    return {"question": "Which display behavior and reopening behavior apply?"}
                return {"summary": "Mark missing dependencies.", "edits": [
                    {"path": "tracker.py", "old": partial, "new": WAIT_VIEW}]}
            result = actual(model, role, system, ctx)
            if role == "plan" and "checks" in result and not ctx["answers"]:
                result["checks"] = ["waiting", "missing-only", "reopened"]
            if role == "implement" and "edits" in result:
                result["edits"] = [dict(path="tracker.py", old=VIEW, new=partial)]
            return result

        with patch.object(JourneyModel, "complete", replay):
            self.talk(ASSESS, "tracker")
            self.talk(IMPLEMENT, code=2)
            paused = current(self.root)
            self.assertEqual(paused["status"], "needs_input")
            self.assertEqual([c["code"] for c in paused["attempts"][0]["checks"]], [1, 1, 1, 0])
            self.assertIn("Revised checks", self.talk(answer))
            done = current(self.root)
            self.assertEqual(done["id"], paused["id"])
            self.assertEqual(done["checkout"], paused["checkout"])
            self.assertEqual([c["name"] for c in done["selected_checks"]], ["waiting", "independent"])
            self.assertEqual(done["baseline_checks"]["waiting"]["code"], 1)
            self.assertEqual(done["baseline_checks"]["independent"]["code"], 0)
            self.assertIn("AssertionError", str(next(c["feedback"] for r,c in received
                                                     if r == "implement" and c["feedback"])))
            self.assertNotIn("PRIVATE HARNESS", str(received))
            received.clear()
            self.talk(ASSESS, fresh=True)
            # A clarification settled that request only: a separate request does not receive it as a decision.
            self.assertNotIn(answer, json.dumps(received[-1][1]["project_decisions"]))

    def test_changed_requirement_revises_reviewed_tree_with_alternative_check(self):
        from example.conversations.scripted import WAIT_VIEW
        actual = JourneyModel.complete
        revise = "Change that view: only mark missing dependencies. Keep populated rows compact."
        def respond(model, role, system, ctx):
            if role == "intake" and ctx["message"] == revise:
                self.assertIn("waiting", ctx["previous_change"]["checks"])
                return dict(action="revise", target="tracker")
            if ctx.get("request") == revise:
                if role in ("plan", "implement") and not ctx["observations"]:
                    return {"inspect": {"reads": [{"path": "tracker.py"}]}}
                self.assertEqual(ctx["prior_change"]["previous_checks"], ["waiting"])
                if role == "plan":
                    return dict(summary=revise, steps=["Switch to compact display"], paths=["tracker.py"],
                                checks=["missing-only"])
                if role == "implement":
                    return dict(summary="Only label missing fields", edits=[dict(path="tracker.py", old=WAIT_VIEW,
                                new=WAIT_VIEW.replace(" | Waiting on: {waiting}", "{suffix}").replace(
                                    "    return", '    suffix = " | Waiting on: Not recorded" if not item.get("waiting_on") else ""\n    return'))])
                return dict(verdict="pass", findings=[], summary="Compact display check passed.", **selection_account(ctx))
            return actual(model, role, system, ctx)
        with patch.object(JourneyModel, "complete", respond):
            self.talk(ASSESS, "tracker")
            self.talk(IMPLEMENT)
            first = current(self.root)
            self.talk(revise, code=2)
        new = current(self.root)
        self.assertEqual(new["base"], first["commit"])
        self.assertEqual(new["status"], "blocked")
        self.assertIn("no execution approval", new["error"])
        self.assertFalse(new["baseline_checks"]["missing-only"]["runner_invoked"])
        self.assertNotIn("commit", new)


class StabilizationTests(unittest.TestCase):
    """Step 2 stabilization, through the public talk flow: typed selections, structured evidence and notes."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        approve_scripted_candidates(self, self.root)
        self.configs = setup(self.root)
        self.calls = []

    talk = ConversationTests.talk

    def branches(self):
        return GitRepo(self.root / "tracker").output("branch", "--list", "rockflow/*")

    def turn(self):
        session = self.root / "conversation"
        return load(session / load(session / "current.json")["turn"] / "run.json")

    def intake(self, routes):
        """JourneyModel, with these intake replies by message and every call recorded."""
        actual = JourneyModel.complete

        def complete(model, role, system, context):
            self.calls.append((role, context.get("message") or context.get("request")))
            if role == "intake" and context["message"] in routes:
                return dict(routes[context["message"]])
            return actual(model, role, system, context)

        return patch.object(JourneyModel, "complete", complete)

    # 1. A typed option number selects that displayed item, deterministically.
    def test_a_typed_option_that_routing_replaces_is_rejected_before_any_repository_work(self):
        self.talk(ASSESS, "tracker")
        follow = {"action": "followup", "target": "tracker"}
        for message in ("Implement option 2", "Implement recommendation 2", "implement the second option"):
            for wrong in (dict(follow, recommendation=1), {"action": "change", "target": "tracker"}, {"action": "analysis"}):
                with self.subTest(message=message, wrong=wrong):
                    self.calls.clear()
                    with self.intake({message: wrong}):
                        shown = self.talk(message, code=1)
                    self.assertIn("explicit recommendation number: return followup with recommendation 2", shown)
                    self.assertEqual({role for role, _ in self.calls}, {"intake"})  # No plan, edit or analysis call.
                    self.assertEqual(self.turn()["status"], "routing")
                    self.assertFalse(self.branches())
                    self.talk(ASSESS, "tracker", fresh=True)

    def test_a_typed_option_that_routing_honours_produces_that_option(self):
        for message in ("Implement option 2", "Implement recommendation 2"):
            with self.subTest(message):
                self.talk(ASSESS, "tracker", fresh=True)
                with self.intake({message: {"action": "followup", "target": "tracker", "recommendation": 2}}):
                    self.talk(message)
                state = current(self.root)
                self.assertEqual(state["status"], "ready", state.get("error"))
                self.assertIn("Mark only missing", state["trigger"]["prior_analysis"]["selected_recommendation"])
                # Acceptance stays explicit: the target branch is untouched until the operator accepts.
                self.assertEqual(GitRepo(self.root / "tracker").head("main"), state["base"])
                self.assertNotIn("acceptance", state)

    def test_a_missing_or_ambiguous_option_is_asked_about_before_routing(self):
        self.talk(ASSESS, "tracker")
        for message, question in (("Implement option 5", "the latest answer has options 1 to 2, so there is no option 5"),
                                  ("Implement option 1 or 2", "That names more than one option"),
                                  ("Implement options 1 and 2", "That names more than one option"),
                                  ("Implement option 2 and recommendation 1", "That names more than one option")):
            with self.subTest(message):
                self.calls.clear()
                with self.intake({}):
                    self.assertIn(question, self.talk(message, code=2))
                self.assertEqual(self.calls, [])  # Asked before any model call.
                self.assertEqual(self.turn()["status"], "route_question")
                self.talk(ASSESS, "tracker", fresh=True)
        # The answer may be only the number, and it is bound as the selection.
        self.talk("Implement option 5", code=2)
        with self.intake({"Implement option 5": {"action": "followup", "target": "tracker", "recommendation": 1}}):
            self.assertIn("explicit recommendation number: return followup with recommendation 2", self.talk("2", code=1))
        self.assertFalse(self.branches())
        self.talk(ASSESS, "tracker", fresh=True)
        self.talk("Implement option 5", code=2)
        with self.intake({"Implement option 5": {"action": "followup", "target": "tracker", "recommendation": 2}}):
            self.talk("2")
        self.assertIn("Mark only missing", current(self.root)["trigger"]["prior_analysis"]["selected_recommendation"])
        self.assertNotIn("user_decisions", json.dumps(self.turn().get("answers")))
        self.assertEqual([answer.get("about") for answer in self.turn()["answers"]], ["selection"])

    def test_a_later_answer_that_only_mentions_an_option_never_replaces_the_typed_one(self):
        """Review: "Implement option 2", then an answer mentioning recommendation 1, ended in a candidate for 1."""
        self.talk(ASSESS, "tracker")
        actual = JourneyModel.complete

        def complete(model, role, system, context):
            if role == "intake" and context["message"] == "Implement option 2":
                if not context["clarifications"]:
                    return {"question": "Keep the existing summary wording?"}
                return {"action": "followup", "target": "tracker", "recommendation": 1}
            return actual(model, role, system, context)

        with patch.object(JourneyModel, "complete", complete):
            self.talk("Implement option 2", code=2)
            shown = self.talk("Yes, and keep recommendation 1's summary wording", code=1)
        self.assertIn("explicit recommendation number: return followup with recommendation 2", shown)
        self.assertFalse(self.branches())

    def test_selection_wording(self):
        from rockflow.conversation import selected
        cases = {"Implement option 2": (2, None, True), "Implement recommendation 2": (2, None, True),
                 "Please implement option #3.": (3, None, True), "Go with the second option": (2, None, True),
                 "Implement option 1 or 2": (None, "ambiguous", True), "Implement options 2-3": (None, "ambiguous", True),
                 "Please implement option 2, then option 3": (None, "ambiguous", True),
                 "Implement option 2 as well as option 3": (None, "ambiguous", True),
                 "Implement the second option and the third option": (None, "ambiguous", True),
                 "Implement option 2. Then implement option 3.": (None, "ambiguous", True),
                 "Implement option 2 and first run the tests": (2, None, True),
                 "Explain recommendation 2": (2, None, False),  # Named, but not an instruction to implement it.
                 "Add a second option to the export menu": (None, None, False),
                 "Change option parsing in cli.py": (None, None, False), "Implement one of these": (None, None, False)}
        for message, expected in cases.items():
            with self.subTest(message):
                self.assertEqual(selected(message), expected)
        self.assertEqual(selected("2", bare=True), (2, None, True))
        self.assertEqual(selected("the second", bare=True), (2, None, True))
        self.assertEqual(selected("2 and 3", bare=True)[1], "ambiguous")
        self.assertEqual(selected("2 because it is simpler", bare=True), (None, None, False))

    # 2. A guided analysis records structured evidence, and the hand-off reads only that.
    UNSEEN = "Should this tracker show who owns each implementation? Review the methodology."

    def guided(self, structured):
        actual = JourneyModel.complete
        reply = {"summary": "Nothing in the tracker records an owner.",
                 "findings": [{"claim": "We assume every implementation has an owner who reads this view.",
                               "evidence": ["tracker.py"],
                               "qualification": "The source contains no evidence of an owner: no field, no column."}],
                 "recommendation": "Add an owner column to view() in tracker.py.", "tradeoffs": ["Longer rows."],
                 "open_questions": [], "verification": "Ask who reads the view."}
        if structured:
            reply["findings"][0]["basis"] = "assumed"
            reply["support"] = [[1]]

        def complete(model, role, system, context):
            if role == "intake" and context["message"] == self.UNSEEN:
                return {"action": "analysis", "guidance": ["methodology-review"]}
            if role == "intake" and context["message"] == "Implement option 1":
                return {"action": "followup", "target": "tracker", "recommendation": 1}
            if role == "analysis" and context["request"] == self.UNSEEN:
                if not context["observations"]:
                    return {"inspect": {"reads": [{"path": "tracker.py"}]}}
                self.calls.append(system)
                answer = answer_for(json.loads(json.dumps(reply)), system, PLANS)
                if not structured:  # A contract reply that leaves out a finding's basis.
                    del answer["findings"][0]["basis"]
                return answer
            return actual(model, role, system, context)

        return patch.object(JourneyModel, "complete", complete)

    def test_an_assumption_in_ordinary_words_cannot_reach_a_candidate(self):
        with self.guided(structured=True):
            self.talk(self.UNSEEN, "tracker")
            analysed = current(self.root)
            self.assertEqual(analysed["status"], "analyzed", analysed.get("error"))
            self.assertEqual(analysed["evidence_structure"], "requested")
            self.assertIn('"basis":"observed"', self.calls[-1])  # The contract asks for each finding's basis itself.
            self.assertEqual(analysed["next_actions"]["options"], ["discuss_or_clarify"])
            shown = self.talk("Implement option 1", code=1)
        self.assertIn("recorded as an assumption, and an assumption is not evidence for a change", shown)
        self.assertEqual(self.turn()["status"], "handoff_stopped")
        self.assertFalse(self.branches())

    def test_a_guided_reply_without_its_evidence_structure_is_not_recorded(self):
        with self.guided(structured=False):
            self.talk(self.UNSEEN, "tracker", code=2)
            stopped = current(self.root)
        self.assertEqual(stopped["status"], "blocked")
        self.assertIn("findings[1] is missing basis", stopped["error"])
        self.assertNotIn("analysis", stopped)
        self.assertFalse(self.branches())

    # 7. Clarifications are not project decisions, and a finding's qualification is kept with it.
    def test_a_clarification_is_not_saved_as_a_project_decision(self):
        self.talk(ASSESS, "tracker")
        actual = JourneyModel.complete

        def ask(model, role, system, context):
            if role == "intake" and context["message"] == "Implement one of these" and not context["clarifications"]:
                return {"question": "Which unit should it count?"}
            if role == "intake" and context["message"] == "Implement one of these":
                return {"action": "followup", "target": "tracker", "recommendation": 2}
            return actual(model, role, system, context)

        with patch.object(JourneyModel, "complete", ask):
            self.talk("Implement one of these", code=2)
            self.talk("Assume one open rule.")
            self.talk(HISTORY, "history", fresh=True)  # The next turn is when answers were remembered before.
        from rockflow.conversation import project
        from rockflow.memory import read_notes
        for name in ("tracker", "history"):
            notes = read_notes(project(self.configs[name]))
            self.assertEqual(notes["user_decisions"], [], name)
            self.assertNotIn("one open rule", json.dumps(notes))
        notes = read_notes(project(self.configs["tracker"]))
        self.assertTrue(all("not verified" in note or "not evidence" in note for note in notes["hypotheses"]))

    def test_a_hypothesis_note_keeps_the_qualification_and_says_what_it_is(self):
        from rockflow.memory import NOTE_CHARS, hypothesis
        state = {"id": "20261201-000000-aaaaaaaaaa"}
        assumed = hypothesis(state, 2, {"claim": "Assumption: the unit is one open rule.", "evidence": ["rules.py"],
                                        "qualification": "If a rule can be reopened, every count is overstated."})
        self.assertEqual(assumed, "Analysis 20261201-000000-aaaaaaaaaa, finding 2 (assumption, not evidence): Assumption: the "
                                  "unit is one open rule. Qualification: If a rule can be reopened, every count is overstated.")
        worded = hypothesis(state, 1, {"claim": "We assume every item has an owner.", "evidence": ["a.py"],
                                       "qualification": "No owner field exists.", "basis": "assumed"})
        self.assertIn("(assumption, not evidence)", worded)
        read = hypothesis(state, 1, {"claim": "Observed: c.", "evidence": ["a.py"], "qualification": "q.", "basis": "observed"})
        self.assertIn("(observed, not verified)", read)
        # A qualification longer than the old 300-character cut is kept whole.
        middle = "word " * 150
        self.assertIn(middle.strip(), hypothesis(state, 1, {"claim": "c", "evidence": ["a.py"], "qualification": middle}))
        # One too long for a note is cut with a mark that says so, and the note stays within the limit.
        huge = hypothesis(state, 1, {"claim": "c" * 2000, "evidence": ["a.py"], "qualification": "q " * 1000})
        self.assertLessEqual(len(huge), NOTE_CHARS)
        self.assertTrue(huge.endswith("(shortened; the full qualification is in analysis 20261201-000000-aaaaaaaaaa)"))


class ConcretePatchFlowTests(unittest.TestCase):
    """Live: two implementation-ready UI patches were recorded as discussions, so no implementation was offered.

    Under the analysis contract the model proposes each patch as an implement_change item with its targets and a
    required check; the prose of the patch is only its description.
    """

    setUp, talk = StabilizationTests.setUp, ConversationTests.talk
    branches, turn = StabilizationTests.branches, StabilizationTests.turn

    def answer(self, routes):
        """JourneyModel answering PATCHES with the two patches, and routing the given messages as scripted."""
        from example.conversations.scripted import PATCH_ONE, PATCH_TWO, PATCHES
        actual = JourneyModel.complete

        def complete(model, role, system, context):
            if role == "intake" and context["message"] in routes:
                return dict(routes[context["message"]])
            if role == "intake" and context["message"] == PATCHES:
                return {"action": "analysis"}
            if role == "analysis" and context["request"] == PATCHES:
                if not context["observations"]:
                    return {"inspect": {"reads": [{"path": "tracker.py"}]}}
                plans = {text: ("implement_change", [("tracker.py", "modify", "The waiting view changes as described.")],
                                [("The new behavior is covered by a passing test.", True)]) for text in (PATCH_ONE, PATCH_TWO)}
                return answer_for({"summary": "Two independent patches to the waiting panel.",
                                   "findings": [{"claim": "view() prints only the title and status of an item.",
                                                 "evidence": ["tracker.py"], "qualification": "Read in view()."}],
                                   "recommendation": PATCH_ONE, "alternatives": [PATCH_TWO],
                                   "tradeoffs": ["A taller panel.", "One more control."], "open_questions": [],
                                   "verification": "Run the two new test files."}, system, plans)
            return actual(model, role, system, context)

        return patch.object(JourneyModel, "complete", complete)

    def test_both_patches_are_offered_and_a_typed_option_2_binds_to_option_2(self):
        from example.conversations.scripted import PATCH_TWO, PATCHES
        from rockflow.dashboard import view as V
        wrong = {"action": "followup", "target": "tracker", "recommendation": 1}
        right = dict(wrong, recommendation=2)
        with self.answer({}):
            self.talk(PATCHES, "tracker")
        analysed = current(self.root)
        self.assertEqual(analysed["next_actions"]["options"], ["implement_change", "implement_change"])
        items = V.option_actions({"run": analysed, "turn": {}})
        self.assertEqual([item["button"] for item in items], ["Implement option 1", "Implement option 2"])
        # The typed selection reaches the existing binding: routing that picks option 1 is refused before planning.
        with self.answer({"Implement option 2": wrong}):
            self.assertIn("explicit recommendation number: return followup with recommendation 2",
                          self.talk("Implement option 2", code=1))
        self.assertFalse(self.branches())
        with self.answer({}):
            self.talk(PATCHES, "tracker", fresh=True)
        with self.answer({"Implement option 2": right}):
            self.talk("Implement option 2")
        state = current(self.root)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(state["trigger"]["prior_analysis"]["selected_recommendation"], PATCH_TWO)
        self.assertNotIn("acceptance", state)  # Acceptance stays explicit.



class LiveShapeFlowTests(unittest.TestCase):
    """Live TST, through talk: the answer showed three options, all for discussion, and no Implement action."""

    setUp, talk = StabilizationTests.setUp, ConversationTests.talk
    branches, turn = StabilizationTests.branches, StabilizationTests.turn

    def answer(self, routes, calls):
        from example.conversations.scripted import LIVE_PATCHES, live_contract_answer
        actual = JourneyModel.complete

        def complete(model, role, system, context):
            calls.append(role)
            if role == "intake" and context["message"] in routes:
                return dict(routes[context["message"]])
            if role == "intake" and context["message"] == LIVE_PATCHES:
                return {"action": "analysis"}
            if role == "analysis" and context["request"] == LIVE_PATCHES:
                if not context["observations"]:
                    return {"inspect": {"reads": [{"path": "tracker.py"}]}}
                return live_contract_answer()
            return actual(model, role, system, context)

        return patch.object(JourneyModel, "complete", complete)

    def test_two_options_both_offered_and_the_tradeoff_stays_with_option_2(self):
        from example.conversations.scripted import LIVE_ONE, LIVE_PATCHES, LIVE_TRADEOFF_TWO, LIVE_TWO
        from rockflow.dashboard import view as V
        calls = []
        with self.answer({}, calls):
            shown = self.talk(LIVE_PATCHES, "tracker")
        state = current(self.root)
        analysis = state["analysis"]
        self.assertEqual([analysis["recommendation"], *analysis["alternatives"]], [LIVE_ONE, LIVE_TWO])
        self.assertNotIn("Recommendation 3", shown)
        self.assertIn(LIVE_TRADEOFF_TWO.split(": ", 1)[1], analysis["tradeoffs"][1])  # Item 2 carries its own tradeoff.
        self.assertNotIn("attached_tradeoffs", state)  # Nothing is moved by reading prose: the item states it.
        self.assertEqual(len(state["published"]["items"]), 2)
        self.assertEqual(state["next_actions"]["options"], ["implement_change", "implement_change"])
        items = V.option_actions({"run": state, "turn": {}})
        self.assertEqual([(item["button"], item["message"]) for item in items],
                         [("Implement option 1", "Implement recommendation 1"),
                          ("Implement option 2", "Implement recommendation 2")])
        self.assertIn(LIVE_TRADEOFF_TWO.split(": ", 1)[1], items[1]["tradeoff"])
        self.assertIn("Option kinds (published): 1 implement_change, 2 implement_change", "\n".join(V.engine_details(state)))
        # Nothing starts by itself: an answer is read-only.
        self.assertEqual([role for role in calls if role not in ("intake", "analysis")], [])
        self.assertFalse(self.branches())

    def test_typed_option_2_produces_option_2_and_never_option_1(self):
        from example.conversations.scripted import LIVE_PATCHES, LIVE_TWO
        follow = {"action": "followup", "target": "tracker"}
        for wrong in (dict(follow, recommendation=1), {"action": "change", "target": "tracker"}, {"action": "analysis"},
                      dict(follow, recommendation=3)):
            with self.subTest(wrong=wrong):
                calls = []
                with self.answer({}, calls):
                    self.talk(LIVE_PATCHES, "tracker", fresh=True)
                calls.clear()
                with self.answer({"Implement option 2": wrong}, calls):
                    self.assertIn("explicit recommendation number: return followup with recommendation 2",
                                  self.talk("Implement option 2", code=1))
                self.assertEqual(set(calls), {"intake"})  # Stopped before any plan, edit or check.
                self.assertFalse(self.branches())
        calls = []
        with self.answer({}, calls):
            self.talk(LIVE_PATCHES, "tracker", fresh=True)
        with self.answer({"Implement option 2": dict(follow, recommendation=2)}, calls):
            self.talk("Implement option 2")
        state = current(self.root)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(state["trigger"]["prior_analysis"]["selected_recommendation"], LIVE_TWO)
        self.assertNotIn("acceptance", state)  # Acceptance stays explicit.
        self.assertEqual(GitRepo(self.root / "tracker").head("main"), state["base"])
