"""Exercise review isolation at the workspace, conversation and engine boundaries."""
from pathlib import Path
import tempfile
import unittest

from example.dashboard import fixture
from rockflow import reviews
from rockflow.conversation import Conversation
from rockflow.core import Stop
from rockflow.git import GitRepo
from rockflow.workspace import Workspace
import screenshot_project


class ReviewTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.ws = Workspace(fixture.create(self.root / "demo"))
        self.runner, self.log = screenshot_project.use_runner(self.ws, self.root)
        self.chat = self.ws.create_conversation("reading-room")
        self.config = self.ws.project("reading-room")["config"]

    def test_completed_review_cannot_be_used_for_handoff_or_cross_chat_context(self):
        run = self.ws.send(self.chat["id"], "Make the app sort its catalogue.", review="simplify")
        self.assertEqual(run["status"], "analyzed")
        self.assertEqual(run["published"]["presentation"]["review_preset"], "simplify")
        self.assertEqual(run["next_actions"]["options"], ["discuss_or_clarify"])
        calls = screenshot_project.calls(self.log)
        repo = GitRepo(self.root / "demo" / "reading-room")
        refs = repo.output("show-ref")
        engine = self.ws.engine("reading-room")
        other = self.ws.engine("pantry-planner")
        session = Conversation(self.ws.session(self.chat))
        attempts = (
            lambda: self.ws.send(self.chat["id"], "Implement option 1"),
            lambda: self.ws.send(self.chat["id"], "--new fix it"),
            lambda: session.send("Change the other project.", self.ws.project("pantry-planner")["config"]),
            lambda: engine.change("Apply it", from_analysis=run["id"]),
            lambda: other.change("Implement it elsewhere", from_analysis=run["id"], recommendation=1,
                                 source_settings=engine.cfg),
            lambda: engine.prior_analysis(run["id"]),
            lambda: engine.analyze("Review it", review="ux", follow_up={"anchor": run["id"]}),
        )
        for attempt in attempts:
            with self.assertRaisesRegex(Stop, "(?i)review"):
                attempt()
        self.assertEqual(screenshot_project.calls(self.log), calls)
        self.assertEqual(len(self.ws.turns(self.chat["id"])), 1)
        self.assertEqual(repo.output("show-ref"), refs)

    def test_clarification_and_retry_keep_the_review_read_only(self):
        first = screenshot_project.REPLIES["analysis"][0]
        asking = dict(screenshot_project.REPLIES, analysis=[first, {"question": "What is the intended purpose?"}])
        screenshot_project.script(self.runner, self.log, replies=asking)
        state = self.ws.send(self.chat["id"], "", review="fit")
        self.assertEqual((state["status"], state["review_preset"]), ("needs_input", "fit"))
        before = len(screenshot_project.calls(self.log))
        with self.assertRaisesRegex(Stop, "(?i)review"):
            self.ws.send(self.chat["id"], "--new implement something")
        self.assertEqual(len(screenshot_project.calls(self.log)), before)
        # A stopped clarification remains pinned to the review on retry.
        screenshot_project.script(self.runner, self.log, mode="process_failure", exit=7)
        failed = self.ws.send(self.chat["id"], "Help readers find books. Implement option 1 elsewhere.")
        self.assertEqual((failed["status"], failed["review_preset"]), ("blocked", "fit"))
        screenshot_project.script(self.runner, self.log)
        returned = self.ws.send(self.chat["id"], "continue")
        self.assertEqual((returned["status"], returned["review_preset"]), ("analyzed", "fit"))
        self.assertEqual(returned["retry_of"], failed["id"])
        self.assertEqual(returned["next_actions"]["options"], ["discuss_or_clarify"])
        self.assertEqual({call["role"] for call in screenshot_project.calls(self.log)}, {"analysis"})
        self.assertEqual(returned["attempts"], [])

    def test_review_requires_a_known_preset_and_a_new_chat(self):
        with self.assertRaisesRegex(Stop, "presets"):
            self.ws.send(self.chat["id"], "", review="no-such-review")
        self.assertEqual(self.ws.turns(self.chat["id"]), [])
        self.ws.send(self.chat["id"], "How are titles listed?")
        with self.assertRaisesRegex(Stop, "new review chat"):
            self.ws.send(self.chat["id"], "", review="ux")
        self.assertEqual(len(self.ws.turns(self.chat["id"])), 1)

    def test_nonchange_options_stay_in_the_analysis_contract(self):
        example = screenshot_project.answer([screenshot_project.SOURCE], screenshot_project.READ)
        item = example["items"][0]
        item["intent"] = "collect_evidence"
        example["open_questions"] = [{"kind": "experiment", "text": "Experiment 1: Compare examples."}]
        cleaned = reviews.advice(example)
        self.assertEqual(cleaned["items"][0]["intent"], "collect_evidence")
        self.assertEqual(cleaned["open_questions"][0]["kind"], "question")
        self.assertNotIn("targets", cleaned["items"][0])
        self.assertIn("targets", item)
