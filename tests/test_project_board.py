"""The project board and a project's dashboard: what they say about a task, and that opening, switching, writing,
copying and stopping reach the right project and no other. Scripted models; Git, checks and records are real."""
import copy
from dataclasses import replace
import html
import importlib.util
import json
import os
from pathlib import Path
import re
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from example.dashboard import scripted
from rockflow import capacity, release
from rockflow.core import LocalRunner, load, save
from rockflow.dashboard import board, drafts, theme
from rockflow.git import GitRepo
from rockflow.workspace import RUNNER, STOPPED, task_status
from test_two_projects import TwoProjects

FAST = "Implement option 2"


class Cards(TwoProjects):
    def card(self, project="pantry-planner", reader=None):
        jobs = self.runner.jobs()
        item = next(item for item in self.ws.projects() if item["id"] == project)
        return (reader or board.Reader()).project(self.ws, item, jobs)


class Records(Cards):
    """The words and marks of the pages, from the records of a real change and from copies with one thing altered."""

    def setUp(self):
        super().setUp()
        self.key = self.chat()
        self.ws.send(self.key, scripted.REPEATS)
        self.ws.send(self.key, "Only the same recipe counts.")
        self.view = self.ws.view(self.key)["turns"][-1]
        self.view["status"] = task_status(self.view)

    def altered(self, change):
        view = copy.deepcopy(self.view)
        change(view["run"])
        view["status"] = task_status(view)
        return view

    def test_a_finished_change_shows_each_check_with_its_recorded_result(self):
        rows = board.check_rows(self.view)
        self.assertEqual([(row["name"], row["state"], row["text"]) for row in rows], [
            ("Original code's tests", "pass", "3 tests passed before the change, 1 skipped"),
            ("New test fails before the change", "pass", "1 test failed on the original, as it should"),
            ("New test passes after the change", "pass", "1 test passed"),
            ("Full test run", "pass", "4 passed, 1 skipped")])
        self.assertEqual(board.checks_done(rows), "4 of 4 done")
        self.assertEqual(board.progress(self.view), [(part, "done") for part in board.PARTS])

    def test_a_check_that_did_not_run_never_looks_passed(self):
        def nothing(run):
            run["attempts"][-1].update(checks=[], proof=None)
            run.update(baseline_checks={}, status="interrupted", error="Stopped")

        def of_another_revision(run):
            run.update(checkpoint="0" * 40, status="interrupted", error="Stopped")

        def awaiting_approval(run):
            run.update(test_review_tree=run["candidate_tree"], status="needs_input")

        for change in (nothing, of_another_revision, awaiting_approval):
            with self.subTest(change.__name__):
                view = self.altered(change)
                rows = board.check_rows(view)
                self.assertEqual([row["state"] for row in rows[1:]], ["todo"] * 3)
                self.assertNotIn("passed", " ".join(row["text"] for row in rows[1:]))
                parts = dict(board.progress(view))
                self.assertNotIn("done", [parts[part] for part in ("Checks", "Review", "Ready")])
        self.assertEqual({row["state"] for row in board.check_rows(self.altered(nothing))}, {"todo"})
        self.assertEqual(board.checks_done(board.check_rows(self.altered(nothing))), "0 of 4 done")

    def test_a_run_of_some_of_the_checks_is_never_the_full_run(self):
        def second_missing(run):  # As the engine leaves it when a task is stopped between two checks.
            run["selected_checks"].append(dict(run["selected_checks"][0], name="second suite"))
            run["attempts"][-1].update(review=None, proof=None)
            run.pop("regression_coverage")
            run.update(status="interrupted")

        def failed_only(run):
            run["attempts"][-1]["checks"][0].update(narrowed=["test_planner.py"])
            run.update(status="interrupted")

        def focused(run):
            run["attempts"][-1]["checks"][0].update(coverage="Only the tests of the planner ran; the other 40 did not run.")
            run.pop("regression_coverage")
            run.update(status="blocked")

        def exit_status(run):
            for name in ("tests_run", "inventory_complete", "test_counts"):
                run["attempts"][-1]["checks"][0].pop(name, None)
            run.pop("regression_coverage")
            run.update(status="blocked")

        for change, state, text in ((second_missing, "todo", "1 of 2 checks finished"), (failed_only, "todo", "0 of 1 checks finished"),
                                    (focused, "warn", "Only part of the tests ran: 4 passed, 1 skipped"),
                                    (exit_status, "warn", "The check ended well but reported no tests")):
            with self.subTest(change.__name__):
                view = self.altered(change)
                self.assertEqual((board.check_rows(view)[-1]["state"], board.check_rows(view)[-1]["text"]), (state, text))
                if state == "todo":
                    self.assertNotIn("done", [dict(board.progress(view))[part] for part in ("Checks", "Review", "Ready")])

        def under_review(run):  # Every test it found was accounted for, before the claim is recorded.
            run.pop("regression_coverage")
            run.update(status="running")

        self.assertEqual(board.check_rows(self.altered(under_review))[-1]["state"], "pass")

    def test_reading_files_in_a_later_step_does_not_go_back_to_the_plan(self):
        view = self.altered(lambda run: run.update(status="running"))
        view["status"] = {"key": "investigating", "detail": "Reading locally", "live": True}
        self.assertEqual(dict(board.progress(view))["Review"], "now")
        view["run"]["attempts"][-1]["checks"] = []
        self.assertEqual((dict(board.progress(view))["Plan"], dict(board.progress(view))["Change"]), ("done", "now"))
        view["status"]["detail"] = "Planning the change"
        self.assertEqual(dict(board.progress(view))["Plan"], "now")

    def test_a_request_that_needed_no_change_did_not_fail(self):
        view = self.altered(lambda run: run.update(status="no_change", attempts=[], commit=None))
        self.assertEqual((board.progress(view), board.check_rows(view)), (None, []))

    def test_the_original_codes_tests_are_named_while_they_run(self):
        view = self.altered(lambda run: run.update(
            attempts=[], baseline_checks={}, checkpoint=None, candidate_tree=None, commit=None, status="running"))
        view["status"] = {"key": "checking", "detail": "Running the checks · 3 tests · 4s elapsed", "live": True}
        self.assertEqual(board.explanation(view), "Running the original code's tests · 3 tests · 4s elapsed.")
        self.assertEqual([row["text"] for row in board.check_rows(view)], ["Running now"] + ["Not run yet"] * 3)
        self.assertNotIn("done", [state for part, state in board.progress(view) if part != "Plan"])

    def test_failed_and_skipped_checks_are_told_apart_from_passed_ones(self):
        def failed(run):
            run["attempts"][-1]["checks"][0].update(code=1, status="failed")
            run.update(status="blocked", error="Checks failed")

        def skipped(run):
            for row in run["attempts"][-1]["checks"]:
                row.update(tests_skipped=row["tests_run"])

        def passes_already(run):
            for pair in run["attempts"][-1]["proof"]["comparisons"]:
                for case in pair["cases"].values():
                    case.update(baseline="ok")

        def still_fails(run):
            for pair in run["attempts"][-1]["proof"]["comparisons"]:
                for case in pair["cases"].values():
                    case.update(candidate="FAIL")

        self.assertEqual(board.check_rows(self.altered(failed))[-1]["state"], "fail")
        self.assertEqual(dict(board.progress(self.altered(failed)))["Checks"], "stop")
        self.assertEqual(board.check_rows(self.altered(skipped))[-1]["state"], "warn")
        self.assertNotEqual(dict(board.progress(self.altered(skipped)))["Checks"], "done")
        self.assertEqual(board.check_rows(self.altered(passes_already))[1]["state"], "warn")
        self.assertEqual(board.check_rows(self.altered(still_fails))[2]["state"], "fail")

    def test_a_change_that_needs_no_new_test_is_not_shown_as_tested_by_one(self):
        key = self.chat()
        self.ws.send(key, scripted.ASK)
        self.ws.send(key, FAST)
        view = self.ws.view(key)["turns"][-1]
        view["status"] = task_status(view)
        rows = board.check_rows(view)
        self.assertEqual([row["state"] for row in rows], ["pass", "none", "pass", "pass"])
        self.assertEqual(board.checks_done(rows), "3 of 3 done")

    def test_a_question_has_no_progress_and_no_checks(self):
        key = self.chat()
        self.ws.send(key, scripted.ASK)
        question = self.ws.view(key)["turns"][0]
        question["status"] = task_status(question)
        self.assertEqual((board.progress(question), board.check_rows(question)), (None, []))
        self.assertEqual(board.explanation(question), "Answered. It changed nothing.")

    def test_a_project_is_as_its_newest_records_say(self):
        reader = board.Reader()
        self.assertEqual((self.card(reader=reader)["state"], self.card("reading-room")["state"]), ("ready", "idle"))
        run = self.view["run"]
        # The branch moves on without any record changing: the card asks again whether the change can be accepted.
        repo = GitRepo(self.root / "demo/pantry-planner")
        repo.git("commit", "--allow-empty", "-m", "Elsewhere")
        card = self.card(reader=reader)
        self.assertEqual(card["state"], "needs")
        self.assertIn("main has moved", card["line"])
        repo.git("reset", "--hard", "HEAD~1")
        # A newer question does not hide a finished change that still waits for its decision.
        self.ws.send(self.chat(), scripted.ASK)
        card = self.card(reader=reader)
        self.assertEqual((card["state"], card["conversation"]), ("ready", self.key))
        self.assertEqual(card["finished"], [])
        self.ws.accept("pantry-planner", run["id"], run["commit"])
        card = self.card(reader=reader)
        self.assertEqual((card["state"], [row["commit"] for row in card["finished"]]), ("idle", [run["commit"]]))
        self.assertEqual([row["project"] for row in board.finished([card])], ["pantry-planner"])

    def test_what_waits_for_the_person_is_counted_wherever_it_is(self):
        waiting = self.chat()
        time.sleep(1.1)  # Chats are ordered by the second they were used in.
        self.ws.send(waiting, scripted.REPEATS)  # It asks which repeats count.
        card = self.card()
        self.assertEqual((card["state"], card["conversation"], card["more"]), ("needs", waiting, 1))
        self.assertEqual(board.headline([card]), "2 changes need you" if all(w["change"] for w in card["waiting"]) else "2 tasks need you")
        # A newer answered question hides neither, and nor does one asked after the finished change in its own chat.
        self.ws.send(self.chat(), scripted.ASK)
        self.ws.send(self.key, scripted.ASK)
        card = self.card()
        self.assertEqual({(row["conversation"], row["state"], row["earlier"]) for row in card["waiting"]},
                         {(waiting, "needs", False), (self.key, "ready", True)})
        self.assertIn("2 ", board.headline([card]))

    def test_a_message_that_stopped_before_it_was_recorded_is_on_its_card(self):
        key = self.chat("reading-room")
        item = next(item for item in self.ws.projects() if item["id"] == "reading-room")
        card = board.Reader().project(self.ws, item, [], {key: "Model X is not available."})
        self.assertEqual((card["state"], card["conversation"], card["line"]), ("stopped", key, "Model X is not available."))
        self.assertEqual(board.headline([card]), "1 task stopped")

    def test_damaged_records_are_said_on_their_own_card_only(self):
        path = self.view["run_directory"] / "run.json"
        kept = load(path)
        for damage in ([1], dict(kept, attempts=None), {k: v for k, v in kept.items() if k != "id"},
                       dict(kept, acceptance={"status": "accepted"})):
            path.write_text(json.dumps(damage), encoding="utf-8")
            card = self.card()
            self.assertNotIn(card["state"], ("ready", "idle"))
            self.assertIn("cannot be read", card["line"])
            self.assertEqual(self.card("reading-room")["state"], "idle")

    def test_a_project_that_cannot_start_says_why(self):
        entries = load(self.home / "projects.json")
        entries["projects"].append({"id": "lost", "config": str(self.root / "nowhere.json")})
        save(self.home / "projects.json", entries)
        card = self.card("lost")
        self.assertEqual((card["state"], card["task"]), ("error", None))
        self.assertTrue(card["line"])

    def test_the_headline_counts_what_the_cards_show(self):
        def card(state, task=None):
            waits = [{"change": board.is_change(task)}] if state in ("needs", "ready") else []
            return {"state": state, "task": task, "waiting": waits, "more": 0}

        for cards, said in (
                ([], "No projects yet"),
                ([card("idle")], "Nothing needs you, and nothing is running"),
                ([card("ready", self.view), card("working"), card("working"), card("idle")], "1 change needs you, 2 are running"),
                ([card("needs", self.view), card("ready", self.view)], "2 changes need you"),
                ([card("working"), card("waiting")], "1 task is running, 1 is waiting"),
                ([card("stopped", self.view), card("error")], "1 task stopped, 1 project cannot start")):
            self.assertEqual(board.headline(cards), said)

    def test_every_state_has_its_mark_and_what_waits_for_the_person_comes_first(self):
        def mark(state, waits=(), key=None, **status):
            task = {"status": dict(status, key=key)} if key else None
            return board.mark({"state": state, "task": task, "waiting": [{"state": item} for item in waits]})

        self.assertEqual(set(board.MARKS), set(board.STATES))
        for state, kind in (("error", "stopped"), ("stopped", "stopped"), ("needs", "needs"), ("ready", "done"), ("working", "working"),
                            ("stopping", "working"), ("waiting", "idle"), ("idle", "idle")):
            self.assertEqual(mark(state), (kind, board.STATES[state][0]))
        self.assertEqual(mark("working", ["ready"]), ("working", "Working"))  # Only an unanswered question comes before the ring.
        self.assertEqual(mark("working", ["ready", "needs"]), ("needs", "Needs you, working"))
        self.assertEqual(mark("waiting", ["needs"]), ("needs", "Needs you"))
        self.assertEqual(mark("ready", ["ready", "needs"]), ("needs", "Needs you"))
        self.assertEqual(mark("stopped", ["needs"])[0], "stopped")
        for key in ("answered", "accepted", "no_change"):
            self.assertEqual(mark("idle", key=key), ("done", "Done"))
        self.assertEqual(mark("idle", key="accepted", undone=True), ("idle", "Nothing running"))
        self.assertEqual(mark("idle", key="stopped", abandoned=True), ("idle", "Nothing running"))

    def test_the_marks_of_real_records(self):
        self.assertEqual(board.mark(self.card())[0], {"ready": "done", "needs": "needs"}[self.card()["state"]])
        self.assertEqual(board.mark(self.card("reading-room")), ("idle", "Nothing running"))
        self.ws.send(self.ws.create_conversation("reading-room")["id"], "Look?")
        self.assertEqual(board.mark(self.card("reading-room")), ("done", "Done"))

    def test_time_is_said_as_a_person_says_it(self):
        start = "2024-03-01T10:00:00+00:00"
        for end, said in (("2024-03-01T10:00:42+00:00", "42s"), ("2024-03-01T10:03:05+00:00", "3m 5s"),
                          ("2024-03-01T12:20:00+00:00", "2h 20m"), ("not a time", "")):
            self.assertEqual(board.elapsed(start, end), said)
        self.assertEqual(board.elapsed(None), "")

    def test_the_preview_is_the_start_of_the_change_and_says_what_is_left(self):
        diff = "diff --git a/x b/x\nindex 1..2\n--- a/x\n+++ b/x\n@@ -1,9 +1,9 @@\n" + "".join(f" l{n}\n" for n in range(6)) \
            + "-old\n+new\n" + "".join(f" t{n}\n" for n in range(30))
        shown, more = board.excerpt(diff)
        self.assertIn("-old\n+new", shown)
        self.assertEqual(len(shown.splitlines()), 14)
        self.assertGreater(more, 0)
        self.assertEqual(board.excerpt(""), ("", 0))


class Problems(unittest.TestCase):
    def test_a_project_that_cannot_start_says_what_is_wrong_in_plain_words(self):
        whole = {"repo": "r", "storage": "s", "base": "main", "write": ["*"], "checks": "none"}
        with tempfile.TemporaryDirectory() as folder:
            config = Path(folder) / "project.json"
            for text, words, step in (
                    (None, "not there any more", "Put the file back"), ('{"repo": "x"\n "base": 1}', "near line 2", "Correct its settings file"),
                    ("[]", "does not describe a project", "Correct"), ("{}", "does not say anything", "add it again"),
                    ('{"repo": "r", "base": "main", "checks": []}', "do not say where RockFlow keeps its work or which files", "Add that"),
                    (json.dumps({**whole, "checks": None, "base": "main"}).replace(', "checks": null', ""), "do not say which checks to run.", "Add"),
                    (json.dumps(whole), "not valid", "Correct")):
                with self.subTest(text):
                    config.write_text(text, encoding="utf-8") if text is not None else None
                    line, following = board.plain_problem({"config": config})
                    self.assertIn(words, line)
                    self.assertIn(step, following)
                    self.assertNotIn(folder, line + following)


class Stopping(TwoProjects):
    def test_stop_ends_one_project_only_and_continue_takes_it_up(self):
        arrived = self.held()
        one, two = self.chat(), self.chat("reading-room")
        self.runner.start(self.ws, one, scripted.ASK)
        self.runner.start(self.ws, two, "How are the shelves kept?")
        self.until(lambda: len(arrived) == 2)
        self.assertTrue(self.runner.stop(one))
        self.assertEqual([job.get("stopping", False) for job in self.runner.jobs()], [True, False])
        self.assertTrue(self.runner.stop(one))  # Asked twice, it is interrupted once.
        self.gate.set()
        self.assertTrue(self.runner.wait(120))
        stopped, other = (self.ws.view(key, self.runner)["turns"][-1]["status"] for key in (one, two))
        self.assertEqual((stopped["key"], stopped["continuable"]), ("stopped", True))
        self.assertEqual(other["key"], "answered")
        self.assertEqual(self.runner.jobs(), [])  # Its place is free, and the same chat goes on.
        self.runner.start(self.ws, one, "continue")
        self.assertTrue(self.runner.wait(120))
        self.assertEqual(self.ws.view(one, self.runner)["turns"][-1]["status"]["key"], "answered")

    def test_a_change_stopped_in_the_middle_keeps_its_checkout_and_touches_no_branch(self):
        reached, original = threading.Event(), scripted.PantryModel._implement

        def slow(ctx):
            reached.set()
            self.gate.wait(60)
            return original(ctx)

        repo = GitRepo(self.root / "demo/pantry-planner")
        before = repo.head("main")
        key = self.chat()
        self.ws.send(key, scripted.ASK)
        with patch.object(scripted.PantryModel, "_implement", staticmethod(slow)):
            self.runner.start(self.ws, key, FAST)
            self.assertTrue(reached.wait(60))
            self.assertTrue(self.runner.stop(key))
            self.gate.set()
            self.assertTrue(self.runner.wait(120))
        turn = self.ws.view(key, self.runner)["turns"][-1]
        self.assertEqual((turn["status"]["key"], turn["run"]["status"]), ("stopped", "interrupted"))
        self.assertTrue(Path(turn["run"]["checkout"]).is_dir())
        self.assertEqual(repo.head("main"), before)
        self.runner.start(self.ws, key, "continue")
        self.assertTrue(self.runner.wait(120))
        self.assertEqual(self.run_of(key)["status"], "ready")

    def test_a_stopped_check_ends_its_program_and_frees_its_place(self):
        started, actual, begun = self.root / "started", LocalRunner.run, []

        def slow(runner, check, snapshot, **options):
            if begun:
                return actual(runner, check, snapshot, **options)
            begun.append(True)
            code = f"import os, time; open({str(started)!r}, 'w').write(str(os.getpid())); time.sleep(60)"
            return actual(runner, replace(check, argv=("{python}", "-c", code)), snapshot, **options)
        key = self.chat()
        with patch.object(LocalRunner, "run", slow):
            self.runner.start(self.ws, key, scripted.MOCKUPS)
            self.until(lambda: started.exists() and started.read_text())
            self.assertTrue(self.runner.stop(key))
            self.assertTrue(self.runner.wait(20))
        with self.assertRaises(ProcessLookupError):
            os.kill(int(started.read_text()), 0)
        self.assertEqual(capacity.SHARED.in_use(), {"model_requests": 0, "checks": 0})
        self.assertEqual(self.run_of(key)["status"], "interrupted")

    def test_nothing_else_can_be_stopped(self):
        self.assertFalse(self.runner.stop("no-such-chat"))
        self.fresh("herb-garden")
        self.held()
        for project in ("pantry-planner", "reading-room"):
            self.runner.start(self.ws, self.chat(project), "Look?")
        waiting = self.chat("herb-garden")
        self.runner.start(self.ws, waiting, "Look?")
        self.assertTrue(self.runner.jobs()[-1]["waiting"])
        self.assertFalse(self.runner.stop(waiting))  # It has not begun: it is taken back with cancel.
        self.assertTrue(self.runner.cancel(waiting))

    def test_a_stop_that_comes_as_the_task_ends_leaves_the_runner_working(self):
        for _ in range(30):
            key, sent = self.chat(), threading.Event()
            with patch.object(type(self.ws), "send", lambda *_, **__: sent.set()):
                self.runner.start(self.ws, key, "Look?")
                sent.wait(10)
                self.runner.stop(key)
                self.assertTrue(self.runner.wait(20))
            self.assertIn(self.runner.errors.get(key), (None, STOPPED))
        self.assertEqual(self.runner.jobs(), [])


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "the optional dashboard needs Streamlit")
class Page(TwoProjects):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        super().setUp()
        environment = patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.home)})
        environment.start()
        self.addCleanup(environment.stop)
        self.addCleanup(lambda: (self.gate.set(), RUNNER.wait(60)))
        self.at = AppTest.from_file(str(Path(release.__file__).parent / "dashboard/app.py"), default_timeout=60)

    def show(self):
        self.at.run()
        self.assertEqual([e.value for e in self.at.exception], [])

    def button(self, key):
        found, = [button for button in self.at.button if button.key == key]
        return found

    def press(self, key):
        self.button(key).click().run()
        self.assertEqual([e.value for e in self.at.exception], [])

    def keys(self, prefix=""):
        return [button.key for button in self.at.button if (button.key or "").startswith(prefix)]

    def written(self):
        return html.unescape(re.sub(r"<[^>]+>", " ", " ".join(item.proto.body for item in self.at.get("html"))))

    def write(self, text):
        self.at.chat_input(key="composer").set_value(text).run()
        self.assertEqual([e.value for e in self.at.exception], [])

    def finish(self):
        self.assertTrue(RUNNER.wait(120))
        self.show()

    def change(self, project="pantry-planner"):
        """A finished change that waits for its decision."""
        key = self.chat(project)
        self.ws.send(key, scripted.ASK)
        self.ws.send(key, FAST)
        return key, self.run_of(key)

    def copied(self):
        return [json.loads(re.search(r"const text = (.*);\n", frame.proto.srcdoc)[1]) for frame in self.at.get("iframe")
                if 'id="copy-all"' in frame.proto.srcdoc]

    def projects(self, entries):
        save(self.home / "projects.json", {"projects": entries})


class Pages(Page):
    def test_what_is_sent_from_a_page_that_is_being_left_starts_nothing(self):
        """The old page stays on screen while the next one loads: here the next one is already chosen on the server."""
        self.show()
        self.press("open-pantry-planner")
        self.at.session_state["project"] = "reading-room"
        self.write("Look?")
        self.assertEqual((RUNNER.jobs(), self.ws.conversations()), ([], []))
        self.assertIn("Nothing was sent", self.at.toast[0].value)
        self.press("home")
        self.at.session_state["board_project"] = "reading-room"
        self.write("Look?")
        self.assertEqual((RUNNER.jobs(), self.ws.conversations()), ([], []))
        self.assertEqual(self.at.session_state["refused"], {"pantry-planner": 1, "board": 1})

    def test_a_finished_change_behind_a_later_question_is_offered_and_opens_at_its_decision(self):
        key, run = self.change()
        self.ws.send(key, scripted.ASK)
        self.show()
        self.assertIn("1 change needs you", self.written())
        self.press("open-pantry-planner")
        self.assertEqual(len(self.keys("accept-open-")), 1)  # The card opens it there too.
        self.press("close-sheet")
        self.assertIn("Also waiting for you", self.written())
        row, = self.keys("waiting-")
        self.press(row)
        accept, = self.keys("accept-open-")
        self.press(accept)
        self.assertEqual(self.at.session_state["accepting"], run["id"])

    def test_the_ring_is_there_from_the_moment_a_message_is_sent_and_never_beside_the_last_answer(self):
        """Until the first record of a message is written, the chat has no turn, or still the one before."""
        held = patch.object(type(self.ws), "send", lambda *_, **__: self.gate.wait(60))
        answered = self.chat("reading-room")
        self.ws.send(answered, "Look?")
        for key, said in ((self.chat(), "Reading your request."), (answered, "Working on your message.")):
            self.gate.clear()
            with held:
                RUNNER.start(self.ws, key, "And now?")
                self.at = type(self.at).from_file(str(Path(release.__file__).parent / "dashboard/app.py"), default_timeout=60)
                self.at.query_params["chat"] = key
                self.show()
                rings = [item.proto.body for item in self.at.get("html") if "rf-now" in item.proto.body]
                self.assertEqual(rings, [f'<p class="rf-now">{said}</p>'])
                self.assertNotIn("Answered. It changed nothing.", self.written())
                self.assertFalse([item.value for item in self.at.markdown if "**Answered**" in item.value])
                self.gate.set()
                RUNNER.wait(60)

    # ------------------------------------------------------------------ the board
    def test_the_board_is_the_first_page_with_one_card_for_each_project(self):
        self.show()
        self.assertIsNone(self.at.session_state["project"])
        self.assertEqual([key for key in self.keys("open-") if key not in ("open-settings", "open-reviews")],
                         ["open-pantry-planner", "open-reading-room"])
        text = self.written()
        self.assertIn("Nothing needs you, and nothing is running", text)
        self.assertEqual(text.count("Nothing running"), 2)
        self.assertNotIn("Finished earlier", text)
        self.assertTrue(self.button("copy-card-off-pantry-planner").disabled)

    def order(self, prefix="open-"):
        return [key[len(prefix):] for key in self.keys(prefix) if key not in ("open-settings", "open-reviews")]

    def test_the_projects_with_the_latest_activity_come_first_everywhere(self):
        self.fresh("herb-garden")
        for item in load(self.home / "projects.json")["projects"]:
            self.assertFalse(self.ws.conversations(item["id"]))
        self.show()
        self.assertEqual(self.order(), ["pantry-planner", "reading-room", "herb-garden"])  # Without any, as registered.
        self.ws.send(self.chat("reading-room"), "Look?")
        self.chat("herb-garden")  # An empty chat is no activity.
        self.press("home")
        self.assertEqual(self.order(), ["reading-room", "pantry-planner", "herb-garden"])
        self.assertEqual(self.order("all-project-"), self.order())
        self.assertEqual(self.order("new-chat-in-"), self.order())
        self.assertEqual(self.at.selectbox(key="board_pick").options, ["reading-room", "pantry-planner", "herb-garden"])
        self.press("open-pantry-planner")
        self.assertEqual(self.order("other-project-"), ["reading-room", "herb-garden"])

    def test_the_order_holds_still_while_the_page_is_open(self):
        self.ws.send(self.chat("reading-room"), "Look?")
        self.show()
        self.assertEqual(self.order(), ["reading-room", "pantry-planner"])
        with patch("rockflow.workspace.now", return_value="2999-01-01T00:00:00+00:00"):
            self.ws.send(self.chat(), scripted.ASK)
        self.show()  # As a refresh in the background draws it.
        self.assertEqual(self.order(), ["reading-room", "pantry-planner"])
        self.press("open-reading-room")
        self.press("home")
        self.assertEqual(self.order(), ["pantry-planner", "reading-room"])

    def test_the_order_also_holds_on_a_page_that_opened_by_itself_after_a_restart(self):
        key = self.chat()
        self.ws.send(key, scripted.ASK)
        self.fresh("herb-garden")
        self.at.query_params["chat"] = key
        self.show()
        self.assertEqual(self.order("other-project-"), ["reading-room", "herb-garden"])
        with patch("rockflow.workspace.now", return_value="2999-01-01T00:00:00+00:00"):
            self.ws.send(self.chat("herb-garden"), "Look?")
        self.show()
        self.assertEqual(self.order("other-project-"), ["reading-room", "herb-garden"])

    def test_a_project_that_works_now_comes_first(self):
        self.ws.send(self.chat("reading-room"), "Look?")
        projects = self.ws.projects()
        job = {"project": "pantry-planner"}
        self.assertEqual([p["id"] for p in board.recent(projects, self.ws.conversations(trashed=False), [job])], ["pantry-planner", "reading-room"])
        self.assertEqual([p["id"] for p in board.recent(projects, self.ws.conversations(trashed=False), [])], ["reading-room", "pantry-planner"])

    def test_one_project_and_none(self):
        entries = load(self.home / "projects.json")["projects"]
        self.projects(entries[:1])
        self.show()
        self.assertEqual([key for key in self.keys("open-") if key == "open-" + entries[0]["id"]], ["open-" + entries[0]["id"]])
        self.assertIn(entries[0]["id"], self.at.chat_input(key="composer").placeholder)  # The page says where it goes.
        self.projects([])
        self.show()
        self.assertIn("first-project", self.keys())
        self.press("first-project")
        self.assertEqual(self.at.session_state["view"], "settings")

    def test_a_project_that_cannot_start_is_shown_with_its_reason_and_takes_no_message(self):
        entries = load(self.home / "projects.json")["projects"]
        self.projects(entries + [{"id": "lost", "config": str(self.root / "nowhere.json")}])
        self.show()
        self.assertIn("1 project cannot start", self.written())
        self.assertIn("Cannot start", self.written())
        self.assertNotIn("lost", self.at.selectbox(key="board_pick").options)
        self.press("open-lost")
        self.assertTrue(self.at.chat_input(key="composer").disabled)
        said = " ".join(error.value for error in self.at.error)
        self.assertIn("not there any more", said)
        self.assertNotIn("nowhere.json", said)  # The exact message and the path are in Details.
        self.assertIn(str(self.root / "nowhere.json"), " ".join(code.value for code in self.at.code))

    def test_a_finished_change_is_opened_from_its_card_and_accepted_only_inside_the_project(self):
        key, run = self.change()
        self.show()
        self.assertIn("1 change needs you", self.written())
        self.assertEqual(self.button("open-pantry-planner").label, "Open to review")
        self.assertEqual(self.button("open-pantry-planner").proto.type, "primary")
        self.assertEqual(self.keys("accept") + self.keys("panel-accept") + self.keys("review-"), [])
        self.press("open-pantry-planner")
        self.assertEqual((self.at.session_state["project"], self.at.session_state["conversation"]), ("pantry-planner", key))
        repo = GitRepo(self.root / "demo/pantry-planner")
        before = repo.head("main")
        self.press("panel-accept")
        self.assertEqual(repo.head("main"), before)  # It opens the same confirmation as ever. Nothing is accepted yet.
        self.press(next(iter(self.keys("accept-confirm-"))))
        self.assertEqual(repo.head("main"), run["commit"])
        self.press("home")
        self.assertIn("Finished earlier", self.written())
        self.press(next(iter(self.keys("finished-"))))
        self.assertEqual((self.at.session_state["project"], self.at.session_state["conversation"]), ("pantry-planner", key))

    # ------------------------------------------------------------------ writing a message
    def test_a_message_on_the_board_needs_a_project_and_is_kept_until_it_has_one(self):
        self.show()
        self.assertIsNone(self.at.selectbox(key="board_pick").value)
        self.write(scripted.ASK)
        self.assertEqual((RUNNER.jobs(), self.ws.conversations("pantry-planner"), self.ws.conversations("reading-room")), ([], [], []))
        self.assertIn("Choose the project this message is for. Nothing was sent.", self.written())
        self.assertEqual(self.marker(), ("board", "0", "1"))  # Refused: the page puts the text back.
        self.at.selectbox(key="board_pick").set_value("reading-room").run()
        self.write("How are the shelves kept?")
        self.finish()
        self.assertEqual(self.ws.conversations("pantry-planner"), [])
        chat, = self.ws.conversations("reading-room")
        self.assertEqual(self.ws.view(chat["id"])["turns"][-1]["message"], "How are the shelves kept?")
        self.assertIsNone(self.at.session_state["project"])  # The board stays open.
        self.assertEqual(self.marker(), ("board", "1", "1"))

    def marker(self):
        body = next(item.proto.body for item in self.at.get("html") if "data-place" in item.proto.body)
        return tuple(re.search(f'data-{name}="([^"]*)"', body)[1] for name in ("place", "sent", "refused"))

    def test_inside_a_project_a_message_goes_there_whatever_the_board_has_chosen(self):
        self.show()
        self.at.selectbox(key="board_pick").set_value("reading-room").run()
        self.press("open-pantry-planner")
        self.assertEqual([box.key for box in self.at.selectbox if box.key == "board_pick"], [])
        self.write(scripted.ASK)
        self.finish()
        self.assertEqual((len(self.ws.conversations("pantry-planner")), self.ws.conversations("reading-room")), (1, []))

    def test_each_page_keeps_its_own_unsent_text(self):
        self.show()
        places = [self.marker()[0]]
        for key in ("open-pantry-planner", "other-project-reading-room"):
            self.press(key)
            places.append(self.marker()[0])
        self.assertEqual(len(set(places)), 3, places)
        self.press("home")
        self.assertEqual(self.marker()[0], places[0])
        self.assertNotIn("<script", drafts.marker('"><script>', 0, 0))

    # ------------------------------------------------------------------ opening and switching
    def test_switching_pages_and_projects_leaves_both_tasks_running(self):
        arrived = self.held()
        self.show()
        for project, text in (("pantry-planner", "Look one?"), ("reading-room", "Look two?")):
            self.press("home")
            self.press("open-" + project)
            self.write(text)
        self.until(lambda: len(arrived) == 2)
        started = [(job["conversation"], job["started"]) for job in RUNNER.jobs()]
        self.press("home")
        self.assertIn("2 tasks are running", self.written())
        for key in ("open-pantry-planner", "other-project-reading-room", "home", "open-pantry-planner", "all-project-reading-room", "home"):
            self.press(key)
        self.assertEqual([(job["conversation"], job["started"]) for job in RUNNER.jobs()], started)
        self.press("open-reading-room")
        self.assertIn("Look two?", self.written())
        self.gate.set()
        self.finish()
        self.assertEqual(sorted(arrived), ["Look one?", "Look two?"])  # Each was asked once.
        self.assertEqual([len(self.ws.conversations(p)) for p in ("pantry-planner", "reading-room")], [1, 1])

    def test_stop_is_offered_while_the_task_runs_and_stops_only_it(self):
        arrived = self.held()
        for project in ("pantry-planner", "reading-room"):
            RUNNER.start(self.ws, self.chat(project), f"Look at {project}?")
        self.until(lambda: len(arrived) == 2)
        self.show()
        self.assertEqual(self.keys("panel-stop"), [])
        self.press("open-pantry-planner")
        self.assertIn("Time so far", self.written())
        self.press("panel-stop")
        self.assertEqual([(job["project"], job.get("stopping", False)) for job in RUNNER.jobs()],
                         [("pantry-planner", True), ("reading-room", False)])
        self.assertTrue(self.button("panel-stop").disabled)
        self.gate.set()
        self.finish()
        self.assertEqual(self.keys("panel-stop"), [])
        self.assertTrue(self.keys("continue-"))

    # ------------------------------------------------------------------ copy all
    def test_copy_all_on_the_board_holds_each_projects_whole_run_and_bundle(self):
        self.show()
        self.assertEqual((self.copied(), self.button("copy-off").disabled), ([], True))
        _, run = self.change()
        other = self.chat("reading-room")
        self.ws.send(other, "How are the shelves kept?")
        self.show()
        top, first, second = self.copied()
        for part in (run["id"], run["plan"]["summary"], "diff --git", "RockFlow troubleshooting bundle v1", "Project: pantry-planner"):
            self.assertIn(part, first)
        self.assertNotIn("reading-room", first)
        self.assertIn("Project: reading-room", second)
        self.assertNotIn(run["id"], second)
        self.assertEqual(top, first + "\n\n" + second)
        self.press("open-pantry-planner")
        self.assertEqual(self.copied(), [first])  # In the project it is that project's alone.

    def test_nothing_is_offered_to_copy_while_it_is_still_being_written(self):
        arrived = self.held()
        RUNNER.start(self.ws, self.chat(), "Look?")
        self.until(lambda: arrived)
        self.show()
        self.assertEqual(self.copied(), [])
        self.assertTrue(self.button("copy-card-off-pantry-planner").disabled)

    # ------------------------------------------------------------------ the project's page
    def test_the_projects_page_shows_the_task_the_checks_and_the_other_projects(self):
        self.change()
        self.show()
        self.press("open-pantry-planner")
        text = self.written()
        for said in ("Plan", "Ready", "3 of 3 done", "Original code's tests", "Full test run", "Other projects", "Conversation"):
            self.assertIn(said, text)
        self.assertTrue(any("@@" in code.value or "+" in code.value for code in self.at.code))
        for key in ("panel-accept", "panel-changes", "toggle-details", "panel-checks", "home", "other-project-reading-room"):
            self.assertIn(key, self.keys())
        self.assertNotIn("back-to-board", self.keys())  # The title goes there.
        self.assertNotIn("panel-stop", self.keys())
        self.press("panel-changes")
        self.assertEqual((self.at.session_state["sheet"], self.at.session_state["detail"]), ("task", "changes"))
        self.press("other-project-reading-room")
        self.assertEqual(self.at.session_state["project"], "reading-room")
        self.assertNotIn("panel-accept", self.keys())


class Colors(unittest.TestCase):
    def test_every_state_has_words_and_a_tone_the_palette_holds(self):
        for words, tone in board.STATES.values():
            self.assertTrue(words)
            for preset in theme.PRESETS:
                for accent in theme.ACCENTS:
                    colors = theme.palette(preset, accent)
                    # A state is written on the page color inside a panel, at the size of text.
                    self.assertGreaterEqual(theme.contrast(colors[tone], colors["paper"]), 4.5, (preset, accent, tone))


if __name__ == "__main__":
    unittest.main()
