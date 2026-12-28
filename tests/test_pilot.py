"""Two manually separated project turns using real Git and unittest with scripted model replies."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from rockflow.__main__ import main
from rockflow.core import load, save
from rockflow.git import GitRepo


class PilotTests(unittest.TestCase):
    def test_accept_tests_then_protect_and_extend_them(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            app = root / "billing"
            app.mkdir()
            repo = GitRepo(app)
            repo.init("trunk")
            repo.git("config", "user.name", "Pilot test")
            repo.git("config", "user.email", "test@example.invalid")
            (app / "invoice.py").write_text("def total(rows):\n    return sum(rows)\n")
            repo.git("add", ".")
            repo.git("commit", "-m", "Flat application without a test suite")
            original = repo.head("trunk")
            (app / "local_note.py").write_text("source = 'local reference'\n")
            adapter = root / "adapter.json"
            save(adapter, {"adapter": "test_pilot:unused"})
            contract = dict(name="regression", argv=["{python}", "-m", "unittest", "discover"],
                            kind="behavioral", always=True, baseline=True, visibility="visible",
                            purpose="Exercise invoice totals.", applies_when="Every candidate.",
                            failure_report="Name the failed invoice case and show expected and actual totals.")
            checks = root / "checks.json"
            save(checks, {"checks": [contract]})
            first, second = root / "characterize.json", root / "implement.json"
            accepted_test = "tests/test_totals.py"
            new_test = "tests/test_credit.py"
            tests = "import unittest\nfrom invoice import total\n\nclass Totals(unittest.TestCase):\n"
            phase = "characterize"
            catalog = []

            class Model:
                label = "scripted pilot"

                def complete(self, role, system, ctx):
                    if role == "intake":
                        return dict(action="change", target="billing")
                    if role in ("plan", "implement") and not ctx["observations"]:
                        return dict(inspect=dict(reads="invoice.py"))
                    if role == "plan":
                        catalog.append(ctx["checks"][0])
                        paths = {"characterize": ["tests/__init__.py", accepted_test], "forbidden": ["invoice.py"],
                                 "reference": ["local_note.py"], "weaken": [accepted_test], "implement": ["invoice.py", new_test]}[phase]
                        return dict(summary=phase, steps=["Exercise totals"], paths=paths, checks=[])
                    if role == "implement":
                        if phase == "characterize":
                            edits = [dict(path="tests/__init__.py", old="", new="# Test suite\n"),
                                     dict(path=accepted_test, old="", new=tests +
                                          "    def test_existing(self):\n        self.assertEqual(total([2, 3]), 5)\n")]
                        else:
                            edits = [dict(path="invoice.py", old="return sum(rows)", new="return max(0, sum(rows))"),
                                     dict(path=new_test, old="", new=tests +
                                          "    def test_credit(self):\n        self.assertEqual(total([-1]), 0)\n")]
                        return dict(summary=phase, edits=edits)
                    return dict(verdict="pass", summary="Executed invoice cases.", findings=[])

            def cli(config, *args, code=0):
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                    result = main(["--session", str(root / "chat"), "--config", str(config), *args])
                self.assertEqual(result, code, out.getvalue())
                return out.getvalue()

            def state(config):
                pointer = load(root / "chat/current.json")
                turn = load(root / "chat" / pointer["turn"] / "run.json")
                return load(Path(load(config)["storage"]) / "runs" / turn["run"] / "run.json")

            common = ["register", str(app), "--python", sys.executable, "--model-config", str(adapter),
                      "--read", "*.py", "--write", "tests/*.py"]
            cli(first, *common, "--checks-from", str(checks))
            save(first, dict(load(first), ask_about_tests=False))  # What is asked before a test: test_behavior_questions.
            with patch("rockflow.conversation.load_model", return_value=Model()):
                phase = "forbidden"
                cli(first, "talk", "Characterize invoice totals", code=2)
                self.assertIn("outside the configured", state(first)["error"])
                phase = "characterize"
                cli(first, "talk", "--new", "Add characterization tests only", code=2)
                pending = state(first)
                cli(first, "talk", f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
                candidate = state(first)
                self.assertIn("no tests discovered", cli(first, "talk", "show"))
                self.assertEqual(catalog[-1]["failure_report"], contract["failure_report"])
                self.assertEqual(catalog[-1]["purpose"], contract["purpose"])
                self.assertTrue(catalog[-1]["mandatory"])
                self.assertEqual(catalog[-1]["argv"][0], sys.executable)
                self.assertEqual(repo.head("trunk"), original)
                self.assertEqual(candidate["files_modified"], ["tests/__init__.py", accepted_test])
                repo.git("merge", "--ff-only", candidate["commit"])
                cli(second, *common, "--suite", "unittest", "--write", "invoice.py",
                    "--write", "local_note.py", "--local-read", "local_note.py")
                save(second, dict(load(second), ask_about_tests=False))
                phase = "reference"
                cli(second, "talk", "--new", "Update the reference", code=2)
                self.assertIn("read-only", state(second)["error"])
                self.assertEqual((app / "local_note.py").read_text(), "source = 'local reference'\n")
                phase = "weaken"
                cli(second, "talk", "--new", "Revise invoice behavior", code=2)
                self.assertIn("protected by check", state(second)["error"])
                phase = "implement"
                cli(second, "talk", "--new", "Add a zero floor for negative invoices and a targeted test", code=2)
                pending = state(second)
                cli(second, "talk", f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
                updated = state(second)
                self.assertEqual(updated["base"], candidate["commit"])
                self.assertEqual(updated["baseline_checks"]["regression"]["tests_run"], 1)
                self.assertEqual(updated["attempts"][-1]["checks"][0]["tests_run"], 2)
                self.assertEqual(updated["files_modified"], ["invoice.py", new_test])
                self.assertEqual(repo.head("trunk"), candidate["commit"])
