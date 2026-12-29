"""Existing project tests that change with the behavior they assert, in a disposable fictional project.

garden/notes.py has tidy(" Red Fern ") -> "red fern" and slug(). The project owner lists tests/test_notes.py in the
check's project_tests. The request makes tidy join its words with "-": the revised test expects "red-fern", which the
original does not return, and the lowercase, trim and empty-input checks stay as they are.

Model replies are scripted. Git, the project's unittest runs on the local runner, approvals and acceptance are real
and stay inside the temporary directory.
"""
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from example.dashboard.fixture import MODELS
from rockflow import evolution
from rockflow.core import Settings, Stop, load, save
from rockflow.engine import Engine
from rockflow.git import GitRepo
from rockflow.onboarding import regression_check
from rockflow.workspace import Workspace
from clean_chats import without_offers
from test_verification_workflow import approval


REQUEST = "tidy joins the words of a plant name with a hyphen."
SOURCE, NOTES, TAGS, SUPPORT, ADDED = "notes.py", "tests/test_notes.py", "tests/test_tags.py", "tests/support.py", "tests/test_more.py"
BEFORE = '''def tidy(text):
    return text.strip().lower()


def label(text):
    return text.title()


def slug(text):
    return text.lower().replace(" ", "_")
'''
AFTER = BEFORE.replace("text.strip().lower()", 'text.strip().lower().replace(" ", "-")')
FERN = '        self.assertEqual(notes.tidy(" Red Fern "), "red fern")\n'
HYPHEN = FERN.replace('"red fern"', '"red-fern"')
HEAD = "import unittest\nimport notes\n\n\nclass Notes(unittest.TestCase):\n"
KEEP = '''    def test_lowercase(self):
        self.assertEqual(notes.tidy("MOSS"), "moss")

    def test_trim(self):
        self.assertEqual(notes.tidy("  moss "), "moss")

    def test_empty(self):
        self.assertEqual(notes.tidy(""), "")
'''
TIDY = "    def test_tidy(self):\n" + FERN
TESTS = HEAD + TIDY + "\n" + KEEP
TAG_TESTS = ("import unittest\nimport notes\n\n\nclass Tags(unittest.TestCase):\n    def test_slug(self):\n"
             '        self.assertEqual(notes.slug("Red Moss"), "red_moss")\n')
CODE = dict(path=SOURCE, old=BEFORE, new=AFTER)
VALUE = dict(path=NOTES, old=FERN, new=HYPHEN)
LABEL = NOTES + "::Notes.test_tidy"


def revised(old, new):
    return dict(path=NOTES, old=old, new=new)


def findings(rows, **changes):
    return [dict(dict(test=row["test"], change=row["change"], relevant=True, coverage_retained=True, rejects_incorrect=True,
                      incorrect_implementation="tidy that leaves the space in place for " + row["test"],
                      evidence="The diff and the recorded runs show what " + row["test"] + " asserts."), **changes)
            for row in rows]


class Model:
    label = "scripted plant names"

    def __init__(self, rounds, verdict="pass", judge=findings, plan=None):
        self.rounds, self.verdict, self.judge, self.planned = rounds, verdict, judge, plan
        self.implement_calls, self.plan_calls, self.contexts, self.reviewed, self.feedback = 0, 0, {}, [], []

    def for_model(self, entry):
        return self

    def complete(self, role, system, ctx):
        if role == "intake":
            return {"action": "change", "target": "garden"}
        if role in ("plan", "implement") and not ctx["observations"]:
            return {"inspect": {"reads": [SOURCE, NOTES]}}
        self.contexts[role] = ctx
        if role == "plan":
            self.plan_calls += 1
            paths = sorted({e["path"] for edits in self.rounds for e in edits if isinstance(e, dict)})
            if self.planned and self.plan_calls == 1:
                paths = self.planned
            return dict(summary="Join words with a hyphen", steps=["Change tidy and what its test expects."], paths=paths, checks=[])
        if role == "implement":
            edits = self.rounds[min(self.implement_calls, len(self.rounds) - 1)]
            self.implement_calls += 1
            self.feedback.append(ctx.get("feedback"))
            if edits == ["replan"]:
                return {"replan": NOTES + " asserts the value this request changes"}
            return dict(summary="Join words with a hyphen", edits=[dict(e) for e in edits])
        if role == "review":
            self.reviewed.append(ctx)
            reply = dict(verdict="pass", findings=[], summary="The change matches the request.")
            if self.verdict == "block":
                reply = dict(verdict="block", summary="Needs work.", findings=[dict(path=SOURCE, issue="Tabs are not joined.")])
            rows = (ctx.get("test_evolution") or {}).get("tests")
            if rows and self.judge:
                reply["test_findings"] = self.judge(rows)
            return reply
        raise AssertionError(role)


class Garden(unittest.TestCase):
    corrections = 0
    tests, source = TESTS, BEFORE
    project_tests = [NOTES]
    extra_files = {}

    def setUp(self):
        without_offers(self)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        project = self.root / "garden"
        files = {SOURCE: self.source, NOTES: self.tests, TAGS: TAG_TESTS, SUPPORT: "PLANTS = ('fern',)\n",
                 "tests/data.json": "[]\n", **self.extra_files}
        for name, content in files.items():
            (project / name).parent.mkdir(parents=True, exist_ok=True)
            (project / name).write_text(content)
        self.repo = GitRepo(project)
        self.repo.init("main")
        self.repo.git("config", "user.name", "Fictional garden author")
        self.repo.git("config", "user.email", "garden@example.invalid")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Tidy fictional plant names")
        self.base = self.repo.head("main")
        check = regression_check(sys.executable, "unittest", sorted(files), [NOTES, TAGS])
        if self.project_tests:
            check["project_tests"] = list(self.project_tests)
        self.config = self.root / "garden.json"
        save(self.config, {"repo": "garden", "storage": "runs", "base": "main", "ask_about_tests": False, "read": ["*"], "write": ["*.py", "*.md", "tests/*"],
                           "corrections": self.corrections, "adapter": "workflow_apps:AppModel",
                           "checks": self.checks(check)})
        self.ws = Workspace(self.root / "home")
        save(self.ws.home / "projects.json", {"projects": [dict(id="garden", name="garden", config=str(self.config))]})
        save(self.ws.home / "models.json", MODELS)
        self.chat = self.ws.create_conversation("garden")["id"]

    def checks(self, check):
        return [check]

    def send(self, *edits, request=REQUEST, rounds=None, **options):
        self.model = Model(rounds or [list(edits)], **options)
        patcher = patch("rockflow.conversation.load_model", return_value=self.model)
        patcher.start()
        self.addCleanup(patcher.stop)
        return self.ws.send(self.chat, request)

    def finish(self, *edits, **options):
        run = self.send(*edits, **options)
        self.assertEqual(run["status"], "needs_input", run.get("error"))
        self.assertNotIn("protected_expectation_review", run)
        return self.ws.send(self.chat, approval(run))

    def ready(self, *edits, **options):
        run = self.finish(*edits, **options)
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertTrue(self.ws.acceptance("garden", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)
        return run

    def held(self, run, *shown):
        self.assertEqual(run["status"], "blocked", run.get("question") or run["status"])
        for text in shown:
            self.assertIn(text, run["error"])
        self.assertFalse(self.ws.acceptance("garden", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)
        return run

    def unrun(self, run, *shown):
        """Refused from the staged trees: no check ran on it and nobody was asked to approve one."""
        self.held(run, *shown)
        self.assertFalse(any("checks" in attempt for attempt in run["attempts"]))
        self.assertEqual(self.model.reviewed, [])
        self.assertNotIn("test_review_tree", run)
        return run

    def again(self):
        self.chat = self.ws.create_conversation("garden")["id"]


    def commit(self, path, content):
        (self.repo.root / path).write_text(content)
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Another fictional original")
        self.base = self.repo.head("main")


class BehaviorChange(Garden):
    def test_the_revised_value_is_proven_on_all_four_combinations_and_accepted(self):
        run = self.ready(CODE, VALUE)
        proof, record = run["proof_of_fix"], run["proof_of_fix"]["test_evolution"]
        self.assertEqual((proof["status"], record["status"], record["kind"]),
                         (evolution.STATUS, "demonstrated", "behavior_change"))
        combinations = {(r["tests"], r["code"]): r for r in record["runs"]}
        self.assertEqual({key: combinations[key]["exit"] for key in (("original", "original"), ("revised", "candidate"),
                          ("revised", "original"), ("original", "candidate"))},
                         {("original", "original"): 0, ("revised", "candidate"): 0, ("revised", "original"): 1, ("original", "candidate"): 1})
        self.assertEqual({r["tests_run"] for r in combinations.values()}, {5})
        row, = record["tests"]
        self.assertEqual((row["test"], row["change"]), (LABEL, "behavior_change"))
        self.assertIn('"red fern"', row["assertions"][0]["old"])
        self.assertIn('"red-fern"', row["assertions"][0]["new"])
        self.assertEqual((row["assertions"][0]["original_returned"], row["assertions"][0]["candidate_returned"]),
                         ("'red fern'", "'red-fern'"))
        self.assertEqual({k: record["binding"][k] for k in ("run", "base", "tree", "check_names")},
                         dict(run=run["id"], base=self.base, tree=run["candidate_tree"], check_names=["regression"]))
        # An ordinary Accept, bound to the preview, is what moves the branch.
        acceptance = self.ws.acceptance("garden", run["id"], include_diff=True)
        self.ws.accept("garden", run["id"], run["commit"], preview_id=acceptance["preview_id"])
        self.assertEqual(self.repo.head("main"), run["commit"])
        self.assertEqual((self.repo.root / NOTES).read_text(), TESTS.replace(FERN, HYPHEN))

    def test_the_models_are_told_what_may_change_and_what_is_enforced(self):
        self.ready(CODE, VALUE)
        for role in ("plan", "implement"):
            self.assertEqual(self.model.contexts[role]["test_evolution"]["paths"], [NOTES])
        self.assertEqual([r["test"] for r in self.model.reviewed[0]["test_evolution"]["tests"]], [LABEL])

    def test_the_operator_is_told_which_existing_test_changes_before_approval(self):
        run = self.send(CODE, VALUE)
        self.assertIn("test_tidy", run["question"])
        self.assertIn('"red-fern"', run["question"])
        self.assertIn("Run reviewed tests", run["question"])

    def test_an_added_test_in_the_same_module_is_collected_and_run(self):
        extra = KEEP + '\n    def test_three_words(self):\n        self.assertEqual(notes.tidy("Tall Red Fern"), "tall-red-fern")\n'
        run = self.ready(CODE, VALUE, revised(KEEP, extra))
        rows = {r["test"]: r["change"] for r in run["proof_of_fix"]["test_evolution"]["tests"]}
        self.assertEqual(rows, {LABEL: "behavior_change", NOTES + "::Notes.test_three_words": "added"})
        self.assertEqual(run["attempts"][-1]["checks"][0]["unittest_outcomes"]["test_notes.Notes.test_three_words"]["status"], "ok")

    def test_a_requested_literal_call_needs_no_second_approval(self):
        run = self.ready(CODE, VALUE, request='notes.tidy(" Red Fern ") should return "red-fern".')
        self.assertEqual(run["proof_of_fix"]["status"], "requested_examples_demonstrated")
        self.assertEqual(run["proof_of_fix"]["test_evolution"]["kind"], "behavior_change")
        self.assertNotIn("approved_expectation", run)

    def test_an_expected_value_held_in_a_variable(self):
        old = '        expected = "red fern"\n        self.assertEqual(notes.tidy(" Red Fern "), expected)\n'
        new = old.replace("red fern", "red-fern")
        self.commit(NOTES, TESTS.replace(FERN, old))
        run = self.ready(CODE, revised(old, new))
        self.assertEqual(run["proof_of_fix"]["status"], evolution.STATUS)

    def test_a_test_in_a_plain_mixin_is_proven_through_the_cases_that_run_it(self):
        mixed = ("import unittest\nimport notes\n\n\nclass Mixin:\n" + TIDY + "\n\nclass One(Mixin, unittest.TestCase):\n    pass\n"
                 "\n\nclass Two(Mixin, unittest.TestCase):\n    pass\n")
        self.commit(NOTES, mixed)
        run = self.ready(CODE, VALUE)
        self.assertEqual(run["proof_of_fix"]["status"], evolution.STATUS)
        self.assertEqual(run["proof_of_fix"]["test_evolution"]["tests"][0]["run_by"],
                         [NOTES + "::One.test_tidy", NOTES + "::Two.test_tidy"])

    def test_two_revised_assertions_on_one_line(self):
        line = '        self.assertEqual(notes.tidy(" Red Fern "), "red fern"); self.assertEqual(notes.tidy("A B"), "a b")\n'
        self.commit(NOTES, TESTS.replace(FERN, line))
        longer = AFTER.replace('" ", "-"', '" ", "--"')
        self.ready(dict(path=SOURCE, old=BEFORE, new=longer), revised(line, line.replace("red fern", "red--fern").replace("a b", "a--b")),
                   request="tidy joins the words of a plant name with two hyphens.")

    def test_wording_about_something_else_does_not_make_it_a_refactor(self):
        for request in ("tidy joins the words with a hyphen, without changing the output of slug.",
                        "Refactoring slug broke nothing; tidy should join the words with a hyphen."):
            with self.subTest(request):
                self.again()
                self.ready(CODE, VALUE, request=request)


class StrengthAndNames(Garden):
    """Changes that keep the behavior, and changes that take evidence away."""
    SAME = "Refactor tidy without changing behavior."
    REFACTORED = dict(path=SOURCE, old="    return text.strip().lower()", new="    trimmed = text.strip()\n    return trimmed.lower()")

    def test_a_stronger_assertion_and_a_rename_are_a_refactor(self):
        weak = TIDY.replace(FERN, '        self.assertTrue(notes.tidy(" Red Fern "))\n')
        self.commit(NOTES, HEAD + weak + "\n" + KEEP)
        run = self.ready(self.REFACTORED, revised(weak, TIDY), revised("def test_trim", "def test_outer_spaces"), request=self.SAME)
        record = run["proof_of_fix"]["test_evolution"]
        self.assertEqual(record["kind"], "refactor")
        self.assertEqual({r["test"].rsplit(".")[-1]: r["change"] for r in record["tests"]},
                         {"test_tidy": "strengthened", "test_outer_spaces": "renamed"})
        self.assertNotEqual(run["proof_of_fix"]["status"], evolution.STATUS)

    def test_a_rename_may_not_hide_an_inherited_test(self):
        base = ("import unittest\nimport notes\n\n\nclass Base(unittest.TestCase):\n    plant = 'MOSS'\n\n    def test_a(self):\n"
                "        self.assertEqual(notes.tidy(self.plant), self.plant.lower())\n\n\nclass Notes(Base):\n    plant = 'FERN'\n\n"
                "    def test_b(self):\n        self.assertEqual(notes.slug('a'), 'a')\n")
        self.commit(NOTES, base)
        for old, new in (("def test_b", "def test_a"), ("def test_a", "def test_b")):
            with self.subTest(old):
                self.again()
                self.held(self.finish(self.REFACTORED, revised(old, new), request=self.SAME), "test_a")

    def test_two_tests_may_not_become_one_through_sibling_mixins(self):
        base = ("import unittest\nimport notes\n\n\nclass M1:\n    def test_a(self):\n        self.assertEqual(notes.tidy('A'), 'a')\n\n\n"
                "class M2:\n    def test_b(self):\n        self.assertEqual(notes.tidy('FERN'), 'fern')\n\n\n"
                "class Notes(M1, M2, unittest.TestCase):\n    pass\n")
        self.commit(NOTES, base)
        extra = "def test_x(self):\n        self.assertEqual(notes.tidy('B'), 'b')\n\n    def test_a"
        for first in ("def test_x", extra):
            with self.subTest(first):
                self.again()
                self.held(self.finish(self.REFACTORED, revised("def test_a", first), revised("def test_b", "def test_x"), request=self.SAME), "test_x")

    def test_a_name_used_inside_one_test_is_free_in_the_others(self):
        self.commit(NOTES, TESTS.replace("import notes\n", "import functools\nimport notes\n") + (
            "\n    def test_most(self):\n        result = functools.reduce(max, [1, 2])\n        self.assertEqual(result, 2)\n"))
        self.ready(CODE, VALUE, revised("    def test_most", "    def test_more(self):\n        result = notes.tidy('A B')\n"
                                        "        self.assertEqual(result, 'a-b')\n\n    def test_most"))

    def test_a_helper_held_in_a_name_of_the_test_is_recognized(self):
        self.commit(NOTES, TESTS.replace("import notes\n", "import notes\nfrom unittest import mock\n").replace(
            FERN, '        patcher = mock.patch.object(notes, "slug", str)\n' + FERN))
        self.unrun(self.send(CODE, revised(FERN, HYPHEN + "        self.assertIsNotNone(patcher.new)\n")), "statement")

    def test_a_large_module_is_compared_quickly(self):
        many = "".join(f"\n    def test_{n}(self):\n        value = notes.tidy('A{n}')\n        self.assertEqual(value, 'a{n}')\n"
                       for n in range(300))
        old, new = (evolution.read_module((TESTS + many + tail).encode()) for tail in ("", "\n    def test_x(self):\n        self.assertEqual(notes.tidy('B'), 'b')\n"))
        started = time.monotonic()
        self.assertEqual([row["change"] for row in evolution._module_rows(NOTES, old, new, "", {})], ["added"])
        self.assertLess(time.monotonic() - started, 3)

    def test_helpers_are_recognized_under_the_name_they_were_imported_as(self):
        self.commit(NOTES, TESTS.replace("import notes\n", "import notes\nfrom unittest import mock as m\nfrom functools import update_wrapper as copy\nother, spare = m, 1\n"))
        for line in ('self.assertIsNone(other.patch.object(notes, "slug", str)(lambda: None)())',
                     "self.assertIsNotNone(notes.wraps(str)(Notes))", "self.assertIsNotNone(Notes.mro()[1])",
                     'self.assertIsNone(m.patch.object(notes, "slug", str)(lambda: None)())', "self.assertIsNotNone(copy(notes, str))",
                     "self.assertIsNotNone(notes.functools.update_wrapper(notes, str))"):
            with self.subTest(line):
                self.again()
                self.unrun(self.send(CODE, revised(FERN, HYPHEN + "        " + line + "\n")), "statement")

    def test_a_refactor_may_not_revise_an_expected_value(self):
        self.unrun(self.send(CODE, VALUE, request=self.SAME), "behavior-preserving")

    def test_weaker_skipped_removed_and_unrelated_edits_are_refused_before_anything_runs(self):
        cases = {
            "a weaker assertion": (FERN, '        self.assertTrue(notes.tidy(" Red Fern "))\n', "removes or weakens"),
            "not equal": (FERN, FERN.replace("assertEqual", "assertNotEqual"), "removes or weakens"),
            "another input": (FERN, '        self.assertEqual(notes.tidy("Red-Fern"), "red-fern")\n', "removes or weakens"),
            "a skip": (TIDY, '    @unittest.skip("later")\n' + TIDY, "decorator"),
            "a skip in the body": (FERN, '        self.skipTest("later")\n' + FERN, "statement"),
            "a removed test": (TIDY + "\n", "", "Notes.test_tidy is removed"),
            "a test that is no longer collected": ("def test_trim", "def check_trim", "outside its test methods"),
            "an early return": (FERN, "        return\n" + HYPHEN, "statement"),
            "a removed assertion": (FERN, "        pass\n", "removes or weakens"),
            "a harness edit": ("import notes\n", "import notes\nnotes.tidy = lambda text: 'red-fern'\n", "outside its test methods"),
            "setUp": (TIDY, "    def setUp(self):\n        pass\n\n" + TIDY, "outside its test methods"),
            "a computed value": (FERN, FERN.replace('"red fern"', 'notes.tidy(" Red Fern ")'), "removes or weakens"),
            "an empty test": (KEEP, KEEP + "\n    def test_new(self):\n        self.assertTrue(True)\n", "asserts nothing"),
            "a test that patches the program": (KEEP, KEEP + "\n    def test_a(self):\n        notes.tidy = str\n"
                                                '        self.assertEqual(notes.tidy("a"), "a")\n', "test_a"),
            "a program name bound by a comprehension": (
                FERN, FERN + '        self.assertEqual([0 for notes.slug in [lambda t: "red_moss"]], [0])\n', "store"),
            "an assertion method bound by a comprehension": (
                FERN, FERN + "        self.assertEqual([0 for unittest.TestCase.assertEqual in [lambda *a: None]], [0])\n", "store"),
            "a new test that binds one in a loop": (
                KEEP, KEEP + "\n    def test_zz(self):\n        for unittest.TestCase.assertEqual in [lambda *a: None]:\n"
                '            self.assertEqual(notes.tidy("A B"), "a-b")\n', "store"),
            "an assertion method replaced by a call": (
                FERN, FERN + '        self.assertIsNotNone(unittest.case.functools.update_wrapper(unittest.TestCase, type("F", (), '
                '{"assertEqual": lambda *a: None}), assigned=("assertEqual",), updated=()))\n', "uses update_wrapper"),
            "a yield, so the test never runs": (KEEP, KEEP.replace('"moss")\n', '"moss")\n        self.assertIsNone((yield))\n', 1), "statement"),
            "a comparison that compares nothing": (
                FERN, "        self.assertIsNone(self.addTypeEqualityFunc(str, lambda a, b, msg=None: None))\n" + FERN, "statement"),
            "the same at the end": (
                FERN, FERN + "        self.assertIsNone(self.addTypeEqualityFunc(str, lambda a, b, msg=None: None))\n", "statement"),
            "an assertion before the original's": (FERN, "        self.assertIsNone(notes.PLANTS.clear())\n" + FERN, "end of the test"),
            "a name bound in an added block": (
                FERN, FERN + "        with self.assertRaises(ZeroDivisionError):\n            result = 1\n            1 / 0\n", "statement"),
            "a new test that is never awaited": (
                KEEP, KEEP + '\n    async def test_a(self):\n        self.assertEqual(notes.tidy("a"), "WRONG")\n', "never awaits"),
            "a new test that yields": (KEEP, KEEP + '\n    def test_a(self):\n        self.assertEqual(notes.tidy("a"), (yield))\n', "yield"),
            "a new test that imports a patch": (
                KEEP, KEEP + "\n    def test_a(self):\n        from unittest import mock\n        with mock.patch.object(notes, 'label'):\n"
                "            self.assertEqual(notes.tidy('a'), 'a')\n", "import"),
            "an annotation run on import": ("def test_tidy(self):", "def test_tidy(self) -> setattr(notes, 'label', str.title):",
                                            "annotations"),
            "an added test that patches through a copy": (
                KEEP, KEEP + "\n    def test_a(self):\n        m = [notes][0]\n        m.label = str.title\n"
                '        self.assertEqual(notes.tidy("a"), "a")\n', "test_a"),
            "a conditional skip": (FERN, FERN + '        self.assertIsNone(getattr(self, "skip" + "Test")("later") if '
                                   'notes.tidy("A") != "a" else None)\n', "statement"),
            "the test case handed on": (FERN, FERN + "        self.assertIsNone(notes.label(self))\n", "statement"),
            "only a comment": (FERN, FERN.rstrip("\n") + "  # plants\n", "changes no test"),
            "a test defined twice": (KEEP, KEEP + '\n    def test_trim(self):\n        self.assertEqual(notes.tidy("a"), "a")\n', "twice"),
        }
        for name, (old, new, shown) in cases.items():
            with self.subTest(name):
                self.again()
                self.unrun(self.send(CODE, revised(old, new)), shown, NOTES)

    def test_an_assertion_added_before_an_expected_exception_is_refused(self):
        """It would raise first, and the call the test is about would never run."""
        block = '        with self.assertRaises(AttributeError):\n            notes.tidy(None)\n'
        self.commit(NOTES, TESTS.replace(FERN, FERN + block))
        inside = block.replace("            notes", '            self.assertEqual(None.x, 1)\n            notes')
        self.unrun(self.send(CODE, revised(FERN + block, HYPHEN + inside)), "test_tidy removes or weakens")

    def test_a_kept_assertion_replaced_by_a_stronger_one_must_still_hold(self):
        """The first, expected failure hides it from the original's run on the candidate."""
        source = BEFORE + "\n\ndef size(text):\n    return [len(text)]\n"
        weak = "        self.assertTrue(notes.size(''))\n"
        self.commit(SOURCE, source)
        self.commit(NOTES, TESTS.replace(FERN, FERN + weak))

        after = source.replace(BEFORE, AFTER).replace(
            "    return [len(text)]", "    return Size([0])\n\n\nclass Size(list):\n    def __bool__(self):\n        return False")
        run = self.finish(dict(path=SOURCE, old=source, new=after),
                          revised(FERN + weak, HYPHEN + "        self.assertEqual(notes.size(''), [0])\n"))
        self.held(run, "with every revision", "test_tidy")

    def test_a_revised_value_the_original_already_returns_is_refused(self):
        """The code did not change what the test observes, so the edit demonstrates nothing."""
        contains = '        self.assertIn("Red Fern", notes.label("red fern tall"))\n'
        self.commit(NOTES, TESTS.replace(FERN, contains))
        run = self.finish(CODE, revised(contains, contains.replace("Red Fern", "Fern Tall")))
        self.held(run, "test_tidy", "did not fail on the original code")

    def test_tests_alone_may_be_strengthened_but_not_revised(self):
        weak = TIDY.replace(FERN, '        self.assertTrue(notes.tidy(" Red Fern "))\n')
        self.commit(NOTES, HEAD + weak + "\n" + KEEP)
        request = "Tests only: check the exact tidy result."
        run = self.ready(revised(weak, TIDY), request=request)
        self.assertNotEqual(run["proof_of_fix"]["status"], evolution.STATUS)
        self.again()
        run = self.finish(revised('tidy(""), ""', 'tidy(""), "-"'), request=request)
        self.held(run, "test_empty")

    def test_a_correction_can_replace_a_refused_test_edit(self):
        config = load(self.config)
        config["corrections"] = 1
        save(self.config, config)
        weak = '        self.assertTrue(notes.tidy(" Red Fern "))\n'
        run = self.ready(rounds=[[CODE, revised(FERN, weak)], [revised(weak, HYPHEN)]])
        self.assertIn("removes or weakens", json.dumps(self.model.feedback[1]["test_evolution"]))
        self.assertEqual(run["proof_of_fix"]["status"], evolution.STATUS)


class Retirement(Garden):
    tests = TESTS + '\n    def test_label(self):\n        self.assertEqual(notes.label("fern"), "Fern")\n'
    LABEL_TEST = '\n    def test_label(self):\n        self.assertEqual(notes.label("fern"), "Fern")\n'
    GONE = dict(path=SOURCE, old="def label(text):\n    return text.title()\n\n\n", new="")
    DROP = revised(LABEL_TEST, "")
    REMOVE = "Remove the label function."

    def test_a_removed_feature_retires_its_test_with_evidence(self):
        run = self.ready(self.GONE, self.DROP, request=self.REMOVE)
        record = run["proof_of_fix"]["test_evolution"]
        self.assertEqual((run["proof_of_fix"]["status"], record["kind"]), (evolution.STATUS, "retirement"))
        row, = record["tests"]
        self.assertEqual((row["test"], row["change"], row["removed_names"]), (NOTES + "::Notes.test_label", "retired", ["label"]))

    def test_a_test_is_not_retired_without_the_request_or_the_removal(self):
        self.unrun(self.send(self.GONE, self.DROP), "Notes.test_label is removed")
        self.again()
        self.unrun(self.send(CODE, self.DROP, request=self.REMOVE), "Notes.test_label is removed")

    def test_a_removal_may_update_the_documentation_and_the_exports(self):
        listed = '__all__ = ["tidy", "label"]\n\n\n'
        self.commit(SOURCE, listed + BEFORE)
        self.commit("README.md", "tidy and label\n")
        run = self.ready(self.GONE, dict(path=SOURCE, old=listed, new=listed.replace(', "label"', "")), self.DROP,
                         dict(path="README.md", old="tidy and label", new="tidy"), request=self.REMOVE)
        self.assertEqual(run["proof_of_fix"]["test_evolution"]["kind"], "retirement")

    def test_the_request_must_name_what_is_removed(self):
        both = AFTER.replace(self.GONE["old"], "")
        for request in ("tidy joins the words of a plant name with a hyphen and drops outer spaces.",
                        "tidy joins the words with a hyphen and removes the label from the text.",
                        "Remove spaces in tidy (join with a hyphen) so that label can print it.",
                        "Remove the old label handling: no, tidy joins the words with a hyphen.",
                        "tidy joins words with a hyphen. Do not remove label.", "Remove the outer spaces but keep label."):
            with self.subTest(request):
                self.again()
                self.unrun(self.send(dict(path=SOURCE, old=BEFORE, new=both), VALUE, self.DROP, request=request),
                           "Notes.test_label is removed")

    def test_a_retired_test_may_cover_nothing_else(self):
        """The first missing name ends the test, so what it says about slug or tags would be lost unseen."""
        self.commit("tags.py", "import notes\n\n\ndef label(text):\n    return '#' + notes.slug(text)\n")
        for name, more in {
                "a function of the same name elsewhere": '        self.assertEqual(tags.label("Red Fern"), "#red_fern")\n',
                "one assertion about both": '        self.assertEqual((notes.label("a"), notes.slug("A B")), ("A", "a_b"))\n',
                "a helper": "        self.check()\n"}.items():
            with self.subTest(name):
                self.again()
                test = self.LABEL_TEST + "        import tags\n" * ("tags" in more) + more
                self.commit(NOTES, TESTS + test)
                self.unrun(self.send(self.GONE, revised(test, ""), request=self.REMOVE), "Notes.test_label is removed")

    def test_a_feature_that_only_moved_is_not_retired(self):
        moved = dict(path="labels.py", old="", new="def label(text):\n    return text.title()\n")
        self.unrun(self.send(self.GONE, moved, self.DROP, request=self.REMOVE), "Notes.test_label is removed")

    def test_a_retirement_does_not_cover_another_change_to_the_code(self):
        both = BEFORE.replace(self.GONE["old"], "").replace('replace(" ", "_")', 'replace(" ", "_").strip("_")')
        self.held(self.finish(dict(path=SOURCE, old=BEFORE, new=both), self.DROP, request=self.REMOVE), "nverified")


class RetiredFixtures(Garden):
    """What setup and teardown assert runs only while a test of the class does."""
    REMOVE = Retirement.REMOVE
    GONE = Retirement.GONE
    ONLY = '    def test_label_only(self):\n        self.assertEqual(notes.label("fern"), "Fern")\n'
    SETUP = '    def setUp(self):\n        self.assertEqual(notes.slug("Not covered elsewhere"), "not_covered_elsewhere")\n\n'

    TAIL = "\n\nclass LabelOnly(unittest.TestCase):\n    kind = 'label'\n\n"

    def retire(self, tests, drop=None):
        self.again()
        self.commit(NOTES, tests)
        return self.send(self.GONE, revised(drop or self.ONLY, ""), request=self.REMOVE)

    def test_the_last_test_of_a_class_with_fixtures_is_not_retired(self):
        tail = self.TAIL
        cases = {
            "setUp": TESTS + tail + self.SETUP + self.ONLY,
            "tearDownClass": TESTS + tail + "    @classmethod\n    def tearDownClass(cls):\n        notes.slug('a')\n\n" + self.ONLY,
            "an inherited setUp": TESTS + "\n\nclass Base(unittest.TestCase):\n" + self.SETUP
            + tail.replace("unittest.TestCase", "Base") + self.ONLY,
            "a base class from elsewhere": TESTS.replace("import notes\n", "import notes\nfrom support import Case\n")
            + tail.replace("unittest.TestCase", "Case") + self.ONLY,
        }
        self.commit("tests/support.py", "import unittest\n\n\nclass Case(unittest.TestCase):\n    def setUp(self):\n        import notes\n"
                                        '        assert notes.slug("A B") == "a_b"\n')
        for name, tests in cases.items():
            with self.subTest(name):
                self.unrun(self.retire(tests), "LabelOnly.test_label_only", "setup")

    def test_the_last_test_of_a_module_with_fixtures_is_not_retired(self):
        module = ("import unittest\nimport notes\n\n\ndef setUpModule():\n    assert notes.slug('A B') == 'a_b'\n\n\n"
                  + self.TAIL.lstrip() + self.ONLY)
        self.unrun(self.retire(module), "LabelOnly.test_label_only", "setup")

    def test_module_fixtures_count_however_they_are_bound(self):
        self.commit("tests/support.py", "import notes\n\n\ndef setUpModule():\n    assert notes.slug('A B') == 'a_b'\n")
        only = self.TAIL.lstrip() + self.ONLY
        for name, head in {
                "imported": "import unittest\nimport notes\nfrom support import setUpModule\n\n\n",
                "imported under a star": "import unittest\nimport notes\nfrom support import *\n\n\n",
                "assigned": "import unittest\nimport notes\nimport support\n\nsetUpModule = support.setUpModule\n\n\n",
                "a cleanup": "import unittest\nimport notes\n\n\ndef check():\n    assert notes.slug('A B') == 'a_b'\n\n\n"
                             "unittest.addModuleCleanup(check)\n\n\n"}.items():
            with self.subTest(name):
                self.unrun(self.retire(head + only), "LabelOnly.test_label_only", "setup")

    def test_fixtures_given_to_a_class_from_outside_count(self):
        check = "\n\ndef check(self):\n    assert notes.slug('A B') == 'a_b'\n\n\n"
        for name, given in (("a statement", "LabelOnly.setUp = check\n"),
                            ("a function", "def arm():\n    LabelOnly.setUp = check\n\n\narm()\n")):
            with self.subTest(name):
                self.unrun(self.retire(TESTS + self.TAIL + self.ONLY + check + given), "LabelOnly.test_label_only", "setup")

    def test_a_replaced_standard_base_is_not_taken_for_the_standard_one(self):
        self.commit("tests/support.py", "import types\nimport unittest as standard\n\n\nclass Case(standard.TestCase):\n    def setUp(self):\n"
                    "        import notes\n        assert notes.slug('A B') == 'a_b'\n\n\nunittest = types.SimpleNamespace(TestCase=Case)\n")
        given = "\n\ndef check(self):\n    assert notes.slug('A B') == 'a_b'\n\n\nunittest.TestCase.setUp = check\n"
        for name, module in {
                "another unittest": "from support import unittest\nimport notes\n\n\n" + self.TAIL.lstrip() + self.ONLY,
                "another TestCase": "from unittest import TestCase\nimport notes\nimport support\n\nTestCase = support.Case\n"
                + self.TAIL.replace("unittest.TestCase", "TestCase") + self.ONLY,
                "setup given to it": TESTS + self.TAIL + self.ONLY + given}.items():
            with self.subTest(name):
                self.unrun(self.retire(module), "LabelOnly.test_label_only", "setup")

    def test_a_star_in_a_text_is_not_a_star_import(self):
        keep = "\n    def test_keep(self):\n        self.assertNotEqual(notes.slug('A'), '*')\n"
        run = self.retire(TESTS + self.TAIL + self.ONLY + keep, self.ONLY + "\n")
        self.assertEqual(run["status"], "needs_input", run.get("error"))

    def test_another_test_of_the_class_does_not_settle_it(self):
        keep = "\n    def test_keep(self):\n        self.assertEqual(notes.slug('A'), 'a')\n"
        by_name = self.SETUP.replace("        self.assertEqual", '        if self._testMethodName == "test_label_only":\n            self.assertEqual')
        cases = {
            "setup for one test name": TESTS + self.TAIL + by_name + self.ONLY + keep,
            "setup for every test": TESTS + self.TAIL + self.SETUP + self.ONLY + keep,
            "in a subclass": TESTS + self.TAIL + self.ONLY + keep + "\n\nclass Child(LabelOnly):\n" + self.SETUP + "    test_keep = None\n",
            "of the module": "import unittest\nimport notes\n\n\ndef setUpModule():\n    assert notes.slug('A B') == 'a_b'\n"
                             + self.TAIL + self.ONLY + keep,
        }
        for name, module in cases.items():
            with self.subTest(name):
                self.unrun(self.retire(module, self.ONLY + "\n"), "LabelOnly.test_label_only", "setup")

    def test_a_class_without_fixtures_keeps_its_other_tests(self):
        keep = "\n    def test_keep(self):\n        self.assertEqual(notes.slug('A'), 'a')\n"
        run = self.retire(TESTS + self.TAIL + self.ONLY + keep, self.ONLY + "\n")
        run = self.ws.send(self.chat, approval(run))
        self.assertEqual(run["status"], "ready", run.get("error"))

    def test_a_test_is_not_renamed_where_setup_reads_the_name(self):
        for read in ('"only" in str(self)', '"only" in f"{self}"', 'self._testMethodName == "test_label_only"', 'self.id().endswith("test_label_only")',
                     'getattr(self, "_testMethodName") == "test_label_only"'):
            with self.subTest(read):
                self.again()
                setup = self.SETUP.replace("        self.assertEqual", f"        if {read}:\n            self.assertEqual")
                self.commit(NOTES, TESTS + self.TAIL + setup + self.ONLY)
                self.unrun(self.send(CODE, VALUE, revised("test_label_only(self)", "test_label(self)")), "LabelOnly.test_label_only", "name")

    def test_a_class_without_fixtures_may_lose_its_last_test(self):
        run = self.retire(TESTS + self.TAIL + self.ONLY, "\n" + self.ONLY)
        self.assertEqual(run["status"], "needs_input", run.get("error"))
        run = self.ws.send(self.chat, approval(run))
        self.assertEqual(run["status"], "ready", run.get("error"))


class SeveralChecks(Garden):
    """Two checks that each run and declare their own tests, for one change that revises both."""
    project_tests = [NOTES, TAGS]
    SLUG = dict(path=SOURCE, old=BEFORE, new=AFTER.replace('" ", "_"', '" ", "-"'))
    EDITS = (SLUG, VALUE, dict(path=TAGS, old='"red_moss"', new='"red-moss"'))
    ASK = "tidy and slug join the words of a plant name with a hyphen."
    patterns = ("test_notes.py", "test_tags.py")

    def checks(self, check):
        return [dict(check, name=name, argv=[*check["argv"], "-p", pattern]) for name, pattern in zip(("first", "second"), self.patterns)]

    def test_each_check_proves_the_tests_it_runs(self):
        run = self.ready(*self.EDITS, request=self.ASK)
        record = run["proof_of_fix"]["test_evolution"]
        self.assertEqual(run["proof_of_fix"]["status"], evolution.STATUS)
        self.assertEqual({r["test"]: r["assertions"][0]["candidate_returned"] for r in record["tests"]},
                         {LABEL: "'red-fern'", TAGS + "::Tags.test_slug": "'red-moss'"})
        self.assertEqual({r["check"] for r in record["runs"]}, {"first", "second"})

    def test_a_failure_in_either_check_still_stops_it(self):
        broken = dict(self.SLUG, new=self.SLUG["new"].replace("text.lower().replace", "text.replace"))
        self.held(self.finish(broken, *self.EDITS[1:], request=self.ASK), "test_slug")


class OverlappingChecks(SeveralChecks):
    patterns = ("test_*.py", "test_tags.py")


class NewModule(Garden):
    """A new test module beside the revised one is run on the original too, and reviewed test by test."""
    MORE = ("import unittest\nimport notes\n\n\nclass More(unittest.TestCase):\n    def test_hyphen(self):\n"
            '        self.assertEqual(notes.tidy("Tall Red Fern"), "tall-red-fern")\n')
    NEW = ADDED + "::More.test_hyphen"

    def test_it_is_part_of_the_revised_suite_on_both_versions(self):
        run = self.ready(CODE, VALUE, dict(path=ADDED, old="", new=self.MORE))
        record = run["proof_of_fix"]["test_evolution"]
        counts = {(r["tests"], r["code"]): r["tests_run"] for r in record["runs"]}
        self.assertEqual([counts[key] for key in (("original", "original"), ("revised", "candidate"), ("revised", "original"),
                                                  ("original", "candidate"))], [5, 6, 6, 5])
        self.assertEqual({r["test"]: r["change"] for r in record["tests"]}, {LABEL: "behavior_change", self.NEW: "added"})
        self.assertEqual([r["test"] for r in self.model.reviewed[0]["test_evolution"]["tests"]], [LABEL, self.NEW])

    def test_the_reviewer_can_block_it(self):
        def judge(rows):
            return [dict(row, rejects_incorrect=row["test"] != self.NEW) for row in findings(rows)]
        self.held(self.finish(CODE, VALUE, dict(path=ADDED, old="", new=self.MORE), judge=judge))

    def test_it_may_need_what_only_the_candidate_has(self):
        new = dict(path=SOURCE, old=BEFORE, new=AFTER + "\n\ndef words(text):\n    return text.split()\n")
        more = self.MORE.replace("import notes\n", "import notes\nfrom notes import words\n") + (
            "\n    def test_words(self):\n        self.assertEqual(words('a b'), ['a', 'b'])\n")
        run = self.ready(new, VALUE, dict(path=ADDED, old="", new=more), request=REQUEST + " Also add words(text), which splits it.")
        self.assertEqual(len(run["proof_of_fix"]["test_evolution"]["tests"]), 3)

    def test_every_test_it_really_collects_is_reviewed_or_it_stops(self):
        slug = 'self.assertEqual(notes.slug("RED MOSS"), "red_moss")\n'
        self.commit("tests/support.py", "import unittest\nimport notes\n\n\nclass Shared(unittest.TestCase):\n    def test_extra(self):\n        " + slug)
        for name, more in {
                "assigned": self.MORE + "\n\ndef extra(self):\n    " + slug + "\n\nglobals()['More'].test_extra = extra\n",
                "inherited from elsewhere": self.MORE.replace("import notes\n", "import notes\nfrom support import Shared\n").replace(
                    "More(unittest.TestCase)", "More(Shared)"),
                "written but never collected": self.MORE + "\n\nclass Never:\n    def test_extra(self):\n        " + slug,
        }.items():
            with self.subTest(name):
                self.again()
                self.held(self.finish(CODE, VALUE, dict(path=ADDED, old="", new=more)), "test_extra")

    def test_tests_it_brings_in_are_seen_when_it_cannot_load_on_the_original(self):
        slug = 'self.assertEqual(notes.slug("RED MOSS"), "red_moss")\n'
        self.commit("tests/support.py", "import unittest\nimport notes\n\n\nclass Shared(unittest.TestCase):\n    def test_extra(self):\n        " + slug)
        new = dict(path=SOURCE, old=BEFORE, new=AFTER + "\n\ndef words(text):\n    return text.split()\n")
        more = self.MORE.replace("import notes\n", "import notes\nfrom notes import words\n")
        extra = "\n\ndef extra(self):\n    " + slug
        for name, module in {
                "imported": more.replace("import words\n", "import words\nfrom support import Shared\n"),
                "loaded": more.replace("import words\n", "import words\nimport support\n") + "\n\ndef load_tests(loader, tests, pattern):\n"
                "    tests.addTests(loader.loadTestsFromTestCase(support.Shared))\n    return tests\n",
                "given to another module": more.replace("import words\n", "import words\nimport support\n") + extra
                + "\n\nclass Other(unittest.TestCase):\n    pass\n\n\ncase = Other\ncase.__module__ = 'elsewhere'\ncase.test_extra = extra\n"}.items():
            with self.subTest(name):
                self.again()
                self.held(self.finish(new, VALUE, dict(path=ADDED, old="", new=module), request=REQUEST + " Also add words(text), which splits it."))

    def test_a_written_test_is_the_one_that_runs(self):
        other = "\n\ndef other(self):\n    pass\n"
        for name, more in {"assigned": self.MORE + other + "\n\nMore.test_hyphen = other\n",
                           "set": self.MORE + other + "\n\nsetattr(More, 'test_hyphen', other)\n",
                           "in the class": self.MORE.replace("class More", other.strip() + "\n\n\nclass More") + "\n    test_hyphen = other\n"}.items():
            with self.subTest(name):
                self.again()
                self.unrun(self.send(CODE, VALUE, dict(path=ADDED, old="", new=more)), ADDED)

    def test_it_may_keep_state_on_its_classes(self):
        more = self.MORE.replace("class More(unittest.TestCase):\n", "class Fake:\n    calls = 0\n\n\nclass More(unittest.TestCase):\n"
                                 "    @classmethod\n    def setUpClass(cls):\n        More.raw = 'Tall Red Fern'\n        Fake.calls = 0\n"
                                 "        setattr(Fake, 'kind', 'plant')\n\n").replace('"Tall Red Fern"', "self.raw")
        self.ready(CODE, VALUE, dict(path=ADDED, old="", new=more))

    def test_a_mixin_in_it_runs_through_its_test_case(self):
        more = self.MORE.replace("class More(unittest.TestCase)", "class Mix") + "\n\nclass One(Mix, unittest.TestCase):\n    pass\n"
        run = self.ready(CODE, VALUE, dict(path=ADDED, old="", new=more))
        self.assertIn(ADDED + "::Mix.test_hyphen", [r["test"] for r in run["proof_of_fix"]["test_evolution"]["tests"]])

    def test_tests_it_inherits_within_itself_are_reviewed(self):
        more = self.MORE + "\n\nclass Again(More):\n    pass\n"
        run = self.ready(CODE, VALUE, dict(path=ADDED, old="", new=more))
        self.assertIn(self.NEW, [r["test"] for r in run["proof_of_fix"]["test_evolution"]["tests"]])

    def test_it_may_have_its_own_setup_and_base_class(self):
        more = self.MORE.replace("class More(unittest.TestCase):", "class Shared(unittest.TestCase):\n    def setUp(self):\n"
                                 "        self.plant = 'Tall Red Fern'\n\n\nclass More(Shared):").replace('"Tall Red Fern"', "self.plant")
        self.ready(CODE, VALUE, dict(path=ADDED, old="", new=more))


class Unrelated(Garden):
    """Failures the revised expectation does not explain, including those a first expected failure would hide."""
    MASKED = TESTS.replace(FERN, FERN + '        self.assertEqual(notes.label("red fern"), "Red Fern")\n')

    def test_another_test_that_breaks_is_not_covered(self):
        broken = AFTER.replace('.replace(" ", "_")', '.replace(" ", "+")')
        self.held(self.finish(dict(path=SOURCE, old=BEFORE, new=broken), VALUE), "test_slug")

    def test_a_second_revised_assertion_is_proven_on_its_own(self):
        """assertIn("Fern Tall", ...) passes on both versions. It sits behind the first, expected failure on the original."""
        second = '        self.assertIn("Red Fern", notes.label("red fern tall"))\n'
        (self.repo.root / NOTES).write_text(TESTS.replace(FERN, FERN + second))
        self.repo.git("commit", "-am", "Two assertions in one test")
        self.base = self.repo.head("main")
        run = self.finish(CODE, revised(FERN + second, HYPHEN + second.replace('"Red Fern"', '"Fern Tall"')))
        self.held(run, "test_tidy", "did not fail on the original code")

    def test_a_revised_value_read_in_a_loop_is_refused(self):
        loop = ('        expected = "red fern"\n        for text in (" Red Fern ", "RED FERN"):\n'
                "            self.assertEqual(notes.tidy(text), expected)\n")
        (self.repo.root / NOTES).write_text(TESTS.replace(FERN, loop))
        self.repo.git("commit", "-am", "Assert in a loop")
        self.base = self.repo.head("main")
        self.unrun(self.send(CODE, revised('expected = "red fern"', 'expected = "red-fern"')), "test_tidy")

    def test_two_revised_assertions_that_both_change_are_each_shown(self):
        second = '        self.assertEqual(notes.tidy("Tall Moss"), "tall moss")\n'
        (self.repo.root / NOTES).write_text(TESTS.replace(FERN, FERN + second))
        self.repo.git("commit", "-am", "Two assertions in one test")
        self.base = self.repo.head("main")
        run = self.ready(CODE, revised(FERN + second, HYPHEN + second.replace("tall moss", "tall-moss")))
        row, = run["proof_of_fix"]["test_evolution"]["tests"]
        self.assertEqual([a["candidate_returned"] for a in row["assertions"]], ["'red-fern'", "'tall-moss'"])

    def test_a_test_added_beside_it_cannot_make_an_original_assertion_pass(self):
        """The added module replaces label() on import, so the candidate's own suite is green. The original tests, run
        on the candidate without it, are not."""
        broken = AFTER.replace("text.title()", "text.upper()")
        rider = ("import unittest\nimport notes\n\nnotes.label = lambda text: text.title()\n\n\nclass More(unittest.TestCase):\n"
                 '    def test_two(self):\n        self.assertEqual(notes.tidy("a b"), "a-b")\n')
        (self.repo.root / NOTES).write_text(self.MASKED)
        self.repo.git("commit", "-am", "Assert the label too")
        self.base = self.repo.head("main")
        run = self.finish(dict(path=SOURCE, old=BEFORE, new=broken), VALUE, dict(path="tests/test_a.py", old="", new=rider))
        self.held(run, "test_tidy")


class Protected(Garden):
    """What stays closed whatever the owner declared, refused while planning."""

    def refused(self, run, shown="protected by check"):
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "policy"), run.get("error"))
        self.assertIn(shown, run["error"])
        self.assertEqual(self.model.implement_calls, 0)

    def test_tests_that_are_not_declared_helpers_and_fixtures(self):
        for path, old, new in ((TAGS, "red_moss", "red-moss"), (SUPPORT, "'fern',", "'fern', 'ivy'"), ("tests/data.json", "[]", "[1]")):
            with self.subTest(path):
                self.again()
                self.refused(self.send(CODE, VALUE, dict(path=path, old=old, new=new)))


class DeclaredTooWidely(Protected):
    """A pattern over the whole directory opens test modules only."""
    project_tests = ["tests/*"]
    extra_files = {"tests/test_shared.py": "import unittest\nPLANT = 'fern'\n\n\nclass Shared(unittest.TestCase):\n    def test_plant(self):\n"
                                           "        self.assertEqual(PLANT, 'fern')\n",
                   "tests/test_user.py": "import unittest\nfrom test_shared import PLANT\n\n\nclass User(unittest.TestCase):\n"
                                         "    def test_it(self):\n        self.assertEqual(PLANT, 'fern')\n"}

    def test_tests_that_are_not_declared_helpers_and_fixtures(self):
        for path, old, new in ((SUPPORT, "'fern',", "'fern', 'ivy'"), ("tests/data.json", "[]", "[1]"),
                               ("tests/test_shared.py", "(PLANT, 'fern')", "(PLANT, 'ivy')")):
            with self.subTest(path):
                self.again()
                self.refused(self.send(CODE, VALUE, dict(path=path, old=old, new=new)))


class AnotherCheckProtectsIt(Protected):
    """A second check that protects the file, hides it, probes with it or names it in its command keeps it closed."""
    OTHERS = {
        "a hidden check": dict(name="hidden", kind="behavioral", visibility="hidden", argv=[sys.executable, "-c", "pass"], protected_paths=[NOTES]),
        "a hard protection": dict(name="other", kind="static", argv=[sys.executable, "-c", "pass"], protected_paths=["tests/test_notes.py"]),
        "a probe": dict(name="probe", kind="behavioral", baseline=True, ui_probe=True, argv=[sys.executable, "-c", "pass"], protected_paths=[NOTES]),
        "a command": dict(name="named", kind="behavioral", argv=[sys.executable, "-m", "unittest", "tests.test_notes"]),
        "discovery from a positional directory": dict(name="twice", kind="behavioral", argv=[sys.executable, "-m", "unittest", "discover", "tests"]),
        "unittest without arguments": dict(name="twice", kind="behavioral", visibility="hidden", argv=[sys.executable, "-m", "unittest"]),
        "unittest filtered by name": dict(name="twice", kind="behavioral", argv=[sys.executable, "-m", "unittest", "-k", "tidy"]),
        "another runner that leaves a file out": dict(name="twice", kind="static", argv=[sys.executable, "-m", "pytest", "--ignore=tests/test_slow.py"]),
        "another runner": dict(name="twice", kind="static", argv=[sys.executable, "-m", "pytest", "tests"]),
        "a second discovery": dict(name="twice", kind="behavioral", argv=[sys.executable, "-m", "unittest", "discover", "-s", "tests"]),
    }

    def test_tests_that_are_not_declared_helpers_and_fixtures(self):
        original = load(self.config)
        for name, other in self.OTHERS.items():
            with self.subTest(name):
                save(self.config, dict(original, checks=[*original["checks"], other]))
                self.again()
                self.refused(self.send(CODE, VALUE))

    def test_a_module_loaded_by_its_path_stays_closed(self):
        for name, script in {"smoke.py": 'import runpy\nrunpy.run_path("tests/test_notes.py")\n',
                             "smoke.sh": "python tests/test_notes.py\n"}.items():
            with self.subTest(name):
                original = load(self.config)
                self.commit(name, script)
                save(self.config, dict(original, checks=[*original["checks"], dict(name="smoke", kind="behavioral", argv=["sh", name])]))
                self.again()
                self.refused(self.send(CODE, VALUE))
                self.repo.git("rm", "-q", name)
                self.repo.git("commit", "-m", "Without it")
                save(self.config, original)

    def test_a_local_reference_input_stays_read_only(self):
        save(self.config, dict(load(self.config), local_read=[NOTES]))
        self.again()
        self.refused(self.send(CODE, VALUE), "")


class NotDeclared(Protected):
    """The check register generates declares nothing: its refusal and wording are the same as before."""
    project_tests = []

    def test_tests_that_are_not_declared_helpers_and_fixtures(self):
        self.refused(self.send(CODE, VALUE), "Existing regression files are protected by check policy")


class Replan(Garden):
    corrections = 2

    def test_an_edit_outside_the_plan_is_refused_until_it_is_planned(self):
        run = self.send(rounds=[[CODE, VALUE], ["replan"], [CODE, VALUE]], plan=[SOURCE])
        self.assertEqual(run["status"], "needs_input", run.get("error"))
        self.assertIn("replan", self.model.feedback[1]["edit_error"])
        self.assertEqual((self.model.plan_calls, list(run["plan"]["paths"])), (2, [SOURCE, NOTES]))


class IndependentReview(Garden):
    def test_a_blocking_review_or_a_failed_test_finding_blocks(self):
        self.held(self.finish(CODE, VALUE, verdict="block"))
        for field in ("relevant", "coverage_retained", "rejects_incorrect"):
            with self.subTest(field):
                self.again()
                run = self.held(self.finish(CODE, VALUE, judge=lambda rows, f=field: findings(rows, **{f: False})))
                self.assertEqual(run["attempts"][-1]["review"]["verdict"], "block")

    def test_a_generic_pass_without_each_test_is_not_a_review(self):
        for judge in (None, lambda rows: [], lambda rows: findings(rows, evidence="ok"), lambda rows: findings(rows, test="another")):
            with self.subTest(judge=judge):
                self.again()
                self.held(self.finish(CODE, VALUE, judge=judge))


class Binding(Garden):
    def test_stale_or_missing_evidence_is_refused_at_accept(self):
        run = self.ready(CODE, VALUE)
        path = Path(self.ws.view(self.chat)["turns"][-1]["run_directory"]) / "run.json"
        saved = load(path)

        def tests(state):
            return state["proof_of_fix"]["test_evolution"]

        changes = {
            "no record": lambda s: s["proof_of_fix"].pop("test_evolution"),
            "another run": lambda s: tests(s)["binding"].update(run="another"),
            "another base": lambda s: tests(s)["binding"].update(base="0" * 40),
            "another tree": lambda s: tests(s)["binding"].update(tree="0" * 40),
            "another project": lambda s: tests(s)["binding"].update(project="another"),
            "another check configuration": lambda s: tests(s)["binding"].update(checks="another"),
            "another selected check": lambda s: s.update(approved_check_names=["regression", "lint"]),
            "another approved tree": lambda s: s.update(approved_test_tree="0" * 40),
            "another recorded result": lambda s: tests(s)["runs"][-1].update(exit=9),
            "another inventory": lambda s: tests(s).update(tests=[]),
            "another request": lambda s: s.update(request="Refactor tidy without changing behavior."),
            "a record without any trace of the test": lambda s: (s.update(evolved_tests=[]), s["proof_of_fix"].pop("test_evolution"),
                                                                 s["proof_of_fix"].update(status="observed_pair")),
            "a marker that is not a list": lambda s: s.update(evolved_tests=7),
            "no review of the test": lambda s: s["attempts"][-1]["review"].pop("test_findings"),
        }
        for name, change in changes.items():
            with self.subTest(name):
                state = json.loads(json.dumps(saved))
                change(state)
                save(path, state)
                report = self.ws.acceptance("garden", run["id"])
                self.assertEqual((report["eligible"], report["state"]), (False, "outdated_proof"), report)
        save(path, saved)
        self.assertTrue(self.ws.acceptance("garden", run["id"])["eligible"])

    def test_a_changed_check_configuration_ends_the_evidence(self):
        run = self.ready(CODE, VALUE)
        config = load(self.config)
        config["checks"][0]["project_tests"] = ["tests/test_*.py"]
        save(self.config, config)
        try:
            self.assertFalse(self.ws.acceptance("garden", run["id"])["eligible"])
        except Stop:
            pass

    def test_an_approval_covers_one_tree(self):
        run = self.send(CODE, VALUE)
        checkout = Path(run["checkout"])
        (checkout / NOTES).write_text(TESTS.replace(FERN, HYPHEN.replace("red-fern", "red")))
        self.repo.git("add", NOTES, cwd=checkout)
        with self.assertRaises(Stop):
            self.ws.send(self.chat, approval(run))
        self.assertEqual(self.model.reviewed, [])


class TargetSelection(Garden):
    def test_an_option_may_target_exactly_what_a_plan_may(self):
        from rockflow import items
        engine = Engine(Settings.parse(load(self.config), self.config.parent), None)

        class Explorer:
            read_paths = {NOTES, TAGS, SUPPORT}
        scope = engine._target_scope(self.repo, self.base, Explorer, {})
        problems = {path: items.target_problems(dict(path=path, operation="modify"), scope) for path in Explorer.read_paths}
        self.assertEqual(problems, {NOTES: [], TAGS: ["target_protected"], SUPPORT: ["target_protected"]})


class Inventory(unittest.TestCase):
    """Reading one test method against another, without a project."""

    def test_what_a_request_asks_to_remove(self):
        for request, asked in {
                "Remove the label function.": True, "Please remove label.": True, "Drop `label`": True, "Delete notes.label() and slug.": True,
                "Remove slug and the label function because nothing uses them.": True, "Remove these functions:\n- slug\n- label\n": True,
                "The label function should be removed.": True, "It removes the function label.": True, "Remove slug, label and tidy": True,
                "Remove the label() function.": True, "Remove the label() function and its test.": True,
                "Remove the label function from the notes module.": True, "Remove the label function in notes.py.": True,
                "Remove the deprecated label function.": True, "Remove notes.label entirely.": True, "Delete the label function completely.": True,
                "Rather than removing label(), fix it.": False, "Should we remove label()?": False,
                "If we delete label(), what breaks? Keep it.": False, "Remove the label function's trailing space.": False,
                "Remove the label function call from tidy.": False,
                "Can you remove the label function?": True, "Could you please remove label()?": True, "Remove the label function, ok?": True,
                "Nothing uses it any more. Can you remove the label function?": True, "Hi! Could you remove label()?": True,
                "Remove slug while label stays.": False, "Remove slug because label replaces it.": False, "Remove slug but keep label.": False,
                "Do not remove label.": False, "Remove the label.": False, "removes label from the text": False,
                "Remove the outer spaces that label prints.": False, "Remove labels.": False}.items():
            with self.subTest(request):
                self.assertEqual(evolution._asked_to_remove(request, "label"), asked)

    def test_a_mixin_of_a_mixin_is_run_by_its_test_case_only(self):
        module = evolution.read_module(b"class A:\n    def test_a(self): pass\nclass B(A): pass\nclass C(B, unittest.TestCase): pass\n")
        self.assertEqual(evolution._inherited(module, ("A", "test_a")), ["C"])

    def test_many_renames_are_read_quickly(self):
        import time
        body = "".join(f"        self.assertEqual(f({n}), {n})\n" for n in range(20))
        def module(prefix, last=""):
            return evolution.read_module(("class A(unittest.TestCase):\n" + "".join(
                f"    def test_{prefix}_{n}(self):\n        f({n})\n{body}{last}" for n in range(60))).encode())
        started = time.monotonic()
        rows = evolution._module_rows("tests/test_a.py", module("old"), module("new"), "", evolution._Removed(set(), {}))
        self.assertEqual({row["change"] for row in rows}, {"renamed"})
        with self.assertRaisesRegex(evolution.Refused, "too many"):
            evolution._module_rows("tests/test_a.py", module("old"), module("new", "        g()\n"), "", evolution._Removed(set(), {}))
        self.assertLess(time.monotonic() - started, 20)

    def changes(self, before, after):
        import ast
        old, new = (ast.parse("def test_a(self):\n" + body).body[0] for body in (before, after))
        units, problems = evolution._changes(old, new)
        return [unit.kind for unit in units], bool(problems)

    def test_what_counts_as_revised_stronger_and_weaker(self):
        for before, after, kinds, refused in (
                ("self.assertEqual(f(1), 2)", "self.assertEqual(f(1), 3)", ["revised"], False),
                ("self.assertEqual([1], f(1))", "self.assertEqual([2], f(1))", ["revised"], False),
                ("assert f(1) == 2", "assert f(1) == 3", ["revised"], False),
                ("self.assertTrue(f(1))", "self.assertFalse(f(1))", ["revised"], False),
                ("self.assertIn('a', f(1))", "self.assertEqual(f(1), 'cab')", ["strengthened"], False),
                ("self.assertNotIn('a', f(1))", "self.assertIn('a', f(1))", ["revised"], False),
                ("with self.subTest(1):\n  self.assertTrue(f(1))", "with self.subTest(1):\n  self.assertTrue(f(1))\n  self.assertTrue(g(1))", None, True),
                ("self.assertTrue(f(1))\n self.assertEqual(f(1), 2)", "self.assertFalse(f(1))\n self.assertEqual(f(1), 2)\n self.assertEqual(f(1), 2)",
                 ["revised", "added"], False),
                ("self.assertTrue(f(1))", "self.assertTrue(f(1))\n self.assertEqual(f(2).skipped, [])\n self.assertTrue(client.patch('/a').input)\n "
                 "self.assertEqual(f(3)._asdict(), {})", ["added"] * 3, False),
                ("with quiet():\n  self.assertTrue(f(1))", "with quiet():\n  self.assertTrue(g(1))\n  self.assertTrue(f(1))", None, True),
                ("self.assertTrue(f(1) == 2)", "self.assertFalse(f(1) == 2)", None, True),
                ("self.assertFalse(not (f(1) == 2))", "self.assertTrue(not (f(1) == 2))", None, True),
                ("self.assertTrue(f(1))", "self.assertTrue(f(1))\n with self.assertRaises(ValueError):\n  f(2)", ["added"], False),
                ("self.assertTrue(f(1))", "self.assertTrue(g(1))\n self.assertTrue(f(1))", None, True),
                ("self.assertIn('red fern', f(1))", "self.assertNotIn('red fern', f(1))", None, True),
                ("self.assertIn('red fern', f(1))", "self.assertIn('-', f(1))", None, True),
                ("self.assertIsInstance(f(1), float)", "self.assertEqual(f(1), 2)", None, True),
                ("self.assertTrue(f(1))", "self.assertEqual(f(1), 0)", None, True),
                ("self.assertEqual(f(1), 2)", "self.assertEqual(f(2), 2)", None, True),
                ("self.assertEqual(f(1), 2)", "self.assertEqual(f(1), g(1))", None, True),
                ("self.assertEqual(f(1), 2)", "self.assertGreater(f(1), 0)", None, True),
                ("self.assertLess(f(1), 2)", "self.assertLess(f(1), 9)", None, True),
                ("self.assertEqual(f(1), 2)", "self.assertEqual(f(1), 2)\n self.assertIsNone(g())", ["added"], False),
                ("self.assertEqual(f(1), 2)", "self.assertEqual(f(1), 2)\n self.assertIsNone(setattr(m, 'f', g))", None, True),
                ("x = 1\n self.assertEqual(f(x), 2)", "x = 5\n self.assertEqual(f(x), 2)", None, True)):
            with self.subTest(after=after):
                found, problem = self.changes(" " + before, " " + after)
                self.assertEqual(problem, refused)
                if not refused:
                    self.assertEqual(found, kinds)


class Compatibility(Garden):
    def test_a_project_that_declares_nothing_keeps_its_recorded_policy(self):
        from dataclasses import asdict
        from hashlib import sha256
        raw = load(self.config)
        raw["checks"][0].pop("project_tests")
        settings = Settings.parse(raw, self.config.parent)
        policy = asdict(settings)
        policy.pop("local_read"), policy.pop("budgets"), policy.pop("ask_about_tests")
        self.assertFalse(policy.pop("run_checks_after_yes") or policy.pop("review_before_first_run"))  # Off changes nothing. On is another policy.
        for check in policy["checks"]:  # The schema before project_tests, by the names it hashed.
            for field in ("applies_when", "purpose", "failure_report", "exclusive_group", "regression_cases", "case_test_class",
                          "literal_choices", "ui_probe", "project_tests"):
                if not check[field]:
                    del check[field]
            for field in ("workers", "focused", "reuse_baseline"):  # Undeclared, later options change nothing.
                self.assertFalse(check[field] if field != "reuse_baseline" else check[field] is not None)
                del check[field]
        self.assertEqual(Engine(settings, None).policy, sha256(json.dumps(policy, default=str, sort_keys=True).encode()).hexdigest())


class Registration(unittest.TestCase):
    def test_only_a_mandatory_visible_unittest_discovery_can_declare_project_tests(self):
        from rockflow.core import Check
        check = dict(regression_check("python", "unittest", [NOTES], [NOTES]), project_tests=[NOTES])
        self.assertEqual(Check.parse(check).project_tests, (NOTES,))
        for change in (dict(always=False), dict(visibility="hidden"), dict(baseline=False), dict(argv=["python", "-m", "pytest"]),
                       dict(kind="static"), dict(project_tests="tests")):
            with self.subTest(change=change), self.assertRaises(Stop):
                Check.parse({**check, **change})


if __name__ == "__main__":
    unittest.main()
