"""Build a reusable operator-owned configuration from a committed project."""
import argparse
import json
import os
from pathlib import Path
import re
import sys

from .case_data import regression_preflight
from .check_setup import EVERY_CHANGE, best_start, describe
from .core import Check, Settings, Stop, load, scoped
from .git import GitRepo

RULES = """\
rules:
  --config OUTPUT is a global option: put it before register. It names the file register writes.
  --checks-from and --suite both select checks: use at most one.
  --python sets the interpreter of a generated check. With --checks-from it only replaces {python}
  in the reused checks, so it conflicts with reused checks that already name their interpreter."""


def add_register(commands, prog="rockflow"):
    cmd = commands.add_parser(
        "register", help="Discover and save a configuration for an existing Git project", epilog=RULES,
        usage=(f"{prog} --config OUTPUT register REPO --model-config PATH "
               "[--checks-from PATH | --suite {unittest,pytest}] [--python PATH] [other options]"),
        formatter_class=argparse.RawDescriptionHelpFormatter)
    cmd.set_defaults(register_prog=prog)
    cmd.add_argument("repo", type=Path, nargs="?", metavar="REPO", help="Existing Git checkout of the application")
    # Accepted only to explain that --config belongs before the subcommand.
    cmd.add_argument("--config", dest="register_config", type=Path, help=argparse.SUPPRESS)
    cmd.add_argument("--base", help="Local branch, full remote-tracking ref or full commit SHA (defaults to checked-out branch)")
    cmd.add_argument("--model-config", type=Path, metavar="PATH", help="Required. Existing trusted adapter configuration")
    checks = cmd.add_argument_group("check selection (use at most one)")
    checks.add_argument("--checks-from", type=Path, metavar="PATH",
                        help="Reuse checks from a trusted project configuration. Not with --suite")
    checks.add_argument("--suite", choices=("unittest", "pytest"), help="Generate a check for this runner. Not with --checks-from")
    cmd.add_argument("--project-test", action="append", metavar="PATTERN", help=(
        "Existing test module, or pattern, that a change may revise under RockFlow's proof rules (repeatable). "
        "Only with the generated unittest check; every other existing test stays read-only"))
    cmd.add_argument("--python", type=Path, metavar="PATH", help=(
        "Project test interpreter, including its venv path. With --checks-from it only replaces {python} in the reused checks"))
    cmd.add_argument("--local-read", action="append", help="Exact local read-only reference file (repeatable)")
    cmd.add_argument("--read", action="append")
    cmd.add_argument("--write", action="append")
    cmd.add_argument("--preview", action="store_true")


# How problems name each input. The CLI names its options; the dashboard passes its own field labels.
CLI_LABELS = {"repo": "REPO", "model_config": "--model-config", "checks_from": "--checks-from", "python": "--python"}


def _check_errors(checks):
    """Validate each check in order, leaving list rules and wording to the caller."""
    for check in checks:
        try:
            Check.parse(check)
        except Stop as exc:
            yield str(exc)


def _with_interpreter(checks, interpreter):
    """Expand the configuration's interpreter placeholder in each argv."""
    return [dict(check, argv=[str(interpreter) if arg == "{python}" else arg for arg in check["argv"]])
            for check in checks]


def check_problems(checks, source, label):
    """Every problem in a list of raw checks, each prefixed with where it came from."""
    if not isinstance(checks, list):
        return [f"{label} {source} must be a project config with a checks list."]
    problems = [f"{label} {source}: {error}" for error in _check_errors(checks)]
    names = [check.get("name") for check in checks if isinstance(check, dict)]
    if len(set(map(str, names))) != len(names):
        problems.append(f"{label} {source}: Check names must be unique")
    return problems


def _problems(args, labels=CLI_LABELS):
    """Validate every register argument before Git or disk changes and return all conflicts."""
    problems = []
    late = getattr(args, "register_config", None)
    if late is not None:
        problems.append("--config was given both before and after register. Give it once, before register."
                        if args.config else f"--config is a global option. Put it before register: "
                        f"{getattr(args, 'register_prog', 'rockflow')} --config {late} register REPO --model-config PATH ...")
    elif not args.config:
        problems.append("Supply the file to write with the global --config OUTPUT, placed before register.")
    if args.repo is None:
        problems.append("Name the application checkout: register REPO.")
    if args.model_config is None:
        problems.append("--model-config PATH is required: an existing trusted adapter configuration.")
    else:
        try:
            model = load(args.model_config)
        except (OSError, ValueError) as exc:
            problems.append(f"{labels['model_config']} {args.model_config} could not be read: {exc}")
        else:
            if not isinstance(model, dict) or not model.get("adapter"):
                problems.append(f"{labels['model_config']} {args.model_config} requires a trusted adapter setting.")
    if args.checks_from and args.suite:
        problems.append("--checks-from and --suite both select checks. Use --checks-from to reuse a trusted "
                        "project's checks, or --suite to generate one.")
    interpreter = (args.python or Path(sys.executable)).absolute()
    if not interpreter.is_file() or not os.access(interpreter, os.X_OK):
        problems.append(f"{labels['python']} {args.python} is not an executable interpreter." if args.python
                        else f"Select an executable project interpreter with {labels['python']}.")
    if args.checks_from:
        try:
            checks = load(args.checks_from)
            checks = checks.get("checks") if isinstance(checks, dict) else None
        except (OSError, ValueError) as exc:
            checks = None
            problems.append(f"{labels['checks_from']} {args.checks_from} could not be read: {exc}")
        else:
            if not isinstance(checks, list):
                problems.append(f"{labels['checks_from']} {args.checks_from} must be a project config with a checks list.")
        if isinstance(checks, list):
            problems.extend(f"{labels['checks_from']} {args.checks_from}: {error}" for error in _check_errors(checks))
        if args.python and isinstance(checks, list) and checks and not any(
                "{python}" in check.get("argv", ()) for check in checks if isinstance(check, dict)):
            problems.append(f"{labels['python']} has no effect with {labels['checks_from']} {args.checks_from}: "
                            f"those checks already name their interpreter. Remove {labels['python']}, or use "
                            "{python} in the trusted checks.")
    local = {"local_read": args.local_read} if args.local_read else {}
    try:
        Settings.parse(dict(repo="repo", storage="storage", base="main", read=args.read or ["*"],
                            write=args.write or ["*"], checks=[], **local), Path.cwd())
    except Stop as exc:
        problems.append(str(exc))
    if args.repo is not None:
        try:
            repo = GitRepo(args.repo.resolve())
            repo.resolve(args.base or repo.output("symbolic-ref", "--short", "HEAD"))
        except Stop as exc:
            problems.append(f"{labels['repo']} {args.repo}: {exc}")
        else:
            output = (args.config or late)
            if output and (repo.root == output.resolve() or repo.root in output.resolve().parents):
                problems.append("Save the trusted project configuration outside the target checkout.")
    if args.config and not args.preview and args.config.absolute().exists():
        problems.append(f"{args.config} already exists. Registration never replaces a configuration; choose a new --config.")
    return problems


def scan(repo, head):
    """Tracked files at head, its Python files, its test files, and whether it has pytest's own config files."""
    files = sorted(p for p, mode in repo.entries(head).items() if mode in ("100644", "100755") and scoped(p, ["*"]))
    python_files = [p for p in files if p.endswith(".py")]
    tests = [p for p in python_files if Path(p).name.startswith("test_") or Path(p).name.endswith("_test.py")]
    pytest = any(p in files for p in ("pytest.ini", "conftest.py")) or any(p.endswith("/conftest.py") for p in files)
    return files, python_files, tests, pytest


def regression_check(interpreter, suite, files, tests):
    """The check `register` generates for a unittest or pytest suite."""
    argv = [str(interpreter), "-m", suite]
    if suite == "unittest":
        # Where unittest really collects them: it does not enter a directory that is no package from the one above.
        usual = "tests" if tests and all(p.startswith("tests/") for p in tests) else "."
        argv += ["discover", "-v", "-b", "-s", best_start(files, preferred=usual) or usual]
    return dict(name="regression", argv=argv, kind="behavioral", baseline=True, visibility="visible",
                purpose="Run the project's test suite.", applies_when=EVERY_CHANGE,
                failure_report="Report discovery count, failing test names and the failure excerpt.",
                protect_baseline_tests=True, protected_paths=sorted(set(tests) | {p for p in files if p.startswith("tests/")}))


_PYTEST_SECTIONS = {"pyproject.toml": "[tool.pytest.ini_options]", "setup.cfg": "[tool:pytest]", "tox.ini": "[pytest]"}


def detect(repo, head, interpreter):
    """(check, evidence) when the repository's own files show how its tests run; (None, reason) otherwise.

    Stricter than `register`'s fallback, which generates a unittest check for any Python project: here a
    check is offered only with evidence, and nothing is run. Used by the dashboard.
    """
    files, _, tests, pytest = scan(repo, head)
    for name, section in _PYTEST_SECTIONS.items():
        if not pytest and name in files:
            try:
                pytest = section in repo.git("cat-file", "blob", f"{head}:{name}", max_stdout=200000).decode(
                    "utf-8", "replace")
            except Stop:
                pass
    if pytest:
        return regression_check(interpreter, "pytest", files, tests), "pytest is configured in the repository"
    if not tests:
        return None, "No test files (test_*.py or *_test.py) or pytest configuration were found"
    unittest_files, others = 0, []
    for path in tests[:50]:
        try:
            source = repo.git("cat-file", "blob", f"{head}:{path}", max_stdout=400000).decode("utf-8", "replace")
        except Stop:
            continue
        unittest_files += "unittest" in source
        if "unittest" not in source and re.search(r"^(?:async )?def test_|^class Test\w*(?:\(\))?:", source, re.M):
            others.append(path)
    if not unittest_files:
        return None, (f"{len(tests)} test file(s) were found, but none uses unittest and pytest is not configured, "
                      "so the runner is unclear")
    return regression_check(interpreter, "unittest", files, tests), (
        f"{unittest_files} of {len(tests)} test file(s) use unittest" + (
            ". This check runs no test from " + ", ".join(others[:6]) + (f" and {len(others) - 6} more" if len(others) > 6 else "")
            + ": written for another runner, so a regression they would catch goes unseen" if others else ""))


def build(args):
    """The configuration register would write, from validated arguments, plus what it found. Writes nothing.

    args.checks, when given (the dashboard), is the exact list of raw checks to use.
    """
    output = args.config.absolute()
    repo = GitRepo(args.repo.resolve())
    base = args.base or repo.output("symbolic-ref", "--short", "HEAD")
    head = repo.resolve(base)
    files, python_files, tests, pytest = scan(repo, head)
    interpreter = (args.python or Path(sys.executable)).absolute()
    checks = []
    if args.checks_from:
        checks = _with_interpreter(load(args.checks_from)["checks"], interpreter)
    elif getattr(args, "checks", None) is not None:
        checks = _with_interpreter(args.checks, interpreter)
    elif args.suite or python_files:
        checks.append(regression_check(interpreter, args.suite or ("pytest" if pytest else "unittest"), files, tests))
    if getattr(args, "project_test", None):
        if args.checks_from or len(checks) != 1:
            raise Stop("--project-test applies to the generated check. In a --checks-from file, set project_tests on the check")
        checks[0]["project_tests"] = args.project_test
    model = load(args.model_config)
    raw = dict(repo=str(repo.root), base=base, storage=str(output.with_name(output.name + ".runs")),
               read=args.read or ["*"], write=args.write or ["*"], checks=checks,
               adapter=model["adapter"], model_options=model.get("model_options", {}))
    if args.local_read:
        raw["local_read"] = args.local_read
    Settings.parse(raw, output.parent)
    return raw, {"head": head, "root": repo.root, "base": base}


def write_new(output, raw):
    """Create a configuration file. Never replaces one, and never exposes adapter settings while creating it."""
    output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        json.dump(raw, stream, indent=2)
        stream.write("\n")


def register(args):
    problems = _problems(args)
    if problems:
        raise Stop("Registration not saved. Resolve every problem below:\n" + "\n".join("- " + p for p in problems))
    output = args.config.absolute()
    raw, found = build(args)
    checks = raw["checks"]
    print(f"Repository {found['root']} at {found['base']} ({found['head']})")
    print("Read patterns:", raw["read"], "\nWrite patterns:", raw["write"])
    for check in checks:
        print(check["name"], json.dumps(check["argv"]))
    tracked = GitRepo(Path(found["root"])).entries(found["head"])
    for check in checks:
        if describe(check["argv"], tracked):
            print(f"Test discovery of {check['name']}: {describe(check['argv'], tracked)}")
    if not checks:
        print("No behavioral check discovered. Use --checks-from to supply project checks.")
    try:
        print(regression_preflight(Settings.parse(raw, output.parent), GitRepo(Path(found["root"])), found["head"]))
    except Stop as exc:
        print(f"Regression setup: {exc}")
    if args.preview:
        return 0
    # Do not replace an existing registration or expose adapter settings during creation.
    write_new(output, raw)
    print("Registered", output)
    return 0
