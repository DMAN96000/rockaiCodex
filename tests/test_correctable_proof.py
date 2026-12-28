"""A right change with a test that does not show it, in the fictional shop: RockFlow says what the test lacks and has it
corrected once, and nothing the first candidate was granted carries over to the corrected one.

Model replies are scripted. Git, the paired test runs, approvals and Accept are real.
"""
import unittest
from unittest.mock import patch

from rockflow.core import load, save
import test_own_test_evidence as own
from test_everyday_tasks import edit, tested
from test_own_test_evidence import FIX, LABEL, SHOWN
from test_verification_workflow import approval

TEST = SHOWN["path"]
# Each passes on the candidate, and none fails at its own assertion on the original.
ERRS = tested("limit", "orders", "self.assertEqual(orders.shipping('50' if orders.shipping(50) else 60), 0)")
MISSING = dict(SHOWN, new=SHOWN["new"].replace("import orders\n", "from orders import shipping, FREE_FROM\n").replace(
    "orders.shipping(50)", "shipping(FREE_FROM)"))
NAMED = edit("orders.py", "def shipping(amount):", "FREE_FROM = 50\n\n\ndef shipping(amount):")
SAME = tested("limit", "orders", "self.assertEqual(orders.shipping(80), 0)")


class Corrects(own.Reviewer):
    """Answers the first request with one batch and each later one with the next."""

    def __init__(self, *batches):
        super().__init__(batches[0])
        self.batches, self.told = list(batches), []

    def complete(self, role, system, ctx):
        if role == "implement" and ctx["observations"]:
            self.told.append(ctx.get("feedback") or {})
            self.edits = self.batches.pop(0) if self.batches else []
        elif role == "implement" and not any(e["old"] for e in self.edits):
            self.edits = self.batches[0] if self.batches else []
        return super().complete(role, system, ctx)


class Corrected(own.Shop):
    corrections = 2

    def setUp(self):
        super().setUp()
        path = self.ws.home.parent / "shop.json"
        save(path, dict(load(path), corrections=self.corrections))

    def work(self, *batches):
        self.chat = self.ws.create_conversation("shop")["id"]
        self.base, self.model, asked = self.repo.head("main"), Corrects(*batches), []
        with patch("rockflow.conversation.load_model", return_value=self.model):
            run = self.ws.send(self.chat, own.REQUEST)
            while run.get("test_review_tree"):
                asked.append(run["test_review_tree"])
                run = self.ws.send(self.chat, approval(run))
        return run, asked

    def replaced(self, first):
        """The edit that turns the first test into the one that shows the request."""
        return dict(path=TEST, old=first["new"], new=SHOWN["new"])

    def test_a_test_that_does_not_show_the_change_is_corrected_once(self):
        for name, first, said in (("it raises an error on the original", ERRS, "raised an error on the original"),
                                  ("it imports what only the candidate has", MISSING, "could not be imported on the original"),
                                  ("it passes on both", SAME, "passes on the original too")):
            with self.subTest(name):
                run, asked = self.work([FIX, NAMED, first], [self.replaced(first)])
                self.assertEqual(run["status"], "ready", run.get("error"))
                self.assertIn(said, self.model.told[1]["test_form"]["problem"])
                self.assertIn("Do not catch", self.model.told[1]["test_form"]["instruction"])
                self.assertEqual(run["proof_of_fix"]["request_tests"]["confirmed"], [LABEL])
                self.assertEqual((len(asked), len(set(asked))), (2, 2))  # Each candidate has its own approval.
                self.assertEqual(self.repo.head("main"), self.base)

    def test_only_the_test_that_could_not_be_imported_is_named(self):
        beside = tested("other", "orders", "self.assertEqual(orders.shipping(80), 0)")
        run, _ = self.work([FIX, NAMED, MISSING, beside], [self.replaced(MISSING)])
        self.assertEqual(run["status"], "ready", run.get("error"))
        told = self.model.told[1]["test_form"]
        self.assertIn(TEST, told["problem"])
        self.assertNotIn(beside["path"], told["problem"].partition("could not be imported")[2].partition(". ")[0])
        self.assertIn("Keep its file and its name", told["instruction"])

    def test_a_test_that_stays_as_it_is_ends_as_before(self):
        run, asked = self.work([FIX, SAME], [])
        self.assertEqual((run["status"], len(asked)), ("blocked", 1))
        self.assertIn("Fix unverified", run["error"])
        self.assertEqual(len(self.model.told), 2)
        self.assertFalse(self.ws.acceptance("shop", run["id"])["eligible"])

    def test_it_is_asked_for_once(self):
        again = tested("limit", "orders", "self.assertEqual(orders.shipping(90), 0)")
        run, _ = self.work([FIX, SAME], [dict(path=TEST, old=SAME["new"], new=again["new"])], [self.replaced(again)])
        self.assertEqual(run["status"], "blocked")
        self.assertEqual(len(self.model.told), 2)


class Data(own.Shop):
    """A new test that reads a new file beside it."""
    READS = tested("limit", "orders", "import json, pathlib",
                   "row = json.loads(pathlib.Path(__file__).with_name('limit.json').read_text())",
                   "self.assertEqual(orders.shipping(row['amount']), 0)")

    def test_a_new_data_file_is_given_to_both_versions(self):
        self.ready(FIX, self.READS, dict(path="tests/limit.json", old="", new='{"amount": 50}\n'))

    def test_a_new_helper_module_or_a_changed_data_file_is_not(self):
        helped = tested("limit", "orders", "import helper", "self.assertEqual(orders.shipping(helper.AMOUNT), 0)")
        run = self.stops(FIX, helped, dict(path="tests/helper.py", old="", new="AMOUNT = 50\n"))
        self.assertIn("tests/helper.py", run["error"])
        (self.repo.root / "tests/limit.json").write_text('{"amount": 80}\n')
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "A fictional data file")
        run = self.stops(FIX, self.READS, edit("tests/limit.json", "80", "50"))
        self.assertNotEqual((run.get("proof_of_fix") or {}).get("status"), "demonstrated")


class Continued(Corrected):
    corrections = 0
    test_a_test_that_does_not_show_the_change_is_corrected_once = None
    test_a_test_that_stays_as_it_is_ends_as_before = None
    test_it_is_asked_for_once = None
    test_only_the_test_that_could_not_be_imported_is_named = None

    def test_continue_keeps_the_candidate_and_says_what_the_test_lacks(self):
        run, _ = self.work([FIX, ERRS], [self.replaced(ERRS)])
        self.assertEqual(run["status"], "blocked")
        plans, checkout = run["plan"], run["checkout"]
        with patch("rockflow.conversation.load_model", return_value=self.model):
            run = self.ws.send(self.chat, "continue")
            while run.get("test_review_tree"):
                run = self.ws.send(self.chat, approval(run))
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertIn("raised an error on the original", self.model.told[1]["test_form"]["problem"])
        self.assertEqual((run["plan"], run["checkout"]), (plans, checkout))


if __name__ == "__main__":
    unittest.main()
