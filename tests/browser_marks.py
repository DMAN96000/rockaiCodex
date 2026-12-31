"""The marks of the projects and the ring that turns while RockFlow works, in a real browser. Run separately with Streamlit,
Playwright and Chromium installed. Set ROCKFLOW_SCREENSHOTS to capture the fictional fixture."""
import os
from pathlib import Path
import shutil
import tempfile

from playwright.sync_api import expect, sync_playwright

from browser_accept import DashboardBrowserTestCase, choose_project
from example.dashboard import fixture, scripted
from rockflow.workspace import Workspace

# What the mark drawn before an element looks like, and how far its turn is.
MARK = """node => { const s = getComputedStyle(node, '::before'); const a = document.getAnimations().find(
  a => a.effect.target === node && a.effect.pseudoElement === '::before');
  return {name: s.animationName, play: s.animationPlayState, fill: s.backgroundColor, edge: s.borderTopColor, width: s.width,
          at: a ? a.currentTime : null}; }"""
ROOT = """name => { const p = document.body.appendChild(document.createElement('i')); p.style.color = `var(--rf-${name})`;
  const c = getComputedStyle(p).color; p.remove(); return c; }"""


class MarksTest(DashboardBrowserTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.ws = Workspace(fixture.create(self.root / "demo"))
        self.hold = self.root / "hold"
        self.url = self.start_dashboard(self.ws.home, Path(__file__).parent / "fixtures/dashboard_held_model.py",
                                        ROCKFLOW_TEST_HOLD=str(self.hold))

    def idle(self, page):
        page.wait_for_timeout(300)
        page.locator('[data-testid="stApp"][data-test-script-state="notRunning"]').wait_for()

    def capture(self, page, name):
        folder = os.environ.get("ROCKFLOW_SCREENSHOTS")
        if folder:
            Path(folder).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=Path(folder) / f"{name}.png")

    def work(self, page):
        choose_project(page, "pantry-planner")
        page.locator(".st-key-new-conversation button:visible").click()
        self.idle(page)
        self.hold.touch()
        box = page.locator(".st-key-composer textarea")
        box.fill(scripted.REPEATS)
        box.press("Enter")
        ring = page.locator(".st-key-mark-working-now")
        expect(ring).to_be_visible()
        return ring

    def row(self, page, project):
        return page.locator(f".st-key-all-project-{project} button")

    def test_the_ring_turns_through_refreshes_with_the_menu_open_and_stops_with_the_work(self):
        self.ws.send(self.ws.create_conversation("reading-room")["id"], "Look?")
        with sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
            page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
            page.set_default_timeout(20000)
            page.goto(self.url)
            ring = self.work(page)
            self.capture(page, "marks-page")
            step = page.locator(".rf-now")
            page.locator(".st-key-project-picker button:visible").first.click()
            working, done = self.row(page, "pantry-planner"), self.row(page, "reading-room")
            expect(working).to_contain_text("Working")
            expect(done).to_contain_text("Done")
            ok = page.evaluate(ROOT, "ok")
            self.assertEqual(done.evaluate(MARK)["fill"], ok)
            self.assertEqual(done.evaluate(MARK)["name"], "none")
            page.wait_for_timeout(500)
            self.capture(page, "marks-menu")
            # The page asks again every few seconds and the step's words change. Neither ring starts over, and the menu stays.
            seen, said = [], step.inner_text()
            for _ in range(8):
                seen.append([ring.evaluate(MARK), working.evaluate(MARK)])
                page.wait_for_timeout(700)
            self.assertNotEqual(step.inner_text(), said)
            for place in (0, 1):
                times = [marks[place]["at"] for marks in seen]
                self.assertEqual({(m[place]["name"], m[place]["play"]) for m in seen}, {("rf-turn", "running")})
                self.assertEqual(times, sorted(set(times)))
                self.assertGreater(times[-1] - times[0], 4000)
            expect(working).to_be_visible()
            # It asks its question: nothing turns any more, and the open menu says so in yellow.
            self.hold.unlink()
            expect(ring).to_have_count(0)
            expect(working).to_be_visible()
            expect(working).to_contain_text("Needs you")
            self.assertEqual(working.evaluate(MARK)["fill"], page.evaluate(ROOT, "attn"))
            self.assertFalse(page.evaluate("document.getAnimations().some(a => a.animationName === 'rf-turn')"))
            page.keyboard.press("Escape")
            page.locator(".st-key-home button:visible").click()
            chip = page.locator(".st-key-card-pantry-planner .rf-state")
            expect(chip).to_have_text("Needs you")
            self.assertEqual(chip.evaluate(MARK)["fill"], page.evaluate(ROOT, "attn"))
            self.idle(page)
            self.capture(page, "marks-board")
            browser.close()

    def test_the_ring_goes_on_when_the_first_record_of_a_message_arrives(self):
        """The panel gains a line above the ring then. A ring that is drawn anew for it visibly jumps back."""
        start = self.hold.with_name("start")
        with sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.set_default_timeout(20000)
            page.goto(self.url)
            start.touch()
            ring = self.work(page)
            for again in (False, True):
                if again:  # The next message of the same chat. Until its record exists, the panel shows the message before.
                    self.hold.unlink()
                    expect(ring).to_have_count(0)
                    self.idle(page)
                    start.touch()
                    self.hold.touch()
                    box = page.locator(".st-key-composer textarea")
                    box.fill("And now?")
                    box.press("Enter")
                    expect(ring).to_be_visible()
                expect(page.locator(".st-key-task-head")).to_have_count(0)
                page.wait_for_timeout(1000)
                ring.evaluate("node => { node.same = true; }")
                before = ring.evaluate(MARK)["at"]
                start.unlink()
                expect(page.locator(".st-key-task-head")).to_be_visible()
                self.assertTrue(ring.evaluate("node => node.same === true"), again)
                self.assertGreater(ring.evaluate(MARK)["at"], before)
            self.hold.unlink()
            expect(ring).to_have_count(0)
            browser.close()

    def test_the_ring_is_still_with_reduced_motion_and_when_rockflow_is_gone(self):
        with sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
            page = browser.new_page(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
            page.set_default_timeout(20000)
            page.goto(self.url)
            ring = self.work(page)
            mark = ring.evaluate(MARK)
            self.assertEqual((mark["name"], mark["width"]), ("none", "24px"))
            expect(page.locator(".rf-now")).to_be_visible()
            page.emulate_media(reduced_motion="no-preference")
            self.assertEqual(ring.evaluate(MARK)["play"], "running")
            self.server.terminate()
            page.locator('[data-testid="stApp"]:not([data-test-connection-state="CONNECTED"])').wait_for()
            self.assertEqual(ring.evaluate(MARK)["play"], "paused")
            before = ring.evaluate(MARK)["at"]
            page.wait_for_timeout(500)
            self.assertEqual(ring.evaluate(MARK)["at"], before)
            browser.close()
