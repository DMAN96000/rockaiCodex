"""RockFlow's own UI probe: what the dashboard's header shows, on which row, and what operating each control does.

    python tests/ui_probe_dashboard.py [--browser CHROMIUM]

Register it as the project's one "ui_probe" check (see SELF_UPDATE.md). It starts the dashboard beside it on the
fictional example projects, with the conversations of tests/fixtures/dashboard_header.json, opens it in Chromium and
prints one ROCKFLOW_UI_PROBE line. It reads no source text. Controls are found by the label a person sees and count
only where the mouse reaches them and their words show in the drawn page. One that is hidden, covered or outside the
page is not listed, and one that can be pressed but not read is listed as "unseen", not as the control. A row is
measured from the boxes the browser draws. It needs Playwright for Python and a Chromium: Playwright's own, or one on
PATH. Without them it says so and reports nothing; there is no second way to look at the page.
"""
import argparse
import atexit
import html
import io
import json
import os
from pathlib import Path
import pwd
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
FIXTURE = "tests/fixtures/dashboard_header.json"
APP = ROOT / "rockflow" / "dashboard" / "app.py"
CONTROLS = (("chats", "Chats"), ("new-chat", "New chat"), ("settings", "Settings"), ("reviews", "Reviews"))
MODEL = "Model"  # The model menu. It shows the chosen model, so its name is this.
SECTIONS = ("Projects", "Models", "Appearance", "Maintenance")
PROJECTS = "projects"  # The projects menu. Its label is the open project's name, or this on the board of all projects:
BOARD = "All projects"
SHORTCUTS = "Project shortcuts"


class ProbeError(RuntimeError):
    pass


class Unavailable(ProbeError):
    """This host has no browser to look at a page with."""


def chromium(driver, scratch, wanted=None):
    """A started Chromium: the wanted one, Playwright's own, or the first on PATH. scratch: a directory with a short
    path. Chromium puts a socket there, and the directory a check gets is often too deep for one."""
    names = ("chromium", "chromium-browser", "google-chrome")
    found = [wanted] if wanted else [None] + [shutil.which(name, path=place) for place in (None, os.defpath + ":/usr/local/bin")
                                              for name in names]
    said = ""
    for path in dict.fromkeys(found[:1] + [path for path in found[1:] if path]):
        try:
            return driver.chromium.launch(executable_path=path, args=["--no-sandbox"],
                                          env=dict(os.environ, TMPDIR=scratch))
        except Exception as exc:  # Playwright's own error type, and its message names the cause first.
            lines = str(exc).strip().split("\n")
            said = said or " ".join(lines[:1] + [line.partition("FATAL:")[2] for line in lines if "FATAL:" in line][:1])
    raise Unavailable("no Chromium starts here: " + said[:200])


def one(found, what):
    if len(found) != 1:
        raise ProbeError(f"{what}: {len(found)} are shown, not one")
    return found[0]


def plain(text):
    """Text as shown: without tags, Markdown escapes and emphasis."""
    return " ".join(re.sub(r"\\([^\w\s])", r"\1", html.unescape(re.sub(r"<[^>]*>", "", text))).replace("**", "").split())


# A button's text without the name of its icon.
WORDS = """const words = node => {
                const copy = node.cloneNode(true);
                copy.querySelectorAll('[data-testid="stIconMaterial"]').forEach(icon => icon.remove());
                return copy.textContent.replace(/\\s+/g, ' ').trim();
            };"""


NO_TEXT = """* { color: transparent !important; -webkit-text-fill-color: transparent !important;
                 transition: none !important; animation: none !important; }
             ::placeholder { color: transparent !important; }"""
NO_ICONS = " svg, img { visibility: hidden !important; }"


class Browser:
    """The page in Chromium: positions are the boxes it draws, and controls are clicked with the mouse."""

    def __init__(self, home, fixture, names, executable):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise Unavailable("Playwright is not installed for this Python")
        from rockflow.dashboard.__main__ import streamlit_argv
        self.fixture, self.names = fixture, names
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        self.server = subprocess.Popen(streamlit_argv(APP, port, "127.0.0.1"), cwd=str(ROOT), stdout=subprocess.DEVNULL,
                                       stderr=subprocess.DEVNULL, env=dict(os.environ, PYTHONPATH=str(ROOT)))
        atexit.register(self.server.kill)  # Also when the page never opens.
        self.url = f"http://127.0.0.1:{port}"
        health = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(300):
            try:
                if health.open(self.url + "/_stcore/health", timeout=1).read() == b"ok":
                    break
            except OSError:
                time.sleep(0.1)
        installed = Path(pwd.getpwuid(os.getuid()).pw_dir) / ".cache" / "ms-playwright"
        if installed.is_dir():  # Checks run with a HOME of their own, where Playwright would not find its browser.
            os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(installed))
        self.scratch = tempfile.mkdtemp(prefix="rf-", dir="/tmp" if os.path.isdir("/tmp") else None)
        atexit.register(shutil.rmtree, self.scratch, ignore_errors=True)
        self.driver = sync_playwright().start()
        try:
            self.browser = chromium(self.driver, self.scratch, executable)
        except Unavailable:
            self.driver.stop()
            raise
        self.page = self.browser.new_page(viewport={"width": 1440, "height": 2400})
        self.page.set_default_timeout(20000)
        self.page.goto(self.url)
        self.settle()
        self.press(fixture["open"], BOARD)  # The board is the first page.

    def settle(self):
        self.page.locator("button:visible", has_text="New chat").first.wait_for()
        self.page.wait_for_function(
            "() => document.querySelector('[data-testid=stApp]').dataset.testScriptState === 'notRunning'")
        self.page.wait_for_timeout(400)
        self.page.locator('[data-testid="stApp"][data-test-script-state="notRunning"]').wait_for()

    def boxes(self):
        return self.page.evaluate("""() => {
            """ + WORDS + """
            const found = [], PRESSED = 'button, a[href], select, input, textarea, [role="tab"], [role="radio"], [role="combobox"], [data-baseweb="select"], [role="checkbox"], [role="switch"]';
            for (const node of document.querySelectorAll(PRESSED)) {
                const box = node.getBoundingClientRect(), text = words(node) || node.getAttribute('aria-label') || node.title || 'unnamed';
                if (box.width < 6 || box.height < 6) continue;
                const hit = document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2);
                if (!hit || !node.contains(hit) && !hit.contains(node)) continue;  // Covered or outside the page.
                let opacity = 1;
                for (let at = node; at; at = at.parentElement) opacity *= getComputedStyle(at).opacity;
                if (opacity < 0.2 || getComputedStyle(node).visibility === 'hidden') continue;
                if (node.closest('[data-testid="stPopoverBody"]')) continue;
                found.push({text, worded: Boolean(words(node)), x: box.x, y: box.y + box.height / 2,
                            box: [box.left, box.top, box.right, box.bottom].map(Math.round)});
            }
            return found;
        }""")

    def shown(self):
        from PIL import Image, ImageChops  # Streamlit needs it, so it is there.
        rows, listed = [], []
        def picture():
            return Image.open(io.BytesIO(self.page.screenshot(caret="hide"))).convert("RGB")

        items, drawn = self.boxes(), picture()
        blank = {}
        for worded, style in ((True, NO_TEXT), (False, NO_TEXT + NO_ICONS)):  # Words count as seen by themselves, not by an arrow beside them.
            without = self.page.add_style_tag(content=style)
            blank[worded] = picture()
            without.evaluate("node => node.remove()")
        for item in sorted(items, key=lambda item: item["y"]):
            # Its words are seen when the page looks different without them.
            changed = ImageChops.difference(drawn.crop(item["box"]), blank[item["worded"]].crop(item["box"])).convert("L").histogram()
            if sum(changed[40:]) < 12 or item["box"][3] - item["box"][1] < 12:
                item["text"] = "unseen " + item["text"]  # It can be pressed, so it is not gone, but it is no control to use.
            if not rows or item["y"] - rows[-1][0]["y"] > 12:
                rows.append([])
            rows[-1].append(item)
        for number, row in enumerate(rows):
            listed += [(item["text"], number) for item in sorted(row, key=lambda item: item["x"])]
        return listed

    def click(self, label, within="body"):
        """Click, with the mouse, the one visible button with this text. A menu shows a project's state after its name."""
        found = self.page.evaluate("""([label, within]) => {
            """ + WORDS + """
            return [...document.querySelectorAll('button')].map((node, at) => [node, at]).filter(([node]) =>
                node.closest(within) && node.getBoundingClientRect().width && (words(node) === label || node.closest('[data-testid="stPopoverBody"]') && words(node).startsWith(label + ' '))).map(([_, at]) => at);
        }""", [label, within])
        self.page.locator("button").nth(one(found, f"The button {label}")).click()

    def shut(self):
        """Close an open menu. Choosing an entry leaves its menu open, where it covers what is below it."""
        body = self.page.locator('[data-testid="stPopoverBody"]:visible')
        if body.count():
            self.page.keyboard.press("Escape")
            body.wait_for(state="hidden")

    def open(self, label):
        body = self.page.locator('[data-testid="stPopoverBody"]:visible')
        self.click(label)
        body.get_by_role("button").first.wait_for()  # The menu is shown a moment before its entries.
        return body

    def press(self, label, menu=None):
        if menu:
            self.open(menu)
            self.click(label, '[data-testid="stPopoverBody"]')
            self.settle()
            self.shut()
        else:
            self.click(label)
            self.settle()

    def menu(self, label):
        body = self.open(label)
        found = [plain(text) for text in body.get_by_role("button").evaluate_all(
            "(nodes) => { " + WORDS + " return nodes.map(words); }")]
        self.shut()
        return found

    def project(self):
        """The project the menu names, which is the one that is open."""
        shown = [text for text, _ in self.shown()]
        return one([name for name in self.names if name in shown], "The open project")

    def chat(self):
        """The chat whose question the page shows, or the empty page of a new one."""
        said = plain(" ".join(self.page.locator(".st-key-conversation").all_inner_texts()))
        found = [title for title, request in self.fixture["chats"].items() if request[:60] in said]
        if self.page.get_by_role("heading", name="What would you like to do?", exact=True).is_visible():
            found.append("New chat")
        return one(found, "The chat that is open")

    def board(self):
        return self.page.get_by_role("button", name="Open", exact=True).count() > 0

    def settings(self):
        shown = [text for text, _ in self.shown()]
        return all(name in shown for name in ("Projects", "Models", "Appearance", "Close"))

    def offers(self, name):
        return any(text == name for text, _ in self.shown())

    def section(self, name):
        """Whether pressing this section of Settings shows it, by its heading."""
        self.press(name)
        return self.page.get_by_role("heading", name=name, exact=True).is_visible()

    def close(self):
        self.browser.close()
        self.driver.stop()
        self.server.kill()
        self.server.wait()


def prepare(folder, fixture):
    """The fictional projects with two chats in the open one, each with one answered question."""
    from example.dashboard import fixture as example
    from rockflow import workspace
    home = example.create(folder / "projects")
    ws = workspace.Workspace(home)
    index = home / "conversations.json"
    for title, request in fixture["chats"].items():
        if index.exists() and json.loads(index.read_text(encoding="utf-8"))["conversations"]:
            time.sleep(1.1)  # Records carry whole seconds, and the newest chat is the one that opens.
        key = ws.create_conversation(fixture["open"])["id"]
        ws.send(key, request)
        data = json.loads(index.read_text(encoding="utf-8"))
        next(row for row in data["conversations"] if row["id"] == key)["title"] = title
        index.write_text(json.dumps(data), encoding="utf-8")
    return home, [project["name"] for project in ws.projects()]


def observe(make, fixture, names):
    """The probe's report. Every control is operated on a page of its own, opened fresh."""
    def on(action):
        page = make()
        try:
            return action(page)
        finally:
            page.close()

    def elements(page):
        shown, found, ids = page.shown(), [], dict([(label, name) for name, label in CONTROLS] + [(fixture["open"], PROJECTS)])
        for text, row in shown:
            if text == "RockFlow":
                found.append(dict(id="rockflow-title", role="title", label=text, region="", row=row))
            elif text in ("Automaticopen", "Automatic"):  # What it shows here, with the arrow's name.
                found.append(dict(id="model", role="menu", label=MODEL, region="", row=row))
            elif text in ids:
                found.append(dict(id=ids[text], role="button", label=text, region="", row=row))
            elif text in names:
                found.append(dict(id="shortcut-" + re.sub(r"[^a-z0-9]+", "-", text.lower()), role="button", label=text,
                                  region=SHORTCUTS, row=row))
            else:  # Anything else that can be pressed, so that nothing comes or goes unseen.
                name = "other-" + (re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "button")
                number = sum(row["id"].startswith(name) for row in found)
                found.append(dict(id=name + (f"-{number + 1}" if number else ""), role="button", label=text[:200],
                                  region="Rest of the page", row=row))
        return found

    def switch(page):
        before = dict(current=page.project(), offered=page.menu(fixture["open"]))
        page.press(fixture["switch_to"], fixture["open"])
        return dict(before=before, after=dict(current=page.project(), offered=page.menu(fixture["switch_to"])))

    def home(page):
        before = page.board()
        page.press("RockFlow")
        return dict(before={"board": before}, after={"board": page.board()})

    def settings(page):
        before = page.settings()
        page.press("Settings")
        opened = page.settings()
        sections = {name: page.section(name) for name in SECTIONS if opened and page.offers(name)}
        return dict(before={"settings": before}, after={"settings": opened, "sections": sections})

    def leave(page):
        before, entries = page.chat(), page.menu("Chats")
        page.press(next(title for title in fixture["chats"] if title != before), "Chats")
        return dict(before={"chat": before}, after={"chat": page.chat(), "listed": len(entries)})

    def reviews(page):
        def opened():
            return page.page.get_by_role("heading", name="Reviews", exact=True).is_visible()

        before = opened()
        page.press("Reviews")
        return dict(before={"reviews": before}, after={"reviews": opened()})

    def model(page):
        menu = page.page.locator('[data-testid="stSelectbox"]').filter(has_text="Automatic")

        def chosen():
            return menu.first.inner_text().split("\n")[-1] if menu.count() else "another"

        before = chosen()
        menu.first.locator('[data-baseweb="select"]').click()
        offered = page.page.get_by_role("option")
        offered.first.wait_for()
        names = offered.all_inner_texts()
        other = [at for at, name in enumerate(names) if name != "Automatic"]
        if other:  # Without another one there is nothing to choose, and what is chosen stays.
            offered.nth(other[0]).click()
            page.settle()
        return dict(before={"model": before}, after={"model": chosen(), "offered": names})

    def fresh(page):
        before = page.chat()
        page.press("New chat")
        return dict(before={"chat": before}, after={"chat": page.chat()})

    listed = on(elements)
    present = {row["id"] for row in listed}
    actions = {name: on(action) for name, action in (
        (PROJECTS, switch), ("chats", leave), ("new-chat", fresh), ("settings", settings),
        ("reviews", reviews), ("model", model), ("rockflow-title", home)) if name in present}
    return dict(fixture=FIXTURE, elements=listed, actions=actions)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--browser", metavar="CHROMIUM", help="Use this Chromium")
    browser = parser.parse_args().browser
    fixture = json.loads((ROOT / FIXTURE).read_text(encoding="utf-8"))
    folder = Path(tempfile.mkdtemp(prefix="rockflow-probe-"))
    try:
        home, names = prepare(folder, fixture)
        os.environ["ROCKFLOW_DASHBOARD_HOME"] = str(home)
        report = observe(lambda: Browser(home, fixture, names, browser), fixture, names)
    except Unavailable as exc:
        report = {"unavailable": str(exc)}
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("ROCKFLOW_UI_PROBE " + json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
