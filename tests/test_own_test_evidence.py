"""When a project's own new test is proof of a fix, in the fictional shop of test_everyday_tasks.

It counts only when it failed at its own assertion on the original, passes on the candidate, and the independent
review confirms that it shows the request. Most of these cases are the ones that must still stop.

Model replies are scripted. Git, the paired test runs, approvals and Accept are real.
"""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from rockflow import behavior_examples
from rockflow.core import load, save
from rockflow.dashboard import view
from clean_chats import without_offers
import test_everyday_tasks as everyday  # Not its test class by name: the class would be found here a second time.
from test_everyday_tasks import ORDERS, TESTS, Engineer, edit, tested
from test_verification_workflow import approval

REQUEST = "An order of exactly 50 is charged shipping. It should ship free."
FIX = edit("orders.py", "amount > 50", "amount >= 50")
SHOWN = tested("limit", "orders", "self.assertEqual(orders.shipping(50), 0)")
LABEL = "tests/test_limit.py::Limit.test_limit"


def confirmed(tests, shows=True):
    return [dict(test=name, shows_request=shows, evidence=f"{name} asserts the shipping of an order of exactly 50.") for name in tests]


class Reviewer(Engineer):
    """judge: what the review says about each new test, or None for a review that says nothing about them."""

    def __init__(self, edits, judge=confirmed):
        super().__init__(edits)
        self.judge, self.asked = judge, []

    def complete(self, role, system, ctx):
        reply = super().complete(role, system, ctx)
        if role == "review":
            reply.pop("request_findings", None)
            self.asked.append(ctx.get("request_tests"))
            if ctx.get("request_tests") and self.judge:
                reply["request_findings"] = self.judge(ctx["request_tests"]["tests"])
        return reply


class Shop(everyday.EverydayTasks):
    def setUp(self):
        super().setUp()
        without_offers(self)

    test_every_task_finishes_in_either_wording = None

    def run_fix(self, *edits, judge=confirmed, request=REQUEST):
        self.chat = self.ws.create_conversation("shop")["id"]
        self.base, self.model = self.repo.head("main"), Reviewer(list(edits), judge)
        with patch("rockflow.conversation.load_model", return_value=self.model):
            run = self.ws.send(self.chat, request)
            return self.ws.send(self.chat, approval(run)) if run.get("test_review_tree") else run

    def ready(self, *edits, **options):
        run = self.run_fix(*edits, **options)
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertTrue(self.ws.acceptance("shop", run["id"])["eligible"])
        return run

    def stops(self, *edits, **options):
        run = self.run_fix(*edits, **options)
        self.assertEqual(run["status"], "blocked", run.get("proof_of_fix"))
        self.assertNotEqual((run.get("proof_of_fix") or {}).get("status"), behavior_examples.CONFIRMED)
        self.assertFalse(self.ws.acceptance("shop", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)
        return run


class Counts(Shop):
    def test_a_new_test_that_the_review_confirms(self):
        run = self.ready(FIX, SHOWN)
        proof = run["proof_of_fix"]
        self.assertEqual((proof["status"], proof["request_coverage"]), (behavior_examples.CONFIRMED, "independent_review"))
        self.assertEqual(proof["request_tests"]["confirmed"], [LABEL])
        self.assertEqual(self.model.asked[0]["tests"], [LABEL])
        self.assertIn("independent review", view.proof_copy(run)[2])
        self.assertEqual([line for line in view.caveats(run) if "not demonstrated" in line], [])

    def test_only_the_confirmed_one_of_two_is_recorded(self):
        other = tested("large", "orders", "self.assertEqual(orders.shipping(50) + 0, 0)")
        run = self.ready(FIX, SHOWN, other, judge=lambda tests: [
            dict(row, shows_request=row["test"] == LABEL) for row in confirmed(tests)])
        self.assertEqual(run["proof_of_fix"]["request_tests"]["confirmed"], [LABEL])

    def test_a_folder_called_dir_hides_nothing(self):
        setup = "    def setUp(self):\n        self.dir = tempfile.mkdtemp()\n        self.addCleanup(shutil.rmtree, self.dir)\n\n    def test_limit"
        self.ready(FIX, dict(SHOWN, new="import shutil\nimport tempfile\n" + SHOWN["new"].replace("    def test_limit", setup)))

    def test_the_owner_is_told_the_rule_before_the_approval(self):
        self.chat = self.ws.create_conversation("shop")["id"]
        with patch("rockflow.conversation.load_model", return_value=Reviewer([FIX, SHOWN])):
            question = self.ws.send(self.chat, REQUEST)["question"]
        self.assertIn("fails at its own assertion on the original", question)
        self.assertIn("independent review confirms", question)


    def test_a_log_line_the_test_waits_for(self):
        """assertLogs fails inside the standard library, at the line of the test that asked for it."""
        self.ready(edit("orders.py", "def total", "import logging\n\n\ndef total"),
                   edit("orders.py", "    return 0 if amount > 50 else 5", "    if amount > 50:\n        logging.info('free shipping')\n        return 0\n    return 5"),
                   tested("log", "orders", "with self.assertLogs(level='INFO') as found:", "    orders.shipping(80)", "self.assertIn('free shipping', found.output[0])"),
                   request="Log a line when shipping is free. It is missing today.")

    def test_a_file_of_the_same_name_in_another_folder(self):
        for folder in ("a", "b"):
            (self.repo.root / "tests" / folder).mkdir()
            (self.repo.root / "tests" / folder / "__init__.py").write_text("")
        (self.repo.root / "tests/a/test_limit.py").write_text(SHOWN["new"].replace("50", "80"))
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Two fictional folders")
        self.ready(FIX, dict(SHOWN, path="tests/b/test_limit.py"))


class StillStops(Shop):
    def test_the_review_does_not_confirm_it(self):
        for name, judge in (("it says no", lambda tests: confirmed(tests, False)), ("it says nothing", None)):
            with self.subTest(name):
                self.assertIn("did not confirm", self.stops(FIX, SHOWN, judge=judge)["error"])

    def test_a_malformed_confirmation_is_no_confirmation(self):
        for name, judge in (
                ("another test", lambda tests: confirmed(["tests/test_other.py::Other.test_other"])),
                ("too many", lambda tests: confirmed(tests) * 2), ("not true or false", lambda tests: confirmed(tests, "yes")),
                ("no evidence", lambda tests: [dict(confirmed(tests)[0], evidence="Yes.")])):
            with self.subTest(name):
                self.stops(FIX, SHOWN, judge=judge)

    def test_a_blocking_review(self):
        class Blocks(Reviewer):
            def complete(self, role, system, ctx):
                reply = super().complete(role, system, ctx)
                return dict(reply, verdict="block", findings=[dict(path="orders.py", issue="Wrong limit.")]) if role == "review" else reply

        with patch("test_own_test_evidence.Reviewer", Blocks):
            self.stops(FIX, SHOWN)

    def test_it_raises_an_error_on_the_original(self):
        crash = edit("orders.py", "return 0 if amount > 50 else 5", "return {True: 0, False: 5}[amount >= 50]")
        self.stops(crash, tested("limit", "orders", "self.assertEqual(orders.shipping('50' if orders.shipping(50) else 60), 0)"))
        self.assertEqual(self.model.asked, [None])

    def test_an_error_the_test_hides_before_its_assertion(self):
        added = edit("orders.py", "def shipping(amount):", "def free_from():\n    return 50\n\n\ndef shipping(amount):")
        hidden = "\n        ".join
        for name, body in (
                ("except", hidden(["try:", "    value = orders.free_from()", "except AttributeError:", "    value = None",
                                   "self.assertEqual(value, 50)"])),
                ("suppress", hidden(["import contextlib", "value = None", "with contextlib.suppress(AttributeError):",
                                     "    value = orders.free_from()", "self.assertEqual(value, 50)"])),
                ("finally", hidden(["def limit():", "    found = None", "    try:", "        found = orders.free_from()", "    finally:",
                                    "        return found", "self.assertEqual(limit(), 50)"])),
                ("the names it has", "self.assertIn('free_from', dir(orders))"),
                ("its dictionary", "self.assertIn('free_from', vars(orders))"),
                ("a helper", "self.assertEqual(tested_limit(), 50)\n\n\ndef tested_limit():\n    try:\n        return orders.free_from()\n"
                             "    except AttributeError:\n        return None"),
                ("a default", "self.assertIsNotNone(getattr(orders, 'free_from', None))")):
            with self.subTest(name):
                self.stops(added, FIX, tested("limit", "orders", body))
                self.assertEqual(self.model.asked, [None])

    def test_the_program_or_a_helper_made_the_assertion(self):
        strict = ORDERS.replace("def shipping(amount):\n", "def shipping(amount):\n    assert amount != 50\n")
        (self.repo.root / "orders.py").write_text(strict)
        self.repo.git("commit", "-am", "A fictional shop that asserts")
        self.stops(edit("orders.py", "    assert amount != 50\n    return 0 if amount > 50", "    return 0 if amount >= 50"), SHOWN)
        self.assertEqual(self.model.asked, [None])

    def test_one_failure_of_several_is_an_error(self):
        test = tested("limit", "orders", "for amount in (50, None):", "    with self.subTest(amount=amount):",
                      "        self.assertEqual(orders.shipping(amount), 0)")
        self.stops(edit("orders.py", "amount > 50", "amount is None or amount >= 50"), test)
        self.assertEqual(self.model.asked, [None])

    def test_it_already_passed_on_the_original(self):
        self.stops(FIX, tested("limit", "orders", "self.assertEqual(orders.shipping(80), 0)"))
        self.assertEqual(self.model.asked, [None])

    def test_there_is_no_test(self):
        self.stops(FIX)

    def test_an_existing_test_stays_protected(self):
        run = self.stops(FIX, edit("tests/test_orders.py", "orders.shipping(80)", "orders.shipping(50)"))
        self.assertEqual(run["failure_category"], "policy")

    def test_a_kept_test_that_fails(self):
        self.stops(edit("orders.py", "0 if amount > 50 else 5", "0"), SHOWN)

    def test_a_stated_result_still_needs_its_own_observation(self):
        """A request that names a call and its result is held to that call, whatever the review says of another test."""
        self.stops(FIX, SHOWN, request='orders.gift_note("Bo") should return "From Bo".')

    def test_a_requested_control_still_needs_a_check_of_the_page(self):
        button = edit("page.py", "<p>Total", "<button>Print</button><p>Total")
        self.stops(button, tested("print", "page", 'self.assertIn("Print", page.order_page("Ada", []))'),
                         request="Put a Print button above the Total line of the order page.")
        self.assertEqual([asked for asked in self.model.asked if asked], [])

    def test_code_the_request_names_needs_a_test_of_that_code(self):
        run = self.stops(FIX, SHOWN, request="Fix the greeting: use the name alone instead of a sentence in gift_note().")
        self.assertIn("names gift_note", run["error"])

    def test_another_check_shows_something_else_for_the_same_test(self):
        """The test passed, or crashed, on the original in one of two checks. The order of the checks does not matter."""
        for first in (True, False):
            for name, line in (("passed", f"amount = 50 if isinstance(sys.stdout, io.StringIO) == {first} else 80"),
                               ("crashed", f"amount = 50 if isinstance(sys.stdout, io.StringIO) == {first} or orders.shipping(50) == 0 else None")):
                with self.subTest(name, first=first):
                    self.setUp()
                    path = self.repo.root.parent / "shop.json"
                    config = load(path)
                    check = config["checks"][0]
                    save(path, dict(config, checks=[check, dict(check, name="second", argv=[a for a in check["argv"] if a != "-b"])]))
                    self.stops(FIX, tested("limit", "orders", "import sys, io", line, "self.assertEqual(orders.shipping(amount), 0)"))
                    self.assertEqual([asked for asked in self.model.asked if asked], [])

    def test_the_program_asserted_while_it_was_imported(self):
        (self.repo.root / "limits.py").write_text("import orders\nassert orders.shipping(50) == 0\nLIMIT = 50\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Fictional limits")
        self.stops(FIX, tested("limit", "orders", "import limits", "self.assertEqual(limits.LIMIT, 50)"))
        self.assertEqual(self.model.asked, [None])

    def test_an_error_reported_as_a_failure_is_an_error(self):
        test = tested("limit", "orders", "try:", "    value = orders.free_from", "except AttributeError:", "    self.fail('no limit')",
                      "self.assertEqual(value, 50)")
        self.stops(FIX, edit("orders.py", "def shipping", "free_from = 50\n\n\ndef shipping"), test)
        self.assertEqual(self.model.asked, [None])

    def test_accept_reads_the_confirmation_again(self):
        run = self.ready(FIX, SHOWN)
        path = Path(self.ws.view(self.chat)["turns"][-1]["run_directory"]) / "run.json"
        original = load(path)
        review = lambda s: s["attempts"][-1]["review"]
        for name, change in (
                ("the review's finding", lambda s: review(s)["request_findings"][0].update(shows_request=False)),
                ("no finding", lambda s: review(s).pop("request_findings")),
                ("another verdict", lambda s: review(s).update(verdict="block")),
                ("another test", lambda s: s["proof_of_fix"]["request_tests"].update(confirmed=["tests/test_page.py::Page.test_x"])),
                ("another candidate", lambda s: s["proof_of_fix"]["request_tests"].update(tree="0" * 40)),
                ("no record", lambda s: s["proof_of_fix"].pop("request_tests")),
                ("damaged findings", lambda s: review(s).update(request_findings=[3])),
                ("a damaged record", lambda s: s["proof_of_fix"].update(request_tests="x")),
                ("damaged runs", lambda s: s["proof_of_fix"].update(runs=["x"])),
                ("an incomplete comparison", lambda s: s["proof_of_fix"].update(incomplete=["regression"])),
                ("another result", lambda s: s["proof_of_fix"].update(fail_to_pass=[]))):
            with self.subTest(name):
                state = json.loads(json.dumps(original))
                change(state)
                save(path, state)
                self.assertFalse(self.ws.acceptance("shop", run["id"])["eligible"])
        save(path, original)
        self.assertTrue(self.ws.acceptance("shop", run["id"])["eligible"])


class ValuesAreNotControls(unittest.TestCase):
    def test_a_number_in_place_of_a_number_names_no_control(self):
        from rockflow import ui_requests
        for request in ("Members with an order of 200 or more pay 20 percent less instead of 10.",
                        "Orders with a coupon pay 5 instead of 10 percent.", "Show 20 rows per page instead of 10.",
                        "An order of 50 should charge 0 instead of 5 for it."):
            self.assertIsNone(ui_requests.parse(request), request)
        for request in ("Put a Save button next to Cancel instead of Close.", 'Show a Save button instead of "10".',
                        "Put Export above Help instead of 10.", "Show a Next button instead of 2.",
                        "Show the Buy button instead of $5.", "Show button 3 instead of 2.", "Show a Next link instead of 10%."):
            self.assertIsNotNone(ui_requests.parse(request), request)


if __name__ == "__main__":
    unittest.main()
