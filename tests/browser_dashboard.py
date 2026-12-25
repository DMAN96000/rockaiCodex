"""Real Streamlit C2 navigation smoke. Set ROCKFLOW_SCREENSHOTS to capture the synthetic fixture."""
from pathlib import Path
import os
import shutil
import sys
import tempfile

from playwright.sync_api import expect, sync_playwright

from browser_accept import DashboardBrowserTestCase, approve, choose_project
from example.dashboard import fixture, scripted
from rockflow.core import load, save
from rockflow.dashboard.__main__ import ROOT
from rockflow.workspace import Workspace


class DashboardLayoutTest(DashboardBrowserTestCase):
    def test_desktop_and_compact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ws = Workspace(fixture.create(root / "demo"))
            conversation = ws.create_conversation("pantry-planner")["id"]
            ws.send(conversation, scripted.ASK)
            ws.send(conversation, "Implement option 2")
            approve(ws, conversation)

            config = Path(ws.project("reading-room")["config"])
            runner = root / "runner.json"
            save(runner, {"mode": "process_failure", "exit": 1, "stderr": "PRIVATE_FIXTURE_MARKER"})
            save(config, dict(load(config), adapter="rockflow.subprocess_adapter:SubprocessModel", model_options={
                "interpreter": sys.executable, "runner": str(ROOT / "tests/fixtures/fake_runner.py"),
                "config_path": str(runner), "models": dict.fromkeys(("plan", "implement", "review", "weekly"), "fixture")
            }))
            stopped = ws.create_conversation("reading-room")["id"]
            ws.send(stopped, "Analysis only. Assess how the reading list is organized.")
            url = self.start_dashboard(ws.home)
            with sync_playwright() as driver:
                browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
                for width in (1440, 680):
                    with self.subTest(width=width):
                        page = browser.new_page(viewport={"width": width, "height": 900})
                        page.goto(url)
                        self.exercise(page, width)
                        page.close()
                browser.close()

    def exercise(self, page, width):
        def button(key):
            return page.locator(".st-key-" + key).get_by_role("button").first

        def capture(name):
            directory = os.environ.get("ROCKFLOW_SCREENSHOTS")
            if directory:
                Path(directory).mkdir(parents=True, exist_ok=True)
                page.screenshot(path=Path(directory) / f"{width}-{name}.png", animations="disabled")

        rail = page.locator(".st-key-run-rail")
        drawer = page.locator(".st-key-drawer")
        composer = page.locator(".st-key-composer textarea")
        opener = button("toggle-details" if width == 1440 else "compact-run")
        expect(page.locator(".st-key-dock")).to_contain_text("Candidate ready")
        if width == 1440:
            expect(rail).to_be_visible()
        else:
            expect(rail).to_be_hidden()
        prompt = page.locator('[class*="st-key-you-"] details').first
        expect(prompt).not_to_have_attribute("open", "")
        prompt.locator("summary").click()
        expect(prompt).to_have_attribute("open", "")
        prompt.locator("summary").click()
        capture("conversation")
        opener.click()
        expect(drawer).to_be_visible()
        expect(button("tab-changes")).to_be_visible()
        button("tab-plan").click()
        expect(drawer.get_by_role("heading", name="Plan", exact=True)).to_be_visible()
        bounds = drawer.bounding_box()
        self.assertEqual(round(bounds["width"]), 660 if width == 1440 else width)
        self.assertLessEqual(bounds["y"] + bounds["height"], page.locator(".st-key-dock").bounding_box()["y"] + 1)
        capture("details")
        button("close-sheet").click()
        expect(drawer).to_have_count(0)
        opener.click()
        expect(button("close-sheet")).to_be_visible()
        page.keyboard.press("Escape")
        expect(drawer).to_have_count(0)
        opener.click()
        expect(drawer).to_be_visible()
        if width == 1440:  # On a narrow page the drawer covers the conversation.
            # A button beside the drawer does only its own work. Closing the drawer with the same click sent a second
            # request, which could cut off the first one: then nothing opened.
            for _ in range(5):
                page.locator('[class*="st-key-review-"]').get_by_role("button").first.click()
                expect(page.locator('[class*="st-key-accept-open-"]')).to_be_visible()
                page.locator('[class*="st-key-answer-details-"]').get_by_role("button").first.click()
                expect(page.locator('[class*="st-key-accept-open-"]')).to_have_count(0)
                expect(drawer).to_be_visible()
        page.locator(".rf-brand").click()
        expect(drawer).to_have_count(0)

        button("open-settings").click()
        button("settings-tab-projects").click()
        button("project-edit-pantry-planner").click()
        name = page.get_by_role("textbox", name="Project name")
        name.fill("Cancelled project name")
        button("project-cancel").click()
        expect(name).to_have_count(0)
        button("project-edit-pantry-planner").click()
        expect(name).to_have_value("pantry-planner")
        button("project-cancel").click()
        expect(name).to_have_count(0)
        capture("projects")
        button("settings-tab-models").click()
        button("model-edit-0").click()
        model = page.locator(".st-key-mf_name input")
        expect(model).to_have_value("Birch")
        model.fill("Cancelled model name")
        button("model-cancel").click()
        expect(model).to_have_count(0)
        button("model-edit-0").click()
        expect(model).to_have_value("Birch")
        button("model-cancel").click()
        expect(model).to_have_count(0)
        capture("models")
        button("settings-back").click()
        expect(drawer).to_have_count(0)

        # Which row the picker is on is for tests/ui_probe_dashboard.py to say. Here it works wherever it is.
        picker = page.locator(".st-key-project-picker").get_by_role("button", name="All projects", exact=True)
        expect(picker).to_be_visible()
        self.assertLess(picker.bounding_box()["x"], button("open-settings").bounding_box()["x"])
        self.assertLessEqual(abs(picker.bounding_box()["y"] - button("open-settings").bounding_box()["y"]), 2)
        if not page.locator(".st-key-topnav .st-key-project-picker").count():  # A host bar that covers the title row.
            page.add_style_tag(content="""
            .st-key-topnav::after { content: ""; position: fixed; inset: 0 0 auto;
                z-index: 1000; height: 54px; background: var(--rf-surface); pointer-events: auto; }
        """)

        def switch(project):
            choose_project(page, project)

        switch("reading-room")
        expect(page.locator(".st-key-dock")).to_contain_text("Cause unknown")
        switch("pantry-planner")
        expect(page.locator(".st-key-dock")).to_contain_text("Candidate ready")
        page.set_viewport_size({"width": width, "height": 450})
        page.locator(".st-key-timeline").hover()
        page.mouse.wheel(0, 600)
        page.wait_for_function("document.querySelector('.st-key-timeline').scrollTop > 0")
        opener.click()
        expect(drawer).to_be_visible()
        switch("reading-room")
        expect(drawer).to_have_count(0)
        expect(page.locator(".st-key-dock")).to_contain_text("Cause unknown")
        opener.click()
        for fact in ("Stopped", "analysis", "s elapsed", "exit 1", "Cause unknown", "local logs"):
            expect(drawer).to_contain_text(fact)
        expect(page.locator("body")).not_to_contain_text("PRIVATE_FIXTURE_MARKER")
        capture("stopped")
        button("new-conversation").click()
        expect(drawer).to_have_count(0)
        expect(page.locator(".rf-chat-title")).to_have_text("New chat")
        expect(composer).to_have_attribute("placeholder", "What would you like to do in reading-room?")
        self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), width)
