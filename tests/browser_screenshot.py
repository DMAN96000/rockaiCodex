"""One PNG screenshot through the real Streamlit composer, in a real browser.

The project is on the subprocess adapter and the fictional runner (tests/screenshot_project.py), and the PNG is
synthetic. This proves what the dashboard lets through and what the runner is handed: the exact bytes and the
tested descriptor. The runner is a script, not a model, so nothing here proves that a real model can see an image.
"""
import base64
import json
from pathlib import Path
import shutil
import tempfile
import time

from playwright.sync_api import expect, sync_playwright

from browser_accept import DashboardBrowserTestCase
from example.dashboard import fixture
from rockflow import attachments
from rockflow.dashboard import view as V
from rockflow.troubleshooting import bundle
from rockflow.workspace import Workspace
import screenshot_project
from synthetic_png import png

MARKER = "PRIVATE_FIXTURE_MARKER"  # The upload's filename, and a text chunk inside the image.
ASK = "What is visible in this screenshot?"
PLAIN = "How is the catalogue kept?"


class ScreenshotComposerBrowserTest(DashboardBrowserTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.ws = Workspace(fixture.create(self.root / "demo"))
        self.runner, self.log = screenshot_project.use_runner(self.ws, self.root)
        self.files = self.root / "chosen"
        self.files.mkdir()
        self.image = png(160, 90, text=MARKER)
        for name, data in ((MARKER + ".png", self.image), ("words.png", b"These are words, not a picture."),
                           ("large.png", png(size=attachments.MAX_BYTES + 1)),
                           ("wide.png", png(declared=(8001, 100)))):
            (self.files / name).write_bytes(data)

    def calls(self, role=None):
        return [call for call in screenshot_project.calls(self.log) if role in (None, call["role"])]

    def turns(self):
        return [turn for entry in self.ws.conversations("reading-room") for turn in self.ws.view(entry["id"])["turns"]]

    def uploads(self, stored, state=None):
        """Wait until the server's upload store and the session's widget state hold exactly these file names."""
        wanted, found = {"stored": stored, "state": stored if state is None else state}, None
        for _ in range(100):
            try:
                found = json.loads(self.probe.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                found = None
            if found == wanted:
                return
            time.sleep(0.1)
        self.assertEqual(found, wanted)

    def test_attach_remove_send_and_every_way_an_upload_can_fail(self):
        # The dashboard itself, followed by a note of the uploads the server still holds (see the probe's docstring).
        self.probe = self.root / "uploads.json"
        url = self.start_dashboard(self.ws.home, Path(__file__).parent / "fixtures/dashboard_upload_probe.py",
                                   ROCKFLOW_TEST_UPLOAD_PROBE=str(self.probe))
        with sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=shutil.which("chromium"))
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.goto(url)
            self.exercise(page)
            browser.close()

    def exercise(self, page):
        dock = page.locator(".st-key-dock")
        box = page.locator(".st-key-composer textarea")
        attach = page.locator(".st-key-attach-png").get_by_role("button").first
        remove = page.locator(".st-key-attach-remove").get_by_role("button").first
        chooser = page.locator('.st-key-attach-row input[type="file"]')
        send = page.locator('.st-key-composer [data-testid="stChatInputSubmitButton"]')

        def choose(name):
            chooser.set_input_files(str(self.files / name))

        # While a run is redrawing the dock, the message box of the page before it and the new one are both there
        # for a moment. A step that changed the dock's rows waits for the run to finish before it reads the box.
        idle = page.locator('[data-testid="stApp"][data-test-script-state="notRunning"]')

        def gone():
            expect(remove).to_have_count(0)
            expect(idle).to_be_visible()

        def nothing_can_be_sent(reason):
            expect(dock).to_contain_text(reason)
            expect(idle).to_be_visible()
            expect(box).to_be_disabled()
            send.click(force=True)  # And pressing send on the disabled box sends nothing either.

        # A connection that is not set up for screenshots has no attach control at all.
        expect(box).to_be_enabled()
        expect(attach).to_have_count(0)
        page.locator(".st-key-project-tab-reading-room").get_by_role("button").first.click()
        expect(attach).to_be_visible()

        # Open, with nothing chosen: the reason is shown and the message box does not work.
        attach.click()
        expect(remove).to_be_visible()
        nothing_can_be_sent(V.CHOOSE_PNG)

        # A file that is not a PNG under a .png name, one byte over 5 MiB, and too many pixels.
        for name, reason in (("words.png", attachments.NOT_PNG), ("large.png", attachments.TOO_LARGE),
                             ("wide.png", attachments.TOO_MANY_PIXELS)):
            choose(name)
            nothing_can_be_sent(reason)

        # An upload that never arrives: the server holds no file, so the box stays disabled.
        remove.click()
        gone()
        expect(attach).to_be_visible()
        page.route("**/_stcore/upload_file/**", lambda route: route.abort())
        attach.click()
        choose(MARKER + ".png")
        expect(dock).to_contain_text(MARKER + ".png")
        page.wait_for_timeout(1500)  # Long enough for an upload that had arrived to enable the box.
        nothing_can_be_sent(V.CHOOSE_PNG)
        page.unroute("**/_stcore/upload_file/**")
        self.assertEqual((self.calls(), self.turns()), ([], []))  # Nothing has been sent or recorded by any of it.

        # Attach: the chosen file's name is shown. Remove: it is gone, and the text goes alone as it always has.
        remove.click()
        gone()
        attach.click()
        choose(MARKER + ".png")
        expect(dock).to_contain_text(MARKER + ".png")
        expect(box).to_be_enabled()
        self.uploads([MARKER + ".png"])  # The server holds the upload, under the name it was chosen by.
        remove.click()
        gone()
        expect(attach).to_be_visible()
        expect(dock).not_to_contain_text(MARKER + ".png")
        self.uploads([])  # Remove releases it: the server keeps neither the file nor its name.
        box.fill(PLAIN)
        box.press("Enter")
        expect(page.locator(".st-key-timeline")).to_contain_text(screenshot_project.READ, timeout=60000)
        self.assertEqual([call["attachments"] for call in self.calls()], [[]] * len(self.calls()))
        self.assertEqual(self.turns()[-1]["run"]["inspected_files"], [screenshot_project.SOURCE])
        self.assertNotIn("attachment", self.turns()[-1]["turn"])
        before = len(self.calls())

        # Attach and ask what is visible: the runner is handed the descriptor and reads the same bytes.
        page.locator(".st-key-new-conversation").get_by_role("button").first.click()
        attach.click()
        choose(MARKER + ".png")
        expect(box).to_be_enabled()
        box.fill(ASK)
        box.press("Enter")
        timeline = page.locator(".st-key-timeline")
        expect(timeline).to_contain_text(screenshot_project.SEEN, timeout=60000)
        expect(timeline).to_contain_text("Screenshot attached (not kept)")
        expect(timeline).to_contain_text(V.SCREENSHOT_HINT)
        expect(page.get_by_role("button", name="Implement", exact=False)).to_have_count(0)
        expect(attach).to_be_visible()  # The control closed with the send: the next message is text only.
        expect(dock).not_to_contain_text(MARKER + ".png")
        self.uploads([])  # And sending released the upload.
        [analysis] = [call for call in self.calls()[before:] if call["role"] == "analysis"]
        folder = Path(analysis["request"]).parent
        self.assertEqual(analysis["attachments"], [{"path": str(folder / "attachment-1.png"), "mime_type": "image/png"}])
        [read] = analysis["attachment_files"]
        self.assertEqual((base64.b64decode(read["base64"]), read["name"], read["mode"]),
                         (self.image, "attachment-1.png", 0o600))
        self.assertEqual([call["attachments"] for call in self.calls()[before:] if call["role"] != "analysis"],
                         [[]] * (len(self.calls()) - before - 1))
        answered = next(turn for turn in self.turns() if turn["message"] == ASK)
        # Answered from the screenshot alone: no file was read for it.
        self.assertEqual((answered["run"]["status"], answered["run"]["inspected_files"], answered["run"]["verification"]),
                         ("analyzed", [], "screenshot_inspection"))
        self.assertEqual(answered["turn"]["attachment"], {"type": "image/png", "retained": False})

        # A staged screenshot stays where it was attached. Leaving for another chat or another project removes it,
        # says so, and releases the upload: it can never be sent to the runner of the project arrived at.
        toast = page.locator('[data-testid="stToast"]')
        tab = lambda name: page.locator(f".st-key-project-tab-{name}").get_by_role("button").first  # noqa: E731
        new_chat = page.locator(".st-key-new-conversation").get_by_role("button").first
        # New Chat from the answered chat, New Chat again from the draft that was never sent, then another project.
        for leave in (new_chat, new_chat, tab("pantry-planner")):
            attach.click()
            choose(MARKER + ".png")
            expect(box).to_be_enabled()
            self.uploads([MARKER + ".png"])
            leave.click()
            expect(toast.last).to_contain_text(V.ATTACH_MOVED)
            gone()
            expect(dock).not_to_contain_text(MARKER + ".png")
            self.uploads([])
        tab("reading-room").click()
        expect(attach).to_be_visible()  # Back where it was attached, it has not come back.
        expect(dock).not_to_contain_text(MARKER + ".png")
        sent = len(self.calls())

        # The connection stops accepting screenshots while one is staged. The message box does not work, the reason
        # is shown, and the text cannot go alone until the operator removes the screenshot.
        attach.click()
        choose(MARKER + ".png")
        expect(box).to_be_enabled()
        box.fill(ASK)
        screenshot_project.use_runner(self.ws, self.root, capable=False)
        box.press("Enter")  # Pressed while the page still shows the box enabled: refused on the server.
        expect(toast.last).to_contain_text(V.ATTACH_UNSUPPORTED[:80])  # A toast shows the start of a long notice.
        nothing_can_be_sent(V.ATTACH_UNSUPPORTED)
        expect(remove).to_be_visible()
        self.assertEqual(len(self.calls()), sent)
        remove.click()
        gone()
        expect(attach).to_have_count(0)  # Not offered either, now.
        self.uploads([])
        expect(box).to_be_enabled()
        screenshot_project.use_runner(self.ws, self.root)
        self.assertEqual(len(self.calls()), sent)

        # A runner that fails: the request stops with what to do, no Continue, and its directory is gone.
        screenshot_project.script(self.runner, self.log, "process_failure", exit=1)
        page.locator(".st-key-new-conversation").get_by_role("button").first.click()
        attach.click()
        choose(MARKER + ".png")
        expect(box).to_be_enabled()
        box.fill(ASK)
        box.press("Enter")
        expect(timeline).to_contain_text("Send the request again with the screenshot attached.", timeout=60000)
        expect(page.get_by_role("button", name="Continue", exact=True)).to_have_count(0)
        self.assertEqual(base64.b64decode(self.calls("analysis")[-1]["attachment_files"][0]["base64"]), self.image)

        # Nothing of the image, its name or its request directory is in any record, log or export.
        secrets = (self.image, self.image[:16], MARKER.encode(), base64.b64encode(self.image)[:24],
                   b"rockflow-runner-", b"attachment-1")
        scanned = 0
        for path in sorted((self.root / "demo").rglob("*")):
            if path.is_file() and ".git" not in path.parts:
                scanned += 1
                for secret in secrets:
                    self.assertNotIn(secret, path.read_bytes(), path)
        self.assertGreater(scanned, 20)
        for turn in self.turns():
            for secret in secrets:
                self.assertNotIn(secret, (bundle(turn["run"]) if turn.get("run") else "").encode(), turn["id"])
        for call in self.calls():
            self.assertFalse(Path(call["request"]).parent.exists(), call["request"])


if __name__ == "__main__":
    import unittest
    unittest.main()
