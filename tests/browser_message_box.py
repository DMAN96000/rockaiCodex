"""The message box in a real browser: one line until it is clicked, a large box to paste into while someone writes, and the
icons beside the gear. Run separately with Streamlit, Playwright and Chromium installed. Set ROCKFLOW_SCREENSHOTS to
capture the fictional fixture."""
import os
from pathlib import Path
import shutil
import tempfile

from playwright.sync_api import expect, sync_playwright

from browser_accept import DashboardBrowserTestCase, choose_project
from example.dashboard import fixture, scripted
from rockflow.workspace import Workspace

LONG = "\n".join(f"Line {number}: what the shelves should show, in a sentence long enough to run on." for number in range(1, 121))
SMALL, LARGE = 60, 280


class MessageBox(DashboardBrowserTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.ws = Workspace(fixture.create(self.root / "demo"))

    def pages(self, url):
        """A fresh page for each width, from a desk to a phone."""
        driver = sync_playwright().start()
        self.addCleanup(driver.stop)
        browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
        self.addCleanup(browser.close)
        for width, height in ((1440, 900), (820, 900), (390, 800)):
            page = browser.new_page(viewport={"width": width, "height": height})
            page.set_default_timeout(20000)
            page.goto(url)
            page.wait_for_function("window.rockflowMenus")
            yield width, page
            page.close()

    def capture(self, page, name):
        folder = os.environ.get("ROCKFLOW_SCREENSHOTS")
        if folder:
            Path(folder).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=Path(folder) / f"{name}.png", animations="disabled")

    def idle(self, page):
        page.wait_for_timeout(300)
        page.locator('[data-testid="stApp"][data-test-script-state="notRunning"]').wait_for()

    def height(self, page):
        page.wait_for_timeout(150)
        return page.locator('.st-key-composer [data-testid="stChatInput"]').bounding_box()["height"]

    def middle(self, node):
        box = node.bounding_box()
        return box["y"] + box["height"] / 2

    def test_a_click_opens_it_and_a_click_outside_closes_it_with_the_text(self):
        for width, page in self.pages(self.start_dashboard(self.ws.home)):
            choose_project(page, "pantry-planner")
            self.idle(page)
            box, below = page.locator(".st-key-composer textarea"), page.locator(".st-key-task-panel")
            self.assertLessEqual(self.height(page), SMALL)
            self.assertAlmostEqual(self.middle(box), self.middle(page.locator(".st-key-composer-row [data-baseweb=select]")), delta=8)
            at = below.bounding_box()["y"]
            self.capture(page, f"box-closed-{width}")
            box.click()
            self.assertGreaterEqual(self.height(page), LARGE)
            page.keyboard.insert_text(LONG)
            self.assertEqual(below.bounding_box()["y"], at)  # It opens over the page: nothing under it moves.
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
            self.capture(page, f"box-open-{width}")
            # Selecting text up to a point outside is not a click outside.
            place = box.bounding_box()
            page.mouse.move(place["x"] + 30, place["y"] + 30)
            page.mouse.down()
            page.mouse.move(place["x"] + 30, place["y"] + place["height"] + 60)
            page.mouse.up()
            self.assertGreaterEqual(self.height(page), LARGE)
            page.mouse.click(4, 780)  # The empty edge of the page.
            self.assertLessEqual(self.height(page), SMALL)
            expect(box).to_have_value(LONG)
            self.assertEqual(box.evaluate("node => node.scrollTop"), 0)  # It shows how the text begins.
            self.capture(page, f"box-kept-{width}")
            box.click()
            self.assertGreaterEqual(self.height(page), LARGE)
            page.keyboard.press("Escape")
            self.assertLessEqual(self.height(page), SMALL)
            expect(box).to_have_value(LONG)
            # Its own edge opens it, and a press on its edge or its idle send button does not close it.
            edge = page.locator('.st-key-composer [data-testid="stChatInput"]')
            for bottom in (False, True):
                place = edge.bounding_box()
                page.mouse.click(place["x"] + place["width"] / 3, place["y"] + (place["height"] - 5 if bottom else 5))
                self.assertGreaterEqual(self.height(page), LARGE)
                place = edge.bounding_box()
                page.mouse.click(place["x"] + place["width"] / 3, place["y"] + 4)
                page.keyboard.type("?")
                self.assertGreaterEqual(self.height(page), LARGE)
                self.assertIn("?", box.input_value())
                page.keyboard.press("Escape")
            box.fill("")
            place = edge.bounding_box()
            page.mouse.click(place["x"] + place["width"] - 24, place["y"] + place["height"] - 24)
            page.keyboard.press("Enter")  # Nothing is there to send.
            self.assertGreaterEqual(self.height(page), LARGE)
            self.assertGreaterEqual(edge.bounding_box()["width"], min(width - 60, 600))
            # Drawn anew by Streamlit, the box keeps its text and the keyboard.
            page.keyboard.insert_text(LONG)
            box.evaluate("node => { const copy = node.cloneNode(); node.replaceWith(copy); }")
            page.wait_for_timeout(300)
            expect(box).to_have_value(LONG)
            self.assertTrue(box.evaluate("node => document.activeElement === node"))
            self.assertGreaterEqual(self.height(page), LARGE)
            page.reload()
            page.wait_for_function("window.rockflowMenus")
            choose_project(page, "pantry-planner")
            self.idle(page)
            box.click()
            page.keyboard.insert_text(LONG)
            # A button pressed while it is open does its work at the first click.
            page.locator(".st-key-open-reviews button:visible").click()
            expect(page.locator(".st-key-drawer").get_by_role("heading", name="Reviews")).to_be_visible()
            self.assertLessEqual(self.height(page), SMALL)
            expect(box).to_have_value(LONG)

    def test_it_is_as_small_while_rockflow_works_and_a_question_shows_when_closed(self):
        hold = self.root / "hold"
        url = self.start_dashboard(self.ws.home, Path(__file__).parent / "fixtures/dashboard_held_model.py", ROCKFLOW_TEST_HOLD=str(hold))
        for width, page in self.pages(url):
            choose_project(page, "pantry-planner")
            page.locator(".st-key-new-conversation button:visible").click()
            self.idle(page)
            box = page.locator(".st-key-composer textarea")
            small = self.height(page)
            hold.touch()
            box.click()
            page.keyboard.insert_text(scripted.REPEATS)
            page.locator('.st-key-composer [data-testid="stChatInputSubmitButton"]').click()  # At the end of the open box.
            expect(box).to_have_attribute("placeholder", "RockFlow is working…")
            expect(box).to_have_value("")
            self.assertEqual(self.height(page), small)
            box.click(force=True)
            self.assertEqual(self.height(page), small)
            self.capture(page, f"box-working-{width}")
            hold.unlink()
            expect(box).to_have_attribute("placeholder", "Answer RockFlow's question…")
            self.idle(page)
            self.assertEqual(self.height(page), small)
            shown = page.locator('.st-key-composer [data-testid="stChatInput"]')
            self.assertIn("inset", shown.evaluate("node => getComputedStyle(node).boxShadow"))
            expect(page.locator(".st-key-decision")).to_be_visible()
            self.capture(page, f"box-question-{width}")

    def test_an_open_box_and_its_text_stay_while_the_page_is_drawn_again(self):
        hold = self.root / "hold"
        url = self.start_dashboard(self.ws.home, Path(__file__).parent / "fixtures/dashboard_held_model.py", ROCKFLOW_TEST_HOLD=str(hold))
        for width, page in self.pages(url):
            box = page.locator(".st-key-composer textarea")
            choose_project(page, "pantry-planner")
            page.locator(".st-key-new-conversation button:visible").click()
            self.idle(page)
            hold.touch()
            box.fill("How could I scale a recipe?")
            box.press("Enter")
            expect(box).to_have_attribute("placeholder", "RockFlow is working…")
            page.locator(".st-key-home button:visible").click()  # The board follows the task and draws itself again as it ends.
            page.locator(".st-key-board").wait_for()
            self.idle(page)
            box.click()
            page.keyboard.insert_text(LONG)
            page.wait_for_timeout(2500)
            hold.unlink()
            expect(page.locator(".st-key-card-pantry-planner")).not_to_contain_text("Working", timeout=20000)
            self.idle(page)
            self.assertGreaterEqual(self.height(page), LARGE)
            self.assertGreaterEqual(page.locator('.st-key-composer [data-testid="stChatInput"]').bounding_box()["width"], min(width - 60, 600))
            expect(box).to_have_value(LONG)
            page.keyboard.type("!")
            expect(box).to_have_value(LONG + "!")
            self.capture(page, f"box-board-{width}")

    def test_the_icons_beside_the_gear_have_a_name_a_tip_and_its_size(self):
        for width, page in self.pages(self.start_dashboard(self.ws.home)):
            bar = page.locator(".st-key-topnav")
            gear = bar.get_by_role("button", name="Settings")
            for name, key in (("Attach PNG", "attach-png"), ("Reviews", "open-reviews")):
                icon = bar.get_by_role("button", name=name)
                expect(icon).to_be_visible()
                expect(icon).to_be_disabled()  # On the main page, until a project is chosen.
                self.assertLessEqual(icon.bounding_box()["width"], gear.bounding_box()["width"] + 2)
                self.assertAlmostEqual(self.middle(icon), self.middle(gear), delta=3)
                if width < 640:
                    continue  # Streamlit shows no tip on a narrow page. The name is there for a screen reader.
                bar.locator(f".st-key-{key} [data-testid=stTooltipHoverTarget]:visible").first.hover()
                expect(page.locator('[data-testid="stTooltipContent"]')).to_contain_text(name)
                page.mouse.move(5, 700)
                expect(page.locator('[data-testid="stTooltipContent"]')).to_have_count(0)
            self.capture(page, f"box-icons-{width}")
            expect(page.get_by_role("button", name="Set up regression testing")).to_have_count(0)
