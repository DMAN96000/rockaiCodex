"""The one launcher of an installed RockFlow. The import copies this file from the release,
unchanged, into the release home as rockflow_launcher.py, and only an import replaces it: publishing an update leaves
it alone, so that the launcher in place always is one that the release before and the new one were started with. The
notebook or `streamlit run` entry point calls main() on every page run.

    HOME/rockflow_launcher.py   this file
    HOME/host.json              host settings: source repository, dashboard home, adapter directories
    HOME/release.json           which release is current, which came before it, and whether the current one started
    HOME/releases/COMMIT/       one complete, read-only release per accepted commit

It uses only the standard library and never imports rockflow before it has chosen a release, so one process loads
one release and keeps it: switching release.json changes nothing in a process that is already running.

Every process reports which files it really loaded once it has drawn the dashboard. A release that was just switched to is "starting" until a new process has loaded exactly its files and rendered the
dashboard once. If it raises first, or the process that tried it is gone, the previous release is put back and run.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import stat
import sys
import tempfile
import threading
import time
import uuid

NAME = "rockflow_launcher"
HOME = Path(__file__).resolve().parent
CHECK = "ROCKFLOW_RELEASE_CHECK"  # Set only for a startup check: the path of its specification.
HOME_VARIABLE, DASHBOARD_VARIABLE = "ROCKFLOW_RELEASE_HOME", "ROCKFLOW_DASHBOARD_HOME"
COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
KEPT_EVENTS = 50
_guard = threading.RLock()
_active = None  # The release this process loaded.


class LaunchError(RuntimeError):
    """The installed release cannot be started. The message is for the person opening the dashboard."""


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ------------------------------------------------------------------ release state
def read(home, name="release.json"):
    path = Path(home) / name
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise LaunchError(f"{path} cannot be read: {exc}") from exc
    if not isinstance(value, dict):
        raise LaunchError(f"{path} is not a JSON object")
    return value


def write(home, value, name="release.json"):
    fd, temporary = tempfile.mkstemp(dir=str(home), prefix=".release-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, Path(home) / name)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


@contextmanager
def state_lock(home, wait=30):
    """Serialize changes of release.json between processes. The lock disappears with its process."""
    with open(Path(home) / "release.lock", "a+b") as stream:
        if os.name == "posix":
            import fcntl
            deadline = time.monotonic() + wait
            while True:
                try:
                    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() > deadline:
                        raise LaunchError("The release record is in use by another process. Try again.")
                    time.sleep(0.05)
        yield


def event(state, what, release, **details):
    state["history"] = (state.get("history") or [])[-(KEPT_EVENTS - 1):] + [
        dict(time=now(), event=what, commit=release["commit"], tree=release["tree"], **details)]


def identity(value):
    if (not isinstance(value, dict) or not COMMIT.fullmatch(str(value.get("commit")))
            or not COMMIT.fullmatch(str(value.get("tree")))):
        raise LaunchError("The release record does not name an exact commit and tree")
    return {"commit": value["commit"], "tree": value["tree"]}


def tree_id(directory, length=40):
    """The Git tree id of the files in directory, computed from their bytes. Python caches are not release files."""
    new = hashlib.sha1 if length == 40 else hashlib.sha256

    def digest(kind, body):
        return new(kind + b" " + str(len(body)).encode() + b"\0" + body)

    rows = []
    with os.scandir(directory) as entries:
        for entry in entries:
            mode = entry.stat(follow_symlinks=False).st_mode
            name = os.fsencode(entry.name)
            if stat.S_ISDIR(mode):
                if entry.name != "__pycache__":
                    rows.append((name + b"/", b"40000 " + name, bytes.fromhex(tree_id(entry.path, length))))
            elif stat.S_ISREG(mode):
                with open(entry.path, "rb") as stream:
                    blob = digest(b"blob", stream.read()).digest()
                rows.append((name, (b"100755 " if mode & 0o100 else b"100644 ") + name, blob))
            else:
                raise LaunchError(f"{entry.path} is not a regular file")
    return digest(b"tree", b"".join(row + b"\0" + value for _, row, value in sorted(rows))).hexdigest()


def intact(home, release):
    """The release's directory, after checking that its files are exactly the recorded tree."""
    release = identity(release)
    directory = Path(home) / "releases" / release["commit"]
    if not directory.is_dir():
        raise LaunchError(f"Release {release['commit'][:12]} is not installed")
    if tree_id(directory, len(release["tree"])) != release["tree"]:
        raise LaunchError(f"The files of release {release['commit'][:12]} differ from its accepted tree")
    return directory


# ------------------------------------------------------------------ processes
def process(pid=None):
    """[pid, start time] of a process, so that a reused pid is not taken for it. None when it is gone."""
    pid = pid or os.getpid()
    try:
        started = Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[19]
    except (OSError, IndexError):
        if Path("/proc/self/stat").exists():
            return None
        try:
            os.kill(pid, 0)
        except PermissionError:
            pass
        except OSError:
            return None
        started = ""
    return [pid, started]


_image = uuid.uuid4().hex  # New for each program image: replacing a process in place keeps its pid, not this.


def _vanished(attempt):
    """Whether the process image that tried to start the current release is gone."""
    if attempt.get("image") == _image:
        return False
    there = process(attempt["process"][0])
    return there != attempt["process"] or there == process()


# ------------------------------------------------------------------ choosing and loading
def install(home, source):
    """Make source the installed launcher, in one step."""
    target = Path(home) / (NAME + ".py")
    fd, temporary = tempfile.mkstemp(dir=str(home), prefix=".launcher-")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(Path(source).read_bytes())
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def restore(home, release, reason):
    """Put the previous release back after release did not start. Returns whether there was one to put back: the first
    release has none, and is simply tried again by the next process."""
    with state_lock(home):
        state = read(home)
        if (state.get("current") or {}).get("commit") != release["commit"]:
            return True  # Another process already did.
        previous = state.get("previous")
        state.update(reason=reason[:2000], attempt=None)
        if (state.get("loaded") or {}).get("process") == process():
            state["loaded"] = None  # Of the program this process replaced. What it runs now has to report itself.
        event(state, "deployment_failed", release, reason=reason[:500])
        if previous:
            state.update(status="deployment_failed", target=release, current=previous, previous=None)
            event(state, "restored", previous)
        write(home, state)
        return bool(previous)


def _choose(home):
    """The release this process runs. One that is starting is marked, so that a process that dies trying is seen."""
    while True:
        with state_lock(home):
            state = read(home)
            release = identity(state.get("current"))
            starting = state.get("status") == "starting"
            attempt = state.get("attempt")
            problem = ("The process that started it ended before the dashboard was shown"
                       if starting and attempt and state.get("previous") and _vanished(attempt) else "")
            if not problem and starting:
                state["attempt"] = dict(process=process(), image=_image, time=now())
                write(home, state)
        if not problem:
            try:
                return release, intact(home, release), starting
            except (LaunchError, OSError) as exc:
                problem = str(exc)
        if not restore(home, release, problem):
            raise LaunchError(problem + ". No earlier release is installed to go back to.")


def _forget(paths):
    """Unload what a release that failed to start had imported, and adapters bound to it."""
    roots = [str(path) + os.sep for path in paths]
    for name, module in list(sys.modules.items()):
        where = str(getattr(module, "__file__", None) or "")
        if name.split(".")[0] == "rockflow" or any(where.startswith(root) for root in roots):
            del sys.modules[name]
    sys.path[:] = [entry for entry in sys.path if str(entry) not in [str(path) for path in paths]]


def _select():
    global _active
    specification = os.environ.get(CHECK)
    if specification:
        spec = json.loads(Path(specification).read_text(encoding="utf-8"))
        home, release = Path(spec["home"]), identity(spec["release"])
        host, directory, starting = spec["host"], intact(home, release), True
    else:
        spec, home = None, HOME
        host = read(home, "host.json")
        release, directory, starting = _choose(home)
    foreign = getattr(sys.modules.get("rockflow"), "__file__", None)
    if foreign:
        raise LaunchError(f"rockflow was already imported from {foreign} before the launcher ran. The entry point must "
                          "only call the launcher")
    paths = [str(directory)] + [str(path) for path in host.get("python_path", [])]
    sys.path[:] = paths + [entry for entry in sys.path if entry not in paths]
    sys.dont_write_bytecode = True  # Release directories stay exactly as published, in child processes too.
    os.environ.update({"PYTHONDONTWRITEBYTECODE": "1", DASHBOARD_VARIABLE: str(host["dashboard_home"]),
                       HOME_VARIABLE: str(home)})
    _active = dict(release, home=home, directory=directory, paths=paths, confirmed=False, starting=starting, check=spec)
    return _active


def running():
    """The release this process loaded, or None outside an installed RockFlow."""
    return dict(_active) if _active else None


def _receipt(active):
    """What this process really runs: its files' tree, read now, and where every rockflow module came from."""
    root = str(active["directory"]) + os.sep
    elsewhere = sorted(name for name, module in list(sys.modules.items()) if name.split(".")[0] == "rockflow"
                       and not str(getattr(module, "__file__", None) or "").startswith(root))
    if elsewhere:
        raise LaunchError(f"{elsewhere[0]} was not loaded from release {active['commit'][:12]}")
    intact(active["home"], active)
    streamlit = sys.modules.get("streamlit")
    return dict(commit=active["commit"], tree=active["tree"], process=process(), python=platform.python_version(),
                executable=sys.executable, streamlit=getattr(streamlit, "__version__", ""), time=now())


def _confirm(active):
    """Record what this process really runs. Returns whether that changed what the page should say."""
    receipt, news = _receipt(active), False
    if active["check"]:
        write(Path(active["check"]["receipt"]).parent, receipt, Path(active["check"]["receipt"]).name)
    else:
        with state_lock(active["home"]):
            state = read(active["home"])
            if (state.get("current") or {}).get("commit") == active["commit"]:
                state["loaded"] = receipt  # Every process says what it runs, a plain restart included.
                if state.get("status") == "starting":
                    state.update(status="deployed", attempt=None, target=None, reason="")
                    event(state, "deployed", active, process=receipt["process"][0])
                write(active["home"], state)
                news = True
    active.update(confirmed=True, receipt=receipt)
    return news


def _flow(exc):
    """Streamlit's own signals for ending or repeating a page run. They say nothing about the release."""
    return any(kind.__module__.startswith("streamlit.") and kind.__name__ in ("StopException", "RerunException")
               for kind in type(exc).__mro__)


def main():
    """Run the dashboard of the chosen release for one page run."""
    with _guard:
        active = _active or _select()
    try:
        from rockflow.dashboard.app import main as dashboard
        dashboard()
        if not active["confirmed"] and _confirm(active):
            import streamlit
            streamlit.rerun()  # The page was drawn before this process had reported what it runs.
    except BaseException as exc:
        if active["confirmed"] or not active["starting"] or _flow(exc) or not isinstance(exc, Exception):
            raise  # A release that already started is not taken back for an error of one page.
        reason = f"It did not start: {type(exc).__name__}: {exc}"
        if active["check"]:
            receipt = Path(active["check"]["receipt"])
            write(receipt.parent, {"error": reason[:2000]}, receipt.name)
            raise
        with _guard:
            _give_up(active, reason)
        import streamlit
        streamlit.rerun()


def _give_up(active, reason):
    global _active
    if _active is not active:
        return  # Another browser session already went back.
    if not restore(active["home"], identity(active), reason):
        raise LaunchError(reason + ". No earlier release is installed to go back to.")
    _forget(active["paths"])
    _active = None


if __name__ == "__main__":  # `streamlit run rockflow_launcher.py`: keep one copy of this module per process.
    if str(HOME) not in sys.path:
        sys.path.insert(0, str(HOME))
    __import__(NAME).main()
