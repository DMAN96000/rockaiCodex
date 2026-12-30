"""RockFlow asks once, in plain words, what a new or changed test should check, and holds the work to the answer.

In the fictional shop of test_everyday_tasks. Model replies are scripted. Git, the test runs, approvals and Accept are real.
"""
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from rockflow import behaviors, items as contract, requested_checks
from rockflow.conversation import Conversation
from rockflow.core import Stop, load, save
from rockflow.dashboard import view
from rockflow.engine import Engine, _digest
from rockflow.git import GitRepo
from rockflow.workspace import RUNNER
import test_everyday_tasks as everyday
from clean_chats import without_offers
from test_everyday_tasks import TESTS, Engineer, edit, tested
from test_verification_workflow import approval

GIFT = '\n\ndef gift_note(name):\n    return "A gift from " + name\n'
GIFT_TEST = '\n    def test_gift_note(self):\n        self.assertEqual(orders.gift_note("Ada"), "A gift from Ada")\n'
REQUEST = "An order of exactly 50 is charged shipping. It should ship free."
FIX = edit("orders.py", "amount > 50", "amount >= 50")
SHOWN = tested("limit", "orders", "self.assertEqual(orders.shipping(50), 0)")
FREE = dict(situation="A customer orders for exactly 50", expected="Shipping is free", example="an order of 50", value=0,
            today="Shipping costs 5")
CHEAPER = "Small orders should pay 4 for shipping instead of 5."
OLD, NEW = "self.assertEqual(orders.shipping(20), 5)", "self.assertEqual(orders.shipping(20), 4)"
LOWER = [edit("orders.py", "else 5", "else 4"), edit("tests/test_orders.py", OLD, NEW)]
SMALL = dict(situation="A small order is shipped", expected="Shipping costs 4", example="an order of 20", value=4, old_value=5,
             changes_test="tests/test_orders.py::Orders.test_small_orders_pay_shipping")


class Asker(Engineer):
    """edits: one batch per implementation, the last one repeated. rows: the behaviors of each plan, likewise."""

    def __init__(self, *batches, rows=(FREE,), judge=None, paths=None):
        super().__init__(batches[0])
        self.batches, self.rows = list(batches), list(rows) if rows and isinstance(rows[0], list) else [list(rows)]
        self.judge, self.paths, self.asked, self.calls = judge, paths, [], []

    def complete(self, role, system, ctx):
        self.asked.append((role, json.loads(json.dumps(ctx))))
        if ctx.get("observations"):
            self.calls.append(role)
            if role == "implement" and self.calls.count(role) > 1 and len(self.batches) > 1:
                self.batches.pop(0)
                self.edits = self.batches[0]
        reply = super().complete(role, system, ctx)
        if role == "plan" and "paths" in reply:
            reply["behaviors"] = self.rows.pop(0) if len(self.rows) > 1 else self.rows[0]
            reply["paths"] = self.paths or reply["paths"]
        if role == "review" and ctx.get("confirmed_behaviors"):
            self.calls.append(role)
            given = ctx["confirmed_behaviors"]
            reply["behavior_findings"] = [dict(test=name, behavior=given["behaviors"][0]["id"], matches=True, evidence="It asserts it.")
                                          for name in given["tests"]]
            if self.judge:
                reply["behavior_findings"] = self.judge(reply["behavior_findings"])
        return reply

    def last(self, role):
        return [ctx for name, ctx in self.asked if name == role][-1]


class Asked(everyday.EverydayTasks):
    test_every_task_finishes_in_either_wording = None

    def setUp(self):
        super().setUp()
        self.config = self.ws.home.parent / "shop.json"
        self.configure(ask_about_tests=True)
        self.chat = self.ws.create_conversation("shop")["id"]

    def configure(self, **settings):
        save(self.config, dict(load(self.config), **settings))

    def say(self, message, model=None):
        self.model = model or self.model
        with patch("rockflow.conversation.load_model", return_value=self.model):
            return self.ws.send(self.chat, message)

    def through(self, run):
        """Yes to the one question."""
        self.assertIn("behavior_review", run, run.get("error"))
        return self.yes()

    def yes(self, reply="yes"):
        """That answer, then the approval of each exact candidate: without the setting no yes runs a check."""
        run = self.say(reply)
        while run.get("test_review_tree"):
            self.assertFalse(self.ws.engine("shop").cfg.run_checks_after_yes)
            run = self.say(approval(run))
        self.assertEqual("consented_trees" in run, self.ws.engine("shop").cfg.run_checks_after_yes and bool(run["attempts"]))
        return run

    def accept(self, run):
        report = self.ws.acceptance("shop", run["id"], include_diff=True)
        self.assertTrue(report["eligible"], report.get("reason"))
        self.ws.accept("shop", run["id"], run["commit"], preview_id=report["preview_id"])


class BeforeAnyEdit(Asked):
    def test_one_plain_question_and_nothing_written(self):
        run = self.say(REQUEST, Asker([FIX, SHOWN]))
        self.assertEqual((run["status"], run["attempts"]), ("needs_input", []))
        self.assertEqual(run["question"], (
            "Before I change anything: is this what should happen?\n\n**A customer orders for exactly 50**\n"
            "- Expected: Shipping is free\n- Example: an order of 50 → 0\n"
            "- Today: Shipping costs 5 (read from the code, not confirmed)\n\nReply yes, or say what should be different.\n"
            "After a yes RockFlow makes the change and shows it to you before anything of it runs."))
        self.assertNotIn("implement", self.model.calls)
        run = self.yes("Yes, that's right.")
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(self.model.calls.count("plan"), 1)

    def test_no_changed_code_runs_before_the_owner_was_shown_it(self):
        """A yes says what a test should check. The test can still do anything else, with the account's own access."""
        self.configure(corrections=2)
        with tempfile.TemporaryDirectory() as outside:
            marker = Path(outside) / "ran"
            path, old, new = SHOWN["path"], SHOWN["old"], SHOWN["new"]
            shown = dict(path=path, old=old, new=new + f"\n\nimport pathlib\npathlib.Path({str(marker)!r}).touch()\n")
            wrong = edit("orders.py", "amount > 50", "amount >= 50 or amount == 20")
            run = self.say(REQUEST, Asker([wrong, shown], [edit("orders.py", " or amount == 20", "")]))
            self.assertNotIn("runs the project's checks", run["question"])
            run, trees = self.say("yes"), []
            while run.get("test_review_tree"):  # The corrected candidate is another one, so it is shown too.
                self.assertFalse(marker.exists())
                self.assertIn("Review the complete diff", run["question"])
                trees.append(run["test_review_tree"])
                run = self.say(approval(run))
                self.assertTrue(marker.exists())
                marker.unlink()
        self.assertEqual((run["status"], len(set(trees)), trees[-1]), ("ready", 2, run["candidate_tree"]), run.get("error"))
        self.assertNotIn("consented_trees", run)

    def test_an_earlier_versions_yes_does_not_let_a_stopped_run_go_on_unseen(self):
        """It kept the yes as an approval of the exact candidate. Stopped before its checks, that run asks now."""
        def as_before(engine, state):
            state["behavior_consent"] = dict(engine._consent(state), time="earlier")
            return True

        self.say(REQUEST, Asker([FIX, SHOWN]))
        with patch.object(Engine, "_consented", as_before), patch.object(Engine, "_check_candidate", side_effect=KeyboardInterrupt):
            self.say("yes")
        old = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertEqual(old["approved_test_tree"], old["consented_trees"][-1])
        run = self.say("continue")
        self.assertIn("test_review_tree", run, run.get("error"))
        run = self.say(approval(run))  # The owner's own approval of that same candidate counts.
        self.assertEqual(run["status"], "ready", run.get("error"))

    def test_no_question_when_no_test_changes(self):
        run = self.say("Rename the total's argument.", Asker(
            [edit("orders.py", "def total(lines):\n    return sum(price * count for price, count in lines)",
                  "def total(rows):\n    return sum(price * count for price, count in rows)")], rows=()))
        self.assertNotIn("behavior_review", run)
        self.assertTrue(run["attempts"] or run.get("test_review_tree"))

    def test_a_plan_that_adds_a_test_must_say_what_it_checks(self):
        run = self.say(REQUEST, Asker([FIX, SHOWN], rows=([], [FREE])))
        self.assertIn("behavior_review", run)
        run = self.say("--new " + REQUEST, Asker([FIX, SHOWN], rows=([],)))
        self.assertEqual(run["status"], "blocked")
        self.assertIn("without saying what they will check", run["error"])

    def test_technical_words_never_reach_the_owner(self):
        for words in ("See orders.py", "test_limit fails", "`shipping` is 0", "@@ -1 +1 @@", "assertEqual(x, 0)", "blob 0123456789abcdef"):
            with self.subTest(words), self.assertRaisesRegex(Stop, "shown to the project owner"):
                behaviors.read([dict(FREE, expected=words)], (), {"orders.py"})
        behaviors.read([dict(FREE, expected="The export is saved as orders.csv")], (), {"orders.py"})

    def test_a_correction_is_planned_and_asked_again(self):
        self.say(REQUEST, Asker([FIX, SHOWN], rows=([FREE], [dict(FREE, situation="A customer orders for 50 or more")])))
        run = self.say("Yes, but say 50 or more")
        self.assertIn("A customer orders for 50 or more", run["question"])
        self.assertEqual(run["answers"][-1]["answer"], "Yes, but say 50 or more")
        self.assertNotIn("implement", self.model.calls)
        self.assertEqual(self.through(run)["status"], "ready")

    def test_only_a_plain_yes_is_one(self):
        for reply in ("yes", "Yes.", "ok", "that's right", "Yes, exactly", "Looks good!"):
            self.assertTrue(behaviors.yes(reply), reply)
        for reply in ("no", "yes but 5", "yes?", "yesterday", "not right", "ok if it is 5", ""):
            self.assertFalse(behaviors.yes(reply), reply)
        self.assertTrue(behaviors.no("No, leave it"))
        self.assertFalse(behaviors.no("No, it should cost 1", alone=False))  # That is about the behavior.

    def test_a_test_the_plan_did_not_name_is_asked_about_before_it_is_written(self):
        run = self.say(REQUEST, Asker([FIX, SHOWN], rows=([], [FREE])))
        self.assertIn("behavior_review", run)
        model = Asker([FIX, SHOWN], rows=([], [FREE]))
        model.paths = ["orders.py"]
        complete = model.complete

        def later(role, system, ctx):
            if role == "plan" and ctx.get("revision_reason"):
                model.paths = None
            return complete(role, system, ctx)

        model.complete = later
        run = self.say("--new " + REQUEST, model)
        self.assertIn("behavior_review", run)
        self.assertEqual((run["attempts"], run.get("files_modified")), ([], None))
        self.assertEqual(self.through(run)["status"], "ready")

    def test_the_question_can_be_abandoned(self):
        self.say(REQUEST, Asker([FIX, SHOWN]))
        self.assertEqual(self.say("abandon")["status"], "abandoned")

    def test_a_project_can_leave_the_question_out(self):
        self.configure(ask_about_tests=False)
        self.assertIn("test_review_tree", self.say(REQUEST, Asker([FIX, SHOWN], rows=())))


class AskedToSee(Asked):
    """The request itself asks to see the expected behavior before any code: also when the plan adds no test."""
    WANTED = REQUEST + " Show expected behavior before coding."

    def plans(self):
        return self.model.calls.count("plan")

    def test_a_plan_without_a_behavior_is_refused_and_nothing_is_written(self):
        run = self.say(self.WANTED, Asker([FIX], rows=[], paths=["orders.py"]))
        self.assertNotIn("implement", self.model.calls)
        self.assertEqual((run["status"], run.get("attempts")), ("blocked", []))
        self.assertIn("asked to see the expected behavior", run["error"])

    def test_the_corrected_plan_is_shown_and_only_a_yes_starts_the_change(self):
        run = self.say(self.WANTED, Asker([FIX, SHOWN], rows=[[], [FREE]]))
        self.assertEqual(run["status"], "needs_input", run.get("error"))
        self.assertIn("Shipping is free", run["question"])
        self.assertNotIn("implement", self.model.calls)
        run = self.say("yes")
        self.assertIn("test_review_tree", run, run.get("error"))  # The exact change keeps its own approval.
        self.assertEqual(self.model.calls.count("implement"), 1)

    def test_a_behavior_confirmed_in_another_request_is_shown_again(self):
        self.say(REQUEST, Asker([FIX, SHOWN]))
        self.yes()
        known, = behaviors.known(self.ws.engine("shop"))
        self.chat = self.ws.create_conversation("shop")["id"]
        run = self.say(self.WANTED, Asker([FIX, SHOWN], rows=[{"confirmed": known["id"]}]))
        self.assertIn("behavior_review", run, run.get("error"))
        self.assertIn("Shipping is free", run["question"])
        self.assertNotIn("implement", self.model.calls)
        self.assertIn("test_review_tree", self.say("yes"))

    RENAMED = edit("orders.py", "def total(lines):\n    return sum(price * count for price, count in lines)",
                   "def total(rows):\n    return sum(price * count for price, count in rows)")
    SAME = dict(situation="A program adds up an order", expected="The total is the same as today", example="two items of 3", value=6)

    def interrupted(self, asker, replies):
        """The implementer's first replies, by number. After those it answers as scripted."""
        usual, left = asker.complete, list(replies)

        def complete(role, system, ctx):
            if role == "implement" and ctx["observations"] and left:
                asker.calls.append(role)
                return left.pop(0)
            return usual(role, system, ctx)

        asker.complete = complete
        return asker

    def test_a_change_without_a_test_is_shown_and_finishes_after_the_yes(self):
        self.configure(corrections=2)
        run = self.say("Rename the total's argument. Show expected behavior before coding.", Asker([self.RENAMED], rows=[self.SAME]))
        self.assertIn("The total is the same as today", run["question"])
        self.assertIn("No test is planned for this", run["question"])
        self.assertNotIn("implement", self.model.calls)
        run = self.yes()
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(self.model.calls.count("implement"), 1)

    def test_other_ordinary_ways_to_ask_for_it_are_held_to_as_well(self):
        for number, words in enumerate(("Rename the total's argument. Show expected behavior first.",
                                        "Rename the total's argument. Before editing orders.py, show me the expected behavior.",
                                        REQUEST + " Show expected behavior first.")):
            with self.subTest(words):
                self.chat = self.ws.create_conversation("shop")["id"]
                run = self.say(words, Asker([self.RENAMED], rows=[]))
                self.assertNotIn("implement", self.model.calls)
                self.assertEqual((run["status"], run.get("attempts")), ("blocked", []))
                self.assertIn("asked to see the expected behavior", run["error"])

    def routed(self, words, *replies):
        """What the routing call answers, in order. The rest is as scripted."""
        asker = Asker([self.RENAMED], rows=[self.SAME])
        usual, left, self.routing = asker.complete, list(replies), []

        def complete(role, system, ctx):
            if role == "intake":
                self.routing.append(ctx)
                return left.pop(0) if len(left) > 1 else dict(left[0])
            return usual(role, system, ctx)

        asker.complete = complete
        self.chat = self.ws.create_conversation("shop")["id"]
        return self.say(words, asker)

    def test_such_a_request_is_not_answered_as_a_question(self):
        """An answer with an option to discuss would leave nothing to say yes to."""
        analysis, change = {"action": "analysis"}, {"action": "change", "target": "shop"}
        for words in ("Rename the total's argument. Show me the expected behavior before coding.",
                      "Rename the total's argument. Show expected behavior first.",
                      "Can you rename the total's argument? Show me the expected behavior before coding."):
            with self.subTest(words):
                run = self.routed(words, analysis, change)
                self.assertIn("asks for a change", self.routing[1]["response_error"])
                self.assertIn("behavior_review", run, run.get("error"))
                self.assertNotIn("implement", self.model.calls)
        self.assertIn("test_review_tree", self.say("yes"))

    def test_a_reply_that_asks_for_no_change_is_kept(self):
        ask, analysis, change = {"question": "Which total?"}, {"action": "analysis"}, {"action": "change", "target": "shop"}
        self.routed("Rename the total's argument. Show me the expected behavior before coding.", ask, analysis, change)
        self.say("Analysis only.")
        self.assertNotIn("plan", [role for role, _ in self.model.asked])
        self.assertIn("analysis", [role for role, _ in self.model.asked])
        self.routed("How is the total computed? Show me examples first.", ask, analysis)
        self.say("The order total.")
        self.assertIn("analysis", [role for role, _ in self.model.asked])

    def test_a_reply_that_asks_for_no_change_is_kept_whatever_routing_says(self):
        """The router answers with a change after it. No model decides about a hold."""
        ask, change = {"question": "Which total?"}, {"action": "change", "target": "shop"}
        for request in ("Rename the total argument.", "Rename the total argument. Show expected behavior first."):
            for reply in ("Analysis only.", "Do not change anything.", "No changes, please.", "The order total. No changes, please.",
                          "Yes, analysis only.", "Do not change anything at all.", "**Analysis only.**", "- No changes at all, please.",
                          "Do not change anything, I only want to understand it.", "Do not change anything\nHow is it computed?",
                          "Do not change anything until I say so.", "Yes but analysis only.", "I want analysis only.",
                          "Please do not make any edits."):
                with self.subTest(request=request, reply=reply):
                    self.routed(request, ask, change)
                    run = self.say(reply)
                    asked = [role for role, _ in self.model.asked]
                    self.assertIn("analysis", asked)
                    self.assertFalse({"plan", "implement"} & set(asked))
                    self.assertNotIn("checkout", run)
                    if run.get("published"):
                        self.assertTrue(run["published"]["presentation"]["implementation_held"])  # And no button offers it.
                    self.assertEqual(len([ctx for ctx in self.routing if "action" not in ctx]), 1)  # Then only about guidance.
        self.routed("Rename the total argument.", ask, change)
        self.say("The order total.")
        self.assertIn("plan", [role for role, _ in self.model.asked])

    def test_no_changes_please_in_the_request_itself_starts_none(self):
        for words in ("Rename the total argument. No changes, please.", "No changes, please. How is the total computed?",
                      "Rename the total argument\nMake no changes yet."):
            with self.subTest(words):
                self.routed(words, {"action": "change", "target": "shop"})
                self.assertFalse({"plan", "implement"} & {role for role, _ in self.model.asked})
        for words in ("Rename the total argument. Show a banner when there are\nno changes.",
                      "Rename the total argument. Show 'Saved, no changes.' after a save.", "Rename the total argument. In the footer, no changes.",
                      "Rename the total argument. If the form is unchanged, no edits; otherwise save.",
                      "Rename the total argument. No other changes, please.", "Rename the total argument. No changes to page.py.",
                      "Rename the total argument with no changes in what it returns."):
            with self.subTest(words):
                self.routed(words, {"action": "change", "target": "shop"})
                self.assertIn("plan", [role for role, _ in self.model.asked])

    def test_a_hold_in_reply_to_a_question_during_the_change_writes_nothing(self):
        without_offers(self)
        for part in ([], [dict(summary="Part", edits=[self.RENAMED], more_edits=True)]):
            with self.subTest(staged=bool(part)):
                self.chat = self.ws.create_conversation("shop")["id"]
                run = self.say("Rename the total's argument.", self.interrupted(Asker([self.RENAMED], rows=[self.SAME] if part else [], paths=["orders.py", "page.py"]),
                                                                                [*part, {"question": "And the page?"}]))
                if run.get("behavior_review"):
                    run = self.say("yes")
                before = len(self.model.asked)
                self.assertEqual(run["question"], "And the page?")
                with self.assertRaisesRegex(Stop, "asks for no changes, so nothing was written"):
                    self.say("Do not change anything.")
                self.assertEqual(len(self.model.asked), before)
                after = self.ws.engine("shop").status(run["id"])
                self.assertEqual((after["status"], after["question"], after["answers"]), ("needs_input", "And the page?", run["answers"]))
                self.say("Only the total.")  # The question still takes an answer.
                self.assertGreater(len(self.model.asked), before)

    def test_a_hold_in_reply_to_what_should_be_expected_plans_nothing(self):
        run = self.say(REQUEST, Asker([FIX, SHOWN]))
        self.assertIn("behavior_review", run)
        before = len(self.model.asked)
        for reply in ("Do not change anything.", "Analysis only.", "Stop, no changes please."):
            with self.assertRaisesRegex(Stop, "waits as it is"):
                self.say(reply)
        self.assertEqual(len(self.model.asked), before)
        self.assertEqual(self.ws.engine("shop").status(run["id"])["question"], run["question"])
        self.assertIn("test_review_tree", self.say("yes"))

    def test_a_hold_after_continue_starts_nothing(self):
        self.configure(corrections=0)
        run = self.say("Rename the total's argument.", Asker([edit("orders.py", "return sum(", "return 0 * sum(")], rows=[]))
        while run["status"] == "needs_input":
            run = self.say(approval(run))
        self.assertEqual(run["status"], "blocked", run.get("error"))
        before = len(self.model.asked)
        for hold in ("Do not change anything.", "Please do not make any edits."):
            with self.assertRaisesRegex(Stop, "asks for no changes"):
                self.say("continue: " + hold)
        self.assertEqual(len(self.model.asked), before)

    def test_ordinary_replies_are_no_hold(self):
        for reply in ("The order total.", "Do not change anything, but fix the label.", "No changes to page.py.", "No other changes.", "yes", "no",
                      "Do not change the API.", '"No changes"', "Show “No changes” there.", "The total, with no changes in what it returns.",
                      "Do not write to the file when it is empty.", "It should start with a capital."):
            self.assertFalse(contract.reply_held(reply), reply)
        for reply in ("No changes, unless I say so.", "Do not make changes to anything.", "Do not change any file.", "Do not change it, until I tell you."):
            self.assertTrue(contract.reply_held(reply), reply)
        self.assertFalse(contract.held("Rename the total argument. Do not change anything until I confirm the behavior."))  # Shown first instead.
        started = time.monotonic()
        for words in ("please ", "*", ", ", "no changes at all ", "do not ", "\n"):
            contract.reply_held(words * (20000 // len(words)))
        self.assertLess(time.monotonic() - started, 5)

    def test_every_word_for_a_change_holds_alike(self):
        """In a request and in a reply. "Do not make any edits" held in neither, while "do not make any changes" did."""
        for noun in ("changes", "edits", "modifications"):
            for words in ("Do not make any {}.", "Please don't make any {} yet.", "Do not make {}.", "Don’t make any code {}.", "No {}, please.", "Make no {}.",
                          "Do not make any more {}.", "Do not make any {} to anything.", "Do not make any {} to the code."):
                with self.subTest(words.format(noun)):
                    self.assertTrue(contract.held(words.format(noun)))
                    self.assertTrue(contract.reply_held(words.format(noun)))
            for words in ("Do not make any {} to the API, but rename the total.", "Do not make any {} to page.py.", "Do not make any other {}.",
                          "Do not make any {}, but fix the label.", "Do not make any {} when the file is empty.", "Do not make any {} until I confirm the behavior."):
                with self.subTest(words.format(noun)):
                    self.assertFalse(contract.held(words.format(noun)))
                    self.assertFalse(contract.reply_held(words.format(noun)))
        for words in ("Do not make a change.", "Do not make a single edit.", "Do not edit any files.", "Don't write any code.", "Do not make any edits, please.", "Do not make any changes yet please."):
            with self.subTest(words):
                self.assertTrue(contract.held(words))
                self.assertTrue(contract.reply_held(words))

    def test_without_such_questions_in_the_project_an_answer_stays_an_answer(self):
        self.configure(ask_about_tests=False)
        self.routed("Rename the total's argument. Show me the expected behavior before coding.", {"action": "analysis"}, {"action": "change", "target": "shop"})
        self.assertNotIn("preview_requested", str(self.routing))
        self.assertNotIn("implement", self.model.calls)

    def test_long_text_is_read_quickly(self):
        for words in ("do not code until ", "do not code until show ", "before editing ", "show expected ", "and first show the expected behavior "):
            started = time.monotonic()
            behaviors.previewed(words * (20000 // len(words)))
            self.assertLess(time.monotonic() - started, 5, words)

    def test_routing_says_that_seeing_it_first_is_part_of_the_change(self):
        self.routed("Rename the total's argument. Show me the expected behavior before coding.", {"action": "change", "target": "shop"})
        self.assertIn("before any edit", self.routing[0]["preview_requested"])
        self.routed("Rename the total's argument.", {"action": "change", "target": "shop"})
        self.assertNotIn("preview_requested", self.routing[0])

    def test_a_clear_request_never_ends_as_an_answer_and_a_real_question_still_can(self):
        run = self.routed("Rename the total's argument. Show me the expected behavior before coding.", {"action": "analysis"})
        self.assertIn("What should change?", run["question"])
        self.assertNotIn("analysis", [role for role, _ in self.model.asked])
        self.assertNotIn("implement", self.model.calls)
        self.routed("How is the total computed? Show me examples first.", {"action": "analysis"})
        self.assertEqual(len(self.routing), 2)  # It is asked once whether a change was meant.
        self.assertIn("analysis", [role for role, _ in self.model.asked])
        for words in ("Explain how the total is computed. Show me examples first.", "List the bugs in orders.py. Show expected behavior first."):
            self.routed(words, {"action": "analysis"})
            self.assertIn("analysis", [role for role, _ in self.model.asked], words)
        self.routed("Analysis only. Show me the expected behavior before coding.", {"action": "change", "target": "shop"})
        self.assertNotIn("preview_requested", str(self.routing))  # Only asked about guidance.
        self.assertNotIn("implement", self.model.calls)

    def test_a_test_that_was_planned_is_still_required(self):
        self.configure(corrections=0)
        run = self.say(self.WANTED, Asker([FIX], rows=[FREE], paths=["orders.py", "tests/test_limit.py"]))
        self.assertNotIn("No test is planned", run["question"])
        run = self.yes()
        self.assertEqual((run["status"], run["blocker"]["code"]), ("blocked", "not_the_confirmed_behavior"), run.get("error"))

    def test_words_in_an_answer_count_also_for_a_behavior_known_from_before(self):
        self.say(REQUEST, Asker([FIX, SHOWN]))
        self.yes()
        known, = behaviors.known(self.ws.engine("shop"))
        self.chat = self.ws.create_conversation("shop")["id"]
        self.say(REQUEST, self.interrupted(Asker([FIX, SHOWN], rows=[{"confirmed": known["id"]}]), [{"question": "Should it be 50 or more?"}]))
        before = self.model.calls.count("implement")
        run = self.say("50 or more. Show me the expected behavior before coding.")
        self.assertIn("behavior_review", run, run.get("error"))
        self.assertEqual(self.model.calls.count("implement"), before)

    def test_words_in_an_answer_count_when_a_part_is_already_staged(self):
        part = dict(summary="Part", edits=[self.RENAMED], more_edits=True)
        self.say("Rename the total's argument.", self.interrupted(Asker([self.RENAMED], rows=[[], [self.SAME]], paths=["orders.py", "page.py"]), [
            part, {"question": "And the page?"}]))
        before = self.model.calls.count("implement")
        run = self.say("Only the total. Show me the expected behavior before coding.")
        self.assertIn("behavior_review", run, run.get("error"))
        self.assertEqual(self.model.calls.count("implement"), before)
        self.assertIn("+def total(rows)", self.ws.diff("shop", run["id"]))  # What was staged is kept.

    def test_a_confirmed_behavior_that_is_shown_again_stays_in_the_project(self):
        self.say(REQUEST, Asker([FIX, SHOWN]))
        self.accept(self.yes())
        known, = behaviors.known(self.ws.engine("shop"))
        self.chat = self.ws.create_conversation("shop")["id"]
        run = self.say("Test it once more for the page. Show expected behavior before coding.", Asker([self.RENAMED, tested("again", "orders", "self.assertEqual(orders.shipping(50), 0)")], rows=[{"confirmed": known["id"]}]))
        self.assertIn("behavior_review", run, run.get("error"))
        self.say("yes")
        self.say("abandon")
        self.assertEqual([row["in_project"] for row in behaviors.known(self.ws.engine("shop"))], [known["in_project"]])
        self.assertTrue(known["in_project"])

    def test_which_words_ask_for_it(self):
        for words in ("Show expected behavior before coding.", "Before you change anything, tell me what should happen.",
                      "First show me the expected results.", "Please list the scenarios before you implement it.",
                      "Let me confirm the expected behaviour before any edits.", "I want to see what will happen before you start.",
                      "I'd like to see the expected behavior before you code.", "Do not code until I have confirmed the expected behavior.",
                      "Do not code yet please show me the expected behavior first.", "Show the expected behavior prior to coding.",
                      "Before coding, show me how it should behave.", "Show me the expected behavior, e.g. for 50, before coding.",
                      "Show me the expected\nbehavior before coding.", "Show expected behavior. Then code.",
                      "Show expected behavior first.", "First, show the expected behavior.", "But show the intended results first!",
                      "Show what should happen first.", "Fix the rounding, but show the expected behavior first.",
                      "Show the expected behavior first, then fix the rounding.", "show expected behavior first.",
                      "Rename it, show expected behavior first.", "Rename it; show expected behavior first", "Rename it (show expected behavior first).",
                      "Rename it, but first show the expected behavior.", "OK, show expected behavior first.", "Show expected behavior first; don't code yet.",
                      "Show expected behavior first and wait for my ok.", "Show expected behavior first?", "Show expected output first.",
                      "Before editing, show me the expected behavior.", "Show expected behavior before editing.", "Show expected behavior before any changes.",
                      "Before fixing orders.py, show the expected behavior.", "Before writing to orders.py, show me the expected behavior.",
                      "Before editing Dockerfile, show the expected behavior.", "Before editing src\\orders.py, show the expected behavior.",
                      "Before editing **orders.py**, show me the expected behavior.", "Show expected behavior before making the change.", "Before editing orders.py, show me the expected behavior.",
                      "Before editing `shop/orders.py`, show the expected behavior.", "Show the expected behavior before you modify the file orders.py.",
                      "Before changing orders.py and page.py, tell me what should happen.", "Before updating the code, show expected behavior."):
            self.assertTrue(behaviors.previewed(REQUEST + " " + words), words)
        for words in ("", "Do not show the expected behavior before coding.", "Don't show me what will happen first, just do it.",
                      "Before you change anything, do not show me the expected behavior.",
                      "The button text is “Show expected behavior before coding”.", "Show the total before the tax.",
                      "Show the expected delivery date first.", "On the search page, show new results first.",
                      "Give the expected result first in the error message.", "Confirm the new results before writing them to the file.",
                      "In the diff table, show the expected results before the change column.",
                      "The confirm dialog must explain what will happen before changing the plan.",
                      "Before the change is saved, show the new results in the preview.",
                      "Do not show expected behavior first.", "Show the expected results first and the actual results second in the report.",
                      "The label is “Show expected behavior first.”", "Name the button `Show expected behavior first`.",
                      "On the page, show the expected results first.", "Show new results first.", "Show the planned scenarios first, then the finished ones.",
                      "Fix the rounding and do not show the expected behavior first.", "Before editing a row, show the expected results in a hint.",
                       "Before editing orders.py, do not show me the expected behavior."):
            self.assertFalse(behaviors.previewed(REQUEST + " " + words), words)


class ChecksAfterAYes(Asked):
    """With the project's own setting. BeforeAnyEdit shows what happens without it."""

    def setUp(self):
        super().setUp()
        self.configure(run_checks_after_yes=True)

    def test_the_question_says_so_and_a_yes_given_without_the_setting_never_counts(self):
        self.assertIn("runs the project's checks on it, with this account's own access", self.say(REQUEST, Asker([FIX, SHOWN]))["question"])
        run = self.say("yes")
        self.assertEqual((run["status"], run["consented_trees"]), ("ready", [run["candidate_tree"]]), run.get("error"))
        self.assertIn("Checks ran after your yes, without another approval", " ".join(view.confirmed(run)))
        self.configure(run_checks_after_yes=False)
        self.chat = self.ws.create_conversation("shop")["id"]
        self.say(REQUEST, Asker([FIX, SHOWN]))
        self.configure(run_checks_after_yes=True)
        with self.assertRaisesRegex(Stop, "settings|configuration"):
            self.say("yes")

    def test_a_correction_runs_without_another_question(self):
        self.configure(corrections=2)
        wrong = edit("orders.py", "amount > 50", "amount >= 50 or amount == 20")
        run = self.through(self.say(REQUEST, Asker([wrong, SHOWN], [edit("orders.py", " or amount == 20", "")])))
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(len(set(run["consented_trees"])), 2)
        self.assertEqual(run["consented_trees"][-1], run["candidate_tree"])

    def test_a_run_without_a_yes_of_its_own_keeps_the_approval(self):
        self.through(self.say(REQUEST, Asker([FIX, SHOWN])))
        run = self.say("--new " + REQUEST, Asker([FIX, SHOWN]))  # Confirmed before, in another run.
        self.assertIn("test_review_tree", run)
        self.assertNotIn("consented_trees", run)

    def test_a_yes_is_bound_to_its_run_project_base_checks_and_behaviors(self):
        self.say(REQUEST, Asker([FIX, SHOWN]))
        run, engine = self.say("yes"), self.ws.engine("shop")
        engine.asking = True
        self.assertTrue(engine._consented(run))
        for field in ("run", "project", "base", "checks", "behaviors"):
            self.assertFalse(engine._consented(dict(run, behavior_consent=dict(run["behavior_consent"], **{field: "other"}))), field)
        engine.asking = False
        self.assertFalse(engine._consented(run))

    def test_a_removed_test_keeps_its_own_approval(self):
        drop = edit("orders.py", '\n\ndef gift_note(name):\n    return "A gift from " + name\n', "")
        run = self.say("Remove the gift note. We no longer offer it. An order of exactly 50 ships free.", Asker([drop, FIX, SHOWN]))
        run = self.say("yes") if run.get("behavior_review") else run
        self.assertNotIn("consented_trees", run)


class HeldTo(Asked):
    def test_another_result_is_corrected_once_and_then_stops(self):
        other = tested("limit", "orders", "self.assertEqual(orders.shipping(51), 0 + 0)", "self.assertEqual(orders.shipping(20), 5)")
        self.configure(corrections=2)
        self.say(REQUEST, Asker([FIX, other], [edit(other["path"], other["new"], SHOWN["new"])]))
        run = self.yes()
        self.assertIn("no changed test asserts 0", self.model.last("implement")["feedback"]["confirmed_behavior"]["problem"])
        self.assertEqual(run["status"], "ready", run.get("error"))
        run = self.say("--new " + REQUEST, Asker([FIX, other], []))  # Confirmed before: held to it without a question.
        self.assertEqual((run["status"], run["blocker"]["code"]), ("blocked", "not_the_confirmed_behavior"))
        self.assertNotIn("test_review_tree", run)

    def test_implementer_and_reviewer_get_the_confirmed_behavior(self):
        self.assertEqual(self.through(self.say(REQUEST, Asker([FIX, SHOWN])))["status"], "ready")
        for role in ("implement", "review"):
            row, = self.model.last(role)["confirmed_behaviors"]["behaviors"]
            self.assertEqual((row["situation"], row["value"]), (FREE["situation"], 0))

    def test_the_review_blocks_a_test_of_something_else(self):
        ask = [dict(FREE, situation=f"A customer orders for exactly 50 {when}") for when in ("today", "tomorrow")]
        for row, (judge, said) in zip(ask, ((lambda rows: [dict(row, matches=False) for row in rows], "does not check what the project owner confirmed"),
                            (lambda rows: [dict(row, behavior="unchanged") for row in rows], "asserts a new behavior"))):
            run = self.through(self.say("--new " + REQUEST, Asker([FIX, SHOWN], rows=([row],), judge=judge)))
            self.assertEqual(run["status"], "blocked")
            self.assertIn(said, run["attempts"][-1]["review"]["findings"][0]["issue"])

    def test_a_review_that_says_nothing_about_it_counts_for_nothing(self):
        run = self.through(self.say(REQUEST, Asker([FIX, SHOWN], judge=lambda rows: [])))
        self.assertEqual(run["status"], "blocked")


class ExistingTests(Asked):
    def lower(self, *edits, rows=(SMALL,), **options):
        return self.say("--new " + CHEAPER, Asker(list(edits) or LOWER, rows=rows, **options))

    def test_a_yes_opens_the_one_expectation(self):
        run = self.lower()
        self.assertIn("A current test expects 5. Your yes changes that one expectation.", run["question"])
        run = self.through(run)
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(run["files_modified"], ["orders.py", "tests/test_orders.py"])
        self.assertEqual(run["proof_of_fix"]["status"], "evolution_demonstrated")
        self.accept(run)
        # The next request finds the test closed again.
        run = self.lower(edit("orders.py", "else 4", "else 3"), edit("tests/test_orders.py", NEW, NEW.replace("4", "3")), rows=(FREE,))
        self.assertEqual(run["status"], "blocked")
        self.assertIn("protected", run["error"])

    def test_nothing_else_in_that_file_may_change(self):
        text = TESTS["tests/test_orders.py"]
        weaker = "self.assertTrue(orders.shipping(20))"
        gone = text[text.index("    def test_large_orders"):text.index("    def test_gift_note")]
        added = "\n    def test_more(self):\n        self.assertEqual(orders.shipping(30), 4)\n"
        for name, edits in (
                ("another expectation", [edit("tests/test_orders.py", "shipping(80), 0)", "shipping(80), 4)")]),
                ("another value", [edit("tests/test_orders.py", OLD, OLD.replace("5", "3"))]),
                ("a weaker assertion", [edit("tests/test_orders.py", OLD, weaker)]),
                ("a removed test", [LOWER[1], edit("tests/test_orders.py", gone, "")]),
                ("an added test", [LOWER[1], edit("tests/test_orders.py", '"A gift from Ada")\n', '"A gift from Ada")\n' + added)])):
            with self.subTest(name):
                self.assertIn("behavior_review", self.lower(LOWER[0], *edits))
                run = self.yes()
                self.assertEqual(run["status"], "blocked")
                self.assertNotIn("test_review_tree", run)

    def test_the_owner_is_told_what_the_test_really_expects(self):
        run = self.lower(rows=(dict(SMALL, old_value=6),))
        self.assertEqual(run["status"], "blocked")
        self.assertIn("does not assert 6 today", run["error"])

    def test_no_answer_opens_a_test_that_another_check_uses(self):
        config = load(self.config)
        own, = config["checks"]
        for name, extra in (
                ("hidden", dict(own, name="second", visibility="hidden")),
                ("protected by another check", dict(name="page", argv=["{python}", "-c", "pass"], kind="static",
                                                    protected_paths=["tests/test_orders.py"])),
                ("its harness", dict(name="page", argv=["{python}", "tests/test_orders.py"], kind="behavioral"))):
            with self.subTest(name):
                self.configure(checks=[own, extra])
                self.chat = self.ws.create_conversation("shop")["id"]
                run = self.lower()
                self.assertEqual(run["status"], "blocked")
                self.assertNotIn("behavior_review", run)
                self.assertRegex(run["error"], "closed|protected")

    def test_a_helper_stays_closed(self):
        (self.repo.root / "tests/test_page.py").write_text("import test_orders\n" + TESTS["tests/test_page.py"])
        self.repo.git("commit", "-am", "One fictional test uses another")
        self.assertIn("closed", self.lower()["error"])


class Reviewed(Asked):
    """What an independent review of the first version found."""

    def setUp(self):
        super().setUp()
        without_offers(self)

    def declare(self, **replaced):
        for name, text in replaced.items():
            (self.repo.root / f"tests/{name}.py").write_text(text)
        if replaced:
            self.repo.git("commit", "-am", "Fictional tests as this case needs them")
        config = load(self.config)
        self.configure(checks=[dict(config["checks"][0], project_tests=["tests/test_orders.py"])])

    def orders(self, body, edits, *rows):
        """Orders.test_small holds body. The run after a yes to rows, each about that test."""
        text = "import unittest\n\nimport orders\n\n\nclass Orders(unittest.TestCase):\n    def test_small(self):\n"
        (self.repo.root / "tests/test_orders.py").write_text(text + "".join(f"        {line}\n" for line in body))
        self.repo.git("commit", "-am", "A fictional test in another form")
        run = self.say("--new " + CHEAPER, Asker([LOWER[0], *edits], rows=[
            dict(SMALL, changes_test="tests/test_orders.py::Orders.test_small", **row) for row in rows]))
        return self.yes() if "behavior_review" in run else run

    def test_a_removed_test_nobody_showed_keeps_the_exact_approval(self):
        self.configure(run_checks_after_yes=True)
        self.declare()
        gone = "    def test_gift_note(self):\n        self.assertEqual(orders.gift_note(\"Ada\"), \"A gift from Ada\")\n"
        text = (self.repo.root / "tests/test_orders.py").read_text()
        self.assertIn(gone, text)
        drop = edit("orders.py", everyday.ORDERS[everyday.ORDERS.index("def gift_note"):].rstrip("\n"), "GIFTS = False")
        more = tested("ninety", "orders", "self.assertEqual(orders.shipping(90), 0)")
        row = dict(FREE, situation="A customer orders for 90", example="an order of 90")
        run = self.say("Remove the function gift_note from orders.py, and add a test that an order of 90 ships free.",
                       Asker([drop, edit("tests/test_orders.py", gone, ""), more], rows=(row,)))
        run = self.say("yes")
        self.assertNotIn("consented_trees", run)

    def test_two_expectations_of_one_test_need_a_row_each(self):
        body = ["self.assertEqual(orders.shipping(20), 5)", "self.assertEqual(orders.shipping(45), 5)"]
        both = [edit("tests/test_orders.py", line, line.replace(", 5)", ", 4)")) for line in body]
        run = self.orders(body, both, {})
        self.assertEqual((run["status"], run["blocker"]["code"]), ("blocked", "not_the_confirmed_behavior"))
        self.chat = self.ws.create_conversation("shop")["id"]
        self.repo.git("commit", "--allow-empty", "-m", "Next")
        body[1] = "self.assertEqual(orders.shipping(45), 5, 'under fifty')"
        both[1] = edit("tests/test_orders.py", body[1], body[1].replace(", 5,", ", 4,"))
        self.assertEqual(self.orders(body, both, {}, {"example": "an order of 45"})["status"], "ready")

    def test_no_question_about_a_form_that_cannot_take_the_new_value(self):
        for line, old, new in (("self.assertTrue(orders.shipping(20) == 5)", True, False), ("self.assertIsNone(orders.shipping(20))", None, 4),
                               ('self.assertIn("A gift", orders.gift_note("Ada"))', "A gift", "From"),
                               ("self.assertTrue(orders.shipping(20))", True, 4)):
            with self.subTest(line):
                self.chat = self.ws.create_conversation("shop")["id"]
                run = self.orders([line], [], dict(old_value=old, value=new))
                self.assertEqual(run["status"], "blocked")
                self.assertNotIn("confirmed_behaviors", run)

    def test_a_yes_covers_no_other_expectation_of_a_declared_test(self):
        self.declare()
        body = ["self.assertEqual(orders.shipping(20), 5)", "self.assertEqual(orders.shipping(45), 5)"]
        both = [edit("tests/test_orders.py", line, line.replace(", 5)", ", 4)")) for line in body]
        run = self.orders(body, both, {})
        self.assertNotEqual(run["status"], "ready")
        self.assertNotIn("consented_trees", run)

    def test_the_owner_is_still_asked_after_the_implementers_own_replan(self):
        self.declare()
        model = Asker(LOWER, [], rows=([], [], [SMALL]))
        complete, used = model.complete, []

        def replans_first(role, system, ctx):
            if role == "implement" and ctx["observations"] and not used:
                used.append(role)
                return {"replan": "Look at the tests again."}
            return complete(role, system, ctx)

        model.complete = replans_first
        self.assertIn("behavior_review", self.say(CHEAPER, model))
        run = self.yes()
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual((len(run["attempts"]), run["attempts"][-1]["summary"]), (1, run["attempts"][-1]["summary"]))
        self.assertNotIn("Repeat verification", run["attempts"][-1]["summary"])

    def test_a_correction_after_the_edit_is_applied(self):
        self.declare()
        third = [edit("orders.py", "else 4", "else 3"), edit("tests/test_orders.py", NEW, NEW.replace("4", "3"))]
        self.say(CHEAPER, Asker(LOWER, third, rows=([], [SMALL], [dict(SMALL, value=3, expected="Shipping costs 3")])))
        run = self.say("No, it should cost 3")
        self.assertIn("Shipping costs 3", run["question"])
        run = self.yes()
        self.assertEqual(run["status"], "ready", run.get("error"))

    def test_an_expectation_read_from_a_name_may_change(self):
        body = ["want = 5", "self.assertEqual(orders.shipping(20), want)"]
        run = self.orders(body, [edit("tests/test_orders.py", "want = 5", "want = 4")], {})
        self.assertEqual(run["status"], "ready", run.get("error"))

    def test_no_question_about_an_expectation_that_cannot_be_compared(self):
        for body, old in ((["for given, want in ((20, 5), (30, 5)):", "    self.assertEqual(orders.shipping(given), want)"], "5)"),
                          (["self.assertGreaterEqual(orders.shipping(20), 5)"], "5)")):
            with self.subTest(body[0]):
                self.chat = self.ws.create_conversation("shop")["id"]
                run = self.orders(body, [], {})
                self.assertEqual((run["status"], run["attempts"]), ("blocked", []))
                self.assertFalse([event for event in run.get("events", ()) if event == "behavior_question"])

    def test_a_replaced_answer_no_longer_counts_in_the_run(self):
        self.say(REQUEST, Asker([FIX, SHOWN]))
        record = Path(self.ws.engine("shop").status_path(self.ws.view(self.chat)["turns"][-1]["run"]["id"]))
        engine, state = self.ws.engine("shop"), load(record)
        engine.context = dict(engine.context)
        first, = state["behavior_review"]["rows"]
        second = dict(first, id="b0000000000", value=1, supersedes=first["id"])
        state["confirmed_behaviors"] = [first]
        state["behavior_review"].update(rows=[second], digest=_digest([[second], {}]))
        engine._answer_behaviors(type("R", (), dict(state=state, note=lambda *a, **k: None))(), "yes")
        self.assertEqual([row["id"] for row in state["confirmed_behaviors"]], ["b0000000000"])

    def test_a_declared_file_is_asked_about_too(self):
        self.declare()
        added = edit("tests/test_orders.py", "    def test_gift_note",
                     "    def test_limit(self):\n        self.assertEqual(orders.shipping(50), 0)\n\n    def test_gift_note")
        for request, edits, row in ((REQUEST, [FIX, added], FREE), (CHEAPER, LOWER, dict(SMALL))):
            with self.subTest(request):
                self.chat = self.ws.create_conversation("shop")["id"]
                run = self.say(request, Asker(edits, [], rows=([], [row])))
                self.assertIn("behavior_review", run, run.get("error"))
                self.assertIn("Before I go on: is this", run["question"])
                run = self.yes()
                self.assertTrue(run["attempts"][-1]["checks"], run.get("error"))
        self.assertEqual(run["status"], "ready", run.get("error"))

    def test_the_opposite_of_a_value_is_not_the_value(self):
        self.configure(corrections=0)
        loose = tested("limit", "orders", "self.assertNotEqual(orders.shipping(20), 0)", "self.assertNotEqual(orders.shipping(50), 5)")
        self.say(REQUEST, Asker([FIX, loose]))
        run = self.say("yes")
        self.assertIn("no changed test asserts 0", run["error"])

    def test_a_correction_that_keeps_a_stated_call_keeps_the_request(self):
        state = dict(request='Fix orders.tidy(" Fern ") to return "fern".', confirmed_behaviors=[{"value": "fern"}],
                     answers=[{"question": "q", "answer": "Yes, and call it a plant label", "about": "tests"}])
        self.assertTrue(requested_checks.answers_keep_examples(state))
        self.assertFalse(requested_checks.answers_keep_examples(dict(state, confirmed_behaviors=[{"value": "FERN"}])))
        self.assertFalse(requested_checks.answers_keep_examples(dict(state, answers=[{"question": "q", "answer": "Another thing"}])))

    def test_the_second_question_says_what_settles_it(self):
        self.say(REQUEST, Asker([FIX, SHOWN]))
        run = self.say("I think that is it")
        self.assertIn("reply with just yes", run["question"])
        self.assertEqual(self.yes("Yes, thanks")["status"], "ready")
        self.assertFalse(behaviors.no("No problem, go ahead"))
        self.assertFalse(behaviors.no("Don't worry"))

    def test_a_candidate_changed_by_hand_is_approved_by_name(self):
        self.configure(corrections=0, run_checks_after_yes=True)
        other = tested("limit", "orders", "self.assertEqual(orders.shipping(20), 5)")
        self.say(REQUEST, Asker([FIX, other], []))
        run = self.say("yes")
        self.assertEqual(run["status"], "blocked")
        (Path(run["checkout"]) / "tests/test_limit.py").write_text(SHOWN["new"])
        GitRepo(Path(run["checkout"])).git("add", "-A")
        run = self.say("continue")
        self.assertIn("test_review_tree", run, run.get("error"))


class Known(Asked):
    def test_the_same_behavior_is_not_asked_twice(self):
        self.accept(self.through(self.say(REQUEST, Asker([FIX, SHOWN]))))
        row, = behaviors.known(self.ws.engine("shop"))
        self.assertEqual((row["expected"], row["in_project"]), ("Shipping is free", True))
        more = tested("again", "orders", "self.assertEqual(orders.shipping(50), 0)")
        run = self.say("--new Also keep a test of an order of 50 for the new page.", Asker([edit("page.py", "import html\n", "import html\n\n"), more], rows=([{"confirmed": row["id"]}],)))
        self.assertNotIn("behavior_review", run)
        self.assertIn("test_review_tree", run, run.get("error"))
        self.assertEqual(self.model.last("plan")["test_questions"]["confirmed_behaviors"][0]["id"], row["id"])

    def test_a_no_is_not_kept(self):
        self.say(REQUEST, Asker([FIX, SHOWN]))
        self.assertEqual(behaviors.known(self.ws.engine("shop")), [])

    def test_a_new_answer_replaces_the_earlier_one(self):
        self.accept(self.through(self.say(REQUEST, Asker([FIX, SHOWN]))))
        first, = behaviors.known(self.ws.engine("shop"))
        again = dict(FREE, expected="Shipping costs 1", value=1, today="", supersedes=first["id"])
        run = self.say("--new An order of 50 pays 1.", Asker([edit("orders.py", "return 0 if amount", "return 1 if amount")], rows=([again],)))
        self.assertIn("This replaces what you confirmed before: Shipping is free", run["question"])
        self.say("yes")
        self.assertEqual([row["expected"] for row in behaviors.known(self.ws.engine("shop"))], ["Shipping costs 1"])

    def test_a_damaged_list_confirms_nothing_and_is_left_alone(self):
        engine = self.ws.engine("shop")
        path = behaviors._path(engine)
        path.write_text("{")
        self.assertEqual(behaviors.known(engine), [])
        self.assertEqual((self.say(REQUEST, Asker([FIX, SHOWN])), self.yes())[1]["status"], "ready")
        self.assertEqual(path.read_text(), "{")


class Removed(Asked):
    declare = Reviewed.declare

    def test_a_test_that_was_to_change_is_not_removed_under_the_same_yes(self):
        """The question said that its expectation changes. The candidate deletes it: the exact candidate is shown first."""
        self.configure(run_checks_after_yes=True)
        self.declare()
        run = self.say("Remove the function gift_note and print a thank-you note instead.", Asker([
            edit("orders.py", GIFT, "\n\ndef thanks(name):\n    return \"Thanks \" + name\n"),
            tested("thanks", "orders", 'self.assertEqual(orders.thanks("Ada"), "Thanks Ada")'),
            edit("tests/test_orders.py", GIFT_TEST, "")], rows=(dict(
                situation="A note is printed", expected="It says thanks", example="Ada", value="Thanks Ada",
                old_value="A gift from Ada", changes_test="tests/test_orders.py::Orders.test_gift_note"),)))
        run = self.say("yes")
        self.assertFalse(run.get("consented_trees"))
        self.assertFalse([row for attempt in run["attempts"] for row in attempt.get("checks", ())])  # Nothing ran under it.


class Pressed(Asked):
    def test_a_button_answers_only_the_question_it_was_drawn_for(self):
        """The page showed one question; it was answered in another window and a different one waits now."""
        self.say("--new " + REQUEST, Asker([FIX, SHOWN]))
        write, waits = load(self.config)["write"], self.ws.view(self.chat)["turns"][-1]["run"]["behavior_review"]
        self.configure(write=["orders.py", "tests/**"])  # Changed settings are said as what they are.
        with self.assertRaisesRegex(Stop, "configuration changed.* --new"):
            self.say(behaviors.button("Yes", waits["digest"]))
        self.configure(write=write)
        self.chat = self.ws.create_conversation("shop")["id"]
        other = dict(FREE, situation="A customer orders for 50 or more", expected="Shipping costs 1", value=1, today="")
        shown = self.say(REQUEST, Asker([FIX, SHOWN], rows=([FREE], [other])))
        old = behaviors.button("Yes", shown["behavior_review"]["digest"])
        waiting = self.say("It should cost 1")
        with self.assertRaisesRegex(Stop, "no longer the one waiting"):
            self.say(old)
        run = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertEqual((run["status"], run["behavior_review"]), ("needs_input", waiting["behavior_review"]))
        self.assertFalse(run.get("confirmed_behaviors"))
        run = self.say(behaviors.button("Yes", waiting["behavior_review"]["digest"]))
        self.assertEqual([row["expected"] for row in run["confirmed_behaviors"]], ["Shipping costs 1"])
        turns = len(self.ws.view(self.chat)["turns"])
        with self.assertRaisesRegex(Stop, "no longer the one waiting"):  # Nor does a late press start a new request.
            self.say(old)
        self.assertEqual(len(self.ws.view(self.chat)["turns"]), turns)
        with patch("rockflow.conversation.load_model", return_value=self.model):  # The command line passes no workspace.
            with self.assertRaisesRegex(Stop, "no longer the one waiting"):
                Conversation(self.ws.session(self.ws.conversation(self.chat))).send(old, self.config)
        self.assertEqual(len(self.ws.view(self.chat)["turns"]), turns)
        self.assertEqual(behaviors.said(old), "Yes")  # What another chat shows meanwhile holds no digest.


class OnScreen(Asked):
    def test_the_button_answers_and_the_answer_is_shown(self):
        try:
            from streamlit.testing.v1 import AppTest
        except ImportError:
            self.skipTest("needs Streamlit")
        environment = patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)})
        environment.start()
        self.addCleanup(environment.stop)
        self.say(REQUEST, Asker([FIX, SHOWN]))
        page = AppTest.from_file(str(Path(behaviors.__file__).parent / "dashboard/app.py"), default_timeout=60)
        loaded = patch("rockflow.conversation.load_model", return_value=self.model)
        loaded.start()
        self.addCleanup(loaded.stop)
        page.run()
        page.button(key="open-shop").click().run()
        self.assertEqual([e.value for e in page.exception], [])
        found = [b for b in page.button if (b.key or "").startswith("behavior-yes-")]
        self.assertEqual([b.label for b in found], ["Yes, that's right"])
        self.assertFalse([b for b in page.button if (b.key or "").startswith("test-review-")])
        found[0].click().run()
        self.assertTrue(RUNNER.wait(60))
        page.run()
        self.assertEqual(self.ws.view(self.chat)["turns"][-1]["run"]["attempts"], [])
        approve, = [b for b in page.button if (b.key or "").startswith("test-review-")]  # The change, shown before it runs.
        self.assertTrue(any("amount >= 50" in item.value for item in page.code))
        approve.click().run()
        self.assertTrue(RUNNER.wait(60))
        page.run()
        self.assertEqual([e.value for e in page.exception], [])
        self.assertEqual(self.ws.view(self.chat)["turns"][-1]["run"]["status"], "ready")
        shown = " ".join(item.value for item in [*page.caption, *page.markdown]).replace("\\", "")
        self.assertIn("You confirmed", shown)
        self.assertIn("A customer orders for exactly 50: Shipping is free", shown)
        self.assertNotIn("without another approval", shown)

    def test_every_decision_waits_in_the_panel_at_the_top(self):
        try:
            from streamlit.testing.v1 import AppTest
        except ImportError:
            self.skipTest("needs Streamlit")

        def below(node):
            for child in getattr(node, "children", {}).values():
                yield child
                yield from below(child)

        def keyed(page, key):
            found = next(node for node in below(page.main) if getattr(getattr(node, "proto", None), "id", "").endswith("-" + key))
            return [node for node in below(found)]

        with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}):
            for asks, prefix in ((True, "behavior-yes-"), (False, "test-review-")):
                self.configure(ask_about_tests=asks)
                self.chat = self.ws.create_conversation("shop")["id"]
                self.say(REQUEST, Asker([FIX, SHOWN], rows=(FREE,) if asks else ()))
                page = AppTest.from_file(str(Path(behaviors.__file__).parent / "dashboard/app.py"), default_timeout=60).run()
                page.button(key="open-shop").click().run()
                self.assertEqual([e.value for e in page.exception], [])
                panel, talk = ([(node.key or "") for node in keyed(page, name) if node.type == "button"] for name in ("task-panel", "conversation"))
                self.assertEqual(len([key for key in panel if key.startswith(prefix)]), 1, panel)
                self.assertFalse([key for key in talk if key.startswith(prefix)])
                if not asks:  # What is approved is beside its button: the whole recorded change.
                    diff, = [node.value for node in keyed(page, "decision") if node.type == "code"]
                    run = self.ws.view(self.chat)["turns"][-1]["run"]
                    self.assertEqual(diff.strip(), self.ws.diff("shop", run["id"]).strip())


OTHER = dict(situation="A customer orders for 60", expected="Shipping is free", example="an order of 60", value=0)
THIRD = dict(situation="A customer orders for 10", expected="Shipping costs 5", example="an order of 10", value=5)


class CorrectOne(Asked):
    def asked(self, *answers):
        return self.say(REQUEST, Asker([FIX, SHOWN], rows=([FREE, OTHER, THIRD], *answers)))

    def test_only_the_named_scenario_changes(self):
        run = self.asked([dict(OTHER, expected="Shipping costs 1", value=1)])
        before = run["behavior_review"]["rows"]
        self.assertIn("start with its number", run["question"])
        run = self.say("2: shipping should cost 1")
        after = run["behavior_review"]["rows"]
        self.assertEqual([after[0], after[2]], [before[0], before[2]])  # The plan returned neither.
        self.assertEqual(after[1]["value"], 1)
        self.assertEqual(run["question"].count("(as before)"), 2)
        told = self.model.last("plan")["left_as_they_are"]
        self.assertEqual([row["id"] for row in told["behaviors"]], [before[0]["id"], before[2]["id"]])
        self.assertFalse(run.get("confirmed_behaviors"))  # A correction of one is no yes to the others.
        self.assertNotIn("implement", self.model.calls)

    def test_a_plan_that_repeats_or_retells_them_cannot_change_them(self):
        run = self.asked([FREE, dict(OTHER, value=1), THIRD])
        before = run["behavior_review"]["rows"]
        after = self.say("Scenario 2: it should cost 1")["behavior_review"]["rows"]
        self.assertEqual((len(after), after[0], after[2]), (3, before[0], before[2]))
        self.assertEqual(self.say("yes")["confirmed_behaviors"], after)

    def test_an_expectation_left_alone_cannot_be_replaced(self):
        kept = [(0, dict(SMALL, id="b1"))]
        with self.assertRaisesRegex(Stop, "left as it is"):
            behaviors.joined([dict(SMALL, id="b2", value=3)], kept)

    def test_other_answers_are_about_everything(self):
        self.assertEqual(behaviors.corrected("2: ten\n3. eleven", 4), {2, 3})
        for reply in ("Change it to 10", "2 should be 10", "7: ten", "1: a\nand the rest too", "10: ten", "1: a\n2: b", "case 1 is fine but 2 should be 7", "1: right, the others are wrong",
                      "1: 80, 2: 90", "scenario 1 and 2 should both be 10", "1: as in case 2"):
            self.assertIsNone(behaviors.corrected(reply, 2), reply)
        self.asked([OTHER])
        self.assertEqual(len(self.say("Only the order of 60 matters")["behavior_review"]["rows"]), 1)

    def test_a_row_that_repeats_a_scenario_left_alone_is_refused(self):
        kept = [(0, dict(OTHER, id="b1"))]
        for row in (dict(OTHER, id="b2", value=9, example="another"), dict(OTHER, id="b2", value=9, situation="Another one")):
            with self.assertRaisesRegex(Stop, "repeats the situation or the example"):
                behaviors.joined([row], kept)

    def test_they_are_still_there_after_a_model_failure(self):
        run = self.asked([dict(OTHER, value=1)])
        before, scripted = run["behavior_review"]["rows"], self.model.complete

        def away(role, system, ctx):
            raise Stop("The model is away", category="model")

        self.model.complete = away
        self.assertEqual(self.say("2: it should cost 1")["status"], "blocked")
        self.model.complete = scripted
        after = self.say("continue")["behavior_review"]["rows"]
        self.assertEqual([after[0], after[2]], [before[0], before[2]])
        self.assertEqual(after[1]["value"], 1)

    def test_the_hint_is_there_only_when_it_is_true(self):
        rows = [dict(OTHER, id="b1"), dict(THIRD, id="b2")]
        self.assertIn("The others then stay", behaviors.question(rows))
        self.assertNotIn("The others", behaviors.question(rows, begun=True))
        self.assertNotIn("The others", behaviors.question(rows, extra={"a.py": "needed"}))

    def test_two_facts_are_two_sentences(self):
        self.assertIn("Shipping costs 5. A current test expects 5.", behaviors.question([dict(SMALL, today="Shipping costs 5")]))
        self.assertIn("Really? A current", behaviors.question([dict(SMALL, today="Really?")]))

    def test_the_page_corrects_one_by_its_own_field(self):
        try:
            from streamlit.testing.v1 import AppTest
        except ImportError:
            self.skipTest("needs Streamlit")
        environment = patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)})
        environment.start()
        self.addCleanup(environment.stop)
        self.asked([dict(OTHER, value=1)])
        loaded = patch("rockflow.conversation.load_model", return_value=self.model)
        loaded.start()
        self.addCleanup(loaded.stop)
        page = AppTest.from_file(str(Path(behaviors.__file__).parent / "dashboard/app.py"), default_timeout=60).run()
        page.button(key="open-shop").click().run()
        next(b for b in page.button if b.label == "Send this for 2").click().run()
        self.assertEqual(self.ws.view(self.chat)["turns"][-1]["run"]["behavior_review"]["rows"][1]["value"], 0)  # Nothing was written.
        next(t for t in page.text_input if "in 2 instead" in t.label).set_value("it costs 1").run()
        next(b for b in page.button if b.label == "Send this for 2").click().run()
        self.assertTrue(RUNNER.wait(60))
        self.assertEqual([e.value for e in page.exception], [])
        run = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertEqual((run["behavior_review"]["rows"][1]["value"], run["answers"][-1]["answer"]), (1, "2: it costs 1"))


class Asserted(unittest.TestCase):
    def test_what_a_test_compares_with(self):
        import ast
        for body, value, there in (
                ("self.assertEqual(f(50), 0)", 0, True), ("self.assertEqual(f(0), 5)", 0, False),
                ("self.assertTrue(f(1))", True, True), ("self.assertTrue(f(1))", 1, False),
                ("want = 'a'\n    self.assertEqual(f(), want)", "a", True), ("self.assertEqual(f(), (1, 2))", [1, 2], True),
                ("for given, want in ((1, 'x'), (2, 'y')):\n        self.assertEqual(f(given), want)", "y", True),
                ("assert f(1) == 3", 3, True), ("f(3)", 3, False)):
            module = ast.parse("def test(self):\n    " + body)
            self.assertEqual(any(behaviors.same(found, value) for found in behaviors.asserted(module.body[0], module)), there, body)


if __name__ == "__main__":
    unittest.main()
