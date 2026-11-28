# tests/test_workflow.py

- File lines: 472
- File SHA-256: 2f8a27a31ad7a1b8e1a040bd9d6720421935195de5201779dd863b084e3761fd
- File part: 3 of 3
- Source lines: 339–472
- Part SHA-256: b5916c0f47e8bd0bfeceb71251c3ebc43567920ed855b71116718afe6e869fd6

Copy only the contents of the code block. Preserve its closing newline.

```
        self.assertEqual(len(audit["repairs"]), 1)
        state = engine.status(audit["repairs"][0]["id"])
        self.assertEqual(state["status"], "ready")
        self.assertEqual(state["base"], self.base)
        self.assertEqual(state["forced_checks"], ["empty-username-repro"])
        self.assertEqual([run["code"] for run in state["attempts"][-1]["checks"]], [0, 0])
        self.assertEqual(self.repo.head("main"), self.base)
        self.assertEqual(engine.weekly()["repairs"], audit["repairs"])
        self.assertEqual(len(list((self.config.storage / "runs").iterdir())), 1)

    def test_weekly_does_not_route_setup_error_even_with_matching_exit_code(self):
        runner = Runner(lambda check, cwd: Result(check.failure_code, "dependency missing"))
        audit = self.engine(runner=runner).weekly()
        self.assertEqual(audit["status"], "reviewed")
        self.assertFalse(audit["reproductions"]["empty-username-repro"]["confirmed"])
        self.assertEqual(audit["repairs"], [])

    def test_weekly_cannot_promote_unsubstantiated_model_finding(self):
        def override(role, ctx):
            if role == "weekly":
                return {"summary": "Speculation", "findings": [{
                    "check": "empty-username-repro", "path": "records.py", "task": REQUEST,
                    "evidence": "It is possible.",
                }]}
            return None

        runner = Runner(lambda check, cwd: Result(0, "ok"))
        review = self.engine(override, runner).weekly()
        self.assertEqual(review["status"], "blocked")
        self.assertIn("repeated behavioral reproduction", review["error"])
        self.assertEqual(review["repairs"], [])

    def test_weekly_fail_once_is_not_confirmed(self):
        runs = iter([Result(1, FAILURE), Result(0, "")])
        audit = self.engine(runner=Runner(lambda check, cwd: next(runs))).weekly()
        self.assertEqual(audit["status"], "reviewed")
        self.assertFalse(audit["reproductions"]["empty-username-repro"]["confirmed"])

    def test_weekly_plan_cannot_change_protected_repro_sources(self):
        config = replace(self.config, checks=(
            self.config.checks[0], replace(self.config.checks[1], protected_paths=("records.py",)),
        ))
        engine = self.engine(config=config)
        weekly = engine.weekly()
        repair = engine.status(weekly["repairs"][0]["id"])
        self.assertEqual(repair["status"], "blocked")
        self.assertIn("protected by check", repair["error"])
        self.assert_no_commit(repair)

    def test_weekly_pass_with_same_marker_cannot_deliver(self):
        seen = 0

        def run(check, cwd):
            nonlocal seen
            if check.name != "empty-username-repro":
                return Result(0, "")
            seen += 1
            return Result(1 if seen <= 2 else 0, FAILURE)

        engine = self.engine(runner=Runner(run), config=replace(self.config, corrections=0))
        weekly = engine.weekly()
        repair = engine.status(weekly["repairs"][0]["id"])
        self.assertTrue(repair["attempts"][0]["checks"][1]["failure_marker_present"])
        self.assertEqual(repair["status"], "blocked")
        self.assert_no_commit(repair)

    def test_static_only_never_claims_behavior_verification(self):
        static = replace(self.config.checks[0], kind="static", argv=(
            "{python}", "-c", 'import ast; ast.parse(open("records.py").read())',
        ))
        state = self.engine(config=replace(self.config, checks=(static,))).change(REQUEST)
        self.assertEqual(state["status"], "ready")
        self.assertEqual(state["verification"], "static_only")
        self.assertEqual(state["attempts"][0]["review"]["verdict"], "block")

    @unittest.skipIf(os.name == "nt", "Creating a Git symlink may require Windows privileges")
    def test_local_snapshot_rejects_symlinked_tracked_files(self):
        (self.config.repo / "outside").symlink_to(self.directory / "outside")
        self.repo.git("add", "--", "outside")
        self.repo.git("commit", "-m", "Track a link")
        state = self.engine(config=replace(self.config, corrections=0)).change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertIn("portable regular files", state["attempts"][0]["checks"][0]["error"])


class GenericRepositoryTest(unittest.TestCase):
    def test_literal_search_scoped_edits_and_new_test_in_an_unfamiliar_repository(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory).resolve()
            root = folder / "billing"
            source = root / "services"
            source.mkdir(parents=True)
            (source / "invoice.py").write_text("def total_cents(items):\n    return sum(items)\n")
            (root / "AGENTS.md").write_text("Use integer cents.\n")
            repo = GitRepo(root)
            repo.init("trunk")
            repo.git("config", "user.name", "Test")
            repo.git("config", "user.email", "test@example.invalid")
            repo.git("add", "--", "services/invoice.py", "AGENTS.md")
            repo.git("commit", "-m", "Create invoice service")
            config = Settings.parse({
                "repo": "billing", "storage": "runs", "base": "trunk", "write": ["*.py"],
                "checks": [{"name": "unit", "kind": "behavioral", "argv": [
                    "{python}", "-m", "unittest", "discover", "-s", "tests", "-v",
                ]}],
            }, folder)

            def respond(role, ctx):
                if role in ("plan", "implement") and not ctx["observations"]:
                    return {"inspect": {"queries": ["total_cents"], "reads": [{"path": "AGENTS.md"}]}}
                if role == "plan":
                    matches = ctx["observations"][0]["matches"]["total_cents"]
                    self.assertEqual(matches[0]["path"], "services/invoice.py")
                    return {"summary": "Keep totals nonnegative", "steps": ["Clamp the total", "Add a test"],
                            "paths": ["services/invoice.py", "tests/test_invoice.py"], "checks": ["unit"]}
                if role == "implement":
                    return {"summary": "Apply invoice floor and add regression test", "edits": [
                        replacement("return sum(items)", "return max(0, sum(items))", "services/invoice.py"),
                        replacement("", "import unittest\nfrom services.invoice import total_cents\n\n"
                                    "class InvoiceTest(unittest.TestCase):\n"
                                    "    def test_floor(self):\n"
                                    "        self.assertEqual(total_cents([-100]), 0)\n", "tests/test_invoice.py"),
                    ]}
                self.assertIn("new file mode", ctx["diff"])
                self.assertIn("test_floor", ctx["checks"][0]["output"])
                return {"verdict": "pass", "summary": "Observed the regression test pass", "findings": []}

            state = Engine(config, Model(respond)).change("Floor invoice totals at zero cents.")
            self.assertEqual(state["status"], "ready")
            self.assertEqual(state["files_modified"], ["services/invoice.py", "tests/test_invoice.py"])


if __name__ == "__main__":
    unittest.main()
```
