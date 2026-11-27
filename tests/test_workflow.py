from dataclasses import replace
from pathlib import Path
import json
import os
import sys
import tempfile
import unittest

from rockflow.core import Check, LocalRunner, Result, Settings, Stop, load
from rockflow.demo import DemoModel, FAILURE, REQUEST, SAMPLE, create_demo
from rockflow.engine import Engine
from rockflow.git import GitRepo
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

    def test_model_must_inspect_repository_before_planning(self):
        state = self.engine(lambda role, ctx: {
            "summary": "Plan", "steps": ["Edit"], "paths": ["records.py"], "checks": [],
        }).change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertIn("Inspect relevant source", state["error"])
        self.assert_no_commit(state)

    def test_traversal_and_unplanned_paths_reject_entire_edit_batch(self):
        def override(role, ctx):
            if role == "implement" and ctx["observations"]:
                return {"summary": "Invalid batch", "edits": [
                    replacement('return "saved"', 'return "edited"'),
                    replacement("", "outside", "../leak.py"),
                ]}
            return None

        state = self.engine(override).change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertIn("outside", state["attempts"][0]["edits_rejected"])
        checkout = Path(state["checkout"])
        self.assertEqual((checkout / "records.py").read_bytes(), (SAMPLE / "records.py").read_bytes())
        self.assertFalse((checkout.parent / "leak.py").exists())
        self.assert_no_commit(state)

    def test_approved_scope_can_only_use_literal_base_refs(self):
        config = replace(self.config, base="main~1")
        with self.assertRaises(Stop):
            self.engine(config=config).change(REQUEST)
        self.assertEqual(self.repo.output("branch", "--list"), "* main")

    def test_missing_executable_is_a_tool_error(self):
        config = replace(self.config, corrections=0, checks=(
            replace(self.config.checks[0], argv=("rockflow-test-executable-does-not-exist",)),
        ))
        state = self.engine(config=config).change(REQUEST)
        result = state["attempts"][0]["checks"][0]
        self.assertIsNone(result["code"])
        self.assertIn("Executable missing", result["error"])
        self.assert_no_commit(state)

    def test_timeout_is_not_a_test_failure_exit_code(self):
        check = Check("sleep", (sys.executable, "-c", "import time; time.sleep(10)"), "static", timeout=1)
        result = LocalRunner().run(check, self.config.repo)
        self.assertIsNone(result.code)
        self.assertIn("Timed out", result.error)

    def test_check_that_modifies_tracked_snapshot_cannot_pass(self):
        def run(check, cwd):
            self.assertFalse((cwd / ".git").exists())
            (cwd / "records.py").write_text("# runner rewrote the candidate")
            return Result(0, "passing")

        state = self.engine(runner=Runner(run), config=replace(self.config, corrections=0)).change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertIn("modified tracked files", state["attempts"][0]["checks"][0]["error"])
        self.assert_no_commit(state)

    def test_removed_snapshot_file_cannot_pass(self):
        def run(check, cwd):
            (cwd / "records.py").unlink()
            return Result(0, "passing")

        state = self.engine(runner=Runner(run), config=replace(self.config, corrections=0)).change(REQUEST)
        self.assertIn("missing from the check snapshot", state["attempts"][0]["checks"][0]["error"])

    def test_product_question_resume_reuses_checkout_and_base(self):
        def override(role, ctx):
            if role == "plan" and ctx["observations"] and not ctx["answers"]:
                return {"question": "Should whitespace-only usernames be rejected?"}
            return None

        engine = self.engine(override)
        original = engine.change(REQUEST)
        self.assertEqual(original["status"], "needs_input")
        updated = engine.resume(original["id"], "Yes")
        self.assertEqual(updated["status"], "ready")
        self.assertEqual(updated["checkout"], original["checkout"])
        self.assertEqual(updated["base"], original["base"])

    def test_model_failure_can_be_retried_against_original_base(self):
        def unavailable(role, ctx):
            raise TimeoutError("private adapter detail")

        failed = self.engine(unavailable).change(REQUEST)
        self.assertEqual(failed["status"], "blocked")
        self.assertIn("TimeoutError", failed["error"])
        self.assertNotIn("private adapter detail", failed["error"])
        self.repo.git("commit", "--allow-empty", "-m", "Advance main")
        retried = self.engine().retry(failed["id"])
        self.assertEqual(retried["status"], "ready")
        self.assertEqual(retried["base"], self.base)
        self.assertEqual(retried["trigger"]["retry_of"], failed["id"])
        self.assert_no_commit(failed)

    def test_interrupt_after_ref_update_is_recoverable(self):
        class InterruptedRepo(GitRepo):
            def update_task_branch(self, branch, commit, base):
                super().update_task_branch(branch, commit, base)
                raise KeyboardInterrupt()

        state = self.engine(repository=InterruptedRepo).change(REQUEST)
        self.assertEqual(state["status"], "finalizing")
        self.assertEqual(self.repo.head(state["branch"]), state["pending_commit"])
        finished = self.engine().resume(state["id"])
        self.assertEqual(finished["status"], "ready")
        self.assertEqual(finished["commit"], state["pending_commit"])

    def test_weekly_uses_the_shared_workflow_with_forced_reproduction(self):
        engine = self.engine()
        audit = engine.weekly()
        self.assertEqual(audit["status"], "reviewed")
        self.assertEqual(audit["changed_paths"], ["README.md", "gatekeeper.py", "records.py"])
        reproduction = audit["reproductions"]["empty-username-repro"]
        self.assertTrue(reproduction["confirmed"])
        self.assertEqual([result["code"] for result in reproduction["runs"]], [1, 1])
        self.assertEqual(len(audit["repairs"]), 1)
        state = engine.status(audit["repairs"][0]["id"])
        self.assertEqual(state["status"], "ready")
        self.assertEqual(state["base"], self.base)
        self.assertEqual(state["forced_checks"], ["empty-username-repro"])
        self.assertEqual([run["code"] for run in state["attempts"][-1]["checks"]], [0, 0])
        self.assertEqual(self.repo.head("main"), self.base)
        self.assertEqual(engine.weekly()["repairs"], audit["repairs"])
        self.assertEqual(len(list((self.config.storage / "runs").iterdir())), 1)

    def test_weekly_does_not_route_setup_error_even_with_matching_exit_code(self):
        runner = Runner(lambda check, cwd: Result(check.failure_code, "dependency missing"))
        audit = self.engine(runner=runner).weekly()
        self.assertEqual(audit["status"], "reviewed")
        self.assertFalse(audit["reproductions"]["empty-username-repro"]["confirmed"])
        self.assertEqual(audit["repairs"], [])

    def test_weekly_cannot_promote_unsubstantiated_model_finding(self):
        def override(role, ctx):
            if role == "weekly":
                return {"summary": "Speculation", "findings": [{
                    "check": "empty-username-repro", "path": "records.py", "task": REQUEST,
                    "evidence": "It is possible.",
                }]}
            return None

        runner = Runner(lambda check, cwd: Result(0, "ok"))
        review = self.engine(override, runner).weekly()
        self.assertEqual(review["status"], "blocked")
        self.assertIn("repeated behavioral reproduction", review["error"])
        self.assertEqual(review["repairs"], [])

    def test_weekly_fail_once_is_not_confirmed(self):
        runs = iter([Result(1, FAILURE), Result(0, "")])
        audit = self.engine(runner=Runner(lambda check, cwd: next(runs))).weekly()
        self.assertEqual(audit["status"], "reviewed")
        self.assertFalse(audit["reproductions"]["empty-username-repro"]["confirmed"])

    def test_weekly_plan_cannot_change_protected_repro_sources(self):
        config = replace(self.config, checks=(
            self.config.checks[0], replace(self.config.checks[1], protected_paths=("records.py",)),
        ))
        engine = self.engine(config=config)
        weekly = engine.weekly()
        repair = engine.status(weekly["repairs"][0]["id"])
        self.assertEqual(repair["status"], "blocked")
        self.assertIn("protected by check", repair["error"])
        self.assert_no_commit(repair)

    def test_weekly_pass_with_same_marker_cannot_deliver(self):
        seen = 0

        def run(check, cwd):
            nonlocal seen
            if check.name != "empty-username-repro":
                return Result(0, "")
            seen += 1
            return Result(1 if seen <= 2 else 0, FAILURE)

        engine = self.engine(runner=Runner(run), config=replace(self.config, corrections=0))
        weekly = engine.weekly()
        repair = engine.status(weekly["repairs"][0]["id"])
        self.assertTrue(repair["attempts"][0]["checks"][1]["failure_marker_present"])
        self.assertEqual(repair["status"], "blocked")
        self.assert_no_commit(repair)

    def test_static_only_never_claims_behavior_verification(self):
        static = replace(self.config.checks[0], kind="static", argv=(
            "{python}", "-c", 'import ast; ast.parse(open("records.py").read())',
        ))
        state = self.engine(config=replace(self.config, checks=(static,))).change(REQUEST)
        self.assertEqual(state["status"], "ready")
        self.assertEqual(state["verification"], "static_only")
        self.assertEqual(state["attempts"][0]["review"]["verdict"], "block")

    @unittest.skipIf(os.name == "nt", "Creating a Git symlink may require Windows privileges")
    def test_local_snapshot_rejects_symlinked_tracked_files(self):
        (self.config.repo / "outside").symlink_to(self.directory / "outside")
        self.repo.git("add", "--", "outside")
        self.repo.git("commit", "-m", "Track a link")
        state = self.engine(config=replace(self.config, corrections=0)).change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertIn("portable regular files", state["attempts"][0]["checks"][0]["error"])


class GenericRepositoryTest(unittest.TestCase):
    def test_literal_search_scoped_edits_and_new_test_in_an_unfamiliar_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory).resolve()
            root = folder / "billing"
            source = root / "services"
            source.mkdir(parents=True)
            (source / "invoice.py").write_text("def total_cents(items):\n    return sum(items)\n")
            (root / "AGENTS.md").write_text("Use integer cents.\n")
            repo = GitRepo(root)
            repo.git("init", "-b", "trunk")
            repo.git("config", "user.name", "Test")
            repo.git("config", "user.email", "test@example.invalid")
            repo.git("add", "--", "services/invoice.py", "AGENTS.md")
            repo.git("commit", "-m", "Create invoice service")
            config = Settings.parse({
                "repo": "billing", "storage": "runs", "base": "trunk", "write": ["*.py"],
                "checks": [{"name": "unit", "kind": "behavioral", "argv": [
                    "{python}", "-m", "unittest", "discover", "-s", "tests", "-v",
                ]}],
            }, folder)

            def respond(role, ctx):
                if role in ("plan", "implement") and not ctx["observations"]:
                    return {"inspect": {"queries": ["total_cents"], "reads": [{"path": "AGENTS.md"}]}}
                if role == "plan":
                    matches = ctx["observations"][0]["matches"]["total_cents"]
                    self.assertEqual(matches[0]["path"], "services/invoice.py")
                    return {"summary": "Keep totals nonnegative", "steps": ["Clamp the total", "Add a test"],
                            "paths": ["services/invoice.py", "tests/test_invoice.py"], "checks": ["unit"]}
                if role == "implement":
                    return {"summary": "Apply invoice floor and add regression test", "edits": [
                        replacement("return sum(items)", "return max(0, sum(items))", "services/invoice.py"),
                        replacement("", "import unittest\nfrom services.invoice import total_cents\n\n"
                                    "class InvoiceTest(unittest.TestCase):\n"
                                    "    def test_floor(self):\n"
                                    "        self.assertEqual(total_cents([-100]), 0)\n", "tests/test_invoice.py"),
                    ]}
                self.assertIn("new file mode", ctx["diff"])
                self.assertIn("test_floor", ctx["checks"][0]["output"])
                return {"verdict": "pass", "summary": "Observed the regression test pass", "findings": []}

            state = Engine(config, Model(respond)).change("Floor invoice totals at zero cents.")
            self.assertEqual(state["status"], "ready")
            self.assertEqual(state["files_modified"], ["services/invoice.py", "tests/test_invoice.py"])


if __name__ == "__main__":
    unittest.main()
