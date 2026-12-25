"""Exercise the CLI against a single disposable task."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from rockflow.core import Settings, Stop, load
from rockflow.git import GitRepo
from rockflow.model import load_model


ROOT = Path(__file__).resolve().parents[1]
FAKE = ROOT / "tests/fixtures/fake_runner.py"
REQUEST = "Fix arithmetic.double so it returns twice the input. Preserve its argument and function name."
FIXED = "def double(value):\n    return value * 2\n"
# What the project owner registers (INTEGRATION.md, "Automatic functional regression examples"): rows of data for one
# fixed operation. A fix whose request states no complete example is credited only in a project that has this. The proof
# itself is the direct assertion in test_arithmetic.py: rows that are converted here pass on both versions.
EXAMPLES = '''"""Project-owned examples: every row is data for arithmetic.double."""
import json
from pathlib import Path
import unittest

from arithmetic import double


def example(row):
    def check(self):
        self.assertEqual(double(int(row["input"])), int(row["expected"]))
    return check


class DoubleExamples(unittest.TestCase):
    pass


for row in json.loads(Path(__file__).with_name("double_examples.json").read_text(encoding="utf-8")):
    setattr(DoubleExamples, "test_" + row["id"], example(row))
'''


def require(condition, message):
    if not condition:
        raise Stop(message)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def prerequisites():
    require(sys.version_info >= (3, 9), "Use Python 3.9 or later for the smoke test")
    git = GitRepo(ROOT).output("--version")
    version = re.search(r"\b(\d+)\.(\d+)", git)
    require(version and tuple(map(int, version.groups())) >= (2, 25), "Use Git 2.25 or later")
    subprocess.run([sys.executable, "-m", "rockflow", "--help"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    print(f"Python {sys.version.split()[0]}, {git}", flush=True)


def worktree_evidence(path):
    repo = GitRepo(path)
    require(Path(repo.output("rev-parse", "--show-toplevel")).resolve() == path,
            "Each worktree argument must identify the root of an existing checkout")
    status = repo.git("status", "--short", "--untracked-files=all")
    options = ("--no-ext-diff", "--no-textconv", "--binary", "--no-color")
    staged = sha256(repo.git("diff", "--cached", *options)).hexdigest()
    unstaged = sha256(repo.git("diff", *options)).hexdigest()
    return status, repo.head("HEAD"), staged, unstaged


def capture_worktrees(worktrees, directory, when):
    evidence = []
    for i, path in enumerate(worktrees, 1):
        status, head, staged, unstaged = worktree_evidence(path)
        (directory / f"worktree-{i}-{when}.txt").write_bytes(status)
        write_json(directory / f"worktree-{i}-{when}.json", {
            "head": head, "staged_diff_sha256": staged, "unstaged_diff_sha256": unstaged,
        })
        evidence.append((status, head, staged, unstaged))
    return evidence


def setup_task(directory):
    root = directory / "app"
    root.mkdir()
    (root / "arithmetic.py").write_text("def double(value):\n    return value + 2\n", encoding="utf-8")
    (root / "test_arithmetic.py").write_text(
        "import unittest\nfrom arithmetic import double\n\n"
        "class ArithmeticTest(unittest.TestCase):\n"
        "    def test_doubles_input(self):\n"
        "        self.assertEqual(double(5), 10)\n"
        "        self.assertEqual(double(-3), -6)\n", encoding="utf-8",
    )
    (root / "test_double_examples.py").write_text(EXAMPLES, encoding="utf-8")
    write_json(root / "double_examples.json", [{"id": "two", "input": "2", "expected": "4"}])
    repo = GitRepo(root)
    repo.init("main")
    repo.git("config", "--local", "user.name", "RockFlow Smoke")
    repo.git("config", "--local", "user.email", "rockflow-smoke@example.invalid")
    repo.git("add", "--", "arithmetic.py", "test_arithmetic.py", "test_double_examples.py", "double_examples.json")
    repo.git("commit", "-m", "Add disposable arithmetic fixture")
    return repo


def show_record(state, run_dir, repo):
    print(f"Run {state['id']} status={state['status']}")
    events = (run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
    calls = Counter()
    for line in events:
        event = json.loads(line)
        if event["stage"] == "model_transport":
            calls[event["role"], event["model_label"]] += 1
            print(f"  Call {event['call_count']} {event['role']} / {event['model_label']}"
                  f" {event['elapsed_seconds']}s [{event['category']}]")
    for (role, label), count in sorted(calls.items()):
        print(f"  {role} / {label or '(unmapped)'} {count} calls")
    attempts = state["attempts"]
    print(f"Attempts {len(attempts)}, corrections {max(0, len(attempts) - 1)}")
    for attempt in attempts:
        for check in attempt.get("checks", []):
            print(f"  Attempt {attempt['number']} {check['name']} ({check['kind']}) exit={check['code']}")
            if check.get("tests_run") is not None:
                print(f"  {check['name']} ran {check['tests_run']} tests ({check.get('tests_skipped')} skipped)")
        review = attempt.get("review")
        if review:
            print(f"  Review {review['verdict']} {review['summary']}")
            for finding in review["findings"]:
                print(f"    {finding['path']} {finding['issue']}")
    print("Changed files", ", ".join(state.get("files_modified", attempts[-1].get("paths", []) if attempts else [])) or "(none)")
    if (run_dir / "candidate.diff").is_file():
        print((run_dir / "candidate.diff").read_text(encoding="utf-8"), end="")
    if state.get("commit"):
        print(repo.output("log", "-1", "--oneline", "refs/heads/" + state["branch"]))
    else:
        print("No finalized task commit. Inspect the retained run record.")
    if state.get("error"):
        print(state["error"])
    return calls


def prepare(directory, options):
    config = load(ROOT / "example/smoke-project.json")
    config["model_options"] = options
    config_path = directory / "project.json"
    Settings.parse(config, directory)
    write_json(config_path, config)
    print(f"Project config {config_path}", flush=True)
    return config_path, setup_task(directory)


def approval(state):
    return f"Run reviewed tests {state['id']} {state['test_review_tree']}"


def reviewed_answer(state, repo, base, *, scripted):
    """The answer that lets this exact candidate run. Without a person only the scripted change itself is approved: the
    known file, byte for byte. A real model's candidate waits until someone who read the diff types the approval."""
    tree = state.get("test_review_tree")
    require(state["status"] == "needs_input" and tree and state["base"] == base == repo.resolve("main"),
            "Expected one candidate waiting for its approval on the unchanged base. Inspect the retained run record.")
    changed = repo.output("diff-tree", "-r", "--name-only", base, tree).split("\n")
    if scripted:
        require(changed == ["arithmetic.py"] and repo.git("cat-file", "blob", tree + ":arithmetic.py").decode() == FIXED,
                "The candidate is not the scripted one, so it was not approved and did not run.")
        return approval(state)
    print(repo.git("diff", "--no-ext-diff", "--no-color", base, tree).decode("utf-8", "replace"), end="")
    print(f"Read this diff. To run the checks on exactly this candidate, type:\n{approval(state)}", flush=True)
    require(sys.stdin.readline().strip() == approval(state), "The candidate was not approved, so it did not run.")
    return approval(state)


def run_smoke(directory, options, *, scripted):
    config_path, repo = prepare(directory, options)
    base = repo.resolve("main")
    baseline = subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-v", "-s", "."],
        cwd=repo.root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=30,
    )
    (directory / "baseline.log").write_text(baseline.stdout, encoding="utf-8")
    require(baseline.returncode == 1 and "AssertionError: 7 != 10" in baseline.stdout
            and "FAILED (failures=1)" in baseline.stdout, "Baseline did not reproduce the expected assertion. Inspect baseline.log.")
    print("Baseline reproduced the expected doubling assertion.", flush=True)
    started = time.monotonic()
    command = [sys.executable, "-m", "rockflow", "--config", str(config_path)]
    result = subprocess.run([*command, "change", REQUEST], cwd=ROOT)
    records = list((directory / "runs/runs").glob("*/run.json"))
    require(len(records) == 1, "Expected one run record. Inspect the CLI output for the setup failure.")
    state = load(records[0])
    approved = None
    if state["status"] == "needs_input" and state.get("test_review_tree"):
        approved = state["test_review_tree"]
        answer = reviewed_answer(state, repo, base, scripted=scripted)
        result = subprocess.run([*command, "resume", state["id"], "--answer", answer], cwd=ROOT)
        state = load(records[0])
    print(f"Elapsed {time.monotonic() - started:.2f}s")
    calls = show_record(state, records[0].parent, repo)
    require(result.returncode == 0 and state["status"] == "ready",
            "Task did not reach ready status. Inspect the reported error and retained run.json/events.jsonl.")
    final = state["attempts"][-1]
    require(all(calls[role, options["models"][role]] for role in ("plan", "implement", "review")),
            "Expected actual subprocess calls for planning, implementation and review")
    require(state["verification"] == "behavioral" and
            any(check["name"] == "regression" and check["kind"] == "behavioral" and check["code"] == 0
                and not check["error"] and check["tests_run"] and check["tests_skipped"] == 0 for check in final["checks"])
            and state["proof_of_fix"]["status"] == "assertion_demonstrated" and final["review"]["verdict"] == "pass",
            "Expected a passing behavioral check without skips, a proof of the fix and an independent review")
    commit = state["commit"]
    require(repo.head("refs/heads/" + state["branch"]) == commit
            and repo.head(commit + "^{tree}") == state["candidate_tree"] == final["tree"] == state["approved_test_tree"] == approved
            and repo.head(commit + "^") == base and repo.resolve("main") == base,
            "Task ref, approved and verified tree, or original base did not match")
    require(not repo.output("diff-tree", "-r", "--name-only", base, commit, "--", "test_arithmetic.py",
                            "test_double_examples.py", "double_examples.json"), "The candidate changed a project test")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("offline", "live"))
    parser.add_argument("--check", action="store_true", help="Validate prerequisites without making a model call")
    parser.add_argument("--model-options", type=Path, help="Approved host-neutral adapter options JSON")
    parser.add_argument("--worktree", action="append", type=Path, default=[])
    args = parser.parse_args()
    try:
        prerequisites()
        worktrees = [path.resolve(strict=True) for path in args.worktree]
        if args.mode == "live":
            require(args.model_options is not None and len(set(worktrees)) == len(worktrees) == 2,
                    "Supply approved --model-options JSON and two distinct --worktree roots. See SUBPROCESS_RUNNER.md.")
            options = load(args.model_options)
            adapter = load_model("rockflow.subprocess_adapter:SubprocessModel", options)
            require(adapter.runner != FAKE and adapter.environment_provider is not None,
                    "Configure the real approved runner and an approved environment_provider.")
        else:
            require(not worktrees and args.model_options is None and FAKE.is_file(),
                    "Offline mode uses the bundled fake runner and disposable fixtures.")
        if args.check:
            for path in worktrees:
                worktree_evidence(path)
            if args.mode == "live":
                adapter._environment()
            print("Prerequisites passed. No inference was attempted.")
            return 0
        directory = Path(tempfile.mkdtemp(prefix="rockflow-smoke-", dir="/tmp")).resolve()
        print(f"Artifacts retained under {directory}. Remove that exact directory when finished.", flush=True)
        if args.mode == "offline":
            runner_config = directory / "runner.json"
            write_json(runner_config, {"mode": "smoke"})
            options = {
                "interpreter": sys.executable, "runner": str(FAKE), "config_path": str(runner_config),
                "models": {"plan": "offline-implementer", "implement": "offline-implementer",
                           "review": "offline-reviewer", "weekly": "offline-implementer"},
            }
        before = capture_worktrees(worktrees, directory, "before")
        try:
            run_smoke(directory, options, scripted=args.mode == "offline")
        finally:
            after = capture_worktrees(worktrees, directory, "after")
            require(before == after, "A monitored worktree changed. Compare the retained before/after files.")
        print("Offline smoke passed with scripted replies." if args.mode == "offline"
              else "Configured runner smoke passed with a verified local task commit.")
        return 0
    except Stop as exc:
        print(f"Smoke blocked: {exc}", file=sys.stderr)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"Smoke blocked: {type(exc).__name__}. Check the supplied paths and retained diagnostics.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
