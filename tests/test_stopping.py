"""Stop and Ctrl-C at every step of starting a program and of taking a place: nothing keeps running, no place stays taken.

The processes are real, each with one it started itself. The interruptions are placed at an exact step, not timed.
"""
import ctypes
from dataclasses import replace
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest
from unittest.mock import patch

from example.dashboard import scripted
from rockflow import capacity, core
from rockflow.core import LocalRunner, load
import test_two_projects as projects

ROOT = Path(__file__).resolve().parents[1]
FAMILY = """
import os, subprocess, sys, time
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
with open(sys.argv[1] + ".new", "w") as stream:
    stream.write(f"{os.getpid()} {child.pid}")
os.replace(sys.argv[1] + ".new", sys.argv[1])
print("started", flush=True)
time.sleep(60)
"""


def alive(pid):
    try:
        os.kill(pid, 0)
        state = Path(f"/proc/{pid}/stat")
        return not state.exists() or state.read_text().rpartition(")")[2].split()[0] != "Z"
    except (ProcessLookupError, FileNotFoundError):
        return False


def interrupt(ident):
    """What a stop used to do, and Ctrl-C does to the main thread: an exception at whatever step comes next."""
    ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(ident), ctypes.py_object(KeyboardInterrupt))


@unittest.skipUnless(os.name == "posix", "process groups")
class Programs(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.pids = self.root / "pids"
        self.argv = [sys.executable, "-c", FAMILY, str(self.pids)]
        self.addCleanup(self.end)

    def family(self, seconds=20):
        deadline = time.monotonic() + seconds
        while not self.pids.exists():
            if time.monotonic() > deadline:
                return []
            time.sleep(0.01)
        return [int(pid) for pid in self.pids.read_text().split()]

    def end(self):
        for pid in self.family(0):
            if alive(pid):
                os.kill(pid, signal.SIGKILL)

    def assert_gone(self):
        pids, deadline = self.family(0), time.monotonic() + 5
        while any(map(alive, pids)) and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertEqual([pid for pid in pids if alive(pid)], [])

    def call(self, kind):
        if kind == "check":
            return core.capture_check(self.argv, self.root, 50, dict(os.environ))
        return core.capture(self.argv, self.root, 50, None, input_text="a prompt")

    def in_thread(self, work):
        """Run work in a thread and return (the thread, the list its ending is put in)."""
        ended = []

        def run():
            try:
                ended.append(work())
            except BaseException as exc:
                ended.append(type(exc))
        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread, ended

    def test_an_interruption_as_the_program_is_created_leaves_nothing_running(self):
        for kind in ("check", "model"):
            with self.subTest(kind=kind):
                self.pids = self.root / kind
                self.argv[-1] = str(self.pids)
                caller = []

                class Created(subprocess.Popen):
                    def __init__(process, *args, **options):
                        super().__init__(*args, **options)
                        self.family()  # It runs and has started its own.
                        interrupt(caller[0])

                def work():
                    caller.append(threading.get_ident())
                    return self.call(kind)
                with patch.object(core.subprocess, "Popen", Created):
                    thread, ended = self.in_thread(work)
                    thread.join(30)
                self.assertEqual(ended, [KeyboardInterrupt])
                self.assertEqual(len(self.family(0)), 2)
                self.assert_gone()

    def test_an_interruption_at_every_step_of_the_caller_leaves_nothing_running(self):
        """The caller is stopped before its first line, then before its second, and so on until it gets to the end."""
        quick = [sys.executable, "-c", "print('done')"]
        for call in (lambda: core.capture_check(quick, self.root, 50, dict(os.environ)),
                     lambda: core.capture(quick, self.root, 50, None)):
            step, finished = 0, False
            while not finished:
                step, seen, made, actual = step + 1, [0], [], subprocess.Popen

                def recorded(*args, **options):
                    made.append(actual(*args, **options))
                    return made[-1]

                def trace(frame, event, arg):
                    if frame.f_code.co_filename != core.__file__:
                        return None
                    if event == "line":
                        seen[0] += 1
                        if seen[0] == step:
                            raise KeyboardInterrupt
                    return trace

                def work():
                    sys.settrace(trace)
                    try:
                        return call()
                    finally:
                        sys.settrace(None)
                with patch.object(core.subprocess, "Popen", recorded):
                    thread, ended = self.in_thread(work)
                    thread.join(30)
                    self.assertFalse(thread.is_alive(), step)
                finished, deadline = seen[0] < step, time.monotonic() + 5
                while any(process.returncode is None for process in made) and time.monotonic() < deadline:
                    time.sleep(0.01)
                self.assertEqual(ended[0] is KeyboardInterrupt, not finished, ended)
                self.assertEqual([process for process in made if process.returncode is None], [], step)
                self.assertLess(step, 400)
            self.assertGreater(step, 5)

    def test_a_stop_ends_a_running_program_and_what_it_started(self):
        for kind in ("check", "model"):
            with self.subTest(kind=kind):
                self.pids = self.root / kind
                self.argv[-1] = str(self.pids)
                asked = threading.Event()

                def work():
                    with core.stoppable(asked):
                        return self.call(kind)
                thread, ended = self.in_thread(work)
                self.assertEqual(len(self.family()), 2)
                began = time.monotonic()
                asked.set()
                thread.join(10)
                self.assertEqual(ended, [KeyboardInterrupt])
                self.assertFalse(any(alive(pid) for pid in self.family(0)[:1]))  # Reaped before the caller goes on.
                self.assert_gone()
                self.assertLess(time.monotonic() - began, 5)

    def test_a_long_prompt_reaches_a_program_that_reads_it_late(self):
        reads = "import sys, time; time.sleep(1); print(len(sys.stdin.read()))"
        for size in (10, 3000000):
            result = core.capture([sys.executable, "-c", reads], self.root, 10, None, input_text="x" * size)
            self.assertEqual((result.code, result.output.strip()), (0, str(size)), result.error)
        self.assertEqual(core.capture([sys.executable, "-c", "print(1)"], self.root, 10, None, input_text="x" * 3000000).code, 0)

    def test_a_stop_is_delivered_once_so_that_the_record_can_be_finished(self):
        asked = threading.Event()
        asked.set()
        with core.stoppable(asked):
            with self.assertRaises(KeyboardInterrupt):
                core.checkpoint()
            core.checkpoint()
        core.checkpoint()

    def script(self, body):
        return subprocess.Popen([sys.executable, "-c", textwrap.dedent(body), *map(str, (self.pids, self.root))],
                                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                env=dict(os.environ, FAMILY=FAMILY), preexec_fn=lambda: signal.signal(
                                    signal.SIGINT, signal.default_int_handler))

    def test_ctrl_c_on_the_command_line_as_the_program_is_created(self):
        for kind in ("capture_check", "capture"):
            with self.subTest(kind=kind):
                self.pids = self.root / kind
                process = self.script(f"""
                    import os, pathlib, signal, subprocess, sys, time
                    from rockflow import core
                    pids = pathlib.Path(sys.argv[1])
                    class Created(subprocess.Popen):
                        def __init__(self, *args, **options):
                            super().__init__(*args, **options)
                            while not pids.exists():
                                time.sleep(0.01)
                            os.kill(os.getpid(), signal.SIGINT)
                    core.subprocess.Popen = Created
                    try:
                        core.{kind}([sys.executable, "-c", os.environ["FAMILY"], str(pids)], sys.argv[2], 50, dict(os.environ))
                    except KeyboardInterrupt:
                        print("interrupted")
                """)
                said = process.communicate(timeout=40)[0]
                self.assertIn("interrupted", said)
                self.assertEqual(len(self.family(0)), 2)
                self.assert_gone()

    def test_a_process_that_ends_takes_the_checks_of_its_tasks_with_it(self):
        """The dashboard's tasks run on threads that end without a word when its main thread does."""
        process = self.script("""
            import os, pathlib, sys, threading, time
            from rockflow import core
            pids = pathlib.Path(sys.argv[1])
            threading.Thread(target=core.capture_check, daemon=True, args=(
                [sys.executable, "-c", os.environ["FAMILY"], str(pids)], sys.argv[2], 50, dict(os.environ))).start()
            while not pids.exists():
                time.sleep(0.01)
        """)
        began = time.monotonic()
        process.communicate(timeout=40)
        self.assertLess(time.monotonic() - began, 20)
        self.assertEqual(len(self.family(0)), 2)
        self.assert_gone()


class Places(unittest.TestCase):
    def interrupted_at_every_step(self, use, prepare=lambda shared: None):
        """Interrupt a user of capacity before its first line there, its second and so on, then before each instruction.
        None may keep a place, a turn or the lock, also while the interrupted thread lives on."""
        for kind in ("line", "opcode"):
            step, finished = 0, False
            while not finished:
                step += 1
                finished = self.interrupted(use, prepare, kind, step)
                self.assertLess(step, 3000)
            self.assertGreater(step, 10)

    def interrupted(self, use, prepare, kind, step):
        seen, shared = [0], capacity.Capacity(poll=0.02, turn_seconds=0)
        undo, ended, done = prepare(shared), threading.Event(), threading.Event()
        self.addCleanup(done.set)

        def trace(frame, event, arg):
            if frame.f_code.co_filename != capacity.__file__:
                return None
            frame.f_trace_opcodes = kind == "opcode"
            if event == kind:
                seen[0] += 1
                if seen[0] == step:
                    raise KeyboardInterrupt
            return trace

        def work():
            sys.settrace(trace)
            try:
                use(shared)
            except KeyboardInterrupt:
                pass
            finally:
                sys.settrace(None)
                ended.set()
                done.wait(60)

        def other():
            with shared.check(lambda limit: None), shared.model(1, lambda limit: None):
                entered.append("both places")
            entered.append(shared.in_use())
        entered = []
        threading.Thread(target=work, daemon=True).start()
        if undo:
            undo()
        where = f"after an interruption at {kind} {step}"
        self.assertTrue(ended.wait(10), f"It hangs {where}")
        another = threading.Thread(target=other, daemon=True)  # Not here: the lock could be held for ever.
        another.start()
        another.join(5)
        self.assertEqual(entered, ["both places", {"model_requests": 0, "checks": 0}], f"Another project waits for ever {where}")
        done.set()
        return 0 < seen[0] < step  # Python 3.12 reports no instruction the first time.

    def test_a_place_and_a_turn_in_the_line_are_given_back_together(self):
        """Also while the interrupted thread lives on."""
        shared, place = capacity.Capacity(), capacity._Place()
        shared._line["checks"].append(place)
        shared._held["checks"].add(place)
        shared._leave("checks", place)
        self.assertEqual((list(shared._line["checks"]), shared.in_use()["checks"]), ([], 0))

    def test_the_thread_that_asks_is_never_taken_for_one_that_ended(self):
        """An interruption inside is_alive() can leave a running thread marked as ended on Python 3.9."""
        shared = capacity.Capacity()
        with patch.object(threading.Thread, "is_alive", lambda thread: False), shared.check(lambda limit: None):
            self.assertEqual(shared.in_use()["checks"], 1)

    def test_no_step_of_a_check_keeps_its_place(self):
        def use(shared):
            with shared.check(lambda limit: None) as turn:
                turn.wanted()
                turn.give()
        self.interrupted_at_every_step(use)

    def test_no_step_of_a_model_request_keeps_its_place(self):
        def use(shared):
            with shared.model(400, lambda limit: None) as place:
                place.used(5)
        self.interrupted_at_every_step(use)

    def test_no_step_of_waiting_keeps_a_turn_in_the_line(self):
        def held(shared):
            first = shared.check(lambda limit: None)
            first.__enter__()

            def undo():
                time.sleep(0.03)
                first.__exit__(None, None, None)
            return undo

        def use(shared):
            with shared.check(lambda limit: None):
                pass
        self.interrupted_at_every_step(use, held)

    def test_a_stop_ends_a_wait_for_a_place(self):
        shared, asked, ended, waits = capacity.Capacity(poll=0.02), threading.Event(), [], threading.Event()

        def work():
            try:
                with core.stoppable(asked), shared.check(lambda limit: waits.set()):
                    ended.append("entered")
            except KeyboardInterrupt:
                ended.append("stopped")
        with shared.check(lambda limit: None):
            thread = threading.Thread(target=work, daemon=True)
            thread.start()
            self.assertTrue(waits.wait(10))
            asked.set()
            thread.join(10)
            self.assertEqual(ended, ["stopped"])
        self.assertEqual(shared.in_use(), {"model_requests": 0, "checks": 0})


class Tasks(projects.TwoProjects):
    """A task of one project is stopped through the engine; the other project's work and its own Continue go on."""

    def task(self, chat, asked):
        ended = []

        def work():
            with core.stoppable(asked):
                ended.append(self.ws.send(chat, scripted.MOCKUPS)["status"])
        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        return thread, ended

    def test_a_stop_at_the_first_steps_of_a_run_is_recorded(self):
        chat, note = self.chat(), core.Record.note
        for stage in ("started", "check_result", "resumed", "running"):
            asked = threading.Event()

            def noted(record, now, **details):
                if now == stage:
                    asked.set()
                return note(record, now, **details)
            with self.subTest(stage=stage), patch.object(core.Record, "note", noted), core.stoppable(asked):
                state = self.ws.send(chat, scripted.MOCKUPS if stage == "started" else "continue")
                self.assertTrue(asked.is_set())
                self.assertEqual(state["status"], "interrupted")
                self.assertEqual(load(Path(state["checkout"]).parent / "run.json")["status"], "interrupted")
        self.assertEqual(self.ws.send(chat, "continue")["status"], "ready")

    def test_a_stopped_check_frees_its_place_and_continue_finishes_the_work(self):
        shared = capacity.Capacity(poll=0.05)
        chat, asked, running, actual, ran = self.chat(), threading.Event(), threading.Event(), LocalRunner.run, []

        def run(runner, check, snapshot, **options):
            if not ran:
                ran.append(True)
                slow = replace(check, argv=("{python}", "-c", "import time; print('x', flush=True); time.sleep(60)"))
                threading.Timer(0.5, running.set).start()
                return actual(runner, slow, snapshot, **options)
            return actual(runner, check, snapshot, **options)
        with patch("rockflow.engine.SHARED", shared), patch.object(LocalRunner, "run", run):
            thread, ended = self.task(chat, asked)
            self.assertTrue(running.wait(60))
            self.assertEqual(shared.in_use()["checks"], 1)
            asked.set()
            thread.join(30)
            self.assertEqual(ended, ["interrupted"])
            self.assertEqual(shared.in_use(), {"model_requests": 0, "checks": 0})
            self.assertTrue(Path(self.run_of(chat)["checkout"]).is_dir())
            other = self.ws.send(self.chat("reading-room"), scripted.REFACTOR)
            self.assertEqual(other["status"], "ready", other.get("error"))
            again = self.ws.send(chat, "continue")
            self.assertEqual(again["status"], "ready", again.get("error"))


if __name__ == "__main__":
    unittest.main()
