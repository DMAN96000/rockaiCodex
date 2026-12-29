"""Scripted model roles, real CLI turns, Git checkouts and unittest executions."""
import contextlib
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

from fixture_review import approve_scripted_candidates
from unittest.mock import patch

from rockflow.__main__ import main
from rockflow.core import Stop, load, save
from rockflow.git import GitRepo
from rockflow.model import json_object
from example.conversations.scripted import answer_for, selection_account

# Option 2, the one these tests implement, proposed as a concrete patch under the analysis contract.
PLANS = {"Correct the zero boundary in rejected().": ("implement_change", [
    ("rules.py", "modify", "rejected() accepts zero and rejects negative values."),
    ("test_rules.py", "create", "Boundary tests for zero and a negative value.")],
    [("rejected(0) is False and rejected(-1) is True.", True)])}


class PilotModel:
    label = "scripted classifier"
    mode = "fix"
    last_call = None

    def __init__(self):
        self.calls = []
        self.limit = False
        self.raw = None
        self.raw_role = "implement"
        self.finish_reason = None

    def complete(self, role, system, ctx):
        self.calls.append((role, ctx))
        self.last_call = {"role": role, "category": "ok", "usage": {"input_tokens": 3, "output_tokens": 1}}
        if self.raw is not None and role == self.raw_role:
            if self.finish_reason:
                self.last_call["finish_reason"] = self.finish_reason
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
        if role in ("analysis", "plan", "implement") and not ctx.get("candidate_patch") and not ctx["observations"]:
            return {"inspect": {"reads": "rules.py"}}
        if role == "analysis":
            return answer_for(dict(summary="The implemented boundary is visible.", recommendation="Document the boundary.",
                                   alternatives=["Correct the zero boundary in rejected()."], verification="Run boundary tests.",
                                   findings=[dict(claim="Zero is incorrectly rejected.", evidence=["rules.py"],
                                                  qualification="Inferred from the inspected source.")],
                                   tradeoffs=[], open_questions=[]), system, PLANS)
        path = "test_rules.py"
        if role == "plan":
            return dict(summary="Exercise the boundary", steps=["Test zero and negative values."],
                        paths=[path] if self.mode == "characterize" else [path, "rules.py"], checks=[])
        if role == "implement":
            test = ("import unittest\nfrom rules import rejected\n\nclass Boundary(unittest.TestCase):\n"
                    "    def test_negative(self):\n        self.assertTrue(rejected(-1))\n"
                    "    def test_zero(self):\n        'Zero stays valid.'\n        self.assertEqual(rejected(0), False)\n")
            if self.mode == "characterize":
                test = test.replace("rejected(0), False", "rejected(0), True")
            if self.mode == "import_error":
                test = test.replace("from rules import rejected", "from rules import fixed as rejected")
            if "test_form" in (ctx.get("feedback") or {}):
                return dict(summary="No other test shows this.", edits=[])  # Asked once; it must stay unproven.
            if "continue_edits" in (ctx.get("feedback") or {}):
                return dict(summary="Correct the boundary", edits=[dict(path="rules.py", old="rejected(value)" if self.mode == "import_error" else "< 1",
                                   new="fixed(value)" if self.mode == "import_error" else "< 0")]
                            + ([dict(path="rules.py", old="< 1", new="< 0")] if self.mode == "import_error" else []))
            return dict(summary="Add boundary assertions", edits=[dict(path=path, old="", new=test)],
                        more_edits=self.mode != "characterize")
        if role == "review":
            review = dict(verdict="pass", findings=[], summary="Checked the assertions.", **selection_account(ctx))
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
        approve_scripted_candidates(self, self.root)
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
        save(self.config, dict(load(self.config), ask_about_tests=False))  # What is asked before a test: test_behavior_questions.
        self.model = PilotModel()
        mock = patch("rockflow.conversation.load_model", return_value=self.model)
        mock.start()
        self.addCleanup(mock.stop)

    def register_boundary_check(self):
        # These lifecycle scenarios need an eligible, genuinely checked fix as their starting point.
        app = self.repo.root
        save(app / "boundary_examples.json", [{"id": "baseline_example", "input": "-1", "expected": "True"}])
        (app / "test_examples.py").write_text(
            "import json, unittest\nfrom pathlib import Path\nfrom rules import rejected\n"
            "class Examples(unittest.TestCase):\n"
            "    def test_baseline_example(self):\n"
            "        row, = json.loads(Path(__file__).with_name('boundary_examples.json').read_text())\n"
            "        self.assertEqual(str(rejected(int(row['input']))), row['expected'])\n")
        self.repo.git("add", "boundary_examples.json", "test_examples.py")
        self.repo.git("commit", "-m", "Register the synthetic boundary check")
        self.original = self.repo.head("main")
        cfg = load(self.config)
        cfg["checks"][0].update(regression_cases="boundary_examples.json", case_test_class="test_examples.Examples",
                               protected_paths=["test_examples.py"])
        save(self.config, cfg)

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
        self.register_boundary_check()
        self.cli("talk", "Analysis only. Investigate the boundary.")
        output = self.cli("talk", "Implement recommendation 2")
        path, ready = self.state()
        key = "test_rules.py::Boundary."
        self.assertIn("Failed on baseline, passed on candidate", output)
        self.assertEqual(ready["proof_of_fix"]["fail_to_pass"], [key + "test_zero"])
        self.assertEqual(ready["proof_of_fix"]["pass_on_both"], [key + "test_negative"])
        self.assertEqual(len(ready["attempts"]), 1)  # Two staged edit batches, one candidate.
        self.assertIn("partial_edits", (path.parent / "events.jsonl").read_text())
        message = "Exercise the boundary\n\n- Add boundary assertions\n- Correct the boundary\n"
        self.assertEqual(ready["commit_message"], message)
        self.assertEqual(self.repo.output("log", "-1", "--format=%B", ready["commit"]) + "\n", message)
        self.assertEqual(ready["request"], "Implement recommendation 2")
        self.assertEqual(ready["proof_of_fix"]["category"], "bug_fix")  # The selected recommendation corrects a defect.
        pair = ready["attempts"][0]["proof"]["comparisons"][0]
        self.assertEqual((pair["baseline_with_tests"]["code"], pair["candidate"]["code"]), (1, 0))
        self.assertEqual(self.repo.head("main"), self.original)
        explanation = self.cli("talk", "Explain what changed and whether the tests prove the fix")
        self.assertIn("Inspected candidate diff", explanation)
        self.assertIn(ready["id"], explanation)
        _, ctx = self.model.calls[-1]
        self.assertEqual(ctx["source_commit"], ready["commit"])
        self.assertEqual(ctx["previous_candidate"]["proof_of_fix"], ready["proof_of_fix"])
        self.assertIn("-    return value < 1", ctx["candidate_patch"])
        self.assertIn("+    return value < 0", ctx["candidate_patch"])
        self.assertIn(" def rejected(value):", ctx["candidate_patch"])
        self.assertEqual(ctx["observations"], [])
        self.assertEqual(ctx["candidate_patch_paths"], ["rules.py", "test_rules.py"])
        self.assertIn("diff --git", self.cli("accept"))
        self.cli("accept", "--commit", ready["commit"])
        self.assertEqual(self.repo.head("main"), ready["commit"])
        self.assertIn("Already accepted", self.cli("accept", "--commit", ready["commit"]))

    def test_a_part_supplied_for_an_earlier_answer_is_no_reading_of_the_change(self):
        """The change is on the last of 2,502 lines. What RockFlow supplies of the file for the earlier answer ends long before."""
        self.register_boundary_check()
        rules = self.repo.root / "rules.py"
        rules.write_text("def rejected(value):\n" + "    # long unchanged implementation detail\n" * 2500 + "    return value < 1\n")
        self.repo.git("commit", "-am", "A long function")
        self.cli("talk", "Analysis only. Investigate the boundary.")
        self.cli("talk", "Implement recommendation 2")
        usual, calls = self.model.complete, []

        def explain(role, system, ctx):
            if role == "analysis":
                calls.append(ctx)
                if "Inspect relevant" in ctx.get("response_error", ""):
                    return {"inspect": {"reads": [{"path": "rules.py", "start": 2500, "lines": 4}]}}
            return usual(role, system, ctx)

        with patch.object(self.model, "complete", explain):
            self.cli("talk", "Explain what changed and whether the tests prove the fix")
        self.assertTrue(calls[0]["patch_requires_read"])
        self.assertIn("Inspect relevant source", calls[1]["response_error"])
        self.assertIn("return value < 0", str(calls[-1]["observations"]))

    def test_large_function_context_requires_a_changed_file_read(self):
        self.register_boundary_check()
        rules = self.repo.root / "rules.py"
        rules.write_text("def rejected(value):\n" + "    # long unchanged implementation detail\n" * 2500
                         + "    return value < 1\n")
        self.repo.git("add", "rules.py")
        self.repo.git("commit", "-m", "Long implementation")
        self.cli("talk", "Correct the rejected classifier")
        original = self.model.complete
        analysis_calls = []

        def explain(role, system, ctx):
            if role == "analysis":
                analysis_calls.append(ctx)
                self.assertTrue(ctx["patch_requires_read"])
                if len(analysis_calls) == 1:
                    return {"inspect": {"queries": "return value"}}
                if len(analysis_calls) == 3:
                    return {"inspect": {"reads": [{"path": "rules.py", "start": 2500, "lines": 4}]}}
            return original(role, system, ctx)

        with patch.object(self.model, "complete", explain):
            self.cli("talk", "Explain the change")
        self.assertEqual(len(analysis_calls), 4)
        self.assertIn("Inspect relevant source", analysis_calls[2]["response_error"])
        self.assertIn("return value < 0", analysis_calls[-1]["observations"][-1]["reads"][0]["text"])

    def test_accept_refuses_dirty_diverged_and_wrong_commit(self):
        self.register_boundary_check()
        self.cli("talk", "Correct the rejected classifier")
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

    def test_accept_preserves_ignored_file(self):
        self.register_boundary_check()
        self.cli("talk", "Correct the rejected classifier")
        _, ready = self.state()
        ignored = self.repo.root / "test_rules.py"
        exclude = self.root / "ignore-patterns"
        exclude.write_text("test_rules.py\n")
        self.repo.git("config", "core.excludesFile", str(exclude))
        ignored.write_text("local contents")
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

    def waiting_for_a_decision(self):
        self.cli("talk", "Analysis only. Find defects.")
        self.model.mode = "characterize"
        self.cli("talk", "Write characterization tests only", code=2)
        return self.state()[1]

    def change_the_time_limit(self):
        raw = load(self.config)
        raw["checks"][0]["timeout"] = 77
        save(self.config, raw)

    def test_revalidating_does_not_step_over_the_reviewers_open_question(self):
        """The block waits for the operator. A second, more lenient review must not be able to replace that decision."""
        pending = self.waiting_for_a_decision()
        self.assertIn("still waits for your answer", self.cli("talk", "revalidate", code=1))
        self.assertEqual(self.state()[1]["id"], pending["id"])
        self.change_the_time_limit()  # Now it can no longer be answered, so the finding itself goes along.
        calls = len(self.model.calls)
        self.cli("talk", "revalidate", code=2)
        fresh = self.state()[1]
        self.assertNotEqual((fresh["id"], fresh["status"]), (pending["id"], "ready"))
        self.assertEqual([row["issue"] for row in fresh["blocking_findings"]][:1],
                         [pending["attempts"][-1]["review"]["findings"][0]["issue"]])
        self.assertIn(pending["checkpoint"], fresh["blocked_trees"])
        self.assertEqual(next(role for role, _ in self.model.calls[calls:]), "implement")  # Not reviewed as it stands.

    def test_a_kept_characterization_is_asked_for_again_and_can_be_given_again(self):
        self.waiting_for_a_decision()
        self.cli("talk", "keep characterization")
        first = self.state()[1]
        self.change_the_time_limit()
        self.cli("talk", "revalidate", code=2)
        asked = self.state()[1]
        self.assertEqual(asked["status"], "needs_input", asked.get("error"))
        self.assertIn("keep characterization", asked["question"])
        self.cli("talk", "keep characterization")
        self.assertEqual(self.state()[1]["candidate_tree"], first["candidate_tree"])

    def test_a_chosen_option_that_read_files_now_out_of_scope_is_not_sent_on(self):
        self.register_boundary_check()
        (self.repo.root / "private.txt").write_text("limit=EXAMPLE-42\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-qm", "Add a file")
        original = self.model.complete

        def reading(role, system, ctx):
            if role == "analysis" and not ctx["observations"]:
                return {"inspect": {"reads": ["rules.py", "private.txt"]}}
            return original(role, system, ctx)

        with patch.object(self.model, "complete", reading):
            self.cli("talk", "Analysis only. Investigate the boundary.")
            self.cli("talk", "Implement recommendation 2")
        ready = self.state()[1]
        self.assertEqual(ready["status"], "ready")
        raw = load(self.config)
        raw["read"] = ["*.py", "*.json"]
        save(self.config, raw)
        calls = len(self.model.calls)
        self.assertIn("private.txt", self.cli("talk", "revalidate", code=1))
        self.assertEqual((len(self.model.calls), self.state()[1]["id"]), (calls, ready["id"]))

    def test_characterization_worded_as_regression_tests_still_asks_about_a_contradicted_finding(self):
        """"Regression tests" in a characterization request is not a fix, and it hides no contradicted finding."""
        self.cli("talk", "Analysis only. Find defects.")
        self.model.mode = "characterize"
        self.cli("talk", "Write characterization regression tests only", code=2)
        _, pending = self.state()
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.assertIn("test_zero", pending["question"])
        self.assertIn("keep characterization", pending["question"])
        self.assertEqual(self.repo.head(pending["branch"]), self.original)
        self.cli("talk", "keep characterization")
        _, ready = self.state()
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual((ready["proof_of_fix"]["category"], ready["proof_of_fix"]["fail_to_pass"]),
                         ("characterization", []))
        self.assertIn("preserves_defect", str(ready["attempts"][-1]["review"]))
        self.assertEqual(self.repo.head("main"), self.original)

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

    def test_malformed_review_can_resume_after_capacity_change(self):
        self.register_boundary_check()
        config = load(self.config)
        config.update(adapter="rockflow.subprocess_adapter:SubprocessModel", model_options={"max_output_tokens": 8000})
        save(self.config, config)
        self.model.raw_role = "review"
        self.model.raw = '{"summary":"private candidate'
        self.model.finish_reason = "stop"
        self.cli("talk", "Correct the rejected boundary", code=2)
        _, old = self.state()
        self.assertEqual(old["failure_category"], "malformed_json")
        self.assertTrue(old["verify_checkpoint"])
        display = self.cli("talk", "show")
        for field in ("Finish reason: stop", "Output tokens: 1", f"Characters: {len(self.model.raw)}", "Redacted"):
            self.assertIn(field, display)
        self.assertNotIn("private candidate", display)
        calls = len(self.model.calls)
        config["model_options"] = {"max_output_tokens": {"review": 64000}}
        config["write"].append("unexpected.py")
        save(self.config, config)
        self.assertIn("configuration changed", self.cli("talk", "continue", code=1))
        config["write"].pop()
        save(self.config, config)
        self.model.raw = None
        self.cli("talk", "continue")
        _, ready = self.state()
        self.assertEqual(ready["status"], "ready")
        self.assertEqual([role for role, _ in self.model.calls[calls:]], ["review"])
        self.assertEqual(ready["candidate_tree"], old["checkpoint"])
        self.assertEqual((ready["id"], ready["checkout"]), (old["id"], old["checkout"]))  # The same run went on.
        self.assertTrue(ready["attempts"][-1]["checks"])
        self.assertEqual(self.repo.head("main"), self.original)

    def test_rate_limit_pauses_without_correction_and_reports_real_usage(self):
        self.register_boundary_check()
        self.model.limit = True
        self.cli("talk", "Fix the rejected classifier", code=2)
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
        # The candidate's tests import `fixed`, which only the candidate defines. Neither is proof:
        # changing existing behavior needs a comparison through its original interface.
        self.model.mode = "import_error"
        for request, status, category, reason in (
                ("Change the classifier", "not_demonstrated", "bug_fix", "entry point the original already has"),
                ("Fix the classifier boundary", "not_demonstrated", "bug_fix", "entry point the original already has")):
            with self.subTest(request):
                self.cli("talk", "--new", request, code=2 if category == "bug_fix" else 0)
                _, ready = self.state()
                proof = ready["attempts"][-1]["proof"]
                self.assertEqual((proof["status"], proof["category"], proof["fail_to_pass"]), (status, category, []))
                self.assertIn(reason, proof["reason"])
                self.assertIn("ImportError", proof["comparisons"][0]["baseline_with_tests"]["output"])

    def test_limit_at_review_recovers_staged_batches_without_reimplementing(self):
        self.register_boundary_check()
        self.model.limit = "review"
        self.cli("talk", "Fix the rejected classifier", code=2)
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
        self.register_boundary_check()
        self.cli("talk", "Analysis only. Inspect rules.")
        storage = Path(load(self.config)["storage"])
        path, = storage.glob("project-notes-*.json")
        notes = load(path)
        self.assertTrue(notes["hypotheses"])
        self.assertFalse(notes["verified_facts"])
        notes["preferences"] = ["Keep the application compatible with Python 3.9."]
        save(path, notes)
        self.session = self.root / "second-session"
        self.cli("talk", "Fix the rejected classifier")
        _, ctx = self.model.calls[-1]
        self.assertEqual(ctx["project_notes"]["preferences"], notes["preferences"])
        self.assertEqual(load(path)["hypotheses"], notes["hypotheses"])
        self.assertIn(self.state()[1]["commit"], str(load(path)["verified_facts"]))
