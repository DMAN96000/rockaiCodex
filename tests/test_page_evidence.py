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
from rockflow.core import load, save

from test_layout_and_additive import ADDED, Board, DRIVER, EXISTING, Model, added, approval, edit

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

ROCKFLOW_UI_OBSERVATIONS = {"Tooltip.test_the_tooltip": {
    "fixture": "tests/fixtures/orchard_page.json", "control": "last refresh text",
    "action": "read the tooltip of the Refresh button", "expected": "Last refresh 10:40"}}


def report(value):
    atexit.register(lambda: sys.__stdout__.write("ROCKFLOW_UI_OBSERVATION " + json.dumps(
        {"test": "Tooltip.test_the_tooltip", "status": "displayed", "displayed": value}) + "\\n"))


class Tooltip(unittest.TestCase):
    def test_the_tooltip(self):
        data = json.loads(Path("tests/fixtures/orchard_page.json").read_text())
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
FIXTURE_FILE = dict(path=DATA, old="", new=json.dumps({"trees": [{"ripe": True}], "checked": "10:40"}) + "\n")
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
        run = self.ask([edit(APP, MOVED), added(CHECK), FIXTURE_FILE])
        self.assertIn("This change brings its own check of the page", self.pending["question"])
        self.assertEqual((run["proof_of_fix"]["status"], run["proof_of_fix"]["reason_code"]), ("ui_behavior_demonstrated", "ui_check_reviewed"))
        self.assertEqual(self.model.implement_calls, 1)  # Told from the start: no second call is spent on it.
        self.assertTrue(self.model.reviewed[0]["page_change"]["opened"])
        self.assert_accepted(run, MOVED)

    def test_a_missing_check_is_asked_for_before_any_approval(self):
        run = self.ask([edit(APP, MOVED), added(ORDINARY)],
                       [dict(path=ADDED, old=ORDINARY, new=CHECK), FIXTURE_FILE])
        self.assertIn("declare a check of the requested part", json.dumps(self.model.feedback[1]))
        self.assertEqual(run["proof_of_fix"]["reason_code"], "ui_check_reviewed")
        self.assert_accepted(run, MOVED)

    def test_a_wrong_check_is_corrected_instead_of_stopping(self):
        with patch("test_layout_and_additive.Model", lambda edits: Reviewed(edits, {})):
            first = self.run_request(REQUEST, [edit(APP, MOVED), added(WRONG), FIXTURE_FILE],
                                     [dict(path=ADDED, old=WRONG, new=CHECK)])
            self.assertEqual(first["status"], "needs_input", first.get("error"))  # The corrected check is another candidate.
            self.assertIn("The original already displayed", json.dumps(self.model.feedback[-1]))
            with patch("rockflow.conversation.load_model", return_value=self.model):
                run = self.ws.send(self.chat, approval(first))
        self.assertEqual(run["proof_of_fix"]["reason_code"], "ui_check_reviewed")
        self.assert_accepted(run, MOVED)

    def test_a_page_that_cannot_be_opened_needs_tests_and_the_review(self):
        for made in ([added(SKIPPED), FIXTURE_FILE], [added(ORDINARY)]):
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
                self.held(self.ask([edit(before, after), added(made), FIXTURE_FILE], []), "more than what the page shows")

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
                run = self.ask([edit(APP, renamed), added(made), FIXTURE_FILE], [], request="Change the page title to Our orchard.")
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
        run = self.ask([edit(APP, MIXED), added(SKIPPED), FIXTURE_FILE], [])
        self.held(run, "more than what the page shows", "board.py")
        self.assertNotIn("page_change", run["proof_of_fix"])

    def test_an_opened_page_does_not_cover_logic_beside_it(self):
        run = self.ask([edit(APP, MIXED), added(CHECK), FIXTURE_FILE], [])
        self.held(run, "more than what the page shows")

    def test_a_test_beside_it_does_not_cover_the_logic(self):
        """What fails before and passes after may be the page part. A mixed change is held, whatever tests come with it."""
        for made in (dict(path="tests/test_ripe.py", old="", new=RIPE_TEST), dict(path="tests/test_tip.py", old="", new=ORDINARY)):
            with self.subTest(made["path"]):
                run = self.ask([edit(APP, MIXED), added(CHECK), FIXTURE_FILE, made], [])
                self.held(run, "more than what the page shows")

    def test_a_page_opened_on_one_version_alone_is_not_unopened(self):
        """The check opens the original's page. On the candidate it says it cannot, which may be the candidate's doing."""
        for sign in ("in", "not in"):
            with self.subTest(sign):
                skipped = CHECK.replace("        data = json", '        if "help=" ' + sign + ' Path(board.__file__).read_text():\n'
                                        '            self.skipTest("the page did not open")\n        data = json', 1)
                self.held(self.ask([edit(APP, MOVED), added(skipped), FIXTURE_FILE], []))

    def test_a_calculation_reported_wrong_is_not_answered_on_the_page(self):
        told = APP.replace("    st.table(", '    st.caption("The refresh time may be wrong")\n    st.table(')
        run = self.ask([edit(APP, told)], [], request="The refresh caption shows the wrong time because it is calculated wrongly. Fix the calculation.")
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertNotIn("page_change", run.get("proof_of_fix") or {})

    def test_a_product_file_named_like_a_test_is_logic(self):
        self.files = dict(self.files, **{"test_mode.py": "RATE = 1\n"})
        self.setUp()
        run = self.ask([edit(APP, MOVED), dict(path="test_mode.py", old="RATE = 1\n", new="RATE = 9\n"), added(SKIPPED), FIXTURE_FILE], [])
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

    def test_a_review_that_does_not_agree_or_does_not_say_leaves_it_held(self):
        for findings in (None, dict(shows_request=False), dict(page_only=False)):
            with self.subTest(findings=findings):
                run = self.ask([edit(APP, MOVED), added(SKIPPED), FIXTURE_FILE], findings=findings)
                self.held(run, "the separate review did not confirm")
        self.held(self.ask([edit(APP, MOVED), added(CHECK), FIXTURE_FILE], findings=dict(page_only=False)), "the separate review did not confirm")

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
        run = self.ask([edit(APP, MOVED), added(SKIPPED), FIXTURE_FILE])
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
        run = self.ask([edit(SCRIPT, SCRIPT_MOVED), added(SCRIPT_CHECK), FIXTURE_FILE])
        self.assertIn("proof_of_fix", run, run.get("error"))
        row, = run["proof_of_fix"]["ui_behavior"]["observations"].values()
        self.assertEqual((row["baseline"]["displayed"], row["candidate"]["displayed"]), ("", "Last refresh 10:40"))
        self.assertEqual(run["proof_of_fix"]["reason_code"], "ui_check_reviewed")
        self.assert_accepted(run, SCRIPT_MOVED)


for _name in [name for name in dir(PageChange) if name.startswith("test_")]:
    setattr(RealStreamlit, _name, None)  # Those cases are the stand-in's.


if __name__ == "__main__":
    unittest.main()
