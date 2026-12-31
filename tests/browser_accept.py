"""Real Accept dialog smoke. Run separately with Streamlit, Playwright and Chromium installed."""
from pathlib import Path
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

from example.dashboard import fixture, scripted
from rockflow.dashboard.__main__ import ROOT, streamlit_argv
from rockflow.git import GitRepo
from rockflow.workspace import Workspace


def approve(ws, conversation):
    """The operator's approval of exactly the waiting candidate, so that its checks run."""
    run = ws.view(conversation)["turns"][-1]["run"]
    ws.send(conversation, f"Run reviewed tests {run['id']} {run['test_review_tree']}")


class DashboardBrowserTestCase(unittest.TestCase):
    def start_dashboard(self, home, script=ROOT / "rockflow/dashboard/app.py", **environment):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}"
        argv = streamlit_argv(script, port, "127.0.0.1")
        server = subprocess.Popen(argv, cwd=ROOT, env=dict(os.environ, ROCKFLOW_DASHBOARD_HOME=str(home), **environment))
        self.server = server
        self.addCleanup(server.wait, 20)
        self.addCleanup(server.terminate)
        for _ in range(200):
            self.assertIsNone(server.poll(), "Streamlit exited during startup")
            try:
                with urlopen(url + "/_stcore/health", timeout=1) as response:
                    if response.read() == b"ok":
                        return url
            except URLError:
                time.sleep(0.1)
        self.fail("Streamlit did not become ready")


def choose_project(page, project, frame=None):
    """Switch projects through the projects menu, as a person does. It carries the open project's name, or All projects
    on the board. frame: the page that shows the dashboard in a frame, when page is that frame's contents."""
    menu = page.locator(".st-key-project-picker").get_by_role("button").first
    body = page.locator('[data-testid="stPopoverBody"]:visible')
    if frame:
        menu.wait_for(timeout=30000)
    else:
        page.wait_for_function("window.rockflowMenus")  # The page has been drawn once.
    if not body.count():
        menu.click()
    page.locator(f".st-key-all-project-{project}").get_by_role("button").first.click()
    # Until the page of the chosen project is drawn, what is typed or clicked still belongs to the one before.
    expect(menu).to_contain_text(project)
    page.locator('[data-testid="stApp"][data-test-script-state="notRunning"]').wait_for()
    expect(body).to_have_count(0)  # Choosing closes the menu. Nobody has to dismiss it.


class BrowserAcceptTest(DashboardBrowserTestCase):
    def test_stacked_confirmation(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name) / "demo"
        ws = Workspace(fixture.create(root))
        project = "pantry-planner"
        conversation = ws.create_conversation(project)["id"]
        ws.send(conversation, scripted.MOCKUPS)
        approve(ws, conversation)
        ws.send(conversation, "Continue with design/recipe-card/b-compact.html")
        approve(ws, conversation)
        first, revised = [turn["run"] for turn in ws.view(conversation)["turns"]]
        self.assertEqual((first["status"], revised["status"]), ("ready", "ready"))
        repo = GitRepo(root / project)
        a, b, c = repo.head("main"), first["commit"], revised["commit"]
        directory = Path(ws.project(project)["storage"]) / "runs" / revised["id"]

        def files(folder):
            return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*")
                    if ".git" not in p.relative_to(folder).parts and p.is_file()}

        def snapshot():
            index = repo.root / ".git" / "index"
            return (repo.output("show-ref"), repo.output("symbolic-ref", "HEAD"), repo.output("status", "--porcelain"),
                    index.read_bytes(), index.stat().st_mtime_ns, files(repo.root), files(directory), files(ws.home))

        url = self.start_dashboard(ws.home)
        with sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
            print(f"Chromium {browser.version}", flush=True)
            page = browser.new_page(viewport={"width": 1500, "height": 1000})
            page.goto(url)
            choose_project(page, project)
            idle = page.locator('[data-testid="stApp"][data-test-script-state="notRunning"]')
            page.locator(".st-key-toggle-details").get_by_role("button").first.click()
            decision = page.get_by_role("button", name="Decision", exact=True)
            decision.wait_for()
            expect(idle).to_be_visible()
            decision.click()
            opener = page.locator('[class*="st-key-accept-open-"]').get_by_role("button")
            opener.wait_for()
            expect(idle).to_be_visible()
            before = snapshot()
            opener.click()
            dialog = page.get_by_role("dialog")
            expect(dialog).to_contain_text(a)
            expect(dialog).to_contain_text(c)
            dialog.get_by_text("Full diff", exact=True).click()
            diff = dialog.locator("pre code")
            expect(diff).to_be_visible()
            self.assertEqual(diff.text_content().rstrip("\n"), repo.diff(a, c).rstrip("\n"))
            confirm = dialog.get_by_role("button", name=f"Accept {c[:12]} into main", exact=True)
            # Wait for the server to render the fresh widget before externally moving the branch.
            widget = dialog.locator('[class*="st-key-accept-confirm-"]')
            old_key = next(name for name in widget.get_attribute("class").split() if name.startswith("st-key-"))
            dialog.get_by_role("button", name="Refresh preview").click()
            expect(dialog.locator("." + old_key)).to_have_count(0)
            expect(confirm).to_be_visible()
            expect(idle).to_be_visible()
            self.assertEqual(snapshot(), before)

            repo.git("merge", "--ff-only", b)
            at_b = snapshot()
            confirm.click()
            expect(dialog).to_contain_text("preview changed")
            expect(dialog).to_contain_text(b)
            self.assertEqual(diff.text_content().rstrip("\n"), repo.diff(b, c).rstrip("\n"))
            self.assertEqual(snapshot(), at_b)

            expect(idle).to_be_visible()
            confirm.click()
            expect(dialog).to_have_count(0)
            self.assertEqual(repo.head("main"), c)
            records = files(directory)
            events = [json.loads(line) for line in (directory / "events.jsonl").read_text().splitlines()]
            self.assertEqual([(e["branch"], e["previous"], e["commit"]) for e in events
                              if e["stage"] == "accepted"], [("refs/heads/main", b, c)])
            repo.git("commit", "--allow-empty", "-m", "External advancement")
            page.reload()
            choose_project(page, project)
            expect(page.get_by_text(re.compile("currently contains")).first).to_be_visible()
            repo.git("reset", "--hard", a)
            page.reload()
            choose_project(page, project)
            expect(page.get_by_text(re.compile("no longer contains")).first).to_be_visible()
            self.assertEqual(repo.head("main"), a)
            self.assertEqual(files(directory), records)
            browser.close()
