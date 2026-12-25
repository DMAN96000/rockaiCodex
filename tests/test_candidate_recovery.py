"""A candidate's exact source outlives its run and its checkout.

Git and the records are real; the model is scripted and the project is fictional.
"""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from pathlib import Path
import json
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from test_early_stops import Base

from rockflow import candidates
from rockflow.__main__ import main
from rockflow.core import Record, Stop, load, save
from rockflow.demo import REQUEST


class Case(Base):
    def command(self, *argv):
        out = StringIO()
        with redirect_stdout(out):
            code = main(["--config", str(self.directory / "config.json"), "candidate", *argv])
        return code, out.getvalue()

    def run_directory(self, state):
        return self.config.storage / "runs" / state["id"]

    def ready(self):
        state = self.engine()[0].change(REQUEST)
        self.assertEqual(state["status"], "ready", state.get("error"))
        return state

    def blocked(self):
        """A candidate the reviewer blocks: before it is ready, only its checkout's index used to name its tree."""
        def block(role, context):
            if role == "review":
                return dict(verdict="block", summary="Not yet.", findings=[
                    dict(path="records.py", issue="An example finding.")])

        state = self.engine(block)[0].change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertTrue(state["checkpoint"])
        return state

    def lose_checkout(self, state):
        """What a stopped run leaves after its directory is cleaned up and Git collects what nothing names."""
        shutil.rmtree(state["checkout"])
        self.repo.git("worktree", "prune")
        self.collect()

    def collect(self):
        self.repo.git("reflog", "expire", "--expire=now", "--all")
        self.repo.git("gc", "-q", "--prune=now")

    def refs(self):
        return self.repo.output("for-each-ref", "refs/heads", "refs/tags", "refs/remotes")

    def assertExact(self, content, state, tree):
        """Applied to the base with plain Git, the patch gives exactly the recorded tree."""
        with tempfile.TemporaryDirectory() as temp:
            env = {"GIT_INDEX_FILE": str(Path(temp) / "index")}
            self.repo.git("read-tree", state["base"], env=env)
            self.repo.git("apply", "--cached", env=env, data=content)
            self.assertEqual(self.repo.output("write-tree", env=env), tree)


class Kept(Case):
    def test_a_stopped_candidate_survives_the_loss_of_its_checkout_and_a_collection(self):
        state = self.blocked()
        tree = state["checkpoint"]
        self.lose_checkout(state)
        engine, _ = self.engine()
        content = engine.candidate_patch_bytes(state["id"])
        self.assertExact(content, state, tree)
        kept = load(self.run_directory(state) / "candidate.json")
        self.assertEqual(kept["patch_sha256"], sha256(content).hexdigest())
        self.assertEqual((kept["run"], kept["base"], kept["tree"], kept["project_identity"]),
                         (state["id"], state["base"], tree, engine.identity))
        self.assertEqual(self.repo.head(kept["ref"] + "^{tree}"), tree)
        self.assertTrue(kept["paths"] and kept["created"] and kept["configuration"]["policy"])

    def test_the_kept_record_holds_source_and_no_evidence(self):
        state = self.ready()
        kept = load(self.run_directory(state) / "candidate.json")
        self.assertFalse({"checks_passed", "review", "approval", "approved_test_tree", "status", "acceptance"} & set(kept))

    def test_keeping_one_moves_no_branch_and_adds_no_tag(self):
        before = self.refs()
        state = self.blocked()
        added = set(self.refs().splitlines()) - set(before.splitlines())
        self.assertEqual([row.split()[-1] for row in added], ["refs/heads/" + state["branch"]])
        self.assertEqual(self.repo.head(state["branch"]), state["base"])

    def test_the_patch_alone_rebuilds_it_and_a_changed_patch_never_does(self):
        state = self.blocked()
        directory, tree = self.run_directory(state), state["checkpoint"]
        self.repo.git("update-ref", "-d", candidates.REFS + state["id"])
        self.lose_checkout(state)
        self.assertIsNone(candidates.verify(self.repo, tree + "^{tree}"))
        found = candidates.restore(self.repo, directory, state)
        self.assertEqual((found["tree"], candidates.verify(self.repo, tree + "^{tree}")), (tree, tree))
        self.collect()
        path = directory / "candidate.patch"
        path.write_bytes(path.read_bytes().replace(b"\n+", b"\n+ ", 1))
        with self.assertRaisesRegex(Stop, "does not match its digest"):
            candidates.restore(self.repo, directory, state)
        with self.assertRaisesRegex(Stop, "cannot be recovered"):
            self.engine()[0].candidate_patch_bytes(state["id"])

    def test_keeping_the_same_candidate_again_repairs_its_patch_and_changes_nothing_else(self):
        state = self.blocked()
        directory = self.run_directory(state)
        record = Record(directory, load(directory / "run.json"))
        before, content = load(directory / candidates.RECORD), (directory / candidates.PATCH).read_bytes()
        self.assertEqual(candidates.keep(record, self.repo, state["checkpoint"]), before)
        (directory / candidates.PATCH).write_bytes(b"damaged")
        again = candidates.keep(record, self.repo, state["checkpoint"])
        self.assertEqual((again["tree"], (directory / candidates.PATCH).read_bytes()), (before["tree"], content))
        events = [json.loads(line) for line in (directory / "events.jsonl").read_text().splitlines()]
        self.assertEqual([event for event in events if event["stage"] == "candidate_not_kept"], [])

    def test_a_patch_and_digest_changed_together_are_refused_by_the_recorded_tree(self):
        state = self.blocked()
        directory = self.run_directory(state)
        self.repo.git("update-ref", "-d", candidates.REFS + state["id"])
        self.lose_checkout(state)
        content = b"\n+#".join((directory / "candidate.patch").read_bytes().rsplit(b"\n+", 1))
        (directory / "candidate.patch").write_bytes(content)
        save(directory / "candidate.json", dict(load(directory / "candidate.json"), patch_sha256=sha256(content).hexdigest()))
        with self.assertRaisesRegex(Stop, "not the recorded candidate"):
            candidates.restore(self.repo, directory, state)

    def swap(self, state):
        """Another change under the recorded digest: file and record agree with each other, not with the run."""
        directory = self.run_directory(state)
        content = (directory / candidates.PATCH).read_bytes().split(b"\n")
        at = next(n for n, line in enumerate(content) if line.startswith(b"+") and not line.startswith(b"+++"))
        content[at] += b"  # Not reviewed."
        content = b"\n".join(content)
        (directory / candidates.PATCH).write_bytes(content)
        kept = load(directory / candidates.RECORD)
        save(directory / candidates.RECORD, dict(kept, patch_sha256=sha256(content).hexdigest()))

    def test_a_swapped_patch_with_a_matching_digest_is_never_exported(self):
        state = self.blocked()
        self.swap(state)
        engine = self.engine()[0]
        self.assertExact(engine.candidate_patch_bytes(state["id"]), state, state["checkpoint"])  # Git still has it.
        self.assertIn("not the recorded candidate", " ".join(engine.candidate_report(state["id"])["source"]["problems"]))
        self.repo.git("update-ref", "-d", candidates.REFS + state["id"])
        self.lose_checkout(state)
        with self.assertRaisesRegex(Stop, "not the recorded candidate"):
            engine.candidate_patch_bytes(state["id"])
        self.assertFalse(engine.candidate_report(state["id"])["source"]["recoverable"])

    def test_binary_and_non_utf8_content_is_kept_exactly(self):
        blob = bytes(range(256)) * 8
        base = self.repo.resolve("main")
        with tempfile.TemporaryDirectory() as temp:
            env = {"GIT_INDEX_FILE": str(Path(temp) / "index")}
            self.repo.git("read-tree", base, env=env)
            for name, data in (("art/leaf.bin", blob), ("notes.txt", b"caf\xe9\r\n")):
                sha = self.repo.git("hash-object", "-w", "--stdin", data=data).decode().strip()
                self.repo.git("update-index", "--add", "--cacheinfo", f"100644,{sha},{name}", env=env)
            tree = self.repo.output("write-tree", env=env)
        self.assertExact(candidates.patch(self.repo, base, tree), {"base": base}, tree)

    def test_deletions_renames_modes_and_links_are_kept_exactly(self):
        (self.repo.root / "old name.txt").write_text("one\ntwo\nthree\n")
        (self.repo.root / "gone.txt").write_text("gone\n")
        self.repo.git("add", "-A")
        self.repo.git("-c", "user.name=Someone", "-c", "user.email=s@example.com", "commit", "-m", "Add files")
        base = self.repo.resolve("main")
        with tempfile.TemporaryDirectory() as temp:
            env = {"GIT_INDEX_FILE": str(Path(temp) / "index")}
            self.repo.git("read-tree", base, env=env)
            text = self.repo.head(base + ":old name.txt")
            link = self.repo.git("hash-object", "-w", "--stdin", data=b"new name.txt").decode().strip()
            self.repo.git("rm", "-q", "--cached", "--", "old name.txt", "gone.txt", env=env)
            for mode, sha, name in (("100755", text, "new name.txt"), ("120000", link, "link"), ("100644", text, "caf\u00e9.txt")):
                self.repo.git("update-index", "--add", "--cacheinfo", f"{mode},{sha},{name}", env=env)
            tree = self.repo.output("write-tree", env=env)
        self.assertExact(candidates.patch(self.repo, base, tree), {"base": base}, tree)

    def test_a_failure_to_keep_is_recorded_and_does_not_stop_the_run(self):
        with patch.object(candidates, "_write", side_effect=OSError("no space left")):
            state = self.ready()
        events = (self.run_directory(state) / "events.jsonl").read_text()
        self.assertIn("candidate_not_kept", events)
        self.assertIn("no space left", events)

    def test_a_run_from_before_candidates_were_kept_is_still_readable_from_git(self):
        state = self.blocked()
        directory = self.run_directory(state)
        for name in ("candidate.json", "candidate.patch"):
            (directory / name).unlink()
        self.assertExact(self.engine()[0].candidate_patch_bytes(state["id"]), state, state["checkpoint"])


class Compared(Case):
    def compare(self, state):
        return candidates.compare(self.repo, self.run_directory(state), state, self.repo.resolve("main"))

    def commit(self, path, content):
        (self.repo.root / path).write_text(content)
        self.repo.git("add", "--", path)
        subprocess.run(["git", "-C", str(self.repo.root), "-c", "user.name=Someone", "-c", "user.email=s@example.com",
                        "commit", "-qm", "Move the target"], check=True)

    def test_the_target_is_compared_and_never_touched(self):
        state = self.blocked()
        path = candidates.find(self.repo, self.run_directory(state), state)["paths"][0]
        self.assertEqual(self.compare(state)["status"], "same_base")
        self.advance_target()
        before = (self.refs(), self.repo.output("status", "--porcelain"))
        self.assertEqual(self.compare(state)["status"], "applies")
        self.assertEqual((self.refs(), self.repo.output("status", "--porcelain")), before)
        self.commit(path, "# Rewritten from the top\n")
        found = self.compare(state)
        self.assertEqual((found["status"], found["changed_in_both"]), ("conflicts", [path]))

    def test_content_the_target_already_has_is_said(self):
        state = self.blocked()
        for path in candidates.find(self.repo, self.run_directory(state), state)["paths"]:
            self.commit(path, self.repo.git("cat-file", "blob", f"{state['checkpoint']}:{path}").decode())
        self.assertEqual(self.compare(state)["status"], "contained")


class Continued(Case):
    """Continue, with unchanged settings, after the checkout and more is gone."""

    def continued(self, state):
        engine, model = self.engine()
        mode = engine.recovery_mode(state["id"])
        return mode, engine.retry(state["id"], rebase=mode == "rebase")

    def test_a_run_whose_checkout_and_branch_are_gone_can_still_be_continued(self):
        state = self.blocked()
        self.lose_checkout(state)
        self.repo.git("branch", "-D", state["branch"])
        self.collect()
        mode, fresh = self.continued(state)
        self.assertEqual(mode, "retry")
        self.assertNotIn("Git", fresh.get("error", ""))
        self.assertIn(state["checkpoint"], self.trees(fresh))

    def test_so_can_one_whose_only_copy_is_the_patch(self):
        state = self.blocked()
        self.repo.git("update-ref", "-d", candidates.REFS + state["id"])
        self.lose_checkout(state)
        self.assertIsNone(candidates.verify(self.repo, state["checkpoint"] + "^{tree}"))
        self.assertIn(state["checkpoint"], self.trees(self.continued(state)[1]))

    def test_without_its_checkout_it_still_goes_to_the_target_that_moved(self):
        """On the earlier base nothing it makes could ever be accepted."""
        state = self.blocked()
        self.lose_checkout(state)
        target = self.advance_target()
        mode, fresh = self.continued(state)
        self.assertEqual((mode, fresh["base"]), ("rebase", target))
        self.assertTrue(fresh["rebased_from"]["carried"])

    def trees(self, state):
        """The candidates the new run really held, staged in its own checkout."""
        events = map(json.loads, (self.run_directory(state) / "events.jsonl").read_text().splitlines())
        return [event["tree"] for event in events if event["stage"] == "candidate_kept"]


class CommandLine(Case):
    def test_list_and_export(self):
        state = self.blocked()
        self.lose_checkout(state)
        code, text = self.command("list")
        self.assertEqual(code, 0)
        self.assertIn(state["id"], text)
        target = self.directory / "kept.patch"
        self.assertEqual(self.command("export", state["id"], "--output", str(target))[0], 0)
        self.assertExact(target.read_bytes(), state, state["checkpoint"])

    def test_a_candidate_without_its_run_record_is_still_listed_and_exported(self):
        state = self.blocked()
        shutil.rmtree(self.run_directory(state))
        self.repo.git("worktree", "prune")
        self.collect()
        text = self.command("list")[1]
        self.assertIn(state["id"], text)
        self.assertIn("no record", text)
        self.assertExact(self.engine()[0].candidate_patch_bytes(state["id"]), state, state["checkpoint"])
        with self.assertRaisesRegex(Stop, "Unknown run"):
            self.engine()[0].candidate_patch_bytes("20260101-000000-0000000000")


if __name__ == "__main__":
    unittest.main()
