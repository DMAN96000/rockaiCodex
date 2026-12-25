"""Check the registered projects and this installation: python -m rockflow.maintenance [--home DIR] [--share]

It only reads. It repairs nothing, runs no check, calls no model, uses no network, and changes no repository, setting or
candidate. What it cannot establish by reading it says so: a program that exists is not a passing check, and a branch
compared with its upstream is compared with what was last fetched.

Each row is {"area", "state", "summary", "detail"}. A summary holds only fixed words and counts, so it can be shared. A
detail may name files, branches and settings, and stays on this machine.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sys

from . import check_setup, release
from .core import Settings, Stop, load, now, save
from .git import GitRepo
from .workspace import Workspace, default_home

RESULT = "maintenance.json"  # In the dashboard home: the last result, and nothing else.
OK, NOTE, ATTENTION, UNAVAILABLE = "ok", "note", "attention", "unavailable"
STATES = {OK: "OK", NOTE: "Note", ATTENTION: "Needs attention", UNAVAILABLE: "Could not be checked"}
DEPENDENCIES = ("pyproject.toml", "setup.py", "setup.cfg", "Pipfile", "environment.yml", "environment.yaml", "package.json")
GIT_BYTES = 4 * 1024 * 1024


def _row(area, state, summary, detail=""):
    return {"area": area, "state": state, "summary": summary, "detail": detail[:1000]}


def _count(number, one):
    return f"{number} {one}" + ("" if number == 1 else "s")


def repository(settings, repo):
    top = Path(repo.output("rev-parse", "--show-toplevel")).resolve()
    if top != Path(settings.repo).resolve():
        return _row("Repository", ATTENTION, "The registered folder is inside a Git repository and is not its root.",
                    f"Registered: {settings.repo}. Root: {top}")
    return _row("Repository", OK, "The registered folder is the root of its Git repository.", str(top))


def branch(settings, repo):
    current = repo.git("symbolic-ref", "--short", "-q", "HEAD", ok=(0, 1)).decode("utf-8", "replace").strip()
    try:
        repo.resolve(settings.base)
    except Stop as exc:
        return _row("Branch", ATTENTION, "The target branch of this project cannot be found.", f"{settings.base}: {exc}")
    if not current:
        return _row("Branch", NOTE, "No branch is checked out.", f"Target: {settings.base}")
    if settings.base not in (current, "refs/heads/" + current):
        return _row("Branch", NOTE, "Another branch than the target is checked out.",
                    f"Checked out: {current}. Target: {settings.base}")
    return _row("Branch", OK, "The target branch is checked out.", current)


def working_tree(settings, repo):
    raw = repo.git("status", "--porcelain", "-z", "--no-renames", "--ignore-submodules=all", max_stdout=GIT_BYTES)
    changed = [item for item in raw.decode("utf-8", "replace").split("\0") if item]
    if not changed:
        return _row("Working tree", OK, "Clean.")
    return _row("Working tree", NOTE, f"{len(changed)} changed or new file{'s' if len(changed) != 1 else ''}. "
                "This is ordinary while work is under way, and Accept waits until the target's checkout is clean.",
                ", ".join(item[3:] for item in changed[:12]) + (" …" if len(changed) > 12 else ""))


def remote(settings, repo):
    names = repo.output("remote").split()  # Names only: an address can hold a user name or a password.
    if not names:
        return _row("Remote", NOTE, "No remote is configured. The repository exists only here.")
    return _row("Remote", OK, f"{_count(len(names), 'remote')} configured.", ", ".join(names[:12]))


def upstream(settings, repo):
    base = settings.base if settings.base.startswith("refs/") else "refs/heads/" + settings.base
    row = repo.output("for-each-ref", "--format=%(upstream:short)%00%(upstream:track,nobracket)", base).split("\0")
    if len(row) != 2 or not row[0]:
        return _row("Upstream", NOTE, "The target branch follows no remote branch. The repository works without one.")
    if row[1] == "gone":
        return _row("Upstream", NOTE, "The remote branch the target follows was not found at the last fetch.", row[0])
    return _row("Upstream", OK if not row[1] else NOTE, f"{row[1] or 'Level'} compared with the last fetch. Nothing was fetched now.",
                row[0])


def regression_checks(settings, repo):
    if not settings.checks:
        return _row("Regression checks", ATTENTION, "No check is configured, so no change can be verified.")
    missing = []
    for check in settings.checks:
        program = sys.executable if check.argv[0] == "{python}" else check.argv[0]  # As the runner reads it.
        path = Path(program)
        found = (path if path.is_absolute() else Path(settings.repo) / path) if path.name != program else None
        if not (os.access(found, os.X_OK) and found.is_file() if found else shutil.which(program)):
            missing.append(check.name)
    limits = "; ".join(f"{check.name}: at most {check.timeout} seconds" for check in settings.checks)
    if missing:
        return _row("Regression checks", ATTENTION, f"The program of {_count(len(missing), 'check')} was not found.",
                    ", ".join(missing) + ". " + limits)
    return _row("Regression checks", OK, f"{_count(len(settings.checks), 'check')} configured, and the program of each exists. "
                "They were not run here. python -m rockflow check runs them.", limits)


def test_discovery(settings, repo):
    files = list(repo.entries(repo.resolve(settings.base)))
    looked, detail, reached = 0, [], 0
    for check in settings.checks:
        found = check_setup.discovery(check.argv, files)
        if found is None:
            continue
        looked += 1
        reached += len(found["reached"])
        advice = f" Suggested: -s {found['suggested_start']}." if found["suggested_start"] else ""
        if found["warnings"] or not found["reached"] or found["unreached"]:
            detail.append(f"{check.name}: reaches {len(found['reached'])} of "
                          f"{len(found['reached']) + len(found['unreached'])} test files. {' '.join(found['warnings'])}{advice}")
    if not looked:
        return _row("Test discovery", NOTE, "No check uses unittest discovery, so what is collected is known only from a run.")
    if detail:
        return _row("Test discovery", ATTENTION if not reached else NOTE, "Some test files are not reached by any one command."
                    if reached else "The configured command reaches no test file.", " ".join(detail))
    return _row("Test discovery", OK, f"The configured commands reach every tracked test file ({reached}). Only a run shows what "
                "they collect and whether it passes.")


def dependencies(settings, repo):
    found = [path for path in repo.entries(repo.resolve(settings.base)) if PurePosixPath(path).name in DEPENDENCIES
             or (PurePosixPath(path).name.startswith("requirements") and path.endswith(".txt"))]
    if not found:
        return _row("Dependencies", NOTE, "No dependency file is tracked. That does not say whether a package is installed.")
    return _row("Dependencies", OK, f"{_count(len(found), 'dependency file')} tracked. Installed packages were not compared.",
                ", ".join(sorted(found)[:12]))


def ui_check(settings, repo):
    if any(check.ui_probe for check in settings.checks):
        return _row("UI check", OK, "A check that observes the rendered page is registered. It was not run here.")
    return _row("UI check", NOTE, "Rendered UI verification is not available for this project. Changes to code are not affected.")


def source_release(entry, repo):
    """How the running installation compares with this project, when this is the project it was installed from."""
    home = release.installed()
    if home is None or not release.is_source(home, entry):
        return None
    state = release.read(home)
    commit, base = state["current"]["commit"], repo.resolve(entry["base"])
    detail = f"Installed: {commit}. Source: {base}"
    if commit == base:
        return _row("Release", OK, "The installed release is the current source.", detail)
    behind, ahead = repo.output("rev-list", "--left-right", "--count", f"{base}...{commit}").split()
    said = f"The source has {_count(int(behind), 'commit')} the installed release does not"
    if int(ahead):
        return _row("Release", ATTENTION, said + f", and lacks {ahead} the release has.", detail)
    return _row("Release", NOTE, said + ". Releasing them stays your decision.", detail)


def browser():
    """Whether a browser for UI checks appears to be there. Nothing is started, so this is not proof that one runs."""
    library = importlib.util.find_spec("playwright") is not None
    folder = Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or Path.home() / ".cache" / "ms-playwright")
    program = next((path for path in map(shutil.which, ("chromium", "chromium-browser", "google-chrome")) if path), None)
    program = program or next((str(path) for path in sorted(folder.glob("chromium*")) if path.is_dir()), None)
    if library and program:
        return _row("Browser", OK, "Playwright and a Chromium were found for this Python. Neither was started.", program)
    missing = [name for name, there in (("Playwright", library), ("Chromium", program)) if not there]
    return _row("Browser", NOTE, f"{' and '.join(missing)} not found for this Python. Only rendered UI checks need them, and a "
                "check may use another Python.")


def _guarded(area, function, *args):
    try:
        return function(*args)
    except Exception as exc:  # Whatever is damaged is one row. The rest is still checked.
        return _row(area, UNAVAILABLE, "This could not be read.", f"{type(exc).__name__}: {exc}")


def _worst(rows):
    states = {row["state"] for row in rows}
    return next((state for state in (ATTENTION, UNAVAILABLE) if state in states), OK)


def project(entry):
    if entry["error"]:
        rows = [_row("Registration", ATTENTION, "The settings of this project cannot be read or are not valid.", entry["error"])]
        return {"name": entry["name"], "state": _worst(rows), "rows": rows}
    rows = [_row("Registration", OK, "The settings are valid.", str(entry["config"]))]
    try:
        settings, repo = Settings.parse(load(entry["config"]), entry["config"].parent), GitRepo(entry["repo"])
    except (Stop, OSError, ValueError) as exc:
        rows.append(_row("Repository", UNAVAILABLE, "This could not be read.", str(exc)))
        return {"name": entry["name"], "state": _worst(rows), "rows": rows}
    for area, function in (("Repository", repository), ("Branch", branch), ("Working tree", working_tree), ("Remote", remote),
                           ("Upstream", upstream), ("Regression checks", regression_checks), ("Test discovery", test_discovery),
                           ("Dependencies", dependencies), ("UI check", ui_check)):
        rows.append(_guarded(area, function, settings, repo))
    aligned = _guarded("Release", source_release, entry, repo)
    return {"name": entry["name"], "state": _worst(rows), "rows": rows + ([aligned] if aligned else [])}


def check(ws):
    """The whole result. Reads only."""
    return {"checked_at": now(), "projects": [project(entry) for entry in ws.projects()],
            "installation": [_guarded("Browser", browser)]}


def run(ws):
    """check(), kept as the last result."""
    report = check(ws)
    save(ws.home / RESULT, report)
    return report


def last(ws):
    """The last kept result, or None when there is none that can be read."""
    try:
        report = load(ws.home / RESULT)
        for row in [*report["installation"], *(row for item in report["projects"] for row in item["rows"])]:
            if row["state"] not in STATES or not all(isinstance(row[key], str) for key in ("area", "summary", "detail")):
                return None
        return report if isinstance(report["checked_at"], str) and all(
            item["state"] in STATES and isinstance(item["name"], str) for item in report["projects"]) else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def text(report, *, share=False):
    lines = [f"RockFlow health check, {report['checked_at']}"]
    for number, item in enumerate(report["projects"], 1):
        lines += ["", f"Project {number}" if share else item["name"]]
        lines += _lines(item["rows"], share)
    return "\n".join(lines + ["", "This installation", *_lines(report["installation"], share)]) + "\n"


def _lines(rows, share):
    return [f"  {STATES[row['state']]:<21}{row['area']}: {row['summary']}"
            + (f"\n{'':23}{row['detail']}" if row["detail"] and not share else "") for row in rows]


def shared_text(report):
    """The result without anything that names a project, a file, a branch, a remote or this machine."""
    return text(report, share=True)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m rockflow.maintenance", description=__doc__.split("\n")[0])
    parser.add_argument("--home", type=Path, help="Dashboard home with projects.json (default: $ROCKFLOW_DASHBOARD_HOME or "
                                                  "~/.rockflow/dashboard)")
    parser.add_argument("--share", action="store_true", help="Leave out every name, path, branch and remote")
    parser.add_argument("--json", action="store_true", help="Print the whole result as JSON")
    args = parser.parse_args(argv)
    home = (args.home or default_home()).expanduser()
    if not home.is_dir():
        print("There is no dashboard home there, so nothing was checked.", file=sys.stderr)
        return 2
    try:
        report = run(Workspace(home))
    except (Stop, OSError) as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2) if args.json and not args.share else text(report, share=args.share), end="")
    return 1 if any(item["state"] != OK for item in report["projects"]) else 0


if __name__ == "__main__":
    sys.exit(main())
