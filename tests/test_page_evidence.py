"""A page change in a project with no registered UI check.

The fictional orchard's page shows when its trees were last checked. The request moves that text into the Refresh button's
tooltip. RockFlow has the change bring its own check of the page, runs it on both versions, and the independent review
confirms it. Where the page cannot be opened, passing tests and the review are enough for what a person sees and
clicks, and never for logic (the project owner's decision, see REVIEW_NOTE.md). Model replies are scripted; Git, the
test runs, approvals and acceptance are real.
"""
from importlib.util import find_spec
import json
import unittest
from unittest.mock import patch

from rockflow import page_changes
from rockflow.core import Stop, load, save

from test_layout_and_additive import ADDED, Board, DRIVER, EXISTING, Model, SOURCE, added, approval, edit

STUB = '''"""A stand-in for the few Streamlit calls the orchard page makes."""
shown = []


def title(text):
    shown.append(("title", text, ""))


def caption(text):
    shown.append(("caption", text, ""))


def table(rows):
    shown.append(("table", len(rows), ""))


def button(label, key=None, help=""):
    shown.append(("button", label, help))
    return False
'''
APP = '''"""The page of a fictional orchard."""
import streamlit as st


def ripe(trees):
    return [tree for tree in trees if tree["ripe"]]


def page(trees, checked, reload):
    st.title("Orchard")
    if st.button("Refresh", key="refresh"):
        reload()
    st.caption(f"Last refresh {checked}")
    st.table(ripe(trees))
'''
MOVED = APP.replace('    st.caption(f"Last refresh {checked}")\n', "").replace(
    'key="refresh")', 'key="refresh", help=f"Last refresh {checked}")')
# The same move, with a change to which trees are counted as ripe hidden beside it.
MIXED = MOVED.replace('if tree["ripe"]]', 'if not tree["ripe"]]')
REQUEST = "Move the last refresh text into the Refresh button's tooltip."
DATA = "tests/fixtures/orchard_page.json"
TESTS = '''import unittest

import board
import streamlit


class Orchard(unittest.TestCase):
    def test_title(self):
        streamlit.shown.clear()
        board.page([], "10:40", None)
        self.assertEqual(streamlit.shown[0], ("title", "Orchard", ""))
'''
CHECK = '''import atexit
import json
from pathlib import Path
import sys
import unittest

import board
import streamlit

DATA = {"trees": [{"ripe": True}], "checked": "10:40"}
ROCKFLOW_UI_OBSERVATIONS = {"Tooltip.test_the_tooltip": {
    "fixture": "tests/test_export.py", "control": "last refresh text",
    "action": "read the tooltip of the Refresh button", "expected": "Last refresh 10:40"}}


def report(value):
    atexit.register(lambda: sys.__stdout__.write("ROCKFLOW_UI_OBSERVATION " + json.dumps(
        {"test": "Tooltip.test_the_tooltip", "status": "displayed", "displayed": value}) + "\\n"))


class Tooltip(unittest.TestCase):
    def test_the_tooltip(self):
        data = DATA
        streamlit.shown.clear()
        board.page(data["trees"], data["checked"], None)
        shown = next(tip for kind, label, tip in streamlit.shown if label == "Refresh")
        report(shown)
        self.assertEqual(shown, "Last refresh 10:40")
'''
SKIPPED = CHECK.replace("class Tooltip", '@unittest.skip("no page driver on this host")\nclass Tooltip')
# Observes the title, which never changes, instead of the tooltip.
WRONG = CHECK.replace("tip for kind, label, tip in streamlit.shown if label", "label for kind, label, tip in streamlit.shown if kind").replace(
    '== "Refresh"', '== "title"').replace('"expected": "Last refresh 10:40"', '"expected": "Orchard"').replace(
    'shown, "Last refresh 10:40"', 'shown, "Orchard"')
ORDINARY = '''import unittest

import board
import streamlit


class Tip(unittest.TestCase):
    def test_the_tip(self):
        streamlit.shown.clear()
        board.page([], "10:40", None)
        self.assertIn(("button", "Refresh", "Last refresh 10:40"), streamlit.shown)
'''
RIPE_TEST = '''import unittest

import board


class Ripe(unittest.TestCase):
    def test_unripe_trees_are_listed(self):
        self.assertEqual(board.ripe([{"ripe": True}, {"ripe": False}]), [{"ripe": False}])
'''
FIXTURE_FILE = dict(path=DATA, old="", new=json.dumps({"trees": [{"ripe": True}], "checked": "10:40"}) + "\n")  # Not for a page change.
STEPS = [dict(do="Hover over Refresh", expect="Last refresh and the time appear"),
         dict(do="Click Refresh", expect="the page reloads as before")]


class Reviewed(Model):
    """The scripted reviewer also reads the page change. answers: what it says of it; None leaves it out."""

    def __init__(self, rounds, findings):
        super().__init__(rounds)
        self.findings = findings

    def complete(self, role, system, ctx):
        reply = super().complete(role, system, ctx)
        if role == "review" and "page_change" in ctx and self.findings is not None:
            reply["page_findings"] = dict(dict(shows_request=True, page_only=True, steps=STEPS, evidence=(
                "The caption moved into help= of Refresh and nothing else changed.")), **self.findings)
        if role == "review" and "request_tests" in ctx:
            reply["request_findings"] = [dict(test=name, shows_request=True, evidence="It asserts exactly what the request asks for.")
                                         for name in ctx["request_tests"]["tests"]]
        return reply


class PageChange(Board):
    app = APP
    probe = False
    files = {DRIVER: None, "tests/streamlit.py": STUB, EXISTING: TESTS}

    def ask(self, *rounds, request=REQUEST, findings=()):
        with patch("test_layout_and_additive.Model", lambda edits: Reviewed(edits, None if findings is None else dict(findings))):
            return self.run_request(request, *rounds)

    def held(self, run, *words):
        """Never acceptable, the change kept, and the reason in everyday words."""
        said = run.get("error") or run["proof_of_fix"]["reason"]
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        for text in ("The change is kept", *words):
            self.assertIn(text, said)
        for text in ("INTEGRATION.md", "ui_probe", "Register"):
            self.assertNotIn(text, said)
        self.assertEqual(self.repo.head("main"), self.base)
        self.assertEqual(self.ws.candidate_patch("board", run["id"])["state"], "changes")

    def test_the_change_brings_its_own_check_and_the_review_confirms_it(self):
        run = self.ask([edit(APP, MOVED), added(CHECK)])
        self.assertIn("This change brings its own check of the page", self.pending["question"])
        self.assertEqual((run["proof_of_fix"]["status"], run["proof_of_fix"]["reason_code"]), ("ui_behavior_demonstrated", "ui_check_reviewed"))
        self.assertEqual(self.model.implement_calls, 1)  # Told from the start: no second call is spent on it.
        self.assertTrue(self.model.reviewed[0]["page_change"]["opened"])
        self.assert_accepted(run, MOVED)

    def test_a_missing_check_is_asked_for_before_any_approval(self):
        run = self.ask([edit(APP, MOVED), added(ORDINARY)],
                       [dict(path=ADDED, old=ORDINARY, new=CHECK)])
        self.assertIn("declare a check of the requested part", json.dumps(self.model.feedback[1]))
        self.assertEqual(run["proof_of_fix"]["reason_code"], "ui_check_reviewed")
        self.assert_accepted(run, MOVED)

    def test_a_wrong_check_is_corrected_instead_of_stopping(self):
        with patch("test_layout_and_additive.Model", lambda edits: Reviewed(edits, {})):
            first = self.run_request(REQUEST, [edit(APP, MOVED), added(WRONG)],
                                     [dict(path=ADDED, old=WRONG, new=CHECK)])
            self.assertEqual(first["status"], "needs_input", first.get("error"))  # The corrected check is another candidate.
            self.assertIn("The original already displayed", json.dumps(self.model.feedback[-1]))
            with patch("rockflow.conversation.load_model", return_value=self.model):
                run = self.ws.send(self.chat, approval(first))
        self.assertEqual(run["proof_of_fix"]["reason_code"], "ui_check_reviewed")
        self.assert_accepted(run, MOVED)

    def test_a_page_that_cannot_be_opened_needs_tests_and_the_review(self):
        for made in ([added(SKIPPED)], [added(ORDINARY)]):
            with self.subTest(made=made[0]["new"][:300]):
                run = self.ask([edit(APP, MOVED), *made], [])
                proof = run["proof_of_fix"]
                self.assertEqual((run["status"], proof["status"]), ("ready", page_changes.NOT_OPENED), run.get("error"))
                self.assertIn("RockFlow did not open the page", proof["reason"])
                self.assertEqual(proof["page_change"]["steps"][0], "Hover over Refresh. Expect: Last refresh and the time appear")
                self.assertTrue(self.ws.acceptance("board", run["id"])["eligible"], self.ws.acceptance("board", run["id"]))
                self.assertIn("try it yourself", self.ws.view(self.chat)["turns"][-1]["status"]["detail"])
        self.assert_accepted(run, MOVED)

    def test_a_check_that_opened_the_page_widens_nothing(self):
        """The text now shows before a step that calls the program's own code. A check that saw the tooltip saw nothing of that."""
        before = APP.replace("    st.caption(", "    rows = ripe(trees)\n    st.caption(").replace("st.table(ripe(trees))", "st.table(rows)")
        after = MOVED.replace("    st.table(ripe(trees))", "    rows = ripe(trees)\n    st.table(rows)")
        self.app = before
        for made in (SKIPPED, CHECK):
            with self.subTest(made=made[:300]):
                self.setUp()
                self.held(self.ask([edit(before, after), added(made)], []), "more than what the page shows")

    def test_a_new_name_for_a_button_is_a_page_change_in_any_words(self):
        """The approval said that tests and a review are enough. That still holds after it."""
        renamed = APP.replace('"Refresh"', '"Reload"')
        for asked in ("Reword the Refresh button label to Reload.", "Change the Refresh button label to Reload."):
            with self.subTest(asked):
                run = self.ask([edit(APP, renamed)], [], request=asked)
                self.assertIn("passing tests and a separate review are enough", self.pending["question"])
                self.assertEqual((run["status"], run["proof_of_fix"]["status"]), ("ready", page_changes.NOT_OPENED), run.get("error"))
        self.assert_accepted(run, renamed)

    def test_the_title_changes_when_a_check_opened_both_versions(self):
        renamed = APP.replace('"Orchard"', '"Our orchard"')
        check = CHECK.replace("tip for kind, label, tip in streamlit.shown if label", "label for kind, label, tip in streamlit.shown if kind").replace(
            '== "Refresh"', '== "title"').replace("Last refresh 10:40", "Our orchard").replace("last refresh text", "page title").replace(
            "read the tooltip of the Refresh button", "read the page title")
        plain = TESTS.replace('("title", "Orchard", "")', '("title", board_title(), "")') + "\n\ndef board_title():\n    return streamlit.shown[0][1]\n"
        self.files = dict(self.files, **{EXISTING: plain})
        for made, status in ((check, "ui_behavior_demonstrated"), (check.replace("class Tooltip", '@unittest.skip("no page here")\nclass Tooltip'), None)):
            with self.subTest(status):
                self.setUp()
                run = self.ask([edit(APP, renamed), added(made)], [], request="Change the page title to Our orchard.")
                if status:
                    self.assertEqual(run["proof_of_fix"]["status"], status, run.get("error"))
                    self.assertTrue(self.ws.acceptance("board", run["id"])["eligible"])
                else:
                    self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])

    def test_without_any_test_the_page_change_says_so_before_approval(self):
        run = self.ask([edit(APP, MOVED)], [])
        self.assertIn("No check here opens the page. The change alters only what the page shows", self.pending["question"])
        self.assertEqual(run["proof_of_fix"]["status"], page_changes.NOT_OPENED, run.get("error"))
        self.assert_accepted(run, MOVED)

    def test_logic_beside_the_page_change_keeps_the_strict_rule(self):
        run = self.ask([edit(APP, MIXED), added(SKIPPED)], [])
        self.held(run, "more than what the page shows", "board.py")
        self.assertNotIn("page_change", run["proof_of_fix"])

    def test_an_opened_page_does_not_cover_logic_beside_it(self):
        run = self.ask([edit(APP, MIXED), added(CHECK)], [])
        self.held(run, "more than what the page shows")

    def test_a_test_beside_it_does_not_cover_the_logic(self):
        """What fails before and passes after may be the page part. A mixed change is held, whatever tests come with it."""
        for made in (dict(path="tests/test_ripe.py", old="", new=RIPE_TEST), dict(path="tests/test_tip.py", old="", new=ORDINARY)):
            with self.subTest(made["path"]):
                run = self.ask([edit(APP, MIXED), added(CHECK), made], [])
                self.held(run, "more than what the page shows")

    def test_a_page_opened_on_one_version_alone_is_not_unopened(self):
        """The check opens the original's page. On the candidate it says it cannot, which may be the candidate's doing."""
        for sign in ("in", "not in"):
            with self.subTest(sign):
                skipped = CHECK.replace("        data = DATA", '        if "help=" ' + sign + ' Path(board.__file__).read_text():\n'
                                        '            self.skipTest("the page did not open")\n        data = DATA', 1)
                self.held(self.ask([edit(APP, MOVED), added(skipped)], []))

    def test_a_calculation_reported_wrong_is_not_answered_on_the_page(self):
        told = APP.replace("    st.table(", '    st.caption("The refresh time may be wrong")\n    st.table(')
        run = self.ask([edit(APP, told)], [], request="The refresh caption shows the wrong time because it is calculated wrongly. Fix the calculation.")
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertNotIn("page_change", run.get("proof_of_fix") or {})

    def test_a_product_file_named_like_a_test_is_logic(self):
        self.files = dict(self.files, **{"test_mode.py": "RATE = 1\n"})
        self.setUp()
        run = self.ask([edit(APP, MOVED), dict(path="test_mode.py", old="RATE = 1\n", new="RATE = 9\n"), added(SKIPPED)], [])
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertNotIn("page_change", run.get("proof_of_fix") or {})

    def test_a_style_sheet_that_hides_something_is_logic(self):
        self.files = dict(self.files, **{"board.css": ".tip { color: red; }\n"})
        self.setUp()
        repo, base = self.repo, self.base
        def sorted_as(new):
            tree = repo.compose_tree(base, {"board.css": new.encode()}, [], self.ws.home)
            return page_changes.sort(repo, base, tree, ["board.css"])["logic"]
        self.assertEqual(sorted_as(".tip { color: green; }\n"), "")
        for rule in ("display: none;", "opacity: 0.0;", "font-size: 0;", "position: absolute;", "content: 'Saved';", "color: transparent;"):
            self.assertTrue(sorted_as(".tip { color: red; }\n.error { " + rule + " }\n"), rule)
        self.assertTrue(page_changes.sort(repo, base, repo.compose_tree(base, {}, ["board.css"], self.ws.home), ["board.css"])["logic"])

    def test_new_check_data_that_the_program_reads_is_logic(self):
        """The price comes from a file under tests/ when it is there. No check of the tooltip would see it change."""
        rates = ('import json\nfrom pathlib import Path\n\nFILE = Path(__file__).parent / "tests" / "fixtures" / "orchard_page.json"\n\n\n'
                 'def price():\n    return json.loads(FILE.read_text()).get("price", 100) if FILE.exists() else 100\n')
        app = APP.replace("import streamlit as st\n", "import rates\nimport streamlit as st\n") + "\n\ndef checkout_price():\n    return rates.price()\n"
        moved = app.replace(APP[APP.index("def page"):], MOVED[MOVED.index("def page"):])
        self.app, self.files = app, dict(self.files, **{"rates.py": rates})
        priced = dict(FIXTURE_FILE, new=json.dumps({"trees": [{"ripe": True}], "checked": "10:40", "price": 999}) + "\n")
        for made in (ORDINARY, CHECK):
            with self.subTest(made[:300]):
                self.setUp()
                run = self.ask([edit(app, moved), added(made), priced], [])
                self.held(run, "more than what the page shows", DATA + " is new and no test module")
                with self.assertRaises(Stop):
                    self.ws.accept("board", run["id"], run.get("commit") or self.base)

    TABLES = '''"""The page of a fictional orchard."""
import streamlit as st


def page(trees, rejected):
    st.title("Orchard")
    st.table(trees)
    st.table(rejected)
'''
    TOP = TABLES.replace("    st.table(trees)\n    st.table(rejected)\n", "    st.table(rejected)\n    st.table(trees)\n")
    TABLE_CHECK = '''import atexit
import json
from pathlib import Path
import sys
import unittest

import board
import streamlit

DATA = {"trees": [{"a": 1}], "rejected": [{"a": 2}, {"a": 3}]}
ROCKFLOW_UI_OBSERVATIONS = {"Moved.test_the_rejected_table": {
    "fixture": "tests/test_export.py", "control": "rejected table", "action": "find it on the page",
    "expected": {"location": ["title", 2, 1], "shown": 2}}}


def report(value):
    atexit.register(lambda: sys.__stdout__.write("ROCKFLOW_UI_OBSERVATION " + json.dumps(
        {"test": "Moved.test_the_rejected_table", "status": "displayed", "displayed": value}) + "\\n"))


class Moved(unittest.TestCase):
    def test_the_rejected_table(self):
        data = DATA
        streamlit.shown.clear()
        board.page(data["trees"], data["rejected"])
        order = [kind if kind == "title" else rows for kind, rows, _ in streamlit.shown]
        displayed = {"location": order, "shown": next(rows for rows in order if rows == 2)}
        report(displayed)
        self.assertEqual(displayed, {"location": ["title", 2, 1], "shown": 2})
'''

    def ask_to_move(self, check, *more, after=None, findings=()):
        self.app = self.TABLES
        self.files = dict(self.files, **{EXISTING: TESTS.replace('board.page([], "10:40", None)', "board.page([], [])")})
        self.setUp()
        return self.ask([edit(self.TABLES, after or self.TOP), added(check)], *more, findings=findings,
                        request="Move the rejected table to the top of the page, right under the title.")

    def test_a_table_that_moves_is_held_whatever_the_check_reports(self):
        """A check that sees as many rows as before, or reads them all, does not settle it. Neither does the review's yes."""
        cells = self.TABLE_CHECK.replace('displayed = {"location": order, "shown": next(rows for rows in order if rows == 2)}',
                                         'displayed = {"location": order, "shown": [["B", 0], ["A", "Unavailable"]]}').replace(
            '"shown": 2}', '"shown": [["B", 0], ["A", "Unavailable"]]}')
        for check in (self.TABLE_CHECK, cells):
            for after in (None, self.TOP.replace("st.table(rejected)", "st.table(rejected[::-1])")):
                with self.subTest(check=check is cells, after=after):
                    run = self.ask_to_move(check, [], after=after)
                    self.held(run, "more than what the page shows")
                    self.assertNotIn("page_change", run["proof_of_fix"])
                    with self.assertRaises(Stop):
                        self.ws.accept("board", run["id"], run.get("commit") or self.base)

    def test_a_record_of_a_moved_table_from_an_earlier_version_counts_no_more(self):
        run = self.ask([edit(APP, MOVED), added(CHECK)])
        path = self.ws.engine("board").status_path(run["id"])
        self.assertTrue(self.ws.acceptance("board", run["id"])["eligible"])
        state = load(path)
        state["proof_of_fix"]["page_change"]["moved"] = True
        save(path, state)
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])

    def test_a_test_module_that_the_program_loads_is_part_of_the_program(self):
        """The price depends on whether the new test is there. The program reads it in a module of its own under tests/."""
        rates = ('from pathlib import Path\n\n\ndef price():\n'
                 '    return 999 if (Path(__file__).resolve().parents[2] / "tests" / "test_export.py").exists() else 100\n')
        app = APP.replace("import streamlit as st\n", "import streamlit as st\nfrom orchard.tests import rates\n") + "\n\ndef checkout_price():\n    return rates.price()\n"
        moved = app.replace(APP[APP.index("def page"):], MOVED[MOVED.index("def page"):])
        self.app = app
        self.files = dict(self.files, **{"orchard/__init__.py": "", "orchard/tests/__init__.py": "", "orchard/tests/rates.py": rates})
        self.setUp()
        run = self.ask([edit(app, moved), added(CHECK)], [])
        self.held(run, "more than what the page shows", "could find it")
        with self.assertRaises(Stop):
            self.ws.accept("board", run["id"], run.get("commit") or self.base)

    def test_a_new_file_the_program_could_find_is_logic(self):
        new = "tests/test_new_page.py"

        def logic(program, new=new, more=()):
            files = {"board.py": APP.encode(), "tests/test_board.py": b"import board\n", "store.py": program.encode(),
                     **{name: text.encode() for name, text in dict(more).items()}}
            base = self.repo.compose_tree(self.base, files, [], self.ws.home)
            tree = self.repo.compose_tree(base, {"board.py": MOVED.encode(), new: b"x = 1\n"}, [], self.ws.home)
            return page_changes.sort(self.repo, base, tree, ["board.py", new])["logic"]
        head = "import glob, os, pkgutil\nfrom pathlib import Path\n"
        for program in ('X = open("tests/test_new_page.py")\n', 'X = Path("te" + "sts") / "x"\n', "import tests.rates\n", "from tests import rates\n",
                        'X = f"tests/{os.name}.py"\n', 'X = Path(os.environ["HERE"]) / "test_new_page.py"\n', 'X = list(Path(".").rglob("*"))\n',
                        'X = list(Path(".").rglob("*.py"))\n', 'X = list(os.walk(os.getcwd()))\n', 'X = list(os.fwalk("."))\n',
                        'X = glob.glob("**/*.py", recursive=True)\n', 'X = glob.glob("*/*")\n', "X = list(pkgutil.walk_packages())\n",
                        'X = "tests/%s" % os.name\n', 'X = glob.glob("data/../**/*.py", recursive=True)\n',
                        "import unittest\nX = unittest.defaultTestLoader.discover('.')\n", "def broken(:\n",
                        "def every(d):\n    for one in d.iterdir():\n        yield one\n        if one.is_dir():\n            yield from every(one)\n",
                        'X = os.walk(os.environ.get("APP_ROOT", "."))\n', 'def every(cfg):\n    return os.walk(cfg["root"])\n', 'X = os.walk(top=".")\n',
                        "from os import walk as files\nX = files('.')\n", "X = Path(__file__).parent.walk()\n", 'X = Path("board.cfg").resolve().parent.rglob("*")\n',
                        'import shutil\nshutil.copytree(".", "out")\n', 'import shutil\nshutil.make_archive("out", "zip", Path(__file__).parent)\n',
                        'import subprocess\nX = subprocess.check_output(["git", "ls-files"])\n', 'X = os.system("find . -type f")\n',
                        "from orchard.tests import rates\n", "import orchard.tests.rates\n", "from . import tests\n", "import importlib\nX = importlib.import_module('orchard.tests.rates')\n",
                        "import importlib\nX = importlib.import_module(os.environ['PLUGIN'])\n", "import importlib\nload = importlib.import_module\n",
                        "import runpy\nX = runpy.run_path(os.environ['PLUGIN'])\n", "def every(code):\n    exec(code)\n", "X = getattr(os, 'walk')\n",
                        "every = os.walk\n", "X = os.path.isdir('tests')\n", "X = [d for d in ('src', 'tests') if os.path.isdir(d)]\n", "X = os.stat('tests').st_mtime\n",
                        "import subprocess, sys\nX = subprocess.run([sys.executable, 'count.py'])\n", "import subprocess\nX = subprocess.run(['python', 'board.py'])\n",
                        "def every(name):\n    return os.path.exists(f'test_{name}.py')\n",
                        # The same in other words: a folder that is passed on, kept in a list, or a listing by another program.
                        "def count(d):\n    return len(os.listdir(d))\nX = count('tests')\n", "def count(d='tests'):\n    return len(list(Path(d).glob('*.py')))\n",
                        "FOLDERS = ('board', 'tests')\nX = [os.listdir(d) for d in FOLDERS]\n", "def has(d):\n    return os.path.exists(d)\nX = has('tests')\n",
                        "PARTS = {'docs': 'Docs', 'tests': 'Tests'}\nX = [p for p in PARTS if os.path.isdir(p)]\n", "X = [os.path.isdir(d) for d in 'tests docs'.split()]\n",
                        "def count(d):\n    return sum(1 if p.is_file() else count(p) for p in d.iterdir())\nX = count(Path('.'))\n",
                        "def scan(folder):\n    return list(os.walk(folder))\nX = scan('.')\nfolder = 'data'\n", "X = list(os.walk(os.path.join('data', os.pardir)))\n",
                        "X = list(Path('data').parent.rglob('*'))\n", "import subprocess\nX = subprocess.check_output(\"find . -name '*.py' | wc -l\", shell=True)\n",
                        "import subprocess\nX = subprocess.getoutput('git ls-files | wc -l')\n", "import subprocess as sp\nX = sp.run(['git', 'ls-tree', '-r', 'HEAD'])\n",
                        "import subprocess\nX = subprocess.run(['git', 'log', '--name-only'])\n", "import subprocess\nX = subprocess.run(['du', '-a', '.'])\n",
                        "import subprocess\nrun = subprocess.run\n", "import tarfile\nwith tarfile.open('a.tar', 'w') as t:\n    t.add('.')\n",
                        "import filecmp\nX = filecmp.dircmp('.', 'old')\n", "import pytest\nX = pytest.main()\n", "every = Path.rglob\n", "from os import *\nX = list(walk('.'))\n",
                        "def load(d, ext):\n    return list(Path(d).rglob(f'*.{ext}'))\n", "X = " + "-" * 20000 + "1\n",
                        "X = list(filter(os.path.isdir, ['data', 'tests']))\n", "X = [d for d in 'data, tests'.split(', ') if os.path.isdir(d)]\n",
                        "X = list((Path(__file__).resolve().parents[1] / 'orchard').rglob('*.py'))\n", "HERE = Path(__file__).parent\nX = list((HERE.parent / 'orchard').rglob('*.py'))\n",
                        "def go(d):\n    os.chdir(d)\ngo('tests')\nX = os.listdir('.')\n", "from importlib import resources\nX = list(resources.contents('orchard'))\n",
                        "import subprocess\ndef files(runner=subprocess):\n    return runner.check_output(['git', 'ls-files'])\n",
                        "X = [d for d in dict(docs='Docs', tests='Tests') if os.path.isdir(d)]\n", "os.chdir('orchard')\nX = os.listdir('.')\n",
                        "import subprocess\nX = subprocess.run(['git', 'log', '-1', '-U0'])\n", "import zipfile\nX = zipfile.PyZipFile('a.zip', 'w').writepy('.')\n"):
            with self.subTest(program):
                self.assertIn("could find", logic(head + program))
        self.assertIn("could find", logic("import ab_test\n", more={"ab_test.py": "import os\nX = list(os.walk('.'))\n"}))
        # A module among the tests, however the program comes to load it.
        seen = b"import os\nX = os.path.exists('test_new_page.py')\n".decode()
        for program, more in (("import rates\n", {"tests/rates.py": seen}), ("import conftest\n", {"conftest.py": seen}),
                              ("import first\n", {"tests/first.py": "import second\n", "tests/second.py": seen}),
                              ("", {"pyproject.toml": '[project.scripts]\nboard = "tests.rates:main"\n', "tests/rates.py": seen}),
                              ("import rates\n", {"tests/rates.py": "from pathlib import Path\nX = list(Path(__file__).parent.iterdir())\n"})):
            with self.subTest(program=program, more=more):
                self.assertIn("could find", logic(program, more=more))
        self.assertIn("could find", logic("import files, config\nX = [files.has(d) for d in config.PARTS]\n", more={
            "files.py": "import os\ndef has(d):\n    return os.path.exists(d)\n", "config.py": "PARTS = ['docs', 'tests']\n"}))
        seen = "import os\nX = list(os.walk('.'))\n"
        for more in ({"pages/2_Load_test.py": seen}, {"store.py": "import streamlit as st\nX = st.Page('ab_test.py')\n", "ab_test.py": seen + "def test_statistic(a, b):\n    return a\n"}, {"store.py": "import importlib\nX = importlib.import_module('ab_test')\n", "ab_test.py": "import unittest\n" + seen}):
            with self.subTest(more=more):
                self.assertIn("could find", logic("", more=more))
        for program in ('X = os.listdir()\n', 'X = os.listdir(".")\n', 'X = glob.glob("*.py")\n', 'X = list(Path(".").glob("*.py"))\n',
                        "X = list(Path(__file__).resolve().parent.parent.glob('*.py'))\n"):
            with self.subTest(beside=program):  # The tests stand among the project's own files, and the program in a package.
                self.assertIn("could find", logic("", new="test_new.py", more={"test_board.py": "import unittest\n", "orchard/scan.py": head + program}))
        self.assertEqual(logic("", new="test_new.py", more={"test_board.py": "import unittest\n", "orchard/scan.py": head + 'X = list(Path("data").glob("*"))\n'}), "")
        for more, new, program in (({}, "checks/tests/test_new.py", 'X = os.listdir(".")\n'),
                                   ({"orchard/__init__.py": ""}, "orchard/tests/test_new.py", 'X = glob.glob("orchard/**/*.py", recursive=True)\n'),
                                   ({"orchard/__init__.py": ""}, "orchard/tests/test_new.py", "import orchard\nX = list(pkgutil.iter_modules(orchard.__path__))\n"),
                                   ({"orchard/__init__.py": ""}, "orchard/tests/test_new.py", 'X = os.listdir(".")\nY = os.listdir("orchard")\n'),
                                   ({"plugins/test_water.py": "import unittest\n"}, "plugins/test_soil.py", 'X = glob.glob("plugins/*.py")\n')):
            with self.subTest(new=new, program=program):
                self.assertIn("could find", logic(head + program, new=new, more=more))
        self.assertIn("is new and no test module", logic("", new="pages/test_new.py", more={"pages/3_AB_test.py": "import unittest\n"}))
        self.assertIn("could find", logic("", more={"settings.toml": 'page = "tests/test_new_page.py"\n'}))
        for other in ("tests/fixtures/rates.json", "tests/helper.py", "tests/conftest.py", "tests/__init__.py", "pages/test_new.py", "plugins/test_rates.py", "pages/tests/test_new.py"):
            with self.subTest(other):
                self.assertIn("is new and no test module", logic("", new=other))
        for program in ('DATA = Path(__file__).parent / "data"\nX = list(DATA.rglob("*"))\n', 'X = sorted(Path("data").iterdir())\n', "X = os.listdir('.')\n",
                        'X = list(Path(".").rglob("*.json"))\n', 'X = glob.glob("data/*")\n', '"""Run tests/ first."""\nLABEL = "Run the tests"\n',
                        "import ast\nX = list(ast.walk(ast.parse('1')))\n", "import email\ndef parts(mail):\n    return list(mail.walk())\n", 'X = list(Path(".").glob("*"))\n',
                        'X = glob.glob(os.path.join("data", "**"), recursive=True)\n',
                        "import importlib\nX = importlib.import_module('rates')\n", "import importlib\ndef load(name):\n    return importlib.import_module(f'plugins.{name}')\n",
                        "import subprocess\nX = subprocess.run(['git', 'rev-parse', 'HEAD'])\n", "import asyncio\nX = asyncio.run\n", "def pick(frame):\n    return frame.eval('a + b')\n",
                        "X = os.path.exists(os.path.join('data', 'rates.csv'))\n", "import platform\nX = platform.system()\n", 'X = list(os.walk("./data"))\n',
                        "import plugins\nX = list(pkgutil.iter_modules(plugins.__path__))\n", 'URL = "https://example.org/api/tests/1"\nTABLE = "tests"\n',
                        "LABEL = 'Run the tests'\ndef load(path):\n    return path.read_text() if path.exists() else ''\n", 
                        "import subprocess\nX = subprocess.run(['git', 'log', '-1', '--format=%h', '--', 'README.md'])\n", "D = os.environ.get('D')\nX = glob.glob(os.path.join(D, '*.csv'))\n",
                        "import subprocess\nX = subprocess.run(['git', '-C', '.', 'rev-parse', 'HEAD'])\n", "def load(row, path):\n    return row.get('tests'), open(path)\n",
                        "HERE = Path(__file__).parent\nX = list((HERE / 'data').rglob('*'))\n", "import doctest\n",
                        "from requests import utils\n", "".join(f"a{n} = a{n + 1} + a{n + 1}\n" for n in range(40)) + "a40 = 'x'\nX = os.path.exists(a0)\n",
                        'def count(row):\n    return row["tests"]\n', 'SKIP = {"tests", ".git"}\n'):
            with self.subTest(program):
                self.assertEqual(logic(head + program), "")
        # The tests' own helpers are not the program while nothing of it loads them.
        self.assertEqual(logic("import helpers\n", more={"old.py": "\ufeffX = 1\n", "helpers.py": "X = 1\n", "tests/helpers.py": "import os\nX = list(os.walk('.'))\n",
                                                          "tests/utils.py": "import os\nX = list(os.walk('.'))\n",
                                                          "conftest.py": "import os\nX = list(os.walk('.'))\n"}), "")
        self.assertEqual(logic("", more={"pyproject.toml": '[tool.pytest]\ntestpaths = ["tests"]\n', "run.sh": "pytest tests/\n", "ab_test.py": "import os, unittest\nX = list(os.walk('.'))\n"}), "")

    def test_text_that_can_no_longer_be_read_is_not_a_new_look(self):
        def fine(before, after):
            return page_changes.restyled(before, after)
        night = "body { background-color: #fff; }\n.w { color: %s; }\n@media (prefers-color-scheme: dark) { body { background-color: #111; } }"
        self.assertFalse(page_changes.restyled(".w { color: red; }", ".w { color: black; }", True))
        self.assertTrue(page_changes.restyled(".w { color: red; }", ".w { color: white; }", True))
        for before, after in ((night % "red", night % "white"), (night % "red", night % "black"),
                              (".b { background-color: navy; color: white; }\n.b:hover { color: red; }", ".b { background-color: navy; color: white; }\n.b:hover { color: black; }"),
                              (".b { background-color: navy; color: white; }\n.b.late { color: red; }", ".b { background-color: navy; color: white; }\n.b.late { color: black; }"),
                              (".c { background-color: navy; }\n.c>p { color: red; }", ".c { background-color: navy; }\n.c>p { color: black; }"),
                              (".c { background-color: white; }\n.c .n { color: #777777; }", ".c { background-color: #888888; }\n.c .n { color: #777777; }"),
                              ("body { color: #777777; }\n.b { background-color: #111111; }", "body { color: #000000; }\n.b { background-color: #111111; }"),
                              (".w { color: red; background-image: linear-gradient(navy, navy); }", ".w { color: black; background-image: linear-gradient(navy, navy); }"),
                              (".w { font-family: Arial; }", ".w { font-family: Wingdings; }")):
            with self.subTest(after=after):
                self.assertFalse(fine(before, after))
        for before, after in ((night % "red", night % "#e03030"), (".w { color: red !important; }", ".w { color: green !important; }"),
                              ("body { background-color: rgb(255, 255, 255); }\n.w { color: red; }", "body { background-color: rgb(255, 255, 255); }\n.w { color: navy; }"),
                              (":root { --bg: #fff; }\nbody { background: var(--bg); }\n.w { color: red; }", ":root { --bg: #fff; }\nbody { background: var(--bg); }\n.w { color: navy; }"),
                              (".w { color: #aaaaaa; background: none; }", ".w { color: #999999; background: none; }")):
            with self.subTest(after=after):
                self.assertTrue(fine(before, after))
        for before, after in ((".w { color: red; background-color: white; }", ".w { color: #ffffff; background-color: white; }"),
                              (".w { color: red; background-color: #fff; }", ".w { color: white; background-color: #fff; }"),
                              (".w { color: red; background-color: #FFFFFF; }", ".w { color: #fefefe; background-color: #FFFFFF; }"),
                              (".w { color: red; background: white; }", ".w { color: #ffffff; background: white; }"),
                              ("body { background-color: #fff; }\n.w { color: red; }", "body { background-color: #fff; }\n.w { color: #ffffff; }"),
                              (".w { background-color: #fff; }\n.w { color: red; }", ".w { background-color: #fff; }\n.w { color: #fff; }"),
                              (".w, .x { background-color: #fff; }\n.w { color: red; }", ".w, .x { background-color: #fff; }\n.w { color: #fff; }"),
                              (".w { color: red; }", ".w { color: #ffffff; }"),  # On the usual white page.
                              (".w { color: black; background-color: white; }", ".w { color: black; background-color: #000; }"),
                              (".w { background-color: white; }", ".w { background-color: #000000; }"),
                              (".w { color: red; background: linear-gradient(red, blue); }", ".w { color: #fff; background: linear-gradient(red, blue); }"),
                              (".w { color: red; }", ".w { color: nosuchcolor; }")):
            with self.subTest(after=after):
                self.assertFalse(fine(before, after))
        for before, after in ((".w { color: red; }", ".w { color: green; }"),
                              (".w { color: #eee; }", ".w { color: #ffffff; }"),  # It was light on dark before.
                              ("body { background-color: #111; }\n.w { color: red; }", "body { background-color: #111; }\n.w { color: #ffffff; }"),
                              (".w { color: white; background-color: navy; }", ".w { color: white; background-color: darkgreen; }"),
                              (".w { background-color: white; }", ".w { background-color: #ffffee; }"),
                              (".w { color: white; background-color: #fff; padding: 1px; }", ".w { color: black; background-color: #fff; padding: 2px; }")):
            with self.subTest(after=after):
                self.assertTrue(fine(before, after))

    def test_a_review_that_does_not_agree_or_does_not_say_leaves_it_held(self):
        for findings in (None, dict(shows_request=False), dict(page_only=False)):
            with self.subTest(findings=findings):
                run = self.ask([edit(APP, MOVED), added(SKIPPED)], findings=findings)
                self.held(run, "the separate review did not confirm")
        self.held(self.ask([edit(APP, MOVED), added(CHECK)], findings=dict(page_only=False)), "the separate review did not confirm")

    def test_another_change_on_the_page_never_counts(self):
        other = APP.replace('"Orchard"', '"Our orchard"')
        title = TESTS.replace('"Orchard"', '"Our orchard"').replace("class Orchard", "class Other")
        run = self.ask([edit(APP, other), added(title)], [])
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertNotIn("page_change", run.get("proof_of_fix") or {})

    def test_a_page_change_the_request_did_not_name_never_counts(self):
        self.app = APP.replace("    st.caption(", '    if st.button("Print", key="print"):\n        reload()\n    st.caption(')
        self.setUp()
        run = self.ask([edit(self.app, self.app.replace('"Print"', '"Print list"'))], [])
        self.held(run, "nothing the request names changes on the page")

    def test_a_changed_record_is_never_accepted(self):
        run = self.ask([edit(APP, MOVED), added(SKIPPED)])
        path = self.ws.engine("board").status_path(run["id"])
        whole = load(path)
        def tamper(change):
            state = json.loads(json.dumps(whole))
            change(state)
            save(path, state)
            self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        tamper(lambda s: s["proof_of_fix"].pop("page_change"))
        tamper(lambda s: s["proof_of_fix"]["page_change"].update(opened=True))
        tamper(lambda s: s["proof_of_fix"]["page_change"].update(steps=["Nothing"]))
        tamper(lambda s: s["attempts"][-1]["review"]["page_findings"].update(page_only=False))
        tamper(lambda s: s["attempts"][-1]["review"].pop("page_findings"))
        save(path, whole)
        self.assertTrue(self.ws.acceptance("board", run["id"])["eligible"])


SCRIPT = '''"""The orchard as a Streamlit script. store reads the real records, which no check may touch."""
import streamlit as st

import store

trees = store.load()
checked = store.checked_at()
st.title("Orchard")
if st.button("Refresh", key="refresh"):
    store.reload()
st.caption(f"Last refresh {checked}")
st.table(trees)
'''
SCRIPT_MOVED = SCRIPT.replace('st.caption(f"Last refresh {checked}")\n', "").replace(
    'key="refresh")', 'key="refresh", help=f"Last refresh {checked}")')
STORE = '''def load():
    raise RuntimeError("the real records were read")


def checked_at():
    raise RuntimeError("the real records were read")


def reload():
    raise RuntimeError("the real records were written")
'''
SCRIPT_CHECK = CHECK.replace("import board\nimport streamlit\n", "from streamlit.testing.v1 import AppTest\n\nimport store\n").replace(
    "import unittest\n\n", "import unittest\nfrom unittest.mock import patch\n\n", 1).replace('''        streamlit.shown.clear()
        board.page(data["trees"], data["checked"], None)
        shown = next(tip for kind, label, tip in streamlit.shown if label == "Refresh")
''', '''        with patch.object(store, "load", return_value=data["trees"]), patch.object(
                store, "checked_at", return_value=data["checked"]):
            page = AppTest.from_file(str(Path("board.py").resolve()), default_timeout=30).run()
        self.assertFalse(page.exception)
        shown = page.button(key="refresh").help
''')


@unittest.skipUnless(find_spec("streamlit"), "Streamlit is not installed for this interpreter")
class RealStreamlit(PageChange):
    """The same with Streamlit itself: only its own test tools, no browser and no network."""
    app = SCRIPT
    files = {DRIVER: None, "store.py": STORE, EXISTING: "import unittest\n\nimport store\n\n\nclass Store(unittest.TestCase):\n"
             "    def test_store(self):\n        self.assertTrue(callable(store.load))\n"}

    def test_streamlits_own_test_tools_open_both_versions(self):
        run = self.ask([edit(SCRIPT, SCRIPT_MOVED), added(SCRIPT_CHECK)])
        self.assertIn("proof_of_fix", run, run.get("error"))
        row, = run["proof_of_fix"]["ui_behavior"]["observations"].values()
        self.assertEqual((row["baseline"]["displayed"], row["candidate"]["displayed"]), ("", "Last refresh 10:40"))
        self.assertEqual(run["proof_of_fix"]["reason_code"], "ui_check_reviewed")
        self.assert_accepted(run, SCRIPT_MOVED)

    def test_a_count_that_moves_needs_the_ordinary_proof_opened_or_not(self):
        """The count is used in this caption alone, and the words beside it would let anybody read it. It is held all the same."""
        page = SCRIPT.replace("trees = store.load()", "trees, rejected = store.load()").replace(
            'st.table(trees)\n', 'st.metric("All", trees)\nst.caption(f"{rejected} rejected trees")\n')
        moved = page.replace('st.metric("All", trees)\nst.caption(f"{rejected} rejected trees")\n', 'st.caption(f"{rejected} rejected trees")\nst.metric("All", trees)\n')
        self.assertNotEqual(page, moved)
        opened = '''from pathlib import Path
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import store


class Order(unittest.TestCase):
    def test_the_count_stands_first(self):
        with patch.object(store, "load", return_value=(2, 0)), patch.object(store, "checked_at", return_value="10:40"):
            page = AppTest.from_file(str(Path("board.py").resolve()), default_timeout=30).run()
        kinds = [part.type for part in page.main if part.type in ("metric", "caption")]
        self.assertEqual(kinds[-2:], ["caption", "metric"])
'''
        unopened = opened.replace("    def test_the_count", '    @unittest.skip("no page driver on this host")\n    def test_the_count')
        for check in (opened, unopened):
            with self.subTest(skipped=check is unopened):
                self.setUp()
                (self.repo.root / SOURCE).write_text(page)
                self.repo.git("commit", "-qam", "Show how many trees were rejected")
                self.base = self.repo.head("main")
                run = self.ask([edit(page, moved), added(check)], [], request="Show the rejected trees caption above the All metric.")
                self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"], run.get("proof_of_fix"))
                self.assertEqual(self.repo.head("main"), self.base)


for _name in [name for name in dir(PageChange) if name.startswith("test_")]:
    setattr(RealStreamlit, _name, None)  # Those cases are the stand-in's.


if __name__ == "__main__":
    unittest.main()
