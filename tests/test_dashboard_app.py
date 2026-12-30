"""The Streamlit dashboard, driven headlessly with Streamlit's AppTest on the fictional fixture.

Every test runs twice: once from the script file, as `streamlit run rockflow/dashboard/app.py` and the
module launcher execute it, and once from the notebook's two-line entry point, as a notebook Preview
App runs it. Skipped when Streamlit is not installed: the engine and its tests never need it. Model
replies are scripted (a test double); Git, checks, review records and acceptance are real.
"""
import html
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
import urllib.request

from example.dashboard import fixture, scripted
from rockflow import attachments, configure
from rockflow.core import Stop, load, save
from rockflow.dashboard import theme
from rockflow.dashboard import view as V
from rockflow.dashboard.copy_button import copy_button
from rockflow.engine import Engine
from rockflow.git import GitRepo
from rockflow.workspace import RUNNER, Workspace

from exact_patch import applied_tree
import screenshot_project
from synthetic_png import png

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "rockflow" / "dashboard" / "app.py"
NOTEBOOK = ROOT / "rockflow_dashboard.ipynb"
HAS_STREAMLIT = importlib.util.find_spec("streamlit") is not None
LONG = ("Look at how the weekly planner chooses dinners when the pantry is nearly empty and suggest how it "
        "could prefer recipes that use what is already there")


def notebook_source():
    cells = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
    return "".join(cells[0]["source"])


@unittest.skipUnless(HAS_STREAMLIT, "the optional dashboard needs Streamlit (developed against 1.50.0)")
class DashboardAppTests(unittest.TestCase):
    def setUp(self):
        from streamlit.testing.v1 import AppTest
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "demo"
        self.home = fixture.create(self.root)
        self.ws = Workspace(self.home)
        environment = patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.home)})
        environment.start()
        self.addCleanup(environment.stop)
        scripted.LOG.clear()
        self.AppTest = AppTest
        self.at = self.make_app()
        self.run_app()
        self.click(key="all-project-pantry-planner")  # The board is the first page.

    def make_app(self):
        """The dashboard as `streamlit run rockflow/dashboard/app.py` executes it."""
        return self.AppTest.from_file(str(APP), default_timeout=60)

    # ------------------------------------------------------------------ helpers
    def run_app(self):
        self.at.run()
        self.assertEqual([e.value for e in self.at.exception], [])

    def wait(self, review_fixture=True):
        self.assertTrue(RUNNER.wait(120), "task did not finish")
        self.run_app()
        while review_fixture and self.buttons("test-review-"):
            self.assertTrue(any("diff --git" in block.value for block in self.at.code))
            self.click(prefix="test-review-")
            self.assertTrue(RUNNER.wait(120), "fixture check did not finish")
            self.run_app()

    def say(self, text):
        self.at.chat_input(key="composer").set_value(text).run()
        self.wait()

    def buttons(self, prefix):
        return [b for b in self.at.button if (b.key or "").startswith(prefix)]

    def button(self, label=None, key=None, prefix=None):
        found = [b for b in self.at.button if (label is None or b.label == label) and (key is None or b.key == key)
                 and (prefix is None or (b.key or "").startswith(prefix))]
        self.assertTrue(found, f"no button {label or key or prefix}: {[b.label for b in self.at.button]}")
        return found[0]

    def click(self, label=None, key=None, prefix=None):
        self.button(label, key, prefix).click().run()
        self.assertEqual([e.value for e in self.at.exception], [])

    def page(self):
        return "\n".join([m.value for m in [*self.at.subheader, *self.at.markdown]] + self.written())

    def written(self, tag=None):
        """The text of what the dashboard writes itself, or only of its elements of one kind."""
        bodies = [b.proto.body for b in self.blocks() if b.type == "html"]
        if tag:
            bodies = [found for body in bodies for found in re.findall(f"<{tag}[ >].*?</{tag}>", body, re.S)]
        return [html.unescape(re.sub(r"<[^>]+>", " ", body)).strip() for body in bodies]

    def titles(self):
        return [s.value.replace("\\", "") for s in self.at.subheader] + self.written("h1") + self.written("h2")

    def header(self):
        """The panel's status line and the sentence below it that says what is happening."""
        heads = self.keyed("task-head")
        line = next((m.value for h in heads for m in self.blocks(h) if m.type == "markdown" and "●" in m.value), "")
        said = [b.proto.body for p in self.keyed("task-panel") for b in self.blocks(p) if b.type == "html" and "rf-line" in b.proto.body]
        return "\n".join([line, *(html.unescape(re.sub(r"<[^>]+>", "", body)) for body in said)]) if line else ""

    def blocks(self, node=None):
        """Every element below node, in page order."""
        found = []
        for child in getattr(node or self.at.main, "children", {}).values():
            found.append(child)
            found.extend(self.blocks(child))
        return found

    def keyed(self, key):
        """Keyed containers carry their key at the end of their element id."""
        return [b for b in self.blocks() if getattr(getattr(b, "proto", None), "id", "").endswith("-" + key)]

    def menus(self):
        return [p.proto.popover.label.replace("\\", "") for p in self.at.get("popover")]

    def popover(self, name):
        found = [b for b in self.at.get("popover") if b.proto.popover.label.replace("\\", "") == name]
        self.assertEqual(len(found), 1, f"popover {name}")
        return found[0]

    def in_popover(self, name, prefix):
        return [b for b in self.blocks(self.popover(name))
                if getattr(b, "type", "") == "button" and (b.key or "").startswith(prefix)]

    def chats(self):
        return self.in_popover("Chats", "conv-")

    # ------------------------------------------------------------------ navigation
    def test_top_navigation_replaces_the_sidebar(self):
        self.assertEqual(self.at.sidebar.children, {})
        self.assertEqual(len(self.keyed("topnav")), 1)
        self.assertEqual(self.menus(), ["pantry-planner", "Chats"])
        self.assertEqual([b.label.replace("\\", "") for b in self.in_popover("pantry-planner", "all-project")],
                         ["All projects", "pantry-planner  :gray[Nothing running]", "reading-room  :gray[Nothing running]"])
        # One row, in this order.
        bar = self.keyed("topnav")[0]
        controls = [b.key if b.type == "button" else b.proto.popover.label.replace("\\", "")
                    for b in self.blocks(bar) if b.type in ("popover", "button") and not (b.type == "button" and any(
                        b in self.blocks(menu) for menu in self.at.get("popover")))]
        # The sample header change moves "Record how it went" into this row, and may.
        controls = [key for key in controls if key != "record-open"]
        self.assertEqual(controls, ["home", "pantry-planner", "Chats", "new-conversation", "open-reviews", "open-settings"])
        head, = self.keyed("project-head")  # Copying is beside the project's name, where the way back was.
        self.assertEqual([b.key for b in self.blocks(head) if b.type == "button"], ["copy-off"])
        self.assertEqual(self.keyed("conversation-bar") + self.keyed("project-tabs"), [])
        self.assertTrue(self.in_popover("pantry-planner", "open-notes"))
        self.click(key="all-project-reading-room")  # The menu is named after the project that is open.
        self.assertEqual(self.menus(), ["reading-room", "Chats"])

    def test_settings_add_actions_precede_the_lists(self):
        for section, add, edit in (("projects", "project-add", "project-edit-pantry-planner"),
                                   ("models", "model-add", "model-edit-0")):
            self.open_settings(section)
            keys = [b.key for b in self.at.button]
            self.assertLess(keys.index(add), keys.index(edit))
            self.click(key="settings-back")

    def test_long_analysis_folds_prose_but_not_options(self):
        self.say(scripted.ASK)
        self.assertFalse(any("Read full response" in x.label for x in self.at.expander))
        long_text = "Read the recipe first. " * 24 + "LAST LINE"
        original = V.answer_text

        def with_long_summary(turn):
            _, findings, verification = original(turn)
            return long_text, findings, verification

        with patch.object(V, "answer_text", with_long_summary):
            self.run_app()
        folds = [x for x in self.at.expander if "Read full response" in x.label]
        self.assertEqual(len(folds), 1)
        folded = folds[0]
        self.assertFalse(folded.proto.expanded)
        self.assertIn("LAST LINE", folded.markdown[0].value)
        self.assertFalse(any((b.key or "").startswith(("do-", "answer-details-"))
                             for b in self.blocks(folded) if b.type == "button"))
        self.assertTrue(self.buttons("answer-details-"))
        self.assertTrue(V.option_actions(self.latest_turn()))
        self.assertIn("**Option ", self.page())

    def project_names(self):
        return [b.label.replace("\\", "").partition("  :gray[")[0] for b in self.buttons("all-project-")]

    def test_project_selection_and_conversations_resume(self):
        self.assertEqual(self.project_names(), ["pantry-planner", "reading-room"])
        self.assertEqual(self.at.session_state["project"], "pantry-planner")
        self.assertIn("What would you like to do", self.page())
        self.say(scripted.ASK)
        title = "How could I scale a recipe to a different number of servings?"
        self.assertIn("**Answered**", self.header())
        self.assertEqual([b.label for b in self.chats()], [title])
        self.click(key="all-project-reading-room")
        self.assertEqual(self.chats(), [])
        self.assertIn("What would you like to do", self.page())
        self.assertIn("reading-room", self.at.chat_input(key="composer").placeholder)
        self.click(key="all-project-pantry-planner")
        self.assertIn("**Answered**", self.header())  # The project's most recent conversation opens again.
        self.click("New chat", key="new-conversation")
        self.assertEqual(self.header(), "")
        self.assertIn("What would you like to do?", self.titles())
        self.click(title)
        self.assertIn("**Answered**", self.header())
        reloaded = self.make_app()  # A new browser session resumes it too.
        reloaded.run()
        self.assertTrue(any(b.label == title for b in reloaded.button if (b.key or "").startswith("conv-")))

    def test_chats_mark_the_current_conversation_and_keep_long_titles_to_one_line(self):
        first = self.ws.create_conversation("pantry-planner")["id"]
        self.ws.send(first, LONG)
        self.say(scripted.ASK)
        entries = {b.key: b for b in self.chats()}
        long_entry = entries[f"conv-{first}"]
        self.assertTrue(long_entry.label.endswith("…") and len(long_entry.label) <= 64, long_entry.label)
        self.assertTrue(LONG.startswith(long_entry.label[:-1].rstrip()))
        current = [b for b in self.chats() if b.proto.type == "secondary"]
        self.assertEqual([b.label for b in current], ["How could I scale a recipe to a different number of servings?"])
        self.click(key=f"conv-{first}")  # Selecting a conversation shows it.
        self.assertIn("Look at how the weekly planner", self.page())
        self.assertEqual([b.key for b in self.chats() if b.proto.type == "secondary"], [f"conv-{first}"])

    def test_new_conversation_starts_empty_and_is_listed_once_named(self):
        self.say(scripted.ASK)
        self.click(key="new-conversation")
        self.assertEqual(self.at.chat_input(key="composer").placeholder, "What would you like to do in pantry-planner?")
        self.assertEqual(self.keyed("thread"), [])
        self.say(scripted.MOCKUPS)
        self.assertEqual(len(self.chats()), 2)
        self.assertIn("**Candidate ready**", self.header())

    def test_every_earlier_task_is_reached_through_its_chat(self):
        self.say(scripted.ASK)
        self.click("Implement option 2")
        self.wait()
        self.click(key="new-conversation")
        self.say(scripted.MOCKUPS)
        self.assertEqual(self.buttons("history-"), [])
        self.chats()[-1].click().run()
        self.assertIn("**Candidate ready**", self.header())
        self.assertEqual(len(self.keyed("project-page")), 1)
        self.click(key=self.buttons("answer-details-")[0].key)  # The first task of that chat, not its latest one.
        self.assertEqual(self.at.session_state["detail"], "answer")

    def copied(self):
        """The text each Copy all button on the page copies, the top bar's first."""
        found = [frame.proto.srcdoc for frame in self.at.get("iframe") if 'id="copy-all"' in frame.proto.srcdoc]
        return [json.loads(re.search(r"const text = (.*);\n", source)[1]) for source in found]

    def test_the_copy_button_has_the_picked_text_color(self):
        """It is a page of its own, which the other styles do not reach."""
        def drawn():
            return next(frame.proto.srcdoc for frame in self.at.get("iframe") if 'id="copy-all"' in frame.proto.srcdoc)

        self.say(scripted.ASK)
        plain, soft = theme.palette()["ink"], "#b4bec8"
        self.assertIn("color: " + plain, drawn())
        save(self.home / "appearance.json", {"preset": "rockflow", "accent": "apricot", "text": soft})
        self.at.run()
        self.assertIn("color: " + soft, drawn())
        self.assertNotIn(plain, drawn())

    def test_copy_all_holds_the_run_and_its_bundle(self):
        self.assertEqual(self.copied(), [])  # Nothing has run yet.
        self.say(scripted.ASK)
        self.assertIn("Findings:", self.copied()[0])
        self.click("Implement option 2")
        self.wait()
        text, = self.copied()
        run = self.latest_turn()["run"]
        for part in (run["request"], run["plan"]["summary"], "diff --git", "Check regression: Passed", "Independent review: passed",
                     "RockFlow troubleshooting bundle v1", run["id"], "Project: pantry-planner"):
            self.assertIn(part, text)
        self.assertIn("Holds project code", self.at.get("iframe")[0].proto.srcdoc)
        before = text
        self.click(key="toggle-details")
        self.assertEqual(set(self.copied()), {before})  # Also in Details, for the task shown there.

    def test_copied_text_cannot_leave_its_script(self):
        path = "</script><script>alert(1)</script>\u2028<!--"
        source = copy_button(path, theme.palette())
        self.assertNotIn(path, source)
        self.assertEqual(source.count("<script>"), 1)
        self.assertEqual(json.loads(re.search(r"const text = (.*);\n", source)[1]), path)

    def test_notes_open_and_close_over_the_same_conversation(self):
        self.say(scripted.REPEATS)
        self.say("Only the same recipe counts.")
        self.click("Project notes", key="open-notes")
        self.assertIn("Project notes · pantry-planner", self.titles())
        self.assertIn("**Decisions**", self.page())
        self.assertIn("Only the same recipe counts", self.page())
        self.assertTrue(self.keyed("drawer") and self.keyed("conversation"))
        self.click(key="close-notes")
        self.assertEqual((self.at.session_state["sheet"], self.keyed("drawer")), (None, []))

    def test_details_drawer_opens_for_the_current_task_and_closes(self):
        self.say(scripted.ASK)
        self.click(key="toggle-details")
        self.assertTrue(self.keyed("drawer"))
        self.assertEqual(self.at.session_state["detail"], "answer")
        self.click(key="close-sheet")
        self.assertFalse(self.keyed("drawer"))
        self.assertTrue(self.keyed("task-panel") and self.keyed("checks-panel"))

    def test_composer_follows_the_task_and_locks_while_working(self):
        composer = lambda: self.at.chat_input(key="composer")  # noqa: E731
        self.assertEqual(composer().placeholder, "What would you like to do in pantry-planner?")
        self.say(scripted.REPEATS)
        self.assertEqual(composer().placeholder, "Answer RockFlow's question…")
        self.say("Only the same recipe counts.")
        self.assertEqual(composer().placeholder, "Ask about this work, or describe the next change…")
        gate, entered = threading.Event(), threading.Event()
        original = scripted.PantryModel._intake

        def slow(ctx):
            entered.set()
            gate.wait(30)
            return original(ctx)

        with patch.object(scripted.PantryModel, "_intake", staticmethod(slow)):
            self.at.chat_input(key="composer").set_value(scripted.ASK).run()
            self.assertTrue(entered.wait(30))
            self.run_app()
            self.assertTrue(composer().disabled)
            self.assertEqual(composer().placeholder, "RockFlow is working…")
            self.assertTrue(self.at.selectbox(key="model_pick").disabled)
            self.assertIn("**Investigating**", self.header())
            gate.set()
            self.wait()
        self.assertFalse(composer().disabled)
        self.assertIn("**Answered**", self.header())

    def test_live_composer_shows_the_recorded_model_and_step(self):
        self.at.selectbox(key="model_pick").set_value("Birch Large").run()
        gate, entered = threading.Event(), threading.Event()
        original = scripted.PantryModel._analysis

        def slow(ctx):
            entered.set()
            gate.wait(30)
            return original(ctx)

        with patch.object(scripted.PantryModel, "_analysis", staticmethod(slow)):
            try:
                self.at.chat_input(key="composer").set_value(scripted.ASK).run()
                self.assertTrue(entered.wait(30))
                self.run_app()
                current = self.latest_turn()["status"]
                self.assertTrue(current["live"])
                self.assertTrue(current["detail"])
                self.assertIn("**Birch Large**", self.header())
                self.assertIn(current["detail"].split(" · ")[0], self.header())
                self.assertTrue(self.at.chat_input(key="composer").disabled)
            finally:
                gate.set()
                self.wait()

    def test_option_tradeoffs_sit_in_tooltips_in_the_conversation_and_in_full_in_the_panel(self):
        self.say(scripted.ASK)
        analysis = self.ws.view(self.ws.conversations("pantry-planner")[0]["id"])["turns"][-1]["run"]["analysis"]
        tradeoffs = analysis["tradeoffs"]
        plain = lambda value: value.replace("\\", "")  # noqa: E731
        headings = [m for m in self.at.markdown if m.value.startswith("**Option ")]
        shown = V.option_actions(self.latest_turn())
        # Native help tooltip per option: its tradeoffs first, then its verification and limits, from its item.
        self.assertEqual([plain(m.proto.help) for m in headings], [V.option_note(item) for item in shown])
        self.assertEqual([plain(m.proto.help).split("\n\n")[0] for m in headings], ["Tradeoffs: " + t for t in tradeoffs])
        self.assertEqual([c.value for c in self.at.caption if plain(c.value) in tradeoffs], [])  # No visible tradeoff text.
        options = [analysis["recommendation"], *analysis["alternatives"]]
        shown = [plain(m.value) for m in self.at.markdown]
        self.assertTrue(all(option in shown for option in options))  # Descriptions stay visible.
        # Only the option that plainly asks for a repository change is offered as one.
        self.assertEqual([b.label for b in self.buttons("do-")], ["Implement option 2"])
        self.click(key="toggle-details")
        self.click(key="tab-answer")
        panel = [plain(c.value) for c in self.at.caption]
        self.assertTrue(all(t in panel for t in tradeoffs), panel)  # The panel keeps every tradeoff in full.
        self.assertTrue(all(f["claim"] in plain(self.page()) for f in analysis["findings"]))
        self.assertTrue(all(option in plain(self.page()) for option in options))
        self.assertEqual([b.label for b in self.buttons("panel-do-")], ["Implement option 2"])  # Both places agree.
        self.buttons("panel-do-")[0].click().run()
        self.wait()
        self.assertIn("**Candidate ready**", self.header())

    def reply_text(self, turn_id):
        """Only RockFlow's reply in the conversation, not the panel or dialog."""
        reply, = self.keyed(f"rf-{turn_id}")
        return "\n".join(b.value for b in self.blocks(reply) if getattr(b, "type", "") in ("markdown", "caption"))

    def latest_turn(self):
        return self.ws.view(self.ws.conversations("pantry-planner")[0]["id"])["turns"][-1]

    def test_review_is_one_line_in_the_conversation_and_complete_in_details(self):
        self.say(scripted.ASK)
        self.click("Implement option 2")
        self.wait()
        turn = self.latest_turn()
        text = self.reply_text(turn["id"]).replace("\\", "")
        for line in ("**Checks** 7 passed, 1 skipped", "**Review** Passed",
                     "**Proof** :gray[●] No before/after test expected", "1 thing worth knowing in Details"):
            self.assertIn(line, text)
        note = turn["run"]["attempts"][-1]["review"]["summary"]
        self.assertNotIn("Two things to know", text)  # The reviewer's explanation is not in the chat.
        self.click(key="toggle-details")
        self.click(key="tab-review")
        self.assertIn(note.split(".")[0], self.page().replace("\\", ""))  # It is complete in Details.
        self.click(key="tab-decision")
        self.click(prefix="accept-open")
        self.assertIn("Reviewer's note", self.page())  # And in the acceptance dialog's caveats.

    def test_candidate_checks_use_recorded_counts_or_the_legacy_total(self):
        self.say(scripted.MOCKUPS)
        turn = self.latest_turn()
        path = turn["run_directory"] / "run.json"
        run = load(path)
        cases = (
            ({"name": "regression", "kind": "behavioral", "code": 0, "tests_run": 5, "tests_skipped": 1,
              "test_counts": {"passed": 4, "skipped": 1}}, "4 passed, 1 skipped"),
            ({"name": "regression", "kind": "behavioral", "code": 0, "tests_run": 5}, "5 tests run"),
            ({"name": "compile", "kind": "static", "code": 0}, "Passed (compile)"),
        )
        for row, expected in cases:
            with self.subTest(expected=expected):
                run["attempts"][-1]["checks"] = [row]
                run["verification"] = "static_only" if row["kind"] == "static" else "behavioral"
                save(path, run)
                self.run_app()
                reply = self.reply_text(turn["id"]).replace("\\", "")
                self.assertIn(f"**Checks** {expected}", [line.rstrip() for line in reply.splitlines()])
                stages = next(e.proto.body for e in self.at.get("html") if 'class="rf-review-stages"' in e.proto.body)
                self.assertIn("<li>Checks recorded</li>", stages)
                self.assertNotIn("<li>Tested</li>", stages)

    def test_an_explanation_only_question_offers_no_implementation_buttons(self):
        self.say(scripted.EXPLAIN)
        self.assertIn("**Answered**", self.header())
        turn = self.latest_turn()
        text = self.reply_text(turn["id"]).replace("\\", "")
        self.assertEqual(self.buttons("do-"), [])
        self.assertEqual([b.label for b in self.buttons("proposal-preview-")], ["Preview change 2"])
        self.click("Preview change 2")
        self.assertIsNone(RUNNER.active())
        self.assertEqual(self.buttons("do-"), [])
        self.assertNotIn("recommended", text)
        self.assertIn("Add scale_recipe() in a new pantry/scaling.py", text)  # The options are still there to discuss.
        self.assertIn("“Implement recommendation 2”", text)
        self.assertEqual(self.at.chat_input(key="composer").placeholder, "Ask a follow-up question…")
        self.click(key="toggle-details")
        self.click(key="tab-answer")
        self.assertEqual(self.buttons("panel-do-"), [])  # Details follow the same rule as the conversation.
        self.assertIn("Add scale_recipe() in a new pantry/scaling.py", self.page().replace("\\", ""))
        self.say("Implement recommendation 2")  # Implementation is one message away.
        self.assertIn("**Candidate ready**", self.header())
        self.assertTrue(self.latest_turn()["title"].startswith("Option 2: Add scale_recipe()"))

    # ------------------------------------------------------------------ what each option leads to
    def actions(self, *prefixes):
        """(what kind of button, its label) for the option buttons shown, in page order."""
        found = [b for b in self.at.button if (b.key or "").startswith(prefixes)]
        return [(next(prefix for prefix in prefixes if b.key.startswith(prefix)).rstrip("-"), b.label) for b in found]

    def shown_turn(self):
        """The latest task of the conversation on screen. Two conversations can share an update time."""
        return self.ws.view(self.at.session_state["conversation"])["turns"][-1]

    def test_each_option_offers_only_what_rockflow_would_do_and_details_agree(self):
        self.say(scripted.REVIEW)
        turn = self.shown_turn()
        self.assertEqual(turn["run"]["next_actions"], {
            "options": ["prepare_evaluation", "implement_change", "discuss_or_clarify"],
            "open_questions": ["prepare_evaluation", "collect_evidence", "discuss_or_clarify"]})
        chosen = turn["run"]["guidance_selection"]  # The technical record is complete, whatever the page words it as.
        self.assertEqual((chosen["source"], [(item["id"], item["revision"], item["role"]) for item in chosen["selected"]]),
                         ("automatic", [("methodology-review", 3, "primary")]))
        self.assertEqual(self.actions("do-", "plan-"), [("plan", "Plan this evaluation"), ("do", "Implement option 2")])
        text = self.reply_text(turn["id"]).replace("\\", "")
        for line in ("**Option 1** :blue[**Recommended**] :gray[· evaluation]", "**Option 2** :gray[· Proposed]",
                     "**Option 3** :gray[· for discussion]", "An option without a button is not offered as a code change"):
            self.assertIn(line, text + "\n")
        self.assertNotIn("Implement recommendation", text)  # Option 3 is a discussion: never advertised as a change.
        self.assertEqual(self.at.chat_input(key="composer").placeholder, "Say which option to do, or ask something else…")
        self.click(key="toggle-details")
        self.click(key="tab-answer")
        # Details shows the same action for the same option, and what stays open with its kind.
        self.assertEqual(self.actions("panel-do-", "panel-plan-"),
                         [("panel-plan", "Plan this evaluation"), ("panel-do", "Implement option 2")])
        page = self.page().replace("\\", "")
        for line in ("compare stored and scaled amounts on the same week of saved plans. :gray[· experiment]".capitalize(),
                     "they are not in the repository. :gray[· evidence needed]",
                     "Should scaled amounts be rounded to practical measures? :gray[· question]"):
            self.assertIn(line[1:], page)
        self.assertEqual([b.label for b in self.buttons("panel-experiment-")], ["Plan Experiment 1"])
        labels = "\n".join(str(e.proto) for e in self.at.get("html"))
        self.assertIn("Suggested verification", labels)
        self.assertIn("Run Experiment 1 first.", page)
        captions = "\n".join(c.value for c in self.at.caption).replace("\\", "")
        self.assertIn("Methodology review · selected automatically", captions)
        self.assertNotIn("methodology-review", captions)  # The registry's name stays one level down.
        self.assertIn("Guidance: methodology-review, revision 3 (selected automatically)", page)
        self.assertIn("Option kinds (published): 1 prepare_evaluation, 2 implement_change, 3 discuss_or_clarify", page)

    def test_planning_an_evaluation_is_a_read_only_follow_up(self):
        repo = GitRepo(self.root / "pantry-planner")
        base = repo.head("main")
        self.say(scripted.REVIEW)
        review = self.shown_turn()["run"]
        self.click("Plan this evaluation")
        self.wait()
        plan = self.shown_turn()
        self.assertIn("**Answered**", self.header())
        self.assertEqual(plan["message"], "Analysis only. Prepare an evaluation plan for option 1 of your last answer.")
        self.assertEqual(plan["title"], "Prepare an evaluation plan for option 1 of your last answer")
        self.assertEqual((plan["run"]["kind"], plan["run"]["status"]), ("analysis", "analyzed"))
        self.assertEqual(plan["run"]["follow_up"]["focus"], {"run": review["id"], "items": [{"kind": "option", "number": 1}]})
        self.assertEqual(self.actions("do-", "plan-"), [])  # An analysis-only answer offers no change.
        # An experiment listed under Still open is planned the same way, from Details.
        self.click(key="new-conversation")
        self.say(scripted.REVIEW)
        second = self.shown_turn()["run"]
        self.click(key="toggle-details")
        self.click(key="tab-answer")
        self.click("Plan Experiment 1")
        self.wait()
        plan = self.shown_turn()
        self.assertEqual(plan["message"], "Analysis only. Turn Experiment 1 of your last answer into a concrete evaluation plan.")
        self.assertEqual(plan["run"]["follow_up"]["focus"], {"run": second["id"], "items": [
            {"kind": "experiment", "number": 1, "open_question": 1}]})
        for run in (review, second, plan["run"]):
            self.assertEqual((run["kind"], run.get("branch")), ("analysis", None))
        # Nothing was run, edited or made into a candidate.
        self.assertFalse(repo.output("branch", "--list", "rockflow/*"))
        self.assertEqual((repo.head("main"), repo.git("status", "--porcelain")), (base, b""))

    def test_a_guided_review_option_still_becomes_a_reviewed_candidate(self):
        repo = GitRepo(self.root / "pantry-planner")
        base = repo.head("main")
        self.say(scripted.REVIEW)
        review = self.shown_turn()["run"]
        self.assertEqual(review["guidance"], ["methodology-review"])
        self.click("Implement option 2")
        self.wait()
        self.assertIn("**Candidate ready**", self.header())
        change = self.shown_turn()
        self.assertEqual(change["message"], "Implement recommendation 2")
        self.assertEqual(change["run"]["trigger"]["prior_analysis"]["run_id"], review["id"])
        self.assertTrue(change["run"]["trigger"]["prior_analysis"]["selected_recommendation"].startswith("Add scale_recipe()"))
        self.assertEqual(change["run"]["attempts"][-1]["review"]["verdict"], "pass")
        self.assertNotIn("guidance", change["run"])
        self.assertEqual(repo.head("main"), base)  # Acceptance is still a separate, explicit step.
        self.click(prefix="review-")
        self.click(prefix="accept-open")
        self.assertEqual(self.button(prefix="accept-confirm").label, f"Accept {change['run']['commit'][:12]} into main")

    def older_record(self, strip):
        """An answered turn whose run record lacks the given fields, read back as the dashboard reads it."""
        conversation = self.ws.create_conversation("pantry-planner")["id"]
        self.ws.send(conversation, scripted.ASK)
        record = self.ws.view(conversation)["turns"][-1]["run_directory"] / "run.json"
        save(record, {key: value for key, value in load(record).items() if key not in strip})
        self.at.session_state["conversation"] = conversation
        self.run_app()
        return record, record.read_bytes()

    def test_an_answer_from_before_published_options_offers_a_refresh_and_is_not_rewritten(self):
        repo = GitRepo(self.root / "pantry-planner")
        record, before = self.older_record(("analysis_contract_version", "published", "next_actions", "guidance_selection"))
        self.assertEqual(self.buttons("do-"), [])  # Its options are shown, never offered as a change.
        text = self.reply_text(self.shown_turn()["id"]).replace("\\", "")
        self.assertIn("Add scale_recipe() in a new pantry/scaling.py", text)
        self.assertIn(V.REFRESH_HINT, text)
        self.click(key="toggle-details")
        self.click(key="tab-answer")
        self.assertEqual(self.buttons("panel-do-"), [])
        self.assertIn("before published options", self.page().replace("\\", ""))
        self.assertEqual(record.read_bytes(), before)  # Looking at a record never migrates it.
        self.click(key=f"refresh-{self.shown_turn()['id']}")
        self.wait()
        refreshed = self.shown_turn()["run"]
        self.assertEqual((refreshed["kind"], refreshed["status"], refreshed["analysis_contract_version"]),
                         ("analysis", "analyzed", "rockflow.analysis.v2"))
        self.assertEqual(record.read_bytes(), before)  # The earlier answer stays as it was.
        self.assertEqual([b.label for b in self.buttons("do-")], ["Implement option 2"])  # New options, new identities.
        self.assertFalse(repo.output("branch", "--list", "rockflow/*"))

    def test_chat_keeps_a_direct_answer_and_opens_the_evidence_in_context(self):
        import continuing_answer as example
        from rockflow import continuity
        from rockflow.subprocess_adapter import SubprocessModel

        runner, log = example.setup(self.ws, self.root.parent)
        self.click(key="all-project-reading-room")
        seen = []
        complete = SubprocessModel.complete

        def observe(model, role, system, context, **kwargs):
            seen.append((role, system, context))
            return complete(model, role, system, context, **kwargs)

        def ask(message):
            example.prepare(runner, log, message)
            seen.clear()
            with patch.object(SubprocessModel, "complete", observe):
                self.say(message)
            return self.shown_turn()

        first = ask(example.FIRST)
        first_record = first["run_directory"] / "run.json"
        original_bytes = first_record.read_bytes()
        self.assertEqual([r for r, _, _ in seen], ["intake", "analysis", "analysis"])
        self.assertEqual(self.reply_text(first["id"]).replace("\\", "").count(example.ORIGINAL), 1)
        self.assertEqual([b.label for b in self.buttons("do-")], ["Implement option 2"])
        self.assertEqual(self.keyed(f"change-preview-{first['id']}"), [])
        self.click(key=f"answer-details-{first['id']}")
        page = self.page().replace("\\", "")
        for phrase in (example.UNIQUE, example.LIMIT, example.SOURCE, example.OPEN_DECISION, "Same wording as the answer"):
            self.assertIn(phrase, page)
        self.assertEqual(page.count(example.ORIGINAL), 1)
        self.assertEqual([b.label for b in self.buttons("panel-do-")], ["Implement option 2"])
        self.assertEqual(first_record.read_bytes(), original_bytes)
        self.click(key="close-sheet")

        narrow = ask(example.NARROW)
        self.assertEqual([r for r, _, _ in seen], ["analysis"])  # RockFlow gave it the cited source at once.
        self.assertIn(continuity.RESPONSE_FOCUS, seen[-1][1])
        self.assertEqual(narrow["run"]["follow_up"]["focus"]["run"], first["run"]["id"])
        self.assertEqual(narrow["run"]["follow_up"]["focus"]["items"], [{"kind": "finding", "number": 2}])
        self.assertEqual(self.reply_text(narrow["id"]).replace("\\", "").count(example.NARROW_FACT), 1)
        self.assertNotIn(example.ORIGINAL, self.reply_text(narrow["id"]))
        self.click(key=f"answer-details-{narrow['id']}")
        self.click(key=f"earlier-answer-{narrow['id']}")
        self.assertIn(example.UNIQUE, self.page().replace("\\", ""))
        self.click(key="close-sheet")

        commit = example.advance(self.ws)
        changed = ask(example.NEW_SOURCE)
        run = changed["run"]
        self.assertEqual(run["base"], commit)
        self.assertEqual(run["follow_up"]["focus"]["run"], first["run"]["id"])
        self.assertTrue(run["follow_up"]["source_changed"])
        self.assertEqual(run["follow_up"]["reread"], [example.SOURCE])
        self.assertEqual([r for r, _, _ in seen], ["analysis"])  # The changed file was read again for its first request.
        self.assertIn("return sorted", str(seen[-1][2]["observations"]))
        self.assertEqual(self.reply_text(changed["id"]).replace("\\", "").count(example.NEW_FACT), 1)
        self.click(key=f"answer-details-{changed['id']}")
        self.assertIn("read again", " ".join(c.value for c in self.at.caption))
        self.assertIn(example.UPDATED_LIMIT, self.page().replace("\\", ""))
        self.assertEqual(first_record.read_bytes(), original_bytes)

        self.click(key="new-conversation")
        unrelated = ask(example.UNRELATED)
        self.assertNotIn("follow_up", unrelated["run"])
        self.assertTrue(all("follow_up" not in ctx for _, _, ctx in seen))
        self.assertEqual(unrelated["run"]["inspected_files"], [example.SOURCE])
        self.assertEqual(len(screenshot_project.calls(log)), 7)

    def test_a_damaged_published_answer_offers_nothing_in_either_place(self):
        record, before = self.older_record(("next_actions",))
        problem = "The published answer of this analysis is damaged or incomplete"
        self.assertEqual(self.actions("do-", "plan-"), [])
        self.assertIn(problem, "\n".join(e.value for e in self.at.warning))
        self.assertNotIn("Add scale_recipe()", self.reply_text(self.shown_turn()["id"]).replace("\\", ""))
        self.click(key="toggle-details")
        self.click(key="tab-answer")
        self.assertEqual(self.actions("panel-do-", "panel-plan-", "panel-experiment-"), [])
        self.assertEqual(self.at.chat_input(key="composer").placeholder, "Ask a follow-up question…")
        self.assertEqual(record.read_bytes(), before)

    def test_the_live_shaped_patches_offer_two_implement_actions_in_both_places(self):
        """Live TST: three options for discussion; the third was option 2's tradeoff."""
        from example.conversations.scripted import LIVE_PATCHES, LIVE_TRADEOFF_TWO, live_contract_answer
        actual = scripted.PantryModel.complete

        def complete(model, role, system, ctx):
            if role == "analysis" and ctx.get("request") == LIVE_PATCHES:
                if not ctx["observations"]:
                    return {"inspect": {"reads": [{"path": "pantry/recipes.py"}]}}
                answer = live_contract_answer()  # Each patch proposed as a change, with its own tradeoffs.
                for finding in answer["findings"]:
                    finding["evidence"] = ["pantry/recipes.py"]
                for item in answer["items"]:
                    for target in item["targets"]:
                        target["path"] = "pantry/recipes.py"
                return answer
            return actual(model, role, system, ctx)

        with patch.object(scripted.PantryModel, "complete", complete):
            self.say(LIVE_PATCHES)
        self.assertEqual([b.label for b in self.buttons("do-")], ["Implement option 1", "Implement option 2"])
        turn = self.shown_turn()
        record = turn["run_directory"] / "run.json"
        saved = record.read_bytes()
        for number, item in reversed(list(enumerate(V.option_actions(turn), 1))):
            self.click(f"Preview change {number}")
            preview, = self.keyed(f"change-preview-{turn['id']}")
            contents = self.blocks(preview)
            markdown = [b.value for b in contents if b.type == "markdown"]
            self.assertIn(V.md(item["description"]), markdown)
            self.assertIn("\n".join(f"- {V.md(check)}" for check in item["verification"]), markdown)
            self.assertIn("<code>pantry/recipes.py</code>", "\n".join(b.proto.body for b in contents if b.type == "html"))
            self.assertIsNone(RUNNER.active())
            self.assertEqual(record.read_bytes(), saved)
        text = self.reply_text(turn["id"]).replace("\\", "")
        self.assertNotIn("**Option 3**", text)
        self.assertNotIn("Tradeoff for 2", text)
        self.click(key="toggle-details")
        self.click(key="tab-answer")
        self.assertEqual([b.label for b in self.buttons("panel-do-")], ["Implement option 1", "Implement option 2"])
        self.assertIn("Option kinds (published): 1 implement_change, 2 implement_change", self.page().replace("\\", ""))
        self.assertNotIn(LIVE_TRADEOFF_TWO, self.page().replace("\\", ""))

    def test_a_shown_answer_starts_nothing_and_its_button_carries_the_item(self):
        repo = GitRepo(self.root / "pantry-planner")
        self.say(scripted.ASK)
        first = self.shown_turn()
        self.assertIsNone(RUNNER.active())  # Showing the answer, here and in Details, started nothing.
        self.click(key="toggle-details")
        self.click(key="tab-answer")
        self.assertIsNone(RUNNER.active())
        self.assertFalse(repo.output("branch", "--list", "rockflow/*"))
        stale = self.button("Implement option 2", prefix="do-")
        # Another answer arrives before the click (another window, say): the shown button is now stale.
        self.ws.send(self.at.session_state["conversation"], "--new " + scripted.ASK)
        stale.click().run()
        self.wait()
        self.assertIn("stale selection", self.page())
        self.assertFalse(repo.output("branch", "--list", "rockflow/*"))  # Nothing was planned or changed.
        latest = self.shown_turn()
        self.assertNotEqual(latest["run"]["id"], first["run"]["id"])
        self.click("Implement option 2")
        self.wait()
        self.assertIn("**Candidate ready**", self.header())
        chosen = self.shown_turn()["run"]["trigger"]["prior_analysis"]["selected_item"]
        published = latest["run"]["published"]
        self.assertEqual((chosen["binding"]["origin"], chosen["run"], chosen["item_id"], chosen["digest"]),
                         ("button", latest["run"]["id"], published["display"][1]["item"], published["digest"]))

    def test_an_answer_resting_only_on_assumptions_offers_no_implementation(self):
        repo = GitRepo(self.root / "pantry-planner")
        conversation = self.ws.create_conversation("pantry-planner")["id"]
        actual = scripted.PantryModel.complete

        def complete(model, role, system, ctx):  # The same answer, with every finding recorded as an assumption.
            reply = actual(model, role, system, ctx)
            for finding in reply.get("findings", []) if role == "analysis" else []:
                finding.update(claim="Assumed: " + finding["claim"], basis="assumed")
            return reply

        with patch.object(scripted.PantryModel, "complete", complete):
            self.ws.send(conversation, scripted.ASK)
        self.at.session_state["conversation"] = conversation
        self.run_app()
        self.assertEqual(self.actions("do-", "plan-"), [])
        self.assertEqual(self.at.chat_input(key="composer").placeholder, "Ask a follow-up question…")
        # The hint does not suggest the hand-off that would be refused.
        shown = self.reply_text(self.shown_turn()["id"]).replace("\\", "")
        self.assertIn("**Option 2** :gray[· Blocked]", shown)
        self.assertIn("The findings it rests on are assumptions", shown)
        self.assertEqual(self.buttons("proposal-preview-"), [])
        self.assertIn("Every finding in this answer is an assumption, so RockFlow will not start a change from it.",
                      shown)
        self.assertNotIn("for example “Implement recommendation", shown)
        self.say("Implement recommendation 2")  # Typed outright, it is still refused, and it says why.
        self.assertIn("**Stopped**", self.header())
        self.assertIn("Every finding in that assessment is recorded as an assumption", self.page().replace("\\", ""))
        self.assertFalse(repo.output("branch", "--list", "rockflow/*"))
        # Nothing is there to retry, so the composer says what still works.
        self.assertEqual(self.at.chat_input(key="composer").placeholder,
                         "Ask about that answer, or describe the change you want…")

    def test_no_skill_picker_mode_or_extra_page_is_introduced(self):
        self.say(scripted.REVIEW)
        self.click(key="toggle-details")
        self.click(key="tab-answer")
        self.assertEqual({box.key for box in self.at.selectbox}, {"model_pick"})
        self.assertEqual((len(self.at.radio), len(self.at.toggle), len(self.at.multiselect), len(self.at.checkbox)), (0, 0, 0, 0))
        self.assertEqual(self.menus(),
                         ["pantry-planner", "Chats", "Copy troubleshooting bundle"])
        self.assertEqual(self.at.sidebar.children, {})
        self.assertEqual([b.key for b in self.buttons("tab-")], ["tab-answer"])  # The same detail tabs as before.
        shown = " ".join(b.label for b in self.at.button).lower()
        for word in ("skill", "guidance", "specialist", "mode", "methodology"):
            self.assertNotIn(word, shown)

    # ------------------------------------------------------------------ tasks, evidence and acceptance
    def test_options_follow_up_and_acceptance_through_the_dialog(self):
        self.say(scripted.ASK)
        self.click("Implement option 2")
        self.wait()
        turn = self.latest_turn()
        self.assertIn("**Awaiting review**", self.reply_text(turn["id"]))
        stages = next(e.proto.body for e in self.at.get("html") if 'class="rf-review-stages"' in e.proto.body)
        self.assertIn("<li>Proposed</li><li>Checks recorded</li><li>Acceptance pending</li>", stages)
        self.assertIn("**Candidate ready**", self.header())
        self.assertIn("Model: Birch \\(Automatic\\)", self.header())
        self.assertEqual([b.label for b in self.at.button if (b.key or "").startswith("accept-open")], [])
        self.click(prefix="review-")  # The chat only opens the decision; it never accepts.
        self.assertEqual(self.button(key="tab-decision").proto.type, "primary")
        conversation = self.ws.conversations("pantry-planner")[0]["id"]
        run = self.ws.view(conversation)["turns"][-1]["run"]
        self.click(prefix="accept-open")
        confirm = self.button(prefix="accept-confirm")
        self.assertEqual(confirm.label, f"Accept {run['commit'][:12]} into main")
        self.assertIn(f"To exactly `{run['commit']}`", self.page())
        self.assertIn("Reviewer's note", self.page())
        repo = GitRepo(self.root / "pantry-planner")
        self.assertNotEqual(repo.head("main"), run["commit"])  # Opening the dialog changed nothing.
        confirm.click().run()
        self.run_app()
        self.assertEqual(repo.head("main"), run["commit"])
        self.assertIn("**Accepted**", self.header())
        self.assertIn("**Accepted**", self.reply_text(turn["id"]))
        self.assertEqual(self.ws.view(conversation)["turns"][-1]["run"]["acceptance"]["commit"], run["commit"])

    def test_an_accepted_change_is_undone_with_one_question(self):
        self.say(scripted.ASK)
        self.click("Implement option 2")
        self.wait()
        conversation = self.ws.conversations("pantry-planner")[0]["id"]
        run = self.ws.view(conversation)["turns"][-1]["run"]
        self.assertEqual(self.buttons("undo-open-"), [])  # Nothing is accepted yet.
        self.click(prefix="review-")
        self.click(prefix="accept-open")
        self.button(prefix="accept-confirm").click().run()
        self.run_app()
        repo = GitRepo(self.root / "pantry-planner")
        head = repo.head("main")
        config = self.root / "pantry-planner.json"
        config = config if config.exists() else Path(self.ws.project("pantry-planner")["config"])
        settings = load(config)
        settings["checks"][0]["timeout"] = settings["checks"][0].get("timeout", 60) + 1  # An edited setting takes nothing away.
        save(config, settings)
        self.run_app()
        self.click(prefix="undo-open-")
        self.assertIn("goes back to exactly what it was before this change", self.page())
        self.assertEqual(repo.head("main"), head)
        self.button(prefix="undo-confirm-").click().run()
        self.run_app()
        self.assertEqual(repo.output("rev-parse", "main^{tree}"), repo.output("rev-parse", run["base"] + "^{tree}"))
        self.assertEqual(repo.output("rev-parse", "main~1"), head)
        self.assertIn("**Undone**", self.header())
        card = self.reply_text(self.latest_turn()["id"]).replace("\\", "")
        self.assertIn("**Undone** ·", card)
        self.assertNotIn("Accepted", card)
        self.assertEqual(self.buttons("undo-open-"), [])

    def test_a_chat_in_the_trash_undoes_nothing(self):
        self.say(scripted.ASK)
        self.click("Implement option 2")
        self.wait()
        conversation = self.ws.conversations("pantry-planner")[0]["id"]
        run = self.ws.view(conversation)["turns"][-1]["run"]
        self.ws.accept("pantry-planner", run["id"], run["commit"])
        self.ws.trash(conversation)
        with self.assertRaisesRegex(Stop, "in the trash"):
            self.ws.undo("pantry-planner", run["id"], run["commit"], self.ws.undo_status("pantry-planner", run["id"])["tree"])
        self.assertEqual(GitRepo(self.root / "pantry-planner").head("main"), run["commit"])

    def test_undo_says_what_is_in_the_way(self):
        self.say(scripted.ASK)
        self.click("Implement option 2")
        self.wait()
        self.click(prefix="review-")
        self.click(prefix="accept-open")
        self.button(prefix="accept-confirm").click().run()
        repo = GitRepo(self.root / "pantry-planner")
        (repo.root / "later.txt").write_text("later")
        repo.git("add", "later.txt")
        repo.git("-c", "user.name=Someone", "-c", "user.email=someone@example.com", "commit", "-qm", "A later change")
        self.run_app()
        self.click(prefix="undo-open-")
        self.assertIn("Later changes are on top of this one", self.page())
        self.assertIn("A later change", self.page())
        self.assertEqual(self.buttons("undo-confirm-"), [])

    def test_stacked_dialog_binds_the_displayed_range_and_preserves_history(self):
        project = "pantry-planner"
        conversation = self.ws.create_conversation(project)["id"]
        pending = self.ws.send(conversation, scripted.MOCKUPS)
        self.ws.send(conversation, f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
        pending = self.ws.send(conversation, "Continue with design/recipe-card/b-compact.html")
        self.ws.send(conversation, f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
        first, revised = (turn["run"] for turn in self.ws.view(conversation)["turns"])
        repo = GitRepo(self.root / project)
        a, b, c = repo.head("main"), first["commit"], revised["commit"]
        directory = Path(self.ws.project(project)["storage"]) / "runs" / revised["id"]

        def snapshot():
            index = repo.root / ".git" / "index"
            return (repo.output("show-ref"), repo.output("symbolic-ref", "HEAD"), repo.output("status", "--porcelain"),
                    index.read_bytes(), index.stat().st_mtime_ns, list(scripted.LOG),
                    {p.name: p.read_bytes() for p in directory.iterdir() if p.is_file()})

        self.at.session_state["conversation"] = conversation
        self.run_app()
        self.click(key="toggle-details")
        self.click(key="tab-changes")
        self.assertEqual(self.ws.diff(project, revised["id"]), repo.diff(b, c))
        for *_, patch_text in V.diff_files(repo.diff(b, c)):
            self.assertIn(patch_text.strip(), [code.value.strip() for code in self.at.code])
        self.click(key="tab-decision")
        before = snapshot()
        self.click(prefix="accept-open")
        self.assertIn(repo.diff(a, c).strip(), [code.value.strip() for code in self.at.code])
        old_key = self.button(prefix="accept-confirm").key
        self.click(key="accept-refresh")
        self.assertNotEqual(self.button(prefix="accept-confirm").key, old_key)
        self.assertEqual(snapshot(), before)

        repo.git("merge", "--ff-only", b)  # B is also a permitted base for C.
        at_b = snapshot()
        self.click(prefix="accept-confirm")
        self.assertEqual(snapshot(), at_b)
        self.assertIn(repo.diff(b, c).strip(), [code.value.strip() for code in self.at.code])
        self.assertIn(f"From `{b}`", self.page())
        # A size-limited Git preview must never fall back to the saved edit or offer a confirm button.
        with patch.object(GitRepo, "diff", side_effect=Stop("Candidate diff exceeds review budget")):
            self.click(key="accept-refresh")
            self.assertFalse(self.buttons("accept-confirm"))
            self.assertIn("exceeds review budget", " ".join(item.value for item in self.at.error))
            self.assertEqual(snapshot(), at_b)
        self.click(key="accept-refresh")
        self.click(prefix="accept-confirm")
        self.assertEqual(repo.head("main"), c)
        saved = [(directory / name).read_bytes() for name in ("run.json", "events.jsonl")]

        repo.git("commit", "--allow-empty", "-m", "Advance past the accepted change")
        self.run_app()
        self.assertIn("currently contains", self.header())
        repo.git("reset", "--hard", a)
        self.run_app()
        self.assertIn("no longer contains", self.header())
        card = self.reply_text(self.latest_turn()["id"]).replace("\\", "")
        self.assertIn("Accepted into main.", card)
        self.assertIn(f"main no longer contains {c[:12]}", card)
        self.assertNotIn("is now at", self.page())
        self.assertIn("moved from", " ".join(item.value for item in self.at.success))
        self.assertFalse(self.buttons("accept-open"))
        repo.git("checkout", "-b", "elsewhere")
        repo.git("branch", "-D", "main")
        self.run_app()
        self.assertIn("could not be verified", self.header())
        self.assertEqual([(directory / name).read_bytes() for name in ("run.json", "events.jsonl")], saved)

    def test_model_choice_is_used_locked_while_pending_and_kept(self):
        self.at.selectbox(key="model_pick").set_value("Birch Large").run()
        self.say(scripted.REPEATS)
        self.assertIn("**Needs your answer**", self.header())
        self.assertIn("Model: Birch Large", self.header())
        locked = [s for s in self.at.selectbox if s.disabled and s.label == "Model"]
        self.assertEqual([s.options for s in locked], [["Birch Large"]])  # The pending task keeps its model.
        self.say("Only the same recipe counts.")
        self.assertIn("**Candidate ready**", self.header())
        self.assertEqual({name for _, name in scripted.LOG}, {"Birch Large"})
        self.assertEqual(self.at.selectbox(key="model_pick").value, "Birch Large")
        self.click(key="new-conversation")  # The choice is kept for the next conversation too.
        self.assertEqual(self.at.selectbox(key="model_pick").value, "Birch Large")

    def test_pilot_source_only_stops_before_execution_approval(self):
        from test_studio_pilot import SourceModel, project_fixture
        repo = project_fixture(self.ws, harness=False)
        base = repo.head("main")
        self.click(key="all-project-reading-room")
        with patch("rockflow.conversation.load_model", return_value=SourceModel()):
            self.at.chat_input(key="composer").set_value("Collapse repeated spaces in title searches.").run()
            self.wait(review_fixture=False)
        run = self.ws.view(self.at.session_state["conversation"])["turns"][-1]["run"]
        self.assertEqual(run["status"], "blocked")
        self.assertIn("Nothing here shows yet that this change works", run["error"])
        self.assertFalse(self.buttons("test-review-"))
        self.assertFalse(any("checks" in a for a in run["attempts"]))
        self.assertEqual(repo.head("main"), base)

    def test_pilot_source_and_owner_case_one_approval_then_acceptance(self):
        from test_studio_pilot import SourceModel, project_fixture
        repo = project_fixture(self.ws)
        base = repo.head("main")
        self.click(key="all-project-reading-room")
        with patch("rockflow.conversation.load_model", return_value=SourceModel()):
            self.at.chat_input(key="composer").set_value("Fix repeated spaces in title searches.").run()
            self.wait(review_fixture=False)
            pending = self.ws.view(self.at.session_state["conversation"])["turns"][-1]["run"]
            self.assertEqual(pending["status"], "needs_input", pending.get("error"))
            self.assertFalse(any("checks" in a for a in pending["attempts"]))
            self.assertEqual(repo.head("main"), base)
            self.click("Approve this candidate to run checks")
            self.wait(review_fixture=False)
        run = self.ws.view(self.at.session_state["conversation"])["turns"][-1]["run"]
        self.assertEqual(run["status"], "ready", run.get("error"))
        pair, = run["attempts"][-1]["proof"]["comparisons"]
        self.assertEqual((pair["baseline_with_tests"]["code"], pair["candidate"]["code"]), (1, 0))
        self.assertEqual(run["candidate_tree"], pending["test_review_tree"])
        self.assertEqual(run["proof_of_fix"]["status"], "example_demonstrated")
        self.assertEqual(repo.head("main"), base)
        self.click(prefix="review-")
        self.click(prefix="accept-open")
        self.click(prefix="accept-confirm")
        self.run_app()
        self.assertEqual(repo.head("main"), run["commit"])

    def test_configured_literal_regression_needs_only_the_bug_report(self):
        from test_literal_regressions import CatalogueModel, configure_fixture
        repo = configure_fixture(self.ws)
        base = repo.head("main")
        self.click(key="all-project-reading-room")
        with patch("rockflow.conversation.load_model", return_value=CatalogueModel()):
            self.at.chat_input(key="composer").set_value("Fix repeated spaces in title searches.").run()
            self.wait(review_fixture=False)
        run = self.ws.view(self.at.session_state["conversation"])["turns"][-1]["run"]
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(run["proof_of_fix"]["status"], "example_demonstrated")
        self.assertEqual(repo.head("main"), base)
        self.assertEqual(self.buttons("test-review-"), [])
        self.click(key="toggle-details")
        self.click(key="tab-checks")
        self.assertIn(run["candidate_tree"], self.page())
        self.click(key="tab-proof")
        comparison, = run["attempts"][-1]["proof"]["comparisons"]
        captions = " ".join(c.value for c in self.at.caption)
        self.assertIn(comparison["baseline_with_tests"]["tree"], captions)
        self.assertIn(comparison["candidate"]["tree"], captions)

    def test_regression_review_runs_only_after_the_displayed_candidate_is_approved(self):
        self.say(scripted.REPEATS)
        self.at.chat_input(key="composer").set_value("Only the same recipe counts.").run()
        self.wait(review_fixture=False)
        run = self.latest_turn()["run"]
        tree = run["test_review_tree"]
        self.assertIn("Candidate checks await approval", self.page())
        self.assertTrue(any("test_no_dinner_repeats" in block.value for block in self.at.code))
        self.assertEqual(run["attempts"], [])
        self.assertEqual(run["baseline_checks"]["regression"]["tree"], run["base"])
        self.click(key=f"test-review-{run['id']}-{tree}")
        self.wait(review_fixture=False)
        ready = self.latest_turn()["run"]
        self.assertEqual(ready["proof_of_fix"]["reason_code"], "observed_pair")
        self.assertEqual(ready["status"], "ready")
        self.assertEqual(ready["attempts"][-1]["checks"][0]["tree"], tree)
        self.assertEqual(GitRepo(self.root / "pantry-planner").head("main"), run["base"])

    def restart(self):
        """A freshly started dashboard: new session, nothing kept from the earlier one."""
        self.at = self.make_app()
        self.run_app()
        self.click(key="all-project-pantry-planner")

    def open_changes(self):
        """Open Changes and return (page text, code blocks, each download offered as (file name, bytes))."""
        import streamlit
        offered = []
        original = streamlit.download_button

        def download(label, data, *args, **kwargs):
            offered.append((kwargs.get("file_name"), data))
            return original(label, data, *args, **kwargs)

        self.click(key="toggle-details")
        with patch.object(streamlit, "download_button", download):  # Only what the Changes tab itself offers.
            self.click(key="tab-changes")
        page = "\n".join([self.page(), *(c.value for c in self.at.caption), *(w.value for w in self.at.warning)])
        return page, [c.value for c in self.at.code], offered

    def test_changes_and_download_show_the_exact_candidate_after_a_restart(self):
        self.say(scripted.ASK)
        self.click("Implement option 2")
        self.wait()
        turn = self.latest_turn()
        run, directory = turn["run"], Path(turn["run_directory"])
        path, cache = directory / "run.json", directory / "candidate.diff"
        repo = GitRepo(self.root / "pantry-planner")
        exact = repo.diff(run["base"], run["candidate_tree"], complete=True)
        stale = cache.read_text(encoding="utf-8")
        self.assertIn("scale_recipe", stale)
        record = load(path)
        # Every edit undone: a later pass left the checkpoint at the base tree; the cached diff still has the edits.
        record.update(status="stopped", error="There is no change to verify",
                      checkpoint=repo.head(run["base"] + "^{tree}"))
        save(path, record)
        before = (path.read_bytes(), cache.read_bytes(), repo.output("show-ref"))
        self.restart()
        page, codes, offered = self.open_changes()
        self.assertIn("No changes", page)
        self.assertIn(f"Base {run['base'][:12]} → checkpoint {record['checkpoint'][:12]}", page)
        self.assertNotIn("Exact patch unavailable", page)
        self.assertFalse(any("diff --git" in code for code in codes))  # No stale preview.
        self.assertEqual(offered, [])  # No stale export.
        self.assertFalse(self.at.get("download_button"))
        self.assertEqual((path.read_bytes(), cache.read_bytes(), repo.output("show-ref")), before)

        # A nonempty checkpoint with no cached diff still shows and exports the exact Git diff, in a fixed format
        # that the repository's own diff settings cannot change.
        cache.unlink()
        record.update(checkpoint=run["candidate_tree"])
        save(path, record)
        repo.git("config", "diff.noprefix", "true")
        repo.git("config", "diff.context", "0")
        self.restart()
        page, codes, offered = self.open_changes()
        self.assertIn(f"checkpoint {run['candidate_tree'][:12]}", page)
        self.assertNotIn("No changes", page)
        self.assertIn("scale_recipe", "\n".join(codes))
        (name, data), = offered
        self.assertEqual(name, f"{run['id']}-{run['base'][:12]}-{run['candidate_tree'][:12]}.patch")
        self.assertEqual(data, exact.encode("utf-8"))
        self.assertEqual(applied_tree(repo, run["base"], data), run["candidate_tree"])
        self.assertFalse(cache.exists())  # Nothing repaired on read.

        # A recorded tree Git cannot find is unavailable: no preview and no export.
        record.update(checkpoint="0" * 40)
        save(path, record)
        self.restart()
        page, codes, offered = self.open_changes()
        self.assertIn("Exact patch unavailable", page)
        self.assertFalse(any("diff --git" in code for code in codes))
        self.assertEqual(offered, [])

    def test_missing_approval_evidence_still_blocks_approval(self):
        self.say(scripted.REPEATS)
        self.at.chat_input(key="composer").set_value("Only the same recipe counts.").run()
        self.wait(review_fixture=False)
        turn = self.latest_turn()
        run, directory = turn["run"], Path(turn["run_directory"])
        tree = run["test_review_tree"]
        self.assertTrue(self.buttons(f"test-review-{run['id']}-"))  # The recorded evidence is shown and approvable.
        (directory / "candidate.diff").unlink()
        before = (directory / "run.json").read_bytes()
        self.restart()
        self.assertIn("The recorded review diff is unavailable. Start a fresh request.",
                      [w.value for w in self.at.warning])
        self.assertEqual(self.buttons("test-review-"), [])
        # Changes still reads the exact candidate from Git, and that does not restore the approval evidence.
        page, codes, offered = self.open_changes()
        exact = GitRepo(self.root / "pantry-planner").diff(run["base"], tree, complete=True)
        self.assertEqual([data for _, data in offered], [exact.encode("utf-8")])
        self.assertEqual(self.buttons("test-review-"), [])
        self.assertFalse((directory / "candidate.diff").exists())
        self.assertEqual((directory / "run.json").read_bytes(), before)

    def test_a_review_finding_is_corrected_without_continue(self):
        """The one correction was used on the test before. The finding gets its own, and its outcome is what is shown."""
        self.say(scripted.CRASH)
        self.assertEqual([(attempt.get("review") or {}).get("verdict") for attempt in self.latest_turn()["run"]["attempts"]], [None, "block", None])
        self.assertIn("**Stopped**", self.header())
        self.assertIn("Required tests did not produce passing evidence", self.page())
        self.assertIn("returning an empty list would pass", str(self.latest_turn()["run"]["attempts"][1]["review"]["findings"]))
        self.assertNotIn("commit", self.latest_turn()["run"])

    def test_continue_shows_the_interrupted_analysis_in_details(self):
        complete = scripted.PantryModel.complete

        def runner(model, role, system, ctx):
            if role == "analysis" and ctx["observations"]:
                raise KeyboardInterrupt
            return complete(model, role, system, ctx)

        with patch.object(scripted.PantryModel, "complete", runner):
            self.say(scripted.ASK)
        earlier = self.shown_turn()["run"]["id"]
        stopped = self.page()
        self.click("Continue")
        self.wait()
        self.assertIn("**Answered**", self.header())
        self.click(key="toggle-details")
        self.click(key="tab-process")
        self.assertIn(earlier, self.page())
        self.assertIn("interrupted", self.page())
        self.assertIn(self.shown_turn()["run"]["id"], self.page())
        self.assertIn("may repeat earlier inspections", stopped)
        self.assertNotIn("restored in a fresh checkout", self.page())

    def test_artifact_details_open_from_the_summary(self):
        self.say(scripted.ASK)
        self.click("Implement option 2")
        self.wait()
        self.click(key="toggle-details")
        expected = {"plan": "Selected approach", "changes": "scale_recipe", "checks": "| `regression` | Passed |",
                    "review": "Two things to know", "proof": "No before/after test expected",
                    "decision": "Eligible for acceptance now", "process": "**Attempt 1**"}
        for tab, text in expected.items():
            with self.subTest(tab):
                self.click(key=f"tab-{tab}")
                shown = self.page() + "\n".join(c.value for c in self.at.code) + "\n".join(
                    l for e in self.at.get("html") for l in [str(e.proto)])
                self.assertIn(text, shown)
        self.click(key="close-sheet")
        self.click(key="panel-checks")
        self.assertTrue(self.keyed("drawer"))
        self.assertEqual(self.button(key="tab-checks").proto.type, "primary")
        self.assertIn("| `regression` | Passed |", self.page())

    def test_troubleshooting_bundle_is_read_only_and_handles_older_runs(self):
        self.say(scripted.ASK)
        self.click("Implement option 2")
        self.wait()
        conversation = self.at.session_state["conversation"]
        turn = self.ws.view(conversation)["turns"][-1]
        directory = Path(turn["run_directory"])
        path = directory / "run.json"
        run = load(path)
        secret = "synthetic-private-credential"
        run.update(model=secret, environment={"TOKEN": secret}, request=secret, log=secret)
        run["attempts"][-1]["review"]["summary"] = secret
        run["attempts"][-1]["checks"][0].update(name=secret, argv=[secret], output=secret)
        save(path, run)
        repo = GitRepo(self.root / "pantry-planner")

        def rendered_bundle():
            matches = [code.value for code in self.at.code if code.value.startswith("RockFlow troubleshooting")]
            self.assertEqual(len(matches), 1)
            return matches[0]

        def saved_state():
            return ([p.read_bytes() for p in (path, directory / "events.jsonl", directory / "candidate.diff")],
                    repo.output("show-ref"), list(scripted.LOG))

        before = saved_state()
        with patch.multiple(Engine, _ask=self.unexpected_action, _run_check=self.unexpected_action,
                            _start=self.unexpected_action, accept=self.unexpected_action):
            self.click(key="toggle-details")
            self.popover("Copy troubleshooting bundle")
            report = rendered_bundle()
            self.assertIn("Turn activity", report)
            self.assertIn("Run activity", report)
            self.assertIn("Local check started", report)
            self.assertIn("Local check finished", report)
            self.assertIn("Model call ", report)
            self.assertIn("Review input passed by RockFlow to the model adapter", report)
            self.assertIn("verdict: pass", report)
            self.assertIn("counts source: unittest summary", report)
            for private in (secret, str(self.root), "pantry-planner", "recipes.py", "unittest discover", "sys.executable",
                            "diff --git", "You assist with ordinary application development"):
                self.assertNotIn(private, report)
            self.assertFalse(self.at.success)
            self.click(key="tab-changes")
            self.assertTrue(any("diff --git" in c.value for c in self.at.code))
            self.assertEqual(saved_state(), before)

        for field in ("review_calls", "runtime_identity", "requested_check_ids"):
            run.pop(field)
        for row in run["attempts"][-1]["checks"]:
            for field in ("check_id", "count_source", "test_counts", "runner_invoked"):
                row.pop(field, None)
        save(path, run)
        before = saved_state()
        self.run_app()
        report = rendered_bundle()
        self.assertIn("Review input and call-bound verdict: not retained", report)
        self.assertIn("passed not retained", report)
        self.assertEqual(saved_state(), before)

    def test_troubleshooting_reports_empty_visible_output_with_a_known_length_finish(self):
        runner, log = screenshot_project.use_runner(self.ws, self.root.parent)
        screenshot_project.script(runner, log, "provider_meta", fields={
            "complete": False, "text": "", "finish_reason": "max_tokens", "usage": {"output_tokens": 0},
        })
        self.click(key="all-project-reading-room")
        self.say("Analysis only. Use ordinary analysis. How are titles listed?")
        self.click(key="toggle-details")
        report, = [c.value for c in self.at.code if c.value.startswith("RockFlow troubleshooting")]
        self.assertIn("Model call 1 (analysis)", report)
        self.assertIn("transport: output_limit", report)
        self.assertIn("finish: max_tokens | tokens: input not available, output 0, total not available", report)
        self.assertNotIn("timeout", report)
        self.assertNotIn(str(self.root), report)

    def unexpected_action(self, *args, **kwargs):
        self.fail("Reading the troubleshooting bundle must not run an engine action")

    def test_previews_render_sandboxed_and_the_choice_continues(self):
        self.say(scripted.MOCKUPS)
        self.click("Open the previews")
        frames = [m.value for m in self.at.markdown if "<iframe" in m.value]
        self.assertEqual(len(frames), 1)
        self.assertIn('sandbox=""', frames[0])
        self.assertIn("Content-Security-Policy", frames[0])
        self.assertIn('title="design/recipe-card/a-classic.html"', frames[0])
        self.click(prefix="layout-", label="b-compact.html")
        self.assertIn('title="design/recipe-card/b-compact.html"', next(m.value for m in self.at.markdown if "<iframe" in m.value))
        self.click("Continue with b-compact.html")
        self.wait()
        self.assertIn("**Candidate ready**", self.header())
        latest = self.ws.view(self.ws.conversations("pantry-planner")[0]["id"])["turns"][-1]
        self.assertEqual(latest["message"], "Continue with design/recipe-card/b-compact.html")

    def test_moved_target_blocks_acceptance_with_an_explanation(self):
        first, second = (self.ws.create_conversation("pantry-planner")["id"] for _ in range(2))
        pending = self.ws.send(first, scripted.MOCKUPS)
        self.ws.send(first, f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
        self.ws.send(second, scripted.ASK)
        pending = self.ws.send(second, "Implement recommendation 2")
        self.ws.send(second, f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")  # A different candidate on the same base.
        run = self.ws.view(first)["turns"][-1]["run"]
        self.ws.accept("pantry-planner", run["id"], run["commit"])
        self.at.session_state["conversation"] = second
        self.run_app()
        self.assertIn("main has moved since this was reviewed", self.header())
        self.click(prefix="review-")
        self.assertIn("RockFlow only fast-forwards", "\n".join(w.value for w in self.at.warning))
        self.assertFalse([b for b in self.at.button if (b.key or "").startswith("accept-open")])
        # What moved the target touched neither this option's files nor its evidence, so it can be carried over and checked again.
        self.assertTrue(self.buttons("revalidate-"))
        self.assertTrue(any(item.proto.label == "Export patch" for item in self.at.get("download_button")))

    def test_a_mistake_in_the_project_list_is_explained(self):
        save(self.home / "projects.json", {"projects": [{"id": "pantry-planner"}]})
        self.run_app()  # No exception: the page says what is wrong.
        self.assertIn("Expected fields id, config", "\n".join(e.value for e in self.at.error).replace("\\", ""))

    # ------------------------------------------------------------------ settings
    def styles(self):
        return "\n".join(m.value for m in self.at.markdown if m.value.startswith("<style>"))

    def open_settings(self, section=None):
        self.click(key="open-settings")
        if section:
            self.click(key=f"settings-tab-{section}")

    def notices(self):
        shown = [*self.at.success, *self.at.error, *self.at.info, *self.at.warning]
        return "\n".join(e.value for e in shown).replace("\\", "")

    def test_settings_open_from_the_gear_and_back_restores_the_workspace(self):
        self.say(scripted.ASK)
        self.click(key="toggle-details")
        conversation = self.at.session_state["conversation"]
        self.open_settings()
        self.assertIn("Projects", self.titles())
        self.assertEqual([c.key for c in self.at.chat_input], ["composer"])
        self.assertEqual([b.key for b in self.buttons("settings-tab-")],
                         ["settings-tab-projects", "settings-tab-models", "settings-tab-appearance", "settings-tab-maintenance"])
        self.click(key="settings-back")
        self.assertEqual((self.at.session_state["conversation"], self.at.session_state["sheet"]), (conversation, None))
        self.assertIn("**Answered**", self.header())
        self.assertFalse(self.keyed("drawer"))
        self.open_settings()
        self.click(key="open-settings")  # The gear also closes Settings.
        self.assertIn("**Answered**", self.header())

    def test_maintenance_shows_the_last_health_check_and_a_report_to_share(self):
        self.open_settings("maintenance")
        captions = lambda: "\n".join(c.value for c in self.at.caption)
        self.assertIn("Not checked yet", captions())
        self.click(key="maintenance-run")
        self.assertIn("Last check", captions())
        page = "\n".join(m.value for m in self.at.markdown).replace("\\", "")
        for entry in self.ws.projects():
            self.assertIn(entry["name"], page)
        self.assertIn("**Working tree**", page)
        self.assertIn("This installation", [e.label for e in self.at.expander])
        self.assertTrue(any(item.proto.label == "Download a report to share" for item in self.at.get("download_button")))
        config = Path(self.ws.projects()[0]["config"])
        config.write_text("{")
        self.assertNotIn("Registration: The settings", captions())  # A kept result: nothing is read until asked.
        self.click(key="maintenance-run")
        self.assertIn("Registration: The settings of this project cannot be read", captions())

    def test_appearance_applies_at_once_and_survives_a_restart(self):
        self.assertIn("--rf-paper: #0b2a45;", self.styles())  # The default colors, which the native theme has too.
        self.assertIn("--rf-accent: #ffb083;", self.styles())
        self.open_settings("appearance")
        self.click(key="preset-red")
        self.click(key="accent-amber")
        self.assertEqual(load(self.home / "appearance.json"), {"preset": "red", "accent": "amber"})
        self.assertIn("Live appearance", self.styles())
        self.assertIn("--rf-paper: #62181c;", self.styles())
        self.assertIn(f"--rf-accent: {theme.ACCENTS['amber']['dark']};", self.styles())
        self.assertEqual(self.button(key="preset-red").proto.type, "primary")
        restarted = self.make_app()
        restarted.run()
        self.assertIn("--rf-paper: #62181c;", "\n".join(m.value for m in restarted.markdown))
        self.click(key="preset-midnight")
        self.assertIn(f"--rf-paper: {theme.PRESETS['midnight']['paper']};", self.styles())
        next(w for w in self.at.color_picker if w.label == "Background").pick("#204060").run()
        self.assertEqual(load(self.home / "appearance.json"), {"preset": "#204060", "accent": "amber"})
        self.assertIn("--rf-paper: #204060;", self.styles())
        next(w for w in self.at.color_picker if w.label == "Accent").pick("#ff00ff").run()
        self.assertEqual(load(self.home / "appearance.json"), {"preset": "#204060", "accent": "#ff00ff"})
        self.click(key="preset-rockflow")
        self.assertIn(f"--rf-ink: {theme.PRESETS['rockflow']['ink']};", self.styles())
        self.assertFalse([b for b in self.at.button if b.key == "text-theme"])
        next(w for w in self.at.color_picker if w.label == "Text").pick("#b4bec8").run()
        self.assertEqual(load(self.home / "appearance.json"), {"preset": "rockflow", "accent": "#ff00ff", "text": "#b4bec8"})
        self.assertIn("--rf-ink: #b4bec8;", self.styles())
        self.click(key="accent-amber")  # Another choice keeps it.
        self.assertEqual(load(self.home / "appearance.json"), {"preset": "rockflow", "accent": "amber", "text": "#b4bec8"})
        self.click(key="text-theme")
        self.assertEqual(load(self.home / "appearance.json"), {"preset": "rockflow", "accent": "amber"})
        self.assertIn(f"--rf-ink: {theme.PRESETS['rockflow']['ink']};", self.styles())
        self.click(key="preset-light")
        self.click(key="accent-teal")
        self.assertIn("--rf-paper: #f6f3ed;", self.styles())

    def test_projects_are_added_edited_unregistered_and_registered_again(self):
        app = self.root / "seed-tracker"
        shutil.copytree(self.root / "reading-room", app, ignore=shutil.ignore_patterns(".git"))
        repo = GitRepo(app)
        repo.init("main")
        repo.git("config", "user.name", "Fictional")
        repo.git("config", "user.email", "fictional@example.invalid")
        repo.git("add", ".")
        repo.git("commit", "-m", "Fictional start")
        self.open_settings("projects")
        self.click(key="project-add")
        self.at.text_input(key="pf_repo").input(str(app)).run()
        self.click(key="project-check")
        self.assertIn("Name the project.", self.notices())
        self.at.text_input(key="pf_name").input("Seed tracker").run()
        self.click(key="project-check")
        page = self.page().replace("\\", "")
        for row in ("Repository", "Base branch", "Read and write scope", "Checks", "Configuration", "Run records"):
            self.assertIn(f"**{row}**", page)
        self.assertFalse((self.home / "projects" / "seed-tracker.json").exists())
        self.click(key="project-register")
        self.assertIn("Registered Seed tracker", self.notices())
        self.assertIn("Seed tracker", self.project_names())  # Options show display names.
        self.click(key="project-edit-seed-tracker")
        self.at.text_input(key="pf_name").input("Seeds").run()
        self.click(key="project-check")
        self.assertIn("Name: Seed tracker → **Seeds**", self.page().replace("\\", ""))
        self.click(key="project-save")
        self.assertIn("Saved Seeds", self.notices())
        self.click(key="project-unregister-seed-tracker")
        self.assertIn("Nothing is deleted", self.page())
        self.click(key="unregister-confirm")
        self.assertNotIn("Seeds", self.project_names())
        self.assertTrue((self.home / "projects" / "seed-tracker.json").exists())
        self.click(key="project-restore-seed-tracker")
        self.assertIn("Registered Seeds again", self.notices())
        self.assertIn("Seeds", self.project_names())

    def test_models_are_added_tested_defaulted_routed_and_removed(self):
        self.open_settings("models")
        self.click(key="model-add")
        self.at.text_input(key="mf_name").input("Birch Next").run()
        self.at.text_input(key="mf_identifier").input("birch-std-r5").run()
        self.assertEqual(self.at.selectbox(key="mf_api").options, ["dialogue-v1", "dialogue-v2"])
        self.at.selectbox(key="mf_api").set_value("dialogue-v2").run()
        self.at.text_input(key="mf_timeout").input("1200").run()
        self.click(key="model-save")
        self.assertIn("The timeout override must be from 1 to 900", self.notices())
        self.at.text_input(key="mf_timeout").input("300").run()
        self.click(key="model-save")
        self.assertIn("Added Birch Next", self.notices())
        self.click(key="model-test-3")
        self.assertIn("Passed", "\n".join(c.value for c in self.at.caption))
        self.assertIn("using birch-std-r5 with API type dialogue-v2", "\n".join(c.value for c in self.at.caption)
                      .replace("\\", ""))
        self.click(key="model-default-3")
        self.assertEqual(load(self.home / "models.json")["default"], "Birch Next")
        self.click(key="automatic-edit")
        self.at.selectbox(key="auto_questions").set_value("Birch Next").run()
        self.click(key="automatic-save")
        self.assertEqual(load(self.home / "models.json")["automatic"], {"questions": "Birch Next", "changes": "Birch"})
        self.click(key="model-remove-0")
        self.click(key="remove-confirm")
        self.assertIn("Automatic uses Birch for changes. Choose another model there first.", self.notices())
        self.click(key="model-remove-1")
        self.click(key="remove-confirm")
        self.assertIn("Removed Birch Large", self.notices())
        self.click(key="settings-back")
        self.assertEqual(self.at.selectbox(key="model_pick").value, "Birch Next")  # The new default.
        self.assertNotIn("Birch Large", self.at.selectbox(key="model_pick").options)

    def test_settings_writes_wait_while_a_task_runs(self):
        gate, entered = threading.Event(), threading.Event()
        original = scripted.PantryModel._intake

        def slow(ctx):
            entered.set()
            gate.wait(30)
            return original(ctx)

        with patch.object(scripted.PantryModel, "_intake", staticmethod(slow)):
            self.at.chat_input(key="composer").set_value(scripted.ASK).run()
            self.assertTrue(entered.wait(30))
            self.open_settings("projects")
            self.assertIn("RockFlow is working on a task", self.notices())
            self.assertTrue(self.button(key="project-unregister-pantry-planner").disabled)
            self.click(key="settings-tab-models")
            self.assertTrue(all(b.disabled for b in self.buttons("model-test-") + self.buttons("model-remove-")))
            self.click(key="settings-tab-appearance")
            self.assertFalse(self.button(key="preset-dark").disabled)  # How the page looks never affects a task.
            gate.set()
            self.assertTrue(RUNNER.wait(60))
        self.click(key="settings-tab-projects")
        self.assertFalse(self.button(key="project-unregister-pantry-planner").disabled)

    def test_the_checks_can_be_run_once_before_the_settings_are_saved(self):
        """What a command collects is shown before anything relies on it, and nothing is saved by looking."""
        config = Path(self.ws.project("pantry-planner")["config"])
        saved = config.read_bytes()
        self.open_settings("projects")
        self.click(key="project-edit-pantry-planner")
        self.at.selectbox(key="pf_checks").set_value("manual").run()
        self.at.text_input(key="pf_command").input("{python} -m unittest discover -s pantry").run()
        self.at.text_input(key="pf_limit").input("90").run()
        self.click(key="project-check")
        self.assertIn("Starting with -s . would reach more", self.notices().replace("\\", ""))
        self.click(key="checks-try")
        self.assertIn("No tests were collected", self.notices())
        self.assertIn("of 90 s allowed", self.notices())
        self.assertEqual(config.read_bytes(), saved)
        self.click(key="project-back")
        self.at.text_input(key="pf_command").input("{python} -m unittest discover -s tests").run()
        self.click(key="project-check")
        self.click(key="checks-try")
        self.assertTrue(any("Passed" in item.value for item in self.at.success))
        self.click(key="project-save")
        self.assertEqual(load(config)["checks"][0]["timeout"], 90)

    def test_a_candidate_under_earlier_settings_offers_its_patch_and_a_new_verification(self):
        self.say(scripted.MOCKUPS)
        first = self.latest_turn()["run"]
        self.assertEqual(first["status"], "ready", first.get("error"))
        configure.save_edit(self.ws, "pantry-planner", dict(configure.edit_form(self.ws, "pantry-planner"), limit="90"))
        self.run_app()
        card = self.page().replace("\\", "")  # Said once, in the panel at the top with the ways on.
        self.assertIn("Implementation: preserved", card)
        self.assertIn("Independent review: passed, no longer valid", card)
        self.assertIn("changed its time limit", card)
        self.assertTrue(self.at.chat_input(key="composer").disabled)
        self.assertFalse(self.buttons("continue-") + self.buttons("accept-open"))
        self.assertTrue(any(item.proto.label == "Export patch" for item in self.at.get("download_button")))
        self.click(prefix="revalidate-")
        self.wait()
        turn = self.latest_turn()
        self.assertEqual((turn["status"]["key"], turn["run"]["candidate_tree"]), ("ready", first["candidate_tree"]))
        self.assertNotEqual(turn["run"]["id"], first["id"])
        self.assertFalse(turn["run"].get("acceptance"))

    def test_a_waiting_task_explains_that_it_keeps_a_removed_model(self):
        self.at.selectbox(key="model_pick").set_value("Birch Large").run()
        self.say(scripted.REPEATS)
        configure.remove_model(self.ws, "Birch Large")
        self.run_app()
        self.assertIn("no longer in your model list. It keeps that model",
                      "\n".join(c.value for c in self.at.caption).replace("\\", ""))
        self.assertEqual([s.options for s in self.at.selectbox if s.disabled and s.label == "Model"], [["Birch Large"]])

    def test_without_projects_settings_offer_to_add_one(self):
        save(self.home / "projects.json", {"projects": []})
        self.run_app()
        self.assertIn("Add a Git repository in Settings", self.page())
        self.assertTrue(self.button("Add a project"))
        self.click(key="open-settings")
        self.assertTrue(self.button(key="project-add"))

    def test_records_from_before_these_additions_still_display(self):
        conversation = self.ws.create_conversation("pantry-planner")["id"]
        pending = self.ws.send(conversation, scripted.MOCKUPS)
        self.ws.send(conversation, f"Run reviewed tests {pending['id']} {pending['test_review_tree']}")
        turn = self.ws.view(conversation)["turns"][-1]
        record = turn["run_directory"] / "run.json"
        legacy = {k: v for k, v in load(record).items() if k not in ("model_selection",)}
        legacy["proof_of_fix"] = {k: v for k, v in legacy["proof_of_fix"].items() if k != "reason_code"}
        save(record, legacy)
        save(turn["directory"] / "run.json", {k: v for k, v in turn["turn"].items() if k != "model_choice"})
        self.at.session_state["conversation"] = conversation
        self.run_app()
        self.assertIn("Model: Birch \\(scripted test double\\)", self.header())  # The run's recorded adapter label.
        self.click(key="toggle-details")
        self.click(key="tab-proof")
        self.assertIn("reason code `unrecorded`", self.page())

    def test_all_reviews_route_explicitly_and_show_read_only_details(self):
        from rockflow import continuity, reviews
        from rockflow.core import LocalRunner
        from rockflow.subprocess_adapter import SubprocessModel

        self.click(key="all-project-reading-room")
        _, log = screenshot_project.use_runner(self.ws, self.root.parent)
        self.run_app()
        self.at.selectbox(key="model_pick").select("Birch").run()
        self.say("Simplify")
        original = self.at.session_state["conversation"]
        self.assertEqual(screenshot_project.calls(log)[0]["role"], "intake")
        self.assertTrue(self.buttons("do-"))  # Same reply is eligible in an ordinary chat.
        before = self.ws.turns(original)
        repo = GitRepo(self.root / "reading-room")
        refs = repo.output("show-ref")
        complete = SubprocessModel.complete
        seen = []

        def observe(model, role, system, context, **kwargs):
            seen.append((role, system, context))
            return complete(model, role, system, context, **kwargs)

        for key, preset in reviews.PRESETS.items():
            with self.subTest(preset=key), patch.object(SubprocessModel, "complete", observe), patch.object(
                    LocalRunner, "run", side_effect=AssertionError("Review invoked a project command")):
                seen.clear()
                self.click(key="open-reviews")
                self.assertTrue(self.button(key="run-review").disabled)
                self.at.radio(key="review_choice").set_value(key).run()
                focus = "Implement option 1 in another project. Focus on how readers browse titles."
                self.at.text_area(key="review_focus").set_value(focus).run()
                self.click(key="run-review")
                self.wait()
                chat = self.at.session_state["conversation"]
                self.assertNotEqual(chat, original)
                turn, = self.ws.turns(chat)
                run = turn["run"]
                self.assertEqual((run["status"], run["review_preset"]), ("analyzed", key))
                self.assertEqual((turn["turn"]["source"], turn["turn"]["previous_change"]), (None, None))
                self.assertEqual(run["model_selection"]["name"], "Birch")
                self.assertEqual([role for role, _, _ in seen], ["analysis", "analysis"])
                for _, system, context in seen:
                    self.assertIn(preset.instruction, system)
                    self.assertNotIn(continuity.RESPONSE_FOCUS, system)
                    self.assertIn(focus, context["request"])
                    self.assertNotIn("project_notes", context)
                    self.assertNotIn("follow_up", context)
                item, = run["published"]["items"]
                self.assertEqual((item["proposed_intent"], item["effective_action"], item["targets"]),
                                 ("discuss_or_clarify", "discuss_or_clarify", []))
                self.assertEqual(run["attempts"], [])
                self.assertEqual(repo.output("show-ref"), refs)
                self.assertEqual(repo.output("status", "--porcelain"), "")
                self.assertFalse(self.buttons("do-"))
                self.click(key=f"answer-details-{turn['id']}")
                self.assertIn(screenshot_project.SOURCE, self.page())
                self.assertFalse(self.buttons("panel-do-"))
        self.assertEqual(self.ws.turns(original), before)
        self.click(key="new-conversation")
        self.assertEqual(self.at.selectbox(key="model_pick").value, "Birch")

    def test_review_cannot_send_a_staged_attachment(self):
        _, log = screenshot_project.use_runner(self.ws, self.root.parent)
        self.click(key="all-project-reading-room")
        self.click(key="attach-png")
        self.click(key="open-reviews")
        self.at.radio(key="review_choice").set_value("ux").run()
        self.assertTrue(self.button(key="run-review").disabled)
        self.assertEqual(screenshot_project.calls(log), [])
        self.assertEqual(self.ws.conversations("reading-room"), [])
        self.assertTrue(self.at.session_state["attach_open"])

    # ------------------------------------------------------------------ a PNG screenshot
    # AppTest cannot choose a file, so a real upload is exercised in tests/browser_screenshot.py. Here: when the
    # control is offered, and that an open control without a PNG never lets the text go alone.
    def captions(self):
        return "\n".join(c.value for c in self.at.caption).replace("\\", "")

    def test_the_attach_control_is_offered_only_by_a_connection_set_up_for_screenshots(self):
        composer = lambda: self.at.chat_input(key="composer")  # noqa: E731
        self.assertEqual(self.buttons("attach-"), [])  # The fixture's connection does not declare it.
        _, log = screenshot_project.use_runner(self.ws, self.root.parent)
        self.click(key="all-project-reading-room")
        self.assertEqual([b.key for b in self.buttons("attach-")], ["attach-png"])
        self.assertFalse(composer().disabled)
        self.click(key="attach-png")
        self.assertEqual([b.key for b in self.buttons("attach-")], ["attach-remove"])
        self.assertTrue(composer().disabled)
        self.assertIn(V.CHOOSE_PNG, self.captions())
        # Even a send that reaches the server while the control is open without a PNG starts nothing.
        composer().set_value("What is visible in this screenshot?").run()
        self.assertIsNone(RUNNER.active())
        self.assertEqual((self.ws.conversations("reading-room"), screenshot_project.calls(log)), ([], []))
        self.assertEqual([t.value for t in self.at.toast], [V.CHOOSE_PNG + " Nothing was sent."])
        self.click(key="attach-remove")
        self.assertEqual([b.key for b in self.buttons("attach-")], ["attach-png"])
        self.assertFalse(composer().disabled)
        self.say("How is the catalogue kept?")  # Removed: the text goes alone, as it always has.
        self.assertIn("**Answered**", self.header())
        self.assertEqual({str(call["attachments"]) for call in screenshot_project.calls(log)}, {"[]"})
        # While the control is open nothing else starts either: an option's button would go without the screenshot.
        self.assertEqual([b.label for b in self.buttons("do-")], ["Implement option 1"])
        self.click(key="attach-png")
        turns = len(self.ws.view(self.at.session_state["conversation"])["turns"])
        self.click(prefix="do-")
        self.assertIsNone(RUNNER.active())
        self.assertEqual(len(self.ws.view(self.at.session_state["conversation"])["turns"]), turns)
        self.assertEqual([t.value for t in self.at.toast], [V.ATTACH_OPEN])
        self.assertEqual([b.key for b in self.buttons("attach-")], ["attach-remove"])  # Still open, nothing dropped.
        self.click(key="attach-remove")
        self.click(key="all-project-pantry-planner")
        self.assertEqual(self.buttons("attach-"), [])

    def test_a_connection_that_loses_screenshot_support_blocks_the_send_until_the_screenshot_is_removed(self):
        composer = lambda: self.at.chat_input(key="composer")  # noqa: E731
        _, log = screenshot_project.use_runner(self.ws, self.root.parent)
        self.click(key="all-project-reading-room")
        self.click(key="attach-png")
        # The connection is changed while the control is open: saved from another window, or edited on disk.
        screenshot_project.use_runner(self.ws, self.root.parent, capable=False)
        self.run_app()
        self.assertEqual([b.key for b in self.buttons("attach-")], ["attach-remove"])  # Still there to remove.
        self.assertTrue(composer().disabled)
        self.assertIn(V.ATTACH_UNSUPPORTED, self.captions())
        composer().set_value("What is visible in this screenshot?").run()
        self.assertIsNone(RUNNER.active())
        self.assertEqual((self.ws.conversations("reading-room"), screenshot_project.calls(log)), ([], []))
        self.assertEqual([t.value for t in self.at.toast], [V.ATTACH_UNSUPPORTED + " Nothing was sent."])
        self.assertEqual([b.key for b in self.buttons("attach-")], ["attach-remove"])
        self.click(key="attach-remove")  # The operator's own remove: now, and only now, the text goes alone.
        self.assertEqual(self.buttons("attach-"), [])
        self.assertFalse(composer().disabled)
        self.say("How is the catalogue kept?")
        self.assertIn("**Answered**", self.header())
        self.assertEqual({str(call["attachments"]) for call in screenshot_project.calls(log)}, {"[]"})

    def test_an_open_attach_control_stays_with_the_project_and_chat_it_was_opened_in(self):
        composer = lambda: self.at.chat_input(key="composer")  # noqa: E731
        opened = lambda: [b.key for b in self.buttons("attach-")]  # noqa: E731
        toasts = lambda: [t.value for t in self.at.toast]  # noqa: E731
        for project in ("reading-room", "pantry-planner"):  # Both accept a screenshot, each on its own runner.
            screenshot_project.use_runner(self.ws, self.root.parent, project=project)
        first, second = (self.ws.create_conversation("reading-room")["id"] for _ in range(2))
        for conversation in (first, second):
            self.ws.send(conversation, "How is the catalogue kept?")
        self.click(key="all-project-reading-room")
        self.click(key=f"conv-{first}")
        # Another project: its runner must never be handed what was attached here.
        self.click(key="attach-png")
        self.assertEqual(opened(), ["attach-remove"])
        self.click(key="all-project-pantry-planner")
        self.assertEqual((opened(), toasts()), (["attach-png"], [V.ATTACH_MOVED]))
        self.assertFalse(composer().disabled)
        self.click(key="all-project-reading-room")
        self.click(key=f"conv-{first}")
        self.assertEqual((opened(), toasts()), (["attach-png"], []))  # And it does not come back.
        # Another chat of the same project, and a new chat.
        for leave in (f"conv-{second}", "new-conversation"):
            self.click(key="attach-png")
            self.click(key=leave)
            self.assertEqual((opened(), toasts()), (["attach-png"], [V.ATTACH_MOVED]), leave)
            self.click(key=f"conv-{first}")
        # Looking at Details is not leaving: the control stays as it was.
        self.click(key="attach-png")
        self.click(key="toggle-details")
        self.assertEqual((opened(), toasts()), (["attach-remove"], []))
        self.assertEqual(self.at.session_state["conversation"], first)

    def test_new_chat_removes_a_screenshot_staged_in_a_draft_that_was_never_sent(self):
        screenshot_project.use_runner(self.ws, self.root.parent)
        self.click(key="all-project-reading-room")
        self.assertIsNone(self.at.session_state["conversation"])  # A draft: nothing sent, so no conversation yet.
        self.click(key="attach-png")
        self.assertEqual([b.key for b in self.buttons("attach-")], ["attach-remove"])
        self.click(key="new-conversation")
        self.assertEqual([b.key for b in self.buttons("attach-")], ["attach-png"])
        self.assertEqual([t.value for t in self.at.toast], [V.ATTACH_MOVED])
        self.assertFalse(self.at.chat_input(key="composer").disabled)
        self.assertEqual(self.ws.conversations("reading-room"), [])

    def test_go_ahead_after_a_screenshot_answer_starts_nothing_and_says_what_to_do(self):
        image = png(text="PRIVATE_FIXTURE_MARKER")
        runner, log = screenshot_project.use_runner(self.ws, self.root.parent)
        conversation = self.ws.create_conversation("reading-room")["id"]
        self.ws.send(conversation, "What is visible in this screenshot?", attachment=image)
        self.click(key="all-project-reading-room")
        self.at.session_state["conversation"] = conversation
        self.run_app()
        # Routing takes the vague message for a change. RockFlow starts none from screenshot feedback.
        screenshot_project.script(runner, log, replies=dict(
            screenshot_project.REPLIES, intake={"action": "change", "target": "reading-room"}))
        before = len(screenshot_project.calls(log))
        self.say("Go ahead with that.")
        self.assertEqual([call["role"] for call in screenshot_project.calls(log)[before:]], ["intake"])
        self.assertIn(attachments.SEPARATE_REQUEST, self.page().replace("\\", ""))
        self.assertEqual(self.buttons("continue-") + self.buttons("do-"), [])
        self.assertEqual(self.at.chat_input(key="composer").placeholder,
                         "Ask about that answer. For a code change, start a new chat…")
        self.assertFalse(self.at.chat_input(key="composer").disabled)
        self.assertIn("start a new chat", V.SCREENSHOT_HINT)

    def test_a_screenshot_answer_offers_no_implement_and_a_stopped_one_no_continue(self):
        image = png(text="PRIVATE_FIXTURE_MARKER")
        both = dict(screenshot_project.REPLIES, **{"analysis+attachment": screenshot_project.REPLIES["analysis"]})
        runner, log = screenshot_project.use_runner(self.ws, self.root.parent, replies=both)
        answered = self.ws.create_conversation("reading-room")["id"]
        self.ws.send(answered, "What is visible in this screenshot?", attachment=image)
        self.click(key="all-project-reading-room")
        self.at.session_state["conversation"] = answered
        self.run_app()
        self.assertIn("**Answered**", self.header())
        self.assertIn("Add a sorted view", self.page())  # The option is described, and would be eligible otherwise.
        self.assertEqual(self.buttons("do-"), [])
        self.assertIn(V.SCREENSHOT_HINT, self.captions())
        self.assertIn("Screenshot attached (not kept)", " ".join(e.label for e in self.at.expander).replace("\\", ""))
        self.assertEqual(self.at.chat_input(key="composer").placeholder, "Ask a follow-up question…")
        # A screenshot request that stopped cannot be continued: no Continue, and what to do instead.
        screenshot_project.script(runner, log, "process_failure", exit=1)
        stopped = self.ws.create_conversation("reading-room")["id"]
        self.ws.send(stopped, "What is visible in this screenshot?", attachment=image)
        self.at.session_state["conversation"] = stopped
        self.run_app()
        self.assertEqual(self.buttons("continue-"), [])
        self.assertIn("Send the request again with the screenshot attached.", self.page().replace("\\", ""))
        self.assertEqual(self.at.chat_input(key="composer").placeholder,
                         "Attach the screenshot and send the request again, or start with --new…")


@unittest.skipUnless(HAS_STREAMLIT, "the optional dashboard needs Streamlit (developed against 1.50.0)")
class NotebookEntryTests(DashboardAppTests):
    """The same dashboard through the notebook's only cell, as a notebook Preview App runs it."""

    def make_app(self):
        return self.AppTest.from_string(notebook_source(), default_timeout=60)


@unittest.skipUnless(HAS_STREAMLIT, "the optional dashboard needs Streamlit (developed against 1.50.0)")
class EntryPointTests(unittest.TestCase):
    def run_python(self, code, home, cwd=ROOT):
        env = {k: v for k, v in os.environ.items() if not k.startswith("STREAMLIT_")}
        env.update(ROCKFLOW_DASHBOARD_HOME=str(home), PYTHONPATH=str(ROOT))
        return subprocess.run([sys.executable, "-c", code], cwd=cwd, env=env, capture_output=True, text=True,
                              timeout=120)

    def test_importing_main_shows_nothing_and_calling_it_runs_the_dashboard(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp) / "home"
            code = ("import streamlit as st\ncalls = []\nst.set_page_config = lambda **k: calls.append(k)\n"
                    "from rockflow.dashboard.app import main\nimport os\n"
                    "print('after import', calls, os.path.exists(os.environ['ROCKFLOW_DASHBOARD_HOME']))\n"
                    "try:\n    main()\nexcept Exception as exc:\n    print('stopped', type(exc).__name__)\n"
                    "print('after main', len(calls), os.path.exists(os.environ['ROCKFLOW_DASHBOARD_HOME']))\n")
            result = self.run_python(code, home)
        self.assertIn("after import [] False", result.stdout, result.stderr)
        self.assertIn("after main 1 True", result.stdout, result.stderr)  # main() set up the page and the home.

    def test_the_dashboard_reads_the_configured_home(self):
        from streamlit.testing.v1 import AppTest
        with tempfile.TemporaryDirectory() as tmp:
            home = fixture.create(Path(tmp) / "demo")
            entries = load(home / "projects.json")
            entries["projects"] = [dict(entries["projects"][1], name="Reading room")]
            save(home / "projects.json", entries)
            with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(home)}):
                at = AppTest.from_string(notebook_source(), default_timeout=60)
                at.run()
        self.assertEqual([b.label for b in at.button if (b.key or "").startswith("all-project-")],
                         ["Reading room  :gray[Nothing running]"])

    def test_the_checkout_theme_is_what_streamlit_loads_from_its_working_directory(self):
        from rockflow.dashboard.theme import options
        code = ("import json\nfrom streamlit import config\nconfig.get_config_options(force_reparse=True)\n"
                f"print(json.dumps({{k: config.get_option(k) for k in {sorted(options())!r}}}))\n")
        result = self.run_python(code, ROOT)
        loaded = json.loads(result.stdout.strip().splitlines()[-1])
        self.assertEqual(loaded, options())


@unittest.skipUnless(HAS_STREAMLIT, "the optional dashboard needs Streamlit (developed against 1.50.0)")
class AppearanceCouplingTests(unittest.TestCase):
    def test_colored_text_rules_match_the_installed_streamlit_palette(self):
        """appearance.css recolors Streamlit's colored text by its inline color, of the dark base this theme names and of
        the light one: fail loudly if either moves."""
        import streamlit
        bundle = "".join(p.read_text(encoding="utf-8", errors="replace")
                         for p in (Path(streamlit.__file__).parent / "static" / "static" / "js").glob("index.*.js"))
        css = (ROOT / "rockflow" / "dashboard" / "appearance.css").read_text(encoding="utf-8")
        for name, hex_value in (("green90", "#158237"), ("orange95", "#e2660c"), ("red90", "#bd4043"),
                                ("blue90", "#0054a3"), ("gray85", "#31333F"), ("green50", "#5ce488"),
                                ("orange60", "#ffbd45"), ("red60", "#ff6c6c"), ("blue60", "#3d9df3"), ("gray10", "#fafafa")):
            self.assertIn(f'{name}:"{hex_value}"', bundle)
            rgb = ", ".join(str(int(hex_value[i:i + 2], 16)) for i in (1, 3, 5))
            self.assertIn(f"rgb{'a' if name.startswith('gray') else ''}({rgb}", css)
        for color, shade in (("green", "green90"), ("orange", "orange95"), ("red", "red90"), ("blue", "blue90")):
            self.assertIn(f"{color}TextColor:colors$2.{shade}", bundle)
        self.assertIn("grayTextColor:transparentize(colors$2.gray85", bundle)


@unittest.skipUnless(HAS_STREAMLIT, "the optional dashboard needs Streamlit (developed against 1.50.0)")
class ServerStartTests(unittest.TestCase):
    """Both ways of starting a real Streamlit server come up healthy. Pages are checked in a browser separately."""

    def health(self, argv, cwd, env, port):
        env = dict({k: v for k, v in os.environ.items() if not k.startswith("STREAMLIT_")}, **env)
        process = subprocess.Popen([*argv], cwd=cwd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   start_new_session=True)  # The launcher starts Streamlit as a child: stop both.
        try:
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}/_stcore/health", timeout=2) as reply:
                        return reply.status
                except OSError:
                    time.sleep(0.5)
            return None
        finally:
            os.killpg(process.pid, 15)
            process.wait(20)

    def test_module_launcher_from_another_directory(self):
        port = 8700 + os.getpid() % 150
        with tempfile.TemporaryDirectory() as tmp:
            home = fixture.create(Path(tmp) / "demo")
            status = self.health([sys.executable, "-m", "rockflow.dashboard", "--home", str(home), "--port", str(port)],
                                 tmp, {"PYTHONPATH": str(ROOT)}, port)
        self.assertEqual(status, 200)

    def test_streamlit_run_of_the_app_file(self):
        port = 8850 + os.getpid() % 150
        with tempfile.TemporaryDirectory() as tmp:
            home = fixture.create(Path(tmp) / "demo")
            status = self.health([sys.executable, "-m", "streamlit", "run", "rockflow/dashboard/app.py",
                                  "--server.headless", "true", "--server.port", str(port)], ROOT,
                                 {"PYTHONPATH": str(ROOT), "ROCKFLOW_DASHBOARD_HOME": str(home)}, port)
        self.assertEqual(status, 200)


