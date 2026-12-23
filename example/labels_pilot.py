"""A disposable, fictional project for exercising a configured model adapter from the terminal.

prepare: make or reuse DIR/labels-pilot/nursery, take only "adapter" and "model_options" from an existing private
         config, and print the commands to run. Nothing else in DIR is touched and nothing is ever deleted.
check:   read one scenario's record and say whether it shows what it should. Read-only.

It calls no model itself. Requests, approvals and their checks go through the ordinary `rockflow talk` command.
See TERMINAL_PILOT.md.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import shlex
import sys

from rockflow.conversation import Conversation, project
from rockflow.core import Stop, load, save
from rockflow.engine import CODEX_ADAPTER, SUBPROCESS_ADAPTER
from rockflow.git import GitRepo
from rockflow.onboarding import regression_check

REQUEST = 'Fix labels.tidy(" Fern ") to return "fern".'
EXAMPLE = dict(operation="labels.tidy", input=" Fern ", expected="fern")
EXACT_REPLY = "self.assertEqual(labels.tidy(' Fern '), 'fern')"
EXTRA_REPLY = EXACT_REPLY + "\nAlso collapse inner spaces."
TEST, SMOKE = "tests/test_tidy.py", "tests/test_smoke.py"
FILES = {
    "labels.py": "def tidy(value):\n    return value.lower()\n",
    SMOKE: ('import unittest\nimport labels\n\n\nclass Smoke(unittest.TestCase):\n    def test_plain(self):\n'
            '        self.assertEqual(labels.tidy("Ash"), "ash")\n'),
}
SCENARIOS = ("exact", "extra", "deadline")


def unchanged(repo):
    """The project is exactly the fixture: its main branch, and a clean checkout."""
    try:
        return (set(repo.entries("main")) == set(FILES)
                and all(repo.git("show", "main:" + name).decode("utf-8") == text for name, text in FILES.items())
                and not repo.git("status", "--porcelain", "--untracked-files=all"))
    except (Stop, OSError, UnicodeError):
        return False


def create(root):
    for name, text in FILES.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    repo = GitRepo(root)
    repo.init("main")
    repo.git("config", "user.name", "Fictional nursery author")
    repo.git("config", "user.email", "nursery@example.invalid")
    repo.git("add", ".")
    repo.git("commit", "-m", "A fictional label formatter")


def connection(path, implement_deadline):
    source = load(path)
    if not isinstance(source, dict) or not isinstance(source.get("adapter"), str):
        raise Stop(f"{path} names no adapter")
    options = dict(source.get("model_options") or {})
    if implement_deadline is not None:
        if source["adapter"] not in (SUBPROCESS_ADAPTER, CODEX_ADAPTER):
            raise Stop("Only the built-in adapters are known to accept role_timeouts. Set the implementation deadline "
                       "of a private adapter with its own option, in the file given as --adapter-config.")
        options["role_timeouts"] = dict(options.get("role_timeouts") or {}, implement=implement_deadline)
    return {"adapter": source["adapter"], "model_options": options}


def prepare(args):
    connected = connection(args.adapter_config.resolve(), args.implement_deadline)
    home = args.workspace.resolve() / "labels-pilot"
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    number = 1
    while True:
        name = "nursery" + (f"-{number}" if number > 1 else "")
        root = home / name
        if not root.exists():
            create(root)
            print(f"Created {root}")
            break
        if (root / ".git").is_dir() and unchanged(GitRepo(root)):
            print(f"Reusing {root}")
            break
        print(f"Left alone: {root} is not the unchanged fixture")
        number += 1
    config = home / f"{name}.json"
    save(config, {"repo": name, "storage": f"{name}-runs", "base": "main", "read": ["*"],
                  "write": ["labels.py", "tests/test_*.py"], "corrections": 1, **connected,
                  "checks": [regression_check(sys.executable, "unittest", list(FILES), [SMOKE])]})
    project(config, model=True)  # The connection's options are read here, before any command uses them.
    talk = [sys.executable, "-m", "rockflow", "--config", str(config), "--session"]
    print(f"Config: {config}\n\nRun from the RockFlow checkout. Approvals are yours to type; do not run accept.")
    for scenario, reply in (("exact", EXACT_REPLY), ("extra", EXTRA_REPLY), ("deadline", EXACT_REPLY)):
        session = [*talk, str(home / "sessions" / scenario), "talk"]
        print(f"\n# {scenario}")
        print(shlex.join([*session, "--new", "--confirm-example", REQUEST]))
        print(shlex.join([*session, reply]))
        print(shlex.join([sys.executable, "-m", "example.labels_pilot", "check", scenario, "--config", str(config)]))
    return 0


def check(args):
    config = args.config.resolve()
    directory = config.parent / "sessions" / args.scenario
    if not (directory / "current.json").is_file():
        raise Stop(f"The {args.scenario} scenario has not been run")
    engine, run = Conversation(directory).send(None, config)
    events = engine.status_path(run["id"]).parent / "events.jsonl"
    calls = Counter()
    if "attempts" in run and events.is_file():
        rows = map(json.loads, events.read_text(encoding="utf-8").splitlines())
        calls.update(row["role"] for row in rows if row["stage"] == "model_call")
    proof = (run.get("proof_of_fix") or {}).get("status", "none")
    granted = bool(run.get("approved_test_tree") or run.get("test_review_tree"))
    retries = run.get("model_retries") or []
    kept = unchanged(engine.repository(engine.cfg.repo))
    print(f"Run: {run['id']}  status: {run['status']}  verification: {run.get('verification', 'none')}")
    print(f"Proof: {proof}  failure category: {run.get('failure_category', 'none')}")
    print("Model calls: " + (", ".join(f"{role} {count}" for role, count in sorted(calls.items())) or "none"))
    print("Temporary failures: " + (", ".join(f"{row.get('role')} {row.get('cause', '')} {row['outcome']}".replace("  ", " ")
                                               for row in retries) or "none"))
    print(f"Fixture main branch and checkout unchanged: {'yes' if kept else 'NO'}")
    met = {
        "exact": run["status"] == "ready" and proof == "requested_examples_demonstrated" and calls["review"] > 0,
        "extra": (run["status"] == "blocked" and run.get("verification") == "unverified_fix" and not granted
                  and (run.get("evidence_blocker") or {}).get("code") == "independent_observation_missing"),
        "deadline": bool(retries) and run.get("failure_category") == "local_deadline" and retries[-1]["outcome"] == "deadline"
        and not any(row["outcome"] == "retried" and row.get("cause") == "timeout" for row in retries),
    }[args.scenario] and kept
    if not met and run.get("test_review_tree"):
        print("Waiting for your approval of the exact tree shown by talk.")
    print(f"{args.scenario}: " + ("MET" if met else "NOT MET"))
    return 0 if met else 1


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m example.labels_pilot", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("prepare")
    make.add_argument("--workspace", type=Path, required=True, help="A new or existing scratch directory")
    make.add_argument("--adapter-config", type=Path, required=True, help="JSON file with adapter and model_options")
    make.add_argument("--implement-deadline", type=int, metavar="SECONDS")
    read = commands.add_parser("check")
    read.add_argument("scenario", choices=SCENARIOS)
    read.add_argument("--config", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        return prepare(args) if args.command == "prepare" else check(args)
    except (Stop, OSError, ValueError) as exc:
        print(f"Stopped: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
