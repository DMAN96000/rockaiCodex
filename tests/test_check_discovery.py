"""What a regression check really collected, said before and after it runs.

The projects are fictional and temporary. The unittest runs, Git and the local runner are real; model replies are
scripted. A successful exit is never read as a verified suite by itself: each test names one way it is not.
"""
from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from rockflow import check_setup, configure
from rockflow.core import Check, LocalRunner, Result, Settings, Stop, check_evidence, load
from rockflow.dashboard import view
from rockflow.demo import DemoModel, REQUEST
from rockflow.engine import Engine
from rockflow.git import GitRepo
from rockflow.onboarding import detect
from test_early_stops import Base as DemoProject
from test_settings import Base as Dashboard, git_repo

PASSING = "import unittest\n\n\nclass Counts(unittest.TestCase):\n    def test_two(self):\n        self.assertEqual(1 + 1, 2)\n"
FAILING = PASSING.replace(", 2)", ", 3)")
SKIPPED = PASSING.replace("    def test_two", "    @unittest.skip('no fixture')\n    def test_two")
MIXED = SKIPPED + "\n    def test_three(self):\n        self.assertEqual(1 + 2, 3)\n"
BROKEN = "import a_module_that_does_not_exist\n" + PASSING
SLOW = "import time, unittest\n\n\nclass Slow(unittest.TestCase):\n    def test_slow(self):\n        time.sleep(30)\n"
LOUD = ("import unittest\n\n\nclass Loud(unittest.TestCase):\n    def test_loud(self):\n"
        "        print('x' * (2 * 1024 * 1024))\n")
DISCOVER = ["{python}", "-m", "unittest", "discover"]


class Case(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def project(self, files, *checks, runner=None):
        app = self.root / "app"
        app.mkdir()
        self.repo = git_repo(app, files)
        raw = dict(repo="app", storage="runs", base="main", ask_about_tests=False, write=["*"], checks=[
            dict(dict(name=f"check-{n}", kind="behavioral", visibility="visible", baseline=True), **check)
            for n, check in enumerate(checks, 1)])
        return Engine(Settings.parse(raw, self.root), None, runner)


class Outcomes(Case):
    """The kinds of result a check can have, observed by running it."""

    def only(self, source, runner=None, **check):
        engine = self.project({"tests/test_counts.py": source}, dict(dict(argv=DISCOVER + ["-s", "tests"]), **check),
                              runner=runner)
        report = engine.validate_checks()
        self.assertEqual(self.repo.git("status", "--porcelain"), b"")  # The project itself is not touched.
        return report["checks"][0]

    def test_a_complete_passing_inventory_passes(self):
        row = self.only(PASSING)
        self.assertEqual((row["result"], row["tests_run"], row["inventory_complete"]), ("passed", 1, True))
        self.assertTrue(row["verified"])

    def test_a_failing_suite_failed(self):
        row = self.only(FAILING)
        self.assertEqual((row["result"], row["tests_run"], row["verified"]), ("failed", 1, False))

    def test_a_suite_with_only_skipped_tests_verified_nothing(self):
        row = self.only(SKIPPED)
        self.assertEqual((row["code"], row["result"], row["verified"]), (0, "all_skipped", False))

    def test_skipped_tests_are_counted_beside_the_ones_that_passed(self):
        row = self.only(MIXED)
        self.assertEqual((row["result"], row["tests_run"], row["tests_skipped"]), ("passed_with_skips", 2, 1))

    PRINTS = PASSING.replace("import unittest\n", "import os\nimport sys\nimport unittest\n")

    def prints(self, statement):
        return self.PRINTS.replace("        self.assert", f"        {statement}\n        self.assert") + (
            "\n    def test_zoo(self):\n        pass\n")

    def test_text_a_test_prints_into_its_result_line_does_not_hide_the_result(self):
        """By print, without a line end, on the error stream, and by a program the test starts."""
        for number, statement in enumerate((
                "print('loading', flush=True)", "print('loading', end='', flush=True)", "sys.stderr.write('loading\\n')",
                "os.system('echo loading')", "print('test_zoo (test_counts.Counts) ... ok' , flush=True)")):
            for workers in ({}, dict(workers=1)):
                with self.subTest(statement=statement, **workers):
                    self.root = Path(tempfile.mkdtemp(dir=self.root)).resolve()
                    row = self.only(self.prints(statement), **workers)
                    self.assertEqual((row["result"], row["tests_run"], sorted(row["unittest_outcomes"])),
                                     ("passed", 2, ["test_counts.Counts.test_two", "test_counts.Counts.test_zoo"]),
                                     row.get("inventory_diagnostic"))

    def test_a_failure_beside_printed_text_is_still_a_failure_with_its_place(self):
        row = self.only(self.prints("print('loading', flush=True)").replace("pass\n", "self.fail('closed')\n"))
        self.assertEqual((row["result"], row["code"], row["inventory_complete"]), ("failed", 1, True))
        self.assertEqual(row["unittest_outcomes"]["test_counts.Counts.test_zoo"]["status"], "FAIL")
        self.assertIn("closed", row["output"])
        self.assertTrue(row["assertion_sites"])

    def test_a_second_run_that_contradicts_the_first_answers_nothing(self):
        """The first run is the evidence. The second only names what a printed line hid, and only when nothing differs."""
        source = ("import os\nimport sys\nimport unittest\n\n\nclass Counts(unittest.TestCase):\n    @classmethod\n"
                  "    def setUpClass(cls):\n        cls.again = os.path.exists(FLAG)\n        open(FLAG, 'w').close()\n\n"
                  "    def test_a(self):\n        A\n\n    def test_b(self):\n        B\n\n"
                  "    def test_c(self):\n        print('loading', flush=True)\n")
        for name, a, b, code in (
                ("another one fails", "self.assertTrue(self.again)", "self.assertFalse(self.again)", 1),
                ("a skip becomes a pass", "self.again or self.skipTest('no')", "pass", 0),
                ("buffering fails a sound one", "self.assertIs(sys.stdout, sys.__stdout__)", "self.fail()", 1)):
            for workers in ({}, dict(workers=1)):
                with self.subTest(name, **workers):
                    self.root = Path(tempfile.mkdtemp(dir=self.root)).resolve()
                    row = self.only(source.replace("FLAG", repr(str(self.root / "ran"))).replace("  A\n", f"  {a}\n").replace(
                        "  B\n", f"  {b}\n"), **workers)
                    self.assertEqual((row["code"], row["inventory_complete"], row["verified"]), (code, False, False))
                    self.assertNotIn("test_counts.Counts.test_c", row["unittest_outcomes"])
                    first = row["unittest_outcomes"]["test_counts.Counts.test_a"]["status"]
                    self.assertEqual(first.split()[0], {"another one fails": "FAIL", "a skip becomes a pass": "skipped"}.get(name, "ok"))

    def test_a_listed_failure_is_never_replaced(self):
        """Also when the test printed a line that reads like its own result, so that its row alone says nothing."""
        source = ("import os\nimport unittest\n\n\nclass Counts(unittest.TestCase):\n    @classmethod\n"
                  "    def setUpClass(cls):\n        cls.again = os.path.exists(FLAG)\n        open(FLAG, 'w').close()\n\n"
                  "    def test_a(self):\n        print('\\ntest_a (test_counts.Counts) ... ok', flush=True)\n"
                  "        self.assertTrue(self.again)\n\n"
                  "    def test_b(self):\n        print('loading', flush=True)\n        self.assertFalse(self.again)\n")
        for workers in ({}, dict(workers=1)):
            with self.subTest(**workers):
                self.root = Path(tempfile.mkdtemp(dir=self.root)).resolve()
                row = self.only(source.replace("FLAG", repr(str(self.root / "ran"))), **workers)
                self.assertEqual((row["code"], row["inventory_complete"]), (1, False))
                self.assertNotEqual(row["unittest_outcomes"]["test_counts.Counts.test_a"]["status"], "ok")

    def test_a_printed_traceback_does_not_move_the_place_of_a_failure(self):
        source = self.PRINTS + ("\n    def test_place(self):\n        import traceback\n        try:\n            raise ValueError\n"
                                "        except ValueError:\n            traceback.print_exc()\n        self.assertEqual(1, 2)\n")
        row = self.only(source.replace("        self.assertEqual(1 + 1", "        print('x', flush=True)\n        self.assertEqual(1 + 1"))
        line = source.replace("        self.assertEqual(1 + 1", "        print('x', flush=True)\n        self.assertEqual(1 + 1"
                              ).splitlines().index("        self.assertEqual(1, 2)") + 1
        self.assertTrue(row["inventory_complete"], row.get("inventory_diagnostic"))
        self.assertIn(("tests/test_counts.py", line, "test_place"), [
            tuple(place) for places in row["assertion_sites"].values() for place in places])
        self.assertNotIn("Stdout:", row["output"])

    def test_both_runs_share_the_one_time_limit(self):
        row = self.only(self.prints("__import__('time').sleep(2); print('x', flush=True)"), timeout=3)
        self.assertEqual((row["code"], row["inventory_complete"]), (0, False))
        self.assertLess(row["elapsed_seconds"], 4)

    def test_a_command_that_does_not_list_its_tests_is_run_once(self):
        ran, actual = [], LocalRunner.run

        def run(runner, check, cwd, **options):
            ran.append(check.argv)
            return actual(runner, check, cwd, **options)
        with patch.object(LocalRunner, "run", run):
            self.only(PASSING, argv=["{python}", "-m", "unittest", "tests/test_counts.py"])
        self.assertEqual(len(ran), 1)

    def test_a_suite_whose_results_show_is_run_once(self):
        ran, actual = [], LocalRunner.run

        def run(runner, check, cwd, **options):
            ran.append(check.argv)
            return actual(runner, check, cwd, **options)
        with patch.object(LocalRunner, "run", run):
            self.only(PASSING)
        self.assertEqual(len(ran), 1)

    def test_a_suite_that_ends_otherwise_the_second_time_stays_incomplete(self):
        """A test that needs the real output stream, or anything that differs: the second run answers nothing."""
        row = self.only(self.prints("print('loading', sys.stdout.fileno(), flush=True)"))
        self.assertEqual((row["code"], row["result"], row["verified"]), (0, "incomplete_collection", False))
        self.assertIn("did not settle it", row["inventory_diagnostic"])

    def test_a_test_that_never_reports_stays_missing(self):
        source = self.prints("self._outcome.result.addSuccess = lambda test: None")
        row = self.only(source)
        self.assertEqual((row["result"], row["verified"]), ("incomplete_collection", False))

    def test_a_module_that_cannot_be_imported_is_not_a_failed_assertion(self):
        row = self.only(BROKEN)
        self.assertEqual((row["result"], row["verified"]), ("import_failure", False))

    def test_a_class_skipped_as_a_whole_is_skipped_and_not_missing(self):
        skipped = PASSING.replace("    def test_two", "    @classmethod\n    def setUpClass(cls):\n        raise unittest.SkipTest('no')\n\n    def test_two")
        self.assertEqual(self.only(skipped)["result"], "all_skipped")

    def test_a_check_past_its_limit_timed_out_and_says_how_long_it_ran(self):
        row = self.only(SLOW, timeout=1)
        self.assertEqual((row["result"], row["code"], row["timeout"]), ("timed_out", None, 1))
        self.assertGreaterEqual(row["elapsed_seconds"], 1)
        self.assertIn("Timed out after 1 seconds", row["error"])

    def test_output_past_the_evidence_limit_is_incomplete(self):
        row = self.only(LOUD)
        self.assertEqual((row["result"], row["verified"]), ("incomplete_output", False))

    def test_a_runner_that_kept_only_part_of_the_output_is_incomplete(self):
        class Partial(LocalRunner):
            def run(self, check, cwd, **options):
                return replace(super().run(check, cwd, **options), output_complete=False)

        self.assertEqual(self.only(PASSING, runner=Partial())["result"], "incomplete_output")

    def test_a_command_that_reports_no_tests_has_no_inventory_whatever_its_exit(self):
        row = self.only(PASSING, argv=["{python}", "-c", "print('done')"])
        self.assertEqual((row["code"], row["result"], row["verified"]), (0, "inventory_unavailable", False))

    def test_zero_collected_tests_with_a_success_exit_is_its_own_result(self):
        class Older(LocalRunner):
            """Before Python 3.12, unittest exits 0 when it collects nothing."""
            def run(self, check, cwd, **options):
                return Result(0, "\n" + "-" * 70 + "\nRan 0 tests in 0.000s\n\nOK\n", output_complete=True)

        row = self.only(PASSING, runner=Older())
        self.assertEqual((row["code"], row["result"], row["verified"]), (0, "no_tests", False))
        self.assertIn("zero tests", row["error"])

    def test_the_dashboard_names_each_of_them(self):
        labels = {"timed_out": "Timed out", "incomplete_output": "Output incomplete", "import_failure": "Import failed"}
        for result, label in labels.items():
            self.assertEqual(view.check_outcome(dict(result=result, code=None, runner_invoked=True)), label)
        self.assertEqual(view.check_outcome(dict(code=0, tests_run=4)), "Passed")  # A record from an earlier build.


class Static(unittest.TestCase):
    """What the tracked files alone show about a discovery command. Nothing runs."""

    def look(self, files, *argv):
        return check_setup.discovery(tuple(DISCOVER) + argv, files)

    def test_discovery_from_the_top_does_not_enter_a_directory_that_is_no_package(self):
        found = self.look(["app.py", "tests/test_a.py", "tests/test_b.py"], "-s", ".")
        self.assertEqual((found["start"], found["pattern"], found["top"]), (".", "test*.py", None))
        self.assertEqual((found["reached"], found["unreached"]), ([], ["tests/test_a.py", "tests/test_b.py"]))
        self.assertIn("tests has no __init__.py", " ".join(found["warnings"]))
        self.assertEqual(found["suggested_start"], "tests")

    def test_packages_are_entered(self):
        found = self.look(["tests/__init__.py", "tests/unit/__init__.py", "tests/unit/test_a.py"], "-s", ".")
        self.assertEqual((found["reached"], found["warnings"]), (["tests/unit/test_a.py"], []))

    def test_a_missing_directory_a_pattern_without_a_match_and_an_unimportable_start_are_named(self):
        files = ["tests/test_a.py"]
        self.assertIn("no tracked directory spec", " ".join(self.look(files, "-s", "spec")["warnings"]))
        self.assertIn("check_*.py", " ".join(self.look(files, "-s", "tests", "-p", "check_*.py")["warnings"]))
        self.assertIn("top-level directory", " ".join(self.look(files, "-s", "tests", "-t", ".")["warnings"]))

    def test_an_unfamiliar_command_is_not_judged(self):
        self.assertIsNone(check_setup.discovery(("{python}", "run_tests.py"), ["tests/test_a.py"]))


class Detection(Case):
    def test_detection_starts_where_the_tests_can_be_collected(self):
        """One test file outside tests/ used to choose the top of the repository, which collects neither."""
        engine = self.project({"tests/test_a.py": PASSING, "tests/test_b.py": PASSING,
                               "example/shop/tests/test_shop.py": PASSING})
        check, _ = detect(self.repo, "main", "{python}")
        self.assertEqual(check["argv"][-2:], ["-s", "tests"])
        configured = Engine(replace(engine.cfg, checks=(Check.parse(check),)), None)
        report = configured.validate_checks()
        self.assertEqual((report["checks"][0]["result"], report["checks"][0]["tests_run"]), ("passed", 2))
        # What it leaves out is said, never folded into a claim about the whole suite.
        self.assertEqual(report["coverage"]["claim"], "partial")
        self.assertEqual(report["coverage"]["unreached"], ["example/shop/tests/test_shop.py"])

    def test_tests_for_another_runner_are_named_before_anything_is_claimed(self):
        engine = self.project({"tests/test_a.py": PASSING, "tests/test_floor.py": "def test_floor():\n    assert True\n"})
        check, evidence = detect(self.repo, "main", "{python}")
        self.assertIn("1 of 2 test file(s) use unittest. This check runs no test from tests/test_floor.py", evidence)
        report = Engine(replace(engine.cfg, checks=(Check.parse(check),)), None).validate_checks()
        self.assertEqual((report["coverage"]["claim"], report["coverage"]["unreached"]), ("partial", ["tests/test_floor.py"]))

    def test_a_layout_the_top_directory_does_collect_keeps_it(self):
        self.project({"test_root.py": PASSING, "pkg/__init__.py": "", "pkg/test_inner.py": PASSING})
        self.assertEqual(detect(self.repo, "main", "{python}")[0]["argv"][-2:], ["-s", "."])

    def test_a_tests_package_keeps_its_start_directory_and_so_its_test_names(self):
        """Both starts collect it, but from the top every test would be renamed tests.test_a...."""
        self.project({"tests/__init__.py": "", "tests/test_a.py": PASSING})
        self.assertEqual(detect(self.repo, "main", "{python}")[0]["argv"][-2:], ["-s", "tests"])


class Claims(Case):
    FILES = {"tests/test_a.py": PASSING, "tests/test_b.py": PASSING}

    def claim(self, *argv, **check):
        report = self.project(self.FILES, dict(check, argv=["{python}", *argv])).validate_checks()
        self.assertTrue(report["checks"][0]["code"] == 0)
        return report["coverage"]

    def test_full_discovery_supports_a_full_suite_claim(self):
        self.assertEqual(self.claim("-m", "unittest", "discover", "-s", "tests")["claim"], "full")

    def contributed(self, missing, **files):
        report = self.project({"tests/test_a.py": PASSING, **files}, dict(
            argv=["{python}", "-m", "unittest", "discover", "-s", "tests"])).validate_checks()
        self.assertEqual((report["coverage"]["claim"], report["coverage"]["unreached"]), ("partial", [missing]))

    def test_a_test_file_of_plain_functions_is_not_counted_as_run(self):
        """Files say where discovery looks. Only the tests that ran say what it ran."""
        self.contributed("tests/test_b.py", **{"tests/test_b.py": "def test_b():\n    assert False\n"})

    def test_a_package_that_hides_its_tests_is_not_counted_as_run(self):
        self.contributed("tests/sub/test_c.py", **{
            "tests/sub/__init__.py": "def load_tests(loader, tests, pattern):\n    return loader.suiteClass()\n",
            "tests/sub/test_c.py": PASSING.replace("True)", "False)")})

    def test_one_named_module_cannot(self):
        self.FILES = {"tests/__init__.py": "", **self.FILES}  # Python may have a package named tests of its own.
        found = self.claim("-m", "unittest", "tests.test_a")
        self.assertEqual(found["claim"], "focused")
        self.assertIn("does not show that the whole suite passes", found["statement"])

    def test_a_narrow_pattern_cannot(self):
        found = self.claim("-m", "unittest", "discover", "-s", "tests", "-p", "test_a.py")
        self.assertEqual((found["claim"], found["unreached"]), ("partial", ["tests/test_b.py"]))

    def test_an_optional_check_cannot_even_when_it_runs_everything(self):
        self.assertEqual(self.claim("-m", "unittest", "discover", "-s", "tests", always=False)["claim"], "focused")

    def test_a_file_only_the_pattern_names_as_a_test_is_missed_too(self):
        self.contributed("spec/testcounts.py", **{"spec/testcounts.py": PASSING})

    def test_nothing_is_claimed_beside_a_check_that_failed(self):
        whole = dict(argv=["{python}", "-m", "unittest", "discover", "-s", "tests"])
        found = self.project(self.FILES, whole, dict(argv=["{python}", "-c", "raise SystemExit(3)"])).validate_checks()["coverage"]
        self.assertEqual(found["claim"], "none")
        self.assertIn("check-2 did not pass", found["statement"])

    def test_an_exit_status_cannot(self):
        self.assertEqual(self.claim("-c", "pass")["claim"], "exit_status")


class BeforeWork(DemoProject):
    """A command that collects none of the project's tests stops the request before a model is asked."""

    def configured(self, *argv):
        (self.config.repo / "tests").mkdir()
        (self.config.repo / "tests" / "test_counts.py").write_text(PASSING)
        self.repo.git("add", "tests")
        self.repo.git("-c", "user.name=Someone", "-c", "user.email=someone@example.com", "commit", "-m", "Add a test")
        first = Check("regression", ("{python}", "-m", "unittest", "discover", *argv), "behavioral", visibility="visible",
                      baseline=True)
        return replace(self.config, checks=(first,))

    def test_zero_collected_while_the_project_has_tests_stops_before_any_model_call(self):
        engine, model = self.engine(config=self.configured("-s", "."))
        state = engine.change(REQUEST)
        self.assertEqual((state["status"], model.calls), ("blocked", []))
        self.assertEqual(state["blocker"]["code"], "no_tests_collected")
        self.assertIn("collected no tests", state["error"])
        self.assertIn("tests/test_counts.py", state["error"])
        self.assertIn("-s tests", state["blocker"]["action"])
        self.assertEqual(state["baseline_checks"]["regression"]["result"], "no_tests")
        self.assertNotIn("checkpoint", state)

    def test_an_original_that_cannot_be_accounted_for_stops_before_the_implementation(self):
        """Known from the baseline alone. It used to be found only after a candidate had been written, and thrown away."""
        config = self.configured("-s", "tests")
        (self.config.repo / "tests" / "test_broken.py").write_text(
            "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_a(self):\n        print('x ... ok', flush=True)\n\n"
            "    def test_b(self):\n        import os\n        os._exit(0)\n")
        self.repo.git("add", "tests")
        self.repo.git("-c", "user.name=Someone", "-c", "user.email=someone@example.com", "commit", "-m", "Add an exit")

        def plan(role, context):
            if role == "plan" and context["observations"]:
                return dict(DemoModel().complete(role, "", context), checks=["regression"])

        engine, model = self.engine(plan, config=config)
        state = engine.change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertIn("original unittest inventory is incomplete", state["error"])
        self.assertNotIn("implement", model.calls)

    def test_a_change_of_a_project_whose_tests_print_goes_through(self):
        config = self.configured("-s", "tests")
        (self.config.repo / "tests" / "test_loud.py").write_text(
            "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_a(self):\n        print('loading the plants', flush=True)\n")
        self.repo.git("add", "tests")
        self.repo.git("-c", "user.name=Someone", "-c", "user.email=someone@example.com", "commit", "-m", "Add a loud test")
        engine, model = self.engine(self.plan, config=config)
        state = engine.change(REQUEST)
        self.assertNotIn("inventory is incomplete", state.get("error") or "")
        self.assertIn("implement", model.calls)
        self.assertIn("test_loud.T.test_a", state["baseline_checks"]["regression"]["unittest_outcomes"])

    def plan(self, role, context):
        if role == "plan" and context["observations"]:
            return dict(DemoModel().complete(role, "", context), checks=["regression"])

    def test_zero_collected_beside_an_empty_test_file_is_no_first_suite(self):
        """Discovery reaches a file, so nothing looks wrong before it runs. It still collects none of the real tests."""
        config = self.configured("-s", ".")
        (self.config.repo / "test_nothing_yet.py").write_text("import unittest\n")
        self.repo.git("add", "-A")
        self.repo.git("-c", "user.name=Someone", "-c", "user.email=someone@example.com", "commit", "-m", "Add a file")
        engine, model = self.engine(self.plan, config=config)
        state = engine.change(REQUEST)
        self.assertEqual((state["status"], (state.get("blocker") or {}).get("code")), ("blocked", "no_tests_collected"))
        self.assertNotIn("implement", model.calls)

    def moved(self, name, source, *argv, **more):
        """The project's one test file under another name, with the configured discovery left as it was."""
        config = self.configured(*argv)
        (self.config.repo / "tests" / "test_counts.py").unlink()
        for path, content in {name: source, **more}.items():
            (self.config.repo / path).parent.mkdir(exist_ok=True)
            (self.config.repo / path).write_text(content)
        self.repo.git("add", "-A")
        self.repo.git("-c", "user.name=Someone", "-c", "user.email=someone@example.com", "commit", "-m", "Move the tests")
        engine, model = self.engine(self.plan, config=config)
        return engine.change(REQUEST), model

    def assertStopped(self, found, *said):
        state, model = found
        self.assertEqual((state["status"], (state.get("blocker") or {}).get("code"), model.calls),
                         ("blocked", "no_tests_collected", []))
        for text in said:
            self.assertIn(text, state["error"] + state["blocker"]["action"])

    def test_a_file_only_the_pattern_names_as_a_test_counts(self):
        """unittest's own pattern is test*.py. It needs no underscore."""
        self.assertStopped(self.moved("spec/testcounts.py", PASSING, "-s", "."), "spec/testcounts.py", "-s spec")

    def test_a_pattern_that_misses_the_projects_tests_is_a_command_to_correct(self):
        self.assertStopped(self.moved("tests/test_sums.py", PASSING, "-s", "tests", "-p", "check_*.py"),
                           "-s tests -p 'test*.py'")

    def test_the_configured_pattern_is_used_for_another_start(self):
        self.assertStopped(self.moved("spec/check_counts.py", PASSING, "-s", ".", "-p", "check_*.py"),
                           "-s spec -p 'check_*.py'")

    def test_every_start_that_could_collect_them_is_tried(self):
        """The directory with the most files holds none that unittest runs. The next one does."""
        function = "def test_api(service):\n    assert service.ok\n"
        self.assertStopped(self.moved("spec/testcounts.py", PASSING, "-s", ".", **{
            "api/test_a.py": function, "api/test_b.py": function}), "-s spec")

    def assertUnresolved(self, found, *said):
        state, model = found
        self.assertEqual((state["status"], (state.get("blocker") or {}).get("code"), model.calls, "first_suite" in state),
                         ("blocked", "original_suite_unresolved", [], False), state.get("error"))
        for text in said:
            self.assertIn(text, state["error"])

    def test_tests_that_cannot_be_loaded_are_no_first_suite(self):
        """They may be the project's suite, and what it pins is then unknown."""
        self.assertUnresolved(self.moved("api/test_a.py", "import a_module_that_does_not_exist\n", "-s", "."), "api", "-s DIRECTORY")

    def test_starts_past_the_bound_are_no_first_suite(self):
        empty = {f"spec{n:02}/test_counts.py": "import unittest\n" for n in range(12)}
        self.assertUnresolved(self.moved("spec12/test_counts.py", FAILING, "-s", ".", **empty), "spec12")

    def test_test_files_unittest_cannot_run_do_not_stop_a_first_suite(self):
        """No start directory would collect them, so there is no command to correct."""
        config = self.configured("-s", ".")
        (self.config.repo / "tests" / "test_counts.py").write_text("def test_api(service):\n    assert service.ok\n")
        self.repo.git("add", "-A")
        self.repo.git("-c", "user.name=Someone", "-c", "user.email=someone@example.com", "commit", "-m", "Use functions")
        engine, model = self.engine(self.plan, config=config)
        state = engine.change(REQUEST)
        self.assertNotIn("collected no tests", state.get("error", ""))
        self.assertIn("implement", model.calls)
        self.assertEqual(state["first_suite"], ["regression"])

    def test_a_projects_first_suite_is_said_to_show_nothing_about_the_original(self):
        """The original has no tests at all and the candidate adds some. That is allowed, and named for what it is."""
        def first_tests(role, context):
            if role == "plan" and context["observations"]:
                return dict(DemoModel().complete(role, "", context), paths=["records.py", "test_records.py"], checks=["regression"])
            if role == "implement" and context["observations"]:
                return dict(summary="Require a username.", edits=[
                    dict(path="test_records.py", old="", new=PASSING)])

        check = Check("regression", ("{python}", "-m", "unittest", "discover", "-s", "."), "behavioral",
                      visibility="visible", baseline=True)
        engine, _ = self.engine(first_tests, config=replace(self.config, checks=(check,)))
        state = engine.change(REQUEST)
        self.assertEqual(state["baseline_checks"]["regression"]["result"], "no_tests")
        self.assertEqual(state["first_suite"], ["regression"])

    def test_a_command_that_collects_them_goes_on(self):
        engine, model = self.engine(config=self.configured("-s", "tests"))
        engine.change(REQUEST)
        self.assertEqual(model.calls[0], "plan")


class Registration(Dashboard):
    FILES = {"seeds.py": "", "tests/test_a.py": PASSING, "tools/tests/test_b.py": PASSING}

    def form(self, **values):
        app = self.root / "seed-tracker"
        app.mkdir()
        git_repo(app, self.FILES)
        return dict(dict(repo=str(app), name="Seeds", base="", read="", write="", checks="manual", reuse="",
                         command="{python} -m unittest discover -s .", python="", connection="project:pantry-planner",
                         connection_file=""), **values)

    def test_the_preview_shows_what_discovery_would_look_at_and_warns(self):
        checked = configure.check_project(self.ws, self.form())
        self.assertEqual(checked["problems"], [])
        shown = dict(checked["preview"])["Test discovery"]
        self.assertIn("starts in ., pattern test*.py", shown)
        self.assertIn("reaches 0 of 2 test files", shown)
        self.assertIn("-s tests", shown)
        self.assertIn("Nothing has run", shown)

    def test_the_checks_can_be_tried_before_anything_is_saved(self):
        form = self.form()
        before = sorted(p.name for p in self.ws.home.rglob("*"))
        tried = configure.try_checks(self.ws, form)
        self.assertEqual([row["result"] for row in tried["checks"]], ["no_tests"])
        self.assertEqual(sorted(p.name for p in self.ws.home.rglob("*")), before)
        tried = configure.try_checks(self.ws, dict(form, command="{python} -m unittest discover -s tests"))
        self.assertEqual((tried["checks"][0]["result"], tried["coverage"]["claim"]), ("passed", "partial"))

    def test_a_time_limit_for_an_unknown_check_is_a_problem(self):
        problems = []
        checks = [{"name": "smoke"}, {"name": "regression"}]
        self.assertEqual(configure._with_limits(checks, "smok: 30", problems), checks)
        self.assertIn("smok", problems[0])
        # Replacing the checks can leave the filled-in limit of an earlier one behind. That is no typing mistake.
        problems = []
        limited = configure._with_limits(checks[1:], "smoke: 60, regression: 30", problems, before=checks)
        self.assertEqual((limited, problems), ([{"name": "regression", "timeout": 30}], []))

    def test_a_time_limit_is_the_owners_and_stays_when_the_command_is_corrected(self):
        form = self.form(limit="600")
        configure.register_project(self.ws, form)
        project = self.ws.projects()[-1]
        self.assertEqual(load(project["config"])["checks"][0]["timeout"], 600)
        edit = dict(configure.edit_form(self.ws, project["id"]), checks="manual",
                    command="{python} -m unittest discover -s tests")
        self.assertEqual(edit["limit"], "600")
        configure.save_edit(self.ws, project["id"], edit)
        saved = load(project["config"])["checks"][0]
        self.assertEqual((saved["argv"][-1], saved["timeout"]), ("tests", 600))
        checked = configure.check_edit(self.ws, project["id"], dict(
            configure.edit_form(self.ws, project["id"]), limit="900"))
        self.assertIn(("Time limit", "regression: 600 s", "regression: 900 s"), checked["changes"])
        for wrong in ("0", "1801", "soon"):
            self.assertIn("Time limit", " ".join(configure.check_edit(self.ws, project["id"], dict(
                configure.edit_form(self.ws, project["id"]), limit=wrong))["problems"]))

    def test_replacing_a_check_names_the_settings_it_drops(self):
        project = self.ws.project("pantry-planner")
        raw = load(project["config"])
        raw["checks"][0].update(project_tests=["tests/test_planner.py"], visibility="visible", baseline=True,
                                argv=[sys.executable, "-m", "unittest", "discover", "-s", "tests"])
        project["config"].write_text(json.dumps(raw))
        checked = configure.check_edit(self.ws, "pantry-planner", dict(
            configure.edit_form(self.ws, "pantry-planner"), checks="manual",
            command="{python} -m unittest discover -s tests -v"))
        self.assertEqual(checked["problems"], [])
        self.assertIn("project_tests", " ".join(checked["impact"]))


if __name__ == "__main__":
    unittest.main()
