"""A requested change to behavior that a protected test pins, in a disposable fictional project.

nursery/labels.py formats a plant label: format_label("fern") returns "Fern". The project's mandatory unittest
check protects tests/test_labels.py, whose direct assertion expects "Fern". The operator asks for "FERN". The one
edit that can satisfy the request changes that expected literal, and it needs the operator's approval of that
exact edit before anything runs.

Model replies are scripted. Git, the project's unittest runs on the local runner, approvals and acceptance are
real and stay inside the temporary directory.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from example.dashboard.fixture import MODELS
from rockflow import protected_expectations
from rockflow.core import Settings, Stop, load, save
from rockflow.engine import Engine
from rockflow.git import GitRepo
from rockflow.onboarding import regression_check
from rockflow.workspace import RUNNER, Workspace, task_status
from clean_chats import without_offers
from test_verification_workflow import HAS_STREAMLIT, ROOT, approval


REQUEST = 'labels.format_label("fern") should return "FERN".'
SOURCE = "labels.py"
PROTECTED = "tests/test_labels.py"
OTHER_PROTECTED = "tests/test_tags.py"
HARNESS = "tests/support.py"
ADDED = "tests/test_requested_label.py"
BEFORE = "def format_label(text):\n    return text.capitalize()\n\n\ndef format_tag(text):\n    return text.lower()\n"
AFTER = BEFORE.replace("text.capitalize()", "text.upper()")
OLD_ASSERTION = '        self.assertEqual(labels.format_label("fern"), "Fern")\n'
NEW_ASSERTION = OLD_ASSERTION.replace('"Fern"', '"FERN"')
BLANK = '    def test_blank(self):\n        self.assertEqual(labels.format_label(""), "")\n'
EXPECTATIONS = ("import unittest\nimport labels\n\n\nclass Labels(unittest.TestCase):\n    def test_fern(self):\n"
                + OLD_ASSERTION + "\n" + BLANK)
TAGS = ("import unittest\nimport labels\n\n\nclass Tags(unittest.TestCase):\n    def test_moss(self):\n"
        '        self.assertEqual(labels.format_tag("MOSS"), "moss")\n')
SUPPORT = "PLANTS = ('fern', 'moss')\n"
REQUESTED = ("import unittest\nimport labels\n\n\nclass Requested(unittest.TestCase):\n    def test_fern(self):\n"
             + NEW_ASSERTION)
EDIT = dict(path=PROTECTED, test="Labels.test_fern", label=PROTECTED + "::Labels.test_fern", line=7,
            operation="labels.format_label", input="fern", old="Fern", new="FERN")


class Model:
    """A scripted implementer. `edits` is the candidate it stages after reading the source and the protected test.

    `rounds` scripts corrections instead: one list of edits for each implementation call, the last one repeating.
    """
    label = "scripted label change"

    def __init__(self, edits, verdict="pass", rounds=None):
        self.rounds, self.verdict = rounds or [edits], verdict
        self.implement_calls = 0
        self.contexts = {}
        self.feedback = []
        self.reviewed = []

    def for_model(self, entry):
        return self

    def complete(self, role, system, ctx):
        if role == "intake":
            return {"action": "change", "target": "nursery"}
        if role in ("plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": [SOURCE, PROTECTED]}}
        self.contexts[role] = ctx
        if role == "plan":
            return dict(summary="Return the label in capitals", steps=["Change the label format and its expectation."],
                        paths=sorted({edit["path"] for edits in self.rounds for edit in edits}), checks=[])
        if role == "implement":
            edits = self.rounds[min(self.implement_calls, len(self.rounds) - 1)]
            self.implement_calls += 1
            self.feedback.append(ctx.get("feedback"))
            return dict(summary="Return the label in capitals", edits=[dict(edit) for edit in edits])
        if role == "review":
            self.reviewed.append(ctx)
            if self.verdict == "pass":
                return dict(verdict="pass", findings=[], summary="The label change matches the request.")
            return dict(verdict="block", summary="The label change is incomplete.", findings=[dict(
                path=SOURCE, issue="Every label is now capitalised, not only the requested one.")])
        raise AssertionError(role)


SOURCE_EDIT = dict(path=SOURCE, old=BEFORE, new=AFTER)
EXPECTATION_EDIT = dict(path=PROTECTED, old=OLD_ASSERTION, new=NEW_ASSERTION)
ADDED_TEST = dict(path=ADDED, old="", new=REQUESTED)


class LabelProject(unittest.TestCase):
    corrections = 0
    expectations = EXPECTATIONS
    extra_files = {}
    extra_checks = ()

    def setUp(self):
        without_offers(self)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        project = root / "nursery"
        (project / "tests").mkdir(parents=True)
        files = {SOURCE: BEFORE, PROTECTED: self.expectations, OTHER_PROTECTED: TAGS, HARNESS: SUPPORT, **self.extra_files}
        for name, content in files.items():
            (project / name).parent.mkdir(parents=True, exist_ok=True)
            (project / name).write_text(content)
        self.repo = GitRepo(project)
        self.repo.init("main")
        self.repo.git("config", "user.name", "Fictional nursery author")
        self.repo.git("config", "user.email", "nursery@example.invalid")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Pin a fictional label format")
        self.base = self.repo.head("main")
        check = regression_check(sys.executable, "unittest", sorted(files), [PROTECTED, OTHER_PROTECTED])
        self.config = root / "nursery.json"
        save(self.config, {"repo": "nursery", "storage": "runs", "base": "main", "ask_about_tests": False, "read": ["*"],
                           "write": [SOURCE, "tests/*.py"], "corrections": self.corrections,
                           "adapter": "workflow_apps:AppModel", "checks": [check, *self.extra_checks]})
        self.ws = Workspace(root / "home")
        save(self.ws.home / "projects.json", {"projects": [dict(id="nursery", name="nursery", config=str(self.config))]})
        save(self.ws.home / "models.json", MODELS)
        self.chat = self.ws.create_conversation("nursery")["id"]

    def use(self, *edits, verdict="pass", rounds=None):
        self.model = Model(list(edits), verdict, rounds)
        patcher = patch("rockflow.conversation.load_model", return_value=self.model)
        patcher.start()
        self.addCleanup(patcher.stop)
        return self.model

    def offered(self, *edits, **options):
        """The run waiting for the operator's decision on the staged expectation edit."""
        self.use(*(edits or (SOURCE_EDIT, EXPECTATION_EDIT)), **options)
        pending = self.ws.send(self.chat, REQUEST)
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        return pending

    def approve(self, pending):
        return self.ws.send(self.chat, protected_expectations.reply(pending["protected_expectation_review"]))

    def changed(self, revision):
        return sorted(self.repo.git("diff", "--name-only", self.base, revision).decode().split())

    def assert_nothing_ran(self, run):
        """No check ran on the candidate, nothing was reviewed, and nothing is offered for acceptance."""
        self.assertFalse(any("checks" in attempt for attempt in run["attempts"]), run["attempts"])
        # A waiting run has no attempt to look at, so the events decide: only the original revision was ever run.
        events = (Path(run["checkout"]).parent / "events.jsonl").read_text().splitlines()
        started = {event["tree"] for event in map(json.loads, events) if event["stage"] == "check_start"}
        self.assertEqual(started - {run["base"]}, set())
        self.assertEqual(self.model.reviewed, [])
        self.assertNotIn("commit", run)
        self.assertFalse(self.ws.acceptance("nursery", run["id"])["eligible"])

    def assert_target_unchanged(self):
        self.assertEqual(self.repo.head("main"), self.base)
        self.assertEqual(self.repo.git("status", "--porcelain", "--untracked-files=all"), b"")
        self.assertEqual((self.repo.root / PROTECTED).read_text(), self.expectations)
        self.assertEqual((self.repo.root / SOURCE).read_text(), BEFORE)


class WithoutTheEdit(LabelProject):
    """A candidate that leaves the pinned expectation in place cannot pass, and that is known before anything runs."""

    def stopped(self, *edits):
        self.use(*edits)
        run = self.ws.send(self.chat, REQUEST)
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "protected_edit"), run.get("error"))
        blocker = run["blocker"]
        self.assertEqual((blocker["kind"], blocker["code"], blocker["edit"]), ("protected_edit", "edit_not_staged", EDIT))
        # What conflicts, where, with both values, and what the operator can do about it.
        for shown in ('labels.format_label("fern") to return "FERN"', 'a protected test pins "Fern"',
                      PROTECTED + " line 7 (Labels.test_fern)", "nothing was run on it", "Continue asks the implementer"):
            self.assertIn(shown, run["error"])
        self.assertNotIn("test_review_tree", run)
        self.assertNotIn("question", run)
        self.assert_nothing_ran(run)
        self.assert_target_unchanged()
        return run

    def test_a_new_assertion_beside_the_protected_one_is_not_sent_for_approval(self):
        """It used to be approved and run, and then failed on the pinned assertion every time."""
        self.stopped(SOURCE_EDIT, ADDED_TEST)

    def test_a_source_only_candidate_stops_with_the_edit_it_needs(self):
        self.stopped(SOURCE_EDIT)


class DecisionsAreNotRetried(LabelProject):
    """With corrections to spend: a blocker that needs the operator is shown once, not sent back to the implementer."""
    corrections = 2

    def test_a_staged_edit_waits_for_approval_after_one_implementation(self):
        pending = self.offered()
        self.assertEqual((self.model.implement_calls, len(pending["attempts"])), (1, 0))
        self.assertIn(protected_expectations.reply(pending["protected_expectation_review"]), pending["question"])
        self.assertEqual(pending["protected_expectation_review"]["edit"], EDIT)
        self.assert_nothing_ran(pending)

    def test_an_unsupported_edit_is_explained_and_kept_blocked(self):
        weaker = dict(path=PROTECTED, old=OLD_ASSERTION, new='        self.assertTrue(labels.format_label("fern"))\n')
        self.use(SOURCE_EDIT, weaker)
        run = self.ws.send(self.chat, REQUEST)
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "protected_edit"), run.get("error"))
        self.assertEqual(self.model.implement_calls, 1)
        blocker = run["blocker"]
        self.assertEqual((blocker["code"], blocker["edit"]), ("unsupported_edit", EDIT))
        self.assertIn("more of tests/test_labels.py than the expected value on line 7", blocker["reason"])
        self.assertIn("Only the expected value of that one assertion may change", blocker["action"])
        # The candidate is kept exactly as staged, for the operator to read, correct or abandon.
        tree = self.repo.git("write-tree", cwd=Path(run["checkout"])).decode().strip()
        self.assertEqual((tree, run["attempts"][-1]["tree"]), (run["checkpoint"], run["checkpoint"]))
        self.assertIn("assertTrue", self.ws.diff("nursery", run["id"]))
        status = task_status(self.ws.view(self.chat)["turns"][-1])
        self.assertEqual((status["key"], status["blocker"], status["continuable"]), ("stopped", blocker, True))
        self.assertIn(blocker["reason"], status["detail"])
        self.assert_nothing_ran(run)
        self.assert_target_unchanged()

    def test_a_candidate_without_the_edit_gets_one_correction_and_can_stage_it(self):
        """A fixable failure keeps its bounded correction: told which literal to change, the implementer stages it."""
        self.use(rounds=[[SOURCE_EDIT], [EXPECTATION_EDIT]])
        pending = self.ws.send(self.chat, REQUEST)
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.assertEqual(self.model.implement_calls, 2)
        self.assertEqual(self.model.feedback[1]["protected_expectation"]["edit"], EDIT)
        self.assertEqual(pending["protected_expectation_review"]["edit"], EDIT)
        self.assert_nothing_ran(pending)
        run = self.approve(pending)
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(self.model.implement_calls, 2)
        self.assert_target_unchanged()

    def test_a_candidate_that_never_stages_the_edit_stops_after_that_one_correction(self):
        """Asked for the one edit, the implementer adds nothing, or sends its first edits again. Either ends it."""
        for name, rounds, calls in (("nothing more", [[SOURCE_EDIT, ADDED_TEST], []], 2),
                                    ("the same edits again", [[SOURCE_EDIT, ADDED_TEST]], 2)):
            with self.subTest(name):
                self.chat = self.ws.create_conversation("nursery")["id"]
                self.use(rounds=rounds)
                run = self.ws.send(self.chat, REQUEST)
                self.assertEqual((run["status"], run["failure_category"]), ("blocked", "protected_edit"), run.get("error"))
                self.assertEqual(run["blocker"]["code"], "edit_not_staged")
                self.assertEqual(self.model.implement_calls, calls)  # Not three.
                self.assertEqual(self.model.feedback[1]["protected_expectation"]["edit"], EDIT)
                self.assert_nothing_ran(run)
                self.assert_target_unchanged()


class UnchangedFailures(LabelProject):
    """A request no protected test pins. The first candidate breaks another label, so the mandatory suite fails."""
    corrections = 5
    REQUEST = 'labels.format_label("ivy") should return "IVY".'
    IVY = REQUESTED.replace("fern", "ivy").replace("FERN", "IVY")
    TEST = dict(path=ADDED, old="", new=IVY)
    NARROW = dict(path=SOURCE, old="    return text.upper()\n",
                  new='    return text.capitalize().replace("Ivy", "IVY")\n')

    def failed(self, rounds):
        self.use(rounds=rounds)
        pending = self.ws.send(self.chat, self.REQUEST)
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.assertNotIn("protected_expectation_review", pending)
        return self.ws.send(self.chat, approval(pending))

    def checked(self, run):
        return [attempt["tree"] for attempt in run["attempts"] if "checks" in attempt]

    def test_a_correction_that_changes_nothing_ends_the_run(self):
        run = self.failed([[SOURCE_EDIT, self.TEST], []])
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "unchanged_failure"), run.get("error"))
        self.assertEqual(self.model.implement_calls, 2)  # Not six.
        self.assertEqual(len(self.checked(run)), 1)  # The failing suite was not run again on the same tree.
        blocker = run["blocker"]
        self.assertEqual((blocker["kind"], blocker["code"]), ("unchanged_failure", "repeated"))
        for shown in ("the correction left the candidate identical to the one that already failed", run["checkpoint"][:12],
                      "The last checked candidate did not pass: regression"):
            self.assertIn(shown, run["error"])
        self.assertIn("failed_checks", self.model.feedback[1])
        self.assertFalse(self.ws.acceptance("nursery", run["id"])["eligible"])
        self.assert_target_unchanged()

    def test_the_same_refused_edits_twice_end_the_run(self):
        """Sent again, the first edits no longer apply. Told why once, the implementer sends them a third time."""
        run = self.failed([[SOURCE_EDIT, self.TEST]])
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "unchanged_failure"), run.get("error"))
        self.assertEqual(self.model.implement_calls, 3)  # The first candidate, one explained refusal, one repeat.
        self.assertEqual(len(self.checked(run)), 1)
        self.assertIn("repeated edits that were already refused", run["error"])
        self.assertIn("edit_error", self.model.feedback[2])
        self.assert_target_unchanged()

    def test_a_correction_that_fixes_the_failure_is_still_allowed(self):
        run = self.failed([[SOURCE_EDIT, self.TEST], [self.NARROW]])
        # A different candidate: it needs its own approval, then passes.
        self.assertEqual(run["status"], "needs_input", run.get("error"))
        self.assertEqual(self.model.implement_calls, 2)
        run = self.ws.send(self.chat, approval(run))
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual((self.model.implement_calls, len(self.checked(run))), (2, 2))
        self.assertEqual(run["proof_of_fix"]["status"], "requested_examples_demonstrated")
        self.assert_target_unchanged()


class Approval(LabelProject):
    """The exact edit is shown and waits. Only approval of that edit, on that candidate, lets anything run."""

    def test_the_exact_edit_is_shown_and_nothing_runs_before_approval(self):
        pending = self.offered()
        review = pending["protected_expectation_review"]
        self.assertEqual(review["edit"], EDIT)
        self.assertEqual((review["run"], review["base"], review["tree"], review["check_names"]),
                         (pending["id"], self.base, pending["test_review_tree"], ["regression"]))
        # The question names the location, both values and the reply that approves this edit and nothing else.
        for shown in (PROTECTED + " line 7", "Labels.test_fern", '"Fern"', '"FERN"', "Candidate checks have not run",
                      protected_expectations.reply(review)):
            self.assertIn(shown, pending["question"])
        self.assertNotIn("Run reviewed tests", pending["question"])
        # Which value is the old one and which the new is stated, not only that both appear.
        self.assertIn('is expected to return "Fern"; the candidate expects "FERN"', pending["question"])
        self.assertEqual(protected_expectations.describe(dict(EDIT, old="A", new="B")).split(" is expected to return ")[1],
                         '"A"; the candidate expects "B"')
        # The full candidate diff is what was reviewed: the source change and the expectation change, nothing else.
        diff = self.ws.diff("nursery", pending["id"])
        for line in ("-    return text.capitalize()", "+    return text.upper()", "-" + OLD_ASSERTION.rstrip("\n"),
                     "+" + NEW_ASSERTION.rstrip("\n")):
            self.assertIn(line, diff)
        self.assertEqual(self.changed(pending["test_review_tree"]), [SOURCE, PROTECTED])
        status = task_status(self.ws.view(self.chat)["turns"][-1])
        self.assertEqual((status["key"], status.get("approval"), status.get("protected_expectation")),
                         ("needs_answer", True, True))
        self.assert_nothing_ran(pending)
        self.assert_target_unchanged()

    def test_the_model_is_told_which_literal_it_may_change(self):
        self.offered()
        told = self.model.contexts["implement"]["requested_call_examples"]
        self.assertEqual(told["pinned_expectation"], EDIT)
        self.assertIn("change only that expected string literal", told["instructions"])

    def test_approval_to_run_tests_does_not_approve_the_edit(self):
        pending = self.offered()
        review = pending["protected_expectation_review"]
        elsewhere = dict(review, digest="0" * 64)
        for reply in (approval(pending), "yes", "Approve protected expectation", protected_expectations.reply(elsewhere),
                      protected_expectations.reply(review) + " "):
            with self.subTest(reply=reply), self.assertRaises(Stop) as stopped:
                self.ws.send(self.chat, reply)
            self.assertIn("waiting for approval of that exact edit", str(stopped.exception))
        waiting = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertEqual((waiting["status"], waiting["protected_expectation_review"]), ("needs_input", review))
        self.assertNotIn("approved_expectation", waiting)
        self.assert_nothing_ran(waiting)
        self.assert_target_unchanged()

    def test_an_approval_does_not_cover_a_candidate_that_changed_since(self):
        pending = self.offered()
        (Path(pending["checkout"]) / SOURCE).write_text(AFTER + "\n\ndef extra():\n    return 1\n")
        self.repo.git("add", SOURCE, cwd=Path(pending["checkout"]))
        with self.assertRaises(Stop) as stopped:
            self.approve(pending)
        self.assertIn("The candidate changed since the test review", str(stopped.exception))
        waiting = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertNotIn("approved_expectation", waiting)
        self.assert_nothing_ran(waiting)
        self.assert_target_unchanged()

    def test_an_approval_does_not_cover_changed_check_configuration(self):
        pending = self.offered()
        config = load(self.config)
        config["checks"][0]["timeout"] = 77
        save(self.config, config)
        try:
            run = self.approve(pending)
        except Stop:
            run = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertNotEqual(run["status"], "ready")
        self.assertNotIn("approved_expectation", run)
        self.assert_nothing_ran(run)
        self.assert_target_unchanged()

    def test_a_new_base_needs_its_own_approval(self):
        first = self.offered()
        (self.repo.root / "notes.txt").write_text("An unrelated fictional note.\n")
        self.repo.git("add", "notes.txt")
        self.repo.git("commit", "-m", "Add an unrelated note")
        self.base = self.repo.head("main")
        self.chat = self.ws.create_conversation("nursery")["id"]
        second = self.offered()
        old, new = first["protected_expectation_review"], second["protected_expectation_review"]
        self.assertEqual(old["edit"], new["edit"])
        self.assertNotEqual((old["base"], old["digest"]), (new["base"], new["digest"]))
        with self.assertRaises(Stop):
            self.ws.send(self.chat, protected_expectations.reply(old))
        self.assert_nothing_ran(self.ws.view(self.chat)["turns"][-1]["run"])
        self.assert_target_unchanged()

    def test_the_digest_binds_project_base_candidate_checks_and_edit(self):
        review = self.offered()["protected_expectation_review"]
        names = ("run", "project", "base", "tree", "checks")

        def digest(**changed):
            fields = dict({name: review[name] for name in names}, names=review["check_names"], edit=review["edit"])
            fields.update(changed)
            return protected_expectations.grant(**fields)["digest"]

        self.assertEqual(digest(), review["digest"])
        for change in ([{name: "another"} for name in names] + [dict(names=["regression", "lint"])]
                       + [dict(edit=dict(EDIT, **{field: "another"})) for field in protected_expectations.EDIT_FIELDS]):
            with self.subTest(change=change):
                self.assertNotEqual(digest(**change), review["digest"])


class ApprovedChange(LabelProject):
    """After approval: the original suite, the revised assertion on both revisions, review, then Accept."""

    def test_the_revised_assertion_fails_on_the_original_and_passes_on_the_candidate(self):
        pending = self.offered()
        run = self.approve(pending)
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(run["candidate_tree"], pending["test_review_tree"])
        proof = run["proof_of_fix"]
        record = proof["protected_expectation"]
        self.assertEqual((proof["status"], proof["fail_to_pass"]), ("requested_examples_demonstrated", [EDIT["label"]]))
        self.assertEqual((record["edit"], record["approval"]), (EDIT, pending["protected_expectation_review"]["digest"]))
        # The original suite, untouched, passes on the original revision with the pinned assertion passing.
        original = run["baseline_checks"]["regression"]
        self.assertEqual((original["tree"], original["code"]), (self.base, 0))
        self.assertEqual(record["original_suite"], dict(check="regression", tree=self.base, checks={"regression": 0},
                                                        test="test_labels.Labels.test_fern", status="ok"))
        # The same revised assertion, run on the original source, failed because the call returned the old value.
        revised = record["revised_assertion"]
        self.assertEqual((revised["expected"], revised["original_returned"], revised["candidate_returned"]),
                         ("FERN", "Fern", "FERN"))
        self.assertEqual(revised["candidate_tree"], run["candidate_tree"])
        self.assertNotIn(revised["original_tree"], (run["candidate_tree"], self.base))
        self.assertEqual(self.repo.git("cat-file", "blob", revised["original_tree"] + ":" + SOURCE).decode(), BEFORE)
        self.assertIn(NEW_ASSERTION, self.repo.git("cat-file", "blob", revised["original_tree"] + ":" + PROTECTED).decode())
        case = proof["runs"][0]["cases"][EDIT["label"]]
        self.assertEqual((case["baseline"], case["candidate"]), ("FAIL", "ok"))
        # The configured suite ran whole on the candidate, and the independent review saw the approved edit.
        result, = run["attempts"][-1]["checks"]
        self.assertEqual((result["name"], result["code"]), ("regression", 0))
        self.assertEqual({name: row["status"] for name, row in result["unittest_outcomes"].items()},
                         {"test_labels.Labels.test_blank": "ok", "test_labels.Labels.test_fern": "ok",
                          "test_tags.Tags.test_moss": "ok"})
        review, = self.model.reviewed
        self.assertEqual({k: review["approved_expectation_change"][k] for k in EDIT}, EDIT)
        self.assertEqual(run["attempts"][-1]["review"]["verdict"], "pass")
        self.assert_target_unchanged()

    def test_accept_applies_the_implementation_and_the_expectation_together(self):
        run = self.approve(self.offered())
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assert_target_unchanged()
        acceptance = self.ws.acceptance("nursery", run["id"], include_diff=True)
        self.assertTrue(acceptance["eligible"], acceptance)
        # One commit on the reviewed base carries both changes: a fast-forward brings both or neither.
        self.assertEqual(self.repo.git("rev-list", "--parents", "-n", "1", run["commit"]).decode().split(),
                         [run["commit"], self.base])
        self.assertEqual(self.changed(run["commit"]), [SOURCE, PROTECTED])
        self.ws.accept("nursery", run["id"], run["commit"], preview_id=acceptance["preview_id"])
        self.assertEqual(self.ws.acceptance("nursery", run["id"])["state"], "accepted")
        self.assertEqual(self.repo.head("main"), run["commit"])
        self.assertEqual((self.repo.root / SOURCE).read_text(), AFTER)
        self.assertEqual((self.repo.root / PROTECTED).read_text(), EXPECTATIONS.replace(OLD_ASSERTION, NEW_ASSERTION))
        self.assertEqual(self.repo.git("status", "--porcelain", "--untracked-files=all"), b"")

    def test_accept_refuses_a_target_that_moved_or_is_not_clean(self):
        run = self.approve(self.offered())
        (self.repo.root / SOURCE).write_text(BEFORE + "# local work\n")
        dirty = self.ws.acceptance("nursery", run["id"])
        self.assertFalse(dirty["eligible"], dirty)
        self.repo.git("checkout", "--", SOURCE)
        (self.repo.root / "notes.txt").write_text("An unrelated fictional note.\n")
        self.repo.git("add", "notes.txt")
        self.repo.git("commit", "-m", "Add an unrelated note")
        moved = self.ws.acceptance("nursery", run["id"])
        self.assertEqual((moved["eligible"], moved["state"]), (False, "target_moved"), moved)
        self.assertEqual((self.repo.root / PROTECTED).read_text(), EXPECTATIONS)

    def test_evidence_that_no_longer_matches_the_approval_is_not_accepted(self):
        run = self.approve(self.offered())
        directory = Path(self.ws.view(self.chat)["turns"][-1]["run_directory"])
        saved = load(directory / "run.json")
        identity, checks = saved["approved_expectation"]["project"], saved["approved_expectation"]["checks"]
        self.assertTrue(protected_expectations.binding_matches(saved, saved["proof_of_fix"], identity, checks))
        # Each of these is the same record with one thing no longer what was approved or measured.
        variants = {
            "another project": lambda s: (s, "another", checks),
            "another check configuration": lambda s: (s, identity, "another"),
            "another base": lambda s: (dict(s, base="0" * 40), identity, checks),
            "another candidate": lambda s: (dict(s, candidate_tree="0" * 40), identity, checks),
            "another approved tree": lambda s: (dict(s, approved_test_tree="0" * 40), identity, checks),
            "another checked set": lambda s: (dict(s, approved_check_names=["regression", "lint"]), identity, checks),
            "no approval": lambda s: ({k: v for k, v in s.items() if k != "approved_expectation"}, identity, checks),
        }
        for name, change in variants.items():
            with self.subTest(name):
                state, project, config = change(json.loads(json.dumps(saved)))
                self.assertFalse(protected_expectations.binding_matches(state, state["proof_of_fix"], project, config))
        for name, path, value in (("another value", ("approved_expectation", "edit", "new"), "Ferns"),
                                  ("another test", ("approved_expectation", "edit", "test"), "Labels.test_blank"),
                                  ("original not passing", ("proof_of_fix", "protected_expectation", "original_suite",
                                                            "checks", "regression"), 1),
                                  ("a check without an original result", ("proof_of_fix", "protected_expectation",
                                                                          "original_suite", "checks"), {}),
                                  ("the protected test not passing there", ("proof_of_fix", "protected_expectation",
                                                                            "original_suite", "status"), "FAIL"),
                                  ("original returned the new value", ("proof_of_fix", "protected_expectation",
                                                                       "revised_assertion", "original_returned"), "FERN"),
                                  ("candidate returned the old value", ("proof_of_fix", "protected_expectation",
                                                                        "revised_assertion", "candidate_returned"), "Fern"),
                                  ("no failing-then-passing case", ("proof_of_fix", "fail_to_pass"), []),
                                  ("not demonstrated", ("proof_of_fix", "status"), "not_demonstrated")):
            with self.subTest(name):
                state = json.loads(json.dumps(saved))
                node = state
                for key in path[:-1]:
                    node = node[key]
                node[path[-1]] = value
                self.assertFalse(protected_expectations.binding_matches(state, state["proof_of_fix"], identity, checks))
        # The engine applies the same rule at Accept: a record without its approval is refused, and nothing is written.
        del saved["approved_expectation"]
        save(directory / "run.json", saved)
        refused = self.ws.acceptance("nursery", run["id"])
        self.assertFalse(refused["eligible"], refused)
        self.assert_target_unchanged()

    def test_a_failing_candidate_check_blocks_after_approval(self):
        """Approved and run, the revised assertion still fails: the implementation does not return the value."""
        unchanged = dict(path=SOURCE, old="text.capitalize()", new="text.title()")
        run = self.approve(self.offered(unchanged, EXPECTATION_EDIT))
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"), run.get("error"))
        self.assertEqual(self.model.reviewed, [])
        self.assertFalse(self.ws.acceptance("nursery", run["id"])["eligible"])
        self.assert_target_unchanged()

    def test_a_blocking_review_keeps_the_target_unchanged(self):
        run = self.approve(self.offered(verdict="block"))
        self.assertEqual(run["status"], "blocked", run.get("error"))
        self.assertEqual(len(self.model.reviewed), 1)
        self.assertEqual(run["attempts"][-1]["review"]["verdict"], "block")
        self.assertNotIn("commit", run)
        self.assertFalse(self.ws.acceptance("nursery", run["id"])["eligible"])
        self.assert_target_unchanged()


class UnsupportedEdits(LabelProject):
    """Anything but the one expected literal is never offered for approval, and nothing runs on it."""

    def refused(self, *edits):
        self.chat = self.ws.create_conversation("nursery")["id"]
        self.use(SOURCE_EDIT, *edits)
        run = self.ws.send(self.chat, REQUEST)
        self.assertEqual(run["status"], "blocked", run.get("question"))
        self.assertNotIn("test_review_tree", run)
        self.assertNotIn("protected_expectation_review", run)
        self.assertNotIn("question", run)
        self.assert_nothing_ran(run)
        self.assert_target_unchanged()
        return run

    def test_weakened_skipped_removed_or_reworded_tests_are_refused(self):
        method = "    def test_fern(self):\n" + OLD_ASSERTION
        more = "more of tests/test_labels.py than the expected value on line 7"
        cases = {
            "a weaker assertion": (dict(path=PROTECTED, old=OLD_ASSERTION,
                                        new='        self.assertTrue(labels.format_label("fern"))\n'), more),
            "another input": (dict(path=PROTECTED, old=OLD_ASSERTION,
                                   new='        self.assertEqual(labels.format_label("moss"), "FERN")\n'), more),
            "a skipped test": (dict(path=PROTECTED, old=method, new='    @unittest.skip("later")\n' + method.replace(
                '"Fern"', '"FERN"')), more),
            "a removed test": (dict(path=PROTECTED, old=method + "\n", new=""), more),
            "a second expectation": (dict(path=PROTECTED, old=OLD_ASSERTION + "\n" + BLANK,
                                          new=NEW_ASSERTION + "\n" + BLANK.replace('""), ""', '""), "-"')), more),
            "an added test": (dict(path=PROTECTED, old=BLANK, new=BLANK + "\n    def test_new(self):\n        pass\n"), more),
            "a comment": (dict(path=PROTECTED, old=OLD_ASSERTION, new=NEW_ASSERTION.rstrip("\n") + "  # was Fern\n"), more),
            "a value nobody requested": (dict(path=PROTECTED, old=OLD_ASSERTION, new=OLD_ASSERTION.replace(
                '"Fern"', '"FERNS"')), 'is "FERNS", not the requested "FERN"'),
            "a computed value": (dict(path=PROTECTED, old=OLD_ASSERTION, new=OLD_ASSERTION.replace(
                '"Fern"', '"fern".upper()')), "is not one plain string literal"),
            "joined literals": (dict(path=PROTECTED, old=OLD_ASSERTION, new=OLD_ASSERTION.replace(
                '"Fern"', '"FE" "RN"')), "is not one plain string literal"),
        }
        for name, (edit, reason) in cases.items():
            with self.subTest(name):
                run = self.refused(edit)
                self.assertEqual(run["failure_category"], "protected_edit", run["error"])
                blocker = run["blocker"]
                self.assertEqual((blocker["kind"], blocker["code"], blocker["edit"]),
                                 ("protected_edit", "unsupported_edit", EDIT))
                self.assertIn(reason, blocker["reason"])
                self.assertIn(reason, run["error"])
                self.assertIn("nothing was run on it", run["error"])

    def test_other_protected_tests_and_the_harness_stay_protected(self):
        """The request admits one file for one literal. Every other protected path is refused before any edit."""
        for name, edit in (("an unrelated protected test", dict(path=OTHER_PROTECTED, old='"moss")', new='"MOSS")')),
                           ("the harness", dict(path=HARNESS, old="'moss'", new="'moss', 'ivy'"))):
            with self.subTest(name):
                run = self.refused(EXPECTATION_EDIT, edit)
                self.assertEqual(run["failure_category"], "policy", run["error"])
                self.assertIn("protected by check", run["error"])
                self.assertEqual(self.model.implement_calls, 0)

    def test_a_request_that_names_no_value_does_not_open_a_protected_test(self):
        self.use(SOURCE_EDIT, EXPECTATION_EDIT)
        run = self.ws.send(self.chat, "Make plant labels shout.")
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "policy"), run.get("error"))
        self.assertIn("Existing regression files are protected by check policy", run["error"])
        self.assertEqual(self.model.implement_calls, 0)
        self.assert_target_unchanged()


class TwoPinnedAssertions(LabelProject):
    """Outside this version: two protected assertions pin the requested call. Neither is opened for editing."""
    expectations = EXPECTATIONS + "\n    def test_fern_again(self):\n" + OLD_ASSERTION

    def test_no_protected_test_is_opened(self):
        self.use(SOURCE_EDIT, dict(path=PROTECTED, old=EXPECTATIONS, new=EXPECTATIONS.replace('"Fern"', '"FERN"')))
        run = self.ws.send(self.chat, REQUEST)
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "policy"), run.get("error"))
        self.assertEqual(self.model.implement_calls, 0)
        self.assert_target_unchanged()


class SupportedShape(unittest.TestCase):
    """Only one direct assertEqual of the call on a string literal, with a string literal expected, is ever offered."""
    HEAD = "import unittest\nimport labels\n\n\nclass Labels(unittest.TestCase):\n"
    SHAPES = {
        "expected value in a variable": '        expected = "Fern"\n        self.assertEqual(labels.format_label("fern"), expected)\n',
        "a second statement": OLD_ASSERTION + "        self.assertTrue(True)\n",
        "another assertion method": OLD_ASSERTION.replace("assertEqual", "assertIn"),
        "a message argument": OLD_ASSERTION.replace('"Fern")', '"Fern", "label")'),
        "reversed operands": '        self.assertEqual("Fern", labels.format_label("fern"))\n',
        "joined literals": OLD_ASSERTION.replace('"Fern"', '"Fe" "rn"'),
        "a prefixed literal": OLD_ASSERTION.replace('"Fern"', 'r"Fern"'),
        "keyword arguments": '        self.assertEqual(first=labels.format_label("fern"), second="Fern")\n',
    }

    def rows(self, body, decorator=""):
        source = self.HEAD + decorator + "    def test_fern(self):\n" + body
        return protected_expectations._rows(PROTECTED, source.encode(), {"labels"})

    def test_the_supported_assertion_is_found_with_its_location_and_value(self):
        row, = self.rows(OLD_ASSERTION)
        self.assertEqual((row["test"], row["line"], row["operation"], row["input"], row["old"]),
                         ("Labels.test_fern", 7, "labels.format_label", "fern", "Fern"))

    def test_every_other_shape_is_left_protected(self):
        for name, body in self.SHAPES.items():
            self.assertEqual(self.rows(body), [], name)
        self.assertEqual(self.rows(OLD_ASSERTION, "    @unittest.skip('later')\n"), [], "a decorated test")


class OriginalSuiteFailing(LabelProject):
    """The original suite must pass on the original revision. Here another protected test already fails there."""
    corrections = 2
    expectations = EXPECTATIONS.replace('""), ""', '""), "-"')

    def test_the_edit_is_not_offered_when_its_proof_cannot_start(self):
        self.use(SOURCE_EDIT, EXPECTATION_EDIT)
        run = self.ws.send(self.chat, REQUEST)
        self.assertEqual(run["status"], "blocked", run.get("question"))
        self.assertNotIn("protected_expectation_review", run)
        self.assert_nothing_ran(run)
        self.assert_target_unchanged()
        self.assertEqual((run["failure_category"], run["blocker"]["code"]), ("protected_edit", "proof_unavailable"))
        self.assertIn("original suite does not pass on the original revision", run["error"])
        self.assertIn("Another attempt on this base cannot help", run["blocker"]["action"])
        self.assertEqual(self.model.implement_calls, 1)
        # Continue is not offered: the same base would stop the same way.
        self.assertFalse(task_status(self.ws.view(self.chat)["turns"][-1])["continuable"])


class AnotherSuiteFailing(LabelProject):
    """The whole configured suite must pass on the original, not only the check that runs the pinned test."""
    corrections = 2
    extra_files = {"integration/test_shout.py": REQUESTED.replace("class Requested", "class Shout")}
    extra_checks = (dict(regression_check(sys.executable, "unittest", ["integration/test_shout.py"], []), name="integration",
                         argv=[sys.executable, "-m", "unittest", "discover", "-v", "-b", "-s", "integration"]),
                    # Never measured on the original by the baseline: it is run there for this decision.
                    dict(name="probe", kind="behavioral", argv=[sys.executable, "-c", "import labels, sys; sys.exit("
                                                                "labels.format_label('fern') != 'FERN')"]))

    def test_a_check_that_fails_on_the_original_stops_the_offer(self):
        self.use(SOURCE_EDIT, EXPECTATION_EDIT)
        run = self.ws.send(self.chat, REQUEST)
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "protected_edit"), run.get("error"))
        self.assertEqual(run["blocker"]["code"], "proof_unavailable")
        self.assertIn("integration did not pass there", run["error"])
        self.assertEqual(run["baseline_checks"]["regression"]["code"], 0)  # The pinned test's own check is green.
        self.assertNotIn("protected_expectation_review", run)
        self.assertEqual(self.model.implement_calls, 1)
        self.assert_nothing_ran(run)
        self.assert_target_unchanged()

    def test_a_check_the_baseline_never_measured_is_run_on_the_original(self):
        config = load(self.config)
        config["checks"] = [check for check in config["checks"] if check["name"] != "integration"]
        save(self.config, config)
        self.use(SOURCE_EDIT, EXPECTATION_EDIT)
        run = self.ws.send(self.chat, REQUEST)
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "protected_edit"), run.get("error"))
        self.assertIn("probe did not pass there", run["error"])
        self.assertEqual((run["original_checks"]["probe"]["tree"], run["original_checks"]["probe"]["code"]), (self.base, 1))
        self.assert_nothing_ran(run)
        self.assert_target_unchanged()


class OnlyWhatTheOperatorRequested(LabelProject):
    def test_a_model_written_repair_task_does_not_open_a_protected_test(self):
        """A weekly repair's request is written by the weekly reviewer. Its value is not one the operator stated."""
        marker = "LABEL NOT SHOUTED"
        probe = f"import labels, sys\nif labels.format_label('fern') != 'FERN':\n    print({marker!r})\n    sys.exit(1)\n"
        config = load(self.config)
        config["checks"].append(dict(name="shout-repro", argv=[sys.executable, "-c", probe], kind="behavioral",
                                     always=False, weekly_paths=[SOURCE], failure_line=marker))
        save(self.config, config)

        class Weekly(Model):
            def complete(self, role, system, ctx):
                if role == "weekly":
                    return {"summary": "Labels are not shouted.", "findings": [dict(
                        check="shout-repro", path=SOURCE, task=REQUEST, evidence="The probe prints the marker twice.")]}
                return super().complete(role, system, ctx)

        self.model = Weekly([SOURCE_EDIT, EXPECTATION_EDIT])
        engine = Engine(Settings.parse(load(self.config), self.config.parent), self.model)
        audit = engine.weekly()
        run = engine.status(audit["repairs"][0]["id"])
        self.assertEqual(run["request"], REQUEST)
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "policy"), run.get("error"))
        self.assertIn("Existing regression files are protected by check policy", run["error"])
        self.assertNotIn("protected_expectation_review", run)
        self.assertNotIn("pinned_expectation", run)
        self.assertEqual(self.model.implement_calls, 0)
        self.assert_target_unchanged()

    def test_an_answer_given_since_closes_the_offer_with_the_reason(self):
        """The implementer asks a product question first. The answer may change which calls are meant."""
        asked = []

        class Asking(Model):
            def complete(self, role, system, ctx):
                if role == "implement" and ctx["observations"] and not asked:
                    asked.append(True)
                    return {"question": "Should every label be capitalised, or only fern?"}
                return super().complete(role, system, ctx)

        self.model = Asking([SOURCE_EDIT, EXPECTATION_EDIT])
        patcher = patch("rockflow.conversation.load_model", return_value=self.model)
        patcher.start()
        self.addCleanup(patcher.stop)
        pending = self.ws.send(self.chat, REQUEST)
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.assertIn("every label", pending["question"])
        run = self.ws.send(self.chat, "Every label.")
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"), run.get("error"))
        self.assertIn("an answer given since may change which calls or results are meant", run["error"])
        self.assertIn("Start a new request with --new", run["error"])
        self.assertNotIn("protected by check policy", run["error"])
        self.assert_nothing_ran(run)
        self.assert_target_unchanged()


class Riders(LabelProject):
    """What may travel with the approved literal: a plain direct test of the requested call, and nothing that runs code."""

    def test_a_new_test_module_that_runs_code_on_import_is_refused_before_approval(self):
        rider = ("import unittest\nimport test_tags\n\ntest_tags.Tags.test_moss = lambda self: None\n\n\n"
                 "class Extra(unittest.TestCase):\n    def test_extra(self):\n        self.assertTrue(True)\n")
        self.use(SOURCE_EDIT, EXPECTATION_EDIT, dict(path="tests/test_zz_extra.py", old="", new=rider))
        run = self.ws.send(self.chat, REQUEST)
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"), run.get("error"))
        self.assertIn("tests/test_zz_extra.py is not a plain direct-assertion test module", run["error"])
        self.assertNotIn("protected_expectation_review", run)
        self.assertNotIn("test_review_tree", run)
        self.assert_nothing_ran(run)
        self.assert_target_unchanged()

    def test_a_plain_direct_test_of_the_requested_call_may_be_added(self):
        pending = self.offered(SOURCE_EDIT, EXPECTATION_EDIT, ADDED_TEST)
        self.assertEqual(pending["protected_expectation_review"]["edit"], EDIT)
        run = self.approve(pending)
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(self.changed(run["commit"]), [SOURCE, PROTECTED, ADDED])
        self.assert_target_unchanged()


class CorrectedAfterApproval(LabelProject):
    """An approval covers one candidate. A correction is another candidate and needs its own."""
    corrections = 1
    WRONG = dict(path=SOURCE, old="text.capitalize()", new="text.title()")
    RIGHT = dict(path=SOURCE, old="text.title()", new="text.upper()")

    def test_a_corrected_candidate_waits_for_a_new_approval(self):
        self.use(rounds=[[self.WRONG, EXPECTATION_EDIT], [self.RIGHT]])
        first = self.ws.send(self.chat, REQUEST)
        self.assertEqual(first["status"], "needs_input", first.get("error"))
        second = self.approve(first)  # The revised assertion fails on this candidate, so a correction follows.
        self.assertEqual(second["status"], "needs_input", second.get("error"))
        old, new = first["protected_expectation_review"], second["protected_expectation_review"]
        self.assertEqual((old["edit"], self.model.implement_calls), (new["edit"], 2))
        self.assertNotEqual((old["tree"], old["digest"]), (new["tree"], new["digest"]))
        self.assertNotIn("approved_expectation", second)
        checked = [attempt["tree"] for attempt in second["attempts"] if "checks" in attempt]
        self.assertEqual(checked, [old["tree"]])
        for reply in (protected_expectations.reply(old), approval(second)):
            with self.subTest(reply=reply[:30]), self.assertRaises(Stop):
                self.ws.send(self.chat, reply)
        waiting = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertEqual([a["tree"] for a in waiting["attempts"] if "checks" in a], [old["tree"]])  # Nothing ran on the new one.
        run = self.approve(second)
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(run["proof_of_fix"]["protected_expectation"]["approval"], new["digest"])
        self.assert_target_unchanged()

    def test_a_correction_that_touches_the_protected_test_again_is_refused(self):
        comment = dict(path=PROTECTED, old=NEW_ASSERTION, new=NEW_ASSERTION.rstrip("\n") + "  # was Fern\n")
        self.use(rounds=[[self.WRONG, EXPECTATION_EDIT], [self.RIGHT, comment]])
        run = self.approve(self.ws.send(self.chat, REQUEST))
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "protected_edit"), run.get("error"))
        self.assertEqual(run["blocker"]["code"], "unsupported_edit")
        self.assertNotIn("approved_expectation", run)
        self.assertEqual(len([a for a in run["attempts"] if "checks" in a]), 1)
        self.assert_target_unchanged()


class Evidence(unittest.TestCase):
    """What counts as proof of an approved edit, on records alone. A green candidate suite is not enough."""
    IDENTITY = "test_labels.Labels.test_fern"

    def setUp(self):
        self.review = protected_expectations.grant("run-1", "project", "b" * 40, "c" * 40, "checks", ["regression"], EDIT)
        self.original = dict(name="regression", tree="b" * 40, code=0, error="", inventory_complete=True,
                             unittest_outcomes={self.IDENTITY: {"status": "ok"}})
        self.row = dict(operation="labels.format_label", input="fern", expected="FERN", original="Fern", candidate="FERN",
                        test=EDIT["label"], check="regression", original_tree="a" * 40, candidate_tree="c" * 40)

    def attach(self, original=None, rows=None, others=None):
        proof = dict(status="requested_examples_demonstrated", fail_to_pass=[EDIT["label"]],
                     requested_observations=[self.row] if rows is None else rows)
        originals = dict({"regression": self.original if original is None else original}, **(others or {}))
        review = self.review if others is None else protected_expectations.grant(
            "run-1", "project", "b" * 40, "c" * 40, "checks", sorted(originals), EDIT)
        problem = protected_expectations.attach(proof, review, originals, "regression", self.IDENTITY)
        return proof, problem

    def test_all_three_observations_demonstrate_the_edit(self):
        proof, problem = self.attach()
        self.assertEqual((problem, proof["status"]), ("", "requested_examples_demonstrated"))
        state = dict(id="run-1", base="b" * 40, candidate_tree="c" * 40, approved_test_tree="c" * 40,
                     approved_check_names=["regression"], approved_expectation=self.review)
        self.assertTrue(protected_expectations.binding_matches(state, proof, "project", "checks"))

    def test_each_missing_observation_leaves_the_edit_unproven(self):
        cases = {
            "the original suite fails": (dict(self.original, code=1), None, "does not pass on the original revision"),
            "the original run errored": (dict(self.original, error="timed out"), None, "does not pass"),
            "the original inventory is incomplete": (dict(self.original, inventory_complete=False), None, "does not pass"),
            "the test is missing from the original": (dict(self.original, unittest_outcomes={}), None, "did not run and pass"),
            "the test was skipped on the original": (dict(self.original, unittest_outcomes={
                self.IDENTITY: {"status": "skipped"}}), None, "did not run and pass"),
            "the original result is from another revision": (dict(self.original, tree="d" * 40), None,
                                                             "regression has no result on the reviewed base"),
            "an import error left nothing observed": (None, [], "was not observed failing on the original"),
            "another test observed the call": (None, [dict(self.row, test=ADDED + "::Requested.test_fern")], "was not observed"),
            "the original returned something else": (None, [dict(self.row, original="fern")], 'returned "fern", not the pinned "Fern"'),
        }
        for name, (original, rows, reason) in cases.items():
            with self.subTest(name):
                proof, problem = self.attach(original, rows)
                self.assertIn(reason, problem)
                self.assertEqual((proof["status"], proof["reason_code"]), ("not_demonstrated", "protected_expectation_unproven"))
                self.assertIn(reason, proof["reason"])
        for name, other in (("another check fails on the original", dict(tree="b" * 40, code=1, error="")),
                            ("another check errored on the original", dict(tree="b" * 40, code=0, error="timed out")),
                            ("another check was never run on the original", {})):
            with self.subTest(name):
                proof, problem = self.attach(others={"integration": other})
                self.assertIn("integration", problem)
                self.assertEqual(proof["status"], "not_demonstrated")
        proof, problem = self.attach(others={"integration": dict(tree="b" * 40, code=0, error="")})
        self.assertEqual((problem, proof["protected_expectation"]["original_suite"]["checks"]),
                         ("", {"integration": 0, "regression": 0}))


@unittest.skipUnless(HAS_STREAMLIT, "Streamlit is not installed")
class Dashboard(LabelProject):
    def test_a_blocked_edit_shows_the_reason_the_edit_and_what_to_do(self):
        from streamlit.testing.v1 import AppTest
        self.use(SOURCE_EDIT, dict(path=PROTECTED, old=OLD_ASSERTION,
                                   new='        self.assertTrue(labels.format_label("fern"))\n'))
        with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}):
            at = AppTest.from_file(str(ROOT / "rockflow/dashboard/app.py"), default_timeout=60).run()
            at.button(key="all-project-nursery").click().run()
            at.chat_input(key="composer").set_value(REQUEST).run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            self.assertFalse(list(at.exception))
            shown = [m.value.replace(chr(92), "") for m in at.markdown]
            self.assertTrue(any("This candidate is blocked and needs your decision" in text for text in shown))
            self.assertTrue(any("more of tests/test_labels.py than the expected value on line 7" in text for text in shown))
            self.assertTrue(any(text.startswith("**What you can do**") and "Only the expected value" in text for text in shown))
            values, = [c.value for c in at.code if c.value.startswith("labels.format_label('fern')")]
            self.assertEqual(values.splitlines()[1:], ["Expected before 'Fern'", "Expected now 'FERN'"])
            keys = [b.key or "" for b in at.button]
            self.assertTrue(any(key.startswith("continue-") for key in keys))
            self.assertFalse(any(key.startswith(("expectation-review-", "test-review-", "accept-", "review-")) for key in keys))
            # The other decision: end this candidate. Its record stays, and nothing is offered on it afterwards.
            abandon, = [b for b in at.button if (b.key or "").startswith("abandon-")]
            self.assertEqual(abandon.label, "Abandon this candidate")
            abandon.click().run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            self.assertFalse(list(at.exception))
            run = self.ws.view(at.session_state["conversation"])["turns"][-1]["run"]
            self.assertEqual((run["status"], run["stopped"]), ("abandoned", "blocked"))
            self.assertTrue(any("You abandoned this candidate" in m.value for m in at.markdown))
            keys = [b.key or "" for b in at.button]
            self.assertFalse(any(key.startswith(("continue-", "abandon-", "accept-", "review-")) for key in keys))
            self.assertIn("Abandoned", at.chat_input(key="composer").placeholder)
        self.assert_target_unchanged()

    def test_the_edit_is_approved_and_accepted_from_the_dashboard(self):
        from streamlit.testing.v1 import AppTest
        self.use(SOURCE_EDIT, EXPECTATION_EDIT)

        def button(prefix):
            found, = [b for b in at.button if (b.key or "").startswith(prefix)]
            return found

        with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}):
            at = AppTest.from_file(str(ROOT / "rockflow/dashboard/app.py"), default_timeout=60).run()
            at.button(key="all-project-nursery").click().run()
            at.chat_input(key="composer").set_value(REQUEST).run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            self.assertFalse(list(at.exception))
            # The decision: where the expectation is, both values, and the complete candidate diff.
            self.assertTrue(any("A protected test expectation needs your approval" in m.value for m in at.markdown))
            self.assertIn(f"{PROTECTED} · line 7 · Labels.test_fern", [m.value.replace(chr(92), "") for m in at.markdown])
            values, = [c.value for c in at.code if c.value.startswith("labels.format_label('fern')")]
            self.assertEqual(values.splitlines()[1:], ["Expected before 'Fern'", "Expected now 'FERN'"])
            diff, = [c.value for c in at.code if c.value.startswith("diff --git")]
            for line in ("+    return text.upper()", "-" + OLD_ASSERTION.rstrip("\n"), "+" + NEW_ASSERTION.rstrip("\n")):
                self.assertIn(line, diff)
            self.assertFalse(any(b.label == "Approve this candidate to run checks" for b in at.button))
            self.assertFalse(any((b.key or "").startswith(("accept-", "review-")) for b in at.button))
            pending = self.ws.view(at.session_state["conversation"])["turns"][-1]["run"]
            self.assertEqual(pending["status"], "needs_input")
            self.assertFalse(any("checks" in attempt for attempt in pending["attempts"]))
            self.assert_target_unchanged()
            approve = button("expectation-review-")
            self.assertEqual(approve.label, "Approve this expectation change and run checks")
            approve.click().run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            self.assertFalse(list(at.exception))
            run = self.ws.view(at.session_state["conversation"])["turns"][-1]["run"]
            self.assertEqual(run["status"], "ready", run.get("error"))
            self.assertEqual(run["proof_of_fix"]["protected_expectation"]["approval"],
                             pending["protected_expectation_review"]["digest"])
            self.assert_target_unchanged()
            for prefix in ("review-", "accept-open-"):
                button(prefix).click().run()
                self.assertFalse(list(at.exception))
            # The evidence shown before the final decision: the original suite and both runs of the revised assertion.
            evidence, = [c.value for c in at.code if "Expected now 'FERN'" in c.value]
            for line in ("Original suite on " + self.base[:12] + " (regression): passed, with test_labels.Labels.test_fern passing",
                         "returned 'Fern', expected 'FERN'", "returned 'FERN'"):
                self.assertIn(line, evidence)
            self.assert_target_unchanged()
            button("accept-confirm-").click().run()
            at.run()
            self.assertFalse(list(at.exception))
        self.assertEqual(self.repo.head("main"), run["commit"])
        self.assertEqual((self.repo.root / SOURCE).read_text(), AFTER)
        self.assertEqual((self.repo.root / PROTECTED).read_text(), EXPECTATIONS.replace(OLD_ASSERTION, NEW_ASSERTION))


if __name__ == "__main__":
    unittest.main()
