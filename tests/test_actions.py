"""What an analysis's options lead to: a conservative reading of their wording, and what may seed a change.

Every example is fictional.
"""
import copy
import unittest

from rockflow import actions
from rockflow.actions import DISCUSS, EVALUATE, EVIDENCE, IMPLEMENT


def finding(claim, path="tally.py", qualification="Read at the pinned revision."):
    return {"claim": claim, "evidence": [path], "qualification": qualification}


def analysis(findings, recommendation, *alternatives, open_questions=()):
    return {"summary": "A fictional assessment.", "findings": list(findings), "recommendation": recommendation,
            "alternatives": list(alternatives), "tradeoffs": [], "open_questions": list(open_questions),
            "verification": "Read the cited files."}


OBSERVED = finding("Observed: tally() counts a blank status as coded.")
INFERRED = finding("Inferred: Two spellings of one status are counted apart.")
ASSUMED = finding("Assumed: Every response appears once in the export.")
UNLABELLED = finding("A blank status is counted as coded.")
CHANGE = "Add a check for a blank status in tally.py."


class ClassificationTests(unittest.TestCase):
    def kinds(self, expected, examples):
        for text in examples:
            with self.subTest(text):
                self.assertEqual(actions.classify(text), expected)

    def test_a_plain_request_to_change_the_repository_is_an_implementation(self):
        self.kinds(IMPLEMENT, (
            "Change the status mapping.", "Add a warning.", "Modify the grouping logic.", "Add tests or a script.",
            "Implement the selected code recommendation.", CHANGE, "Guard the division in per_serving().",
            "Add scale_recipe() in a new pantry/scaling.py that returns a scaled copy, and use it wherever amounts are shown.",
            "Document the rule in README.md.", "Add a regression test for a blank status.",
            "Option 2: Rename is_coded to counts_as_coded.",
            "Fix evaluate() in rules.py so zero is accepted.",  # A function called evaluate() is code, not an evaluation.
        ))

    def test_a_discussion_or_clarification_is_never_an_implementation(self):
        self.kinds(DISCUSS, (
            "Clarify what \"resolved\" means.", "Discuss whether reopened tickets should count.", "Challenge an assumption.",
            "Explain a finding.", "Should a blank status mean coded upstream, or unknown?", "Keep the current rule.",
            "Decide who owns the definition, then record it.", "Agree a definition of resolved with the team.",
        ))

    def test_a_change_is_not_read_into_an_option_that_does_not_plainly_ask_for_one(self):
        self.kinds(DISCUSS, (
            # A number alone, or an abstract "change", "improve" or "fix".
            "Option 1.", "Fix the denominator problem.", "Change the approach.", "Improve the matching.", "Fix the error.",
            # An analytical method worth trying is not an edit.
            "Use a rule-based matcher on normalised notes.", "Adopt the simplest baseline: a count of rows.",
            "Replace the method with a weighted score.", "Count only an explicit list of statuses as coded.",
            "Scale only when showing a recipe, leaving stored recipes alone.",
            # What code could eventually do.
            "The code could validate statuses against a list.", "Add a validation step later, once the definition is agreed.",
            "Consider adding a check for blank statuses.", "Eventually store the status in its own column.",
            # Pointing two ways is unclear, and unclear is a discussion.
            "Write a script to run Experiment 1.", "Add a script that exports the missing history.",
            "", "   ", None, 7, ["Add a warning."],
        ))

    def test_missing_evidence_and_evaluations_are_told_apart(self):
        self.kinds(EVIDENCE, (
            "Supply the missing export history.", "Obtain human-reviewed labels.", "Confirm the status vocabulary.",
            "Inspect data not currently in scope.", "Collect dated dependency notes.", "Ask the survey team for last month's export.",
        ))
        self.kinds(EVALUATE, (
            "Prepare Experiment 1.", "Define a labelled sample.", "Create an evaluation plan.", "Build an experiment specification.",
            "Run Experiment 1 on a larger sample of items before choosing a display.", "Measure how often a blank status occurs.",
            "Compare both rules on the same export.", "Pilot the stricter rule on one month.",
        ))

    def test_an_open_question_is_an_experiment_missing_evidence_or_a_question_and_never_a_change(self):
        self.assertEqual(actions.open_kind("Experiment 1: Does counting blanks change the share?"), EVALUATE)
        self.assertEqual(actions.open_kind("experiment #2: compare both rules."), EVALUATE)
        self.assertEqual(actions.open_kind("The export history is not in the repository; supply last month's export."), EVIDENCE)
        for text in ("Should a blank status mean coded?", CHANGE, "An experiment might help.", "", None):
            with self.subTest(text):
                self.assertEqual(actions.open_kind(text), DISCUSS)


class SupportTests(unittest.TestCase):
    def test_an_assessment_without_a_finding_or_with_only_assumptions_supports_nothing(self):
        self.assertEqual(actions.unsupported(analysis([], CHANGE)), "The assessment recorded no supported findings to implement.")
        for findings in ([ASSUMED], [ASSUMED, finding("Assumption: Statuses never change after export.")],
                         [finding("  assumed - nobody edits the export by hand.")]):
            with self.subTest(findings=findings):
                for number in (None, 1):
                    reason = actions.unsupported(analysis(findings, CHANGE), number)
                    self.assertIn("Every finding in that assessment is labelled as an assumption", reason)
                    self.assertIn("describe the change you want directly", reason)

    def test_an_observed_or_inferred_finding_supports_an_option_that_states_no_assumption(self):
        for findings in ([OBSERVED], [INFERRED], [ASSUMED, OBSERVED], [UNLABELLED]):
            with self.subTest(findings=findings):
                self.assertEqual(actions.unsupported(analysis(findings, CHANGE), 1), "")
                self.assertEqual(actions.unsupported(analysis(findings, CHANGE)), "")
        # A finding without a label is treated as it always was, so an older assessment keeps working.
        self.assertEqual(actions.unsupported(analysis([UNLABELLED, finding("Assumptions are listed in the README.")], CHANGE), 1), "")

    def test_an_unrelated_observation_does_not_support_an_option_that_rests_on_an_assumption(self):
        mixed = [OBSERVED, ASSUMED]
        for option in ("Assuming every response appears once, remove the duplicate check in tally.py.",
                       "On the assumption that statuses never change, remove the status column.",
                       "Assumed: no response repeats. Remove the duplicate check in tally.py.",
                       "Remove the duplicate check in tally.py (finding 2).",
                       "As findings 2 and 2 show, remove the duplicate check in tally.py."):
            with self.subTest(option):
                reason = actions.unsupported(analysis(mixed, option, CHANGE), 1)
                self.assertIn("Recommendation 1 rests on an assumption, not on a finding read from the source", reason)
                self.assertEqual(actions.unsupported(analysis(mixed, option, CHANGE), 2), "")  # The other option stands.
        # An option that also cites what was read is supported by that.
        for option in ("Assuming every response appears once (finding 2), add the blank check that finding 1 calls for.",
                       "Add a check for a blank status in tally.py (findings 1 and 2)."):
            with self.subTest(option):
                self.assertEqual(actions.unsupported(analysis(mixed, option), 1), "")
        # The reply does not link an option to findings, so an option that states no basis is not refused.
        self.assertEqual(actions.unsupported(analysis(mixed, "Remove the duplicate check in tally.py."), 1), "")
        for number in (0, 3, "1", None):
            self.assertEqual(actions.unsupported(analysis(mixed, CHANGE), number), "")


class RecordedKindsTests(unittest.TestCase):
    def setUp(self):
        self.analysis = analysis([OBSERVED, ASSUMED], CHANGE, "Run Experiment 1 on last month's export.",
                                 "Obtain human-reviewed labels.", "Clarify what coded means.",
                                 open_questions=["Experiment 1: Does counting blanks change the share?",
                                                 "The export history is not in the repository; supply it.",
                                                 "Should a blank status mean coded upstream?"])

    def test_every_option_and_open_question_gets_one_kind(self):
        self.assertEqual(actions.next_actions(self.analysis), {
            "options": [IMPLEMENT, EVALUATE, EVIDENCE, DISCUSS], "open_questions": [EVALUATE, EVIDENCE, DISCUSS]})
        self.assertEqual(set(actions.KINDS), {DISCUSS, EVIDENCE, EVALUATE, IMPLEMENT})

    def test_an_option_worded_as_a_change_is_a_discussion_when_nothing_supports_it(self):
        only_assumed = analysis([ASSUMED], CHANGE, "Add a warning.")
        self.assertEqual(actions.next_actions(only_assumed)["options"], [DISCUSS, DISCUSS])
        stated = analysis([OBSERVED, ASSUMED], "Assuming no response repeats, remove the duplicate check in tally.py.", CHANGE)
        self.assertEqual(actions.next_actions(stated)["options"], [DISCUSS, IMPLEMENT])
        self.assertEqual(actions.next_actions(analysis([], CHANGE))["options"], [DISCUSS])

    def test_a_record_keeps_the_kinds_it_was_given_and_an_older_one_is_read_conservatively(self):
        read = actions.next_actions(self.analysis)
        # Recorded kinds are used as they are, so a later change to the reading cannot alter what a past answer offered.
        recorded = {"options": [DISCUSS, DISCUSS, DISCUSS, IMPLEMENT], "open_questions": [DISCUSS, DISCUSS, DISCUSS]}
        run = {"analysis": self.analysis, "next_actions": copy.deepcopy(recorded)}
        self.assertEqual(actions.of(run), recorded)
        # A record from before kinds were recorded, or one that does not fit its analysis, is read from the wording.
        for stored in (None, "x", {}, {"options": [IMPLEMENT]}, {"options": ["build_it"] * 4, "open_questions": ["x"] * 3},
                       {"options": [IMPLEMENT] * 4, "open_questions": [IMPLEMENT] * 3}):
            with self.subTest(stored=stored):
                older = {"analysis": self.analysis, "next_actions": copy.deepcopy(stored)}
                kinds = actions.of(older)
                self.assertEqual(kinds["open_questions"], read["open_questions"])
                if not (isinstance(stored, dict) and stored.get("options") == [IMPLEMENT] * 4):
                    self.assertEqual(kinds["options"], read["options"])
                self.assertEqual(older["next_actions"], stored)  # Reading never writes a kind back.
        self.assertNotIn("next_actions", self.analysis)


if __name__ == "__main__":
    unittest.main()
