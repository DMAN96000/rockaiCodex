"""A changed setting ends what was said about a candidate, never the candidate itself.

A new verification cycle is explicit, starts from the exact source and carries over no result, review or approval. Git,
checks and records are real; the model is scripted and the projects are fictional.
"""
from dataclasses import replace
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from fixture_review import approve_scripted_candidates
from test_candidate_recovery import Case

from example.dashboard import fixture, scripted
from rockflow import candidates, configure
from rockflow.core import Stop, load, save
from rockflow.engine import Engine
from rockflow.git import GitRepo
from rockflow.workspace import Workspace


class Revalidated(Case):
    def changed(self, **changes):
        """The same project with its mandatory check configured differently."""
        checks = (replace(self.config.checks[0], **changes),) + self.config.checks[1:]
        return replace(self.config, checks=checks)

    def test_the_command_line_shows_what_still_counts_and_starts_the_new_verification(self):
        state = self.blocked()
        self.lose_checkout(state)
        text = self.command("show", state["id"])[1]
        self.assertIn("Implementation: preserved", text)
        self.assertIn("Independent review: blocked, valid", text)
        ready = self.ready()
        path = self.directory / "config.json"
        raw = load(path)
        raw["checks"][0]["timeout"] = 77
        save(path, raw)
        text = self.command("show", ready["id"])[1]
        self.assertIn("Independent review: passed, no longer valid", text)
        self.assertIn("changed its time limit", text)
        code, text = self.command("revalidate", ready["id"])
        self.assertEqual(code, 0, text)
        self.assertEqual(self.repo.head("main"), ready["base"])

    def test_a_changed_check_keeps_the_source_and_none_of_the_evidence(self):
        state = self.ready()
        before = (self.run_directory(state) / "run.json").read_bytes()
        engine, _ = self.engine(config=self.changed(timeout=77))
        with self.assertRaises(Stop):  # The earlier review and results cannot authorize acceptance.
            engine.accept(state["id"], state["commit"])
        report = engine.candidate_report(state["id"])
        self.assertTrue(report["source"]["recoverable"])
        self.assertEqual({row["kind"]: row["counts"] for row in report["evidence"]},
                         {"verification": "no longer valid", "review": "no longer valid", "approval": "no longer valid",
                          "acceptance": "no longer valid"})
        self.assertEqual(report["changed_checks"], [f"{self.config.checks[0].name} changed its time limit"])

        again, model = self.engine(config=self.changed(timeout=77))
        fresh = again.revalidate(state["id"])
        self.assertEqual(fresh["status"], "ready", fresh.get("error"))
        self.assertNotEqual(fresh["id"], state["id"])
        self.assertEqual(fresh["candidate_tree"], state["candidate_tree"])  # The same source, byte for byte.
        self.assertNotIn("implement", model.calls)
        self.assertNotIn("plan", model.calls)
        self.assertIn("review", model.calls)  # Reviewed again, independently.
        self.assertEqual({row["timeout"] for row in fresh["attempts"][-1]["checks"] if row["name"] == self.config.checks[0].name},
                         {77})
        self.assertEqual((self.run_directory(state) / "run.json").read_bytes(), before)
        self.assertEqual(self.repo.head("main"), state["base"])  # Nothing was accepted by it.

    def test_the_new_command_decides(self):
        """The check now fails, so the source that passed the earlier command is not ready under this one."""
        state = self.ready()
        check = self.config.checks[0]
        failing = self.changed(argv=(check.argv[0], "-c", "raise SystemExit(3)"))
        engine, _ = self.engine(config=failing)
        self.assertNotEqual(engine.revalidate(state["id"])["status"], "ready")

    def test_approvals_are_named_as_dropped_and_asked_for_again(self):
        state = self.ready()
        self.assertTrue(state.get("approved_test_tree"))
        engine, _ = self.engine(config=self.changed(timeout=77))
        base, recovery = engine._revalidation(engine.recorded_run(state["id"]), self.repo, self.run_directory(state))
        self.assertFalse(set(recovery) & {*Engine.CANDIDATE_GRANTS, "baseline_checks", "proof_of_fix", "commit",
                                          "candidate_tree", "pending_commit", "attempts", "acceptance"})
        self.assertIn("approved_test_tree", recovery["revalidated_from"]["dropped"])
        self.assertEqual(base, state["base"])

    def test_it_recovers_after_the_checkout_is_gone_and_the_target_moved(self):
        state = self.ready()
        self.repo.git("worktree", "remove", "--force", state["checkout"])
        self.repo.git("branch", "-D", state["branch"])
        self.collect()
        target = self.advance_target()
        engine, model = self.engine(config=self.changed(timeout=77))
        fresh = engine.revalidate(state["id"])
        self.assertEqual((fresh["status"], fresh["base"]), ("ready", target), fresh.get("error"))
        self.assertNotIn("implement", model.calls)
        self.assertEqual(self.repo.names("diff", "--name-only", "-z", target, fresh["candidate_tree"]),
                         self.repo.names("diff", "--name-only", "-z", state["base"], state["candidate_tree"]))

    def test_a_narrower_write_scope_refuses_and_starts_nothing(self):
        state = self.ready()
        engine, model = self.engine(config=replace(self.config, write=("elsewhere/*",)))
        runs = sorted(p.name for p in (self.config.storage / "runs").iterdir())
        with self.assertRaisesRegex(Stop, "no longer let RockFlow change"):
            engine.revalidate(state["id"])
        self.assertEqual((model.calls, sorted(p.name for p in (self.config.storage / "runs").iterdir())), ([], runs))
        report = engine.candidate_report(state["id"])
        self.assertFalse(report["revalidation"]["possible"])
        self.assertTrue(report["source"]["recoverable"])  # Still there to export.
        self.assertTrue(engine.candidate_patch_bytes(state["id"]))

    def test_a_newly_protected_path_is_not_admitted(self):
        state = self.ready()
        path = candidates.find(self.repo, self.run_directory(state), state)["paths"][0]
        engine, model = self.engine(config=self.changed(protected_paths=(path,)))
        try:
            fresh = engine.revalidate(state["id"])
        except Stop:
            fresh = {"status": "refused"}
        self.assertNotEqual(fresh["status"], "ready")

    def test_another_projects_run_is_refused(self):
        state = self.ready()
        record = self.run_directory(state) / "run.json"
        save(record, dict(load(record), project_identity="0" * 64))
        for call in (self.engine()[0].revalidate, self.engine()[0].candidate_report, self.engine()[0].candidate_patch_bytes):
            with self.assertRaisesRegex(Stop, "another repository or run storage"):
                call(state["id"])

    def test_an_accepted_or_abandoned_candidate_is_not_checked_again(self):
        state = self.ready()
        self.engine()[0].accept(state["id"], state["commit"])
        with self.assertRaisesRegex(Stop, "already accepted"):
            self.engine()[0].revalidate(state["id"])

    def test_a_blocked_candidate_keeps_what_the_reviewer_asked_for(self):
        state = self.blocked()
        engine, model = self.engine(config=self.changed(timeout=77))
        engine.revalidate(state["id"])
        self.assertIn("implement", model.calls)  # The finding is worked on; the blocked tree is not passed as it stands.
        owed = next(context for role, context in model.contexts if role == "implement")
        self.assertIn("An example finding.", json.dumps(owed, default=str))


    def test_an_edit_the_operator_staged_in_the_kept_checkout_is_what_is_checked(self):
        """Continue checks what is staged there. Revalidating must not quietly go back to the recorded candidate."""
        state = self.blocked()
        path = Path(state["checkout"]) / "records.py"
        path.write_text(path.read_text() + "\n# Kept by hand.\n")
        self.repo.git("add", "--", "records.py", cwd=state["checkout"])
        engine, model = self.engine(config=self.changed(timeout=77))
        self.assertTrue(engine.candidate_report(state["id"])["changed_by_hand"])
        fresh = engine.revalidate(state["id"])
        self.assertIn(b"# Kept by hand.", self.repo.git("cat-file", "blob", fresh["checkpoint"] + ":records.py"))
        self.assertNotIn("implement", model.calls)
        self.assertEqual([row["issue"] for row in fresh["blocking_findings"]], ["An example finding."])  # Still owed an answer.

    def test_edits_in_the_checkout_of_a_ready_candidate_are_not_silently_left_out(self):
        state = self.ready()
        path = Path(state["checkout"]) / "records.py"
        path.write_text(path.read_text() + "\n# Mine.\n")
        engine, model = self.engine(config=self.changed(timeout=77))
        with self.assertRaisesRegex(Stop, "changed by hand"):
            engine.revalidate(state["id"])
        self.assertEqual(model.calls, [])

    def test_an_edit_in_the_kept_checkout_outside_the_plan_is_refused(self):
        state = self.blocked()
        (Path(state["checkout"]) / "stray.txt").write_text("Not planned\n")
        engine, model = self.engine(config=self.changed(timeout=77))
        with self.assertRaises(Stop):
            engine.revalidate(state["id"])
        self.assertEqual(model.calls, [])

class Conversations(unittest.TestCase):
    COMMAND = "{python} -m unittest discover -s tests -v"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        approve_scripted_candidates(self, self.root)
        self.ws = Workspace(fixture.create(self.root / "demo"))
        self.repo = GitRepo(self.ws.project("pantry-planner")["repo"])
        self.chat = self.ws.create_conversation("pantry-planner")["id"]
        scripted.LOG.clear()

    def edit(self, **changes):
        return configure.save_edit(self.ws, "pantry-planner",
                                   dict(configure.edit_form(self.ws, "pantry-planner"), **changes))

    def latest(self):
        return self.ws.view(self.chat)["turns"][-1]

    def test_a_changed_command_is_one_explicit_step_from_a_new_verification(self):
        self.ws.send(self.chat, scripted.MOCKUPS)
        first = self.latest()["run"]
        self.assertEqual(first["status"], "ready", first.get("error"))
        self.edit(checks="manual", command=self.COMMAND)
        turn = self.latest()
        self.assertTrue(turn["status"]["revalidate"])
        self.assertIn("Its implementation is preserved, but its checks, review and approvals no longer apply",
                      turn["status"]["detail"])
        self.assertFalse(turn["status"]["continuable"])
        with self.assertRaisesRegex(Stop, "configuration changed.*revalidate"):  # Continue alone never does it.
            self.ws.send(self.chat, "continue")
        with self.assertRaises(Stop):
            self.ws.accept("pantry-planner", first["id"], first["commit"])
        scripted.LOG.clear()
        self.ws.send(self.chat, "revalidate")
        turn = self.latest()
        self.assertEqual((turn["status"]["key"], turn["settings_changed"]), ("ready", False), turn["run"].get("error"))
        self.assertEqual(turn["run"]["candidate_tree"], first["candidate_tree"])
        self.assertEqual([run["id"] for run in turn["earlier"]], [first["id"]])
        self.assertEqual({role for role, _ in scripted.LOG}, {"review"})
        self.assertTrue(self.ws.acceptance("pantry-planner", turn["run"]["id"])["eligible"])

    def test_a_preview_opened_before_the_change_confirms_nothing_afterwards(self):
        self.ws.send(self.chat, scripted.MOCKUPS)
        first = self.latest()["run"]
        preview = self.ws.acceptance("pantry-planner", first["id"], include_diff=True)
        self.assertTrue(preview["preview_id"])
        self.edit(limit="77")
        base = self.repo.head("main")
        with self.assertRaises(Stop):
            self.ws.accept("pantry-planner", first["id"], first["commit"], preview_id=preview["preview_id"])
        self.ws.send(self.chat, "revalidate")
        fresh = self.latest()["run"]
        for run in (first, fresh):  # Neither the old run nor the new one is accepted by the earlier confirmation.
            with self.assertRaises(Stop):
                self.ws.accept("pantry-planner", run["id"], run["commit"], preview_id=preview["preview_id"])
        self.assertEqual(self.repo.head("main"), base)

    def test_a_refused_revalidation_leaves_the_turn_as_it_was(self):
        self.ws.send(self.chat, scripted.MOCKUPS)
        record = self.latest()["directory"] / "run.json"
        config = Path(self.ws.project("pantry-planner")["config"])
        save(config, dict(load(config), write=["nothing/*"]))
        before = record.read_bytes()
        with self.assertRaisesRegex(Stop, "no longer let RockFlow change"):
            self.ws.send(self.chat, "revalidate")
        self.assertEqual(record.read_bytes(), before)
        self.assertFalse(self.latest()["status"]["revalidate"])

    def test_an_interrupted_revalidation_goes_on_with_the_same_one(self):
        self.ws.send(self.chat, scripted.MOCKUPS)
        first = self.latest()["run"]
        self.edit(limit="77")
        with patch.object(Engine, "revalidate", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.ws.send(self.chat, "revalidate")
        self.ws.send(self.chat, "continue")
        turn = self.latest()
        self.assertEqual((turn["run"]["status"], turn["run"]["candidate_tree"]), ("ready", first["candidate_tree"]),
                         turn["run"].get("error"))

    def test_settings_changed_again_after_an_interruption_do_not_lose_the_candidate(self):
        self.ws.send(self.chat, scripted.MOCKUPS)
        first = self.latest()["run"]
        self.edit(limit="77")
        with patch.object(Engine, "revalidate", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.ws.send(self.chat, "revalidate")
        self.edit(limit="88")
        turn = self.latest()
        self.assertEqual((turn["run"]["id"], turn["status"]["revalidate"]), (first["id"], True))
        with self.assertRaisesRegex(Stop, "revalidate"):
            self.ws.send(self.chat, "continue")
        self.ws.send(self.chat, "revalidate")
        fresh = self.latest()["run"]
        self.assertEqual((fresh["status"], fresh["candidate_tree"]), ("ready", first["candidate_tree"]), fresh.get("error"))

    def test_a_renamed_project_invalidates_nothing(self):
        self.ws.send(self.chat, scripted.MOCKUPS)
        run = self.latest()["run"]
        self.edit(name="Pantry board")
        self.assertFalse(self.latest()["settings_changed"])
        self.assertTrue(self.ws.acceptance("pantry-planner", run["id"])["eligible"])

    def test_a_moved_target_can_be_revalidated_from_a_ready_candidate(self):
        self.ws.send(self.chat, scripted.MOCKUPS)
        run = self.latest()["run"]
        (self.repo.root / "NOTES.txt").write_text("Elsewhere\n")
        self.repo.git("add", "--", "NOTES.txt")
        self.repo.git("commit", "-qm", "Move the target")
        self.assertEqual(self.ws.acceptance("pantry-planner", run["id"])["state"], "target_moved")
        self.ws.send(self.chat, "revalidate")
        fresh = self.latest()["run"]
        self.assertEqual((fresh["status"], fresh["base"]), ("ready", self.repo.head("main")), fresh.get("error"))
        self.assertTrue(self.ws.acceptance("pantry-planner", fresh["id"])["eligible"])


if __name__ == "__main__":
    unittest.main()
