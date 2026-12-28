"""An accepted change to RockFlow's own repository becomes the running release, or the previous release stays.

The source repository is fictional: the real launcher beside a dashboard that only prints which version it is. Git,
the exports, the release record and every new process are real. The startup check here runs the real launcher in a new
process. The check inside a real Streamlit server is StreamlitStartup, and tests/browser_release.py drives the whole
way from the request to the restarted page.
"""
from contextlib import contextmanager
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from example.dashboard import fixture, scripted
from rockflow import launcher, release
from rockflow.core import Stop, load, save
from rockflow.dashboard import startup
from rockflow.dashboard.view import checks_summary
from rockflow.git import GitRepo
from rockflow.workspace import RUNNER, TaskRunner, Workspace

ROOT = Path(__file__).resolve().parents[1]
APP = """def main():
    print("dashboard one")
"""
BROKEN = """def main():
    raise RuntimeError("the new page does not start")
"""
# Runs the installed launcher the way the notebook does. Streamlit is replaced by the one call the launcher makes of
# it: ending this page run and starting the next.
DRIVER = """import sys, types
class Again(Exception): pass
def rerun(): raise Again()
sys.modules["streamlit"] = types.SimpleNamespace(rerun=rerun, __version__="0", __file__="streamlit")
sys.path.insert(0, sys.argv[1])
import rockflow_launcher as launcher
for _ in range(3):
    try:
        launcher.main()
        break
    except Again:
        print("again")
print(launcher.running()["commit"])
"""


class Release(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.addCleanup(self.writable, Path(temporary.name))
        self.root = Path(temporary.name).resolve()
        self.source, self.home, self.dash = self.root / "source", self.root / "live", self.root / "dashboard"
        (self.source / "rockflow" / "dashboard").mkdir(parents=True)
        for name, text in {"rockflow/__init__.py": "", "rockflow/dashboard/__init__.py": "",
                           "rockflow/dashboard/app.py": APP, "README.md": "A fictional dashboard\n"}.items():
            (self.source / name).write_text(text)
        shutil.copyfile(ROOT / "rockflow" / "launcher.py", self.source / "rockflow" / "launcher.py")
        self.repo = GitRepo(self.source)
        self.repo.init("main")
        self.repo.git("config", "user.name", "Fictional author")
        self.repo.git("config", "user.email", "author@example.invalid")
        self.first = self.commit("The first release")
        self.config = self.root / "rockflow.json"
        save(self.config, {"repo": "source", "storage": "runs", "base": "main", "ask_about_tests": False, "read": ["*"], "write": ["*"],
                           "adapter": fixture.ADAPTER, "model_options": {},
                           "checks": [{"name": "unit", "kind": "static", "argv": ["{python}", "-c", "pass"], "always": True}]})
        self.dash.mkdir()
        save(self.dash / "projects.json", {"projects": [dict(id="rockflow", name="rockflow", config=str(self.config))]})
        self.storage, self.checks = self.root / "runs", []

    @staticmethod
    def writable(folder):
        for path in folder.rglob("*"):
            if path.is_file() and not path.is_symlink():
                path.chmod(0o644)

    def commit(self, message, **files):
        for name, text in files.items():
            (self.source / name).write_text(text)
        self.repo.git("add", "-A")
        self.repo.git("commit", "-m", message)
        return self.repo.head("main")

    def app(self, text, message="A change"):
        (self.source / "rockflow/dashboard/app.py").write_text(text)
        return self.commit(message)

    def tree(self, commit):
        return self.repo.output("rev-parse", commit + "^{tree}")

    def accepted(self, commit, **changes):
        """The run record an acceptance leaves."""
        base = self.repo.output("rev-parse", commit + "^")
        state = dict(status="ready", commit=commit, base=base, candidate_tree=self.tree(commit), acceptance=dict(
            status="accepted", commit=commit, branch="refs/heads/main", previous=base))
        state.update(changes)
        folder = self.storage / "runs" / commit[:12]
        folder.mkdir(parents=True, exist_ok=True)
        save(folder / "run.json", state)
        return commit

    def update(self, number):
        return self.accepted(self.app(APP.replace("one", str(number)), f"Update {number}"))

    def check(self, home, host, wanted, script=None):
        """A startup check in a new process, without Streamlit."""
        self.checks.append(wanted["commit"])
        folder = Path(tempfile.mkdtemp(dir=self.root))
        startup.rehearsal(folder, home, host, wanted, script or home / "rockflow_launcher.py")
        self.start(folder)
        receipt = startup.reported(folder)
        if receipt is None:
            raise Stop("The new release's page did not finish")
        if "error" in receipt:
            raise Stop(receipt["error"])
        self.assertEqual({key: receipt[key] for key in ("commit", "tree")}, wanted)
        return receipt

    def start(self, folder=None, **environment):
        """Open the dashboard in a new process, as the host does. Its output, or what it said when it ended."""
        script = self.root / "driver.py"
        script.write_text(DRIVER)
        folder = folder or self.home
        env = {key: value for key, value in os.environ.items() if not key.startswith("ROCKFLOW_") and key != "PYTHONPATH"}
        done = subprocess.run([sys.executable, str(script), str(folder)], env=dict(env, **environment), cwd=environment.get("PYTHONPATH") or self.root,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        # The page that confirms a release is drawn once more, to say so.
        return re.sub(r"(dashboard \S+\n)again\n\1", r"\1", done.stdout)

    def install(self, commit=None, **options):
        commit = commit or self.first
        options.setdefault("check", self.check)
        return release.install(self.home, self.source, commit, self.tree(commit), self.dash, **options)

    def deployed(self):
        """Import the first release and open it once."""
        self.install()
        self.assertEqual(self.start(), f"dashboard one\n{self.first}\n")
        self.assertEqual(launcher.read(self.home)["status"], "deployed")
        self.checks.clear()

    def entry(self):
        return dict(id="rockflow", repo=str(self.source), config=self.config)

    def publish(self, commit, **options):
        options.setdefault("check", self.check)
        options.setdefault("approval", release.approval_id(launcher.read(self.home), dict(commit=commit, tree=self.tree(commit))))
        return release.publish(self.home, self.entry(), commit, **options)

    def assert_kept(self, commit, said, *, version="one"):
        """The deployed release is still current, a new process loads it, and the reason is recorded and shown."""
        state = launcher.read(self.home)
        self.assertEqual((state["status"], state["current"]["commit"]), ("deployment_failed", self.first))
        self.assertIn(said, state["reason"])
        found = release.describe(self.home, commit)
        self.assertEqual((found["key"], found["label"]), ("deployment_failed", "Accepted, deployment failed"))
        self.assertIn(said, found["detail"])
        self.assertEqual(self.start(), f"dashboard {version}\n{self.first}\n")


class Publishing(Release):
    def test_an_accepted_commit_is_what_the_next_process_loads(self):
        self.deployed()
        commit = self.update(2)
        self.assertEqual(release.describe(self.home, commit)["label"], "Accepted, not released")
        state = self.publish(commit)
        self.assertEqual((state["status"], state["current"], state["previous"]["commit"]),
                         ("starting", {"commit": commit, "tree": self.tree(commit)}, self.first))
        self.assertEqual(release.describe(self.home, commit)["key"], "starting")
        self.assertEqual(self.start(), f"dashboard 2\n{commit}\n")
        state = launcher.read(self.home)
        self.assertEqual((state["status"], state["loaded"]["commit"], state["loaded"]["tree"]),
                         ("deployed", commit, self.tree(commit)))
        self.assertNotEqual(state["loaded"]["process"], state["checked"]["process"])
        # That process has ended. What it reported does not say that anything runs now.
        self.assertEqual(release.describe(self.home, commit)["label"], "Deployed, not running now")
        self.assertEqual(self.checks, [commit])
        self.publish(commit)  # Asked again: nothing is staged, checked or switched twice.
        self.assertEqual(self.checks, [commit])

    def test_a_release_is_the_exact_tree_and_cannot_be_written(self):
        (self.source / "tool.sh").write_text("#!/bin/sh\n")
        (self.source / "tool.sh").chmod(0o755)
        (self.source / "a-b").mkdir()
        (self.source / "a-b" / "x").write_text("sorted after a-b.txt by Git\n")
        commit = self.commit("Names and modes that sort differently", **{"a-b.txt": "x\n", "umlaut ü.txt": "x\n"})
        self.install(commit)
        directory = self.home / "releases" / commit
        self.assertEqual(launcher.tree_id(directory), self.tree(commit))
        self.assertEqual(sorted(p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file()),
                         sorted(self.repo.entries(commit)))
        self.assertFalse(any(p.stat().st_mode & 0o222 for p in directory.rglob("*") if p.is_file()))
        self.assertFalse((directory / ".git").exists())

    def test_several_accepted_changes_are_published_together(self):
        self.deployed()
        second, third = self.update(2), self.update(3)
        self.publish(third)
        self.assertEqual(launcher.read(self.home)["history"][-1]["accepted"], [second, third])
        self.assertEqual(self.start(), f"dashboard 3\n{third}\n")
        self.assertEqual(release.describe(self.home, second)["label"], "Deployed as part of a later release")

    def test_a_second_publication_before_the_restart_still_goes_back_to_what_runs(self):
        self.deployed()
        self.publish(self.update(2))
        third = self.update(3)
        self.assertEqual(self.publish(third)["previous"]["commit"], self.first)

    def test_a_revision_brings_the_candidate_it_was_built_on(self):
        self.deployed()
        second = self.app(APP.replace("one", "2"))
        third = self.app(APP.replace("one", "3"))
        self.accepted(second, acceptance=None)  # Reviewed and ready, never accepted on its own.
        self.accepted(third, acceptance=dict(status="accepted", commit=third, branch="refs/heads/main", previous=self.first))
        self.publish(third)
        self.assertEqual(launcher.read(self.home)["history"][-1]["accepted"], [third])


class Approval(Release):
    """What one approval is good for: this step, from this deployed release, once."""

    def setUp(self):
        super().setUp()
        self.deployed()

    def proposed(self, commit):
        return release.proposal(self.home, self.entry(), commit)

    def test_it_is_not_good_for_another_commit_or_after_another_release(self):
        second, third = self.update(2), self.update(3)
        ids = self.proposed(second)["id"], self.proposed(third)["id"]
        self.assertEqual([row["summary"] for row in self.proposed(third)["accepted"]], ["Update 2", "Update 3"])
        with self.assertRaisesRegex(Stop, "Review the release again"):
            self.publish(third, approval=ids[0])
        self.publish(second, approval=ids[0])
        self.start()
        with self.assertRaisesRegex(Stop, "Review the release again"):
            self.publish(third, approval=ids[1])  # Shown as a step from the first release, not from the second.
        self.assertEqual(launcher.read(self.home)["current"]["commit"], second)

    def test_it_is_not_good_again_after_going_back(self):
        commit = self.update(2)
        approval = self.proposed(commit)["id"]
        self.publish(commit, approval=approval)
        self.start()
        release.rollback(self.home)
        self.start()
        with self.assertRaisesRegex(Stop, "Review the release again"):
            self.publish(commit, approval=approval)

    def test_what_cannot_be_released_cannot_be_approved(self):
        with self.assertRaisesRegex(Stop, "no recorded acceptance"):
            self.proposed(self.app(APP.replace("one", "2")))
        self.assertEqual(launcher.read(self.home)["status"], "deployed")  # Looking records nothing.


class Refused(Release):
    def refused(self, commit, said, **options):
        with self.assertRaises(Stop) as stopped:
            self.publish(commit, **options)
        self.assertIn(said, str(stopped.exception))
        self.assert_kept(commit, said)

    def test_an_unaccepted_candidate(self):
        self.deployed()
        commit = self.accepted(self.app(APP.replace("one", "2")), acceptance=None)
        self.refused(commit, "has no recorded acceptance")
        self.assertEqual(self.checks, [])
        self.assertFalse((self.home / "releases" / commit).exists())

    def test_a_candidate_whose_verification_failed(self):
        self.deployed()
        self.refused(self.accepted(self.app(APP.replace("one", "2")), status="blocked"), "has no recorded acceptance")

    def test_a_manual_commit_between_the_deployed_release_and_the_accepted_candidate(self):
        self.deployed()
        manual = self.app(APP.replace("one", "manual"), "Nobody reviewed this")
        self.refused(self.update(2), f"Commit {manual[:12]} is not an accepted candidate")

    def test_a_manual_commit_inside_an_accepted_range(self):
        self.deployed()
        self.app(APP.replace("one", "manual"), "Nobody reviewed this")
        last = self.app(APP.replace("one", "2"))
        self.accepted(last, acceptance=dict(status="accepted", commit=last, branch="refs/heads/main", previous=self.first))
        self.refused(last, "is not a reviewed candidate built on the commit before it")

    def test_a_tree_other_than_the_reviewed_one(self):
        self.deployed()
        self.refused(self.accepted(self.app(APP.replace("one", "2")), candidate_tree=self.tree(self.first)),
                     "does not have the tree that was reviewed")

    def test_an_acceptance_into_another_branch(self):
        self.deployed()
        commit = self.update(2)
        self.accepted(commit, acceptance=dict(status="accepted", commit=commit, branch="refs/heads/other", previous=self.first))
        self.refused(commit, "was accepted into refs/heads/other")

    def test_a_release_that_does_not_start_in_the_check(self):
        self.deployed()
        self.refused(self.accepted(self.app(BROKEN)), "RuntimeError: the new page does not start")
        self.assertEqual(launcher.read(self.home)["history"][-1]["event"], "deployment_failed")

    def test_another_project(self):
        self.deployed()
        other = self.root / "other"
        shutil.copytree(self.source, other)
        save(self.config, dict(load(self.config), repo="other"))
        self.refused(self.update(2), "not the source repository")

    def test_a_deployed_release_that_was_changed_on_disk_is_no_way_back(self):
        self.deployed()
        page = self.home / "releases" / self.first / "rockflow/dashboard/app.py"
        page.chmod(0o644)
        page.write_text(APP.replace("one", "edited"))
        with self.assertRaisesRegex(Stop, "differ from its accepted tree"):
            self.publish(self.update(2))
        self.assertEqual(launcher.read(self.home)["current"]["commit"], self.first)

    def test_a_page_of_an_older_release_does_not_publish(self):
        self.deployed()
        with patch.object(release, "running", return_value=dict(commit="a" * 40, tree="b" * 40)):
            self.refused(self.update(2), "Reopen the dashboard")

    def test_a_commit_that_came_with_a_later_release_is_deployed_and_not_published_again(self):
        self.deployed()
        second, third = self.update(2), self.update(3)

        def fails(*_):
            raise Stop("It did not start")

        with self.assertRaises(Stop):
            self.publish(second, check=fails)
        self.assertEqual(release.describe(self.home, second)["key"], "deployment_failed")
        self.publish(third)
        self.assertEqual(release.describe(self.home, second)["key"], "starting")
        self.start()
        self.assertEqual(release.describe(self.home, second)["label"], "Deployed as part of a later release")
        before = launcher.read(self.home)
        self.publish(second)
        self.assertEqual(launcher.read(self.home), before)

    def test_the_running_release_stays_deployed_while_the_next_waits_for_the_restart(self):
        self.deployed()
        state = launcher.read(self.home)
        state["loaded"]["process"] = launcher.process()  # Its dashboard still runs.
        launcher.write(self.home, state)
        self.publish(self.update(2))
        self.assertEqual(release.describe(self.home, self.first)["label"], "Deployed")

    def test_an_unexpected_error_ends_the_publication(self):
        self.deployed()
        commit = self.update(2)

        def fails(*_):
            raise RuntimeError("out of ideas")

        with self.assertRaisesRegex(Stop, "out of ideas"):
            self.publish(commit, check=fails)
        self.assert_kept(commit, "out of ideas")

    def test_a_publication_the_same_process_id_no_longer_runs_can_be_repeated(self):
        """A process replaced in place keeps its id and its start time."""
        self.deployed()
        commit = self.update(2)
        state = launcher.read(self.home)
        state["publishing"] = dict(commit=commit, tree=self.tree(commit), process=launcher.process(), image="replaced")
        launcher.write(self.home, state)
        self.assertEqual(release.describe(self.home, commit)["key"], "deployment_failed")
        self.publish(commit)
        self.assertEqual(release.describe(self.home, commit)["key"], "starting")

    def test_two_publications_at_once(self):
        self.deployed()
        second, third, inner = self.update(2), self.update(3), []

        def check(home, host, wanted):
            with self.assertRaisesRegex(Stop, "Another release is being published"):
                self.publish(third)
            inner.append(third)
            return self.check(home, host, wanted)

        self.publish(second, check=check)
        self.assertEqual(inner, [third])
        self.assertEqual(self.start(), f"dashboard 2\n{second}\n")

    def test_publishing_again_after_the_cause_is_gone(self):
        self.deployed()
        commit = self.update(2)

        def fails(*_):
            raise Stop("The port was taken")

        self.refused(commit, "The port was taken", check=fails)
        self.publish(commit)
        self.assertEqual(self.start(), f"dashboard 2\n{commit}\n")

    def test_an_interrupted_publication_is_reported_and_can_be_repeated(self):
        self.deployed()
        commit = self.update(2)

        def killed(*_):
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            self.publish(commit, check=killed)
        self.assertEqual(release.describe(self.home, commit)["key"], "publishing")
        state = launcher.read(self.home)
        state["publishing"]["process"] = [2 ** 22 + 1, "0"]  # The process that published is gone.
        launcher.write(self.home, state)
        self.assertIn("interrupted", release.describe(self.home, commit)["detail"])
        self.assertEqual(self.start(), f"dashboard one\n{self.first}\n")
        self.publish(commit)
        self.assertEqual(self.start(), f"dashboard 2\n{commit}\n")


class Starting(Release):
    """What a new process does with a release that passed its check and then does not start in the host."""

    def test_a_release_that_raises_is_replaced_in_the_same_process(self):
        self.deployed()
        commit = self.accepted(self.app(BROKEN))
        self.publish(commit, check=lambda *_: dict(process=[0, ""]))
        self.assertEqual(self.start(), f"again\ndashboard one\n{self.first}\n")
        self.assert_kept(commit, "the new page does not start")

    def test_a_stale_checkout_on_the_path_or_in_the_working_directory_is_not_loaded(self):
        self.deployed()
        commit = self.update(2)
        self.publish(commit)
        self.app(APP.replace("one", "stale checkout"))
        self.assertEqual(self.start(PYTHONPATH=str(self.source)), f"dashboard 2\n{commit}\n")

    def test_a_process_that_died_while_starting_is_not_tried_again(self):
        self.deployed()
        commit = self.accepted(self.app("import os\ndef main():\n    os._exit(3)\n"))
        self.publish(commit, check=lambda *_: dict(process=[0, ""]))
        self.assertEqual(self.start(), "")
        self.assertEqual(launcher.read(self.home)["status"], "starting")
        self.assertEqual(self.start(), f"dashboard one\n{self.first}\n")
        self.assert_kept(commit, "ended before the dashboard was shown")

    def test_a_release_whose_files_changed_after_publishing_is_never_loaded(self):
        self.deployed()
        commit = self.update(2)
        self.publish(commit)
        page = self.home / "releases" / commit / "rockflow/dashboard/app.py"
        page.chmod(0o644)
        page.write_text(APP.replace("one", "edited"))
        self.assertEqual(self.start(), f"dashboard one\n{self.first}\n")
        self.assert_kept(commit, "differ from its accepted tree")

    def test_code_loaded_from_elsewhere_is_not_reported_as_the_release(self):
        self.deployed()
        commit = self.accepted(self.app("""def main():
    import sys, types
    sys.modules["rockflow.extra"] = types.SimpleNamespace(__file__="/somewhere/else/extra.py")
"""))
        with self.assertRaisesRegex(Stop, "rockflow.extra was not loaded from release"):
            self.publish(commit)
        self.assert_kept(commit, "was not loaded from release")

    def test_a_publication_killed_at_any_write_leaves_one_release_with_the_launcher_it_was_checked_with(self):
        """The accepted release brings another launcher. Whatever is written before the kill, the launcher in place
        stays the one both releases were started with, and the next process shows one whole release."""
        self.deployed()
        installed, original = self.home / "rockflow_launcher.py", (ROOT / "rockflow/launcher.py").read_bytes()
        (self.source / "rockflow/launcher.py").write_bytes(original + b"raise SystemExit('B launcher ran')\n")
        commit = self.accepted(self.app(APP.replace("one", "2")))
        script = self.root / "killed.py"
        script.write_text("""import os, pathlib, sys
sys.path.insert(0, sys.argv[1])
from rockflow import release
left, replace = int(sys.argv[2]), os.replace
def replaced(*names, **options):
    global left
    replace(*names, **options)
    left -= 1
    if not left:
        os._exit(77)
os.replace = replaced
release.publish(sys.argv[3], dict(id="rockflow", repo=sys.argv[4], config=pathlib.Path(sys.argv[5])), sys.argv[6], approval=sys.argv[7], check=lambda *_: dict(process=[0, ""]))
""")
        approval = release.approval_id(launcher.read(self.home), dict(commit=commit, tree=self.tree(commit)))
        before = (self.home / "release.json").read_text()
        for writes in range(1, 20):
            (self.home / "release.json").write_text(before)
            done = subprocess.run([sys.executable, str(script), str(ROOT), str(writes), str(self.home), str(self.source),
                                   str(self.config), commit, approval], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertIn(done.returncode, (0, 77), done.stdout.decode())
            with self.subTest(writes=writes):
                self.assertEqual(installed.read_bytes(), original)
                self.assertIn(self.start(), (f"dashboard one\n{self.first}\n", f"dashboard 2\n{commit}\n"))
            if not done.returncode:
                break
        self.assertGreater(writes, 2)
        self.assertEqual(done.returncode, 0)
        self.assertEqual(self.start(), f"dashboard 2\n{commit}\n")
        self.assertIn("older than the one in this release", release.report(self.home))

    def test_every_new_process_reports_what_it_loaded(self):
        """After a failed start the previous release runs again, in another process than the one that first reported it."""
        self.deployed()
        first = launcher.read(self.home)["loaded"]["process"]
        commit = self.accepted(self.app("import os\ndef main():\n    os._exit(3)\n"))
        self.publish(commit, check=lambda *_: dict(process=[0, ""]))
        self.start()
        self.assertEqual(launcher.read(self.home)["loaded"]["process"], first)  # It never got to report.
        self.assertEqual(self.start(), f"dashboard one\n{self.first}\n")
        again = launcher.read(self.home)["loaded"]
        self.assertNotEqual(again["process"], first)
        self.assertEqual(again["commit"], self.first)
        self.assertEqual(self.start(), f"dashboard one\n{self.first}\n")  # A plain restart reports as well.
        self.assertNotEqual(launcher.read(self.home)["loaded"]["process"], again["process"])
        self.assertIn("no dashboard process has reported the current release", release.report(self.home))
        # A receipt counts for as long as its own process runs.
        state = launcher.read(self.home)
        state["loaded"]["process"] = launcher.process()
        self.assertEqual(release.live(state)["commit"], self.first)
        state["loaded"]["process"] = [launcher.process()[0], "another start"]
        self.assertIsNone(release.live(state))

    def test_a_started_release_whose_report_cannot_be_saved_still_opens(self):
        self.deployed()
        driver = self.root / "full.py"
        driver.write_text(DRIVER.replace("for _ in", "def full(*_): raise OSError('No space left on device')\nlauncher.write = full\nfor _ in"))
        done = subprocess.run([sys.executable, str(driver), str(self.home)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              universal_newlines=True)
        self.assertEqual(done.stdout, f"dashboard one\n{self.first}\n")

    def test_an_acceptance_that_names_itself_or_nothing_as_its_start_stops_at_once(self):
        self.deployed()
        for number, previous in enumerate((None, "", "main", "commit"), 2):
            commit = self.update(number)
            path = self.storage / "runs" / commit[:12] / "run.json"
            state = json.loads(path.read_text())
            state["acceptance"]["previous"] = commit if previous == "commit" else previous
            save(path, state)
            with self.subTest(previous=previous), self.assertRaisesRegex(Stop, "does not name the commit it moved"):
                self.publish(commit)

    def test_the_operator_can_go_back(self):
        self.deployed()
        commit = self.update(2)
        self.publish(commit)
        self.start()
        release.rollback(self.home)
        self.assertEqual(self.start(), f"dashboard one\n{self.first}\n")
        self.assertEqual(release.describe(self.home, commit)["key"], "replaced")

    def test_one_process_keeps_the_release_it_loaded(self):
        self.deployed()
        self.publish(self.update(2))
        (self.root / "twice.py").write_text(DRIVER.replace("range(3)", "range(2)").replace("        break\n", ""))
        # main() again in one process: the second page run does not choose again.
        done = subprocess.run([sys.executable, str(self.root / "twice.py"), str(self.home)], stdout=subprocess.PIPE,
                              universal_newlines=True, check=True)
        self.assertEqual(done.stdout.splitlines()[:3], ["dashboard 2", "again", "dashboard 2"])


class Import(Release):
    def test_it_keeps_the_host_files_and_points_the_notebook_at_the_launcher(self):
        adapters = self.root / "adapters"
        adapters.mkdir()
        (adapters / "house_runner.py").write_text("raise RuntimeError('the import must not run host code')\n")
        save(self.config, dict(load(self.config), adapter="house_runner:Model"))
        save(self.dash / "conversations.json", {"conversations": []})
        notebook = self.root / "daily.ipynb"
        save(notebook, {"cells": [{"cell_type": "code", "source": ["old()"]}], "metadata": {"kernelspec": {"name": "host"}},
                        "nbformat": 4, "nbformat_minor": 5})
        kept = {path: path.read_bytes() for path in [self.config, *self.dash.iterdir(), *adapters.iterdir()]}
        original = notebook.read_bytes()
        with self.assertRaisesRegex(Stop, "its adapter house_runner is in none of"):
            self.install()
        self.assertFalse((self.home / "release.json").exists())
        self.install(python_path=[adapters], notebook=notebook)
        self.assertEqual({path: path.read_bytes() for path in kept}, kept)
        self.assertEqual(notebook.with_name("daily.ipynb.before-import").read_bytes(), original)
        written = load(notebook)
        self.assertEqual(written["metadata"], {"kernelspec": {"name": "host"}})
        self.assertIn("from rockflow_launcher import main", "".join(written["cells"][0]["source"]))
        self.assertEqual(self.start(), f"dashboard one\n{self.first}\n")
        self.install(python_path=[adapters], notebook=notebook)  # Again: the first original stays saved.
        self.assertEqual(notebook.with_name("daily.ipynb.before-import").read_bytes(), original)

    def test_a_source_project_missing_from_the_picker_is_registered_only_when_asked(self):
        save(self.dash / "projects.json", {"projects": []})
        with self.assertRaisesRegex(Stop, "No registered project uses"):
            self.install()
        self.install(register=self.config)
        self.assertEqual([row["id"] for row in load(self.dash / "projects.json")["projects"]], ["rockflow"])

    def test_a_stopped_import_leaves_the_registered_projects_as_they_were(self):
        repo, other = GitRepo(self.root / "greeter"), self.root / "greeter.json"
        repo.root.mkdir()
        repo.init("main")
        save(other, dict(load(self.config), repo="greeter", storage="greeter-runs"))
        projects = self.dash / "projects.json"
        listed = json.loads(projects.read_text())["projects"]
        save(projects, {"projects": [dict(listed[0], id="rockflow", config=str(other))]})
        before = projects.read_bytes()
        with self.assertRaisesRegex(Stop, "already registered as 'rockflow'"):
            self.install(register=self.config)
        self.assertEqual(projects.read_bytes(), before)

        def fails(*_):
            raise Stop("It did not start")

        with self.assertRaisesRegex(Stop, "It did not start"):
            self.install(register=self.config, project="rockflow-itself", check=fails)
        self.assertEqual(projects.read_bytes(), before)
        self.install(register=self.config, project="rockflow-itself")
        self.assertEqual([row["id"] for row in json.loads(projects.read_text())["projects"]], ["rockflow", "rockflow-itself"])

    def second(self, extra=b""):
        """A reviewed commit after the deployed one, on the checked-out branch."""
        path = self.source / "rockflow/launcher.py"
        path.write_bytes(path.read_bytes() + extra)
        commit = self.app(APP.replace("one", "2"), "A second reviewed release")
        self.repo.git("reset", "--hard", commit)
        return commit

    def everything(self):
        return {name: (self.home / name).read_bytes() for name in ("rockflow_launcher.py", "release.json", "rockflow_dashboard.ipynb")}

    def test_an_import_over_a_release_that_cannot_finish_changes_nothing(self):
        self.deployed()
        commit, daily, before = self.second(), self.root / "daily.ipynb", self.everything()
        for text in ("not json", "[]", '{"cells": [3]}'):
            daily.write_text(text)
            with self.subTest(text=text), self.assertRaisesRegex(Stop, "not a readable notebook"):
                self.install(commit, notebook=daily)
            self.assertEqual((daily.read_text(), self.everything()), (text, before))
        with patch.object(launcher, "install", side_effect=OSError("disk full")), self.assertRaises(OSError):
            self.install(commit)
        self.assertEqual(self.everything(), before)
        self.assertEqual(self.start(), f"dashboard one\n{self.first}\n")

    def test_an_import_whose_launcher_cannot_start_the_release_in_use_is_refused(self):
        self.deployed()
        commit, before = self.second(b"# Another launcher.\n"), self.everything()
        checked = []

        def check(home, host, wanted, script=None):
            checked.append((wanted["commit"], script.read_bytes().endswith(b"# Another launcher.\n")))
            if wanted["commit"] == self.first:
                raise Stop("It did not start")
            return dict(process=[0, ""])

        with self.assertRaisesRegex(Stop, "does not start the release in use, so nothing was changed"):
            self.install(commit, check=check)
        self.assertEqual(checked, [(commit, True), (self.first, True)])
        self.assertEqual(self.everything(), before)

    def test_an_import_repairs_a_damaged_release_and_keeps_one_whose_dashboard_home_moved(self):
        for damage in ("files", "dashboard home"):
            with self.subTest(damage=damage):
                self.setUp()
                self.deployed()
                commit, dash = self.second(b"# Another launcher.\n"), self.dash
                if damage == "files":
                    page = self.home / "releases" / self.first / "rockflow/dashboard/app.py"
                    page.parent.chmod(0o755)
                    page.chmod(0o644)
                    page.write_text("damaged")
                else:
                    dash = self.dash.rename(self.root / "moved-dashboard")

                def check(home, host, wanted, script=None):
                    (Path(host["dashboard_home"]) / "projects.json").read_bytes()  # As the real check does first.
                    return self.check(home, host, wanted, script)

                release.install(self.home, self.source, commit, self.tree(commit), dash, check=check)
                state = launcher.read(self.home)
                self.assertEqual((state["previous"] or {}).get("commit"), None if damage == "files" else self.first)
                self.assertEqual((state.get("previous_host") or {}).get("dashboard_home"),
                                 None if damage == "files" else str(dash))
                self.assertEqual(self.start(), f"dashboard 2\n{commit}\n")

    def test_importing_the_same_commit_with_other_settings_keeps_the_way_back(self):
        self.deployed()
        self.publish(self.update(2))
        self.start()
        self.repo.git("reset", "--hard", launcher.read(self.home)["current"]["commit"])
        adapters = self.root / "adapters"
        adapters.mkdir()
        self.install(launcher.read(self.home)["current"]["commit"], python_path=[str(adapters)])
        launcher.restore(self.home, launcher.read(self.home)["current"], "It did not start")
        self.assertEqual(launcher.read(self.home)["host"]["python_path"], [])

    def test_a_first_import_whose_daily_notebook_cannot_be_written_installs_nothing(self):
        projects = self.dash / "projects.json"
        save(projects, {"projects": []})
        daily = self.root / "daily.ipynb"
        written = release.write

        def write(folder, value, name="release.json"):
            if name == daily.name:
                raise OSError("disk full")
            written(folder, value, name)

        with patch.object(release, "write", write), self.assertRaises(OSError):
            self.install(self.first, notebook=daily, register=self.config)
        self.assertFalse((self.home / "release.json").exists())
        self.assertEqual([row["id"] for row in json.loads(projects.read_text())["projects"]], [])

    def test_an_import_of_a_launcher_that_cannot_choose_a_release_is_refused(self):
        self.deployed()
        path = self.source / "rockflow/launcher.py"
        path.write_text(path.read_text().replace("def _choose(home):\n", "def _choose(home):\n    undefined_name\n"))
        commit = self.app(APP.replace("one", "2"), "A launcher that does not start")
        self.repo.git("reset", "--hard", commit)
        before = self.everything()
        with self.assertRaisesRegex(Stop, "did not finish"):
            self.install(commit)
        self.assertEqual(self.everything(), before)
        self.assertEqual(self.start(), f"dashboard one\n{self.first}\n")

    def test_an_import_killed_at_any_write_leaves_a_release_that_starts(self):
        """Whatever was written, the next start is one whole release with the host settings it was imported with."""
        self.deployed()
        adapters = self.root / "adapters"
        adapters.mkdir()
        commit, original = self.second(b"# Another launcher.\n"), self.everything()
        script = self.root / "killed.py"
        script.write_text("""import os, sys
sys.path.insert(0, sys.argv[1])
from rockflow import release
left, replace = int(sys.argv[2]), os.replace
def replaced(*names, **options):
    global left
    replace(*names, **options)
    left -= 1
    if not left:
        os._exit(77)
os.replace = replaced
release.install(*sys.argv[3:8], python_path=[sys.argv[8]], check=lambda *_: dict(process=[0, ""]))
""")
        seen = set()
        for writes in range(1, 20):
            for name, content in original.items():
                (self.home / name).write_bytes(content)
            done = subprocess.run([sys.executable, str(script), str(ROOT), str(writes), str(self.home), str(self.source),
                                   commit, self.tree(commit), str(self.dash), str(adapters)],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertIn(done.returncode, (0, 77), done.stdout.decode())
            state = launcher.read(self.home)
            new = state["current"]["commit"] == commit
            self.assertEqual(state["host"]["python_path"], [str(adapters)] if new else [])
            if not new:
                self.assertEqual((self.home / "rockflow_launcher.py").read_bytes(), original["rockflow_launcher.py"])
            self.assertEqual(self.start(), f"dashboard 2\n{commit}\n" if new else f"dashboard one\n{self.first}\n")
            seen.add(new)
            if not done.returncode:
                break
        self.assertEqual((done.returncode, seen), (0, {False, True}))

    def test_going_back_from_an_import_brings_the_earlier_host_settings_back(self):
        self.deployed()
        adapters = self.root / "adapters"
        adapters.mkdir()
        commit = self.accepted(self.app(BROKEN))
        self.repo.git("reset", "--hard", commit)
        self.install(commit, python_path=[str(adapters)], check=lambda *_: dict(process=[0, ""]))
        self.assertEqual(self.start(), f"again\ndashboard one\n{self.first}\n")
        self.assertEqual(launcher.read(self.home)["host"]["python_path"], [])

    def test_a_notebook_restored_after_an_import_is_saved_again_by_the_next(self):
        daily = self.root / "daily.ipynb"
        for text in ("print('first')", "print('restored and edited')"):
            daily.write_text(json.dumps({"cells": [{"cell_type": "code", "source": [text], "metadata": {}, "outputs": [],
                                                    "execution_count": None}], "metadata": {}, "nbformat": 4, "nbformat_minor": 5}))
            daily.chmod(0o644)
            self.install(notebook=daily)
            self.install(notebook=daily)  # Repeated: the launcher's own notebook is not saved.
        saved = sorted(self.root.glob("daily.ipynb.before-import*"))
        self.assertEqual([json.loads(path.read_text())["cells"][0]["source"] for path in saved],
                         [["print('first')"], ["print('restored and edited')"]])
        self.assertEqual(daily.stat().st_mode & 0o777, 0o644)

    def test_it_installs_only_the_named_clean_commit(self):
        (self.source / "notes.txt").write_text("left over\n")
        with self.assertRaisesRegex(Stop, "uncommitted or untracked"):
            self.install()
        (self.source / "notes.txt").unlink()
        with self.assertRaisesRegex(Stop, "does not have tree"):
            release.install(self.home, self.source, self.first, "a" * 40, self.dash, check=self.check)
        self.update(2)
        with self.assertRaisesRegex(Stop, "Check out the source branch at exactly"):
            self.install(self.first)
        with self.assertRaisesRegex(Stop, "outside the source repository"):
            release.install(self.source / "live", self.source, self.repo.head("main"), self.tree("HEAD"), self.dash)
        self.assertFalse((self.home / "release.json").exists())

    def test_a_first_release_that_does_not_start_is_not_installed(self):
        commit = self.app(BROKEN)
        with self.assertRaisesRegex(Stop, "the new page does not start"):
            self.install(commit)
        self.assertFalse((self.home / "release.json").exists())
        self.assertFalse((self.home / "rockflow_launcher.py").exists())

    def test_the_command_reports_the_exact_release(self):
        self.install()
        self.start()
        shown = release.report(self.home)
        for text in (self.first, self.tree(self.first), "deployed", str(self.dash)):
            self.assertIn(text, shown)


class Restart(unittest.TestCase):
    ARGV = [sys.executable, "-m", "streamlit", "run", "page.py"]

    def test_it_waits_for_running_work_and_then_replaces_the_process(self):
        from threading import Event
        done, calls, waits = Event(), [], []
        runner = TaskRunner()

        def wait(seconds):
            waits.append(seconds)
            if len(waits) == 3:
                testing.__exit__(None, None, None)

        def replace(program, argv):
            calls.append((program, argv))
            done.set()

        testing = runner.testing()
        testing.__enter__()
        with patch.object(release, "command_line", return_value=self.ARGV):
            self.assertTrue(release.restart(runner, replace=replace, wait=wait))
        self.assertTrue(done.wait(20))
        self.assertEqual(calls, [(sys.executable, self.ARGV)])
        self.assertGreaterEqual(len(waits), 3)

    def test_it_waits_for_an_accept_that_is_still_publishing(self):
        done, waited = threading.Event(), threading.Event()
        with patch.object(release, "command_line", lambda: ["python", "-m", "streamlit", "run", "x.py"]):
            with RUNNER.uninterrupted():
                self.assertTrue(release.restart(RUNNER, delay=0, replace=lambda *_: done.set(),
                                                wait=lambda seconds: (seconds and waited.set(), time.sleep(0.01))))
                self.assertTrue(waited.wait(10))
                self.assertFalse(done.is_set())
            self.assertTrue(done.wait(10))

    def test_a_host_process_that_is_not_a_plain_server_is_left_alone(self):
        self.assertIsNone(release.command_line())  # This test process is no Streamlit server.
        self.assertFalse(release.restart(RUNNER, replace=lambda *_: self.fail("replaced")))


class AcceptThenRelease(Release):
    """The whole engine path with the scripted model: request, checks, review, Accept, and then the separate release."""

    def setUp(self):
        super().setUp()
        shutil.rmtree(self.source / ".git")
        shutil.copytree(ROOT / "example" / "dashboard" / "pantry-planner", self.source, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__"))
        self.repo.init("main")
        self.repo.git("config", "user.name", "Fictional author")
        self.repo.git("config", "user.email", "author@example.invalid")
        self.first = self.commit("The first release")
        save(self.config, dict(load(self.config), checks=[fixture.regression(fixture.PROJECTS["pantry-planner"][1])],
                               corrections=1))
        save(self.dash / "models.json", fixture.MODELS)
        self.deployed()
        self.ws = Workspace(self.dash)
        self.chat = self.ws.create_conversation("rockflow")["id"]

    def candidate(self):
        pending = self.ws.send(self.chat, scripted.MOCKUPS)
        run = self.ws.send(self.chat, f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
        self.assertEqual(run["status"], "ready", run.get("error"))
        return run

    @contextmanager
    def from_release(self, check):
        with patch.dict(os.environ, {launcher.HOME_VARIABLE: str(self.home)}), patch.object(release, "_check", check):
            yield

    def test_accept_moves_the_branch_and_leaves_the_installed_release_alone(self):
        """Neither now nor at a later start: the release record itself must not change."""
        run = self.candidate()
        before = {path: path.read_bytes() for path in self.home.rglob("*") if path.is_file()}

        def never(*_, **__):
            raise AssertionError("Accept published")

        with self.from_release(self.check), patch.object(release, "publish", never):
            said = self.ws.accept("rockflow", run["id"], run["commit"])
        self.assertIn("Accepted, not released", said)
        self.assertEqual(self.repo.head("main"), run["commit"])
        self.assertEqual({path: path.read_bytes() for path in self.home.rglob("*") if path.is_file()}, before)
        self.assertEqual(self.checks, [])  # Not even started once to try it.
        self.assertEqual(self.start(), f"dashboard one\n{self.first}\n")  # An ordinary later start.
        self.assertEqual(release.describe(self.home, run["commit"])["key"], "accepted")

    def test_the_release_is_a_second_decision_about_the_exact_step(self):
        run = self.candidate()
        with self.from_release(self.check):
            self.assertIn("problem", self.ws.release_proposal("rockflow", run["commit"]))  # Ready is not accepted.
            self.ws.accept("rockflow", run["id"], run["commit"])
            shown = self.ws.release_proposal("rockflow", run["commit"])
            self.assertEqual((shown["installed"]["commit"], shown["release"]), (
                self.first, dict(commit=run["commit"], tree=run["candidate_tree"])))
            self.assertEqual([row["commit"] for row in shown["accepted"]], [run["commit"]])
            verified = dict(commit=run["commit"], tree=run["candidate_tree"], run=run["id"], checks=checks_summary(run))
            self.assertRegex(verified["checks"], "^[0-9]+ .*passed")
            self.assertEqual({key: shown["accepted"][0][key] for key in verified}, verified)
            for approval in (None, "", "0" * 64, run["commit"]):
                found = self.ws.publish("rockflow", run["commit"], approval=approval)
                self.assertEqual(found["key"], "accepted")
                self.assertIn("Review the release again", found["detail"])
            self.assertEqual((self.checks, launcher.read(self.home)["current"]["commit"]), ([], self.first))
            self.assertEqual(self.ws.publish("rockflow", run["commit"], approval=shown["id"])["key"], "starting")
        self.assertEqual(launcher.read(self.home)["history"][-1]["approval"], shown["id"])
        self.assertEqual(launcher.read(self.home)["history"][-1]["verified"], [verified])  # What the release rests on.
        self.assertEqual(self.start(), f"dashboard one\n{run['commit']}\n")
        self.assertTrue((self.home / "releases" / run["commit"] / "design/recipe-card/a-classic.html").is_file())
        self.assertEqual(release.describe(self.home, run["commit"])["label"], "Deployed, not running now")

    def test_a_failed_startup_keeps_the_acceptance_and_the_previous_release(self):
        run = self.candidate()

        def fails(*_):
            raise Stop("The new release's page did not finish")

        with self.from_release(fails):
            self.ws.accept("rockflow", run["id"], run["commit"])
            first = self.ws.release_proposal("rockflow", run["commit"])["id"]
            self.assertEqual(self.ws.publish("rockflow", run["commit"], approval=first)["label"], "Accepted, deployment failed")
            self.assertEqual(self.repo.head("main"), run["commit"])  # The accepted work is not undone.
            self.assert_kept(run["commit"], "The new release's page did not finish")
            # Trying again is a decision of its own, made knowing that it failed.
            self.assertNotEqual(self.ws.release_proposal("rockflow", run["commit"])["id"], first)
            self.assertIn("Review the release again", self.ws.publish("rockflow", run["commit"], approval=first)["detail"])

    def test_other_projects_and_uninstalled_dashboards_publish_nothing(self):
        run = self.candidate()
        self.assertNotIn("deploy", self.ws.accept("rockflow", run["id"], run["commit"]))
        self.assertIsNone(self.ws.deployment("rockflow", run["commit"]))
        self.assertEqual(launcher.read(self.home)["current"]["commit"], self.first)


PAGE = """import streamlit as st
def main():
    st.title("The fictional dashboard")
    st.button("rockflow", key="all-project-rockflow")
"""


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "Streamlit is not installed")
class StreamlitStartup(Release):
    """The real startup check: a real Streamlit server, one real page session, and the receipt of its process."""

    def imported(self, page=PAGE):
        commit = self.app(page)
        self.install(commit, check=None)
        return commit

    def test_the_new_process_reports_the_files_it_loaded(self):
        commit = self.imported()
        checked = launcher.read(self.home)["checked"]
        import streamlit
        self.assertEqual((checked["commit"], checked["tree"], checked["executable"], checked["streamlit"]),
                         (commit, self.tree(commit), sys.executable, streamlit.__version__))
        self.assertNotEqual(checked["process"][0], os.getpid())
        self.assertEqual(checked["projects"], ["rockflow"])
        self.assertEqual(sorted(path.name for path in self.home.iterdir() if path.name.startswith(".check")), [])

    def test_a_page_that_raises_shows_nothing_or_ends_its_process_is_refused(self):
        for page, said in ((PAGE + "    raise RuntimeError('half a page')\n", "RuntimeError: half a page"),
                           (PAGE.replace("all-project-rockflow", "something-else"),
                            "does not offer the registered project rockflow"),
                           (PAGE + "    import os; os._exit(3)\n", "The new release's page"),
                           ("def main(:\n", "SyntaxError")):
            with self.subTest(said=said):
                with self.assertRaisesRegex(Stop, said):
                    self.imported(page)
                self.assertFalse((self.home / "release.json").exists())


if __name__ == "__main__":
    unittest.main()
