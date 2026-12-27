"""What came of each task: the figures from RockFlow's own records, what the person adds, and that nothing is claimed
without a record. Scripted models; Git, checks and records are real."""
import json
from pathlib import Path
import tempfile
import unittest

from example.dashboard import scripted
from rockflow import outcomes
from rockflow.core import Stop
from rockflow.dashboard import board
from rockflow.workspace import RUNNER
import test_project_board as pages  # As a module: its own tests are not found here again.

FULL = {"result": "right", "active": 10, "upkeep": 5, "usual": 40, "usual_from": "estimate", "prefer": "rockflow"}


def task(turn="a", outcome="accepted", change=True, **figures):
    return dict(dict(seconds=60, stops=1, calls=3, tokens=None), turn=turn, title="T", change=change, outcome=outcome, **figures)


class Recorded(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)

    def test_a_record_is_kept_changed_and_taken_back(self):
        self.assertEqual(outcomes.said(self.home), {})
        outcomes.record(self.home, "a", FULL)
        outcomes.record(self.home, "b", {"active": 0})
        kept = outcomes.said(self.home)
        self.assertEqual({key: value for key, value in kept["a"].items() if key != "time"}, FULL)
        self.assertEqual(kept["b"]["active"], 0)  # None at all is a figure too, unlike nothing recorded.
        outcomes.record(self.home, "a", {})
        self.assertEqual(list(outcomes.said(self.home)), ["b"])

    def test_what_makes_no_sense_is_refused_and_changes_nothing(self):
        outcomes.record(self.home, "a", FULL)
        before = (self.home / outcomes.FILE).read_bytes()
        for bad in ({"active": -1}, {"active": 2.5}, {"active": True}, {"usual": 99999, "usual_from": "measured"}, {"result": "great"},
                    {"prefer": "other"}, {"usual": 30}, {"saved": 50}):
            with self.subTest(bad), self.assertRaises(Stop):
                outcomes.record(self.home, "a", bad)
        self.assertEqual((self.home / outcomes.FILE).read_bytes(), before)

    def test_a_damaged_file_is_never_read_as_empty_or_written_over(self):
        path = self.home / outcomes.FILE
        for damage in ("{", "[]", '{"tasks": []}', '{"tasks": {"a": {"active": "ten"}}}'):
            path.write_text(damage, encoding="utf-8")
            with self.subTest(damage):
                with self.assertRaises(Stop):
                    outcomes.said(self.home)
                with self.assertRaises(Stop):
                    outcomes.record(self.home, "a", FULL)
                self.assertEqual(path.read_text(encoding="utf-8"), damage)


class Net(unittest.TestCase):
    def test_time_is_saved_only_by_complete_figures_for_a_finished_and_right_task(self):
        def without(*names, **changed):
            return dict({key: value for key, value in FULL.items() if key not in names}, **changed)

        for outcome, mine, expected in (
                ("accepted", FULL, 25), ("answered", FULL, 25), ("accepted", None, None),
                ("accepted", without("active"), None), ("accepted", without("result"), None), ("accepted", without("usual", "usual_from"), None),
                ("open", FULL, None),  # Not accepted yet: nothing was gained, and it is not over.
                ("accepted", without(result="wrong"), -15), ("accepted", without(result="false_check"), -15),
                ("unfinished", FULL, -15), ("unfinished", without("result", "usual", "usual_from"), -15), ("nothing", FULL, -15)):
            with self.subTest(outcome=outcome, mine=mine):
                self.assertEqual(outcomes.net(task(outcome=outcome), mine), expected)

    def test_nothing_recorded_is_said_so_and_never_shown_as_saved(self):
        sums = outcomes.total([task("a"), task("b", "unfinished", seconds=None, calls=None, stops=None)], {})
        self.assertEqual((sums["accepted"], sums["tried"], sums["seconds"], sums["net"], sums["active"]), (1, 2, 60, None, None))
        self.assertEqual(board.net_words(sums)[0], "not recorded")
        self.assertEqual((board.right_words(sums), board.problems_words(sums), board.minutes(sums["active"])), ("not recorded",) * 3)
        self.assertEqual(board.spent(outcomes.total([], {})["seconds"]), "not recorded")

    def test_a_loss_is_a_loss_and_every_figure_names_what_it_rests_on(self):
        sums = outcomes.total([task("a"), task("b"), task("c", "open"), task("d", "answered", change=False)],
                              {"a": FULL, "b": {"result": "wrong", "active": 60}, "c": {"result": "false_check", "active": 5}})
        self.assertEqual((sums["net"], sums["netted"], sums["active"], sums["timed"]), (-35, 2, 75, 3))
        words, basis = board.net_words(sums)
        self.assertEqual(words, "35 min lost")
        self.assertIn("2 of 4 tasks", basis)
        self.assertIn("estimate", basis)
        self.assertEqual(board.right_words(sums), "1 of 2, 1 not said")
        self.assertEqual(board.problems_words(sums), "1 wrong, 1 verified but wrong")  # Also what was noticed before accepting.
        self.assertEqual((sums["asked"], sums["answered"], sums["tried"], sums["open"]), (1, 1, 3, 1))


class Costs(pages.Cards):
    def test_a_tasks_cost_is_what_its_records_say(self):
        key = self.chat()
        self.ws.send(key, scripted.REPEATS)
        self.ws.send(key, "Only the same recipe counts.")
        turn = self.ws.view(key)["turns"][-1]
        events = [json.loads(line) for line in (turn["run_directory"] / "events.jsonl").read_text(encoding="utf-8").splitlines()]
        cost = outcomes.cost(turn)
        self.assertEqual(cost["calls"], turn["run"]["model_calls"] + turn["turn"]["model_calls"])
        self.assertEqual(cost["stops"], sum(event["stage"] == "needs_input" for event in events))
        self.assertGreaterEqual(cost["stops"], 1)
        self.assertIsNone(cost["tokens"])  # The scripted model reports none.

    def test_waiting_for_the_person_is_not_work_and_a_lost_log_is_not_zero(self):
        with tempfile.TemporaryDirectory() as folder:
            rows = [("10:00:00", "started"), ("10:00:30", "needs_input"), ("12:00:00", "resumed"), ("12:00:10", "blocked"),
                    ("13:00:00", "resumed"), ("13:00:05", "ready"), ("15:00:00", "accepted")]
            path = Path(folder) / "events.jsonl"
            path.write_text("".join(json.dumps({"time": f"2024-03-01T{at}+00:00", "stage": stage}) + "\n" for at, stage in rows)
                            + '{"time": "2024-', encoding="utf-8")
            self.assertEqual(outcomes._spent(folder), (45.0, 2))
            path.unlink()
            self.assertIsNone(outcomes._spent(folder))

    def test_each_project_counts_its_own_tasks_and_what_came_of_them(self):
        key = self.chat()
        self.ws.send(key, scripted.ASK)
        self.ws.send(key, "Implement option 2")
        run = self.run_of(key)
        self.ws.send(self.chat("reading-room"), "How are the shelves kept?")
        sums = outcomes.total(self.card()["tasks"], {})
        self.assertEqual((sums["tried"], sums["accepted"], sums["open"], sums["asked"], sums["answered"]), (1, 0, 1, 1, 1))
        self.ws.accept("pantry-planner", run["id"], run["commit"])
        sums = outcomes.total(self.card()["tasks"], {})
        self.assertEqual((sums["accepted"], sums["open"]), (1, 0))
        other = outcomes.total(self.card("reading-room")["tasks"], {})
        self.assertEqual((other["tried"], other["asked"]), (0, 1))

    def test_every_state_that_waits_says_what_to_do_next(self):
        self.ws.send(self.chat(), scripted.REPEATS)
        self.assertEqual(self.card()["next"], "Answer the question.")
        for status, words in (({"key": "ready"}, "Review it"), ({"key": "ready", "blocked": True}, "See why"),
                              ({"key": "needs_answer", "approval": True}, "approve"), ({"key": "review_blocked"}, "abandon"),
                              ({"key": "stopped", "continuable": True}, "Continue"), ({"key": "stopped"}, "new chat"),
                              ({"key": "stopped", "revalidate": True}, "present settings")):
            self.assertIn(words, board.next_step({"status": status}))
        for status in ({"key": "answered"}, {"key": "stopped", "abandoned": True}, {"key": "checking", "live": True}):
            self.assertEqual(board.next_step({"status": status}), "")


class Recording(pages.Page):
    def widget(self, kind, prefix):
        found, = [item for item in getattr(self.at, kind) if (item.key or "").startswith(prefix)]
        return found

    def test_the_person_records_how_it_went_and_the_board_counts_it(self):
        key, run = self.change()
        self.ws.accept("pantry-planner", run["id"], run["commit"])
        self.show()
        self.assertIn("1 of 1", self.written())
        self.assertIn("Needs your minutes", self.written())
        self.press("open-pantry-planner")
        self.assertIn("What it took", self.written())
        self.press("record-open")
        self.widget("radio", "rec-result-").set_value("right")
        self.widget("number_input", "rec-active-").set_value(10)
        self.widget("number_input", "rec-usual-").set_value(30)
        save, = [button for button in self.at.button if button.label == "Save"]
        save.click().run()
        self.assertIn("measured or is an estimate", " ".join(error.value for error in self.at.error))
        self.assertEqual(outcomes.said(self.home), {})
        self.widget("radio", "rec-source-").set_value("measured")
        save, = [button for button in self.at.button if button.label == "Save"]
        save.click().run()
        self.assertEqual([e.value for e in self.at.exception], [])
        turn = self.ws.view(key)["turns"][-1]["id"]
        self.assertEqual({name: outcomes.said(self.home)[turn][name] for name in ("result", "active", "usual", "usual_from")},
                         {"result": "right", "active": 10, "usual": 30, "usual_from": "measured"})
        self.press("home")
        self.assertIn("20 min saved", self.written())
        self.assertFalse(RUNNER.jobs())

    def test_an_earlier_task_of_a_chat_can_be_recorded_from_its_details(self):
        key, _ = self.change()
        first = self.ws.view(key)["turns"][0]["id"]
        self.show()
        self.press("open-pantry-planner")
        self.at.session_state["sheet"], self.at.session_state["sheet_task"] = "task", first
        self.show()
        self.press("record-here")
        self.assertEqual(self.at.session_state["recording"], first)

    def test_a_damaged_record_is_said_and_offers_no_form(self):
        self.change()
        (self.home / outcomes.FILE).write_text("{", encoding="utf-8")
        self.show()
        self.assertIn("cannot be read", " ".join(error.value for error in self.at.error))
        self.press("open-pantry-planner")
        self.assertEqual(self.keys("record-"), [])


if __name__ == "__main__":
    unittest.main()
