"""Scripted model contracts exercised through real engine and Git runs."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from rockflow.core import Budgets, Settings, TemporaryFailure, load
from rockflow.demo import REQUEST, create_demo
from rockflow.engine import Engine
from rockflow.git import GitRepo
from test_workflow import Model, replacement


from fixture_review import approve_scripted_candidates


class ReliabilityTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        approve_scripted_candidates(self, self.root)
        self.config = Settings.parse(load(create_demo(self.root, "rockflow.demo:DemoModel")), self.root)
        self.repo = GitRepo(self.config.repo)

    def add_tracked(self, files):
        for name, contents in files.items():
            path = self.config.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(contents, encoding="utf-8")
            self.repo.git("add", "--", name)
        self.repo.git("commit", "-m", "Add discovery fixtures")

    @staticmethod
    def events(state):
        return [json.loads(line) for line in
                (Path(state["checkout"]).parent / "events.jsonl").read_text().splitlines()]

    def test_large_planning_request_pages_source_and_queries(self):
        files = {f"services/component{i}.py": f"def service_{i}():\n    return {i}\n" for i in range(8)}
        files["long_module.py"] = "# common annotation\n" * 241 + "def tail_marker():\n    pass\n"
        self.add_tracked(files)
        original = self.repo.head("HEAD")
        call = 0

        def respond(role, ctx):
            nonlocal call
            if role != "plan":
                return None
            cursor = call
            call += 1
            observed = ctx["observations"]
            if cursor == 0:
                return {"inspect": {"reads": [{"path": "long_module.py", "lines": "900"}],
                                    "queries": [f"def service_{i}" for i in range(8)]}}
            if cursor == 1:
                first = observed[0]
                self.assertEqual(len(first["matches"]), 5)
                self.assertEqual(first["reads"][0]["next_start"], 241)
                remaining = first["continuation"]
                self.assertEqual(len(remaining["queries"]), 3)
                return {"inspect": {**remaining, "reads": [{"path": "long_module.py", "start": 241}]}}
            if cursor == 2:
                self.assertIn("def tail_marker()", observed[-1]["reads"][0]["text"])
            if cursor < 10:
                return {"inspect": {"reads": f"services/component{cursor - 2}.py"}}
            self.assertEqual(len(observed), 10)
            return None

        state = Engine(self.config, Model(respond)).change(REQUEST)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(call, 11)
        self.assertEqual(self.repo.head("HEAD"), original)

    def test_fenced_reply_bad_type_and_duplicate_inspection(self):
        calls = []

        def respond(role, ctx):
            if role != "plan":
                return None
            calls.append(ctx.get("response_error"))
            if len(calls) == 1:
                return {"inspect": {"reads": [{"path": "records.py", "lines": True}]}}
            if len(calls) == 2:
                fence = chr(96) * 3
                return fence + 'json\n{"inspect":{"reads":"records.py"}}\n' + fence
            if len(calls) == 3:
                return {"inspect": {"reads": [{"path": "records.py", "start": "1", "lines": 120}]}}
            return None

        state = Engine(self.config, Model(respond)).change(REQUEST)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertIn("Lines", calls[1])
        self.assertIn("already ran", calls[3])
        self.assertEqual(sum(event["stage"] == "inspection_repeated" for event in self.events(state)), 1)
        self.assertEqual([a["checks"][0]["code"] for a in state["attempts"]], [1, 0])
        self.assertEqual(state["attempts"][-1]["review"]["verdict"], "pass")

    def test_context_compaction_keeps_latest_window(self):
        self.add_tracked({f"window{i}.py": f"# window-{i}\n" + "# comment\n" * 350 for i in range(4)})
        config = replace(self.config, budgets=Budgets(context_bytes=6500))
        calls = []

        def respond(role, ctx):
            if role != "plan":
                return None
            index = len(calls)
            calls.append(ctx["inspection_progress"])
            if index:
                self.assertIn(f"window-{index - 1}", ctx["observations"][-1]["reads"][0]["text"])
            if index < 4:
                return {"inspect": {"reads": [{"path": f"window{index}.py", "lines": 240}]}}
            return None

        state = Engine(config, Model(respond)).change(REQUEST)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertGreater(calls[-1]["omitted_observations"], 0)
        self.assertTrue(any(event["stage"] == "context_compacted" for event in self.events(state)))

    def test_repeated_prefix_can_offer_new_continuation_without_searching_twice(self):
        queries = ["username", "json", "write", "name", "def"]
        replies = []

        def respond(role, ctx):
            if role != "plan":
                return None
            replies.append(True)
            if len(replies) == 1:
                return {"inspect": {"queries": queries}}
            if len(replies) == 2:
                return {"inspect": {"queries": queries + ["Path"]}}
            if len(replies) == 3:
                raise TemporaryFailure("timeout during continuation handoff")
            if len(replies) == 4:
                self.assertEqual(ctx["inspection_continuation"]["queries"], ["Path"])
                return {"inspect": ctx["inspection_continuation"]}
            return None

        state = Engine(self.config, Model(respond)).change(REQUEST)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(sum(e["stage"] == "git" and "grep" in e["argv"] and "-F" in e["argv"] for e in self.events(state)), 6)

    def test_budget_exhaustion_reports_limit_and_preserves_base(self):
        original = self.repo.head("HEAD")
        for budgets, request, expected in (
            (Budgets(context_bytes=4096), "x" * 5000, "source context limit"),
            (Budgets(calls_per_run=2), REQUEST, "run model call limit"),
        ):
            with self.subTest(budgets=budgets):
                model = Model(lambda role, ctx: None)
                state = Engine(replace(self.config, budgets=budgets), model).change(request)
                self.assertEqual(state["failure_category"], "budget")
                self.assertIn(expected, state["error"])
                self.assertEqual(self.repo.head(state["branch"]), original)
                self.assertEqual(len(model.calls), state.get("model_calls", 0))
        self.assertEqual(self.repo.head("HEAD"), original)

    def test_overlarge_latest_page_can_be_replaced_by_smaller_evidence(self):
        self.add_tracked({"large.py": ("# " + "x" * 120 + "\n") * 240})
        config = replace(self.config, budgets=Budgets(context_bytes=10000))
        requested_large_page = False

        def respond(role, ctx):
            nonlocal requested_large_page
            if role == "plan" and not requested_large_page:
                requested_large_page = True
                return {"inspect": {"reads": [{"path": "large.py", "lines": 240}]}}
            if role == "plan" and not ctx["observations"]:
                self.assertIn("smaller read window", ctx["response_error"])
                return {"inspect": {"reads": [{"path": "large.py", "lines": 4}]}}
            return None

        state = Engine(config, Model(respond)).change(REQUEST)
        self.assertEqual(state["status"], "ready", state.get("error"))

    def test_typed_temporary_failures_retry_at_their_own_layer(self):
        class OneTimeoutRepo(GitRepo):
            failed = False

            def git(self, *args, **kwargs):
                if args[:2] == ("cat-file", "blob") and not self.failed:
                    self.failed = True
                    raise TemporaryFailure("simulated Git read timeout")
                return super().git(*args, **kwargs)

        failed = False

        def respond(role, ctx):
            nonlocal failed
            if role == "implement" and not failed:
                failed = True
                raise TemporaryFailure("simulated model timeout")
            return None

        model = Model(respond)
        state = Engine(self.config, model, repository=OneTimeoutRepo).change(REQUEST)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(model.calls.count("plan"), 2)
        events = self.events(state)
        self.assertEqual([e["operation"] for e in events if e["stage"] == "temporary_failure"],
                         ["inspection", "model", "inspection"])  # Execution review creates a fresh repository adapter.
        self.assertFalse(any(event["stage"] == "invalid_response" for event in events))

    def test_review_rejection_can_revise_plan_and_keep_staged_work(self):
        self.add_tracked({"caller.py": "def caller():\n    return 'old'\n"})
        original = self.repo.head("HEAD")

        def respond(role, ctx):
            if role == "plan" and "previous_plan" in ctx:
                if not ctx["observations"]:
                    return {"inspect": {"reads": "caller.py"}}
                self.assertEqual(ctx["staged_paths"], ["records.py"])
                return {"summary": "Fix save and caller", "steps": ["Update caller"],
                        "paths": ["records.py", "caller.py"], "checks": list(ctx["previous_plan"]["checks"])}
            if role == "implement" and (ctx.get("feedback") or {}).get("review"):
                if not ctx["observations"]:
                    return {"inspect": {"reads": "caller.py"}}
                self.assertIn("+    if not username.strip():", ctx["candidate_diff"])
                if ctx["replan_available"]:
                    return {"replan": "Reviewer found an essential caller outside the plan."}
                return {"summary": "Fix caller", "edits": [replacement("return 'old'", "return 'new'", "caller.py")]}
            if role == "review" and "caller.py" not in ctx["diff"]:
                return {"verdict": "block", "summary": "Caller still expects prior behavior",
                        "findings": [{"path": "caller.py", "issue": "Update the caller."}]}
            if role == "review":
                return dict(verdict="pass", summary="Caller corrected.", findings=[], assessments=[
                    dict(id="F1", resolved=True, evidence="Caller now returns the new value.")])
            return None

        state = Engine(self.config, Model(respond)).change(REQUEST)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertTrue(state["plan_revised"])
        self.assertEqual(state["files_modified"], ["caller.py", "records.py"])
        self.assertEqual(state["attempts"][-1]["review"]["verdict"], "pass")
        self.assertEqual(self.repo.head("HEAD"), original)
        self.assertEqual((self.config.repo / "caller.py").read_text(), "def caller():\n    return 'old'\n")
