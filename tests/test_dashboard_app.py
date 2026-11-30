"""The Streamlit dashboard, driven headlessly with Streamlit's AppTest on the fictional fixture.

Skipped when Streamlit is not installed: the engine and its tests never need it. Model replies are
scripted (a test double); Git, checks, review records and acceptance are real.
"""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from example.dashboard import fixture, scripted
from rockflow.core import load, save
from rockflow.git import GitRepo
from rockflow.workspace import RUNNER, Workspace

APP = Path(__file__).resolve().parents[1] / "rockflow" / "dashboard" / "app.py"
HAS_STREAMLIT = importlib.util.find_spec("streamlit") is not None


@unittest.skipUnless(HAS_STREAMLIT, "the optional dashboard needs Streamlit (developed against 1.50.0)")
class DashboardAppTests(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "demo"
        self.home = fixture.create(self.root)
        self.ws = Workspace(self.home)
        environment = patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.home)})
        environment.start()
        self.addCleanup(environment.stop)
        scripted.LOG.clear()
        self.AppTest = AppTest
        self.at = AppTest.from_file(str(APP), default_timeout=60)
        self.run_app()

    # ------------------------------------------------------------------ helpers
    def run_app(self):
        self.at.run()
        self.assertEqual([e.value for e in self.at.exception], [])

    def wait(self):
        self.assertTrue(RUNNER.wait(120), "task did not finish")
        self.run_app()

    def say(self, text):
        self.at.chat_input(key="composer").set_value(text).run()
        self.wait()

    def button(self, label=None, key=None, prefix=None):
        found = [b for b in self.at.button if (label is None or b.label == label) and (key is None or b.key == key)
                 and (prefix is None or (b.key or "").startswith(prefix))]
        self.assertTrue(found, f"no button {label or key or prefix}: {[b.label for b in self.at.button]}")
        return found[0]

    def click(self, label=None, key=None, prefix=None):
        self.button(label, key, prefix).click().run()
        self.assertEqual([e.value for e in self.at.exception], [])

    def page(self):
        return "\n".join(m.value for m in [*self.at.subheader, *self.at.markdown])

    def titles(self):
        return [s.value.replace("\\", "") for s in self.at.subheader]

    def header(self):
        return next((m.value for m in self.at.markdown if "●" in m.value and "Model" in m.value), "")

    # ------------------------------------------------------------------ tests
    def test_project_selection_and_conversations_resume(self):
        self.assertEqual(self.at.sidebar.selectbox[0].value, "pantry-planner")
        self.assertEqual(self.at.sidebar.selectbox[0].options, ["pantry-planner", "reading-room"])
        self.assertIn("What would you like to do", self.page())
        self.say(scripted.ASK)
        title = "How could I scale a recipe to a different number of servings?"
        self.assertIn("**Answered**", self.header())
        self.assertTrue(any(b.label == title for b in self.at.sidebar.button))
        self.at.sidebar.selectbox[0].set_value("reading-room").run()
        self.assertFalse(any(b.label == title for b in self.at.sidebar.button))
        self.assertIn("What would you like to do", self.page())
        self.at.sidebar.selectbox[0].set_value("pantry-planner").run()
        self.assertIn("**Answered**", self.header())  # The project's most recent conversation opens again.
        self.click("New", key="new-conversation")
        self.assertEqual(self.header(), "")
        self.click(title)
        self.assertIn("**Answered**", self.header())
        reloaded = self.AppTest.from_file(str(APP), default_timeout=60)  # A new browser session resumes it too.
        reloaded.run()
        self.assertTrue(any(b.label == title for b in reloaded.sidebar.button))

    def test_options_follow_up_and_acceptance_through_the_dialog(self):
        self.say(scripted.ASK)
        self.click("Do option 2")
        self.wait()
        self.assertIn("**Candidate ready**", self.header())
        self.assertIn("Model: Birch \\(Automatic\\)", self.header())
        self.assertEqual([b.label for b in self.at.button if (b.key or "").startswith("accept-open")], [])
        self.click(prefix="review-")  # The chat only opens the decision; it never accepts.
        self.assertEqual(self.button(key="tab-decision").proto.type, "primary")
        conversation = self.ws.conversations("pantry-planner")[0]["id"]
        run = self.ws.view(conversation)["turns"][-1]["run"]
        self.click(prefix="accept-open")
        confirm = self.button(key="accept-confirm")
        self.assertEqual(confirm.label, f"Accept {run['commit'][:12]} into main")
        self.assertIn(f"To exactly `{run['commit']}`", self.page())
        self.assertIn("Reviewer's note", self.page())
        repo = GitRepo(self.root / "pantry-planner")
        self.assertNotEqual(repo.head("main"), run["commit"])  # Opening the dialog changed nothing.
        confirm.click().run()
        self.run_app()
        self.assertEqual(repo.head("main"), run["commit"])
        self.assertIn("**Accepted**", self.header())
        self.assertEqual(self.ws.view(conversation)["turns"][-1]["run"]["acceptance"]["commit"], run["commit"])

    def test_model_choice_is_used_locked_while_pending_and_kept(self):
        self.at.selectbox(key="model_pick").set_value("Birch Large").run()
        self.say(scripted.REPEATS)
        self.assertIn("**Needs your answer**", self.header())
        self.assertIn("Model: Birch Large", self.header())
        locked = [s for s in self.at.selectbox if s.disabled and s.label == "Model"]
        self.assertEqual([s.options for s in locked], [["Birch Large"]])  # The pending task keeps its model.
        self.say("Only the same recipe counts.")
        self.assertIn("**Candidate ready**", self.header())
        self.assertEqual({name for _, name in scripted.LOG}, {"Birch Large"})
        self.assertEqual(self.at.selectbox(key="model_pick").value, "Birch Large")

    def test_review_blocked_then_continue_recovers(self):
        self.say(scripted.CRASH)
        self.assertIn("**Review blocked**", self.header())
        self.assertIn("returning an empty list would pass", self.page())
        self.click("Continue")
        self.wait()
        self.assertIn("**Candidate ready**", self.header())
        self.click(key="toggle-details")
        self.click(key="tab-process")
        self.assertIn("**Continued**", self.page())
        self.click(key="tab-proof")
        self.assertIn("**Not demonstrated**", self.page())
        self.assertIn("crashed on the original code", self.page())

    def test_artifact_details_notes_and_history(self):
        self.say(scripted.ASK)
        self.click("Do option 2")
        self.wait()
        self.click(key="toggle-details")
        expected = {"plan": "Selected approach", "changes": "scale_recipe", "checks": "| `regression` | Passed |",
                    "review": "Two things to know", "proof": "No before/after test expected",
                    "decision": "Eligible for acceptance now", "process": "**Attempt 1**"}
        for tab, text in expected.items():
            with self.subTest(tab):
                self.click(key=f"tab-{tab}")
                shown = self.page() + "\n".join(c.value for c in self.at.code) + "\n".join(
                    l for e in self.at.get("html") for l in [str(e.proto)])
                self.assertIn(text, shown)
        self.click(key="tab-process")  # Clicking the open tab closes it.
        self.assertNotIn("**Attempt 1**", self.page())
        self.click("Notes", key="open-notes")
        self.assertIn("**Decisions**", self.page())
        self.click("History", key="open-history")
        history = [b for b in self.at.button if (b.key or "").startswith("history-")]
        self.assertEqual(len(history), 2)
        history[-1].click().run()  # The oldest task opens in the panel; the header stays on the current task.
        titles = self.titles()
        self.assertIn("How could I scale a recipe to a different number of servings?", titles)
        self.assertTrue(titles[0].startswith("Option 2: Add scale_recipe()"), titles)
        self.assertIn("**Candidate ready**", self.header())

    def test_previews_render_sandboxed_and_the_choice_continues(self):
        self.say(scripted.MOCKUPS)
        self.click("Open the previews")
        frames = [m.value for m in self.at.markdown if "<iframe" in m.value]
        self.assertEqual(len(frames), 1)
        self.assertIn('sandbox=""', frames[0])
        self.assertIn("Content-Security-Policy", frames[0])
        self.assertIn('title="design/recipe-card/a-classic.html"', frames[0])
        self.click(prefix="layout-", label="b-compact.html")
        self.assertIn('title="design/recipe-card/b-compact.html"', next(m.value for m in self.at.markdown if "<iframe" in m.value))
        self.click("Continue with b-compact.html")
        self.wait()
        self.assertIn("**Candidate ready**", self.header())
        latest = self.ws.view(self.ws.conversations("pantry-planner")[0]["id"])["turns"][-1]
        self.assertEqual(latest["message"], "Continue with design/recipe-card/b-compact.html")

    def test_moved_target_blocks_acceptance_with_an_explanation(self):
        first, second = (self.ws.create_conversation("pantry-planner")["id"] for _ in range(2))
        self.ws.send(first, scripted.MOCKUPS)
        self.ws.send(second, scripted.ASK)
        self.ws.send(second, "Implement recommendation 2")  # A different candidate on the same base.
        run = self.ws.view(first)["turns"][-1]["run"]
        self.ws.accept("pantry-planner", run["id"], run["commit"])
        self.at.session_state["conversation"] = second
        self.run_app()
        self.assertIn("main has moved since this was reviewed", self.header())
        self.click(prefix="review-")
        self.assertIn("RockFlow only fast-forwards", "\n".join(w.value for w in self.at.warning))
        self.assertFalse([b for b in self.at.button if (b.key or "").startswith("accept-open")])

    def test_a_mistake_in_the_project_list_is_explained(self):
        save(self.home / "projects.json", {"projects": [{"id": "pantry-planner"}]})
        self.run_app()  # No exception: the page says what is wrong.
        self.assertIn("Expected fields id, config", "\n".join(e.value for e in self.at.error).replace("\\", ""))

    def test_records_from_before_these_additions_still_display(self):
        conversation = self.ws.create_conversation("pantry-planner")["id"]
        self.ws.send(conversation, scripted.MOCKUPS)
        turn = self.ws.view(conversation)["turns"][-1]
        record = turn["run_directory"] / "run.json"
        legacy = {k: v for k, v in load(record).items() if k not in ("model_selection",)}
        legacy["proof_of_fix"] = {k: v for k, v in legacy["proof_of_fix"].items() if k != "reason_code"}
        save(record, legacy)
        save(turn["directory"] / "run.json", {k: v for k, v in turn["turn"].items() if k != "model_choice"})
        self.at.session_state["conversation"] = conversation
        self.run_app()
        self.assertIn("Model: Birch \\(scripted test double\\)", self.header())  # The run's recorded adapter label.
        self.click(key="toggle-details")
        self.click(key="tab-proof")
        self.assertIn("reason code `unrecorded`", self.page())


if __name__ == "__main__":
    unittest.main()
