"""An explicit request for characterization tests only can be accepted; a fix cannot be satisfied by such tests.

The fictional nursery project of test_protected_expectations: labels.format_tag("MOSS") returns "moss" and
labels.format_label("fern") returns "Fern". The candidate adds one new test module asserting both. Its tests pass on
the original and on the candidate, so they record what the code does now. Asked for as characterization tests only,
even in words that say "regression tests", that candidate is checked, reviewed and offered for Accept. The identical
candidate under a fix request stops as an unverified fix: tests that pass on both versions prove no fix.

Model replies are scripted. Git, the unittest runs on the local runner, approvals and acceptance are real and stay
inside the temporary directory.
"""
import unittest

from rockflow import verification as V
from rockflow.core import Stop
from rockflow.workspace import task_status
from test_protected_expectations import BEFORE, PROTECTED, SOURCE, SOURCE_EDIT, LabelProject
from test_verification_workflow import approval

NEW = "tests/test_tag_characterization.py"
TESTS = ('import unittest\nimport labels\n\n\nclass TagFormat(unittest.TestCase):\n'
         '    def test_moss(self):\n        self.assertEqual(labels.format_tag("MOSS"), "moss")\n\n'
         '    def test_fern(self):\n        self.assertEqual(labels.format_label("fern"), "Fern")\n')
ADD = dict(path=NEW, old="", new=TESTS)
# A package marker that runs code: test support that would differ between the two runs, so it is not compared.
ADD_PACKAGE = dict(path="tests/__init__.py", old="", new='"""Nursery tests."""\nPLANTS = ("moss", "fern")\n')
CHARACTERIZE = "Write characterization regression tests only for labels.format_tag and labels.format_label."
PASSES_ON_BOTH = [NEW + "::TagFormat.test_fern", NEW + "::TagFormat.test_moss"]
FIXES = (
    "Fix the tag format bug in labels.format_tag. Tests only.",
    "Fix the tag format bug: characterization regression tests only.",
    "Write regression tests only for the tag format bug.",
)


class Characterization(LabelProject):
    def run_request(self, request, *edits):
        self.use(*(edits or (ADD,)))
        pending = self.ws.send(self.chat, request)
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.assertIn("Run reviewed tests", pending["question"])
        return pending, self.ws.send(self.chat, approval(pending))

    def assert_not_acceptable(self, run):
        self.assertNotIn("commit", run)
        report = self.ws.acceptance("nursery", run["id"], include_diff=True)
        self.assertEqual((report["eligible"], report["state"]), (False, "not_ready"))
        with self.assertRaisesRegex(Stop, "ready, reviewed candidate"):
            self.ws.engine("nursery").accept(run["id"])
        self.assert_target_unchanged()

    def test_characterization_tests_passing_on_both_versions_reach_accept(self):
        pending, ready = self.run_request(CHARACTERIZE)

        self.assertIn("You asked for characterization tests only", pending["question"])
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        proof = ready["proof_of_fix"]
        self.assertEqual((proof["status"], proof["category"], proof["reason_code"]),
                         ("not_applicable", "characterization", "characterization"))
        self.assertEqual((proof["pass_on_both"], proof["fail_to_pass"]), (PASSES_ON_BOTH, []))
        self.assertEqual(ready["files_modified"], [NEW])
        # The mandatory suite ran on the exact candidate, and the independent review ran and saw that proof.
        self.assertEqual([(row["name"], row["code"], row["tree"]) for row in ready["attempts"][-1]["checks"]],
                         [("regression", 0, ready["candidate_tree"])])
        self.assertEqual(ready["baseline_checks"]["regression"]["tree"], self.base)
        self.assertEqual(len(self.model.reviewed), 1)
        self.assertEqual(self.model.reviewed[0]["proof_of_fix"]["category"], "characterization")
        self.assertEqual(self.model.implement_calls, 1)
        # The normal Accept path: an eligible preview, then an explicit fast-forward to the reviewed commit.
        preview = self.ws.acceptance("nursery", ready["id"], include_diff=True)
        self.assertTrue(preview["eligible"], preview.get("reason"))
        self.ws.accept("nursery", ready["id"], ready["commit"], preview_id=preview["preview_id"])
        self.assertEqual(self.repo.head("main"), ready["commit"])
        self.assertEqual((self.repo.root / SOURCE).read_text(), BEFORE)

    def test_the_same_passing_tests_cannot_satisfy_a_fix_request(self):
        _, characterized = self.run_request(CHARACTERIZE)
        self.assertEqual(characterized["status"], "ready", characterized.get("error"))
        for request in FIXES:
            with self.subTest(request):
                _, stopped = self.run_request("--new " + request)
                self.assertEqual(stopped["status"], "blocked", stopped.get("error"))
                self.assertEqual(stopped["checkpoint"], characterized["candidate_tree"])  # The identical candidate.
                self.assertEqual(stopped["verification"], "unverified_fix")
                self.assertTrue(stopped["error"].startswith("Fix unverified."), stopped["error"])
                proof = stopped["proof_of_fix"]
                self.assertEqual((proof["status"], proof["category"], proof["pass_on_both"]),
                                 ("not_demonstrated", "bug_fix", PASSES_ON_BOTH))
                self.assertEqual(len(self.model.reviewed), 1)  # Reviewed, and still not a fix.
                self.assertFalse(task_status({"turn": {"status": "dispatched"}, "run": stopped})["continuable"])
                self.assert_not_acceptable(stopped)

    def test_characterization_wording_alone_or_a_candidate_beyond_new_tests_gets_no_special_treatment(self):
        with self.subTest("characterization without a test-only restriction"):
            _, stopped = self.run_request("Write characterization regression tests for labels.format_tag.")
            self.assertEqual((stopped["status"], stopped["verification"]), ("blocked", "unverified_fix"))
            self.assertNotEqual(stopped["proof_of_fix"].get("category"), "characterization")
            self.assert_not_acceptable(stopped)
        with self.subTest("a characterization that plans program source is refused before anything is written"):
            self.use(ADD, SOURCE_EDIT)
            stopped = self.ws.send(self.chat, "--new " + CHARACTERIZE)
            self.assertEqual(stopped["status"], "blocked")
            self.assertIn("Tests-only request: source edits are outside the configured turn scope", stopped["error"])
            self.assertEqual((self.model.implement_calls, stopped.get("checkpoint")), (0, None))
            self.assert_not_acceptable(stopped)
        with self.subTest("test support that would differ between the two runs is not a characterization"):
            _, stopped = self.run_request("--new " + CHARACTERIZE, ADD_PACKAGE, ADD)
            self.assertEqual((stopped["status"], stopped["verification"]), ("blocked", "unverified_fix"))
            self.assertEqual(stopped["proof_of_fix"]["reason_code"], "test_support_differs")
            self.assert_not_acceptable(stopped)
        with self.subTest("the facts decide the record, not the words"):
            # Without "regression tests" the request was never a fix: it is ready as before, and claims nothing.
            _, ready = self.run_request("--new Write characterization tests only for labels.format_tag.",
                                        ADD_PACKAGE, ADD)
            self.assertEqual(ready["status"], "ready", ready.get("error"))
            self.assertEqual(ready["proof_of_fix"]["status"], "not_demonstrated")
            self.assertNotEqual(ready["proof_of_fix"].get("category"), "characterization")
        self.assertEqual((self.repo.root / PROTECTED).read_text(), self.expectations)


class Wording(unittest.TestCase):
    def test_an_explicit_characterization_needs_both_the_word_and_a_test_only_restriction(self):
        for request, expected in (
                ("Write characterization regression tests only for the totals.", True),
                ("Characterise the parser. Tests only.", True),
                ("Add characterization tests only", True),
                ("Characterize the totals; do not modify application source.", True),
                ("Write characterization regression tests for the totals.", False),
                ("Fix the totals bug. Tests only.", False),
                ("Write regression tests only for the totals.", False)):
            with self.subTest(request):
                self.assertIs(V.characterization(request), expected)

    def test_only_the_phrase_regression_tests_is_read_as_a_kind_of_test(self):
        for request, intent in (
                ("Write characterization regression tests only for the totals.", None),
                ("Write characterization regression test cases only.", None),
                ("Fix the totals bug: characterization regression tests only.", "fix"),
                ("Characterization tests only: there is a regression in the totals.", "fix"),
                ("Characterization tests only for the broken totals.", "fix")):
            with self.subTest(request):
                self.assertEqual(V.characterization_intent(request), intent)
        self.assertEqual(V.change_intent("Write characterization regression tests only."), "fix")  # Unchanged.


class Facts(unittest.TestCase):
    CASES = {"tests/test_new.py::A.test_one": ("tests/test_new.py", "A", "test_one"),
             "tests/test_new.py::A.test_two": ("tests/test_new.py", "A", "test_two")}

    def proof(self, **changes):
        proof = {"status": "not_demonstrated", "fail_to_pass": [], "pass_on_both": sorted(self.CASES),
                 "comparisons": [{"check": "regression", "module": "tests/test_new.py"}]}
        proof.update(changes)
        return proof

    def test_only_new_test_modules_whose_tests_all_passed_on_both_versions_characterize(self):
        paths = ["tests/__init__.py", "tests/test_new.py"]
        self.assertTrue(V.characterizes(self.proof(), self.CASES, paths, {"app.py": "100644"}))
        for name, proof, changed, base in (
                ("a test failed on the original", self.proof(pass_on_both=sorted(self.CASES)[:1]), paths, {}),
                ("fail before, pass after", self.proof(fail_to_pass=sorted(self.CASES)[:1]), paths, {}),
                ("an incomplete comparison", self.proof(incomplete=["regression: did not complete"]), paths, {}),
                ("a module no discovery ran", self.proof(not_discovered=["tests/test_new.py"]), paths, {}),
                ("no comparison at all", self.proof(comparisons=[]), paths, {}),
                ("an existing test changed", self.proof(), paths, {"tests/test_new.py": "100644"}),
                ("program source changed", self.proof(), paths + ["app.py"], {}),
                ("a new helper module", self.proof(), paths + ["tests/helpers.py"], {}),
                ("a package marker outside tests", self.proof(), paths + ["app/__init__.py"], {}),
                ("a new module without identified tests", self.proof(), paths + ["tests/test_empty.py"], {})):
            with self.subTest(name):
                self.assertFalse(V.characterizes(proof, self.CASES, changed, base))
        self.assertFalse(V.characterizes(self.proof(), {}, paths, {}))


if __name__ == "__main__":
    unittest.main()
