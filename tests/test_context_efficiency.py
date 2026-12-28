"""What a model call is sent again, and what it never has to be asked for twice (fictional projects, scripted models).

Every call is self-contained: the model remembers nothing, so evidence in use is sent each time. These tests hold
RockFlow to sending one copy of it, to letting a request read again what space pushed out, and to never leaving
evidence out without saying so.
"""
import json
import sys
import unittest

from rockflow.core import LocalRunner, Settings, Stop
from rockflow.engine import Engine
from rockflow.subprocess_adapter import SubprocessModel
from rockflow.troubleshooting import bundle
from test_deadline_recovery import BIG, CSS, FONT, PLANNED, Recovery, Steps, delivered, edits, reads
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
