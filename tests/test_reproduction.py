"""Deliberate reproduction as evidence only, in the fictional nursery project of test_protected_expectations.

labels.format_tag(" MOSS ") returns " moss " on the original: the tag keeps its surrounding spaces. The operator asks,
in their own words, to reproduce that with a failing test only and not to fix it. RockFlow routes that request without
a routing call, plans and stages only a new test module, asks for approval of that exact tree, runs the mandatory
checks once and records what the new test observed. Then it stops for good: nothing is corrected, reviewed, committed
or offered for Accept, and the record claims no confirmed defect.

Model replies are scripted. Git, the unittest runs on the local runner and approvals are real and stay inside the
temporary directory.
"""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from rockflow import verification as V
from rockflow.core import Check, Stop, load, save
from rockflow.engine import REPRODUCTION_ALONE, REPRODUCTION_DONE, REPRODUCTION_EVIDENCE, Engine, _digest
from rockflow.git import GitRepo
from rockflow.workspace import Workspace, task_status
from test_protected_expectations import BEFORE, HARNESS, NEW_ASSERTION, OLD_ASSERTION, PROTECTED, SOURCE, SOURCE_EDIT, \
    LabelProject, Model
from test_verification_workflow import approval

NEW = "tests/test_tag_reproduction.py"
REPRODUCE = ('Reproduce the tag bug: labels.format_tag(" MOSS ") should return "moss". '
             "Add a failing test only; do not fix it.")
HEADER = "import unittest\nimport labels\n\n\n"


def module(body, header=HEADER):
    return header + "class TagReproduction(unittest.TestCase):\n" + body


FAILING = module('    def test_spaces(self):\n        self.assertEqual(labels.format_tag(" MOSS "), "moss")\n')
IDENTITY = "test_tag_reproduction.TagReproduction.test_spaces"
OUTCOMES = {
    "a new module that cannot be imported": (
        "reproduction_import_error", module("    def test_spaces(self):\n        self.assertTrue(strip_tag)\n",
                                            HEADER + "from labels import strip_tag\n\n\n")),
    "a new test that raises instead of failing an assertion": (
        "reproduction_error", module("    def test_none(self):\n        self.assertEqual(labels.format_tag(None), '')\n")),
    "a skipped new test": (
        "reproduction_skipped", module('    @unittest.skip("later")\n    def test_spaces(self):\n'
                                       '        self.assertEqual(labels.format_tag(" MOSS "), "moss")\n')),
    "an expected failure": (
        "reproduction_skipped", module('    @unittest.expectedFailure\n    def test_spaces(self):\n'
                                       '        self.assertEqual(labels.format_tag(" MOSS "), "moss")\n')),
    "a new module that changes how an existing test runs": (
        "reproduction_unrelated_failure", FAILING + "\n\nlabels.format_label = str.upper\n"),
    "a new module with no test in it": ("reproduction_not_collected", HEADER + "PLANTS = ('moss',)\n"),
    "a new test that passes on the original": (
        "not_reproduced", module('    def test_moss(self):\n        self.assertEqual(labels.format_tag("MOSS"), "moss")\n')),
}


class ReproductionModel(Model):
    """The nursery implementer; routing is counted, because a reproduction is routed from the operator's words."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.routed = 0

    def complete(self, role, system, ctx):
        if role == "intake":
            self.routed += 1
        return super().complete(role, system, ctx)


class ReproductionProject(LabelProject):
    corrections = 1  # One correction would be allowed for a change: a reproduction never uses it.

    def use(self, *edits, verdict="pass", rounds=None):
        self.model = ReproductionModel(list(edits), verdict, rounds)
        patcher = patch("rockflow.conversation.load_model", return_value=self.model)
        patcher.start()
        self.addCleanup(patcher.stop)
        return self.model

    def reproduce(self, content=FAILING, request=REPRODUCE):
        self.use(dict(path=NEW, old="", new=content))
        chat = self.ws.create_conversation("nursery")["id"]
        pending = self.ws.send(chat, request)
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.ran_before_approval = {event["tree"] for event in self.events(pending) if event["stage"] == "check_start"}
        return pending, self.ws.send(chat, approval(pending)), chat

    def events(self, run):
        return [json.loads(line) for line in (Path(run["checkout"]).parent / "events.jsonl").read_text().splitlines()]

    def assert_reproduced(self, run):
        self.assertEqual((run["status"], run.get("failure_category"), (run.get("blocker") or {}).get("code")),
                         ("blocked", "evidence", "defect_reproduced"),
                         f"{run.get('error')} (implementer calls: {self.model.implement_calls})")

    def assert_evidence_only(self, run, chat, code):
        """Stopped for good with its typed outcome: never committed, reviewed, continued, retried or accepted."""
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "evidence"), run.get("error"))
        self.assertEqual((run["blocker"]["kind"], run["blocker"]["code"], run["blocker"]["continuable"]),
                         ("evidence", code, False))
        self.assertEqual(run["reproduction"]["outcome"], code)
        self.assertTrue(run["error"].startswith("Reproduction run: "), run["error"])
        self.assertIn("it does not confirm a defect", run["error"])
        self.assertEqual(self.model.implement_calls, 1)  # No correction, although the budget allows one.
        self.assertEqual((self.model.routed, self.model.reviewed), (0, []))
        for field in ("commit", "candidate_tree", "proof_of_fix", "approved_test_tree", "approved_check_names"):
            self.assertNotIn(field, run)
        report = self.ws.acceptance("nursery", run["id"], include_diff=True)
        self.assertFalse(report["eligible"])
        self.assertEqual([row["code"] for row in report["blockers"]], ["reproduction", "not_ready"])
        engine = self.ws.engine("nursery")
        for refused in (lambda: engine.accept(run["id"]), lambda: engine.accept(run["id"], run["checkpoint"])):
            with self.assertRaisesRegex(Stop, REPRODUCTION_EVIDENCE):
                refused()
        for refused in (lambda: engine.resume_blocked(run["id"]), lambda: engine.retry(run["id"]),
                        lambda: self.ws.send(chat, "continue")):
            with self.assertRaises(Stop) as caught:
                refused()
            self.assertEqual(str(caught.exception), REPRODUCTION_DONE)
        status = task_status(self.ws.view(chat)["turns"][-1])
        self.assertEqual((status["key"], status["continuable"], status["blocker"]["code"]), ("stopped", False, code))
        self.assertEqual(engine.status(run["id"])["reproduction"], run["reproduction"])  # Nothing above changed it.
        self.assert_target_unchanged()


class Reproduction(ReproductionProject):
    def test_a_failing_new_test_is_recorded_as_evidence_and_the_run_stops(self):
        pending, run, chat = self.reproduce()

        self.assert_reproduced(run)
        tree = pending["test_review_tree"]
        # Asked first, as a reproduction run: the exact tree, its new test module, and that nothing will be accepted.
        self.assertTrue(pending["question"].startswith("Reproduction run: nothing has run."), pending["question"])
        for words in (NEW, "nothing is offered for Accept", "Nothing is corrected, no review runs",
                      f"reply: Run reviewed tests {pending['id']} {tree}"):
            self.assertIn(words, pending["question"])
        self.assertEqual(self.changed(tree), [NEW])
        self.assertEqual(self.ran_before_approval, {self.base})  # Before approval only the original ran.
        self.assertIn("Do not change program source", self.model.contexts["plan"]["reproduction"]["instructions"])
        self.assertEqual(self.model.contexts["plan"]["request"], REPRODUCE)

        # The mandatory check ran once on the original and once on the approved tree, and on nothing else.
        self.assertEqual(run["checkpoint"], tree)
        self.assertEqual([(row["name"], row["code"], row["tree"]) for row in run["attempts"][-1]["checks"]],
                         [("regression", 1, tree)])
        self.assertEqual(run["baseline_checks"]["regression"]["tree"], self.base)
        started = [event["tree"] for event in self.events(run) if event["stage"] == "check_start"]
        self.assertEqual(sorted(started), sorted([self.base, tree]))
        record = run["reproduction"]
        self.assertEqual({key: record[key] for key in ("version", "outcome", "base", "base_tree", "approved_tree", "tree",
                                                       "paths", "observed_by", "claim", "review")},
                         dict(version=1, outcome="defect_reproduced", base=self.base,
                              base_tree=self.repo.head(self.base + "^{tree}"), approved_tree=tree, tree=tree,
                              paths=[NEW], observed_by="engine", claim="unreviewed", review="not_run"))
        self.assertIn("A new test failed its own assertion on the original code", record["reason"])
        self.assertEqual(record["tests"], [dict(
            check="regression", identity=IDENTITY, path=NEW, status="FAIL", site=[NEW, 7],
            blob=self.repo.output("rev-parse", f"{tree}:{NEW}"), expected="'moss'", observed="' moss '",
            message="' moss ' != 'moss'")])
        check, = record["checks"]
        engine = self.ws.engine("nursery")
        self.assertEqual({key: check[key] for key in ("name", "code", "tests_run", "inventory_complete", "error")},
                         dict(name="regression", code=1, tests_run=4, inventory_complete=True, error=""))
        self.assertEqual(check["contract_digest"], _digest(engine.checks["regression"].contract(())))
        self.assertEqual(check["argv_digest"], _digest(list(run["attempts"][-1]["checks"][0]["argv"])))
        self.assertEqual(check["output_digest"], run["attempts"][-1]["checks"][0]["output_digest"])
        self.assertRegex(check["output_digest"], "^[0-9a-f]{64}$")
        self.assertEqual({key: check["original"][key] for key in ("code", "tests_run", "inventory_complete")},
                         dict(code=0, tests_run=3, inventory_complete=True))
        # Changes shows the exact staged patch: the new test module and nothing else.
        patch_view = self.ws.candidate_patch("nursery", run["id"])
        self.assertEqual((patch_view["state"], patch_view["tree"], patch_view["base"]), ("changes", tree, self.base))
        self.assertIn("+++ b/" + NEW, patch_view["diff"])
        self.assertEqual(patch_view["diff"].count("+++ b/"), 1)
        self.assertIn('+        self.assertEqual(labels.format_tag(" MOSS "), "moss")', patch_view["diff"])
        self.assert_evidence_only(run, chat, "defect_reproduced")

    def test_every_other_observation_has_its_own_typed_outcome_and_nothing_is_corrected(self):
        for name, (code, content) in OUTCOMES.items():
            with self.subTest(name):
                _, run, chat = self.reproduce(content)
                self.assert_evidence_only(run, chat, code)
                self.assertEqual(len(run["attempts"][-1]["checks"]), 1)
                if code == "not_reproduced":
                    self.assertEqual([row["status"] for row in run["reproduction"]["tests"]], ["ok"])

    def test_anything_beyond_new_test_modules_is_refused_before_anything_is_written(self):
        existing_test = dict(path=PROTECTED, old=OLD_ASSERTION, new=NEW_ASSERTION)
        for name, edits in (("program source", (dict(path=NEW, old="", new=FAILING), SOURCE_EDIT)),
                            ("an existing test module", (dict(path=NEW, old="", new=FAILING), existing_test)),
                            ("existing test support", (dict(path=NEW, old="", new=FAILING),
                                                       dict(path=HARNESS, old="PLANTS", new="NAMES")))):
            with self.subTest(name):
                self.use(*edits)
                chat = self.ws.create_conversation("nursery")["id"]
                run = self.ws.send(chat, REPRODUCE)
                self.assertEqual(run["status"], "blocked", run.get("error"))
                self.assertIn("A reproduction only adds new test modules", run["error"])
                self.assertEqual((self.model.implement_calls, run.get("checkpoint")), (0, None))
                self.assertNotIn("reproduction", run)
                self.assertFalse(self.ws.acceptance("nursery", run["id"])["eligible"])
                with self.assertRaisesRegex(Stop, REPRODUCTION_EVIDENCE):
                    self.ws.engine("nursery").accept(run["id"])
                self.assert_target_unchanged()

    def test_a_reproduction_never_implements_an_option_or_builds_on_a_candidate(self):
        engine = self.ws.engine("nursery")
        binding = {"run": "20260101-000000-0000000000", "item_id": "I1", "digest": "0" * 64, "display_number": 1,
                   "origin": "api"}
        with patch.object(Engine, "_start", side_effect=AssertionError("a run was started")), \
                patch.object(GitRepo, "worktree", side_effect=AssertionError("a worktree was created")):
            for kwargs in ({"from_analysis": "20260101-000000-0000000000", "recommendation": 1},
                           {"from_analysis": "20260101-000000-0000000000", "selection": binding},
                           {"from_change": "20260101-000000-0000000000"}):
                with self.subTest(sorted(kwargs)), self.assertRaises(Stop) as caught:
                    engine.change(REPRODUCE, **kwargs)
                self.assertEqual((str(caught.exception), caught.exception.category), (REPRODUCTION_ALONE, "unsupported"))
        self.assert_target_unchanged()

    def test_an_approval_of_an_earlier_tree_runs_nothing(self):
        self.use(dict(path=NEW, old="", new=FAILING))
        chat = self.ws.create_conversation("nursery")["id"]
        pending = self.ws.send(chat, REPRODUCE)
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        checkout = Path(pending["checkout"])
        (checkout / NEW).write_text(FAILING.replace('"moss"', '"MOSS"'))
        self.repo.git("add", NEW, cwd=checkout)
        with self.assertRaisesRegex(Stop, "The candidate changed since the test review"):
            self.ws.send(chat, approval(pending))
        state = self.ws.engine("nursery").status(pending["id"])
        self.assertNotIn("reproduction", state)
        self.assertNotIn("approved_test_tree", state)
        started = {event["tree"] for event in self.events(state) if event["stage"] == "check_start"}
        self.assertEqual(started, {self.base})
        self.assertEqual(self.model.reviewed, [])
        self.assert_target_unchanged()

    def test_a_restart_shows_the_same_stop_and_offers_no_continue(self):
        _, run, chat = self.reproduce()
        self.assert_reproduced(run)
        restarted = Workspace(self.ws.home)
        status = task_status(restarted.view(chat)["turns"][-1])
        self.assertEqual((status["key"], status["continuable"], status["blocker"]), ("stopped", False, run["blocker"]))
        self.assertEqual(status["detail"], run["error"])
        engine = restarted.engine("nursery")
        self.assertEqual(engine.status(run["id"])["reproduction"], run["reproduction"])
        with self.assertRaises(Stop) as caught:
            restarted.send(chat, "continue")
        self.assertEqual(str(caught.exception), REPRODUCTION_DONE)
        self.assertFalse(engine.acceptance_status(run["id"])["eligible"])
        self.assert_target_unchanged()


class SlowReproduction(ReproductionProject):
    def setUp(self):
        super().setUp()
        config = load(self.config)
        config["checks"][0]["timeout"] = 3
        save(self.config, config)

    def test_a_check_that_does_not_complete_is_recorded_as_incomplete(self):
        slow = module("    def test_spaces(self):\n        time.sleep(30)\n", HEADER + "import time\n\n\n")
        _, run, chat = self.reproduce(slow)
        self.assert_evidence_only(run, chat, "reproduction_incomplete")
        self.assertIn("regression did not complete on the candidate", run["reproduction"]["reason"])
        self.assertEqual(run["reproduction"]["checks"][0]["code"], None)




class Wording(unittest.TestCase):
    def test_only_an_explicit_request_to_reproduce_without_a_fix_is_a_reproduction(self):
        for request, expected in (
                (REPRODUCE, True),
                ("Reproduce the crash in the export. Tests only.", True),
                ("Write a reproduction of the totals bug, but don't fix it.", True),
                ("Reproduce the parser error without fixing it.", True),
                ("Reproducing test for the label bug; no fix yet.", True),
                ("Reproduce the bug and fix it.", False),
                ("Reproduce the bug.", False),
                ("Add a failing test only for the tag bug.", False),
                ("Fix the tag bug; do not fix the label.", False),
                ("Fix the bug we reproduced yesterday.", False)):
            with self.subTest(request):
                self.assertIs(V.reproduction_request(request), expected)

    def test_a_request_that_also_asks_for_a_fix_or_asks_a_question_is_not_a_reproduction(self):
        for request, expected in (
                # Fix requests whose other words only resemble "no fix": "no fixtures", "without correct rounding",
                # "do not fix unrelated tests". Each asks for a fix and is routed like any other message.
                ("Fix the export crash. Reproduce it with a unit test that uses no fixtures.", False),
                ("Reproduce the case where it prints without correct rounding, then fix it.", False),
                ("Implement option 1. Reproduce first; do not fix unrelated tests.", False),
                ("Reproduce the rounding bug, tests only, then correct it.", False),
                # Questions about reproducing are routed too.
                ("How would we reproduce the tag spacing issue without fixing it?", False),
                ("Should we reproduce the tag bug with a failing test only?", False),
                # Requests still are, however politely put, and whatever else they ask or exclude.
                ("Can you reproduce the tag bug without fixing it?", True),
                ("Please reproduce the tag bug with a failing test only.", True),
                ("Reproduce the tag bug, tests only. Why does it happen?", True),
                ("Don't fix it yet: reproduce the totals bug first.", True),
                ("Reproduce the parser error. Tests only; no fixtures needed.", True),
                ("Reproduce the export crash without fixing the crash.", True),
                ("Reproduce the rounding bug with a test; don't correct it.", True)):
            with self.subTest(request):
                self.assertIs(V.reproduction_request(request), expected)

    def test_the_request_is_read_from_its_structure_not_from_single_words(self):
        """Phrasings from the independent review of the first wording fix, in both directions."""
        for request, expected in (
                # Fix requests that mention reproducing, with fix wording other than "fix" or with a restriction
                # that leaves something else alone.
                ("Reproduce the label bug, then correct format_label so it returns the label in capitals. "
                 "Don't fix the other issues.", False),
                ("Reproduce the label bug with a test (tests only), then correct format_label so it returns "
                 "capitals.", False),
                ("Reproduce the parser crash and patch it, without fixing the unrelated test failures.", False),
                ("Write a test that reproduces the crash, then make it pass. Don't fix the unrelated flaky "
                 "failures.", False),
                ("Reproduce the tag bug and make sure it gets fixed. Don't fix the other issues.", False),
                ("Reproduce the export crash with a test. There is no fix for it yet, so implement one.", False),
                ("Users report the crash and there is no fix. Reproduce it and resolve it.", False),
                ("Reproduce the bug and resolve it; no fixes to other modules.", False),
                ("Reproduce the crash, then make the parser handle empty input. Leave the other crash; "
                 "don't fix that.", False),
                # Questions and statements about reproducing.
                ("Explain how to reproduce the tag spacing bug without fixing it.", False),
                ("We could not reproduce the tag bug. Don't fix it yet; what do you think?", False),
                ("Would we be able to reproduce the tag spacing bug without fixing it?", False),
                ("Can you explain how to reproduce the tag bug without fixing it?", False),
                ("Please describe how we could reproduce the tag bug, tests only.", False),
                ("Quick question - how would we reproduce the tag bug without fixing it", False),
                ("I couldn't reproduce the bug, don't fix it.", False),
                ("Don't reproduce it, don't fix it.", False),
                # Reproduction requests in ordinary words.
                ("Reproduce the tag bug with a failing test. Do not fix anything.", True),
                ("Reproduce the tag bug, don't fix the code.", True),
                ("Reproduce the tag bug without fixing format_label.", True),
                ("Reproduce the tag bug without fixing the underlying cause.", True),
                ("Don't fix - just reproduce the tag bug.", True),
                ("Reproduce the tag bug, no fixing.", True),
                ("Reproduce the tag bug without fixing it; a fix comes in a separate request.", True),
                ("Reproduce the tag bug but don't try to fix it.", True),
                ("Reproduce the tag bug, do not yet fix it.", True),
                ("Reproduce the tag bug, don\u2018t fix it.", True),
                ("Reproduce the tag bug, don\u02bct fix it.", True),
                ("Could you add a test that reproduces the tag bug? Don't fix it.", True),
                ("Reproduce the bug -- don't fix it!", True),
                ("Reproduce the export crash. It crashes on empty input. Tests only.", True)):
            with self.subTest(request):
                self.assertIs(V.reproduction_request(request), expected)

    def test_an_import_failure_the_original_already_had_is_not_the_reproductions(self):
        check = Check(name="regression", argv=("python", "-m", "unittest", "discover", "-s", "tests", "-v"),
                      kind="behavioral", visibility="visible")
        legacy = "unittest.loader._FailedTest.test_legacy"
        old = {legacy: {"status": "ERROR", "failures": 0}, "test_tags.Tags.test_upper": {"status": "ok", "failures": 0}}
        original = {"code": 1, "error": "", "runner_invoked": True, "unittest_outcomes": old, "inventory_complete": True,
                    "errors_attributed": True, "output": "ERROR: test_legacy (unittest.loader._FailedTest)\n"
                                                         "ImportError: Failed to import test module: test_legacy\n"}
        failing = dict(original, unittest_outcomes=dict(old, **{"test_new.Repro.test_spaces": {"status": "FAIL",
                                                                                                 "failures": 1}}),
                       assertion_sites={"test_new.Repro.test_spaces": [("tests/test_new.py", 7, "test_spaces")]})
        found = V.reproduction([check], [failing], {"regression": original}, ["tests/test_new.py"])
        self.assertEqual(found["outcome"], "defect_reproduced", found["reason"])
        # The new module's own import failure is still one, and only it is named.
        unimported = dict(original, unittest_outcomes=dict(old, **{"unittest.loader._FailedTest.test_new": {
            "status": "ERROR", "failures": 0}}))
        found = V.reproduction([check], [unimported], {"regression": original}, ["tests/test_new.py"])
        self.assertEqual(found["outcome"], "reproduction_import_error")
        self.assertTrue(found["reason"].endswith("regression could not import test_new"), found["reason"])
        # An original module that no longer imports beside the new one changed outcome: an unrelated failure.
        broken = dict(failing, unittest_outcomes={legacy: old[legacy], "unittest.loader._FailedTest.test_tags": {
            "status": "ERROR", "failures": 0}, "test_new.Repro.test_spaces": {"status": "FAIL", "failures": 1}})
        found = V.reproduction([check], [broken], {"regression": original}, ["tests/test_new.py"])
        self.assertEqual(found["outcome"], "reproduction_unrelated_failure", found["reason"])
        self.assertIn("unittest.loader._FailedTest.test_tags", found["reason"])

    def test_expected_and_observed_values_are_read_only_from_a_direct_literal_assertion(self):
        block = "Traceback\nAssertionError: ' moss ' != 'moss'\n- ' moss '\n+ 'moss'\n"
        source = 'class T:\n    def test(self):\n        self.assertEqual(f(" MOSS "), "moss")\n'
        self.assertEqual(V.assertion_values(source, 3, block), ("'moss'", "' moss '", "' moss ' != 'moss'"))
        flipped = 'class T:\n    def test(self):\n        self.assertEqual("moss", f(" MOSS "))\n'
        self.assertEqual(V.assertion_values(flipped, 3, "AssertionError: 'moss' != ' moss '\n"),
                         ("'moss'", "' moss '", "'moss' != ' moss '"))
        for unreadable in ('        self.assertEqual(f("a"), g("b"))\n', '        self.assertTrue(f(" MOSS "))\n'):
            with self.subTest(unreadable):
                source = "class T:\n    def test(self):\n" + unreadable
                self.assertEqual(V.assertion_values(source, 3, block), (None, None, "' moss ' != 'moss'"))
        self.assertEqual(V.assertion_values("def broken(:\n", 1, ""), (None, None, None))


class Routing(ReproductionProject):
    """Messages that mention reproducing but are not reproductions go through the routing call as before."""

    def assert_routed_as_a_change(self, run):
        self.assertEqual(self.model.routed, 1, run.get("error"))
        state = self.ws.engine("nursery").status(run["id"])
        self.assertNotIn("reproduction_request", state)
        self.assertNotIn("reproduction", state)
        self.assertNotIn("Reproduction run", (run.get("error") or "") + (run.get("question") or ""))
        self.assertNotIn("A reproduction only adds new test modules", run.get("error") or "")

    def test_a_fix_request_that_says_no_fixtures_is_a_fix(self):
        self.use(SOURCE_EDIT, dict(path=NEW, old="", new=FAILING))
        chat = self.ws.create_conversation("nursery")["id"]
        run = self.ws.send(chat, 'Fix labels.format_label so that it returns the label in capitals. Add a test that '
                                 'reproduces it first; it needs no fixtures.')
        self.assert_routed_as_a_change(run)
        self.assertGreaterEqual(self.model.implement_calls, 1)
        self.assertIn(SOURCE, self.ws.engine("nursery").status(run["id"])["plan"]["paths"])

    def test_a_fix_request_worded_with_correct_and_another_restriction_is_a_fix(self):
        self.use(SOURCE_EDIT, dict(path=NEW, old="", new=FAILING))
        chat = self.ws.create_conversation("nursery")["id"]
        run = self.ws.send(chat, "Reproduce the label bug, then correct format_label so it returns the label in "
                                 "capitals. Don't fix the other issues.")
        self.assert_routed_as_a_change(run)
        self.assertIn(SOURCE, self.ws.engine("nursery").status(run["id"])["plan"]["paths"])

    def test_a_request_to_explain_how_to_reproduce_goes_to_the_router(self):
        self.use(dict(path=NEW, old="", new=FAILING))
        chat = self.ws.create_conversation("nursery")["id"]
        run = self.ws.send(chat, "Explain how to reproduce the tag spacing bug without fixing it.")
        self.assert_routed_as_a_change(run)

    def test_do_not_fix_anything_is_a_reproduction(self):
        pending, run, chat = self.reproduce(request="Reproduce the tag bug with a failing test. Do not fix anything.")
        self.assertTrue(pending["question"].startswith("Reproduction run: nothing has run."), pending["question"])
        self.assert_evidence_only(run, chat, "defect_reproduced")

    def test_a_question_about_reproducing_goes_to_the_router(self):
        self.use(dict(path=NEW, old="", new=FAILING))
        chat = self.ws.create_conversation("nursery")["id"]
        run = self.ws.send(chat, "How would we reproduce the tag spacing issue without fixing it?")
        self.assert_routed_as_a_change(run)  # This scripted router answers every message with a change.


if __name__ == "__main__":
    unittest.main()
