"""The project board and a project's page in a real browser: unsent text, readable help in every kind of color choice,
sizes, focus and narrow windows. Run separately with Streamlit, Playwright and Chromium installed. Set
ROCKFLOW_SCREENSHOTS to capture the fictional fixture."""
import os
from pathlib import Path
import re
import shutil
import tempfile
import time

from playwright.sync_api import expect, sync_playwright

from browser_accept import DashboardBrowserTestCase, approve, choose_project
from example.dashboard import fixture, scripted
from rockflow.core import save
from rockflow.dashboard import theme
from rockflow.workspace import Workspace

# One light, one dark and two colored choices, with accents that differ from the default, and a softer text color.
COLORS = (("rockflow", "apricot"), ("light", "teal"), ("red", "amber"), ("sky", "navy"), ("rockflow", "apricot", "#b4bec8"))


def hex_of(color):
    return "#" + "".join(f"{int(part):02x}" for part in re.findall(r"\d+", color)[:3])


class BoardBrowserTest(DashboardBrowserTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.ws = Workspace(fixture.create(Path(temp.name) / "demo"))

    def finished_change(self):
        chat = self.ws.create_conversation("pantry-planner")["id"]
        self.ws.send(chat, scripted.REPEATS)
        self.ws.send(chat, "Only the same recipe counts.")
        approve(self.ws, chat)
        return self.ws.view(chat)["turns"][-1]["run"]

    def idle(self, page):
        page.wait_for_timeout(300)
        page.locator('[data-testid="stApp"][data-test-script-state="notRunning"]').wait_for()

    def capture(self, page, name):
        folder = os.environ.get("ROCKFLOW_SCREENSHOTS")
        if folder:
            Path(folder).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=Path(folder) / f"{name}.png", animations="disabled")

    def test_a_waiting_chat_is_moved_to_the_trash_and_restored(self):
        old = self.ws.create_conversation("pantry-planner")["id"]
        self.ws.send(old, scripted.REPEATS)  # It asks a question that nobody answers.
        time.sleep(1.1)
        newer = self.ws.create_conversation("pantry-planner")["id"]
        self.ws.send(newer, scripted.ASK)
        url = self.start_dashboard(self.ws.home)
        with sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
            for width, height in ((1440, 900), (420, 860)):
                with self.subTest(width=width):
                    page = browser.new_page(viewport={"width": width, "height": height})
                    page.goto(url)
                    page.wait_for_function("window.rockflowMenus")
                    page.locator(".st-key-open-pantry-planner button:visible").click()
                    page.locator(".st-key-topnav").get_by_role("button", name="Chats").click()
                    page.locator(f".st-key-conv-{newer} button:visible").click()
                    row = page.locator(".st-key-waiting-panel")
                    expect(row).to_be_visible()
                    self.idle(page)
                    self.capture(page, f"trash-waiting-{width}")
                    trash = row.get_by_role("button", name="Move to trash")
                    box = trash.bounding_box()
                    self.assertGreaterEqual(min(box["width"], box["height"]), 40)
                    self.assertLessEqual(box["x"] + box["width"], width)
                    trash.click()
                    expect(row).to_have_count(0)
                    self.idle(page)
                    page.locator(".st-key-topnav").get_by_role("button", name="Chats").click()
                    expect(page.locator(f".st-key-conv-{old}")).to_have_count(0)
                    page.get_by_text("Trash (1)").click()
                    restore = page.locator(f".st-key-restore-{old} button")
                    expect(restore).to_be_visible()
                    page.wait_for_timeout(400)
                    self.capture(page, f"trash-menu-{width}")
                    self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                    restore.click()
                    expect(row).to_be_visible()
                    page.close()
            browser.close()

    def test_unsent_text_stays_with_its_page_and_a_message_needs_a_project(self):
        url = self.start_dashboard(self.ws.home)
        with sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto(url)
            box = page.locator(".st-key-composer textarea")
            box.wait_for()
            page.wait_for_function("window.rockflowMenus")
            # Sent without a project: nothing starts, the page says why, and the text is still there.
            box.fill("How are the shelves kept?")
            box.press("Enter")
            expect(page.get_by_role("alert").filter(has_text="Choose the project")).to_be_visible()
            expect(box).to_have_value("How are the shelves kept?")
            self.assertEqual(self.ws.conversations("reading-room") + self.ws.conversations("pantry-planner"), [])
            # Each page keeps its own half-typed message.
            page.locator(".st-key-open-pantry-planner button:visible").click()
            expect(page.locator(".st-key-project-page")).to_be_visible()
            expect(box).to_have_value("")
            box.fill("half a thought")
            choose_project(page, "reading-room")
            expect(box).to_have_value("")
            box.fill("another half")
            page.locator(".st-key-other-project-pantry-planner button:visible").click()
            expect(box).to_have_value("half a thought")
            page.locator(".st-key-home button:visible").click()
            expect(page.locator(".st-key-board")).to_be_visible()
            expect(box).to_have_value("How are the shelves kept?")
            # With a project chosen it goes there, once, and the box is empty.
            page.locator(".st-key-board_pick").get_by_role("combobox").click()
            page.get_by_role("option", name="reading-room").click()
            self.idle(page)
            expect(box).to_have_value("How are the shelves kept?")
            box.press("Enter")
            expect(box).to_have_value("")
            chat = self.until(lambda: self.ws.conversations("reading-room"))[0]
            turns = self.until(lambda: self.ws.view(chat["id"])["turns"])
            self.assertEqual([turn["message"] for turn in turns], ["How are the shelves kept?"])
            self.assertEqual(self.ws.conversations("pantry-planner"), [])
            choose_project(page, "reading-room")
            expect(page.locator(".st-key-task-panel")).to_contain_text("How are the shelves kept?")
            expect(box).to_be_enabled(timeout=30000)
            expect(box).to_have_value("another half")
            browser.close()

    def until(self, found, seconds=30):
        for _ in range(seconds * 10):
            if found():
                return found()
            time.sleep(0.1)
        self.fail("it did not happen")

    def test_help_and_text_can_be_read_in_every_kind_of_color_choice(self):
        self.finished_change()
        url = self.start_dashboard(self.ws.home)
        with sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
            for preset, accent, *text in COLORS:
                with self.subTest(preset=preset, text=text):
                    save(self.ws.home / "appearance.json", dict(preset=preset, accent=accent, **({"text": text[0]} if text else {})))
                    page = browser.new_page(viewport={"width": 1440, "height": 900})
                    page.goto(url)
                    page.locator(".st-key-cards").wait_for()
                    self.idle(page)
                    self.capture(page, f"board-{preset}{'-text' * bool(text)}")
                    page.locator(".st-key-open-settings [data-testid=stTooltipHoverTarget]").first.hover()
                    self.readable(page, page.locator('[data-testid="stTooltipContent"] p').first, "Settings")
                    page.locator(".st-key-open-pantry-planner button:visible").click()
                    expect(page.locator(".st-key-task-panel")).to_contain_text("Candidate ready")
                    self.idle(page)
                    self.capture(page, f"project-{preset}{'-text' * bool(text)}")
                    for place in (".st-key-task-head p", ".st-key-task-panel h2", ".st-key-task-panel [data-testid=stCaptionContainer] p",
                                  ".st-key-panel-accept button p", ".st-key-task-panel .token.unchanged.line", ".rf-state",
                                  ".rf-checks strong", ".st-key-other-project-reading-room button p"):
                        self.readable(page, page.locator(place).first)
                    for place in (".rf-cost dt", ".rf-cost dd", ".st-key-use-panel .rf-line"):
                        self.readable(page, page.locator(place).first)
                    page.locator(".st-key-record-open button").click()
                    form = page.get_by_role("dialog")
                    self.idle(page)
                    self.capture(page, f"record-{preset}{'-text' * bool(text)}")
                    for node in (form.locator("[data-testid=stRadio] > label p").first, form.locator("[data-baseweb=radio] p").first, form.locator("[data-testid=stNumberInputContainer] input").first,
                                 form.locator("[data-testid=stNumberInputContainer] button svg").nth(1), form.locator("button", has_text="Save").locator("p")):
                        self.readable(page, node)
                    # An unfilled choice is drawn on the form's own color, and the filled one in the accent.
                    form.locator("[data-baseweb=radio]").nth(1).click()
                    page.wait_for_timeout(500)  # The choice fades over.
                    shown = theme.palette(preset, accent, *text)
                    dots = form.locator("[data-baseweb=radio] > div:first-child")
                    self.assertEqual([hex_of(dots.nth(at).evaluate("node => getComputedStyle(node).backgroundColor")) for at in (0, 1)],
                                     [shown[name].lower() for name in ("rule2", "accent")])
                    page.keyboard.press("Escape")
                    expect(form).to_have_count(0)
                    page.locator(".st-key-home button:visible").click()
                    for place in (".rf-facts dt", ".rf-facts dd", ".rf-facts dd.rf-basis", ".rf-came h3", ".rf-count", ".rf-came summary", ".rf-next", ".rf-tally"):
                        self.readable(page, page.locator(place).first)
                    page.close()
            browser.close()

    def readable(self, page, node, text=None):
        node.wait_for()
        if text:
            expect(node).to_have_text(text)
        page.wait_for_timeout(250)  # The help fades in.
        color, ground = node.evaluate("""node => {
            let at = node;
            while (at && /, 0\\)$|transparent/.test(getComputedStyle(at).backgroundColor)) at = at.parentElement;
            return [getComputedStyle(node).color, getComputedStyle(at || document.body).backgroundColor];
        }""")
        ratio = theme.contrast(hex_of(color), hex_of(ground))
        self.assertGreaterEqual(ratio, 4.5, f"{color} on {ground}: {node}")

    def test_controls_are_large_enough_focus_shows_and_nothing_runs_off_a_narrow_page(self):
        self.finished_change()
        url = self.start_dashboard(self.ws.home)
        with sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
            for width in (1440, 820, 390):
                page = browser.new_page(viewport={"width": width, "height": 900})
                page.goto(url)
                page.locator(".st-key-cards").wait_for()
                for name in ("board", "project"):
                    with self.subTest(width=width, page=name):
                        if name == "project":
                            page.locator(".st-key-open-pantry-planner button:visible").click()
                            expect(page.locator(".st-key-task-panel")).to_contain_text("Candidate ready")
                        self.idle(page)
                        self.capture(page, f"{name}-{width}")
                        small = page.evaluate("""() => [...document.querySelectorAll('.stApp button, .stApp [data-baseweb="select"]')]
                            .filter(node => node.getBoundingClientRect().width && !node.closest('[data-testid="stCode"], [data-testid="stHeader"]'))
                            .filter(node => node.getBoundingClientRect().height < 43.5)
                            .map(node => (node.textContent || node.title) + ' ' + node.getBoundingClientRect().height)""")
                        self.assertEqual(small, [])
                        off = page.evaluate("""width => [...document.querySelectorAll('.stApp button, .stApp h1, .stApp h2, .stApp iframe, .rf-state, .rf-came h3, .rf-came p, .rf-facts dd, .rf-cost dd')]
                            .map(node => [node, node.getBoundingClientRect()]).filter(([_, box]) => box.width)
                            .filter(([_, box]) => box.left < -1 || box.right > width + 1).map(([node]) => node.textContent)""", width)
                        self.assertEqual(off, [])
                        self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                        page.locator(".st-key-home button:visible").focus()
                        page.keyboard.press("Tab")  # A key press, so the page shows where the keyboard is.
                        ring = page.evaluate("""() => { const style = getComputedStyle(document.activeElement);
                            return [document.activeElement.tagName, style.outlineStyle, parseFloat(style.outlineWidth)]; }""")
                        self.assertEqual((ring[0], ring[1]), ("BUTTON", "solid"))
                        self.assertGreaterEqual(ring[2], 2)
                page.close()
            browser.close()


if __name__ == "__main__":
    import unittest
    unittest.main()
