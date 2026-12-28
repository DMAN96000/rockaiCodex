"""Per-task model selection through real conversation turns, Git checkouts and unittest checks.

Model decisions are scripted. Every call is logged with the model entry that answered it.
"""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest

from fixture_review import approve_scripted_candidates
from unittest.mock import patch

from rockflow.__main__ import main
from rockflow.conversation import Conversation
from rockflow.core import Stop, load, save
from rockflow.git import GitRepo
from rockflow.model import model_choice
from example.conversations.scripted import answer_for, selection_account

PLANS = {"Add support for zero.": ("implement_change", [("rules.py", "modify", "Move the boundary so zero is accepted."),
                                                ("test_rules.py", "create", "Tests for zero and a negative value.")],
                          [("Zero is accepted and a negative value is rejected.", True)])}

BIRCH = {"name": "Birch", "api_type": "dialogue-v2", "deployment": "birch-std-r4"}
LARGE = {"name": "Birch Large", "api_type": "dialogue-v2", "deployment": "birch-xl-r4"}
MINI = {"name": "Birch Mini", "api_type": "dialogue-v1", "deployment": "birch-mini-r3"}
MANUAL = {"mode": "manual", **BIRCH}
AUTOMATIC = {"mode": "automatic", "questions": MINI, "changes": BIRCH}
TEST = ("import unittest\nfrom rules import rejected\n\n\nclass Boundary(unittest.TestCase):\n"
        "    def test_zero(self):\n        self.assertFalse(rejected(0))\n\n"
        "    def test_negative(self):\n        self.assertTrue(rejected(-1))\n")


class Script:
    def __init__(self):
        self.log = []          # (role, model name or None for the project adapter)
        self.bindings = 0
        self.blocks = 0        # reviews to block before passing
        self.ask = False       # plan asks one product question first


class Choosable:
    """Scripted roles. for_model returns an adapter bound to one entry, like a host adapter would."""

    def __init__(self, script, entry=None):
        self.script = script
        self.entry = entry
        self.label = "project adapter (scripted)" if entry is None else f"{entry['name']} (scripted)"

    def for_model(self, entry):
        self.script.bindings += 1
        return Choosable(self.script, dict(entry))

    def complete(self, role, system, ctx):
        self.script.log.append((role, self.entry["name"] if self.entry else None))
        if role == "intake":
            message = ctx["message"].lower()
            if "?" in message:
                return {"action": "analysis"}
            if "recommendation" in message:
                return {"action": "followup", "target": ctx["selected_name"], "recommendation": 1}
            return {"action": "change", "target": ctx["selected_name"]}
        if role in ("analysis", "plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": [{"path": "rules.py"}]}}
        if role == "analysis":
            return answer_for(dict(summary="Zero is rejected by the boundary.", recommendation="Add support for zero.", tradeoffs=[],
                                   open_questions=[], verification="Test zero and a negative value.",
                                   findings=[dict(claim="Zero is rejected.", evidence=["rules.py"], qualification="Read only.")]),
                              system, PLANS)
        if role == "plan":
            if self.script.ask and not ctx["answers"]:
                return {"question": "Should zero be accepted?"}
            return dict(summary="Accept zero", steps=["Move the boundary.", "Test it."],
                        paths=["rules.py", "test_rules.py"], checks=[])
        if role == "implement":
            source = ctx["observations"][-1]["reads"][0]["text"]
            revision = int(source.split("REVISION = ")[1].split("\n")[0])
            edits = [dict(path="rules.py", old=f"REVISION = {revision}", new=f"REVISION = {revision + 1}")]
            if "value < 1" in source:
                edits.append(dict(path="rules.py", old="value < 1", new="value < 0"))
                edits.append(dict(path="test_rules.py", old="", new=TEST))
            return dict(summary=f"Accept zero, revision {revision + 1}", edits=edits)
        if role == "review":
            prior = ctx["blocking_findings"]
            if self.script.blocks:
                self.script.blocks -= 1
                reply = dict(verdict="block", summary="Needs another look.",
                             findings=[dict(path="rules.py", issue=f"Unresolved concern {self.script.blocks}")])
                if prior:
                    reply["assessments"] = [dict(id=f["id"], resolved=False, evidence="Still open.") for f in prior]
                return reply
            reply = dict(verdict="pass", summary="Checked the boundary and its tests.", findings=[], **selection_account(ctx))
            if ctx["test_comparisons"]:
                reply["test_assessments"] = [dict(**row, relation="desired_behavior",
                                                  evidence="The assertion expects the corrected boundary.")
                                             for row in ctx["test_comparisons"]]
            if prior:
                reply["assessments"] = [dict(id=f["id"], resolved=True, evidence="The revised candidate addresses it.")
                                        for f in prior]
            return reply
        raise AssertionError(role)


class Plain:
    """An adapter that predates model selection."""
    label = "plain adapter (scripted)"

    def complete(self, role, system, ctx):
        raise AssertionError("must not be called")


class ModelSelectionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        approve_scripted_candidates(self, self.root)
        app = self.root / "app"
        app.mkdir()
        self.repo = GitRepo(app)
        self.repo.init("main")
        self.repo.git("config", "user.name", "test")
        self.repo.git("config", "user.email", "test@example.invalid")
        (app / "rules.py").write_text("REVISION = 0\n\n\ndef rejected(value):\n    return value < 1\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Starting boundary")
        self.original = self.repo.head("main")
        self.config = self.root / "project.json"
        self.session = self.root / "conversation"
        adapter = self.root / "adapter.json"
        save(adapter, {"adapter": "scripted:selection"})
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--config", str(self.config), "register", str(app), "--model-config", str(adapter),
                                   "--python", sys.executable]), 0)
        save(self.config, dict(load(self.config), ask_about_tests=False))  # What is asked before a test: test_behavior_questions.
        self.script = Script()
        self.adapter = Choosable(self.script)
        mock = patch("rockflow.conversation.load_model", side_effect=lambda *args: self.adapter)
        mock.start()
        self.addCleanup(mock.stop)

    def send(self, message, model=None):
        # A fresh Conversation per message, as a new process or dashboard rerun would create.
        return Conversation(self.session).send(message, self.config, model=model)[1]

    def turn(self):
        return load(self.session / load(self.session / "current.json")["turn"] / "run.json")

    def run_record(self, key):
        return load(Path(load(self.config)["storage"]) / "runs" / key / "run.json")

    def test_selected_model_answers_every_role_including_review(self):
        state = self.send("Add support for zero at the boundary", MANUAL)
        self.assertEqual(state["status"], "ready", state.get("error"))
        roles = [role for role, _ in self.script.log]
        for role in ("intake", "plan", "implement", "review"):
            self.assertIn(role, roles)
        self.assertEqual({name for _, name in self.script.log}, {"Birch"})
        self.assertEqual(state["attempts"][-1]["review"]["verdict"], "pass")
        self.assertEqual(state["model_selection"], {"mode": "manual", **BIRCH})
        self.assertEqual(state["model"], "Birch (scripted)")
        self.assertEqual(self.turn()["model_choice"], {"mode": "manual", **BIRCH})
        self.assertEqual(self.run_record(state["id"])["model_selection"]["deployment"], "birch-std-r4")
        self.assertIsNone(getattr(self.adapter, "entry"))  # The project adapter itself was never rebound.

    def test_a_reviewer_of_its_own_answers_only_the_review_and_is_recorded(self):
        for choice in (MANUAL, AUTOMATIC):
            with self.subTest(choice["mode"]):
                self.script.log.clear()
                state = self.send("--new Add support for zero at the boundary", dict(choice, reviewer=MINI) if choice is MANUAL else
                                  dict(choice, questions=BIRCH, reviewer=MINI))
                self.assertEqual(state["status"], "ready", state.get("error"))
                self.assertEqual({name for role, name in self.script.log if role == "review"}, {"Birch Mini"})
                self.assertEqual({name for role, name in self.script.log if role != "review"}, {"Birch"})
                self.assertEqual({call["model"] for call in state["review_calls"]}, {"Birch Mini"})
                self.assertEqual(state["model_selection"]["reviewer"], MINI)

    def test_a_question_has_no_reviewer(self):
        state = self.send("Why is zero rejected?", dict(MANUAL, reviewer=MINI))
        self.assertEqual((state["status"], {name for _, name in self.script.log}), ("analyzed", {"Birch"}))
        self.assertNotIn("reviewer", state["model_selection"])

    def test_a_new_verification_keeps_the_model_when_only_its_reviewer_is_gone(self):
        old = self.send("Add support for zero at the boundary", dict(MANUAL, reviewer=MINI))
        self.adapter.capabilities = lambda: {"api_types": [BIRCH["api_type"]]}
        with patch.object(Choosable, "for_model", autospec=True, side_effect=self.only_birch(Choosable.for_model)):
            state = self.send("revalidate")
        self.assertNotEqual(state["id"], old["id"])
        self.assertEqual(state["model_selection"], {"mode": "manual", **BIRCH})
        self.assertEqual(state["revalidated_from"]["reviewer_not_available"], "Birch Mini")
        self.assertNotIn("model_not_available", state["revalidated_from"])

    @staticmethod
    def only_birch(actual):
        def choose(adapter, entry):
            if entry["name"] != "Birch":
                raise Stop("Fictional: this connection no longer has that model.")
            return actual(adapter, entry)
        return choose

    def test_a_reviewer_the_connection_cannot_run_is_refused_before_anything_is_recorded(self):
        self.adapter.capabilities = lambda: {"api_types": [BIRCH["api_type"]]}
        with self.assertRaisesRegex(Stop, "cannot run.*Reviewer in Settings.*already started.*revalidate"):
            self.send("Add support for zero at the boundary", dict(MANUAL, reviewer=dict(MINI, api_type="fictional")))
        self.assertEqual(self.script.log, [])
        self.assertFalse((self.session / "current.json").exists())

    def test_automatic_routes_questions_and_changes_to_their_models(self):
        analyzed = self.send("Why is zero rejected?", AUTOMATIC)
        self.assertEqual(analyzed["status"], "analyzed")
        self.assertEqual(self.script.log, [("intake", "Birch Mini"), ("analysis", "Birch Mini"), ("analysis", "Birch Mini")])
        self.assertEqual(analyzed["model_selection"], {"mode": "automatic", "purpose": "questions", **MINI})
        self.script.log.clear()
        ready = self.send("Implement recommendation 1", AUTOMATIC)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(self.script.log[0], ("intake", "Birch Mini"))  # Existing routing decides the purpose.
        self.assertEqual({name for role, name in self.script.log[1:]}, {"Birch"})
        self.assertIn(("review", "Birch"), self.script.log)
        self.assertEqual(ready["model_selection"], {"mode": "automatic", "purpose": "changes", **BIRCH})

    def test_without_a_choice_the_project_adapter_answers_and_records_keep_their_shape(self):
        state = self.send("Add support for zero at the boundary")
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(self.script.bindings, 0)
        self.assertEqual({name for _, name in self.script.log}, {None})
        self.assertNotIn("model_selection", self.run_record(state["id"]))
        self.assertNotIn("model_choice", self.turn())
        self.assertEqual(state["model"], "project adapter (scripted)")

    def test_adapter_without_for_model_refuses_before_anything_is_recorded(self):
        self.adapter = Plain()
        with self.assertRaisesRegex(Stop, "cannot run a selected model"):
            self.send("Add support for zero at the boundary", MANUAL)
        self.assertFalse([p for p in self.session.iterdir() if p.is_dir()] if self.session.exists() else [])
        runs = Path(load(self.config)["storage"]) / "runs"
        self.assertFalse(list(runs.iterdir()) if runs.exists() else [])

    def test_review_still_blocks_a_selected_model_and_recovery_keeps_that_model(self):
        self.script.blocks = 5  # Default corrections allow five attempts.
        blocked = self.send("Add support for zero at the boundary", MANUAL)
        self.assertEqual(blocked["status"], "blocked")
        self.assertEqual([a["review"]["verdict"] for a in blocked["attempts"]], ["block"] * 5)
        self.assertEqual(self.repo.head("main"), self.original)
        self.assertEqual(self.repo.head(blocked["branch"]), self.original)  # No candidate commit.
        self.script.log.clear()
        recovered = self.send("continue", {"mode": "manual", **LARGE})  # A new pick does not move a pending task.
        self.assertEqual(recovered["status"], "ready", recovered.get("error"))
        self.assertEqual((recovered["id"], len(recovered["attempts"])), (blocked["id"], 6))  # The same run went on.
        self.assertEqual({name for _, name in self.script.log}, {"Birch"})
        self.assertEqual(recovered["model_selection"], {"mode": "manual", **BIRCH})
        assessments = recovered["attempts"][-1]["review"]["assessments"]
        self.assertEqual([a["id"] for a in assessments], ["F1", "F2", "F3", "F4", "F5"])
        self.assertTrue(all(a["resolved"] for a in assessments))

    def test_answer_resumes_with_the_model_the_task_started_with(self):
        self.script.ask = True
        pending = self.send("Add support for zero at the boundary", MANUAL)
        self.assertEqual(pending["status"], "needs_input")
        self.script.log.clear()
        ready = self.send("Zero is valid.", {"mode": "manual", **LARGE})
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual({name for _, name in self.script.log}, {"Birch"})
        self.assertEqual(ready["answers"][0]["answer"], "Zero is valid.")
        self.assertEqual(ready["model_selection"]["name"], "Birch")

    def test_a_models_overrides_go_with_it_to_every_role_including_review(self):
        calls = []

        class Declaring(Choosable):
            """A scripted adapter that declares per-model overrides and records what each call ran with."""

            def capabilities(self):
                return {"max_output_tokens": [1, 64000], "timeout": [1, 900]}

            def for_model(self, entry):
                self.script.bindings += 1
                return Declaring(self.script, dict(entry))

            def complete(self, role, system, ctx):
                calls.append((role, self.entry.get("max_output_tokens"), self.entry.get("timeout")))
                return super().complete(role, system, ctx)

        self.adapter = Declaring(self.script)
        choice = {"mode": "manual", **BIRCH, "max_output_tokens": 32000, "timeout": 300}
        state = self.send("Add support for zero at the boundary", choice)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual({role for role, *_ in calls}, {"intake", "plan", "implement", "review"})
        self.assertEqual({tuple(rest) for _, *rest in calls}, {(32000, 300)})
        self.assertEqual(state["attempts"][-1]["review"]["verdict"], "pass")  # Review still ran, separately.
        self.assertEqual(state["model_selection"], choice)
        self.assertEqual(self.turn()["model_choice"], choice)
        self.adapter = Choosable(self.script)  # Without declared overrides, nothing is recorded or run.
        with self.assertRaisesRegex(Stop, "does not accept a per-model output capacity override"):
            self.send("Add support for zero at the boundary again", choice)

    def test_invalid_choices_are_refused(self):
        bad = [
            {"mode": "manual", "name": "Birch", "api_type": "dialogue-v2"},
            {"mode": "manual", **BIRCH, "token_budget": 10},
            {"mode": "manual", **BIRCH, "deployment": " birch "},
            {"mode": "manual", **BIRCH, "name": "Birch\nLarge"},
            {"mode": "automatic", "questions": MINI},
            {"mode": "fastest", **BIRCH},
            "Birch",
        ]
        for value in bad:
            with self.assertRaises(Stop, msg=value):
                model_choice(value)
        self.assertEqual(model_choice(AUTOMATIC), AUTOMATIC)


if __name__ == "__main__":
    unittest.main()
