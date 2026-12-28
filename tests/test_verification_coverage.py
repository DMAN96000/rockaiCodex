"""How much of a suite one change runs is the project owner's configuration, and every doubt runs all of it.

The projects are fictional and temporary. Collection, the unittest runs, Git and the local runner are real; model
replies are scripted.
"""
from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from rockflow import check_setup, suites
from rockflow.__main__ import main
from rockflow.core import Check, LocalRunner, Settings, Stop, load, save
from rockflow.engine import Engine
from test_check_discovery import DISCOVER, FAILING, MIXED, PASSING, SKIPPED, SLOW, Case
import test_protected_expectations as pinned
from test_resume_blocked import Stopped
from test_verification_workflow import approval

PAGE = "def title():\n    return 'Shop'\n"
FILES = {
    "shop/__init__.py": "", "shop/page.py": PAGE, "shop/menu.py": "from .page import title\n",
    "shop/orders.py": "TOTAL = 3\n", "shop/app.css": "a {}\n",
    "tests/test_page.py": "import unittest\nfrom shop import page\n\n\nclass Page(unittest.TestCase):\n"
                          "    def test_title(self):\n        self.assertEqual(page.title(), 'Shop')\n",
    "tests/test_orders.py": PASSING.replace("import unittest\n", "import unittest\nfrom shop import orders\n"),
    "README.md": "See shop/page.py.\n",
}
AREA = dict(name="page", paths=["shop/page.py", "shop/menu.py", "shop/*.css"], tests=["tests/test_page.py"])
SUITE = DISCOVER + ["-s", "tests", "-t", "."]
FILES["tests/__init__.py"] = ""


def suite_check(**options):
    return Check.parse(dict(dict(name="regression", kind="behavioral", visibility="visible", baseline=True, argv=SUITE,
                                 focused=[AREA]), **options))


class Decision(unittest.TestCase):
    def decide(self, *paths, files=FILES, **area):
        check = suite_check(focused=[dict(AREA, **area)])
        return suites.decide(check, list(paths), files, lambda path: files[path].encode())

    def assert_full(self, said, *paths, **options):
        found = self.decide(*paths, **options)
        self.assertEqual(found["level"], "full", found)
        self.assertIn(said, found["reason"])

    def test_a_change_inside_an_area_runs_its_test_modules(self):
        for paths in (["shop/page.py"], ["shop/menu.py", "shop/page.py"], ["shop/app.css"], ["shop/other.css"]):
            with self.subTest(paths=paths):
                found = self.decide(*paths)
                self.assertEqual((found["level"], found["modules"], found["areas"]), ("focused", ["tests/test_page.py"], ["page"]))

    def test_a_new_test_module_runs_with_the_area(self):
        self.assertEqual(self.decide("shop/page.py", "tests/test_new.py")["modules"], ["tests/test_new.py", "tests/test_page.py"])

    def test_without_areas_the_whole_suite_runs(self):
        self.assertEqual(suites.decide(suite_check(focused=[]), ["shop/page.py"], FILES, None)["level"], "full")

    def test_a_file_outside_every_area_runs_everything(self):
        self.assert_full("shop/orders.py is in no configured area", "shop/page.py", "shop/orders.py")
        self.assert_full("shop/new.py is in no configured area", "shop/page.py", "shop/new.py")

    def test_an_edited_test_and_added_tests_alone_run_everything(self):
        self.assert_full("existing test tests/test_page.py changes", "shop/page.py", "tests/test_page.py")
        self.assert_full("Only new test modules", "tests/test_new.py")
        self.assert_full("No changed file", *[])

    def test_dependencies_and_build_files_run_everything_even_inside_an_area(self):
        for path in ("shop/requirements.txt", "shop/setup.cfg", "shop/conftest.py", "shop/poetry.lock"):
            self.assert_full("can affect every test", path, paths=["shop/*"])

    def test_a_reference_from_outside_the_area_runs_everything_until_the_owner_accounts_for_it(self):
        for name, text in {"shop/api.py": "from shop.page import title\n", "jobs/run.py": "import shop.page as p\n",
                           "shop/lazy.py": "NAME = 'shop.page'\n", "tools/start.sh": "python shop/page.py\n",
                           "tests/test_api.py": "from shop.menu import title\n", "shop/open.py": "OPEN = ['shop', 'page.py']\n",
                           "tests/test_star.py": "from shop.page import *\n"}.items():
            with self.subTest(name=name):
                files = dict(FILES, **{name: text})
                self.assert_full(name, "shop/page.py", files=files)
                self.assertEqual(self.decide("shop/page.py", files=files, unaffected=[name])["level"], "focused")

    def test_a_comment_line_is_not_a_dependency_and_every_text_the_program_can_read_is(self):
        self.assertEqual(self.decide("shop/page.py", files=dict(FILES, **{
            "shop/api.py": "# See shop/page.py for the title.\nX = 1\n    # And shop.page.\n"}))["level"], "focused")
        for text in ('NAME = """\n# shop.page\n"""\n', "NAME = f'''\n# shop.page {1}\n'''\n", "X = 'shop.page'  # why\n",
                     '"""Like shop.page."""\n', '"""Doc."""; import shop.page; X = "a"\n', "X = 1\r# shop.page\r"):
            with self.subTest(text=text):
                self.assert_full("shop/api.py", "shop/page.py", files=dict(FILES, **{"shop/api.py": text}))

    def test_data_that_names_the_code_runs_everything_also_when_no_file_names_the_data(self):
        """A program can find its data by a pattern or a name it puts together, and that shows nowhere."""
        loader = ("import importlib, json, pathlib\nfor p in pathlib.Path('jobs').glob('*.json'):\n"
                  "    importlib.import_module(json.loads(p.read_text()))\n")
        for name in ("jobs/plan.json", "old/title.patch", "look/notes.css"):
            with self.subTest(name=name):
                self.assert_full(name, "shop/page.py", files=dict(FILES, **{name: '"shop.page"', "shop/loads.py": loader}))

    def test_a_module_loaded_by_a_name_that_cannot_be_read_runs_everything(self):
        """It can be the changed one. Only the owner knows, and says so with unaffected."""
        for text in ("import importlib\nPAGE = importlib.import_module('sh' + 'op.' + 'pa' + 'ge')\n",
                     "from importlib import import_module as load\nPAGE = load(''.join(['shop', '.pa', 'ge']))\n",
                     "import importlib as i\nPAGES = map(i.import_module, open('names'))\n",
                     "NAME = input()\nPAGE = __import__(NAME)\n", "import runpy\nrunpy.run_path(input())\n",
                     "from runpy import run_module\nrun_module(mod_name=input())\n",
                     "import importlib\nPAGE = importlib.import_module('.' 'pa' 'ge', 'shop')\n",
                     "PAGE = __import__('shop', None, None, [input()])\n",
                     "from builtins import __import__ as load\nPAGE = load('shop', None, None, [input()])\n",
                     "import builtins\nPAGE = builtins.__import__('shop', None, None, [input()])\n", "import importlib\ngetattr(importlib, 'import_module')(input())\n",
                     "from importlib.machinery import SourceFileLoader\nSourceFileLoader('x', input()).load_module()\n",
                     "import importlib.util\nSPEC = importlib.util.find_spec(input())\n",
                     "import unittest\nunittest.defaultTestLoader.loadTestsFromName(input())\n",
                     "import importlib.util\nSPEC = importlib.util.spec_from_file_location('x', input())\n"):
            with self.subTest(text=text):
                files = dict(FILES, **{"tests/test_api.py": text})
                self.assert_full("tests/test_api.py loads modules by a name", "shop/page.py", files=files)
                self.assertEqual(self.decide("shop/page.py", files=files, unaffected=["tests/test_api.py"])["level"], "focused")
        for text in ("import importlib\nX = importlib.import_module('json')\n", "import runpy\nrunpy.run_path('tools/x.py')\n",
                     "X = __import__('shutil').which('git')\n"):
            with self.subTest(text=text):
                self.assertEqual(self.decide("shop/page.py", files=dict(FILES, **{"tests/test_api.py": text}))["level"], "focused")

    def test_a_name_written_in_pieces_is_found_and_a_named_reference_is_said_first(self):
        for text in ("import importlib\nPAGE = importlib.import_module('shop.' 'pa' 'ge')\n",
                     "import importlib\nPAGE = importlib.import_module('shop.p\\x61ge')\n",
                     "import runpy\nrunpy.run_path('shop/pa' 'ge.py')\n",
                     "import importlib\nfrom shop import page\nimportlib.import_module(input())\n"):
            with self.subTest(text=text):
                self.assert_full("Files outside the area refer to the changed ones: tests/test_api.py", "shop/page.py",
                                 files=dict(FILES, **{"tests/test_api.py": text}))

    def test_a_file_that_builds_on_the_areas_own_test_module_runs_everything(self):
        files = dict(FILES, **{"tests/test_api.py": "from tests.test_page import Page\n"})
        self.assert_full("tests/test_api.py", "shop/page.py", files=files)

    def test_references_outside_import_statements_run_everything(self):
        """A name can be reached by text alone. In doubt the file counts as referring."""
        source = "src/shop/page.py"
        for target, name, text in (
                (source, "tests/test_api.py", "import importlib\nPAGE = importlib.import_module('shop.page')\n"),
                (source, "tests/test_api.py", "from unittest.mock import patch\nfake = patch('shop.page.title')\n"),
                (source, "tests/test_api.py", "import shop\nTITLE = shop.page.title\n"),
                (source, "tests/test_api.py", "import shop as s\nTITLE = s.page.title\n"),
                (source, "tests/test_api.py", "import shop\nPAGE = getattr(shop, 'page')\n"),
                (source, "src/shop/__init__.py", "__all__ = ['page']\n"),
                (source, "run.sh", "cd src/shop && python page.py\n"),
                (source, "docs/use.rst", ">>> from shop.page import title\n"),
                ("labels.py", "app.py", "import importlib\nLABELS = importlib.import_module('labels')\n"),
                ("labels.py", "run.sh", "python -m labels\n"),
                ("src/app.css", "src/main.css", "@import url(app.css);\n"),
                ("src/app.css", "site.yml", "style: app.css\n"),
                ("src/page.js", "src/cart.js", "import {title} from './page'\n")):
            with self.subTest(target=target, text=text):
                files = {"src/shop/__init__.py": "", target: "", "tests/test_page.py": "import unittest\n", name: text}
                area = dict(paths=[target], files=files)
                self.assert_full(name, target, **area)
                self.assertEqual(self.decide(target, **area, unaffected=[name])["level"], "focused")

    def test_a_file_whose_dependencies_cannot_be_read_runs_everything(self):
        self.assert_full("shop/broken.py cannot be read", "shop/page.py", files=dict(FILES, **{"shop/broken.py": "def (\n"}))
        self.assert_full("too large", "shop/page.py", files=dict(FILES, **{"shop/data.json": "x" * 1600000}))

    def test_an_area_that_names_a_missing_test_module_runs_everything(self):
        self.assert_full("tests/test_gone.py", "shop/page.py", tests=["tests/test_page.py", "tests/test_gone.py"])

    def test_only_a_mandatory_visible_discovery_can_be_configured_and_areas_are_named(self):
        for options in (dict(always=False), dict(visibility="hidden"), dict(baseline=False), dict(argv=["{python}", "x.py"]),
                        dict(argv=SUITE + ["-f"]), dict(argv=SUITE + ["-k", "title"]),
                        dict(argv=SUITE + ["--locals"], focused=[], workers=2), dict(argv=DISCOVER + ["-s", "/tests"]),
                        dict(focused=[dict(AREA, paths=["*"])]), dict(workers=0),
                        dict(focused=[dict(AREA, paths=["*/page.py"])]), dict(focused=[dict(AREA, tests=["tests/test_*.py"])]),
                        dict(focused=[dict(AREA, tests=[])]), dict(focused=[dict(AREA, extra=1)]), dict(reuse_baseline="git")):
            with self.subTest(options=options), self.assertRaises(Stop):
                suite_check(**options)

    def test_settings_without_these_options_keep_their_earlier_identity(self):
        """Adding the options to RockFlow must not make recorded runs of unchanged projects read-only."""
        hashed = []

        def seen(value=b""):
            hashed.append(value)
            return sha256(value)

        with tempfile.TemporaryDirectory() as folder, patch("rockflow.engine.sha256", seen):
            for options, named in (({}, False), (dict(workers=2), True)):
                raw = dict(repo="app", storage="runs", base="main", ask_about_tests=False, write=["*"], checks=[dict(
                    dict(name="regression", kind="behavioral", visibility="visible", baseline=True, argv=SUITE), **options)])
                hashed.clear()
                engine = Engine(Settings.parse(raw, Path(folder)), None)
                engine.recorded_context()
                text = b"".join(hashed)
                self.assertIn(b"regression", text)
                self.assertEqual(b"workers" in text, named)
                self.assertNotIn(b"reuse_baseline", text)
                self.assertNotIn(b"focused", text)


class RockFlowItself(unittest.TestCase):
    """The example configuration for RockFlow's own project, decided against the files as they are now."""

    def decide(self, *paths):
        root = Path(__file__).resolve().parents[1]
        files = {path.relative_to(root).as_posix(): "100644" for path in root.rglob("*") if path.is_file()
                 and not {"__pycache__", ".git"} & set(path.relative_to(root).parts)}
        check = Check.parse(load(root / "example/self_update/regression_check.json"))
        return suites.decide(check, list(paths), files, lambda path: (root / path).read_bytes())

    def test_a_page_layout_change_runs_every_module_that_opens_the_page(self):
        found = self.decide("rockflow/dashboard/app.py", "rockflow/dashboard/style.css")
        self.assertEqual(found["level"], "focused", found["reason"])
        opened = re.compile(r"""dashboard/app\.py|"dashboard" / "app\.py"|notebook_source\(\)""")
        tests = Path(__file__).resolve().parent
        self.assertEqual([path.name for path in sorted(tests.glob("test_*.py")) if path.name != Path(__file__).name
                          and opened.search(path.read_text()) and "tests/" + path.name not in found["modules"]], [])

    def test_the_engine_acceptance_regression_policy_and_release_run_everything(self):
        for path in ("engine", "core", "verification", "evolution", "release", "launcher", "workspace", "git", "suites",
                     "unittest_collector", "dashboard/view", "dashboard/startup"):
            for paths in ([f"rockflow/{path}.py"], [f"rockflow/{path}.py", "rockflow/dashboard/app.py"]):
                self.assertEqual(self.decide(*paths)["level"], "full", paths)


    def test_the_documented_checks_reach_every_test_file(self):
        """A file that none reaches would hold every change to RockFlow."""
        root = Path(__file__).resolve().parents[1]
        files = [path.relative_to(root).as_posix() for path in root.rglob("*.py")
                 if not {"__pycache__", ".git"} & set(path.relative_to(root).parts)]
        checks = [load(root / "example/self_update/regression_check.json"), *load(root / "example/self_update/example_checks.json")]
        reached = {path for check in checks for path in check_setup.discovery(Check.parse(check).argv, files)["reached"]}
        self.assertEqual(set(check_setup.test_files(files)) - reached, set())
        for check in checks[1:]:
            done = subprocess.run([sys.executable, *check["argv"][1:]], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertEqual(done.returncode, 0, done.stdout.decode("utf-8", "replace"))

    def test_the_command_that_lists_the_tests_runs_only_the_pages_area_for_a_page_change(self):
        """Through the engine, which also has to find that each test file can run by itself."""
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "rockflow"
            shutil.copytree(root, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", "runs", ".rockflow"))
            for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=Example", "-c",
                         "user.email=example@example.invalid", "commit", "-q", "-m", "As it is now"]):
                subprocess.run(["git", *args], cwd=copy, check=True, stdout=subprocess.DEVNULL)
            subprocess.run(["git", "branch", "-M", "main"], cwd=copy, check=True)
            config = Path(folder) / "config.json"
            save(config, dict(repo="rockflow", storage="records", base="main", ask_about_tests=False, write=["*"],
                              checks=[load(root / "example/self_update/regression_check.json")]))
            out = io.StringIO()
            with redirect_stdout(out):
                code = main(["--config", str(config), "check", "--collect-only",
                             "rockflow/dashboard/app.py", "rockflow/dashboard/style.css"])
        area, = load(root / "example/self_update/regression_check.json")["focused"]
        self.assertEqual(code, 0, out.getvalue())
        self.assertIn("This change runs " + ", ".join(sorted(area["tests"])), out.getvalue())


class Groups(Case):
    """Test modules in separate processes, several at a time: one result, and nothing unexecuted in it."""

    def checked(self, files, **options):
        engine = self.project(files, dict(dict(argv=DISCOVER + ["-s", "tests"], workers=3), **options))
        return engine.validate_checks()["checks"][0]

    def test_the_groups_together_are_the_whole_suite(self):
        row = self.checked({"tests/test_a.py": PASSING, "tests/test_b.py": MIXED, "tests/test_c.py": SKIPPED})
        self.assertEqual((row["result"], row["code"], row["tests_run"], row["tests_skipped"], row["inventory_complete"]),
                         ("passed_with_skips", 0, 4, 2, True), row["error"])
        self.assertEqual(sorted(row["unittest_outcomes"]), ["test_a.Counts.test_two", "test_b.Counts.test_three",
                                                            "test_b.Counts.test_two", "test_c.Counts.test_two"])
        self.assertEqual([(g["module"], g["tests_run"]) for g in row["groups"]],
                         [("tests/test_a.py", 1), ("tests/test_b.py", 2), ("tests/test_c.py", 1)])
        self.assertEqual((row["collected"], row["test_counts"]), (4, dict(passed=2, failed=0, errored=0, skipped=2)))

    def test_one_failing_group_fails_the_check_and_shows_its_output(self):
        row = self.checked({"tests/test_a.py": PASSING, "tests/test_b.py": FAILING})
        self.assertEqual((row["result"], row["code"], row["tests_run"], row["inventory_complete"]), ("failed", 1, 2, True))
        self.assertIn("FAIL: test_two (test_b.Counts", row["output"])
        self.assertTrue(row["errors_attributed"])

    def test_a_failure_line_printed_by_any_group_is_seen(self):
        prints = PASSING.replace("        self.assert", "        print('\\nKNOWN_DEFECT', flush=True)\n        self.assert")
        row = self.checked({"tests/test_a.py": prints, "tests/test_b.py": PASSING}, weekly_paths=["app.py"],
                           failure_line="KNOWN_DEFECT")
        self.assertTrue(row["observed_failure_line"])

    def test_every_failing_group_keeps_its_own_report(self):
        """The kept output is bounded. A long report of one group must not push out what another one said."""
        def failing(name, lines=0):
            return PASSING.replace("        self.assert", f"        self.fail('{name} ' + 'long line of a report\\n' * {lines})\n"
                                                         "        self.assert")
        row = self.checked({"tests/test_a.py": failing("FIRST_REASON"), "tests/test_b.py": PASSING,
                            "tests/test_c.py": failing("OTHER", 2000)})
        self.assertEqual(row["code"], 1)
        self.assertIn("FIRST_REASON", row["output"])
        self.assertIn("tests/test_c.py", row["output"])
        self.assertLess(len(row["output"]), 15000)

    def test_groups_run_at_the_same_time_in_checkouts_of_their_own(self):
        wait = ("import pathlib, time, unittest\n\n\nclass Pair(unittest.TestCase):\n    def test_pair(self):\n"
                "        folder = pathlib.Path(MEET)\n        (folder / __name__).write_text(str(pathlib.Path.cwd()))\n"
                "        end = time.monotonic() + 20\n        while len(list(folder.iterdir())) < 2:\n"
                "            self.assertLess(time.monotonic(), end)\n            time.sleep(0.05)\n")
        meet = self.root / "meet"
        meet.mkdir()
        source = wait.replace("MEET", repr(str(meet)))
        row = self.checked({"tests/test_a.py": source, "tests/test_b.py": source})
        self.assertEqual(row["result"], "passed", row["output"])
        self.assertEqual(len({path.read_text() for path in meet.iterdir()}), 2)

    def test_no_group_sees_what_an_earlier_one_left_behind(self):
        """More test files than workers: a checkout one group wrote in is never given to the next."""
        looks = ("import pathlib, unittest\n\n\nclass Clean(unittest.TestCase):\n    def test_clean(self):\n"
                 "        left = pathlib.Path('left-behind.txt')\n        self.assertFalse(left.exists())\n"
                 "        self.assertEqual(pathlib.Path('notes.txt').read_text(), 'as committed\\n')\n"
                 "        left.write_text(__name__)\n")
        for workers in (1, 2):
            with self.subTest(workers=workers):
                shutil.rmtree(self.root / "app", ignore_errors=True)
                row = self.checked(dict({f"tests/test_{name}.py": looks for name in "abcde"}, **{"notes.txt": "as committed\n"}),
                                   workers=workers)
                self.assertEqual((row["result"], row["tests_run"]), ("passed", 5), row["output"])

    def test_a_group_that_changes_a_tracked_file_is_refused_as_a_whole_run_would_be(self):
        writes = PASSING.replace("        self.assert", "        import pathlib\n        pathlib.Path('notes.txt').write_text('x')\n"
                                                        "        self.assert")
        for workers in (1, 2):
            with self.subTest(workers=workers):
                shutil.rmtree(self.root / "app", ignore_errors=True)
                row = self.checked(dict({"tests/test_a.py": writes, "notes.txt": "as committed\n"},
                                        **{f"tests/test_{name}.py": PASSING for name in "bcd"}), workers=workers)
                self.assertIn("modified tracked files", row["error"])
                self.assertFalse(row["verified"])

    def test_a_check_out_of_time_counts_the_finished_groups_and_passes_nothing(self):
        row = self.checked({"tests/test_a.py": PASSING, "tests/test_b.py": SLOW, "tests/test_c.py": SLOW}, workers=2, timeout=4)
        self.assertEqual((row["result"], row["code"], row["inventory_complete"], row["unittest_outcomes"], row["verified"]),
                         ("timed_out", None, False, {}, False))
        self.assertEqual((row["partial_run"]["completed"], row["partial_run"]["expected"]), (1, 3))
        self.assertIn("1 test had completed of 3 collected", row["error"])
        self.assertLess(row["elapsed_seconds"], 15)

    def test_a_suite_that_cannot_be_divided_runs_whole(self):
        twice = {"tests/__init__.py": "", "tests/a/__init__.py": "", "tests/b/__init__.py": "",
                 "tests/a/test_x.py": PASSING, "tests/b/test_x.py": PASSING}
        row = self.checked(twice)
        self.assertEqual((row["result"], row["tests_run"]), ("passed", 2), row["error"])
        self.assertNotIn("groups", row)
        self.assertIn("one process", row["ran_whole"])

    def test_a_test_that_never_reports_is_not_passed(self):
        """An exit in the middle of a module leaves tests unexecuted, whatever the exit status says."""
        leaves = PASSING + "\n    def test_zz(self):\n        import os\n        os._exit(0)\n"
        row = self.checked({"tests/test_a.py": PASSING, "tests/test_b.py": leaves})
        self.assertFalse(row["inventory_complete"])
        self.assertFalse(row["verified"])


class Fingerprint(unittest.TestCase):
    def test_a_file_edited_in_an_installed_package_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder) / "installed.py"
            package.write_text("VALUE = 1\n")
            driver = Path(suites.__file__).with_name("unittest_collector.py")

            def seen():
                code = (f"import sys; sys.path[:0] = [{str(driver.parent)!r}, {folder!r}]; import unittest_collector as c; "
                        f"print(c.environment([{str(driver.parent)!r}])['installed'])")
                return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout

            first = seen()
            self.assertEqual(seen(), first)
            package.write_text("VALUE = 22\n")
            self.assertNotEqual(seen(), first)

    def test_other_bytes_of_the_same_length_and_time_count(self):
        """A restored change time says nothing: tools that unpack or copy packages set it."""
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder) / "installed.py"
            package.write_text("VALUE = 1\n")
            first, before = self.seen(folder), package.stat()
            package.write_text("VALUE = 2\n")
            os.utime(package, ns=(before.st_atime_ns, before.st_mtime_ns))
            self.assertEqual((package.stat().st_size, package.stat().st_mtime_ns), (before.st_size, before.st_mtime_ns))
            self.assertNotEqual(self.seen(folder)[0], first[0])

    def test_another_program_of_the_same_length_and_time_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            tool = Path(folder) / "tool"
            tool.write_text("#!/bin/sh\nexit 0\n")
            tool.chmod(0o755)
            check = SimpleNamespace(argv=(str(tool),))
            first, before = LocalRunner().fingerprint(check), tool.stat()
            tool.write_text("#!/bin/sh\nexit 1\n")
            os.utime(tool, ns=(before.st_atime_ns, before.st_mtime_ns))
            self.assertNotEqual(LocalRunner().fingerprint(check), first)

    def seen(self, folder, setup=""):
        driver = Path(suites.__file__).parent
        code = (f"import json, sys; sys.path[:0] = [{str(driver)!r}, {str(folder)!r}]; import unittest_collector as c\n{setup}\n"
                f"found = c.environment([{str(driver)!r}]); print(json.dumps([found['installed'], found['complete']]))")
        return json.loads(subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout)

    def test_a_package_installed_through_a_link_counts(self):
        with tempfile.TemporaryDirectory() as folder:
            actual, installed = Path(folder) / "actual", Path(folder) / "installed"
            actual.mkdir(), installed.mkdir()
            (actual / "part.py").write_text("VALUE = 1\n")
            (installed / "package").symlink_to(actual, target_is_directory=True)
            (actual / "again").symlink_to(actual, target_is_directory=True)  # A cycle ends.
            first = self.seen(installed)
            self.assertTrue(first[1])
            (actual / "part.py").write_text("VALUE = 22\n")
            self.assertNotEqual(self.seen(installed)[0], first[0])

    def test_an_editable_installation_makes_it_incomplete(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertFalse(self.seen(folder, "class Finder:\n    __module__ = 'some_backend_editable'\n    find_spec = staticmethod(lambda *_: None)\n"
                                               "sys.meta_path.append(Finder())")[1])

    def test_the_real_interpreter_is_described_completely_and_a_missing_program_is_not(self):
        found = LocalRunner().fingerprint(suite_check(argv=[sys.executable, *SUITE[1:]]))
        self.assertGreater(found["files"], 100)
        self.assertEqual(found["version"], sys.version)
        self.assertFalse(LocalRunner().fingerprint(suite_check(argv=["/no/such/python", *SUITE[1:]]))["complete"])


class Listing(Case):
    """Discovery by itself: how many tests there are, never that one of them passes."""

    def listed(self, files, *paths):
        self.project(files, dict(argv=SUITE, focused=[AREA]))
        raw = dict(repo="app", storage="runs", base="main", ask_about_tests=False, write=["*"], checks=[dict(
            name="regression", kind="behavioral", visibility="visible", baseline=True, argv=SUITE, focused=[AREA])])
        save(self.root / "config.json", raw)
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(["--config", str(self.root / "config.json"), "check", "--collect-only", *paths])
        return code, out.getvalue()

    def test_listing_counts_without_running_and_says_so(self):
        marker = self.root / "ran"
        body = PASSING + f"        open({str(marker)!r}, 'w').close()\n"
        code, text = self.listed(dict(FILES, **{"tests/test_ran.py": body}), "shop/page.py")
        self.assertEqual(code, 0, text)
        self.assertIn("regression: 3 tests collected in 3 test files", text)
        self.assertIn("does not show that any passes", text)
        self.assertIn("This change runs tests/test_page.py", text)
        self.assertFalse(marker.exists())

    def test_a_module_that_cannot_be_loaded_is_named_before_anything_is_asked_for(self):
        code, text = self.listed(dict(FILES, **{"tests/test_bad.py": "import a_module_that_does_not_exist\n"}), "shop/orders.py")
        self.assertEqual(code, 2)
        self.assertIn("test_bad", text)
        self.assertIn("the whole suite. shop/orders.py is in no configured area", text)


class Focused(Stopped):
    """The nursery project with an area for its labels: a small change runs the area's tests on both versions."""
    corrections = 0
    extra_files = {"tests/test_other.py": PASSING.replace("Counts", "Other"), "other.py": "VALUE = 1\n"}
    area = dict(name="labels", paths=[pinned.SOURCE], tests=[pinned.PROTECTED],
                unaffected=["tests/*"])

    def setUp(self):
        super().setUp()
        self.configure()

    def configure(self, **options):
        raw = load(self.config)
        raw["checks"][0].update(dict(baseline=True, visibility="visible", focused=[self.area]), **options)
        for key in ("regression_cases", "case_test_class", "literal_choices"):
            raw["checks"][0].pop(key, None)
        raw["write"] = ["*"]
        save(self.config, raw)
        self.chat = self.ws.create_conversation("nursery")["id"]

    def ready(self, *edits, request=pinned.UnchangedFailures.REQUEST):
        self.use(*edits)
        pending = self.ws.send(self.chat, request)
        self.assertEqual(pending["status"], "needs_input", pending.get("error"))
        self.question = pending["question"]
        return self.ws.send(self.chat, approval(pending))

    IVY = dict(path=pinned.SOURCE, old="    return text.capitalize()\n",
               new='    return text.capitalize().replace("Ivy", "IVY")\n')

    SHOUT = dict(request="Add a shout helper to labels.py that returns its text in capitals.")
    HELPER = dict(path=pinned.SOURCE, old="def format_label", new="def shout(text):\n    return text.upper()\n\n\ndef format_label")
    HELPER_TEST = dict(path="tests/test_shout.py", old="", new=(
        "import unittest\nimport labels\n\n\nclass Shout(unittest.TestCase):\n    def test_shout(self):\n"
        '        self.assertEqual(labels.shout("fern"), "FERN")\n'))

    def test_a_small_change_runs_its_area_and_says_what_did_not_run(self):
        run = self.ready(self.IVY, pinned.UnchangedFailures.TEST)
        self.assertEqual(run["status"], "ready", run.get("error"))
        row, before = run["attempts"][-1]["checks"][0], run["baseline_checks"]["regression"]
        self.assertEqual([g["module"] for g in row["groups"]], [pinned.PROTECTED, pinned.ADDED])
        self.assertEqual([g["module"] for g in before["groups"]], [pinned.PROTECTED])
        self.assertGreater(row["collected"], row["tests_run"])
        self.assertEqual(run["verification_coverage"]["regression"]["level"], "focused")
        self.assertEqual(run["regression_coverage"]["claim"], "focused")
        for said in ("labels", "collected tests did not run", "whole suite"):
            self.assertIn(said, run["regression_coverage"]["statement"])
        self.assertIn("runs only the tests of labels", self.question)
        shown = self.model.reviewed[-1]["checks"][0]["coverage"]
        self.assertIn("did not run", shown)

    def test_a_check_that_reproduced_a_defect_runs_whole(self):
        """The repair has to clear the failure that was seen, and its test may be outside every area."""
        engine = self.ws.engine("nursery")
        check, record = engine.checks["regression"], SimpleNamespace(state=dict(forced_checks=["regression"]))
        found = engine._coverage(engine.repository(engine.cfg.repo), record, check, self.base, [pinned.SOURCE])
        self.assertEqual(found["level"], "full")
        self.assertIn("reproduced", found["reason"])

    def test_a_change_outside_the_area_runs_the_whole_suite_on_both_versions(self):
        run = self.ready(self.HELPER, self.HELPER_TEST, dict(path="other.py", old="VALUE = 1\n", new="VALUE = 2\n"),
                         **self.SHOUT)
        self.assertEqual(run["verification_coverage"]["regression"]["level"], "full")
        self.assertIn("other.py", run["verification_coverage"]["regression"]["reason"])
        self.assertIn("test_other.Other.test_two", run["attempts"][-1]["checks"][0]["unittest_outcomes"])
        self.assertIn("test_other.Other.test_two", run["baseline_checks"]["regression"]["unittest_outcomes"])

    def test_a_project_with_its_own_runner_runs_everything(self):
        class Own(LocalRunner):
            pass

        with patch("rockflow.engine.LocalRunner", Own):
            engine = self.ws.engine("nursery")
            engine.runner = LocalRunner()
            repo = engine.repository(engine.cfg.repo)
            found = engine._coverage(repo, SimpleNamespace(state={}), engine.cfg.checks[0], self.base, [pinned.SOURCE])
        self.assertEqual(found["level"], "full")
        self.assertIn("runner", found["reason"])

    def test_a_collected_test_that_disappears_is_noticed_although_its_module_does_not_run(self):
        """The candidate makes an unselected module collect less. Listing the suite again shows it."""
        hidden = self.extra_files["tests/test_other.py"].replace("import unittest\n", "import unittest\nimport labels\n") + (
            "\n    if hasattr(labels, 'QUIET'):\n        del test_two\n")
        path = self.repo.root / "tests/test_other.py"
        path.write_text(hidden)
        self.repo.git("commit", "-qam", "A module that depends on labels")
        self.base = self.repo.head("main")
        run = self.ready(dict(self.HELPER, new="QUIET = True\n\n\n" + self.HELPER["new"]), self.HELPER_TEST, **self.SHOUT)
        self.assertNotEqual(run["status"], "ready")
        self.assertIn("test_other.Other.test_two", json.dumps(run["attempts"][-1]["checks"][0]["error"]))


class SameEnvironment(Stopped):
    """Results kept inside one run are the same evidence rule: what they were observed with must still be there."""

    def continued(self, change):
        blocked = self.reviewed_offline()
        actual = LocalRunner.fingerprint
        with patch.object(LocalRunner, "fingerprint", lambda runner, check: change(actual(runner, check))):
            return blocked, self.ws.send(self.chat, "continue")

    def test_unchanged_results_of_the_run_are_kept(self):
        _, ready = self.continued(lambda found: found)
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertIn("check_reused", self.stages(ready))
        self.assertNotIn("environment_changed", self.stages(ready))

    def test_a_changed_installation_observes_both_versions_again(self):
        blocked, ready = self.continued(lambda found: dict(found, installed="0" * 64))
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        resumed = [e["stage"] for e in self.events(ready)].index("environment_changed")
        again = [e["tree"] for e in self.events(ready)[resumed:] if e["stage"] == "check_start"]
        self.assertIn(self.base, again)
        self.assertIn(ready["candidate_tree"], again)
        self.assertNotIn("check_reused", self.stages(ready))
        self.assertEqual(ready["candidate_tree"], blocked["checkpoint"])  # Only the evidence is new.

    def test_an_installation_that_cannot_be_told_keeps_nothing_although_it_looks_the_same(self):
        actual = LocalRunner.fingerprint
        unknown = dict(complete=False, error="environment unknown")
        with patch.object(LocalRunner, "fingerprint", lambda runner, check: dict(actual(runner, check), **unknown)):
            blocked = self.reviewed_offline()
            ready = self.ws.send(self.chat, "continue")
        self.assertEqual((ready["status"], ready["candidate_tree"]), ("ready", blocked["checkpoint"]), ready.get("error"))
        self.assertIn("environment_changed", self.stages(ready))
        self.assertNotIn("check_reused", self.stages(ready))

    def test_a_changed_program_the_tests_use_does_too(self):
        raw = load(self.config)
        raw["checks"][0].update(baseline=True, visibility="visible", reuse_baseline=["git"])
        for key in ("regression_cases", "case_test_class", "literal_choices"):
            raw["checks"][0].pop(key, None)
        save(self.config, raw)
        self.chat = self.ws.create_conversation("nursery")["id"]
        blocked = self.reviewed_offline()
        with patch("rockflow.suites._sha", lambda path: "another build"):
            ready = self.ws.send(self.chat, "continue")
        self.assertEqual((ready["status"], ready["id"]), ("ready", blocked["id"]), ready.get("error"))
        self.assertIn("environment_changed", self.stages(ready))
        self.assertNotIn("check_reused", self.stages(ready))


class ReusedBaseline(Focused):
    """A passing original is observed once while nothing it depended on changes. The candidate always runs."""

    def configure(self):
        super().configure(reuse_baseline=[], focused=[self.area])

    def baseline(self, **options):
        if options:
            super().configure(**dict(dict(reuse_baseline=[], focused=[self.area]), **options))
        else:
            self.chat = self.ws.create_conversation("nursery")["id"]
        run = self.ready(self.IVY, pinned.UnchangedFailures.TEST)
        self.assertEqual(run["status"], "ready", run.get("error"))
        return run, run["baseline_checks"]["regression"].get("reused_from")

    def test_a_second_run_uses_the_earlier_original_and_checks_its_candidate_anew(self):
        first, reused = self.baseline()
        self.assertIsNone(reused)
        second, reused = self.baseline()
        self.assertEqual(reused["run"], first["id"])
        self.assertEqual(second["baseline_checks"]["regression"]["unittest_outcomes"],
                         first["baseline_checks"]["regression"]["unittest_outcomes"])
        self.assertNotIn("reused_from", second["attempts"][-1]["checks"][0])
        self.assertIn("baseline_reused", self.stages(second))
        self.assertIn(second["candidate_tree"], [e["tree"] for e in self.events(second) if e["stage"] == "check_start"])

    def test_a_longer_time_limit_keeps_it_and_another_command_or_area_does_not(self):
        self.baseline()
        self.assertIsNotNone(self.baseline(timeout=300)[1])
        self.assertIsNone(self.baseline(argv=[sys.executable, "-m", "unittest", "discover", "-v", "-s", "tests"])[1])
        self.assertIsNone(self.baseline(focused=[])[1])

    def test_what_it_depended_on_decides(self):
        self.baseline()
        fingerprint = LocalRunner.fingerprint

        def other(**change):
            return patch.object(LocalRunner, "fingerprint", lambda runner, check: dict(fingerprint(runner, check), **change))

        for name, change in {
            "an installed file": dict(installed="0" * 64),
            "the interpreter": dict(interpreter="0" * 64),
            "an environment nobody can tell": dict(complete=False),
        }.items():
            with self.subTest(changed=name), other(**change):
                self.assertIsNone(self.baseline()[1])
        with self.subTest(changed="RockFlow itself"), patch("rockflow.suites.harness", lambda folder: "other"):
            self.assertIsNone(self.baseline()[1])
        with self.subTest(changed="the environment variables"), patch.dict("os.environ", LANG="xx_XX.UTF-8"):
            self.assertIsNone(self.baseline()[1])
        with self.subTest(changed="nothing"):
            self.assertIsNotNone(self.baseline()[1])

    def test_an_old_or_altered_record_is_not_used(self):
        self.baseline()
        path, = (self.ws.engine("nursery").cfg.storage / "baselines").glob("*.json")
        kept = load(path)
        save(path, dict(kept, time="2001-01-01T00:00:00+00:00", digest=suites.record_digest(
            dict(kept, time="2001-01-01T00:00:00+00:00"))))
        self.assertIsNone(self.baseline()[1])
        kept = load(path)
        kept["outcome"]["tests_run"] += 1
        save(path, kept)
        self.assertIsNone(self.baseline()[1])

    def test_an_intact_record_in_the_wrong_place_or_of_another_scope_is_not_used(self):
        self.baseline()
        folder = self.ws.engine("nursery").cfg.storage / "baselines"
        part, = folder.glob("*.json")
        self.baseline(focused=[])
        whole, = [path for path in folder.glob("*.json") if path != part and load(path)["outcome"]["tree"] == self.base]
        intact = whole.read_bytes()
        whole.write_bytes(part.read_bytes())  # Its digest is right. What it covers is not.
        run, reused = self.baseline()
        self.assertIsNone(reused)
        self.assertEqual(len(run["baseline_checks"]["regression"]["unittest_outcomes"]), run["baseline_checks"]["regression"]["collected"])
        self.assertIsNotNone(self.baseline()[1])  # That run put the right one back.

        def rewritten(change):
            kept = json.loads(intact)
            change(kept)
            save(whole, dict(kept, digest=suites.record_digest(kept)))
            return self.baseline()[1]

        def without_a_test(kept):
            kept["outcome"]["unittest_outcomes"].popitem()

        def one_failed(kept):
            next(iter(kept["outcome"]["unittest_outcomes"].values()))["status"] = "FAIL"

        def another_count(kept):
            kept["outcome"]["tests_run"] -= 1

        for change in (without_a_test, one_failed, another_count, lambda kept: kept.pop("key"),
                       lambda kept: kept.update(outcome=load(part)["outcome"])):
            with self.subTest(change=change.__name__):
                self.assertIsNone(rewritten(change))
        self.assertIsNotNone(rewritten(lambda kept: None))

    def test_a_program_the_tests_use_is_part_of_it_and_a_missing_one_prevents_reuse(self):
        self.baseline(reuse_baseline=["git"])
        self.assertIsNotNone(self.baseline()[1])
        with patch("rockflow.suites._sha", lambda path: "another build"):
            self.assertIsNone(self.baseline()[1])
        self.baseline(reuse_baseline=["no-such-program-here"])
        self.assertIsNone(self.baseline()[1])

    def test_a_reused_result_carries_this_runs_check_id(self):
        self.baseline()
        raw = load(self.config)
        raw["checks"].insert(0, dict(name="lint", kind="static", argv=[sys.executable, "-c", "pass"]))
        save(self.config, raw)
        run, reused = self.baseline()
        self.assertIsNotNone(reused)
        self.assertEqual(run["baseline_checks"]["regression"]["check_id"], run["attempts"][-1]["checks"][1]["check_id"])

    def test_a_result_of_an_equal_tree_is_bound_to_this_runs_base_and_names_where_it_was_observed(self):
        self.baseline()
        observed = self.repo.head("main")
        self.repo.git("commit", "--allow-empty", "-qm", "Nothing changes")
        self.base = self.repo.head("main")
        run, reused = self.baseline()
        self.assertEqual((run["base"], reused["base"]), (self.base, observed))
        self.assertEqual(run["baseline_checks"]["regression"]["tree"], self.base)

    def test_a_failing_original_is_never_kept(self):
        (self.repo.root / "tests/test_other.py").write_text(FAILING.replace("Counts", "Other"))
        self.repo.git("commit", "-qam", "A test that already fails")
        self.base = self.repo.head("main")
        super().configure(reuse_baseline=[], focused=[])
        self.use(self.IVY, pinned.UnchangedFailures.TEST)
        self.ws.send(self.chat, pinned.UnchangedFailures.REQUEST)
        self.assertEqual(list((self.ws.engine("nursery").cfg.storage / "baselines").glob("*.json")), [])


for _name in [name for name in vars(Focused) if name.startswith("test_")]:
    setattr(ReusedBaseline, _name, None)  # Focused's own tests run once.


if __name__ == "__main__":
    unittest.main()
