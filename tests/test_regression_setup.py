"""Native setup on a fictional tracker. All model replies are scripted; Git, discovery and acceptance are real."""
from dataclasses import replace
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rockflow.configure import settings_guard
from rockflow.core import LocalRunner, Stop, load, save
from rockflow.git import GitRepo
from rockflow.regression_setup import RegressionSetup
from rockflow.setup_examples import CASES
from rockflow.workspace import RUNNER, Workspace
from test_verification_workflow import HAS_STREAMLIT, ROOT
from workflow_apps import AppModel, INITIATIVES, METRICS, create


BEHAVIOR = "Editing an existing initiative keeps one record instead of creating a duplicate."
ANCHOR = "test_edits.EditTests.test_existing_key"
SOURCE = INITIATIVES["source"]
BODY = '''
def edit_title(rows, key):
    for row in rows:
        if row["id"] == key:
            row["title"] = "Revised"
            return rows
    return rows + [{"id": key, "title": "Revised"}]
'''
TEST = '''import unittest
from initiatives.status import edit_title

class EditTests(unittest.TestCase):
    def test_existing_key(self):
        self.assertEqual(len(edit_title([{"id": "row-1", "title": "Old"}], "row-1")), 1)
'''


class Model(AppModel):
    def complete(self, role, system, ctx):
        if "setup_assertions" in ctx:
            if ctx["request"] == "Adding the new key row-2 should leave two records.":
                return {"test": ANCHOR, "sample": {"input": "row-2", "expected": 2}}
            return {"test": ANCHOR} if ctx["request"] == BEHAVIOR or ctx["answers"] else {"question": "Which edit should keep one record?"}
        if role == "review":
            return {"verdict": "pass", "summary": "The named check counts records returned by the project edit.", "findings": []}
        if role == "intake":
            return {"action": "change", "target": INITIATIVES["id"]}
        if role in ("plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": [SOURCE, CASES]}}
        if role == "plan":
            return dict(summary="Compare record keys without case", steps=["Edit the key comparison and record the example."],
                        paths=[SOURCE, CASES], checks=[])
        if role == "implement":
            return dict(summary="Match the same key regardless of case", edits=[
                dict(path=SOURCE, old='row["id"] == key', new='row["id"].casefold() == key.casefold()'),
                dict(path=CASES, old="\n]", new=',\n  {"id":"uppercase","input":"ROW-1","expected":"1"}\n]')])
        return super().complete(role, system, ctx)


class Fixture(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.ws = Workspace(create(Path(directory.name) / "demo", harness=False))
        self.project = INITIATIVES["id"]
        self.entry = self.ws.project(self.project)
        self.repo = GitRepo(self.entry["repo"])
        app = self.repo.root / SOURCE
        app.write_text(app.read_text() + BODY)
        (self.repo.root / "tests/test_edits.py").write_text(TEST)
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Exercise editing an existing fictional record")
        self.base = self.repo.head("main")
        self.original = load(self.entry["config"])
        self.service = RegressionSetup(self.ws, self.project)
        model = patch("rockflow.conversation.load_model", return_value=Model())
        model.start()
        self.addCleanup(model.stop)

    def draft(self):
        state = self.service.prepare(BEHAVIOR)
        self.assertIn("test_review_tree", state, state.get("error"))
        return state

    def approved(self):
        draft = self.draft()
        state = self.service.act(draft["id"], "approve", draft["test_review_tree"])
        self.assertEqual(state["status"], "ready", state.get("error"))
        return state


class SetupTests(Fixture):
    def test_wrong_project_stale_revision_and_wrong_tree_never_dispatch(self):
        with patch.object(LocalRunner, "run", side_effect=AssertionError("unapproved execution")) as runner:
            state = self.draft()
            self.assertEqual(self.service.prepare(BEHAVIOR)["id"], state["id"])
            with self.assertRaisesRegex(Stop, "exact displayed"):
                self.service.act(state["id"], "approve", self.base)
            other = RegressionSetup(self.ws, METRICS["id"])
            with self.assertRaises(Stop):
                other.act(state["id"], "approve", state["test_review_tree"])
            self.repo.git("commit", "--allow-empty", "-m", "Move the synthetic revision")
            with self.assertRaisesRegex(Stop, "start revision"):
                self.service.act(state["id"], "approve", state["test_review_tree"])
            runner.assert_not_called()
            self.assertEqual(load(self.entry["config"]), self.original)

    def test_clarification_and_project_with_no_previous_check(self):
        save(self.entry["config"], dict(self.original, checks=[]))
        self.service = RegressionSetup(self.ws, self.project)
        pending = self.service.prepare("Change editing")
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.assertNotIn("test_review_tree", pending)
        draft = self.service.act(pending["id"], "answer", BEHAVIOR)
        verified = self.service.act(draft["id"], "approve", draft["test_review_tree"])
        self.assertEqual(verified["status"], "ready", verified.get("error"))
        self.assertEqual(load(self.entry["config"])["checks"], [])

    def test_incomplete_capture_and_skipped_or_missing_smoke_block(self):
        run = LocalRunner.run
        for fault in ("capture", "skip", "uncollected", "empty"):
            with self.subTest(fault=fault):
                state = self.draft()
                def altered(runner, check, cwd):
                    result = run(runner, check, cwd)
                    if fault == "empty":
                        return replace(result, output="Ran 0 tests in 0.000s\n\nOK\n")
                    if not (cwd / CASES).exists():
                        return result
                    if fault == "capture":
                        return replace(result, output_complete=False)
                    marker = "test_baseline_example"
                    lines = result.output.splitlines()
                    lines = [ln.replace(" ... ok", " ... skipped 'fixture'") if marker in ln else ln for ln in lines
                             if fault != "uncollected" or marker not in ln]
                    output = "\n".join(lines) + "\n"
                    if fault == "uncollected":
                        output = output.replace("Ran 4 tests", "Ran 3 tests")
                    return replace(result, output=output)
                with patch.object(LocalRunner, "run", altered):
                    blocked = self.service.act(state["id"], "approve", state["test_review_tree"])
                self.assertEqual(blocked["status"], "blocked", blocked.get("error"))
                self.assertNotIn("commit", blocked)
        self.assertEqual(self.repo.head("main"), self.base)
        self.assertEqual(load(self.entry["config"]), self.original)

    def test_failed_registration_is_retryable_after_separate_acceptance(self):
        ready = self.approved()
        key, commit = ready["id"], ready["commit"]
        with self.assertRaisesRegex(Stop, "exact accepted"):
            self.service.act(key, "activate", commit)
        phase, report = self.service.preview(ready)
        self.assertEqual(phase, "ready")
        self.service.act(key, "accept", report["preview_id"])
        self.assertEqual(self.repo.head("main"), commit)
        with patch("rockflow.regression_setup.write_json", side_effect=OSError("simulated write interruption")):
            with self.assertRaises(OSError):
                self.service.act(key, "activate", commit)
        with settings_guard([self.entry["config"]], required=True):
            with self.assertRaisesRegex(Stop, "settings are being updated"):
                self.service.act(key, "activate", commit)
        self.assertEqual(self.service.preview(ready)[0], "accepted")
        self.assertEqual(load(self.entry["config"]), self.original)
        self.service.act(key, "activate", commit)
        self.service.act(key, "activate", commit)
        self.assertEqual(self.service.preview(ready)[0], "active")
        registered = load(self.entry["config"])
        self.assertEqual(registered["checks"][0]["argv"], self.original["checks"][0]["argv"])
        self.assertEqual(registered["write"], [*self.original["write"], CASES])
        self.assertTrue(set(self.original["checks"][0]["protected_paths"]) <= set(registered["checks"][0]["protected_paths"]))

    def test_reuses_matching_tracked_harness_without_creating_a_second_commit(self):
        ready = self.approved()
        self.service.act(ready["id"], "accept", self.service.preview(ready)[1]["preview_id"])
        # A fresh registration identity for the same synthetic checkout has only the original check settings.
        config = self.entry["config"]
        other = self.ws.home / "other-registration.json"
        raw = dict(self.original, repo=str(self.repo.root), storage=str(self.ws.home / "other-runs"))
        save(other, raw)
        save(self.ws.home / "projects.json", {"projects": [{"id": "other", "config": str(other)}]})
        service = RegressionSetup(self.ws, "other")
        draft = service.prepare(BEHAVIOR)
        self.assertEqual(draft["plan"]["paths"], [], draft.get("error"))
        second = service.act(draft["id"], "approve", draft["test_review_tree"])
        self.assertEqual(second["status"], "ready", second.get("error"))
        self.assertEqual(second["commit"], ready["commit"])
        service.act(second["id"], "activate", second["commit"])
        self.assertEqual(service.preview(second)[0], "active")
        self.assertEqual(load(config), self.original)

    def test_unsupported_seam_and_file_collision_never_run(self):
        original_source = (self.repo.root / SOURCE).read_text()
        (self.repo.root / SOURCE).write_text(original_source.replace('for row in rows:', 'for row in sorted(rows):'))
        self.repo.git("add", SOURCE)
        self.repo.git("commit", "-m", "Use a different ordinary project operation")
        with patch.object(LocalRunner, "run") as runner:
            result = self.service.prepare(BEHAVIOR)
            self.assertIn("no supported assertion", result["error"])
            runner.assert_not_called()
        (self.repo.root / SOURCE).write_text(original_source)
        (self.repo.root / CASES).write_text("[]")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Keep an independently tracked JSON file")
        with patch.object(LocalRunner, "run") as runner:
            result = self.service.prepare(BEHAVIOR)
            self.assertIn("will not be overwritten", result["error"])
            runner.assert_not_called()

    def test_edited_draft_does_not_run_and_can_be_replaced(self):
        draft = self.draft()
        key, tree = draft["id"], draft["test_review_tree"]
        checkout = Path(draft["checkout"])
        (checkout / CASES).write_text("[]")
        self.repo.git("add", CASES, cwd=checkout)
        with patch.object(LocalRunner, "run") as runner:
            with self.assertRaisesRegex(Stop, "candidate changed"):
                self.service.act(key, "approve", tree)
            self.service.act(key, "restart", tree)
            fresh = self.draft()
            self.assertNotEqual(fresh["id"], key)
            with self.assertRaisesRegex(Stop, "superseded"):
                self.service.act(key, "approve", tree)
            runner.assert_not_called()

    def test_requested_new_literal_example_uses_the_original_project_operation(self):
        draft = self.service.prepare("Adding the new key row-2 should leave two records.")
        self.assertEqual(draft["sample"], {"input": "row-2", "expected": "2"})
        self.assertIn('self.assertEqual(len(edit_title', draft["assertion"])
        ready = self.service.act(draft["id"], "approve", draft["test_review_tree"])
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(self.repo.head("main"), self.base)

    def test_shared_registration_cannot_be_activated_for_another_project(self):
        ready = self.approved()
        self.service.act(ready["id"], "accept", self.service.preview(ready)[1]["preview_id"])
        index = self.ws.home / "projects.json"
        registry = load(index)
        registry["projects"].append({"id": "shared-copy", "config": str(self.entry["config"])})
        save(index, registry)
        with self.assertRaisesRegex(Stop, "belonging only to this project"):
            self.service.act(ready["id"], "activate", ready["commit"])
        self.assertEqual(load(self.entry["config"]), self.original)

    def test_target_ref_stays_locked_during_activation(self):
        from rockflow.configure import write_json
        ready = self.approved()
        key, commit = ready["id"], ready["commit"]
        self.service.act(key, "accept", self.service.preview(ready)[1]["preview_id"])
        def save_under_lock(*args, **kwargs):
            with self.assertRaisesRegex(Stop, "cannot lock ref"):
                self.repo.git("update-ref", "refs/heads/main", self.base, commit)
            return write_json(*args, **kwargs)
        with patch("rockflow.regression_setup.write_json", side_effect=save_under_lock):
            self.service.act(key, "activate", commit)
        self.assertEqual(self.repo.head("main"), commit)
        self.assertEqual(self.service.preview(ready)[0], "active")

    def test_config_change_invalidates_pending_approval(self):
        state = self.draft()
        save(self.entry["config"], dict(self.original, corrections=0))
        with self.assertRaisesRegex(Stop, "settings changed"):
            self.service.act(state["id"], "approve", state["test_review_tree"])


@unittest.skipUnless(HAS_STREAMLIT, "dashboard requires Streamlit")
class SetupDashboardTests(Fixture):
    def make_app(self, AppTest):
        return AppTest.from_file(str(ROOT / "rockflow/dashboard/app.py"), default_timeout=60)

    def test_setup_then_real_source_repair_from_dashboard(self):
        from streamlit.testing.v1 import AppTest
        with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}):
            at = self.make_app(AppTest).run()
            def click(label):
                button, = [b for b in at.button if b.label == label]
                button.click().run()
                self.assertFalse(list(at.exception))
            at.button(key="all-project-" + self.project).click().run()
            at.session_state["regression-setup-" + self.project] = True  # What a stop's button does (test_verification_workflow).
            at.run()
            at.text_input(key="regression-setup-" + self.project + "-behavior").set_value(BEHAVIOR).run()
            click("Prepare setup proposal")
            pending = self.service.current()
            self.assertIn("test_review_tree", pending, pending.get("error"))
            self.assertEqual(pending["attempts"], [])
            self.assertFalse((self.repo.root / CASES).exists())
            click("Approve this setup candidate to run checks")
            ready = self.service.current()
            self.assertEqual(ready["status"], "ready", ready.get("error"))
            before = ready["baseline_checks"]["regression"]
            after = ready["attempts"][0]["checks"][0]
            self.assertEqual((before["tests_run"], after["tests_run"]), (3, 4))
            self.assertEqual((before["tree"], before["unittest_outcomes"][ANCHOR]["status"]), (self.base, "ok"))
            self.assertEqual((after["tree"], after["unittest_outcomes"][ready["trigger"]["setup"]["method"]]["status"]),
                             (pending["test_review_tree"], "ok"))
            self.assertEqual(self.repo.head("main"), self.base)
            click("Accept verified setup files")
            self.assertEqual(self.repo.head("main"), ready["commit"])
            # The page is opened again before the registration is activated: the way back is there.
            at = self.make_app(AppTest).run()
            at.button(key="all-project-" + self.project).click().run()
            click("Finish regression setup")
            self.assertEqual(load(self.entry["config"]), self.original)
            click("Activate reviewed registration")
            self.assertIn("Registration active", at.success[0].value)
            self.assertFalse([b for b in at.button if b.label == "Finish regression setup"])
            # A receipt cannot report active on a checkout carrying an ordinary Git lock.
            lock_path = self.repo.root / ".git/index.lock"
            lock_path.write_bytes(b"synthetic Git owner")
            at.run()
            self.assertFalse(any("Registration active" in row.value for row in at.success))
            self.assertTrue(any("repository owner" in row.value for row in at.error))
            self.assertEqual(lock_path.read_bytes(), b"synthetic Git owner")
            lock_path.unlink()
            at.run()
            click("Close setup")
            at.chat_input(key="composer").set_value("Fix editing an existing key with different letter case creating a duplicate.").run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            click("Approve this candidate to run checks")
            self.assertTrue(RUNNER.wait(60))
            at.run()
            repair = self.ws.view(at.session_state["conversation"])["turns"][-1]["run"]
            self.assertEqual(repair["status"], "ready", repair.get("error"))
            review, = [b for b in at.button if (b.key or "").startswith("review-")]
            review.click().run()
            decision, = [b for b in at.button if (b.key or "").startswith("accept-open-")]
            decision.click().run()
            self.assertTrue(any(b.key and b.key.startswith("accept-confirm") for b in at.button))
            dialog_proof, = [row.value for row in at.markdown if "**Proof**" in row.value and "**Tests**" in row.value]
            self.assertIn("whether edits persisted are unverified", dialog_proof)
            self.assertEqual(repair["proof_of_fix"]["status"], "example_demonstrated")
            self.assertIn("whether edits persisted are unverified", repair["proof_of_fix"]["reason"])
            pair, = repair["attempts"][-1]["proof"]["comparisons"]
            self.assertEqual((pair["baseline_with_tests"]["tests_run"], pair["candidate"]["tests_run"]), (5, 5))
            self.assertEqual((pair["baseline_with_tests"]["code"], pair["candidate"]["code"]), (1, 0))
            self.assertEqual(next(iter(pair["cases"].values())), {"baseline": "FAIL", "candidate": "ok"})
            self.assertEqual(self.repo.head("main"), ready["commit"])


class NotebookSetupTests(SetupDashboardTests):
    def make_app(self, AppTest):
        notebook = json.loads((ROOT / "rockflow_dashboard.ipynb").read_text())
        return AppTest.from_string("".join(notebook["cells"][0]["source"]), default_timeout=60)
