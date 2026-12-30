"""A made-up library app that grows feature by feature: does each feature leave a test that guards it?

The planner, the implementer and the reviewer are scripted. Git, the test runs, the approval and Accept are real. One
later change breaks an earlier feature, and only the test that feature brought says so.
"""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from example.dashboard.fixture import MODELS
from rockflow import regression_tests
from rockflow.core import save
from rockflow.dashboard import view
from rockflow.git import GitRepo
from rockflow.onboarding import regression_check
from rockflow.workspace import Workspace
from clean_chats import without_offers
from test_everyday_tasks import edit, tested
from test_regression_evolution import findings
from test_verification_workflow import approval

LOANS = '''def titles(loans):
    return [loan["title"] for loan in loans]
'''
TESTS = '''import unittest
import loans


class Loans(unittest.TestCase):
    def test_titles(self):
        self.assertEqual(loans.titles([{"title": "Moss"}]), ["Moss"])
'''


def added(code):
    return edit("loans.py", 'def titles(loans):', code + '\n\ndef titles(loans):')


LATE = added('def late(loans, today):\n    return [loan for loan in loans if loan["due"] < today]\n')
LATE_TEST = tested("late", "loans", "self.assertEqual(loans.late([{\"due\": 3}, {\"due\": 5}, {\"due\": 7}], 5), [{\"due\": 3}])")
FEE = added('def fee(loan, today):\n    return 2 * max(0, today - loan["due"])\n')
FEE_TEST = tested("fee", "loans", 'self.assertEqual(loans.fee({"due": 3}, 5), 4)', 'self.assertEqual(loans.fee({"due": 9}, 5), 0)')
WEAK_TEST = tested("fee", "loans", 'self.assertIsNotNone(loans.fee({"due": 3}, 5))')
BROKEN = edit("loans.py", 'if loan["due"] < today]', 'if loan["due"] <= today]')
RESERVE = added('def reserve(book, person):\n    return dict(book, reserved=person)\n')
RESERVE_TEST = tested("reserve", "loans", 'self.assertEqual(loans.reserve({"title": "Moss"}, "Ada"), {"title": "Moss", "reserved": "Ada"})')


class Team:
    """plans: the files each plan reply names, or None to take them from the edits. rounds: the edits of each implement reply."""
    label = "scripted library"

    def __init__(self, rounds, plans=None, guards=True, behaviors=None):
        self.rounds, self.plans, self.guards, self.behaviors = list(rounds), plans, guards, behaviors
        self.contexts = {"plan": [], "implement": [], "review": []}

    def for_model(self, entry):
        return self

    def complete(self, role, system, ctx):
        if role == "intake":
            return {"action": "change", "target": "library"}
        everything = [e for edits in self.rounds for e in edits]
        if role in ("plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": ["loans.py"]}}
        self.contexts[role].append(ctx)
        if role == "plan":
            turn = len(self.contexts["plan"]) - 1
            paths = self.plans[min(turn, len(self.plans) - 1)] if self.plans else sorted({e["path"] for e in everything})
            reply = dict(summary="Do what is asked", steps=["Change the program."], paths=paths, checks=[])
            if "test_questions" in ctx:
                reply["behaviors"] = self.behaviors if any("tests/" in path for path in paths) else []
            return reply
        if role == "implement":
            edits = self.rounds[min(len(self.contexts["implement"]), len(self.rounds)) - 1]
            return dict(summary="Do what is asked" if edits else "The shown list is made by a library, so no test here is useful.", edits=[dict(e) for e in edits])
        reply = dict(verdict="pass", findings=[], summary="The change matches the request.")
        if ctx.get("test_evolution"):
            reply["test_findings"] = findings(ctx["test_evolution"]["tests"])
        if "confirmed_behaviors" in ctx:
            reply["behavior_findings"] = [dict(test=name, behavior=ctx["confirmed_behaviors"]["behaviors"][0]["id"], matches=True, evidence="It asserts that exact list.")
                                          for name in ctx["confirmed_behaviors"]["tests"]]
        if "new_tests" in ctx and self.guards is not None:
            reply["regression_findings"] = [dict(test=name, checks="A loan that is due today must not be called late.", guards=self.guards)
                                            for name in ctx["new_tests"]["tests"]]
        return reply


class Library(unittest.TestCase):
    asking, opened = False, []

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        files = {"loans.py": LOANS, "tests/test_loans.py": TESTS}
        for name, content in files.items():
            (root / "library" / name).parent.mkdir(parents=True, exist_ok=True)
            (root / "library" / name).write_text(content)
        self.repo = GitRepo(root / "library")
        self.repo.init("main")
        self.repo.git("config", "user.name", "Fictional library author")
        self.repo.git("config", "user.email", "library@example.invalid")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "A fictional library")
        save(root / "library.json", {
            "repo": "library", "storage": "runs", "base": "main", "read": ["*"], "write": ["*"], "corrections": 2, "ask_about_tests": self.asking,
            "adapter": "workflow_apps:AppModel", "checks": [
                dict(regression_check(sys.executable, "unittest", sorted(files), ["tests/test_loans.py"]), project_tests=self.opened)]})
        self.ws = Workspace(root / "home")
        save(self.ws.home / "projects.json", {"projects": [dict(id="library", name="library", config=str(root / "library.json"))]})
        save(self.ws.home / "models.json", MODELS)
        without_offers(self)

    def ask(self, request, *rounds, **how):
        self.chat = self.ws.create_conversation("library")["id"]
        self.team, self.replies = Team(rounds, **how), 0
        with patch("rockflow.conversation.load_model", return_value=self.team):
            run = self.ws.send(self.chat, request)
            while run["status"] == "needs_input" and self.replies < 3:
                self.replies += 1
                run = self.ws.send(self.chat, approval(run) if run.get("test_review_tree") else "yes")
        return run

    def accept(self, run):
        self.assertEqual(run["status"], "ready", run.get("error") or run.get("question"))
        shown = self.ws.acceptance("library", run["id"], include_diff=True)
        self.ws.accept("library", run["id"], run["commit"], preview_id=shown["preview_id"])
        self.assertEqual(self.repo.head("main"), run["commit"])

    def said(self, run):
        return dict((name, text) for name, text, _ in view.evidence_lines(run)).get("Regression test", "")


class Growing(Library):
    def test_an_early_feature_that_a_later_change_breaks_is_caught_by_its_own_test(self):
        for request, edits in (("Add a list of late loans.", [LATE, LATE_TEST]), ("Add a late fee of 2 per day.", [FEE, FEE_TEST])):
            self.accept(self.ask(request, edits))
            self.assertEqual(self.replies, 1)  # The approval of the exact candidate, as before.
            self.assertEqual(len(self.team.contexts["implement"]), 1)
        base = self.repo.head("main")
        run = self.ask("Add reservations of a book.", [RESERVE, BROKEN, RESERVE_TEST])
        self.assertEqual(run["status"], "blocked")
        self.assertIn("test_late", str(run["attempts"][0]["checks"]))
        self.assertFalse(self.ws.acceptance("library", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), base)
        repaired = edit("loans.py", BROKEN["new"], BROKEN["old"])
        run = self.ask("Add reservations of a book.", [RESERVE, BROKEN, RESERVE_TEST], [repaired])  # Told of the failure, the change is corrected.
        self.assertIn("test_late", str(self.team.contexts["implement"][1]["feedback"]))
        self.accept(run)
        names = self.repo.names("ls-tree", "-r", "--name-only", "-z", "main")
        self.assertEqual([name for name in names if name.startswith("tests/")],
                         ["tests/test_fee.py", "tests/test_late.py", "tests/test_loans.py", "tests/test_reserve.py"])

    def test_a_feature_without_a_test_is_asked_for_one_once_before_any_approval(self):
        run = self.ask("Add a list of late loans.", [LATE], [LATE_TEST])
        self.assertEqual(self.replies, 1)
        self.assertEqual([("regression_tests" in (ctx["feedback"] or {})) for ctx in self.team.contexts["implement"]], [False, True])
        self.assertIn("late", self.said(run))
        self.assertEqual(run["regression_tests"]["unguarded"], "")
        self.accept(run)

    def test_a_feature_that_gets_no_useful_test_is_ready_and_says_so(self):
        run = self.ask("Add a list of late loans.", [LATE], [])
        self.assertEqual(len(self.team.contexts["implement"]), 2)  # Asked once, not again.
        self.assertIn(regression_tests.UNGUARDED, self.said(run))
        self.assertIn("no test here is useful", self.said(run))
        self.accept(run)

    def test_a_test_that_would_not_notice_is_said_to_be_none(self):
        run = self.ask("Add a late fee of 2 per day.", [FEE, WEAK_TEST], guards=False)
        self.assertIn(regression_tests.WEAK, self.said(run))
        self.accept(run)

    def test_a_test_that_passes_without_the_change_guards_nothing_whatever_the_review_says(self):
        old = tested("again", "loans", 'self.assertEqual(loans.titles([]), [])')
        run = self.ask("Add a late fee of 2 per day.", [FEE, old])
        self.assertIn(regression_tests.WEAK, self.said(run))

    def test_a_review_that_says_nothing_or_nonsense_about_the_tests_stops_nothing(self):
        for guards in (None, "maybe"):
            with self.subTest(guards):
                self.setUp()
                run = self.ask("Add a late fee of 2 per day.", [FEE, FEE_TEST], guards=guards)
                self.assertEqual(run["status"], "ready", run.get("error"))
                self.assertEqual(self.said(run), "Fee. The review did not say whether it would notice this feature breaking.")

    def test_the_tests_near_the_change_are_named_and_a_new_file_needs_one_too(self):
        run = self.ask("Add a list of late loans.", [LATE, LATE_TEST])
        told = self.team.contexts["implement"][0]["regression_tests"]
        self.assertEqual(told["tests_that_name_the_changed_modules"], ["tests/test_loans.py"])
        self.assertIn("read-only here", told["instructions"])
        self.assertEqual(run["status"], "ready")
        self.setUp()
        run = self.ask("Create a module that greets a reader.", [edit("greet.py", "", 'def hello(name):\n    return "Hello " + name\n')],
                       [tested("greet", "greet", 'self.assertEqual(greet.hello("Ada"), "Hello Ada")')])
        self.assertEqual((run["status"], len(self.team.contexts["implement"])), ("ready", 2), run.get("error"))

    def test_words_and_looks_need_none(self):
        run = self.ask("Add a note about opening hours.", [edit("HOURS.md", "", "Open from nine.\n")])
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(len(self.team.contexts["implement"]), 1)
        self.assertEqual(self.said(run), "")


class Extending(Library):
    """The owner's settings let a change add to this existing test file."""
    opened = ["tests/test_loans.py"]

    def test_a_feature_extends_the_test_file_of_its_area(self):
        method = edit("tests/test_loans.py", '["Moss"])\n', '["Moss"])\n\n    def test_a_loan_due_today_is_not_late(self):\n        self.assertEqual(loans.late([{"due": 5}], 5), [])\n')
        run = self.ask("Add a list of late loans.", [LATE, method])
        self.assertIn("test_evolution lists it", self.team.contexts["plan"][0]["regression_tests"]["instructions"])
        self.assertEqual(self.said(run), "A loan due today is not late.")
        self.accept(run)
        self.assertNotIn("tests/test_late.py", self.repo.names("ls-tree", "-r", "--name-only", "-z", "main"))


class Asking(Library):
    """The owner is asked what a new test should expect before any edit, as before. The missing test is planned before that question."""
    asking = True
    BEHAVIOR = [dict(situation="A loan was due before today", expected="It is in the list of late loans", example="due 3, today 5", value=[{"due": 3}], today="")]

    def test_the_question_comes_once_and_before_any_edit(self):
        run = self.ask("Add a list of late loans.", [LATE, LATE_TEST], plans=[["loans.py"], ["loans.py", "tests/test_late.py"]], behaviors=self.BEHAVIOR)
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual((len(self.team.contexts["plan"]), len(self.team.contexts["implement"])), (2, 1))
        self.assertEqual(self.replies, 2)  # What the test should expect, and the exact candidate.

    def test_a_planner_that_sees_no_useful_test_is_not_asked_again(self):
        run = self.ask("Add a list of late loans.", [LATE], plans=[["loans.py"]])
        self.assertEqual((run["status"], len(self.team.contexts["plan"]), len(self.team.contexts["implement"])), ("ready", 2, 1), run.get("error"))
        self.assertIn(regression_tests.UNGUARDED, self.said(run))


if __name__ == "__main__":
    unittest.main()
