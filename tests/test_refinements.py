"""Scripted model roles, real CLI turns, Git checkouts and unittest executions."""
import contextlib
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from rockflow.__main__ import main
from rockflow.core import Stop, load, save
from rockflow.git import GitRepo
from rockflow.model import json_object


class PilotModel:
    label = "scripted classifier"
    mode = "fix"
    last_call = None

    def __init__(self):
        self.calls = []
        self.limit = False
        self.raw = None

    def complete(self, role, system, ctx):
        self.calls.append((role, ctx))
        self.last_call = {"role": role, "category": "ok", "usage": {"input_tokens": 3, "output_tokens": 1}}
        if self.raw is not None and role == "implement":
            return self.raw
        if self.limit and role == ("implement" if self.limit is True else self.limit):
            self.last_call.update(category="rate_limit", retry_at=(datetime.now(timezone.utc) +
                                  timedelta(hours=1)).isoformat())
            raise Stop("Provider rate limit", category="rate_limit")
        if role == "intake":
            if "explain" in ctx["message"].lower():
                return {"action": "analysis"}
            if "recommendation" in ctx["message"].lower():
                return {"action": "followup", "target": "app", "recommendation": 2}
            return {"action": "change", "target": "app"}
        if role in ("analysis", "plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": "rules.py"}}
        if role == "analysis":
            return dict(summary="The implemented boundary is visible.", recommendation="Document the boundary.",
                        alternatives=["Correct the zero boundary."], verification="Run boundary tests.",
                        findings=[dict(claim="Zero is incorrectly rejected.", evidence=["rules.py"],
                                       qualification="Inferred from the inspected source.")], tradeoffs=[], open_questions=[])
        path = "test_rules.py"
        if role == "plan":
            return dict(summary="Exercise the boundary", steps=["Test zero and negative values."],
                        paths=[path] if self.mode == "characterize" else [path, "rules.py"], checks=[])
        if role == "implement":
            test = ("import unittest\nfrom rules import rejected\n\nclass Boundary(unittest.TestCase):\n"
                    "    def test_negative(self):\n        self.assertTrue(rejected(-1))\n"
                    "    def test_zero(self):\n        self.assertFalse(rejected(0))\n")
            if self.mode == "characterize":
                test = test.replace("assertFalse", "assertTrue")
            if self.mode == "import_error":
                test = test.replace("from rules import rejected", "from rules import fixed as rejected")
            if "continue_edits" in (ctx.get("feedback") or {}):
                return dict(summary="Correct the boundary", edits=[dict(path="rules.py", old="rejected(value)" if self.mode == "import_error" else "< 1",
                                   new="fixed(value)" if self.mode == "import_error" else "< 0")]
                            + ([dict(path="rules.py", old="< 1", new="< 0")] if self.mode == "import_error" else []))
            return dict(summary="Add boundary assertions", edits=[dict(path=path, old="", new=test)],
                        more_edits=self.mode != "characterize")
        if role == "review":
            review = dict(verdict="pass", findings=[], summary="Checked the assertions.")
            if ctx["test_comparisons"]:
                review["test_assessments"] = []
                for pair in ctx["test_comparisons"]:
                    buggy = self.mode == "characterize" and pair["test"].endswith(".test_zero")
                    review["test_assessments"].append(dict(**pair, relation="preserves_defect" if buggy else
                                "desired_behavior", evidence="test_zero checks the zero boundary." if buggy else
                                "The assertion matches the desired boundary."))
            return review
        raise AssertionError(role)


class RefinementTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        app = self.root / "app"
        app.mkdir()
        self.repo = GitRepo(app)
        self.repo.init("main")
        self.repo.git("config", "user.name", "test")
        self.repo.git("config", "user.email", "test@example.invalid")
        (app / "rules.py").write_text("def rejected(value):\n    return value < 1\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Starting boundary")
        self.original = self.repo.head("main")
        self.config = self.root / "project.json"
        self.session = self.root / "conversation"
        adapter = self.root / "adapter.json"
        save(adapter, {"adapter": "scripted:pilot"})
        self.cli("register", str(app), "--model-config", str(adapter), "--python", sys.executable)
        self.model = PilotModel()
        mock = patch("rockflow.conversation.load_model", return_value=self.model)
        mock.start()
        self.addCleanup(mock.stop)

    def cli(self, *args, code=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            result = main(["--config", str(self.config), "--session", str(self.session), *args])
        self.assertEqual(result, code, out.getvalue())
        return out.getvalue()

    def state(self):
        turn = load(self.session / load(self.session / "current.json")["turn"] / "run.json")
        path = Path(load(self.config)["storage"]) / "runs" / turn["run"] / "run.json"
        return path, load(path)

    def test_paired_execution_and_candidate_explanation_then_accept(self):
        self.cli("talk", "Analysis only. Investigate the boundary.")
        output = self.cli("talk", "Implement recommendation 2")
        path, ready = self.state()
        key = "test_rules.py::Boundary."
        self.assertIn("Failed on baseline, passed on candidate", output)
        self.assertEqual(ready["proof_of_fix"]["fail_to_pass"], [key + "test_zero"])
        self.assertEqual(ready["proof_of_fix"]["pass_on_both"], [key + "test_negative"])
        self.assertEqual(len(ready["attempts"]), 1)  # Two staged edit batches, one candidate.
        self.assertIn("partial_edits", (path.parent / "events.jsonl").read_text())
        pair = ready["attempts"][0]["proof"]["comparisons"][0]
        self.assertEqual((pair["baseline_with_tests"]["code"], pair["candidate"]["code"]), (1, 0))
        self.assertEqual(self.repo.head("main"), self.original)
        self.cli("talk", "Explain what changed and whether the tests prove the fix")
        _, ctx = self.model.calls[-1]
        self.assertEqual(ctx["source_commit"], ready["commit"])
        self.assertEqual(ctx["previous_candidate"]["proof_of_fix"], ready["proof_of_fix"])
        self.assertIn("< 0", ctx["observations"][0]["reads"][0]["text"])
        self.assertIn("diff --git", self.cli("accept"))
        self.cli("accept", "--commit", ready["commit"])
        self.assertEqual(self.repo.head("main"), ready["commit"])
        self.assertIn("Already accepted", self.cli("accept", "--commit", ready["commit"]))

    def test_accept_refuses_dirty_diverged_and_wrong_commit(self):
        self.cli("talk", "Correct the classifier")
        _, ready = self.state()
        self.assertIn("exact full commit", self.cli("accept", "--commit", self.original, code=1))
        local = self.repo.root / "notes.txt"
        local.write_text("unrelated")
        self.assertIn("unrelated", self.cli("accept", "--commit", ready["commit"], code=1))
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Unrelated advance")
        advanced = self.repo.head("main")
        self.assertIn("diverged", self.cli("accept", "--commit", ready["commit"], code=1))
        self.assertEqual(self.repo.head("main"), advanced)

    def test_accept_with_git_225_merge_options_preserves_ignored_file(self):
        self.cli("talk", "Correct the classifier")
        _, ready = self.state()
        ignored = self.repo.root / "test_rules.py"
        exclude = self.root / "ignore-patterns"
        exclude.write_text("test_rules.py\n")
        self.repo.git("config", "core.excludesFile", str(exclude))
        ignored.write_text("local contents")
        original_git = GitRepo.git

        def legacy_git(repo, *args, **kwargs):
            if args == ("merge", "-h"):
                return b"usage: git merge [--ff-only] <commit>"
            if "merge" in args:
                self.assertNotIn("--no-autostash", args)
                self.assertNotIn("--autostash", args)
            return original_git(repo, *args, **kwargs)

        with patch.object(GitRepo, "git", legacy_git):
            self.cli("accept", "--commit", ready["commit"], code=1)
            self.assertEqual(ignored.read_text(), "local contents")
            self.assertEqual(self.repo.head("main"), self.original)
            ignored.unlink()
            self.cli("accept", "--commit", ready["commit"])
        self.assertEqual(self.repo.head("main"), ready["commit"])

    def test_direct_characterization_sees_findings_and_requires_intent_for_contradiction(self):
        self.cli("talk", "Analysis only. Find defects.")
        self.model.mode = "characterize"
        self.cli("talk", "Write characterization tests only", code=2)
        _, pending = self.state()
        self.assertEqual(pending["status"], "needs_input")
        self.assertIn("test_zero", pending["question"])
        self.assertEqual(self.repo.head(pending["branch"]), self.original)
        plan = next(ctx for role, ctx in self.model.calls if role == "plan")
        self.assertIn("Zero is incorrectly rejected", str(plan["prior_analysis"]))
        self.cli("talk", "keep characterization")
        _, ready = self.state()
        self.assertEqual(ready["status"], "ready")
        self.assertEqual(ready["proof_of_fix"]["fail_to_pass"], [])
        self.assertIn("preserves_defect", str(ready["attempts"][-1]["review"]))

    def test_model_failures_have_redacted_diagnostics_and_distinct_categories(self):
        for raw, category in [('{"edits":[{"new":"private-token', "likely_truncation"),
                              ('{"private-token":!}', "malformed_json")]:
            self.model.raw = raw
            self.cli("talk", "--new", "Fix the classifier", code=2)
            path, state = self.state()
            self.assertEqual(state["failure_category"], category)
            events = (path.parent / "events.jsonl").read_text()
            self.assertNotIn("private-token", events)
            diagnostic = next(row for row in map(json.loads, events.splitlines())
                              if row["stage"] == "response_diagnostic")
            self.assertEqual(diagnostic["characters"], len(raw))
            self.assertIn("tail_shape", diagnostic)
            self.assertLessEqual(len(diagnostic["head_shape"]), 80)
        with self.assertRaisesRegex(Stop, "valid JSON"):
            json_object("not JSON")

    def test_rate_limit_pauses_without_correction_and_reports_real_usage(self):
        self.model.limit = True
        self.cli("talk", "Fix the classifier", code=2)
        path, state = self.state()
        self.assertEqual(state["failure_category"], "rate_limit")
        self.assertEqual(state["attempts"], [])
        self.assertEqual(state["token_usage"]["input_tokens"], 3 * state["model_calls"])
        self.assertNotIn("total_tokens", state["token_usage"])
        self.assertIn("Reported tokens", self.cli("talk", "show"))
        self.assertIn("resume after", self.cli("talk", "continue", code=1))
        self.assertEqual(sum(role == "implement" for role, _ in self.model.calls), 1)
        self.model.limit = False
        state["retry_at"] = "2000-01-01T00:00:00+00:00"
        save(path, state)
        self.cli("talk", "continue")
        self.assertEqual(self.state()[1]["status"], "ready")

    def test_baseline_import_error_does_not_count_as_a_demonstrated_fix(self):
        self.model.mode = "import_error"
        self.cli("talk", "Change the classifier")
        _, ready = self.state()
        proof = ready["attempts"][-1]["proof"]
        self.assertEqual(proof["status"], "not_demonstrated")
        self.assertEqual(proof["fail_to_pass"], [])
        self.assertIn("ImportError", proof["comparisons"][0]["baseline_with_tests"]["output"])

    def test_limit_at_review_recovers_staged_batches_without_reimplementing(self):
        self.model.limit = "review"
        self.cli("talk", "Fix the classifier", code=2)
        path, old = self.state()
        calls = sum(role == "implement" for role, _ in self.model.calls)
        old["retry_at"] = "2000-01-01T00:00:00+00:00"
        save(path, old)
        self.model.limit = False
        self.cli("talk", "continue")
        _, ready = self.state()
        self.assertEqual(ready["candidate_tree"], old["checkpoint"])
        self.assertEqual(sum(role == "implement" for role, _ in self.model.calls), calls)
        self.assertEqual(self.repo.head("main"), self.original)

    def test_memory_survives_new_session_without_promoting_hypotheses(self):
        self.cli("talk", "Analysis only. Inspect rules.")
        storage = Path(load(self.config)["storage"])
        path, = storage.glob("project-notes-*.json")
        notes = load(path)
        self.assertTrue(notes["hypotheses"])
        self.assertFalse(notes["verified_facts"])
        notes["preferences"] = ["Keep the application compatible with Python 3.9."]
        save(path, notes)
        self.session = self.root / "second-session"
        self.cli("talk", "Fix the classifier")
        _, ctx = self.model.calls[-1]
        self.assertEqual(ctx["project_notes"]["preferences"], notes["preferences"])
        self.assertEqual(load(path)["hypotheses"], notes["hypotheses"])
        self.assertIn(self.state()[1]["commit"], str(load(path)["verified_facts"]))
