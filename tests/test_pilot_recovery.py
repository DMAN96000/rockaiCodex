"""Interrupt registration in a real process on either side of the atomic settings write."""
import os
import signal
from pathlib import Path
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

from rockflow.core import Stop
from rockflow.git import GitRepo
from test_regression_setup_repair import APP, MODULE, NEW, RepairFixture


WORKER = """
import sys
from pathlib import Path
from unittest.mock import patch
from rockflow.configure import write_json
from rockflow.regression_setup import RegressionSetup
from rockflow.workspace import Workspace
home, project, key, commit, when = sys.argv[1:]
service = RegressionSetup(Workspace(Path(home)), project)
def pause(*a, **kw):
    if when == 'after':
        write_json(*a, **kw)
    print('at-write', flush=True)
    sys.stdin.readline()
    if when == 'before':
        write_json(*a, **kw)
with patch('rockflow.regression_setup.write_json', pause):
    service.act(key, 'activate', commit)
"""


class ActivationRecovery(RepairFixture):
    def interrupt(self, when, sig=signal.SIGKILL):
        ready = self.ready()
        key, commit = ready["id"], ready["commit"]
        self.service.act(key, "accept", self.service.preview(ready)[1]["preview_id"])
        paths = [self.repo.root / self.repo.output("rev-parse", "--git-path", name + ".lock")
                 for name in ("HEAD", "index", "refs/heads/main")]
        with subprocess.Popen([sys.executable, "-c", WORKER, str(self.ws.home), APP["id"], key, commit, when],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as child:
            try:
                self.assertEqual(child.stdout.readline().strip(), "at-write")
                self.assertTrue(all(p.exists() for p in paths))
                with self.assertRaises(Stop):
                    self.service.act(key, "activate", commit)
            finally:
                child.send_signal(sig)
                child.wait(timeout=15)
        deadline = time.monotonic() + 3
        while any(p.exists() for p in paths) and time.monotonic() < deadline:
            time.sleep(.025)
        stuck = [p.name for p in paths if p.exists()]
        phase = self.service.preview(ready)[0]
        if stuck:
            with self.assertRaises(Stop) as git_error:
                self.repo.git("commit", "--allow-empty", "-m", "Synthetic interrupted checkout")
            self.fail((when, phase, stuck, str(git_error.exception)))

        self.assertEqual(phase, "accepted" if when == "before" else "active")
        self.service.act(key, "activate", commit)
        self.assertEqual(self.service.preview(ready)[0], "active")
        self.repo.git("commit", "--allow-empty", "-m", "Confirm usable synthetic checkout")

    def test_kill_before_write(self):
        self.interrupt("before")

    def test_kill_after_write(self):
        self.interrupt("after")

    def test_foreign_lock_survives_and_suppresses_active_receipt(self):
        state = self.ready()
        key, commit = state["id"], state["commit"]
        self.service.act(key, "accept", self.service.preview(state)[1]["preview_id"])
        self.service.act(key, "activate", commit)
        foreign = self.repo.root / ".git/index.lock"
        foreign.write_bytes(b"ordinary Git lock")
        with self.assertRaisesRegex(Stop, "repository owner"):
            self.service.preview(state)
        with self.assertRaisesRegex(Stop, "repository owner"):
            self.service.act(key, "activate", commit)
        self.assertEqual(foreign.read_bytes(), b"ordinary Git lock")

    def test_term_parent_before_write(self):
        self.interrupt("before", signal.SIGTERM)

    def test_hup_parent_after_write(self):
        self.interrupt("after", signal.SIGHUP)

    def test_signal_during_settings_transaction_preserves_pin_until_pipe_closes(self):
        from rockflow import activation_guard
        paths = [Path(str(path) + ".lock") for path in self.repo.activation_paths("refs/heads/main")]
        for sig in (signal.SIGTERM, signal.SIGHUP):
            with subprocess.Popen([sys.executable, "-I", activation_guard.__file__, *map(str, paths)],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE) as guardian:
                self.assertEqual(guardian.stdout.readline(), b"ready\n")
                guardian.stdin.write(b"B")
                guardian.stdin.flush()
                self.assertEqual(guardian.stdout.readline(), b"pinned\n")
                guardian.send_signal(sig)
                with self.assertRaises(Stop):
                    self.repo.git("commit", "--allow-empty", "-m", "Registration still pinned")
                guardian.stdin.close()
                self.assertEqual(guardian.wait(timeout=8), 0)
                self.repo.git("commit", "--allow-empty", "-m", "Usable after registration")

    def test_saved_settings_and_cleanup_failure_have_distinct_diagnostic(self):
        from rockflow.configure import write_json
        state = self.ready()
        self.service.act(state["id"], "accept", self.service.preview(state)[1]["preview_id"])
        index = self.repo.root / ".git/index.lock"
        def displaced_after_save(*args, **kwargs):
            write_json(*args, **kwargs)
            index.rename(index.with_suffix(".displaced"))
            index.write_bytes(b"foreign owner")
        with patch("rockflow.regression_setup.write_json", displaced_after_save):
            with self.assertRaisesRegex(Stop, "settings were saved") as failure:
                self.service.act(state["id"], "activate", state["commit"])
        self.assertIn(str(index), str(failure.exception))
        with self.assertRaisesRegex(Stop, "interrupted Accept"):
            self.service.preview(state)
        self.assertEqual(index.read_bytes(), b"foreign owner")

    def test_accepted_receipt_cannot_mask_inconsistent_index(self):
        state = self.ready()
        self.service.act(state["id"], "accept", self.service.preview(state)[1]["preview_id"])
        self.service.act(state["id"], "activate", state["commit"])
        self.repo.git("read-tree", state["base"])
        with self.assertRaisesRegex(Stop, "interrupted Accept"):
            self.service.preview(state)
        self.assertEqual(self.repo.head("main"), state["commit"])
        self.assertEqual(self.repo.output("write-tree"), self.repo.head(state["base"] + "^{tree}"))

    def test_graceful_guardian_signals_release_owned_locks(self):
        from rockflow import activation_guard
        paths = [Path(str(path) + ".lock") for path in self.repo.activation_paths("refs/heads/main")]
        for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
            with self.subTest(sig=sig), subprocess.Popen(
                    [sys.executable, "-I", activation_guard.__file__, *map(str, paths)],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as guardian:
                self.assertEqual(guardian.stdout.readline(), b"ready\n")
                guardian.send_signal(sig)
                guardian.wait(timeout=8)
                self.assertFalse([p for p in paths if p.exists()])
                self.repo.git("commit", "--allow-empty", "-m", "Usable after signal")

    def test_killed_guardian_leaves_ambiguous_locks_for_owner(self):
        from rockflow import activation_guard
        paths = [Path(str(path) + ".lock") for path in self.repo.activation_paths("refs/heads/main")]
        with subprocess.Popen([sys.executable, "-I", activation_guard.__file__, *map(str, paths)],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as guardian:
            try:
                self.assertEqual(guardian.stdout.readline(), b"ready\n")
            finally:
                guardian.kill()
                guardian.wait(timeout=15)
        markers = [list(p.iterdir()) for p in paths]
        with self.assertRaisesRegex(Stop, "repository owner"):
            with self.repo.activation_guard("refs/heads/main"):
                self.fail("Took over an ambiguous lock")
        self.assertEqual([list(p.iterdir()) for p in paths], markers)

    def test_replacement_lock_survives_guard_exit(self):
        path = self.repo.root / ".git/index.lock"
        with self.assertRaisesRegex(Stop, "repository owner"):
            with self.repo.activation_guard("refs/heads/main"):
                path.rename(path.with_suffix(".displaced"))
                path.write_bytes(b"new owner")
        self.assertEqual(path.read_bytes(), b"new owner")

    def test_regular_lock_arriving_at_final_rmdir_is_untouched(self):
        from rockflow.activation_guard import release
        directory = self.ws.home
        lock = directory / "synthetic.lock"
        lock.mkdir()
        (lock / "owner").touch()
        parent = os.open(directory, os.O_DIRECTORY)
        owner = os.open(lock, os.O_DIRECTORY)
        try:
            rmdir = os.rmdir
            def replace_at_rmdir(name, *, dir_fd):
                rmdir(name, dir_fd=dir_fd)
                lock.write_bytes(b"ordinary writer")
                rmdir(name, dir_fd=dir_fd)

            with patch("rockflow.activation_guard.os.rmdir", side_effect=replace_at_rmdir):
                with self.assertRaises(NotADirectoryError):
                    release(parent, lock.name, owner, "owner")
            self.assertEqual(lock.read_bytes(), b"ordinary writer")
        finally:
            os.close(owner)
            os.close(parent)

    def test_linked_worktree_and_shared_ref_are_distinguished(self):
        other = self.ws.home / "linked"
        self.repo.worktree(other, "synthetic-linked", self.base)
        linked = GitRepo(other)
        with linked.activation_guard("refs/heads/synthetic-linked"):
            with self.assertRaises(Stop):
                with linked.activation_guard("refs/heads/synthetic-linked"):
                    self.fail("A second activation acquired the same checkout")
            with self.assertRaises(Stop):
                linked.git("commit", "--allow-empty", "-m", "Blocked concurrent writer")
            # The shared refs directory is held by the active RockFlow guardian.
            # Ordinary Git can still advance an unrelated branch in its own checkout.
            self.repo.git("commit", "--allow-empty", "-m", "Independent checkout")
        linked.git("commit", "--allow-empty", "-m", "Linked checkout recovered")

    def test_ambiguous_directory_is_preserved_without_using_pid(self):
        path = self.repo.root / ".git/HEAD.lock"
        path.mkdir()
        marker = path / "unknown-owner"
        marker.write_text("12345")
        with self.assertRaisesRegex(Stop, "repository owner"):
            with self.repo.activation_guard("refs/heads/main"):
                self.fail("Activation acquired a foreign directory")
        self.assertEqual(marker.read_text(), "12345")
        self.assertFalse((self.repo.root / ".git/index.lock").exists())

    def test_reader_from_unrelated_directory_before_and_after(self):
        def run():
            result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s",
                                     str(self.repo.root / "tests"), "-p", Path(MODULE).name, "-v"],
                                    cwd=self.ws.home, env=dict(os.environ, PYTHONPATH=str(self.repo.root),
                                                               PYTHONDONTWRITEBYTECODE="1"),
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertIn("test_unknown_status", result.stdout)
            return result.stdout
        run()
        state = self.ready()
        self.service.act(state["id"], "accept", self.service.preview(state)[1]["preview_id"])
        run()
        self.assertEqual((self.repo.root / NEW).read_bytes(), self.data)
