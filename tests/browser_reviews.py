"""Mouse-driven Reviews smoke on the real local Streamlit dashboard."""
from pathlib import Path
import json
import shutil
import tempfile

from playwright.sync_api import expect, sync_playwright

from browser_accept import DashboardBrowserTestCase, choose_project
from example.dashboard import fixture
from rockflow.git import GitRepo
from rockflow.workspace import Workspace
import screenshot_project
from synthetic_png import png


class ReviewsBrowserTest(DashboardBrowserTestCase):
    def test_mouse_review_at_wide_and_narrow_widths(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ws = Workspace(fixture.create(root / "demo"))
            _, log = screenshot_project.use_runner(ws, root)
            repo = GitRepo(root / "demo" / "reading-room")
            refs = repo.output("show-ref")
            url = self.start_dashboard(ws.home)
            with sync_playwright() as driver:
                browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
                for width in (1440, 420):
                    with self.subTest(width=width):
                        page = browser.new_page(viewport={"width": width, "height": 840})
                        page.set_default_timeout(8000)
                        page.goto(url)
                        choose_project(page, "reading-room")
                        page.locator(".st-key-new-conversation button").click()
                        entry = page.locator(".st-key-topnav .st-key-open-reviews button:visible")
                        expect(entry).to_have_accessible_name("Reviews")
                        if width == 420:
                            page.locator(".st-key-attach-png button:visible").click()
                            with page.expect_file_chooser() as selected:
                                page.get_by_role("button", name="Browse files").click()
                            selected.value.set_files({
                                "name": "review-fixture.png", "mimeType": "image/png", "buffer": png(),
                            })
                            entry.click()
                            panel = page.locator(".st-key-drawer")
                            panel.get_by_text("Review UX", exact=True).click()
                            expect(panel.get_by_role("button", name="Run review")).to_be_disabled()
                            expect(page.get_by_text("review-fixture.png", exact=True)).to_be_visible()
                            panel.locator(".st-key-close-sheet button").click()
                            page.locator(".st-key-attach-remove button").click()
                        entry.click()
                        panel = page.locator(".st-key-drawer")
                        expect(panel.get_by_role("heading", name="Reviews")).to_be_visible()
                        for label in ("Simplify", "Find bugs", "Review UX", "Check product fit"):
                            expect(panel.get_by_text(label, exact=True)).to_be_visible()
                        run = panel.get_by_role("button", name="Run review")
                        expect(run).to_be_disabled()
                        panel.get_by_text("Review UX", exact=True).click()
                        panel.get_by_role("textbox", name="User task or journey (optional)").fill("Find a book by title")
                        run.click()
                        expect(panel).to_have_count(0)
                        expect(page.get_by_text(screenshot_project.READ, exact=True)).to_be_visible(timeout=15000)
                        card = page.locator('[class*="st-key-analysis-summary-"]').filter(has_text=screenshot_project.READ)
                        expect(card).to_contain_text("Review UX · Read-only review")
                        card.get_by_role("button", name="Details", exact=True).click()
                        expect(panel.get_by_text(screenshot_project.SOURCE, exact=True).first).to_be_visible()
                        expect(panel.get_by_text(screenshot_project.READ, exact=True)).to_have_count(0)
                        expect(page.get_by_role("button", name="Implement option 1")).to_have_count(0)
                        self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                        page.close()
                browser.close()
            recorded = json.loads(log.with_suffix(".last.json").read_text(encoding="utf-8"))
            self.assertIn("Find a book by title", recorded["context"]["context"]["request"])
            self.assertEqual(recorded["label"], "birch-mini-r3")  # Automatic routes reviews to the questions model.
            self.assertEqual(repo.output("show-ref"), refs)
            self.assertEqual([call["role"] for call in screenshot_project.calls(log)], ["analysis"] * 4)
