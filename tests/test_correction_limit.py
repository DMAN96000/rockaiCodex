"""How often RockFlow may correct a change by itself: the default, what counts, what is said at the end, and raising the limit
while work is open. In the fictional shop of test_everyday_tasks; model replies are scripted."""
from dataclasses import replace
import contextlib
import io
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from rockflow import memory
from rockflow.__main__ import show_change
from rockflow.core import Settings, Stop, load, save
from rockflow.engine import Engine
from test_behavior_questions import FIX, REQUEST, SHOWN, Asked, Asker
from test_everyday_tasks import edit, tested
from test_verification_workflow import approval

ABSENT = edit("orders.py", "no such line", "x")


class Limit(Asked):
    def setUp(self):
        super().setUp()
        self.configure(ask_about_tests=False)

    def wrong(self, corrections, *batches):
        """The run after every approval it asks for. Each batch replaces the last one's line."""
        self.configure(corrections=corrections)
        steps = [[edit("orders.py", "amount > 50", "amount > 51"), SHOWN]] + [
            [edit("orders.py", f"amount > {n}", f"amount > {n + 1}")] for n in range(51, 60)]
        run = self.say(REQUEST, Asker(*(batches or steps), rows=()))
        for _ in range(12):
            if not run.get("test_review_tree"):
                break
            run = self.say(approval(run))
        return run

    def test_the_default_is_four_and_a_projects_own_number_stays(self):
        raw = load(self.config)
        raw.pop("corrections")
        self.assertEqual(Settings.parse(raw, self.config.parent).corrections, 4)
        self.assertEqual(Settings.parse(dict(raw, corrections=1), self.config.parent).corrections, 1)

    def test_a_refused_edit_uses_up_no_correction(self):
        run = self.wrong(1, [ABSENT], [edit("orders.py", "amount > 50", "amount > 51"), SHOWN], [edit("orders.py", "amount > 51", "amount >= 50")])
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(["edits_rejected" in attempt for attempt in run["attempts"]], [True, False, False])

    def test_refused_edits_have_a_limit_of_their_own(self):
        run = self.wrong(2, *([edit("orders.py", f"no such line {n}", "x")] for n in range(9)))
        self.assertEqual((run["status"], len(run["attempts"])), ("blocked", 3))
        self.assertIn("the edits could not be applied", run["error"])

    def test_the_end_says_what_kept_failing_and_can_be_continued(self):
        run = self.wrong(1)
        self.assertEqual(run["status"], "blocked")
        self.assertIn("RockFlow used all its tries on this change", run["error"])
        self.assertIn("these checks did not pass", run["error"])
        self.assertIn("(2 times)", run["error"])
        self.assertIn("The same thing went wrong each time", run["error"])
        self.assertIn("Continue gives it another round", run["error"])
        self.assertTrue(self.ws.view(self.chat)["turns"][-1]["status"]["continuable"])

    def test_the_simplest_next_step_fits_what_happened(self):
        engine = self.ws.engine("shop")
        def step(paths, *said):
            attempts = [{"edits_rejected": words} for words in said]
            return engine._next_step(dict(attempts=attempts, plan=dict(paths=paths)))
        self.assertIn("say in one sentence what should happen there", step(["a.py"], "same", "same"))
        self.assertTrue(step(["a.py"], "one", "another").startswith("The simplest next step is Continue"))
        large = step(["a.py", "b.py", "c.py", "d.py", "tests/test_a.py"], "same", "same")
        self.assertIn("this change touches 4 files, so ask for one part of it first", large)

    def test_a_large_plan_is_told_in_one_sentence_and_never_stops(self):
        names = ["screen.py", "prices.py", "stock.py", "rates.py", "names.py", "terms.py"]
        for name in names:
            (self.repo.root / name).write_text("import streamlit as st\n" if name == "screen.py" else "RATE = 1\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "More fictional modules")
        base = self.repo.head("HEAD")
        note = lambda paths: Engine._size_note(self.repo, base, [*paths, "tests/test_shop.py"])
        self.assertEqual([note(names[:1]), note(names[1:5]), note(names[:3])], ["", "", ""])
        self.assertIn("both the page and what is behind it, in 4 files", note(names[:4]))
        self.assertIn("This touches 6 files", note([*names[1:], "new.py"]))
        with patch.object(Engine, "_size_note", return_value="Large."):
            run = self.wrong(1, [edit("orders.py", "amount > 50", "amount > 51"), SHOWN], [edit("orders.py", "amount > 51", "amount >= 50")])
        self.assertEqual((run["status"], run["size_note"]), ("ready", "Large."), run.get("error"))

    def test_tests_that_never_loaded_are_not_called_a_failed_change(self):
        (self.repo.root / "tests/test_missing.py").write_text("import fictional_missing_module\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "A fictional test whose import is missing")
        self.configure(corrections=1)
        run = self.say(REQUEST, Asker([FIX, SHOWN], [], [], rows=()))
        for _ in range(4):
            run = self.say(approval(run)) if run.get("test_review_tree") else run
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "environment"), run.get("error"))
        self.assertIn("Some tests could not be loaded in regression, on the original as well as with this change", run["error"])
        self.assertNotIn("used all its tries", run["error"])

    def test_a_new_test_that_cannot_load_is_the_changes_own_fault(self):
        """The original has a test with a missing import too. That excuses only that test."""
        (self.repo.root / "tests/test_missing.py").write_text("import fictional_missing_module\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "A fictional test whose import is missing")
        self.configure(corrections=0)
        run = self.say(REQUEST, Asker([FIX, dict(SHOWN, new="import module_the_change_invented\n" + SHOWN["new"])], rows=()))
        run = self.say(approval(run))
        self.assertEqual(run["status"], "blocked")
        self.assertNotIn("not a new failure", run["error"])
        self.assertIn("test_limit", run["error"])

    def test_a_check_that_never_loads_does_not_hide_a_real_failure_of_another(self):
        (self.repo.root / "legacy").mkdir()
        (self.repo.root / "legacy/test_old.py").write_text("import fictional_missing_module\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Fictional older tests whose import is missing")
        own, = load(self.config)["checks"]
        key = next(key for key in own if isinstance(own[key], list) and "tests" in own[key])
        self.configure(checks=[own, dict(own, name="second", protected_paths=["legacy/**"],
                                         **{key: ["legacy" if part == "tests" else part for part in own[key]]})])
        run = self.wrong(0)
        self.assertEqual([(row["name"], row["result"]) for row in run["attempts"][-1]["checks"]],
                         [("regression", "failed"), ("second", "import_failure")])
        self.assertNotIn("not a new failure", run["error"])
        self.assertIn("test_limit", run["error"])

    def test_two_checks_with_only_old_failures_are_not_called_the_changes_fault(self):
        (self.repo.root / "tests/test_missing.py").write_text("import fictional_missing_module\n")
        (self.repo.root / "legacy").mkdir()
        (self.repo.root / "legacy/test_old.py").write_text(
            "import unittest\n\n\nclass Old(unittest.TestCase):\n    def test_old(self):\n        self.fail('fictional')\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Fictional tests that failed before")
        own, = load(self.config)["checks"]
        key = next(key for key in own if isinstance(own[key], list) and "tests" in own[key])
        self.configure(corrections=0, checks=[own, dict(own, name="second", protected_paths=["legacy/**"],
                                                        **{key: ["legacy" if part == "tests" else part for part in own[key]]})])
        run = self.say(REQUEST, Asker([FIX, SHOWN], rows=()))
        run = self.say(approval(run)) if run.get("test_review_tree") else run
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "environment"), run.get("error"))
        self.assertIn("could not be loaded in regression, on the original", run["error"])

    def test_files_added_for_edits_never_applied_do_not_undo_the_owners_yes(self):
        """The run stopped after the plan got one more file and before the edit of it was applied."""
        self.configure(corrections=1)
        self.model = Asker([edit("orders.py", "amount > 50", "amount > 51"), SHOWN], rows=())
        run = self.say(REQUEST)
        self.model.edits = [edit("orders.py", "> 51", ">= 50"), tested("more", "orders", "self.assertEqual(orders.shipping(49), 5)")]
        observe = Engine._observe_original

        def stop(engine, record, *args, **options):
            if record.state.get("unapplied_plan"):
                raise Stop("Fictional: the original could not be observed", category="environment")
            return observe(engine, record, *args, **options)

        with patch.object(Engine, "_observe_original", stop):
            run = self.say(approval(run))
        self.assertTrue(run.get("unapplied_plan"), run.get("error"))
        checkout, git = Path(run["checkout"]), self.repo.git
        (checkout / "orders.py").write_text((checkout / "orders.py").read_text().replace("> 51", ">= 50"))
        (checkout / "page.py").write_text((checkout / "page.py").read_text() + "\nEXTRA = 1\n")
        git("add", "orders.py", "page.py", cwd=checkout)
        self.assertIn("page.py (changed)", self.say("continue")["question"])
        run = self.say("yes")
        self.assertTrue(run.get("test_review_tree"), run.get("error"))
        self.assertIn("page.py", run["plan"]["paths"])
        self.assertEqual((run["plan_additions"], [row["reason"] for row in run["plan_history"]]),
                         (["page.py"], ["The owner added files staged by hand"]))

    def test_after_a_yes_to_added_files_the_candidate_is_checked_and_not_planned_again(self):
        run = self.wrong(0)
        checkout, git = Path(run["checkout"]), self.repo.git
        (checkout / "orders.py").write_text((checkout / "orders.py").read_text().replace("> 51", ">= 50"))
        (checkout / "page.py").write_text((checkout / "page.py").read_text() + "\nEXTRA = 1\n")
        git("add", "orders.py", "page.py", cwd=checkout)
        self.assertIn("page.py (changed)", self.say("continue")["question"])
        self.model = Asker([], rows=())  # Any call to plan or implement would show.
        run = self.say("yes")
        self.assertTrue(run.get("test_review_tree"), run.get("error"))
        run = self.say(approval(run))
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(self.model.calls, [])
        with contextlib.redirect_stdout(io.StringIO()) as shown:
            show_change(self.ws.engine("shop"), run)
        self.assertIn("page.py", shown.getvalue())

    def test_raising_the_limit_keeps_open_work_open_and_uses_it(self):
        run = self.wrong(0)
        self.assertEqual((run["status"], len(run["attempts"])), ("blocked", 1))
        self.configure(corrections=3)
        status = self.ws.view(self.chat)["turns"][-1]
        self.assertFalse(status.get("settings_changed"))
        self.assertTrue(status["status"]["continuable"])
        self.model = Asker([edit("orders.py", "amount > 51", "amount >= 50")], rows=())
        run = self.say("continue")
        run = self.say(approval(run)) if run.get("test_review_tree") else run
        self.assertEqual(run["status"], "ready", run.get("error"))

    def test_a_finished_change_can_be_accepted_after_the_limit_was_raised(self):
        self.configure(corrections=1)
        run = self.say(REQUEST, Asker([FIX, SHOWN], rows=()))
        run = self.say(approval(run))
        self.configure(corrections=4)
        self.accept(run)

    def test_only_a_raise_keeps_recorded_work(self):
        settings = Settings.parse(load(self.config), self.config.parent)
        engine = lambda **changed: Engine(replace(settings, **changed), None)
        old = engine(corrections=2)
        record = {"policy": old.policy, "recovery_policy": old.recovery_policy, **old.recorded_context()}
        self.assertTrue(engine(corrections=4).matches_policy(record))
        self.assertEqual(engine(corrections=4).changed_settings(record), [])
        self.assertFalse(engine(corrections=1).matches_policy(record))
        self.assertFalse(engine(corrections=4, write=("*",)).matches_policy(record))
        self.assertFalse(engine(corrections=4, checks=()).matches_policy(record))
        # Notes kept by an early version, one file for each set of settings, are still found.
        path = settings.storage / ("project-notes-" + old.policy[:16] + ".json")
        save(path, {})
        self.assertEqual(memory.legacy_notes_path(engine(corrections=4)), path)

    def test_continue_is_in_the_panel_at_the_top(self):
        try:
            from streamlit.testing.v1 import AppTest
        except ImportError:
            self.skipTest("needs Streamlit")
        self.wrong(0)
        with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(self.ws.home)}):
            page = AppTest.from_file(str(Path(memory.__file__).parent / "dashboard/app.py"), default_timeout=60).run()
            page.button(key="open-shop").click().run()
            self.assertEqual([e.value for e in page.exception], [])
            keys = [button.key or "" for button in page.button]
            going = [key for key in keys if key.startswith("continue-")]
            self.assertEqual(len(going), 1)
            self.assertLess(keys.index(going[0]), keys.index("toggle-details"))  # Before the panel's own buttons.


if __name__ == "__main__":
    unittest.main()
