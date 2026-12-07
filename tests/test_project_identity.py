"""Stable project identity and conversation continuity across project edits, without Streamlit.

The fictional dashboard fixture's model replies are scripted (a test double). Git, checks, review
records and acceptance are real. Edits are made through rockflow.configure, as Settings makes them,
and by hand, as an operator editing a CLI registration would.
"""
from pathlib import Path
import tempfile
import unittest

from fixture_review import approve_scripted_candidates

from example.dashboard import fixture, scripted
from rockflow import configure
from rockflow.conversation import Conversation, project as open_project
from rockflow.core import Settings, Stop, load, save
from rockflow.engine import Engine
from rockflow.git import GitRepo
from rockflow.memory import identity_notes_path, legacy_notes_path, notes_path, read_notes
from rockflow.workspace import Workspace

COMMAND = "{python} -m unittest discover -s tests -v"


class ProjectIdentityTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        approve_scripted_candidates(self, self.root)
        self.home = fixture.create(self.root / "demo")
        self.ws = Workspace(self.home)
        self.config = Path(self.ws.project("pantry-planner")["config"])
        scripted.LOG.clear()

    def engine(self):
        return self.ws.engine("pantry-planner")

    def edit(self, **changes):
        form = dict(configure.edit_form(self.ws, "pantry-planner"), **changes)
        return configure.save_edit(self.ws, "pantry-planner", form)

    def latest(self, conversation):
        return self.ws.view(conversation)["turns"][-1]

    # ------------------------------------------------------------------ identity
    def test_identity_survives_edits_and_is_not_a_policy(self):
        before = self.engine()
        self.edit(checks="manual", command=COMMAND)
        after = self.engine()
        self.assertNotEqual(before.policy, after.policy)
        self.assertEqual(before.identity, after.identity)
        raw = load(self.config)
        moved = Engine(Settings.parse(dict(raw, storage="elsewhere.runs"), self.config.parent), None)
        self.assertNotEqual(moved.identity, after.identity)  # Repository and run storage are the identity.
        self.assertFalse(after.matches_policy({"policy": before.policy, "recovery_policy": before.recovery_policy}))

    def test_new_records_carry_identity_and_execution_context(self):
        conversation = self.ws.create_conversation("pantry-planner")["id"]
        self.ws.send(conversation, scripted.ASK)
        turn = self.latest(conversation)
        engine = self.engine()
        for record in (turn["turn"], turn["run"]):
            self.assertEqual(record["project_identity"], engine.identity)
            self.assertEqual(record["execution_context"], engine.context)
        self.assertEqual(engine.changed_settings(turn["run"]), [])

    # ------------------------------------------------------------------ notes
    def test_notes_stay_with_the_project_when_its_checks_change(self):
        engine = self.engine()
        # A decision the operator wrote in the notes. RockFlow does not save clarification answers as decisions.
        save(identity_notes_path(engine), dict(read_notes(engine), user_decisions=["Leftovers? — Allowed."]))
        self.assertEqual(read_notes(engine)["user_decisions"], ["Leftovers? — Allowed."])
        self.edit(checks="manual", command=COMMAND)
        edited = self.engine()
        self.assertEqual(read_notes(edited)["user_decisions"], ["Leftovers? — Allowed."])
        self.assertEqual(self.ws.notes("pantry-planner")["earlier"], [])

    def test_notes_written_before_the_identity_are_carried_and_left_untouched(self):
        engine = self.engine()
        legacy = legacy_notes_path(engine)
        save(legacy, {"preferences": ["Keep the planner compatible with Python 3.9."]})
        original = legacy.read_bytes()
        self.assertEqual(notes_path(engine), legacy)  # Still read where it was written.
        self.edit(base="main", checks="manual", command=COMMAND)  # Settings carries the notes first.
        edited = self.engine()
        self.assertEqual(notes_path(edited), identity_notes_path(edited))
        self.assertEqual(read_notes(edited)["preferences"], ["Keep the planner compatible with Python 3.9."])
        self.assertEqual(legacy.read_bytes(), original)
        self.assertEqual(self.ws.notes("pantry-planner")["earlier"], [])  # Nothing new to show from it.

    # ------------------------------------------------------------------ continuation
    def test_a_name_change_keeps_conversations_continuable(self):
        conversation = self.ws.create_conversation("pantry-planner")["id"]
        self.ws.send(conversation, scripted.REPEATS)
        self.assertEqual(self.latest(conversation)["status"]["key"], "needs_answer")
        before = self.config.read_bytes()
        self.assertIn("Saved Pantry", self.edit(name="Pantry planner"))
        self.assertEqual(self.config.read_bytes(), before)  # The engine's configuration is untouched.
        self.assertEqual(self.ws.project("pantry-planner")["name"], "Pantry planner")
        self.assertFalse(self.latest(conversation)["settings_changed"])
        self.ws.send(conversation, "Only the same recipe counts.")
        self.assertEqual(self.latest(conversation)["status"]["key"], "ready")

    def test_changed_checks_keep_the_conversation_readable_and_explain_why(self):
        conversation = self.ws.create_conversation("pantry-planner")["id"]
        self.ws.send(conversation, scripted.REPEATS)
        preview = configure.check_edit(self.ws, "pantry-planner",
                                       dict(configure.edit_form(self.ws, "pantry-planner"), checks="manual",
                                            command=COMMAND))
        self.assertIn("1 conversation started under the current settings will become read-only, because the "
                      "checks change.", preview["impact"][0])
        self.assertIn("1 task waiting for your answer", preview["impact"][1])
        self.edit(checks="manual", command=COMMAND)
        turn = self.latest(conversation)
        self.assertTrue(turn["settings_changed"])
        self.assertEqual(turn["settings_changes"], ["the checks"])
        self.assertIn("Since then the checks changed, so RockFlow cannot continue this work safely",
                      turn["status"]["detail"])
        self.assertIn("leftovers", turn["run"]["question"])  # The record is still there to read.
        with self.assertRaisesRegex(Stop, r"configuration changed \(the checks changed since it was recorded"):
            self.ws.send(conversation, "Only the same recipe counts.")
        fresh = self.ws.create_conversation("pantry-planner")["id"]
        self.ws.send(fresh, scripted.REPEATS)  # A new conversation works under the new settings.
        self.assertEqual(self.latest(fresh)["status"]["key"], "needs_answer")

    def test_a_changed_base_branch_blocks_continuation_and_acceptance(self):
        conversation = self.ws.create_conversation("pantry-planner")["id"]
        self.ws.send(conversation, scripted.MOCKUPS)
        ready = self.latest(conversation)["run"]
        repo = GitRepo(self.root / "demo" / "pantry-planner")
        repo.git("branch", "release", "main")
        preview = configure.check_edit(self.ws, "pantry-planner",
                                       dict(configure.edit_form(self.ws, "pantry-planner"), base="release"))
        self.assertIn("1 reviewed candidate will no longer be accepted", " ".join(preview["impact"]))
        self.edit(base="release")
        turn = self.latest(conversation)
        self.assertEqual(turn["settings_changes"], ["the base branch"])
        eligibility = self.ws.acceptance("pantry-planner", ready["id"])
        self.assertFalse(eligibility["eligible"])
        with self.assertRaisesRegex(Stop, "different project or configuration"):
            self.ws.accept("pantry-planner", ready["id"], ready["commit"])
        self.assertNotEqual(repo.head("main"), ready["commit"])
        self.edit(base="main")  # Restoring the recorded settings makes it continuable again.
        self.assertFalse(self.latest(conversation)["settings_changed"])
        self.assertTrue(self.ws.acceptance("pantry-planner", ready["id"])["eligible"])

    def test_records_from_before_the_execution_context_still_read_and_explain(self):
        conversation = self.ws.create_conversation("pantry-planner")["id"]
        self.ws.send(conversation, scripted.ASK)
        turn = self.latest(conversation)
        record = turn["directory"] / "run.json"
        save(record, {k: v for k, v in load(record).items() if k not in ("execution_context", "project_identity")})
        run_record = turn["run_directory"] / "run.json"
        legacy_run = {k: v for k, v in load(run_record).items() if k not in ("execution_context", "project_identity")}
        save(run_record, legacy_run)
        self.assertFalse(self.latest(conversation)["settings_changed"])  # Same policy: nothing changed.
        self.edit(checks="manual", command=COMMAND)
        changed = self.latest(conversation)
        self.assertEqual(changed["settings_changes"], ["the project settings"])
        self.assertIn("Started under earlier settings for this project. You can read it", changed["status"]["detail"])
        self.assertEqual(changed["run"]["analysis"], legacy_run["analysis"])
        self.assertEqual(len(self.ws.history("pantry-planner")), 1)

    def test_cli_conversations_name_the_change(self):
        session = self.root / "cli-session"
        Conversation(session).send(scripted.REPEATS, self.config)
        raw = load(self.config)
        raw["write"] = ["pantry/*", "tests/*"]
        save(self.config, raw)  # A hand edit of a CLI registration.
        with self.assertRaisesRegex(Stop, r"the read or write scope changed since it was recorded"):
            Conversation(session).send("Only the same recipe counts.", self.config)
        engine = open_project(self.config)
        self.assertEqual(engine.changed_settings(load(session / load(session / "current.json")["turn"] / "run.json")),
                         ["the read or write scope"])


if __name__ == "__main__":
    unittest.main()
