"""Build a reusable operator-owned configuration from a committed project."""
import json
import os
from pathlib import Path
import sys

from .core import Check, Settings, Stop, load, scoped
from .git import GitRepo


def add_register(commands):
    cmd = commands.add_parser("register", help="Discover and save a configuration for an existing Git project")
    cmd.add_argument("repo", type=Path)
    cmd.add_argument("--base", help="Local branch, full remote-tracking ref or full commit SHA (defaults to checked-out branch)")
    cmd.add_argument("--model-config", type=Path, required=True, help="Existing trusted adapter configuration")
    cmd.add_argument("--checks-from", type=Path, help="Reuse checks from a trusted project configuration")
    cmd.add_argument("--python", type=Path, help="Project test interpreter, including its venv path")
    cmd.add_argument("--suite", choices=("unittest", "pytest"))
    cmd.add_argument("--local-read", action="append", help="Exact local read-only reference file (repeatable)")
    cmd.add_argument("--read", action="append")
    cmd.add_argument("--write", action="append")
    cmd.add_argument("--preview", action="store_true")


def register(args):
    if not args.config:
        raise Stop("Supply --config OUTPUT before register")
    output = args.config.absolute()
    repo = GitRepo(args.repo.resolve())
    if repo.root == output.resolve() or repo.root in output.resolve().parents:
        raise Stop("Save the trusted project configuration outside the target checkout")
    base = args.base or repo.output("symbolic-ref", "--short", "HEAD")
    head = repo.resolve(base)
    entries = repo.entries(head)
    files = sorted(p for p, mode in entries.items() if mode in ("100644", "100755") and scoped(p, ["*"]))
    python_files = [p for p in files if p.endswith(".py")]
    tests = [p for p in python_files if Path(p).name.startswith("test_") or Path(p).name.endswith("_test.py")]
    writes = set()
    for path in python_files:
        writes.add(path.split("/")[0] + "/*.py" if "/" in path else path)
    writes.add("tests/*.py")
    interpreter = (args.python or Path(sys.executable)).absolute()
    if not interpreter.is_file() or not os.access(interpreter, os.X_OK):
        raise Stop("Select an executable project interpreter with --python")
    checks = []
    if args.checks_from:
        if args.suite:
            raise Stop("Select either --checks-from or --suite")
        checks = load(args.checks_from).get("checks")
        if not isinstance(checks, list):
            raise Stop("--checks-from requires a project config with a checks list")
        for check in checks:
            Check.parse(check)
            check["argv"] = [str(interpreter) if arg == "{python}" else arg for arg in check["argv"]]
    elif args.suite or tests:
        suite = args.suite or ("pytest" if any(p in files for p in ("pytest.ini", "conftest.py")) or
                               any(p.endswith("/conftest.py") for p in files) else "unittest")
        argv = [str(interpreter), "-m", suite]
        if suite == "unittest":
            argv += ["discover", "-s", "tests" if tests and all(p.startswith("tests/") for p in tests) else "."]
        checks.append(dict(name="regression", argv=argv, kind="behavioral", baseline=True, visibility="visible",
                           purpose="Run the project's test suite.", applies_when="Every implementation change.",
                           failure_report="Report discovery count, failing test names and the failure excerpt.",
                           protected_paths=sorted(set(tests) | {p for p in files if p.startswith("tests/")})))
    model = load(args.model_config)
    if not model.get("adapter"):
        raise Stop("--model-config requires a trusted adapter setting")
    raw = dict(repo=str(repo.root), base=base, storage=str(output.with_name(output.name + ".runs")),
               read=args.read or ["*"], write=args.write or sorted(writes), checks=checks,
               adapter=model["adapter"], model_options=model.get("model_options", {}))
    if args.local_read:
        raw["local_read"] = args.local_read
    Settings.parse(raw, output.parent)
    print(f"Repository {repo.root} at {base} ({head})")
    print("Read patterns:", raw["read"], "\nWrite patterns:", raw["write"])
    for check in checks:
        print(check["name"], json.dumps(check["argv"]))
    if not checks:
        print("No behavioral check discovered. Use --checks-from to supply project checks.")
    if args.preview:
        return 0
    output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Do not replace an existing registration or expose adapter settings during creation.
    fd = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        json.dump(raw, stream, indent=2)
        stream.write("\n")
    print("Registered", output)
    return 0
