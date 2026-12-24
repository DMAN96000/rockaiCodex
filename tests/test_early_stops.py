"""Deterministic blockers stop before model calls are spent on them, and the normal path still works.

Each test counts the scripted model's calls. A configuration that no candidate can pass, a target that moved
under a run, and a plan the model keeps repeating after one targeted correction cost no more calls than the
blocker needs. Every check is scripted: no real model is called.
"""
from dataclasses import replace
from pathlib import Path
import json
import subprocess
import tempfile
import unittest

from rockflow.core import Settings, load
from rockflow.demo import DemoModel, REQUEST, create_demo
from rockflow.engine import Engine
from rockflow.git import GitRepo

from fixture_review import approve_scripted_candidates


class Model:
    label = "scripted"

    def __init__(self, override=None):
        self.override = override
        self.calls = []
        self.contexts = []
        self.fallback = DemoModel()

    def complete(self, role, system, context):
        self.calls.append(role)
        self.contexts.append((role, context))
        response = self.override(role, context) if self.override else None
        return response if response is not None else self.fallback.complete(role, system, context)


class Base(unittest.TestCase):
    approve = True  # The operator's approval of each candidate's checks is scripted unless a test makes it.

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        if self.approve:
            approve_scripted_candidates(self, self.directory)
        self.config = Settings.parse(load(create_demo(self.directory, "rockflow.demo:DemoModel")), self.directory)
        self.repo = GitRepo(self.config.repo)

    def engine(self, override=None, config=None):
        model = Model(override)
        return Engine(config or self.config, model, None, GitRepo), model

    def advance_target(self):
        (self.config.repo / "NOTES.txt").write_text("An unrelated commit on the target.\n")
        self.repo.git("add", "--", "NOTES.txt")
        subprocess.run(["git", "-C", str(self.config.repo), "-c", "user.name=Someone", "-c", "user.email=someone@example.com",
                        "commit", "-qm", "Unrelated"], check=True)
        return self.repo.resolve(self.config.base)


class NormalPath(Base):
    def test_the_normal_path_reaches_a_ready_candidate(self):
        engine, model = self.engine()
        state = engine.change(REQUEST)
        self.assertEqual(state["status"], "ready")
        self.assertEqual(model.calls[0], "plan")
        self.assertEqual(model.calls[-1], "review")
        self.assertNotIn("blocker", state)


class Prerequisites(Base):
    def mandatory(self, **changes):
        return replace(self.config, checks=(replace(self.config.checks[0], **changes),) + self.config.checks[1:])

    def test_a_mandatory_pytest_check_stops_before_any_model_call(self):
        engine, model = self.engine(config=self.mandatory(argv=("{python}", "-m", "pytest", "-q")))
        state = engine.change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertEqual(model.calls, [])
        self.assertEqual(state["failure_category"], "verification")
        self.assertIn("pytest coverage comparison is unsupported", state["error"])
        self.assertEqual(state["blocker"]["code"], "mandatory_pytest")
        self.assertNotIn("plan", state)

    def test_a_missing_check_program_stops_before_any_model_call_and_says_which(self):
        program = str(self.directory / "missing" / "bin" / "python3")
        config = self.mandatory(argv=(program, *self.config.checks[0].argv[1:]))
        engine, model = self.engine(config=config)
        state = engine.change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertEqual(model.calls, [])  # Before: plan, implement and corrections, then "unchanged_failure".
        self.assertEqual(state["failure_category"], "verification")
        self.assertEqual(state["blocker"]["code"], "check_program_missing")
        self.assertIn(self.config.checks[0].name, state["error"])
        self.assertIn(program, state["error"])
        self.assertIn("RockFlow stopped before planning, and nothing was changed.", state["error"])
        # Nothing to inspect was staged, and Continue would stop the same way at no model cost.
        self.assertNotIn("checkpoint", state)

    def test_a_missing_program_of_an_optional_check_does_not_stop_the_run(self):
        optional = self.config.checks[1]
        self.assertFalse(optional.always)
        config = replace(self.config, checks=(self.config.checks[0], replace(
            optional, argv=(str(self.directory / "missing" / "tool"), *optional.argv[1:]))))
        engine, model = self.engine(config=config)
        state = engine.change(REQUEST)
        self.assertNotEqual(state.get("failure_category"), "verification", state.get("error"))
        self.assertIn("plan", model.calls)


class MovedTarget(Base):
    @staticmethod
    def asks_first(role, context):
        if role == "plan" and not context["answers"] and context["observations"]:
            return {"question": "Should blank usernames be rejected or trimmed?"}
        return None

    def test_an_answer_after_the_target_moved_spends_no_model_call_and_rebuilds_on_the_current_target(self):
        engine, model = self.engine(self.asks_first)
        waiting = engine.change(REQUEST)
        self.assertEqual(waiting["status"], "needs_input")
        head = self.advance_target()
        model.calls.clear()
        stopped = engine.resume(waiting["id"], "Reject them.")
        # Before: the plan, implementation and review ran on the earlier commit, and Accept then refused it.
        self.assertEqual(model.calls, [])
        self.assertEqual(stopped["status"], "blocked")
        self.assertEqual(stopped["failure_category"], "target_moved")
        self.assertEqual(stopped["blocker"]["code"], "target_moved")
        self.assertIn(head[:12], stopped["error"])
        self.assertEqual(stopped["answers"][-1]["answer"], "Reject them.")
        # Continue rebuilds on the target as it is now. The plan made on the earlier commit is not reused.
        self.assertEqual(engine.recovery_mode(waiting["id"]), "rebase")
        rebuilt = engine.retry(waiting["id"], rebase=True)
        self.assertEqual(rebuilt["status"], "ready", rebuilt.get("error"))
        self.assertEqual(rebuilt["base"], head)
        self.assertEqual(rebuilt["answers"][-1]["answer"], "Reject them.")
        self.assertEqual(model.calls[0], "plan")
        events = [json.loads(line) for line in (engine.status_path(rebuilt["id"]).parent / "events.jsonl")
                  .read_text().splitlines()]
        invalidated = [event for event in events if event["stage"] == "resume_invalidated"]
        self.assertEqual([(event["reason"], event["previous_base"]) for event in invalidated],
                         [("baseline_moved", waiting["base"])])
        self.assertEqual(invalidated[0]["dropped"], [])  # The question came before any plan.
        report = engine.acceptance_status(rebuilt["id"])
        self.assertNotIn("target_moved", [blocker["code"] for blocker in report["blockers"]])

    def test_a_plan_made_on_the_earlier_commit_is_not_reused_on_the_current_target(self):
        def implementer_asks(role, context):
            if role == "implement" and not context["answers"] and context["observations"]:
                return {"question": "Should blank usernames be rejected or trimmed?"}
            return None

        engine, model = self.engine(implementer_asks)
        waiting = engine.change(REQUEST)
        self.assertEqual(waiting["status"], "needs_input")
        self.assertIn("plan", waiting)
        head = self.advance_target()
        model.calls.clear()
        self.assertEqual(engine.resume(waiting["id"], "Reject them.")["failure_category"], "target_moved")
        self.assertEqual(model.calls, [])
        rebuilt = engine.retry(waiting["id"], rebase=True)
        self.assertEqual((rebuilt["status"], rebuilt["base"]), ("ready", head), rebuilt.get("error"))
        self.assertEqual(model.calls[0], "plan")  # Inspected again on the current target.
        events = [json.loads(line) for line in (engine.status_path(rebuilt["id"]).parent / "events.jsonl")
                  .read_text().splitlines()]
        invalidated = [event for event in events if event["stage"] == "resume_invalidated"]
        self.assertIn("plan", invalidated[0]["dropped"])

    def test_an_answer_with_the_target_unchanged_goes_on_as_before(self):
        engine, model = self.engine(self.asks_first)
        waiting = engine.change(REQUEST)
        state = engine.resume(waiting["id"], "Reject them.")
        self.assertEqual(state["status"], "ready")
        self.assertEqual(state["base"], waiting["base"])

    def test_a_new_run_from_the_preserved_base_is_still_the_engine_retry_contract(self):
        engine, model = self.engine(self.asks_first)
        waiting = engine.change(REQUEST)
        self.advance_target()
        engine.resume(waiting["id"], "Reject them.")
        again = engine.retry(waiting["id"])  # What private callers use: unchanged, not stopped early.
        self.assertEqual(again["base"], waiting["base"])
        self.assertEqual(again["status"], "ready", again.get("error"))


class MovedBeforeApproval(Base):
    approve = False

    def test_approving_checks_after_the_target_moved_runs_nothing_and_keeps_the_staged_candidate(self):
        engine, model = self.engine()
        waiting = engine.change(REQUEST)
        tree = waiting["test_review_tree"]
        shown = (Path(waiting["checkout"]).parent / "candidate.diff").read_text()
        head = self.advance_target()
        model.calls.clear()
        stopped = engine.resume(waiting["id"], f"Run reviewed tests {waiting['id']} {tree}")
        self.assertEqual(model.calls, [])  # Before: checks ran and the review was asked about the earlier commit.
        self.assertEqual(stopped["failure_category"], "target_moved")
        self.assertFalse(any("checks" in attempt for attempt in stopped["attempts"]))
        # The staged work is exactly what was shown, and still readable from Git after the stop.
        self.assertEqual(stopped["checkpoint"], tree)
        self.assertEqual(self.repo.diff(stopped["base"], tree, complete=True), shown)
        staged, _ = self.repo.candidate(Path(stopped["checkout"]), stopped["branch"], stopped["base"],
                                        stopped["plan"]["paths"])
        self.assertEqual(staged, tree)
        # Continue carries it onto the current target, where its checks need a new approval.
        self.assertEqual(engine.recovery_mode(waiting["id"]), "rebase")
        carried = engine.retry(waiting["id"], rebase=True)
        self.assertEqual(carried["base"], head)
        self.assertEqual(carried["status"], "needs_input")
        self.assertTrue(carried["test_review_tree"])
        self.assertNotIn("approved_test_tree", carried)


class RepeatedPlanFailure(Base):
    def outside(self, role, context):
        if role == "plan" and context["observations"]:
            return {"summary": "Plan", "steps": ["Edit"], "paths": ["vendor/records.py"], "checks": []}
        return None

    def test_one_targeted_correction_then_a_stop_with_the_blocker_and_next_step(self):
        config = replace(self.config, budgets=replace(self.config.budgets, invalid_responses=4))
        engine, model = self.engine(self.outside, config=config)
        state = engine.change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        # One inspection, the refused plan, and its one correction. Before: one call per allowed invalid reply
        # (four after the inspection). Now the same refusal after its correction ends the request.
        self.assertEqual(model.calls, ["plan", "plan", "plan"])
        self.assertNotIn("response_error", model.contexts[1][1])
        correction = model.contexts[2][1]["response_error"]
        self.assertIn("vendor/records.py", correction)
        self.assertIn("write scope", correction)
        self.assertEqual(state["failure_category"], "policy")
        self.assertIn("vendor/records.py", state["error"])
        self.assertIn("after one correction", state["error"])

    def test_a_corrected_plan_goes_on_normally(self):
        def corrected(role, context):
            if role == "plan" and context["observations"] and not context.get("response_error"):
                return self.outside(role, context)
            return None

        engine, model = self.engine(corrected)
        state = engine.change(REQUEST)
        self.assertEqual(state["status"], "ready", state.get("error"))


if __name__ == "__main__":
    unittest.main()
