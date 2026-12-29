"""Real Streamlit C2 navigation smoke. Set ROCKFLOW_SCREENSHOTS to capture the synthetic fixture."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import io
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading

from PIL import Image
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

    def embed(self, url):
        """The address of a page of another origin that shows url in a frame."""
        body = (f'<!doctype html><textarea id="paste"></textarea><iframe src="{url}" allow="clipboard-write \'none\'" '
                'style="width:1400px;height:820px"></iframe>').encode()

        class Host(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Host)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://localhost:{server.server_port}/"

    def test_copy_all_copies_in_a_page_embedded_without_clipboard_access(self):
        """The way a notebook's preview shows the dashboard: in a frame of another site that grants it no clipboard."""
        with tempfile.TemporaryDirectory() as tmp:
            ws = Workspace(fixture.create(Path(tmp) / "demo"))
            conversation = ws.create_conversation("pantry-planner")["id"]
            ws.send(conversation, scripted.ASK)
            ws.send(conversation, "Implement option 2")
            approve(ws, conversation)
            run = ws.view(conversation)["turns"][-1]["run"]
            host = self.embed(self.start_dashboard(ws.home))
            with sync_playwright() as driver:
                browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
                for refused in (False, True):
                    with self.subTest(refused=refused):
                        page = browser.new_page(viewport={"width": 1440, "height": 900})
                        if refused:  # A host that blocks the copy command as well.
                            page.add_init_script("Document.prototype.execCommand = () => false;")
                        page.goto(host)
                        dashboard = page.frame_locator("iframe")
                        choose_project(dashboard, "pantry-planner", page)
                        copy = dashboard.locator(".st-key-copy-top").frame_locator("iframe")
                        copy.get_by_role("button", name="Copy all for Copilot").click(timeout=30000)
                        said = copy.get_by_role("status")
                        if refused:
                            expect(said).to_contain_text("press Ctrl+C")
                            expect(copy.get_by_role("textbox", name="Run details")).to_be_focused()
                            page.keyboard.press("Control+c")
                        else:
                            expect(said).to_contain_text("Copied")
                        page.locator("#paste").click()
                        page.keyboard.press("Control+v")
                        text = page.locator("#paste").input_value()
                        for part in (run["id"], run["request"], "diff --git", "RockFlow troubleshooting bundle v1"):
                            self.assertIn(part, text)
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

        drawer = page.locator(".st-key-drawer")
        composer = page.locator(".st-key-composer textarea")
        opener = button("toggle-details")
        task = page.locator(".st-key-task-panel")
        choose_project(page, "pantry-planner")
        expect(task).to_contain_text("Candidate ready")
        # The checks are beside the task where there is room, and below it where there is not.
        task_box, checks = task.bounding_box(), page.locator(".st-key-checks-panel").bounding_box()
        self.assertEqual(checks["x"] > task_box["x"] + task_box["width"], width == 1440)
        self.assertEqual(checks["y"] > task_box["y"] + task_box["height"], width != 1440)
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
        self.assertEqual(round(bounds["width"]), 720 if width == 1440 else width)
        self.assertEqual((round(bounds["y"]), round(bounds["height"])), (0, 900))
        capture("details")
        button("close-sheet").click()
        expect(drawer).to_have_count(0)
        opener.click()
        expect(button("close-sheet")).to_be_visible()
        page.keyboard.press("Escape")
        expect(drawer).to_have_count(0)
        opener.click()
        expect(drawer).to_be_visible()
        expect(button("close-sheet")).to_be_visible()  # Escape presses it, so it must be there.
        if width == 1440:  # On a narrow page the drawer covers the conversation.
            # A button beside the drawer does only its own work. Closing the drawer with the same click sent a second
            # request, which could cut off the first one: then nothing opened.
            for _ in range(5):
                page.locator('[class*="st-key-review-"]').get_by_role("button").first.click()
                expect(page.locator('[class*="st-key-accept-open-"]')).to_be_visible()
                page.locator('[class*="st-key-answer-details-"]').get_by_role("button").first.click()
                expect(page.locator('[class*="st-key-accept-open-"]')).to_have_count(0)
                expect(drawer).to_be_visible()
            page.locator(".st-key-project-head h1").click()
        else:
            page.keyboard.press("Escape")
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

        # One row where there is room, in this order, drawn and not covered: also in a theme other than the page's native one.
        def header():
            boxes = [page.locator(key).first.bounding_box() for key in (
                ".st-key-home button", ".st-key-project-picker button", ".st-key-topnav [data-testid=stPopover] >> nth=1",
                ".st-key-new-conversation button", ".st-key-open-settings button:visible")]
            middles = [box["y"] + box["height"] / 2 for box in boxes]
            rows = sorted({round(middle / 12) for middle in middles})
            self.assertEqual(len(rows), 1, middles)
            places = [(round(middle / 12), box["x"]) for middle, box in zip(middles, boxes)]
            self.assertEqual(places, sorted(places))
            self.assertLessEqual(max(box["x"] + box["width"] for box in boxes), width)
            self.assertGreater(boxes[-1]["x"] + boxes[-1]["width"], width - 40)  # Settings stay at the right edge.
            return page.locator(".st-key-home").screenshot()

        # Copying is left of the project's name. The title goes to the main page, by keyboard too, and says so when read out.
        copy, name = page.locator(".st-key-project-head .st-key-copy-top iframe").bounding_box(), page.locator(".st-key-project-head h1").bounding_box()
        self.assertLessEqual(copy["x"] + copy["width"], name["x"])
        self.assertEqual(page.locator(".st-key-topnav .st-key-copy-top").count(), 0)
        capture("copy-beside-name")
        page.get_by_role("button", name="RockFlow (go to all projects)").focus()
        page.keyboard.press("Enter")
        expect(page.locator(".st-key-topnav .st-key-copy-top")).to_be_visible()
        choose_project(page, "pantry-planner")
        expect(task).to_contain_text("Candidate ready")

        self.assertGreater(len(set(Image.open(io.BytesIO(header())).convert("L").getdata())), 20)
        button("open-settings").click()
        button("settings-tab-appearance").click()
        button("preset-ocean").click()
        expect(button("preset-ocean")).to_have_attribute("kind", "primary")
        page.wait_for_timeout(500)
        self.assertGreater(len(set(Image.open(io.BytesIO(header())).convert("L").getdata())), 20)
        capture("ocean")
        button("preset-rockflow").click()
        expect(button("preset-rockflow")).to_have_attribute("kind", "primary")
        button("settings-back").click()
        expect(drawer).to_have_count(0)

        def switch(project):
            choose_project(page, project)

        switch("reading-room")
        expect(task).to_contain_text("Cause unknown")
        switch("pantry-planner")
        expect(task).to_contain_text("Candidate ready")
        page.set_viewport_size({"width": width, "height": 450})
        page.locator(".st-key-project-head h1").hover()
        page.mouse.wheel(0, 200)
        page.wait_for_function("document.querySelector('[data-testid=stMain]').scrollTop > 0")
        opener.click()
        expect(drawer).to_be_visible()
        if width != 1440:  # It covers the menu here.
            button("close-sheet").click()
            expect(drawer).to_have_count(0)
        switch("reading-room")
        expect(drawer).to_have_count(0)
        expect(task).to_contain_text("Cause unknown")
        page.wait_for_function("document.querySelector('[data-testid=stMain]').scrollTop === 0")  # Its page starts at the top.
        opener.click()
        for fact in ("Stopped", "analysis", "s elapsed", "exit 1", "Cause unknown", "local logs"):
            expect(drawer).to_contain_text(fact)
        expect(page.locator("body")).not_to_contain_text("PRIVATE_FIXTURE_MARKER")
        capture("stopped")
        if width != 1440:
            button("close-sheet").click()
        button("new-conversation").click()
        expect(drawer).to_have_count(0)
        expect(task.get_by_role("heading", name="What would you like to do?")).to_be_visible()
        expect(composer).to_have_attribute("placeholder", "What would you like to do in reading-room?")
        self.assertEqual(page.evaluate("document.documentElement.scrollWidth"), width)
