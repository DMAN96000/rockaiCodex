"""What a model call is sent again, and what it never has to be asked for twice (fictional projects, scripted models).

Every call is self-contained: the model remembers nothing, so evidence in use is sent each time. These tests hold
RockFlow to sending one copy of it, to letting a request read again what space pushed out, and to never leaving
evidence out without saying so.
"""
import json
import sys
import unittest

from rockflow.core import LocalRunner, Record, Settings, Stop
from rockflow.engine import Engine, _failing
from rockflow.subprocess_adapter import SubprocessModel
from rockflow.troubleshooting import bundle
from rockflow.ui_observations import for_model
from test_deadline_recovery import BIG, CSS, FONT, PASS, PLANNED, Recovery, Steps, delivered, edits, reads
from test_transient_recovery import ADAPTER

A, B = "web/background_a.txt", "web/background_b.txt"


def held(context):
    return [read for page in context["observations"] for read in page["reads"] if "text" in read]


def asked(context):
    """The pages the implementer asked for itself: the first one is the planned stylesheet, which RockFlow supplies."""
    first, *rest = context["observations"]
    assert [read["path"] for read in first["reads"]] == ["web/site.css"], first
    return {"observations": rest}


class OneCopy(Recovery):
    def last(self, *steps, **options):
        self.state = self.start([*steps, edits(FONT)], **options)
        self.assertEqual(self.state["status"], "ready", self.state.get("error"))
        return asked(self.model.contexts("implement")[-1])

    def test_windows_inside_a_later_wider_one_are_sent_once(self):
        last = self.last(reads({"path": A, "start": 81, "lines": 40}), reads({"path": A, "start": 41, "lines": 40}),
                         reads({"path": A, "start": 1, "lines": 140}))
        self.assertEqual([(read["start"], read["text"].count("\n")) for read in held(last)], [(1, 140)])
        for page, start in zip(last["observations"], (81, 41)):  # Where each came from is still named.
            self.assertEqual(page["reads"], [{"path": A, "start": start, "total_lines": 240,
                                              "repeated": "This excerpt is in a later observation."}])

    def test_a_window_that_only_overlaps_is_kept_whole(self):
        last = self.last(reads({"path": A, "start": 41, "lines": 40}), reads({"path": A, "start": 60, "lines": 40}),
                         reads({"path": B, "start": 1, "lines": 160}))
        self.assertEqual([(read["path"], read["start"]) for read in held(last)], [(A, 41), (A, 60), (B, 1)])

    def test_a_window_inside_a_long_line_is_found_by_its_column(self):
        (self.root / "app" / "web" / "long.txt").write_text("first\n" + "abcdefghij" * 3000 + "\nlast\n")
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "A long line")
        last = self.last(reads({"path": "web/long.txt", "start": 2, "column": 14001, "lines": 1}),
                         reads({"path": "web/long.txt", "start": 2, "column": 11, "lines": 1}))
        self.assertEqual([read.get("column", 1) for read in held(last)], [14001, 11])  # The second ends before it does.
        last = self.last(reads({"path": "web/long.txt", "start": 2, "column": 29001, "lines": 1}),
                         reads({"path": "web/long.txt", "start": 2, "column": 28001, "lines": 2}))
        self.assertEqual([read.get("column", 1) for read in held(last)], [28001])


class ReadAgain(Recovery):
    def test_a_page_left_out_for_space_can_be_asked_for_again_word_for_word(self):
        first = reads({"path": A, "lines": 200})
        state = self.start([first, reads({"path": B, "lines": 200}), first, edits(FONT)], budgets={"context_bytes": 26000})
        self.assertEqual(state["status"], "ready", state.get("error"))
        before, after = self.model.contexts("implement")[-2:]
        self.assertEqual((delivered(asked(before)), delivered(asked(after))), ([B], [A]))
        self.assertEqual(self.events(state, "inspection_repeated"), [])

    def test_a_page_the_model_still_has_is_not_run_again(self):
        first = reads({"path": A, "lines": 20})
        state = self.start([first, first, edits(FONT)])
        self.assertIn("This inspection already ran", state["model_retries"][0]["error"] if state.get("model_retries")
                      else self.model.contexts("implement")[-1]["response_error"])


class Released(Recovery):
    def test_a_file_the_model_releases_is_no_longer_sent_and_is_named(self):
        state = self.start([reads({"path": A, "lines": 100}, "web/background_c.txt"),
                            {"inspect": {"reads": ["web/notes.txt"], "release": [A]}}, edits(FONT)])
        self.assertEqual(state["status"], "ready", state.get("error"))
        last = asked(self.model.contexts("implement")[-1])
        self.assertEqual(delivered(last), ["web/background_c.txt", "web/notes.txt"])
        self.assertEqual(last["observations"][0]["reads"][0], {
            "path": A, "start": 1, "total_lines": 240,
            "released": "You released this file. Read it again before you rely on it or cite it."})
        self.assertEqual([(event["role"], event["files"]) for event in self.events(state, "excerpts_released")],
                         [("implement", 1)])

    def test_a_released_file_can_be_read_again(self):
        first = reads({"path": A, "lines": 20})
        state = self.start([first, {"inspect": {"reads": ["web/site.css"], "release": [A]}}, first, edits(FONT)])
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(delivered(self.model.contexts("implement")[-1]), ["web/site.css", A])  # And one copy of each.

    def test_a_released_file_whose_first_page_had_moved_into_a_later_one_can_be_read_again(self):
        first = reads({"path": A, "start": 41, "lines": 40})
        state = self.start([first, reads({"path": A, "lines": 140}),
                            {"inspect": {"reads": ["web/notes.txt"], "release": [A]}}, first, edits(FONT)])
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(delivered(self.model.contexts("implement")[-1]), ["web/site.css", "web/notes.txt", A])

    def test_a_smaller_reading_in_place_of_a_released_one_is_remembered(self):
        """The usual way to narrow a reading. A stopped run and the next stage start with the small one."""
        class Planner(Steps):
            def complete(self, role, system, context):
                if role != "plan":
                    return super().complete(role, system, context)
                held_now = [read["start"] for page in context["observations"] for read in page["reads"] if "text" in read]
                return (reads(A) if not held_now else PLANNED if held_now == [50] else
                        {"inspect": {"reads": [{"path": A, "start": 50, "lines": 10}], "release": [A]}})

        self.scripted = Planner
        state = self.start([edits(FONT)])
        self.assertEqual([(row["path"], row["start"], row["lines"]) for row in state["read_windows"]], [(A, 50, 10)])

    def test_a_reviewer_cannot_release_evidence(self):
        state = self.start([reads("web/site.css"), edits(FONT)],
                           review=[reads("web/site.css"), {"inspect": {"reads": [A], "release": ["web/site.css"]}},
                                   {"verdict": "pass", "summary": "Only the stylesheet changed.", "findings": []}])
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertIn("optional fields reads, queries", self.model.contexts("review")[-1]["response_error"])
        self.assertEqual(delivered(self.model.contexts("review")[-1]), ["web/site.css"])


class SourceMap(Recovery):
    """What a file defines and which files import it, found once by RockFlow instead of by further inspections."""

    def setUp(self):
        super().setUp()
        app = self.root / "app"
        (app / "shop").mkdir()
        (app / "tests").mkdir(exist_ok=True)
        long = "".join(f"def step_{n}(order):\n    return order + {n}\n\n\n" for n in range(80))
        for name, text in (("shop/pricing.py", long + "class Basket:\n    async def total(self):\n        return 0\n"),
                           ("shop/checkout.py", "from shop.pricing import step_1\n"),
                           ("shop/notes.py", "# pricing is described elsewhere\n"),
                           ("shop/repricing.py", "import shop.pricing_rules\n"),
                           ("tests/test_pricing.py", "from shop import pricing\n")):
            (app / name).write_text(text)
        self.repo.git("add", ".")
        self.repo.git("commit", "-m", "Add a fictional shop")

    def pages(self, *items, **options):
        self.start([*items, reads("web/notes.txt"), edits(FONT)], **options)
        return asked(self.model.contexts("implement")[-1])["observations"]

    def test_a_partly_read_file_lists_its_definitions_importers_and_tests(self):
        page = self.pages(reads({"path": "shop/pricing.py", "lines": 20}))[0]
        found = page["source_map"]["shop/pricing.py"]
        self.assertEqual((found["imported_by"], found["tests"]), (["shop/checkout.py"], ["tests/test_pricing.py"]))
        self.assertEqual(found["definitions"][:2], ["1 step_0", "5 step_1"])
        self.assertEqual(found["definitions_not_listed"], 82 - len(found["definitions"]))
        self.assertLessEqual(len(json.dumps(page["source_map"])), 1600)

    def test_a_file_read_whole_lists_no_definitions_and_one_without_importers_has_no_entry(self):
        first, second = self.pages(reads("shop/checkout.py", "web/notes.txt"))
        self.assertNotIn("source_map", first)
        self.assertNotIn("source_map", second)

    def test_a_file_is_described_once_while_that_page_is_still_sent(self):
        pages = self.pages(reads({"path": "shop/pricing.py", "lines": 20}), reads({"path": "shop/pricing.py", "start": 21}))
        self.assertEqual(["source_map" in page for page in pages], [True, False, False])

    def test_a_file_is_described_again_after_that_page_was_left_out(self):
        self.start([reads({"path": "shop/pricing.py", "lines": 20}), reads({"path": A, "lines": 140}),
                    reads({"path": B, "lines": 140}), reads({"path": "shop/pricing.py", "start": 21, "lines": 20}), edits(FONT)],
                           budgets={"context_bytes": 24000})
        last = self.model.contexts("implement")[-1]["observations"]
        self.assertIn("shop/pricing.py", last[-1]["source_map"])


class KnownEvidence(Recovery):
    """What a stage is known to need is in its first call. Asking for it first cost one call and told the model nothing."""

    def test_the_implementer_starts_with_the_planned_files_as_they_are_staged(self):
        state = self.start([edits(FONT)])
        self.assertEqual(state["status"], "ready", state.get("error"))
        (first,) = self.model.contexts("implement")
        self.assertEqual(delivered(first), ["web/site.css"])
        self.assertIn("read just now", first["supplied_reads"])
        self.assertEqual([(event["role"], event["files"]) for event in self.events(state, "reads_supplied")],
                         [("implement", 1)])

    def test_a_correction_starts_with_the_staged_text_not_the_original(self):
        blocked = {"verdict": "block", "summary": "One value is wrong.",
                   "findings": [{"path": "web/site.css", "issue": "Use 17px."}]}
        passed = {"verdict": "pass", "summary": "Right now.", "findings": [], "assessments": []}

        def approve(context):
            return dict(passed, assessments=[{"id": item["id"], "resolved": True, "evidence": "It reads 17px."}
                                             for item in context["blocking_findings"]])

        class Reviewing(Steps):
            def complete(self, role, system, context):
                step = super().complete(role, system, context)
                return step(context) if callable(step) else step

        self.scripted = Reviewing
        state = self.start([edits(FONT), edits(dict(FONT, old="font-size: 16px", new="font-size: 17px"))],
                           review=[blocked, approve], corrections=1)
        self.assertEqual(state["status"], "ready", state.get("error"))
        texts = [held(context)[0]["text"] for context in self.model.contexts("implement")]
        self.assertEqual(["14px" in texts[0], "16px" in texts[1]], [True, True])

    def test_the_windows_the_planner_read_are_the_ones_supplied(self):
        class Planner(Steps):
            def complete(self, role, system, context):
                if role != "plan":
                    return super().complete(role, system, context)
                if not context["observations"]:
                    return reads({"path": A, "start": 100, "lines": 30}, "web/site.css")
                return dict(PLANNED, paths=["web/site.css", A])

        self.scripted = Planner
        self.start([edits(FONT)])
        first = self.model.contexts("implement")[0]
        self.assertEqual([(read["path"], read["start"]) for read in held(first)], [(A, 100), ("web/site.css", 1)])

    def planned_with(self, *windows):
        class Planner(Steps):
            def complete(self, role, system, context):
                if role != "plan":
                    return super().complete(role, system, context)
                if not context["observations"]:
                    return reads(*windows)
                return dict(PLANNED, paths=["web/site.css", A])

        self.scripted = Planner

    def test_a_supplied_excerpt_comes_back_when_the_wider_one_that_held_it_is_left_out(self):
        self.planned_with({"path": A, "start": 1, "lines": 30}, "web/site.css")
        state = self.start([reads({"path": A, "lines": 120}), reads({"path": B, "lines": 140}), edits(FONT)],
                           budgets={"context_bytes": 24000})
        last = self.model.contexts("implement")[-1]
        self.assertEqual(sum(event["pages"] for event in self.events(state, "context_compacted")), 1)
        self.assertNotIn("repeated", json.dumps(last["observations"]))
        self.assertEqual([(read["path"], read["start"]) for read in held(last)], [(A, 1), ("web/site.css", 1), (B, 1)])

    def test_the_widest_of_three_nested_readings_stays_when_the_middle_one_is_left_out(self):
        """Room is left for the middle one's own text to go, and not for putting back what the widest one holds."""
        def last(budget):
            self.planned_with({"path": A, "start": 1, "lines": 40}, "web/site.css")
            state = self.start([reads({"path": A, "lines": 70}, {"path": B, "lines": 60}), reads({"path": A, "lines": 140}),
                                reads({"path": B, "start": 100, "lines": 20}), edits(FONT)], budgets={"context_bytes": budget})
            return state, self.model.contexts("implement")[-1]

        def size(lines):
            return sum(len(line) + 2 for line in whole.splitlines()[:lines])

        _, everything = last(60000)
        whole = next(read["text"] for read in held(everything) if read["path"] == A)
        self.doCleanups()
        self.setUp()
        state, kept = last(len(json.dumps(everything)) - size(60) + size(40) // 2)
        self.assertTrue(self.events(state, "context_compacted"))
        self.assertEqual([len(read["text"].splitlines()) for read in held(kept) if read["path"] == A], [140])

    def test_every_window_the_planner_read_is_supplied_or_named(self):
        self.planned_with(*({"path": A, "start": 1 + 30 * index, "lines": 10} for index in range(6)))
        self.start([edits(FONT)])
        first = self.model.contexts("implement")[0]
        self.assertEqual([read["start"] for read in held(first) if read["path"] == A], [1, 31, 61, 91, 121, 151])

    def test_planned_files_that_do_not_fit_are_left_to_the_model(self):
        class Planner(Steps):
            def complete(self, role, system, context):
                if role == "plan" and context["observations"]:
                    return dict(PLANNED, paths=["web/site.css", A, B])
                return super().complete(role, system, context)

        self.scripted = Planner
        state = self.start([edits(FONT)], budgets={"context_bytes": 24000})
        self.assertEqual(state["status"], "ready", state.get("error"))
        first = self.model.contexts("implement")[0]
        self.assertLess(len(json.dumps(first["observations"])), 13000)
        self.assertIn("web/site.css", delivered(first))
        self.assertTrue(first["supplied_reads_left_out"])


class NewFiles(Recovery):
    """A file the change adds is sent once to the implementer who corrects it: as itself, or in the diff when it is long."""
    NOTES, LONG = "web/added.css", "web/long.css"

    class Asking(Steps):
        def complete(self, role, system, context):
            if role == "plan" and context["observations"]:
                super().complete(role, system, context)
                return dict(PLANNED, paths=["web/site.css", NewFiles.NOTES, NewFiles.LONG])
            step = super().complete(role, system, context)
            return step(context) if callable(step) else step

    def corrected(self, *added):
        def approve(context):
            return {"verdict": "pass", "summary": "Right now.", "findings": [], "assessments": [
                {"id": item["id"], "resolved": True, "evidence": "It reads 17px."} for item in context["blocking_findings"]]}

        self.scripted = self.Asking
        blocked = {"verdict": "block", "summary": "One value is wrong.", "findings": [{"path": "web/site.css", "issue": "Use 17px."}]}
        state = self.start([edits(FONT, *({"path": path, "old": "", "new": text} for path, text in added)),
                            edits(dict(FONT, old="font-size: 16px", new="font-size: 17px"))], review=[blocked, approve], corrections=1)
        self.assertEqual(state["status"], "ready", state.get("error"))
        return self.model.contexts("implement")[1], self.model.contexts("review")

    def test_a_short_new_file_is_sent_as_itself_and_not_in_the_diff(self):
        context, reviews = self.corrected((self.NOTES, ".added { margin: 3px; }\n"))
        self.assertEqual(json.dumps(context).count(".added { margin: 3px; }"), 1)
        self.assertIn(self.NOTES, delivered(context))
        self.assertEqual(context["candidate_diff_leaves_out"]["files"], [self.NOTES])
        self.assertIn("+.summary { font-size: 16px; }", context["candidate_diff"])  # A changed file keeps its diff.
        for review in reviews:  # The reviewer still sees the whole change.
            self.assertIn("+.added { margin: 3px; }", review["diff"])
            self.assertNotIn("candidate_diff_leaves_out", review)

    def test_a_long_new_file_is_sent_whole_in_the_diff_and_not_in_part_beside_it(self):
        context, _ = self.corrected((self.LONG, "".join(f".row-{n} {{ margin: 0; }}\n" for n in range(300))))
        self.assertNotIn(self.LONG, delivered(context))
        self.assertNotIn("candidate_diff_leaves_out", context)
        self.assertIn("+.row-299 { margin: 0; }", context["candidate_diff"])
        self.assertEqual(json.dumps(context).count(".row-7 {"), 1)


    def test_a_long_new_file_in_the_diff_counts_as_read(self):
        """The plan rests on a search alone and names only the new file, so nothing else is supplied."""
        class Searching(self.Asking):
            def complete(self, role, system, context):
                reply = super().complete(role, system, context)
                if role == "plan":
                    return dict(PLANNED, paths=[NewFiles.LONG]) if context["observations"] else {"inspect": {"queries": ["font-size"]}}
                return reply

        self.scripted = Searching
        new = {"path": self.LONG, "old": "", "new": "".join(f".row-{n} {{ margin: 0; }}\n" for n in range(300))}
        blocked = {"verdict": "block", "summary": "Row 7.", "findings": [{"path": self.LONG, "issue": "Row 7 needs 1px."}]}
        passed = dict(PASS, assessments=[{"id": "F1", "resolved": True, "evidence": "It is 1px."}])
        state = self.start([reads("web/site.css"), edits(new), edits({"path": self.LONG, "old": ".row-7 { margin: 0; }", "new": ".row-7 { margin: 1px; }"})],
                           review=[blocked, passed], corrections=1)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(self.model.contexts("implement")[-1]["candidate_diff_holds"]["files"], [self.LONG])


class UntidyLines(Recovery):
    """Git refuses a stray blank at the end of a line or file. That slip was found last, after checks and review, and lost the change."""

    def test_the_implementer_corrects_the_named_lines_before_anything_runs_and_it_takes_no_correction(self):
        stray = {"path": "web/site.css", "old": ".total { margin: 0; }\n", "new": ".total { margin: 1px; }  \n"}
        tidy = {"path": "web/site.css", "old": ".total { margin: 1px; }  \n", "new": ".total { margin: 1px; }\n"}
        state = self.start([edits(stray), edits(tidy)], corrections=1)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual((len(state["attempts"]), len(self.model.contexts("review"))), (1, 1))
        told = self.model.contexts("implement")[1]["feedback"]["edit_error"]
        self.assertIn("web/site.css:2: trailing whitespace", told)

    def test_the_same_lines_again_stop_the_run_unreviewed_with_the_work_kept(self):
        stray = {"path": "web/site.css", "old": ".total { margin: 0; }\n", "new": ".total { margin: 1px; }  \n"}
        other = {"path": "web/site.css", "old": "font-size: 14px", "new": "font-size: 15px"}
        tidy = {"path": "web/site.css", "old": ".total { margin: 1px; }  \n", "new": ".total { margin: 1px; }\n"}
        state = self.start([edits(stray), edits(other), edits(tidy)], corrections=1)
        self.assertEqual((state["status"], state["blocker"]["code"]), ("blocked", "untidy_lines"), state.get("error"))
        self.assertIn("web/site.css:2: trailing whitespace", state["error"])
        self.assertEqual(self.model.contexts("review"), [])
        done = self.engine.resume_blocked(state["id"])
        self.assertEqual(done["status"], "ready", done.get("error"))
        self.assertEqual(len(self.model.contexts("review")), 1)


    def test_without_a_correction_left_the_finished_change_stops_with_the_lines_named(self):
        stray = {"path": "web/site.css", "old": ".total { margin: 0; }\n", "new": ".total { margin: 1px; }  \n"}
        tidy = {"path": "web/site.css", "old": ".total { margin: 1px; }  \n", "new": ".total { margin: 1px; }\n"}
        state = self.start([edits(stray), edits(tidy)], review=[PASS, PASS], corrections=0)
        self.assertEqual((state["status"], state["blocker"]["code"]), ("blocked", "untidy_lines"), state.get("error"))
        self.assertIn("web/site.css:2: trailing whitespace", state["error"])
        self.assertNotIn("nothing was run on it", state["error"])
        done = self.engine.resume_blocked(state["id"])
        self.assertEqual(done["status"], "ready", done.get("error"))
        self.assertEqual(len(self.model.contexts("review")), 2)  # What was corrected is reviewed again.


    def test_the_lines_are_still_named_when_the_correction_could_not_be_applied(self):
        stray = {"path": "web/site.css", "old": ".total { margin: 0; }\n", "new": ".total { margin: 1px; }  \n"}
        unmatched = {"path": "web/site.css", "old": ".total { margin: 1px; }\nnope", "new": "x"}
        tidy = {"path": "web/site.css", "old": ".total { margin: 1px; }  \n", "new": ".total { margin: 1px; }\n"}
        state = self.start([edits(stray), edits(unmatched), edits(tidy)], corrections=2)
        self.assertEqual(state["status"], "ready", state.get("error"))
        told = self.model.contexts("implement")[2]["feedback"]
        self.assertIn("one unique match", told["edit_error"])
        self.assertIn("web/site.css:2: trailing whitespace", told["still_to_correct"])

    def test_the_pass_opened_by_the_owners_answer_is_not_used_up(self):
        def block(issue, *resolved):
            return {"verdict": "block", "summary": "Not yet.", "findings": [{"path": "web/site.css", "issue": issue}], **(
                {"assessments": [{"id": item, "resolved": True, "evidence": "It is fixed."} for item in resolved]} if resolved else {})}

        stray = {"path": "web/site.css", "old": ".total { margin: 0; }\n", "new": ".total { margin: 1px; }  \n"}
        tidy = {"path": "web/site.css", "old": ".total { margin: 1px; }  \n", "new": ".total { margin: 1px; }\n"}
        passed = dict(PASS, assessments=[{"id": item, "resolved": True, "evidence": "It is fixed."} for item in ("F1", "F2")])
        state = self.start([edits(FONT), edits(dict(FONT, old="16px", new="17px")), edits(stray), edits(tidy)],
                           review=[block("One."), block("Two.", "F1"), passed], corrections=1)
        self.assertEqual(state["status"], "blocked")
        record = Record(self.engine.status_path(state["id"]).parent, state)
        state.update(clarified_correction=True, verify_checkpoint=False, status="running")  # As after an answered test conflict.
        done = self.engine._advance(record, self.engine.repository(self.engine.cfg.repo, record))
        self.assertEqual(done["status"], "ready", done.get("error"))

    def test_windows_line_endings_are_named_as_the_cause_and_not_asked_of_the_implementer(self):
        (self.root / "app/web/site.css").write_bytes(CSS.replace("\n", "\r\n").encode())
        self.repo.git("commit", "-am", "Windows line endings")
        state = self.start([edits(FONT)], corrections=1)
        self.assertEqual((state["status"], state["blocker"]["code"]), ("blocked", "untidy_lines"))
        self.assertIn("core.whitespace cr-at-eol", state["error"])
        self.assertEqual(len(self.model.contexts("implement")), 1)
        self.repo.git("config", "core.whitespace", "cr-at-eol")
        done = self.engine.resume_blocked(state["id"])
        self.assertEqual(done["status"], "ready", done.get("error"))
        self.assertEqual(len(self.model.contexts("implement")), 1)

    def test_lines_are_found_in_a_file_whose_name_starts_like_a_diff_line(self):
        for name in ("+page.css", "-page.css", " page.css"):
            (self.root / "app" / name).write_text("a  \n")
        self.repo.git("add", "-A")
        self.assertEqual(self.repo.whitespace(self.root / "app"), [f"{name}:1: trailing whitespace." for name in (" page.css", "+page.css", "-page.css")])


class FailedRuns(unittest.TestCase):
    def test_a_failed_run_is_given_without_the_list_of_tests_that_passed(self):
        listed = "".join(f"test_{n} (test_a.T.test_{n}) ... ok\n" for n in range(90))
        documented = "test_doc (test_a.T.test_doc)\nSays what it does. ... ok\n"
        failing = ("test_bad (test_a.T.test_bad) ... FAIL\ntest_err (test_a.T.test_err)\nIt has a text. ... ERROR\n"
                   "test_not (test_a.T.test_not) ... skipped 'later'\nprinted by the project ... ok\n\nFAIL: test_bad\nAssertionError: 9 != 8\n")
        self.assertEqual(_failing(listed + documented + failing), "[90 passing tests are not listed]\n" + documented + failing)
        # A test that prints such words and then fails keeps its own lines, and is not counted as passed.
        printed = "test_disk (test_a.T.test_disk)\nIt saves. ... checking disk ... ok\nFAIL\n"
        self.assertEqual(_failing(listed + printed), "[90 passing tests are not listed]\n" + printed)
        pytest = "".join(f"tests/test_a.py::test_{n} PASSED   [ 1%]\n" for n in range(9)) + "tests/test_a.py::test_x FAILED [ 9%]\n"
        self.assertEqual(_failing(pytest), "[9 passing tests are not listed]\ntests/test_a.py::test_x FAILED [ 9%]\n")
        self.assertEqual(_failing(failing), failing)

    def test_cases_with_one_outcome_are_listed_under_it_once_and_none_is_lost(self):
        alike = {f"tests/test_a.py::T.test_{n}": {"baseline": "not_reported", "candidate": "ok"} for n in range(12)}
        odd = {"tests/test_a.py::T.test_new": {"baseline": "ERROR", "candidate": "ok", "candidate_only": ["total"]},
               "tests/test_a.py::T.test_red": {"baseline": "FAIL", "candidate": "ok"}}
        proof = {"status": "demonstrated", "runs": [{"check": "c", "module": "tests/test_a.py", "cases": {**alike, **odd}}]}
        (run,) = for_model(proof)["runs"]
        self.assertEqual(run["cases"], {"tests/test_a.py::T.test_new": odd["tests/test_a.py::T.test_new"]})
        self.assertEqual([(row["baseline"], row["candidate"], row["count"], len(row["tests"])) for row in run["cases_with_one_outcome"]],
                         [("not_reported", "ok", 12, 12), ("FAIL", "ok", 1, 1)])
        self.assertEqual(run["cases_with_one_outcome"][1]["tests"], ["T.test_red"])
        self.assertEqual(len(proof["runs"][0]["cases"]), 14)  # The record is not touched.
        few = {"runs": [{"module": "m", "cases": dict(list(alike.items())[:3])}]}
        self.assertEqual(for_model(few), few)


class Measured(Recovery):
    """What each request carried, in numbers: enough to see why a run was expensive without keeping any of its text."""

    def test_each_call_records_its_instructions_its_source_and_how_much_of_it_was_sent_before(self):
        state = self.start([reads({"path": A, "lines": 100}), reads("web/notes.txt"), edits(FONT)])
        calls = [event for event in self.events(state, "model_call") if event["role"] == "implement"]
        css, big, notes = len(CSS), len("".join(BIG.format(n) for n in range(100))), len("Fictional order notes.\n")
        self.assertEqual([(call["source_characters"], call["source_characters_again"]) for call in calls],
                         [(css, 0), (css + big, css), (css + big + notes, css + big)])
        self.assertTrue(all(call["instruction_bytes"] > 1000 for call in calls))

    def test_an_omitted_page_is_counted_with_its_reason(self):
        state = self.start([reads({"path": A, "lines": 140}), reads({"path": B, "lines": 140}), edits(FONT)],
                           budgets={"context_bytes": 24000})
        event, = [event for event in self.events(state, "context_compacted")]
        self.assertEqual((event["reason"], event["pages"]), ("context_limit", 1))
        self.assertGreater(event["characters"], 10000)

    def test_a_correction_names_the_field_and_what_was_asked_for_again(self):
        state = self.start(["{", edits(FONT)])
        self.assertEqual(state["status"], "ready", state.get("error"))
        rows = self.events(state, "invalid_response")
        self.assertEqual([(row["category"], row["correction_scope"]) for row in rows][-1], ("likely_truncation", "whole_reply"))
        report = bundle(state, run_directory=self.engine.status_path(state["id"]).parent)
        self.assertIn("Model reply rejected (likely_truncation) | correction covers: the whole reply", report)


class ModelWindow(Recovery):
    """A model whose context window the owner stated is never sent a request that leaves no room for its answer."""

    def bound(self, **options):
        runner = self.root / "runner.py"
        runner.write_text("raise SystemExit(1)\n")
        return SubprocessModel({"interpreter": sys.executable, "runner": str(runner),
                                "models": dict.fromkeys(("plan", "implement", "review", "weekly"), "fixture"), **options})

    def test_the_room_for_a_request_is_the_window_less_the_output_reserved(self):
        model = self.bound(context_window=20000, max_output_tokens={"plan": 5000})
        self.assertEqual(model.input_capacity("plan", 3000), (20000 - 5000) * 2 - 3000)
        self.assertEqual(model.input_capacity("review", 0), 20000 * 3 // 4 * 2)  # No limit set: a quarter is kept free.
        self.assertIsNone(self.bound().input_capacity("plan", 3000))  # Not stated, so nothing is assumed.
        named = {"name": "Birch", "api_type": "dialogue-v2", "deployment": "birch"}
        self.assertIsNone(model.for_model(named).input_capacity("plan", 0))  # Another model has its own window.
        self.assertEqual(model.for_model(dict(named, context_window=8000, max_output_tokens=2000)).input_capacity("plan", 0), 12000)
        self.assertEqual((self.bound().context_limit, self.bound().request_limit), (340000, 384000))
        self.assertEqual(self.bound(context_window=1000000).context_limit, 2000000)  # A stated window may be used.
        self.assertEqual(self.bound(context_window=1000000, max_context_bytes=50000).context_limit, 50000)
        with self.assertRaisesRegex(Stop, "leaves no room"):
            self.bound(context_window=4000, max_output_tokens=4000)

    def test_the_engine_keeps_every_request_within_it_and_names_what_it_left_out(self):
        class Windowed(Steps):
            def input_capacity(self, role, system_bytes):
                return 24000 if role == "implement" else None

        self.scripted = Windowed
        state = self.start([reads({"path": A, "lines": 140}), reads({"path": B, "lines": 140}), edits(FONT)])
        self.assertEqual(state["status"], "ready", state.get("error"))
        sent = self.model.contexts("implement")
        self.assertTrue(all(len(json.dumps(context)) <= 24000 for context in sent))
        self.assertEqual(sent[-1]["inspection_progress"]["omitted_reads"], [A + ":1-140"])

    def test_setting_it_does_not_strand_recorded_work(self):
        def engine(**options):
            raw = {"repo": "app", "storage": "runs", "base": "main", "ask_about_tests": False, "write": ["*"], "checks": [], "adapter": ADAPTER,
                   "model_options": options}
            return Engine(Settings.parse(raw, self.root), object(), LocalRunner())

        before, after = engine(), engine(context_window=90000)
        self.assertTrue(after.matches_policy({"policy": before.policy, "recovery_policy": before.recovery_policy,
                                              **before.recorded_context()}))


if __name__ == "__main__":
    unittest.main()
