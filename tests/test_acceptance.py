"""Recorded acceptance and the read-only acceptance check, on real Git checkouts.

Model decisions are scripted. Git, unittest checks and the fast-forward are real.
"""
import contextlib
import fcntl
import io
import json
from pathlib import Path
import sys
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
        self.cli("talk", "Correct the boundary")
        turn = load(self.session / load(self.session / "current.json")["turn"] / "run.json")
        self.key = turn["run"]
        self.record = Path(load(self.config)["storage"]) / "runs" / self.key / "run.json"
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
