"""Recorded acceptance and the read-only acceptance check, on real Git checkouts.

Model decisions are scripted. Git, unittest checks and the fast-forward are real.
"""
import contextlib
import fcntl
import io
import os
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import threading
import tempfile
import unittest
from unittest.mock import patch

from rockflow.__main__ import main
from rockflow.conversation import project
from rockflow.core import Stop, load, save
from rockflow.git import GitRepo

TEST = ("import unittest\nfrom rules import rejected\n\n\nclass Boundary(unittest.TestCase):\n"
        "    def test_zero(self):\n        self.assertFalse(rejected(0))\n")


class FixModel:
    label = "scripted fixer"

    def complete(self, role, system, ctx):
        if role == "intake":
            return {"action": "change", "target": ctx["selected_name"]}
        if role in ("plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": [{"path": "rules.py"}]}}
        if role == "plan":
            return dict(summary="Accept zero", steps=["Move the boundary."], paths=["rules.py", "test_rules.py"], checks=[])
        if role == "implement":
            return dict(summary="Accept zero", edits=[dict(path="rules.py", old="value < 1", new="value < 0"),
                                                      dict(path="test_rules.py", old="", new=TEST)])
        if role == "review":
            return dict(verdict="pass", summary="The boundary and its test match the request.", findings=[])
        raise AssertionError(role)


@unittest.skipUnless(sys.platform != "win32", "uses POSIX advisory locks to hold the run lock")
class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        app = self.root / "app"
        app.mkdir()
        self.repo = GitRepo(app)
        self.repo.init("main")
        self.repo.git("config", "user.name", "test")
        self.repo.git("config", "user.email", "test@example.invalid")
        (app / "rules.py").write_text("def rejected(value):\n    return value < 1\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Starting boundary")
        self.original = self.repo.head("main")
        self.config = self.root / "project.json"
        self.session = self.root / "conversation"
        adapter = self.root / "adapter.json"
        save(adapter, {"adapter": "scripted:fix"})
        self.cli("register", str(app), "--model-config", str(adapter), "--python", sys.executable)
        mock = patch("rockflow.conversation.load_model", return_value=FixModel())
        mock.start()
        self.addCleanup(mock.stop)
        self.cli("talk", "Correct the boundary", code=2)
        turn = load(self.session / load(self.session / "current.json")["turn"] / "run.json")
        self.key = turn["run"]
        self.record = Path(load(self.config)["storage"]) / "runs" / self.key / "run.json"
        pending = load(self.record)
        self.assertEqual((Path(pending["checkout"]) / "test_rules.py").read_text(), TEST)
        self.cli("talk", f"Run reviewed tests {self.key} {pending['test_review_tree']}", code=2)
        observed = load(self.record)
        self.assertEqual(observed["proof_of_fix"]["observed_examples"][0]["input"], "bool(rejected(0))")
        self.cli("talk", f"Use example 1 {observed['example_review']['binding']}")
        self.ready = load(self.record)
        self.assertEqual(self.ready["status"], "ready")
        self.engine = project(self.config)

    def cli(self, *args, code=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            result = main(["--config", str(self.config), "--session", str(self.session), *args])
        self.assertEqual(result, code, out.getvalue())
        return out.getvalue()

    def snapshot(self):
        index = self.repo.root / ".git" / "index"
        return (self.repo.output("for-each-ref"), self.repo.output("symbolic-ref", "HEAD"),
                self.repo.output("status", "--porcelain", "--untracked-files=all"),
                index.read_bytes(), index.stat().st_mtime_ns, self.record.read_bytes(),
                (self.record.parent / "events.jsonl").read_bytes(),
                sorted(p.name for p in self.repo.root.iterdir()))

    def test_ready_candidate_is_eligible_and_the_check_changes_nothing(self):
        before = self.snapshot()
        report = self.engine.acceptance_status(self.key)
        self.assertEqual(self.snapshot(), before)
        self.assertTrue(report["eligible"])
        self.assertEqual((report["state"], report["blockers"]), ("ready", []))
        self.assertEqual(report["commit"], self.ready["commit"])
        self.assertEqual((report["target"], report["target_head"]), ("main", self.original))
        self.assertEqual(report["checked_out"], "refs/heads/main")
        self.assertEqual(report["permitted_bases"], [self.original])
        self.assertIsNone(report["acceptance"])

    def test_accept_records_the_acceptance_and_keeps_cli_output(self):
        sha = self.ready["commit"]
        output = self.cli("accept", "--commit", sha)
        self.assertTrue(output.startswith(f"refs/heads/main {self.original} -> {sha}\n"))
        self.assertTrue(output.rstrip().endswith(f"Accepted {sha}"))
        self.assertEqual(self.repo.head("main"), sha)
        state = load(self.record)
        self.assertEqual(state["status"], "ready")  # Readers that require a ready candidate are unaffected.
        acceptance = state["acceptance"]
        self.assertEqual({k: acceptance[k] for k in ("status", "commit", "branch", "previous", "method")},
                         {"status": "accepted", "commit": sha, "branch": "refs/heads/main",
                          "previous": self.original, "method": "fast-forward"})
        self.assertRegex(acceptance["time"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\+00:00$")
        self.assertNotIn("actor", acceptance)  # The CLI has no established identity to record.
        last = json.loads((self.record.parent / "events.jsonl").read_text().splitlines()[-1])
        self.assertEqual((last["stage"], last["commit"]), ("accepted", sha))
        self.assertEqual(self.engine.acceptance_status(self.key)["state"], "accepted")
        recorded = self.record.read_bytes()
        self.assertIn("Already accepted", self.cli("accept", "--commit", sha))
        self.assertEqual(self.record.read_bytes(), recorded)

    def test_confirm_rechecks_ref_candidate_eligibility_and_divergent_head(self):
        sha = self.ready["commit"]
        preview = self.engine.acceptance_status(self.key, include_diff=True)

        def refused():
            before = self.snapshot()
            with self.assertRaises(Stop):
                self.engine.accept(self.key, sha, preview_id=preview["preview_id"])
            self.assertEqual(self.snapshot(), before)

        self.repo.git("checkout", "-b", "other")
        refused()  # Same head, different checked-out ref.
        self.repo.git("checkout", "main")
        save(self.record, dict(self.ready, commit=self.original, candidate_tree=self.repo.head("HEAD^{tree}")))
        refused()
        save(self.record, self.ready)
        local = self.repo.root / "local.txt"
        local.write_text("operator work")
        refused()
        self.repo.git("add", "local.txt")
        self.repo.git("commit", "-m", "Independent commit")
        refused()

    def test_duplicate_confirmation_and_rollback_preserve_the_first_acceptance(self):
        sha = self.ready["commit"]
        preview_id = self.engine.acceptance_status(self.key, include_diff=True)["preview_id"]
        self.engine.accept(self.key, sha, preview_id=preview_id)
        saved = self.record.read_bytes(), (self.record.parent / "events.jsonl").read_bytes()
        for head, present in (("accepted", True), ("advanced", True), ("rolled back", False), ("missing ref", None)):
            with self.subTest(head=head):
                if head == "advanced":
                    self.repo.git("commit", "--allow-empty", "-m", "Next commit")
                elif head == "rolled back":
                    self.repo.git("reset", "--hard", self.original)
                elif head == "missing ref":
                    self.repo.git("checkout", "-b", "elsewhere")
                    self.repo.git("branch", "-D", "main")
                before = self.snapshot()
                report = self.engine.acceptance_status(self.key, include_diff=True)
                self.assertIs(report["contains_candidate"], present)
                self.assertFalse(report["eligible"])
                self.assertNotIn("preview_id", report)
                with self.assertRaises(Stop):
                    self.engine.accept(self.key, sha, preview_id=preview_id)
                self.assertEqual(self.snapshot(), before)
                self.assertEqual((self.record.read_bytes(), (self.record.parent / "events.jsonl").read_bytes()), saved)
        events = [json.loads(line) for line in saved[1].splitlines()]
        self.assertEqual(sum(e["stage"] == "accepted" for e in events), 1)

    def test_switch_to_same_sha_on_another_branch_at_write_is_refused(self):
        sha = self.ready["commit"]
        token = self.engine.acceptance_status(self.key, include_diff=True)["preview_id"]
        original = GitRepo.locked_checkout
        snapshots = []

        def switch_before_lock(repo, ref):
            repo.git("checkout", "-b", "other")
            snapshots.append(self.snapshot())
            return original(repo, ref)

        with patch.object(GitRepo, "locked_checkout", switch_before_lock), self.assertRaisesRegex(Stop, "changed"):
            self.engine.accept(self.key, sha, preview_id=token)
        self.assertEqual(self.snapshot(), snapshots[0])
        self.assertEqual(self.repo.head("other"), self.original)
        self.assertEqual(self.repo.head("main"), self.original)

    def test_ref_moves_at_the_actual_cas_leave_checkout_and_acceptance_untouched(self):
        sha = self.ready["commit"]
        token = self.engine.acceptance_status(self.key, include_diff=True)["preview_id"]
        other = self.root / "other-worktree"
        self.repo.git("worktree", "add", "--detach", str(other), self.original)
        # Equal trees let the competing writer change the head without dirtying the original checkout.
        sibling = self.repo.output("commit-tree", "HEAD^{tree}", "-p", self.original, "-m", "Independent move")
        before = self.snapshot()
        old_file = (self.repo.root / "rules.py").read_bytes()
        for moved in (sibling, sha):
            with self.subTest(moved=moved):
                native = GitRepo.git
                attempts = []

                def race(repo, *args, **kwargs):
                    if args[0] == "update-ref" and args[-3:] == ("refs/heads/main", sha, self.original):
                        attempts.append(args)
                        self.assertEqual((repo.root / "rules.py").read_bytes(), old_file)
                        self.assertFalse((repo.root / "test_rules.py").exists())
                        self.assertEqual((repo.root / ".git" / "index").read_bytes(), before[3])
                        native(repo, "update-ref", "-m", "external move", "refs/heads/main", moved, self.original, cwd=other)
                    return native(repo, *args, **kwargs)

                with patch.object(GitRepo, "git", race), self.assertRaises(Stop):
                    self.engine.accept(self.key, sha, preview_id=token)
                self.assertEqual(len(attempts), 1)
                self.assertEqual(self.repo.head("main"), moved)
                self.assertEqual(self.repo.output("reflog", "-1", "--format=%gs", "main"), "external move")
                self.assertEqual(self.snapshot()[3:], before[3:])
                self.assertEqual((self.repo.root / "rules.py").read_bytes(), old_file)
                self.repo.git("update-ref", "refs/heads/main", self.original, moved, cwd=other)
                self.assertEqual(self.snapshot(), before)

    def test_concurrent_confirms_record_only_the_winner(self):
        sha = self.ready["commit"]
        token = self.engine.acceptance_status(self.key, include_diff=True)["preview_id"]
        other_engine = project(self.config, model=True)
        pending = other_engine.change("Correct the boundary")
        other = other_engine.resume(pending["id"], f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
        other = other_engine.resume(other["id"], "Use example 1 " + other["example_review"]["binding"])
        self.assertEqual(other["status"], "ready")
        other_token = other_engine.acceptance_status(other["id"], include_diff=True)["preview_id"]
        self.repo.git("branch", "other")
        entered, release = threading.Event(), threading.Event()
        install = GitRepo.fast_forward_checkout

        def pause(repo, *args):
            entered.set()
            self.assertTrue(release.wait(15))
            return install(repo, *args)

        with patch.object(GitRepo, "fast_forward_checkout", pause), ThreadPoolExecutor(max_workers=1) as pool:
            winner = pool.submit(self.engine.accept, self.key, sha, preview_id=token)
            try:
                self.assertTrue(entered.wait(15))
                # Independent processes share neither the Engine nor Python's in-memory state.
                for key, commit, binding, reason in ((self.key, sha, token, "Already active"),
                                                     (other["id"], other["commit"], other_token, "busy")):
                    code = ("from pathlib import Path\nimport sys\nfrom rockflow.conversation import project\n"
                            "from rockflow.core import Stop\ntry:\n"
                            "    project(Path(sys.argv[1])).accept(sys.argv[2], sys.argv[3], preview_id=sys.argv[4])\n"
                            "except Stop as exc:\n    sys.exit(str(exc))")
                    loser = subprocess.run([sys.executable, "-c", code, str(self.config), key, commit, binding],
                                           cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=10)
                    self.assertEqual(loser.returncode, 1)
                    self.assertIn(reason, loser.stderr)
                with self.assertRaises(Stop):
                    self.repo.git("symbolic-ref", "HEAD", "refs/heads/other")
                self.assertEqual(self.repo.head("main"), self.original)
            finally:
                release.set()
            winner.result(timeout=15)
        self.assertEqual(self.repo.head("main"), sha)
        self.assertEqual(self.repo.head("other"), self.original)
        self.assertEqual(self.repo.output("status", "--porcelain"), "")
        stages = [json.loads(line)["stage"] for line in (self.record.parent / "events.jsonl").read_text().splitlines()]
        self.assertEqual(stages.count("accepted"), 1)
        self.assertNotIn("acceptance", other_engine.status(other["id"]))

    def test_checkout_publication_failure_restores_files_index_and_refs(self):
        sha = self.ready["commit"]
        token = self.engine.acceptance_status(self.key, include_diff=True)["preview_id"]
        before = self.snapshot()
        file = self.repo.root / "rules.py"
        saved = file.read_bytes(), file.stat().st_mtime_ns
        replace = os.replace

        def fail_index(src, dest):
            if Path(dest) == self.repo.root / ".git" / "index":
                self.assertNotEqual(file.read_bytes(), saved[0])  # The checkout was already populated.
                raise OSError("injected index publication failure")
            return replace(src, dest)

        with patch("rockflow.git.os.replace", fail_index), self.assertRaisesRegex(OSError, "publication failure"):
            self.engine.accept(self.key, sha, preview_id=token)
        self.assertEqual((file.read_bytes(), file.stat().st_mtime_ns), saved)
        self.assertEqual(self.snapshot(), before)

    def test_late_ignored_file_survives_and_failed_checkout_records_nothing(self):
        sha = self.ready["commit"]
        token = self.engine.acceptance_status(self.key, include_diff=True)["preview_id"]
        ignored = self.repo.root / "test_rules.py"
        (self.repo.root / ".git/info/exclude").write_text("test_rules.py\n")
        before = self.snapshot()
        native = GitRepo.git

        def collision(repo, *args, **kwargs):
            result = native(repo, *args, **kwargs)
            if args[0] == "update-ref" and args[-3:] == ("refs/heads/main", sha, self.original):
                ignored.write_text("operator content")
            return result

        with patch.object(GitRepo, "git", collision), self.assertRaises(FileExistsError):
            self.engine.accept(self.key, sha, preview_id=token)
        self.assertEqual(ignored.read_text(), "operator content")
        self.assertEqual(self.snapshot()[:-1], before[:-1])
        self.assertEqual(self.repo.head("main"), self.original)

    def test_packed_branch_in_linked_checkout_keeps_both_worktrees_consistent(self):
        sha = self.ready["commit"]
        self.repo.git("checkout", "-b", "other")
        linked = GitRepo(self.root / "linked")
        self.repo.git("worktree", "add", str(linked.root), "main")
        self.repo.git("pack-refs", "--all")
        with patch.object(self.engine, "repository", return_value=linked):
            token = self.engine.acceptance_status(self.key, include_diff=True)["preview_id"]
            self.engine.accept(self.key, sha, preview_id=token)
        self.assertEqual(linked.head("HEAD"), sha)
        self.assertEqual(linked.output("reflog", "-1", "--format=%gs", "HEAD"), "RockFlow accept: fast-forward")
        self.assertEqual(linked.output("status", "--porcelain"), "")
        self.assertEqual(self.repo.head("HEAD"), self.original)
        self.assertEqual(self.repo.output("status", "--porcelain"), "")
        self.assertFalse((self.repo.root / "test_rules.py").exists())

    def test_recovery_preserves_an_ignored_replacement_and_a_concurrent_tracked_edit(self):
        sha = self.ready["commit"]
        token = self.engine.acceptance_status(self.key, include_diff=True)["preview_id"]
        tracked = self.repo.root / "rules.py"
        ignored = self.repo.root / "test_rules.py"
        (self.repo.root / ".git/info/exclude").write_text("test_rules.py\n")
        original = tracked.read_bytes()
        replace = os.replace

        def fail_index(src, dest):
            if Path(dest) == self.repo.root / ".git/index":
                tracked.write_text("concurrent tracked edit")
                ignored.unlink()
                ignored.write_text("ignored replacement")
                raise OSError("injected publication failure")
            return replace(src, dest)

        with patch("rockflow.git.os.replace", fail_index), self.assertRaisesRegex(Stop, "original contents are saved"):
            self.engine.accept(self.key, sha, preview_id=token)
        self.assertEqual(tracked.read_text(), "concurrent tracked edit")
        self.assertEqual(ignored.read_text(), "ignored replacement")
        self.assertEqual(self.repo.head("main"), self.original)
        self.assertNotIn("acceptance", load(self.record))
        self.assertEqual([p.read_bytes() for p in (self.repo.root / ".git").glob("accept-recovery-*/original")], [original])

    def test_sparse_checkout_keeps_excluded_candidate_file_out_of_worktree(self):
        self.repo.git("config", "core.sparseCheckout", "true")
        (self.repo.root / ".git/info/sparse-checkout").write_text("/*\n!/test_rules.py\n")
        self.repo.git("read-tree", "-m", "-u", "HEAD")
        token = self.engine.acceptance_status(self.key, include_diff=True)["preview_id"]
        self.engine.accept(self.key, self.ready["commit"], preview_id=token)
        self.assertEqual(self.repo.output("ls-files", "-t", "--", "test_rules.py"), "S test_rules.py")
        self.assertFalse((self.repo.root / "test_rules.py").exists())
        self.assertEqual(self.repo.output("status", "--porcelain"), "")

    def test_failed_publication_never_rewinds_an_independent_ref_update(self):
        sha = self.ready["commit"]
        token = self.engine.acceptance_status(self.key, include_diff=True)["preview_id"]
        other = self.root / "peer"
        self.repo.git("worktree", "add", "--detach", str(other), self.original)
        reverted = self.repo.output("commit-tree", self.original + "^{tree}", "-p", sha, "-m", "Independent revert")
        before = self.snapshot()
        replace = os.replace

        def fail_index(src, dest):
            if Path(dest) == self.repo.root / ".git/index":
                self.repo.git("update-ref", "refs/heads/main", reverted, sha, cwd=other)
                raise OSError("injected index publication failure")
            return replace(src, dest)

        with patch("rockflow.git.os.replace", fail_index), self.assertRaises(Stop):
            self.engine.accept(self.key, sha, preview_id=token)
        self.assertEqual(self.repo.head("main"), reverted)
        self.assertEqual(self.snapshot()[1:], before[1:])

    def test_non_fast_forward_fails_even_with_a_matching_tree_and_permitted_base(self):
        orphan = self.repo.output("commit-tree", self.ready["candidate_tree"], "-m", "Unrelated candidate")
        save(self.record, dict(self.ready, commit=orphan))
        before = self.snapshot()
        with self.assertRaises(Stop):
            self.engine.accept(self.key, orphan)
        self.assertEqual(self.snapshot(), before)

    def test_binary_summary_is_not_a_complete_confirmation_preview(self):
        sha = self.ready["commit"]
        preview = self.engine.acceptance_status(self.key, include_diff=True)
        (self.repo.root / ".git" / "info" / "attributes").write_text("*.py -diff\n")
        before = self.snapshot()
        unavailable = self.engine.acceptance_status(self.key, include_diff=True)
        self.assertEqual(unavailable["state"], "preview_unavailable")
        self.assertNotIn("preview_id", unavailable)
        with self.assertRaises(Stop):
            self.engine.accept(self.key, sha, preview_id=preview["preview_id"])
        self.assertEqual(self.snapshot(), before)

    def test_actor_is_recorded_only_when_supplied(self):
        with self.assertRaisesRegex(Stop, "Actor"):
            self.engine.accept(self.key, self.ready["commit"], actor="  ")
        self.assertEqual(self.repo.head("main"), self.original)
        self.engine.accept(self.key, self.ready["commit"], actor="dana@example.invalid")
        self.assertEqual(load(self.record)["acceptance"]["actor"], "dana@example.invalid")

    def test_target_moved_is_reported_and_accept_refuses_without_recording(self):
        (self.repo.root / "notes.txt").write_text("unrelated")
        self.repo.git("add", "notes.txt")
        self.repo.git("commit", "-m", "Unrelated advance")
        advanced = self.repo.head("main")
        report = self.engine.acceptance_status(self.key)
        self.assertFalse(report["eligible"])
        self.assertEqual(report["state"], "target_moved")
        self.assertEqual(report["target_head"], advanced)
        self.assertIn("diverged", report["reason"])
        self.assertIn("diverged", self.cli("accept", "--commit", self.ready["commit"], code=1))
        self.assertEqual(self.repo.head("main"), advanced)
        self.assertNotIn("acceptance", load(self.record))

    def test_dirty_checkout_and_unfinished_git_operation_block_acceptance(self):
        (self.repo.root / "scratch.txt").write_text("local")
        report = self.engine.acceptance_status(self.key)
        self.assertEqual(report["state"], "dirty_checkout")
        self.assertIn("diff --git", self.cli("accept"))  # The preview stays available.
        self.assertIn("unrelated changes", self.cli("accept", "--commit", self.ready["commit"], code=1))
        (self.repo.root / "scratch.txt").unlink()
        marker = self.repo.root / ".git" / "MERGE_HEAD"
        marker.write_text(self.original + "\n")
        self.assertEqual(self.engine.acceptance_status(self.key)["state"], "operation_in_progress")
        self.assertIn("in-progress Git operation", self.cli("accept", "--commit", self.ready["commit"], code=1))
        marker.unlink()
        self.assertTrue(self.engine.acceptance_status(self.key)["eligible"])
        self.assertEqual(self.repo.head("main"), self.original)
        self.assertNotIn("acceptance", load(self.record))

    def test_every_blocker_is_reported_at_once(self):
        (self.repo.root / "scratch.txt").write_text("local")
        (self.repo.root / ".git" / "MERGE_HEAD").write_text(self.original + "\n")
        codes = [item["code"] for item in self.engine.acceptance_status(self.key)["blockers"]]
        self.assertEqual(codes, ["dirty_checkout", "operation_in_progress"])

    def test_wrong_branch_changed_candidate_and_unready_run_are_blocked(self):
        self.repo.git("checkout", "-q", "-b", "elsewhere")
        report = self.engine.acceptance_status(self.key)
        self.assertEqual((report["state"], report["checked_out"]), ("wrong_branch", "refs/heads/elsewhere"))
        self.assertIn("configured local destination branch", self.cli("accept", "--commit", self.ready["commit"], code=1))
        self.repo.git("checkout", "-q", "main")
        tampered = dict(self.ready, candidate_tree="0" * 40)
        save(self.record, tampered)
        self.assertEqual(self.engine.acceptance_status(self.key)["state"], "candidate_changed")
        self.assertIn("no longer matches", self.cli("accept", "--commit", self.ready["commit"], code=1))
        save(self.record, dict(self.ready, status="blocked"))
        self.assertEqual(self.engine.acceptance_status(self.key)["state"], "not_ready")
        self.assertEqual(self.repo.head("main"), self.original)

    def test_accept_refuses_while_another_process_holds_the_run(self):
        with (self.record.parent / "run.lock").open("a+b") as held:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.assertTrue(self.engine.acceptance_status(self.key)["eligible"])  # Reading needs no lock.
            with self.assertRaisesRegex(Stop, "Already active"):
                self.engine.accept(self.key, self.ready["commit"])
        self.assertEqual(self.repo.head("main"), self.original)
        self.assertNotIn("acceptance", load(self.record))

    def test_record_from_before_these_additions_still_previews_and_accepts(self):
        legacy = {key: value for key, value in self.ready.items() if key not in ("acceptance", "model_selection")}
        legacy["proof_of_fix"] = {k: v for k, v in legacy["proof_of_fix"].items() if k != "reason_code"}
        save(self.record, legacy)
        self.assertIn("diff --git", self.cli("accept"))
        self.cli("accept", "--commit", self.ready["commit"])
        self.assertEqual(load(self.record)["acceptance"]["commit"], self.ready["commit"])


if __name__ == "__main__":
    unittest.main()
