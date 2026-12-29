"""The dashboard's Python API and conversation index, on the fictional fixture, without Streamlit.

Model replies come from example.dashboard.scripted (a test double). Git, edits, unittest checks,
review records and acceptance are real.
"""
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

from exact_patch import applied_tree
from fixture_review import approve_scripted_candidates
from unittest.mock import patch

from example.dashboard import fixture, scripted
from rockflow.core import Record, Stop, TemporaryFailure, load, save
from rockflow.dashboard import view as V
from rockflow.engine import Engine
from rockflow.git import GitRepo
from rockflow.workspace import AUTOMATIC, RUNNER, Workspace, short_title, task_status

ROOT = Path(__file__).resolve().parents[1]


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        approve_scripted_candidates(self, self.root)
        self.home = fixture.create(self.root / "demo")
        self.ws = Workspace(self.home)
        scripted.LOG.clear()

    def new(self, project="pantry-planner"):
        return self.ws.create_conversation(project)["id"]

    def latest(self, conversation):
        return self.ws.view(conversation)["turns"][-1]

    def test_a_title_names_what_was_asked_not_how_to_answer_it(self):
        self.assertEqual(short_title("Analysis only. Prepare an evaluation plan for option 1 of your last answer."),
                         "Prepare an evaluation plan for option 1 of your last answer")
        self.assertEqual(short_title("analysis-only: Trace how a blocker is shown. Then stop."), "Trace how a blocker is shown")
        self.assertEqual(short_title("Read-only assessment. Is the planner sound?"), "Is the planner sound?")
        for message, title in (("Analysis only.", "Analysis only"), ("How are totals rounded? Analysis only.", "How are totals rounded?"),
                               ("Fix the crash.", "Fix the crash")):
            with self.subTest(message):
                self.assertEqual(short_title(message), title)

    def test_projects_and_the_model_list(self):
        projects = self.ws.projects()
        self.assertEqual([(p["id"], p["error"]) for p in projects], [("pantry-planner", None), ("reading-room", None)])
        self.assertEqual(projects[0]["base"], "main")
        self.assertEqual(self.ws.model_options(), ([AUTOMATIC, "Birch", "Birch Large", "Birch Mini"], 0))
        self.assertEqual(self.ws.model_choice(AUTOMATIC)["questions"]["deployment"], "birch-mini-r3")
        self.assertEqual(self.ws.model_choice("Birch Large"),
                         {"mode": "manual", "name": "Birch Large", "api_type": "dialogue-v2", "deployment": "birch-xl-r4"})
        with self.assertRaisesRegex(Stop, "not in the model list"):
            self.ws.model_choice("Oak")
        save(self.home / "models.json", {"models": [{"name": "Birch", "api_type": "dialogue-v2", "deployment": "x"}],
                                         "automatic": {"questions": "Missing", "changes": "Birch"}})
        broken = self.ws.models()
        self.assertIn("not in the list", broken["error"])
        self.assertEqual(self.ws.model_options(), ([AUTOMATIC], 0))
        self.assertIsNone(self.ws.model_choice(AUTOMATIC))  # The project adapter's own models, as before.
        (self.home / "models.json").unlink()
        self.assertEqual((self.ws.model_options(), self.ws.model_choice(AUTOMATIC)), (([AUTOMATIC], 0), None))
        entries = load(self.home / "projects.json")
        entries["projects"].append({"id": "missing", "config": "nowhere.json"})
        save(self.home / "projects.json", entries)
        self.assertTrue(self.ws.project("missing")["error"])  # Listed with its problem, not dropped.
        entries["projects"].append({"id": "no-config"})  # A hand-editing mistake names the file it is in.
        save(self.home / "projects.json", entries)
        with self.assertRaisesRegex(Stop, r"Could not read .*projects\.json: Expected fields id, config"):
            self.ws.projects()

    def test_question_options_follow_up_and_acceptance_are_recorded(self):
        conversation = self.new()
        self.ws.send(conversation, scripted.ASK)
        answered = self.latest(conversation)
        self.assertEqual(answered["status"]["key"], "answered")
        self.assertEqual(answered["run"]["model_selection"]["name"], "Birch Mini")
        self.ws.send(conversation, "Implement recommendation 2")
        view = self.ws.view(conversation)
        self.assertEqual([t["message"] for t in view["turns"]], [scripted.ASK, "Implement recommendation 2"])
        ready = view["turns"][-1]
        self.assertEqual(ready["status"]["key"], "ready")
        self.assertTrue(ready["title"].startswith("Option 2: Add scale_recipe()"))
        self.assertEqual(ready["run"]["model_selection"]["name"], "Birch")
        entry = self.ws.conversation(conversation)
        self.assertEqual(entry["title"], "How could I scale a recipe to a different number of servings?")
        self.assertEqual(len(entry["turns"]), 2)
        self.assertEqual(entry["runs"], [answered["run"]["id"], ready["run"]["id"]])
        eligibility = self.ws.acceptance("pantry-planner", ready["run"]["id"])
        self.assertTrue(eligibility["eligible"])
        self.ws.accept("pantry-planner", ready["run"]["id"], ready["run"]["commit"])
        accepted = self.latest(conversation)
        self.assertEqual(accepted["status"]["key"], "accepted")
        self.assertEqual(accepted["run"]["acceptance"]["commit"], ready["run"]["commit"])
        self.assertEqual(GitRepo(self.root / "demo" / "pantry-planner").head("main"), ready["run"]["commit"])
        self.assertEqual(self.ws.conversation(conversation)["status"], "Accepted")
        self.assertEqual([t["message"] for t in self.ws.history("pantry-planner")],
                         ["Implement recommendation 2", scripted.ASK])

    def test_changes_read_the_exact_candidate_from_git_never_the_cached_diff(self):
        conversation = self.new()
        self.ws.send(conversation, scripted.ASK)
        self.ws.send(conversation, "Implement recommendation 2")
        turn = self.latest(conversation)
        run, directory = turn["run"], Path(turn["run_directory"])
        path, cache = directory / "run.json", directory / "candidate.diff"
        repo = GitRepo(self.root / "demo" / "pantry-planner")
        exact = repo.diff(run["base"], run["candidate_tree"], complete=True)
        self.assertIn("diff --git", exact)
        ready = self.ws.candidate_patch("pantry-planner", run["id"])
        self.assertEqual((ready["state"], ready["source"], ready["base"], ready["tree"], ready["diff"]),
                         ("changes", "reviewed tree", run["base"], run["candidate_tree"], exact))
        self.assertEqual(ready["label"], f"Base {run['base'][:12]} → reviewed tree {run['candidate_tree'][:12]} "
                                         f"(commit {run['commit'][:12]})")
        stale = cache.read_text(encoding="utf-8")
        self.assertTrue(stale)

        def restarted(**changes):
            """The run record as it would be after a later pass, read by a freshly started dashboard."""
            record = load(path)
            record.pop("checkpoint", None)
            record.update(status="stopped", error="There is no change to verify", **changes)
            save(path, record)
            before = (path.read_bytes(), cache.read_bytes() if cache.exists() else None, repo.output("show-ref"))
            patch = Workspace(self.home).candidate_patch("pantry-planner", run["id"])
            self.assertEqual((path.read_bytes(), cache.read_bytes() if cache.exists() else None,
                              repo.output("show-ref")), before)  # Read-only: no record, cache or ref repaired.
            return patch

        # Every edit undone: the checkpoint is the base tree while the cached diff still holds the earlier edits.
        undone = restarted(checkpoint=repo.head(run["base"] + "^{tree}"))
        self.assertEqual((undone["state"], undone["diff"], undone["source"]), ("none", "", "checkpoint"))
        self.assertEqual(cache.read_text(encoding="utf-8"), stale)
        self.assertEqual(self.ws.diff("pantry-planner", run["id"]), stale)  # Approval evidence is left as it was.
        undone_turn = dict(turn, run=load(path), status={"key": "stopped"})
        self.assertIn(("changes", "Changes", "No changes"), V.summary_rows(undone_turn, undone["diff"], None, undone))
        self.assertNotIn("diff --git", " ".join(row[2] for row in V.summary_rows(undone_turn, undone["diff"], None,
                                                                                  undone)))

        # A nonempty checkpoint with no cached diff: the exact Git diff is still shown and exported.
        cache.unlink()
        kept = restarted(checkpoint=run["candidate_tree"])
        self.assertEqual((kept["state"], kept["diff"], kept["tree"]), ("changes", exact, run["candidate_tree"]))
        self.assertFalse(cache.exists())
        self.assertEqual(self.ws.diff("pantry-planner", run["id"]), "")

        # A recorded tree Git no longer has is unavailable, never an approximation.
        missing = restarted(checkpoint="0" * 40)
        self.assertEqual((missing["state"], missing["diff"]), ("unavailable", ""))
        self.assertIn("no longer in the repository", missing["reason"])
        self.assertIn(("changes", "Changes", "Exact patch unavailable"),
                      V.summary_rows(dict(turn, run=load(path), status={"key": "stopped"}), "", None, missing))
        cache.write_text(stale, encoding="utf-8")
        untracked = restarted()  # An older record with a cached diff but no candidate tree.
        self.assertEqual((untracked["state"], untracked["diff"]), ("unavailable", ""))
        cache.unlink()
        self.assertIsNone(restarted())  # No candidate at all: no Changes, as before.

    def test_exported_patch_rebuilds_the_recorded_tree_whatever_the_diff_settings(self):
        conversation = self.new()
        self.ws.send(conversation, scripted.ASK)
        self.ws.send(conversation, "Implement recommendation 2")
        turn = self.latest(conversation)
        run, path = turn["run"], Path(turn["run_directory"]) / "run.json"
        self.assertEqual(run["status"], "ready")
        repo = GitRepo(self.root / "demo" / "pantry-planner")
        added = repo.names("diff", "--name-only", "--diff-filter=A", "-z", run["base"], run["candidate_tree"])
        self.assertIn("pantry/scaling.py", added)  # A new file below the repository root.
        # A checkpoint that also adds a file three directories deep.
        with tempfile.TemporaryDirectory() as temp:
            env = {"GIT_INDEX_FILE": str(Path(temp) / "index")}
            repo.git("read-tree", run["candidate_tree"], env=env)
            blob = repo.output("hash-object", "-w", "--stdin", data=b"autumn: squash, apples\n")
            repo.git("update-index", "--add", "--cacheinfo", f"100644,{blob},pantry/data/seasonal/autumn.txt", env=env)
            # And edits one line in the middle of an existing file, which a zero-context hunk cannot place.
            source = repo.git("cat-file", "blob", run["candidate_tree"] + ":pantry/recipes.py")
            middle = source.replace(b"self.servings = servings", b"self.servings = int(servings)")
            self.assertNotEqual(middle, source)
            blob = repo.output("hash-object", "-w", "--stdin", data=middle)
            repo.git("update-index", "--cacheinfo", f"100644,{blob},pantry/recipes.py", env=env)
            deeper = repo.output("write-tree", env=env)
        record = load(path)
        settings = ({"diff.noprefix": "true"}, {"diff.context": "0"}, {"diff.mnemonicPrefix": "true"},
                    {"diff.noprefix": "true", "diff.context": "0", "diff.interHunkContext": "9"})
        for status, tree in (("ready", run["candidate_tree"]), ("stopped", deeper)):
            save(path, dict(record, status=status, checkpoint=tree))
            for config in settings:
                with self.subTest(status=status, config=config):
                    for key, value in config.items():
                        repo.git("config", key, value)
                    try:
                        patch = Workspace(self.home).candidate_patch("pantry-planner", run["id"])
                    finally:
                        for key in config:
                            repo.git("config", "--unset", key)
                    self.assertEqual((patch["state"], patch["tree"]), ("changes", tree))
                    self.assertEqual(applied_tree(repo, run["base"], patch["diff"].encode("utf-8")), tree)
                    self.assertTrue(patch["diff"].startswith("diff --git a/"))

        # A ready record is exact only when its commit is the reviewed tree. It never falls back to a checkpoint.
        for broken in ({"candidate_tree": deeper}, {"commit": "0" * 40}, {"commit": ""}, {"candidate_tree": ""}):
            with self.subTest(broken=broken):
                save(path, dict(record, status="ready", checkpoint=run["candidate_tree"], **broken))
                patch = Workspace(self.home).candidate_patch("pantry-planner", run["id"])
                self.assertEqual((patch["state"], patch["diff"]), ("unavailable", ""))
                self.assertEqual(patch["source"], "reviewed tree")
        save(path, record)

    def test_answers_and_review_recovery_keep_the_chosen_model(self):
        conversation = self.new()
        self.ws.send(conversation, scripted.REPEATS, "Birch Large")
        pending = self.latest(conversation)
        self.assertEqual(pending["status"]["key"], "needs_answer")
        self.assertIn("leftovers", pending["status"]["question"])
        self.ws.send(conversation, "Only the same recipe counts.", "Birch Mini")  # A new pick cannot move the task.
        ready = self.latest(conversation)
        self.assertEqual((ready["status"]["key"], ready["run"]["proof_of_fix"]["reason_code"]),
                         ("ready", "observed_pair"))
        crash = self.new()
        self.ws.send(crash, scripted.CRASH, "Birch Large")
        blocked = self.latest(crash)
        self.assertEqual([(a.get("review") or {}).get("verdict") for a in blocked["run"]["attempts"]], [None, "block", None])
        self.assertIn("Required tests did not produce passing evidence", blocked["run"]["error"])
        self.assertTrue(blocked["status"]["continuable"])
        self.ws.send(crash, "continue")
        recovered = self.latest(crash)
        self.assertEqual(recovered["status"]["key"], "stopped")
        self.assertEqual((recovered["earlier"], recovered["run"]["id"]), ([], blocked["run"]["id"]))  # The same run went on.
        self.assertGreater(recovered["run"]["model_calls"], blocked["run"]["model_calls"])
        self.assertEqual({name for _, name in scripted.LOG}, {"Birch Large"})
        self.assertIn(("review", "Birch Large"), scripted.LOG)

    def test_previews_come_from_the_candidate_commit_and_the_choice_builds_on_it(self):
        conversation = self.new()
        self.ws.send(conversation, scripted.MOCKUPS)
        mockups = self.latest(conversation)
        files = self.ws.previews("pantry-planner", mockups["run"])
        self.assertEqual([f["path"] for f in files], ["design/recipe-card/a-classic.html", "design/recipe-card/b-compact.html",
                                                      "design/recipe-card/c-detail.html"])
        self.assertIn("Lemon chickpea stew", files[1]["html"])
        self.assertEqual(self.ws.previews("pantry-planner", dict(mockups["run"], status="blocked")), [])
        self.ws.send(conversation, "Continue with design/recipe-card/b-compact.html")
        cards = self.latest(conversation)
        self.assertEqual(cards["status"]["key"], "ready")
        self.assertEqual(cards["run"]["trigger"]["prior_change"]["id"], mockups["run"]["id"])
        self.assertEqual(cards["run"]["base"], mockups["run"]["commit"])
        run = cards["run"]
        repo = GitRepo(self.root / "demo" / "pantry-planner")
        a, b, c = repo.head("main"), run["base"], run["commit"]
        whole = self.ws.acceptance("pantry-planner", run["id"], include_diff=True)
        self.assertEqual(whole["diff"], repo.diff(a, c))
        repo.git("merge", "--ff-only", b)
        layer = self.ws.acceptance("pantry-planner", run["id"], include_diff=True)
        self.assertTrue(layer["eligible"])
        self.assertEqual(layer["diff"], repo.diff(b, c))
        with self.assertRaisesRegex(Stop, "preview changed"):
            self.ws.accept("pantry-planner", run["id"], c, preview_id=whole["preview_id"])
        self.assertEqual(repo.head("main"), b)
        self.assertNotIn("acceptance", self.latest(conversation)["run"])
        self.ws.accept("pantry-planner", run["id"], c, preview_id=layer["preview_id"])
        self.assertEqual(self.latest(conversation)["run"]["acceptance"]["previous"], b)

    def test_moved_target_and_changed_settings_are_explained(self):
        first, second = self.new(), self.new()
        self.ws.send(first, scripted.MOCKUPS)
        # A different candidate on the same base. Two identical candidates committed in the same second
        # share one commit, and accepting either one accepts both.
        self.ws.send(second, scripted.ASK)
        self.ws.send(second, "Implement recommendation 2")
        one, two = self.latest(first)["run"], self.latest(second)["run"]
        self.assertNotEqual(one["commit"], two["commit"])
        self.ws.accept("pantry-planner", one["id"], one["commit"])
        eligibility = self.ws.acceptance("pantry-planner", two["id"])
        self.assertEqual(eligibility["state"], "target_moved")
        status = task_status(self.latest(second), eligibility=eligibility)
        self.assertEqual((status["key"], status.get("blocked")), ("ready", True))
        with self.assertRaisesRegex(Stop, "diverged"):
            self.ws.accept("pantry-planner", two["id"], two["commit"])
        config = Path(self.ws.project("pantry-planner")["config"])
        settings = load(config)
        settings["read"] = ["*", "README.md"]
        save(config, settings)
        changed = self.latest(second)
        self.assertTrue(changed["settings_changed"])
        self.assertIn("earlier settings", changed["status"]["detail"])
        self.assertEqual(changed["run"]["id"], two["id"])  # The history is still readable.
        self.assertEqual(len(self.ws.history("pantry-planner")), 3)
        with self.assertRaisesRegex(Stop, "configuration changed"):
            self.ws.send(second, "continue")

    def test_provider_stop_and_one_task_at_a_time(self):
        conversation = self.new()
        self.ws.send(conversation, scripted.EXPORT)
        stopped = self.latest(conversation)
        self.assertEqual(stopped["status"]["key"], "stopped")
        self.assertTrue(stopped["status"]["retry_at"])
        with self.assertRaisesRegex(Stop, "Provider rate limit: resume after"):
            self.ws.send(conversation, "continue")
        gate, entered = threading.Event(), threading.Event()
        original = scripted.PantryModel._intake

        def slow(ctx):
            entered.set()
            gate.wait(30)
            return original(ctx)

        other = self.new()
        with patch.object(scripted.PantryModel, "_intake", staticmethod(slow)):
            RUNNER.start(self.ws, other, scripted.ASK)
            self.assertTrue(entered.wait(30))
            self.assertEqual(RUNNER.active()["conversation"], other)
            live = self.ws.view(other)
            self.assertTrue(live["live"])
            self.assertEqual(live["turns"][-1]["status"]["key"], "investigating")
            self.assertTrue(self.ws.view(conversation)["busy_elsewhere"])
            with self.assertRaisesRegex(Stop, "One task runs at a time"):
                RUNNER.start(self.ws, conversation, "continue")
            gate.set()
            self.assertTrue(RUNNER.wait(60))
        self.assertEqual(self.latest(other)["status"]["key"], "answered")
        RUNNER.start(self.ws, other, "Anything", "Oak")
        self.assertTrue(RUNNER.wait(30))
        self.assertIn("not in the model list", self.ws.view(other)["error"])

    def test_read_only_views_need_no_streamlit(self):
        code = ("import sys, rockflow.workspace, rockflow.dashboard.view, rockflow.dashboard.preview;"
                "sys.exit(1 if 'streamlit' in sys.modules else 0)")
        result = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_analysis_worker_waits_retries_then_exits_mid_call(self):
        conversation = self.new()
        waits, reads = [], []
        complete, note = scripted.PantryModel.complete, Record.note

        def observe_read(record, stage, **details):
            note(record, stage, **details)
            if stage == "inspection" and record.state.get("kind") == "analysis":
                reads.append(self.latest(conversation)["status"]["detail"])

        def runner(model, role, system, ctx):
            if role == "analysis" and ctx["observations"]:
                waits.append(self.latest(conversation)["status"]["detail"])
                if len(waits) == 1:
                    model.last_call = {"role": role, "category": "provider_unavailable"}
                    raise TemporaryFailure("Synthetic transport failure")
                model.last_call = None
                raise SystemExit  # The worker disappears with its last model_call still on disk.
            return complete(model, role, system, ctx)

        with patch.object(scripted.PantryModel, "complete", runner), patch.object(Record, "note", observe_read), \
                patch.object(Engine, "pause", staticmethod(lambda seconds: None)):
            RUNNER.start(self.ws, conversation, scripted.ASK)
            self.assertTrue(RUNNER.wait(10))
        self.assertEqual(reads, ["Reading locally"])
        self.assertEqual(len(waits), 2)
        self.assertRegex(waits[0], r"Waiting on the model · \d+s elapsed")
        self.assertRegex(waits[1], r"Retrying after a temporary provider failure · \d+s elapsed")
        stopped = self.latest(conversation)
        self.assertEqual((stopped["run"]["status"], stopped["status"]["key"]), ("running", "stopped"))
        self.assertNotIn("elapsed", stopped["status"]["detail"])
        self.assertIn("may repeat earlier inspections", stopped["status"]["detail"])
        self.ws.send(conversation, "continue")
        answered = self.latest(conversation)
        self.assertEqual(answered["status"]["key"], "answered")
        self.assertEqual(answered["run"]["retry_of"], stopped["run"]["id"])
        self.assertEqual([run["id"] for run in answered["earlier"]], [stopped["run"]["id"]])


    def test_a_separate_request_can_start_after_a_timed_out_turn(self):
        """Live: a request timed out, the turn stayed pending, and the composer did not act on --new as it said to."""
        conversation = self.new()
        long = "Trace every caller of the scaling code across the repository and explain each one in detail."
        actual, timed = scripted.PantryModel.complete, []

        def complete(model, role, system, ctx):
            if role == "analysis" and ctx.get("request") == long and ctx.get("observations"):
                timed.append(role)
                raise TemporaryFailure("Model runner timed out after 240 seconds")
            return actual(model, role, system, ctx)

        with patch.object(scripted.PantryModel, "complete", complete):
            self.ws.send(conversation, long)
            stopped = self.latest(conversation)
            self.assertEqual((stopped["run"]["status"], stopped["status"]["key"]), ("blocked", "stopped"))
            self.assertIn("timed out after 240 seconds", stopped["status"]["detail"])
            self.assertIn("smaller first step with --new", stopped["status"]["detail"])  # Suggested, never done for you.
            attempts = len(timed)
            with self.assertRaisesRegex(Stop, "A turn is pending.*start the message with --new"):
                self.ws.send(conversation, "How is a recipe scaled?")
            with self.assertRaisesRegex(Stop, "Write the separate request after --new"):
                self.ws.send(conversation, "--new  ")
            state = self.ws.send(conversation, "--new " + scripted.ASK)
        self.assertEqual((state["status"], state["request"]), ("analyzed", scripted.ASK))
        self.assertEqual(len(timed), attempts)  # The timed-out request was not sent again.
        turns = self.ws.view(conversation)["turns"]
        self.assertEqual([turn["run"]["status"] for turn in turns], ["blocked", "analyzed"])
        self.assertEqual(turns[0]["run"]["id"], stopped["run"]["id"])  # The interrupted run and its records remain.
        self.assertTrue(Path(turns[0]["run_directory"]).is_dir())
        self.assertNotIn("follow_up", turns[1]["run"])  # A separate request carries nothing of the stopped one.

    def test_an_interrupted_turn_says_how_to_start_a_separate_request(self):
        view = {"turn": {"status": "dispatched"}, "run": {"status": "interrupted", "error": "Interrupted."}}
        self.assertIn("--new", task_status(view)["detail"])
        timed = {"turn": {"status": "dispatched"},
                 "run": {"status": "blocked", "error": "Model runner timed out after 240 seconds",
                         "failure_category": "temporary_failure"}}
        self.assertIn("smaller first step", task_status(timed)["detail"])
        for error, category in (("A check failed.", "tool"), ("Git fetch timed out after 60 seconds", "tool")):
            other = {"turn": {"status": "dispatched"}, "run": {"status": "blocked", "error": error, "failure_category": category}}
            self.assertNotIn("smaller first step", task_status(other)["detail"])  # Only a model call that timed out.


if __name__ == "__main__":
    unittest.main()
