"""Mouse-drive three synthetic turns and an older saved answer in the local dashboard."""
import os
from pathlib import Path
import shutil
import tempfile

from playwright.sync_api import expect, sync_playwright

from browser_accept import DashboardBrowserTestCase, choose_project
import continuing_answer as example
from example.dashboard import fixture
from rockflow.workspace import Workspace


class ContinuingAnswerBrowserTest(DashboardBrowserTestCase):
    def test_answer_details_and_earlier_evidence_at_two_widths(self):
        # The pinned base can render the same records for a before/after capture.
        baseline = os.environ.get("ROCKFLOW_CONTINUITY_BEFORE") == "1"
        captures = os.environ.get("ROCKFLOW_CONTINUITY_CAPTURES")
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            ws = Workspace(fixture.create(root / "demo"))
            runner, log = example.setup(ws, root)
            legacy_chat = ws.create_conversation(example.PROJECT)["id"]
            example.prepare(runner, log, example.FIRST)
            ws.send(legacy_chat, example.FIRST)
            legacy_record, legacy_bytes = example.legacy(ws, legacy_chat)
            legacy_turn = ws.view(legacy_chat)["turns"][-1]["id"]
            url = self.start_dashboard(ws.home)

            with sync_playwright() as driver:
                browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
                for width in (640, 1440):
                    with self.subTest(width=width):
                        page = browser.new_page(viewport={"width": width, "height": 920})
                        page.set_default_timeout(10000)
                        page.goto(url)
                        choose_project(page, "reading-room")
                        panel = page.locator(".st-key-drawer")
                        idle = page.locator('[data-testid="stApp"][data-test-script-state="notRunning"]')

                        def capture(name):
                            if captures:
                                folder = Path(captures)
                                folder.mkdir(parents=True, exist_ok=True)
                                expect(idle).to_be_visible()
                                page.screenshot(path=folder / f"{width}-{name}.png", animations="disabled")

                        def details(summary):
                            card = page.locator('[class*="st-key-analysis-summary-"]').filter(has_text=summary)
                            if baseline:
                                page.locator(".st-key-toggle-details button").first.click()
                            else:
                                card.get_by_role("button", name="Details", exact=True).click()
                            expect(panel).to_be_visible()
                            expect(idle).to_be_visible()
                            return card

                        # A legacy reply is viewed from its existing bytes.
                        page.get_by_role("button", name="Chats").click()
                        page.locator(f".st-key-conv-{legacy_chat} button").click()
                        if not baseline:
                            # Until then the page still shows the newer chat, whose answer reads the same, or both for a moment.
                            page.locator(f".st-key-answer-details-{legacy_turn}").wait_for()
                            expect(page.locator('[class*="st-key-analysis-summary-"]').filter(has_text=example.ORIGINAL)).to_have_count(1)
                        details(example.ORIGINAL)
                        expect(panel.get_by_text(example.UNIQUE, exact=False)).to_be_visible()
                        expect(panel.get_by_role("button", name="Implement option 2")).to_have_count(0)
                        capture("saved-older")
                        self.assertEqual(legacy_record.read_bytes(), legacy_bytes)
                        panel.locator(".st-key-close-sheet button").click()
                        expect(panel).to_have_count(0)
                        page.locator(".st-key-new-conversation button").click()
                        expect(page.get_by_placeholder("What would you like to do in reading-room?")).to_be_visible()
                        expect(page.get_by_placeholder("Ask a follow-up question…")).to_have_count(0)
                        expect(idle).to_be_visible()

                        def send(case, summary):
                            example.prepare(runner, log, case)
                            expect(panel).to_have_count(0)
                            expect(idle).to_be_visible()
                            composer = page.locator(".st-key-composer textarea")
                            composer.fill(case)
                            page.locator('.st-key-composer [data-testid="stChatInputSubmitButton"]').click()
                            expect(page.get_by_text(summary, exact=True).first).to_be_visible(timeout=18000)
                            expect(idle).to_be_visible()

                        send(example.FIRST, example.ORIGINAL)
                        details(example.ORIGINAL)
                        expect(panel.get_by_text(example.OPEN_DECISION, exact=False)).to_be_visible()
                        expect(panel.get_by_role("button", name="Implement option 2")).to_be_visible()
                        expect(panel.get_by_text(example.LIMIT, exact=False).first).to_be_visible()
                        repeated = panel.inner_text().count(example.ORIGINAL)
                        if baseline:
                            self.assertGreater(repeated, 1)
                        else:
                            self.assertEqual(repeated, 0)
                        capture("first-answer")
                        panel.locator(".st-key-close-sheet button").click()

                        send(example.NARROW, example.NARROW_FACT)
                        details(example.NARROW_FACT)
                        expect(panel.get_by_text(example.SOURCE, exact=True).first).to_be_visible()
                        capture("narrow-follow-up")
                        if not baseline:
                            panel.get_by_role("button", name="Earlier answer details").click()
                            expect(panel.get_by_text(example.UNIQUE, exact=False)).to_be_visible()
                        panel.locator(".st-key-close-sheet button").click()

                        if width == 1440:
                            example.advance(ws)
                            send(example.NEW_SOURCE, example.NEW_FACT)
                            details(example.NEW_FACT)
                            expect(panel.get_by_text("read again", exact=False).first).to_be_visible()
                            capture("new-evidence")
                        self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                        page.close()
                browser.close()
