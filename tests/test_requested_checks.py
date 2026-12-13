"""Two fictional parsers in a disposable project with one mandatory unittest check."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from example.dashboard.fixture import MODELS
from rockflow.core import Stop, load, save
from rockflow.git import GitRepo
from rockflow.onboarding import regression_check
from rockflow.workspace import Workspace, RUNNER
from test_verification_workflow import HAS_STREAMLIT, ROOT, approval


REQUEST = 'Fix copper.parse("  Lime  ") -> "lime" and indigo.parse("  Plum  ") -> "plum".'
TEST_FILE = "tests/test_trim.py"
BEFORE = "def parse(text):\n    return text.lower()\n"
AFTER = BEFORE.replace("text.lower()", "text.strip().lower()")
CASES = '''import unittest
import copper
import indigo


class Trim(unittest.TestCase):
    def test_copper(self):
        self.assertEqual(copper.parse("  Lime  "), "lime")

    def test_indigo(self):
        self.assertEqual(indigo.parse("  Plum  "), "plum")
'''


class Model:
    label = "scripted parser change"

    def __init__(self):
        self.tests = CASES
        self.after = {"copper.py": AFTER, "indigo.py": AFTER}
        self.reviewed = []
        self.block_review = False

    def for_model(self, entry):
        return self

    def complete(self, role, system, ctx):
        if role == "intake":
            return {"action": "change", "target": "pigments"}
        if role in ("plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": ["copper.py", "indigo.py"]}}
        if role == "plan":
            return dict(summary="Trim both parser inputs", steps=["Correct both parsers and add direct assertions."],
                        paths=[*self.after, *([TEST_FILE] if self.tests else [])], checks=[])
        if role == "implement":
            edits = [dict(path=path, old=BEFORE, new=new) for path, new in self.after.items()]
            if self.tests:
                edits.append(dict(path=TEST_FILE, old="", new=self.tests))
            return dict(summary="Trim both parser inputs", edits=edits)
        if role == "review":
            self.reviewed.append(ctx["proof_of_fix"])
            if self.block_review:
                return dict(verdict="block", findings=[dict(path="copper.py", issue="The parser change needs correction.")],
                            summary="The independent review requests a correction.")
            return dict(verdict="pass", findings=[], summary="Both parser changes reviewed in the candidate diff.")
        raise AssertionError(role)


class ParserTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        project = root / "pigments"
        (project / "tests").mkdir(parents=True)
        for path in ("copper.py", "indigo.py"):
            (project / path).write_text(BEFORE)
        smoke = "tests/test_smoke.py"
        (project / smoke).write_text('import unittest\nimport copper\n\nclass Smoke(unittest.TestCase):\n'
                                    '    def test_basic(self):\n        self.assertEqual(copper.parse("Ash"), "ash")\n')
        self.repo = GitRepo(project)
        self.repo.init("main")
        self.repo.git("config", "user.name", "Fictional parser author")
        self.repo.git("config", "user.email", "parser@example.invalid")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Pin two fictional parsers")
        self.base = self.repo.head("main")
        check = regression_check(sys.executable, "unittest", ["copper.py", "indigo.py", smoke], [smoke])
        self.config = root / "pigments.json"
        save(self.config, {"repo": "pigments", "storage": "runs", "base": "main", "read": ["*"],
                      "write": ["copper.py", "indigo.py", TEST_FILE], "corrections": 0,
                      "adapter": "workflow_apps:AppModel", "checks": [check]})
        self.ws = Workspace(root / "home")
        save(self.ws.home / "projects.json", {"projects": [dict(id="pigments", name="pigments", config=str(self.config))]})
        save(self.ws.home / "models.json", MODELS)
        self.chat = self.ws.create_conversation("pigments")["id"]
        self.model = Model()
        patcher = patch("rockflow.conversation.load_model", return_value=self.model)
        patcher.start()
        self.addCleanup(patcher.stop)

    def attempt(self, request=REQUEST):
        pending = self.ws.send(self.chat, request)
        if pending["status"] == "blocked":
            return pending
        self.assertIn("test_review_tree", pending, pending.get("error", pending.get("question")))
        self.assertEqual(self.repo.head("main"), self.base)
        return self.ws.send(self.chat, approval(pending))

    def test_both_calls(self):
        run = self.attempt()
        self.assertEqual(run["status"], "ready", run.get("error"))
        proof = run["proof_of_fix"]
        self.assertEqual(proof["status"], "requested_examples_demonstrated")
        self.assertEqual([(r["operation"], r["original"], r["candidate"]) for r in proof["requested_observations"]],
                         [("copper.parse", "  lime  ", "lime"), ("indigo.parse", "  plum  ", "plum")])
        self.assertEqual(proof["observation_binding"],
                         dict(run=run["id"], policy=run["policy"], base=self.base, candidate_tree=run["candidate_tree"]))
        self.assertEqual(self.model.reviewed, [proof])
        self.assertTrue(self.ws.acceptance("pigments", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)

        # A paired name in a different check cannot supply missing error attribution for these observations.
        from copy import deepcopy
        from rockflow.requested_checks import apply_observations, requested_examples
        incomplete = deepcopy(run["attempts"][-1]["proof"])
        incomplete["comparisons"][0]["baseline_with_tests"]["errors_attributed"] = False
        apply_observations(incomplete, requested_examples(REQUEST), run, run["candidate_tree"], "")
        self.assertEqual(incomplete["status"], "not_demonstrated")
        self.assertEqual(incomplete["requested_observations"], [])

    def assert_uncredited(self, run, missing=None):
        self.assertEqual(run["status"], "blocked")
        self.assertFalse(self.ws.acceptance("pigments", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)
        if missing:
            self.assertIn(missing, run.get("error", ""))
            self.assertNotIn("Set up regression testing", run.get("error", ""))

    def pin(self, path, source):
        (self.repo.root / path).write_text(source)
        self.repo.git("add", path)
        self.repo.git("commit", "-m", "Pin a synthetic comparison")
        self.base = self.repo.head("main")

    def test_existing_failing_owner_assertions_do_not_need_new_tests(self):
        self.pin("tests/test_owner.py", CASES)
        self.model.tests = None
        run = self.attempt()
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual([r["test"] for r in run["proof_of_fix"]["requested_observations"]],
                         ["tests/test_owner.py::Trim.test_copper", "tests/test_owner.py::Trim.test_indigo"])

    def test_one_of_two_missing(self):
        self.model.tests = CASES.split("    def test_indigo")[0]
        run = self.attempt()
        self.assert_uncredited(run, 'indigo.parse("  Plum  ")')
        self.assertEqual([r["operation"] for r in run["proof_of_fix"]["requested_observations"]], ["copper.parse"])

    def test_wrong_input_does_not_prove_same_output(self):
        self.model.tests = CASES.replace("  Lime  ", " LIME ")
        self.assert_uncredited(self.attempt(), 'copper.parse("  Lime  ")')

    def test_quoted_feature_word_cannot_relax_explicit_examples(self):
        request = REQUEST.removeprefix("Fix ").replace("  Lime  ", "  Add feature  ").replace('"lime"', '"add feature"')
        run = self.attempt(request)
        self.assert_uncredited(run, "copper.parse")
        self.assertTrue(run["evidence_plan"]["required"])

    def test_other_expected_output_is_not_the_request(self):
        run = self.attempt(REQUEST.replace('"lime"', '"green"'))
        self.assert_uncredited(run, '→ "green"')
        self.assertEqual(len(run["proof_of_fix"]["fail_to_pass"]), 2)

    def test_sibling_with_same_leaf_name_cannot_supply_either_observation(self):
        self.model.tests = CASES.replace('indigo.parse("  Plum  ")', 'copper.parse("  Plum  ")')
        run = self.attempt()
        self.assert_uncredited(run, 'indigo.parse("  Plum  ")')
        self.assertEqual(len(run["proof_of_fix"]["fail_to_pass"]), 2)

    def test_unrelated_existing_pair_cannot_complete_new_assertions(self):
        self.pin("tests/test_owner.py", CASES.replace('  Plum  ', '  Fern  ').replace('"plum"', '"fern"'))
        self.model.tests = CASES.split("    def test_indigo")[0]
        run = self.attempt()
        self.assert_uncredited(run, "indigo.parse")
        self.assertFalse(any("owner" in name for name in run["proof_of_fix"]["fail_to_pass"]))

    def test_passing_on_both_is_not_a_regression(self):
        self.model.tests = CASES.replace("  Plum  ", "Plum")
        run = self.attempt(REQUEST.replace("  Plum  ", "Plum"))
        self.assert_uncredited(run, 'indigo.parse("Plum")')
        self.assertIn(TEST_FILE + "::Trim.test_indigo", run["proof_of_fix"]["pass_on_both"])

    def test_skip_never_counts(self):
        self.model.tests = CASES.replace("    def test_indigo", '    @unittest.skip("unavailable in this sample")\n    def test_indigo')
        run = self.attempt()
        self.assert_uncredited(run)
        self.assertFalse(run.get("proof_of_fix", {}).get("requested_observations"))

    def test_baseline_error_is_not_an_observed_wrong_return(self):
        self.pin("indigo.py", BEFORE.replace("text.lower()", "text.strip('x', 'y')"))
        original = self.model.complete
        def complete(role, system, ctx):
            result = original(role, system, ctx)
            for edit in result.get("edits", []):
                if edit["path"] == "indigo.py":
                    edit["old"] = BEFORE.replace("text.lower()", "text.strip('x', 'y')")
            return result
        self.model.complete = complete
        run = self.attempt()
        self.assert_uncredited(run, "indigo.parse")
        sides = run["proof_of_fix"]["runs"][0]["cases"][TEST_FILE + "::Trim.test_indigo"]
        self.assertEqual((sides["baseline"], sides["candidate"]), ("ERROR", "ok"))

    def test_setup_dependent_comparison_is_unverified(self):
        self.model.tests = CASES.replace("    def test_copper", '    def setUp(self):\n        self.sample = "  Lime  "\n\n    def test_copper'
                                        ).replace('copper.parse("  Lime  ")', 'copper.parse(self.sample)')
        self.assert_uncredited(self.attempt(), "without setup or rebinding")

    def test_rebound_import_is_unverified(self):
        self.model.tests = CASES.replace("class Trim", "copper = indigo\n\nclass Trim")
        run = self.attempt()
        self.assert_uncredited(run, "without setup or rebinding")
        self.assertNotIn("test_review_tree", run)
        self.assertFalse(self.model.reviewed)

    def test_mutated_test_input_is_unverified(self):
        self.model.tests = CASES.replace('        self.assertEqual(copper.parse("  Lime  "), "lime")',
                '        values = ["LIME"]\n        values[0] = "  Lime  "\n        self.assertEqual(copper.parse(values[0]), "lime")')
        self.assert_uncredited(self.attempt(), "without setup or rebinding")

    def test_global_setting_cannot_be_claimed_as_standalone(self):
        self.model.after["indigo.py"] = 'TRIM = True\n\ndef parse(text):\n    return text.strip().lower() if TRIM else text.lower()\n'
        self.assert_uncredited(self.attempt(), "indigo.parse is outside supported standalone string returns")

    def test_module_setup_must_remain_pinned(self):
        self.model.after["copper.py"] += '\nSTANDARD_SAMPLE = "sage"\n'
        run = self.attempt()
        self.assert_uncredited(run, "setup outside the requested function bodies")
        self.assertNotIn("test_review_tree", run)

    def test_changed_harness_is_protected(self):
        smoke = "tests/test_smoke.py"
        self.model.after[smoke] = CASES
        cfg = load(self.config)
        cfg["write"].append(smoke)
        save(self.config, cfg)
        result = self.ws.send(self.chat, REQUEST)
        self.assert_uncredited(result)
        self.assertNotIn("test_review_tree", result)
        self.assertIn("protect", result["error"].lower())

    def test_explicit_calls_get_one_model_correction_before_approval(self):
        cfg = load(self.config)
        cfg["corrections"] = 1
        save(self.config, cfg)
        original = self.model.complete
        requests = []

        def complete(role, system, ctx):
            result = original(role, system, ctx)
            if role == "implement" and "edits" in result:
                feedback = (ctx.get("feedback") or {}).get("regression_evidence")
                if feedback:
                    requests.append(feedback)
                    result["edits"] = [edit for edit in result["edits"] if edit["path"] == TEST_FILE]
                else:
                    result["edits"] = [edit for edit in result["edits"] if edit["path"] != TEST_FILE]
            return result

        self.model.complete = complete
        run = self.attempt()
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(len(requests), 1)
        self.assertIn('indigo.parse("  Plum  ")', requests[0])
        self.assertEqual(len(self.model.reviewed), 1)

    def test_uninstrumented_adapter_is_an_explicit_block(self):
        from rockflow.core import LocalRunner
        from rockflow.engine import Engine

        class ProjectRunner:
            def run(self, check, cwd):
                return LocalRunner().run(check, cwd)

        init = Engine.__init__
        def use_configured_adapter(engine, *args, **kwargs):
            return init(engine, *args, **dict(kwargs, runner=ProjectRunner()))

        with patch.object(Engine, "__init__", use_configured_adapter):
            run = self.ws.send(self.chat, REQUEST)
            self.assert_uncredited(run, "configured runner does not measure direct calls")
            self.assertNotIn("test_review_tree", run)

    def test_exact_approval_and_no_superseded_tree(self):
        from rockflow.core import LocalRunner
        with patch.object(LocalRunner, "run", autospec=True, side_effect=LocalRunner.run) as runner:
            pending = self.ws.send(self.chat, REQUEST)
            self.assertIn("test_review_tree", pending, pending.get("error"))
            self.assertFalse(any(c.kwargs.get("observe") for c in runner.call_args_list))
            self.assertFalse(self.model.reviewed)
            checkout = Path(pending["checkout"])
            (checkout / "copper.py").write_text(AFTER + "# changed since review\n")
            count = runner.call_count
            self.repo.git("add", "copper.py", cwd=checkout)
            with self.assertRaisesRegex(Stop, "changed"):
                self.ws.send(self.chat, approval(pending))
            self.assertEqual(runner.call_count, count)
        self.assertEqual(self.repo.head("main"), self.base)

    def test_older_execution_approval_does_not_enable_the_observer(self):
        from rockflow.core import LocalRunner
        pending = self.ws.send(self.chat, REQUEST)
        path = self.repo.root.parent / "runs" / "runs" / pending["id"] / "run.json"
        state = load(path)
        state["evidence_plan"].pop("call_observation")
        state["evidence_plan"].pop("requested_calls")
        save(path, state)
        with patch.object(LocalRunner, "run", autospec=True, side_effect=LocalRunner.run) as runner:
            fresh = self.ws.send(self.chat, approval(pending))
            self.assertEqual(fresh["status"], "needs_input", fresh.get("error"))
            self.assertEqual(fresh["test_review_tree"], pending["test_review_tree"])
            self.assertIn("call observer", fresh["question"])
            self.assertFalse(any(c.kwargs.get("observe") for c in runner.call_args_list))
            ready = self.ws.send(self.chat, approval(fresh))
            self.assertEqual(ready["status"], "ready", ready.get("error"))
            self.assertEqual(sum(bool(c.kwargs.get("observe")) for c in runner.call_args_list), 2)
        self.assertEqual(self.repo.head("main"), self.base)

    def test_stale_receipt_cannot_authorize_accept(self):
        run = self.attempt()
        path = self.repo.root.parent / "runs" / "runs" / run["id"] / "run.json"
        state = load(path)
        state["proof_of_fix"]["observation_binding"]["candidate_tree"] = self.repo.head(self.base + "^{tree}")
        save(path, state)
        preview = self.ws.acceptance("pigments", run["id"])
        self.assertFalse(preview["eligible"])
        self.assertIn("approved revision", preview["reason"])
        self.assertEqual(self.repo.head("main"), self.base)

    def test_review_still_blocks_measured_examples(self):
        self.model.block_review = True
        run = self.attempt()
        self.assert_uncredited(run)
        self.assertEqual(self.model.reviewed[-1]["status"], "requested_examples_demonstrated")

    def test_clean_checkout_and_target_still_required(self):
        run = self.attempt()
        (self.repo.root / "copper.py").write_text(AFTER)
        self.assertFalse(self.ws.acceptance("pigments", run["id"])["eligible"])
        self.pin("copper.py", BEFORE + "# unrelated target change\n")
        preview = self.ws.acceptance("pigments", run["id"])
        self.assertFalse(preview["eligible"])
        self.assertIn("diverged", preview["reason"])

    def test_complete_request_only_and_shared_plain_language(self):
        from rockflow.requested_checks import requested_examples
        self.assertEqual(requested_examples('Fix copper.parse should return "lime" for input "  Lime  " and '
                                           'indigo.parse should return "plum" for input "  Plum  ".'),
                         requested_examples(REQUEST))
        for text in (REQUEST + " Also repair the display.", REQUEST[:-1] + " and", REQUEST.replace('-> "plum"', '-> anything'),
                     REQUEST.replace("indigo", "copper").replace("Plum", "Lime"), REQUEST.replace("Lime", "\\udeff")):
            self.assertEqual(requested_examples(text), [], text)
        shared = 'Fix both copper.parse and indigo.parse: both should return "lime" for input "  Lime  ".'
        self.model.tests = CASES.replace("Plum", "Lime").replace("plum", "lime")
        run = self.attempt(shared)
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(len(run["proof_of_fix"]["requested_observations"]), 2)

    @unittest.skipUnless(HAS_STREAMLIT, "dashboard requires Streamlit")
    def test_dashboard_real_approval_and_accept_evidence(self):
        self.dashboard(want_ready=True)

    @unittest.skipUnless(HAS_STREAMLIT, "dashboard requires Streamlit")
    def test_dashboard_missing_one_call(self):
        self.model.tests = CASES.split("    def test_indigo")[0]
        self.dashboard(want_ready=False)

    def dashboard(self, *, want_ready):
        from streamlit.testing.v1 import AppTest
        with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}):
            at = AppTest.from_file(str(ROOT / "rockflow/dashboard/app.py"), default_timeout=60).run()
            at.button(key="project-tab-pigments").click().run()
            at.chat_input(key="composer").set_value(REQUEST).run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            button, = [b for b in at.button if b.label == "Approve this candidate to run checks"]
            self.assertFalse(any((b.key or "").startswith("accept-confirm-") for b in at.button))
            button.click().run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            self.assertFalse(list(at.exception))
            if want_ready:
                for prefix in ("review-", "accept-open-"):
                    decision, = [b for b in at.button if (b.key or "").startswith(prefix)]
                    decision.click().run()
                self.assertTrue(any((b.key or "").startswith("accept-confirm-") for b in at.button))
                for operation, original, actual in (("copper.parse", "  lime  ", "lime"), ("indigo.parse", "  plum  ", "plum")):
                    row, = [v for v in at.code if v.value.startswith(operation + "(")]
                    self.assertIn(f"Original returned {original!r}", row.value)
                    self.assertIn(f"Candidate returned {actual!r}", row.value)
                    self.assertTrue(row.proto.wrap_lines)
            else:
                self.assertFalse(any((b.key or "").startswith("accept-") for b in at.button))
                self.assertTrue(any("indigo.parse" in m.value.replace(chr(92), "") for m in list(at.markdown) + list(at.warning) + list(at.error)))
            self.assertEqual(self.repo.head("main"), self.base)
