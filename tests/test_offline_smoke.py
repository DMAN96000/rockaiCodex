"""The offline smoke from request to ready, and what must still stop its candidate. Replies are scripted; the CLI, the
subprocess adapter, unittest, Git and the approval are real."""
import io
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from rockflow.core import Stop, load, save
from rockflow.git import GitRepo
from scripts import smoke

ROOT = Path(__file__).resolve().parents[1]
PROTECTED = ("import unittest\nfrom arithmetic import double\n\n"
             "class ArithmeticTest(unittest.TestCase):\n"
             "    def test_doubles_input(self):\n"
             "        self.assertEqual(double(5), 10)\n"
             "        self.assertEqual(double(-3), -6)\n")
CASE = "test_arithmetic.ArithmeticTest.test_doubles_input"


class OfflineSmoke(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name).resolve()
        quiet = patch("sys.stdout", io.StringIO())
        quiet.start()
        self.addCleanup(quiet.stop)

    def task(self, new="return value * 2", *, review="pass", register=True, edits=None):
        """The smoke's own project and settings, with an implementer that writes new."""
        look = {"inspect": {"reads": [{"path": "arithmetic.py"}]}}
        finding = [] if review == "pass" else [dict(path="arithmetic.py", issue="This is not what was asked.")]
        replies = dict(plan=[look, dict(summary="Double it", steps=["Multiply"], paths=["arithmetic.py"], checks=["regression"])],
                       implement=dict(summary="Double it", edits=edits or [dict(path="arithmetic.py", old="return value + 2", new=new)]),
                       review=dict(verdict=review, summary="Scripted verdict", findings=finding))
        save(self.directory / "runner.json", {"mode": "scripted", "replies": replies})
        self.config, self.repo = smoke.prepare(self.directory, dict(
            interpreter=sys.executable, runner=str(smoke.FAKE), config_path=str(self.directory / "runner.json"),
            models=dict.fromkeys(("plan", "implement", "review", "weekly"), "scripted")))
        config = dict(load(self.config), corrections=0)
        if not register:
            for key in ("regression_cases", "case_test_class"):
                del config["checks"][0][key]
        save(self.config, config)
        self.base = self.repo.resolve("main")
        self.cli("change", smoke.REQUEST)
        return self.state()

    def cli(self, *args):
        return subprocess.run([sys.executable, "-m", "rockflow", "--config", str(self.config), *args], cwd=ROOT,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)

    def state(self):
        record, = (self.directory / "runs/runs").glob("*/run.json")
        return load(record)

    def approve(self, state):
        self.assertEqual(state["status"], "needs_input", state.get("error"))
        self.cli("resume", state["id"], "--answer", smoke.approval(state))
        return self.state()

    def assert_blocked(self, state):
        self.assertEqual(state["status"], "blocked")
        self.assertNotIn("commit", state)
        self.assertEqual(self.repo.resolve("main"), self.base)

    def test_it_reaches_ready_through_the_approval_the_proof_and_the_review(self):
        result = subprocess.run([sys.executable, "-m", "scripts.smoke", "offline"], cwd=ROOT, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, timeout=180)
        self.directory = Path(re.search(r"Artifacts retained under (\S+)\. ", result.stdout).group(1))
        self.addCleanup(lambda: __import__("shutil").rmtree(self.directory))
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("Offline smoke passed with scripted replies.", result.stdout)
        state, repo = self.state(), GitRepo(self.directory / "app")
        final = state["attempts"][-1]
        self.assertEqual((state["status"], state["verification"], final["review"]["verdict"]), ("ready", "behavioral", "pass"))
        self.assertEqual(state["proof_of_fix"]["fail_to_pass"], [CASE])
        self.assertEqual({state["candidate_tree"], state["approved_test_tree"], final["tree"],
                          repo.head(state["commit"] + "^{tree}")}, {state["candidate_tree"]})
        self.assertEqual(repo.output("diff", "--name-only", "main", state["commit"]).split(), ["arithmetic.py"])
        self.assertEqual(repo.head(state["commit"] + "^"), repo.resolve("main"))  # The target did not move.
        self.assertEqual(repo.git("show", state["commit"] + ":test_arithmetic.py").decode(), PROTECTED)
        self.assertRegex(result.stdout, r"regression ran \d+ tests \(0 skipped\)")

    def test_wrong_arithmetic_stays_blocked_though_approved_and_passed_by_the_reviewer(self):
        for new in ("return value * 3", "return value + 5", 'raise __import__("unittest").SkipTest("later")'):
            with self.subTest(new), tempfile.TemporaryDirectory() as tmp:
                self.directory = Path(tmp).resolve()
                self.assert_blocked(self.approve(self.task(new)))

    def test_the_same_candidate_without_the_registered_examples_stays_unverified(self):
        """The registration is what the fixture lacked. Its numbers are credited; a request that states none is not."""
        state = self.approve(self.task(register=False))
        self.assert_blocked(state)
        self.assertEqual((state["verification"], state["proof_of_fix"]["fail_to_pass"]), ("unverified_fix", [CASE]))
        self.assertIn("For numbers and other values", state["error"])

    def test_a_blocking_review_or_another_tree_in_the_approval_yields_no_candidate(self):
        self.assert_blocked(self.approve(self.task(review="block")))
        with tempfile.TemporaryDirectory() as tmp:
            self.directory = Path(tmp).resolve()
            state = self.task()
            self.cli("resume", state["id"], "--answer", smoke.approval(dict(state, test_review_tree="0" * 40)))
            state = self.state()
            self.assertNotIn("commit", state)
            self.assertNotIn("approved_test_tree", state)
            self.assertFalse(any(attempt.get("checks") for attempt in state["attempts"]))

    def test_the_harness_approves_only_the_scripted_candidate_by_itself(self):
        state = self.task()
        self.assertEqual(smoke.reviewed_answer(state, self.repo, self.base, scripted=True), smoke.approval(state))
        with tempfile.TemporaryDirectory() as tmp:
            self.directory = Path(tmp).resolve()
            other = self.task("return value * 3")
            with self.assertRaisesRegex(Stop, "not the scripted one"):
                smoke.reviewed_answer(other, self.repo, self.base, scripted=True)
            # A real model's candidate is run only when a person types the exact approval.
            for typed in ("", "yes\n", smoke.approval(state) + "\n"):
                with self.subTest(typed), patch("sys.stdin", io.StringIO(typed)), self.assertRaisesRegex(Stop, "not approved"):
                    smoke.reviewed_answer(other, self.repo, self.base, scripted=False)
            with patch("sys.stdin", io.StringIO(smoke.approval(other) + "\n")):
                self.assertEqual(smoke.reviewed_answer(other, self.repo, self.base, scripted=False), smoke.approval(other))


if __name__ == "__main__":
    unittest.main()
