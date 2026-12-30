"""RockFlow's own header request, end to end short of the browser: how it is read, what the registered probe shows on
this dashboard, which reports it stops, and what the dashboard says when no probe is registered.

Nothing here depends on whether the header has been changed already, so a candidate that changes it passes these tests.
tests/browser_release.py applies the change itself: it sends the request, accepts the candidate and watches the
installed dashboard restart into it.
"""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from rockflow import ui_requests
from rockflow.core import Check, load, save
from rockflow.workspace import RUNNER

ROOT = Path(__file__).resolve().parents[1]
UPDATE = ROOT / "example" / "self_update"
SAMPLE = (UPDATE / "request.txt").read_text(encoding="utf-8").strip()
# The rules are tested on a page written by hand, with a request that has every part: five controls to one row, two
# things kept and one kind removed. The dashboard's own header was once such a page.
REQUEST = ("Move All projects, Settings, History, Chats and New Chat onto the same row as the RockFlow title. Keep the chat "
           "title and the Run panel toggle. Remove the standalone project shortcuts, not the registered projects.")
PROBE = "tests/ui_probe_dashboard.py"
MOVED = ["all-projects", "settings", "history", "chats", "new-chat"]


def element(name, label, row, role="button", region=""):
    return dict(id=name, role=role, label=label, region=region, row=row)


def page(row):
    """A page as the probe reports it, with the five controls on this row. No Streamlit is needed to judge it."""
    controls = [element(name, label, row) for name, label in zip(MOVED, ("All projects", "Settings", "History", "Chats", "New Chat"))]
    title = element("rockflow-title", "RockFlow", 0, "title")
    rest = [element("chat-title", "Weekly plan questions", 1, "title"), element("run-panel-toggle", "Run panel", 1)]
    shortcuts = [element("shortcut-reading-room", "reading-room", 0, region="Project shortcuts")] if row else []
    return dict(fixture="tests/fixtures/dashboard_header.json", elements=[title] + shortcuts + controls + rest,
                actions={name: dict(before={"shown": "before"}, after={"shown": name}) for name in MOVED + ["run-panel-toggle"]})


class Verdict(unittest.TestCase):
    """The rules alone, on reports written by hand."""

    def setUp(self):
        self.original, self.candidate = page(1), page(0)
        self.requirement = dict(ui_requests.resolve(ui_requests.parse(REQUEST), self.original), probe="ui-probe")

    def verdict(self):
        reports = [ui_requests.read("ROCKFLOW_UI_PROBE " + json.dumps(report)) for report in (self.original, self.candidate)]
        self.assertNotIn("error", reports[1])
        status, reasons, unverified, _ = ui_requests.verify(self.requirement, *reports, True)
        return status, " ".join(reasons), unverified

    def find(self, name):
        return next(row for row in self.candidate["elements"] if row["id"] == name)

    def drop(self, name):
        self.candidate["elements"].remove(self.find(name))

    def test_the_request_is_resolved_part_by_part(self):
        requirement = self.requirement
        self.assertEqual((requirement["kind"], requirement["place"]["relation"]), ("arrange", "same row"))
        self.assertEqual([row["id"] for row in requirement["controls"]], MOVED)
        self.assertEqual([row["id"] for row in requirement["removed"]], ["shortcut-reading-room"])
        self.assertIn("run-panel-toggle", [row["id"] for row in requirement["kept"]])
        self.assertIn('go on the same row as', ui_requests.describe(requirement))

    def test_the_requested_header_is_verified(self):
        status, reason, unverified = self.verdict()
        self.assertEqual((status, unverified), (ui_requests.VERIFIED, []), reason)
        self.assertIn("All projects, Settings, History, Chats, New Chat: each is on the same row as the RockFlow title "
                      "on the candidate page, and 5 of them were not on the original.", reason)

    def test_each_part_alone_stops_the_candidate(self):
        def left_behind(self):
            self.find("history")["row"] = 1

        def another_result(self):
            self.candidate["actions"]["all-projects"]["after"] = {"shown": "nothing"}

        def toggle_broken(self):
            self.candidate["actions"]["run-panel-toggle"]["after"] = {"shown": "nothing"}

        def toggle_gone(self):
            self.drop("run-panel-toggle")
            del self.candidate["actions"]["run-panel-toggle"]

        def shortcut_left(self):
            self.candidate["elements"].append(copy.deepcopy(self.original["elements"][1]))

        for change, said in ((left_behind, 'History (button "history") is not on the same row as'),
                             (another_result, "All projects"), (toggle_broken, "Run panel"),
                             (toggle_gone, "is gone from the candidate page, and the request keeps it"),
                             (shortcut_left, "is still on the candidate page, and the request removes it")):
            with self.subTest(change=change.__name__):
                self.setUp()
                change(self)
                status, reason, _ = self.verdict()
                self.assertEqual(status, ui_requests.CONTRADICTED, reason)
                self.assertIn(said, reason)

    def test_something_the_request_does_not_mention_may_not_disappear(self):
        self.original["elements"].append(element("reviews", "Reviews", 2))
        status, reason, _ = self.verdict()
        self.assertEqual(status, ui_requests.CONTRADICTED)
        self.assertIn('Reviews (button "reviews") is gone from the candidate page, and the request does not say so', reason)

    def test_what_the_probe_does_not_show_stays_unverified(self):
        def no_row(self):
            del self.find("chats")["row"]

        def no_action(self):
            del self.candidate["actions"]["chats"]

        def no_effect(self):
            self.candidate["actions"]["chats"]["before"] = {"shown": "chats"}

        for change, part in ((no_row, "location"), (no_action, "action"), (no_effect, "action")):
            with self.subTest(change=change.__name__):
                self.setUp()
                change(self)
                status, reason, unverified = self.verdict()
                self.assertEqual((status, unverified), (ui_requests.UNVERIFIED, [part]), reason)

    def test_a_probe_without_rows_resolves_no_shared_row(self):
        for row in self.original["elements"]:
            del row["row"]
        requirement = ui_requests.resolve(ui_requests.parse(REQUEST), self.original)
        self.assertIn("it reports no row for", requirement["unresolved"])
        self.assertFalse(ui_requests.resolved(dict(requirement, probe="ui-probe")))

    def test_a_part_that_is_not_read_or_names_nothing_is_never_verified(self):
        """The page is the requested one in everything else. Each of these says something the candidate did not do."""
        for request in ("Hide the Settings button.", "The Run panel button should be removed.", "Move Run panel above Chats.",
                        "Remove everything except the Run panel toggle.", "Eliminate the standalone project shortcuts.",
                        "The standalone project shortcuts should go away.", "Take the project shortcuts off the header.",
                        "Show a search box.", "Make the header sticky.", "Keep the chat title in red.",
                        "Keep the chat title and hide Run panel.", "Remove the Settings icon.", "Keep the chat title but not Run panel.",
                        "The Run panel toggle is no longer needed.", "Because nobody uses Run panel, remove it.",
                        "It was blue, make it red.", "We were asked to remove the Run panel toggle."):
            with self.subTest(request=request):
                self.assert_unverified(REQUEST + " " + request, "is not a part of a request that RockFlow can check")
        self.assert_unverified(REQUEST + " Remove the weather panel.", '"remove the weather panel" names nothing')
        for tail in (", on the far right", ", to the left of it", ", in red"):
            with self.subTest(tail=tail):
                self.assert_unverified(REQUEST.replace("RockFlow title", "RockFlow title" + tail), "can check")
        for head in ("Hide Run panel and move Settings", "Rename History and move Settings"):
            with self.subTest(head=head):
                asked = ui_requests.resolve(ui_requests.parse(head + " onto the same row as the RockFlow title."), self.original)
                self.assertTrue("question" in asked or ui_requests.unchecked(asked), asked)

    def assert_unverified(self, request, said):
        self.requirement = dict(ui_requests.resolve(ui_requests.parse(request), self.original), probe="ui-probe")
        status, reason, unverified = self.verdict()
        self.assertEqual((status, unverified), (ui_requests.UNVERIFIED, ["control"]), reason)
        self.assertIn(said, reason)

    def test_ordinary_wordings_of_what_is_checked_anyway_are_read(self):
        for request in ("Leave the rest as is.", "Keep the rest unchanged.", "Keep all other controls unchanged.",
                        "Keep the other buttons where they are.", "Leave everything else as it is.", "Change nothing else.",
                        "Make sure Settings still works.", "Settings must still do the same.", "Thanks!", "No other changes.", "Add a test for it.",
                        "The chat title stays where it is.", "Do not remove the Run panel toggle.", "Preserve the chat title.",
                        "Do not remove anything else.", "Leave the chat title alone.", "Keep the chat title where it is now.",
                        "Clicking them must do the same as before.", "The Settings button is hard to find.",
                        "They were on one row last week."):
            with self.subTest(request=request):
                requirement = ui_requests.resolve(ui_requests.parse(REQUEST + " " + request), self.original)
                self.assertEqual(ui_requests.unchecked(requirement), "")
        for tail in (", and keep the Run panel toggle", " without removing anything else", " and remove the reading-room shortcut"):
            with self.subTest(tail=tail):
                requirement = ui_requests.resolve(ui_requests.parse(
                    REQUEST.replace("RockFlow title", "RockFlow title" + tail)), self.original)
                self.assertEqual(ui_requests.unchecked(requirement), "")
        self.assertEqual([row["id"] for row in requirement["removed"]], ["shortcut-reading-room"])

    def test_a_removal_with_nothing_should_be_removed_asks(self):
        for more in ("Nothing should be removed.", "Do not remove anything."):
            with self.subTest(more=more):
                found = ui_requests.resolve(ui_requests.parse(REQUEST + " " + more), self.original)
                self.assertIn("stay or go", found["question"])

    def test_one_named_shortcut_is_not_all_of_them(self):
        found = ui_requests.resolve(ui_requests.parse(
            "Move Settings onto the same row as the RockFlow title. Remove the reading-room project shortcut."), self.original)
        self.assertEqual([row["id"] for row in found["removed"]], ["shortcut-reading-room"])
        self.assertEqual(ui_requests.unchecked(found), "")

    def test_what_the_request_does_not_move_stays_where_it_is(self):
        for change in (lambda: self.find("run-panel-toggle").update(row=4),
                       lambda: self.candidate["elements"].append(self.candidate["elements"].pop(
                           self.candidate["elements"].index(self.find("chat-title"))))):
            self.setUp()
            change()
            status, reason, _ = self.verdict()
            self.assertEqual(status, ui_requests.CONTRADICTED, reason)
            self.assertIn("are placed differently to each other", reason)

    def test_a_kept_control_the_probe_did_not_operate_is_not_verified(self):
        for report in (self.original, self.candidate):
            del report["actions"]["run-panel-toggle"]
        status, reason, unverified = self.verdict()
        self.assertEqual((status, unverified), (ui_requests.UNVERIFIED, ["action"]), reason)
        self.assertIn("did not operate Run panel", reason)

    def test_the_title_moved_down_to_the_controls_is_not_the_requested_row(self):
        self.candidate = copy.deepcopy(self.original)
        self.candidate["elements"] = [row for row in self.candidate["elements"] if not row["region"]]
        self.find("rockflow-title")["row"] = 1
        status, reason, _ = self.verdict()
        self.assertEqual(status, ui_requests.CONTRADICTED, reason)
        self.assertIn("are placed differently to each other", reason)

    def test_a_removed_control_that_comes_back_under_another_label_is_not_gone(self):
        self.candidate["elements"].append(element("other-open-reading-room", "Open reading-room", 0))
        status, reason, _ = self.verdict()
        self.assertEqual(status, ui_requests.CONTRADICTED, reason)
        self.assertIn("is new on the candidate page, and the request does not ask for it", reason)

    def test_a_removal_that_names_two_controls_is_asked_about_unless_it_names_them_all(self):
        self.original["elements"] += [element("import-top", "Import", 1, region="Toolbar"),
                                      element("import-low", "Import", 2, region="Footer")]
        asked = ui_requests.resolve(ui_requests.parse(REQUEST + " Remove the Import button."), self.original)
        self.assertIn("The original page has 2", asked["question"])
        both = ui_requests.resolve(ui_requests.parse(REQUEST + " Remove the Import buttons."), self.original)
        self.assertEqual(len(both["removed"]), 3)

    def test_a_label_that_holds_and_is_one_control(self):
        self.original["elements"].append(element("save-close", "Save and close", 2))
        for request, controls in (("Move the Save and close button above the RockFlow title.", None),
                                  ("Move Save and close and Settings above the RockFlow title.", ["save-close", "settings"])):
            requirement = ui_requests.resolve(ui_requests.parse(request), self.original)
            self.assertEqual(controls or requirement["control"]["id"],
                             [row["id"] for row in requirement["controls"]] if controls else "save-close")

    def test_contradictory_wording_is_asked_about(self):
        asked = ui_requests.resolve(ui_requests.parse(REQUEST + " Remove the History button."), self.original)
        self.assertIn("stay or go", asked["question"])

    def test_one_control_keeps_the_single_move_rules(self):
        requirement = ui_requests.resolve(ui_requests.parse("Move the Chats button above the RockFlow title."), self.original)
        self.assertEqual(requirement["kind"], "move")


class Registration(unittest.TestCase):
    def test_the_example_registration_is_valid(self):
        check = Check.parse(load(UPDATE / "ui_probe_check.json"))
        self.assertTrue(check.ui_probe)
        self.assertLessEqual({PROBE, "tests/fixtures/dashboard_header.json"}, set(check.protected_paths))


class SampleChange(unittest.TestCase):
    def test_the_rehearsed_change_applies_to_this_dashboard_or_is_in_it(self):
        """A change to the page's own files can leave the sample behind. Its rehearsal is not part of the usual suite."""
        from example.self_update.model import edits
        for edit in edits((UPDATE / "header.patch").read_text(encoding="utf-8")):
            text = (ROOT / edit["path"]).read_text(encoding="utf-8")
            self.assertTrue(text.count(edit["old"]) == 1 or edit["new"] in text, edit["path"] + "\n" + edit["old"])


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "Streamlit is not installed")
class RegisteredProbe(unittest.TestCase):
    def test_it_observes_this_dashboard_whatever_row_its_controls_are_on(self):
        """The rows are the header change's to decide, so they are not pinned here. What each control does is."""
        done = subprocess.run([sys.executable, PROBE], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True)
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        report = ui_requests.read(done.stdout)
        if report.get("unavailable"):
            self.skipTest(report["error"])
        self.assertNotIn("error", report)
        rows = {row["id"]: row.get("row") for row in report["elements"]}
        controls = {"rockflow-title", "projects", "chats", "new-chat", "settings", "reviews", "model"}
        self.assertLessEqual(controls, set(rows))
        self.assertTrue(all(isinstance(row, int) for row in rows.values()), rows)
        offered = ["All projects", "pantry-planner Nothing running", "reading-room Nothing running", "Project notes"]
        self.assertEqual(report["actions"]["projects"], {
            "before": {"current": "pantry-planner", "offered": offered},
            "after": {"current": "reading-room", "offered": offered}})
        self.assertEqual(report["actions"]["rockflow-title"], {"before": {"board": False}, "after": {"board": True}})
        self.assertEqual(set(report["actions"]), controls)
        self.assertTrue(all(seen["before"] != seen["after"] for seen in report["actions"].values()))
        if rows["model"] == rows["rockflow-title"]:
            return  # With the sample change applied, its request has nothing left to move.
        asked = ui_requests.resolve(ui_requests.parse(SAMPLE), report)  # The rehearsal's request names what is here.
        self.assertEqual(([row["id"] for row in asked["controls"]], ui_requests.unchecked(asked)), (["model"], ""))


@unittest.skipUnless(importlib.util.find_spec("streamlit"), "Streamlit is not installed")
class NoProbe(unittest.TestCase):
    """The same request on the dashboard in a project without a UI probe, and a stop before planning."""

    def test_it_goes_on_to_a_plan_and_asks_for_no_configuration(self):
        from streamlit.testing.v1 import AppTest
        from example.dashboard import fixture, scripted
        from rockflow.workspace import Workspace
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        ws = Workspace(fixture.create(Path(temporary.name) / "demo"))
        scripted.LOG.clear()
        with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(ws.home)}), \
                patch.object(scripted.PantryModel, "_intake", staticmethod(lambda ctx: {"action": "change", "target": ctx["selected_name"]})):
            at = AppTest.from_file(str(ROOT / "rockflow/dashboard/app.py"), default_timeout=60).run()
            at.button(key="all-project-pantry-planner").click().run()  # The board is the first page.
            at.chat_input(key="composer").set_value(REQUEST).run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            self.assertEqual([e.value for e in at.exception], [])

            def shown():
                texts = [item.value for kind in ("markdown", "caption", "error", "warning", "info") for item in at.get(kind)]
                texts = [text for text in texts if "<style>" not in text]
                return " ".join(texts + [button.label for button in at.button] + [at.chat_input(key="composer").placeholder])

            text = shown()
            for word in ("registered UI check", "ui_probe", "Register a", "INTEGRATION.md"):
                self.assertNotIn(word, text)
            self.assertIn("plan", {role for role, _ in scripted.LOG})
            run = ws.view(at.session_state["conversation"])["turns"][-1]["run"]
            self.assertNotIn("blocker", run)

    def test_a_stop_before_planning_never_speaks_of_a_candidate(self):
        from streamlit.testing.v1 import AppTest
        from example.dashboard import fixture, scripted
        from rockflow.workspace import Workspace
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        ws = Workspace(fixture.create(Path(temporary.name) / "demo"))
        config = ws.project("pantry-planner")["config"]
        raw = load(config)
        raw["checks"][0]["argv"][0] = str(Path(temporary.name) / "missing" / "python3")
        save(config, raw)
        scripted.LOG.clear()
        with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(ws.home)}), \
                patch.object(scripted.PantryModel, "_intake", staticmethod(lambda ctx: {"action": "change", "target": ctx["selected_name"]})):
            at = AppTest.from_file(str(ROOT / "rockflow/dashboard/app.py"), default_timeout=60).run()
            at.button(key="all-project-pantry-planner").click().run()  # The board is the first page.
            at.chat_input(key="composer").set_value(REQUEST).run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            self.assertEqual([e.value for e in at.exception], [])

            def shown():
                texts = [item.value for kind in ("markdown", "caption", "error", "warning", "info") for item in at.get(kind)]
                texts = [text for text in texts if "<style>" not in text]
                return " ".join(texts + [button.label for button in at.button] + [at.chat_input(key="composer").placeholder])

            text = shown()
            self.assertIn("This request stopped before planning. Nothing was changed", text)
            for word in ("candidate", "Abandon", "before any model call"):
                self.assertNotIn(word, text)
            self.assertLessEqual({role for role, _ in scripted.LOG}, {"intake"})  # Never planned or implemented.
            run = ws.view(at.session_state["conversation"])["turns"][-1]["run"]
            self.assertEqual((run["blocker"]["code"], run["attempts"]), ("check_program_missing", []))
            next(b for b in at.button if (b.key or "").startswith("abandon-")).click().run()
            self.assertTrue(RUNNER.wait(60))
            at.run()
            text = shown()
            self.assertIn("You closed this request before anything was changed", text)
            for word in ("candidate", "bandon"):
                self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
