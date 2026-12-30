"""Undoing an accepted change: the project goes back to exactly what it was, as one new commit, or a plain reason why not.
Git, acceptance and the records are real; the model is scripted and the project is fictional."""
import os
from pathlib import Path
from unittest.mock import patch

from rockflow import behaviors, undo
from rockflow.core import Stop, load, save
from rockflow.workspace import task_status

import test_acceptance


class Undo(test_acceptance.AcceptanceTests):
    def setUp(self):
        super().setUp()
        self.sha = self.ready["commit"]
        self.cli("accept", "--commit", self.sha)

    def undo(self, head):
        """Confirm what is shown now, as undone on this commit."""
        return undo.undo(self.engine, self.key, head, undo.status(self.engine, self.key).get("tree") or "none")

    def refused(self, *words):
        before = self.snapshot()
        report = undo.status(self.engine, self.key)
        self.assertFalse(report["possible"])
        for word in words:
            self.assertIn(word, report["reason"])
        with self.assertRaises(Stop):
            self.undo(self.repo.head("main"))
        self.assertEqual(self.snapshot(), before)
        return report

    def test_it_puts_the_project_back_as_a_new_commit(self):
        before = self.snapshot()
        report = undo.status(self.engine, self.key, include_diff=True)
        self.assertEqual(self.snapshot(), before)  # Looking changes nothing.
        self.assertTrue(report["possible"], report["reason"])
        self.assertIn("rules.py", report["diff"])
        done = self.undo(report["head"])
        head = self.repo.head("main")
        self.assertEqual((done["commit"], done["previous"]), (head, self.sha))
        self.assertEqual(self.repo.output("rev-parse", "HEAD^{tree}"), self.repo.output("rev-parse", self.original + "^{tree}"))
        self.assertEqual(self.repo.output("rev-list", "--parents", "-n", "1", head).split()[1:], [self.sha])  # Nothing is rewritten.
        self.assertEqual((self.repo.root / "rules.py").read_text(), "def rejected(value):\n    return value < 1\n")
        self.assertFalse((self.repo.root / "test_rules.py").exists())
        self.assertEqual(self.repo.output("status", "--porcelain", "--untracked-files=all"), "")
        self.assertEqual(load(self.record)["acceptance"]["commit"], self.sha)  # What was accepted stays on record.
        self.refused("undone before")

    def test_a_change_that_was_not_accepted_or_not_recorded_is_refused(self):
        whole = load(self.record)
        save(self.record, {key: value for key, value in whole.items() if key != "acceptance"})
        self.refused("Only an accepted change")
        save(self.record, dict(whole, candidate_tree=self.repo.head("HEAD~1^{tree}")))
        self.refused("no longer holds this change")

    def sibling(self):
        """A commit beside the accepted one, with a file the project never had."""
        tree = self.repo.compose_tree(self.original, {"extra.txt": b"extra\n"}, [], self.root)
        return self.repo.commit(tree, self.original, "A sibling", self.repo.root)

    def test_a_record_that_names_another_earlier_state_is_refused(self):
        whole = load(self.record)
        older = self.repo.commit(self.repo.head(self.original + "^{tree}"), self.sha, "Made later", self.repo.root)
        for other in (self.sibling(), self.sha, older, "0" * 40, "main~1"):
            with self.subTest(other):
                save(self.record, dict(whole, acceptance=dict(whole["acceptance"], previous=other)))
                self.refused("no longer")
        self.assertFalse((self.repo.root / "extra.txt").exists())

    def test_what_was_shown_is_what_is_undone(self):
        shown = undo.status(self.engine, self.key)
        with self.assertRaisesRegex(Stop, "Look at it again"):
            undo.undo(self.engine, self.key, shown["head"], self.repo.head(self.sibling() + "^{tree}"))
        self.assertEqual(self.repo.head("main"), self.sha)
        self.assertEqual(undo.undo(self.engine, self.key, shown["head"], shown["tree"])["previous"], self.sha)

    def test_later_changes_are_named_and_undone_first(self):
        (self.repo.root / "later.txt").write_text("later\n")
        self.repo.git("add", "later.txt")
        self.repo.git("commit", "-m", "Add the later file")
        report = self.refused("Later changes are on top")
        self.assertEqual(len(report["later"]), 1)
        self.assertIn("Add the later file", report["later"][0])
        # With the later change taken out, the project is again what this change left.
        self.repo.git("rm", "-q", "later.txt")
        self.repo.git("commit", "-m", "Take the later file out")
        head = self.repo.head("main")
        self.assertEqual(self.undo(head)["previous"], head)
        self.assertFalse((self.repo.root / "test_rules.py").exists())

    def test_open_work_another_branch_or_a_moved_project_is_refused(self):
        with self.assertRaises(Stop):
            self.undo(self.original)  # What was shown is not what is there.
        self.repo.git("checkout", "-q", "-b", "other")
        self.refused("another branch open")
        self.repo.git("checkout", "-q", "main")
        note = self.repo.root / "notes.txt"
        note.write_text("mine\n")
        self.refused("not committed")
        self.assertEqual(note.read_text(), "mine\n")

    def test_the_next_request_in_the_same_chat_starts_from_the_project_as_it_is(self):
        self.undo(self.sha)
        self.cli("talk", "Add support for zero at the boundary", code=2)
        turn = load(self.session / load(self.session / "current.json")["turn"] / "run.json")
        self.assertIsNone(turn["previous_change"])
        self.assertEqual(load(self.record.parent.parent / turn["run"] / "run.json")["base"], self.repo.head("main"))

    def test_an_interruption_after_the_branch_moved_is_finished_from_the_record(self):
        """Review reproduction: the project was undone, and the record said for good that it was not."""
        with patch("rockflow.undo._finish", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.undo(self.sha)
        head = self.repo.head("main")
        self.assertNotEqual(head, self.sha)
        self.assertNotIn("undo", load(self.record))
        self.assertIn("undone before", undo.status(self.engine, self.key)["reason"])
        self.assertEqual(load(self.record)["undo"]["commit"], head)
        self.assertNotIn("folder", load(self.record)["undo"])  # It was finished.

    def test_a_folder_that_was_not_finished_is_said(self):
        child = os.fork()
        if not child:  # Killed while the files are put back: nothing is cleaned up.
            try:
                move = os.replace
                with patch("rockflow.git.os.replace", side_effect=lambda old, new: os._exit(9) if Path(new).name.startswith("original") else move(old, new)):
                    self.undo(self.sha)
            finally:
                os._exit(1)
        self.assertEqual(os.WEXITSTATUS(os.waitpid(child, 0)[1]), 9)
        self.assertNotEqual(self.repo.head("main"), self.sha)
        undo.settle(self.engine, self.key)
        state = load(self.record)
        self.assertIn("index.lock", state["undo"]["folder"])
        said = task_status({"turn": {"status": "dispatched"}, "run": state})["detail"]
        self.assertIn("folder was not finished", said)
        self.assertNotIn("The project went back", said)

    def test_a_full_disk_says_that_nothing_was_undone(self):
        with patch("rockflow.git.GitRepo.fast_forward_checkout", side_effect=OSError(28, "No space left on device")):
            with self.assertRaisesRegex(Stop, "Nothing was undone"):
                self.undo(self.sha)

    def test_an_interruption_before_the_branch_moved_undid_nothing(self):
        with patch("rockflow.git.GitRepo.fast_forward_checkout", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.undo(self.sha)
        self.assertEqual(self.repo.head("main"), self.sha)
        self.assertTrue(undo.status(self.engine, self.key)["possible"])
        self.assertNotIn("undo", load(self.record))
        self.undo(self.sha)
        self.assertEqual(self.repo.output("rev-parse", "HEAD^{tree}"), self.repo.output("rev-parse", self.original + "^{tree}"))

    def test_a_file_of_the_persons_own_is_named_before_anything_is_asked(self):
        with (self.repo.root / ".git" / "info" / "exclude").open("a") as out:
            out.write("back.ini\n")
        tree = self.repo.compose_tree(self.original, {"back.ini": b"the project's\n"}, [], self.root)
        before = self.repo.commit(tree, self.original, "What was there before", self.repo.root)
        (self.repo.root / "back.ini").write_text("mine\n")
        with patch("rockflow.undo._accepted_onto", return_value=before), patch("rockflow.git.GitRepo.output", autospec=True, side_effect=(
                lambda repo, *args, _real=type(self.repo).output, **more: before if args[:2] == ("merge-base", before) else _real(repo, *args, **more))):
            save(self.record, dict(load(self.record), acceptance=dict(load(self.record)["acceptance"], previous=before)))
            self.refused("its own back.ini")
        self.assertEqual((self.repo.root / "back.ini").read_text(), "mine\n")

    def test_only_what_was_written_down_when_it_was_accepted_counts(self):
        """Also another state of the same history: a later or earlier one that this change was not accepted onto."""
        events = self.record.with_name("events.jsonl")
        text = events.read_text()
        first = self.repo.output("rev-list", "--max-parents=0", self.sha)
        events.write_text("".join(line for line in text.splitlines(True) if '"stage": "accepted"' not in line))
        self.refused("no longer fits")
        events.write_text(text.replace('"previous": "' + self.original, '"previous": "' + "0" * 40))
        self.refused("no longer fits")
        events.write_text(text)
        self.assertEqual(self.original, first)
        self.assertTrue(undo.status(self.engine, self.key)["possible"])

    def test_a_damaged_marker_does_not_count_as_undone(self):
        save(self.record, dict(load(self.record), undoing=dict(time="", commit=self.original, previous=self.sha, branch="refs/heads/main")))
        self.assertTrue(undo.status(self.engine, self.key)["possible"])
        self.assertNotIn("undo", load(self.record))

    def test_contents_that_cannot_be_shown_do_not_stand_in_the_way(self):
        with patch("rockflow.git.GitRepo.diff", side_effect=Stop("Git cannot display the complete file contents as a text diff")):
            report = undo.status(self.engine, self.key, include_diff=True)
        self.assertTrue(report["possible"], report["reason"])
        self.assertEqual((report["diff"], report["files"]), ("", ["rules.py", "test_rules.py"]))

    def test_an_edited_setting_does_not_stand_in_the_way_and_another_project_does(self):
        whole = load(self.record)
        self.assertEqual(whole["project_identity"], self.engine.identity)
        save(self.record, dict(whole, policy="earlier", recovery_policy="earlier"))
        self.assertTrue(undo.status(self.engine, self.key)["possible"])
        save(self.record, dict(whole, policy="earlier", recovery_policy="earlier", project_identity="another"))
        with self.assertRaisesRegex(Stop, "different project"):
            undo.status(self.engine, self.key)
        save(self.record, dict(whole, acceptance=dict(whole["acceptance"], branch="refs/heads/other")))
        self.refused("another branch than the project uses")

    def test_what_was_built_on_it_is_not_carried_on(self):
        self.assertFalse(undo.in_history(self.engine, {"id": self.key}))
        later = self.record.parent.parent / "20260101-000000-0000000000"
        later.mkdir()
        save(later / "run.json", dict(load(self.record), id=later.name, trigger={"prior_change": {"id": self.key}}))
        self.undo(self.sha)
        self.assertTrue(undo.in_history(self.engine, {"id": later.name}))
        save(later / "run.json", dict(load(later / "run.json"), trigger={"prior_change": {"id": "20260101-000000-1111111111"}}))
        self.assertFalse(undo.in_history(self.engine, {"id": later.name}))  # An earlier record that is gone blocks no message.

    def test_the_behaviors_it_brought_and_replaced(self):
        path = behaviors._path(self.engine)
        path.parent.mkdir(parents=True, exist_ok=True)
        words = {name: "x" for name in behaviors.WORDS}
        behaviors.keep(self.engine, "first", [dict(words, id="a"), dict(words, id="c")])
        behaviors.accepted(self.engine, dict(id="first", confirmed_behaviors=[dict(id="a"), dict(id="c")]))
        # This run confirms a once more, and puts d in the place of c. What another run confirmed is accepted with it.
        behaviors.keep(self.engine, "earlier", [dict(words, id="e")])
        behaviors.keep(self.engine, self.key, [dict(words, id="a"), dict(words, id="d", supersedes="c")])
        behaviors.accepted(self.engine, dict(id=self.key, confirmed_behaviors=[dict(id="a"), dict(id="d"), dict(id="e")]))
        self.assertEqual({row["id"]: row["in_project"] for row in behaviors.known(self.engine)}, {"a": True, "d": True, "e": True})
        self.undo(self.sha)
        self.assertEqual({row["id"]: row["in_project"] for row in behaviors.known(self.engine)}, {"a": True, "c": True, "d": False, "e": False})


    def test_going_back_to_an_earlier_behavior_and_undoing_that(self):
        path = behaviors._path(self.engine)
        path.parent.mkdir(parents=True, exist_ok=True)
        words = {name: "x" for name in behaviors.WORDS}
        rounds = (("r1", dict(id="c")), ("r2", dict(id="d", supersedes="c")), (self.key, dict(id="c", supersedes="d")))
        for run, row in rounds:
            behaviors.keep(self.engine, run, [dict(words, **row)])
            behaviors.accepted(self.engine, dict(id=run, confirmed_behaviors=[row]))
        self.assertEqual({row["id"]: row["in_project"] for row in behaviors.known(self.engine)}, {"c": True})
        self.undo(self.sha)
        behaviors.undone(self.engine, self.key)  # Once more changes nothing.
        self.assertEqual({row["id"]: row["in_project"] for row in behaviors.known(self.engine)}, {"d": True, "c": False})

    def test_a_behavior_accepted_by_an_earlier_version(self):
        path = behaviors._path(self.engine)
        path.parent.mkdir(parents=True, exist_ok=True)
        row = dict({name: "x" for name in behaviors.WORDS}, in_project=True)
        save(path, {"behaviors": [dict(row, id="a", run=self.key), dict(row, id="b", run="another")]})
        self.undo(self.sha)
        self.assertEqual({row["id"]: row["in_project"] for row in behaviors.known(self.engine)}, {"a": False, "b": True})


for _name in [name for name in dir(test_acceptance.AcceptanceTests) if name.startswith("test_")]:
    setattr(Undo, _name, None)  # Those cases belong to test_acceptance.
