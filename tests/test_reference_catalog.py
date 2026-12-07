"""Guards for the reference catalog under reference/rockflow (no browser, no Streamlit, no Git).

The catalog is documentation and exact copies of outside material. The application never loads it. These checks keep
it usable and public-safe: every local link and heading anchor resolves, the digest recorded for the Steady Polish
patch is the digest of the file, the index still points at its two companion documents, and nothing in the prose
looks like a mailbox or a path on someone's machine.
"""
import hashlib
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / "reference" / "rockflow"
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
HEADING = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$", re.M)


def documents():
    return sorted(CATALOG.rglob("*.md"))


def slug(heading):
    """GitHub's heading anchor: lower case, punctuation dropped, spaces to hyphens."""
    text = re.sub(r"[^a-z0-9 _-]", "", heading.replace("`", "").lower())
    return text.replace(" ", "-")


def anchors(path):
    text = path.read_text(encoding="utf-8")
    seen, found = {}, set()
    for heading in HEADING.findall(text):
        base = slug(heading)
        count = seen.get(base, 0)
        seen[base] = count + 1
        found.add(base if not count else "%s-%d" % (base, count))
    return found


class ReferenceCatalogTests(unittest.TestCase):
    def test_the_catalog_has_documents_to_check(self):
        names = {path.relative_to(CATALOG).as_posix() for path in documents()}
        for expected in ("README.md", "inventory.md", "held/README.md", "claude/c2-steady-polish/README.md"):
            self.assertIn(expected, names)

    def test_every_local_link_and_anchor_resolves(self):
        for doc in documents():
            for target in LINK.findall(doc.read_text(encoding="utf-8")):
                if re.match(r"(?:https?:|mailto:)", target):
                    continue
                location, _, fragment = target.partition("#")
                resolved = (doc.parent / location).resolve() if location else doc
                with self.subTest(document=doc.relative_to(ROOT).as_posix(), link=target):
                    self.assertTrue(resolved.exists(), "the link target does not exist")
                    if fragment and resolved.suffix == ".md":
                        self.assertIn(fragment, anchors(resolved), "the heading anchor does not exist")

    def test_the_recorded_patch_digest_is_the_digest_of_the_patch(self):
        notes = (CATALOG / "claude" / "c2-steady-polish" / "README.md").read_text(encoding="utf-8")
        recorded = re.search(r"Patch SHA-256 `([0-9a-f]{64})`", notes)
        self.assertIsNotNone(recorded, "the notes no longer record the patch's SHA-256")
        patch = (CATALOG / "claude" / "c2-steady-polish" / "rockflow-c2-steady-polish-public.patch").read_bytes()
        self.assertEqual(recorded.group(1), hashlib.sha256(patch).hexdigest())

    def test_the_index_points_at_its_companion_documents(self):
        index = (CATALOG / "README.md").read_text(encoding="utf-8")
        for target in ("inventory.md", "held/README.md"):
            self.assertIn("](%s" % target, index, "the catalog index must link " + target)
        held = (CATALOG / "held" / "README.md").read_text(encoding="utf-8")
        for branch in ("regression-testing", "regression-hardening", "regression-studio-pilot"):
            self.assertIn("review/rockflow-" + branch, held, "the held note must name the pilot branch " + branch)

    def test_prose_names_no_mailbox_or_local_path(self):
        for doc in documents():
            text = doc.read_text(encoding="utf-8")
            with self.subTest(document=doc.relative_to(ROOT).as_posix()):
                self.assertNotRegex(text, r"[\w.+-]+@[\w-]+\.[\w.]+", "no e-mail addresses")
                self.assertNotRegex(text, r"(?:/home/|/Users/|/root/|/tmp/|[A-Za-z]:\\)", "no local paths")


if __name__ == "__main__":
    unittest.main()
