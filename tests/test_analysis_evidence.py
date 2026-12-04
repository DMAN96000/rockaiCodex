"""Source observations and published options for a delegated save, using a scripted researcher."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from rockflow import actions
from rockflow.core import Settings, load
from rockflow.dashboard.view import option_actions
from rockflow.demo import create_demo
from rockflow.engine import Engine
from rockflow.git import GitRepo
from test_contract import change, discuss, finding, report

REQUEST = ("Assess whether an update can save a blank username and recommend a change if needed. "
           "Start with save_entry in records.py.")
CALLER = ("from rows import update_row\n\ndef save_entry(register, name, username):\n"
          "    update_row(register, name, username)\n")
WRITE = "    register[name] = username\n"
GUARD = "    if not username.strip():\n        return\n"


class Researcher:
    """Replay the premature proposal. Reassess only when new source is actually delivered."""
    label = "scripted save-flow researcher"

    def complete(self, role, system, context):
        if not context["observations"]:
            return {"inspect": {"reads": ["records.py"]}}
        helpers = [read for page in context["observations"] for read in page["reads"]
                   if "def update_row(" in read.get("text", "") and WRITE.strip() in read["text"]]
        if not helpers:
            return report(change(), findings=[finding("save_entry forwards the username without checking it locally.")])
        helper = helpers[-1]
        paths = list(dict.fromkeys(["records.py", helper["path"]]))
        if "if not username.strip():" in helper["text"]:
            claim = "update_row already rejects blank usernames."
            item = dict(discuss(), title="Keep the existing guard", description=claim, support=[1])
        else:
            claim = "update_row stores the username unconditionally."
            item = change()
        return dict(report(item, findings=[finding(claim, evidence=paths)]), summary=claim, open_questions=[])


class SaveEvidenceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.config = Settings.parse(load(create_demo(root, "rockflow.demo:DemoModel")), root)

    def analyze(self, helper_body, *, readable=True, inspections=12, calls=16, preamble="", available=True, same_file=False,
                signature="def update_row(register, name, username):\n"):
        cfg = replace(self.config, read=("*",) if readable else ("records.py",),
                      budgets=replace(self.config.budgets, inspections_per_role=inspections, calls_per_role=calls))
        helper = preamble + signature + helper_body
        caller = CALLER.split("\n", 1)[1] + helper if same_file else CALLER
        (cfg.repo / "records.py").write_text(caller)
        if available and not same_file:
            (cfg.repo / "rows.py").write_text(helper)
        git = GitRepo(cfg.repo)
        git.git("add", "-u")
        if available and not same_file:
            git.git("add", "--", "rows.py")
        git.git("commit", "-m", "Delegate updates to the row writer")
        engine = Engine(cfg, Researcher())
        state = engine.analyze(REQUEST, guidance="none")
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        option, = option_actions({"run": state})
        return state, option

    def test_guarded_helper(self):
        state, option = self.analyze(GUARD + WRITE)
        self.assertEqual(state["inspected_files"], ["records.py", "rows.py"])
        self.assertIn("already rejects", state["analysis"]["summary"])
        self.assertIsNone(option["button"])

    def test_helper_beyond_the_first_page(self):
        state, option = self.analyze(GUARD + WRITE, preamble="# register formats\n" * 180)
        self.assertEqual(state["inspected_files"], ["records.py", "rows.py"])
        self.assertIn("already rejects", state["analysis"]["summary"])
        self.assertIsNone(option["button"])

    def test_same_file_helper_beyond_the_caller_window(self):
        state, option = self.analyze(GUARD + WRITE, preamble="# register formats\n" * 180, same_file=True)
        self.assertEqual(state["inspected_files"], ["records.py"])
        self.assertIn("already rejects", state["analysis"]["summary"])
        self.assertIsNone(option["button"])

    def test_unreadable_helper(self):
        state, option = self.analyze(GUARD + WRITE, readable=False)
        self.assertEqual(state["inspected_files"], ["records.py"])
        self.assertEqual(option["kind"], actions.EVIDENCE)
        self.assertIn("rows.py", option["text"])
        self.assertIsNone(option["button"])

    def test_helper_source_absent(self):
        state, option = self.analyze("", available=False)
        self.assertEqual(state["inspected_files"], ["records.py"])
        self.assertEqual(option["kind"], actions.EVIDENCE)
        self.assertIn("update_row", option["text"])
        self.assertIsNone(option["button"])

    def test_exhausted_budget(self):
        state, option = self.analyze(GUARD + WRITE, inspections=1)
        self.assertEqual(state["inspected_files"], ["records.py"])
        self.assertEqual(option["kind"], actions.EVIDENCE)
        self.assertIn("rows.py", option["text"])
        self.assertIsNone(option["button"])

    def test_last_call_cannot_publish_an_unchecked_proposal(self):
        state, option = self.analyze(GUARD + WRITE, calls=2)
        self.assertEqual(state["inspected_files"], ["records.py"])
        self.assertEqual(option["kind"], actions.EVIDENCE)
        self.assertIn("records.py", option["text"])
        self.assertIsNone(option["button"])

    def test_missing_guard(self):
        state, option = self.analyze(WRITE)
        self.assertEqual(state["inspected_files"], ["records.py", "rows.py"])
        self.assertEqual(option["kind"], actions.IMPLEMENT)
        self.assertEqual(option["button"], "Implement option 1")

    # A read is one window of a file. A window that ends inside the helper has not shown what the helper does.
    def pending(self, state, option):
        self.assertEqual(state["inspected_files"], ["records.py", "rows.py"])
        self.assertEqual(option["kind"], actions.EVIDENCE)
        self.assertIn("update_row", option["text"])
        self.assertIn("rows.py", option["text"])
        self.assertIsNone(option["button"])

    def test_truncated_helper_showing_only_an_introductory_comment(self):
        # The guard is there, below a comment longer than any window: the excerpt ends before it.
        self.pending(*self.analyze("    # How registers are written.\n" * 400 + GUARD + WRITE))

    def test_truncated_helper_showing_only_a_multiline_signature(self):
        signature = "def update_row(\n    register,\n    name,\n    username,\n" + "".join(
            f"    option_{number}=None,\n" for number in range(300)) + "):\n"
        self.pending(*self.analyze(GUARD + WRITE, signature=signature))

    def test_truncated_helper_whose_docstring_reaches_the_margin(self):
        # Text at the left margin inside a docstring is not the end of the helper.
        docstring = '    """Store a username.\n\nColumns:\n' + "name, username\n" * 300 + '    """\n'
        self.pending(*self.analyze(docstring + GUARD + WRITE))

    def test_whole_helper_in_a_truncated_excerpt_still_decides(self):
        # The window ends later in the file, after the helper has: what it does was shown in full.
        rest = "\n\nFORMATS = ['plain']\n" + "# register formats\n" * 300
        state, option = self.analyze(GUARD + WRITE + rest)
        self.assertIn("already rejects", state["analysis"]["summary"])
        self.assertIsNone(option["button"])
        state, option = self.analyze(WRITE + rest)
        self.assertEqual((option["kind"], option["button"]), (actions.IMPLEMENT, "Implement option 1"))
