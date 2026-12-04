"""Guards for the A/B/C and C1-C5 dashboard layout prototypes in design/dashboard/layouts (no browser, no Streamlit).

The prototype is one self-contained HTML file with fictional data. These checks keep it honest: it
stays offline and stateless, its palettes are the real ones from theme.py, it still offers the original
three layouts, the five C variants and the engine's own status wording, it never implies that
unregistering a project deletes files, and it carries nothing that looks like private data.
The browser walkthroughs (walkthrough.cjs for A/B/C, walkthrough-c.cjs for C1-C5) cover behavior; they
need Node and Playwright and are not run here.
"""
import ast
import json
from pathlib import Path
import re
import unittest

from rockflow.dashboard import theme
from rockflow.workspace import STATUS_LABELS

ROOT = Path(__file__).resolve().parent.parent
LAYOUTS = ROOT / "design" / "dashboard" / "layouts"
PAGE = LAYOUTS / "index.html"


def page():
    return PAGE.read_text(encoding="utf-8")


def embedded_theme():
    found = re.search(r'<script type="application/json" id="rf-theme">(.*?)</script>', page(), re.S)
    return json.loads(found.group(1))


class LayoutPrototypeTests(unittest.TestCase):
    def test_page_is_self_contained_and_stateless(self):
        text = page()
        self.assertNotRegex(text, r"https?://", "the prototype must not reference any URL")
        self.assertNotRegex(text, r"<(?:link|img|iframe|embed|object)\b[^>]*\b(?:src|href)=", "no external resources")
        self.assertNotRegex(text, r"<script[^>]*\bsrc=", "no external scripts")
        for forbidden in ("fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket", "localStorage", "sessionStorage",
                          "document.cookie", "indexedDB", "import("):
            self.assertNotIn(forbidden, text, forbidden + " would make the prototype do real work or store data")

    def test_embedded_palettes_match_theme_py(self):
        embedded = embedded_theme()
        self.assertEqual(embedded["presets"], theme.PRESETS,
                         "the embedded presets drifted from rockflow.dashboard.theme.PRESETS")
        self.assertEqual(embedded["accents"], theme.ACCENTS,
                         "the embedded accents drifted from rockflow.dashboard.theme.ACCENTS")

    def test_original_layouts_and_the_c_variants_exist(self):
        text = page()
        self.assertEqual(sorted(re.findall(r'data-h="layout" data-v="(\w+)"', text)),
                         ["a", "b", "c", "c1", "c2", "c3", "c4", "c5"])
        self.assertIn(
            "const LAYOUTS = {a: layoutA, b: layoutB, c: layoutC, c1: layoutC1, c2: layoutC2, c3: layoutC3, "
            "c4: layoutC4, c5: layoutC5};", text)
        self.assertIn("const CVS = ['c1', 'c2', 'c3', 'c4', 'c5'];", text)
        for label in ("New Chat", "Chats", "History", "All projects", "Settings", "Continue", "Open the full prompt"):
            self.assertIn(label, text)
        self.assertLess(text.index("New Chat"), text.index("Chats"), "New Chat comes before Chats")

    def test_settings_stay_simple_and_never_imply_deleting_files(self):
        text = page()
        self.assertIn("Nothing is deleted", text, "the Unregister dialog must say project files stay")
        # Unregister only removes a project from the list; no wording may suggest it removes files.
        for implied in ("will be deleted", "Delete project", "Delete files", "Delete repository", "permanently"):
            self.assertNotIn(implied, text, implied + " would imply Unregister removes files")
        # The row actions are exactly Edit and Unregister, in that order.
        row = re.search(r'aria-label="Edit \$\{esc\(p\.name\)\}">Edit</button>\s*<button class="sx-act quiet" '
                        r'data-act="unreg"[^>]*>Unregister</button></span>', text)
        self.assertIsNotNone(row, "a project row offers Edit then Unregister and nothing else")
        # No secret entry: the prototype has no password field and no key/token inputs.
        self.assertNotRegex(text, r'type="password"')
        self.assertNotRegex(text, r"(?i)fld\('[^']*\b(?:api key|secret|password|credential|access token|auth token)\b")

    def test_status_wording_comes_from_the_engine(self):
        text = page()
        for key, label in STATUS_LABELS.items():
            self.assertIn(label, text, "the engine's label for %r is missing from the prototype" % key)

    def test_scenario_is_fictional_and_large_enough(self):
        text = page()
        names = re.findall(r"name: '([^']+)'", text.split("const PROJECTS", 1)[1].split("];", 1)[0])
        self.assertGreaterEqual(len(names), 4)
        self.assertEqual(
            set(names), {"Pantry Planner", "Reading Room", "Tide Tables", "Seed Catalog", "Kite Club Signup"})
        # Fictional paths only; nothing that looks like a real host, user directory or credential.
        self.assertNotRegex(text, r"/(?:home|Users|root)/", "no real home directories")
        self.assertNotRegex(text, r"(?i)\b(?:api[_-]?key|secret|password|bearer)\s*[:=]\s*['\"]\w{8,}")
        self.assertNotRegex(text, r"[\w.+-]+@[\w-]+\.[\w.]+", "no e-mail addresses")

    def test_python_here_parses_on_python_39(self):
        for path in [Path(__file__)] + sorted(LAYOUTS.glob("*.py")):
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path), feature_version=(3, 9))


if __name__ == "__main__":
    unittest.main()
