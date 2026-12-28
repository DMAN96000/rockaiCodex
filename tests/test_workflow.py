from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

from rockflow.core import Check, LocalRunner, Result, Settings, Stop, TemporaryFailure, load
from rockflow.demo import DemoModel, FAILURE, REQUEST, SAMPLE, create_demo
from rockflow.engine import Engine
from rockflow.git import GitRepo, stream_digest
from rockflow.model import json_object
from rockflow.troubleshooting import PRIOR_DIFF, bundle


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


from fixture_review import approve_scripted_candidates


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        approve_scripted_candidates(self, self.directory)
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
        self.assertEqual(state["attempts"][-1]["checks"][0]["executed_argv"][0], str(Path(sys.executable).absolute()))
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
                return dict(verdict="pass", summary="Original case preserved", findings=[], assessments=[
                    dict(id="F1", resolved=True, evidence="The diff no longer lowercases the stored username.")])
            return None

        state = self.engine(override, config=config).change(REQUEST)
        self.assertEqual(state["status"], "ready")
        self.assertEqual([attempt["review"]["verdict"] for attempt in state["attempts"]], ["block", "pass"])
        self.assertEqual([call["verdict"] for call in state["review_calls"]], ["block", "pass"])
        self.assertTrue(all(attempt["checks"][0]["code"] == 0 for attempt in state["attempts"]))

    def test_direct_stacked_revision_retains_only_the_layer_and_attributes_retry(self):
        received = []

        class CaptureModel(DemoModel):
            def complete(self, role, system, context):
                if role == "implement" and context["observations"]:
                    return {"summary": "Document validation", "edits": [
                        replacement("    if not username.strip():", "    # Synthetic comment\n    if not username.strip():")
                    ]}
                if role == "review":
                    received.append(deepcopy(context))
                    if len(received) == 1:
                        raise TemporaryFailure("temporary test fault")
                    return {"verdict": "pass", "summary": "Synthetic approval", "findings": []}
                return super().complete(role, system, context)

        config = replace(self.config, budgets=replace(self.config.budgets, temporary_retries=0))
        # Pin both runs to the same policy, also requesting baseline results for this check.
        config = replace(config, checks=(replace(config.checks[0], baseline=True), *config.checks[1:]))
        first = self.engine(config=config).change(REQUEST)
        self.assertEqual(first["status"], "ready", first.get("error"))
        engine = Engine(config, CaptureModel())
        stopped = engine.change("Synthetic request", from_change=first["id"])
        self.assertEqual(stopped["status"], "blocked")
        ready = engine.retry(stopped["id"])
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(len(received), 2)
        for run, payload, result in zip((stopped, ready), received, ("temporary failure", "verdict")):
            saved = engine.status(run["id"])
            call, = saved["review_calls"]
            self.assertEqual(call["result"], result)
            self.assertEqual(payload["diff"], self.repo.diff(first["commit"], call["reviewed_tree"]))
            self.assertNotEqual(payload["diff"], self.repo.diff(self.base, call["reviewed_tree"]))
            self.assertNotIn("selected_option", payload)
            self.assertEqual([d["scope"] for d in call["diffs"]], [PRIOR_DIFF])
        self.assertNotIn("verdict", stopped["review_calls"][0])
        self.assertEqual(ready["review_calls"][0]["verdict"], "pass")
        self.assertEqual(ready["trigger"]["retry_of"], stopped["id"])
        self.assertEqual(ready["requested_check_ids"],
                         {"plan": ["check-1"], "selected": ["check-1"], "baseline": ["check-1"]})
        report = bundle(ready)
        self.assertIn("Baseline check-1 | runner called | exit 0", report)
        self.assertIn("Candidate attempt 1 check-1 | runner called | exit 0", report)
        self.assertNotIn("save-flow", report)
        self.assertEqual(self.repo.head("main"), self.base)

    def test_repeated_review_inspection_records_invalid_reply_before_continuation(self):
        queries = ["username", "json", "write", "name", "def"]
        seen = []

        def respond(role, ctx):
            if role != "review":
                return None
            record, = (self.config.storage / "runs").glob("*/run.json")
            seen.append([c["result"] for c in load(record)["review_calls"]])
            if len(seen) == 1:
                return {"inspect": {"queries": queries}}
            if len(seen) == 2:
                return {"inspect": {"queries": queries + ["Path"]}}
            self.assertEqual(ctx["inspection_continuation"]["queries"], ["Path"])
            return {"verdict": "pass", "summary": "Checked the diff", "findings": []}

        state = self.engine(respond).change(REQUEST)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(seen[-1], ["inspection", "invalid reply", "prepared"])
        self.assertEqual([c["result"] for c in state["review_calls"]], ["inspection", "invalid reply", "verdict"])
        report = bundle(state)
        self.assertIn("prior candidate: not applicable", report)
        self.assertIn("Retry of: not applicable", report)
        self.assertIn("prior: not applicable", report)
        for result in ("inspection", "invalid reply"):
            self.assertIn(f"{result} | verdict: not applicable", report)

    def test_resume_records_build_that_dispatched_review(self):
        def question(role, ctx):
            if role == "plan" and ctx["observations"] and not ctx["answers"]:
                return {"question": "Reject whitespace?"}
            return None

        with patch("rockflow.troubleshooting.SOURCE_SHA256", "a" * 64):
            stopped = self.engine(question).change(REQUEST)
        self.assertEqual(stopped["status"], "needs_input")
        with patch("rockflow.troubleshooting.SOURCE_SHA256", "b" * 64):
            ready = self.engine().resume(stopped["id"], "Yes")
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        report = bundle(ready)
        self.assertIn("Run-start RockFlow source SHA-256: " + "a" * 64, report)
        self.assertIn("Review RockFlow source SHA-256: " + "b" * 64, report)
        self.assertNotIn("Review RockFlow source SHA-256: " + "a" * 64, report)
        self.assertIn("RockFlow package version:", report)

    def test_bundle_reports_check_error_without_an_exit_or_invented_counts(self):
        def crash(check, cwd):
            raise RuntimeError("private-crash-detail")

        def timeout(check, cwd):
            return Result(None, "", "Timed out after private-timeout-detail")

        for runner in (crash, timeout):
            with self.subTest(runner=runner.__name__):
                state = self.engine(runner=Runner(runner), config=replace(self.config, corrections=0)).change(REQUEST)
                self.assertEqual(state["status"], "blocked")
                report = bundle(state)
                self.assertIn("runner called | exit not available | check error", report)
                for field in ("passed", "failed", "errored", "skipped"):
                    self.assertIn(field + " not available", report)
                self.assertIn("counts source: not available", report)
                for private in ("private-", "Timed out", "RuntimeError", "Command adapter failed"):
                    self.assertNotIn(private, report)

    def test_repeated_review_rejection_is_bounded(self):
        def override(role, ctx):
            if role == "review":
                return {
                    **({"assessments": [dict(id="F1", resolved=False, evidence="The defect persists.")]}
                       if ctx["blocking_findings"] else {}),
                    "verdict": "block", "summary": "Persistent defect",
                    "findings": [{"path": "records.py", "issue": "Unresolved reviewer objection."}],
                }
            return None

        state = self.engine(override).change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertEqual(len(state["attempts"]), 3)
        self.assertEqual(state["attempts"][1]["review"]["verdict"], "block")
        # The third correction changed nothing, so the blocked candidate was not checked and reviewed a third time.
        self.assertEqual(state["attempts"][2]["tree"], state["attempts"][1]["tree"])
        self.assertNotIn("review", state["attempts"][2])
        self.assertEqual(state["failure_category"], "unchanged_failure")
        self.assert_no_commit(state)

    def test_repeated_check_failure_is_bounded(self):
        runner = Runner(lambda check, cwd: Result(1, "test failed"))
        state = self.engine(runner=runner).change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertEqual(len(state["attempts"]), 3)
        self.assertEqual([attempt["checks"][0]["code"] for attempt in state["attempts"][:2]], [1, 1])
        # The third correction changed nothing, so the failing check was not run a third time on the same tree.
        self.assertEqual(state["attempts"][2]["tree"], state["attempts"][1]["tree"])
        self.assertNotIn("checks", state["attempts"][2])
        self.assertEqual(state["failure_category"], "unchanged_failure")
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
                events = (Path(state["checkout"]).parent / "events.jsonl").read_text()
                self.assertIn('"stage": "inspection_failed"', events)
                self.assertNotIn('"stage": "invalid_response"', events)

    def test_invalid_inspection_request_gets_feedback_and_valid_inspection_proceeds(self):
        def override(role, ctx):
            if role == "plan" and not ctx["observations"]:
                if "response_error" not in ctx:
                    return {"inspect": {"reads": [{"path": "records.py", "start": 0}]}}
                self.assertIn("First line", ctx["response_error"])
                return {"inspect": {"reads": [{"path": "../outside.py"}, {"path": "records.py"}]}}
            if role == "plan":
                reads = ctx["observations"][0]["reads"]
                self.assertIn("Outside the approved", reads[0]["error"])
                self.assertIn("def save_entry", reads[1]["text"])
            return None

        self.assertEqual(self.engine(override).change(REQUEST)["status"], "ready")

    def test_recent_finds_eligible_parent_behind_an_older_head(self):
        def commit(name, date):
            (self.config.repo / name).write_text(name)
            self.repo.git("add", name)
            self.repo.git("commit", "-m", name, env={"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date})

        commit("eligible.py", "2002-01-01T00:00:00+00:00")
        commit("old-head.py", "2000-01-01T00:00:00+00:00")
        start, paths = self.repo.recent(self.repo.head("HEAD"), "2001-01-01T00:00:00+00:00")
        # The fixture's root is also eligible and lies beyond the older head.
        self.assertEqual(start, self.repo.output("mktree", data=b""))
        self.assertIn("eligible.py", paths)
        self.assertIn("old-head.py", paths)

    def test_snapshot_exports_files_excluded_by_source_sparse_checkout(self):
        self.repo.git("config", "core.sparseCheckout", "true")
        rules = self.config.repo / ".git/info/sparse-checkout"
        rules.parent.mkdir(exist_ok=True)
        rules.write_text("/README.md\n")
        self.repo.git("read-tree", "-mu", "HEAD")
        self.assertFalse((self.config.repo / "records.py").exists())
        with self.repo.snapshot(self.repo.head("HEAD"), self.directory) as checkout:
            self.assertEqual((checkout / "records.py").read_bytes(), (SAMPLE / "records.py").read_bytes())
            self.assertFalse((checkout / ".git").exists())

    def test_stream_digest_matches_sha256_across_chunks(self):
        for data in (b"", b"rockflow" * 40000):
            self.assertEqual(stream_digest(BytesIO(data)), sha256(data).digest())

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
        check = replace(self.config.checks[0], argv=("rockflow-test-executable-does-not-exist",))
        result = LocalRunner().run(check, self.config.repo)
        self.assertIsNone(result.code)
        self.assertIn("Executable missing", result.error)
        # A mandatory check that cannot start stops the request before any model call, as a tool error.
        engine = self.engine(lambda role, ctx: None, config=replace(self.config, corrections=0, checks=(check,)))
        state = engine.change(REQUEST)
        self.assertEqual(engine.model.calls, [])
        self.assertEqual(state["attempts"], [])
        self.assertEqual(state["blocker"]["code"], "check_program_missing")
        self.assertIn("Executable missing", state["error"])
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
        self.assertNotIn("test_review_tree", state)
        self.assertEqual(state["status"], "blocked")
        self.assertEqual(state["verification"], "unverified_fix")
        self.assertEqual(state["base"], self.base)
        self.assertEqual(state["forced_checks"], ["empty-username-repro"])
        self.assertFalse(state["attempts"][-1].get("checks"))
        self.assertEqual(self.repo.head("main"), self.base)
        self.assertEqual(engine.weekly()["repairs"][0]["status"], "blocked")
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
        self.assertTrue(weekly["reproductions"]["empty-username-repro"]["confirmed"])
        self.assertFalse(any(a.get("checks") for a in repair["attempts"]))
        self.assertNotIn("test_review_tree", repair)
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
            repo.init("trunk")
            repo.git("config", "user.name", "Test")
            repo.git("config", "user.email", "test@example.invalid")
            (root / "tests").mkdir()
            (root / "tests/test_positive.py").write_text(
                "import unittest\nfrom services.invoice import total_cents\nclass Positive(unittest.TestCase):\n"
                "    def test_sum(self):\n        self.assertEqual(total_cents([2, 3]), 5)\n")
            repo.git("add", "--", "services/invoice.py", "AGENTS.md", "tests/test_positive.py")
            repo.git("commit", "-m", "Create invoice service")
            config = Settings.parse({
                "repo": "billing", "storage": "runs", "base": "trunk", "ask_about_tests": False, "write": ["*.py"],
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

            engine = Engine(config, Model(respond))
            pending = engine.change("Add a zero-cent floor for invoice totals.")
            state = engine.resume(pending["id"], f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
            self.assertEqual(state["proof_of_fix"]["status"], "observed_pair")
            self.assertEqual(state["status"], "ready")
            self.assertEqual(state["files_modified"], ["services/invoice.py", "tests/test_invoice.py"])


if __name__ == "__main__":
    unittest.main()
