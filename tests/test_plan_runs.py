"""A plan that needs something run: said before any edit when nothing can do it, and one command run on the exact change.

In the fictional shop of test_everyday_tasks. Its ledger has 14,007 rows with other amounts somewhere in the middle, so no excerpt and no small test
gives the total. Model replies are scripted. Git, the runs, approvals and Accept are real.
"""
from hashlib import sha256
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from rockflow import plan_runs
from rockflow.core import Stop, load, save
from rockflow.dashboard import view
from test_behavior_questions import Asker
from test_everyday_tasks import edit, tested
from test_fewer_stops import DISCOUNT, DOCUMENTED, REQUEST, RIGHT_AT_ONCE, TEST, Discount, Journey
from test_verification_workflow import approval

ROWS = ["1"] * 9000 + ["842399"] + ["3"] * 4702 + ["1"] * 5007
TOTAL = str(sum(map(int, ROWS)))
TOOL = "import sys\nprint('rows added:', sum(int(line) for line in open(sys.argv[1])))\n"
STEP = "Run the ledger total over the whole ledger and compare it."
COMMAND = dict(file="tools/total.py", args=["ledger.txt"], timeout=30)


class Planner(Discount):
    """A plan with these steps, runs and checks. Everything the reviewer and the implementer were given is kept."""

    def __init__(self, *batches, steps=(STEP,), runs=None, checks=None):
        super().__init__(*(batches or ([RIGHT_AT_ONCE, TEST],)))
        self.objected, self.steps, self.runs, self.checks, self.given = True, list(steps), runs, checks, []

    def complete(self, role, system, ctx):
        self.given.append((role, ctx))
        reply = super().complete(role, system, ctx)
        if role == "plan" and "steps" in reply:
            reply = dict(reply, steps=["Add the member total.", *self.steps])
            if self.runs is not None:
                reply["runs"] = self.runs
            if self.checks is not None:
                reply["checks"] = self.checks
        return reply

    def told(self, role):
        return [ctx for name, ctx in self.given if name == role and ctx.get("observations") != "inspect"]


class Shop(Journey):
    def setUp(self):
        super().setUp()
        self.tool(TOOL)
        (self.repo.root / "ledger.txt").write_text("\n".join(ROWS) + "\n")
        self.commit("A fictional ledger and its total")

    def tool(self, source):
        (self.repo.root / "tools").mkdir(exist_ok=True)
        (self.repo.root / "tools" / "total.py").write_text(source)

    def commit(self, message):
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", message)

    def check(self, **fields):
        self.configure(checks=[*load(self.config)["checks"], dict(dict(name="full_total", argv=["{python}", "tools/total.py", "ledger.txt"], kind="static",
                                                                       always=False, purpose="Adds up the whole ledger."), **fields)])

    def until(self, run, stop):
        """Answer the behavior question; stop at the first question of this kind."""
        while run["status"] == "needs_input" and stop not in run:
            run = self.say(approval(run) if run.get("test_review_tree") else "yes")
        return run


class NothingCanRunIt(Shop):
    def asked(self, model=None):
        model = model or Planner()
        run = self.until(self.say(REQUEST, model), "run_review")
        self.assertIn("run_review", run, run.get("error"))
        self.assertEqual([name for name, _ in model.given if name == "implement"], [])
        self.assertEqual(run["attempts"], [])
        return run

    def test_it_is_said_before_any_edit_with_the_two_choices(self):
        run = self.asked()
        self.assertIn(STEP, run["question"])
        self.assertIn("no configured check", run["question"])
        self.assertIn("go on without it", run["question"])
        self.assertIn("add a check", run["question"])

    def test_going_on_without_it_reaches_the_reviewer_and_the_result(self):
        run = self.asked()
        run, _ = self.finish(self.say("go on without it"))
        self.assertEqual(run["status"], "ready", run.get("error"))
        for role in ("implement", "review"):
            agreed = self.model.told(role)[-1]["agreed_without_running"]
            self.assertEqual([row["step"] for row in agreed["steps"]], [STEP])
            self.assertIn("Nobody ran", agreed["instructions"])
        self.assertIn("Not run, as you agreed before any edit: " + STEP, view.confirmed(run))
        self.accept(run)

    def test_choosing_a_check_edits_nothing_and_says_how(self):
        self.asked()
        run = self.say("add a check")
        self.assertEqual((run["status"], run["blocker"]["code"], run["attempts"]), ("blocked", "check_to_add", []))
        self.assertIn(STEP, run["error"])
        self.assertIn(REQUEST, run["error"])
        self.assertNotIn("implement", [name for name, _ in self.model.given])

    def test_a_bare_continue_is_no_answer(self):
        self.asked()
        plans = len(self.model.told("plan"))
        with self.assertRaisesRegex(Stop, "go on without it, add a check"):
            self.say("continue")
        run = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertEqual((run["status"], "run_review" in run, len(self.model.told("plan"))), ("needs_input", True, plans))

    def test_another_answer_plans_again(self):
        self.asked()
        self.model.steps, self.model.runs = ["Keep the ledger as it is."], []
        run = self.say("The ledger has nothing to do with it.")
        self.assertNotIn("run_review", run)
        self.assertEqual(self.model.told("plan")[-1]["answers"][-1]["answer"], "The ledger has nothing to do with it.")
        self.assertEqual(self.finish(run)[0]["status"], "ready")

    def test_a_plan_that_says_so_itself_is_asked_about_too(self):
        run = self.asked(Planner(steps=["The whole ledger still adds up."], runs=[dict(step=2)]))
        self.assertIn("The whole ledger still adds up.", run["question"])

    def test_ordinary_steps_are_not(self):
        steps = ["Run the configured regression check.", "Run the tests.", "Let the import run faster.", "Show the total when the job runs.",
                 "Execute the unit tests and the lint check"]
        run, stops = self.finish(self.say(REQUEST, Planner(steps=steps)))
        self.assertEqual((run["status"], "other" in stops), ("ready", False), run.get("error"))

    def test_the_page_has_a_button_for_each_choice(self):
        self.asked()
        from test_fewer_stops import OnScreen, RUNNER
        page = OnScreen.page(self)
        self.assertEqual([e.value for e in page.exception], [])
        labels = [b.label for b in page.button]
        self.assertIn("Add a check first", labels)
        next(b for b in page.button if b.label == "Go on without it").click().run()
        self.assertTrue(RUNNER.wait(60))
        run = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertEqual([row["what"] for row in run["agreed_runs"]], [STEP])


class ACheckCanRunIt(Shop):
    def test_a_check_the_step_names_is_bound_although_the_plan_forgot_it(self):
        self.check()
        model = Planner(steps=["Run full_total on the whole ledger."])
        run, stops = self.finish(self.say(REQUEST, model))
        self.assertEqual((run["status"], "other" in stops), ("ready", False), run.get("error"))
        row = next(row for row in run["attempts"][-1]["checks"] if row["name"] == "full_total")
        self.assertEqual(row["result"], "passed")
        self.assertIn(TOTAL, str(model.told("review")[-1]["checks"]))

    def test_its_missing_input_or_program_stops_before_any_edit(self):
        for fields, code, words in ((dict(argv=["{python}", "tools/total.py", "--input", "gone.txt"]), "check_input_missing", "gone.txt"),
                                    (dict(argv=["no-such-fictional-program", "ledger.txt"]), "check_program_missing", "no-such-fictional-program")):
            with self.subTest(code):
                self.setUp()
                self.check(**fields)
                model = Planner(steps=["Run full_total on the whole ledger."])
                run, _ = self.finish(self.say(REQUEST, model))
                self.assertEqual((run["status"], run["blocker"]["code"], run["attempts"]), ("blocked", code, []), run.get("error"))
                self.assertIn(words, run["error"])
                self.assertNotIn("implement", [name for name, _ in model.given])


class OneCommand(Shop):
    def planned(self, *batches, inputs=("ledger.txt",), **command):
        model = Planner(*batches, runs=[dict(step=2, command=dict(COMMAND, **command), inputs=list(inputs))])
        return self.until(self.say(REQUEST, model), "test_review_tree")

    def test_it_runs_on_the_exact_change_after_the_usual_approval(self):
        with tempfile.TemporaryDirectory() as folder:
            marker = Path(folder) / "ran"
            self.tool(TOOL + f"open({str(marker)!r}, 'a').write('x')\n")
            self.commit("It leaves a mark")
            run = self.planned()
            self.assertFalse(marker.exists())
            for words in ("tools/total.py ledger.txt", "30 seconds", "your account"):
                self.assertIn(words, run["question"])
            self.assertIn(f"Run reviewed tests {run['id']} {run['test_review_tree']}", run["question"])
            tree = run["test_review_tree"]
            run = self.say(approval(run))
            self.assertEqual((run["status"], marker.read_text()), ("ready", "x"), run.get("error"))
        ran = run["attempts"][-1]["command_run"]
        self.assertEqual((ran["code"], ran["tree"], ran["timeout"]), (0, tree, 30))
        self.assertEqual(ran["inputs"], [dict(path="ledger.txt", bytes=len((self.repo.root / "ledger.txt").read_bytes()),
                                              sha256=sha256((self.repo.root / "ledger.txt").read_bytes()).hexdigest())])
        shown = self.model.told("review")[-1]["planned_command"]
        self.assertIn("rows added: " + TOTAL, shown["output"])
        self.assertEqual((shown["exit_code"], shown["cut"]), (0, False))
        self.assertTrue(any("Run once after your approval" in line and "total.py" in line for line in view.confirmed(run)))
        self.assertNotIn(TOTAL, self.repo.output("show", run["commit"]))
        self.accept(run)

    def test_a_correction_after_the_review_gets_the_output_too(self):
        run = self.planned([RIGHT_AT_ONCE, TEST], [DOCUMENTED])
        self.model.objected = False  # The review finds one thing after the command ran.
        run = self.say(approval(run))
        told = [ctx["feedback"] for ctx in self.model.told("implement") if (ctx.get("feedback") or {}).get("command_output")]
        self.assertTrue(told, run.get("error"))
        self.assertIn(TOTAL, told[0]["command_output"]["output"])

    def test_long_output_is_cut_for_the_reviewer_and_whole_in_the_record(self):
        self.tool("print('first line')\nfor n in range(4000): print('row', n)\nprint('last line')\n")
        self.commit("A long one")
        run = self.say(approval(self.planned()))
        self.assertEqual(run["status"], "ready", run.get("error"))
        shown = self.model.told("review")[-1]["planned_command"]
        self.assertTrue(shown["cut"])
        self.assertLess(len(shown["output"]), 8000)
        for words in ("first line", "last line", "characters cut"):
            self.assertIn(words, shown["output"])
        ran = run["attempts"][-1]["command_run"]
        directory = self.ws.engine("shop").status_path(run["id"]).parent
        self.assertIn("row 2000\n", (directory / ran["output_file"]).read_text())
        self.assertNotIn("row 2000", (directory / "run.json").read_text())
        self.assertEqual(self.repo.output("show", "--name-only", "--format=", run["commit"]).split(), ["orders.py", "tests/test_member.py"])

    def test_what_it_writes_reaches_neither_the_commit_nor_the_checkout(self):
        self.tool(TOOL + "open('left_behind.txt', 'w').write('x')\n")
        self.commit("It writes")
        run = self.say(approval(self.planned()))
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertNotIn("left_behind", self.repo.output("ls-tree", "-r", "--name-only", run["commit"]))
        self.assertFalse((self.repo.root / "left_behind.txt").exists())

    def test_one_that_changes_project_files_gives_no_result(self):
        self.tool(TOOL + "open('orders.py', 'a').write('x = 1')\n")
        self.commit("It changes a project file")
        run = self.say(approval(self.planned()))
        self.assertEqual((run["status"], run["blocker"]["code"]), ("blocked", "command_unfinished"), run.get("error"))
        self.assertIn("modified tracked files", run["error"])
        self.assertEqual(self.model.told("review"), [])

    def test_a_plan_with_a_run_still_takes_a_file_it_did_not_name(self):
        extra = dict(path="helper.py", old="", new="RATE = 90\n")
        run = self.planned([RIGHT_AT_ONCE, TEST, extra])
        self.assertIn("helper.py", run["plan"]["paths"])
        self.assertEqual(run["plan"]["runs"][0]["command"]["file"], "tools/total.py")

    def test_no_argument_names_what_a_model_may_not_read(self):
        cfg = self.ws.engine("shop").cfg
        files = ["ledger.txt", "tools/total.py", "secrets/api.txt", "config/.env", "data/a.txt", "data/.keep", ".gitignore"]
        for arg in ("secrets/api.txt", "secrets", "config/.env", "-o/etc/passwd", "@/etc/passwd", "-o../x", "./secrets/api.txt", "secrets//api.txt",
                    "--in=secrets/api.txt", "a=secrets/api.txt", "/etc/passwd", "../x", "~/x", "http://example.invalid/x", "data/../../x", "x,/etc/passwd",
                    "*.txt", "secrets/ap?.txt", "in:secrets/api.txt", "-vvsecrets/api.txt", "secrets/api.txt ", "SECRETS/API.TXT", "-x.env"):
            with self.subTest(arg), self.assertRaisesRegex(Stop, "only gets files of this project"):
                plan_runs._command(dict(file="tools/total.py", args=[arg]), cfg, files)
        for arg in ("ledger.txt", "./ledger.txt", "data/a.txt", "data", "--in=data/a.txt", "--limit", "5", "-v", "out.html", "2026-01-31"):
            plan_runs._command(dict(file="tools/total.py", args=[arg]), cfg, files)
        with self.assertRaises(Stop):
            plan_runs._command(dict(file="tools//total.py"), cfg, files)

    def test_a_malformed_row_is_the_models_to_correct(self):
        cfg = self.ws.engine("shop").cfg
        for row in (dict(step=1, check=["x"]), dict(step=1, check={}), dict(step=[1]), dict(step=1, command=[]), "x"):
            with self.subTest(row), self.assertRaises(Stop):
                plan_runs.read([row], ["Do it."], {}, cfg)

    def test_only_a_healthy_check_goes_on(self):
        known = {"tools/build.py", "ledger.txt"}
        check = lambda *argv: SimpleNamespace(argv=argv, always=True, protected_paths=("conftest.py",))
        for argv in (("{python}", "tools/build.py", "out.html"), ("{python}", "-m", "tests.test_app"), ("{python}", "tools/build.py", "example.com"),
                     ("{python}", "./tools/build.py", "--input", "./ledger.txt"), ("{python}", "tools/build.py", "-o", "new.csv")):
            self.assertEqual(plan_runs.missing_inputs(check(*argv), known), [], argv)
        self.assertEqual(plan_runs.missing_inputs(check("{python}", "tools/gone.py", "--data", "gone.csv"), known), ["tools/gone.py", "gone.csv"])
        self.assertEqual(plan_runs.missing_inputs(SimpleNamespace(argv=("{python}", "tools/build.py", "gone.txt"), always=False,
                                                                  protected_paths=("gone.txt", "conftest.py")), known), ["gone.txt"])

    def test_steps_about_code_are_no_runs(self):
        for step in ("Call the handler and run the callback after saving.", "Extract parse(), and run it on every line in load().",
                     "Run it in a worker thread instead of the request.", "Execute the query with a bound parameter in orders.py.", "Run test_orders.py"):
            self.assertIsNone(plan_runs._spotted(1, step, {}), step)
        for step in ("Verify by running the tool over the ledger", "Run tools/total.py ledger.txt", "Then run the script and report the total.",
                     "Run the ledger total over the whole ledger.", "Execute the import on the full input."):
            self.assertTrue(plan_runs._spotted(1, step, {}), step)

    def test_a_new_run_asks_again_under_the_settings_and_files_of_now(self):
        run = self.planned()
        self.configure(read=["orders.py", "tests/*"])
        _, recovery = self.ws.engine("shop")._revalidation(run, self.repo, self.ws.engine("shop")._run_directory(run["id"]))
        self.assertEqual(recovery["plan"]["runs"], [dict(step=2, what=STEP)])  # The command is gone: nothing covers the step, so it is asked about.
        _, recovery = self.ws.engine("shop")._revalidation(dict(run, agreed_runs=[dict(what=STEP, why="x", time="")]), self.repo,
                                                           self.ws.engine("shop")._run_directory(run["id"]))
        self.assertNotIn("agreed_runs", recovery)
        blocked = dict(run, status="blocked", feedback=dict(review="x", command_output=dict(output="OLD")))
        _, recovery = self.ws.engine("shop")._revalidation(blocked, self.repo, self.ws.engine("shop")._run_directory(run["id"]))
        self.assertNotIn("OLD", str(recovery))  # What it printed belongs to the settings and the source of then.

    def test_on_a_moved_target_neither_the_agreement_nor_the_output_goes_along(self):
        self.configure(corrections=0)
        gone = dict(COMMAND, file="tools/gone.py")
        model = Planner(runs=[dict(step=2, command=gone, inputs=["ledger.txt"])])
        model.objected = False
        run = self.until(self.say(REQUEST, model), "run_review")
        run = self.finish(self.say("go on without it"))[0]
        self.assertEqual(run["status"], "blocked")
        (self.repo.root / "tools/gone.py").write_text(TOOL)
        self.commit("The fictional tool exists now")
        self.model.batches, self.model.edits = [[DOCUMENTED]], [DOCUMENTED]
        self.finish(self.say("continue"))
        self.assertNotIn("agreed_without_running", self.model.told("review")[-1])

    def test_a_failing_one_is_corrected_as_a_failed_check_and_approved_again(self):
        self.tool("import sys\nsys.path.insert(0, '.')\nimport orders\nsys.exit(0 if orders.member_total.__doc__ else 'No description.')\n")
        self.commit("It wants a description")
        documented = edit("orders.py", "def member_total(lines):\n", 'def member_total(lines):\n    """What a member pays."""\n')
        run = self.planned([RIGHT_AT_ONCE, TEST], [documented])
        first = run["test_review_tree"]
        run = self.say(approval(run))
        self.assertIn("test_review_tree", run, run.get("error"))
        self.assertNotEqual(run["test_review_tree"], first)
        self.assertIn("No description.", str(self.model.told("implement")[-1]["feedback"]))
        self.assertIn("the command from the plan", run["question"] + str(run.get("test_review_supersedes")))
        self.assertEqual(self.model.told("review"), [])
        self.assertEqual(self.say(approval(run))["status"], "ready")

    def test_one_that_takes_too_long_stops_with_the_way_on(self):
        self.tool("import time\ntime.sleep(60)\n")
        self.commit("A slow one")
        run = self.say(approval(self.planned(timeout=1)))
        self.assertEqual((run["status"], run["blocker"]["code"]), ("blocked", "command_unfinished"), run.get("error"))
        self.assertIn("1 second", run["error"])
        self.assertEqual(self.model.told("review"), [])

    def test_no_optional_setting_runs_it_without_the_person(self):
        for setting in ("run_checks_after_yes", "review_before_first_run"):
            with self.subTest(setting):
                self.setUp()
                self.configure(**{setting: True})
                run = self.planned()
                self.assertIn("test_review_tree", run, run.get("error"))
                self.assertIn("tools/total.py", run["question"])

    def test_what_cannot_run_is_said_before_any_edit(self):
        for change, words in ((dict(file="tools/gone.py"), "tools/gone.py"), (dict(inputs=("gone.txt",)), "gone.txt")):
            with self.subTest(words):
                self.setUp()
                command = dict(COMMAND, **{key: value for key, value in change.items() if key == "file"})
                model = Planner(runs=[dict(step=2, command=command, inputs=list(change.get("inputs", ["ledger.txt"])))])
                run = self.until(self.say(REQUEST, model), "run_review")
                self.assertIn("run_review", run, run.get("error"))
                self.assertIn(words, run["question"])
                run = self.until(self.say("go on without it"), "test_review_tree")
                self.assertNotIn("one command", run["question"])
                run = self.say(approval(run))
                self.assertEqual((run["status"], "command_run" in run["attempts"][-1]), ("ready", False), run.get("error"))

    def test_only_one_command_on_a_project_file_is_a_plan(self):
        engine = self.ws.engine("shop")
        from rockflow import plan_runs
        good = [dict(step=1, command=COMMAND, inputs=["ledger.txt"])]
        self.assertEqual(plan_runs.read(good, [STEP], engine.checks, engine.cfg)[0]["command"]["args"], ["ledger.txt"])
        for rows in ([*good, dict(step=1, command=COMMAND)], [dict(step=2)], [dict(step=True)], [dict(step=1, check="unknown")],
                     [dict(step=1, shell="ls")], [dict(step=1, check="regression", command=COMMAND)],
                     *([dict(step=1, command=dict(COMMAND, **bad))] for bad in (
                         dict(file="/usr/bin/env"), dict(file="../total.py"), dict(file="tools/total.sh"), dict(file="-c.py"), dict(args="x"),
                         dict(args=["../ledger.txt"]), dict(args=["--to=/etc"]), dict(args=["~/x"]), dict(args=["https://example.test/"]),
                         dict(timeout=0), dict(timeout=601), dict(timeout=True), dict(args=["x"] * 13)))):
            with self.subTest(rows), self.assertRaises(Stop):
                plan_runs.read(rows, [STEP], engine.checks, engine.cfg)

    def test_an_approval_holds_for_this_command_only(self):
        run = self.planned()
        path = self.ws.engine("shop").status_path(run["id"])
        state = load(path)
        state["plan"]["runs"][0]["command"]["args"] = ["other.txt"]
        state["plan"]["runs"][0]["inputs"] = []
        save(path, state)
        again = self.say(approval(run))
        self.assertIn("test_review_tree", again, again.get("error"))
        self.assertIn("other.txt", again["question"])
        self.assertNotIn("command_run", str(again["attempts"]))

    def changed(self, run):
        """The same change with another command: the recorded plan names other.txt by now, and the first reply was sent."""
        path = self.ws.engine("shop").status_path(run["id"])
        state = load(path)
        state["plan"]["runs"][0]["command"]["args"] = ["other.txt"]
        state["plan"]["runs"][0]["inputs"] = ["other.txt"]
        save(path, state)
        return self.say(approval(run))

    def test_a_saved_reply_cannot_approve_the_command_that_replaced_the_one_it_was_shown_with(self):
        (self.repo.root / "other.txt").write_text("128\n")
        self.commit("Another fictional ledger")
        run = self.planned()
        first = approval(run)
        again = self.changed(run)
        self.assertEqual(again["test_review_tree"], run["test_review_tree"])  # The change itself is the same one.
        self.assertIn("other.txt", again["question"])
        self.assertNotEqual(approval(again), first)
        for stale in (first, f"Run reviewed tests {run['id']} {run['test_review_tree']}"):
            with self.assertRaises(Stop) as refused:
                self.say(stale)
            self.assertIn("other.txt", str(refused.exception))
            self.assertIn(approval(again), str(refused.exception))
        waiting = self.ws.view(self.chat)["turns"][-1]["run"]
        self.assertEqual((waiting["status"], waiting["test_review_tree"]), ("needs_input", run["test_review_tree"]))
        self.assertNotIn("command_run", str(waiting["attempts"]))
        done = self.say(approval(again))
        self.assertEqual(done["status"], "ready", done.get("error"))
        self.assertIn("rows added: 128", str(self.model.told("review")[-1]["planned_command"]))

    def test_the_question_and_the_button_name_the_command_they_were_drawn_with(self):
        try:
            from streamlit.testing.v1 import AppTest
        except ImportError:
            self.skipTest("Streamlit is not installed")
        (self.repo.root / "other.txt").write_text("128\n")
        self.commit("Another fictional ledger")
        keys = []
        for change in (lambda: self.planned(), lambda: self.changed(run)):
            run = change()
            self.assertIn(approval(run), run["question"])
            with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}):
                page = AppTest.from_file(str(Path(plan_runs.__file__).parent / "dashboard/app.py"), default_timeout=60)
                page.run()
                page.button(key="open-shop").click().run()
            button, = [b for b in page.button if b.label == "Approve this candidate to run checks"]
            keys.append(button.key)
        self.assertNotEqual(*keys)


if __name__ == "__main__":
    unittest.main()
