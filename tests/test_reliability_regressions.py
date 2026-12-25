"""The three reliability defects, shown through behavior that existed before their fixes.

Nothing here imports a module the fixes added, so each test runs on the version before them and fails there by what
RockFlow did, not by a missing name.
"""
from dataclasses import replace
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from fixture_review import approve_scripted_candidates
from test_early_stops import Base

from example.dashboard import fixture, scripted
from rockflow import configure
from rockflow.core import Check, Stop
from rockflow.demo import REQUEST
from rockflow.onboarding import detect
from rockflow.workspace import Workspace

PASSING = "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.assertTrue(True)\n"


class Discovery(Base):
    def add(self, **files):
        for name, content in files.items():
            path = self.repo.root / name.replace("__", "/").replace("_py", ".py")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
        self.repo.git("add", "-A")
        self.repo.git("-c", "user.name=Someone", "-c", "user.email=someone@example.com", "commit", "-m", "Add tests")

    def test_the_detected_command_collects_the_projects_tests(self):
        """One test file beside tests/ was enough to detect a command that collects nothing."""
        self.add(tests__test_a_py=PASSING, extra__tests__test_b_py=PASSING)
        argv = detect(self.repo, "main", sys.executable)[0]["argv"]
        argv = [sys.executable if part == "{python}" else part for part in argv]
        ran = subprocess.run(argv, cwd=self.repo.root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.assertIn("Ran 1 test", ran.stdout)

    def test_no_model_is_asked_while_the_check_collects_none_of_the_tests(self):
        self.add(tests__test_a_py=PASSING)
        check = Check("regression", ("{python}", "-m", "unittest", "discover", "-s", "."), "behavioral",
                      visibility="visible", baseline=True)
        engine, model = self.engine(config=replace(self.config, checks=(check,)))
        self.assertEqual(engine.change(REQUEST)["status"], "blocked")
        self.assertEqual(model.calls, [])


class Durability(Base):
    def test_a_stopped_candidate_is_still_in_the_repository_after_its_checkout_is_gone(self):
        def block(role, context):
            if role == "review":
                return dict(verdict="block", summary="Not yet.", findings=[dict(path="records.py", issue="An example.")])

        state = self.engine(block)[0].change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        shutil.rmtree(state["checkout"])
        for command in (("worktree", "prune"), ("reflog", "expire", "--expire=now", "--all"), ("gc", "-q", "--prune=now")):
            self.repo.git(*command)
        kind = subprocess.run(["git", "-C", str(self.repo.root), "cat-file", "-t", state["checkpoint"]],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True).stdout.strip()
        self.assertEqual(kind, "tree")


class Settings(unittest.TestCase):
    def test_a_changed_check_does_not_cost_the_implementation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            approve_scripted_candidates(self, root)
            ws = Workspace(fixture.create(root / "demo"))
            chat = ws.create_conversation("pantry-planner")["id"]
            ws.send(chat, scripted.MOCKUPS)
            first = ws.view(chat)["turns"][-1]["run"]
            configure.save_edit(ws, "pantry-planner", dict(
                configure.edit_form(ws, "pantry-planner"), checks="manual", command="{python} -m unittest discover -s tests -v"))
            scripted.LOG.clear()
            try:
                ws.send(chat, "revalidate")
            except Stop as exc:
                self.fail(f"The candidate could not be checked again: {exc}")
            run = ws.view(chat)["turns"][-1]["run"]
            self.assertEqual((run["status"], run["candidate_tree"]), ("ready", first["candidate_tree"]), run.get("error"))
            self.assertNotIn("implement", {role for role, _ in scripted.LOG})


if __name__ == "__main__":
    unittest.main()
