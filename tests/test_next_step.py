"""What a stop offers next: an option carried to a target that moved, a conflict decided before a rebuild, the finding behind a repeat, a ready message.

Fictional projects: the rule catalogue of example.conversations.options and the shop of test_everyday_tasks. Model replies are scripted. Git, checks,
approvals and Accept are real.
"""
from pathlib import Path
import unittest
from unittest.mock import patch

from rockflow import guidance, items, unfinished
from rockflow.core import Stop, load, save
from rockflow.dashboard import view
from rockflow.troubleshooting import stop_kind
from example.conversations.options import OptionsModel, answer
from test_everyday_tasks import edit
from test_fewer_stops import DOCUMENTED, FINDING, REQUEST, RIGHT_AT_ONCE, TEST, Discount, Journey
import test_options_journey as options_journey
import test_requested_checks as requested


class AnOptionWhenTheTargetMoved(options_journey.OptionsJourneyTests):
    """Option 2 is built and reviewed. Then somebody else's commit reaches main."""
    for name in dir(options_journey.OptionsJourneyTests):
        if name.startswith("test"):
            locals()[name] = None
    del name

    def setUp(self):
        super().setUp()
        self.answered()
        self.talk("Implement option 2")
        self.first = self.current()
        self.assertEqual(self.first["status"], "ready", self.first.get("error"))
        self.engine = options_journey.project(self.config)

    def advance(self, path, content):
        (self.root / "rulebook" / path).write_text(content)
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Somebody else's change")
        return self.repo.head("main")

    def reason(self):
        return self.engine.candidate_report(self.first["id"])["revalidation"]

    def test_it_is_carried_when_nothing_of_it_and_nothing_it_rests_on_changed(self):
        head = self.advance("notes.txt", "Fictional.\n")
        self.assertEqual(self.reason(), {"possible": True, "reason": ""})
        OptionsModel.calls.clear()
        self.talk("revalidate")
        run = self.current()
        self.assertEqual((run["status"], run["base"], run["trigger"]["retry_of"]), ("ready", head, self.first["id"]), run.get("error"))
        self.assertEqual(OptionsModel.calls.count("implement"), 0)
        self.assertEqual(OptionsModel.calls.count("review"), 2)  # The independent review is made again, on the new base.
        self.assertTrue(run["attempts"][-1]["checks"])
        self.assertEqual(run["trigger"]["prior_analysis"]["selected_item"], self.first["trigger"]["prior_analysis"]["selected_item"])
        self.assertEqual(self.repo.output("diff", head, run["commit"]), self.diff(self.first))
        self.assertEqual(self.repo.head("main"), head)

    def test_its_approval_is_asked_for_again(self):
        self.advance("notes.txt", "Fictional.\n")
        dropped = self.engine._revalidation(self.first, self.repo, self.engine._run_directory(self.first["id"]))[1]["revalidated_from"]["dropped"]
        self.assertIn("approved_test_tree", dropped)

    def test_it_is_refused_when_one_of_its_files_changed_there(self):
        source = (self.root / "rulebook/rulebook/panel.py").read_text()
        self.advance("rulebook/panel.py", source + "\n# A note.\n")
        self.assertRegex(self.reason()["reason"], r"rulebook/panel\.py.*Refresh that answer and choose the option again.*exported")

    def test_it_is_refused_when_only_its_evidence_changed(self):
        source = (self.root / "rulebook/tests/test_panel.py").read_text()
        self.advance("tests/test_panel.py", source + "\n# A note.\n")
        self.assertRegex(self.reason()["reason"], r"rests on tests/test_panel\.py.*Refresh that answer")

    def test_it_is_refused_when_its_answer_is_damaged(self):
        self.advance("notes.txt", "Fictional.\n")
        path = self.engine._run_directory(self.first["trigger"]["prior_analysis"]["run_id"]) / "run.json"
        state = load(path)
        state["published"]["summary"] = "Something else."
        save(path, state)
        self.assertFalse(self.reason()["possible"])

    def test_a_stopped_one_says_so_and_goes_on_when_told(self):
        path = self.engine._run_directory(self.first["id"]) / "run.json"
        state = load(path)
        state.pop("commit")  # As it was just before the commit: staged, checked and reviewed.
        self.repo.git("reset", "--soft", self.base, cwd=state["checkout"])
        save(path, dict(state, status="blocked", error="Stopped."))
        head = self.advance("notes.txt", "Fictional.\n")
        said = self.talk("continue", code=None)
        stopped = self.current()
        self.assertIn("blocker", stopped, said)
        self.assertEqual((stopped["status"], stopped["blocker"]["code"]), ("blocked", "target_moved"))
        self.assertIn("Send revalidate", stopped["error"])
        self.talk("revalidate")
        self.assertEqual((self.current()["status"], self.current()["base"]), ("ready", head))


class AConflictIsDecidedFirst(Journey):
    def setUp(self):
        super().setUp()
        self.configure(corrections=0)
        self.old, _ = self.finish(self.say(REQUEST, Discount([RIGHT_AT_ONCE, TEST], [DOCUMENTED])))
        self.assertEqual(self.old["status"], "blocked")
        source = (self.repo.root / "orders.py").read_text()
        (self.repo.root / "orders.py").write_text(source.replace("def shipping", "# Shipping comes after the total.\ndef shipping", 1))
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Somebody else's line in the same place")
        self.model = Discount([DOCUMENTED])
        self.model.objected = True

    def asked(self):
        run = self.say("continue")
        self.assertEqual((run["status"], "rebuild_review" in run), ("needs_input", True), run.get("error"))
        self.assertEqual(self.model.asked, [])  # No implementation, no plan: nothing was made again yet.
        self.assertIn("orders.py", run["question"])
        self.assertIn("candidate export " + self.old["id"], run["question"])
        return run

    def test_nothing_is_rebuilt_before_the_person_says_so(self):
        self.asked()
        self.model.batches = [[RIGHT_AT_ONCE, TEST]]
        self.model.edits = [edit("orders.py", "# Shipping comes", RIGHT_AT_ONCE["new"].replace("def shipping", "") + "# Shipping comes"), TEST]
        self.model.batches = [self.model.edits]
        run, stops = self.finish(self.say("rebuild it"))
        self.assertEqual((run["status"], run["base"]), ("ready", self.repo.head("main")), run.get("error"))
        self.assertEqual(stops, ["diff"])
        self.assertIn("# Shipping comes after the total.", self.repo.output("show", run["commit"] + ":orders.py"))
        self.assertEqual(self.repo.head(f"refs/rockflow/candidates/{self.old['id']}^{{tree}}"), self.old["checkpoint"])

    def test_leaving_it_changes_nothing_and_the_earlier_one_stays(self):
        self.asked()
        with self.assertRaisesRegex(Stop, "rebuild it"):
            self.say("hmm")
        run = self.say("no")
        self.assertEqual((run["status"], run["blocker"]["code"], self.model.asked), ("blocked", "not_rebuilt", []))
        self.assertIn("candidate export " + self.old["id"], run["error"])
        self.assertIn(b"member_total", self.ws.export_candidate("shop", self.old["id"]))

    def test_after_a_no_it_is_still_listed_and_continue_asks_again(self):
        self.asked()
        self.assertIn(self.old["id"], [row["run"] for row in unfinished.kept(self.ws.engine("shop"))[0]])
        self.say("no")
        self.assertIn(self.old["id"], [row["run"] for row in unfinished.kept(self.ws.engine("shop"))[0]])
        self.asked()

    def test_the_page_has_a_button_for_each_choice(self):
        self.asked()
        from test_fewer_stops import OnScreen, RUNNER
        page = OnScreen.page(self)
        self.assertEqual([e.value for e in page.exception], [])
        self.assertIn("Rebuild it on the current version", [b.label for b in page.button])
        next(b for b in page.button if b.label == "Leave it").click().run()
        self.assertTrue(RUNNER.wait(60))
        self.assertEqual(self.ws.view(self.chat)["turns"][-1]["run"]["blocker"]["code"], "not_rebuilt")


class TheRepeatStop(Journey):
    def stopped(self, model=None):
        """The review names one finding. The correction takes it back, so the candidate is the one that was blocked."""
        self.model = model or Discount([RIGHT_AT_ONCE, TEST], [edit("orders.py", "* 90 / 100", "* 91 / 100"), edit("orders.py", "* 91 / 100", "* 90 / 100")])
        run, _ = self.finish(self.say(REQUEST))
        self.assertEqual((run["status"], run["blocker"]["code"]), ("blocked", "repeated"), run.get("error"))
        return run

    def test_it_names_the_finding_and_one_step(self):
        run = self.stopped()
        self.assertIn("orders.py: " + FINDING["issue"], run["error"])
        self.assertIn("continue: ", run["error"])
        self.assertEqual(run["error"].count("The one step"), 1)

    def test_that_step_reaches_the_implementer_and_the_reviewer_and_gets_it_done(self):
        run = self.stopped()
        self.model.batches, words = [[DOCUMENTED]], "Say in the description that shipping comes on top."
        self.model.edits = [DOCUMENTED]
        run, stops = self.finish(self.say("continue: " + words))
        self.assertEqual((run["status"], stops), ("ready", ["diff"]), run.get("error"))
        told = [ctx for role, ctx in self.model.asked if role == "implement"][-1]
        self.assertEqual(told["feedback"]["owner_says"], words)
        self.assertEqual(told["answers"][-1]["answer"], words)
        self.assertEqual([ctx for role, ctx in self.model.asked if role == "review"][-1]["answers"][-1]["answer"], words)
        self.assertEqual(len({attempt.get("tree") for attempt in run["attempts"]}), 2)

    def test_words_alone_pass_nothing(self):
        """The blocked candidate itself stays blocked, whatever is said."""
        self.stopped()
        self.model.objected = True
        run, _ = self.finish(self.say("continue: It is fine as it is."))
        self.assertEqual((run["status"], run["blocker"]["code"]), ("blocked", "repeated"), run.get("error"))

    def test_the_words_survive_the_question_about_a_file_staged_by_hand(self):
        run = self.stopped()
        checkout = Path(run["checkout"])
        (checkout / "tests/test_extra.py").write_text("import unittest\n")
        self.repo.git("add", "tests/test_extra.py", cwd=checkout)
        words = "Say in the description that shipping comes on top."
        asked = self.say("continue: " + words)
        self.assertIn("scope_review", asked, asked.get("error"))
        self.model.batches, self.model.edits = [[DOCUMENTED]], [DOCUMENTED]
        run = self.say("yes")
        self.assertEqual(run["answers"][-1]["answer"], words)

    def test_there_must_be_something_to_go_on_with(self):
        with self.assertRaisesRegex(Stop, "continue: "):
            self.stopped()
            self.say("continue:")


class ADecisionAndStatedExamples(requested.ParserTests):
    for name in dir(requested.ParserTests):
        if name.startswith("test"):
            locals()[name] = None
    del name

    def test_free_words_never_stand_beside_a_proof_of_the_first_examples(self):
        self.model.block_review = True
        run = self.attempt()
        for words in ("Return upper case for both instead.", "Say in the comment of parse that it trims."):
            with self.subTest(words), self.assertRaisesRegex(Stop, "revise: and the whole request"):
                self.ws.send(self.chat, "continue: " + words)
        kept = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertEqual((kept["id"], kept["status"], kept["checkpoint"], kept["answers"]), (run["id"], "blocked", run["checkpoint"], run["answers"]))
        self.model.block_review = False
        self.assertNotIn("Your clarification may change", self.ws.send(self.chat, "continue").get("error") or "")  # Not a dead end.

    def test_the_step_that_a_repeat_stop_names_is_one_that_is_taken(self):
        engine = self.ws.engine(self.ws.projects()[0]["id"])
        for request, step in (('Fix copper.parse("  Lime  ") -> "lime"', "Send:\n\nrevise: <"), ("Make the colours nicer", "Send:\n\ncontinue: <")):
            state = dict(request=request, answers=[], checkpoint="t", blocking_findings=[dict(tree="t", path="copper.py", issue="Wrong")])
            engine._unchanged(state, "the same finding")
            self.assertIn(step, state["blocker"]["action"])


class WhereTheCauseIs(unittest.TestCase):
    def kind(self, category, code=None, **run):
        return stop_kind(dict(dict(status="blocked", failure_category=category, blocker={"code": code}), **run))

    def test_each_kind_is_told_apart_by_its_record(self):
        failed, blocked = [dict(checks=[dict(code=1)])], [dict(checks=[dict(code=0)], review={"verdict": "block"})]
        for found, words in ((self.kind("temporary_failure"), "model or its connection"), (self.kind("malformed_json"), "model or its connection"),
                             (self.kind("verification", "check_program_missing"), "This computer"), (self.kind("environment"), "This computer"),
                             (self.kind("verification", "check_input_missing"), "test setup"), (self.kind("target_moved", "target_moved"), "target branch moved"),
                             (self.kind("verification", attempts=failed), "a check failed"), (self.kind("budget", attempts=blocked), "independent review")):
            self.assertIn(words, found)
        found = [dict(path="a.py", issue="Wrong")]
        self.assertIn("a check failed", self.kind("unchanged_failure", "repeated", attempts=failed, blocking_findings=found))
        refused = self.kind("unchanged_failure", "repeated", attempts=[{}], blocking_findings=found)
        self.assertIn("did not settle what the independent review found", refused)
        self.assertNotIn("tests passed", refused)
        for found in (self.kind("policy"), self.kind("verification"), self.kind("budget"), self.kind("verification", status="ready"),
                      self.kind("verification", attempts=[dict(checks=[dict(code=None, error="Timed out")])])):
            self.assertEqual(found, "")  # Not guessed.


class AnEvaluation(options_journey.OptionsJourneyTests):
    for name in dir(options_journey.OptionsJourneyTests):
        if name.startswith("test"):
            locals()[name] = None
    del name

    def test_the_refusal_has_the_message_to_send_and_it_works(self):
        reply = answer()
        reply["items"][1] = dict(reply["items"][1], intent="prepare_evaluation", targets=[])
        with patch("example.conversations.options.answer", return_value=reply):
            state = self.answered()
            shown = self.talk("Implement option 2", code=None)
            message = "Analysis only. Prepare an evaluation plan for option 2 of your last answer."
            self.assertIn("Ready to send: " + message, shown)
            self.assertEqual(view.option_actions({"run": state, "turn": {}})[1]["message"], message)
            self.talk(message)
        self.assertEqual(self.current()["status"], "analyzed")
        self.assertEqual(self.current()["follow_up"]["anchor"], state["id"])


class WhichGuidance(unittest.TestCase):
    def test_a_negated_wish_gets_none_whatever_routing_nominates(self):
        for request, name in (("Don't rethink the report, just explain totals", "rethink-a-report"),
                              ("Do not rethink this workflow. Explain the steps", "rethink-a-workflow"),
                              ("Explain the report without rethinking the dashboard.", "rethink-a-report")):
            with self.subTest(request):
                self.assertEqual(guidance.decide(request, None, [name])["selected"], [])
                self.assertEqual(guidance.decide(request, None, None)["selected"], [])

    def test_quoted_words_are_what_the_question_is_about(self):
        for request in ("Explain why the label says 'rethink the report'", "Why does the page say \"rethink the workflow\"?",
                        "Where is “methodology” shown?", "What does `rethink-a-report` do?", 'Why does it print "use a methodology review"?'):
            with self.subTest(request):
                self.assertEqual(guidance.decide(request, None, None)["selected"], [])

    def test_a_wish_is_still_one(self):
        def names(request, nominated=None):
            return [row["id"] for row in guidance.decide(request, None, nominated)["selected"]]
        self.assertEqual(names("Rethink the report."), ["rethink-a-report"])
        self.assertEqual(names("Don't just rethink the report, say who reads it."), ["rethink-a-report"])
        self.assertEqual(names("Why not rethink the workflow?", ["rethink-a-workflow"]), ["rethink-a-workflow"])
        self.assertEqual(names("Do not rethink the report. Rethink the workflow.", ["rethink-a-report", "rethink-a-workflow"]), ["rethink-a-workflow"])
        self.assertEqual(names('Nobody reads "Rethink the report". What should it be?', ["rethink-a-report"]), ["rethink-a-report"])
        self.assertEqual(names("'Rethink the report'"), ["rethink-a-report"])
        for request in ("Do not forget to rethink the report", "Don't hesitate to rethink the report"):
            self.assertEqual(names(request, ["rethink-a-report"]), ["rethink-a-report"])
        self.assertEqual(names("don't use rethink-a-report", ["rethink-a-report"]), [])


if __name__ == "__main__":
    unittest.main()
