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
from rockflow.core import LocalRunner, Result, Settings, Stop, TemporaryFailure
from rockflow.engine import Engine
from rockflow.model import CodexModel, load_model
from rockflow.subprocess_adapter import SubprocessModel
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
                      Settings.parse({"repo": "app", "storage": "runs", "base": "main", "write": ["*"], "checks": [],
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
        record = {"policy": old.policy, "recovery_policy": old.earlier_recovery_policy}
        self.assertNotEqual(old.recovery_policy, old.earlier_recovery_policy)
        self.assertTrue(new.matches_policy(record))


if __name__ == "__main__":
    unittest.main()
