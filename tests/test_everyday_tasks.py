"""Ordinary work on one small fictional shop, from the request to Accept: how often is the owner needed?

The shop has protected tests, one of which prints into its own result line. Five requests follow one another, each on
the accepted result of the one before: a page improvement, a debugging fix, an improvement of the business rules, a
follow-up to it, and the removal of a feature that protected tests still require. A task counts as finished when the
owner did nothing beyond the request, one approval of the exact candidate (which names any protected test that goes)
and Accept.

Model replies are scripted, so this shows what RockFlow does with correct work, not how good a model's work is.
"""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from example.dashboard.fixture import MODELS
from rockflow import retirement
from rockflow.core import save
from rockflow.git import GitRepo
from rockflow.onboarding import regression_check
from rockflow.workspace import Workspace
from test_regression_evolution import findings
from test_verification_workflow import approval

ORDERS = '''def total(lines):
    return sum(price * count for price, count in lines)


def shipping(amount):
    return 0 if amount > 50 else 5


def gift_note(name):
    return "A gift from " + name
'''
PAGE = '''import html
import orders


def order_page(customer, lines):
    rows = "".join(f"<tr><td>{price}</td><td>{count}</td></tr>" for price, count in lines)
    return f"<h1>{html.escape(customer)}</h1><table>{rows}</table><p>Total {orders.total(lines)}</p>"
'''
TESTS = {
    "tests/test_orders.py": '''import sys
import unittest
import orders


class Orders(unittest.TestCase):
    def test_total(self):
        print("counting", end=" ", file=sys.stderr, flush=True)
        self.assertEqual(orders.total([(2, 3), (4, 1)]), 10)

    def test_small_orders_pay_shipping(self):
        self.assertEqual(orders.shipping(20), 5)

    def test_large_orders_ship_free(self):
        self.assertEqual(orders.shipping(80), 0)

    def test_gift_note(self):
        self.assertEqual(orders.gift_note("Ada"), "A gift from Ada")
''',
    "tests/test_page.py": '''import unittest
import page


class Page(unittest.TestCase):
    def test_the_customer_is_escaped(self):
        self.assertIn("<h1>&lt;Ada&gt;</h1>", page.order_page("<Ada>", []))

    def test_the_total_is_shown(self):
        self.assertIn("Total 6", page.order_page("Ada", [(2, 3)]))
'''}


def edit(path, old, new):
    return dict(path=path, old=old, new=new)


def tested(name, module, *lines):
    body = "".join(f"        {line}\n" for line in lines)
    return dict(path=f"tests/test_{name}.py", old="", new=(
        f"import unittest\nimport {module}\n\n\nclass {name.title()}(unittest.TestCase):\n    def test_{name}(self):\n{body}"))


TASKS = [
    ("page improvement", 'Show "No items yet" on the order page when an order is empty.', [
        edit("page.py", '    return f"<h1>', '    rows = rows or "<tr><td>No items yet</td></tr>"\n    return f"<h1>'),
        tested("empty", "page", 'self.assertIn("No items yet", page.order_page("Ada", []))',
               'self.assertNotIn("No items yet", page.order_page("Ada", [(1, 1)]))')]),
    ("debugging fix", "An order of exactly 50 is charged shipping. It should ship free.", [
        edit("orders.py", "amount > 50", "amount >= 50"),
        tested("limit", "orders", "self.assertEqual(orders.shipping(50), 0)", "self.assertEqual(orders.shipping(49), 5)")]),
    ("business improvement", "Add a member discount: members pay 10 percent less on the total.", [
        edit("orders.py", "def shipping", "def member_total(lines):\n    return total(lines) * 90 / 100\n\n\ndef shipping"),
        tested("member", "orders", "self.assertEqual(orders.member_total([(50, 2)]), 90)")]),
    ("follow-up", "Members with an order of 200 or more pay 20 percent less instead of 10.", [
        edit("orders.py", "    return total(lines) * 90 / 100\n",
             "    amount = total(lines)\n    return amount * (80 if amount >= 200 else 90) / 100\n"),
        tested("tier", "orders", "self.assertEqual(orders.member_total([(100, 2)]), 160)",
               "self.assertEqual(orders.member_total([(199, 1)]), 179.1)")]),
    ("feature removal", "Remove the gift note. We no longer offer it.", [
        edit("orders.py", '\n\ndef gift_note(name):\n    return "A gift from " + name\n', "")]),
]


# The same work, worded as an addition: what is asked for decides nothing about what RockFlow makes of it.
WORDED_AS_ADDITIONS = {
    "page improvement": 'Add a "No items yet" row to the order page for empty orders.',
    "debugging fix": "Add free shipping for an order of exactly 50.",
    "follow-up": "Add a 20 percent member discount for orders of 200 or more."}


class Engineer:
    """A model whose work is right the first time."""
    label = "scripted shop"

    def __init__(self, edits):
        self.edits, self.implement_calls = edits, 0

    def for_model(self, entry):
        return self

    def complete(self, role, system, ctx):
        if role == "intake":
            return {"action": "change", "target": "shop"}
        paths = sorted({e["path"] for e in self.edits})
        if role in ("plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": [e["path"] for e in self.edits if e["old"]]}}
        if role == "plan":
            return dict(summary="Do what is asked", steps=["Change the program and test it."], paths=paths, checks=[])
        if role == "implement":
            self.implement_calls += 1
            return dict(summary="Do what is asked", edits=[dict(e) for e in self.edits])
        reply = dict(verdict="pass", findings=[], summary="The change matches the request.")
        rows = (ctx.get("test_evolution") or {}).get("tests")
        if rows:
            reply["test_findings"] = findings(rows)
        if ctx.get("request_tests"):
            reply["request_findings"] = [dict(test=name, shows_request=True, evidence=f"{name} asserts what the request asks for.")
                                         for name in ctx["request_tests"]["tests"]]
        return reply


class EverydayTasks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        files = {"orders.py": ORDERS, "page.py": PAGE, **TESTS}
        for name, content in files.items():
            (root / "shop" / name).parent.mkdir(parents=True, exist_ok=True)
            (root / "shop" / name).write_text(content)
        self.repo = GitRepo(root / "shop")
        self.repo.init("main")
        self.repo.git("config", "user.name", "Fictional shop author")
        self.repo.git("config", "user.email", "shop@example.invalid")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "A fictional shop")
        save(root / "shop.json", {
            "repo": "shop", "storage": "runs", "base": "main", "read": ["*"], "write": ["*.py", "tests/*"], "corrections": 0, "ask_about_tests": False,
            "adapter": "workflow_apps:AppModel", "checks": [regression_check(sys.executable, "unittest", sorted(files), sorted(TESTS))]})
        self.ws = Workspace(root / "home")
        save(self.ws.home / "projects.json", {"projects": [dict(id="shop", name="shop", config=str(root / "shop.json"))]})
        save(self.ws.home / "models.json", MODELS)

    def attempt(self, chat, request, edits):
        """(why it did not finish or "", the replies the owner had to give between the request and Accept)"""
        engineer, replies = Engineer(edits), []
        with patch("rockflow.conversation.load_model", return_value=engineer):
            run = self.ws.send(chat, request)
            while run["status"] == "needs_input" and len(replies) < 3:
                if "retirement_review" in run:
                    replies.append("yes to these protected tests")
                    run = self.ws.send(chat, retirement.reply(run["retirement_review"]))
                elif run.get("test_review_tree"):
                    replies.append("approval of the exact candidate")
                    run = self.ws.send(chat, approval(run))
                else:
                    break
        if run["status"] != "ready":
            return run.get("error") or run.get("question") or run["status"], replies
        self.assertEqual(engineer.implement_calls, 1)
        shown = self.ws.acceptance("shop", run["id"], include_diff=True)
        self.ws.accept("shop", run["id"], run["commit"], preview_id=shown["preview_id"])
        self.assertEqual(self.repo.head("main"), run["commit"])
        return "", replies

    def measure(self, words=None):
        """{task: (why it did not finish or "", the owner's replies)}, each on the latest accepted result."""
        return {name: self.attempt(self.ws.create_conversation("shop")["id"], (words or {}).get(name, request), edits)
                for name, request, edits in TASKS}

    def test_every_task_finishes_in_either_wording(self):
        one, yes = ("", ["approval of the exact candidate"]), ("", ["yes to these protected tests"])
        for words in ({}, WORDED_AS_ADDITIONS):
            with self.subTest(words=bool(words)):
                self.setUp()
                self.assertEqual(self.measure(words), {
                    "page improvement": one, "debugging fix": one, "business improvement": one, "follow-up": one,
                    "feature removal": yes})
                kept = self.repo.git("show", "main:tests/test_orders.py").decode()
                self.assertEqual(kept, TESTS["tests/test_orders.py"].split("\n    def test_gift_note")[0])
                self.assertEqual(self.repo.git("show", "main:tests/test_page.py").decode(), TESTS["tests/test_page.py"])


def report():
    """The measure as a table: python tests/test_everyday_tasks.py --measure, with the repository on the path."""
    for title, words in (("In the owner's words", {}), ("Worded as additions", WORDED_AS_ADDITIONS)):
        case = EverydayTasks("measure")
        case.setUp()
        try:
            outcome = case.measure(words)
        finally:
            case.doCleanups()
        print(f"{title}: {sum(not reason for reason, _ in outcome.values())} of {len(outcome)} finished")
        for name, (reason, replies) in outcome.items():
            print(f"  {name}: {'stopped' if reason else 'finished'}; owner: {', '.join(replies) or 'nothing'}"
                  + (f"; {reason[:160]}" if reason else ""))


if __name__ == "__main__":
    report() if "--measure" in sys.argv else unittest.main()
