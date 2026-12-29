"""Tests that no check ran are never passed over: the change waits, kept, until a check runs them.

In the fictional shop of test_everyday_tasks. Model replies are scripted. Git, the test runs, approvals and Accept are real.
"""
from dataclasses import replace
import importlib.util
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from rockflow import check_setup, configure, evolution
from rockflow.core import Check, Result, Stop, check_evidence, pytest_showing_files
from rockflow.onboarding import regression_check
from rockflow.workspace import RUNNER
from clean_chats import without_offers
from test_behavior_questions import REQUEST, SHOWN, Asked, Asker
from test_everyday_tasks import edit
from test_verification_workflow import approval

FLOOR = "import orders\n\n\ndef test_below_limit():\n    assert orders.shipping(49) == 5\n"
CASE = ("import unittest\n\nimport orders\n\n\nclass Floor(unittest.TestCase):\n    def test_below_limit(self):\n"
        "        self.assertEqual(orders.shipping(49), 5)\n")
TOO_LOW = edit("orders.py", "amount > 50", "amount >= 49")
RIGHT = edit("orders.py", "amount > 50", "amount >= 50")


class Unrun(Asked):
    def setUp(self):
        super().setUp()
        self.configure(ask_about_tests=False)
        without_offers(self)

    def file(self, path, text):
        target = self.repo.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Another fictional test file")

    def settings(self):
        path = Path(self.ws.project("shop")["config"])
        return path, json.loads(path.read_text())

    def verified(self, *edits):
        run = self.say(REQUEST, Asker(edits or [TOO_LOW, SHOWN], rows=()))
        return self.say(approval(run))

    def add(self, run):
        return configure.add_missing_check(self.ws, "shop", run["blocker"]["files"], runner=RUNNER)

    def test_a_break_only_an_unrun_test_would_find_is_never_offered_for_accept(self):
        """tests/test_floor.py expects shipping for 49. No check runs it, and this change breaks it. No answer passes over that."""
        self.file("tests/test_floor.py", FLOOR)
        run = self.verified()
        for reply in (None, "continue"):
            run = self.say(reply) if reply else run
            self.assertEqual((run["status"], run["blocker"]["code"]), ("blocked", "unrun_tests"), run.get("error"))
            self.assertIn("tests/test_floor.py", run["error"])
            self.assertNotIn("commit", run)
            self.assertFalse(self.ws.acceptance("shop", run["id"])["eligible"])
            self.assertEqual(self.repo.head("rockflow/" + run["id"]), run["base"])  # No candidate commit either.
        self.assertEqual(self.say("abandon")["status"], "abandoned")

    def test_the_missing_check_is_added_and_the_same_change_checked_again(self):
        """The file's tests are unittest ones in a folder the check does not reach. The wrong change fails, the right one passes."""
        self.file("tests/more/test_floor.py", CASE)
        for edits, verdict in ((TOO_LOW, SHOWN), "blocked"), ((RIGHT, SHOWN), "ready"):
            with self.subTest(verdict):
                run = self.verified(*edits)
                self.assertEqual(run["blocker"]["code"], "unrun_tests", run.get("error"))
                before = Path(self.ws.project("shop")["config"]).read_bytes()
                self.assertIn("more-tests-1", self.add(run))
                again = self.say("revalidate")
                self.assertNotEqual(again["id"], run["id"])
                self.assertEqual(again["test_review_tree"], run["candidate_tree"])  # The same change, and no answer carried over.
                calls = len(self.model.calls)
                again = self.say(approval(again))
                self.assertEqual(again["status"], verdict, again.get("error"))
                if verdict == "blocked":
                    self.assertIn("test_below_limit", json.dumps(again["attempts"][-1]["checks"]))
                    self.assertFalse(self.ws.acceptance("shop", again["id"])["eligible"])
                else:
                    self.assertEqual(again["regression_coverage"]["claim"], "full")
                    self.assertNotIn("implement", self.model.calls[calls:])
                    self.assertTrue(self.ws.acceptance("shop", again["id"])["eligible"])
                Path(self.ws.project("shop")["config"]).write_bytes(before)
                self.chat = self.ws.create_conversation("shop")["id"]

    def test_a_check_that_would_run_nothing_is_not_saved(self):
        """The other runner is not installed for the project's Python: a check with it would stop every later change."""
        self.file("tests/test_floor.py", FLOOR)
        run = self.verified()
        config = self.ws.project("shop")["config"]
        before = Path(config).read_bytes()
        self.assertEqual(configure.missing_check(self.ws, "shop", run["blocker"]["files"])["added"][0]["argv"][1:],
                         ["-m", "pytest", "-q", "tests/test_floor.py"])
        if importlib.util.find_spec("pytest") is None:
            with self.assertRaisesRegex(Stop, "Nothing was saved"):
                self.add(run)
            self.assertEqual(Path(config).read_bytes(), before)
            return
        self.add(run)
        again = self.say(approval(self.say("revalidate")))
        self.assertEqual(again["status"], "blocked")
        self.assertIn("test_below_limit", json.dumps(again["attempts"][-1]["checks"]))

    def test_an_optional_check_that_covers_the_files_runs_by_itself(self):
        """The plan did not name it. It is there for these tests, so it runs, and it finds what this change breaks."""
        self.file("tests/more/test_floor.py", CASE)
        path = Path(self.ws.project("shop")["config"])
        raw = json.loads(path.read_text())
        more = dict(raw["checks"][0], name="more", always=False, argv=[*raw["checks"][0]["argv"][:3], "discover", "-v", "-s", "tests/more"])
        path.write_text(json.dumps(dict(raw, checks=[*raw["checks"], more])))
        run = self.verified()
        self.assertEqual([check["name"] for check in run["selected_checks"]], [raw["checks"][0]["name"], "more"])
        self.assertEqual(run["status"], "blocked")
        self.assertIn("test_below_limit", json.dumps(run["attempts"][0]["checks"]))
        path.write_text(json.dumps(dict(raw, checks=[*raw["checks"], dict(more, argv=more["argv"][:-1] + ["tests"])])))
        self.chat = self.ws.create_conversation("shop")["id"]
        self.assertEqual(len(self.verified()["selected_checks"]), 1)  # One that adds nothing is left to the plan.

    def test_a_file_whose_every_test_is_skipped_is_said_and_does_not_stop_the_change(self):
        """A check found them and they chose to skip, for another platform say. No further check would change that."""
        self.file("tests/test_floor.py", CASE.replace("class", "@unittest.skip('fictional')\nclass"))
        run = self.verified(RIGHT, SHOWN)
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(run["regression_coverage"]["claim"], "partial")
        self.assertIn("tests/test_floor.py", run["regression_coverage"]["statement"])

    def test_a_test_function_beside_the_cases_of_a_file_that_ran_counts_too(self):
        self.file("tests/test_mixed.py", "import unittest\n\nimport orders\n\n\nclass Small(unittest.TestCase):\n"
                                         "    def test_small(self):\n        self.assertEqual(orders.shipping(1), 5)\n\n\n"
                                         "def test_below_limit():\n    assert orders.shipping(49) == 5\n")
        self.assertIn("tests/test_mixed.py", self.verified()["error"])

    def test_a_folder_the_check_never_reaches_counts_too(self):
        self.file("tests/more/test_floor.py", "import unittest\n\n\nclass Floor(unittest.TestCase):\n    def test_one(self):\n        pass\n")
        self.assertIn("tests/more/test_floor.py", self.verified()["error"])

    def test_a_check_that_ran_them_answers_the_question(self):
        """A second check runs the other folder, or the other runner's files. A selection of them proves nothing."""
        files = {"tests/test_a.py": 1, "more/test_b.py": 1, "tests/test_floor.py": 1}
        own, = self.ws.engine("shop").checks.values()
        place = Path(self.repo.root)
        self.file("tests/test_floor.py", FLOOR)
        self.file("more/test_b.py", "import unittest\n\n\nclass B(unittest.TestCase):\n    def test_b(self):\n        pass\n")
        claim = dict(claim="partial", unreached=["more/test_b.py", "tests/test_floor.py"])
        (place / "tests/test_a.py").write_text("import unittest\n\n\nclass A(unittest.TestCase):\n    def test_a(self):\n        pass\n")
        suite = dict(name=own.name, code=0, error="", tests_run=1, inventory_complete=True,
                     unittest_outcomes={"test_a.A.test_a": {"status": "ok"}})
        floor, both = dict(pytest_files=["tests/test_floor.py"]), dict(pytest_files=["more/test_b.py", "tests/test_floor.py"])
        for argv, showed, left in (
                (["python", "-m", "unittest", "discover", "-s", "more"], {}, ["tests/test_floor.py"]),
                (["python", "-m", "pytest", "-vv", "--tb=short", "tests"], floor, ["more/test_b.py"]), (["python", "-m", "pytest"], both, []),
                (["python", "-m", "pytest", "tests"], {}, claim["unreached"]),  # It named the folder and ran nothing of it.
                (["python", "-m", "pytest", "-k", "floor"], dict(floor, tests_deselected=1), claim["unreached"]),
                (["python", "-m", "pytest", "tests/test_floor.py::test_other"], floor, claim["unreached"]),
                (["python", "-m", "unittest", "tests/test_floor.py", "more/test_b.py"], {}, ["tests/test_floor.py"]),
                (["python", "-m", "unittest", "discover", "-k", "small", "-s", "more"], {}, claim["unreached"]),
                (["python", "-m", "unittest", "-k", "small", "more/test_b.py"], {}, claim["unreached"]),
                (["python", "-m", "compileall", "tests/test_floor.py"], {}, claim["unreached"]),
                (["python", "run_floor.py", "tests/test_floor.py"], {}, ["more/test_b.py"]),
                (["python", "run_floor.py", "--skip", "tests/test_floor.py"], {}, claim["unreached"])):
            with self.subTest(argv):
                second = replace(own, name="second", always=False, argv=tuple(argv))
                rows = [suite, dict(name="second", code=0, error="", tests_run=1, **showed)]
                self.assertEqual(check_setup.unrun(claim, [own, second], rows, files, place), left)
                self.assertEqual(check_setup.unrun(claim, [own, second], [suite, dict(rows[1], code=1)], files, place), claim["unreached"])

    def test_a_class_unittest_did_not_take_from_a_file_it_ran_is_missing(self):
        self.file("tests/test_mixed.py", CASE.replace("(49), 5", "(1), 5") + "\n\nclass Help:\n    pass\n\n\nclass TestFloor(Help):\n"
                                         "    def test_below(self):\n        assert orders.shipping(49) == 5\n")
        self.assertIn("tests/test_mixed.py", self.verified()["error"])

    def test_the_added_check_closes_no_other_test_to_a_change(self):
        """The owner opened tests/test_open.py to changes. One more check for another file leaves it open."""
        self.file("tests/test_open.py", CASE.replace("49", "1"))
        self.file("tests/more/test_floor.py", CASE)
        path, raw = self.settings()
        raw["checks"][0]["project_tests"] = ["tests/test_open.py"]
        path.write_text(json.dumps(raw))

        def opened():
            engine = self.ws.engine("shop")
            return [evolution.eligible(self.repo, self.repo.head("HEAD"), engine.cfg, engine.hidden_paths, frozenset(yes))
                    for yes in ((), ["tests/test_orders.py"])]  # Without an answer, and with a yes for one more.
        before = [{"tests/test_open.py"}, {"tests/test_open.py", "tests/test_orders.py"}]
        self.assertEqual(opened(), before)
        configure.add_missing_check(self.ws, "shop", ["tests/more/test_floor.py"], runner=RUNNER)
        self.assertEqual(opened(), before)

    def test_many_files_of_one_folder_take_one_check_and_a_broken_original_none(self):
        many = [f"tests/more/test_n{number}.py" for number in range(31)]
        for path in many:
            self.file(path, CASE.replace("49", "1"))
        added, = configure.missing_check(self.ws, "shop", many)["added"]
        self.assertEqual(added["argv"][-1], "test*.py")
        hidden = dict(regression_check("{python}", "unittest", {}, []), name="kept", visibility="hidden", always=False,
                      protected_paths=["tests/more/test_secret.py"], argv=["{python}", "run_kept.py"])
        self.file("tests/more/test_secret.py", CASE)
        added = configure._covering(self.repo, self.repo.head("HEAD"), [hidden], many[:2])[1:]
        self.assertEqual([check["argv"][-1] for check in added], ["test_n0.py", "test_n1.py"])  # Never the hidden neighbour.
        self.file(many[0], "import fictional_missing\n" + CASE)
        path, _ = self.settings()
        before = path.read_bytes()
        with self.assertRaisesRegex(Stop, "Nothing was saved.*could not be imported"):
            configure.add_missing_check(self.ws, "shop", many, runner=RUNNER)
        self.assertEqual(path.read_bytes(), before)

    def test_the_tests_of_a_project_inside_the_project_start_from_its_own_folder(self):
        """They import its program by its own name, which only its folder makes possible."""
        for path, text in (("examples/till/till/__init__.py", "def total(rows):\n    return sum(rows)\n"), ("examples/till/tests/__init__.py", "")):
            self.file(path, text)
        self.file("examples/till/tests/test_till.py", "import unittest\n\nfrom till import total\n\n\nclass Till(unittest.TestCase):\n"
                                                      "    def test_total(self):\n        self.assertEqual(total([1, 2]), 3)\n")
        old = self.verified()
        self.assertEqual(old["blocker"]["files"], ["examples/till/tests/test_till.py"])
        self.add(old)
        self.say("revalidate")
        run = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertEqual(self.say(approval(run))["status"], "ready")

    def test_an_optional_check_for_a_file_only_the_pattern_names_is_run(self):
        """The project's check looks for test*.py, so tests.py holds tests for it, although its name is no usual one."""
        own, = self.ws.engine("shop").checks.values()
        (Path(self.repo.root) / "tests.py").write_text(FLOOR)
        more = replace(own, name="more", always=False, argv=("python", "-m", "pytest", "-q", "tests.py"))
        self.assertEqual(check_setup.completing([own], [more], {"tests.py": 1}, Path(self.repo.root)), [more])

    @unittest.skipIf(importlib.util.find_spec("pytest") is None, "pytest is not installed")
    def test_what_pytest_ran_is_read_from_its_own_report(self):
        """A setting leaves one test of the file out. No button turns it on: it could reach a live service. The owner's own check does."""
        self.file("tests/test_floor.py", "import pytest\nimport orders\n\n\n@pytest.mark.slow\ndef test_below_limit():\n"
                                         "    assert orders.shipping(49) == 5\n\n\ndef test_other():\n    pass\n")
        self.file("pytest.ini", "[pytest]\naddopts = -m 'not slow'\nmarkers = slow: fictional\n")
        path, raw = self.settings()
        own = dict(raw["checks"][0], name="own", always=False, protected_paths=["zz/**"])
        path.write_text(json.dumps(dict(raw, checks=[*raw["checks"], dict(own, argv=[own["argv"][0], "-m", "pytest", "-vv", "tests"])])))
        run = self.verified()
        self.assertEqual([check["name"] for check in run["selected_checks"]][1:], ["own"])
        self.assertEqual(run["blocker"]["files"], ["tests/test_floor.py"], run.get("error"))
        with self.assertRaisesRegex(Stop, "settings leave out 1 of these tests"):
            self.add(run)
        path.write_text(json.dumps(dict(raw, checks=[*raw["checks"], dict(own, argv=[own["argv"][0], "-m", "pytest", "-m", "", "tests"])])))
        again = self.say(approval(self.say("revalidate")))
        self.assertIn("test_below_limit", json.dumps(again["attempts"][-1]["checks"]))
        self.assertEqual(again["status"], "blocked")
        self.file("tests/test_old.py", "def test_old():\n    assert 1 == 2\n")
        before = path.read_bytes()
        with self.assertRaisesRegex(Stop, "Nothing was saved.*test_old"):
            configure.add_missing_check(self.ws, "shop", ["tests/test_old.py"], runner=RUNNER)
        self.assertEqual(path.read_bytes(), before)

    def test_a_check_for_another_occasion_is_never_run_by_itself(self):
        self.file("tests/more/test_floor.py", CASE)
        path, raw = self.settings()
        more = dict(raw["checks"][0], name="more", always=False, applies_when="Only before a release: it calls a fictional live service",
                    argv=[*raw["checks"][0]["argv"][:3], "discover", "-v", "-s", "tests/more"])
        path.write_text(json.dumps(dict(raw, checks=[*raw["checks"], more])))
        run = self.verified()
        self.assertEqual((len(run["selected_checks"]), run["blocker"]["code"]), (1, "unrun_tests"))
        self.assertIn("The optional check more may run them", run["error"])

    def test_a_hidden_file_is_never_named(self):
        self.file("tests/more/test_floor.py", CASE)
        path, raw = self.settings()
        kept = dict(raw["checks"][0], name="kept", always=False, visibility="hidden", applies_when="Before a release",
                    protected_paths=["tests/more/**"], argv=[raw["checks"][0]["argv"][0], "run_kept.py"])
        path.write_text(json.dumps(dict(raw, checks=[*raw["checks"], kept])))
        run = self.verified()
        self.assertEqual((run["blocker"]["code"], run["blocker"]["files"]), ("unrun_tests", []), run.get("error"))
        self.assertIn("hidden check", run["error"])
        self.assertNotIn("test_floor", run["error"])

    def test_a_named_file_without_tests_asks_nothing(self):
        self.file("tests/test_helpers.py", "def order(amount):\n    return {\"amount\": amount}\n")
        self.assertEqual(self.verified()["status"], "ready")

    def test_the_page_adds_the_check_with_one_button_and_checks_again(self):
        from streamlit.testing.v1 import AppTest
        self.file("tests/more/test_floor.py", CASE)
        old = self.verified()
        with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}), patch(
                "rockflow.conversation.load_model", return_value=self.model):
            page = AppTest.from_file(str(Path(check_setup.__file__).parent / "dashboard/app.py"), default_timeout=60).run()
            page.button(key="open-shop").click().run()
            self.assertEqual([item.value for item in page.exception], [])
            self.assertTrue(any("tests/more" in item.value for item in page.code))
            add, = [button for button in page.button if (button.key or "").startswith("add-check-")]
            add.click().run()
            self.assertEqual([item.value for item in page.exception], [])
            self.assertTrue(RUNNER.wait(60))
        run = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertNotEqual(run["id"], old["id"])
        self.assertTrue(run.get("test_review_tree"), run.get("error"))


try:
    import streamlit  # noqa: F401
except ImportError:
    Unrun.test_the_page_adds_the_check_with_one_button_and_checks_again = unittest.skip("Streamlit is not installed")(
        Unrun.test_the_page_adds_the_check_with_one_button_and_checks_again)


class Definitions(unittest.TestCase):
    def test_the_files_pytest_ran_are_read_from_its_progress(self):
        check = Check(name="own", argv=("python", "-m", "pytest", "tests"), kind="behavioral")
        self.assertEqual(pytest_showing_files(check.argv)[-1], "--verbosity=0")
        self.assertEqual(pytest_showing_files((*check.argv, "-vv")), (*check.argv, "-vv"))
        for output, files, left_out in (
                ("collected 3 items / 1 deselected / 2 selected\n\ntests/test_a.py .                  [ 50%]\ntests/test_b.py s      [100%]\n\n"
                 "====== 1 passed, 1 skipped, 1 deselected in 0.01s ======\n", ["tests/test_a.py", "tests/test_b.py"], 1),
                ("tests/test_a.py::test_one PASSED      [100%]\n\n====== 1 passed in 0.01s ======\n", ["tests/test_a.py"], None),
                (".                                     [100%]\n1 passed in 0.01s\n", [], None)):
            with self.subTest(output):
                found = check_evidence(check, Result(0, output))
                self.assertEqual((found["pytest_files"], found.get("tests_deselected"), found["evidence_error"]), (files, left_out, ""))

    def test_what_counts_as_a_test(self):
        case = "import unittest\nclass A(unittest.TestCase):\n    def test_b(self):\n        pass\n"
        for source, kinds in (  # (another runner's, unittest's, a load_tests function)
                ("def test_a():\n    pass\n", (1, 0, 0)), ("async def test_a():\n    pass\n", (1, 0, 0)),
                ("def testBelowLimit():\n    pass\n", (1, 0, 0)), ("if True:\n    def test_a():\n        pass\n", (1, 0, 0)),
                ("try:\n    import x\nexcept ImportError:\n    def test_a():\n        pass\n", (1, 0, 0)),
                ("class TestA:\n    def test_b(self):\n        pass\n", (1, 0, 0)),
                (case + "class TestB(object):\n    def test_c(self):\n        pass\n", (1, 1, 0)), (case, (0, 1, 0)),
                ("from shared import SharedTests\nclass Floor(SharedTests):\n    pass\n", (0, 1, 0)),
                ("# load_tests\ndef test_a():\n    pass\n", (1, 0, 0)), ("def load_tests(*args):\n    pass\n", (0, 0, 1)),
                ("class Helper:\n    def test_connection(self):\n        pass\n", (0, 0, 0)),
                ("def make():\n    pass\n", (0, 0, 0)), ("", (0, 0, 0)), ("def test_broken(:\n", (0, 1, 0)), ("{{ name }}\n", (0, 0, 0)),
                ("import {{ name }}\ndef test_a(): pass\n", (0, 0, 0)), ("def _t():\n    pass\ntest_a = _t\n", (1, 0, 0)),
                ("data = 1\ntest_data = data\n", (0, 0, 0))):
            with self.subTest(source):
                self.assertEqual(check_setup.holds_tests(source)[:3], tuple(map(bool, kinds)))
        self.assertEqual(check_setup.holds_tests(case + "class TestB(Help):\n    def test_c(self):\n        pass\n")[3], ("TestB",))


if __name__ == "__main__":
    unittest.main()
