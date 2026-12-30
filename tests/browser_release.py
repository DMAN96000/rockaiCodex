"""RockFlow updates itself: the whole way in a real browser, and what wrong headers get. Run it on its own.

    python -m unittest tests/browser_release.py        (Streamlit, Playwright and Chromium installed)

The repository is this checkout's files in a disposable clone, imported with the documented command and opened through
the installed launcher. The header request goes through the chat, the registered checks and probe, the review and
Accept, which changes nothing that runs, also after a reload. Then the release is reviewed and confirmed on its own.
Nothing is typed in a terminal: the same server process has to come back running the accepted
commit. The model is scripted (example/self_update); everything else is real. Set ROCKFLOW_SCREENSHOTS to a directory
to keep pictures of each step.
"""
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.request import ProxyHandler, build_opener

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from example.dashboard import fixture  # noqa: E402
from example.self_update.model import HEADER, NOTE, NOTE_PATH  # noqa: E402
from browser_accept import choose_project  # noqa: E402
from rockflow import check_setup, launcher, release, ui_requests  # noqa: E402
from rockflow.core import Stop, load, save  # noqa: E402
from rockflow.git import GitRepo  # noqa: E402
from rockflow.workspace import Workspace  # noqa: E402

UPDATE = ROOT / "example" / "self_update"
PROBE = "tests/ui_probe_dashboard.py"
CHROMIUM = shutil.which("chromium") or "/opt/pw-browsers/chromium"
TESTS = "test_dashboard_header.py"


def copy(target):
    """This checkout's files, committed or not, without its history."""
    names = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=ROOT, check=True,
                           stdout=subprocess.PIPE).stdout.decode().split("\0")
    for name in filter(None, names):
        if (ROOT / name).is_file():
            (target / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, target / name)
    return target


class HeaderCandidates(unittest.TestCase):
    """The registered probe on the dashboard as it is, with the header change, and with that change done wrong."""

    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.changed = copy(Path(temporary.name).resolve() / "changed")
        subprocess.run(["git", "apply", str(UPDATE / "header.patch")], cwd=cls.changed, check=True,
                       env=dict(os.environ, GIT_CEILING_DIRECTORIES=temporary.name))
        cls.app = cls.changed / "rockflow" / "dashboard" / "app.py"
        cls.header = cls.app.read_text(encoding="utf-8")
        cls.original = cls.report(ROOT)

    @staticmethod
    def report(project, *options):
        done = subprocess.run([sys.executable, PROBE, *options], cwd=project, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True)
        return ui_requests.read(done.stdout) if not done.returncode else {"error": done.stderr[-400:]}

    def verdict(self, *edits):
        text = self.header
        for old, new in edits:
            self.assertEqual(text.count(old), 1, old)
            text = text.replace(old, new)
        self.app.write_text(text, encoding="utf-8")
        requirement = dict(ui_requests.resolve(ui_requests.parse(HEADER), self.original), probe="ui-probe")
        status, reasons, _, _ = ui_requests.verify(requirement, self.original, self.report(self.changed), True)
        return status, " ".join(reasons)

    def test_the_header_change_is_verified(self):
        status, reason = self.verdict()
        self.assertEqual(status, ui_requests.VERIFIED, reason)

    def test_a_header_that_is_right_in_the_program_and_wrong_on_the_page_is_stopped(self):
        """The same Streamlit layout every time. Only the style sheet differs, so only the drawn page shows it."""
        style = self.changed / "rockflow" / "dashboard" / "style.css"
        text = style.read_text(encoding="utf-8")
        self.addCleanup(style.write_text, text, encoding="utf-8")
        for rule in ("display: none !important", "visibility: hidden !important", "opacity: 0 !important",
                     "position: fixed !important; left: -400px !important", "transform: translateY(120px) !important",
                     "pointer-events: none !important", "filter: opacity(0) !important",
                     "transform: scale(0.05) !important"):
            with self.subTest(rule=rule):
                style.write_text(text + "\n.st-key-record-open { " + rule + "; }\n", encoding="utf-8")
                status, reason = self.verdict()
                self.assertNotEqual(status, ui_requests.VERIFIED, reason)
        for rule in (".st-key-record-open button, .st-key-record-open button * { color: transparent !important; "
                     "background: transparent !important; border-color: transparent !important; }",
                     ".st-key-topnav { position: relative; } .st-key-topnav::after { content: ''; position: absolute; "
                     "inset: 0; background: #efe9e1; z-index: 9; pointer-events: none; }",
                     ".st-key-topnav { position: relative; } .st-key-topnav::after { content: ''; position: absolute; inset: 0; "
                     "background: repeating-linear-gradient(90deg, #fff 0 8px, #999 8px 16px); z-index: 9; pointer-events: none; }",
                     ".st-key-topnav button, .st-key-topnav button * { color: transparent !important; background: "
                     "transparent !important; } .st-key-topnav button { border: 1px solid #888 !important; }",
                     ".st-key-topnav button { transform: scale(0.25); }"):
            with self.subTest(rule=rule):
                style.write_text(text + "\n" + rule + "\n", encoding="utf-8")
                status, reason = self.verdict()
                self.assertNotEqual(status, ui_requests.VERIFIED, reason)

    def test_the_wrong_header_is_stopped_although_its_source_names_every_control(self):
        moved = ('            if turns and not current["live"] and not recorded_problem:\n'
                 '                st.button("Change what you recorded" if recorded.get(turns[-1]["id"]) else "Record how it went", '
                 'key="record-open",\n'
                 '                          on_click=open_record, args=(turns[-1]["id"],))\n')
        below = "        with st.container(key=\"project-page\"):\n"
        lower = moved.replace("            if", "        if", 1).replace("                st", "            st")
        for edits, said in (
                # Something nobody asked for comes with it.
                ([(moved, moved + '            st.button("All reviews", key="shortcut")\n')], "other-"),
                # Moved, but only to another place below.
                ([(moved, ""), (below, lower + below)], 'Record how it went (button "record") is not on the same row as'),
                # A button on the right row that opens nothing.
                ([(moved, moved.replace("on_click=open_record, args=(turns[-1][\"id\"],)", ""))], "Record how it went")):
            with self.subTest(said=said):
                status, reason = self.verdict(*edits)
                self.assertNotEqual(status, ui_requests.VERIFIED)
                self.assertIn(said, reason)


class SelfUpdate(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        self.source, self.home = copy(root / "source"), root / "live"
        # One test file stands for the suite, to keep this short. The others are not there: a change is held while a
        # project has tests that no check runs.
        for path in check_setup.test_files([path.relative_to(self.source).as_posix() for path in self.source.rglob("*.py")]):
            if path != "tests/" + TESTS:
                (self.source / path).unlink()
        self.repo = GitRepo(self.source)
        self.repo.init("main")
        self.repo.git("config", "user.name", "Fictional author")
        self.repo.git("config", "user.email", "author@example.invalid")
        self.first = self.commit("The reviewed release")
        self.dash = fixture.create(root / "demo")
        self.config = root / "rockflow.json"
        unit = fixture.regression(["tests/" + TESTS])
        unit["argv"] += ["-b", "-p", TESTS]  # Buffered: Streamlit writes warnings into the listing otherwise.
        probe = load(UPDATE / "ui_probe_check.json")
        probe["argv"] += ["--browser", CHROMIUM]
        save(self.config, {"repo": "source", "storage": "rockflow.runs", "base": "main", "ask_about_tests": False, "read": ["*"], "write": ["*"],
                           "corrections": 1, "adapter": "example.self_update.model:SelfUpdateModel", "model_options": {},
                           "checks": [unit, probe]})
        self.pictures = os.environ.get("ROCKFLOW_SCREENSHOTS")

    def commit(self, message):
        self.repo.git("add", "-A")
        self.repo.git("commit", "-m", message)
        return self.repo.head("main")

    def picture(self, page, name):
        if self.pictures:
            page.wait_for_timeout(400)
            page.screenshot(path=str(Path(self.pictures) / (name + ".png")))

    def serve(self):
        """`streamlit run` on the installed launcher, as the host starts it."""
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        env = {key: value for key, value in os.environ.items() if not key.startswith("ROCKFLOW_") and key != "PYTHONPATH"}
        self.log = open(self.home.parent / "server.log", "wb")
        self.addCleanup(self.log.close)
        self.server = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", str(self.home / "rockflow_launcher.py"), "--server.port", str(port),
             "--server.address", "127.0.0.1", "--server.headless", "true", "--browser.gatherUsageStats", "false"],
            cwd=self.home, env=env, stdout=self.log, stderr=subprocess.STDOUT)
        self.addCleanup(self.server.wait, 20)
        self.addCleanup(self.server.kill)
        self.url, health = f"http://127.0.0.1:{port}", build_opener(ProxyHandler({}))
        for _ in range(300):
            try:
                if health.open(self.url + "/_stcore/health", timeout=1).read() == b"ok":
                    return
            except OSError:
                time.sleep(0.1)
        self.fail("Streamlit did not become ready")

    def until(self, wanted, seconds=60):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            state = launcher.read(self.home)
            if wanted(state):
                return state
            time.sleep(0.2)
        self.fail(json.dumps(launcher.read(self.home), indent=1) + self.log_text())

    def log_text(self):
        return (self.home.parent / "server.log").read_text(errors="replace")[-3000:]

    def ask(self, page, request):
        """Send a request, approve exactly its candidate's checks, and open Accept."""
        box = page.locator(".st-key-composer textarea")
        box.fill(request)
        box.press("Enter")
        approve = page.locator('[class*="st-key-test-review-"]').get_by_role("button").first
        self.shown(page, approve)
        self.picture(page, "approve")
        approve.click()
        return self.shown(page, page.get_by_role("button", name="Review and accept"))

    def shown(self, page, control):
        """Wait for a control, or fail with what the last request ended with."""
        try:
            control.wait_for(timeout=240000)  # The probe opens a browser on both versions.
        except Exception as exc:
            self.picture(page, "stopped")
            raise AssertionError(json.dumps([(run["request"][:60], run["status"], run.get("error"), run.get("question"))
                                             for run in self.runs()]) + self.log_text()) from exc
        return control

    def accept(self, page, review):
        review.click()  # Opens the confirmation itself.
        confirm = page.locator('[class*="st-key-accept-confirm-"]').get_by_role("button")
        confirm.wait_for(timeout=30000)
        self.picture(page, "accept")
        confirm.click()

    def release(self, page):
        page.locator('[class*="st-key-release-open-"]').get_by_role("button").click()
        return page.locator('[class*="st-key-release-confirm-"]').get_by_role("button")

    def rows(self, page):
        """The vertical middle of each header control, as drawn."""
        def middle(locator):
            box = locator.bounding_box()
            return box["y"] + box["height"] / 2

        found = {name: middle(page.locator("button:visible", has_text=name).first)
                 for name in ("Chats", "New chat", "Settings", "Record how it went")}
        found["projects"] = middle(page.locator(".st-key-project-picker").get_by_role("button").first)
        return dict(found, RockFlow=middle(page.locator(".st-key-home").get_by_role("button").first))

    def test_the_engine_never_offers_a_header_whose_page_hides_a_control(self):
        """The requested edits plus one style rule, through the real engine: the program is right, the page is not."""
        import example.self_update.model as scripted
        from unittest.mock import patch
        change, style = scripted.SelfUpdateModel._change, "rockflow/dashboard/style.css"
        text = (self.source / style).read_text(encoding="utf-8")
        line = text.rstrip("\n").splitlines()[-1]
        end = text[text.rindex("\n", 0, text.rindex(line) - 1):] if text.count(line) > 1 else line + "\n"
        self.assertEqual(text.count(end), 1)
        hidden = dict(path=style, old=end, new=end + ".st-key-record-open { display: none !important; }\n")
        # Without the project's own header test, which stops this candidate too: here the probe has to do it alone.
        raw = load(self.config)
        raw["checks"][0]["argv"][-1] = other = "test_dashboard_launcher.py"
        save(self.config, raw)
        (self.source / "tests" / TESTS).unlink()
        shutil.copy2(ROOT / "tests" / other, self.source / "tests" / other)
        self.first = self.commit("Another test file stands for the suite")
        release._register(Workspace(self.dash), self.config, "rockflow")
        ws = Workspace(self.dash)
        chat = ws.create_conversation("rockflow")["id"]
        with patch.object(scripted.SelfUpdateModel, "_change", staticmethod(lambda ctx: change(ctx) + [hidden])):
            run = ws.send(chat, HEADER)
            self.assertEqual(run["status"], "needs_input", run.get("error"))
            run = ws.send(chat, f"Run reviewed tests {run['id']} {run['test_review_tree']}")
        # Kept to look at, as for any control the probe no longer finds. Accept is withheld and names the control.
        seen = run["proof_of_fix"]["ui_behavior"]["request"]
        self.assertEqual(seen["status"], "unverified")
        self.assertIn('Record how it went (button "record") is not on the candidate page', json.dumps(seen).replace('\\"', '"'))
        self.assertFalse(ws.acceptance("rockflow", run["id"])["eligible"])
        with self.assertRaises(Stop):
            ws.accept("rockflow", run["id"], run["commit"])
        self.assertEqual(self.repo.head("main"), self.first)

    def test_an_accepted_header_change_becomes_the_running_release(self):
        tree = self.repo.output("rev-parse", "HEAD^{tree}")
        done = subprocess.run([sys.executable, "-m", "rockflow.release", "import", "--home", str(self.home), "--repo",
                               str(self.source), "--commit", self.first, "--tree", tree, "--dashboard-home", str(self.dash),
                               "--register", str(self.config)], cwd=self.source, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True)
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("Startup check: passed", done.stdout)
        kept = {path: path.read_bytes() for path in (self.dash / "models.json", self.config, self.dash / "projects.json")}
        self.serve()
        with sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=CHROMIUM, args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
            page.set_default_timeout(30000)
            page.goto(self.url)
            before = self.until(lambda state: state["status"] == "deployed")
            self.assertEqual(before["loaded"]["commit"], self.first)
            choose_project(page, "rockflow")
            expect(page.locator(".st-key-project-page")).to_be_visible()
            self.picture(page, "before")

            review = self.ask(page, HEADER)
            run = next(iter(self.runs()))
            self.assertEqual(launcher.read(self.home)["current"]["commit"], self.first)  # Not accepted: nothing changes.
            self.assertEqual(run["proof_of_fix"]["ui_behavior"]["request"]["status"], "verified")
            rows = self.rows(page)  # The control is there once there is a task to say something about.
            self.assertGreater(rows["Record how it went"] - rows["RockFlow"], 30)
            self.picture(page, "ready")
            self.accept(page, review)

            # Accept moved the branch. What is installed, what runs and what a reopened page loads stay as they were.
            card = page.locator('[class*="st-key-deployment-"]')
            expect(card).to_contain_text("Accepted, not released", timeout=60000)
            self.assertEqual(self.repo.head("main"), run["commit"])
            page.reload()
            choose_project(page, "rockflow")
            expect(card).to_contain_text("Accepted, not released", timeout=60000)
            time.sleep(5)  # Longer than an approved restart waits.
            same = launcher.read(self.home)
            self.assertEqual({key: same[key] for key in ("current", "status", "history")},
                             {key: before[key] for key in ("current", "status", "history")})
            self.assertEqual(same["loaded"]["process"], before["loaded"]["process"])
            self.assertFalse((self.home / "releases" / run["commit"]).exists())
            rows = self.rows(page)
            self.assertGreater(rows["Record how it went"] - rows["RockFlow"], 30)
            self.picture(page, "accepted")

            confirm = self.release(page)
            confirm.wait_for(timeout=30000)
            dialog = page.get_by_role("dialog")
            for text in (self.first, run["commit"], run["candidate_tree"]):
                expect(dialog).to_contain_text(text)
            self.picture(page, "release")
            self.assertEqual(launcher.read(self.home)["current"]["commit"], self.first)  # Looking is not releasing.
            confirm.click()

            state = self.until(lambda state: state["current"]["commit"] != self.first)
            self.assertEqual(state["checked"]["tree"], run["candidate_tree"])
            after = self.until(lambda state: state["status"] == "deployed")
            self.assertEqual((after["loaded"]["commit"], after["loaded"]["tree"]), (run["commit"], run["candidate_tree"]))
            self.assertEqual(self.repo.head("main"), run["commit"])
            self.assertIsNone(self.server.poll())  # The host's process was replaced in place, not ended.
            self.assertEqual(after["loaded"]["process"][0], self.server.pid)
            self.assertNotIn(after["checked"]["process"][0], (self.server.pid, os.getpid()))

            # The page the person had open is now the new release.
            expect(page.locator(".st-key-topnav .st-key-record-open")).to_be_visible(timeout=60000)
            expect(card).to_contain_text("Deployed")  # On the chat it was accepted in.
            expect(card).to_contain_text("loaded exactly this commit")
            rows = self.rows(page)
            self.assertLess(max(rows.values()) - min(rows.values()), 6, rows)
            self.picture(page, "after")
            page.locator(".st-key-project-picker").get_by_role("button").first.click()
            for name in ("pantry-planner", "reading-room", "rockflow"):
                expect(page.locator(f".st-key-all-project-{name}").get_by_role("button")).to_be_visible()
            self.picture(page, "picker")
            page.locator(".st-key-all-project-rockflow").get_by_role("button").click()
            expect(page.locator(".st-key-task-panel")).to_be_visible()
            self.assertEqual({path: path.read_bytes() for path in kept}, kept)

            if page.locator(".st-key-drawer").count():
                page.keyboard.press("Escape")
            # A commit nobody reviewed gets onto the source branch, and then another candidate is accepted on top.
            (self.source / "README.md").write_text("Edited by hand\n")
            manual = self.commit("Not reviewed")
            page.locator("button:visible", has_text="New chat").first.click()
            page.wait_for_timeout(1000)
            self.accept(page, self.ask(page, NOTE))
            expect(card).to_contain_text("Accepted, not released", timeout=60000)
            self.assertTrue((self.source / NOTE_PATH).is_file())
            confirm = self.release(page)
            expect(page.get_by_role("dialog")).to_contain_text(f"Commit {manual[:12]} is not an accepted candidate")
            expect(confirm).to_have_count(0)  # It cannot be approved at all.
            self.picture(page, "refused")
            self.assertEqual(launcher.read(self.home)["current"], after["current"])
            browser.close()
        self.assertEqual(release.describe(self.home, run["commit"])["label"], "Deployed")

    def runs(self):
        ws = Workspace(self.dash)
        return [turn["run"] for chat in ws.conversations("rockflow") for turn in ws.view(chat["id"])["turns"] if turn.get("run")]


if __name__ == "__main__":
    unittest.main()
