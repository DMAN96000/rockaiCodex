"""The health check reads. It never repairs, runs a check, calls a model, uses the network or changes a repository."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rockflow import maintenance
from rockflow.core import LocalRunner, save
from rockflow.git import GitRepo
from rockflow.workspace import Workspace
from test_check_discovery import git_repo

TESTS = "import unittest\n\n\nclass One(unittest.TestCase):\n    def test_one(self):\n        self.assertTrue(True)\n"
GOOD = {"tests/test_one.py": TESTS, "requirements.txt": "", "shop.py": "X = 1\n"}
SUITE = ["{python}", "-m", "unittest", "discover", "-s", "tests"]


def fingerprint(root):
    return {str(p.relative_to(root)): (p.stat().st_mtime_ns, p.stat().st_size) for p in sorted(root.rglob("*")) if p.is_file()}


class Case(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.home = self.root / "home"
        self.home.mkdir()
        self.entries = []

    def add(self, name="fern", files=GOOD, checks=None, **raw):
        path = self.root / name
        path.mkdir()
        repo = git_repo(path, files)
        check = dict(name="regression", kind="behavioral", visibility="visible", baseline=True, argv=SUITE)
        config = self.root / (name + ".json")
        save(config, dict(dict(repo=name, storage=name + "-runs", base="main", ask_about_tests=False, write=["*"],
                               checks=[check] if checks is None else checks), **raw))
        self.entries.append(dict(id=name, name=name.title() + " private", config=str(config)))
        save(self.home / "projects.json", {"projects": self.entries})
        return repo

    def check(self):
        return maintenance.check(Workspace(self.home))

    def rows(self, number=0, report=None):
        return {row["area"]: row for row in (report or self.check())["projects"][number]["rows"]}


class Projects(Case):
    def test_a_sound_project_needs_no_attention(self):
        self.add()
        report = self.check()
        rows = self.rows(report=report)
        self.assertEqual(list(rows), ["Registration", "Repository", "Branch", "Working tree", "Remote", "Upstream",
                                      "Regression checks", "Test discovery", "Dependencies", "UI check"])
        self.assertEqual([area for area, row in rows.items() if row["state"] == "attention"], [])
        self.assertEqual(report["projects"][0]["state"], "ok")
        self.assertIn("not run", rows["Regression checks"]["summary"])  # A program that exists proves no result.
        self.assertIn("Rendered UI verification is not available", rows["UI check"]["summary"])

    def test_changed_files_are_ordinary_work_and_not_a_fault(self):
        self.add()
        (self.root / "fern" / "shop.py").write_text("X = 2\n")
        (self.root / "fern" / "new.txt").write_text("")
        row = self.rows()["Working tree"]
        self.assertEqual(row["state"], "note")
        self.assertIn("2 changed", row["summary"])

    def test_another_branch_than_the_target_is_named(self):
        repo = self.add()
        repo.git("checkout", "-q", "-b", "idea")
        row = self.rows()["Branch"]
        self.assertEqual(row["state"], "note")
        self.assertIn("idea", row["detail"])
        self.assertIn("main", row["detail"])

    def test_a_missing_target_branch_needs_attention(self):
        self.add(base="gone")
        self.assertEqual(self.rows()["Branch"]["state"], "attention")

    def test_a_folder_inside_the_repository_is_not_its_root(self):
        self.add(repo="fern/tests")
        self.assertEqual(self.rows()["Repository"]["state"], "attention")

    def test_a_broken_registration_is_reported_and_the_others_still_checked(self):
        self.add()
        self.add("moss")
        (self.root / "fern.json").write_text("{")
        report = self.check()
        self.assertEqual([p["state"] for p in report["projects"]], ["attention", "ok"])
        self.assertEqual(list(self.rows(0, report)), ["Registration"])

    def test_ahead_and_behind_come_from_what_was_last_fetched(self):
        repo = self.add()
        repo.git("remote", "add", "origin", "https://user:hunter2@host.invalid/fern.git")
        self.assertEqual(self.rows()["Upstream"]["state"], "note")
        base = repo.head("main")
        repo.git("update-ref", "refs/remotes/origin/main", base)
        repo.git("config", "branch.main.remote", "origin")
        repo.git("config", "branch.main.merge", "refs/heads/main")
        repo.git("commit", "--allow-empty", "-m", "More")
        rows = self.rows()
        self.assertIn("ahead 1", rows["Upstream"]["summary"])
        self.assertIn("last fetch", rows["Upstream"]["summary"])
        self.assertNotIn("hunter2", json.dumps(self.check()))
        self.assertNotIn("host.invalid", json.dumps(self.check()))

    def test_a_program_that_is_not_there_and_no_check_at_all(self):
        self.add(checks=[dict(name="regression", kind="behavioral", visibility="visible", baseline=True,
                              argv=["/nowhere/python", "-m", "unittest", "discover", "-s", "tests"])])
        self.add("moss", checks=[])
        self.assertEqual(self.rows(0)["Regression checks"]["state"], "attention")
        self.assertEqual(self.rows(1)["Regression checks"]["state"], "attention")

    def test_discovery_that_reaches_no_test_file_needs_attention(self):
        self.add(checks=[dict(name="regression", kind="behavioral", visibility="visible", baseline=True,
                              argv=["{python}", "-m", "unittest", "discover", "-s", "."])])
        row = self.rows()["Test discovery"]
        self.assertEqual(row["state"], "attention")
        self.assertIn("-s tests", row["detail"])

    def test_no_dependency_file_is_not_a_missing_package(self):
        self.add(files={key: text for key, text in GOOD.items() if key != "requirements.txt"})
        row = self.rows()["Dependencies"]
        self.assertEqual(row["state"], "note")
        self.assertIn("installed", row["summary"])

    def test_an_unreadable_part_leaves_the_rest(self):
        self.add()
        with patch.object(maintenance, "working_tree", side_effect=OSError("disk")):
            rows = self.rows()
        self.assertEqual(rows["Working tree"]["state"], "unavailable")
        self.assertEqual(rows["Remote"]["state"], "note")


class ReadOnly(Case):
    def test_it_changes_nothing_and_starts_only_git(self):
        self.add()
        (self.root / "fern" / "shop.py").write_text("X = 2\n")
        before = fingerprint(self.root)
        commands, plain = [], GitRepo.git

        def git(repo, *args, **options):
            commands.append(args[0])
            return plain(repo, *args, **options)

        with patch.object(GitRepo, "git", git), patch.object(LocalRunner, "run", side_effect=AssertionError("ran a check")), \
                patch("rockflow.model.load_model", side_effect=AssertionError("loaded a model")), \
                patch("socket.socket.connect", side_effect=AssertionError("network")):
            self.check()
        self.assertEqual(fingerprint(self.root), before)
        self.assertLessEqual(set(commands), {"rev-parse", "symbolic-ref", "status", "remote", "for-each-ref", "ls-tree",
                                             "check-ref-format", "rev-list", "merge-base"})


class Report(Case):
    def test_the_last_result_is_kept_with_its_time(self):
        self.add()
        ws = Workspace(self.home)
        self.assertIsNone(maintenance.last(ws))
        made = maintenance.run(ws)
        self.assertEqual(maintenance.last(ws), made)
        (self.home / maintenance.RESULT).write_text("{")
        self.assertIsNone(maintenance.last(ws))

    def test_the_shared_text_names_no_project_path_branch_or_remote(self):
        repo = self.add(base="secret-branch")
        repo.git("remote", "add", "hidden-remote", "https://host.invalid/x.git")
        self.add("moss", checks=[])
        (self.root / "moss.json").write_text("{\"secret\": 1}")
        shared = maintenance.shared_text(self.check())
        for secret in (str(self.root), "private", "fern", "moss", "secret", "hidden", "invalid"):
            self.assertNotIn(secret, shared.lower())
        self.assertIn("Project 1", shared)
        self.assertIn("Registration", shared)

    def cli(self, *args):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            code = maintenance.main(list(args))
        return code, out.getvalue()

    def test_the_terminal_shows_the_same_check(self):
        self.add()
        code, text = self.cli("--home", str(self.home))
        self.assertEqual(code, 0, text)
        self.assertIn("Fern private", text)
        self.assertIn("Working tree", text)
        code, text = self.cli("--home", str(self.home), "--share")
        self.assertNotIn("Fern", text)

    def test_attention_is_exit_1_and_a_missing_home_is_never_created(self):
        self.add(checks=[])
        self.assertEqual(self.cli("--home", str(self.home))[0], 1)
        code, text = self.cli("--home", str(self.root / "none"))
        self.assertEqual(code, 2)
        self.assertFalse((self.root / "none").exists())


class Release(Case):
    def test_an_installed_release_is_compared_with_its_source(self):
        repo = self.add()
        first = repo.head("main")
        repo.git("commit", "--allow-empty", "-m", "Later")
        state = {"host": {"repo": str(repo.root)}, "current": {"commit": first, "tree": repo.head(first + "^{tree}")},
                 "status": "deployed"}
        with patch.object(maintenance.release, "installed", lambda: self.root), \
                patch.object(maintenance.release, "read", lambda home: state):
            row = self.rows()["Release"]
        self.assertEqual(row["state"], "note")
        self.assertIn("1 commit", row["summary"])
        self.assertNotIn("Release", self.rows())  # Not installed as a release: nothing is claimed.

    def test_a_damaged_release_record_is_one_unread_row_and_the_rest_is_still_checked(self):
        repo = self.add()
        for text in ("{not json", json.dumps({"host": {"repo": str(repo.root)}, "current": None})):
            (self.root / "release.json").write_text(text)
            with self.subTest(text=text), patch.object(maintenance.release, "installed", lambda: self.root):
                rows = self.rows()
                self.assertEqual((rows["Release"]["state"], rows["Repository"]["state"]), ("unavailable", "ok"))


if __name__ == "__main__":
    unittest.main()
