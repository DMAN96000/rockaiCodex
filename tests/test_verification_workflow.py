"""Who does the verification work: two fictional applications, driven the way a user drives them.

The user describes behavior. RockFlow says before anything is asked whether it can verify a change, assembles the
evidence it can, asks at most once per candidate to run it, and blocks a result it could not verify. Accepting the
change is a separate decision.

Model replies are scripted (tests/workflow_apps.py). Git, both projects' unittest runs on the local runner, the
tree-bound approval and acceptance are real. Nothing here shows how a live model or a hosted dashboard behaves.
"""
from contextlib import contextmanager
import html
import importlib.util
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

from rockflow.core import Check, LocalRunner, Settings, Stop, load, save
from rockflow.engine import Engine
from rockflow.git import GitRepo
from rockflow.verification import test_outcomes
from rockflow.workspace import RUNNER, Workspace, task_status

import workflow_apps as apps
from workflow_apps import INITIATIVES, METRICS, AppModel

ROOT = Path(__file__).resolve().parents[1]
HAS_STREAMLIT = importlib.util.find_spec("streamlit") is not None


def approval(run):
    command = (run.get("evidence_plan") or {}).get("command")  # Named in the approval when one was shown with it.
    return f"Run reviewed tests {run['id']} {run['test_review_tree']}" + (f" {command['digest']}" if command else "")


class Project:
    """One fictional project in a temporary dashboard home, with a scripted model and a log of every check run."""

    def __init__(self, case, app, model, **options):
        temp = tempfile.TemporaryDirectory()
        case.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "demo"
        self.ws = Workspace(apps.create(self.root, **options))
        self.app, self.model = app, model
        self.repo = GitRepo(self.root / app["id"])
        self.base = self.repo.head("main")
        self.chat = self.ws.create_conversation(app["id"])["id"]
        self.checked = []  # (tree, exit code) of every check the runner was really invoked for, in order.
        run_check = Engine._run_check

        def logged(engine, repo, record, tree, check, **kwargs):
            result = run_check(engine, repo, record, tree, check, **kwargs)
            if result["runner_invoked"]:
                self.checked.append((tree, result["code"]))
            return result

        for patcher in (patch("rockflow.conversation.load_model", return_value=model),
                        patch.object(Engine, "_run_check", logged)):
            patcher.start()
            case.addCleanup(patcher.stop)

    def send(self, message):
        return self.ws.send(self.chat, message)

    def status(self):
        return task_status(self.ws.view(self.chat)["turns"][-1])

    def trees_checked(self):
        return {tree for tree, _ in self.checked}


class EvidenceBeforeApprovalTests(unittest.TestCase):
    def assert_fail_before_pass_after(self, project, pending, ready, example):
        """The same example failed on the original source and passed on the approved candidate, and nothing else did."""
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(ready["candidate_tree"], pending["test_review_tree"])
        self.assertEqual(ready["proof_of_fix"]["status"], "example_demonstrated")
        self.assertIn("coverage of the request is unknown", ready["proof_of_fix"]["reason"])
        pair, = ready["attempts"][-1]["proof"]["comparisons"]
        label = f"{project.app['cases']}::{project.app['klass']}.test_{example['id']}"
        self.assertEqual(pair["cases"], {label: {"baseline": "FAIL", "candidate": "ok"}})
        self.assertEqual((pair["baseline_with_tests"]["code"], pair["candidate"]["code"]), (1, 0))
        self.assertEqual(pair["candidate"]["tree"], ready["candidate_tree"])
        # The failing side is the original source with only the example added: neither the base nor the candidate.
        original = pair["baseline_with_tests"]["tree"]
        self.assertNotIn(original, (ready["candidate_tree"], project.repo.head(ready["base"] + "^{tree}")))
        self.assertEqual(project.repo.names("diff", "--name-only", "-z", ready["base"], original), [project.app["cases"]])
        self.assertEqual(project.repo.head("main"), project.base)  # Acceptance is a separate decision.

    def test_direct_request_assembles_the_example_and_asks_once(self):
        project = Project(self, METRICS, AppModel())
        pending = project.send(METRICS["request"])
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        plan = pending["evidence_plan"]
        self.assertEqual((plan["status"], plan["required"]), ("assembled", True))
        self.assertEqual(plan["examples"], [dict(METRICS["example"], file=METRICS["cases"])])
        self.assertIn('example lowercase_team in team_filter_examples.json: input "growth" should give '
                      '"Signups, Activation"', pending["question"])
        self.assertTrue(project.status()["approval"])
        # The user wrote no test and chose none: the model planned source only, and the engine asked for the case.
        self.assertIn("Add an applicable before-and-after case in team_filter_examples.json",
                      next(f["regression_evidence"] for _, f in project.model.seen if f and "regression_evidence" in f))
        self.assertEqual(project.trees_checked(), {pending["base"]})  # Only the pinned original has run so far.
        ready = project.send(approval(pending))
        self.assert_fail_before_pass_after(project, pending, ready, METRICS["example"])
        self.assertNotIn("test_review_tree", ready)
        self.assertEqual(project.ws.acceptance(METRICS["id"], ready["id"])["eligible"], True)
        project.ws.accept(METRICS["id"], ready["id"], ready["commit"])
        self.assertEqual(project.repo.head("main"), ready["commit"])

    def test_selected_recommendation_reaches_the_same_proof_with_one_approval(self):
        project = Project(self, INITIATIVES, AppModel())
        answer = project.send(INITIATIVES["question"])
        self.assertEqual(answer["status"], "analyzed", answer.get("error"))
        self.assertEqual(project.checked, [])
        pending = project.send("Implement option 1")
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.assertEqual(pending["trigger"]["prior_analysis"]["selected_recommendation"], apps.NORMALIZE)
        self.assertEqual(pending["evidence_plan"]["examples"], [dict(INITIATIVES["example"], file=INITIATIVES["cases"])])
        ready = project.send(approval(pending))
        self.assert_fail_before_pass_after(project, pending, ready, INITIATIVES["example"])

    def test_missing_setup_is_named_and_a_fix_stops_before_any_approval(self):
        project = Project(self, METRICS, AppModel(), harness=False)
        setup = project.ws.evidence_setup(project.ws.project(METRICS["id"]))
        self.assertEqual((setup["ready"], setup["code"]), (False, "no_example_file"))
        run = project.send(METRICS["request"])
        self.assertEqual((run["status"], run["verification"]), ("blocked", "unverified_fix"))
        self.assertEqual(run["evidence_blocker"]["code"], "no_example_file")
        self.assertIn("stopped before asking for any approval. What is missing: the project has no registered "
                      "example file", run["error"])
        self.assertNotIn("Include a collected unittest case", run["error"])  # Never the user's job.
        self.assertNotIn("test_review_tree", run)
        self.assertEqual(project.trees_checked(), {run["base"]})
        self.assertNotIn("commit", run)
        status = project.status()
        # Continue would spend model calls to stop at the same place: the dashboard does not offer it.
        self.assertEqual((status["key"], status["continuable"], status["evidence_missing"]), ("stopped", False, True))
        self.assertEqual(project.repo.head("main"), project.base)

    # The request is worded as an addition ("Add support for the At risk label"), but the patch rewrites how the
    # existing status filter compares its input, so what an existing entry point returns changes. That is held to
    # evidence observed on both versions whatever the wording, as a fix is, before anything is approved.
    def test_an_addition_that_rewrites_existing_code_without_setup_stops_before_approval(self):
        project = Project(self, INITIATIVES, AppModel(), harness=False)
        run = project.send(INITIATIVES["feature_on_existing"])
        self.assertEqual((run["status"], run["verification"]), ("blocked", "unverified_fix"), run.get("error"))
        self.assertEqual(run["evidence_blocker"]["code"], "no_example_file")
        self.assertIn("worded as an addition, but the candidate changes existing code in initiatives/status.py",
                      run["error"])
        self.assertIn("stopped before asking for any approval. What is missing: the project has no registered "
                      "example file", run["error"])
        self.assertNotIn("test_review_tree", run)
        self.assertEqual(project.trees_checked(), {run["base"]})
        status = project.status()
        self.assertEqual((status["key"], status["continuable"], status["evidence_missing"]), ("stopped", False, True))
        self.assertEqual(project.repo.head("main"), project.base)

    def test_a_genuinely_new_operation_without_setup_goes_on_and_says_so_before_approval(self):
        project = Project(self, INITIATIVES, AppModel(), harness=False)
        pending = project.send(INITIATIVES["feature_additive"])
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        plan = pending["evidence_plan"]
        self.assertEqual((plan["status"], plan["required"], plan["setup"]["code"]), ("none", False, "no_example_file"))
        before_button = pending["question"].split("To approve this exact candidate")[0]
        self.assertIn("No before-and-after case covers this change", before_button)
        self.assertIn("What is missing: the project has no registered example file", before_button)
        self.assertEqual(project.trees_checked(), {pending["base"]})

    def test_an_addition_that_rewrites_existing_code_gets_a_required_example_when_setup_exists(self):
        project = Project(self, INITIATIVES, AppModel())
        pending = project.send(INITIATIVES["feature_on_existing"])
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.assertEqual(pending["evidence_plan"]["status"], "assembled")
        asked = next(f["regression_evidence"] for _, f in project.model.seen if f and "regression_evidence" in f)
        self.assertIn("Add an applicable before-and-after case in status_view_examples.json", asked)
        self.assertNotIn("return the summary with no edits", asked)  # Not optional: the patch changes existing code.
        ready = project.send(approval(pending))
        self.assert_fail_before_pass_after(project, pending, ready, INITIATIVES["example"])
        self.assertEqual(ready["proof_of_fix"]["category"], "new_feature")

    def test_an_addition_that_rewrites_existing_code_stops_when_the_model_supplies_no_example(self):
        project = Project(self, INITIATIVES, AppModel(example=None))
        run = project.send(INITIATIVES["feature_on_existing"])
        self.assertEqual((run["status"], run["verification"]), ("blocked", "unverified_fix"), run.get("error"))
        self.assertEqual(run["evidence_blocker"]["code"], "not_supplied")
        self.assertIn("RockFlow asked the model for one, but the candidate still records none", run["error"])
        self.assertEqual(sum(1 for _, f in project.model.seen if f and "regression_evidence" in f), 1)  # Asked once.
        self.assertNotIn("test_review_tree", run)
        self.assertTrue(project.status()["continuable"])  # A model can answer differently, so a retry is offered.

    def test_a_fix_whose_model_supplies_no_example_is_blocked_with_that_reason(self):
        project = Project(self, METRICS, AppModel(example=None))
        run = project.send(METRICS["request"])
        self.assertEqual((run["status"], run["verification"]), ("blocked", "unverified_fix"))
        self.assertEqual(run["evidence_blocker"]["code"], "not_supplied")
        self.assertIn("RockFlow asked the model for one, but the candidate still records none", run["error"])
        self.assertNotIn("test_review_tree", run)
        self.assertTrue(project.status()["continuable"])  # A model can answer differently, so a retry is offered.

    def test_a_selected_option_that_omits_the_example_file_stops_with_its_reason(self):
        project = Project(self, INITIATIVES, AppModel(targets_cases=False))
        project.send(INITIATIVES["question"])
        run = project.send("Implement option 1")
        self.assertEqual(run["status"], "blocked")
        self.assertEqual(run["evidence_blocker"]["code"], "outside_selection")
        self.assertIn("does not list the registered example file status_view_examples.json among its files", run["error"])
        self.assertNotIn("test_review_tree", run)
        self.assertEqual(project.trees_checked(), {run["base"]})

    def test_changing_the_candidate_invalidates_the_approval(self):
        project = Project(self, METRICS, AppModel(fix="wrong_then_right"))
        first = project.send(METRICS["request"])
        self.assertNotIn("test_review_supersedes", first)
        old = first["test_review_tree"]
        second = project.send(approval(first))
        self.assertEqual(second["status"], "needs_input", second.get("error"))
        new = second["test_review_tree"]
        self.assertNotEqual(new, old)
        # The approved tree really ran and really failed, and the corrected tree has not run at all.
        self.assertEqual([(tree, code) for tree, code in project.checked if tree in (old, new)], [(old, 1)])
        replaced = second["test_review_supersedes"]
        self.assertEqual(replaced["tree"], old)
        self.assertEqual(replaced["reason"], "its checks did not pass: regression exited 1 with example lowercase_team "
                                             "not passing")
        with self.assertRaisesRegex(Stop, "exact tree"):
            project.send(approval(first))  # The earlier approval names the earlier tree.
        self.assertNotIn(new, project.trees_checked())
        ready = project.send(approval(second))
        self.assert_fail_before_pass_after(project, second, ready, METRICS["example"])

    def test_a_run_that_really_fails_stays_blocked_and_names_the_example(self):
        project = Project(self, INITIATIVES, AppModel(fix="wrong"))
        run, approvals = project.send(INITIATIVES["request"]), []
        while run["status"] == "needs_input":
            approvals.append(run["test_review_tree"])
            run = project.send(approval(run))
        self.assertEqual(run["status"], "blocked")
        self.assertEqual(len(set(approvals)), len(approvals))  # One approval per distinct tree, never reused.
        self.assertEqual([code for tree, code in project.checked if tree in approvals], [1] * len(approvals))
        self.assertIn("these checks did not pass: regression exited 1 with example at_risk_label "
                      "not passing", run["error"])
        self.assertNotIn("commit", run)
        self.assertNotIn("proof_of_fix", run)
        self.assertFalse(project.ws.acceptance(INITIATIVES["id"], run["id"])["eligible"])
        with self.assertRaises(Stop):
            project.ws.engine(INITIATIVES["id"]).accept(run["id"])
        self.assertEqual(project.repo.head("main"), project.base)

    def test_an_example_that_never_failed_leaves_the_fix_unverified_and_blocked(self):
        project = Project(self, METRICS, AppModel(example="passing_example"))
        pending = project.send(METRICS["request"])
        run = project.send(approval(pending))
        self.assertEqual((run["status"], run["verification"]), ("blocked", "unverified_fix"))
        self.assertEqual(run["proof_of_fix"]["status"], "not_demonstrated")
        self.assertEqual([code for tree, code in project.checked if tree == pending["test_review_tree"]], [0])
        self.assertNotIn("commit", run)  # A green suite alone is not a verified fix.
        self.assertFalse(project.ws.acceptance(METRICS["id"], run["id"])["eligible"])
        self.assertEqual(project.repo.head("main"), project.base)

    def test_an_unclear_request_is_asked_about_before_anything_is_built(self):
        project = Project(self, METRICS, AppModel())
        asked = project.send(METRICS["unclear"])
        self.assertEqual(asked["status"], "needs_input")
        self.assertIn("Which behavior should change?", asked["question"])
        self.assertNotIn("test_review_tree", asked)
        self.assertNotIn("approval", project.status())
        self.assertEqual((asked.get("plan"), asked["attempts"], project.checked), (None, [], []))
        pending = project.send("Ignore upper and lower case in the team name.")
        self.assertEqual(pending["evidence_plan"]["status"], "assembled")
        ready = project.send(approval(pending))
        self.assert_fail_before_pass_after(project, pending, ready, METRICS["example"])

    def test_typed_text_neither_approves_nor_extends_a_waiting_candidate(self):
        project = Project(self, METRICS, AppModel())
        pending = project.send(METRICS["request"])
        for text in ("Also ignore spaces around the team name.", "yes", "Run reviewed tests", approval(pending)[:-1]):
            with self.subTest(text=text), self.assertRaisesRegex(Stop, "waiting for approval to run its checks"):
                project.send(text)
        waiting = project.ws.view(project.chat)["turns"][-1]["run"]
        self.assertEqual((waiting["status"], waiting["test_review_tree"]), ("needs_input", pending["test_review_tree"]))
        self.assertEqual(project.trees_checked(), {pending["base"]})
        self.assertEqual(project.send(approval(pending))["status"], "ready")


class EvidenceSetupTests(unittest.TestCase):
    """The setup description itself. Its functions are imported inside each test, so the behavior tests above still
    load and report on a revision that lacks them."""

    def setup_for(self, change, **options):
        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(apps.create(Path(temp) / "demo", **options))
            entry = ws.project(METRICS["id"])
            settings = load(entry["config"])
            change(settings)
            save(entry["config"], settings)
            return ws.evidence_setup(ws.project(METRICS["id"]))

    def test_each_missing_piece_has_its_own_code_and_sentence(self):
        def no_checks(settings):
            settings["checks"] = []

        def pytest(settings):
            settings["checks"][0].pop("regression_cases", None)
            settings["checks"][0].pop("case_test_class", None)
            settings["checks"][0]["argv"] = [settings["checks"][0]["argv"][0], "-m", "pytest"]

        def read_only(settings):
            settings["write"] = [METRICS["source"]]

        for change, harness, code, words in (
                (lambda settings: None, True, "", ""),
                (lambda settings: None, False, "no_example_file", "has no registered example file"),
                (no_checks, False, "unsupported_runner", "no mandatory check uses unittest discovery"),
                (pytest, True, "unsupported_runner", "runs pytest"),
                (read_only, True, "not_editable", "team_filter_examples.json cannot be edited by RockFlow")):
            with self.subTest(code=code):
                setup = self.setup_for(change, harness=harness)
                self.assertEqual((setup["ready"], setup["code"]), (not code, code))
                self.assertIn(words, setup["missing"])
        self.assertEqual(self.setup_for(lambda settings: None)["files"], [METRICS["cases"]])

    def test_a_selected_option_bounds_where_an_example_may_go(self):
        from rockflow.case_data import evidence_setup
        with tempfile.TemporaryDirectory() as temp:
            ws = Workspace(apps.create(Path(temp) / "demo"))
            entry = ws.project(METRICS["id"])
            settings = Settings.parse(load(entry["config"]), entry["config"].parent)
            repo = GitRepo(settings.repo)
            files = repo.entries(repo.head("main"))
            self.assertTrue(evidence_setup(settings, files, targets={METRICS["source"], METRICS["cases"]})["ready"])
            outside = evidence_setup(settings, files, targets={METRICS["source"]})
            self.assertEqual((outside["ready"], outside["code"]), (False, "outside_selection"))

    def test_a_record_without_an_evidence_statement_says_so(self):
        from rockflow.case_data import evidence_statement
        self.assertEqual(evidence_statement(None), ["RockFlow did not record what these checks can show for this candidate."])


class RunnerProofTests(unittest.TestCase):
    """The pair a host would use to try another command runner, checked here on the public local runner."""

    def test_the_source_only_pair_fails_before_and_passes_after(self):
        method = METRICS["klass"] + ".test_" + METRICS["example"]["id"]
        check = Check.parse(dict(name="regression", kind="behavioral", argv=[sys.executable, *apps.PROOF_ARGV]))
        with tempfile.TemporaryDirectory() as temp:
            found = apps.write_proof(Path(temp) / "proof")
            changed = [path for path in METRICS["files"] if (found["candidate"] / path).read_text()
                       != (found["original-with-example"] / path).read_text()]
            self.assertEqual(changed, [METRICS["source"]])  # Source only: the example and its harness are identical.
            for name, code, status in (("original-with-example", 1, "FAIL"), ("candidate", 0, "ok")):
                with self.subTest(snapshot=name):
                    result = LocalRunner().run(check, found[name])
                    self.assertEqual((result.code, result.output_complete, result.error), (code, True, ""))
                    self.assertEqual(test_outcomes(result.output)[method]["status"], status)


@unittest.skipUnless(HAS_STREAMLIT, "the optional dashboard needs Streamlit (developed against 1.50.0)")
class WorkflowDashboardTests(unittest.TestCase):
    """What the dashboard shows and offers at each step, read from the rendered page."""

    def start(self, model, **options):
        from streamlit.testing.v1 import AppTest
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "demo"
        self.ws = Workspace(apps.create(self.root, **options))
        for patcher in (patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}),
                        patch("rockflow.conversation.load_model", return_value=model)):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.at = self.make_app(AppTest)
        self.rerun()

    def make_app(self, AppTest):
        return AppTest.from_file(str(ROOT / "rockflow" / "dashboard" / "app.py"), default_timeout=60)

    def rerun(self):
        self.at.run()
        self.assertEqual([e.value for e in self.at.exception], [])

    def open(self, app):
        self.click(key=f"all-project-{app['id']}", wait=False)
        self.repo = GitRepo(self.root / app["id"])
        self.base = self.repo.head("main")

    def say(self, text):
        self.at.chat_input(key="composer").set_value(text).run()
        self.settle()

    def settle(self):
        self.assertTrue(RUNNER.wait(120), "task did not finish")
        self.rerun()

    def buttons(self, prefix):
        return [b for b in self.at.button if (b.key or "").startswith(prefix)]

    def click(self, label=None, key=None, prefix=None, wait=True):
        found = [b for b in self.at.button if (label is None or b.label == label) and (key is None or b.key == key)
                 and (prefix is None or (b.key or "").startswith(prefix))]
        self.assertTrue(found, f"no button {label or key or prefix}: {[b.label for b in self.at.button]}")
        found[0].click().run()
        self.assertEqual([e.value for e in self.at.exception], [])
        if wait:
            self.settle()

    def run_record(self):
        return self.ws.view(self.at.session_state["conversation"])["turns"][-1]["run"]

    def page(self):
        """(kind, text) of every text element and button in page order, Markdown escapes removed."""
        found = []

        def walk(node):
            for child in getattr(node, "children", {}).values():
                kind = getattr(child, "type", "")
                if kind in ("markdown", "caption", "warning"):
                    found.append((kind, child.value.replace("\\", "")))
                elif kind == "html":  # The headline of a task, its progress and what is happening.
                    found.append((kind, html.unescape(re.sub(r"<[^>]+>", "", child.proto.body))))
                elif kind == "button":
                    found.append((kind, child.label))
                walk(child)

        walk(self.at.main)
        return found

    def text(self):
        return "\n".join(text for _, text in self.page())

    def position(self, words):
        return next(index for index, (_, text) in enumerate(self.page()) if words in text)

    @contextmanager
    def no_new_checks(self, tree):
        """Nothing runs on this tree inside the block."""
        yield
        ran = [c["tree"] for a in self.run_record().get("attempts", []) for c in a.get("checks", [])]
        self.assertNotIn(tree, ran)

    def test_missing_setup_leaves_chat_open_and_reports_blocker_on_fix(self):
        self.start(AppModel(), harness=False)
        self.open(METRICS)
        self.assertFalse(list(self.at.warning))
        offered = lambda: "Set up regression testing" in [b.label for b in self.at.button]  # noqa: E731
        self.assertFalse(offered())  # Nothing stands on the page for it: an ordinary change never needs it.
        self.say(METRICS["request"])
        self.assertIn("stopped before asking for any approval. What is missing: the project has no registered example "
                      "file", self.text())
        self.assertEqual((self.buttons("test-review-"), self.buttons("continue-")), ([], []))
        self.assertTrue(offered())  # The stop names it, so its next step is there.
        self.assertIn("what is missing is below", self.at.chat_input(key="composer").placeholder)
        next(b for b in self.at.button if b.label == "Set up regression testing").click().run()
        self.assertIn("Prepare setup proposal", [b.label for b in self.at.button])
        self.assertFalse(offered())  # Open, it is not offered a second time.
        self.assertEqual(self.repo.head("main"), self.base)

    def test_ready_setup_is_stated_before_any_request(self):
        self.start(AppModel())
        self.open(METRICS)
        self.assertEqual([kind for kind, _ in self.page() if kind == "warning"], [])
        self.assertFalse([b.label for b in self.at.button if "egression" in b.label])

    def test_one_approval_shows_the_assembled_example_then_the_proof_and_acceptance_stays_separate(self):
        self.start(AppModel())
        self.open(METRICS)
        self.say(METRICS["request"])
        pending = self.run_record()
        tree = pending["test_review_tree"]
        statement = self.position('RockFlow recorded the example lowercase_team in team_filter_examples.json: input '
                                  '"growth" should give "Signups, Activation"')
        self.assertLess(statement, self.position("Approve this candidate to run checks"))
        self.assertEqual([kind for kind, _ in self.page() if kind == "warning"], [])
        self.assertIn("Approve the shown candidate to run its checks. Nothing has run", self.text())
        self.assertIn("Approve below to run the checks", self.at.chat_input(key="composer").placeholder)
        self.assertFalse(any("checks" in attempt for attempt in pending["attempts"]))
        self.click(key=f"test-review-{pending['id']}-{tree}")
        ready = self.run_record()
        self.assertEqual((ready["status"], ready["candidate_tree"]), ("ready", tree), ready.get("error"))
        self.assertEqual(self.buttons("test-review-"), [])  # One approval, and no second request.
        pair, = ready["attempts"][-1]["proof"]["comparisons"]
        self.assertEqual((pair["baseline_with_tests"]["code"], pair["candidate"]["code"]), (1, 0))
        self.assertIn("Registered example demonstrated", self.text())
        self.assertEqual(self.repo.head("main"), self.base)
        self.click(prefix="review-")
        self.click(prefix="accept-open")
        self.click(prefix="accept-confirm")
        self.assertEqual(self.repo.head("main"), ready["commit"])

    def test_a_selected_recommendation_needs_its_button_and_one_approval(self):
        self.start(AppModel())
        self.open(INITIATIVES)
        self.say(INITIATIVES["question"])
        self.click("Implement option 1")
        pending = self.run_record()
        self.assertIn('RockFlow recorded the example at_risk_label in status_view_examples.json: input "At risk" '
                      'should give "Billing migration, Search relevance"', self.text())
        self.click(prefix="test-review-")
        ready = self.run_record()
        self.assertEqual((ready["status"], ready["candidate_tree"]), ("ready", pending["test_review_tree"]))
        self.assertEqual(ready["proof_of_fix"]["status"], "example_demonstrated")
        self.assertEqual(self.buttons("test-review-"), [])
        self.assertEqual(self.repo.head("main"), self.base)

    def test_missing_evidence_is_stated_above_the_approve_button(self):
        # A genuinely new operation, added next to the existing code: it may go on without an example, and says so.
        # (An addition that rewrites existing code stops before approval instead; see the tests above.)
        self.start(AppModel(), harness=False)
        self.open(INITIATIVES)
        self.say(INITIATIVES["feature_additive"])
        warning, = [text for kind, text in self.page() if kind == "warning"]
        self.assertIn("No before-and-after case covers this change", warning)
        self.assertIn("What is missing: the project has no registered example file", warning)
        self.assertLess(self.position("No before-and-after case covers this change"),
                        self.position("Approve this candidate to run checks"))
        self.assertFalse(any("checks" in attempt for attempt in self.run_record()["attempts"]))

    def test_a_second_approval_says_what_it_replaces_and_the_first_does_not_carry_over(self):
        self.start(AppModel(fix="wrong_then_right"))
        self.open(METRICS)
        self.say(METRICS["request"])
        first = self.run_record()["test_review_tree"]
        self.assertNotIn("This replaces the candidate checked earlier", self.text())
        self.click(prefix="test-review-")
        second = self.run_record()
        self.assertEqual(second["status"], "needs_input")
        self.assertNotEqual(second["test_review_tree"], first)
        self.assertIn(f"This replaces the candidate checked earlier ({first[:12]}): its checks did not pass: regression "
                      "exited 1 with example lowercase_team not passing. That approval does not cover this revision.",
                      self.text())
        # The only approve button is bound to the new tree, which has not run.
        self.assertEqual([b.key for b in self.buttons("test-review-")],
                         [f"test-review-{second['id']}-{second['test_review_tree']}"])
        self.assertEqual([c["tree"] for a in second["attempts"] for c in a.get("checks", [])], [first])
        self.click(prefix="test-review-")
        self.assertEqual(self.run_record()["status"], "ready")

    def test_a_run_that_really_fails_ends_stopped_and_names_the_example(self):
        self.start(AppModel(fix="wrong"))
        self.open(INITIATIVES)
        self.say(INITIATIVES["request"])
        while self.buttons("test-review-"):
            self.click(prefix="test-review-")
        run = self.run_record()
        self.assertEqual(run["status"], "blocked")
        self.assertIn("these checks did not pass: regression exited 1 with example at_risk_label not "
                      "passing", self.text())
        self.assertEqual((self.buttons("review-"), self.buttons("accept-")), ([], []))
        self.assertEqual(self.repo.head("main"), self.base)

    def test_text_typed_at_an_approval_is_refused_and_the_candidate_keeps_waiting(self):
        self.start(AppModel())
        self.open(METRICS)
        self.say(METRICS["request"])
        tree = self.run_record()["test_review_tree"]
        with self.no_new_checks(tree):
            self.say("Also ignore spaces around the team name.")
        self.assertIn("This candidate is waiting for approval to run its checks, so nothing else can be added to it",
                      self.text())
        self.assertEqual([b.key for b in self.buttons("test-review-")], [f"test-review-{self.run_record()['id']}-{tree}"])


class NotebookWorkflowDashboardTests(WorkflowDashboardTests):
    """The same steps through the notebook's entry point."""

    def make_app(self, AppTest):
        from test_dashboard_app import notebook_source
        return AppTest.from_string(notebook_source(), default_timeout=60)


if __name__ == "__main__":
    unittest.main()
