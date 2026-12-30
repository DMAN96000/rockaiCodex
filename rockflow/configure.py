"""Dashboard settings: appearance, projects and models, validated and written safely.

Every write here:
- validates the complete new state first and reports every problem together; nothing is written while
  any remains;
- copies the file it replaces to HOME/backups first, keeping the newest KEEP_BACKUPS copies per file;
- replaces the file atomically with its permissions kept, so a failure leaves the original in place,
  and puts back the first file when a second, dependent write fails;
- for projects and models, is refused while this dashboard process runs a task, so a running task keeps
  the configuration and model selection it started with.

Registration reuses rockflow.onboarding: the same validation, check generation and never-replace file
creation as `rockflow register`. Unregistering removes a project from the dashboard's list only. Its
repository, configuration, run records, conversations, notes and candidate branches stay as they are,
and it can be registered again with its history.

This module never imports Streamlit.
"""
import argparse
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from hashlib import sha256
import json
import os
from fnmatch import fnmatch
from pathlib import Path
import re
import secrets
import shlex
import shutil
import sys
import tempfile
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import PurePosixPath

from .capacity import SHARED
from .case_data import regression_preflight
from .check_setup import RESULTS, VERIFIED, describe as describe_discovery, holds_tests
from .core import Settings, Stop, load, matches, now, object_keys, save
from .dashboard import theme
from .engine import CONTEXT_GROUPS, Engine
from .git import GitRepo
from .memory import carry_notes
from .model import (MODEL_OPTION_FIELDS, PROBE_SYSTEM, OVERRIDE_LABELS, accepts_png, adapter_capabilities, band_colours, bind_model, limit_source, load_model, png_limit,
                    probe_image, probe_model, selection_problems)
from .onboarding import (_check_errors, _problems, _with_interpreter, build, check_problems, detect,
                         regression_check, scan, write_new)
from .workspace import AUTOMATIC, RUNNER, parse_models, task_status

KEEP_BACKUPS = 20
APPEARANCE, UNREGISTERED, TESTS = "appearance.json", "unregistered.json", "model-tests.json"
# How registration problems name the dashboard's fields, instead of the CLI's options.
LABELS = {"repo": "Repository", "model_config": "Model connection", "checks_from": "Checks reused from",
          "python": "Python for the checks"}
CHECK_SOURCES = ("reuse", "detect", "manual")


class Invalid(Stop):
    """Nothing was saved. problems lists every reason, to show together."""

    def __init__(self, problems):
        super().__init__("Not saved. Resolve every problem below:\n" + "\n".join("- " + p for p in problems),
                         category="invalid")
        self.problems = list(problems)


# ----------------------------------------------------------------------------- safe writes
def backup(home, path):
    """Copy path into HOME/backups before it is replaced. Returns the copy, or None when there is no file yet."""
    path = Path(path)
    if not path.exists():
        return None
    folder = Path(home) / "backups"
    folder.mkdir(mode=0o700, exist_ok=True)
    prefix = f"{path.name}.{sha256(str(path.resolve()).encode()).hexdigest()[:8]}."
    target = folder / (prefix + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f") + ".bak")
    shutil.copy2(path, target)
    for stale in sorted(p for p in folder.iterdir() if p.name.startswith(prefix) and p.name.endswith(".bak"))[:-KEEP_BACKUPS]:
        stale.unlink()
    return target


@contextmanager
def settings_guard(paths, *, required):
    """POSIX directory locks survive atomic file replacement and disappear when the writer exits."""
    if os.name != "posix":
        if required:
            raise Stop("Regression setup activation needs POSIX directory locks.")
        yield
        return
    import fcntl
    with ExitStack() as stack:
        for directory in sorted({path.parent.resolve() for path in paths}):
            fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            stack.callback(os.close, fd)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise Stop("Project settings are being updated. Retry when the write finishes.") from exc
        yield


def write_json(home, path, value, *, expected=None, validate_project=None):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    paths = [path, Path(home) / "projects.json"] if validate_project else [path]
    with settings_guard(paths, required=expected is not None):
        if validate_project:
            validate_project()
        if expected is not None and (not path.exists() or load(path) != expected):
            raise Stop("The registration changed since it was reviewed.")
        return _write_json(home, path, value)


def _write_json(home, path, value):
    """Back up path, then replace it atomically with value. Returns (changed, backup)."""
    path = Path(path)
    if path.exists():
        try:
            if load(path) == value:
                return False, None
        except (OSError, ValueError):
            pass
    copy = backup(home, path)
    mode = (path.stat().st_mode & 0o777) if path.exists() else 0o600
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".rockflow-settings-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(name, mode)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)
    return True, copy


def _undo(path, written):
    """Put a file back as it was before write_json, after a later dependent write failed."""
    changed, copy = written
    if not changed:
        return
    if copy is None:
        Path(path).unlink(missing_ok=True)
        return
    fd, name = tempfile.mkstemp(dir=Path(path).parent, prefix=".rockflow-settings-")
    os.close(fd)
    try:
        shutil.copy2(copy, name)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def _words(items):
    items = list(items)
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _plural(count, one, many=None):
    return f"{count} {one if count == 1 else (many or one + 's')}"


# ----------------------------------------------------------------------------- appearance
def _known(choice, named=()):
    """A named color set, or a color of one's own (#rrggbb)."""
    return isinstance(choice, str) and (choice in named or theme.own_color(choice) == choice)


def appearance(home):
    """The saved preset, accent and, where one was picked, text color, or the default with the reason a saved file could not be used."""
    path = Path(home) / APPEARANCE
    result = dict(theme.DEFAULT, error=None)
    if not path.exists():
        return result
    try:
        data = load(path)
        object_keys(data, ("preset", "accent"), ("text",))
        if not _known(data["preset"], theme.PRESETS) or not _known(data["accent"], theme.ACCENTS):
            raise Stop("unknown preset or accent")
        if "text" in data and not _known(data["text"]):
            raise Stop("unknown text color")
    except (Stop, OSError, ValueError) as exc:
        return dict(result, error=f"{path} could not be used ({exc}), so the default appearance is shown.")
    return dict(data, error=None)


def save_appearance(home, preset, accent, text=None):
    """Save the appearance. text: a text color of one's own, or None for the theme's. It changes only how the dashboard looks, never what a task does."""
    preset, accent, problems = theme.own_color(preset) or preset, theme.own_color(accent) or accent, []
    if not _known(preset, theme.PRESETS):
        problems.append(f"Unknown preset {preset}.")
    if not _known(accent, theme.ACCENTS):
        problems.append(f"Unknown accent {accent}.")
    if text is not None and not theme.own_color(text):
        problems.append(f"Unknown text color {text}.")
    if problems:
        raise Invalid(problems)
    write_json(home, Path(home) / APPEARANCE, dict({"preset": preset, "accent": accent}, **({"text": theme.own_color(text)} if text else {})))


# ----------------------------------------------------------------------------- projects
def _projects_file(ws):
    path = ws.home / "projects.json"
    if not path.exists():
        return {"projects": []}
    data = load(path)
    ws.projects()  # Refuses a list with a mistake in it rather than rewriting it.
    return data


def unregistered(ws):
    """Projects removed from the list, newest last. Their files are untouched and they can be registered again."""
    path = ws.home / UNREGISTERED
    if not path.exists():
        return []
    data = load(path)
    if not isinstance(data, dict) or not isinstance(data.get("projects"), list):
        raise Stop(f"Unreadable list of unregistered projects {path}")
    return data["projects"]


def _config_path(ws, value):
    path = Path(value).expanduser()
    return (path if path.is_absolute() else ws.home / path).resolve()


def _taken_ids(ws):
    taken = {p["id"] for p in ws.projects()} | {p.get("id") for p in unregistered(ws)}
    taken |= {c.get("project") for c in ws._read_index()["conversations"]}
    folder = ws.home / "projects"
    if folder.is_dir():
        taken |= {p.name[:-5] for p in folder.iterdir() if p.name.endswith(".json")}
        taken |= {p.name[:-10] for p in folder.iterdir() if p.name.endswith(".json.runs")}
    return taken


def _new_id(ws, name):
    base = re.sub(r"[^a-z0-9._-]+", "-", name.lower()).strip("-._")[:56].strip("-._") or "project"
    taken, key, number = _taken_ids(ws), base, 2
    while key in taken:
        key, number = f"{base}-{number}", number + 1
    return key


def _project_name(form, problems):
    name = (form.get("name") or "").strip()
    if not name:
        problems.append("Name the project.")
    elif len(name) > 80 or not name.isprintable():
        problems.append("The project name can have at most 80 printable characters.")
    return name


def _patterns(value):
    items = [item.strip() for item in re.split(r"[,\n]", value or "") if item.strip()]
    return items or None


def _python(form):
    value = (form.get("python") or "").strip()
    return Path(value).expanduser() if value else None


def _manual_check(command, files, tests):
    """One behavioral regression check from a typed command, built like register's. (check, problems)."""
    try:
        argv = shlex.split(command or "")
    except ValueError as exc:
        return None, [f"Test command: {exc}."]
    if not argv:
        return None, ["Enter the command that runs the project's tests."]
    program, problems = argv[0], []
    if program != "{python}":
        path = Path(program).expanduser()
        if path.is_absolute():
            found = path.is_file() and os.access(path, os.X_OK)
        elif "/" in program or "\\" in program:
            found = False
            problems.append(f"Test command: use a program on PATH, an absolute path or {{python}}, not {program}.")
        else:
            found = shutil.which(program) is not None
        if not found and not problems:
            problems.append(f"Test command: {program} was not found as an executable program.")
    return dict(regression_check("{python}", "unittest", files, tests), argv=argv), problems


def _parse_problems(checks):
    return [f"Test command: {error}." for error in _check_errors(checks or ())]


def _covering(git, head, checks, unrun):
    """The checks with what is missing to run the tests in these files: one for the unittest files of a folder, one for the
    other runner.

    Only files of the base branch: a check for one that the change adds could not be tried there. A pytest check stays
    optional, because a mandatory one is refused; RockFlow selects it whenever nothing else runs its tests. They protect
    the files they run, and close no other test to a change.
    """
    files, _, tests, _ = scan(git, head)
    known, checks, other, plain = set(files), [dict(check) for check in checks], [], {}
    closed = [path for check in checks if check.get("visibility") in ("contract-only", "hidden") for path in check.get("protected_paths", ())]

    def read(path):
        return git.git("cat-file", "blob", f"{head}:{path}", max_stdout=2000000).decode("utf-8", "replace")

    def hides(folder, pattern):  # A visible check must not run a neighbour that a hidden one protects.
        return any(matches(path, closed) and fnmatch(PurePosixPath(path).name, pattern)
                   and PurePosixPath(folder) in PurePosixPath(path).parents for path in git.entries(head))

    for path in unrun:
        if path in known:
            kinds = holds_tests(read(path))
            (other if kinds[0] or kinds[3] and not kinds[1] else plain.setdefault(str(PurePosixPath(path).parent), [])).append(path)
    commands = []
    if other:
        commands.append((["-m", "pytest", "-q", *other], other))
    for folder, paths in sorted(plain.items()):
        # From above the outermost package, as an import needs it: a project inside this one has its own such folder.
        place = PurePosixPath(folder)
        while str(place) != "." and f"{place}/__init__.py" in known:
            place = place.parent
        top = ["-t", str(place)] if str(place) != folder else []
        while paths:
            pattern = next(p for p in ("test*.py", "*_test.py", PurePosixPath(paths[0]).name) if fnmatch(PurePosixPath(paths[0]).name, p))
            same = [path for path in paths if fnmatch(PurePosixPath(path).name, pattern)]
            if len(same) == 1 or hides(folder, pattern):
                same, pattern = same[:1], PurePosixPath(same[0]).name
            if not hides(folder, pattern):
                commands.append((["-m", "unittest", "discover", "-v", "-b", "-s", folder, *top, "-p", pattern], same))
            paths = [path for path in paths if path not in same]
    names, number = {check["name"] for check in checks}, 0
    declared = sorted({path for check in checks for path in check.get("project_tests", ())})  # The owner opened these already.
    for argv, paths in commands:
        number += 1
        while f"more-tests-{number}" in names:
            number += 1
        checks.append(dict(regression_check("{python}", "unittest", files, tests), name=f"more-tests-{number}", argv=["{python}", *argv],
                           protected_paths=paths, protect_baseline_tests=False, purpose="Run the tests that no other check runs.",
                           **({"always": False} if "pytest" in argv else {"project_tests": declared} if declared else {})))
    return checks


def missing_check(ws, project_id, unrun):
    """What add_missing_check would save, as check_edit shows it, with added: the lines of the checks. Writes nothing."""
    checked = check_edit(ws, project_id, _missing_form(ws, project_id, unrun))
    before = [] if checked["raw"] is None else load(checked["config"])["checks"]
    return dict(checked, added=[check for check in (checked["raw"] or {}).get("checks", ()) if check not in before])


def _missing_form(ws, project_id, unrun):
    return dict(edit_form(ws, project_id), checks="missing", unrun=tuple(unrun), limit=None)


def add_missing_check(ws, project_id, unrun, runner=RUNNER):
    """Add the checks that run the tests in these files, once each was seen to run tests on the base branch.

    A check that runs nothing, or does not pass on the original, would only stop every later change. Tests that the project's
    own settings leave out are its owner's to run: they can reach a live service, so nothing here turns them on.
    """
    shown = missing_check(ws, project_id, unrun)
    if shown["problems"]:
        raise Invalid(shown["problems"])
    settings = Settings.parse(shown["raw"], shown["config"].parent)
    names = {check["name"] for check in shown["added"]}
    with runner.testing("Try the checks"), tempfile.TemporaryDirectory(prefix="rockflow-checks-") as scratch:
        tried = Engine(replace(settings, storage=Path(scratch).resolve() / "runs",
                               checks=tuple(check for check in settings.checks if check.name in names)), None).validate_checks()
    for row in tried["checks"]:
        if row.get("tests_deselected"):
            raise Stop(f"Nothing was saved: the project's own pytest settings leave out {row['tests_deselected']} of these tests, so "
                       "this check would not run them. If they are safe to run with every change, set up a check in the project's "
                       "configuration file whose command selects them.")
        if row["result"] in VERIFIED:
            silent = [path for path in unrun if path in row["argv"] and path not in row.get("pytest_files", ())]
            if silent:
                raise Stop(f"Nothing was saved: {row['name']} passed on the original without showing that it ran {', '.join(silent[:6])}. "
                           "Set up a check that does in the project's configuration file.")
            continue
        lines = [line for line in row["output"].splitlines() if re.match(r"(?:FAILED|ERROR) \S+\.py|\w*Error: ", line)] or (
            row["output"].strip().splitlines()[-1:] or ["It printed nothing."])
        raise Stop(f"Nothing was saved: {row['name']} does not pass on the original, so it would stop every change. "
                   f"{RESULTS[row['result']]}. {' '.join(lines[:3])[:400]} "
                   + ("Repair these tests on the base branch first" if row["result"] == "failed" else
                      "Install what it needs for the project's Python") + ", or set up a check in Settings.")
    if missing_check(ws, project_id, unrun)["added"] != shown["added"]:
        raise Stop("Nothing was saved: the project changed while the check was tried. Try again.")
    return save_edit(ws, project_id, _missing_form(ws, project_id, unrun), runner=runner)


_INTERPRETER = re.compile(r"(?:pythonw?|pypy|py)(?:[0-9.]+)?(?:\.exe)?")


def _current_interpreter(raw):
    """The interpreter the project's checks already run with, so a new check keeps using it."""
    for check in raw.get("checks", []):
        argv = check.get("argv") or [""]
        if Path(argv[0]).is_absolute() and _INTERPRETER.fullmatch(Path(argv[0]).name):
            return Path(argv[0])
    return Path(sys.executable)


def _describe_checks(checks):
    return [f"{check['name']}: {' '.join(shlex.quote(str(a)) for a in check['argv'])}" for check in checks]


TIME_LIMIT = (1, 1800)
TIME_LIMIT_HELP = f"Time limit: enter whole seconds from {TIME_LIMIT[0]} to {TIME_LIMIT[1]}"


def _limits(checks):
    """{check name: seconds} as the checks are configured now."""
    return {check["name"]: check.get("timeout", 120) for check in checks}


def _limit_text(checks):
    """The time limits as the form shows them: one number, or one per check when there are several."""
    limits = _limits(checks)
    return str(next(iter(limits.values()))) if len(limits) == 1 else ", ".join(f"{n}: {v}" for n, v in limits.items())


def _with_limits(checks, value, problems, before=()):
    """The checks with the time limits typed in the form. One number applies to every check.

    before: the checks being replaced. The form was filled in with their limits, so naming one of them is no mistake.
    """
    value = (value or "").strip()
    if not value:
        return checks
    named = {}
    for part in value.split(","):
        name, separator, seconds = part.rpartition(":")
        seconds = seconds.strip()
        if not (seconds.isascii() and seconds.isdigit() and TIME_LIMIT[0] <= int(seconds) <= TIME_LIMIT[1]) or (
                not separator and "," in value):
            problems.append(TIME_LIMIT_HELP + (", as in: regression: 600, smoke: 60." if len(checks) > 1 else "."))
            return checks
        if separator and name.strip() not in {check["name"] for check in (*checks, *before)}:
            problems.append(f"Time limit: there is no check named {name.strip()}. The checks are "
                            f"{_words([check['name'] for check in checks])}.")
            return checks
        named[name.strip() if separator else None] = int(seconds)
    limited = []
    for check in checks:
        seconds = named.get(check["name"], named.get(None))
        limited.append(check if seconds in (None, check.get("timeout", 120)) else dict(check, timeout=seconds))
    return limited


def _describe_limits(checks):
    return "; ".join(f"{name}: {seconds} s" for name, seconds in _limits(checks).items())


def _dropped(before, after):
    """What replacing the checks leaves behind: whole checks, and settings the owner had given one of the same name."""
    kept = {check["name"]: check for check in after}
    lost = []
    for check in before:
        if check["name"] not in kept:
            lost.append(f"the check {check['name']}")
            continue
        fields = sorted(key for key in check if key not in ("name", "argv", "kind", "timeout", "purpose", "applies_when",
                                                            "failure_report", "protected_paths")
                        and check[key] and not kept[check["name"]].get(key))
        if fields:
            lost.append(f"{', '.join(fields)} of {check['name']}")
        paths = sorted(set(check.get("protected_paths") or ()) - set(kept[check["name"]].get("protected_paths") or ()))
        if paths:
            lost.append(f"the protection of {', '.join(paths[:6])}" + (f" and {len(paths) - 6} more" if len(paths) > 6 else ""))
    return lost


def _discovery_lines(checks, files):
    """[(check name, how its unittest discovery would look at the tracked files)]. Nothing runs."""
    return [(check["name"], line) for check in checks for line in [describe_discovery(check["argv"], files)] if line]


def connections(ws):
    """The model connections a new project can use: [(key, label)]. Each registered project's, then a file."""
    found = []
    for entry in ws.projects():
        if not entry["error"]:
            try:
                adapter = load(entry["config"]).get("adapter", "")
            except (OSError, ValueError):
                continue
            found.append((f"project:{entry['id']}", f"Same as {entry['name']} ({adapter})"))
    return found + [("file", "From a model connection file…")]


def check_project(ws, form):
    """Validate a new project and build exactly what registering it would save. Writes nothing.

    form: repo, name, base, read, write, checks (reuse, detect or manual), reuse, command, python,
    connection (project:<id> or file) and connection_file. Returns problems (all of them), and when
    there are none, the preview rows, id, config path and the raw configuration.
    """
    problems = []
    registered = ws.projects()
    name = _project_name(form, problems)
    text_repo = (form.get("repo") or "").strip()
    repo = Path(text_repo).expanduser() if text_repo else None
    if repo is None:
        problems.append("Enter the location of the repository.")
    elif not repo.is_absolute():
        problems.append("Enter the repository's full path, such as ~/projects/app or /srv/app.")
        repo = None
    elif not repo.is_dir():
        problems.append(f"Repository {text_repo} was not found.")
        repo = None
    if repo is not None:
        root = repo.resolve()
        for entry in registered:
            if entry["repo"] and Path(entry["repo"]) == root:
                problems.append(f"{root} is already registered as {entry['name']}. Edit that project instead.")
        for entry in unregistered(ws):
            if entry.get("repo") and Path(entry["repo"]) == root and _restorable(ws, entry) is None:
                problems.append(f"{root} was registered before as {entry.get('name', entry['id'])}. Register it again "
                                "from Unregistered projects to bring back its conversations, notes and run records.")
    key = _new_id(ws, name) if name else "project"
    output = ws.home / "projects" / f"{key}.json"
    connection = form.get("connection") or ""
    model_config = None
    if connection.startswith("project:"):
        source = next((p for p in registered if p["id"] == connection[8:] and not p["error"]), None)
        model_config = source["config"] if source else None
        if model_config is None:
            problems.append("Choose a project whose model connection to use.")
    elif (form.get("connection_file") or "").strip():
        model_config = Path(form["connection_file"].strip()).expanduser()
    else:
        problems.append("Choose the model connection: another project's, or a model connection file.")
    mode = form.get("checks")
    checks_from = checks = None
    if mode == "reuse":
        source = next((p for p in registered if p["id"] == form.get("reuse") and not p["error"]), None)
        if source is None:
            problems.append("Choose the project whose checks to reuse.")
        else:
            checks_from = source["config"]
    elif mode not in CHECK_SOURCES:
        problems.append("Choose how to set up the regression checks.")
    interpreter = _python(form)
    args = argparse.Namespace(
        config=output, register_config=None, repo=repo.resolve() if repo else None, model_config=model_config,
        checks_from=checks_from, suite=None, python=interpreter, local_read=None, read=_patterns(form.get("read")),
        write=_patterns(form.get("write")), preview=False, base=(form.get("base") or "").strip() or None)
    found = [p for p in _problems(args, LABELS) if not p.startswith(("Name the application checkout",
                                                                   "--model-config PATH is required"))]
    problems += found
    evidence, git, head = "", None, None
    if repo is not None and not any(p.startswith(LABELS["repo"]) for p in found):
        git = GitRepo(repo.resolve())
        head = git.resolve(args.base or git.output("symbolic-ref", "--short", "HEAD"))
    if mode == "detect" and git is not None:
        check, evidence = detect(git, head, "{python}")
        if check is None:
            problems.append(f"{evidence}, so no checks could be detected. Reuse another project's checks or "
                            "enter the command that runs the tests.")
        checks = [check] if check else None
    elif mode == "manual":  # The command is checked even when the repository has a problem of its own.
        files, _, tests, _ = scan(git, head) if git is not None else ([], [], [], False)
        check, trouble = _manual_check(form.get("command"), files, tests)
        problems += trouble
        checks = [check] if check else None
    problems += _parse_problems(checks)
    if checks:
        checks = _with_limits(checks, form.get("limit"), problems)
    if problems:
        return {"problems": problems}
    args.checks = checks
    try:
        raw, info = build(args)
    except (Stop, OSError, ValueError) as exc:
        return {"problems": [str(exc)]}
    if not raw["checks"]:
        return {"problems": ["The reused project has no checks. Choose another source for the checks."]}
    source = {"reuse": f"reused from {next(p['name'] for p in registered if p['config'] == checks_from)}"
              if checks_from else "", "detect": f"detected: {evidence}", "manual": "entered here"}[mode]
    try:
        coverage = regression_preflight(Settings.parse(raw, output.parent), GitRepo(info["root"]), info["head"])
    except Stop as exc:
        coverage = f"Regression setup: {exc}"
    rows = [("Name", name), ("Repository", f"{info['root']} — read, and changed only on RockFlow's own task branches"),
            ("Base branch", f"{info['base']} at {info['head'][:12]}"),
            ("Read and write scope", f"read {', '.join(raw['read'])}; write {', '.join(raw['write'])}"),
            ("Checks", "; ".join(_describe_checks(raw["checks"])) + f" ({source})"),
            *(("Test discovery" if len(raw["checks"]) == 1 else f"Test discovery, {name}", line)
              for name, line in _discovery_lines(raw["checks"], git.entries(info["head"]))),
            ("Time limit", _describe_limits(raw["checks"])),
            ("Regression coverage", coverage),
            ("Model connection", raw["adapter"] + (f", from {model_config}" if connection == "file" else
                                                   f", same as {connection[8:]}")),
            ("Configuration", str(output)), ("Run records", raw["storage"])]
    return {"problems": [], "preview": rows, "id": key, "config": output, "raw": raw, "name": name,
            "note": "Registering writes the configuration file and adds the project to the dashboard's list. "
                    "The repository is not changed."}


def register_project(ws, form, runner=RUNNER):
    """Register a new project after the same checks as the preview. Returns a confirmation sentence."""
    with runner.exclusive():
        checked = check_project(ws, form)
        if checked["problems"]:
            raise Invalid(checked["problems"])
        data = _projects_file(ws)
        output = checked["config"]
        write_new(output, checked["raw"])
        try:
            write_json(ws.home, ws.home / "projects.json", {"projects": data["projects"] + [
                {"id": checked["id"], "config": str(output.relative_to(ws.home)), "name": checked["name"]}]})
        except BaseException:
            output.unlink(missing_ok=True)  # The file this call created; nothing else refers to it yet.
            raise
    return f"Registered {checked['name']}. It is now in the project list."


def edit_form(ws, project_id):
    """Current values for the edit form."""
    entry = ws.project(project_id)
    return {"name": entry["name"], "base": entry["base"] or "", "checks": "keep", "reuse": "", "command": "",
            "python": "", "limit": "" if entry["error"] else _limit_text(load(entry["config"]).get("checks") or [])}


def _restorable(ws, entry):
    """None when an unregistered project's configuration still loads, else the reason it cannot come back."""
    try:
        path = _config_path(ws, entry["config"])
        Settings.parse(load(path), path.parent)
    except (Stop, OSError, ValueError, KeyError, TypeError) as exc:
        return str(exc)
    return None


def _conversation_states(ws, project_id, engine):
    """For each conversation: (can continue under engine's settings, waiting for the operator, candidate ready)."""
    states = []
    for conversation in ws.conversations(project_id):
        try:
            turns = ws.turns(conversation["id"])
        except Stop:
            continue
        if not turns:
            continue
        latest = turns[-1]
        if not engine.matches_policy(latest["turn"]):
            continue
        status = task_status(latest)
        run = latest.get("run") or {}
        waiting = status["key"] == "needs_answer" or (status["key"] in ("stopped", "review_blocked")
                                                       and status.get("continuable"))
        ready = status["key"] == "ready" and run.get("status") == "ready" and not run.get("acceptance")
        states.append((conversation, waiting, ready))
    return states


def check_edit(ws, project_id, form):
    """What saving an edit would change, and its effect on existing conversations. Writes nothing.

    form: name, base, checks (keep, reuse, detect or manual), reuse, command, python.
    """
    entry = ws.project(project_id)
    problems, changes = [], []
    name = _project_name(form, problems)
    if not problems and name != entry["name"]:
        changes.append(("Name", entry["name"], name))
    mode = form.get("checks") or "keep"
    base = (form.get("base") or "").strip()
    if entry["error"]:
        if base != (entry["base"] or "") or mode != "keep":
            problems.append(f"Only the name can be changed while the configuration cannot be read: {entry['error']}")
        return {"problems": problems, "changes": changes, "raw": None, "name": name, "impact": []}
    config = entry["config"]
    old_raw = load(config)
    raw = deepcopy(old_raw)
    git = GitRepo(entry["repo"])
    if not base:
        problems.append("Name the base branch.")
    elif base != entry["base"]:
        try:
            head = git.resolve(base)
        except Stop as exc:
            problems.append(f"Base branch {base}: {exc}")
        else:
            raw["base"] = base
            changes.append(("Base branch", entry["base"], f"{base} at {head[:12]}"))
    interpreter = (_python(form) or _current_interpreter(old_raw)).absolute()
    if _python(form) and (not interpreter.is_file() or not os.access(interpreter, os.X_OK)):
        problems.append(f"{LABELS['python']} {form['python']} is not an executable interpreter.")
    checks = None
    if mode == "reuse":
        source = next((p for p in ws.projects() if p["id"] == form.get("reuse") and not p["error"]), None)
        if source is None or source["id"] == project_id:
            problems.append("Choose another project whose checks to reuse.")
        else:
            checks = load(source["config"]).get("checks")
            problems += check_problems(checks, source["config"], LABELS["checks_from"])
    elif mode == "missing" and not problems:
        checks = _covering(git, git.resolve(raw["base"]), old_raw.get("checks") or [], form["unrun"])
        if checks == old_raw.get("checks"):
            problems.append("No check can be suggested for these files. Add one in the project's configuration file.")
    elif mode in ("detect", "manual") and not problems:
        head = git.resolve(raw["base"])
        if mode == "detect":
            check, evidence = detect(git, head, "{python}")
            if check is None:
                problems.append(f"{evidence}, so no checks could be detected. Keep the current checks, reuse "
                                "another project's, or enter the command that runs the tests.")
            checks = [check] if check else None
        else:
            files, _, tests, _ = scan(git, head)
            check, trouble = _manual_check(form.get("command"), files, tests)
            problems += trouble + _parse_problems([check] if check else [])
            checks = [check] if check else None
    elif mode not in ("keep", "reuse", "detect", "manual", "missing"):
        problems.append("Choose how to set up the regression checks.")
    impact, replaced, old_checks = [], [], old_raw.get("checks") or []
    if checks is not None and not problems:
        raw["checks"] = _with_interpreter(checks, interpreter)
    if mode != "reuse" and not problems:
        # Without a typed limit a check keeps the one its owner gave it, also when its command is replaced.
        limit = form.get("limit")
        if limit is None:
            limit = ", ".join(f"{name}: {seconds}" for name, seconds in _limits(old_checks).items())
        raw["checks"] = _with_limits(raw.get("checks") or [], limit.strip() or "120", problems, before=old_checks)
    if not problems and raw.get("checks") != old_raw.get("checks"):
        def without_limit(items):
            return [{key: value for key, value in item.items() if key != "timeout"} for item in items]

        if without_limit(raw["checks"]) != without_limit(old_checks):
            changes.append(("Checks", "; ".join(_describe_checks(old_checks)) or "none",
                            "; ".join(_describe_checks(raw["checks"]))))
            files = git.entries(git.resolve(raw["base"]))
            replaced += [f"Test discovery of {name}: {line}" for name, line in _discovery_lines(raw["checks"], files)]
            lost = _dropped(old_checks, raw["checks"])
            if lost:
                replaced.append(f"Replacing the checks drops {_words(lost)}. Add what is still needed to the "
                              "configuration file.")
        if _limits(raw["checks"]) != _limits(old_checks):
            changes.append(("Time limit", _describe_limits(old_checks) or "none", _describe_limits(raw["checks"])))
    if not problems and raw != old_raw:
        try:
            old_engine = Engine(Settings.parse(old_raw, config.parent), None)
            new_engine = Engine(Settings.parse(raw, config.parent), None)
        except (Stop, OSError, ValueError) as exc:
            problems.append(str(exc))
        else:
            if new_engine.policy != old_engine.policy:
                groups = [label for key, _, label in CONTEXT_GROUPS if old_engine.context[key] != new_engine.context[key]]
                states = _conversation_states(ws, project_id, old_engine)
                if states:
                    impact.append(f"{_plural(len(states), 'conversation')} started under the current settings will "
                                  f"become read-only, because {_words(groups or ['the settings'])} change. Start a "
                                  "new conversation to continue their work.")
                waiting = sum(1 for _, w, _ in states if w)
                ready = sum(1 for _, _, r in states if r)
                if waiting:
                    impact.append(f"{_plural(waiting, 'task')} waiting for your answer or for Continue cannot be "
                                  "continued after this change.")
                if ready:
                    impact.append(f"{_plural(ready, 'reviewed candidate')} will no longer be accepted, because "
                                  f"{'it was' if ready == 1 else 'they were'} checked under the current settings.")
                if waiting or ready:
                    impact.append("Their implementations are kept. Revalidate in the conversation checks one again under "
                                  "the new settings, with fresh checks, review and approvals.")
    impact += replaced
    if not problems and not changes:
        problems.append("Nothing has changed.")
    impact.append("Project notes, conversations and run records stay with the project.")
    return {"problems": problems, "changes": changes, "raw": raw if raw != old_raw else None, "name": name,
            "impact": impact, "config": config}


def try_checks(ws, form, project_id=None, runner=RUNNER):
    """Run the checks the form describes once on the base branch, before anything is saved. Engine.validate_checks.

    The project, its configuration and its run records are not changed, and no model is called.
    """
    checked = check_edit(ws, project_id, form) if project_id else check_project(ws, form)
    if checked["problems"] not in ([], ["Nothing has changed."]):
        raise Invalid(checked["problems"])
    config = checked.get("config")
    if config is None:
        raise Stop("The project's configuration cannot be read, so its checks cannot be run.")
    settings = Settings.parse(checked["raw"] or load(config), config.parent)
    with runner.testing("Try the checks"), tempfile.TemporaryDirectory(prefix="rockflow-checks-") as scratch:
        return Engine(replace(settings, storage=Path(scratch).resolve() / "runs"), None).validate_checks()


def save_edit(ws, project_id, form, runner=RUNNER):
    """Save an edit after the same checks as its preview. Returns a confirmation sentence."""
    with runner.exclusive():
        checked = check_edit(ws, project_id, form)
        if checked["problems"]:
            raise Invalid(checked["problems"])
        entry = ws.project(project_id)
        data = _projects_file(ws)
        written = None
        if checked["raw"] is not None:
            # Notes kept under the current settings move to the project's identity file first, untouched.
            carry_notes(Engine(Settings.parse(load(entry["config"]), entry["config"].parent), None))
            written = write_json(ws.home, entry["config"], checked["raw"])
        try:
            if checked["name"] != entry["name"]:
                for item in data["projects"]:
                    if item["id"] == project_id:
                        item["name"] = checked["name"]
                write_json(ws.home, ws.home / "projects.json", data)
        except BaseException:
            if written:
                _undo(entry["config"], written)
            raise
    return f"Saved {checked['name']}: " + "; ".join(f"{label.lower()} is now {after}" for label, _, after in
                                                     checked["changes"]) + "."


def unregister_summary(ws, project_id):
    """Exactly what unregistering keeps, for the confirmation."""
    entry = ws.project(project_id)
    runs = branches = 0
    if entry["storage"] and (Path(entry["storage"]) / "runs").is_dir():
        runs = sum(1 for p in (Path(entry["storage"]) / "runs").iterdir() if (p / "run.json").exists())
    if entry["repo"]:
        try:
            listed = GitRepo(entry["repo"]).output("for-each-ref", "--format=%(refname)", "refs/heads/rockflow/")
            branches = len([line for line in listed.splitlines() if line])
        except Stop:
            branches = 0
    return {"name": entry["name"], "repo": entry["repo"], "config": entry["config"], "storage": entry["storage"],
            "conversations": len(ws.conversations(project_id)), "runs": runs, "branches": branches}


def unregister_project(ws, project_id, runner=RUNNER):
    """Remove a project from the dashboard's list. Deletes nothing. Returns a confirmation sentence."""
    with runner.exclusive():
        entry = ws.project(project_id)
        data = _projects_file(ws)
        listed = unregistered(ws)
        item = next(p for p in data["projects"] if p["id"] == project_id)
        kept = [p for p in data["projects"] if p["id"] != project_id]
        written = write_json(ws.home, ws.home / "projects.json", {"projects": kept})
        try:
            write_json(ws.home, ws.home / UNREGISTERED, {"projects": listed + [dict(
                item, name=entry["name"], repo=str(entry["repo"]) if entry["repo"] else None, unregistered=now())]})
        except BaseException:
            _undo(ws.home / "projects.json", written)
            raise
    return (f"Unregistered {entry['name']}. Its repository, configuration, run records, conversations, notes and "
            "candidate branches were left as they were. Register it again from Unregistered projects at any time.")


def restore_project(ws, project_id, runner=RUNNER):
    """Register an unregistered project again, with its conversations, notes and run records."""
    with runner.exclusive():
        listed = unregistered(ws)
        item = next((p for p in reversed(listed) if p.get("id") == project_id), None)
        if item is None:
            raise Stop(f"{project_id} is not an unregistered project")
        problems = []
        reason = _restorable(ws, item)
        if reason:
            problems.append(f"Its configuration cannot be used: {reason}")
        registered = ws.projects()
        if any(p["id"] == project_id for p in registered):
            problems.append(f"A project with the id {project_id} is already registered.")
        root = item.get("repo") and Path(item["repo"])
        clash = next((p for p in registered if root and p["repo"] and Path(p["repo"]) == root), None)
        if clash:
            problems.append(f"{root} is registered again already, as {clash['name']}.")
        if problems:
            raise Invalid(problems)
        data = _projects_file(ws)
        restored = {key: item[key] for key in ("id", "config", "name") if key in item}
        written = write_json(ws.home, ws.home / "projects.json", {"projects": data["projects"] + [restored]})
        try:
            write_json(ws.home, ws.home / UNREGISTERED, {"projects": [p for p in listed if p is not item]})
        except BaseException:
            _undo(ws.home / "projects.json", written)
            raise
    return f"Registered {item.get('name', project_id)} again, with its conversations, notes and run records."


# ----------------------------------------------------------------------------- models
_ADAPTERS = {}


def _adapter(settings):
    """The project's model adapter, loaded once per adapter and options. Loading makes no model call."""
    key = (settings.adapter, json.dumps(settings.model_options, sort_keys=True, default=str))
    if key not in _ADAPTERS:
        _ADAPTERS[key] = load_model(settings.adapter, settings.model_options)
    return _ADAPTERS[key]


def screenshot_limit(ws, project_id):
    """The largest PNG the project's model connection takes, in bytes. For accepts_screenshot's connections only."""
    entry = ws.project(project_id)
    return png_limit(_adapter(Settings.parse(load(entry["config"]), entry["config"].parent)))


def accepts_screenshot(ws, project_id):
    """True when the project's model connection is set up to take a PNG screenshot. Loading makes no model call.

    This decides only whether the composer offers the control. The engine checks the model that actually answers.
    """
    try:
        entry = ws.project(project_id)
        if entry["error"]:
            return False
        return accepts_png(_adapter(Settings.parse(load(entry["config"]), entry["config"].parent)))
    except (Stop, OSError, ValueError):
        return False


def connections_capabilities(ws):
    """For each registered project: its adapter, what the adapter declares, or why it could not be loaded."""
    found = []
    for entry in ws.projects():
        item = {"id": entry["id"], "name": entry["name"], "adapter": "", "label": "", "capabilities": {},
                "error": entry["error"]}
        if not entry["error"]:
            try:
                settings = Settings.parse(load(entry["config"]), entry["config"].parent)
                model = _adapter(settings)
                item.update(adapter=settings.adapter, label=model.label, capabilities=adapter_capabilities(model))
            except (Stop, OSError, ValueError) as exc:
                item["error"] = str(exc)
        found.append(item)
    return found


def api_types(ws, found=None):
    """The API types the registered projects' model connections declare, in their declared order."""
    offered = []
    for item in connections_capabilities(ws) if found is None else found:
        for kind in item["capabilities"].get("api_types", []):
            if kind not in offered:
                offered.append(kind)
    return offered


def _models_file(ws):
    models = ws.models()
    if models["error"]:
        raise Stop(f"The model list could not be read: {models['error']}. Fix or remove models.json before "
                   "changing it here.")
    data = {"models": [dict(entry) for entry in models["models"]]}
    path = ws.home / "models.json"
    raw = load(path) if path.exists() else {}
    if models["automatic"]:
        data["automatic"] = dict(models["automatic"])
    if "default" in raw:
        data["default"] = models["default"]
    if models.get("reviewer"):
        data["reviewer"] = models["reviewer"]
    return data


def _number(value, label, problems):
    value = str(value or "").strip().replace(",", "").replace("_", "")
    if not value:
        return None
    if not re.fullmatch(r"[0-9]{1,10}", value) or int(value) < 1:
        problems.append(f"The {label} override must be a whole number of at least 1, or empty.")
        return None
    return int(value)


def check_model(ws, form, original=None):
    """Validate a model entry and build the whole new model list. Writes nothing.

    form: name, identifier, api_type, max_output_tokens and timeout (text, empty for none). original is the
    name of the entry being edited. Returns problems (all of them), and when there are none, data and entry.
    """
    problems = []
    try:
        data = _models_file(ws)
    except Stop as exc:
        return {"problems": [str(exc)]}
    others = [m for m in data["models"] if m["name"] != original]
    if original is not None and len(others) == len(data["models"]):
        return {"problems": [f"{original} is no longer in the model list."]}
    name = (form.get("name") or "").strip()
    identifier = (form.get("identifier") or "").strip()
    kind = form.get("api_type") or ""
    if not name:
        problems.append("Give the model a display name.")
    elif len(name) > 80 or not name.isprintable():
        problems.append("The display name can have at most 80 printable characters.")
    elif name.casefold() == AUTOMATIC.casefold():
        problems.append(f"{AUTOMATIC} is the composer's own choice. Give the model another name.")
    elif any(m["name"].casefold() == name.casefold() for m in others):
        problems.append(f"A model named {name} already exists.")
    if not identifier:
        problems.append("Enter the model identifier the model connection expects.")
    elif len(identifier) > 200 or not identifier.isprintable():
        problems.append("The model identifier can have at most 200 printable characters.")
    found = connections_capabilities(ws)
    offered = api_types(ws, found)
    if not offered:
        problems.append("No registered project's model connection declares the API types it supports, so the API "
                        "type cannot be checked. Declare them in the connection (see SUBPROCESS_RUNNER.md).")
    elif kind not in offered:
        problems.append("Choose an API type the model connection supports: " + ", ".join(offered) + ".")
    if identifier and kind and any(m["deployment"] == identifier and m["api_type"] == kind for m in others):
        problems.append(f"Another model already uses {identifier} with API type {kind}.")
    entry = {"name": name, "api_type": kind, "deployment": identifier}
    for field in MODEL_OPTION_FIELDS:
        value = _number(form.get(field), OVERRIDE_LABELS[field], problems)
        if value is not None:
            entry[field] = value
    if kind in offered and any(field in entry for field in MODEL_OPTION_FIELDS):
        grouped = {}
        for item in found:
            if kind in item["capabilities"].get("api_types", []):
                for problem in selection_problems(item["capabilities"], entry):
                    grouped.setdefault(problem, []).append(item["name"])
        problems += [f"{problem} ({_words(names)})" for problem, names in grouped.items()]
    if problems:
        return {"problems": problems}
    models = [entry if m["name"] == original else m for m in data["models"]] if original else data["models"] + [entry]
    if original and original != name:
        for purpose, target in (data.get("automatic") or {}).items():
            if target == original:
                data["automatic"][purpose] = name
        for key in ("default", "reviewer"):
            if data.get(key) == original:
                data[key] = name
    data["models"] = models
    try:
        parse_models(data)
    except Stop as exc:
        return {"problems": [str(exc)]}
    return {"problems": [], "data": data, "entry": entry}


def save_model(ws, form, original=None, runner=RUNNER):
    """Add a model, or replace one, after the same checks. Returns a confirmation sentence."""
    with runner.exclusive():
        checked = check_model(ws, form, original)
        if checked["problems"]:
            raise Invalid(checked["problems"])
        write_json(ws.home, ws.home / "models.json", checked["data"])
    name = checked["entry"]["name"]
    if original is None:
        return f"Added {name}. It is now offered in the composer."
    renamed = f" Tasks that already ran keep showing {original}." if original != name else ""
    return f"Saved {name}. Tasks that already started keep the model settings they started with.{renamed}"


def model_uses(ws, name):
    """Conversations whose latest task is waiting with this model: they keep it when continued."""
    waiting = []
    for project in ws.projects():
        for conversation in ws.conversations(project["id"]):
            try:
                turns = ws.turns(conversation["id"])
            except Stop:
                continue
            if not turns:
                continue
            latest = turns[-1]
            status = task_status(latest)
            if status["key"] not in ("needs_answer", "stopped", "review_blocked") or (
                    status["key"] != "needs_answer" and not status.get("continuable")):
                continue
            recorded = (latest.get("run") or {}).get("model_selection") or {}
            choice = latest["turn"].get("model_choice") or {}
            names = {recorded.get("name"), choice.get("name"), (choice.get("questions") or {}).get("name"),
                     (choice.get("changes") or {}).get("name"), (recorded.get("reviewer") or choice.get("reviewer") or {}).get("name")}
            if name in names:
                waiting.append(conversation)
    return waiting


def remove_model(ws, name, runner=RUNNER):
    """Remove a model from the composer's list. Records that name it are not changed."""
    with runner.exclusive():
        data = _models_file(ws)
        if not any(m["name"] == name for m in data["models"]):
            raise Invalid([f"{name} is not in the model list."])
        problems = [f"Automatic uses {name} for {purpose}. Choose another model there first."
                    for purpose, target in (data.get("automatic") or {}).items() if target == name]
        if data.get("default") == name:
            problems.append(f"{name} is the default model. Set another default first.")
        if data.get("reviewer") == name:
            problems.append(f"{name} reviews changes. Choose another reviewer first.")
        if problems:
            raise Invalid(problems)
        data["models"] = [m for m in data["models"] if m["name"] != name]
        parse_models(data)
        waiting = model_uses(ws, name)
        write_json(ws.home, ws.home / "models.json", data)
    note = (f" {_plural(len(waiting), 'waiting task')} keep{'s' if len(waiting) == 1 else ''} {name} when continued."
            if waiting else "")
    return f"Removed {name}. Past tasks keep showing the model they ran with.{note}"


def set_default(ws, label, runner=RUNNER):
    """Choose what the composer offers first: Automatic or a named model."""
    with runner.exclusive():
        data = _models_file(ws)
        if label != AUTOMATIC and not any(m["name"] == label for m in data["models"]):
            raise Invalid([f"{label} is not in the model list."])
        data["default"] = label
        parse_models(data)
        write_json(ws.home, ws.home / "models.json", data)
    return f"{label} is now the default in the composer. Tasks already started keep their model."


def set_automatic(ws, questions, changes, runner=RUNNER):
    """Choose Automatic's models: one for questions, one for changes, or neither (the projects' own models)."""
    with runner.exclusive():
        data = _models_file(ws)
        names = {m["name"] for m in data["models"]}
        problems = []
        if (questions is None) != (changes is None):
            problems.append("Choose a model for both questions and changes, or for neither.")
        problems += [f"{value} is not in the model list." for value in (questions, changes)
                     if value is not None and value not in names]
        if problems:
            raise Invalid(problems)
        if questions is None:
            data.pop("automatic", None)
        else:
            data["automatic"] = {"questions": questions, "changes": changes}
        parse_models(data)
        write_json(ws.home, ws.home / "models.json", data)
    if questions is None:
        return "Automatic now uses each project's own models. Tasks already started keep their model."
    return (f"Automatic now answers questions with {questions} and makes changes with {changes}. "
            "Tasks already started keep their model.")


def set_reviewer(ws, name, runner=RUNNER):
    """Choose the model that reviews every change made with a model of the list, or None: the one that made it."""
    with runner.exclusive():
        data = _models_file(ws)
        data.pop("reviewer", None)
        if name is not None:
            if name not in {m["name"] for m in data["models"]}:
                raise Invalid([f"{name} is not in the model list."])
            data["reviewer"] = name
        parse_models(data)
        write_json(ws.home, ws.home / "models.json", data)
    return (f"{name} now reviews changes." if name else "The model that makes a change now also reviews it, in a separate call."
            ) + " Tasks already started keep their reviewer."


def _fingerprint(entry, settings):
    return sha256(json.dumps({"entry": entry, "adapter": settings.adapter, "options": settings.model_options},
                             sort_keys=True, default=str).encode()).hexdigest()[:16]


def model_tests(ws):
    """The last test of each model, by name. A result counts only while its fingerprint still matches."""
    path = ws.home / TESTS
    try:
        data = load(path) if path.exists() else {}
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def current_test(ws, entry, project_id):
    """The recorded test result for this exact entry through this project's connection, or None."""
    result = model_tests(ws).get(entry["name"])
    if not isinstance(result, dict) or result.get("project") != project_id:
        return None
    try:
        project = ws.project(project_id)
        settings = Settings.parse(load(project["config"]), project["config"].parent)
    except (Stop, OSError, ValueError):
        return None
    return result if result.get("fingerprint") == _fingerprint(entry, settings) else None


CAPABILITY_WORDS = {"text": "text", "structured": "JSON answers", "image": "images"}


def test_words(result):
    """What a test showed of the model and what it did not, in one line. Empty for a result that does not say."""
    found = result.get("capabilities")
    if not isinstance(found, dict):
        return ""
    lines = []
    for state, words in (("verified", "Shown to work"), ("failed", "Did not work"), ("untested", "Not tested")):
        named = [word for key, word in CAPABILITY_WORDS.items() if found.get(key) == state]
        if named:
            lines.append(f"{words}: {', '.join(named)}.")
    if found.get("image") == "off":
        lines.append("Images: not set up for this connection.")
    if result.get("image_reason"):
        lines.append(result["image_reason"].rstrip(".") + ".")
    lines.append("Provider limits: " + ("reported." if result.get("limits") == "reported" else "unknown, none were reported."))
    return " ".join(lines)


def run_model_test(ws, name, project_id, runner=RUNNER):
    """Send one small connection test to a model through a project's adapter, and one with a test image when the connection
    is set up for images. No task, record or repository.

    The result is kept in HOME/model-tests.json (not a configuration file, so no backup), never in a project's
    run records or conversations.
    """
    entry = next((m for m in ws.models()["models"] if m["name"] == name), None)
    if entry is None:
        raise Stop(f"{name} is not in the model list")
    project = ws.project(project_id)
    if project["error"]:
        raise Stop(project["error"])
    settings = Settings.parse(load(project["config"]), project["config"].parent)
    with runner.testing():
        try:
            model = _adapter(settings)
        except Stop as exc:
            result = {"ok": False, "summary": f"The model connection could not be loaded: {exc}", "details": {}}
        else:
            def full(limit):
                raise Stop("The provider asked to wait, and a test is a request like any other. Test again in a minute"
                           if limit == "provider_wait" else
                           "RockFlow is at the limit of model requests you set for it (" + limit.replace("_", " ") + "), and a test "
                           "counts like any request. Test again in a minute")

            def place(role):
                try:
                    source = limit_source(bind_model(model, {"mode": "manual", **entry}), role, settings.adapter, settings.model_options,
                                          entry["deployment"])
                except Stop:
                    source = None  # The test itself says why the model cannot run here.
                return SHARED.model(len(PROBE_SYSTEM), full, source, entry["name"])

            with place("intake"):
                result = probe_model(model, entry, nonce=secrets.token_hex(8))
            seen = dict(state="untested", reason="")
            if result["ok"]:
                try:
                    if not accepts_png(bind_model(model, {"mode": "manual", **entry})):
                        seen["state"] = "off"  # Nothing is sent, so nothing is counted.
                    else:
                        with place("analysis"):
                            seen = probe_image(model, entry, nonce=secrets.token_hex(8), colours=band_colours())
                except Stop as exc:
                    seen["reason"] = str(exc)
            result["capabilities"]["image"] = seen["state"]
            if seen["reason"]:
                result["image_reason"] = seen["reason"]
    result.update(time=now(), project=project_id, fingerprint=_fingerprint(entry, settings))
    results = model_tests(ws)
    results[name] = {key: result[key] for key in ("ok", "summary", "details", "time", "project", "fingerprint", "capabilities", "limits", "image_reason") if key in result}
    save(ws.home / TESTS, results)
    return result
