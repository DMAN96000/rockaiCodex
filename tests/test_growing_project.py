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
from rockflow.core import load, save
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
        self.assertIn(regression_tests.UNGUARDED + " The model says: ", self.said(run))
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


PYTEST_STYLE = edit("tests/test_late.py", "", 'import loans\n\n\ndef test_late():\n    assert loans.late([{"due": 3}], 5)\n')
CLOSED = edit("tests/test_loans.py", '["Moss"])\n', '["Moss"])\n\n    def test_late(self):\n        self.assertEqual(loans.late([], 5), [])\n')


class AskedOnce(Library):
    """Asking for the missing test never costs the change anything: a reply that cannot be used leaves it as it was."""

    def reply(self, answer, first=(LATE,), then=(), request="Add a list of late loans."):
        """answer: the reply to the request for a test. then: the edits of a correction."""
        team = self

        class Scripted(Team):
            def complete(self, role, system, ctx):
                feedback = ctx.get("feedback") or {}
                if role != "implement" or not ctx["observations"]:
                    return super().complete(role, system, ctx)
                self.contexts[role].append(ctx)
                if "regression_tests" in feedback:
                    team.asked += 1
                    return answer if isinstance(answer, dict) else dict(summary="A test of late loans", edits=[dict(e) for e in answer])
                return dict(summary="Do what is asked", edits=[dict(e) for e in (then if feedback else first)])

        self.asked = 0
        with patch(__name__ + ".Team", Scripted):
            return self.ask(request, list(first))

    def test_an_unusable_reply_leaves_the_change_ready(self):
        for answer in ({"nonsense": 1}, {"question": "Which date is late?"}, {"replan": "Another file is needed."}, [PYTEST_STYLE], [CLOSED],
                       [dict(LATE_TEST, path="test_late.py")], [LATE_TEST, edit("greet.py", "", "X = 1\n")], [dict(LATE_TEST, new="def broken(:\n")],
                       [dict(LATE_TEST, new=LATE_TEST["new"].replace("unittest.TestCase", "object"))], [dict(LATE_TEST, path="tests/area/test_late.py")],
                       [dict(LATE_TEST, new=LATE_TEST["new"].replace("    def test_", '    @unittest.skip("later")\n    def test_'))]):
            with self.subTest(str(answer)[:120]):
                self.setUp()
                run = self.reply(answer)
                self.assertEqual((run["status"], self.replies), ("ready", 1), run.get("error"))
                self.assertEqual(run["files_modified"], ["loans.py"])
                self.assertIn(regression_tests.UNGUARDED, self.said(run))
                self.accept(run)

    def test_a_protected_folder_takes_no_test_and_is_no_dead_end(self):
        for protected, asked in (["tests/*"], 0), (["tests/test_l*"], 2):
            with self.subTest(protected):
                self.setUp()
                config = Path(self.ws.home).parent / "library.json"
                raw = load(config)
                raw["checks"][0]["protected_paths"] = protected
                save(config, raw)
                run = self.reply([LATE_TEST])
                self.assertEqual((run["status"], self.replies, self.asked), ("ready", 1, asked), run.get("error"))
                self.assertEqual(run["files_modified"], ["loans.py"])
                self.assertIn(regression_tests.UNGUARDED, self.said(run))
                self.accept(run)

    def test_the_reviewer_is_told_that_the_file_was_added(self):
        run = self.reply([LATE_TEST])
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(self.team.contexts["review"][-1]["added_files"]["paths"], ["tests/test_late.py"])

    def test_a_change_with_few_model_calls_left_keeps_them(self):
        config = Path(self.ws.home).parent / "library.json"
        save(config, dict(load(config), budgets={"calls_per_run": 7}))
        run = self.reply([LATE_TEST])
        self.assertEqual((run["status"], self.asked), ("ready", 0), run.get("error"))

    def test_it_uses_up_no_correction_of_the_change(self):
        config = Path(self.ws.home).parent / "library.json"
        broken = edit("loans.py", LATE["old"], "import calender_of_loans\n\n\n" + LATE["new"])
        save(config, dict(load(config), corrections=1))
        run = self.reply([LATE_TEST], first=[broken], then=[edit("loans.py", "import calender_of_loans\n\n\n", "")])
        self.assertEqual((run["status"], self.asked), ("ready", 1), run.get("error"))
        self.assertEqual(sorted(run["files_modified"]), ["loans.py", "tests/test_late.py"])

    def test_a_test_of_the_feature_that_fails_is_not_put_aside(self):
        """It may be the feature that is wrong. The change stops as with any failing test, and is kept."""
        wrong = dict(LATE_TEST, new=LATE_TEST["new"].replace('5), [{"due": 3}]', '5), [{"due": 4}]'))
        self.assertNotEqual(wrong, LATE_TEST)
        run = self.reply([wrong])
        self.assertEqual(run["status"], "blocked")
        self.assertFalse(self.ws.acceptance("library", run["id"])["eligible"])

    def test_words_about_the_code_need_none(self):
        for request, change in (("Add a docstring to titles.", '    """The titles."""\n'), ("Add a comment that explains titles.", "    # The titles.\n")):
            with self.subTest(request):
                self.setUp()
                run = self.reply([LATE_TEST], first=[edit("loans.py", "def titles(loans):\n", "def titles(loans):\n" + change)], request=request)
                self.assertEqual((run["status"], self.asked, self.said(run)), ("ready", 0, ""), run.get("error"))

    def test_hidden_tests_are_not_named(self):
        (self.repo.root / "tests/test_secret.py").write_text("import unittest\nimport loans\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "A hidden test")
        config = Path(self.ws.home).parent / "library.json"
        raw = load(config)
        raw["checks"].append(dict(name="secret", kind="behavioral", always=True, argv=[sys.executable, "-m", "unittest", "tests/test_secret.py"],
                                  visibility="hidden", protected_paths=["tests/test_secret.py"]))
        save(config, raw)
        self.ask("Add a list of late loans.", [LATE, LATE_TEST])
        self.assertEqual(self.team.contexts["implement"][0]["regression_tests"]["tests_that_name_the_changed_modules"], ["tests/test_loans.py"])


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

    def test_a_planned_test_that_nobody_could_write_does_not_hold_the_change(self):
        run = self.ask("Add a list of late loans.", [LATE], [], plans=[["loans.py"], ["loans.py", "tests/test_late.py"]], behaviors=self.BEHAVIOR)
        self.assertEqual((run["status"], self.replies), ("ready", 2), run.get("error"))
        self.assertIn(regression_tests.UNGUARDED, self.said(run))
        self.accept(run)

    TODAY = dict(situation="A loan is due today", expected="It is not in the list", example="due 5, today 5", value=[], today="")
    TWICE = [["loans.py"], ["loans.py", "tests/test_late.py"]]

    def test_a_test_in_another_file_than_planned_counts(self):
        run = self.ask("Add a list of late loans.", [LATE], [dict(LATE_TEST, path="tests/test_overdue.py")], plans=self.TWICE, behaviors=self.BEHAVIOR)
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(sorted(run["files_modified"]), ["loans.py", "tests/test_overdue.py"])

    def test_a_later_test_that_misses_the_confirmed_value_is_not_taken(self):
        other = tested("late", "loans", 'self.assertEqual(len(loans.late([{"due": 3}], 5)), 1)')
        run = self.ask("Add a list of late loans.", [LATE], [other], plans=self.TWICE, behaviors=self.BEHAVIOR)
        self.assertEqual((run["status"], run["files_modified"]), ("ready", ["loans.py"]), run.get("error"))
        self.assertIn(regression_tests.UNGUARDED, self.said(run))

    def test_a_yes_to_a_test_that_never_came_starts_no_checks(self):
        config = Path(self.ws.home).parent / "library.json"
        save(config, dict(load(config), run_checks_after_yes=True))
        run = self.ask("Add a list of late loans.", [LATE], [], plans=self.TWICE, behaviors=self.BEHAVIOR)
        self.assertEqual((run["status"], self.replies), ("ready", 2), run.get("error"))

    def test_the_second_plan_hides_no_behavior_the_owner_asked_to_see(self):
        rows = [self.BEHAVIOR + [self.TODAY], self.BEHAVIOR]

        class Scripted(Team):
            def complete(self, role, system, ctx):
                reply = super().complete(role, system, ctx)
                return dict(reply, behaviors=rows[min(len(self.contexts["plan"]), 2) - 1]) if role == "plan" and "inspect" not in reply else reply
        questions, send = [], self.ws.send

        def sent(*args):
            run = send(*args)
            questions.append(run.get("question") or "")
            return run
        with patch(__name__ + ".Team", Scripted), patch.object(self.ws, "send", sent):
            self.ask("Add a list of late loans. Show me the expected behavior before any code.", [LATE], [], plans=self.TWICE)
        self.assertIn("A loan was due before today", questions[0])
        self.assertIn("A loan is due today", questions[0])

    def test_the_second_plan_adds_a_test_and_changes_nothing_else(self):
        """A question, or a plan of other files or without a check, is not taken over, and nobody is asked."""
        config = Path(self.ws.home).parent / "library.json"
        raw = load(config)
        raw["checks"].append(dict(name="lint", kind="static", always=False, argv=[sys.executable, "-c", "import loans"], purpose="It loads.", applies_when="Asked for."))
        save(config, raw)
        for second in ({"question": "What is late?"}, {"no_change": "It is there."}, dict(summary="s", steps=["a"], paths=["other.py"], checks=[], behaviors=[])):
            with self.subTest(second=str(second)):
                class Scripted(Team):
                    def complete(self, role, system, ctx):
                        reply = super().complete(role, system, ctx)
                        if role != "plan" or "inspect" in reply:
                            return reply
                        return second if ctx.get("revision_reason") else dict(reply, checks=["lint"])
                with patch(__name__ + ".Team", Scripted):
                    run = self.ask("Add a list of late loans.", [LATE])
                self.assertEqual((run["status"], self.replies), ("ready", 1), run.get("error"))
                self.assertIn("lint", [row["name"] for row in run["attempts"][-1]["checks"]])

    def test_a_planner_that_sees_no_useful_test_is_not_asked_again(self):
        run = self.ask("Add a list of late loans.", [LATE], plans=[["loans.py"]])
        self.assertEqual((run["status"], len(self.team.contexts["plan"]), len(self.team.contexts["implement"])), ("ready", 2, 1), run.get("error"))
        self.assertIn(regression_tests.UNGUARDED, self.said(run))


if __name__ == "__main__":
    unittest.main()
