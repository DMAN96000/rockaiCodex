"""A supported legacy project registration, exercised through the public dashboard and real Git."""
from dataclasses import replace
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rockflow.core import LocalRunner, Stop, load, save
from rockflow.git import GitRepo
from rockflow.regression_setup import RegressionSetup
from rockflow.workspace import RUNNER, Workspace
from clean_chats import without_offers
from test_verification_workflow import HAS_STREAMLIT, ROOT
from workflow_apps import AppModel, INITIATIVES as APP, create


NEW = APP["cases"]
OLD = "tests/" + NEW
MODULE = APP["harness"]


class Model(AppModel):
    def complete(self, role, system, ctx):
        if role == "review" and ctx.get("preserved_methods"):
            return dict(verdict="pass", findings=[], summary="Only the input location changed.")
        reply = super().complete(role, system, ctx)
        for item in reply.get("edits", []):
            if item["path"] == NEW and item["old"] == "[]":
                item.update(old="\n]", new=",\n  " + json.dumps(APP["example"]) + "\n]")
        return reply


class RepairFixture(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.ws = Workspace(create(Path(directory.name) / "demo", harness=True))
        self.entry = self.ws.project(APP["id"])
        self.repo = GitRepo(self.entry["repo"])
        self.repo.git("mv", NEW, OLD)
        rows = [APP["passing_example"], dict(id="unknown_status", input="paused", expected="")]
        self.data = (json.dumps(rows, indent=2) + "\n").encode()
        (self.repo.root / OLD).write_bytes(self.data)
        self.reader = f'Path(__file__).with_name("{NEW}")'
        self.source = APP["harness_source"].replace(f'Path("{NEW}")', self.reader)
        (self.repo.root / MODULE).write_text(self.source)
        self.commit()
        self.base = self.repo.head("main")
        self.raw = load(self.entry["config"])
        self.raw["checks"][0]["regression_cases"] = OLD
        self.raw["checks"][0]["protected_paths"].append(OLD)
        self.raw["read"] = [APP["source"], "tests/*"]
        self.raw["write"] = [APP["source"], OLD]
        save(self.entry["config"], self.raw)
        self.service = RegressionSetup(self.ws, APP["id"])
        model = patch("rockflow.conversation.load_model", return_value=Model(targets_cases=False))
        model.start()
        self.addCleanup(model.stop)

    def commit(self):
        self.repo.git("add", "--all")
        self.repo.git("commit", "-m", "Pin fictional tracker fixtures")

    def ready(self):
        state = self.service.prepare_repair()
        self.assertEqual(state["status"], "needs_input", state.get("error"))
        result = self.service.act(state["id"], "approve", state["test_review_tree"])
        self.assertEqual(result["status"], "ready", result.get("error"))
        return result


class RepairTests(RepairFixture):
    def test_preserves_blobs_and_old_registration_can_resume_after_acceptance(self):
        ready = self.ready()
        key, commit = ready["id"], ready["commit"]
        self.assertEqual(set(ready["files_modified"]), {OLD, NEW, MODULE})
        self.assertEqual(self.repo.git("show", commit + ":" + NEW), self.data)
        self.assertEqual(self.repo.git("show", commit + ":" + MODULE).decode(),
                         self.source.replace(self.reader, f"(Path(__file__).resolve().parents[1] / {NEW!r})"))
        self.assertNotIn(OLD, self.repo.entries(commit))
        self.assertEqual(self.repo.head("main"), self.base)
        self.service.act(key, "accept", self.service.preview(ready)[1]["preview_id"])
        with patch("rockflow.regression_setup.write_json", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                self.service.act(key, "activate", commit)
        self.assertEqual(load(self.entry["config"]), self.raw)
        self.service = RegressionSetup(self.ws, APP["id"])
        with patch.object(LocalRunner, "run") as runner:
            self.assertEqual(self.service.prepare_repair()["id"], key)
            self.assertEqual(self.service.preview(ready)[0], "accepted")
            self.service.act(key, "activate", commit)
            self.service.act(key, "activate", commit)
            self.assertEqual(self.service.prepare_repair()["id"], key)
            runner.assert_not_called()
        cfg = load(self.entry["config"])
        self.assertEqual(cfg["checks"][0], dict(self.raw["checks"][0], regression_cases=NEW))
        self.assertEqual(cfg["read"], [*self.raw["read"], NEW])
        self.assertEqual(cfg["write"], [APP["source"], NEW])
        self.assertTrue(self.ws.evidence_setup(self.entry)["ready"])

    def test_untracked_missing_empty_and_collision_stop_before_runner(self):
        path = self.repo.root / OLD
        path.unlink()
        self.commit()
        with patch.object(LocalRunner, "run") as runner:
            for present in (False, True):
                if present:
                    path.write_bytes(self.data)
                with self.assertRaisesRegex(Stop, "regular tracked"):
                    self.service.prepare_repair()
            path.write_text("[]\n")
            self.commit()
            with self.assertRaisesRegex(Stop, "empty"):
                self.service.prepare_repair()
            path.write_bytes(self.data)
            (self.repo.root / NEW).write_text("independent data\n")
            self.commit()
            with self.assertRaisesRegex(Stop, "already exists"):
                self.service.prepare_repair()
            runner.assert_not_called()

    def test_changed_revision_and_local_edit_refuse_old_approval(self):
        with patch.object(LocalRunner, "run") as runner:
            state = self.service.prepare_repair()
            self.assertEqual(self.service.prepare_repair()["id"], state["id"])
            (self.repo.root / OLD).write_text("[]")
            blocked = self.service.act(state["id"], "approve", state["test_review_tree"])
            self.assertIn("local changes", blocked["error"])
            (self.repo.root / OLD).write_bytes(self.data)
            draft = self.service.prepare_repair()
            self.repo.git("commit", "--allow-empty", "-m", "Advance fixture")
            with self.assertRaisesRegex(Stop, "start revision"):
                self.service.act(draft["id"], "approve", draft["test_review_tree"])
            runner.assert_not_called()

    def test_one_literal_constant_is_supported_and_ambiguous_readers_stop(self):
        reader = f"Path(__file__).resolve().parent / '{NEW}'"
        source = self.source.replace("def example(row):", "EXAMPLES = " + reader + "\n\ndef example(row):")
        path = self.repo.root / MODULE
        path.write_text(source.replace(self.reader, "EXAMPLES"))
        self.commit()
        verified = self.ready()
        changed = self.repo.git("show", verified["commit"] + ":" + MODULE).decode()
        self.assertIn(f"EXAMPLES = (Path(__file__).resolve().parents[1] / {NEW!r})", changed)
        self.assertIn("json.loads(EXAMPLES.read_text())", changed)
        path.write_text(self.source + "\nOTHER = " + self.reader + "\n")
        self.commit()
        with patch.object(LocalRunner, "run") as runner:
            with self.assertRaisesRegex(Stop, "unambiguous"):
                self.service.prepare_repair()
            runner.assert_not_called()

    def test_old_registration_after_target_advances_is_not_activated(self):
        ready = self.ready()
        self.service.act(ready["id"], "accept", self.service.preview(ready)[1]["preview_id"])
        self.repo.git("commit", "--allow-empty", "-m", "New project revision")
        with self.assertRaisesRegex(Stop, "exact accepted"):
            self.service.act(ready["id"], "activate", ready["commit"])
        self.assertEqual(self.service.preview(ready)[0], "stale")
        with self.assertRaisesRegex(Stop, "regular tracked"):
            self.service.prepare_repair()
        self.assertEqual(load(self.entry["config"]), self.raw)

    def test_incomplete_candidate_evidence_blocks(self):
        draft = self.service.prepare_repair()
        real = LocalRunner.run
        def incomplete(runner, check, cwd):
            result = real(runner, check, cwd)
            return replace(result, output_complete=False) if (cwd / NEW).exists() else result
        with patch.object(LocalRunner, "run", incomplete):
            result = self.service.act(draft["id"], "approve", draft["test_review_tree"])
        self.assertEqual(result["status"], "blocked")
        self.assertNotIn("commit", result)
        self.assertEqual(self.repo.head("main"), self.base)

    def test_missing_named_case_blocks_even_with_clean_suite_exit(self):
        source = self.source.replace('setattr(', 'if row["id"] == "unknown_status":\n        continue\n    setattr(')
        (self.repo.root / MODULE).write_text(source)
        self.commit()
        draft = self.service.prepare_repair()
        result = self.service.act(draft["id"], "approve", draft["test_review_tree"])
        self.assertEqual(result["status"], "blocked")
        self.assertIn("unknown_status", result["error"])
        self.assertNotIn("commit", result)


@unittest.skipUnless(HAS_STREAMLIT, "dashboard requires Streamlit")
class RepairDashboardTests(RepairFixture):
    def make_app(self, AppTest):
        return AppTest.from_file(str(ROOT / "rockflow/dashboard/app.py"), default_timeout=60)

    @staticmethod
    def displayed_registration(at):
        cards = (json.loads(element.value) for element in at.json)
        registration, = [card for card in cards if isinstance(card, dict) and "check" in card]
        return registration

    def test_omitted_read_displays_the_default_and_stays_omitted_after_activation(self):
        from streamlit.testing.v1 import AppTest
        del self.raw["read"]
        save(self.entry["config"], self.raw)
        with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}):
            at = self.make_app(AppTest).run()
            at.button(key="all-project-" + APP["id"]).click().run()

            def click(label):
                button, = [b for b in at.button if b.label == label]
                button.click().run()
                self.assertFalse(list(at.exception))

            at.session_state["regression-setup-" + APP["id"]] = True  # What a stop's button does (see the next test).
            at.run()
            click("Prepare repair proposal")
            registration = self.displayed_registration(at)
            self.assertEqual(registration["read"], ["*"])
            self.assertEqual(registration["write"], [APP["source"], NEW])
            click("Approve this setup candidate to run checks")
            click("Accept verified setup files")
            self.assertEqual(load(self.entry["config"]), self.raw)
            click("Activate reviewed registration")
            self.assertTrue(any("Registration active" in msg.value for msg in at.success))
        expected = dict(self.raw, checks=[dict(self.raw["checks"][0], regression_cases=NEW)],
                        write=[APP["source"], NEW])
        self.assertEqual(load(self.entry["config"]), expected)
        self.assertEqual(list(self.ws.engine(APP["id"]).cfg.read), ["*"])

    def test_analysis_then_repair_then_proven_fix(self):
        without_offers(self)
        from streamlit.testing.v1 import AppTest
        with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}):
            at = self.make_app(AppTest).run()
            def click(label):
                button, = [b for b in at.button if b.label == label]
                button.click().run()
                self.assertFalse(list(at.exception))
            def send(message):
                at.chat_input(key="composer").set_value(message).run()
                self.assertTrue(RUNNER.wait(60))
                at.run()
                return self.ws.view(at.session_state["conversation"])["turns"][-1]["run"]
            at.button(key="all-project-" + APP["id"]).click().run()
            self.assertFalse(list(at.warning))
            self.assertNotIn("Repair regression setup", [b.label for b in at.button])  # Until a stop names it.
            self.assertEqual(send(APP["question"])["status"], "analyzed")
            at.button(key="new-conversation").click().run()
            unverified = send(APP["request"])
            self.assertEqual(unverified["status"], "blocked", unverified.get("error"))
            self.assertIn("Repair regression setup", unverified["error"])
            self.assertFalse(any(b.label == "Approve this candidate to run checks" for b in at.button))
            click("Repair regression setup")
            click("Prepare repair proposal")
            draft = self.service.current()
            self.assertEqual(self.displayed_registration(at)["read"], [*self.raw["read"], NEW])
            self.assertEqual(draft["attempts"], [])
            self.assertFalse((self.repo.root / NEW).exists())
            click("Approve this setup candidate to run checks")
            ready = self.service.current()
            self.assertEqual(ready["status"], "ready", ready.get("error"))
            before = ready["baseline_checks"]["regression"]
            after = ready["attempts"][0]["checks"][0]
            self.assertEqual((before["tree"], after["tree"]), (self.base, draft["test_review_tree"]))
            self.assertEqual((before["tests_run"], after["tests_run"]), (4, 4))
            expected = {APP["passing_example"]["id"]: "ok", "unknown_status": "ok"}
            self.assertEqual((before["literal_outcomes"], after["literal_outcomes"]), (expected, expected))
            self.assertEqual(self.repo.head("main"), self.base)
            click("Accept verified setup files")
            self.assertEqual(load(self.entry["config"]), self.raw)
            click("Activate reviewed registration")
            click("Close setup")
            # Configuration changes bind future requests to a new conversation.
            at.button(key="new-conversation").click().run()
            pending = send(APP["request"])
            self.assertEqual(pending["status"], "needs_input", pending.get("error"))
            click("Approve this candidate to run checks")
            self.assertTrue(RUNNER.wait(60))
            at.run()
            fix = self.ws.view(at.session_state["conversation"])["turns"][-1]["run"]
            self.assertEqual(fix["status"], "ready", fix.get("error"))
            pair, = fix["attempts"][-1]["proof"]["comparisons"]
            self.assertEqual((pair["baseline_with_tests"]["code"], pair["candidate"]["code"]), (1, 0))
            self.assertEqual(self.repo.head("main"), ready["commit"])


class NotebookRepairTests(RepairDashboardTests):
    def make_app(self, AppTest):
        notebook = json.loads((ROOT / "rockflow_dashboard.ipynb").read_text())
        return AppTest.from_string("".join(notebook["cells"][0]["source"]), default_timeout=60)
