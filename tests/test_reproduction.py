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
import time
from pathlib import Path
import unittest
from unittest.mock import patch

from rockflow import verification as V
from rockflow.conversation import REPRODUCE_ONLY, REPRODUCTION_OFFER, clarifications
from rockflow.core import Check, Settings, Stop, load, save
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
    """The nursery implementer; routing is counted, because a reproduction is routed without a routing call."""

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

    def offer(self, chat, request):
        """A request whose words offer a reproduction: RockFlow asks, without any model call, and starts nothing."""
        asked = self.ws.send(chat, request)
        self.assertEqual((asked["status"], asked.get("question")), ("route_question", REPRODUCTION_OFFER),
                         asked.get("error"))
        self.assertEqual((self.model.routed, self.model.implement_calls), (0, 0))
        return asked

    def confirmed(self, chat, request):
        """The offer, then the operator's explicit reply."""
        self.offer(chat, request)
        return self.ws.send(chat, "reproduce only")

    def reproduce(self, content=FAILING, request=REPRODUCE):
        self.use(dict(path=NEW, old="", new=content))
        chat = self.ws.create_conversation("nursery")["id"]
        pending = self.confirmed(chat, request)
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
                run = self.confirmed(chat, REPRODUCE)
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
                    engine.change(REPRODUCE, reproduction=True, **kwargs)
                self.assertEqual((str(caught.exception), caught.exception.category), (REPRODUCTION_ALONE, "unsupported"))
        self.assert_target_unchanged()

    def test_an_approval_of_an_earlier_tree_runs_nothing(self):
        self.use(dict(path=NEW, old="", new=FAILING))
        chat = self.ws.create_conversation("nursery")["id"]
        pending = self.confirmed(chat, REPRODUCE)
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
    def test_only_words_that_ask_to_reproduce_without_a_fix_offer_a_reproduction(self):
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

    def test_the_words_only_offer_a_reproduction(self):
        """Words cannot tell "only reproduce it" from "reproduce it first, then fix it", or a request from a question:
        all of these are offered one, and the operator's reply decides (Routing)."""
        for request in (
                "Reproduce the tag bug with a failing test first; don't fix it yet. Once it fails, make format_tag "
                "strip the spaces.",
                "Reproduce the label bug, then correct format_label so it returns the label in capitals. Don't fix "
                "the other issues.",
                "- Reproduce the tag bug with a failing test, don't fix it yet.\n- Patch format_tag.\n- Run the suite.",
                "How would we reproduce the tag spacing issue without fixing it?",
                "Explain how to reproduce the tag spacing bug without fixing it.",
                "Reproduce the tag bug with a failing test. Do not fix anything.",
                "Reproduce the tag bug, don\u2018t fix it.",
                "Reproduce the tag bug, don\u02bct fix it.",
                "Reproduce the tag bug but don't try to fix it."):
            with self.subTest(request):
                self.assertTrue(V.reproduction_request(request))
        for request in ("Fix the export crash. Reproduce it with a unit test that uses no fixtures.",
                        "Reproduce the tag bug and make it pass.",
                        "Reproduce the issue where totals are not correctly rounded, then fix it.",
                        "Reproducible crash: the parser does not correctly handle tabs. Please fix it."):
            with self.subTest(request):
                self.assertFalse(V.reproduction_request(request))

    def test_only_the_words_the_offer_asks_for_start_a_reproduction(self):
        for reply in ("reproduce only", "Reproduce only.", "Reproduce only, please.", "Yes, reproduce only",
                      "'reproduce only'", "reproduce-only", "reproduce  only", "REPRODUCE ONLY!"):
            with self.subTest(reply):
                self.assertTrue(REPRODUCE_ONLY.fullmatch(reply))
        for reply in ("yes", "ok", "Reproduce it", "don't reproduce only", "reproduce only the parser bug",
                      "No, fix it as described.", "Implement option 1"):
            with self.subTest(reply):
                self.assertFalse(REPRODUCE_ONLY.fullmatch(reply))

    def test_the_offer_reply_is_no_clarification(self):
        answers = [{"question": REPRODUCTION_OFFER, "answer": "No, fix it.", "about": "reproduction"},
                   {"question": "Which label?", "answer": "The tag."},
                   {"question": "Which case?", "answer": "Upper."}]
        self.assertEqual(clarifications(answers), answers[1:])
        finished = []

        class Record:
            state = {"answers": answers}

            @staticmethod
            def finish(status, **fields):
                finished.append((status, fields["question"]))

        Engine._question(Record, "Which file?")  # Two clarifications so far: a third may be asked.
        self.assertEqual(finished, [("needs_input", "Which file?")])
        Record.state = {"answers": answers + [{"question": "Which file?", "answer": "labels.py"}]}
        with self.assertRaisesRegex(Stop, "clarification budget"):
            Engine._question(Record, "Which line?")

    def test_reading_the_words_takes_linear_time(self):
        for request in ("Reproduce" + " " * 32000 + "x", "Reproduce " + "do not " * 4000, "Reproduce, then " * 2000,
                        "Reproduce " + "no " * 8000 + "fix"):
            started = time.monotonic()
            V.reproduction_request(request)
            self.assertLess(time.monotonic() - started, 0.5)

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
    """Words only offer a reproduction. Any reply but "reproduce only" routes the message through the routing call as
    before, and a message whose words offer none is routed at once."""

    def assert_routed_as_a_change(self, run):
        self.assertEqual(self.model.routed, 1, run.get("error"))
        state = self.ws.engine("nursery").status(run["id"])
        self.assertNotIn("reproduction_request", state)
        self.assertNotIn("reproduction", state)
        self.assertNotIn("Reproduction run", (run.get("error") or "") + (run.get("question") or ""))
        self.assertNotIn("A reproduction only adds new test modules", run.get("error") or "")

    def test_a_test_first_fix_request_is_offered_and_any_other_reply_routes_it_as_a_fix(self):
        self.use(SOURCE_EDIT, dict(path=NEW, old="", new=FAILING))
        chat = self.ws.create_conversation("nursery")["id"]
        self.offer(chat, "Reproduce the label bug with a failing test first; don't fix it yet. Once it fails, make "
                         "format_label return the label in capitals.")
        run = self.ws.send(chat, "No, fix it as described.")
        self.assert_routed_as_a_change(run)
        self.assertIn(SOURCE, self.ws.engine("nursery").status(run["id"])["plan"]["paths"])

    def test_a_question_is_offered_and_any_other_reply_routes_it(self):
        self.use(dict(path=NEW, old="", new=FAILING))
        chat = self.ws.create_conversation("nursery")["id"]
        self.offer(chat, "How would we reproduce the tag spacing issue without fixing it?")
        run = self.ws.send(chat, "Just answer the question.")
        self.assert_routed_as_a_change(run)  # This scripted router answers every message with a change.

    def test_a_reply_that_names_an_option_is_routed_as_a_selection(self):
        self.use(dict(path=NEW, old="", new=FAILING))
        chat = self.ws.create_conversation("nursery")["id"]
        self.offer(chat, REPRODUCE)
        asked = self.ws.send(chat, "Implement option 1")  # There is no answer to choose from here.
        self.assertEqual(asked["status"], "route_question", asked.get("error"))
        self.assertNotEqual(asked.get("question"), REPRODUCTION_OFFER)
        self.assertNotIn("A reproduction is a request of its own", asked.get("error") or "")
        self.assertEqual((self.model.routed, self.model.implement_calls), (0, 0))

    def test_a_fix_request_whose_words_offer_nothing_is_routed_at_once(self):
        self.use(SOURCE_EDIT, dict(path=NEW, old="", new=FAILING))
        chat = self.ws.create_conversation("nursery")["id"]
        run = self.ws.send(chat, 'Fix labels.format_label so that it returns the label in capitals. Add a test that '
                                 'reproduces it first; it needs no fixtures.')
        self.assert_routed_as_a_change(run)
        self.assertIn(SOURCE, self.ws.engine("nursery").status(run["id"])["plan"]["paths"])

    def test_do_not_fix_anything_reproduces_on_the_explicit_reply(self):
        pending, run, chat = self.reproduce(request="Reproduce the tag bug with a failing test. Do not fix anything.")
        self.assertTrue(pending["question"].startswith("Reproduction run: nothing has run."), pending["question"])
        self.assert_evidence_only(run, chat, "defect_reproduced")

    def test_the_command_line_reproduces_only_with_its_flag(self):
        from rockflow.__main__ import main
        from rockflow.engine import REPRODUCTION_MODE
        for flag, expected in ((["--reproduce-only"], REPRODUCTION_MODE), ([], None)):
            with self.subTest(flag=flag):
                self.use(dict(path=NEW, old="", new=FAILING))
                engine = Engine(Settings.parse(load(self.config), self.config.parent), self.model)
                shown = []
                with patch("rockflow.__main__.project", return_value=engine), \
                        patch("rockflow.__main__.show_change", side_effect=lambda _, state: shown.append(state) or 0):
                    main(["--config", str(self.config), "change", REPRODUCE] + flag)
                self.assertEqual(engine.status(shown[0]["id"]).get("reproduction_request"), expected)

    def test_the_engine_never_infers_a_reproduction_from_words(self):
        self.use(SOURCE_EDIT, dict(path=NEW, old="", new=FAILING))
        engine = Engine(Settings.parse(load(self.config), self.config.parent), self.model)
        request = 'Reproduce the tag bug: labels.format_tag(" MOSS ") should return "moss". Do not fix it.'
        self.assertTrue(V.reproduction_request(request))
        state = engine.status(engine.change(request)["id"])
        self.assertNotIn("reproduction_request", state)
        self.assertNotIn("reproduction", state)
        self.assertIn(SOURCE, state["plan"]["paths"])  # An ordinary change: no reproduction scope was applied.

if __name__ == "__main__":
    unittest.main()
