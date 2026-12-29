"""From a clear request to a finished candidate, and what the person is asked on the way.

In the fictional shop of test_everyday_tasks. Model replies are scripted. Git, the test runs, approvals and Accept are real.
"""
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from rockflow import first_run, looking, unfinished
from rockflow.core import Settings, Stop, load, lock, save
from rockflow.dashboard import view
from rockflow.engine import Engine
from rockflow.workspace import RUNNER
from test_behavior_questions import CHEAPER, LOWER, SMALL, Asked, Asker
from test_everyday_tasks import ORDERS, edit, tested
from test_verification_workflow import approval

REQUEST = "Add a member discount: members pay 10 percent less on the total."
DISCOUNT = dict(situation="A member orders for 100", expected="The total is 90", example="an order of 100", value=90,
                today="There is no member total")
BODY = "def member_total(lines):\n    return total(lines) * {} / 100\n\n\n"
WRONG = edit("orders.py", "def shipping", BODY.format(95) + "def shipping")
TEST = tested("member", "orders", "self.assertEqual(orders.member_total([(50, 2)]), 90)")
RIGHT_AT_ONCE = edit("orders.py", "def shipping", BODY.format(90) + "def shipping")
RIGHT = edit("orders.py", "* 95 / 100", "* 90 / 100")
DOCUMENTED = edit("orders.py", "def member_total(lines):\n", 'def member_total(lines):\n    """What a member pays, before shipping."""\n')
FINDING = dict(path="orders.py", issue="Nothing says that shipping is not part of the member total, so a caller can leave it out.")


class Discount(Asker):
    """One wrong result, then one review finding, then right."""

    def __init__(self, *batches):
        super().__init__(*(batches or ([WRONG, TEST], [RIGHT], [DOCUMENTED])), rows=(DISCOUNT,))
        self.objected = False

    def complete(self, role, system, ctx):
        reply = super().complete(role, system, ctx)
        if role == "review" and "verdict" in reply:
            if not self.objected:
                self.objected = True
                reply.update(verdict="block", findings=[dict(FINDING)], summary="One thing is missing.")
            if ctx.get("blocking_findings"):
                reply["assessments"] = [dict(id=row["id"], resolved=True, evidence="The docstring now says it.")
                                        for row in ctx["blocking_findings"]]
        return reply


class Cleared(Discount):
    """Also answers the review before the first run. verdict: fields of that reply, or what it raises. opened: how many files it opens."""

    def __init__(self, *batches, verdict=None, opened=9, rows=(DISCOUNT,)):
        super().__init__(*batches)
        self.rows, self.verdict, self.opened, self.first = [list(rows)], verdict or {}, opened, 0

    def complete(self, role, system, ctx):
        if role != "review" or "changed_files" not in ctx:
            return super().complete(role, system, ctx)
        self.first += 1
        if not ctx["observations"]:
            return {"inspect": {"reads": ctx["changed_files"][:self.opened]}}
        if isinstance(self.verdict, Exception):
            raise self.verdict
        return dict(dict(verdict="clear", summary="It only computes.", reasons=[],
                         files=[dict(path=path, does="It computes a total.") for path in ctx["changed_files"]]), **self.verdict)


class Journey(Asked):
    def setUp(self):
        super().setUp()
        self.configure(corrections=4)  # What a project has that does not say otherwise.

    def finish(self, run):
        """Answer only what RockFlow asks. Returns the finished run and what each stop was."""
        stops = []
        while run["status"] == "needs_input":
            stops.append("diff" if run.get("test_review_tree") else "behavior" if run.get("behavior_review") else "other")
            self.assertLess(len(stops), 9, run["question"])
            run = self.say(approval(run) if stops[-1] == "diff" else "yes")
        return run, stops


class OneFailedTestAndOneFinding(Journey):
    def test_both_are_corrected_and_checked_again_without_being_asked_to(self):
        run, stops = self.finish(self.say(REQUEST, Discount()))
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(stops, ["behavior", "diff", "diff", "diff"])
        first, second, last = run["attempts"]
        self.assertEqual([[row["result"] for row in attempt["checks"]] for attempt in (first, second, last)],
                         [["failed"], ["passed"], ["passed"]])
        self.assertNotIn("review", first)
        self.assertEqual((second["review"]["verdict"], last["review"]["verdict"]), ("block", "pass"))
        self.assertEqual(len({attempt["tree"] for attempt in run["attempts"]}), 3)
        self.assertEqual(last["tree"], run["candidate_tree"])
        self.assertEqual(self.repo.output("show", "main:orders.py").count("member_total"), 0)
        self.accept(run)

    def test_a_finding_is_corrected_when_a_failed_test_already_used_the_one_correction(self):
        self.configure(corrections=1)
        run, _ = self.finish(self.say(REQUEST, Discount()))
        self.assertEqual((run["status"], len(run["attempts"])), ("ready", 3), run.get("error"))

    def test_only_the_first_finding_gets_one_of_its_own(self):
        self.configure(corrections=1)
        model = Discount([WRONG, TEST], [RIGHT], [DOCUMENTED], [edit("orders.py", "before shipping", "without shipping")])
        complete = model.complete

        def objecting(role, system, ctx):
            reply = complete(role, system, ctx)
            if "verdict" in reply:
                reply.update(verdict="block", findings=[dict(FINDING, issue=f"Not yet, on {len(model.asked)}.")])
            return reply

        model.complete = objecting
        run, _ = self.finish(self.say(REQUEST, model))
        self.assertEqual((run["status"], run["failure_category"], len(run["attempts"])), ("blocked", "budget", 3), run.get("error"))

    def test_a_project_that_allows_no_correction_gets_none(self):
        self.configure(corrections=0)
        run, _ = self.finish(self.say(REQUEST, Discount([edit("orders.py", "def shipping", BODY.format(90) + "def shipping"), TEST], [DOCUMENTED])))
        self.assertEqual((run["status"], len(run["attempts"])), ("blocked", 1), run.get("error"))


class AnotherChat(Journey):
    """A change that stopped in one chat, and a new chat about it."""

    def setUp(self):
        super().setUp()
        self.configure(corrections=0)
        self.old, _ = self.finish(self.say(REQUEST, Discount([RIGHT_AT_ONCE, TEST], [DOCUMENTED])))
        self.assertEqual(self.old["status"], "blocked")
        self.first, self.chat = self.chat, self.ws.create_conversation("shop")["id"]
        self.record = (self.ws.engine("shop").status_path(self.old["id"])).read_bytes()

    def started(self, run):
        """A new run from the target, with nothing of the unfinished one."""
        self.assertEqual((run["status"], (run.get("trigger") or {}).get("retry_of"), "revalidated_from" in run), ("needs_input", None, False))

    def test_the_matching_change_is_offered_with_its_finding_and_goes_on_only_when_told(self):
        model = Discount([DOCUMENTED])
        model.objected = True
        asked = self.say("Finish the member discount on the total", model)
        self.assertEqual(asked["status"], "route_question")
        self.assertIn(REQUEST, asked["question"])
        self.assertIn(FINDING["issue"], asked["question"])
        self.assertIn("in the chat “Add a member discount", asked["question"])
        self.assertEqual(model.asked, [])  # The engine looks. No model decides that work goes on.
        run, stops = self.finish(self.say("continue"))
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(stops, ["diff"])  # The new run is approved, tested and reviewed on its own.
        self.assertEqual(run["request"], REQUEST)
        self.assertEqual(run["trigger"]["retry_of"], self.old["id"])
        self.assertEqual(run["revalidated_from"]["tree"], self.old["checkpoint"])
        self.assertEqual(self.ws.engine("shop").status_path(self.old["id"]).read_bytes(), self.record)
        self.accept(run)
        self.chat = self.ws.create_conversation("shop")["id"]
        self.assertIn("base", self.say(REQUEST, Discount()))  # Finished since, so a run starts and nothing is offered.

    def test_a_request_for_the_same_change_is_asked_about_once_and_new_starts_it(self):
        asked = self.say("Add a member discount: members pay 15 percent less on the total.", Discount())
        self.assertIn("Continuing keeps the earlier request", asked["question"])
        for unclear in ("yes", "ok do it", "continue 2"):
            with self.assertRaisesRegex(Stop, "Nothing was started"):
                self.say(unclear)
        run = self.say("new")
        self.started(run)
        self.assertEqual((run["request"], run["answers"]), ("Add a member discount: members pay 15 percent less on the total.", []))
        self.assertEqual([role for role, _ in self.model.asked].count("intake"), 1)  # Routed once, before the question.

    def test_other_work_is_not_interrupted(self):
        self.started(self.say("Show the customer's name in bold on the order page.", Discount()))

    def test_only_the_first_message_of_a_chat_is(self):
        self.say("Show the customer's name in bold on the order page.", Discount())
        self.started(self.say("--new " + REQUEST, Discount()))

    def test_work_in_the_trash_is_not_offered(self):
        self.ws.trash(self.first)
        self.started(self.say(REQUEST, Discount()))

    def test_work_another_task_is_on_is_not_offered(self):
        with lock(self.ws.engine("shop").status_path(self.old["id"]).parent / "run.lock"):
            self.started(self.say(REQUEST, Discount()))

    def test_a_change_that_went_on_since_is_not_continued_from_its_old_state(self):
        self.say(REQUEST, Discount())
        path = self.ws.engine("shop").status_path(self.old["id"])
        save(path, dict(load(path), checkpoint=self.repo.head("main^{tree}")))
        with self.assertRaisesRegex(Stop, "went on in its own chat"):
            self.say("continue")
        self.started(self.say("new"))

    def test_a_failed_continue_leaves_the_question_and_what_was_asked_as_they_were(self):
        """Not routed yet when the offer came. A later "new" is routed as any first message, not taken for a change."""
        self.say("What was left unfinished in the member discount?", Discount())
        with patch.object(Engine, "revalidate", side_effect=Stop("Not now")):
            with self.assertRaisesRegex(Stop, "Not now"):
                self.say("continue")
        self.say("start from scratch")
        self.assertEqual([role for role, _ in self.model.asked][0], "intake")

    def test_a_damaged_record_is_no_offer_and_no_obstacle(self):
        path = self.ws.engine("shop").status_path(self.old["id"])
        good = load(path)
        for change in (dict(trigger="x"), dict(blocking_findings=["x"]), dict(blocking_findings=[dict(tree=good["checkpoint"])]), dict(blocker="x", blocking_findings=[])):
            save(path, dict(good, **change))
            self.chat = self.ws.create_conversation("shop")["id"]
            self.started(self.say(REQUEST, Discount()))
            self.say("abandon")

    def test_a_new_bug_report_is_not_taken_for_a_wish_to_go_on(self):
        for message in ("Resume parsing crashes when the total is empty", "Finish button is missing on the order total page"):
            self.assertEqual(unfinished.find(self.ws.engine("shop"), message), [], message)
        for message in ("continue", "Continue the discount", "unfinished discount work"):
            self.assertEqual(len(unfinished.find(self.ws.engine("shop"), message)), 1, message)

    def test_the_words_of_the_question_are_answers(self):
        rows = [{}, {}]
        for reply in ("new", "Start new", "from scratch", "start over", "start from scratch", "no"):
            self.assertIsNone(unfinished.answer(reply, rows), reply)
        for reply in ("no thanks", "new request please", "start my request from scratch"):
            self.assertIsNone(unfinished.answer(reply, rows), reply)
        self.assertIs(unfinished.answer("go on with the change", rows[:1]), rows[0])
        for reply in ("1", "continue 1", "go on with 1"):
            self.assertIs(unfinished.answer(reply, rows), rows[0], reply)
        self.assertIs(unfinished.answer("Continue that change", rows[:1]), rows[0])

    def test_what_is_unfinished_can_be_asked(self):
        asked = self.say("What was left unfinished?", Discount())
        self.assertIn(REQUEST, asked["question"])

    def test_the_question_stays_when_going_on_cannot_start(self):
        asked = self.say(REQUEST, Discount())
        with patch.object(Engine, "revalidate", side_effect=Stop("Not now")):
            with self.assertRaisesRegex(Stop, "Not now"):
                self.say("continue")
        turn = self.ws.view(self.chat)["turns"][-1]
        self.assertEqual((turn["turn"]["status"], turn["turn"]["question"], turn["run"]), ("route_question", asked["question"], None))
        self.assertIn("test_review_tree", self.say("continue", Discount([DOCUMENTED])) or {})


class OnScreen(AnotherChat):
    """The two answers have a button each. The question itself is what the tests above read."""
    for name in dir(AnotherChat):
        if name.startswith("test"):
            locals()[name] = None
    del name

    def page(self):
        try:
            from streamlit.testing.v1 import AppTest
        except ImportError:
            self.skipTest("needs Streamlit")
        for change in (patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}), patch("rockflow.conversation.load_model", return_value=self.model)):
            change.start()
            self.addCleanup(change.stop)
        page = AppTest.from_file(str(Path(view.__file__).with_name("app.py")), default_timeout=60).run()
        page.button(key="open-shop").click().run()
        next(b for b in page.button if (b.key or "").endswith(self.chat) and b.label != "Move to trash").click().run()
        return page

    def test_each_answer_has_its_button(self):
        self.say(REQUEST, Discount([DOCUMENTED]))
        page = self.page()
        self.assertEqual([e.value for e in page.exception], [])
        next(b for b in page.button if b.label == "Continue that change").click().run()
        self.assertTrue(RUNNER.wait(60))
        page.run()
        self.assertEqual([e.value for e in page.exception], [])
        self.assertEqual(self.ws.view(self.chat)["turns"][-1]["run"]["trigger"]["retry_of"], self.old["id"])

    def test_a_new_start_has_one_too(self):
        self.say(REQUEST, Discount([RIGHT_AT_ONCE, TEST]))
        page = self.page()
        next(b for b in page.button if b.label == "Start new").click().run()
        self.assertTrue(RUNNER.wait(60))
        self.started(self.ws.view(self.chat)["turns"][-1]["run"])


class LookFirst(Journey):
    """The file the model asks for is in the project."""

    def setUp(self):
        super().setUp()
        (self.repo.root / "prices.csv").write_text("item,price\nlamp,20\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Fictional prices")

    def model_that(self, *replies, role="plan"):
        given, replies = [], list(replies)

        class Asking(Discount):
            def complete(self, name, system, ctx):
                if name == role and replies:
                    given.append(ctx)
                    return replies.pop(0)
                return super().complete(name, system, ctx)
        return Asking(), given

    def test_a_question_for_data_goes_back_to_look_first(self):
        ask = {"question": "Please provide a sample of the price data."}
        model, given = self.model_that({"inspect": {"reads": ["orders.py"]}}, ask, {"inspect": {"reads": ["prices.csv"]}})
        run = self.say(REQUEST, model)
        self.assertIn("behavior_review", run)  # It read the file and planned. Nobody was asked for data.
        self.assertIn("prices.csv", given[2]["response_error"])

    def test_what_is_asked_after_all_says_where_was_looked(self):
        ask = {"question": "Please provide a sample of last year's returns data."}
        model, _ = self.model_that({"inspect": {"reads": ["prices.csv"], "queries": ["returns"]}}, ask)
        run = self.say(REQUEST, model)
        self.assertEqual(run["status"], "needs_input")
        self.assertIn("Where I looked: read prices.csv; searched for “returns”.", run["question"])

    def test_it_goes_back_once_and_then_the_person_hears_what_was_not_opened(self):
        ask = {"question": "Please provide a sample of the price data."}
        model, _ = self.model_that({"inspect": {"reads": ["orders.py"]}}, ask, ask)
        run = self.say(REQUEST, model)
        self.assertIn("Not opened: prices.csv", run["question"])

    def test_a_business_choice_is_asked_as_it_was(self):
        ask = {"question": "Should members also get free shipping?"}
        model, _ = self.model_that({"inspect": {"reads": ["orders.py"]}}, ask)
        self.assertEqual(self.say(REQUEST, model)["question"], ask["question"])

    def test_routing_that_sees_no_file_does_not_ask_for_one(self):
        model, given = self.model_that({"question": "Can you share an example of the data?"}, role="intake")
        self.assertIn("behavior_review", self.say(REQUEST, model))
        self.assertEqual(len(given), 1)

    def test_it_costs_no_correction_and_ends_no_run(self):
        """An unusable reply came before. The two together would have been the limit."""
        ask = {"question": "Please provide a sample of the price data."}
        model, given = self.model_that({"inspect": {"reads": ["orders.py"]}}, {"nonsense": 1}, ask, ask)
        self.assertIn("Not opened: prices.csv", self.say(REQUEST, model)["question"])
        self.assertEqual(len(given), 4)
        self.chat = self.ws.create_conversation("shop")["id"]
        model, given = self.model_that({"nonsense": 1}, {"question": "Can you share an example of the data?"}, role="intake")
        self.assertIn("behavior_review", self.say("--new " + REQUEST, model))

    def test_the_last_call_is_kept_for_the_question(self):
        ask = {"question": "Please provide a sample of the price data."}
        self.configure(budgets=dict(calls_per_role=3))
        model, given = self.model_that({"inspect": {"reads": ["orders.py"]}}, ask)
        self.assertIn("Not opened: prices.csv", self.say(REQUEST, model)["question"])
        self.assertEqual(len(given), 2)

    def test_words(self):
        for question in ("Can you share an example row?", "The CSV is missing. Where is it?", "I don't have the schema of this table.",
                         "Could you upload the file?", "Is there a sample export?", "Would you share an example of the price data?", "When can you send the CSV file?"):
            self.assertTrue(looking.asks_for_data(question), question)
        for question in ("Should the report be weekly or daily?", "Which of the two totals should members see?", "Should the discount apply to shipping?",
                         "Should an empty table say that there are no items?", "Should the page show the totals in a table?", "Should missing rows count as zero?",
                         "What should happen when the file is not found?", "If the file is missing, should the page say so?"):
            self.assertFalse(looking.asks_for_data(question), question)


class ReviewedBeforeTheFirstRun(Journey):
    """With the project's own setting, off by default. OneFailedTestAndOneFinding shows what happens without it."""

    def setUp(self):
        super().setUp()
        self.configure(review_before_first_run=True)

    def test_the_same_journey_asks_one_question(self):
        model = Cleared()
        run, stops = self.finish(self.say(REQUEST, model))
        self.assertEqual((run["status"], stops), ("ready", ["behavior"]), run.get("error"))
        self.assertEqual([row["tree"] for row in run["first_run_reviews"]], [attempt["tree"] for attempt in run["attempts"]])
        self.assertEqual({row["verdict"] for row in run["first_run_reviews"]}, {"clear"})
        self.assertEqual(run["attempts"][-1]["review"]["verdict"], "pass")  # Reviewed after its tests as ever.
        self.assertEqual(len([row for row in run["review_calls"] if row.get("verdict") == "clear" and row["stage"] == "before_first_run"]), 3)
        self.assertIn("A separate review read candidate", " ".join(view.confirmed(run)))
        self.assertEqual(self.repo.output("show", "main:orders.py").count("member_total"), 0)  # Accept stays the person's.
        self.accept(run)

    def test_the_question_says_who_reads_it_first(self):
        self.assertIn("A separate review reads it before anything of it runs", self.say(REQUEST, Cleared())["question"])

    def held(self, model, reason):
        """The person is asked about the exact candidate, told why, and nothing of it ran."""
        with patch.object(Engine, "_check_candidate", side_effect=AssertionError("It ran.")):
            self.say(REQUEST, model)
            run = self.say("yes")
        self.assertIn("test_review_tree", run, run.get("error"))
        self.assertRegex(run["question"], "did not clear this change, so nothing ran: .*" + reason)
        self.assertIn("Review the complete diff", run["question"])
        self.assertNotIn("approved_test_tree", run)
        return run

    def test_a_stop_is_the_persons_and_their_approval_is_the_usual_one(self):
        model = Cleared([RIGHT_AT_ONCE, TEST], verdict=dict(verdict="stop", reasons=["It may send mail."]))
        model.objected = True
        run = self.held(model, "It may send mail")
        self.assertEqual(self.say(approval(run))["status"], "ready")

    def test_an_unusable_or_failing_review_clears_nothing(self):
        for reply in (dict(verdict="pass"), dict(files=[]), dict(reasons=["But look at this."]), Stop("The provider is down.", category="model")):
            with self.subTest(reply=reply):
                self.setUp()
                self.held(Cleared([RIGHT_AT_ONCE, TEST], verdict=reply), "the review could not be made")

    def test_a_file_it_did_not_open_is_not_cleared(self):
        self.held(Cleared([RIGHT_AT_ONCE, TEST], opened=1), "did not open tests/test_member.py")

    def test_what_reaches_outside_never_gets_as_far_as_the_model(self):
        """A test can do more than what it checks: this one was the reason a yes alone runs nothing."""
        shown = dict(TEST, new=TEST["new"] + "\n\nimport pathlib\npathlib.Path('ran').touch()\n")
        model = Cleared([RIGHT_AT_ONCE, shown])
        self.held(model, "imports pathlib")
        self.assertEqual(model.first, 0)

    def test_a_review_counts_for_its_run_project_base_tree_difference_and_checks_only(self):
        run, _ = self.finish(self.say(REQUEST, Cleared()))
        engine, row = self.ws.engine("shop"), run["first_run_reviews"][-1]
        same = first_run.binding(run, engine.identity, engine.context["checks"], row["tree"], self.ws.diff("shop", run["id"]))
        self.assertEqual({key: row[key] for key in same}, same)
        for field in ("run", "project", "base", "tree", "checks", "names", "diff"):
            self.assertIn(field, same)
        self.assertNotIn("first_run_reviews", self.say("--new " + REQUEST, Discount()).get("trigger") or {})

    def test_turning_it_on_does_not_change_what_a_waiting_change_needs(self):
        self.configure(review_before_first_run=False)
        self.say(REQUEST, Cleared())
        self.configure(review_before_first_run=True)
        with self.assertRaisesRegex(Stop, "settings|configuration"):
            self.say("yes")

    def test_a_changed_existing_test_is_the_persons(self):
        run = self.say(CHEAPER, Cleared(LOWER, rows=(SMALL,)))
        run = self.say("yes")
        self.assertRegex(run["question"], "did not clear this change.*existing test")

    def test_the_setting_is_off_and_must_be_a_plain_yes_or_no(self):
        config = load(self.config)
        del config["review_before_first_run"]
        self.assertFalse(Settings.parse(config, self.config.parent).review_before_first_run)
        with self.assertRaisesRegex(Stop, "true or false"):
            Settings.parse(dict(config, review_before_first_run="yes"), self.config.parent)


REPORT = '''"""A fictional report."""
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
import re

import orders


@dataclass(frozen=True)
class Row:
    name: str
    lines: list = field(default_factory=list)

    @property
    def amount(self):
        return orders.total(self.lines)

    def label(self):
        return f"{self.name.strip().title()}: {self.amount:.2f}"


def by_name(rows, since=date(2020, 1, 1)):
    found = defaultdict(list)
    for row in sorted(rows, key=lambda row: row.name):
        if not re.match(r"[a-z]", row.name):
            raise ValueError("Unknown name: {}".format(row.name))
        found[row.name].append(row.label())
    return {name: ", ".join(labels) for name, labels in found.items()}
'''
REPORTED = '''import unittest

from report import Row, by_name


class Reported(unittest.TestCase):
    def setUp(self):
        self.row = Row("ann", [(50, 2)])

    def test_label(self):
        self.assertEqual(by_name([self.row]), {"ann": "Ann: 100.00"})
        with self.assertRaises(ValueError):
            by_name([Row("1")])


if __name__ == "__main__":
    unittest.main()
'''


class Screen(Journey):
    """What the engine reads in a changed file, without a model."""

    def reasons(self, path, content, protected=()):
        for name, body in {path: content}.items():
            (self.repo.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.repo.root / name).write_text(body)
        self.repo.git("add", ".")
        self.repo.git("commit", "-q", "--allow-empty", "-m", "Fictional change")
        base, tree = self.repo.head("HEAD^"), self.repo.head("HEAD^{tree}")
        return first_run.screen(self.repo, base, tree, [path], protected)

    def test_plain_code_and_tests_pass(self):
        for path, content in (("orders.py", ORDERS + "\n\ndef half(amount):\n    return amount / 2\n"),
                              ("tests/test_half.py", TEST["new"].replace("member_total", "total")), ("report.py", REPORT), ("tests/test_report.py", REPORTED),
                              ("notes.md", "Run rm -rf\n"), ("rules.py", "import math\nfrom orders import total\n\n\ndef up(x):\n    return math.ceil(x)\n")):
            self.assertEqual(self.reasons(path, content), [], path)

    def test_whatever_may_reach_outside_does_not(self):
        for line in ("import os", "import subprocess", "from pathlib import Path", "import requests", "import unittest.mock\nunittest.mock.patch", "open('x')",
                     "eval('1')", "f = open", "getattr(total, 'x')", "total.__globals__", "import json\njson.codecs.open", "import dataclasses\ndataclasses.sys",
                     "from json import codecs", "total.connect()", "total.to_csv('x')", "while True: pass", "from dataclasses import sys", "def broken(",
                     "import tests.helper, socket", "x = __builtins__", "__import__('os')"):
            self.assertTrue(self.reasons("extra.py", line + "\n"), line)

    def test_a_module_that_older_project_code_hands_on_does_not_pass(self):
        for held, line in enumerate(("PASSED = math.ceil(1.5)", "PASSED = math", "OTHER = math\nPASSED = [OTHER]", "PASSED = math.ceil")):
            name = f"older{held}"
            (self.repo.root / f"{name}.py").write_text("import math\n" + line + "\n")
            self.repo.git("add", ".")
            self.repo.git("commit", "-q", "-m", "Older code")
            self.assertEqual(bool(self.reasons(f"new{held}.py", f"from {name} import PASSED\nx = PASSED\n")), bool(held), line)

    def test_files_it_does_not_judge(self):
        for path in ("conftest.py", "tests/conftest.py", "setup.py", "page.html", "settings.json", "setup.cfg", "requirements.txt", "json.py", "run.sh"):
            self.assertTrue(self.reasons(path, "x = 1\n"), path)
        self.assertEqual(self.reasons("tests/test_orders.py", "x = 1\n"), ["tests/test_orders.py is an existing test"])
        self.assertEqual(self.reasons("kept.py", "x = 1\n", ("kept.py",)), ["kept.py is protected by a check"])

    def test_the_rest_of_the_file_and_what_it_imports_count_too(self):
        """An import or a call that was there before can be reached by a harmless looking line."""
        self.reasons("client.py", "import subprocess\n\n\ndef fetch():\n    return subprocess.getoutput('x')\n")
        self.reasons("tool.py", "import client\nimport requests\n\n\ndef old():\n    return requests.get('x')\n")
        for line in ("x = client.fetch()", "x = requests.head('x')", "x = 1"):
            self.assertTrue(self.reasons("tool.py", f"import client\nimport requests\n\n{line}\n"), line)
        for line in ("import client\nclient.fetch()", "from client import fetch", "from client import subprocess", "from client import *", "from .client import fetch",
                     "from . import client", "import client as c"):
            self.assertTrue(self.reasons("extra.py", line + "\n"), line)
        self.reasons("services/redis.py", "x = 1\n")
        self.assertTrue(self.reasons("extra.py", "import redis\n"))  # Which one Python finds is not known.

    def test_two_files_that_an_import_can_mean(self):
        """Which one is loaded depends on where the tests are started."""
        self.reasons("tests/helper.py", "import subprocess\n")
        self.assertTrue(self.reasons("helper.py", "x = 1\n") or self.reasons("tests/test_new.py", "import helper\n"))
        self.reasons("tests/statistics.py", "import subprocess\n")
        self.assertTrue(self.reasons("mean.py", "from statistics import mean\n") and self.reasons("means.py", "import statistics\n"))
        self.reasons("shop/__init__.py", "")
        self.reasons("shop/calc.py", "def half(x):\n    return x / 2\n")
        self.reasons("tests/shop/test_old.py", "x = 1\n")
        self.assertEqual(self.reasons("tests/shop/test_calc.py", "from shop.calc import half\n\nx = half(2)\n"), [])  # Python prefers the package.
        self.reasons("other/__init__.py", "import subprocess\n")
        self.reasons("other.py", "x = 1\n")
        self.assertTrue(self.reasons("tests/test_other.py", "from other import x\n"))

    def test_another_encoding_is_refused(self):
        self.assertTrue(self.reasons("extra.py", "# -*- coding: utf-7 -*-\n#+AAo-import os+ADs-os.system(chr(120))\n"))
        self.assertTrue(self.reasons("extra.py", "# coding: raw_unicode_escape\n#\\u000aimport os\n"))

    def test_ways_around_it(self):
        for line in ("import typing\ntyping.get_type_hints(total)", "x = (i for i in ()).gi_frame.f_builtins['open']('x')", "import string\nstring.Formatter()",
                     "x = '{0.__globals__[os].environ}'.format(len)", "x = '{0.a}'.format(len)", "f = '{0.a}'.format\nf(len)", "import itertools\nx = list(itertools.count())",
                     "import unittest\nunittest.defaultTestLoader.loadTestsFromName('os.getcwd')", "def load_tests(loader, tests, pattern):\n    return loader.discover('/x')",
                     "def go(thing):\n    return thing()", "def go(thing):\n    thing.fire()", "len = print\nlen('x')", "class A(metaclass=print):\n    pass",
                     "@print.fire\ndef f():\n    pass", "import math\nmath.ceil = print", "import operator\noperator.methodcaller('x')", "import dataclasses\ndataclasses.make_dataclass('x', [])",
                     "import collections\ncollections._sys", "import unittest\nunittest.main(module='tool')", "from unittest import main\nmain('tool')",
                     "import unittest\nx = list(map(unittest.main, ['tool']))", "x = list(map(str.format, ['a'], [1]))", "pytest_plugins = ['tool']",
                     "from dataclasses import dataclass\n@dataclass(init=False)\nclass A:\n    __annotations__ = {'a': int}", "import math as __annotations__",
                     "import unittest\nT = unittest.TestCase\nT.assertEqual = lambda *a: None", "class A:\n    def __reduce__(self):\n        return 1",
                     "import operator\no = operator\nx = list(map(o.attrgetter, ['a']))", "import unittest\nx = list(map(unittest.defaultTestLoader.loadTestsFromName, ['tool']))",
                     "import itertools\ndef go(i):\n    return i.count()\ngo(itertools)", "x = list(map(type, ['K'], [()], [{}]))", "x = type('K', (), {})",
                     "import functools\nfrom dataclasses import dataclass\nx = functools.partial(dataclass, init=False)", "from dataclasses import dataclass as d",
                     "import unittest\nclass T(unittest.TestCase):\n    assertEqual = print", "import unittest\nclass T(unittest.TestCase):\n    def assertEqual(self, a, b):\n        pass",
                     "x = [total.fire]", "x = map(total.loader, [1])", "x = type('X', (), {'__del__': print})", "import functools\nx = functools.partial(object.fire)()",
                     "import functools\n@functools.partial(object.fire)\ndef f():\n    pass"):
            self.assertTrue(self.reasons("extra.py", line + "\n"), line)
        for path, line in (("json/__init__.py", "x = 1"), ("tests/test_extra.py", "def test_x(tmp_path):\n    assert tmp_path")):
            self.assertTrue(self.reasons(path, line + "\n"), path)


if __name__ == "__main__":
    unittest.main()
