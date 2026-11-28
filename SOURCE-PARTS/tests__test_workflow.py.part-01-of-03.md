# tests/test_workflow.py

- File lines: 472
- File SHA-256: 2f8a27a31ad7a1b8e1a040bd9d6720421935195de5201779dd863b084e3761fd
- File part: 1 of 3
- Source lines: 1–174
- Part SHA-256: b41f361f4f03bbaee3b68c35448242e0dba5cda25729275794235cb4b42e00ae

Copy only the contents of the code block. Preserve its closing newline.

```
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import os
import sys
import tempfile
import unittest

from rockflow.core import Check, LocalRunner, Result, Settings, Stop, load
from rockflow.demo import DemoModel, FAILURE, REQUEST, SAMPLE, create_demo
from rockflow.engine import Engine
from rockflow.git import GitRepo, stream_digest
from rockflow.model import json_object


class Model:
    label = "test adapter"

    def __init__(self, override):
        self.override = override
        self.calls = []
        self.fallback = DemoModel()

    def complete(self, role, system, context):
        self.calls.append(role)
        response = self.override(role, context)
        return response if response is not None else self.fallback.complete(role, system, context)


class Runner:
    def __init__(self, function):
        self.function = function

    def run(self, check, cwd):
        return self.function(check, cwd)


def replacement(old, new, path="records.py"):
    return {"path": path, "old": old, "new": new}


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        path = create_demo(self.directory, "rockflow.demo:DemoModel")
        self.raw = load(path)
        self.config = Settings.parse(self.raw, self.directory)
        self.repo = GitRepo(self.config.repo)
        self.base = self.repo.resolve("main")

    def engine(self, override=None, runner=None, config=None, repository=GitRepo):
        model = Model(override) if override else DemoModel()
        return Engine(config or self.config, model, runner, repository)

    def assert_no_commit(self, state):
        self.assertEqual(self.repo.head("refs/heads/" + state["branch"]), self.base)
        self.assertNotIn("commit", state)

    def test_direct_correction_and_clean_task_commit_preserve_dirty_source_checkout(self):
        original = self.config.repo / "records.py"
        original.write_text(original.read_text() + "# Local developer edit\n")
        (self.config.repo / "private-notes.txt").write_text("private")
        self.repo.git("add", "--", "private-notes.txt")
        before = self.repo.git("status", "--porcelain=v1", "-z")
        engine = self.engine()
        state = engine.change(REQUEST)
        self.assertEqual(state["status"], "ready")
        self.assertEqual(state["verification"], "behavioral")
        self.assertEqual([attempt["checks"][0]["code"] for attempt in state["attempts"]], [1, 0])
        self.assertEqual(state["attempts"][-1]["checks"][0]["executed_argv"][0], str(Path(sys.executable).resolve()))
        checkout = Path(state["checkout"])
        self.assertEqual(self.repo.git("status", "--porcelain", cwd=checkout), b"")
        self.assertEqual(self.repo.head(state["commit"] + "^"), self.base)
        self.assertEqual(self.repo.head(state["commit"] + "^{tree}"), state["candidate_tree"])
        self.assertEqual(self.repo.head("main"), self.base)
        self.assertEqual(self.repo.git("status", "--porcelain=v1", "-z"), before)
        self.assertEqual(state["files_modified"], ["records.py"])
        report = engine.status_path(state["id"]).parent
        events = [json.loads(line) for line in (report / "events.jsonl").read_text().splitlines()]
        self.assertTrue(any("gatekeeper.py" in event.get("files", []) for event in events))
        self.assertTrue(any(event["stage"] == "check_start" and event["argv"] for event in events))
        self.assertIn("+    if not username.strip():", (report / "candidate.diff").read_text())

    def test_review_blocks_uncovered_regression_then_fix_retests(self):
        checks = (replace(self.config.checks[0], argv=("{python}", str(SAMPLE / "acceptance.py"), "--probe")),)
        config = replace(self.config, checks=checks)
        header = "def save_entry(register, name, username):"
        incorrect = header + '\n    if not username.strip():\n        return "username required"\n    username = username.lower()'

        def override(role, ctx):
            if role == "implement" and ctx["observations"]:
                edits = [replacement("\n    username = username.lower()", "")] if ctx["feedback"] else [
                    replacement(header, incorrect)
                ]
                return {"summary": "Validate username", "edits": edits}
            if role == "review":
                self.assertNotIn("plan", ctx)
                self.assertNotIn("feedback", ctx)
                self.assertEqual(ctx["checks"][0]["code"], 0)
                if "+    username = username.lower()" in ctx["diff"]:
                    return {
                        "verdict": "block", "summary": "Persists the wrong username.",
                        "findings": [{"path": "records.py", "issue": "Valid usernames lose their original case."}],
                    }
            return None

        state = self.engine(override, config=config).change(REQUEST)
        self.assertEqual(state["status"], "ready")
        self.assertEqual([attempt["review"]["verdict"] for attempt in state["attempts"]], ["block", "pass"])
        self.assertTrue(all(attempt["checks"][0]["code"] == 0 for attempt in state["attempts"]))

    def test_repeated_review_rejection_is_bounded(self):
        def override(role, ctx):
            if role == "review":
                return {
                    "verdict": "block", "summary": "Persistent defect",
                    "findings": [{"path": "records.py", "issue": "Unresolved reviewer objection."}],
                }
            return None

        state = self.engine(override).change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertEqual(len(state["attempts"]), 3)
        self.assertEqual(state["attempts"][-1]["review"]["verdict"], "block")
        self.assert_no_commit(state)

    def test_repeated_check_failure_is_bounded(self):
        runner = Runner(lambda check, cwd: Result(1, "test failed"))
        state = self.engine(runner=runner).change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertEqual(len(state["attempts"]), 3)
        self.assertEqual([attempt["checks"][0]["code"] for attempt in state["attempts"]], [1, 1, 1])
        self.assert_no_commit(state)

    def test_invalid_model_json_is_retried_once(self):
        engine = self.engine(lambda role, ctx: "invalid JSON" if role == "plan" else None)
        state = engine.change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertIn("invalid responses", state["error"])
        self.assertEqual(engine.model.calls, ["plan", "plan"])
        self.assert_no_commit(state)
        with self.assertRaises(Stop):
            json_object('{"verdict":"pass","verdict":"block"}')

    def test_raw_checks_or_unconfigured_commands_are_not_actionable(self):
        def override(role, ctx):
            if role == "plan" and ctx["observations"]:
                return {"summary": "Plan", "steps": ["Edit"], "paths": ["records.py"], "checks": ["rm -rf /"]}
            return None

        state = self.engine(override).change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertIn("unconfigured check", state["error"])
        self.assert_no_commit(state)

    def test_git_inspection_failure_preserves_cause_and_does_not_retry_model(self):
        for command in ("grep", "cat-file"):
            with self.subTest(command=command):
                class FailingRepo(GitRepo):
                    def git(self, *args, **kwargs):
                        if args[0] == command and (command == "grep" or args[1] == "blob"):
                            raise Stop(f"Git {command} exited 129: observed failure")
                        return super().git(*args, **kwargs)

                inspection = {"queries": ["username"]} if command == "grep" else {"reads": [{"path": "records.py"}]}
                model = Model(lambda role, ctx: {"inspect": inspection})
                state = Engine(self.config, model, repository=FailingRepo).change(REQUEST)
                self.assertEqual(model.calls, ["plan"])
                self.assertEqual(state["status"], "blocked")
                self.assertIn(f"plan inspection failed: Git {command} exited 129", state["error"])
```
