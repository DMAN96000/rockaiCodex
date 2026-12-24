"""RockFlow's own UI probe: what the dashboard's header shows, on which row, and what operating each control does.

    python tests/ui_probe_dashboard.py                     # the page as Streamlit lays it out
    python tests/ui_probe_dashboard.py --browser CHROMIUM  # the same page, measured in a real browser

Register it as the project's one "ui_probe" check (see INTEGRATION.md). It starts the dashboard beside it on the
fictional example projects, with the conversations of tests/fixtures/dashboard_header.json, and prints one
ROCKFLOW_UI_PROBE line. It reads no source text. Controls are found by the label a person sees, so a control that is
renamed, dropped or rendered twice is reported as such. Without --browser a row is a horizontal container of the
layout Streamlit sends to the page; with it, a row is measured from the boxes the browser draws.
"""
import argparse
import atexit
import html
import json
import os
from pathlib import Path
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
CONTROLS = (("all-projects", "All projects"), ("settings", "Settings"), ("history", "History"), ("chats", "Chats"),
            ("new-chat", "New Chat"), ("run-panel-toggle", "Run panel"))
SHORTCUTS = "Project shortcuts"


class ProbeError(RuntimeError):
    pass


def one(found, what):
    if len(found) != 1:
        raise ProbeError(f"{what}: {len(found)} are shown, not one")
    return found[0]


def plain(text):
    """Text as shown: without tags, Markdown escapes and emphasis."""
    return " ".join(re.sub(r"\\([^\w\s])", r"\1", html.unescape(re.sub(r"<[^>]*>", "", text))).replace("**", "").split())


class Layout:
    """The page Streamlit sends, read and operated through its own test client."""

    def __init__(self, home, fixture, names):
        from streamlit.testing.v1 import AppTest
        self.fixture, self.names = fixture, names
        self.page = AppTest.from_file(str(APP), default_timeout=60)
        self.run(self.page)

    def run(self, action):
        action.run()
        if self.page.exception:
            raise ProbeError("the dashboard raised: " + str(self.page.exception[0].value))

    def items(self):
        """(kind, text, node, row, popover label) in reading order. Entries of a menu belong to that menu."""
        rows, found = {}, []

        def horizontal(node):
            proto = getattr(node, "proto", None)
            return node.type == "flex_container" and proto.flex_container.direction == proto.flex_container.HORIZONTAL

        def walk(node, row, menu):
            children = list(getattr(node, "children", {}).values())
            if node.type in ("main", "root"):
                pass
            elif horizontal(node):
                row = row or id(node)
            elif node.type == "flex_container" and len(children) != 1:
                row = None  # A column of several things, even inside a row: each of them starts its own.
            elif node.type == "popover":
                label = plain(node.proto.popover.label)
                found.append(("button", label, node, row or id(node), menu))
                menu = label
            if node.type == "button":
                found.append(("button", plain(node.label), node, row or id(node), menu))
            elif node.type == "html":
                found.append(("text", plain(node.proto.body), node, row or id(node), menu))
            elif node.type in ("caption", "subheader"):
                found.append((node.type, plain(node.value), node, row or id(node), menu))
            for child in children:
                walk(child, row, menu)

        walk(self.page._tree, None, None)
        return [(kind, text, node, rows.setdefault(row, len(rows)), menu) for kind, text, node, row, menu in found]

    def shown(self):
        """The header's visible texts and buttons: [(kind, text, row)]. The compact twin of the Run panel button is
        rendered beside it and shown instead of it on narrow pages, so the two count once."""
        listed, seen = [], set()
        for kind, text, _, row, menu in self.items():
            if menu is None and kind in ("button", "text") and (kind, text, row) not in seen:
                seen.add((kind, text, row))
                listed.append((kind, text, row))
        return listed

    def press(self, label, menu=None):
        found = [node for kind, text, node, _, inside in self.items()
                 if kind == "button" and inside == menu and node.type == "button" and text == label]
        if label == "Run panel":
            found = found[:1]
        self.run(one(found, f"The button {label}" + (f" in {menu}" if menu else "")).click())

    def menu(self, label):
        one([1 for kind, text, _, _, menu in self.items() if kind == "button" and text == label and menu is None], label)
        return [(kind, text) for kind, text, _, _, menu in self.items() if menu == label]

    def panel(self):
        return any(kind == "subheader" and text == "Run" for kind, text, *_ in self.items())

    def settings(self):
        buttons = [text for kind, text, _, _, menu in self.items() if kind == "button" and menu is None]
        return all(name in buttons for name in ("Projects", "Models", "Appearance", "Close"))

    def close(self):
        pass


# A button's text without the name of its icon.
WORDS = """const words = node => {
                const copy = node.cloneNode(true);
                copy.querySelectorAll('[data-testid="stIconMaterial"]').forEach(icon => icon.remove());
                return copy.textContent.replace(/\\s+/g, ' ').trim();
            };"""


class Browser:
    """The same page in Chromium: positions are the boxes it draws, and controls are clicked with the mouse."""

    def __init__(self, home, fixture, names, executable):
        from playwright.sync_api import sync_playwright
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
        self.driver = sync_playwright().start()
        self.browser = self.driver.chromium.launch(executable_path=executable, args=["--no-sandbox"])
        self.page = self.browser.new_page(viewport={"width": 1440, "height": 900})
        self.page.set_default_timeout(20000)
        self.page.goto(self.url)
        self.settle()

    def settle(self):
        self.page.locator("button:visible", has_text="New Chat").wait_for()
        self.page.wait_for_function(
            "() => document.querySelector('[data-testid=stApp]').dataset.testScriptState === 'notRunning'")
        self.page.wait_for_timeout(400)
        self.page.locator('[data-testid="stApp"][data-test-script-state="notRunning"]').wait_for()

    def boxes(self):
        texts = ["RockFlow", "New chat"] + list(self.fixture["chats"])
        return self.page.evaluate("""(texts) => {
            """ + WORDS + """
            const found = [];
            for (const node of document.querySelectorAll('button, [data-testid="stHtml"] *')) {
                const box = node.getBoundingClientRect(), button = node.tagName === 'BUTTON';
                if (!box.width || !box.height || getComputedStyle(node).visibility === 'hidden') continue;
                if (node.closest('[data-testid="stPopoverBody"]')) continue;
                const text = words(node);
                if (button || texts.includes(text) && !node.children.length)
                    found.push({kind: button ? 'button' : 'text', text, x: box.x, y: box.y + box.height / 2});
            }
            return found;
        }""", texts)

    def shown(self):
        rows, listed = [], []
        for item in sorted(self.boxes(), key=lambda item: item["y"]):
            if not rows or item["y"] - rows[-1][0]["y"] > 12:
                rows.append([])
            rows[-1].append(item)
        for number, row in enumerate(rows):
            listed += [(item["kind"], item["text"], number) for item in sorted(row, key=lambda item: item["x"])]
        return listed

    def click(self, label, within="body"):
        """Click, with the mouse, the one visible button with this text."""
        found = self.page.evaluate("""([label, within]) => {
            """ + WORDS + """
            return [...document.querySelectorAll('button')].map((node, at) => [node, at]).filter(([node]) =>
                node.closest(within) && node.getBoundingClientRect().width && words(node) === label).map(([_, at]) => at);
        }""", [label, within])
        self.page.locator("button").nth(one(found, f"The button {label}")).click()

    def open(self, label):
        body = self.page.locator('[data-testid="stPopoverBody"]:visible')
        if body.count():  # Choosing an entry leaves its menu open, and a click on the button would only close it.
            self.page.keyboard.press("Escape")
            body.wait_for(state="hidden")
        self.click(label)
        body.get_by_role("button").first.wait_for()  # The menu is shown a moment before its entries.
        if label == "All projects":
            body.locator('[data-testid="stCaptionContainer"]').wait_for()
        return body

    def press(self, label, menu=None):
        if menu:
            self.open(menu)
            self.click(label, '[data-testid="stPopoverBody"]')
        else:
            self.click(label)
        self.settle()

    def menu(self, label):
        body = self.open(label)
        found = [("button", plain(text)) for text in body.get_by_role("button").all_inner_texts()]
        found += [("caption", plain(text)) for text in body.locator('[data-testid="stCaptionContainer"]').all_inner_texts()]
        self.page.keyboard.press("Escape")
        body.wait_for(state="hidden")
        return found

    def panel(self):
        return self.page.get_by_role("heading", name="Run", exact=True).is_visible()

    def settings(self):
        shown = [text for kind, text, _ in self.shown()]
        return all(name in shown for name in ("Projects", "Models", "Appearance", "Close"))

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
    titles = ["New chat"] + list(fixture["chats"])

    def on(action):
        page = make()
        try:
            return action(page)
        finally:
            page.close()

    def chat(page):
        return one([text for kind, text, _ in page.shown() if kind == "text" and text in titles],
                   "The chat title")

    def projects(page):
        entries = page.menu("All projects")
        current = one([text for kind, text in entries if kind == "caption"], "The current project")
        return {"current": current, "offered": [text for kind, text in entries if kind == "button"]}

    def elements(page):
        shown, found, ids = page.shown(), [], dict((label, name) for name, label in CONTROLS)
        for kind, text, row in shown:
            if kind == "text" and text == "RockFlow":
                found.append(dict(id="rockflow-title", role="title", label=text, region="", row=row))
            elif kind == "text" and text in titles:
                found.append(dict(id="chat-title", role="title", label=text, region="", row=row))
            elif kind == "button" and text in ids:
                found.append(dict(id=ids[text], role="button", label=text, region="", row=row))
            elif kind == "button" and text in names:
                found.append(dict(id="shortcut-" + re.sub(r"[^a-z0-9]+", "-", text.lower()), role="button", label=text,
                                  region=SHORTCUTS, row=row))
        return found

    def switch(page):
        before = projects(page)
        page.press(fixture["switch_to"], "All projects")
        return dict(before=before, after=projects(page))

    def settings(page):
        before = page.settings()
        page.press("Settings")
        return dict(before={"settings": before}, after={"settings": page.settings()})

    def leave(menu):
        def action(page):
            before = chat(page)
            other = next(title for title in fixture["chats"] if title != before)
            entries = [text for kind, text in page.menu(menu) if kind == "button"]
            page.press(other if menu == "Chats" else entries[-2], menu)  # History lists tasks, then Notes.
            return dict(before={"chat": before}, after={"chat": chat(page), "listed": len(entries)})
        return action

    def fresh(page):
        before = chat(page)
        page.press("New Chat")
        return dict(before={"chat": before}, after={"chat": chat(page)})

    def panel(page):
        before = page.panel()
        page.press("Run panel")
        first = page.panel()
        page.press("Run panel")
        return dict(before={"run panel": before}, after={"run panel": first, "pressed again": page.panel()})

    listed = on(elements)
    present = {row["id"] for row in listed}
    actions = {name: on(action) for name, action in (
        ("all-projects", switch), ("settings", settings), ("history", leave("History")), ("chats", leave("Chats")),
        ("new-chat", fresh), ("run-panel-toggle", panel)) if name in present}
    return dict(fixture=FIXTURE, elements=listed, actions=actions)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--browser", metavar="CHROMIUM", help="Measure in this Chromium. Needs Playwright")
    browser = parser.parse_args().browser
    fixture = json.loads((ROOT / FIXTURE).read_text(encoding="utf-8"))
    folder = Path(tempfile.mkdtemp(prefix="rockflow-probe-"))
    try:
        home, names = prepare(folder, fixture)
        os.environ["ROCKFLOW_DASHBOARD_HOME"] = str(home)
        report = observe(lambda: Browser(home, fixture, names, browser) if browser else Layout(home, fixture, names),
                         fixture, names)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("ROCKFLOW_UI_PROBE " + json.dumps(report), flush=True)


if __name__ == "__main__":
    main()
