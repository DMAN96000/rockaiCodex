"""Start a staged release once, in a fresh process of this dashboard's own runtime, and read what it really loaded.

The same interpreter runs `streamlit run` on the launcher that will start the release (the installed one, or the one
being imported), on a free local port and with a disposable copy of the project list, so the check neither writes to
nor shows anything of the dashboard in use. A real browser session is opened over Streamlit's own socket, because
Streamlit runs a page only for a session. The new process then writes a receipt: the tree id computed from the files it
imports. Nothing is taken from this process or from the directory name.
"""
import asyncio
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

from rockflow import launcher
from rockflow.core import Stop, load, save

TIMEOUT = 180


def _registry_copy(source, target):
    """The registered projects, with absolute configuration paths, and the saved settings. No conversations."""
    target.mkdir()
    for name in ("models.json", "appearance.json"):
        if (source / name).exists():
            shutil.copyfile(source / name, target / name)
    projects = load(source / "projects.json")
    for item in projects["projects"]:
        path = Path(item["config"]).expanduser()
        item["config"] = str(path if path.is_absolute() else (source / path).resolve())
    save(target / "projects.json", projects)
    return [item["id"] for item in projects["projects"]]


def rehearsal(folder, home, host, release, script):
    """A release home of its own in folder, with the same release files: the launcher goes the whole way there that it
    goes in the real one, from choosing the release to recording what it loaded."""
    shutil.copyfile(script, folder / (launcher.NAME + ".py"))
    (folder / "releases").symlink_to(home / "releases", target_is_directory=True)
    launcher.write(folder, dict(version=1, history=[], host=host, current=launcher.identity(release), status="starting"))


def reported(folder):
    """What the process recorded there: its receipt, {"error": why it did not start}, or None so far."""
    state = launcher.read(folder)
    return state.get("loaded") or ({"error": state["reason"]} if state.get("reason") else None)


async def _open_page(port, finished, deadline):
    """Open one session and return the ids of the elements the page showed, once the page run has ended."""
    from streamlit.proto.BackMsg_pb2 import BackMsg
    from streamlit.proto.ForwardMsg_pb2 import ForwardMsg
    from tornado.httpclient import HTTPRequest
    from tornado.websocket import websocket_connect

    request = HTTPRequest(f"ws://127.0.0.1:{port}/_stcore/stream", connect_timeout=20, request_timeout=20)
    connection = await websocket_connect(request, max_message_size=200 * 1024 * 1024)
    shown, ended = set(), None
    try:
        message = BackMsg()
        message.rerun_script.query_string = ""
        await connection.write_message(message.SerializeToString(), binary=True)
        while time.monotonic() < deadline:
            try:
                raw = await asyncio.wait_for(connection.read_message(), 1)
            except asyncio.TimeoutError:
                if finished() or ended and time.monotonic() > ended + 5:
                    break  # Reported, or the page ended without a report and did not start again.
                continue
            if raw is None:
                break
            forward = ForwardMsg()
            forward.ParseFromString(raw)
            if forward.WhichOneof("type") == "delta":
                delta = forward.delta
                if delta.WhichOneof("type") == "new_element":
                    element = delta.new_element
                    if element.WhichOneof("type") == "button":
                        shown.add(element.button.id)
            elif forward.WhichOneof("type") == "new_session":
                ended = None
            elif forward.WhichOneof("type") == "script_finished":
                if finished():
                    break
                ended = time.monotonic()
    finally:
        connection.close()
    return shown


def startup_check(home, host, release, *, script=None, timeout=TIMEOUT):
    """The new process's receipt. Raises Stop, with what it said last, when it did not load and show the release."""
    home, deadline = Path(home), time.monotonic() + timeout
    with tempfile.TemporaryDirectory(prefix=".check-", dir=home) as temporary:
        folder = Path(temporary)
        projects = _registry_copy(Path(host["dashboard_home"]), folder / "dashboard")
        rehearsal(folder, home, dict(host, dashboard_home=str(folder / "dashboard")), release,
                  script or home / (launcher.NAME + ".py"))
        output = folder / "output.txt"
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        argv = [sys.executable, "-m", "streamlit", "run", str(folder / (launcher.NAME + ".py")), "--server.port", str(port),
                "--server.address", "127.0.0.1", "--server.baseUrlPath", "", "--server.headless", "true",
                "--server.fileWatcherType", "none", "--browser.gatherUsageStats", "false"]
        env = {key: value for key, value in os.environ.items() if key != launcher.HOME_VARIABLE}

        def said():
            text = output.read_text(encoding="utf-8", errors="replace").strip()
            return (" It said: " + " ".join(text[-600:].split())) if text else ""

        with output.open("wb") as stream:
            server = subprocess.Popen(argv, cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=stream,
                                      stderr=subprocess.STDOUT, start_new_session=os.name == "posix")
        try:
            health = build_opener(ProxyHandler({}))
            while True:
                if server.poll() is not None:
                    raise Stop(f"The new release's dashboard process ended with code {server.returncode}." + said())
                try:
                    with health.open(f"http://127.0.0.1:{port}/_stcore/health", timeout=2) as answer:
                        if answer.read() == b"ok":
                            break
                except (URLError, OSError):
                    pass
                if time.monotonic() > deadline:
                    raise Stop("The new release's dashboard did not become ready." + said())
                time.sleep(0.1)
            try:
                shown = asyncio.run(_open_page(port, lambda: reported(folder), deadline))
            except Exception as exc:  # Whatever the socket raises, the release was not shown to start.
                raise Stop(f"The new release's page could not be opened: {type(exc).__name__}: {exc}." + said()) from exc
            result = reported(folder)
            if not result:
                raise Stop("The new release's page did not finish." + said())
        finally:
            if server.poll() is None:
                if os.name == "posix":
                    os.killpg(server.pid, signal.SIGKILL)
                else:
                    server.kill()
            server.wait()
    if "error" in result:
        raise Stop(f"The new release did not start: {result['error']}")
    if {key: result.get(key) for key in ("commit", "tree")} != launcher.identity(release):
        raise Stop(f"The new process loaded {result.get('commit')} with tree {result.get('tree')}, not the accepted release")
    if result["process"][0] == os.getpid():
        raise Stop("The startup check did not use a new process")
    absent = [name for name in projects if not any(f"all-project-{name}" in key for key in shown)]
    if absent:
        raise Stop("The new release's page does not offer the registered project " + ", ".join(absent))
    return dict(result, projects=projects)
