"""Repository-backed tests for bounded inspection."""
import os
from pathlib import Path
import tempfile
import unittest

from rockflow.core import Stop
from rockflow.git import Explorer, GitRepo


class Notes:
    def __init__(self):
        self.events = []

    def note(self, stage, **details):
        self.events.append((stage, details))


class ExplorerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.record = Notes()
        self.repo = GitRepo(self.root, record=self.record)
        self.repo.init("main")

    def stage(self, path, contents):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(contents.encode("utf-8"))
        self.repo.git("add", "--", path)

    def explorer(self, scope=("*.py",)):
        return Explorer(self.repo, self.record, scope, "find needle")

    def inspect(self, explorer, **request):
        return explorer.inspect(request, explorer.validate_request(request))

    def test_oversized_read_has_line_cursor_and_query_continuation(self):
        self.stage("module.py", "".join(f"value_{n} = {n}\n" for n in range(400)))
        explorer = self.explorer()
        queries = [f"value_{n} " for n in range(8)]
        result = self.inspect(explorer, reads={"path": "module.py", "lines": "999"}, queries=queries)
        window = result["reads"][0]
        self.assertEqual(window["next_start"], 241)
        self.assertEqual(window["next_column"], 1)
        self.assertEqual(list(result["matches"]), queries[:5])
        self.assertEqual(result["continuation"]["queries"], queries[5:])
        self.assertTrue(result["notices"])
        continued = self.inspect(explorer, reads={"path": "module.py", "start": window["next_start"]})
        self.assertTrue(continued["reads"][0]["text"].startswith("value_240 ="))
        self.assertTrue(any(kind == "inspection" for kind, _ in self.record.events))

    def test_long_line_cursor_reconstructs_the_original_text(self):
        source = "# " + "明" * 17000 + "\nvalue = 1\n"
        self.stage("module.py", source)
        explorer = self.explorer()
        first = self.inspect(explorer, reads="module.py")["reads"][0]
        self.assertEqual(first["next_start"], 1)
        self.assertEqual(first["next_column"], 14001)
        remaining = self.inspect(explorer, reads={
            "path": "module.py", "start": first["next_start"], "column": first["next_column"],
        })["reads"][0]
        self.assertEqual(first["text"] + remaining["text"], source)

    def test_grep_output_is_capped_and_can_be_narrowed(self):
        self.stage("bulk.py", "# needle " + "x" * 80 + "\n" + "# needle " * 110000 + "\n")
        self.stage("app/handler.py", "needle = 1\n")
        # Limit the tool in this test while running the real Git subprocess.
        explorer = self.explorer()
        explorer.GREP_BYTES = 128
        broad = self.inspect(explorer, queries="needle")
        self.assertEqual(broad["grep_incomplete"], ["needle"])
        self.assertTrue(any(kind == "git_result" and row.get("capped") for kind, row in self.record.events))
        narrow = self.inspect(explorer, queries="needle", search_paths="app")
        self.assertEqual(narrow["matches"]["needle"][0]["path"], "app/handler.py")
        self.assertNotIn("grep_incomplete", narrow)
        self.assertTrue(all(len(item["text"]) <= 350 for item in broad["matches"]["needle"]))
        scoped = self.explorer(scope=("app/*",))
        scoped.GREP_BYTES = 128
        result = self.inspect(scoped, queries="needle")
        self.assertEqual(result, narrow)

    def test_unsafe_search_selector_and_read_never_escape_scope(self):
        self.stage("module.py", "needle = 1\n")
        explorer = self.explorer()
        with self.assertRaisesRegex(Stop, "repository-relative"):
            self.inspect(explorer, queries="needle", search_paths="../")
        result = self.inspect(explorer, reads="../other.py", queries="needle", search_paths="../")
        self.assertEqual(result["matches"], {})
        self.assertIn("Outside the approved", result["reads"][0]["error"])
        self.assertFalse(any(kind == "git" and "grep" in row.get("argv", []) for kind, row in self.record.events))

    @unittest.skipIf(os.name == "nt", "Git path containing LF is a POSIX fixture")
    def test_disallowed_path_with_newline_does_not_corrupt_search_records(self):
        self.stage("a\nblocked.py", "needle = 'blocked'\n")
        self.stage("module.py", "needle = 'approved'\n")
        self.repo.git("config", "grep.column", "true")
        result = self.inspect(self.explorer(), queries="needle")
        self.assertEqual(result["matches"]["needle"], [
            {"path": "module.py", "line": 1, "text": "needle = 'approved'"}
        ])

    def test_hidden_harness_is_excluded_from_reads_search_and_overview(self):
        self.stage("app.py", "public_token = 1\n")
        self.stage("tests/harness.py", "private_token = 1\n")
        explorer = Explorer(self.repo, self.record, ("*",), "token", excluded=("tests/harness.py",))
        self.assertEqual(explorer.overview()["paths"], ["app.py"])
        result = self.inspect(explorer, reads=[{"path": "tests/harness.py"}], queries=["private_token"])
        self.assertEqual(result["reads"][0]["category"], "policy")
        self.assertEqual(result["matches"]["private_token"], [])

    def test_ignored_new_path_rejects_entire_batch_before_writing(self):
        from rockflow.git import edit
        self.stage("src/main.py", "before = 1\n")
        self.stage(".gitignore", "scratch/\n")
        with self.assertRaisesRegex(Stop, "Git-ignored"):
            edit(self.repo, self.root, [
                dict(path="src/main.py", old="before", new="after"),
                dict(path="scratch/new.py", old="", new="x = 1\n"),
            ], ["src/main.py", "scratch/new.py"], ["*.py"])
        self.assertFalse((self.root / "scratch").exists())
        self.assertEqual((self.root / "src/main.py").read_text(), "before = 1\n")
