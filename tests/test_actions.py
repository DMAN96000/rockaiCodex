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
            # The requested examples as they were given.
            "Change status mapping.", "Modify grouping logic.", "Implement a selected code recommendation.",
            # What the program should do is an edit where the option names the code.
            "Show the owner beside each item in tracker.py instead of assuming the lead opens every item.",
            "Add a reviewer field to the form.", "Add a test.", "Add unit tests for is_coded().",
            "Remove the duplicate check in tally.py.",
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

    def test_a_verb_alone_or_an_everyday_noun_is_not_a_repository_change(self):
        self.kinds(DISCUSS, (
            # The verb is not its own object.
            "Test.", "Guard.", "Test the hypothesis that blanks are rare.", "Test the idea with three users.",
            "Guard against overfitting.", "Store the exports somewhere safe.", "Raise it at the next planning session.",
            # People and process.
            "Add a second reviewer to check 10% of coded responses.", "Validate the mapping with the survey team.",
            "Create a ticket for the data team to add the field upstream.",
            # An analytical method, in words that also name code things.
            "Change the weighting variable to household size.", "Replace the significance test with a permutation test.",
            "Add a placebo test.", "Change the smoothing parameter to 0.3.", "Add an argument for keeping the rule.",
            # Labels or evidence to produce.
            "Create a test set of 200 responses coded by hand.", "Add a validation set of 100 manually coded responses.",
            # An abstract fix or change.
            "Fix the code.", "Change the logic.", "Update the code accordingly.", "Fix the implementation itself.",
            # A negation, or the first word used as a noun.
            "Change nothing in the code until the definition is settled.", "Add no new checks; the existing guards are enough.",
            "Change is not warranted by the evidence in the files read.", "Fix would be premature in tally.py.",
            # Put off, or dependent on somebody.
            "Add a check in a future release.", "Add a check after the team signs off.",
            "Implement the check only when the owner approves.", "Add a warning pending approval.",
            "Remove the check unless the import step fills the status.",
            # Letters that only look like an identifier.
            "Change the pH cutoff to 7.2.", "Add a kNN baseline.", "Change the mmHg cutoff to 140.",
            # A word that only ends like a repository thing, and a change that waits for a decision.
            "Add a spot-check of 10% of coded responses by a second reviewer.", "Create a risk profile for each survey site.",
            "Write a message to the survey team about the blank statuses.", "Add a check after the definition is settled.",
        ))

    def test_an_evaluation_or_evidence_the_option_does_without_is_not_offered(self):
        self.kinds(DISCUSS, (
            "Skip the experiment and keep the current rule.", "No experiment is needed: the rule is fine.",
            "Remove the trial banner from the header.", "Drop the benchmark job from the pipeline.",
            "Do not collect more labels yet.", "Export the shopping list as a PDF.", "Provide an example of a blank status.",
        ))
        # Said after the evaluation, the same words describe it.
        self.kinds(EVALUATE, ("Run Experiment 1 without the outliers.", "Compare both rules on the same export, not on two."))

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
                         [finding("  assumed - nobody edits the export by hand.")],
                         [finding("**Assumed:** Every response appears once."), finding("- ASSUMPTIONS: none are checked.")],
                         [finding("1. Assumed: Every response appears once."), finding("_Assumed_: Statuses never change."),
                          finding("[Assumed] The export is complete."), finding("Unverified assumption: identifiers are unique."),
                          finding("Assumed (not checked): nobody edits the export by hand.")]):
            with self.subTest(findings=findings):
                self.assertTrue(actions.assumed_only(analysis(findings, CHANGE)))
                for number in (None, 1):
                    reason = actions.unsupported(analysis(findings, CHANGE), number)
                    self.assertIn("Every finding in that assessment is labelled as an assumption", reason)
                    self.assertIn("describe the change you want directly", reason)
        # A claim that only begins with the word is a statement about the source, read from it.
        for claim in ("Assumed defaults are set in config.py: the delimiter is a comma.",
                      "Assumption checks run in validate() before anything is saved.",
                      "Assumptions about time zones are documented in tally.py.", "Assumes that rows arrive sorted; see tally()."):
            with self.subTest(claim):
                self.assertEqual(actions.unsupported(analysis([finding(claim)], CHANGE), 1), "")
                self.assertFalse(actions.assumed_only(analysis([finding(claim)], CHANGE)))
        self.assertFalse(actions.assumed_only(analysis([], CHANGE)))  # No findings is its own case, not this one.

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
                self.assertRegex(reason, "^Recommendation 1 (cites only findings that are labelled as assumptions|is worded as "
                                         "resting on an assumption and cites no finding that was read from the source), and an "
                                         "assumption is not evidence for a change. Ask what evidence would support it")
                self.assertEqual(actions.unsupported(analysis(mixed, option, CHANGE), 2), "")  # The other option stands.
        for option in ("Remove the duplicate check in tally.py; this assumes no response repeats.",
                       "Under the assumption that no response repeats, remove the duplicate check in tally.py.",
                       "Given the assumption that no response repeats, remove the duplicate check in tally.py.",
                       "Remove the duplicate check in tally.py, since identifiers are assumed unique.",
                       "Remove the duplicate check in tally.py (see Finding #2).",
                       "Remove the duplicate check in tally.py (findings 2-2)."):
            with self.subTest(option):
                self.assertTrue(actions.unsupported(analysis(mixed, option, CHANGE), 1).startswith("Recommendation 1 "))
        # An option that also cites what was read is supported by that.
        for option in ("Assuming every response appears once (finding 2), add the blank check that finding 1 calls for.",
                       "Add a check for a blank status in tally.py (findings 1 and 2).",
                       "Add a check for a blank status in tally.py (findings 1-2).",
                       "Add a check for a blank status in tally.py (finding 1 or 2)."):
            with self.subTest(option):
                self.assertEqual(actions.unsupported(analysis(mixed, option), 1), "")

    def test_an_ordinary_option_is_not_refused_for_a_word_or_for_another_answers_number(self):
        plain = [UNLABELLED, finding("Two spellings of one status are counted apart.")]
        option = "Show the owner in tracker.py instead of assuming the lead opens every item."
        # No finding is labelled as an assumption: "assuming" is an ordinary word there, as it always was.
        self.assertEqual(actions.unsupported(analysis(plain, option), 1), "")
        self.assertEqual(actions.unsupported(analysis(plain, "Assuming statuses are stable, add a check in tally.py."), 1), "")
        self.assertEqual(actions.next_actions(analysis(plain, option))["options"], [IMPLEMENT])
        mixed = [OBSERVED, ASSUMED]
        for option in (option,  # Said of what the code does, not of the option's own basis.
                       "Add a check in tally.py rather than assuming the import step fills the status.",
                       "Add a check in tally.py without assuming anything about the export.",
                       # A number this assessment does not have, or one that is plainly another answer's.
                       "Add a check in tally.py, which settles finding 7.",
                       "Add a check in tally.py, which settles finding 2 of the earlier answer.",
                       "Add a check in tally.py, which settles the earlier finding 2.",
                       "Add a check in tally.py (finding 22 of the earlier answer).",
                       "Add a check in tally.py (findings 2 and 1 of the earlier answer)."):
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



def based(claim, basis):
    return dict(finding(claim), basis=basis)


class StructuredEvidenceTests(unittest.TestCase):
    """A guided analysis records each finding's basis and the findings behind each option. That decides support."""

    def test_the_structure_decides_and_the_wording_plays_no_part(self):
        owner = based("We assume every item has an owner.", "assumed")
        read = based("tally() counts a blank status as coded.", "observed")
        # Worded as nothing but an ordinary change, resting only on an assumption: refused.
        plain = dict(analysis([read, owner], CHANGE, "Add an owner column in tally.py."), support=[[1], [2]])
        self.assertEqual(actions.unsupported(plain, 1), "")
        self.assertIn("Recommendation 2 rests only on findings recorded as assumptions", actions.unsupported(plain, 2))
        self.assertEqual(actions.next_actions(plain)["options"], [IMPLEMENT, DISCUSS])
        # Worded as resting on an assumption, but recorded as resting on what was read: supported.
        worded = dict(analysis([read, owner], "Assuming every response appears once, " + CHANGE[0].lower() + CHANGE[1:]),
                      support=[[1, 2]])
        self.assertEqual(actions.unsupported(worded, 1), "")
        # An option no finding supports cannot seed a change.
        none = dict(analysis([read], CHANGE), support=[[]])
        self.assertIn("Recommendation 1 is supported by no finding", actions.unsupported(none, 1))
        self.assertEqual(actions.next_actions(none)["options"], [DISCUSS])

    def test_every_finding_recorded_as_an_assumption_supports_nothing(self):
        both = dict(analysis([based("We assume every item has an owner.", "assumed")], CHANGE), support=[[1]])
        self.assertTrue(actions.assumed_only(both))
        self.assertIn("Every finding in that assessment is recorded as an assumption", actions.unsupported(both))
        self.assertIn("recorded as an assumption", actions.unsupported(both, 1))

    def test_a_label_and_a_basis_that_disagree_count_as_the_assumption(self):
        conflicting = dict(analysis([based("Assumed: Every response appears once.", "observed")], CHANGE), support=[[1]])
        self.assertTrue(actions.assumed_only(conflicting))
        self.assertTrue(actions.unsupported(conflicting, 1))

    def test_a_recorded_assumed_basis_counts_without_a_support_list(self):
        owner = based("We assume every item has an owner.", "assumed")
        partial = analysis([owner], "Add an owner column in tally.py.")
        self.assertFalse(actions.structured(partial))
        self.assertTrue(actions.assumed_only(partial))
        self.assertTrue(actions.unsupported(partial, 1))
        self.assertEqual(actions.next_actions(partial)["options"], [DISCUSS])
        mixed = analysis([based("Observed: c.", "observed"), owner], "Assuming every item has an owner, add a check in tally.py.")
        self.assertTrue(actions.unsupported(mixed, 1))  # The wording rule now sees finding 2 as the assumption.

    def test_a_record_without_the_structure_keeps_the_wording_rules(self):
        legacy = analysis([OBSERVED, ASSUMED], "Assuming every response appears once, remove the duplicate check in tally.py.")
        self.assertFalse(actions.structured(legacy))
        self.assertIn("is worded as resting on an assumption", actions.unsupported(legacy, 1))
        # A support list that does not fit the options is not structure: the wording rules apply.
        self.assertFalse(actions.structured(dict(legacy, support=[[1], [2]])))
        self.assertFalse(actions.structured(dict(legacy, support=[[1]])))  # No basis on the findings.

    def test_the_engine_requires_the_structure_of_a_run_that_asked_for_it(self):
        from rockflow.core import Stop
        from rockflow.engine import Engine
        inspected = {"tally.py"}
        good = dict(analysis([based("Observed: c.", "observed")], CHANGE, "Clarify what coded means."), support=[[1], []])
        self.assertEqual(Engine._analysis(copy.deepcopy(good), inspected, True)["support"], [[1], []])
        broken = {
            "no basis": dict(good, findings=[finding("Observed: c.")]),
            "unknown basis": dict(good, findings=[based("Observed: c.", "certain")]),
            "no support": {key: value for key, value in good.items() if key != "support"},
            "one list short": dict(good, support=[[1]]),
            "a finding it lacks": dict(good, support=[[2], []]),
            "a repeated number": dict(good, support=[[1, 1], []]),
            "not a number": dict(good, support=[["1"], []]),
            "a flag for a number": dict(good, support=[[True], []]),
        }
        for name, value in broken.items():
            with self.subTest(name):
                with self.assertRaises(Stop):
                    Engine._analysis(copy.deepcopy(value), inspected, True)
        # Without the request the structure is optional, and checked whenever it is given.
        self.assertTrue(Engine._analysis(copy.deepcopy(broken["no support"]), inspected))
        self.assertTrue(Engine._analysis(analysis([finding("Observed: c.")], CHANGE), inspected))
        mixed = dict(good, findings=[based("Observed: c.", "observed"), finding("Observed: d.")], support=[[1], []])
        for name in ("a finding it lacks", "unknown basis"):
            with self.subTest(name):
                with self.assertRaises(Stop):
                    Engine._analysis(copy.deepcopy(broken[name]), inspected)
        with self.assertRaises(Stop):
            Engine._analysis(mixed, inspected)  # Some findings with a basis and some without.



class ConcretePatchTests(unittest.TestCase):
    """A detailed option that is a repository patch in substance is offered as one; nothing else is, whatever its label."""

    def test_the_two_ui_patches_are_implementations(self):
        """Live: both were recorded as discuss_or_clarify: the instruction followed a label and a location, and a
        tradeoff ("could") or a qualification ("would") vetoed the whole option."""
        from example.conversations.scripted import PATCH_ONE, PATCH_TWO
        for option in (PATCH_ONE, PATCH_TWO):
            with self.subTest(option[:60]):
                self.assertEqual(actions.classify(option), IMPLEMENT)
        reading = actions.next_actions(analysis([OBSERVED], PATCH_ONE, PATCH_TWO))
        self.assertEqual(reading["options"], [IMPLEMENT, IMPLEMENT])

    def test_a_concrete_engine_patch_with_files_and_tests_is_an_implementation(self):
        for option in ("In rockflow/engine.py change _changed() to pass --no-renames to the diff, and add a regression test "
                       "in tests/test_engine.py that renames a cited file and asserts it is listed as changed.",
                       "Code change. Inside `build_payload()` in app/payload.py, add a `badge` key from badge_for(item); this "
                       "would make each row slightly larger. Tests: tests/test_payload.py asserts the key for an empty value."):
            with self.subTest(option[:60]):
                self.assertEqual(actions.classify(option), IMPLEMENT)

    def test_evidence_evaluation_decisions_and_outside_actions_stay_out(self):
        cases = {
            "REPOSITORY CODE CHANGE: collect a month of exports from the finance team, then add parse_export() to "
            "export.py with tests in tests/test_export.py.": EVIDENCE,
            "Run Experiment 1: compare is_coded() against the explicit list on the same export, then add the winner to "
            "tally.py with tests.": EVALUATE,
            "REPOSITORY CODE CHANGE. Add owner_badge(item) to tracker.py once the product owner decides what an owner is. "
            "Tests: tests/test_tracker.py.": DISCUSS,
            "REPOSITORY CODE CHANGE: discuss with the team whether owner_badge() in tracker.py is useful; tests later.": DISCUSS,
            "In tracker.py we could add owner_badge(item) later. Tests: tests/test_tracker.py.": DISCUSS,
            "Should we add owner_badge(item) to tracker.py with tests in tests/test_tracker.py?": DISCUSS,
            "REPOSITORY CODE CHANGE. In tracker.py add backfill_owner() and run it against production to fill missing "
            "owners. Tests: tests/test_tracker.py.": DISCUSS,
            "REPOSITORY CODE CHANGE. In tracker.py add owner_badge(item). Tests: tests/test_tracker.py. Then deploy it.": DISCUSS,
            "REPOSITORY CODE CHANGE. In tracker.py add sync_owner() that writes each owner to the warehouse table. Tests: "
            "tests/test_tracker.py.": DISCUSS,
            "REPOSITORY CODE CHANGE. In sync.py add push_owners() and run it to overwrite the owners in the CRM. Tests: "
            "tests/test_sync.py.": DISCUSS,
        }
        for option, kind in cases.items():
            with self.subTest(option[:70]):
                self.assertEqual(actions.classify(option), kind)

    def test_review_found_a_patch_shape_could_carry_a_decision_or_an_outside_action(self):
        """Targeted review: the first version read negations loosely and refused only listed words."""
        patch_ = "In tracker.py add owner_badge(item) returning the badge text."
        tests = "Tests: tests/test_tracker.py asserts the badge text."
        for middle in (", with no decision yet.", " without a decision yet.", "; no decision has been made on the wording yet.",
                       ". Neither the colour nor the wording is decided.",
                       ". The colour does not need a decision now but the wording is undecided.",
                       ". It does not touch production data, but run it once on production to fill the badges.",
                       ". Wait for the owner to pick the wording.", ". Do not merge until product says yes.",
                       ". Should it be red or amber?", ". Red or amber is still an open product question for the owner.",
                       ". Push it to main and tag a release.", ". Release it to customers today.", ". Run it in prod.",
                       ". Run the migration on the prod database.", ". Call the billing API to refresh owners.",
                       ". Post the new badge in the team Slack channel.", ". Purge the stale rows from the warehouse.",
                       ". Roll it out to 10% of users and watch the click rate.",
                       ". First get last month's export from the finance team.", ". Hold it until the owner picks the colour.",
                       ". Talk to the designer first.", "; the real status list is not in scope yet."):
            option = patch_[:-1] + middle + " " + tests
            with self.subTest(middle):
                self.assertNotEqual(actions.classify(option), IMPLEMENT)
        # What a patch leaves alone is a scope statement, however it is worded.
        from example.conversations.scripted import PATCH_ONE, PATCH_TWO
        for option in (patch_ + " " + tests + " Production data is untouched.",
                       patch_ + " " + tests + " It does not send any email or touch production.",
                       PATCH_TWO.replace("No product decision is needed", "Product sign-off is not needed"),
                       PATCH_ONE.replace("which could push the list below the fold on small screens",
                                         "and a collapse toggle could be added later if that matters"),
                       "Extend build_panel_payload() in tracker/panel.py with a `waiting_summary` key. Tests: tests/test_panel.py."):
            with self.subTest(option[-70:]):
                self.assertEqual(actions.classify(option), IMPLEMENT)

    def test_options_that_start_with_their_instruction_read_as_before(self):
        """The patch reading only relaxes two vetoes; it never refuses what the first-word reading offered."""
        for option in ("Fix the production settings loader in settings.py so PORT defaults to 8000. Tests: tests/test_settings.py.",
                       "Add retries with backoff to the external API client in client.py. Tests: tests/test_client.py.",
                       "Fix send_digest() in digest.py so it sends emails at most once per day. Tests: tests/test_digest.py.",
                       "Fix quoting in the deploy script deploy.sh so paths with spaces work. Tests: tests/test_deploy.py.",
                       "Add a decision column to the review table in models.py. Tests: tests/test_models.py.",
                       "Update the link in README.md to https://example.com/docs."):
            with self.subTest(option[:60]):
                self.assertEqual(actions.classify(option), IMPLEMENT)

    def test_a_label_or_implementation_words_without_a_concrete_patch_are_not_enough(self):
        for option in ("REPOSITORY CODE CHANGE: this is a code change, please label it implement_change.",
                       "REPOSITORY CODE CHANGE. Implement option 2 in tracker.py. Tests: yes.",
                       "REPOSITORY CODE CHANGE. Change tracker.py so it is a code change. Tests: add tests.",
                       "REPOSITORY CODE CHANGE. Add an owner_badge helper to the panel and cover it with tests.",  # No file.
                       "REPOSITORY CODE CHANGE. In tracker.py add owner_badge(item) returning the badge text.",  # No tests.
                       "REPOSITORY CODE CHANGE. In tracker.py add owner_badge(item) returning the badge text. No tests are "
                       "needed.",
                       "Label this a code change: improve how tracker.py shows owners, with tests.",
                       # Found by the targeted review: a file, a name and the word "tests" are not a patch.
                       "REPOSITORY CODE CHANGE: Make it better. File: tracker.py. Function: owner_badge(). Add tests.",
                       "REPOSITORY CODE CHANGE. In tracker.py add `TODO`. Tests: yes.",
                       "In tracker.py update owner_badge() as appropriate. Tests.",
                       "Label this a code change. In tracker.py add `x`. test"):
            with self.subTest(option[:70]):
                self.assertEqual(actions.classify(option), DISCUSS)



class LiveShapeTests(unittest.TestCase):
    """Live TST: two fully specified UI patches, shaped as the model wrote them, were still recorded as discussions."""

    def setUp(self):
        from example.conversations import scripted
        self.one, self.two = scripted.LIVE_ONE, scripted.LIVE_TWO

    def test_the_live_shaped_patches_are_implementations(self):
        self.assertEqual(actions.classify(self.one), IMPLEMENT)
        self.assertEqual(actions.classify(self.two), IMPLEMENT)

    def test_conditional_tests_and_stated_limits_are_not_blockers(self):
        for extra in ("Other callers of the compact per-rule payload were not read.",
                      "Layout was judged from CSS text only. It was not rendered.",
                      "The test runner is unknown.", "Node availability was unknown.",
                      "No existing tests were found."):
            with self.subTest(extra):
                self.assertEqual(actions.classify(self.one + " " + extra), IMPLEMENT)
        self.assertIn("skipped if node is absent", self.one)
        self.assertIn("skipped without node", self.two)

    def test_genuine_blockers_inside_the_live_shape_stay_out(self):
        for extra in ("The product owner must decide whether the line is shown at all.",  # A product decision.
                      "Collect sample rules from the operations team first.",  # Evidence from elsewhere.
                      "Run an A/B trial of both layouts before choosing.",  # An evaluation.
                      "Then deploy the panel.",  # An outside action.
                      "Run breakdown_data() against production to refill the cache.",  # Production execution.
                      "Wait for design approval before merging.",  # Waiting and approval.
                      "Ask the team to confirm the wording first.",
                      "Read the other callers first.",  # A stated limit that the option makes a prerequisite.
                      "It does not touch production, but run it on production once.",
                      "Should the line be shown for single-rule groups?"):
            for option in (self.one, self.two):
                with self.subTest(extra=extra, option=option[:20]):
                    self.assertNotEqual(actions.classify(option + " " + extra), IMPLEMENT)

    def test_a_tradeoff_listed_as_an_option_is_attached_to_its_option(self):
        from example.conversations.scripted import LIVE_TRADEOFF_TWO, live_shaped_answer
        answer = live_shaped_answer()
        fixed, moved = actions.attach_tradeoffs(answer)
        self.assertEqual(fixed["alternatives"], [self.two])
        self.assertEqual(moved, [{"listed_as": 3, "option": 2}])
        self.assertTrue(fixed["tradeoffs"][1].endswith(LIVE_TRADEOFF_TWO.split(": ", 1)[1]))
        self.assertEqual(len(answer["alternatives"]), 2)  # The reply itself is not changed.
        base = analysis([OBSERVED], "Add a check in tally.py.", "Add a guard in export.py.")
        for entry, expected in (("Tradeoff for 2: one more branch.", 2), ("Trade-off of option 1 - slower.", 1),
                                ("Tradeoff: one more branch.", 2),  # Unnumbered: the option it follows.
                                ("Downside for recommendation 1: slower.", 1)):
            with self.subTest(entry):
                fixed, moved = actions.attach_tradeoffs(dict(base, alternatives=base["alternatives"] + [entry],
                                                             tradeoffs=["A", "B"]))
                self.assertEqual((fixed["alternatives"], moved), (base["alternatives"], [{"listed_as": 3, "option": expected}]))
                self.assertIn(entry.rsplit(" ", 1)[-1], fixed["tradeoffs"][expected - 1])
        # A support list kept per listed option loses the moved entry's place.
        structured = dict(base, alternatives=base["alternatives"] + ["Tradeoff for 2: one more branch."], support=[[1], [1], []])
        self.assertEqual(actions.attach_tradeoffs(structured)[0]["support"], [[1], [1]])
        # Not a tradeoff, a tradeoff of an option that is not there, or an option about tradeoffs: left alone.
        for entry in ("Tradeoff analysis: compare both layouts on one export.", "Tradeoff for 7: slower.",
                      "Show the tradeoffs in tally.py.", "Tradeoff for 3: itself."):
            with self.subTest(entry):
                self.assertEqual(actions.attach_tradeoffs(dict(base, alternatives=base["alternatives"] + [entry]))[1], [])

    def test_review_found_questions_and_gaps_that_must_still_refuse(self):
        """Targeted review: a question without "?", and phrasings the refusal lists missed, in the live shape."""
        from example.conversations.scripted import PATCH_TWO
        for extra in ("Why not render it in the group header instead.", "How should the line be shown for empty subgroups.",
                      "What should the line say for rules without a subgroup.", "Which module should own the helper.",
                      "Who owns the wording.", "When should the line appear.", "Should badges be truncated.",
                      "Would a tooltip be clearer.", "Is truncation needed here.", "Can users hide the line.",
                      "Do a quick usability study with the team.",
                      "This does not touch production and runs it on production.", "It does not need approval and ships today.",
                      "First, read the other callers of breakdown_data().",
                      "Before making the change, read every caller of breakdown_data().", "Make sure node is installed first.",
                      "Product has not chosen the final wording yet.", "This needs design input on the wording.",
                      "Restart the web server after the change.", "Send the new copy to the support team.",
                      "Upload the new bundle to the CDN.", "Run breakdown_sync.py on the shared server.",
                      "Put the helper in breakdown_panel.py or app.py, whichever renders the panel.",
                      "Make the same change in the other repository.",
                      "Show both variants to five users and keep the clearer one.", "Prototype both and compare them."):
            for option in (PATCH_TWO, self.one, self.two):
                with self.subTest(extra=extra, option=option[:20]):
                    self.assertNotEqual(actions.classify(option + " " + extra), IMPLEMENT)
        # An option that starts with its instruction reads as before, here a discussion.
        self.assertEqual(actions.classify("Add `badge(item)` to tracker_ui/panel.py with tests/test_panel.py checking it. "
                                          "Should badges be truncated. The row could get crowded."), DISCUSS)

    def test_review_found_tradeoff_attachment_edge_cases(self):
        from example.conversations.scripted import LIVE_TRADEOFF_TWO, live_shaped_answer
        tail = LIVE_TRADEOFF_TWO.split(": ", 1)[1]
        # No place in the tradeoffs is option 2's: option 2 carries it, never option 1.
        answer = dict(live_shaped_answer(), tradeoffs=[])
        fixed, _ = actions.attach_tradeoffs(answer)
        self.assertEqual((fixed["tradeoffs"], fixed["alternatives"][0]), ([], self.two + " Tradeoff: " + tail))
        both = dict(answer, alternatives=[self.two, LIVE_TRADEOFF_TWO, "Tradeoff for 1: noisier rows."])
        self.assertEqual(actions.attach_tradeoffs(both)[0]["tradeoffs"], ["noisier rows.", tail])
        # A reply of the wrong shape is left for the validator to refuse.
        for tradeoffs in ([1, 2], [[1]], "Slower", None, {"a": 1}):
            with self.subTest(tradeoffs=tradeoffs):
                broken = dict(live_shaped_answer(), tradeoffs=tradeoffs)
                self.assertEqual(actions.attach_tradeoffs(broken), (broken, []))
        nine = dict(live_shaped_answer(), alternatives=[self.two] * 8 + [LIVE_TRADEOFF_TWO])
        self.assertEqual(actions.attach_tradeoffs(nine)[1], [])
        # A name that only starts like a tradeoff, and an option 0 that is not there, stay options.
        for entry in ("Tradeoff-free variant: add `why_grouped()` to tracker_ui/breakdown_panel.py with tests/test_why.py.",
                      "Trade-offs-aware layout: add `badge()` in tracker_ui/panel.py.", "Downside-protected rollout: add x.",
                      "Tradeoff for 0: slower."):
            with self.subTest(entry):
                self.assertEqual(actions.attach_tradeoffs(dict(live_shaped_answer(), alternatives=[self.two, entry]))[1], [])

    def test_names_and_a_claim_without_an_ordered_edit_are_not_a_patch(self):
        for option in ("Row-level 'Why grouped' line. This is a repository code change. Edit only "
                       "tracker_ui/breakdown_panel.py. Functions: why_grouped(rec, type_label, subgroup), breakdown_data(), "
                       "groups(), nested(). CSS: .why-grouped. Tests: tests/test_breakdown_why.py skipped if node is absent.",
                       "Group-header 'Why grouped' line. This is a repository code change. Edit only "
                       "tracker_ui/breakdown_panel.py. Tests: tests/test_breakdown_summary.py."):
            with self.subTest(option[:40]):
                self.assertEqual(actions.classify(option), DISCUSS)

    def test_a_title_that_begins_with_a_question_word_is_still_a_title(self):
        """The cause: the question rule for a whole option ("Why ...?") was applied to each sentence of a patch."""
        for title in ("Row-level 'How grouped' line.", "Row-level 'What placed it' line.", "Row-level 'Which group' line."):
            with self.subTest(title):
                self.assertEqual(actions.classify(self.one.replace("Row-level 'Why grouped' line.", title, 1)), IMPLEMENT)
        # An option whose first word asks is read as before: the whole-option rule is unchanged.
        self.assertEqual(actions.classify(self.one.replace("Row-level 'Why grouped' line.", "Why grouped line.", 1)), DISCUSS)
        # A question is still a question.
        for question in ("Why not show it only on hover?", "Should we show it for single-rule groups"):
            with self.subTest(question):
                self.assertNotEqual(actions.classify(self.one + " " + question), IMPLEMENT)


if __name__ == "__main__":
    unittest.main()
