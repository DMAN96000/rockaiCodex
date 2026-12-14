"""A requested change to behavior that a protected test pins, in a disposable fictional project.

nursery/labels.py formats a plant label: format_label("fern") returns "Fern". The project's mandatory unittest
check protects tests/test_labels.py, whose one direct assertion expects "Fern". The operator asks for "FERN".

Model replies are scripted. Git, the project's unittest runs on the local runner, approvals and acceptance are
real and stay inside the temporary directory.
"""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from example.dashboard.fixture import MODELS
from rockflow.core import save
from rockflow.git import GitRepo
from rockflow.onboarding import regression_check
from rockflow.workspace import Workspace
from test_verification_workflow import approval


REQUEST = 'labels.format_label("fern") should return "FERN".'
SOURCE = "labels.py"
PROTECTED = "tests/test_labels.py"
ADDED = "tests/test_requested_label.py"
BEFORE = "def format_label(text):\n    return text.capitalize()\n"
AFTER = BEFORE.replace("text.capitalize()", "text.upper()")
OLD_ASSERTION = '        self.assertEqual(labels.format_label("fern"), "Fern")\n'
NEW_ASSERTION = OLD_ASSERTION.replace('"Fern"', '"FERN"')
EXPECTATIONS = "import unittest\nimport labels\n\n\nclass Labels(unittest.TestCase):\n    def test_fern(self):\n" + OLD_ASSERTION
REQUESTED = EXPECTATIONS.replace("class Labels", "class Requested").replace(OLD_ASSERTION, NEW_ASSERTION)


class Model:
    """A scripted implementer. `edits` is the candidate it stages after reading the source and the protected test."""
    label = "scripted label change"

    def __init__(self, edits):
        self.edits = edits
        self.implement_calls = 0
        self.reviewed = []

    def for_model(self, entry):
        return self

    def complete(self, role, system, ctx):
        if role == "intake":
            return {"action": "change", "target": "nursery"}
        if role in ("plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": [SOURCE, PROTECTED]}}
        if role == "plan":
            return dict(summary="Return the label in capitals", steps=["Change the label format and its expectation."],
                        paths=[edit["path"] for edit in self.edits], checks=[])
        if role == "implement":
            self.implement_calls += 1
            return dict(summary="Return the label in capitals", edits=[dict(edit) for edit in self.edits])
        if role == "review":
            self.reviewed.append(ctx["proof_of_fix"])
            return dict(verdict="pass", findings=[], summary="The label change matches the request.")
        raise AssertionError(role)


SOURCE_EDIT = dict(path=SOURCE, old=BEFORE, new=AFTER)
EXPECTATION_EDIT = dict(path=PROTECTED, old=OLD_ASSERTION, new=NEW_ASSERTION)
ADDED_TEST = dict(path=ADDED, old="", new=REQUESTED)


class LabelProject(unittest.TestCase):
    corrections = 0

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        project = root / "nursery"
        (project / "tests").mkdir(parents=True)
        (project / SOURCE).write_text(BEFORE)
        (project / PROTECTED).write_text(EXPECTATIONS)
        self.repo = GitRepo(project)
        self.repo.init("main")
        self.repo.git("config", "user.name", "Fictional nursery author")
        self.repo.git("config", "user.email", "nursery@example.invalid")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Pin a fictional label format")
        self.base = self.repo.head("main")
        check = regression_check(sys.executable, "unittest", [SOURCE, PROTECTED], [PROTECTED])
        self.config = root / "nursery.json"
        save(self.config, {"repo": "nursery", "storage": "runs", "base": "main", "read": ["*"],
                           "write": [SOURCE, "tests/*.py"], "corrections": self.corrections,
                           "adapter": "workflow_apps:AppModel", "checks": [check]})
        self.ws = Workspace(root / "home")
        save(self.ws.home / "projects.json", {"projects": [dict(id="nursery", name="nursery", config=str(self.config))]})
        save(self.ws.home / "models.json", MODELS)
        self.chat = self.ws.create_conversation("nursery")["id"]

    def use(self, *edits):
        self.model = Model(list(edits))
        patcher = patch("rockflow.conversation.load_model", return_value=self.model)
        patcher.start()
        self.addCleanup(patcher.stop)
        return self.model

    def assert_target_unchanged(self):
        self.assertEqual(self.repo.head("main"), self.base)
        self.assertEqual(self.repo.git("status", "--porcelain", "--untracked-files=all"), b"")
        self.assertEqual((self.repo.root / PROTECTED).read_text(), EXPECTATIONS)


class ReproducedBlocker(LabelProject):
    """What happens at the piloted revision when the request contradicts a protected expectation.

    The original suite passes on the original revision, the request names the new value, and every candidate a
    model can stage ends blocked: editing the pinned expectation is refused outright, and leaving it in place
    cannot pass the mandatory suite. Nothing offers the operator the one decision that would resolve it.
    """

    def test_a_new_assertion_beside_the_protected_one_cannot_pass(self):
        """The supported route for a stated call adds a direct assertion. The pinned one still expects "Fern"."""
        self.use(SOURCE_EDIT, ADDED_TEST)
        pending = self.ws.send(self.chat, REQUEST)
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        run = self.ws.send(self.chat, approval(pending))
        # The original suite passed on the original revision: the protected assertion is not a stale failure.
        original = run["baseline_checks"]["regression"]
        self.assertEqual((original["tree"], original["code"]), (self.base, 0))
        self.assertEqual(original["unittest_outcomes"]["test_labels.Labels.test_fern"]["status"], "ok")
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"), run.get("error"))
        self.assertIn("no longer pass: test_labels.Labels.test_fern", run["error"])
        self.assertFalse(self.ws.acceptance("nursery", run["id"])["eligible"])
        self.assert_target_unchanged()

    def test_a_source_only_candidate_stops_without_a_decision_to_make(self):
        self.use(SOURCE_EDIT)
        run = self.ws.send(self.chat, REQUEST)
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"), run.get("error"))
        self.assertIn('Missing: labels.format_label("fern") → "FERN"', run["error"])
        self.assertNotIn("test_review_tree", run)
        self.assert_target_unchanged()

    def test_editing_the_protected_expectation_is_refused_before_any_candidate(self):
        """The one edit that would satisfy the request. The plan is refused, so nothing is staged or shown."""
        model = self.use(SOURCE_EDIT, EXPECTATION_EDIT)
        run = self.ws.send(self.chat, REQUEST)
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "policy"), run.get("error"))
        self.assertIn("Existing regression files are protected by check policy", run["error"])
        self.assertEqual((model.implement_calls, run["attempts"]), (0, []))
        self.assertNotIn("question", run)
        self.assert_target_unchanged()

    @unittest.expectedFailure
    def test_the_requested_expectation_edit_is_offered_for_approval(self):
        """Wanted: the exact edit is shown and waits for the operator. Today it is refused as a protected file."""
        self.use(SOURCE_EDIT, EXPECTATION_EDIT)
        pending = self.ws.send(self.chat, REQUEST)
        self.assert_target_unchanged()
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        edit = pending["protected_expectation_review"]["edit"]
        self.assertEqual((edit["path"], edit["test"], edit["old"], edit["new"]),
                         (PROTECTED, "Labels.test_fern", "Fern", "FERN"))


if __name__ == "__main__":
    unittest.main()
