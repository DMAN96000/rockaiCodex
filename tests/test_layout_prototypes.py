"""Guards for the A/B/C and C1-C5 dashboard layout prototype kept as a reference (no browser, no Streamlit).

The prototype, reference/rockflow/claude/c2-layouts/prototype.html, is one self-contained HTML file with
fictional data. The application never loads it. These checks keep the reference honest: it stays offline and
stateless, its palettes are the real ones from theme.py, it still offers the original three layouts, the five C
variants and the engine's own status wording, it never implies that unregistering a project deletes files, and it
carries nothing that looks like private data.

Source: tests/test_layout_prototypes.py of review/c2-dashboard-prototype at 01c5a63321a2ac3425b5805d0abbaba11fc825c4.
Only the path of the page changed (design/dashboard/layouts/index.html is now the catalog's prototype.html, the same
Git blob) and this note. The assertions are unchanged. The browser walkthroughs that cover its behavior need Node and
Playwright and stay with that commit; they are not run here.
"""
import ast
import json
from pathlib import Path
import re
import unittest

from rockflow.dashboard import theme
from rockflow.workspace import STATUS_LABELS

ROOT = Path(__file__).resolve().parent.parent
LAYOUTS = ROOT / "reference" / "rockflow" / "claude" / "c2-layouts"
PAGE = LAYOUTS / "prototype.html"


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

    def test_c2_refinements_are_wired_and_the_accept_dialog_is_untouched(self):
        # Static guards only; the browser walkthrough (walkthrough-c.cjs, section "C2 refined") proves behavior.
        text = page()
        self.assertIn('<div class="cv-bar" role="group" aria-label="Conversation">', text,
                      "New Chat, Chats and History live in a labelled bar inside the conversation pane")
        self.assertIn("const r2 = S.layout === 'c2' ? '' :", text, "C2's app header no longer carries the New Chat row")
        self.assertIn("${S.layout === 'c2' ? c2Bar(chat) : ''}", text, "C2 renders New Chat in the conversation bar")
        self.assertNotIn("cv-rail-foot", text, "Details moved out of the empty rail footer into the Run header")
        self.assertIn("${cvPH('Run', det)}", text, "the Details button sits in the Run panel header")
        for wired in ("function cvOutside(", "function cvDetailsGone(", "const dropped = isCV() && cvOutside(e);",
                      "'cv-drawer-close'", "if (S.layout === 'c2') S.cv.drawer = false;"):
            self.assertIn(wired, text, wired + " is how Details dismisses itself")
        self.assertIn("aria-label=\"Close ${mode === 'settings' ? 'Settings' : 'Details'}\"", text)
        # Safeguard: the Accept confirmation is its own dialog. Dismissing Details must never count a click in it
        # as "outside", and its wording and explicit confirm button must not change.
        self.assertIn(".cv-drawer, #overlay, #toast, .pop", text, "dialogs, notices and menus are not 'outside' Details")
        for accept in ("Nothing is merged, rewritten or pushed.", 'data-act="accept-confirm"',
                       "This prototype never accepts anything."):
            self.assertIn(accept, text)

    def test_python_here_parses_on_python_39(self):
        for path in [Path(__file__)] + sorted(LAYOUTS.glob("*.py")):
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path), feature_version=(3, 9))


if __name__ == "__main__":
    unittest.main()
