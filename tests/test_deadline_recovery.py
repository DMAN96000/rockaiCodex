"""Deadlines per stage, and what Continue reuses after an implementation call met its deadline.

A scripted in-process model or the fictional subprocess runner stands in for a provider. The engine, Git and the
adapters are real. A deadline is a scripted typed report or a recorded argument: nothing here waits for one.
"""
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from rockflow import model as model_module
from rockflow import subprocess_adapter
from rockflow.conversation import smaller_step
from rockflow.core import LocalRunner, Record, Result, Settings, Stop, TemporaryFailure
from rockflow.engine import Engine
from rockflow.model import CodexModel, load_model
from rockflow.subprocess_adapter import SubprocessModel
from rockflow.workspace import task_status
from test_transient_recovery import ADAPTER, REPLIES, REQUEST, Project

STAGES = ("intake", "analysis", "plan", "implement", "review", "weekly")
NAMED = {"name": "Fictional model", "deployment": "fixture", "api_type": None}


class Stages(Project):
    def options(self, **extra):
        self.config.write_text("{}")
        return {"interpreter": sys.executable, "runner": str(self.runner), "config_path": str(self.config),
                "models": dict.fromkeys(("plan", "implement", "review", "weekly"), "fixture"), **extra}

    def deadlines(self, module, model):
        """The deadline each role's process is given. No process runs: every call is reported as stopped there."""
        given = {}

        def capture(argv, cwd, timeout, env, **kwargs):
            given[role] = timeout
            return Result(None, "", "Timed out", tuple(argv))

        with patch.object(module, "capture", capture):
            for role in STAGES:
                with self.assertRaises(TemporaryFailure):
                    model.complete(role, "Fictional instructions", {})
                self.assertEqual((model.last_call["category"], model.last_call["deadline_seconds"]), ("timeout", given[role]))
        return given

    def codex(self, options):
        with patch.object(model_module.shutil, "which", lambda name: "/fictional/codex"):
            return CodexModel(options)

    def test_without_stage_deadlines_every_role_keeps_the_one_timeout(self):
        for extra, expected in (({}, 240), ({"timeout": 77}, 77)):
            self.assertEqual(self.deadlines(subprocess_adapter, SubprocessModel(self.options(**extra))),
                             dict.fromkeys(STAGES, expected))
            self.assertEqual(self.deadlines(model_module, self.codex(extra)), dict.fromkeys(STAGES, expected))

    def test_a_stage_deadline_applies_to_its_role_alone(self):
        chosen = {"analysis": 300, "plan": 200, "implement": 600, "review": 400}
        expected = {"intake": 100, "weekly": 100, **chosen}
        options = {"timeout": 100, "role_timeouts": chosen}
        self.assertEqual(self.deadlines(subprocess_adapter, SubprocessModel(self.options(**options))), expected)
        self.assertEqual(self.deadlines(model_module, self.codex(options)), expected)

    def test_a_named_models_own_timeout_still_applies_to_every_role(self):
        model = SubprocessModel(self.options(timeout=100, role_timeouts={"implement": 600}))
        self.assertEqual(self.deadlines(subprocess_adapter, model.for_model(dict(NAMED, timeout=50))),
                         dict.fromkeys(STAGES, 50))
        self.assertEqual(self.deadlines(subprocess_adapter, model.for_model(NAMED))["implement"], 600)
        self.assertEqual(self.deadlines(subprocess_adapter, model)["implement"], 600)  # The original is unchanged.

    def test_a_stage_deadline_outside_the_range_or_for_an_unknown_role_is_refused(self):
        for chosen in ({"implement": 0}, {"implement": 901}, {"implement": "600"}, {"implement": True},
                       {"coding": 60}, [60], 60, None):
            with self.subTest(chosen=chosen):
                with self.assertRaises(Stop):
                    SubprocessModel(self.options(role_timeouts=chosen))
                with self.assertRaises(Stop):
                    self.codex({"role_timeouts": chosen})


class ChangedDeadline(Project):
    """The remedy for a deadline is a longer one. Setting it must not strand the run it stopped."""

    def engine(self, adapter=ADAPTER, **options):
        base = {"models": {"plan": "fixture"}} if adapter == ADAPTER else {}
        return Engine(self.settings(model_options={**base, **options}) if adapter == ADAPTER else
                      Settings.parse({"repo": "app", "storage": "runs", "base": "main", "ask_about_tests": False, "write": ["*"], "checks": [],
                                      "adapter": adapter, "model_options": options}, self.root),
                      object(), LocalRunner())

    def recorded(self, engine):
        return {"policy": engine.policy, "recovery_policy": engine.recovery_policy, **engine.recorded_context()}

    def test_changing_only_deadlines_keeps_recorded_work_continuable(self):
        for adapter in (ADAPTER, "rockflow.model:CodexModel"):
            before = self.recorded(self.engine(adapter, timeout=240))
            for options in ({"timeout": 600}, {"timeout": 240, "role_timeouts": {"implement": 600}}, {}):
                after = self.engine(adapter, **options)
                self.assertTrue(after.matches_policy(before), (adapter, options))
                self.assertEqual(after.changed_settings(before), [])

    def test_any_other_change_of_the_connection_still_stops(self):
        before = self.recorded(self.engine(timeout=240))
        self.assertFalse(self.engine(timeout=240, models={"plan": "another"}).matches_policy(before))
        # What a private adapter means by the same key is unknown, so nothing is assumed about it.
        private = self.recorded(self.engine("private.module:Factory", timeout=240))
        self.assertFalse(self.engine("private.module:Factory", timeout=600).matches_policy(private))

    def test_a_run_recorded_before_this_rule_keeps_its_earlier_allowance(self):
        # Earlier builds hashed the timeout and left out only the output capacity.
        old, new = self.engine(timeout=240), self.engine(timeout=240, max_output_tokens=9000)
        earlier = old.same_recovery - self.engine(timeout=600).same_recovery  # Those that hold the timeout.
        self.assertTrue(earlier)
        self.assertNotIn(old.recovery_policy, earlier)
        for policy in earlier:
            self.assertTrue(new.matches_policy({"policy": old.policy, "recovery_policy": policy}))


BIG = "Fictional background, line {}. " + "x" * 60 + "\n"
CSS = ".summary { font-size: 14px; }\n.total { margin: 0; }\n"
MARGIN = {"path": "web/site.css", "old": ".total { margin: 0; }\n", "new": ".total { margin: 0; }\n.total { padding: 4px; }\n"}
FONT = {"path": "web/site.css", "old": "font-size: 14px", "new": "font-size: 16px"}
PLANNED = {"summary": "Raise the font size", "steps": ["Edit the stylesheet."], "paths": ["web/site.css"], "checks": []}
DEADLINE = "deadline"  # A scripted step: the adapter reports that it stopped the call at its own deadline.
PASS = {"verdict": "pass", "summary": "Only the stylesheet changed.", "findings": []}


def edits(*items, more=False):
    return {"summary": "Edit the stylesheet", "edits": list(items), **({"more_edits": True} if more else {})}


def reads(*items, **extra):
    return {"inspect": {"reads": list(items), **extra}}


class Steps:
    """implement and review answer from their own scripts in order; planning reads the stylesheet and plans once."""
    label = "scripted implementer"

    def __init__(self, implement, review=(PASS,)):
        self.script = {"implement": list(implement), "review": list(review)}
        self.calls = []
        self.last_call = None

    def complete(self, role, system, context):
        self.last_call = {"role": role, "category": "ok"}
        self.calls.append((role, json.loads(json.dumps(context))))
        if role == "plan":
            return PLANNED if context["observations"] else reads("web/site.css")
        step = self.script[role].pop(0)
        if step == DEADLINE:
            self.last_call.update(category="timeout", deadline_seconds=240)
            raise TemporaryFailure("Fictional runner stopped at its deadline")
        if isinstance(step, Exception):
            self.last_call.update(category="provider_unavailable", status_code=503)
            raise step
        return step

    def contexts(self, role):
        return [context for name, context in self.calls if name == role]


def delivered(context):
    """The files whose text a call carried."""
    return [row["path"] for page in context["observations"] for row in page["reads"] if "text" in row]


class Recovery(Project):
    scripted = Steps

    def setUp(self):
        super().setUp()
        web = self.root / "app" / "web"
        (web / "site.css").write_text(CSS)
        (web / "notes.txt").write_text("Fictional order notes.\n")
        for name in ("a", "b", "c", "d"):
            (web / f"background_{name}.txt").write_text("".join(BIG.format(n) for n in range(240)))
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Add notes and background")
        self.base = self.repo.head("main")

    def start(self, implement, *, review=(PASS,), budgets=None, corrections=0):
        self.model = self.scripted(implement, review)
        raw = {"repo": "app", "storage": "runs", "base": "main", "ask_about_tests": False, "write": ["*"], "corrections": corrections, "checks": [],
               "adapter": ADAPTER}
        self.engine = Engine(Settings.parse(dict(raw, budgets=budgets) if budgets else raw, self.root), self.model, LocalRunner())
        return self.engine.change(REQUEST)

    def go_on(self, state):
        """Continue, as the conversation does: in place when a candidate is staged, else a new run, on the target as it
        is now when that moved."""
        mode = self.engine.recovery_mode(state["id"])
        if mode == "resume":
            return self.engine.resume_blocked(state["id"])
        return self.engine.retry(state["id"], rebase=mode == "rebase")

    def advance(self, path, text):
        """Commit a change to one file on the base branch, as another author would while the run is stopped."""
        (self.root / "app" / path).write_text(text)
        self.repo.git("add", path)
        self.repo.git("commit", "-m", "Advance " + path)

    def events(self, state, stage):
        path = self.engine.status_path(state["id"]).parent / "events.jsonl"
        return [event for event in map(json.loads, path.read_text().splitlines()) if event["stage"] == stage]

    def assert_deadline(self, state):
        self.assertEqual((state["status"], state["failure_category"]), ("blocked", "local_deadline"), state.get("error"))

    def candidate(self, state):
        return self.repo.git("show", state["commit"] + ":web/site.css").decode()


class ImplementationDeadline(Recovery):
    def test_continue_reuses_the_plan_and_the_files_already_read(self):
        stopped = self.start([reads("web/notes.txt", queries=["Fictional"]), reads("web/site.css"), DEADLINE, edits(FONT)])
        self.assert_deadline(stopped)
        before = self.model.contexts("implement")[-1]
        detail = task_status({"turn": {"status": "dispatched"}, "run": stopped})["detail"]
        self.assertIn("Continue keeps the plan", detail)
        self.assertIn("raise the implementation deadline", detail)
        self.assertNotIn("Fictional order notes", self.engine.status_path(stopped["id"]).read_text())  # Requests, not text.

        ready = self.go_on(stopped)

        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(len(self.model.contexts("plan")), 2)  # Planning was not repeated.
        self.assertEqual(json.dumps(ready["plan"]), json.dumps(stopped["plan"]))
        after = self.model.contexts("implement")[-1]
        self.assertEqual(len(self.model.contexts("implement")), 4)  # One call: nothing had to be read again.
        self.assertEqual(sorted(delivered(after)), ["web/notes.txt", "web/site.css"])
        self.assertEqual(delivered(after)[-1], "web/site.css")  # The planned file is dropped last under pressure.
        # The new request differs in substance: no search pages, and it asks for a bounded batch.
        self.assertLess(len(json.dumps(after["observations"])), len(json.dumps(before["observations"])))
        recovery = after["implementation_recovery"]
        self.assertEqual((recovery["stopped_by"], recovery["deadline_seconds"], recovery["times"]), ("local_deadline", 240, 1))
        self.assertIn("more_edits", recovery["instructions"])
        self.assertEqual(recovery["not_repeated"], {"reads": [], "searches": ["Fictional"]})
        self.assertNotIn("implementation_recovery", before)
        self.assertNotIn("deadline_recovery", ready)
        self.assertEqual(self.candidate(ready), CSS.replace("14px", "16px"))
        self.assertEqual(self.repo.head("main"), self.base)

    def test_a_second_deadline_keeps_the_plan_and_every_file_read_so_far(self):
        stopped = self.go_on(self.start([reads("web/site.css"), DEADLINE, reads("web/notes.txt"), DEADLINE, edits(FONT)]))
        self.assert_deadline(stopped)
        ready = self.go_on(stopped)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        after = self.model.contexts("implement")[-1]
        self.assertEqual(sorted(delivered(after)), ["web/notes.txt", "web/site.css"])
        self.assertEqual(after["implementation_recovery"]["times"], 2)
        self.assertEqual(len(self.model.contexts("plan")), 2)

    def test_background_files_are_bounded_and_named_and_planned_files_always_come(self):
        names = [f"web/background_{name}.txt" for name in "abcd"]
        pages = [reads({"path": name, "lines": 240}) for name in names]
        stopped = self.start([*pages, reads("web/site.css"), DEADLINE, edits(FONT)], budgets={"context_bytes": 90000})
        self.assert_deadline(stopped)
        ready = self.go_on(stopped)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        after = self.model.contexts("implement")[-1]
        left_out = after["implementation_recovery"]["not_repeated"]["reads"]
        self.assertIn("web/site.css", delivered(after))
        self.assertTrue(left_out)
        self.assertEqual(sorted(set(delivered(after)) - {"web/site.css"} | set(left_out)), names)
        self.assertFalse(set(delivered(after)) & set(left_out))
        self.assertLessEqual(len(json.dumps(after["observations"])), 90000 // 4 + 2000)

    def test_a_candidate_changed_by_hand_gets_none_of_the_earlier_reads(self):
        stopped = self.start([edits(MARGIN, more=True) if step == "batch" else step for step in
                              (reads("web/site.css"), "batch", reads("web/site.css"), DEADLINE, reads("web/site.css"), edits(FONT))])
        self.assert_deadline(stopped)
        path = Path(stopped["checkout"]) / "web" / "site.css"
        path.write_text(path.read_text() + ".hand { color: green; }\n")
        self.repo.git("add", "web/site.css", cwd=Path(stopped["checkout"]))
        ready = self.engine.resume_blocked(stopped["id"])
        dropped, = self.events(stopped, "resume_invalidated")
        self.assertEqual((dropped["reason"], dropped["dropped"]), ("candidate_changed", ["deadline_recovery", "staged_edits"]))
        self.assertNotIn("deadline_recovery", ready)
        self.assertEqual(self.events(stopped, "deadline_reads_recovered"), [])
        self.assertIn(".hand { color: green; }", self.model.contexts("review")[-1]["diff"])  # Reviewed as it now is.

    def test_reads_of_an_earlier_base_are_dropped_when_the_candidate_is_carried(self):
        block = {"verdict": "block", "summary": "Spacing is missing.",
                 "findings": [{"path": "web/site.css", "issue": "The totals still have no spacing."}]}
        resolved = dict(PASS, assessments=[{"id": "F1", "resolved": True, "evidence": "The totals have padding now."}])
        stopped = self.start([reads("web/site.css"), edits(FONT), reads("web/site.css"), DEADLINE,
                              reads("web/site.css"), edits(MARGIN)], review=[block, resolved], corrections=1)
        self.assert_deadline(stopped)
        (self.root / "app" / "web" / "notes.txt").write_text("Fictional notes, revised.\n")
        self.repo.git("commit", "-am", "Revise the notes")
        ready = self.engine.retry(stopped["id"], rebase=True)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        dropped, = self.events(ready, "deadline_reads_dropped")
        self.assertEqual(dropped["reason"], "candidate_or_scope_changed")
        self.assertEqual(self.events(ready, "deadline_reads_recovered"), [])
        first = self.model.contexts("implement")[-2]
        self.assertNotIn("implementation_recovery", first)
        self.assertEqual(delivered(first), ["web/site.css"])  # The planned file, read from the candidate as carried.

    def test_a_moved_target_is_planned_and_read_again(self):
        stopped = self.start([reads("web/site.css"), DEADLINE, reads("web/site.css"), edits(FONT)])
        (self.root / "app" / "web" / "notes.txt").write_text("Fictional notes, revised.\n")
        self.repo.git("commit", "-am", "Revise the notes")
        self.assertEqual(self.engine.recovery_mode(stopped["id"]), "rebase")
        ready = self.engine.retry(stopped["id"], rebase=True)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(ready["base"], self.repo.head("main"))
        self.assertEqual(len(self.model.contexts("plan")), 3)  # Planned again, from text RockFlow read on the new base.
        self.assertNotIn("implementation_recovery", self.model.contexts("implement")[-1])


class PlanningStopped(Recovery):
    """Continue after planning, or an answer, stopped: what was read is read again now, instead of asked for again."""

    def planning(self, *steps, budgets=None):
        class Planner(Steps):
            def complete(self, role, system, context):
                if role != "plan":
                    return super().complete(role, system, context)
                self.script["plan"] = self.script.get("plan", list(steps))
                self.last_call = {"role": role, "category": "ok"}
                self.calls.append((role, json.loads(json.dumps(context))))
                step = self.script["plan"].pop(0)
                if step == DEADLINE:
                    self.last_call.update(category="timeout", deadline_seconds=200)
                    raise TemporaryFailure("Fictional runner stopped at its deadline")
                if isinstance(step, Exception):
                    raise step
                return step

        self.scripted = Planner
        return self.start([edits(FONT)], budgets=budgets)

    THREE = (reads("web/site.css"), reads("web/notes.txt", queries=["Fictional"]),
             reads({"path": "web/background_a.txt", "start": 100, "lines": 40}))

    def test_a_deadline_on_the_fourth_planning_request_keeps_what_the_first_three_read(self):
        stopped = self.planning(*self.THREE, DEADLINE, PLANNED)
        self.assert_deadline(stopped)
        self.assertNotIn("Fictional order notes", self.engine.status_path(stopped["id"]).read_text())
        ready = self.go_on(stopped)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        calls = self.model.contexts("plan")
        self.assertEqual(len(calls), 5)  # The plan came from the first request after Continue.
        self.assertEqual(sorted(delivered(calls[-1])), ["web/background_a.txt", "web/notes.txt", "web/site.css"])
        self.assertEqual([row["start"] for page in calls[-1]["observations"] for row in page["reads"]
                          if row["path"] == "web/background_a.txt"], [100])
        self.assertEqual(calls[-1]["searches_already_made"], ["Fictional"])
        self.assertLessEqual(len(json.dumps(calls[-1])), len(json.dumps(calls[-2])))

    def test_reply_errors_and_provider_failures_keep_it_too(self):
        for steps in (({"wrong": 1}, {"wrong": 1}), (TemporaryFailure("Fictional failure"),) * 4):
            with self.subTest(steps=steps):
                self.doCleanups()
                self.setUp()
                stopped = self.planning(*self.THREE, *steps)
                self.assertEqual(stopped["status"], "blocked")
                self.model.script["plan"] = [PLANNED]
                self.assertEqual(self.go_on(stopped)["status"], "ready")
                self.assertIn("web/notes.txt", delivered(self.model.contexts("plan")[-1]))

    def test_on_a_moved_base_the_text_is_the_new_one(self):
        stopped = self.planning(*self.THREE, DEADLINE, PLANNED)
        self.advance("web/notes.txt", "Changed order notes.\n")
        ready = self.go_on(stopped)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        text = json.dumps(self.model.contexts("plan")[-1]["observations"])
        self.assertIn("Changed order notes", text)
        self.assertNotIn("Fictional order notes", text)

    def test_repeated_stops_do_not_grow_the_first_request(self):
        whole = [reads(f"web/background_{name}.txt") for name in "abcd"]
        state = self.planning(*whole, DEADLINE, DEADLINE, DEADLINE, PLANNED, budgets={"context_bytes": 100000})
        self.assert_deadline(state)
        sizes = []
        for _ in range(2):
            state = self.go_on(state)
            self.assert_deadline(state)
            sizes.append(len(json.dumps(self.model.contexts("plan")[-1]["observations"])))
        self.assertLess(max(sizes), 26000)  # At most a quarter of the context, every time.
        self.assertEqual(sizes[0], sizes[1])
        self.assertTrue(self.model.contexts("plan")[-1]["supplied_reads_left_out"])

    def test_an_answer_that_stopped_keeps_what_it_read(self):
        class Analyst(Steps):
            def complete(self, role, system, context):
                self.last_call = {"role": role, "category": "ok"}
                self.calls.append((role, json.loads(json.dumps(context))))
                if role != "analysis":
                    return {"guidance": []}
                if len(self.contexts("analysis")) == 1:
                    return reads("web/notes.txt")
                self.last_call.update(category="timeout", deadline_seconds=200)
                raise TemporaryFailure("Fictional runner stopped at its deadline")

        self.scripted = Analyst
        self.start([])  # Only builds the engine and the model: this script plans nothing.
        self.model.calls.clear()
        stopped = self.engine.analyze("What do the notes say?")
        self.assert_deadline(stopped)
        self.go_on(stopped)
        self.assertEqual(delivered(self.model.contexts("analysis")[2]), ["web/notes.txt"])


class Advice(unittest.TestCase):
    def test_a_named_models_own_deadline_is_not_said_to_be_in_the_connection(self):
        state = {"status": "blocked", "failure_category": "local_deadline", "deadline_recovery": {"reads": [], "times": 1}}
        self.assertIn("in the model connection", smaller_step(state))
        self.assertIn("in the model connection", smaller_step(dict(state, model_selection=dict(NAMED, mode="manual"))))
        own = smaller_step(dict(state, model_selection=dict(NAMED, mode="manual", timeout=50)))
        self.assertNotIn("in the model connection", own)
        self.assertIn("--new", own)
        self.assertIn("longer timeout", own)

    def test_a_private_adapters_changed_deadline_is_not_said_to_continue(self):
        state = {"status": "blocked", "failure_category": "local_deadline", "deadline_recovery": {"reads": [], "times": 1},
                 "runtime_identity": {"adapter": "subprocess"}}
        self.assertIn("in the model connection first", smaller_step(state))
        private = smaller_step(dict(state, runtime_identity={"adapter": "custom"}))
        self.assertNotIn("in the model connection first", private)
        self.assertIn("cannot be continued", private)
        self.assertIn("--new", private)


LOOK = reads("web/site.css")


class StagedBatches(Recovery):
    """A batch that was staged before the deadline stays staged once: neither lost nor applied twice."""
    BEFORE = (reads("web/site.css"), edits(MARGIN, more=True), reads("web/site.css"), DEADLINE)

    def test_continue_shows_the_staged_batch_and_finishes_it(self):
        stopped = self.start([*self.BEFORE, edits(FONT)])
        self.assert_deadline(stopped)
        self.assertEqual(self.engine.recovery_mode(stopped["id"]), "resume")
        ready = self.go_on(stopped)
        self.assertEqual((ready["status"], ready["id"]), ("ready", stopped["id"]), ready.get("error"))
        after = self.model.contexts("implement")[-1]
        self.assertIn("+.total { padding: 4px; }", after["candidate_diff"])
        self.assertIn("padding: 4px", after["observations"][-1]["reads"][0]["text"])  # Read from the staged candidate.
        self.assertEqual(self.candidate(ready), CSS.replace("14px", "16px") + ".total { padding: 4px; }\n")

    def test_the_same_insertion_is_never_applied_twice(self):
        stopped = self.start([*self.BEFORE, edits(MARGIN, FONT), edits(FONT)])
        ready = self.go_on(stopped)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertIn("already staged", self.model.contexts("implement")[-1]["response_error"])
        self.assertEqual(self.candidate(ready).count("padding: 4px"), 1)
        self.assertNotIn("staged_edits", ready)

    def test_a_refused_final_batch_does_not_open_the_way_for_a_second_insertion(self):
        unmatched = edits(dict(FONT, old="not in the file"))
        for stop in ((), (DEADLINE,)):
            with self.subTest(deadline=bool(stop)):
                state = self.start([reads("web/site.css"), edits(MARGIN, more=True), reads("web/site.css"), unmatched,
                                    *stop, reads("web/site.css"), edits(MARGIN, FONT), edits(FONT)], corrections=1)
                if stop:
                    self.assert_deadline(state)
                    state = self.go_on(state)
                self.assertEqual(state["status"], "ready", state.get("error"))
                self.assertIn("already staged", self.model.contexts("implement")[-1]["response_error"])
                self.assertEqual(self.candidate(state).count("padding: 4px"), 1)
                self.assertNotIn("staged_edits", state)


class MovedBase(Recovery):
    """The base branch advanced while an implementation with a staged batch was stopped at its deadline."""
    BEFORE = StagedBatches.BEFORE
    NOTES = ("web/notes.txt", "Fictional order notes, revised.\n")

    def assert_once(self, ready, stopped):
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertNotEqual((ready["id"], ready["base"]), (stopped["id"], stopped["base"]))
        self.assertEqual(self.candidate(ready).count("padding: 4px"), 1)
        self.assertEqual(self.candidate(ready).count("font-size: 16px"), 1)
        self.assertNotIn("staged_edits", ready)
        self.assertEqual(self.repo.head("main"), ready["base"])  # Accept is still the operator's.

    def after_the_stop(self):
        """The implementation requests sent after the first deadline."""
        return self.model.contexts("implement")[4:]

    def test_a_carried_insertion_is_shown_and_never_applied_twice(self):
        stopped = self.start([reads("web/notes.txt", "web/site.css"), *self.BEFORE[1:], LOOK, edits(MARGIN, FONT), edits(FONT)])
        self.assert_deadline(stopped)
        self.advance(*self.NOTES)
        self.assertEqual(self.engine.recovery_mode(stopped["id"]), "rebase")
        ready = self.go_on(stopped)
        self.assert_once(ready, stopped)
        first, _, last = self.after_the_stop()
        for context in (first, last):
            self.assertIn("+.total { padding: 4px; }", context["candidate_diff"])
        self.assertIn("already staged", last["response_error"])
        # Nothing read or approved on the earlier base is used on this one.
        self.assertEqual(delivered(first), ["web/site.css"])  # The planned file, read from the candidate as carried.
        self.assertNotIn("implementation_recovery", first)
        self.assertEqual(len(self.events(ready, "deadline_reads_dropped")), 1)
        self.assertEqual(self.events(ready, "deadline_reads_recovered"), [])
        dropped, = self.events(ready, "resume_invalidated")
        self.assertIn("approval", dropped["dropped"])
        self.assertIn("review", dropped["dropped"])
        self.assertEqual(self.repo.git("show", ready["commit"] + ":web/notes.txt").decode(), self.NOTES[1])
        self.assertEqual(len(self.model.contexts("review")), 1)
        self.assertIn("+.total { padding: 4px; }", json.dumps(self.model.contexts("review")[0]))

    def test_it_holds_after_a_provider_failure_too(self):
        failed = [TemporaryFailure("unavailable")] * 2
        stopped = self.start([*self.BEFORE[:3], *failed, LOOK, edits(MARGIN, FONT), edits(FONT)])
        self.assertEqual(stopped["failure_category"], "temporary_failure")
        self.advance(*self.NOTES)
        self.assert_once(self.go_on(stopped), stopped)

    def test_it_holds_when_the_base_moves_again(self):
        first = self.start([*self.BEFORE, LOOK, DEADLINE, LOOK, edits(MARGIN, FONT), edits(FONT)])
        self.advance(*self.NOTES)
        second = self.go_on(first)
        self.assert_deadline(second)
        self.advance("web/notes.txt", "Fictional order notes, revised again.\n")
        self.assert_once(self.go_on(second), second)

    def test_it_holds_when_the_carry_was_interrupted_after_it_was_recorded(self):
        stopped = self.start([*self.BEFORE, LOOK, edits(MARGIN, FONT), edits(FONT)])
        self.advance(*self.NOTES)
        note = Record.note

        def interrupted(record, stage, **detail):
            note(record, stage, **detail)
            if stage == "candidate_carried":
                raise KeyboardInterrupt

        with patch.object(Record, "note", interrupted):
            halted = self.go_on(stopped)
        self.assertEqual((halted["status"], halted.get("restoring")), ("interrupted", True))
        self.assert_once(self.go_on(halted), stopped)

    def test_a_change_elsewhere_in_the_same_file_keeps_the_guard(self):
        rows = [f".row{n} {{ color: black; }}\n" for n in range(24)]
        text = "".join([*rows[:12], *CSS.splitlines(True), *rows[12:]])
        self.advance("web/site.css", text)
        stopped = self.start([*self.BEFORE, LOOK, edits(MARGIN, FONT), edits(FONT)])
        self.assert_deadline(stopped)
        self.advance("web/site.css", text.replace(rows[0], ".row0 { color: gray; }\n"))
        ready = self.go_on(stopped)
        self.assert_once(ready, stopped)
        self.assertIn(".row0 { color: gray; }", self.candidate(ready))

    def test_a_batch_that_conflicts_is_not_carried_and_may_be_made_again(self):
        stopped = self.start([*self.BEFORE, LOOK, edits(MARGIN, FONT)])
        self.advance("web/site.css", CSS + ".footer { margin: 0; }\n")  # Next to the insertion: the patch does not apply.
        asked = self.go_on(stopped)
        self.assertEqual((asked["status"], asked["rebuild_review"]["files"]), ("needs_input", ["web/site.css"]), asked.get("error"))
        ready = self.engine.resume(asked["id"], "rebuild it")  # Asked before anything is made again.
        self.assertEqual(len(self.events(ready, "candidate_not_carried")), 1)
        self.assert_once(ready, stopped)
        self.assertIn(".footer { margin: 0; }", self.candidate(ready))
        context = self.after_the_stop()[0]
        self.assertEqual(context["candidate_diff"], "")
        self.assertNotIn("Earlier batch staged", json.dumps(context["feedback"]))  # It no longer is.
        self.assertIn("do not apply to the new base", context["feedback"]["rebased"])

    def test_a_conflict_with_the_same_insertion_on_the_new_base_does_not_double_it(self):
        stopped = self.start([*self.BEFORE, LOOK, edits(MARGIN, more=True), edits(FONT, more=True), LOOK,
                              edits(MARGIN), edits(dict(FONT, old="16px", new="16px; color: black"))])
        self.advance(*self.NOTES)
        self.advance("web/site.css", CSS + ".total { padding: 4px; }\n")  # Another author made the same insertion.
        asked = self.go_on(stopped)
        self.assertEqual((asked["status"], asked["rebuild_review"]["files"]), ("needs_input", ["web/site.css"]), asked.get("error"))
        ready = self.engine.resume(asked["id"], "rebuild it")  # Asked before anything is made again.
        self.assertEqual(len(self.events(ready, "candidate_not_carried")), 1)
        self.assert_once(ready, stopped)
        errors = [context.get("response_error", "") for context in self.model.contexts("implement")]
        self.assertEqual(sum("applied twice" in error for error in errors), 2)  # Also after a batch on the new base.


class OtherStops(Recovery):
    def test_each_cause_stops_under_its_own_category_and_only_a_deadline_is_recovered(self):
        outside = dict(FONT, path="../outside.css")
        cases = (
            ("local deadline", [DEADLINE], "local_deadline", 1),
            ("provider failure", [TemporaryFailure("unavailable")] * 2, "temporary_failure", 2),
            ("malformed reply", ['{"summary": oops}'] * 2, "malformed_json", 2),
            ("policy refusal", [edits(outside)], "policy", 1),
        )
        for name, steps, category, calls in cases:
            with self.subTest(name):
                stopped = self.start([reads("web/site.css"), *steps])
                self.assertEqual(stopped["status"], "blocked")
                self.assertEqual(len(self.model.contexts("implement")), 1 + calls)
                if category == "policy":  # An edit outside the plan is refused before it is written, then the budget ends.
                    self.assertEqual(stopped["feedback"]["category"], "policy")
                    self.assertNotEqual(stopped["failure_category"], "local_deadline")
                else:
                    self.assertEqual(stopped["failure_category"], category, stopped["error"])
                self.assertEqual("deadline_recovery" in stopped, name == "local deadline")

    def test_a_review_deadline_repeats_the_review_and_not_the_edits(self):
        stopped = self.start([reads("web/site.css"), edits(FONT)], review=[DEADLINE, PASS])
        self.assert_deadline(stopped)
        self.assertNotIn("deadline_recovery", stopped)
        ready = self.go_on(stopped)
        self.assertEqual((ready["status"], ready["id"]), ("ready", stopped["id"]), ready.get("error"))
        self.assertEqual((len(self.model.contexts("implement")), len(self.model.contexts("review"))), (2, 2))
        self.assertEqual(ready["attempts"][-1]["tree"], stopped["checkpoint"])


class BoundedGrowth(Recovery):
    def test_an_excerpt_read_again_is_sent_once(self):
        self.start([reads({"path": "web/background_a.txt", "lines": 20}),
                    reads({"path": "web/background_a.txt", "lines": 60}, "web/site.css"), edits(FONT)])
        _, first, second = self.model.contexts("implement")[-1]["observations"]  # The planned file comes first.
        self.assertEqual(first["reads"], [{"path": "web/background_a.txt", "start": 1, "total_lines": 240,
                                           "repeated": "This excerpt is in a later observation."}])
        self.assertEqual(second["reads"][0]["text"].count("Fictional background"), 60)

    def test_excerpts_dropped_for_space_are_named(self):
        names = [*(f"web/background_{name}.txt" for name in "abc"), "web/site.css"]
        self.start([*(reads({"path": name, "lines": 240}) for name in names[:3]), edits(FONT)], budgets={"context_bytes": 40000})
        last = self.model.contexts("implement")[-1]
        progress = last["inspection_progress"]
        self.assertGreater(progress["omitted_observations"], 0)
        self.assertEqual(sorted([row.split(":")[0] for row in progress["omitted_reads"]] + delivered(last)), names)
        self.assertNotIn("omitted_reads", self.model.contexts("implement")[0]["inspection_progress"])

    def test_one_dropped_part_of_a_file_is_named_until_it_is_read_again(self):
        path = "web/background_a.txt"
        first = {"path": path, "start": 1, "lines": 120}
        self.start([reads(first), reads({"path": "web/background_b.txt", "lines": 240}),
                    reads({"path": path, "start": 121, "lines": 119}), reads(dict(first, lines=130)), edits(FONT)],
                   budgets={"context_bytes": 36000})
        dropped, again = [context["inspection_progress"].get("omitted_reads", [])
                          for context in self.model.contexts("implement")[-2:]]
        self.assertEqual(dropped, [path + ":1-120"])
        self.assertNotIn(path + ":1-120", again)  # A wider excerpt holds it.

    def test_naming_dropped_excerpts_never_stops_a_request_that_fits(self):
        folder = self.root / "app" / "web" / "components"
        folder.mkdir()
        names = [f"web/components/fictional_order_summary_component_with_a_long_name_{n:02d}.txt" for n in range(48)]
        for name in names:
            (self.root / "app" / name).write_text("x" * 400 + "\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Add components")
        shortened = False
        for size in range(17000, 20000, 250):  # Across the sizes where the names alone would pass the limit.
            state = self.start([*(reads(*names[n:n + 8]) for n in range(0, 48, 8)), edits(FONT)], budgets={"context_bytes": size})
            self.assertEqual(state["status"], "ready", (size, state.get("error")))
            shortened |= any("omitted_reads_not_named" in context["inspection_progress"]
                             for context in self.model.contexts("implement"))
        self.assertTrue(shortened)


if __name__ == "__main__":
    unittest.main()
