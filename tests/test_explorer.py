"""Repository-backed tests for bounded inspection."""
import json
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

    def test_local_reference_reads_ignored_sqlite_and_untracked_text_without_staging(self):
        import sqlite3
        from contextlib import closing
        self.stage(".gitignore", "*.db\n")
        db_path = self.root / "sample.db"
        with closing(sqlite3.connect(db_path)) as db:
            db.execute("CREATE TABLE events(note TEXT)")
            db.execute("INSERT INTO events VALUES ('arrival')")
            db.commit()
        (self.root / "notes.txt").write_text("format explanation")
        (self.root / "private.txt").write_text("not configured")
        before = self.repo.git("status", "--porcelain")
        contents = db_path.read_bytes()
        explorer = Explorer(self.repo, self.record, ("*",), "format", local_read=["sample.db", "notes.txt"])
        reads = self.inspect(explorer, reads=["sample.db", dict(path="sample.db", table="events"),
                                              "notes.txt", "private.txt"])["reads"]
        self.assertIn("CREATE TABLE events", reads[0]["text"])
        self.assertIn("arrival", reads[1]["text"])
        self.assertEqual(reads[2]["text"], "format explanation")
        self.assertEqual(reads[3]["category"], "policy")
        self.assertEqual(db_path.read_bytes(), contents)
        self.assertEqual(self.repo.git("status", "--porcelain"), before)

    def database(self, name="sales.db", columns=("item", "amount")):
        """A committed, fictional database."""
        import sqlite3
        from contextlib import closing
        path = self.root / name
        path.unlink() if path.exists() else None
        with closing(sqlite3.connect(path)) as db:
            db.execute("CREATE TABLE sales(" + ", ".join(columns) + ")")
            db.executemany("INSERT INTO sales VALUES (" + ", ".join("?" * len(columns)) + ")", [[f"{n}-{c}" for c in columns] for n in range(30)])
            db.commit()
        self.repo.git("add", name)

    def test_a_committed_database_is_read_where_the_project_approves_it(self):
        self.database()
        tree = self.repo.output("write-tree")
        (self.root / "sales.db").write_bytes(b"changed since")
        explorer = Explorer(self.repo, self.record, ("*",), "sales", tree=tree, local_read=["sales.db"])
        self.assertEqual(explorer.overview()["committed_local_read"], ["sales.db"])
        schema, rows, no_table = self.inspect(explorer, reads=["sales.db", dict(path="sales.db", table="sales"), dict(path="sales.db", table="x; DROP TABLE sales")])["reads"]
        self.assertIn("CREATE TABLE sales(item, amount)", schema["text"])
        self.assertEqual(schema["origin"], "committed database, read at the pinned revision")
        self.assertIn("30 rows and 2 columns", rows["text"])
        self.assertIn('["0-item", "0-amount"]', rows["text"])
        self.assertNotIn("Columns not shown", rows["text"])
        self.assertIn("Select an ordinary table", no_table["error"])
        self.assertEqual((self.root / "sales.db").read_bytes(), b"changed since")

    def test_a_database_that_is_not_approved_is_there_and_said_to_be(self):
        from rockflow import looking
        self.database()
        self.stage("prices.xlsx", "x")
        (self.root / "prices.xlsx").write_bytes(b"PK\0\0")
        self.repo.git("add", ".")
        explorer = Explorer(self.repo, self.record, ("*",), "sales")
        for item in ("sales.db", dict(path="sales.db", table="sales")):
            read = self.inspect(explorer, reads=[item])["reads"][0]
            self.assertIn('"local_read" in the project\'s settings', read["error"])
        self.assertIn("cannot open this kind", self.inspect(explorer, reads=["prices.xlsx"])["reads"][0]["error"])
        said = looking.where("Please provide a sample of the sales data.", explorer)
        self.assertIn("Not readable: prices.xlsx, it is there, but RockFlow cannot open this kind of file. Not readable: sales.db, it is there, a SQLite", said)
        self.assertNotIn("CREATE TABLE", said)

    def test_the_columns_of_a_wide_table_can_be_chosen(self):
        names = [f"c{n}" for n in range(15)]
        self.database(columns=names)
        explorer = Explorer(self.repo, self.record, ("*",), "sales", local_read=["sales.db"])
        first, chosen, wrong = self.inspect(explorer, reads=[dict(path="sales.db", table="sales"), dict(path="sales.db", table="sales", columns=["c14", "c0"]),
                                                             dict(path="sales.db", table="sales", columns=["c0) FROM sales; --"])])["reads"]
        self.assertIn('ask for them with "columns": ["c12", "c13", "c14"]', first["text"])
        self.assertIn('["0-c14", "0-c0"]', chosen["text"])
        self.assertIn("has no column", wrong["error"])

    def approved(self, name="sales.db"):
        return Explorer(self.repo, self.record, ("*",), "sales", local_read=[name])

    def crafted(self, *statements, name="sales.db"):
        """A committed database made by these statements, which may write its own schema."""
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(self.root / name, isolation_level=None)) as db:
            for line in statements:
                db.execute(line)
        self.repo.git("add", name)

    def test_a_crafted_schema_is_an_error_not_a_crash(self):
        self.crafted("CREATE TABLE sales(item)", "PRAGMA writable_schema=ON", "UPDATE sqlite_master SET sql=CAST(sql AS BLOB)")
        self.repo.git("cat-file", "-e", ":sales.db")
        for committed in (True, False):
            if not committed:
                self.repo.git("rm", "-q", "--cached", "sales.db")
            _, table = self.inspect(self.approved(), reads=["sales.db", dict(path="sales.db", table="sales")])["reads"]
            self.assertIn("Select an ordinary table", table["error"])

    def test_counting_rows_ends(self):
        from unittest.mock import patch
        from rockflow import git
        self.database()
        with patch.object(git, "COUNTED_ROWS", 20):
            text = self.inspect(self.approved(), reads=[dict(path="sales.db", table="sales")])["reads"][0]["text"]
        self.assertIn("more than 20 rows", text)
        with patch.object(git, "DATABASE_SECONDS", -1):
            self.crafted("CREATE TABLE many(n)", "INSERT INTO many WITH RECURSIVE c(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM c WHERE n<200000) SELECT n FROM c", name="many.db")
            read = self.inspect(self.approved("many.db"), reads=[dict(path="many.db", table="many")])["reads"][0]
        self.assertIn("an unknown number of rows", read["text"])
        self.assertIn('["25"]', read["text"])

    def test_a_read_with_columns_can_be_handed_back(self):
        self.database()
        request = Explorer.validate_request(dict(reads=[dict(path="sales.db", table="sales", columns=["amount"])]))
        for again in (request["reads"], json.loads(json.dumps(request["reads"]))):
            self.assertEqual(Explorer.validate_request(dict(reads=again))["reads"], request["reads"])

    def test_a_wrong_table_name_does_not_make_the_file_unreadable(self):
        self.database()
        explorer = self.approved()
        self.inspect(explorer, reads=[dict(path="sales.db", table="orders"), dict(path="sales.db", table="sales", columns=["no"])])
        self.assertEqual(explorer.unopened, {})

    def test_changes_beside_a_committed_database_and_generated_columns_are_said(self):
        self.crafted("CREATE TABLE sales(item, twice GENERATED ALWAYS AS (item || item))", "INSERT INTO sales(item) VALUES ('a')")
        text = self.inspect(self.approved(), reads=[dict(path="sales.db", table="sales", columns=["twice"])])["reads"][0]["text"]
        self.assertIn('["aa"]', text)
        self.assertIn("2 columns", text)
        self.stage("sales.db-wal", "x")
        self.assertIn("without a WAL", self.inspect(self.approved(), reads=["sales.db"])["reads"][0]["error"])

    def test_a_git_problem_is_not_the_files(self):
        from unittest.mock import patch
        from rockflow.core import TemporaryFailure
        self.database()
        explorer, git = self.approved(), self.repo.git
        with patch.object(self.repo, "git", side_effect=lambda *args, **more: (_ for _ in ()).throw(TemporaryFailure("Git timed out"))
                          if args[:2] == ("cat-file", "blob") else git(*args, **more)):
            with self.assertRaises(TemporaryFailure):
                self.inspect(explorer, reads=["sales.db"])

    def test_a_database_outside_the_read_scope_or_hidden_stays_closed(self):
        self.database()
        for scope, excluded in ((("*.py",), ()), (("*",), ("sales.db",))):
            explorer = Explorer(self.repo, self.record, scope, "sales", excluded=excluded, local_read=["sales.db"])
            self.assertEqual(self.inspect(explorer, reads=["sales.db"])["reads"][0]["category"], "policy")
            self.assertNotIn("committed_local_read", explorer.overview())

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
