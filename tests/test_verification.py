"""Exercise behavioral evidence through real temporary worktrees and commands."""
from pathlib import Path
import tempfile
import unittest

from rockflow.core import Check, Result, Settings, check_evidence, load
from rockflow.demo import DemoModel, REQUEST, create_demo
from rockflow.engine import Engine
from rockflow.git import GitRepo


from fixture_review import approve_scripted_candidates


class VerificationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        approve_scripted_candidates(self, self.root)
        self.config = load(create_demo(self.root, "rockflow.demo:DemoModel"))
        self.source = self.root / "sample-app"
        self.repo = GitRepo(self.source)

    def add_regression(self, body):
        (self.source / "test_gatekeeper.py").write_text(body, encoding="utf-8")
        self.repo.git("add", "--", "test_gatekeeper.py")
        self.repo.git("commit", "-m", "Add a protected behavioral regression")

    def make_engine(self, argv, *, corrections=0, model=None, extra_checks=()):
        self.config["corrections"] = corrections
        self.config["checks"] = [{
            "name": "save-flow", "kind": "behavioral", "argv": ["{python}", *argv],
            "protected_paths": ["test_gatekeeper.py"],
        }, *extra_checks]
        return Engine(Settings.parse(self.config, self.root), model or DemoModel())

    def assert_no_candidate_commit(self, outcome, base):
        self.assertEqual(outcome["status"], "blocked")
        self.assertEqual(self.repo.head("refs/heads/" + outcome["branch"]), base)
        self.assertEqual(self.repo.head("main"), base)
        self.assertFalse(outcome.get("commit"))

    def test_unittest_zero_discovery_is_not_successful_verification(self):
        arguments = ("-B", "-m", "unittest", "discover", "-p", "missing_*.py")
        base = self.repo.head("main")
        outcome = self.make_engine(arguments).change(REQUEST)
        self.assert_no_candidate_commit(outcome, base)
        self.assertFalse(any(a.get("checks") for a in outcome["attempts"]))
        check = outcome["baseline_checks"]["save-flow"]
        self.assertIn("Ran 0 tests", check["output"])
        self.assertEqual(check["tests_run"], 0)
        self.assertEqual(check["verification_evidence"], "unittest")
        self.assertIn("zero tests", check["error"])
        self.assertNotIn("review", outcome["attempts"][0])

    def test_unittest_success_without_a_summary_does_not_verify_behavior(self):
        for args in (("-m", "unittest", "--help"), ("-munittest", "--help")):
            with self.subTest(args=args):
                outcome = self.make_engine(args).change(REQUEST)
                self.assert_no_candidate_commit(outcome, self.repo.head("main"))
                check = outcome["attempts"][0]["checks"][0]
                self.assertEqual(check["code"], 0)
                self.assertIsNone(check["tests_run"])
                self.assertIn("without a test summary", check["error"])

    def test_entirely_skipped_suite_does_not_verify_behavior(self):
        self.add_regression(
            "import unittest\n\n"
            "class GatekeeperTest(unittest.TestCase):\n"
            "    @unittest.skip('prerequisite unavailable')\n"
            "    def test_registration(self):\n"
            "        self.fail('must execute this check')\n"
        )
        outcome = self.make_engine(("-m", "unittest", "discover")).change(REQUEST)
        self.assert_no_candidate_commit(outcome, self.repo.head("main"))
        self.assertFalse(any(a.get("checks") for a in outcome["attempts"]))
        check = outcome["baseline_checks"]["save-flow"]
        self.assertEqual((check["code"], check["tests_run"], check["tests_skipped"]), (0, 1, 1))
        self.assertIn("no passing tests", check["error"])

    def test_wrapped_unittest_zero_discovery_is_still_detected(self):
        self.add_regression("import unittest\n\nunittest.main()\n")
        outcome = self.make_engine(("test_gatekeeper.py",)).change(REQUEST)
        self.assert_no_candidate_commit(outcome, self.repo.head("main"))
        check = outcome["attempts"][0]["checks"][0]
        self.assertEqual(check["tests_run"], 0)
        self.assertIn("zero tests", check["error"])

    def test_behavioral_failure_drives_correction_and_review_gets_real_counts(self):
        self.add_regression(
            "from pathlib import Path\n"
            "from tempfile import TemporaryDirectory\n"
            "import unittest\n"
            "from records import save_entry\n\n"
            "class GatekeeperTest(unittest.TestCase):\n"
            "    def test_whitespace_username_is_not_persisted(self):\n"
            "        with TemporaryDirectory() as directory:\n"
            "            register = Path(directory) / 'register.json'\n"
            "            self.assertEqual(save_entry(register, 'Quinn', ' '), 'username required')\n"
            "            self.assertFalse(register.exists())\n"
        )
        reviews = []

        class TrackingDemoModel(DemoModel):
            def complete(self, role, system, context):
                if role == "review":
                    reviews.append(context["checks"])
                return super().complete(role, system, context)

        base = self.repo.head("main")
        outcome = self.make_engine(
            ("-m", "unittest", "discover", "-v"), corrections=1, model=TrackingDemoModel(),
        ).change(REQUEST)
        self.assertEqual(outcome["status"], "ready")
        self.assertEqual(outcome["verification"], "behavioral")
        checks = [attempt["checks"][0] for attempt in outcome["attempts"]]
        self.assertEqual([(row["code"], row["tests_run"]) for row in checks], [(1, 1), (0, 1)])
        self.assertEqual(len(reviews), 1)
        self.assertEqual(reviews[0][0]["tests_run"], 1)
        self.assertEqual(reviews[0][0]["verification_evidence"], "unittest")
        self.assertEqual(outcome["attempts"][-1]["review"]["verdict"], "pass")
        self.assertEqual(outcome["files_modified"], ["records.py"])
        self.assertEqual(self.repo.head("main"), base)
        self.assertEqual(self.repo.head(outcome["commit"] + "^"), base)
        self.assertEqual(self.repo.head(outcome["commit"] + "^{tree}"), outcome["candidate_tree"])
        self.assertEqual(self.repo.git("status", "--porcelain"), b"")

    def test_pytest_requires_passing_tests_even_with_exit_zero(self):
        check = Check("project", ("python", "-m", "pytest"), "behavioral")
        for output in ("no tests ran in 0.01s", "=== 3 skipped in 0.03s ===", "help text"):
            self.assertTrue(check_evidence(check, Result(0, output))["evidence_error"])
        evidence = check_evidence(check, Result(0, "=== 2 passed, 3 skipped in 0.02s ==="))
        self.assertEqual((evidence["tests_run"], evidence["tests_skipped"], evidence["evidence_error"]), (5, 3, ""))

    def test_troubleshooting_counts_from_recognized_summaries(self):
        pytest = Check("synthetic", ("python", "-m", "pytest"), "behavioral")
        evidence = check_evidence(pytest, Result(1, "=== 2 failed, 3 passed, 4 skipped, 1 error in 0.02s ==="))
        self.assertEqual(evidence["count_source"], "pytest summary")
        self.assertEqual(evidence["test_counts"], {"passed": 3, "failed": 2, "errored": 1, "skipped": 4})
        unittest_check = Check("synthetic", ("python", "-m", "unittest"), "behavioral")
        evidence = check_evidence(unittest_check, Result(1, "Ran 4 tests in 0.02s\n\n"
                                                            "FAILED (failures=2, errors=1, skipped=1)\n"))
        self.assertEqual(evidence["count_source"], "unittest summary")
        self.assertEqual(evidence["test_counts"], {"failed": 2, "errored": 1, "skipped": 1})
        for progress, expected in (("..s", 2), ("...s", None)):
            evidence = check_evidence(unittest_check, Result(0, f"{progress}\n------{60 * '-'}\n"
                                                                "Ran 3 tests in 0.02s\n\nOK (skipped=1)\n"))
            self.assertEqual(evidence["test_counts"].get("passed"), expected)

    def test_troubleshooting_counts_leave_missing_or_unrecognized_fields_unknown(self):
        check = Check("synthetic", ("python", "-m", "pytest"), "behavioral")
        for code, output in ((0, ""), (1, "3 passed mock checks in 0.02s"), (1, "2 passed, 1 private in 0.02s"),
                             (None, "2 passed in 0.02s")):
            self.assertNotIn("test_counts", check_evidence(check, Result(code, output)))
        evidence = check_evidence(check, Result(0, "", test_counts={"passed": 7, "failed": True, "errored": -1,
                                                                    "skipped": 0, "private": "synthetic token"}))
        self.assertEqual(evidence["count_source"], "structured runner result")
        self.assertEqual(evidence["test_counts"], {"passed": 7, "skipped": 0})

    def test_plan_cannot_edit_paths_protected_by_an_omitted_optional_check(self):
        calls = []

        class OmitOptionalCheck(DemoModel):
            def complete(self, role, system, context):
                calls.append(role)
                if role == "plan" and context["observations"]:
                    return {
                        "summary": "Attempt a protected change", "steps": ["Edit records"],
                        "paths": ["records.py"], "checks": ["save-flow"],
                    }
                return super().complete(role, system, context)

        optional = {
            "name": "protected-contract", "kind": "static", "argv": ["{python}", "-V"],
            "always": False, "protected_paths": ["records.py"],
        }
        base = self.repo.head("main")
        outcome = self.make_engine(
            ("-m", "unittest", "discover"), model=OmitOptionalCheck(), extra_checks=(optional,),
        ).change(REQUEST)
        self.assert_no_candidate_commit(outcome, base)
        self.assertIn("protected by check protected-contract", outcome["error"])
        self.assertNotIn("implement", calls)


if __name__ == "__main__":
    unittest.main()
