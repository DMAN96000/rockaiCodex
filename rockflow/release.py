"""One installed RockFlow, updated by releasing accepted changes to its own repository.

    python -m rockflow.release import --home DIR --repo DIR --commit SHA --tree TREE --dashboard-home DIR
    python -m rockflow.release status --home DIR
    python -m rockflow.release rollback --home DIR

A release is the complete tree of one commit, exported from the source repository and never changed afterwards. Accept
moves only the source repository's branch. Releasing is a second decision: proposal() says what would replace what, and
publish() needs the approval of exactly that step. It checks that the way from the deployed commit to the accepted one
consists of recorded acceptances and nothing else, exports the accepted tree, starts it once in a fresh process of the
same dashboard runtime, and only then switches release.json to it. The running process keeps the release it loaded.
rockflow.launcher decides what the next process loads, and puts the previous release back when the new one does not
start.

Host settings, project registrations, adapters, conversations and run records live outside the releases and are not
touched here, except for a registration the import is explicitly asked to add.
"""
import argparse
from contextlib import contextmanager
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import time

from . import launcher
from .core import Settings, Stop, load, lock
from .git import GitRepo
from .launcher import LaunchError, identity, intact, now, process, read, state_lock, tree_id, write

MAX_CHAIN = 200
# What the operator reads for each state of an accepted commit.
LABELS = {"accepted": "Accepted, not released", "publishing": "Accepted, being released",
          "starting": "Released, waiting for a restart", "deployed": "Deployed",
          "unconfirmed": "Deployed, not running now",
          "included": "Deployed as part of a later release", "replaced": "Deployed, since replaced", "deployment_failed": "Accepted, deployment failed"}


def installed():
    """The release home this process was started from by the launcher, or None."""
    value = os.environ.get(launcher.HOME_VARIABLE)
    return Path(value) if value else None


def running():
    """The release this process loaded, or None when it was not started by the installed launcher."""
    active = getattr(sys.modules.get(launcher.NAME), "running", lambda: None)()
    return identity(active) if active else None


def _short(commit):
    return commit[:12]


# ------------------------------------------------------------------ what may be published
def _candidates(storage):
    """{commit: run record} of every ready candidate in a project's storage, its setup runs included. A commit whose
    acceptance is recorded in one of several records of it is found with that one."""
    found = {}
    for path in sorted(Path(storage).glob("runs/*/run.json")) + sorted(Path(storage).glob("setup/*/runs/*/run.json")):
        try:
            state = load(path)
        except (OSError, ValueError):
            continue
        if isinstance(state, dict) and state.get("status") == "ready" and state.get("commit"):
            if state["commit"] not in found or _accepted(state):
                found[state["commit"]] = state
    return found


def _accepted(state):
    acceptance = (state or {}).get("acceptance")
    good = isinstance(acceptance, dict) and acceptance.get("status") == "accepted" and acceptance.get("commit") == state["commit"]
    return acceptance if good else None


def transitions(repo, storage, ref, deployed, commit):
    """The commits accepted one after the other from the deployed commit to this one, oldest first.

    Each acceptance moved the target branch from the commit it recorded to the accepted one. In between are only that
    candidate and, for a revision, the earlier candidates it was built on, which the operator saw in the same diff:
    each a reviewed commit with the tree and the one parent its record names. Any other commit breaks the chain.
    """
    candidates, chain, at, seen = _candidates(storage), [], commit, 0
    while at != deployed:
        acceptance = _accepted(candidates.get(at))
        if not acceptance:
            raise Stop(f"Commit {_short(at)} is not an accepted candidate, so nothing after the deployed release "
                       f"{_short(deployed)} was published. Every commit between the two needs its own acceptance"
                       if at != commit else f"Commit {_short(at)} has no recorded acceptance")
        previous = str(acceptance.get("previous"))
        if not launcher.COMMIT.fullmatch(previous) or previous == at:
            raise Stop(f"The acceptance of commit {_short(at)} does not name the commit it moved the branch from")
        if acceptance.get("branch") != ref:
            raise Stop(f"Commit {_short(at)} was accepted into {acceptance.get('branch')}, not {ref}")
        chain.append(at)
        while at != previous:
            state, seen = candidates.get(at), seen + 1
            if seen > MAX_CHAIN:
                raise Stop(f"More than {MAX_CHAIN} changes separate the deployed release from {_short(commit)}")
            if at == deployed or state is None or repo.output("rev-list", "--parents", "-n", "1", at).split()[1:] != [state.get("base")]:
                raise Stop(f"Commit {_short(at)} is not a reviewed candidate built on the commit before it")
            if repo.output("rev-parse", "--verify", at + "^{tree}") != state.get("candidate_tree"):
                raise Stop(f"Commit {_short(at)} does not have the tree that was reviewed")
            at = state["base"]
    return chain[::-1]


# ------------------------------------------------------------------ staging
def stage(home, repo, release):
    """Export the exact tree to releases/COMMIT, complete and verified before it gets that name."""
    release, releases = identity(release), Path(home) / "releases"
    if repo.output("rev-parse", "--verify", release["commit"] + "^{tree}") != release["tree"]:
        raise Stop(f"Commit {_short(release['commit'])} does not have tree {_short(release['tree'])}")
    target = releases / release["commit"]
    if target.exists():
        try:
            return intact(home, release)
        except LaunchError:
            state = read(home) if (Path(home) / "release.json").exists() else {}
            if release["commit"] in [(state.get(name) or {}).get("commit") for name in ("current", "previous")]:
                raise
            shutil.rmtree(target)  # A damaged export that nothing runs from.
    releases.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".staging-", dir=releases) as temporary:
        export = Path(temporary) / "release"
        export.mkdir()
        env = {"GIT_INDEX_FILE": str(Path(temporary) / "index")}
        repo.git("read-tree", "--no-sparse-checkout", release["tree"], env=env)
        repo.git("checkout-index", "--all", "--prefix=" + export.as_posix() + "/", env=env)
        for path in export.rglob("*"):
            if path.is_file() and not path.is_symlink():
                path.chmod(0o555 if path.stat().st_mode & 0o100 else 0o444)
        if tree_id(export, len(release["tree"])) != release["tree"]:
            raise Stop("The exported files differ from the accepted tree, so the release was not staged")
        os.rename(export, target)
    return target


# ------------------------------------------------------------------ publishing
@contextmanager
def _publishing(home):
    try:
        with lock(Path(home) / "publish.lock"):
            yield
    except Stop as exc:
        if str(exc).startswith("Already active in"):
            raise Stop("Another release is being published. Try again when it has finished.") from exc
        raise


def baseline(state):
    """The release that is deployed: the last one a process confirmed, not one that is still starting."""
    if state.get("status") == "starting" and state.get("previous"):
        return identity(state["previous"])
    return identity(state.get("current"))


def is_source(home, entry):
    """Whether a registered project is the source repository of the installed release."""
    host = read(home)["host"]
    return bool(entry.get("repo")) and Path(entry["repo"]).resolve() == Path(host["repo"]).resolve()


def _check(home, host, release, script=None):
    from .dashboard.startup import startup_check
    return startup_check(home, host, release, script=script)


def approval_id(state, release):
    """The name of one decision: put exactly this release in place of the deployed one, as the record stands now.

    Every publication, start, failure and way back is an event in the record, so an approval is good for one attempt.
    """
    last = (state.get("history") or [{}])[-1]
    return hashlib.sha256(json.dumps([baseline(state), identity(release), last.get("event"), last.get("time"),
                                      last.get("commit"), len(state.get("history") or ())]).encode()).hexdigest()


def _accepted_way(home, host, repo, entry, deployed, commit):
    """The accepted commits a release of this one brings, oldest first. Raises when it may not be released from here."""
    loaded = running()
    if loaded and loaded != deployed:
        raise Stop(f"This page runs release {_short(loaded['commit'])}, but {_short(deployed['commit'])} is "
                   "deployed. Reopen the dashboard, then release again")
    settings = Settings.parse(load(entry["config"]), Path(entry["config"]).parent)
    ref = settings.base if settings.base.startswith("refs/heads/") else "refs/heads/" + settings.base
    if not is_source(home, dict(repo=settings.repo)) or ref != host["ref"]:
        raise Stop("This project is not the source repository of the installed release")
    chain = transitions(repo, settings.storage, ref, deployed["commit"], commit)
    intact(home, deployed)  # There must be something to go back to.
    return chain


def _verified(entry, repo, chain):
    """What each accepted commit was verified with, from its own run record. The checks are not run again for a release."""
    from .dashboard.view import checks_summary
    records = _candidates(Settings.parse(load(entry["config"]), Path(entry["config"]).parent).storage)
    return [dict(commit=at, tree=repo.output("rev-parse", "--verify", at + "^{tree}"), run=records[at].get("id"),
                 checks=checks_summary(records[at])) for at in chain]


def proposal(home, entry, commit):
    """What releasing an accepted commit would do, for the person who decides it. Records and starts nothing."""
    state = read(home)
    repo = GitRepo(state["host"]["repo"])
    release = {"commit": commit, "tree": repo.output("rev-parse", "--verify", commit + "^{tree}")}
    deployed = baseline(state)
    chain = _accepted_way(home, state["host"], repo, entry, deployed, commit)
    return dict(id=approval_id(state, release), installed=deployed, release=release, accepted=[
        dict(row, summary=repo.output("log", "-1", "--format=%s", row["commit"])) for row in _verified(entry, repo, chain)])


def publish(home, entry, commit, *, approval, check=None):
    """Release an accepted commit of the source repository. Returns the recorded release state.

    approval is the id of the proposal() the operator confirmed. Accepting the commit is not that decision. Nothing
    before the final switch changes what the next start loads.
    A failure is recorded with its reason and leaves the deployed release current.
    """
    home, check = Path(home), check or _check
    with _publishing(home):
        host = read(home)["host"]
        repo = GitRepo(host["repo"])
        release = {"commit": commit, "tree": repo.output("rev-parse", "--verify", commit + "^{tree}")}
        with state_lock(home):
            state = read(home)
            deployed = baseline(state)
            if state.get("current") == release or _contained(repo, commit, deployed["commit"]):
                return state  # Published already, by itself or as part of what is deployed.
            if approval != approval_id(state, release):
                raise Stop("Releasing needs its own approval for exactly this step. Review the release again.")
            state["publishing"] = dict(release, process=process(), image=launcher._image)
            write(home, state)
        try:
            chain = _accepted_way(home, host, repo, entry, deployed, commit)
            stage(home, repo, release)
            receipt, verified = check(home, host, release), _verified(entry, repo, chain)
            with state_lock(home):
                state = read(home)
                if baseline(state) != deployed:
                    raise Stop("Another release was deployed meanwhile. Publish again")
                if state.get("status") != "starting":
                    state.pop("previous_host", None)
                state.update(current=release, previous=deployed, status="starting", attempt=None, target=release,
                             reason="", checked=receipt)
                state.pop("publishing", None)
                launcher.event(state, "published", release, previous=deployed["commit"], accepted=chain,
                               verified=verified, approval=approval)
                write(home, state)
                return state
        except Exception as exc:  # Whatever it was, the publication is over and says so.
            reason = " ".join(str(exc).split()) or type(exc).__name__
            with state_lock(home):
                state = read(home)
                state.pop("publishing", None)
                if state.get("status") != "starting":
                    state["status"] = "deployment_failed"
                state.update(target=release, reason=reason[:2000])
                launcher.event(state, "deployment_failed", release, reason=reason[:500])
                write(home, state)
            raise Stop(reason, category="deployment") from exc


def live(state):
    """The receipt of a dashboard process that still runs and loaded the current release, or None. A receipt says what
    one process loaded; once that process is gone it says nothing about what runs."""
    own = (getattr(sys.modules.get(launcher.NAME), "running", lambda: None)() or {}).get("receipt")
    for loaded in (own, state.get("loaded")):  # This page's own process first: another one may have reported since.
        if loaded and {key: loaded.get(key) for key in ("commit", "tree")} == state.get("current") \
                and launcher.process(loaded["process"][0]) == loaded["process"]:
            return loaded
    return None


def _contained(repo, commit, release):
    return repo.git("merge-base", commit, release, ok=(0, 1, 128)).decode().strip() == commit


def describe(home, commit):
    """{"key", "label", "detail"} for an accepted commit of the source repository, from the release record alone."""
    state = read(home)
    current, events = state.get("current") or {}, state.get("history") or []
    mine = [row for row in events if row.get("commit") == commit]
    publishing = state.get("publishing") or {}
    kept = _short(baseline(state)["commit"])

    def found(key, detail=""):
        return dict(key=key, label=LABELS[key], detail=detail)

    if publishing.get("commit") == commit:
        mine_ended = publishing["process"] == process() and publishing.get("image") != launcher._image
        if process(publishing["process"][0]) == publishing["process"] and not mine_ended:
            return found("publishing", f"Release {kept} keeps running meanwhile.")
        return found("deployment_failed", f"Publishing was interrupted. Release {kept} is still the deployed one.")
    if current.get("commit") == commit:
        if state.get("status") == "starting":
            return found("starting", f"The next start of the dashboard loads it. Until then this page runs {kept}.")
        loaded = live(state)
        if not loaded:
            return found("unconfirmed", "No running dashboard process has reported that it loaded this commit.")
        return found("deployed", f"The running dashboard process loaded exactly this commit ({loaded['time']}).")
    repo = GitRepo(state["host"]["repo"])
    if commit == baseline(state)["commit"]:  # The next one waits for the restart.
        runs = live(dict(state, current=baseline(state)))
        return found("deployed" if runs else "unconfirmed", f"The next start of the dashboard loads {_short(current['commit'])}.")
    if _contained(repo, commit, baseline(state)["commit"]):
        return found("included", f"Release {kept} contains it.")
    if state.get("status") == "starting" and _contained(repo, commit, current["commit"]):
        return found("starting", f"The next start of the dashboard loads it, with {_short(current['commit'])}.")
    failed = next((row for row in reversed(mine) if row["event"] in ("deployment_failed", "deployed", "published")), None)
    if failed and failed["event"] == "deployment_failed":
        return found("deployment_failed", f"{failed.get('reason', '').rstrip('.')}. Release {kept} is still the deployed one.")
    # Accepted while an earlier publication was still open, and deployed as part of the next one.
    later = {row["commit"] for row in events if commit in row.get("accepted", ())}
    if failed and failed["event"] == "deployed" or any(
            row["event"] == "deployed" and row["commit"] in later for row in events):
        return found("replaced", f"Release {kept} is the deployed one now.")
    return found("accepted", f"RockFlow keeps running release {kept} until you release this one.")


# ------------------------------------------------------------------ the running process
def command_line():
    """The command that started this process, or None when it is not a Streamlit server that can be started again."""
    try:
        argv = [os.fsdecode(part) for part in Path("/proc/self/cmdline").read_bytes().split(b"\0")[:-1]]
    except OSError:
        argv = list(getattr(sys, "orig_argv", ()))
    served = any(Path(part).name in ("streamlit", "streamlit.exe") and "run" in argv[at + 1:]
                 for at, part in enumerate(argv))
    return argv if served and sys.executable else None


def restart(runner, *, delay=3, replace=os.execv, wait=time.sleep):
    """Replace this server process with a new one, in place, once no task runs. The page reconnects by itself.

    Returns whether that is possible here. Where it is not, the host has to restart its dashboard process: the
    release is already switched, so any new start loads it.
    """
    argv = command_line()
    if argv is None:
        return False

    def work():
        wait(delay)  # The page shows the outcome of Accept first.
        with runner.last_tasks():  # Nothing new is accepted now, or a second project could keep this waiting for ever.
            while True:
                try:
                    # No task, settings write, Accept or publication may be cut off, and none may start now.
                    with runner.exclusive():
                        if not runner.uninterruptible():
                            sys.stdout.flush()
                            sys.stderr.flush()
                            replace(sys.executable, argv)
                            return
                except Stop:
                    pass
                wait(1)

    threading.Thread(target=work, name="rockflow-restart", daemon=True).start()
    return True


# ------------------------------------------------------------------ import
def _adapter_problems(ws, paths):
    problems = []
    for entry in ws.projects():
        if entry["error"]:
            problems.append(f"{entry['id']}: {entry['error']}")
            continue
        reference = Settings.parse(load(entry["config"]), entry["config"].parent).adapter
        module = reference.partition(":")[0]
        top = module.split(".")[0]
        if not reference or any((Path(path) / (top + ".py")).is_file() or (Path(path) / top).is_dir() for path in paths):
            continue
        try:
            known = importlib.util.find_spec(top)
        except (ImportError, ValueError):
            known = None
        if known is None:
            problems.append(f"{entry['id']}: its adapter {module} is in none of the release and --python-path directories")
    return problems


def _register(ws, config, name):
    from .configure import write_json
    config = Path(config).expanduser().resolve()
    Settings.parse(load(config), config.parent)
    path = ws.home / "projects.json"
    before = path.read_bytes() if path.exists() else None
    data = load(path) if before else {"projects": []}
    if any(entry.get("id") == name for entry in data["projects"]):
        raise Stop(f"Another project is already registered as {name!r}. Name this one with --project")

    def undo():
        path.unlink() if before is None else path.write_bytes(before)

    write_json(ws.home, path, {"projects": data["projects"] + [{"id": name, "name": name, "config": str(config)}]})
    return undo


def _entry_notebook(path, source):
    """(path, the notebook at path pointed at the launcher, where to save what is there first or None). Nothing is
    written yet. A saved copy is never overwritten: an import after an undo uses the next free name."""
    from .dashboard.notebook import notebook_text
    notebook = json.loads(notebook_text())
    notebook["cells"][0]["source"], save_as = source.splitlines(keepends=True), None
    if not path.parent.is_dir() or not os.access(path.parent, os.W_OK):
        raise Stop(f"The notebook's directory {path.parent} cannot be written")
    if path.exists():
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
            cells = existing.get("cells") or [{}]
            "".join(cells[0].get("source", ""))
        except (ValueError, AttributeError, TypeError, KeyError, IndexError) as exc:
            raise Stop(f"{path} is not a readable notebook, so nothing was changed: {exc}") from exc
        if len(cells) != 1 or "".join(cells[0].get("source", "")) != source:
            names = (path.with_name(path.name + ".before-import" + (f"-{number}" if number > 1 else ""))
                     for number in range(1, 1000))
            save_as = next(name for name in names if not name.exists())
        notebook["metadata"] = existing.get("metadata", notebook["metadata"])
    return path, notebook, save_as


def install(home, repo, commit, tree, dashboard_home, *, python_path=(), notebook=None, register=None,
            project="rockflow", check=None):
    """Install one reviewed commit as the running release. Host files are read, and never moved or rewritten.

    check: how to try the release before it becomes current. None uses the dashboard runtime of this interpreter
    when it has Streamlit; otherwise the first opening of the dashboard is the check, and the state says "starting".
    """
    from .workspace import Workspace
    home, dashboard_home = Path(home).expanduser().resolve(), Path(dashboard_home).expanduser().resolve()
    release = identity({"commit": commit, "tree": tree})
    source = GitRepo(Path(repo).expanduser().resolve())
    ref = source.output("symbolic-ref", "-q", "HEAD", ok=(0, 1))
    if not ref or source.head(ref) != commit:
        raise Stop(f"Check out the source branch at exactly {commit} first. It is at {source.head('HEAD')}")
    if source.git("status", "--porcelain", "--untracked-files=all"):
        raise Stop("The source checkout has uncommitted or untracked files. Keep them elsewhere first")
    if home == source.root or source.root in home.parents:
        raise Stop("Use a release home outside the source repository")
    if not (dashboard_home / "projects.json").exists() and not register:
        raise Stop(f"{dashboard_home} has no projects.json. Name the dashboard home that is in use now")
    ws = Workspace(dashboard_home)
    registered = None
    if register and not any(is_repo(entry, source) for entry in ws.projects()):
        registered = _register(ws, register, project)
    try:
        return _install(home, source, release, ref, ws, python_path, notebook, check)
    except BaseException:
        if registered:
            registered()
        raise


def _install(home, source, release, ref, ws, python_path, notebook, check):
    dashboard_home = ws.home
    entry = next((entry for entry in ws.projects() if is_repo(entry, source)), None)
    if entry is None:
        raise Stop(f"No registered project uses {source.root}. Add --register with that project's configuration file")
    if "refs/heads/" + entry["base"].replace("refs/heads/", "", 1) != ref:
        raise Stop(f"Project {entry['id']} targets {entry['base']}, but the checkout is on {ref}")
    paths = [str(Path(path).expanduser().resolve()) for path in python_path]
    host = dict(repo=str(source.root), ref=ref, dashboard_home=str(dashboard_home), python_path=paths)
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    with _publishing(home):
        books = [_entry_notebook(path, entry_source(home)) for path in [home / "rockflow_dashboard.ipynb"] + (
            [Path(notebook).expanduser().resolve()] if notebook else [])]  # Read before anything is changed.
        directory = stage(home, source, release)
        problems = _adapter_problems(ws, [str(directory)] + paths)
        if problems:
            raise Stop("These registered projects would not work from the release: " + "; ".join(problems))
        if check is None and importlib.util.find_spec("streamlit"):
            check = _check
        script = directory / "rockflow" / "launcher.py"
        receipt = check(home, host, release, script) if check else None
        installed, record = home / (launcher.NAME + ".py"), home / "release.json"
        used, way_back, in_use = read(home) if record.exists() else None, True, None
        if used:
            in_use = used.get("previous_host") if used["status"] == "starting" and used.get("previous") else None
            in_use = in_use or used["host"]
            if not (Path(in_use["dashboard_home"]) / "projects.json").exists():
                in_use = host  # Its dashboard home moved: going back means its program with the new settings.
            try:
                intact(home, baseline(used))
            except LaunchError:
                way_back = False  # Its files are damaged. There is nothing to go back to.
        if used and way_back and check and baseline(used) != release and installed.read_bytes() != script.read_bytes():
            # The release in use is what a failed start goes back to, and the new launcher has to start it then.
            try:
                check(home, in_use, baseline(used), script)
            except Stop as exc:
                raise Stop("The new launcher does not start the release in use, so nothing was changed. Import into a "
                           f"new --home instead, which leaves this one as it is. {exc}") from exc

        from .dashboard.theme import write_config
        write_config(home)
        if used:  # They only open the launcher, whichever release it runs.
            _write_notebooks(books)
        with state_lock(home):
            state = read(home) if used else {"version": 1, "history": []}
            if used and state.get("current") != used.get("current"):
                raise Stop("Another release was deployed meanwhile. Import again")
            before = record.read_bytes() if used else None
            if state.get("current") == release:
                if state.get("previous"):  # It ran with the settings this import replaces, unless an import said so.
                    state.setdefault("previous_host", state["host"])
            else:
                state.update(previous=baseline(state) if used and way_back else None, current=release)
                state["previous_host"] = in_use
            if not state["previous"]:
                state.pop("previous_host", None)
                if not way_back:
                    print(f"Release {_short(baseline(used)['commit'])} was damaged and is not kept as the way back.")
            state.update(host=host, status="starting", attempt=None, target=None, reason="", checked=receipt)
            launcher.event(state, "imported", release)
            # One write switches the release and its host settings. The launcher follows: until then the one in place
            # starts the new release, or goes back.
            write(home, state)
            try:
                launcher.install(home, script)
            except BaseException:
                if used:
                    write(home, json.loads(before))
                else:
                    record.unlink()
                raise
        if not used:
            try:
                _write_notebooks(books)
            except BaseException:
                record.unlink()  # Not installed. The daily notebook is written last, so it is as it was.
                raise
    return state


def _write_notebooks(books):
    for path, book, save_as in books:
        mode = path.stat().st_mode & 0o777 if path.exists() else 0o644
        if save_as:
            shutil.copy2(path, save_as)
        write(path.parent, book, path.name)
        path.chmod(mode)


def is_repo(entry, source):
    return bool(entry["repo"]) and Path(entry["repo"]).resolve() == source.root


def entry_source(home):
    """The notebook cell: it finds the launcher by its absolute path, whatever directory the host starts in."""
    return ("import sys\n\n"
            f"if {str(home)!r} not in sys.path:\n"
            f"    sys.path.insert(0, {str(home)!r})\n"
            f"from {launcher.NAME} import main\n\n"
            "main()")


def rollback(home):
    """The operator's way back from a release that starts but should not stay: the next start loads the previous one."""
    with _publishing(home), state_lock(home):
        state = read(home)
        if not state.get("previous"):
            raise Stop("There is no previous release to go back to")
        previous, current = identity(state["previous"]), identity(state["current"])
        intact(home, previous)
        if state.get("previous_host"):
            state.update(host=state["previous_host"], previous_host=state["host"])
        state.update(current=previous, previous=current, status="starting", attempt=None, target=None, reason="")
        launcher.event(state, "rolled_back", previous, replaced=current["commit"])
        write(home, state)
        return state


def launcher_differs(home, state):
    """Whether the current release carries another launcher than the installed one. Publishing never replaces the
    launcher: it has to be able to start the previous release too. The release was checked with the installed one."""
    own = Path(home) / "releases" / state["current"]["commit"] / "rockflow" / "launcher.py"
    return own.read_bytes() != (Path(home) / (launcher.NAME + ".py")).read_bytes()


def report(home):
    state = read(home)
    host = state["host"]
    lines = [f"Release home     {Path(home).resolve()}", f"Source           {host['repo']} ({host['ref']})",
             f"Dashboard home   {host['dashboard_home']}",
             f"Current          {state['current']['commit']}  tree {state['current']['tree']}",
             f"Previous         {(state.get('previous') or {}).get('commit', 'none')}", f"Status           {state['status']}"]
    if state.get("reason"):
        lines.append(f"Reason           {state['reason']}")
    loaded = state.get("loaded")
    if loaded:
        runs = launcher.process(loaded["process"][0]) == loaded["process"]
        lines.append(f"{'Running' if runs else 'Last loaded'}{' ' * (10 if runs else 6)}{loaded['commit']} by process "
                     f"{loaded['process'][0]} at {loaded['time']} (Python {loaded['python']}, Streamlit {loaded['streamlit']})")
    if not live(state):
        lines.append("Running          no dashboard process has reported the current release")
    if launcher_differs(home, state):
        lines.append("Launcher         older than the one in this release. The next import replaces it")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m rockflow.release", description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("import", help="Install one reviewed commit as the running release")
    add.add_argument("--home", required=True, help="Release home: a directory of its own, outside the repository")
    add.add_argument("--repo", required=True, help="The one source checkout, clean and at exactly --commit")
    add.add_argument("--commit", required=True, help="Full reviewed commit")
    add.add_argument("--tree", required=True, help="Full tree of that commit")
    add.add_argument("--dashboard-home", required=True, help="The dashboard home in use now (projects.json). It is kept")
    add.add_argument("--python-path", action="append", default=[], metavar="DIR",
                     help="Directory that holds host adapters named by project configurations. Repeatable")
    add.add_argument("--notebook", help="Existing notebook to point at the launcher. The original is saved beside it")
    add.add_argument("--register", metavar="CONFIG",
                     help="Add the source repository's project configuration when it is not registered yet")
    add.add_argument("--project", default="rockflow", metavar="NAME", help="The name --register gives it (rockflow)")
    for name, text in (("status", "Show which release is current and which one a process loaded"),
                       ("rollback", "Make the previous release current for the next start")):
        commands.add_parser(name, help=text).add_argument("--home", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "import":
            state = install(args.home, args.repo, args.commit, args.tree, args.dashboard_home,
                            python_path=args.python_path, notebook=args.notebook, register=args.register, project=args.project)
            print("Startup check: " + (f"passed in Python {state['checked']['python']} with Streamlit "
                                       f"{state['checked']['streamlit']}" if state["checked"] else
                                       "not run, because this Python has no Streamlit. Opening the dashboard is the check"))
        elif args.command == "rollback":
            rollback(args.home)
        print(report(args.home))
        if args.command != "status":
            print("Restart the dashboard. The status is 'deployed' once a new process has loaded this commit.")
    except (Stop, LaunchError, OSError, ValueError, KeyError) as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
