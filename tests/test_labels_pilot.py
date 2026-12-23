"""talk --confirm-example, and the disposable labels.tidy pilot that uses it.

The question and the reply are deterministic: no model routes the request. Everything after them is the ordinary
pathway, with scripted replies from the fictional subprocess runner, real Git, real unittest runs and real approvals.
"""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from example import labels_pilot as pilot
from rockflow import subprocess_adapter
from rockflow.__main__ import main
from rockflow.conversation import Conversation, project
from rockflow.core import Result, load
from rockflow.git import GitRepo
from test_model_diagnostics import FIXTURES
from test_verification_workflow import approval

EXTRA = pilot.EXACT_REPLY + "\nAlso collapse inner spaces."
READ = {"inspect": {"reads": ["labels.py"]}}
REPLIES = {
    # A routing call would send the request elsewhere, so each run that goes on shows that none was made.
    "intake": {"question": "Which project do you mean?"},
    "plan": [READ, {"summary": "Strip, then lower", "steps": ["Strip the label before lowering it."],
                    "paths": ["labels.py", pilot.TEST], "checks": []}],
    "implement": [READ, {"summary": "Strip, then lower", "edits": [
        {"path": "labels.py", "old": "value.lower()", "new": "value.strip().lower()"},
        {"path": pilot.TEST, "old": "", "new": "import unittest\nimport labels\n\n\nclass Tidy(unittest.TestCase):\n"
         "    def test_fern(self):\n        self.assertEqual(labels.tidy(\" Fern \"), \"fern\")\n"}]}],
    "review": {"verdict": "pass", "summary": "The repair and its assertion were reviewed.", "findings": []},
}


class Pilot(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.scratch = self.root / "scratch"
        self.scratch.mkdir()
        (self.scratch / "earlier-notes.txt").write_text("Kept from an earlier pilot.\n")
        runner = self.root / "runner.py"
        shutil.copyfile(FIXTURES / "fake_runner.py", runner)
        (self.root / "runner.json").write_text(json.dumps({"mode": "scripted", "replies": REPLIES}))
        self.adapter = self.root / "adapter.json"
        self.adapter.write_text(json.dumps({
            "repo": "ignored", "checks": ["ignored"], "adapter": "rockflow.subprocess_adapter:SubprocessModel",
            "model_options": {"interpreter": sys.executable, "runner": str(runner), "config_path": str(self.root / "runner.json"),
                              "models": dict.fromkeys(("plan", "implement", "review", "weekly"), "fixture")}}))
        self.prepare()

    def call(self, function, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = function([str(item) for item in argv])
        return code, out.getvalue() + err.getvalue()

    def prepare(self, *extra):
        code, text = self.call(pilot.main, "prepare", "--workspace", self.scratch, "--adapter-config", self.adapter, *extra)
        self.assertEqual(code, 0, text)
        self.config, = (line.split("Config: ", 1)[1] for line in text.splitlines() if line.startswith("Config: "))
        self.config = Path(self.config)
        self.repo = GitRepo(self.config.parent / load(self.config)["repo"])
        return text

    def talk(self, scenario, *argv):
        return self.call(main, "--config", self.config, "--session", self.config.parent / "sessions" / scenario, "talk", *argv)

    def turn(self, scenario):
        return Conversation(self.config.parent / "sessions" / scenario).send(None, self.config)[1]

    def roles(self, run):
        path = project(self.config).status_path(run["id"]).parent / "events.jsonl"
        return [event["role"] for event in map(json.loads, path.read_text().splitlines()) if event["stage"] == "model_call"]

    def ask(self, scenario):
        base = self.repo.head("main")
        code, text = self.talk(scenario, "--new", "--confirm-example", pilot.REQUEST)
        turn = self.turn(scenario)
        self.assertEqual((code, turn["status"], turn["question_about"]), (2, "route_question", "example"), text)
        self.assertIn(pilot.EXACT_REPLY, turn["question"])
        self.assertNotIn("model_calls", turn)  # Nothing was asked of a model yet.
        return base


class ConfirmedExample(Pilot):
    def test_the_exact_assertion_keeps_the_example_and_every_gate(self):
        base = self.ask("exact")
        self.talk("exact", pilot.EXACT_REPLY)
        pending = self.turn("exact")
        self.assertEqual(pending["evidence_plan"]["requested_calls"], [pilot.EXAMPLE])
        self.assertEqual(self.roles(pending), ["plan", "plan", "implement", "implement"])  # No routing, no review yet.
        self.assertNotIn("proof_of_fix", pending)  # Nothing ran on the candidate before the approval.
        code, text = self.talk("exact", approval(pending).replace(pending["test_review_tree"], "0" * 40))
        self.assertEqual(code, 1, text)
        self.assertEqual(self.turn("exact")["status"], "needs_input")  # Another tree approves nothing.

        self.talk("exact", approval(pending))

        ready = self.turn("exact")
        self.assertEqual((ready["status"], ready["proof_of_fix"]["status"]), ("ready", "requested_examples_demonstrated"))
        self.assertEqual(self.roles(ready)[-1], "review")
        self.assertNotIn("acceptance", ready)
        self.assertEqual(self.repo.head("main"), base)  # Accept is still the operator's.
        code, text = self.call(pilot.main, "check", "exact", "--config", self.config)
        self.assertEqual(code, 0, text)

    def test_an_added_requirement_ends_the_examples_eligibility(self):
        base = self.ask("extra")
        self.talk("extra", EXTRA)
        run = self.turn("extra")
        self.assertEqual((run["status"], run["verification"]), ("blocked", "unverified_fix"), run.get("error"))
        self.assertIn("complete intended calls", run["error"])
        self.assertEqual(run["answers"][0]["answer"], EXTRA)
        self.assertNotIn("test_review_tree", run)
        self.assertNotIn("review", self.roles(run))
        self.assertEqual(self.repo.head("main"), base)
        code, text = self.call(pilot.main, "check", "extra", "--config", self.config)
        self.assertEqual(code, 0, text)
        code, text = self.call(pilot.main, "check", "exact", "--config", self.config)
        self.assertEqual(code, 1, text)  # A scenario that was not run is not reported as met.

    def test_a_reply_that_holds_the_work_starts_no_change(self):
        for index, reply in enumerate(("Do not implement yet.", "Stop, I changed my mind. Analysis only.")):
            with self.subTest(reply):
                self.ask(f"held{index}")
                self.talk(f"held{index}", reply)
                run = self.turn(f"held{index}")
                self.assertEqual(run.get("kind"), "analysis", run.get("error"))
                self.assertNotIn("implement", self.roles(run))
                self.assertFalse(run.get("attempts"))

    def test_an_ordinary_request_is_still_routed_by_the_model(self):
        self.talk("plain", "--new", pilot.REQUEST)
        turn = self.turn("plain")
        self.assertEqual((turn["status"], turn["question"]), ("route_question", "Which project do you mean?"))
        self.assertNotIn("confirm_example", turn)
        self.assertNotIn("question_about", turn)

    def test_it_is_refused_where_it_could_not_apply_and_nothing_is_recorded(self):
        for message in ("Fix labels.tidy.", pilot.REQUEST + " Also drop accents.", "Tidy the labels"):
            code, text = self.talk("refused", "--new", "--confirm-example", message)
            self.assertEqual(code, 1, text)
            self.assertIn("only of exact examples", text)
        self.assertFalse((self.config.parent / "sessions" / "refused" / "current.json").exists())
        self.ask("exact")
        code, text = self.talk("exact", "--confirm-example", pilot.REQUEST)
        self.assertEqual(code, 1, text)
        self.assertIn("--new", text)
        self.assertEqual(self.turn("exact")["answers"], [])


class Workspace(Pilot):
    def test_a_scratch_workspace_is_reused_and_nothing_else_in_it_is_touched(self):
        first, head = self.config, self.repo.head("main")
        self.ask("exact")
        self.prepare()
        self.assertEqual((self.config, self.repo.head("main")), (first, head))
        self.assertEqual(self.turn("exact")["status"], "route_question")  # Its sessions go on.
        self.assertEqual(sorted(path.name for path in self.scratch.iterdir()), ["earlier-notes.txt", "labels-pilot"])
        self.assertEqual((self.scratch / "earlier-notes.txt").read_text(), "Kept from an earlier pilot.\n")
        self.assertNotIn("ignored", self.config.read_text())  # Only the connection is taken from the adapter's file.

    def test_a_changed_project_is_left_alone_and_a_new_one_is_made(self):
        first = self.config
        (self.repo.root / "labels.py").write_text("def tidy(value):\n    return value\n")
        self.prepare()
        self.assertNotEqual(self.config, first)
        self.assertEqual((first.parent / "nursery" / "labels.py").read_text(), "def tidy(value):\n    return value\n")

    def test_a_deadline_stops_once_and_the_same_turn_continues_after_it_is_raised(self):
        self.prepare("--implement-deadline", "1")
        capture, given = subprocess_adapter.capture, []

        def stopped_at_one_second(argv, cwd, timeout, env, **kwargs):
            given.append(timeout)  # Reported as stopped without waiting for it.
            return Result(None, "", "Timed out", tuple(argv)) if timeout == 1 else capture(argv, cwd, timeout, env, **kwargs)

        with patch.object(subprocess_adapter, "capture", stopped_at_one_second):
            base = self.ask("deadline")
            self.talk("deadline", pilot.EXACT_REPLY)
            stopped = self.turn("deadline")
            self.assertEqual((stopped["status"], stopped["failure_category"]), ("blocked", "local_deadline"))
            self.assertEqual(given, [240, 240, 1])
            self.assertEqual(self.call(pilot.main, "check", "deadline", "--config", self.config)[0], 0)
            self.prepare()
            self.talk("deadline", "continue")
        pending = self.turn("deadline")
        self.assertIn("test_review_tree", pending, pending.get("error"))
        self.assertEqual(json.dumps(pending["plan"]), json.dumps(stopped["plan"]))
        self.assertNotIn("plan", self.roles(pending))
        self.assertEqual(self.repo.head("main"), base)

    def test_a_stage_deadline_is_not_guessed_for_a_private_adapter(self):
        self.adapter.write_text(json.dumps({"adapter": "private.module:Factory", "model_options": {}}))
        code, text = self.call(pilot.main, "prepare", "--workspace", self.scratch, "--adapter-config", self.adapter,
                               "--implement-deadline", "1")
        self.assertEqual(code, 1)
        self.assertIn("its own option", text)


if __name__ == "__main__":
    unittest.main()
