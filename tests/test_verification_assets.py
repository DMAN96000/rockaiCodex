"""Existing verification assets: the tests, fixtures and helpers a project's unittest discovery depends on.

An implementer edit to one is refused before anything is written, whatever the check's own protection settings, and
the implementer is told to put new assertions in a new test module. A plan may still name such a file. A candidate
that already staged an edit to one (before this refusal existed) is blocked with what the owner can do, and Continue
is not offered: it would keep the same edits. Nothing here edits, deletes or skips an existing test, and a fixture is
never evidence. A run blocked here by an earlier build reads as the same stop.

Uses the fictional task board and Streamlit stand-in of test_layout_and_additive. Model replies are scripted. Git,
the unittest runs, approvals and acceptance are real and stay in a temporary folder.
"""
from contextlib import nullcontext
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from rockflow.core import Stop, load, save
from rockflow.engine import Engine
from rockflow.workspace import task_status
import test_layout_and_additive as board

EXISTING, FIXTURE, PROBE, ADDED = board.EXISTING, board.FIXTURE, board.PROBE, board.ADDED
MOVE = "Move the Export button above the task table."
CAPTION = "Rename the table caption to All tasks."
REFUSED = "Existing verification assets stay as they are: "
BLOCKED = "Existing verification assets need project-owner reconciliation before this candidate can be checked: "
# The existing test pins what the request changes: Export below the task table. It passes on the original.
PINNED = board.ST_EXISTING + '''
    def test_export_is_below_the_table(self):
        shown = [element["key"] for element in streamlit.run(board.page, [])]
        self.assertLess(shown.index("tasks"), shown.index("export"))
'''
SKIPPED = PINNED.replace("    def test_export_is_below_the_table", "    @unittest.skip(\"moved\")\n"
                         "    def test_export_is_below_the_table")
REWRITTEN = board.ST_EXISTING + "\n    def test_caption(self):\n        self.assertTrue(True)\n"
TASKS = json.dumps(board.TASKS, indent=1) + "\n"


def configure(case, change):
    config = Path(json.loads((case.ws.home / "projects.json").read_text())["projects"][0]["config"])
    raw = load(config)
    change(raw)
    save(config, raw)


def hand_written(raw):
    """The discovery check an owner typed: unittest discovery and nothing else, so its own settings protect no file."""
    regression = raw["checks"][0]
    regression.pop("protect_baseline_tests", None)
    regression["protected_paths"] = []


class Assets(board.Board):
    """The Streamlit board with tests/test_board.py, a fixture and a stand-in under tests/, checked by a hand-written
    discovery check."""
    app, files, probe_text = board.ST_APP, board.ST_FILES, board.ST_PROBE
    probe = False

    def setUp(self):
        super().setUp()
        configure(self, hand_written)

    def staged(self, run, path):
        return self.repo.git("show", f"{run['candidate_tree']}:{path}").decode()

    def assert_edit_refused_before_it_is_written(self, run, *paths):
        """The implementer was told, asked once more, and stopped when it repeated the edit. Nothing reached the asset."""
        told = REFUSED + ", ".join(paths) + "."
        self.assertEqual(self.model.implement_calls, 2)
        self.assertTrue(self.model.feedback[1]["edit_error"].startswith(told), self.model.feedback)
        self.assertIn("Put new assertions in a new test module that discovery collects", self.model.feedback[1]["edit_error"])
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "unchanged_failure"), run.get("error"))
        self.assertIn("the implementer repeated edits that were already refused: " + told, run["error"])
        candidate = self.ws.candidate_patch("board", run["id"])
        for path in paths:
            self.assertNotIn("b/" + path, (candidate or {}).get("diff") or "")
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)


class NoTests(Assets):
    """No test files and no checks: nothing is an existing verification asset, and a new test module is written."""
    files = {**board.ST_FILES, EXISTING: None, FIXTURE: None}

    def setUp(self):
        super().setUp()
        configure(self, lambda raw: raw.update(checks=[]))

    def test_a_new_test_module_is_written_and_nothing_is_refused(self):
        """Without a check nothing runs the new test, so it is not evidence either: the run stays unverified."""
        run = self.run_request(CAPTION, [board.edit(self.app, board.st_captioned(self.app)),
                                         board.added(board.ST_CAPTION_TEST)], [])
        self.assertNotIn("Existing verification assets", run.get("error") or "")
        self.assertNotIn("edit_error", self.model.feedback[-1] or {})
        self.assertIn("b/" + ADDED, self.ws.candidate_patch("board", run["id"])["diff"])
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)


class ExistingUnitTests(Assets):
    def test_an_edit_to_an_existing_test_is_refused_before_it_is_written(self):
        run = self.run_request(CAPTION, [board.edit(self.app, board.st_captioned(self.app)),
                                         board.edit(board.ST_EXISTING, REWRITTEN, path=EXISTING)])
        self.assert_edit_refused_before_it_is_written(run, EXISTING)
        self.assertEqual((self.repo.root / EXISTING).read_text(), board.ST_EXISTING)

    def test_the_implementer_is_told_and_puts_its_test_in_a_new_module(self):
        """The first batch edits the existing test and is refused whole; the next adds a module instead. The existing
        test is unchanged, still runs on both versions, and the new test is the evidence."""
        captioned = board.st_captioned(self.app)
        run = self.run_request(CAPTION, [board.edit(self.app, captioned),
                                         board.edit(board.ST_EXISTING, REWRITTEN, path=EXISTING)],
                               [board.edit(self.app, captioned), board.added(board.ST_CAPTION_TEST)])
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertTrue(self.model.feedback[1]["edit_error"].startswith(REFUSED + EXISTING + "."))
        self.assertEqual(self.staged(run, EXISTING), board.ST_EXISTING)
        self.assertIn("test_board.Board.test_title", run["baseline_checks"]["regression"]["unittest_outcomes"])
        self.assertEqual(run["proof_of_fix"]["fail_to_pass"], [ADDED + "::Caption.test_the_caption_reads_all_tasks"])
        self.assert_accepted(run, captioned)
        self.assertEqual((self.repo.root / EXISTING).read_text(), board.ST_EXISTING)


class GeneratedCheck(Assets):
    """The check register generates protects every test file itself: its plan refusal and wording are unchanged."""
    def setUp(self):
        board.Board.setUp(self)

    def test_the_generated_check_keeps_its_own_refusal(self):
        run = self.run_request(CAPTION, [board.edit(self.app, board.st_captioned(self.app)),
                                         board.edit(board.ST_EXISTING, REWRITTEN, path=EXISTING)])
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "policy"), run.get("error"))
        self.assertIn("Existing regression files are protected by check policy", run["error"])
        self.assertNotIn(REFUSED, run["error"])
        self.assertEqual(self.model.implement_calls, 0)


class ProbeWithFixtures(Assets):
    """A registered UI probe with its fixture under tests/. The hand-written check protects neither."""
    probe = True

    def test_an_edit_to_the_fixture_is_refused_before_it_is_written(self):
        run = self.run_request(MOVE, [board.edit(self.app, board.st_moved(self.app)),
                                      board.edit(TASKS, TASKS.replace("[", "[ ", 1), path=FIXTURE)])
        self.assert_edit_refused_before_it_is_written(run, FIXTURE)
        self.assertEqual((self.repo.root / FIXTURE).read_text(), TASKS)

    def test_a_plan_that_changes_the_probe_keeps_the_probe_check_refusal(self):
        run = self.run_request(MOVE, [board.edit(self.app, board.st_moved(self.app)),
                                      board.edit("import board", "import board  # changed", path=PROBE)])
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "policy"), run.get("error"))
        self.assertIn("The plan touches files protected by check ui-probe", run["error"])
        self.assertEqual(self.model.implement_calls, 0)

    def test_a_source_only_move_is_verified_by_the_probe_and_never_by_the_fixture(self):
        moved = board.st_moved(self.app)
        run = self.run_request(MOVE, [board.edit(self.app, moved)])
        proof = self.assert_verified(run)
        self.assertEqual(proof["fail_to_pass"], [])
        self.assertEqual(self.staged(run, FIXTURE), TASKS)
        self.assert_accepted(run, moved)


class IncompatibleTest(Assets):
    """tests/test_board.py asserts Export is below the table: exactly what the request changes. RockFlow never
    rewrites or skips it; the candidate that breaks it is never acceptable, and its owner reconciles it."""
    probe = True
    files = {**board.ST_FILES, EXISTING: PINNED}

    def test_an_edit_that_skips_the_pinned_test_is_refused_before_it_is_written(self):
        run = self.run_request(MOVE, [board.edit(self.app, board.st_moved(self.app)),
                                      board.edit(PINNED, SKIPPED, path=EXISTING)])
        self.assert_edit_refused_before_it_is_written(run, EXISTING)
        self.assertEqual((self.repo.root / EXISTING).read_text(), PINNED)

    def test_a_move_that_breaks_the_pinned_test_is_never_acceptable(self):
        run = self.run_request(MOVE, [board.edit(self.app, board.st_moved(self.app))], [])
        self.assertEqual(run["status"], "blocked", run.get("error"))
        outcomes = run["baseline_checks"]["regression"]["unittest_outcomes"]
        self.assertEqual(outcomes["test_board.Board.test_export_is_below_the_table"]["status"], "ok")
        self.assertIn("test_board.Board.test_export_is_below_the_table", run["error"])
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        candidate = self.ws.candidate_patch("board", run["id"])
        self.assertEqual(candidate["state"], "changes")
        self.assertNotIn("b/" + EXISTING, candidate["diff"])
        self.assertEqual(self.repo.head("main"), self.base)


class ProbeNotRegistered(Assets):
    """Incomplete setup: the probe script is configured as an ordinary check, without ui_probe. It is not run for the
    request and is never evidence: the change is kept and cannot be accepted, as without any probe."""
    probe = True

    def setUp(self):
        super().setUp()
        configure(self, lambda raw: [check.pop("ui_probe", None) for check in raw["checks"]])

    def test_an_unregistered_probe_never_runs_for_the_request_or_counts(self):
        run = self.run_request(MOVE, [board.edit(self.app, board.st_moved(self.app))], [])
        self.assertIn("RockFlow could not show that this change does what you asked on the page", run["error"])
        self.assertNotIn("page_change", run.get("proof_of_fix") or {})
        self.assertNotEqual((run.get("proof_of_fix") or {}).get("reason_code"), "ui_request_verified")
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)


class StagedBeforeTheRefusal(Assets):
    """A candidate that staged an edit to an existing test before such edits were refused (here, the refusal is
    switched off for its first pass). The check of the staged candidate stops it, records what the owner can do, and
    does not offer Continue: Continue would keep the same edits. A typed continue stops the same way, without a model
    call."""
    def test_a_staged_edit_to_an_existing_test_is_blocked_with_the_owner_action(self):
        with patch.object(Engine, "_refuse_asset_edits", lambda engine, edits: None, create=True):
            run = self.run_request(CAPTION, [board.edit(self.app, board.st_captioned(self.app)),
                                          board.edit(board.ST_EXISTING, REWRITTEN, path=EXISTING)])
        self.assertEqual(self.model.implement_calls, 1)
        self.assert_blocked_for_good(run)
        calls = len(self.model.roles)
        with patch("rockflow.conversation.load_model", return_value=self.model):
            again = self.ws.send(self.chat, "continue")
        self.assertEqual(len(self.model.roles), calls)
        self.assert_blocked_for_good(again)
        with patch("rockflow.conversation.load_model", return_value=self.model):
            self.assertEqual(self.ws.send(self.chat, "abandon")["status"], "abandoned")
        self.assertEqual(self.repo.head("main"), self.base)

    def assert_blocked_for_good(self, run):
        self.assertEqual((run["status"], run["failure_category"]), ("blocked", "verification"), run.get("error"))
        blocker = run["blocker"]
        self.assertEqual((blocker["code"], blocker["continuable"], blocker["assets"]),
                         ("verification_assets_changed", False, [EXISTING]))
        self.assertEqual(blocker["reason"], BLOCKED + EXISTING)
        self.assertIn("Continue cannot change this", blocker["action"])
        self.assertIn("update it in the project's own review workflow", blocker["action"])
        self.assertEqual(run["error"], blocker["reason"] + ". " + blocker["action"])
        status = task_status(self.ws.view(self.chat)["turns"][-1])
        self.assertEqual((status["key"], status["continuable"], status["blocker"]["code"]),
                         ("stopped", False, "verification_assets_changed"))
        self.assertFalse(self.ws.acceptance("board", run["id"])["eligible"])
        self.assertEqual(self.repo.head("main"), self.base)


def f616a23_stop(state, assets, listed):
    """f616a23's stop for a staged candidate that changes existing verification assets, verbatim: the message alone,
    and no blocker."""
    return Stop(BLOCKED + listed, category="verification")


class BlockedOnAnOlderBuild(Assets):
    """Codex's finding on fa7864a. A candidate f616a23 blocked for its edit to tests/test_board.py recorded only that
    message. Reopened on a later build it offered Continue and no owner guidance until Continue ran. It now reads at
    once as the same stop does when this build blocks it, and nothing it recorded changes."""
    def blocked(self, build):
        with patch.object(Engine, "_refuse_asset_edits", lambda engine, edits: None):  # Neither build refuses it early.
            with patch.object(Engine, "_assets_changed", staticmethod(f616a23_stop)) if build == "f616a23" else nullcontext():
                run = self.run_request(CAPTION, [board.edit(self.app, board.st_captioned(self.app)),
                                              board.edit(board.ST_EXISTING, REWRITTEN, path=EXISTING)])
        return run, self.ws.view(self.chat)["turns"][-1]

    def test_a_run_blocked_on_f616a23_reopens_with_the_same_guidance_and_no_continue(self):
        old, view = self.blocked("f616a23")
        # What f616a23 records for this stop: its message, the staged candidate and the paths it staged; no blocker.
        self.assertEqual((old["status"], old["failure_category"], old["error"]), ("blocked", "verification", BLOCKED + EXISTING))
        self.assertNotIn("blocker", old)
        self.assertEqual((old["checkpoint"], old["attempts"][-1]["paths"]), (old["attempts"][-1]["tree"], [board.SOURCE, EXISTING]))
        record = Path(view["run_directory"]) / "run.json"
        stored, calls = record.read_bytes(), len(self.model.roles)

        opened = task_status(self.ws.view(self.chat)["turns"][-1])
        self.assertEqual((opened["key"], opened["continuable"]), ("stopped", False))  # Continue is not offered.
        self.assertEqual((opened.get("blocker") or {}).get("code"), "verification_assets_changed")
        candidate = self.ws.candidate_patch("board", old["id"])
        self.assertEqual((candidate["state"], candidate["tree"]), ("changes", old["checkpoint"]))
        self.assertEqual(candidate["diff"], self.repo.diff("--src-prefix=a/", "--dst-prefix=b/", "--unified=3", self.base,
                                                           old["checkpoint"], complete=True))
        self.assertIn("b/" + EXISTING, candidate["diff"])
        self.assertFalse(self.ws.acceptance("board", old["id"])["eligible"])
        with self.assertRaises(Stop):
            self.ws.accept("board", old["id"], old["checkpoint"])
        self.assertEqual(record.read_bytes(), stored)  # Read, never rewritten: the candidate and its record stay as stopped.
        self.assertEqual(len(self.model.roles), calls)  # No model call.
        self.assertEqual(self.repo.head("main"), self.base)

        new, view = self.blocked("current")
        self.assertEqual(new["blocker"]["code"], "verification_assets_changed")
        fresh = task_status(view)
        self.assertEqual((opened["detail"], opened["blocker"], opened["continuable"]),
                         (fresh["detail"], fresh["blocker"], fresh["continuable"]))


if __name__ == "__main__":
    unittest.main()
