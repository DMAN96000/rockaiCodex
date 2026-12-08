"""Independent named assertions alongside the existing synthetic board's literal registration."""
import os
import unittest
from unittest.mock import patch

from rockflow.core import load, save
from rockflow.verification import change_intent
from rockflow.dashboard.view import proof_copy
from test_regression_setup import CASES, Fixture, Model, SOURCE
from test_verification_workflow import HAS_STREAMLIT, ROOT, approval
from rockflow.workspace import RUNNER

NEW = "tests/test_status_result.py"
REQUEST = "The status filter is wrong for uppercase input."
STATUS = '''import unittest
from initiatives.status import status_view, PORTFOLIO

class MixedStatus(unittest.TestCase):
    def test_result(self):
        self.assertEqual(status_view(PORTFOLIO, "AT_RISK"), ["Billing migration", "Search relevance"])
'''
INCIDENTAL = STATUS.replace('status_view(PORTFOLIO, "AT_RISK"), ["Billing migration", "Search relevance"]',
                            'status_view(PORTFOLIO, "unknown"), []')
EDIT = '''import unittest
from initiatives.status import edit_title

class EditResult(unittest.TestCase):
    def test_result(self):
        self.assertEqual(len(edit_title([{"id": "row-1"}], "ROW-1")), 1)
'''


class NamedModel(Model):
    def __init__(self, named="", literal=False, status=True, editing=False, old=""):
        super().__init__()
        self.named, self.literal, self.status, self.editing, self.old = named, literal, status, editing, old

    def complete(self, role, system, ctx):
        result = super().complete(role, system, ctx)
        if role == "plan" and "paths" in result:
            result["paths"] = [SOURCE] + ([NEW] if self.named else []) + ([CASES] if self.literal else [])
        if role == "implement" and "edits" in result:
            editing, literal = result["edits"]
            result["edits"] = []
            if self.status:
                result["edits"].append(dict(path=SOURCE, old="item.status == status",
                                            new="item.status.casefold() == status.casefold()"))
            if self.editing:
                result["edits"].append(editing)
            if self.named:
                result["edits"].append(dict(path=NEW, old=self.old, new=self.named))
            if self.literal:
                result["edits"].append(literal)
        return result


class NamedRegistrationTests(Fixture):
    def setup_registration(self, *, owner="", second=False, legacy=False, existing=""):
        ready = self.approved()
        self.service.act(ready["id"], "accept", self.service.preview(ready)[1]["preview_id"])
        self.service.act(ready["id"], "activate", ready["commit"])
        config = load(self.entry["config"])
        config["write"].append(NEW)
        if owner:
            path = "tests/test_owner_result.py"
            (self.repo.root / path).write_text(owner)
            config["checks"][0]["protected_paths"].append(path)
        if existing:
            (self.repo.root / NEW).write_text(existing)
        if legacy:
            path = self.repo.root / ready["trigger"]["setup"]["module"]
            path.write_text("".join(line for line in path.read_text().splitlines(True)
                                    if not line.startswith("ASSERTION_SCOPE =")))
        if owner or existing or legacy:
            self.repo.git("add", ".")
            self.repo.git("commit", "-m", "Pin synthetic owner assertions")
        if second:
            config["checks"].append(dict(config["checks"][0], name="second"))
        save(self.entry["config"], config)

    def attempt(self, model, request):
        chat = self.ws.create_conversation(self.project)["id"]
        with patch("rockflow.conversation.load_model", return_value=model):
            run = self.ws.send(chat, request)
            return self.ws.send(chat, approval(run)) if run.get("test_review_tree") else run

    def assert_named(self, run):
        self.assertEqual(run["status"], "ready", run.get("error"))
        proof = run["proof_of_fix"]
        self.assertTrue(any("test_result" in label for label in proof["fail_to_pass"]))
        self.assertIn("status_view", proof_copy(run)[2])

    def test_unregistered_fix_needs_its_changed_status_test_to_fail_first(self):
        owner_path = "tests/test_owner_result.py"
        config = load(self.entry["config"])
        check = config["checks"][0]
        self.assertFalse(check.get("regression_cases"))
        check["protected_paths"].append(owner_path)
        config["write"].append(NEW)
        save(self.entry["config"], config)
        (self.repo.root / owner_path).write_text(EDIT)
        self.repo.git("add", owner_path)
        self.repo.git("commit", "-m", "Pin the owner's unrelated edit-count assertion")

        owner = "test_owner_result.EditResult.test_result"
        case = NEW + "::MixedStatus.test_result"
        for test, expected in ((INCIDENTAL, "blocked"), (STATUS, "ready")):
            with self.subTest(expected=expected):
                run = self.attempt(NamedModel(test, editing=True), REQUEST)
                name = check["name"]
                self.assertEqual(run["baseline_checks"][name]["unittest_outcomes"][owner]["status"], "FAIL")
                checks = run["attempts"][-1]["checks"]
                result, = [r for r in checks if r["name"] == name]
                self.assertEqual(result["unittest_outcomes"][owner]["status"], "ok")
                proof = run["proof_of_fix"]
                self.assertEqual(run["status"], expected, proof["fail_to_pass"])
                if expected == "blocked":
                    self.assertIn(case, proof["pass_on_both"])
                    self.assertEqual(proof["fail_to_pass"], [])
                else:
                    self.assertEqual(proof["fail_to_pass"], [case])

    def test_added_named_assertion(self):
        self.setup_registration()
        self.assert_named(self.attempt(NamedModel(STATUS), REQUEST))

    def test_changed_named_assertion_in_owner_permitted_optional_suite(self):
        self.setup_registration()
        optional = "specs/test_result.py"
        path = self.repo.root / optional
        path.parent.mkdir()
        path.write_text(INCIDENTAL)
        self.repo.git("add", optional)
        self.repo.git("commit", "-m", "Pin editable synthetic specification")
        config = load(self.entry["config"])
        check = config["checks"][0]
        # This synthetic owner explicitly protects the original suite by path, and
        # permits edits to a separate optional suite. Normal onboarding protects both.
        check["protect_baseline_tests"] = False
        config["write"].append(optional)
        config["checks"].append(dict(name="specs", kind="behavioral", always=False,
                                     argv=[*check["argv"][:-1], "specs"]))
        save(self.entry["config"], config)
        class Changed(NamedModel):
            def complete(self, role, system, ctx):
                result = super().complete(role, system, ctx)
                if "paths" in result:
                    result.update(paths=[SOURCE, optional], checks=["specs"])
                for edit in result.get("edits", []):
                    if edit["path"] == NEW:
                        edit["path"] = optional
                return result
        self.assert_named(self.attempt(Changed(STATUS, old=INCIDENTAL), REQUEST))

    def test_owner_protected_method_stays_protected(self):
        self.setup_registration(existing=INCIDENTAL)
        run = self.attempt(NamedModel(STATUS, old=INCIDENTAL), REQUEST)
        self.assertEqual(run["status"], "blocked")
        self.assertNotIn("approved_test_tree", run)

    def test_intent_respects_deliberate_duplicate_feature(self):
        for request in ("Add a button that creates a duplicate", "I want a feature that creates a duplicate",
                        "Build a button that creates a duplicate"):
            self.assertEqual(change_intent(request), "feature", request)
        self.assertEqual(change_intent("The status filter creates a duplicate"), "fix")

    def test_existing_owner_assertion(self):
        self.setup_registration(owner=STATUS)
        self.assert_named(self.attempt(NamedModel(), REQUEST))

    def test_passing_incidental_test_cannot_cover_status(self):
        self.setup_registration()
        run = self.attempt(NamedModel(INCIDENTAL, literal=True, editing=True), REQUEST)
        self.assertEqual(run["status"], "blocked", run.get("proof_of_fix"))
        self.assertIn("status", run["error"])

    def test_unrelated_failing_owner_and_second_check(self):
        self.setup_registration(owner=EDIT, second=True)
        run = self.attempt(NamedModel(literal=True, editing=True), REQUEST)
        self.assertEqual(run["status"], "blocked", run.get("proof_of_fix"))
        self.assertIn("status", run["error"])

    def test_plain_language_edit_only(self):
        self.setup_registration()
        run = self.attempt(NamedModel(literal=True, editing=True, status=False), REQUEST)
        self.assertEqual(run["status"], "blocked")
        self.assertIn("status", run["error"])

    def test_duplicate_wording_legacy(self):
        self.setup_registration(legacy=True)
        run = self.attempt(NamedModel(literal=True, editing=True, status=False),
                           "The status filter creates a duplicate instead of listing one matching status.")
        self.assertEqual(run["status"], "blocked", run.get("proof_of_fix"))

    def test_refactor_reports_changed_behavior(self):
        self.setup_registration()
        run = self.attempt(NamedModel(literal=True, editing=True, status=False),
                           "Refactor editing without changing behavior.")
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(proof_copy(run)[1], "orange")

    def test_feature_can_be_accepted_with_partial_coverage(self):
        self.setup_registration()
        run = self.attempt(NamedModel(literal=True, editing=True), "Add a new status display feature.")
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertIn("status_view", proof_copy(run)[2])
        self.assertIn("unverified", proof_copy(run)[2].lower())

    @unittest.skipUnless(HAS_STREAMLIT, "dashboard requires Streamlit")
    def test_partial_feature_in_accept_dialog(self):
        from streamlit.testing.v1 import AppTest
        self.setup_registration()
        with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}), patch(
                "rockflow.conversation.load_model", return_value=NamedModel(literal=True, editing=True)):
            at = AppTest.from_file(str(ROOT / "rockflow/dashboard/app.py"), default_timeout=60).run()
            at.button(key="project-tab-" + self.project).click().run()
            at.chat_input(key="composer").set_value("Add a new status display feature.").run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            approval_button, = [b for b in at.button if b.label == "Approve this candidate to run checks"]
            approval_button.click().run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            for prefix in ("review-", "accept-open-"):
                decision, = [b for b in at.button if (b.key or "").startswith(prefix)]
                decision.click().run()
            self.assertFalse(list(at.exception))
            proof, = [m.value for m in at.markdown if "**Proof**" in m.value and "**Tests**" in m.value]
            self.assertIn("Unverified", proof)
            self.assertIn("status_view", proof.replace(chr(92), ""))
            self.assertTrue(any((b.key or "").startswith("accept-confirm-") for b in at.button))

    def test_distinct_owner_and_literal_assertions_survive_together(self):
        self.setup_registration(owner=STATUS)
        run = self.attempt(NamedModel(literal=True, editing=True), "Fix status filtering and duplicate records when editing.")
        self.assert_named(run)
        operations = {r["operation"] for r in run["proof_of_fix"]["observed_operations"]}
        self.assertEqual(operations, {SOURCE + "::edit_title", SOURCE + "::status_view"})

    def test_edit_persistence_is_unverified_by_count_alone(self):
        self.setup_registration()
        run = self.attempt(NamedModel(literal=True, status=False, editing=True), "Fix editing a record that drops its new title.")
        self.assertEqual(run["status"], "blocked", run.get("proof_of_fix"))
        self.assertIn("beyond the returned count", run["error"])

    def test_computed_expected_value_does_not_establish_independent_named_scope(self):
        self.setup_registration()
        custom = STATUS.replace("class MixedStatus", 'def expected():\n    return ["Billing migration", "Search relevance"]\n\nclass MixedStatus')
        custom = custom.replace('PORTFOLIO, "AT_RISK"), ["Billing migration", "Search relevance"]',
                                'PORTFOLIO, "AT_RISK"), expected()')
        run = self.attempt(NamedModel(custom), REQUEST)
        self.assertEqual(run["status"], "blocked", run.get("proof_of_fix"))
        self.assertTrue(run["proof_of_fix"]["fail_to_pass"])
        self.assertIn("the requested operation", run["error"])
