"""Structured proof-of-fix reason codes: present on every outcome, documented, never a status change."""
from pathlib import Path
import re
import tempfile
import unittest

from rockflow.core import Check
from rockflow.git import GitRepo
from rockflow.verification import PROOF_REASON_CODES, classify, compare_tests

DISCOVER = Check("regression", ("{python}", "-m", "unittest", "discover", "-s", "tests"), "behavioral")
CASE = {"tests/test_rules.py::Rules.test_zero": ("tests/test_rules.py", "Rules", "test_zero")}


class Record:
    def __init__(self, base, directory):
        self.state = {"base": base}
        self.directory = directory


class EarlyOutcomeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "app" / "tests").mkdir(parents=True)
        (root / "app" / "rules.py").write_text("def rejected(value):\n    return value < 1\n")
        (root / "app" / "tests" / "test_rules.py").write_text("import unittest\n")
        self.repo = GitRepo(root / "app")
        self.repo.init("main")
        self.repo.git("config", "user.name", "test")
        self.repo.git("config", "user.email", "test@example.invalid")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Start")
        self.record = Record(self.repo.head("main"), root)
        self.tree = self.repo.head("main^{tree}")

    def outcome(self, paths, checks, cases, tree=None):
        return compare_tests(None, self.repo, self.record, tree or self.tree, paths, checks, cases)

    def test_each_early_outcome_has_its_code_and_stays_unproven(self):
        expected = {
            "no_changed_tests": self.outcome(["rules.py"], [DISCOVER], {}),
            "no_comparable_check": self.outcome(["tests/test_rules.py"], [Check("lint", ("flake8",), "static")], CASE),
            "test_support_differs": self.outcome(["tests/test_rules.py", "tests/helpers.py"], [DISCOVER], CASE),
            "comparison_unavailable": self.outcome(["tests/test_rules.py"], [DISCOVER], CASE, tree="0" * 40),
        }
        for code, report in expected.items():
            with self.subTest(code):
                self.assertEqual((report["status"], report["reason_code"]), ("not_demonstrated", code))
                self.assertTrue(report["reason"])


class ClassificationCodeTests(unittest.TestCase):
    @staticmethod
    def report(cases, pass_on_both=()):
        return {"status": "not_demonstrated", "fail_to_pass": [], "pass_on_both": list(pass_on_both),
                "comparisons": [{"cases": cases}], "reason_code": "insufficient_behavioral_evidence",
                "reason": "No changed test was observed failing on the baseline and passing on the candidate."}

    def test_feature_tests_passing_on_both_versions_are_named(self):
        report = classify(self.report({"t.py::A.test_x": {"baseline": "ok", "candidate": "ok"}}, ["t.py::A.test_x"]),
                          "feature")
        self.assertEqual((report["status"], report["category"], report["reason_code"]),
                         ("not_demonstrated", "new_feature", "passes_on_both"))

    def test_feature_with_unexplained_tests_stays_unproven(self):
        report = classify(self.report({
            "t.py::A.test_new": {"baseline": "ERROR", "candidate": "ok", "candidate_only": ["helper"]},
            "t.py::A.test_other": {"baseline": "ERROR", "candidate": "ok"}}), "feature")
        self.assertEqual((report["status"], report["category"], report["reason_code"]),
                         ("not_demonstrated", "new_feature", "new_feature_partly_unproven"))

    def test_codes_never_upgrade_an_unproven_result(self):
        for intent in (None, "fix", "feature", "refactor"):
            with self.subTest(intent):
                report = classify(self.report({"t.py::A.test_x": {"baseline": "FAIL", "candidate": "ok"}}), intent)
                self.assertNotEqual(report["status"], "demonstrated")
                self.assertEqual(report["fail_to_pass"], [])

    def test_every_code_the_engine_writes_is_documented(self):
        source = (Path(__file__).resolve().parents[1] / "rockflow" / "verification.py").read_text()
        written = set(re.findall(r'reason_code(?:"\])?\s*=\s*"(\w+)"', source))
        self.assertEqual(written, set(PROOF_REASON_CODES))


if __name__ == "__main__":
    unittest.main()
