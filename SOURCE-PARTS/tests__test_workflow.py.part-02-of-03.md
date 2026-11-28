# tests/test_workflow.py

- File lines: 472
- File SHA-256: 2f8a27a31ad7a1b8e1a040bd9d6720421935195de5201779dd863b084e3761fd
- File part: 2 of 3
- Source lines: 175–338
- Part SHA-256: c0690c67a8083cb18d7669b92e569fb3fff222fedad79bc6dbd1bf5cddcf9d77

Copy only the contents of the code block. Preserve its closing newline.

```
                events = (Path(state["checkout"]).parent / "events.jsonl").read_text()
                self.assertIn('"stage": "inspection_failed"', events)
                self.assertNotIn('"stage": "invalid_response"', events)

    def test_invalid_inspection_request_gets_feedback_and_valid_inspection_proceeds(self):
        def override(role, ctx):
            if role == "plan" and not ctx["observations"]:
                if "response_error" not in ctx:
                    return {"inspect": {"reads": [{"path": "records.py", "start": 0}]}}
                self.assertIn("First line", ctx["response_error"])
                return {"inspect": {"reads": [{"path": "../outside.py"}, {"path": "records.py"}]}}
            if role == "plan":
                reads = ctx["observations"][0]["reads"]
                self.assertIn("Outside the approved", reads[0]["error"])
                self.assertIn("def save_entry", reads[1]["text"])
            return None

        self.assertEqual(self.engine(override).change(REQUEST)["status"], "ready")

    def test_recent_finds_eligible_parent_behind_an_older_head(self):
        def commit(name, date):
            (self.config.repo / name).write_text(name)
            self.repo.git("add", name)
            self.repo.git("commit", "-m", name, env={"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date})

        commit("eligible.py", "2002-01-01T00:00:00+00:00")
        commit("old-head.py", "2000-01-01T00:00:00+00:00")
        start, paths = self.repo.recent(self.repo.head("HEAD"), "2001-01-01T00:00:00+00:00")
        # The fixture's root is also eligible and lies beyond the older head.
        self.assertEqual(start, self.repo.output("mktree", data=b""))
        self.assertIn("eligible.py", paths)
        self.assertIn("old-head.py", paths)

    def test_snapshot_exports_files_excluded_by_source_sparse_checkout(self):
        self.repo.git("config", "core.sparseCheckout", "true")
        rules = self.config.repo / ".git/info/sparse-checkout"
        rules.parent.mkdir(exist_ok=True)
        rules.write_text("/README.md\n")
        self.repo.git("read-tree", "-mu", "HEAD")
        self.assertFalse((self.config.repo / "records.py").exists())
        with self.repo.snapshot(self.repo.head("HEAD"), self.directory) as checkout:
            self.assertEqual((checkout / "records.py").read_bytes(), (SAMPLE / "records.py").read_bytes())
            self.assertFalse((checkout / ".git").exists())

    def test_stream_digest_matches_sha256_across_chunks(self):
        for data in (b"", b"rockflow" * 40000):
            self.assertEqual(stream_digest(BytesIO(data)), sha256(data).digest())

    def test_model_must_inspect_repository_before_planning(self):
        state = self.engine(lambda role, ctx: {
            "summary": "Plan", "steps": ["Edit"], "paths": ["records.py"], "checks": [],
        }).change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertIn("Inspect relevant source", state["error"])
        self.assert_no_commit(state)

    def test_traversal_and_unplanned_paths_reject_entire_edit_batch(self):
        def override(role, ctx):
            if role == "implement" and ctx["observations"]:
                return {"summary": "Invalid batch", "edits": [
                    replacement('return "saved"', 'return "edited"'),
                    replacement("", "outside", "../leak.py"),
                ]}
            return None

        state = self.engine(override).change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertIn("outside", state["attempts"][0]["edits_rejected"])
        checkout = Path(state["checkout"])
        self.assertEqual((checkout / "records.py").read_bytes(), (SAMPLE / "records.py").read_bytes())
        self.assertFalse((checkout.parent / "leak.py").exists())
        self.assert_no_commit(state)

    def test_approved_scope_can_only_use_literal_base_refs(self):
        config = replace(self.config, base="main~1")
        with self.assertRaises(Stop):
            self.engine(config=config).change(REQUEST)
        self.assertEqual(self.repo.output("branch", "--list"), "* main")

    def test_missing_executable_is_a_tool_error(self):
        config = replace(self.config, corrections=0, checks=(
            replace(self.config.checks[0], argv=("rockflow-test-executable-does-not-exist",)),
        ))
        state = self.engine(config=config).change(REQUEST)
        result = state["attempts"][0]["checks"][0]
        self.assertIsNone(result["code"])
        self.assertIn("Executable missing", result["error"])
        self.assert_no_commit(state)

    def test_timeout_is_not_a_test_failure_exit_code(self):
        check = Check("sleep", (sys.executable, "-c", "import time; time.sleep(10)"), "static", timeout=1)
        result = LocalRunner().run(check, self.config.repo)
        self.assertIsNone(result.code)
        self.assertIn("Timed out", result.error)

    def test_check_that_modifies_tracked_snapshot_cannot_pass(self):
        def run(check, cwd):
            self.assertFalse((cwd / ".git").exists())
            (cwd / "records.py").write_text("# runner rewrote the candidate")
            return Result(0, "passing")

        state = self.engine(runner=Runner(run), config=replace(self.config, corrections=0)).change(REQUEST)
        self.assertEqual(state["status"], "blocked")
        self.assertIn("modified tracked files", state["attempts"][0]["checks"][0]["error"])
        self.assert_no_commit(state)

    def test_removed_snapshot_file_cannot_pass(self):
        def run(check, cwd):
            (cwd / "records.py").unlink()
            return Result(0, "passing")

        state = self.engine(runner=Runner(run), config=replace(self.config, corrections=0)).change(REQUEST)
        self.assertIn("missing from the check snapshot", state["attempts"][0]["checks"][0]["error"])

    def test_product_question_resume_reuses_checkout_and_base(self):
        def override(role, ctx):
            if role == "plan" and ctx["observations"] and not ctx["answers"]:
                return {"question": "Should whitespace-only usernames be rejected?"}
            return None

        engine = self.engine(override)
        original = engine.change(REQUEST)
        self.assertEqual(original["status"], "needs_input")
        updated = engine.resume(original["id"], "Yes")
        self.assertEqual(updated["status"], "ready")
        self.assertEqual(updated["checkout"], original["checkout"])
        self.assertEqual(updated["base"], original["base"])

    def test_model_failure_can_be_retried_against_original_base(self):
        def unavailable(role, ctx):
            raise TimeoutError("private adapter detail")

        failed = self.engine(unavailable).change(REQUEST)
        self.assertEqual(failed["status"], "blocked")
        self.assertIn("TimeoutError", failed["error"])
        self.assertNotIn("private adapter detail", failed["error"])
        self.repo.git("commit", "--allow-empty", "-m", "Advance main")
        retried = self.engine().retry(failed["id"])
        self.assertEqual(retried["status"], "ready")
        self.assertEqual(retried["base"], self.base)
        self.assertEqual(retried["trigger"]["retry_of"], failed["id"])
        self.assert_no_commit(failed)

    def test_interrupt_after_ref_update_is_recoverable(self):
        class InterruptedRepo(GitRepo):
            def update_task_branch(self, branch, commit, base):
                super().update_task_branch(branch, commit, base)
                raise KeyboardInterrupt()

        state = self.engine(repository=InterruptedRepo).change(REQUEST)
        self.assertEqual(state["status"], "finalizing")
        self.assertEqual(self.repo.head(state["branch"]), state["pending_commit"])
        finished = self.engine().resume(state["id"])
        self.assertEqual(finished["status"], "ready")
        self.assertEqual(finished["commit"], state["pending_commit"])

    def test_weekly_uses_the_shared_workflow_with_forced_reproduction(self):
        engine = self.engine()
        audit = engine.weekly()
        self.assertEqual(audit["status"], "reviewed")
        self.assertEqual(audit["changed_paths"], ["README.md", "gatekeeper.py", "records.py"])
        reproduction = audit["reproductions"]["empty-username-repro"]
        self.assertTrue(reproduction["confirmed"])
        self.assertEqual([result["code"] for result in reproduction["runs"]], [1, 1])
```
