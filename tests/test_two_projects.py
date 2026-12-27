"""Two projects worked on at the same time, on the fictional dashboard fixture with scripted models.

Git, edits, unittest checks, review records and acceptance are real. Where two tasks must be under way together the
tests make them meet at a barrier, so nothing here depends on timing.
"""
from pathlib import Path
import importlib.util
import os
import subprocess
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from fixture_review import approve_scripted_candidates

from example.dashboard import fixture, scripted
from rockflow import capacity, engine, release
from rockflow.core import LocalRunner, Stop, load, lock, save
from rockflow.git import GitRepo
from rockflow.workspace import RUNNER, TaskRunner, Workspace

INTAKE = scripted.PantryModel._intake  # Before any test holds it.


class TwoProjects(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        approve_scripted_candidates(self, self.root)
        self.home = fixture.create(self.root / "demo")
        self.ws = Workspace(self.home)
        self.runner = TaskRunner()
        self.gate = threading.Event()
        self.addCleanup(lambda: (self.gate.set(), self.runner.wait(60)))

    def chat(self, project="pantry-planner"):
        return self.ws.create_conversation(project)["id"]

    def register(self, name, **changes):
        """Another project entry over a copy of the pantry project's settings."""
        config = dict(load(self.root / "demo/pantry-planner.json"), **changes)
        path = self.root / "demo" / f"{name}.json"
        save(path, config)
        entries = load(self.home / "projects.json")
        entries["projects"].append({"id": name, "config": str(path)})
        save(self.home / "projects.json", entries)

    def fresh(self, name):
        """A third project with a repository of its own."""
        repo = GitRepo(self.root / "demo" / name)
        repo.root.mkdir()
        repo.init("main")
        repo.git("config", "user.name", "Fictional demo")
        repo.git("config", "user.email", "demo@example.invalid")
        (repo.root / "README.md").write_text("Fictional.\n")
        repo.git("add", ".")
        repo.git("commit", "-m", "Start")
        self.register(name, repo=name, storage=name + ".runs")

    def held(self):
        """Hold every intake call until self.gate opens. Returns the messages that have arrived there."""
        arrived, original = [], scripted.PantryModel._intake

        def slow(ctx):
            arrived.append(ctx["message"])
            self.gate.wait(60)
            return original(ctx)

        held = patch.object(scripted.PantryModel, "_intake", staticmethod(slow))
        held.start()
        self.addCleanup(held.stop)
        return arrived

    def until(self, condition, seconds=30):
        end = time.monotonic() + seconds
        while not condition():
            self.assertLess(time.monotonic(), end, "nothing happened")
            time.sleep(0.01)

    def run_of(self, chat):
        return self.ws.view(chat, self.runner)["turns"][-1]["run"]


class Locks(unittest.TestCase):
    @unittest.skipIf(os.name == "nt", "Only a forked program has a copy of the lock")
    def test_a_program_just_starting_for_another_project_does_not_keep_a_lock(self):
        """Between fork and exec a new program has a copy of every open file of this process, that of the lock too."""
        with tempfile.TemporaryDirectory() as folder:
            path, started = Path(folder) / "run.lock", Path(folder) / "started"

            def slowly():
                started.touch()
                time.sleep(1.5)
            other = threading.Thread(target=lambda: subprocess.run(["true"], preexec_fn=slowly, check=True))
            with lock(path):
                other.start()
                while not started.exists():
                    time.sleep(0.01)
                with self.assertRaises(Stop):
                    with lock(path):
                        pass
            with lock(path):
                pass
            self.assertTrue(other.is_alive())
            other.join()


class SideBySide(TwoProjects):
    def test_two_implementations_meet_and_each_keeps_its_own_candidate(self):
        meeting = threading.Barrier(2, timeout=60)
        original, met = scripted.PantryModel.complete, set()

        def complete(model, role, system, ctx):
            if role == "implement" and threading.current_thread() not in met:
                met.add(threading.current_thread())
                meeting.wait()  # Passes only when both projects are implementing at once.
            return original(model, role, system, ctx)

        one, two = self.chat(), self.chat("reading-room")
        with patch.object(scripted.PantryModel, "complete", complete):
            self.runner.start(self.ws, one, scripted.MOCKUPS)
            self.runner.start(self.ws, two, scripted.REFACTOR)
            self.assertTrue(self.runner.wait(120))
        self.assertEqual(self.runner.errors, {})
        runs = [self.run_of(chat) for chat in (one, two)]
        self.assertEqual([run["status"] for run in runs], ["ready", "ready"], [run.get("error") for run in runs])
        for project, run, other in (("pantry-planner", runs[0], runs[1]), ("reading-room", runs[1], runs[0])):
            repo = GitRepo(self.root / "demo" / project)
            self.assertEqual(repo.output("rev-parse", run["commit"] + "^{tree}"), run["candidate_tree"])
            with self.assertRaises(Stop):
                repo.output("rev-parse", "--verify", other["commit"] + "^{tree}")
            self.assertTrue(all(row["tree"] in (run["candidate_tree"], repo.output("rev-parse", run["base"] + "^{tree}")) or row["kind"] != "behavioral"
                                for row in run["attempts"][-1]["checks"]))
            self.assertNotEqual(repo.head("main"), run["commit"])
        # Accepting one changes only its own branch, and nothing about what may be accepted in the other.
        branch, left = GitRepo(self.root / "demo/reading-room").head("main"), self.ws.acceptance("reading-room", runs[1]["id"])
        self.ws.accept("pantry-planner", runs[0]["id"], runs[0]["commit"])
        self.assertEqual(GitRepo(self.root / "demo/pantry-planner").head("main"), runs[0]["commit"])
        self.assertEqual(GitRepo(self.root / "demo/reading-room").head("main"), branch)
        self.assertEqual(self.ws.acceptance("reading-room", runs[1]["id"]), left)

    def test_a_rate_limit_on_one_project_leaves_the_other_alone(self):
        original = scripted.PantryModel.complete

        def complete(model, role, system, ctx):
            if role == "plan" and ctx.get("request", "").startswith("Add a rule"):
                raise Stop("Provider rate limit", category="rate_limit")
            return original(model, role, system, ctx)

        one, two = self.chat(), self.chat("reading-room")
        with patch.object(scripted.PantryModel, "complete", complete):
            self.runner.start(self.ws, one, scripted.REPEATS)
            self.runner.start(self.ws, two, scripted.REFACTOR)
            self.assertTrue(self.runner.wait(120))
        self.assertEqual(self.run_of(two)["status"], "ready")
        self.assertEqual(len(self.ws.view(two)["turns"]), 1)  # Finished once: nothing made it start over.
        self.assertEqual(self.ws.view(one, self.runner)["turns"][-1]["status"]["key"], "stopped")


class Admission(TwoProjects):
    def test_one_task_at_a_time_in_a_repository_however_it_is_reached(self):
        link = self.root / "demo/shortcut"
        link.symlink_to("pantry-planner", target_is_directory=True)
        GitRepo(self.root / "demo/pantry-planner").git("worktree", "add", "--detach", str(self.root / "demo/second"))
        self.register("linked", repo="shortcut", storage="linked.runs")
        self.register("worktree", repo="second", storage="worktree.runs")
        self.fresh("same-records")
        self.register("same-storage", repo="same-records", storage="pantry-planner.runs")
        self.held()
        first = self.chat()
        self.runner.start(self.ws, first, scripted.ASK)
        for project in ("pantry-planner", "linked", "worktree", "same-storage"):
            with self.subTest(project):
                other = self.chat(project)
                with self.assertRaisesRegex(Stop, "One task runs at a time"):
                    self.runner.start(self.ws, other, scripted.ASK)
                self.assertTrue(self.ws.view(other, self.runner)["busy_elsewhere"])
        free = self.chat("reading-room")
        self.assertFalse(self.ws.view(free, self.runner)["busy_elsewhere"])

    def test_a_project_pointed_at_another_repository_while_it_is_admitted_is_seen_as_what_it_is_then(self):
        """The settings are written after the message was sent and before it is admitted. No two may share a repository."""
        self.held()
        self.runner.start(self.ws, self.chat(), scripted.ASK)
        other, read, wrote = self.chat("reading-room"), Workspace.uses, threading.Event()
        config = Path(self.ws.project("reading-room")["config"])

        def write():
            try:
                with self.runner.exclusive():
                    save(config, dict(load(config), repo="pantry-planner"))
            except Stop:
                pass  # A task runs: these settings may not be written now.
            wrote.set()

        def racing(workspace, project):
            found = read(workspace, project)
            if project == "reading-room":  # What it uses was just read. Now someone saves its settings.
                writer = threading.Thread(target=write, daemon=True)
                writer.start()
                writer.join(1)
            return found

        self.gate.set()
        self.assertTrue(self.runner.wait(60))
        self.gate.clear()
        first = self.chat()
        with patch.object(Workspace, "uses", racing):
            self.runner.start(self.ws, other, scripted.ASK)
            wrote.wait(5)
        try:
            self.runner.start(self.ws, first, scripted.ASK)
        except Stop:
            pass
        used = [self.ws.uses(job["project"])["repository"] for job in self.runner.jobs()]
        self.assertEqual(len(used), len(set(used)), used)

    def test_an_accept_and_a_task_never_meet_in_one_repository(self):
        """A dialog that was already open can still confirm after a task started, and a task can start while it writes."""
        from rockflow.engine import Engine
        self.register("linked", repo="pantry-planner", storage="linked.runs")
        inside, go_on = threading.Event(), threading.Event()
        self.addCleanup(lambda: (go_on.set(), self.gate.set(), RUNNER.wait(60)))

        def accepting(*_, **__):
            inside.set()
            go_on.wait(30)
            return "Accepted"

        self.held()
        with patch.object(Engine, "accept", accepting):
            RUNNER.start(self.ws, self.chat(), scripted.ASK)
            for project in ("pantry-planner", "linked"):
                with self.subTest(project), self.assertRaisesRegex(Stop, "working on a task in this project"):
                    go_on.set()
                    self.ws.accept(project, "a-run", "0" * 40)
            self.assertFalse(inside.is_set())
            self.gate.set()
            self.assertTrue(RUNNER.wait(60))
            self.gate.clear()
            go_on.clear()
            accept = threading.Thread(target=self.ws.accept, args=("pantry-planner", "a-run", "0" * 40), daemon=True)
            accept.start()
            self.assertTrue(inside.wait(30))
            with self.assertRaisesRegex(Stop, "being accepted"):
                RUNNER.start(self.ws, self.chat("linked"), scripted.ASK)
            with self.assertRaises(Stop), RUNNER.exclusive():
                pass
            RUNNER.start(self.ws, self.chat("reading-room"), scripted.ASK)  # Another repository is not held up.
            go_on.set()
            accept.join(30)
            RUNNER.start(self.ws, self.chat("linked"), scripted.ASK)

    def test_a_third_project_waits_for_its_turn_and_then_runs(self):
        self.fresh("herb-garden")
        arrived = self.held()
        for project in ("pantry-planner", "reading-room"):
            self.runner.start(self.ws, self.chat(project), f"Look at {project}. Analysis only?")
        self.until(lambda: len(arrived) == 2)
        third = self.chat("herb-garden")
        self.runner.start(self.ws, third, "Look at the herb garden?")
        view = self.ws.view(third, self.runner)
        self.assertEqual((view["live"], view["waiting"], view["turns"]), (False, True, []))
        with self.assertRaisesRegex(Stop, "One task runs at a time"):
            self.runner.start(self.ws, self.chat("herb-garden"), "Something else?")
        self.assertEqual(len(arrived), 2)
        self.gate.set()
        self.assertTrue(self.runner.wait(60))
        self.assertIn("Look at the herb garden?", arrived)
        self.assertEqual(self.runner.jobs(), [])

    def test_a_waiting_message_can_be_taken_back(self):
        self.fresh("herb-garden")
        arrived = self.held()
        for project in ("pantry-planner", "reading-room"):
            self.runner.start(self.ws, self.chat(project), f"Look at {project}?")
        third = self.chat("herb-garden")
        self.runner.start(self.ws, third, "Look at the herb garden?")
        self.assertTrue(self.runner.cancel(third))
        self.gate.set()
        self.assertTrue(self.runner.wait(60))
        self.assertNotIn("Look at the herb garden?", arrived)
        self.assertEqual(self.ws.view(third, self.runner)["turns"], [])

    def test_a_failed_task_frees_its_place(self):
        first = self.chat()
        with patch.object(self.ws, "send", side_effect=RuntimeError("broken")):
            self.runner.start(self.ws, first, "Anything")
            self.assertTrue(self.runner.wait(30))
        self.assertEqual((self.runner.errors[first], self.runner.jobs()), ("broken", []))
        self.held()
        self.runner.start(self.ws, first, scripted.ASK)  # The repository is free again.

    def test_settings_are_saved_only_when_nothing_runs_or_waits(self):
        self.held()
        self.runner.start(self.ws, self.chat("reading-room"), scripted.ASK)
        with self.assertRaisesRegex(Stop, "RockFlow is working on a task"), self.runner.exclusive():
            pass
        with self.assertRaisesRegex(Stop, "RockFlow is working on a task"), self.runner.testing():
            pass

    def test_a_restart_lets_nothing_new_in_and_waits_for_both(self):
        self.fresh("herb-garden")
        arrived, replaced = self.held(), threading.Event()
        for project in ("pantry-planner", "reading-room"):
            self.runner.start(self.ws, self.chat(project), f"Look at {project}?")
        self.until(lambda: len(arrived) == 2)
        running = []

        def replace(*_):
            running.append(len(self.runner.jobs(locked=True)))
            replaced.set()

        with patch.object(release, "command_line", return_value=["python"]):
            self.assertTrue(release.restart(self.runner, delay=0, replace=replace, wait=lambda seconds: time.sleep(0.01)))
            third = self.chat("herb-garden")
            self.until(lambda: self.runner.closing)
            with self.assertRaisesRegex(Stop, "about to restart"):
                self.runner.start(self.ws, third, "Look at the herb garden?")
            self.assertFalse(replaced.is_set())
            self.gate.set()
            self.assertTrue(replaced.wait(60))
        self.assertEqual(running, [0])


class Capacity(unittest.TestCase):
    """What the two projects share: model requests, requests and tokens a minute, and local checks."""

    def shared(self, **limits):
        self.now = 1000.0
        shared = capacity.Capacity(clock=lambda: self.now, poll=0.01)
        shared.configure(dict(capacity.DEFAULTS, **limits))
        return shared

    def waits(self, use):
        """Start use() in a thread and return (thread, the event set once it was admitted, what it waited for)."""
        admitted, reasons = threading.Event(), []
        thread = threading.Thread(target=lambda: use(admitted, reasons), daemon=True)
        thread.start()
        return thread, admitted, reasons

    def test_model_requests_and_checks_have_separate_places(self):
        shared = self.shared(model_requests=1, checks=1)

        def ask(admitted, reasons):
            with shared.model(300, reasons.append):
                admitted.set()

        with shared.check(lambda reason: None):  # A long check holds no model place.
            thread, admitted, reasons = self.waits(ask)
            self.assertTrue(admitted.wait(10))
            thread.join(10)
            self.assertEqual(reasons, [])
        with shared.model(300, lambda reason: None):
            thread, admitted, reasons = self.waits(ask)
            self.assertFalse(admitted.wait(0.2))
            self.assertEqual(reasons, ["model_requests"])
        self.assertTrue(admitted.wait(10))
        self.assertEqual(reasons, ["model_requests", None])  # And said that it goes on.

    def test_a_failure_gives_its_place_back(self):
        shared = self.shared(model_requests=1, checks=1)
        for place in (lambda: shared.model(300, lambda reason: None), lambda: shared.check(lambda reason: None)):
            for _ in range(2):
                with self.assertRaises(RuntimeError), place():
                    raise RuntimeError
        self.assertEqual(shared.in_use(), {"model_requests": 0, "checks": 0})

    def test_a_request_waits_until_the_minute_has_room(self):
        shared = self.shared(requests_per_minute=2)
        for _ in range(2):
            with shared.model(300, lambda reason: None):
                pass
        thread, admitted, reasons = self.waits(lambda admitted, reasons: self.ask(shared, 300, admitted, reasons))
        self.assertFalse(admitted.wait(0.2))
        self.assertEqual(reasons, ["requests_per_minute"])
        self.now += 60.1
        self.assertTrue(admitted.wait(10))

    @staticmethod
    def ask(shared, size, admitted, reasons):
        with shared.model(size, reasons.append):
            admitted.set()

    def test_tokens_are_estimated_first_and_corrected_by_what_was_reported(self):
        shared = self.shared(tokens_per_minute=1000)
        with shared.model(1800, lambda reason: None) as request:  # Counted as 600 until the provider reports.
            request.used(200)
        with shared.model(1800, lambda reason: None):  # 200 + 600 fits.
            pass
        thread, admitted, reasons = self.waits(lambda admitted, reasons: self.ask(shared, 1800, admitted, reasons))
        self.assertFalse(admitted.wait(0.2))  # Nothing was reported for the second: its estimate stands.
        self.assertEqual(reasons, ["tokens_per_minute"])
        self.now += 60.1
        self.assertTrue(admitted.wait(10))

    def test_a_request_larger_than_the_whole_minute_is_sent_alone_rather_than_never(self):
        shared = self.shared(tokens_per_minute=100)
        with shared.model(30000, lambda reason: self.fail(reason)):
            pass

    def test_the_file_is_checked_and_its_absence_changes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "capacity.json"
            self.assertEqual(capacity.read(path), capacity.DEFAULTS)
            save(path, {"projects": 1, "tokens_per_minute": 40000})
            self.assertEqual(capacity.read(path), dict(capacity.DEFAULTS, projects=1, tokens_per_minute=40000))
            save(path, {"requests_per_minute": None})  # The default, written down.
            self.assertEqual(capacity.read(path), capacity.DEFAULTS)
            path.write_text('{"projects": 2,}')
            with self.assertRaisesRegex(Stop, "capacity.json"):
                capacity.read(path)
            for wrong in ({"projects": 3}, {"checks": 0}, {"requests": 4}, {"model_requests": True}):
                save(path, wrong)
                with self.subTest(wrong), self.assertRaises(Stop):
                    capacity.read(path)


class EngineCapacity(TwoProjects):
    def test_checks_of_two_projects_take_turns_and_say_so(self):
        """The default is one check at a time: two suites at once can push each other past their time limits."""
        together, most, guard = [0], [0], threading.Lock()
        original = LocalRunner.run

        def run(runner, check, snapshot, **options):
            with guard:
                together[0] += 1
                most[0] = max(most[0], together[0])
            try:
                time.sleep(0.05)
                return original(runner, check, snapshot, **options)
            finally:
                with guard:
                    together[0] -= 1

        one, two = self.chat(), self.chat("reading-room")
        with patch.object(LocalRunner, "run", run):
            self.runner.start(self.ws, one, scripted.MOCKUPS)
            self.runner.start(self.ws, two, scripted.REFACTOR)
            self.assertTrue(self.runner.wait(120))
        self.assertEqual([self.run_of(chat)["status"] for chat in (one, two)], ["ready", "ready"])
        self.assertEqual(most, [1])

    def test_the_tokens_a_model_reports_count_against_the_minute(self):
        """In a real run. Without a usable report RockFlow's own estimate stands."""
        complete = scripted.PantryModel.complete
        for usage, counted in (({"input_tokens": 30, "output_tokens": 7, "total_tokens": 41}, 41),
                               ({"prompt_tokens": 30, "completion_tokens": 7}, 37), ({"input_tokens": 0, "output_tokens": 0}, None),
                               ({"output_tokens": 7}, None), ({"input_tokens": 3, "total_tokens": 0}, None), (None, None)):
            def answer(model, *args, **options):
                reply = complete(model, *args, **options)
                model.last_call["usage"] = usage
                return reply
            with self.subTest(usage=usage), patch.object(engine, "SHARED", capacity.Capacity()) as shared, patch.object(
                    scripted.PantryModel, "complete", answer):
                self.assertEqual(self.ws.send(self.chat(), scripted.MOCKUPS)["status"], "ready")
                rows = [tokens for _, tokens in shared._sent]
                self.assertTrue(rows)
                if counted:
                    self.assertEqual(set(rows), {counted})
                else:
                    self.assertGreater(min(rows), 100)

    def test_a_task_that_waits_for_a_check_is_recorded_as_waiting(self):
        shared = capacity.SHARED
        chat = self.chat()
        with shared.check(lambda reason: None):
            self.runner.start(self.ws, chat, scripted.MOCKUPS)

            def shown():
                turns = self.ws.view(chat, self.runner)["turns"]
                return turns[-1]["status"]["detail"] if turns else ""
            self.until(lambda: shown() == "Waiting for another project's checks to finish", 60)
        self.assertTrue(self.runner.wait(120))
        self.assertEqual(self.run_of(chat)["status"], "ready")


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "the optional dashboard needs Streamlit")
class Page(TwoProjects):
    """The dashboard while another project is being worked on."""

    def setUp(self):
        from streamlit.testing.v1 import AppTest
        super().setUp()
        self.fresh("herb-garden")
        environment = patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.home)})
        environment.start()
        self.addCleanup(environment.stop)
        self.addCleanup(lambda: (self.gate.set(), RUNNER.wait(60)))
        self.arrived = self.held()
        self.at = AppTest.from_file(str(Path(release.__file__).parent / "dashboard/app.py"), default_timeout=60)

    def open(self, project):
        self.at.run()
        self.press("all-project-" + project)

    def press(self, key):
        button, = [button for button in self.at.button if button.key == key]
        button.click().run()
        self.assertEqual([e.value for e in self.at.exception], [])

    def keys(self):
        return [button.key for button in self.at.button]

    def test_another_project_can_be_worked_on_and_the_first_is_one_press_away(self):
        busy = self.chat()
        RUNNER.start(self.ws, busy, scripted.ASK)
        self.open("reading-room")
        composer = self.at.chat_input(key="composer")
        self.assertFalse(composer.disabled)
        composer.set_value("Look at the shelves?").run()
        self.until(lambda: "Look at the shelves?" in self.arrived)
        self.assertEqual([job["waiting"] for job in RUNNER.jobs()], [False, False])
        self.at.run()
        self.press("other-project-pantry-planner")
        self.assertEqual((self.at.session_state["project"], self.at.session_state["conversation"]), ("pantry-planner", busy))
        self.assertTrue(self.at.chat_input(key="composer").disabled)  # One task at a time in this project.
        self.press("new-conversation")
        self.assertTrue(self.at.chat_input(key="composer").disabled)

    def test_a_third_message_says_that_it_waits_and_can_be_taken_back(self):
        for project in ("pantry-planner", "reading-room"):
            RUNNER.start(self.ws, self.chat(project), f"Look at {project}?")
        self.open("herb-garden")
        self.at.chat_input(key="composer").set_value("Look at the herb garden?").run()
        self.assertEqual([job["waiting"] for job in RUNNER.jobs()], [False, False, True])
        self.assertTrue(any("Your message waits" in caption.value for caption in self.at.caption))
        self.assertTrue(self.at.chat_input(key="composer").disabled)
        self.press("cancel-wait")
        self.assertEqual(len(RUNNER.jobs()), 2)
        self.at.run()
        self.assertFalse(self.at.chat_input(key="composer").disabled)
        self.assertNotIn("cancel-wait", self.keys())

    def test_a_message_that_starts_while_the_page_is_drawn_is_not_left_shown_as_waiting(self):
        first = threading.Event()

        def held(context):
            (first if "one" in context["message"] else self.gate).wait(60)
            return INTAKE(context)

        def racing(workspace, conversation, *args):
            view = drawn(workspace, conversation, *args)
            if view["waiting"] and not first.is_set():  # It has been read as waiting, and now another project finishes.
                first.set()
                self.until(lambda: [job["waiting"] for job in RUNNER.jobs()] == [False, False])
            return view

        drawn = Workspace.view
        with patch.object(scripted.PantryModel, "_intake", staticmethod(held)), patch.object(Workspace, "view", racing):
            RUNNER.start(self.ws, self.chat(), "Look one?")
            RUNNER.start(self.ws, self.chat("reading-room"), "Look two?")
            self.open("herb-garden")
            self.at.chat_input(key="composer").set_value("Look three?").run()
            self.assertTrue(first.is_set())
            self.assertIn("working", self.at.chat_input(key="composer").placeholder)

    def test_nothing_can_be_typed_away_while_a_restart_waits_for_the_last_task(self):
        RUNNER.start(self.ws, self.chat(), "Look?")
        self.open("herb-garden")
        with RUNNER.last_tasks():
            self.at.run()
            composer = self.at.chat_input(key="composer")
            self.assertTrue(composer.disabled)
            self.assertIn("restart", composer.placeholder)
        self.at.run()
        self.assertFalse(self.at.chat_input(key="composer").disabled)


if __name__ == "__main__":
    unittest.main()
