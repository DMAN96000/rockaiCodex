"""What came of each task: the figures from RockFlow's own records, what the person adds, and that nothing is claimed
without a record. Scripted models; Git, checks and records are real."""
import json
from pathlib import Path
import subprocess
import sys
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

    def test_saves_of_two_dashboards_keep_both_records(self):
        code = ("import sys, time\nfrom rockflow import outcomes\nread = outcomes._read\n"
                "outcomes._read = lambda home: (read(home), time.sleep(0.4))[0]\n"
                "for _ in range(50):\n    try:\n        outcomes.record(sys.argv[1], sys.argv[2], {'active': 1})\n        break\n"
                "    except outcomes.Stop:\n        time.sleep(0.1)\n")
        both = [subprocess.Popen([sys.executable, "-c", code, str(self.home), name], cwd=Path(__file__).parents[1]) for name in "ab"]
        self.assertEqual([one.wait(30) for one in both], [0, 0])
        self.assertEqual(sorted(outcomes.said(self.home)), ["a", "b"])

    def test_what_it_solved_and_who_uses_it_are_kept_apart_and_only_in_the_persons_words(self):
        outcomes.record(self.home, "a", {"solved": "  Doubled\ndinners "})
        self.assertEqual(outcomes.used(self.home), {})  # A solved problem does not say that anybody uses it.
        outcomes.record_use(self.home, "garden", "Two people at the front desk")
        outcomes.record(self.home, "b", {"active": 3})
        self.assertEqual(outcomes.said(self.home)["a"]["solved"], "Doubled dinners")
        self.assertEqual(outcomes.used(self.home)["garden"]["used"], "Two people at the front desk")
        for bad in ("x" * 201, "\ud800", 7):
            with self.assertRaises(Stop):
                outcomes.record_use(self.home, "garden", bad)
            with self.assertRaises(Stop):
                outcomes.record(self.home, "a", {"solved": bad})
        outcomes.record_use(self.home, "garden", " ")
        self.assertEqual((outcomes.used(self.home), sorted(outcomes.said(self.home))), ({}, ["a", "b"]))

    def test_a_damaged_file_is_never_read_as_empty_or_written_over(self):
        path = self.home / outcomes.FILE
        for damage in ("{", "[]", '{"tasks": []}', '{"tasks": {"a": {"active": "ten"}}}', '{"tasks": {}, "projects": {"a": {}}}'):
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
                ("accepted", FULL, 30), ("answered", FULL, 30), ("accepted", None, None),
                ("accepted", without("active"), None), ("accepted", without("result"), None), ("accepted", without("usual", "usual_from"), None),
                ("accepted", without("upkeep"), None),  # Not said is not 0.
                ("open", FULL, None),  # Not accepted yet: nothing was gained, and it is not over.
                ("accepted", without(result="wrong"), -10), ("accepted", without(result="false_check"), -10),
                ("unfinished", FULL, -10), ("unfinished", without("result", "usual", "usual_from"), -10), ("nothing", FULL, -10),
                ("revised", FULL, -10)):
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
        self.assertIn("5 min on RockFlow itself", basis)
        self.assertIn("estimate", basis)
        self.assertEqual(board.right_words(sums), "1 of 2, 1 not said")
        self.assertEqual(board.problems_words(sums), "1 wrong, 1 verified but wrong")  # Also what was noticed before accepting.
        self.assertEqual((sums["asked"], sums["answered"], sums["tried"], sums["open"]), (1, 1, 3, 1))


    def test_upkeep_comes_off_whatever_became_of_the_task_it_was_recorded_with(self):
        sums = outcomes.total([task("a"), task("b", "open")], {"a": FULL, "b": {"upkeep": 100}})
        self.assertEqual((sums["net"], sums["upkeep"]), (-75, 105))
        self.assertIsNone(outcomes.total([task("b", "open")], {"b": {"upkeep": 100}})["net"])

    def test_work_on_rockflow_itself_is_upkeep_and_never_a_result(self):
        own = [task("r"), task("s")]
        sums = outcomes.total([task("a")], {"a": FULL, "r": FULL}, own)
        self.assertEqual((sums["tried"], sums["accepted"], sums["active"], sums["upkeep"], sums["net"]), (1, 1, 10, 20, 10))
        self.assertIn("1 task on RockFlow itself has no minutes", board.net_words(sums)[1])

    def test_a_sum_over_some_tasks_says_how_many(self):
        sums = outcomes.total([task("a"), task("b", seconds=None)], {})
        self.assertEqual((sums["seconds"], sums["known"]["seconds"], sums["known"]["calls"]), (60, 1, 2))
        self.assertEqual(board.partly("1m 0s", 1, 2), "1m 0s, from 1 of 2 tasks")
        self.assertEqual((board.partly("6", 2, 2), board.partly("not recorded", 0, 2)), ("6", "not recorded"))


class Costs(pages.Cards):
    def log(self, folder, *rows):
        (Path(folder) / "events.jsonl").write_text("".join(json.dumps(dict(
            time=f"2024-03-{at}+00:00", stage=stage, **more)) + "\n" for at, stage, more in rows), encoding="utf-8")

    def test_time_after_a_crash_is_not_work(self):
        with tempfile.TemporaryDirectory() as folder:
            self.log(folder, ("01T10:00:00", "started", {}), ("01T10:00:30", "edit_start", {}), ("02T09:00:00", "git", {}),
                     ("02T09:00:01", "git_result", {}), ("02T09:00:01", "resumed", {}), ("02T09:00:11", "ready", {}))
            self.assertEqual(outcomes._spent(folder), (40.0, 1))  # The person had to continue it: that is a stop.

    def test_tokens_are_given_only_when_every_call_reported_them(self):
        with tempfile.TemporaryDirectory() as folder:
            told = {"usage": {"total_tokens": 100}}
            pair = [("01T10:00:00", "model_call", {}), ("01T10:00:01", "model_transport", told)]
            self.log(folder, *pair, *pair)
            self.assertEqual(outcomes._tokens(folder), 200)
            for lost in ([("01T10:00:02", "model_call", {}), ("01T10:00:03", "model_transport", {})], [("01T10:00:02", "model_call", {})]):
                self.log(folder, *pair, *lost)
                self.assertIsNone(outcomes._tokens(folder))

    def test_a_total_the_provider_left_out_is_added_up_and_a_part_is_called_a_part(self):
        pair = lambda usage: [("01T10:00:00", "model_call", {}), ("01T10:00:01", "model_transport", {"usage": usage} if usage else {})]
        with tempfile.TemporaryDirectory() as folder:
            self.log(folder, *pair({"prompt_tokens": 90, "completion_tokens": 10}))
            self.assertEqual(outcomes._tokens(folder), 100)
            self.log(folder, *pair({"prompt_tokens": 90}))
            self.assertIsNone(outcomes._tokens(folder))
            self.log(folder, *pair({"total_tokens": 1200}), *pair(None))
            calls, found = outcomes._reported(folder)
        said = lambda **spent: outcomes.tokens_shown(dict(dict(tokens=None, token_calls=[0, []]), **spent))
        self.assertEqual(said(token_calls=[calls, [n for n in found if n]]), "at least 1,200 (1 of 2 calls reported)")
        self.assertEqual(said(token_calls=[5, []]), "not reported by the model connection")
        self.assertEqual((said(), said(tokens=1200)), ("not recorded", "1,200"))

    def test_a_lost_log_of_one_run_leaves_no_total_that_looks_complete(self):
        key = self.chat()
        self.ws.send(key, scripted.REPEATS)
        self.ws.send(key, "Only the same recipe counts.")
        turn = self.ws.view(key)["turns"][-1]
        (turn["run_directory"] / "events.jsonl").unlink()
        cost = outcomes.cost(turn)
        self.assertEqual((cost["seconds"], cost["stops"]), (None, None))
        self.assertIsNotNone(cost["calls"])  # From the run record itself.

    def accepted(self):
        key = self.chat()
        self.ws.send(key, scripted.ASK)
        self.ws.send(key, "Implement option 2")
        run = self.run_of(key)
        self.ws.accept("pantry-planner", run["id"], run["commit"])
        return key

    def test_what_was_accepted_or_answered_stays_so_under_later_settings(self):
        self.accepted()
        config = Path(self.ws.project("pantry-planner")["config"])
        value = json.loads(config.read_text(encoding="utf-8"))
        value["checks"][0]["timeout"] = value["checks"][0].get("timeout", 60) + 7
        config.write_text(json.dumps(value), encoding="utf-8")
        sums = outcomes.total(self.card()["tasks"], {})
        self.assertEqual((sums["accepted"], sums["tried"], sums["answered"], sums["asked"]), (1, 1, 1, 1))

    def test_a_running_chat_keeps_its_earlier_results_on_a_page_opened_meanwhile(self):
        key = self.accepted()
        job = dict(conversation=key, project="pantry-planner", waiting=True)
        card = board.Reader().project(self.ws, self.ws.project("pantry-planner"), [job])
        sums = outcomes.total(card["tasks"], {})
        self.assertEqual((sums["accepted"], sums["answered"], len(card["finished"])), (1, 1, 1))

    def test_a_change_that_came_in_through_its_revision_waits_for_nobody(self):
        def turn(name, status, prior=None, accepted=False):
            run = {"id": "run-" + name, "status": status, "model_calls": 1, "trigger": {"prior_change": {"id": "run-" + prior}} if prior else None}
            if accepted:
                run["acceptance"] = {"status": "accepted"}
            return dict(id=name, title=name, directory=self.home / name, turn={"status": "dispatched"}, run=run, status={"key": "ready"})

        first, second = turn("a", "ready"), turn("b", "ready", "a")
        self.assertEqual([row["outcome"] for row in outcomes.rows([first, second], board.is_change)], ["open", "open"])
        third = turn("c", "ready", "b", accepted=True)
        self.assertEqual([row["outcome"] for row in outcomes.rows([first, second, third], board.is_change)], ["revised", "revised", "accepted"])

    def test_a_change_merged_outside_rockflow_is_not_still_open(self):
        key = self.chat()
        self.ws.send(key, scripted.ASK)
        self.ws.send(key, "Implement option 2")
        run = self.run_of(key)
        repo = json.loads(Path(self.ws.project("pantry-planner")["config"]).read_text(encoding="utf-8"))["repo"]
        subprocess.run(["git", "-C", str(Path(self.ws.project("pantry-planner")["config"]).parent / repo), "merge", "-q", "--ff-only",
                        run["commit"]], check=True)
        sums = outcomes.total(self.card()["tasks"], {})
        self.assertEqual((sums["accepted"], sums["open"]), (1, 0))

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
        self.widget("number_input", "rec-upkeep-").set_value(0)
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

    def test_who_uses_it_is_not_recorded_until_the_person_says_so(self):
        key, run = self.change()
        self.ws.accept("pantry-planner", run["id"], run["commit"])
        outcomes.record(self.home, self.ws.view(key)["turns"][-1]["id"], {"solved": "Doubled dinners"})
        self.show()
        self.assertIn("In use: not recorded", self.written())
        self.assertTrue([button for button in self.at.button if "Solved: Doubled dinners" in button.label])
        self.press("open-pantry-planner")
        self.press("note-open")
        self.at.text_input(key="note-pantry-planner").set_value("Both cooks")
        save, = [button for button in self.at.button if button.label == "Save"]
        save.click().run()
        self.assertEqual([e.value for e in self.at.exception], [])
        self.press("home")
        self.assertIn("In use: Both cooks (your note", self.written())

    def test_rockflows_own_source_is_counted_apart(self):
        self.change()
        own = Path(self.ws.project("pantry-planner")["repo"]) / "rockflow"
        self.show()
        self.assertNotIn("Work on RockFlow itself", self.written())
        own.mkdir()
        for name in ("engine.py", "release.py"):
            (own / name).touch()
        self.show()
        self.assertIn("Work on RockFlow itself", self.written())
        self.assertIn("So far only work on RockFlow itself: 2 tasks", self.written())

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
