"""Moving a chat to the trash and bringing it back: what leaves the lists, what is kept, and what cannot happen meanwhile.
Scripted models; Git, checks and records are real."""
import hashlib
import time
from pathlib import Path
import unittest
from unittest.mock import patch

from example.dashboard import scripted
from rockflow.core import Stop
from rockflow.dashboard import board
from rockflow.git import GitRepo
from rockflow.workspace import RUNNER, STOPPED, chat_state
from test_project_board import FAST, Cards, Page as _Page


class Kept(Cards):
    def everything(self, project="pantry-planner"):
        """Every record of the project and of its chats, except the list of chats itself, and every branch."""
        roots = (self.home / "sessions", Path(self.ws.project(project)["storage"]))
        files = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for root in roots for path in root.rglob("*")
                 if path.is_file() and not path.is_symlink() and path.suffix != ".lock"}
        return files, GitRepo(Path(self.ws.project(project)["repo"])).output("for-each-ref")

    def change(self):
        key = self.chat()
        self.ws.send(key, scripted.ASK)
        self.ws.send(key, FAST)
        return key, self.ws.view(key)["turns"][-1]["run"]


class Trash(Kept):
    def test_a_chat_that_waits_for_the_person_stops_counting_and_comes_back_as_it_was(self):
        key = self.chat()
        self.ws.send(key, scripted.REPEATS)  # It asks which repeats count.
        before, card = self.everything(), self.card()
        self.assertEqual((card["state"], len(card["waiting"])), ("needs", 1))
        self.ws.trash(key, runner=self.runner)
        card = self.card()
        self.assertEqual((card["state"], card["waiting"], card["more"]), ("idle", [], 0))
        self.assertEqual(board.headline([card]), "Nothing needs you, and nothing is running")
        self.assertEqual([c["id"] for c in self.ws.conversations("pantry-planner", trashed=False)], [])
        self.assertEqual([c["id"] for c in self.ws.conversations("pantry-planner", trashed=True)], [key])
        self.assertEqual(self.everything(), before)
        self.ws.restore(key)
        self.assertEqual((self.card()["state"], self.everything()), ("needs", before))
        self.ws.send(key, "Only the same recipe counts.")
        self.assertEqual(self.ws.view(key)["turns"][-1]["status"]["key"], "ready")

    def test_nothing_is_sent_or_accepted_from_the_trash(self):
        key, run = self.change()
        before = self.everything()
        self.ws.trash(key, runner=self.runner)
        with self.assertRaisesRegex(Stop, "in the trash"):
            self.runner.start(self.ws, key, "continue")
        with self.assertRaisesRegex(Stop, "in the trash"):
            self.ws.send(key, "continue")
        with self.assertRaisesRegex(Stop, "in the trash"):
            self.ws.accept("pantry-planner", run["id"], run["commit"])
        self.assertEqual((self.everything(), self.runner.jobs()), (before, []))
        self.ws.restore(key)
        self.ws.accept("pantry-planner", run["id"], run["commit"])
        self.assertEqual(self.ws.view(key)["turns"][-1]["status"]["key"], "accepted")

    def test_what_was_accepted_still_counts_after_its_chat_is_trashed(self):
        key, run = self.change()
        self.ws.accept("pantry-planner", run["id"], run["commit"])
        self.ws.trash(key, runner=self.runner)
        card = self.card()
        self.assertEqual([row["commit"] for row in card["finished"]], [run["commit"]])
        self.assertEqual((card["state"], card["conversation"]), ("idle", None))

    def test_another_chat_is_trashed_while_a_task_of_the_same_project_runs(self):
        old = self.chat()
        self.ws.send(old, scripted.REPEATS)
        arrived, running = self.held(), self.chat()
        self.runner.start(self.ws, running, scripted.ASK)
        while not arrived:
            pass
        self.ws.trash(old, runner=self.runner)
        self.assertEqual(([job["conversation"] for job in self.runner.jobs()], self.card()["waiting"]), ([running], []))
        self.gate.set()
        self.assertTrue(self.runner.wait(60))
        self.assertEqual(self.ws.view(running)["turns"][-1]["status"]["key"], "answered")
        self.assertTrue(self.ws.conversation(old)["trashed"])

    def test_a_running_task_has_to_be_stopped_and_over_first(self):
        arrived, key = self.held(), self.chat()
        self.runner.start(self.ws, key, scripted.ASK)
        while not arrived:
            pass
        with self.assertRaisesRegex(Stop, "Stop it first"):
            self.ws.trash(key, runner=self.runner)
        self.assertFalse(self.runner.jobs()[0].get("stopping"))  # Asking did not stop it.
        self.assertTrue(self.runner.stop(key))
        with self.assertRaisesRegex(Stop, "still stopping"):
            self.ws.trash(key, runner=self.runner)
        self.assertFalse(self.ws.conversation(key).get("trashed"))
        self.gate.set()
        self.assertTrue(self.runner.wait(60))
        self.assertEqual(self.runner.errors.get(key, STOPPED), STOPPED)
        self.ws.trash(key, runner=self.runner)
        self.assertTrue(self.ws.conversation(key)["trashed"])
        self.assertEqual(self.card()["state"], "idle")

    def test_a_click_on_an_old_page_does_not_touch_newer_work(self):
        """The page showed an answered turn. The chat has a new one since: first while it runs, then when it has ended."""
        key = self.chat()
        self.ws.send(key, scripted.ASK)
        shown = chat_state(self.ws.conversation(key))
        arrived = self.held()
        self.runner.start(self.ws, key, "Look?")
        while not arrived:
            pass
        with self.assertRaisesRegex(Stop, "Stop it first"):
            self.ws.trash(key, runner=self.runner, shown=shown)
        self.assertFalse(self.runner.jobs()[0].get("stopping"))
        self.gate.set()
        self.assertTrue(self.runner.wait(60))
        self.assertNotEqual(chat_state(self.ws.conversation(key)), shown)
        with self.assertRaisesRegex(Stop, "gone on since"):
            self.ws.trash(key, runner=self.runner, shown=shown)
        self.assertFalse(self.ws.conversation(key).get("trashed"))
        self.ws.trash(key, runner=self.runner, shown=chat_state(self.ws.conversation(key)))
        self.assertTrue(self.ws.conversation(key)["trashed"])

    def test_a_click_from_before_an_answer_does_not_put_the_answered_task_away(self):
        """The question was answered in another window. It is the same turn, and it is not what the page showed."""
        key, _ = self.change()
        shown = chat_state(self.ws.conversation(key))
        self.ws.refresh_index(key)  # What every answer, Continue and Accept ends with.
        with self.assertRaisesRegex(Stop, "gone on since"):
            self.ws.trash(key, runner=self.runner, shown=shown)

    def test_an_old_stop_does_not_reach_a_newer_task_of_the_chat(self):
        arrived, key = self.held(), self.chat()
        self.runner.start(self.ws, key, "Look?")
        while not arrived:
            pass
        self.assertFalse(self.runner.stop(key, self.runner.jobs()[0]["id"] - 1))
        self.assertFalse(self.runner.jobs()[0].get("stopping"))
        self.assertTrue(self.runner.stop(key, self.runner.jobs()[0]["id"]))
        self.gate.set()
        self.assertTrue(self.runner.wait(60))

    def test_a_message_that_waits_for_its_turn_is_not_dropped(self):
        self.fresh("herb-garden")
        self.held()
        for project in ("pantry-planner", "reading-room"):
            self.runner.start(self.ws, self.chat(project), "Look?")
        waiting = self.chat("herb-garden")
        self.runner.start(self.ws, waiting, "Look?")
        with self.assertRaises(Stop):
            self.ws.trash(waiting, runner=self.runner)
        self.assertIn(waiting, [job["conversation"] for job in self.runner.jobs()])
        self.assertTrue(self.runner.cancel(waiting))  # Take it back, its own step.
        self.ws.trash(waiting, runner=self.runner)
        self.assertTrue(self.ws.conversation(waiting)["trashed"])

    def test_a_project_still_counts_trashed_chats_when_its_settings_are_changed(self):
        key = self.chat()
        self.ws.trash(key, runner=self.runner)
        self.assertEqual([c["id"] for c in self.ws.conversations("pantry-planner")], [key])
        with self.assertRaisesRegex(Stop, "Unknown conversation"):
            self.ws.trash("c-none", runner=self.runner)


class Pages(_Page):
    def turn(self, chat):
        return self.ws.view(chat)["turns"][-1]["id"]

    def waiting(self):
        """An older chat that waits for an answer, behind a newer one."""
        old = self.chat()
        self.ws.send(old, scripted.REPEATS)
        self.ws.conversation(old)
        newer = self.chat()
        self.ws.send(newer, scripted.ASK)
        return old, newer

    def test_a_waiting_chat_is_trashed_from_its_row_and_undone(self):
        old, newer = self.waiting()
        self.show()
        self.press("open-pantry-planner")
        self.press(f"conv-{newer}")
        self.assertIn("Also waiting for you", self.written())
        self.press(f"trash-waiting-{self.turn(old)}")
        self.assertNotIn("Also waiting for you", self.written())
        self.assertNotIn(f"conv-{old}", self.keys())
        self.assertEqual(self.at.session_state["conversation"], newer)
        self.press(f"restore-{old}")
        self.assertIn("Also waiting for you", self.written())

    def test_two_rows_of_one_chat_are_both_drawn(self):
        key, _ = self.change()
        asks = staticmethod(lambda ctx: {"question": "Which dinner list do you mean?"})
        with patch.object(scripted.PantryModel, "_intake", asks):
            self.ws.send(key, "Please make the weekly list nicer")
        time.sleep(1.1)  # Chats are ordered by the second they were used in.
        newer = self.chat()
        self.ws.send(newer, scripted.ASK)
        self.show()
        self.press("open-pantry-planner")
        self.press(f"conv-{newer}")
        self.assertEqual((len(self.keys("waiting-")), len(self.keys("trash-waiting-"))), (2, 2))
        self.press(self.keys("trash-waiting-")[0])
        self.assertEqual(self.keys("waiting-"), [])

    def test_every_chat_in_a_long_trash_can_be_reached(self):
        chats = [self.chat() for _ in range(33)]
        for key in chats:
            self.ws.trash(key)
        self.show()
        self.assertEqual(len(self.keys("restore-")), 30)
        self.press("trash-more")
        self.assertEqual(sorted(self.keys("restore-")), sorted(f"restore-{key}" for key in chats))

    def test_the_open_chat_that_works_offers_stop_and_not_the_trash(self):
        arrived, key = self.held(), self.chat()
        RUNNER.start(self.ws, key, "Look?")
        while not arrived:
            pass
        self.show()
        self.press("open-pantry-planner")
        self.assertTrue(self.button("panel-trash").disabled)
        self.assertFalse(self.button("panel-stop").disabled)

    def test_a_click_that_was_drawn_before_the_chat_went_on_is_refused(self):
        key = self.chat()
        self.ws.send(key, scripted.ASK)
        self.show()
        self.press("open-pantry-planner")
        self.ws.send(key, scripted.REPEATS)  # In another window.
        self.press("panel-trash")
        self.assertFalse(self.ws.conversation(key).get("trashed"))
        self.assertIn("gone on since", " ".join(item.value for item in self.at.toast))

    def test_a_chat_is_trashed_while_another_task_of_the_project_works(self):
        old, newer = self.waiting()
        arrived = self.held()
        RUNNER.start(self.ws, newer, "Look?")
        while not arrived:
            pass
        self.show()
        self.press("open-pantry-planner")
        self.press(f"conv-{newer}")
        self.press(f"trash-waiting-{self.turn(old)}")
        self.assertTrue(self.ws.conversation(old)["trashed"])
        self.assertEqual([job["conversation"] for job in RUNNER.jobs()], [newer])

    def test_the_open_chat_is_trashed_and_can_be_read_but_not_worked_in(self):
        key, run = self.change()
        self.show()
        self.press("open-pantry-planner")
        self.press(f"conv-{key}")
        self.press("panel-trash")
        self.assertNotEqual(self.at.session_state["conversation"] if "conversation" in self.at.session_state else None, key)
        self.press(f"trashed-{key}")
        self.assertIn("This chat is in the trash", " ".join(item.value for item in self.at.info))
        self.assertTrue(self.at.chat_input(key="composer").disabled)
        self.assertTrue(self.button("panel-accept").disabled)
        self.press("restore-open")
        self.assertFalse(self.at.chat_input(key="composer").disabled)
        self.assertFalse(self.button("panel-accept").disabled)

    def test_a_chat_is_trashed_from_the_list_of_chats(self):
        old, _ = self.waiting()
        self.show()
        self.press(f"trash-{old}")
        self.assertTrue(self.ws.conversation(old)["trashed"])
        self.assertNotIn(f"conv-{old}", self.keys())


del Cards, _Page

if __name__ == "__main__":
    unittest.main()
