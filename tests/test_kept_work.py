"""Going on with exactly the kept change that was named, and seeing what is kept, from a chat.

In the fictional shop of test_everyday_tasks. Model replies are scripted. Git, the test runs and approvals are real.
"""
from pathlib import Path
import re
from unittest.mock import patch
import unittest

from rockflow import unfinished
from rockflow.core import Stop, load, save
from test_everyday_tasks import edit, tested
from test_fewer_stops import DISCOUNT, DOCUMENTED, REQUEST, RIGHT_AT_ONCE, Discount, Journey

OTHER = "Add a member discount: members pay 5 percent less on the total."
FIVE = edit("orders.py", "def shipping", "def member_total(lines):\n    return total(lines) * 95 / 100\n\n\ndef shipping")


class Kept(Journey):
    """Two changes that stopped at the review, each in a chat of its own, and a new chat."""

    def setUp(self):
        super().setUp()
        self.configure(corrections=0)
        self.older = self.stopped(REQUEST, RIGHT_AT_ONCE)
        self.newer = self.stopped(OTHER, FIVE)
        self.assertNotEqual(self.older["checkpoint"], self.newer["checkpoint"])
        self.quiet = Discount([DOCUMENTED])
        self.quiet.objected = True
        self.new_chat()

    def new_chat(self):
        self.chat = self.ws.create_conversation("shop")["id"]

    def stopped(self, request, code):
        self.new_chat()
        value = 90 if code is RIGHT_AT_ONCE else 95
        model = Discount([code, tested("member", "orders", f"self.assertEqual(orders.member_total([(50, 2)]), {value})")])
        model.rows = [[dict(DISCOUNT, value=value, expected=f"The total is {value}")]]
        run = self.say(request, model)
        if run["status"] == "route_question":
            run = self.say("new")
        run, _ = self.finish(run)
        self.assertIn(run["status"], ("blocked",), run.get("error"))
        return run

    def record(self, run):
        return self.ws.engine("shop").status_path(run["id"])

    def refused(self, message, words):
        """Nothing starts, and no other run is taken."""
        before = sorted(path.name for path in self.record(self.older).parent.parent.iterdir())
        with self.assertRaisesRegex(Stop, words):
            self.say(message, self.quiet)
        self.assertEqual(sorted(path.name for path in self.record(self.older).parent.parent.iterdir()), before)
        self.assertEqual(self.quiet.asked, [])


class ByItsNumber(Kept):
    def test_the_named_run_goes_on_and_not_the_newest(self):
        for run in (self.older, self.newer):
            self.new_chat()
            kept = self.record(run).read_bytes()
            went = self.say("continue " + run["id"], self.quiet)
            self.assertEqual((went["trigger"]["retry_of"], went["revalidated_from"]["tree"]), (run["id"], run["checkpoint"]))
            self.assertEqual(went["request"], run["request"])
            self.assertEqual(self.record(run).read_bytes(), kept)
            self.assertEqual([role for role, _ in self.quiet.asked if role in ("intake", "plan")], [])

    def test_it_is_found_after_the_target_moved_on(self):
        (self.repo.root / "notes.txt").write_text("Fictional.\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Notes")
        went = self.say("please continue with run " + self.older["id"], self.quiet)
        self.assertEqual(went["trigger"]["retry_of"], self.older["id"])
        self.assertEqual(went["base"], self.repo.head("main"))
        self.assertEqual(self.repo.head(f"refs/rockflow/candidates/{self.older['id']}^{{tree}}"), self.older["checkpoint"])

    def test_the_question_shows_the_numbers_and_takes_any(self):
        asked = self.say("Finish the member discount on the total", self.quiet)
        self.assertEqual(asked["status"], "route_question")
        for run in (self.older, self.newer):
            self.assertIn(run["id"], asked["question"])
        self.assertEqual(self.say("continue " + self.older["id"])["trigger"]["retry_of"], self.older["id"])

    def test_the_question_takes_one_it_does_not_show(self):
        with patch("rockflow.unfinished.LIMIT", 1):
            asked = self.say("Finish the member discount on the total", self.quiet)
        self.assertNotIn(self.older["id"], asked["question"])
        self.assertEqual(self.say("continue " + self.older["id"])["trigger"]["retry_of"], self.older["id"])

    def test_an_unknown_run_is_not_replaced_by_another(self):
        self.refused("continue 20200101-000000-0123456789", "no run with that number.*no other run was taken")
        self.new_chat()
        self.say("Finish the member discount on the total", self.quiet)
        self.refused("continue 20200101-000000-0123456789", "no run with that number")
        self.assertEqual(self.ws.view(self.chat)["turns"][-1]["turn"]["status"], "route_question")

    def test_a_cut_number_or_a_second_wish_starts_nothing(self):
        for message in ("continue " + self.older["id"][:-3], f"continue {self.older['id']} and make it 20 percent"):
            self.new_chat()
            self.refused(message, "Nothing was started.*whole run number")

    def test_a_run_that_cannot_go_on_says_why_and_what_still_works(self):
        path = self.record(self.older)
        good = load(path)
        for change, words in ((dict(status="abandoned"), "You abandoned"), (dict(acceptance={"status": "accepted"}), "already accepted"),
                              (dict(reproduction_request="x"), "cannot go on")):
            with self.subTest(words):
                save(path, dict(good, **change))
                self.new_chat()
                self.refused("continue " + self.older["id"], f"(?s){words}.*candidate export {self.older['id']}")
        self.assertIn("member_total", str(self.ws.export_candidate("shop", self.older["id"])))

    def test_a_number_in_other_words_is_no_wish_to_go_on(self):
        run = self.say(f"Show the text {self.older['id']} on the order page.", Discount())
        self.assertNotIn("retry_of", run.get("trigger") or {})

    def test_a_chat_with_work_of_its_own_keeps_it(self):
        self.say("Show the customer's name in bold on the order page.", Discount())
        waiting = self.ws.view(self.chat)["turns"][-1]["run"]["id"]
        self.quiet = self.model
        self.quiet.asked.clear()
        self.refused("continue " + self.older["id"], "has work of its own.*Open a new chat")
        self.assertEqual(self.ws.view(self.chat)["turns"][-1]["run"]["id"], waiting)

    def test_a_failed_start_can_be_tried_again(self):
        with patch("rockflow.engine.Engine.revalidate", side_effect=Stop("Not now")):
            with self.assertRaisesRegex(Stop, "Not now"):
                self.say("continue " + self.older["id"], self.quiet)
        self.assertEqual(self.say("continue " + self.older["id"], self.quiet)["trigger"]["retry_of"], self.older["id"])


class ShownInTheChat(Kept):
    def test_everything_kept_is_listed_with_what_can_be_done(self):
        path = self.record(self.older)
        save(path, dict(load(path), status="abandoned"))
        shown = self.say("list kept work", self.quiet)
        self.assertEqual((shown["status"], self.quiet.asked), ("route_question", []))
        first, second = re.split(r"\n2\. ", shown["question"])
        self.assertIn(f"To go on: continue {self.newer['id']}", first)
        self.assertIn(REQUEST, second)
        self.assertIn("Cannot be checked again: You abandoned this candidate", second)
        self.assertIn(f"candidate export {self.older['id']}", second)
        self.assertEqual(self.say("continue 1", self.quiet)["trigger"]["retry_of"], self.newer["id"])

    def test_one_that_cannot_go_on_is_refused_from_the_list_too(self):
        path = self.record(self.older)
        save(path, dict(load(path), status="abandoned"))
        self.say("show unfinished work", self.quiet)
        self.refused("continue 2", "You abandoned")
        self.assertEqual(self.say("continue " + self.newer["id"])["trigger"]["retry_of"], self.newer["id"])

    def test_the_list_is_no_question_so_other_work_starts(self):
        self.say("What is unfinished?", self.quiet)
        run = self.say("Show the customer's name in bold on the order page.", Discount())
        self.assertNotIn("retry_of", run.get("trigger") or {})
        self.assertEqual(run["request"], "Show the customer's name in bold on the order page.")

    def test_nothing_kept_is_said(self):
        for run in (self.older, self.newer):
            path = self.record(run)
            save(path, dict(load(path), acceptance={"status": "accepted"}))
        self.assertIn("No unfinished change", self.say("list kept work", self.quiet)["question"])

    def test_the_page_has_a_way_on_for_each(self):
        path = self.record(self.older)
        save(path, dict(load(path), status="abandoned"))
        self.say("list kept work", self.quiet)
        from test_fewer_stops import OnScreen
        page = OnScreen.page(self)
        self.assertEqual([e.value for e in page.exception], [])
        self.assertIn(f"Continue {self.newer['id']}", [b.label for b in page.button])
        self.assertNotIn(f"Continue {self.older['id']}", [b.label for b in page.button])


class OrdinaryMessages(unittest.TestCase):
    def test_a_number_elsewhere_or_a_page_of_tasks_is_no_kept_run(self):
        for message in ("Finish the export of invoices to 20240131-235959.csv", "Finish the report for 20240131-235959", "Continue with the import",
                        "Continue 20240131-235959.csv"):
            self.assertEqual(unfinished.named(message), "", message)
        self.assertIsNone(unfinished.LIST.fullmatch("Show unfinished tasks"))
        self.assertTrue(unfinished.LIST.fullmatch("list kept work"))
        for message in ("continue 20240131-235959", "continue run 20240131-2359", "continue 20240131-235959-0123456789 and add a page"):
            with self.subTest(message), self.assertRaisesRegex(Stop, "whole run number"):
                unfinished.named(message)


if __name__ == "__main__":
    unittest.main()
