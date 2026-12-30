"""The helper that tries the public change on a copy of someone's own checkout, on small fictional repositories."""
import base64
import contextlib
import hashlib
import importlib.util
import io
import json
import lzma
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "rockflow_offline_integration.py"

PAGE = "title = 'Board'\n\n\ndef header():\n    return title\n\n\ndef limit():\n    return 1800\n\n\ndef footer():\n    return 'end'\n"
PUBLIC_PAGE = PAGE.replace("'Board'", "'One row'")
CORE = ("class Settings:\n    @classmethod\n    def parse(cls, raw, base):\n        self = cls()\n        self.checks = []\n"
        "        for row in raw['checks']:\n            assert row['timeout'] <= 1800\n"
        "            self.checks.append(type('Check', (), row))\n        return self\n")
SMOKE = "import rockflow.page\nraise SystemExit(0 if rockflow.page.header() else 1)\n"
TEST = ("import unittest\nfrom rockflow import page\n\n\nclass Header(unittest.TestCase):\n"
        "    def test_it_is_one_row(self):\n        self.assertEqual(page.header(), 'One row')\n")
BASE = {"rockflow/__init__.py": "", "rockflow/page.py": PAGE, "rockflow/core.py": CORE, "scripts/__init__.py": "",
        "scripts/smoke.py": SMOKE, "README.md": "Board\n"}


def load():
    spec = importlib.util.spec_from_file_location("offline_integration", str(HELPER))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Checkout(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name).resolve()
        self.repo = self.home / "local"
        self.repo.mkdir()
        self.git("init", "-q")
        self.start = self.commit(BASE)
        self.helper = load()
        self.blobs = {path: self.git("rev-parse", self.start + ":" + path) for path in BASE if path != "README.md"}
        for name, value in (("FOUNDATION", self.start), ("TARGETED", ["test_header"]), ("TARGETED_COUNT", 1)):
            setattr(self.helper, name, value)
        self.carry([], {"rockflow/page.py": [PAGE, PUBLIC_PAGE], "tests/test_header.py": [None, TEST]})

    def carry(self, versions, files):
        """The helper holds these public files: the text of each at the foundation, at each of these versions and in the new one."""
        texts = [text for text in dict.fromkeys(text for row in files.values() for text in row) if text is not None]
        raw = json.dumps({"files": {path: ["100644", *(None if text is None else texts.index(text) for text in row)] for path, row in files.items()},
                          "texts": texts, "foundation": self.blobs}).encode()
        for name, value in (("PAYLOAD", base64.b64encode(lzma.compress(raw)).decode()), ("PAYLOAD_SHA256", hashlib.sha256(raw).hexdigest()),
                            ("VERSIONS", versions)):
            setattr(self.helper, name, value)

    def git(self, *words):
        env = dict(os.environ, HOME=str(self.home), GIT_CONFIG_NOSYSTEM="1")
        return subprocess.run(["git", "-c", "user.name=Local", "-c", "user.email=local@example.invalid", *words], cwd=str(self.repo),
                              env=env, check=True, stdout=subprocess.PIPE, universal_newlines=True).stdout.strip()

    def commit(self, files):
        for path, text in files.items():
            (self.repo / path).parent.mkdir(parents=True, exist_ok=True)
            (self.repo / path).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "work")
        return self.git("rev-parse", "HEAD")

    def branch(self, name, start, files):
        self.git("checkout", "-q", "-b", name, start)
        return self.commit(files)

    def run_helper(self, *words, sha=None, repo=None):
        """Exit code, all output, the folder it made. The checkout must be as it was, whatever happened."""
        before = (self.git("show-ref"), self.git("rev-parse", "HEAD"), self.git("status", "--porcelain"), self.git("ls-files", "-s"))
        out, made = io.StringIO(), len(list(self.home.glob("rockflow-offline-*")))
        with patch.object(tempfile, "tempdir", str(self.home)), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = self.helper.main(["--repo", str(repo or self.repo), "--expected-local-sha", sha or before[1], *words])
        self.assertEqual((self.git("show-ref"), self.git("rev-parse", "HEAD"), self.git("status", "--porcelain"),
                          self.git("ls-files", "-s")), before)
        folders = sorted(self.home.glob("rockflow-offline-*"), key=lambda path: path.stat().st_mtime_ns)
        self.assertEqual(len(folders), made + 1)
        self.folder = next(path for path in folders if str(path) in out.getvalue())
        return code, out.getvalue()

    def shown(self, path):
        return (self.folder / "checkout" / path).read_text()

    def evidence(self):
        return json.loads((self.folder / "evidence.json").read_text())


class Baselines(Checkout):
    def test_newer_local_work_on_the_foundation_is_kept(self):
        longer = PAGE.replace("1800", "3600")
        self.commit({"rockflow/page.py": longer, "rockflow/private_adapter.py": "kept = True\n"})
        code, out = self.run_helper()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.shown("rockflow/page.py"), longer.replace("'Board'", "'One row'"))
        self.assertEqual(self.shown("rockflow/private_adapter.py"), "kept = True\n")
        seen = self.evidence()
        self.assertEqual((seen["result"], seen["foundation"], seen["targeted_tests"]["ran"]), ("passed", "it is an ancestor", 1))
        self.assertEqual(seen["changed_paths"], ["rockflow/page.py", "tests/test_header.py"])

    def test_a_diverged_checkout_needs_the_commit_that_holds_the_foundation(self):
        self.git("checkout", "-q", "--orphan", "older")
        self.git("rm", "-rfq", ".")
        older = self.commit({"README.md": "Board\n"})
        integration = self.branch("integration", older, dict(BASE, **{"rockflow/studio.py": "a = 1\n"}))
        newer = self.branch("development", older, {"notes.txt": "newer work\n"})
        code, out = self.run_helper()
        self.assertEqual(code, 1, out)
        self.assertIn("--also-merge", out)
        code, out = self.run_helper("--also-merge", integration)
        self.assertEqual(code, 0, out)
        self.assertEqual([self.shown(path) for path in ("notes.txt", "rockflow/studio.py")], ["newer work\n", "a = 1\n"])
        self.assertIn("by content, not by history", out)
        self.assertEqual((self.evidence()["pinned_commit"], self.evidence()["also_merged"]), (newer, [integration]))

    def test_two_local_commits_that_conflict_name_every_file_at_once(self):
        integration = self.branch("integration", self.start, {
            "README.md": "Studio\n", "rockflow/core.py": CORE + "# integration\n", "rockflow/page.py": PAGE.replace("'Board'", "'Ours'")})
        self.branch("development", self.start, {"README.md": "Development\n", "rockflow/core.py": CORE + "# development\n"})
        code, out = self.run_helper("--also-merge", integration)
        self.assertEqual(code, 3, out)
        between, public = out.split("Files the public change would then conflict with")
        self.assertRegex(between, r"\(2\):\n  README.md: both changed it; lines 1 of the pinned commit\n  rockflow/core.py: both changed it; "
                                  r"lines \d+ of the pinned commit\n$")
        self.assertIn("(1):\n  rockflow/page.py\n", public)
        self.assertNotIn("Development", out)  # Names only.
        self.assertFalse((self.folder / "evidence.json").exists())

    def test_a_conflict_with_the_public_change_is_resolved_by_hand_and_then_checked(self):
        self.commit({"rockflow/page.py": PAGE.replace("'Board'", "'Ours'"), "tests/test_header.py": "mine = 1\n"})
        code, out = self.run_helper()
        self.assertEqual(code, 3, out)
        self.assertIn("(2):\n  rockflow/page.py\n  tests/test_header.py\n", out)
        self.assertIn("title = 'Ours'", self.git("show", "HEAD:rockflow/page.py"))
        copy, own = self.folder / "checkout", self.repo
        self.repo = copy
        unresolved = self.commit({})
        code, out = self.run_helper("--resolved", sha=unresolved)
        self.assertEqual(code, 1, out)
        self.assertIn("Conflict markers are still in (2)", out)
        self.commit({"rockflow/page.py": PUBLIC_PAGE + "# mine\n", "tests/test_header.py": TEST})
        code, out = self.run_helper("--resolved")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.evidence()["resolved_by_hand"])
        self.repo = own

    def test_commits_without_shared_history_are_compared_with_the_public_files(self):
        self.git("checkout", "-q", "--orphan", "other")
        self.commit(dict(BASE, **{"rockflow/page.py": PAGE + "# mine\n"}))
        code, out = self.run_helper("--also-merge", self.start)
        self.assertEqual(code, 0, out)
        self.assertIn("Your two commits have no commit in common.", out)
        self.assertEqual(self.shown("rockflow/page.py"), PUBLIC_PAGE + "# mine\n")


def page(title="Board", limit=1800, end="end"):
    return PAGE.replace("'Board'", "'%s'" % title).replace("1800", str(limit)).replace("'end'", "'%s'" % end)


class InstalledVersions(Checkout):
    """The checkout already holds a newer public version than the foundation, as files and without its commits."""
    OLDER, NEWER = "1" * 40, "2" * 40
    STYLE = ["".join("color-%d: %d;\n" % (n, version if n in (3, 40) else 0) for n in range(60)) for version in range(4)]

    def setUp(self):
        super().setUp()
        self.files = {"rockflow/page.py": [PAGE, page("Two rows"), page("Two rows", 2400), page("One row", 2400)],
                      "rockflow/style.css": self.STYLE, "tests/test_header.py": [None, "old = 1\n", "old = 2\n", TEST],
                      "rockflow/brief.py": [None, "gone = 1\n", None, None]}
        self.carry([self.OLDER, self.NEWER], self.files)

    def install(self, at, **changed):
        """That public version, committed as if it were local work, with these files as given instead. None leaves one out."""
        rows = {path: row[at] for path, row in self.files.items()}
        rows.update({{"page": "rockflow/page.py", "style": "rockflow/style.css", "test": "tests/test_header.py"}[key]: text
                     for key, text in changed.items()})
        return self.commit({path: text for path, text in rows.items() if text is not None})

    def test_local_edits_elsewhere_merge_cleanly_on_each_version(self):
        for at, sha in ((1, self.OLDER), (2, self.NEWER)):
            with self.subTest(at):
                self.git("checkout", "-q", "-B", "work-%d" % at, self.start)
                style = self.STYLE[at].replace("color-20: 0;", "color-20: mine;") + "/* mine */\n"
                self.install(at, style=style, page=self.files["rockflow/page.py"][at].replace("'end'", "'my end'"))
                code, out = self.run_helper()
                self.assertEqual(code, 0, out)
                self.assertIn("built on the public version " + sha + ": by content, not by history", out)
                self.assertEqual(self.shown("rockflow/style.css"), self.STYLE[3].replace("color-20: 0;", "color-20: mine;") + "/* mine */\n")
                self.assertEqual(self.shown("rockflow/page.py"), page("One row", 2400, "my end"))
                self.assertEqual(self.shown("tests/test_header.py"), TEST)
                self.assertFalse((self.folder / "checkout/rockflow/brief.py").exists())
                self.assertEqual(self.evidence()["built_on"], {"version": sha, "other_files": {}})

    def test_an_overlap_names_only_its_file(self):
        self.install(2, style=self.STYLE[2].replace("color-3: 2;", "color-3: mine;"), page=page("Two rows", 2400, "my end"))
        code, out = self.run_helper()
        self.assertEqual(code, 3, out)
        self.assertIn("Files to resolve (1):\n  rockflow/style.css\n", out)
        self.assertNotIn("rockflow/page.py", out)
        self.assertIn("color-3: mine;", self.shown("rockflow/style.css"))

    def test_a_file_from_another_version_is_merged_from_that_one_and_named(self):
        self.install(2, style=self.STYLE[1])
        code, out = self.run_helper()
        self.assertEqual(code, 0, out)
        self.assertIn("(1):\n  rockflow/style.css: as in 1111111, and brought up to date from there\n", out)
        self.assertEqual(self.shown("rockflow/style.css"), self.STYLE[3])
        self.assertIn("apart from older public text", out)
        self.assertEqual(list(self.evidence()["built_on"]["other_files"]), ["rockflow/style.css"])

    def test_line_endings_of_the_checkout_do_not_hide_what_a_file_is_built_on(self):
        self.commit({".gitattributes": "*.css text eol=crlf\n"})
        self.install(2, style=self.STYLE[1])
        self.assertIn(b"\r\n", self.git_bytes("cat-file", "--filters", "HEAD:rockflow/style.css"))
        code, out = self.run_helper()
        self.assertEqual(code, 0, out)
        self.assertIn("rockflow/style.css: as in 1111111", out)
        self.assertEqual(self.shown("rockflow/style.css"), self.STYLE[3])

    def git_bytes(self, *words):
        return subprocess.run(["git", *words], cwd=str(self.repo), check=True, stdout=subprocess.PIPE).stdout

    def test_an_edit_on_a_line_that_a_later_version_changed_is_named(self):
        self.files["rockflow/style.css"] = ["a: 0;\nb: 0;\n", "a: 1;\nb: 0;\n", "a: 2;\nb: 0;\n", "a: 2;\nb: 0;\n"]
        self.carry([self.OLDER, self.NEWER], self.files)
        self.install(2, style="a: mine;\nb: 0;\n")
        code, out = self.run_helper()
        self.assertEqual(code, 0, out)
        self.assertIn("(1):\n  rockflow/style.css: with your edits as near to 1111111. Merged from 2222222", out)
        self.assertEqual(self.shown("rockflow/style.css"), "a: mine;\nb: 0;\n")

    def test_older_text_put_back_after_the_version_in_the_history_is_kept(self):
        self.install(2)
        self.helper.VERSIONS = [self.OLDER, self.git("rev-parse", "HEAD")]
        self.files["rockflow/style.css"] = [self.STYLE[0], self.STYLE[1], self.STYLE[2], self.STYLE[2]]
        self.carry(self.helper.VERSIONS, self.files)
        self.install(2, style=self.STYLE[1])
        code, out = self.run_helper()
        self.assertEqual(code, 0, out)
        self.assertIn("rockflow/style.css: as in the older 1111111, kept as your change", out)
        self.assertEqual(self.shown("rockflow/style.css"), self.STYLE[1])

    def test_a_file_that_could_be_built_on_two_versions_is_named_and_not_guessed(self):
        """Mostly the older text, with an own line: an older file, or a public change taken back on purpose."""
        self.files["rockflow/style.css"] = [self.STYLE[0], self.STYLE[1], self.STYLE[2], self.STYLE[2] + "last: 1;\n"]
        self.carry([self.OLDER, self.NEWER], self.files)
        self.install(2, style=self.STYLE[1].replace("color-20: 0;", "color-20: mine;"))
        code, out = self.run_helper()
        self.assertEqual(code, 3, out)
        self.assertIn("cannot be told which public version", out)
        self.assertIn("(1):\n  rockflow/style.css: nearer to 1111111 than to 2222222", out)
        self.assertNotIn("Files to resolve", out)
        self.assertFalse((self.folder / "evidence.json").exists())

    def removed(self, **changed):
        """A checkout on the newer version without one long file that this version brought."""
        self.files["rockflow/extra.py"] = [None, None, "a = 1\n" * 99, "a = 1\n" * 99]
        self.blobs.update({"rockflow/plain_%d.py" % n: self.blobs["rockflow/core.py"] for n in range(30)})
        self.carry([self.OLDER, self.NEWER], self.files)
        self.files.pop("rockflow/extra.py")
        self.commit({"rockflow/plain_%d.py" % n: CORE for n in range(30)})
        self.install(2, **changed)

    def test_a_public_file_that_was_removed_locally_stays_removed_and_is_named(self):
        self.removed()
        code, out = self.run_helper()
        self.assertEqual(code, 0, out)
        self.assertIn("built on the public version " + self.NEWER, out)
        self.assertIn("(1):\n  rockflow/extra.py: not in your checkout, and left out\n", out)
        self.assertFalse((self.folder / "checkout/rockflow/extra.py").exists())

    def test_a_removed_file_does_not_stop_the_run_after_a_resolution(self):
        self.removed(style=self.STYLE[2].replace("color-3: 2;", "color-3: mine;"))
        self.assertEqual(self.run_helper()[0], 3)
        self.repo = self.folder / "checkout"
        self.commit({"rockflow/style.css": self.STYLE[3]})
        code, out = self.run_helper("--resolved")
        self.assertEqual(code, 0, out)
        self.assertIn("not in your checkout before either (1):\n  rockflow/extra.py\n", out)
        self.git("rm", "-q", "rockflow/style.css")  # One that was there is still refused.
        self.git("commit", "-q", "-m", "work")
        self.commit({"notes.txt": "one more commit\n"})
        code, out = self.run_helper("--resolved")
        self.assertEqual((code, "has no such public file (1):\n  rockflow/style.css" in out), (1, True), out)
        (self.repo / ".git" / self.helper.LEFT_OUT).unlink()  # Without its own record nothing is excused.
        code, out = self.run_helper("--resolved")
        self.assertEqual((code, "has no such public file (2):" in out), (1, True), out)

    def test_a_file_removed_here_and_changed_publicly_is_a_conflict_and_not_called_left_out(self):
        self.install(2)
        self.git("rm", "-q", "rockflow/page.py")
        self.git("commit", "-q", "-m", "work")
        code, out = self.run_helper()
        self.assertEqual(code, 3, out)
        self.assertIn("Files to resolve (1):\n  rockflow/page.py", out)
        self.assertNotIn("left out", out)

    def test_a_link_in_place_of_a_public_file_is_not_called_missing(self):
        self.files["rockflow/style.css"] = [self.STYLE[2]] * 4
        self.files["rockflow/other.css"] = ["a\n", "b\n", "b\n", "b\n"]
        self.carry([self.OLDER, self.NEWER], self.files)
        self.install(2)
        (self.repo / "rockflow/other.css").unlink()
        (self.repo / "rockflow/other.css").symlink_to("style.css")
        self.commit({})
        code, out = self.run_helper()
        self.assertEqual(code, 0, out)
        self.assertNotIn("not in your checkout", out)
        self.assertTrue((self.folder / "checkout/rockflow/other.css").is_symlink())

    def test_an_edited_file_that_is_no_longer_public_is_kept_and_named(self):
        self.install(2)
        self.commit({"rockflow/brief.py": "gone = 1\nmine = 1\n"})
        code, out = self.run_helper()
        self.assertEqual(code, 0, out)
        self.assertIn("rockflow/brief.py: no longer public, and left as it is", out)
        self.assertEqual(self.shown("rockflow/brief.py"), "gone = 1\nmine = 1\n")

    def test_two_local_commits_that_conflict_also_show_what_is_unsure_after_that(self):
        self.files["rockflow/style.css"] = [self.STYLE[0], self.STYLE[1], self.STYLE[2], self.STYLE[2] + "last: 1;\n"]
        self.carry([self.OLDER, self.NEWER], self.files)
        self.install(2, style=self.STYLE[1].replace("color-20: 0;", "color-20: mine;"))
        first = self.git("rev-parse", "HEAD")
        second = self.branch("integration", first, {"README.md": "Studio\n"})
        self.branch("development", first, {"README.md": "Development\n"})
        code, out = self.run_helper("--also-merge", second)
        self.assertEqual(code, 3, out)
        self.assertIn("rockflow/style.css: nearer to 1111111 than to 2222222", out)

    def test_versions_with_the_same_files_are_both_named(self):
        self.files = {path: [row[0], row[2], row[2], row[3]] for path, row in self.files.items()}
        self.carry([self.OLDER, self.NEWER], self.files)
        self.install(2)
        self.assertIn(self.NEWER + " (the same files as 1111111)", self.run_helper()[1])

    def test_files_newer_than_the_history_count_and_so_does_newer_history(self):
        self.install(2)
        self.assertEqual(self.run_helper()[0], 0)
        self.assertEqual(self.evidence()["built_on"]["version"], self.NEWER)  # The foundation is an ancestor here.
        self.helper.VERSIONS = [self.OLDER, self.git("rev-parse", "HEAD")]
        self.install(2, style=self.STYLE[0], page=PAGE, test="old = 1\n")
        code, out = self.run_helper()
        self.assertIn("built on the public version " + self.helper.VERSIONS[1] + ": it is an ancestor", out)

    def test_a_checkout_that_is_no_public_version_stops(self):
        self.git("checkout", "-q", "--orphan", "other")
        self.git("rm", "-rfq", ".")
        self.commit({"rockflow/page.py": "own = 1\n", "rockflow/core.py": "own = 2\n"})
        code, out = self.run_helper()
        self.assertEqual(code, 1, out)
        self.assertIn("It cannot be told which public version", out)

    def test_a_checkout_that_holds_the_new_version_already_keeps_its_edits(self):
        style = self.STYLE[3] + "/* mine */\n"
        self.install(3, style=style)
        code, out = self.run_helper()
        self.assertEqual(code, 0, out)
        self.assertIn("already holds the public change", out)
        self.assertEqual(self.shown("rockflow/style.css"), style)


MARGIN = "\n\ndef margin(width):\n    return width // 12\n"
SPACING = "\n\ndef spacing_between_rows():\n    return 7\n"


class CarriedByHand(Checkout):
    """The second commit was made on the foundation by carrying the first one's changes over by hand, before the last of them."""

    def setUp(self):
        super().setUp()
        older = dict(BASE, **{"rockflow/page.py": PAGE.replace("def limit", "def old_limit")})
        self.git("checkout", "-q", "--orphan", "before")
        self.older = self.commit(older)
        self.git("checkout", "-q", "-b", "foundation")
        self.helper.FOUNDATION = self.commit(BASE)
        self.old_page = older["rockflow/page.py"]

    def both(self, development, integration):
        second = self.branch("integration", self.helper.FOUNDATION, integration)
        self.branch("development", self.older, development)
        return self.run_helper("--also-merge", second)

    def test_what_is_there_stays_once_and_only_what_is_missing_is_carried_over(self):
        code, out = self.both(
            {"rockflow/page.py": self.old_page.replace("'end'", "'the end of page'") + MARGIN, "rockflow/core.py": CORE + MARGIN + SPACING,
             "same.txt": "same\n", "later.txt": "later\n"},
            # The function was put somewhere else, and the later addition to core.py is not there.
            {"rockflow/page.py": PAGE.replace("\n\ndef footer", MARGIN + "\n\ndef footer").replace("'end'", "'the end of page'"), "same.txt": "same\n",
             "rockflow/core.py": CORE + MARGIN, "rockflow/studio.py": "a = 1\n"})
        self.assertEqual(code, 0, out)
        page = self.shown("rockflow/page.py")
        self.assertEqual([page.count(text) for text in ("def margin", "'the end of page'", "'One row'", "def limit", "def old_limit")],
                         [1, 1, 1, 1, 0])
        self.assertEqual((self.shown("rockflow/core.py"), self.shown("later.txt")), (CORE + MARGIN + SPACING, "later\n"))
        self.assertEqual(self.evidence()["reconciled"], {"already_there": ["rockflow/page.py", "same.txt"],
                                                         "carried_over": ["later.txt", "rockflow/core.py"]})
        self.repo = self.folder / "checkout"
        for commit in (self.evidence()["pinned_commit"], *self.evidence()["also_merged"]):
            self.git("merge-base", "--is-ancestor", commit, "HEAD")

    def test_an_earlier_public_version_is_not_taken_for_local_work(self):
        """The checkout holds copies of public code from between the common commit and the foundation, one with an own addition."""
        self.git("checkout", "-q", "foundation")
        between = {"rockflow/page.py": PAGE + "\n\ndef earlier_public_function():\n    return 'earlier public text'\n",
                   "rockflow/new.py": "def first_public_version():\n    return 'first version'\n"}
        self.commit(between)
        self.helper.FOUNDATION = self.commit({"rockflow/page.py": PAGE, "rockflow/new.py": "def second_public_version():\n    return 2\n"})
        code, out = self.both(dict(between, **{"rockflow/page.py": between["rockflow/page.py"].replace("\n\ndef limit", SPACING + "\n\ndef limit")}), {"rockflow/studio.py": "a = 1\n"})
        self.assertEqual(code, 0, out)
        self.assertEqual(self.evidence()["reconciled"], {"already_there": ["rockflow/new.py"], "carried_over": ["rockflow/page.py"]})
        self.assertEqual(self.shown("rockflow/page.py"), PAGE.replace("'Board'", "'One row'").replace("\n\ndef limit", SPACING + "\n\ndef limit"))
        self.assertIn("second_public_version", self.shown("rockflow/new.py"))

    def test_a_change_that_is_only_partly_there_is_named_with_its_lines(self):
        changed = self.old_page + "\n\ndef colors_of_page():\n    return ['navy blue', 'light green']\n"
        code, out = self.both({"rockflow/page.py": changed, "later.txt": "later\n"},
                              {"rockflow/page.py": PAGE + "\n\ndef colors_of_page():\n    return ['navy blue']\n"})
        self.assertEqual(code, 3, out)
        first = len(self.old_page.splitlines()) + 1
        self.assertIn("(1):\n  rockflow/page.py: partly there, or not the same; lines {}-{} of the pinned commit\n"
                      .format(first, first + 3), out)
        self.assertNotIn("light green", self.shown("rockflow/page.py"))
        self.assertEqual(self.shown("later.txt"), "later\n")
        # Finished by hand in the copy, it is one commit that holds both, and the helper goes on from there.
        self.repo = self.folder / "checkout"
        self.commit({"rockflow/page.py": PAGE + "\n\ndef colors_of_page():\n    return ['navy blue', 'light green']\n"})
        self.assertEqual(len(self.git("rev-list", "--parents", "-1", "HEAD").split()), 3)
        code, out = self.run_helper()
        self.assertEqual(code, 0, out)

    def test_a_changed_file_mode_is_kept_or_named(self):
        self.git("checkout", "-q", "before")
        self.older = self.commit({"run.sh": "echo one\n", "both.sh": "echo one\n"})
        self.git("checkout", "-q", "-B", "foundation")
        self.helper.FOUNDATION = self.commit(BASE)
        self.git("checkout", "-q", "-b", "integration")
        second = self.commit({"run.sh": "echo two\n", "both.sh": "echo two\n"})
        self.git("checkout", "-q", "-b", "development", self.older)
        (self.repo / "run.sh").chmod(0o755)
        (self.repo / "rockflow/page.py").chmod(0o755)  # The public change edits this one afterwards.
        self.commit({"both.sh": "echo two\n"})
        code, out = self.run_helper("--also-merge", second)
        self.assertEqual(code, 0, out)
        self.assertEqual(self.evidence()["reconciled"], {"already_there": ["both.sh"], "carried_over": ["rockflow/page.py", "run.sh"]})
        copy = self.folder / "checkout"
        self.assertEqual([(copy / path).stat().st_mode & 0o777 for path in ("run.sh", "both.sh", "rockflow/page.py")],
                         [0o755, 0o644, 0o755])
        self.assertEqual(self.shown("run.sh"), "echo two\n")

    def test_a_new_file_with_two_modes_is_named(self):
        second = self.branch("integration", self.helper.FOUNDATION, {"new.sh": "echo new\n"})
        self.git("checkout", "-q", "-b", "development", self.older)
        (self.repo / "new.sh").write_text("echo new\n")
        (self.repo / "new.sh").chmod(0o755)
        self.commit({})
        code, out = self.run_helper("--also-merge", second)
        self.assertEqual(code, 3, out)
        self.assertIn("(1):\n  new.sh: file modes differ\n", out)

    def test_neighbouring_changes_are_never_half_applied_in_silence(self):
        def function(name, value=0):
            return "def {0}(value):\n    first_{0} = value + {1}\n    if first_{0}:\n        return None\n    return first_{0}\n\n\n".format(name, value)
        names = ["alpha", "bravo", "charlie", "delta", "foxtrot"]
        base = "".join(map(function, names))
        self.git("checkout", "-q", "before")
        self.older = self.commit({"code.py": base})
        self.git("checkout", "-q", "-B", "foundation")
        self.helper.FOUNDATION = self.commit(dict(BASE, **{"code.py": base.replace("first_alpha = value + 0", "first_alpha = value + 9")}))
        there = self.git("show", "HEAD:code.py") + "\n\n\n"
        mine = base.replace(function("delta"), "").replace(function("charlie"), function("added") + function("charlie"))
        for number, integration in enumerate((
                there.replace(function("charlie"), function("added") + function("charlie")),  # The removal of delta is not there.
                there.replace(function("delta"), ""))):  # The addition is not there.
            with self.subTest(number):
                second = self.branch("integration-%d" % number, self.helper.FOUNDATION, {"code.py": integration})
                self.branch("development-%d" % number, self.older, {"code.py": mine})
                code, out = self.run_helper("--also-merge", second)
                if code == 0:
                    self.assertEqual([self.shown("code.py").count("def " + name) for name in names + ["added"]], [1, 1, 1, 0, 1, 1])
                    self.assertIn("first_alpha = value + 9", self.shown("code.py"))
                else:
                    self.assertEqual(code, 3, out)
                    self.assertIn("(1):\n  code.py: ", out)

    def test_an_addition_that_is_there_does_not_cover_for_a_removal_that_is_not(self):
        removed, also, added = b"first_removed_line\n", b"second_removed_line\n", b"the_added_line\n"
        change = (0, 2, 0, 1)  # Two lines replaced by one.
        for other, seen in (([added], True), ([removed, also], False), ([removed, added, also], None), ([added, also], None)):
            self.assertIs(self.helper.held(change, [removed, also], [added], other), seen, other)

    def test_a_line_that_only_moved_is_not_lost(self):
        self.assertFalse(self.helper.beyond([b"a_long_line\n"], [b"a_long_line\n"], [b"a_long_line\n"], [b"a_long_line\n"]))
        self.assertTrue(self.helper.beyond([b"a_long_line\n"], [b"a_long_line\n"], [b"a_long_line\n"], []))
        self.assertTrue(self.helper.beyond([], [b"a_long_line\n"], [b"a_long_line\n"], [b"a_long_line\n"] * 3))

    def test_a_file_removed_on_one_side_and_changed_on_the_other_is_named(self):
        self.git("checkout", "-q", "-b", "integration", self.helper.FOUNDATION)
        self.git("rm", "-q", "README.md")
        second = self.commit({})
        self.branch("development", self.older, {"README.md": "Changed\n"})
        code, out = self.run_helper("--also-merge", second)
        self.assertEqual(code, 3, out)
        self.assertIn("README.md: removed on one side and changed on the other", out)


class Refusals(Checkout):
    def test_the_wrong_commit_an_unsaved_edit_and_an_unknown_commit_stop(self):
        first = self.git("rev-parse", "HEAD")
        second = self.commit({"README.md": "Next\n"})
        code, out = self.run_helper(sha=first)
        self.assertEqual((code, "Your checkout is on " + second in out), (1, True), out)
        code, out = self.run_helper("--also-merge", "0" * 40)
        self.assertEqual((code, "has no commit" in out), (1, True), out)
        (self.repo / "notes.txt").write_text("unsaved\n")
        code, out = self.run_helper()
        self.assertEqual((code, "uncommitted or untracked" in out), (1, True), out)

    def test_every_failed_check_is_named_in_one_run(self):
        config = self.home / "project.json"
        config.write_text(json.dumps({"checks": [{"timeout": 3600}]}))
        self.commit({"scripts/smoke.py": "raise SystemExit(4)\n", "rockflow/page.py": PAGE.replace("return title", "return 'x'")})
        code, out = self.run_helper("--config", str(config))
        self.assertEqual(code, 1, out)
        for text in ("settings: not accepted as they are by the merged code, nor by your pinned commit", "offline smoke: exit 4", "test_it_is_one_row (test_header.Header"):
            self.assertIn(text, out)
        self.assertNotIn("SUCCESS", out)
        self.assertEqual(self.evidence()["result"], "failed")

    def test_the_longer_local_check_time_survives(self):
        config = self.home / "project.json"
        config.write_text(json.dumps({"checks": [{"timeout": 3600}]}))
        longer = self.branch("integration", self.start, {"rockflow/core.py": CORE.replace("1800", "3600")})
        code, out = self.run_helper("--config", str(config))
        self.assertEqual(code, 0, out)
        self.assertIn("pinned commit: check timeouts [3600]. With the merged code: check timeouts [3600].", out)
        self.branch("development", self.start, {"README.md": "Next\n"})  # It learns the longer time from the second commit.
        code, out = self.run_helper("--config", str(config), "--also-merge", longer)
        self.assertEqual(code, 0, out)
        self.assertIn("pinned commit: not accepted. With the merged code: check timeouts [3600].", out)

    def test_a_time_limit_cut_short_is_not_accepted(self):
        config = self.home / "project.json"
        config.write_text(json.dumps({"checks": [{"timeout": 3600}]}))
        self.commit({"rockflow/core.py": CORE.replace("assert row['timeout'] <= 1800", "row = dict(row, timeout=1800)")})
        code, out = self.run_helper("--config", str(config))
        self.assertEqual((code, "settings: not accepted as they are" in out), (1, True), out)

    def test_local_test_files_are_named_and_run_only_when_asked(self):
        self.commit({"tests/test_mine.py": "import os, unittest\n\n\nclass Mine(unittest.TestCase):\n    def test_home(self):\n"
                                           "        self.assertFalse(os.listdir(os.environ['HOME']))\n"})
        code, out = self.run_helper()
        self.assertEqual((code, "not run (add --local-tests) (1):\n  test_mine\n" in out), (0, True), out)
        code, out = self.run_helper("--local-tests")
        self.assertEqual((code, "Local tests: 1 ran, 0 skipped, passed." in out), (0, True), out)

    def test_a_merge_that_drops_a_line_is_noticed(self):
        files = {"a": ["100644", "one\ntwo\n", "one\ntwo\npublic\n"]}
        self.assertEqual(self.helper.lost(files, {"a": "mine\none\n"}, {"a": "mine\none\npublic\n"}), [])
        for merged in ("one\npublic\n", "mine\none\n", "mine\none\ntwo\npublic\n"):
            self.assertEqual(self.helper.lost(files, {"a": "mine\none\n"}, {"a": merged}), ["a"], merged)


class Published(unittest.TestCase):
    """The file as it is downloaded."""

    def test_it_has_no_final_newline_that_a_transfer_could_drop(self):
        raw = HELPER.read_bytes()
        self.assertEqual((raw.endswith(b"\n"), b"\r" in raw), (False, False))
        compile(raw, HELPER.name, "exec")

    def test_it_holds_exactly_the_public_change(self):
        helper = load()
        held = helper.payload()

        def git(*words):
            return subprocess.run(["git", *words], cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if any(git("cat-file", "-e", sha + "^{commit}").returncode for sha in held["versions"]):
            self.skipTest("this checkout does not hold every public commit")
        left_out = {"REVIEW_NOTE.md", "VERIFICATION.md", "rockflow_offline_integration.py", "tests/test_offline_integration.py"}
        trees = []
        for sha in held["versions"]:
            rows = git("ls-tree", "-r", "-z", sha).stdout.decode().split("\0")
            trees.append({row.split("\t")[1]: (row.split()[0], row.split()[2]) for row in rows if row})
        changed = {path for path in set().union(*trees) - left_out if len({tree.get(path) for tree in trees}) > 1}
        self.assertEqual(set(held["files"]), changed)
        for path, (mode, *numbers) in held["files"].items():
            self.assertEqual([None if number is None else (mode, held["ids"][number]) for number in numbers], [tree.get(path) for tree in trees], path)

    def test_copies_of_released_versions_with_local_edits(self):
        """Made from the public commits, each as one commit without their history. The checks that follow a merge are not run here."""
        def run(*words, cwd=ROOT, data=None):
            return subprocess.run(["git", "-c", "user.name=Local", "-c", "user.email=local@example.invalid", *words], cwd=str(cwd), input=data,
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True).stdout
        versions = ("271cc1ded45d6922fb38aaaa4ec2efb2fce4b4d2", "ea0fb3f5550f0d53035b202d4502925d9c42d9a8")
        try:
            archives = [run("archive", "--format=tar", sha) for sha in versions]
        except subprocess.CalledProcessError:
            self.skipTest("this checkout does not hold these public commits")
        helper = load()
        public = helper.payload()
        style, new = "rockflow/dashboard/style.css", public["texts"][public["files"]["rockflow/dashboard/app.py"][-1]]
        for sha, archive in zip(versions, archives):
            at = public["versions"].index(sha)
            old = public["texts"][public["files"]["rockflow/dashboard/app.py"][1 + at]]
            overlap = next(line for line in old.splitlines(keepends=True) if len(line) > 40 and old.count(line) == 1 and line not in new)
            for conflict in (False, True):
                with self.subTest(sha[:7], conflict=conflict), tempfile.TemporaryDirectory() as temporary:
                    home = Path(temporary).resolve()
                    repo = home / "local"
                    repo.mkdir()
                    subprocess.run(["tar", "-x"], cwd=str(repo), input=archive, check=True)
                    with (repo / style).open("a") as sheet:
                        sheet.write("/* a local line */\n")
                    (repo / "rockflow/private_adapter.py").write_text("kept = True\n")
                    if conflict:
                        (repo / "rockflow/dashboard/app.py").write_text(old.replace(overlap, overlap.rstrip("\n") + "  # local\n"))
                    run("init", "-q", cwd=repo)
                    run("add", "-A", "-f", cwd=repo)
                    run("commit", "-q", "-m", "work", cwd=repo)
                    out = io.StringIO()
                    with patch.object(tempfile, "tempdir", str(home)), patch.object(helper, "verify", return_value=([], {})), \
                            contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                        code = helper.main(["--repo", str(repo), "--expected-local-sha", run("rev-parse", "HEAD", cwd=repo).decode().strip()])
                    self.assertIn("built on the public version " + sha, out.getvalue())
                    self.assertEqual(code, 3 if conflict else 0, out.getvalue())
                    copy, = home.glob("rockflow-offline-*/checkout")
                    if conflict:
                        self.assertIn("Files to resolve (1):\n  rockflow/dashboard/app.py\n", out.getvalue())
                        continue
                    self.assertEqual((copy / "rockflow/private_adapter.py").read_text(), "kept = True\n")
                    for path, (_, *numbers) in public["files"].items():
                        if numbers[-1] is None:
                            self.assertFalse((copy / path).exists(), path)
                        else:
                            self.assertEqual((copy / path).read_text(), public["texts"][numbers[-1]] + "/* a local line */\n" * (path == style), path)

    def test_a_damaged_copy_is_refused(self):
        helper = load()
        helper.PAYLOAD_SHA256 = "0" * 64
        with self.assertRaisesRegex(helper.Stopped, "Download it again"):
            helper.payload()


if __name__ == "__main__":
    unittest.main()
