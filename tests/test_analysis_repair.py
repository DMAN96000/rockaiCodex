"""Precise field diagnostics and the field-only repair of an analysis report (fictional projects only).

A report that breaks only the text rule of finding qualifications gets one call that asks for those fields alone. The
replacements are merged into the reply as returned and the whole is validated again before anything is published.
Text that is only too long is asked for once more and then shown whole, up to four times its limit. Anything else, or a
repair that does not give a valid report, publishes nothing and leaves nothing to select.
"""
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rockflow import items
from rockflow.__main__ import inspect_turn, main, show_change, show_turn
from rockflow.conversation import project
from rockflow.core import Settings, Stop, TemporaryFailure, load
from rockflow.dashboard import run_details
from rockflow.dashboard.view import long_note, needs_refresh, option_actions, options_hint
from rockflow.demo import REQUEST as REQUEST_NAME, create_demo
from rockflow.engine import Engine
from rockflow.git import GitRepo
from rockflow.troubleshooting import bundle
from example.conversations.demo import current, setup
from example.conversations.scripted import JourneyModel, read
from fixture_review import approve_scripted_candidates
from test_contract import INSPECTED, change, discuss, finding, report
from test_selection import mixed_answer
from test_workflow import Model

# Text a model returned inside a field. It must never be repeated by a diagnostic, an event, a record or the bundle.
SENTINEL = "QUALIFICATION-TEXT-7F3A"
LONG = (SENTINEL + " ") * 101  # 2424 characters: 424 over the 2000-character limit.
ENDLESS = (SENTINEL + " ") * 401  # 9624 characters: over four times the limit, so it is never shown whole.
SHORT = "Read in save_entry() only; callers were not traced."


def two_findings(qualification):
    """A report that meets the contract except, possibly, for finding 2's qualification."""
    first = finding()
    second = dict(finding(claim="save_entry() writes before it validates."), qualification=qualification)
    return report(change(support=[1, 2]), discuss(), findings=[first, second])


@contextlib.contextmanager
def earlier_version():
    """An answer over a limit was recorded and used like any other."""
    evaluate = items.evaluate
    with patch.object(items, "evaluate", lambda item, findings, scope, long=False: evaluate(item, findings, scope)), patch.object(
            items, "overlength", lambda published: False):
        yield


class PreciseDiagnosticTests(unittest.TestCase):
    def refusal(self, reply):
        with self.assertRaises(Stop) as caught:
            items.parse(reply, INSPECTED)
        self.assertEqual(caught.exception.category, "invalid_response")
        return str(caught.exception)

    def test_each_text_problem_names_the_field_path_the_rule_and_the_numbers_never_the_content(self):
        rule = "findings[2].qualification must be nonempty text of at most 2000 characters; it "
        cases = [
            (LONG, "has 2424 characters, 424 over the limit"),
            ("", "is empty"),
            ("   \n", "is blank: 4 whitespace characters"),
            (None, "is a JSON null, not text"),
            (42, "is a JSON number, not text"),
            (True, "is a JSON boolean, not text"),
            ([SENTINEL], "is a JSON array, not text"),
            ({SENTINEL: SENTINEL}, "is a JSON object, not text"),
            (SENTINEL + "\0", "contains a NUL character"),
            (SENTINEL + "\ud800", "is not valid UTF-8 (it holds an unpaired surrogate)"),
            (LONG + "\0", "has 2425 characters, 425 over the limit, and contains a NUL character"),
        ]
        for value, cause in cases:
            with self.subTest(cause=cause):
                message = self.refusal(two_findings(value))
                self.assertEqual(message, rule + cause)
                self.assertNotIn(SENTINEL, message)

    def test_every_bounded_text_field_reports_the_same_way(self):
        self.assertEqual(self.refusal(report(dict(change(), title=""))),
                         "items[1].title must be nonempty text of at most 200 characters; it is empty")
        self.assertEqual(self.refusal(report(findings=[finding(claim="c" * 2001)])),
                         "findings[1].claim must be nonempty text of at most 2000 characters; it has 2001 characters, "
                         "1 over the limit")
        self.assertEqual(self.refusal(report(findings=[finding(evidence=[7])])),
                         "findings[1].evidence[1] must be nonempty text of at most 400 characters; it is a JSON number, "
                         "not text")

    def test_the_prompt_states_the_limits_the_validator_enforces(self):
        for words in (f"A summary has at most {items.SUMMARY_CHARS} characters", f"its description {items.DESCRIPTION_CHARS} and each tradeoff {items.TRADEOFF_CHARS}",
                      f"an open question {items.QUESTION_CHARS} and the report-wide verification {items.REPORT_CHECK_CHARS}",
                      f"claim is nonempty text of at most {items.CLAIM_CHARS} characters",
                      f"qualification nonempty text of at most {items.QUALIFICATION_CHARS} characters",
                      f"evidence lists 1 to {items.EVIDENCE_PATHS}",
                      f"paths of at most {items.PATH_CHARS} characters each"):
            self.assertIn(words, " ".join(items.PROMPT.split()))
        at_limit = two_findings("q" * items.QUALIFICATION_CHARS)
        self.assertIs(items.parse(at_limit, INSPECTED), at_limit)
        self.assertIn(f"at most {items.QUALIFICATION_CHARS} characters; it has {items.QUALIFICATION_CHARS + 1}",
                      self.refusal(two_findings("q" * (items.QUALIFICATION_CHARS + 1))))
        self.assertIn(f"at most {items.CLAIM_CHARS} characters",
                      self.refusal(report(findings=[finding(claim="c" * (items.CLAIM_CHARS + 1))])))
        self.assertIn(f"at most {items.EVIDENCE_PATHS} entries",
                      self.refusal(report(findings=[finding(evidence=[f"p{n}.py" for n in range(items.EVIDENCE_PATHS + 1)])])))
        self.assertIn(f"at most {items.PATH_CHARS} characters",
                      self.refusal(report(findings=[finding(evidence=["p" * (items.PATH_CHARS + 1)])])))


class Interrupted(KeyboardInterrupt):
    """Stop, pressed during a call."""


class Scripted:
    """The analysis role of a demo project: one inspection, then the scripted replies in turn. Every call is kept."""

    def __init__(self, *replies, repairs=()):
        self.replies, self.repairs = list(replies), list(repairs)
        self.calls = []  # (system, payload) of every analysis call, the repair calls included.
        model = Model(self.reply)
        actual = model.complete

        def complete(role, system, context):
            if role == "analysis":
                self.calls.append((system, json.loads(json.dumps(context))))
            return actual(role, system, context)

        model.complete = complete
        self.model = model

    def reply(self, role, context):
        if role != "analysis":
            return None
        if "field_repair" in context:
            answer = self.repairs.pop(0)
            if isinstance(answer, BaseException):
                raise answer
            return copy.deepcopy(answer)
        if not context["observations"]:
            return {"inspect": {"reads": [{"path": "records.py"}]}}
        return copy.deepcopy(self.replies.pop(0) if len(self.replies) > 1 else self.replies[0])

    def repair_calls(self):
        return [payload for _, payload in self.calls if "field_repair" in payload]


class EngineRepairTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.raw = load(create_demo(self.root, "rockflow.demo:DemoModel"))

    def analyze(self, *replies, repairs=(), budgets=None, request="Assess the save flow."):
        raw = dict(self.raw, budgets=budgets) if budgets else self.raw
        script = Scripted(*replies, repairs=repairs)
        engine = Engine(Settings.parse(raw, self.root), script.model)
        with patch.object(Engine, "pause"):
            state = engine.analyze(request)
        return engine, script, state

    def directory(self, engine, state):
        return engine.status_path(state["id"]).parent

    def events(self, engine, state, stage=None, role=None):
        lines = (self.directory(engine, state) / "events.jsonl").read_text(encoding="utf-8").splitlines()
        return [event for event in map(json.loads, lines)
                if (stage is None or event["stage"] == stage) and (role is None or event.get("role") == role)]

    def assert_never_repeated(self, engine, state):
        """The field's own text appears in no record, event or troubleshooting bundle."""
        directory = self.directory(engine, state)
        for name in ("run.json", "events.jsonl"):
            self.assertNotIn(SENTINEL, (directory / name).read_text(encoding="utf-8"), name)
        self.assertNotIn(SENTINEL, bundle(load(directory / "run.json"), run_directory=directory))

    def ready_option_of_an_earlier_version(self):
        """Dot's case on the demo: a description of 3,080 characters, not shortened, and its option implemented and reviewed."""
        approve_scripted_candidates(self, self.root)
        answer = report(dict(change(), description="d" * 3080))
        engine, script, analysed = self.analyze(answer, repairs=[{"replacements": {}}, {"replacements": {}}], request=REQUEST_NAME)
        actual = script.model.complete

        def complete(role, system, context):
            reply = actual(role, system, context)
            if role == "review" and "verdict" in reply:
                chosen = context["selected_option"]
                reply = dict(reply, selection={"item_id": chosen["item_id"], "implements_selected": True, "unselected": [], "verification": [
                    {"expectation": words, "met": True, "evidence": "The check shows it."} for words in chosen["required_verification"]]})
            return reply

        script.model.complete = complete
        run = engine.change(REQUEST_NAME, from_analysis=analysed["id"], recommendation=1)
        self.assertEqual(run["status"], "ready", run.get("error"))
        return engine, run

    def test_a_ready_option_of_an_answer_over_a_limit_is_not_accepted(self):
        with earlier_version():
            engine, run = self.ready_option_of_an_earlier_version()
            shown = engine.acceptance_status(run["id"], include_diff=True)
            self.assertTrue(shown["eligible"], shown["reason"])
        repo, record = GitRepo(engine.cfg.repo), engine.status_path(run["id"]).read_bytes()
        before, branches = repo.head("main"), repo.output("branch", "--list", "rockflow/*")
        engine = Engine(engine.cfg, engine.model)  # Opened again by this version.
        found = engine.acceptance_status(run["id"], include_diff=True)
        self.assertEqual((found["eligible"], found["state"]), (False, "unavailable"))
        self.assertIn("over the length limit", found["reason"])
        for given in ({}, {"preview_id": shown["preview_id"]}):
            with self.assertRaises(Stop):
                engine.accept(run["id"], run["commit"], **given)
        with self.assertRaisesRegex(Stop, "over the length limit"):
            engine.revalidate(run["id"])
        self.assertEqual((repo.head("main"), repo.output("branch", "--list", "rockflow/*")), (before, branches))
        self.assertEqual(engine.status_path(run["id"]).read_bytes(), record)
        self.assertTrue(repo.output("diff", before, run["commit"]))

    def test_an_answer_that_cannot_be_read_again_counts_only_when_its_length_was_recorded(self):
        """Its record is gone, damaged or another project's. Work of an earlier version says nothing about the length."""
        approve_scripted_candidates(self, self.root)
        engine, script, analysed = self.analyze(report(), request=REQUEST_NAME)
        other = Settings.parse(dict(self.raw, storage=str(self.root / "other-runs")), self.root)
        elsewhere = Engine(other, script.model)
        runs = [(engine, engine.change(REQUEST_NAME, from_analysis=analysed["id"])),
                (elsewhere, elsewhere.change(REQUEST_NAME, from_analysis=analysed["id"], source_settings=engine.cfg))]
        source, whole = engine.status_path(analysed["id"]), engine.status_path(analysed["id"]).read_bytes()
        for place, run in runs:
            self.assertEqual(run["status"], "ready", run.get("error"))
            path = place.status_path(run["id"])
            kept = path.read_text()
            state = json.loads(kept)
            self.assertIs(state["trigger"]["prior_analysis"].pop("within_limits"), True)
            for damage in (b"[]", b"\xff", json.dumps(dict(json.loads(whole), published="x")).encode(),
                           json.dumps(dict(json.loads(whole), published=None)).encode(), json.dumps(dict(json.loads(whole), published={})).encode(), None):
                with self.subTest(other=place is elsewhere, damage=damage):
                    source.write_bytes(damage) if damage else source.unlink()
                    self.assertTrue(place.acceptance_status(run["id"])["eligible"], place.acceptance_status(run["id"])["reason"])
                    path.write_text(json.dumps(state))
                    found = place.acceptance_status(run["id"])
                    self.assertFalse(found["eligible"])
                    self.assertIn("cannot be read here", found["reason"])
                    with self.assertRaisesRegex(Stop, "cannot be read here"):
                        place.accept(run["id"], run["commit"])
                    path.write_text(kept)
                    source.write_bytes(whole)

    def test_what_was_already_accepted_from_such_an_answer_stays_accepted(self):
        with earlier_version():
            engine, run = self.ready_option_of_an_earlier_version()
            engine.accept(run["id"], run["commit"])
        engine = Engine(engine.cfg, engine.model)
        self.assertEqual(engine.acceptance_status(run["id"])["state"], "accepted")
        self.assertIn("Already accepted", engine.accept(run["id"], run["commit"]))

    def assert_nothing_selectable(self, engine, state):
        self.assertEqual(state["status"], "blocked")
        for field in ("published", "analysis", "next_actions"):
            self.assertNotIn(field, state)
            self.assertNotIn(field, load(engine.status_path(state["id"])))
        self.assertEqual(option_actions({"run": state, "turn": {}}), [])  # Details and the conversation show none.
        with self.assertRaises(Stop) as caught:  # The engine gate refuses it however it is asked.
            engine.change("Implement it.", from_analysis=state["id"], recommendation=1)
        self.assertIn("not a completed analysis", str(caught.exception))
        self.assertFalse(GitRepo(engine.cfg.repo).output("branch", "--list", "rockflow/*"))

    # ------------------------------------------------------------------ (a) the precise diagnostic, end to end
    def test_an_unrepairable_qualification_stops_with_the_field_path_rule_and_numbers_only(self):
        for qualification, cause in ((ENDLESS, "it has 9624 characters, 7624 over the limit"), ("", "it is empty")):
            with self.subTest(cause=cause):
                still = {"replacements": {"findings[2].qualification": qualification}}
                engine, script, state = self.analyze(two_findings(qualification), repairs=[still])
                where = "findings[2].qualification must be nonempty text of at most 2000 characters; "
                self.assertIn(where + cause, state["error"])
                self.assertIn(where + cause, state["contract_validation"]["error"])
                self.assertEqual(state["contract_validation"]["status"], "failed")
                rejected = self.events(engine, state, "invalid_response")
                self.assertEqual([event["error"] for event in rejected], [where + cause] * 2)
                self.assertEqual(state["field_repair"], {"role": "analysis", "outcome": "failed", "fields": [
                    dict({"field": "findings[2].qualification", "limit": 2000,
                          "problems": ["too_long" if qualification else "empty"]},
                         characters=len(qualification))]})
                # Text that is not merely too long is never sent back to be repaired.
                self.assertEqual("qualification" in script.repair_calls()[0]["field_repair"]["findings"]["2"],
                                 bool(qualification))
                self.assert_never_repeated(engine, state)
                self.assert_nothing_selectable(engine, state)

    # ------------------------------------------------------------------ (b) one repair, the rest exactly as returned
    def test_one_over_limit_qualification_is_repaired_with_one_call_and_nothing_else_changes(self):
        original = two_findings(LONG)
        engine, script, state = self.analyze(original, repairs=[{"replacements": {"findings[2].qualification": SHORT}}])
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        # Inspection, report, repair: one call more than a valid report takes, and the run counted it.
        self.assertEqual(len(script.calls), 3)
        self.assertEqual(len(self.events(engine, state, "model_call", role="analysis")), 3)
        system, payload = script.calls[-1]
        self.assertEqual(system, items.REPAIR_PROMPT)
        self.assertEqual(payload, {"field_repair": {
            "fields": [{"field": "findings[2].qualification", "limit": 2000,
                        "error": "findings[2].qualification must be nonempty text of at most 2000 characters; it has "
                                 "2424 characters, 424 over the limit", "characters": 2424, "target": 1600}],
            "findings": {"2": {key: original["findings"][1][key] for key in ("claim", "basis", "evidence", "qualification")}}}})
        self.assertEqual(state["field_repair"]["outcome"], "repaired")
        self.assertEqual([event["fields"] for event in self.events(engine, state, "field_repair")],
                         [[{"field": "findings[2].qualification", "limit": 2000, "problems": ["too_long"],
                            "characters": 2424}]])
        # The published answer verifies, and every other field is the reply as the model returned it.
        published = items.checked(state)
        expected = copy.deepcopy(original)
        expected["findings"][1]["qualification"] = SHORT
        stored = [{key: f[key] for key in ("claim", "basis", "evidence", "qualification")} for f in published["findings"]]
        self.assertEqual(items.canonical(stored), items.canonical(expected["findings"]))
        for item, sent in zip(published["items"], original["items"]):
            shown = {"title": item["title"], "description": item["description"], "intent": item["proposed_intent"],
                     "support": [1 + [f["id"] for f in published["findings"]].index(s) for s in item["support"]],
                     "tradeoffs": item["tradeoffs"], "blockers": item["blockers"]}
            if "targets" in sent:
                shown.update(targets=item["targets"], verification=item["verification"])
            self.assertEqual(items.canonical(shown), items.canonical(sent))
        self.assertEqual((published["summary"], published["verification"]), (original["summary"], original["verification"]))
        self.assertEqual([q["text"] for q in published["open_questions"]], [q["text"] for q in original["open_questions"]])
        # The change it proposes is selectable through the engine's own gate.
        self.assertEqual(state["contract_validation"], {"contract_version": items.CONTRACT, "status": "valid"})
        option = option_actions({"run": state, "turn": {}})[0]
        self.assertEqual((option["kind"], option["button"]), ("implement_change", "Implement option 1"))
        self.assertEqual(items.refusal(published, items.resolve(published, items.binding(published, 1, "api"))), "")
        self.assert_never_repeated(engine, state)
        activity = bundle(state, run_directory=self.directory(engine, state))
        self.assertEqual(activity.count("(analysis, field repair)"), 1)  # The repair call, by kind, in the bundle.

    def test_a_temporary_failure_of_the_repair_call_sends_the_same_repair_again(self):
        engine, script, state = self.analyze(two_findings(LONG), repairs=[
            TemporaryFailure("scripted timeout"), {"replacements": {"findings[2].qualification": SHORT}}])
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        first, second = script.repair_calls()
        self.assertEqual(first, second)
        self.assertEqual(len(script.calls), 4)

    # ------------------------------------------------------------------ (c) a repair that fails publishes nothing
    def test_a_repair_that_is_invalid_touches_another_field_or_still_breaks_the_rule_publishes_nothing(self):
        cases = {
            "not an object of replacements": ({"findings[2].qualification": "Fine."}, "The field repair is missing replacements"),
            "a whole new report": (two_findings(SHORT), "The field repair is missing replacements"),
            "an inspection": ({"inspect": {"reads": [{"path": "records.py"}]}}, "The field repair is missing replacements"),
            "another field as well": ({"replacements": {"findings[2].qualification": SHORT, "findings[1].claim": "Other."}},
                                      "The field repair's replacements has unknown field(s) findings[1].claim"),
            "a field left out": ({"replacements": {}}, "The field repair's replacements is missing findings[2].qualification"),
            "not text": ({"replacements": {"findings[2].qualification": 7}},
                         "findings[2].qualification must be nonempty text of at most 2000 characters; it is a JSON "
                         "number, not text"),
        }
        for name, (answer, words) in cases.items():
            with self.subTest(repair=name):
                engine, script, state = self.analyze(two_findings(""), repairs=[answer])
                self.assertEqual(len(script.repair_calls()), 1)
                self.assertEqual(len(script.calls), 3)  # No second repair and no whole-reply correction after it.
                self.assertEqual(state["failure_category"], "invalid_response")
                self.assertIn("the field repair did not give a valid reply: " + words, state["error"])
                self.assertEqual(state["field_repair"]["outcome"], "failed")
                self.assert_never_repeated(engine, state)
                self.assert_nothing_selectable(engine, state)

    # ------------------------------------------------------------------ (d) anything else is corrected as before
    def test_a_structural_or_other_field_problem_gets_the_whole_reply_correction_not_a_field_repair(self):
        unknown = two_findings(LONG)
        unknown["recommendation"] = "Do it."  # A structural problem beside the qualification.
        long_claim = report(findings=[finding(claim="c" * 2001)])  # The same rule, but a field a repair may not touch.
        dangling = two_findings(LONG)
        dangling["items"][0]["support"] = [3]  # A reference problem beside the qualification.
        for name, broken in (("unknown field", unknown), ("claim", long_claim), ("dangling support", dangling)):
            with self.subTest(problem=name):
                engine, script, state = self.analyze(broken, report(change()))
                self.assertEqual(state["status"], "analyzed", state.get("error"))
                self.assertEqual(script.repair_calls(), [])
                self.assertNotIn("field_repair", state)
                self.assertEqual(len(script.calls), 3)
                system, payload = script.calls[-1]
                self.assertIn(items.PROMPT, system)  # The contract reply is asked for again, whole.
                self.assertIn("response_error", payload)

    def test_the_field_repair_takes_the_place_of_a_correction_and_is_never_a_second_one(self):
        # After a whole-reply correction the correction budget is spent: a reply that then needs a field repair stops.
        engine, script, state = self.analyze(report(change(support=[True])), two_findings(ENDLESS))
        self.assertEqual(state["status"], "blocked")
        self.assertEqual(script.repair_calls(), [])
        self.assertEqual(len(script.calls), 3)
        self.assertIn("findings[2].qualification must be nonempty text of at most 2000 characters; it has 9624 "
                      "characters, 7624 over the limit", state["error"])
        self.assert_nothing_selectable(engine, state)

    # ------------------------------------------------------------------ (e) budgets
    def test_no_repair_is_made_without_a_model_call_or_correction_left(self):
        rule = "findings[2].qualification must be nonempty text of at most 2000 characters; it has 9624 characters"
        for name, budgets, category in (("role", {"calls_per_role": 2}, "budget"), ("run", {"calls_per_run": 2}, "budget"),
                                        ("corrections", {"invalid_responses": 1}, "invalid_response")):
            with self.subTest(budget=name):
                engine, script, state = self.analyze(two_findings(ENDLESS), budgets=budgets)
                self.assertEqual(script.repair_calls(), [])
                self.assertEqual((len(script.calls), len(self.events(engine, state, "model_call", role="analysis"))), (2, 2))
                self.assertEqual(state["failure_category"], category)
                self.assertIn(rule, state["error"])
                self.assertNotIn("field_repair", state)
                self.assert_never_repeated(engine, state)
                self.assert_nothing_selectable(engine, state)

    # ------------------------------------------------------------------ other prose that is only too long
    def too_long(self):
        long = report(dict(change(), title="T" * 201, description="D" * 3001, tradeoffs=["Fine.", "R" * 601]), discuss())
        long.update(summary="S" * 4001, open_questions=[{"text": "Q" * 2001, "kind": "question"}])
        short = {"summary": "Short summary.", "items[1].title": "Short title", "items[1].description": "Validate first.",
                 "items[1].tradeoffs[2]": "Callers may be refused.", "open_questions[1].text": "Which callers?"}
        return long, short

    def test_every_field_that_is_only_too_long_is_shortened_in_one_call(self):
        long, short = self.too_long()
        engine, script, state = self.analyze(long, repairs=[{"replacements": short}])
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        self.assertEqual(len(script.calls), 3)
        asked = script.repair_calls()[0]["field_repair"]
        self.assertEqual({field["field"] for field in asked["fields"]}, set(short))
        rejected, = self.events(engine, state, "invalid_response")
        self.assertEqual((rejected["correction_field"], rejected["correction_scope"]), ("summary", "fields"))
        self.assertIn("| field: summary | correction covers: the named fields only",
                      bundle(state, run_directory=self.directory(engine, state)))
        self.assertEqual(asked["texts"]["items[1].description"], "D" * 3001)  # The whole of what is to be shortened.
        self.assertEqual(asked["items"]["1"]["targets"], long["items"][0]["targets"])
        self.assertLess(len(json.dumps(asked)), len(json.dumps(script.calls[1][1])) + 12000)  # No evidence is sent again.
        published = items.checked(state)
        item = published["items"][0]
        self.assertEqual((published["summary"], item["title"], item["description"], item["tradeoffs"],
                          published["open_questions"][0]["text"]),
                         ("Short summary.", "Short title", "Validate first.", ["Fine.", "Callers may be refused."],
                          "Which callers?"))
        self.assertEqual((item["targets"], item["verification"], item["effective_action"]),
                         (long["items"][0]["targets"], long["items"][0]["verification"], "implement_change"))

    def test_a_field_that_decides_what_an_option_permits_is_never_repaired_alone(self):
        whole = report(change(), discuss())
        for name, spoil in {
            "claim": lambda r: r["findings"][0].update(claim="C" * 2001),
            "target change": lambda r: r["items"][0]["targets"][0].update(change="C" * 2001),
            "required result": lambda r: r["items"][0]["verification"][0].update(expectation="E" * 1001),
            "empty title": lambda r: r["items"][0].update(title=""),
            "long title beside a wrong support": lambda r: r["items"][0].update(title="T" * 201, support=[9]),
        }.items():
            with self.subTest(name):
                spoiled = copy.deepcopy(whole)
                spoil(spoiled)
                engine, script, state = self.analyze(spoiled, whole)
                self.assertEqual(state["status"], "analyzed", state.get("error"))
                self.assertEqual(script.repair_calls(), [])

    def test_text_that_is_still_too_long_gets_one_more_try_for_that_field_alone(self):
        long, short = self.too_long()
        engine, script, state = self.analyze(long, repairs=[{"replacements": dict(short, summary="S" * 4001 + ".")},
                                                            {"replacements": {"summary": "Short summary."}}])
        self.assertEqual((state["status"], state["field_repair"]["outcome"]), ("analyzed", "repaired"), state.get("error"))
        first, second = (call["field_repair"]["fields"] for call in script.repair_calls())
        self.assertEqual([(f["characters"], f["target"]) for f in first if f["field"] == "summary"], [(4001, 3200)])
        self.assertEqual([(f["field"], f["characters"], f["target"]) for f in second], [("summary", 4002, 2400)])
        published = items.checked(state)
        self.assertEqual((published["summary"], published["items"][0]["title"]), ("Short summary.", "Short title"))
        self.assertNotIn("long_fields", published["presentation"])

    def over(self):
        """A description 80 characters over its limit that ends with what a change must respect."""
        end = " Keep the old rows. Not checked: imports."
        return "D" * (3080 - len(end)) + end

    def test_a_description_that_stays_too_long_is_shown_whole_and_no_option_can_be_implemented(self):
        """The reported case: 80 characters over the limit, and no repair brings it under."""
        whole = self.over()
        answer = report(dict(change(), description=whole), dict(change(targets=[]), title="Another", description="E" * 3080))
        still = {"replacements": {"items[1].description": "D" * 3050, "items[2].description": "E" * 3040}}
        for name, repairs, calls in (("both tries", [still, {"replacements": {"items[1].description": "D" * 3020, "items[2].description": "E" * 3010}}], 4),
                                     ("the same text again", [{"replacements": {"items[1].description": whole, "items[2].description": "E" * 3080}}], 3),
                                     ("no repair at all", [{"replacements": {}}], 3), ("a second reply that is none", [still, {"inspect": {}}], 4)):
            with self.subTest(name):
                engine, script, state = self.analyze(answer, repairs=repairs)
                self.assertEqual((state["status"], state["field_repair"]["outcome"]), ("analyzed", "kept_in_full"), state.get("error"))
                self.assertEqual(len(script.calls), calls)
                published = items.checked(state)
                self.assertEqual([item["description"] for item in published["items"]], [whole, "E" * 3080])
                self.assertEqual(published["presentation"]["long_fields"], ["items[1].description", "items[2].description"])
                self.assertIn("2 texts are over the length limit", long_note(state))
                self.assertEqual(state["contract_validation"]["status"], "over_length")
                # It is there to be read. Neither the shown options, a selection nor a hand-off starts anything from it.
                view = {"run": state, "turn": {}}
                self.assertEqual([(option["button"], option["selection"], option["status"]) for option in option_actions(view)], [(None, None, "suppressed")] * 2)
                self.assertIn("text over its length limit", option_actions(view)[0]["reason"])
                self.assertIn("Reply refresh", options_hint(view, option_actions(view)))
                self.assertTrue(needs_refresh(view))
                binding = items.binding(published, 1, "api")
                for given in (dict(recommendation=1), dict(selection=binding), {}):
                    with patch.object(Engine, "_start", side_effect=AssertionError("a candidate run was started")), self.assertRaises(Stop) as refused:
                        engine.change("Reject empty usernames.", from_analysis=state["id"], **given)
                    self.assertEqual((refused.exception.category, str(refused.exception)), ("unsupported", items.TOO_LONG))

    def test_an_answer_an_earlier_version_recorded_as_eligible_is_held_by_its_own_length(self):
        evaluate, overlength = items.evaluate, items.overlength
        with patch.object(items, "evaluate", lambda item, findings, scope, long=False: evaluate(item, findings, scope)), patch.object(items, "overlength", lambda published: False):
            engine, script, state = self.analyze(report(dict(change(), description=self.over()), discuss()), repairs=[{"replacements": {}}])
        published = items.checked(state)
        self.assertEqual(published["items"][0]["validation_status"], "eligible")
        self.assertIsNone(option_actions({"run": state, "turn": {}})[0]["button"])
        binding = items.binding(published, 1, "button")
        with self.assertRaisesRegex(Stop, "over the length limit"):
            engine.change("Reject empty usernames.", from_analysis=state["id"], selection=binding)
        # A candidate that already carried such an option goes on no further either.
        with self.assertRaisesRegex(Stop, "over the length limit"):
            items.within_limits({"selected_item": items.selected_context(published, published["items"][0], binding)})
        del published["presentation"]["long_fields"]
        self.assertTrue(overlength(published))

    def test_an_interruption_while_a_text_is_shortened_keeps_what_was_read(self):
        engine, script, state = self.analyze(report(dict(change(), description=self.over()), discuss()), repairs=[Interrupted()])
        self.assertEqual(state["status"], "interrupted")
        self.assertNotIn("published", state)
        self.assertEqual([row["path"] for row in state["read_windows"]], ["records.py"])
        script.replies = [two_findings(SHORT)]
        before = len(script.calls)
        state = engine.retry(state["id"])
        self.assertEqual((state["status"], len(script.calls) - before), ("analyzed", 1), state.get("error"))

    def test_without_a_call_left_text_that_is_only_too_long_is_shown_whole(self):
        for budgets in ({"calls_per_role": 2}, {"calls_per_run": 2}, {"invalid_responses": 1}):
            with self.subTest(budgets):
                engine, script, state = self.analyze(report(dict(change(), description=self.over()), discuss()), budgets=budgets)
                self.assertEqual((state["status"], state["field_repair"]["outcome"], len(script.calls)), ("analyzed", "kept_in_full", 2), state.get("error"))
                self.assertEqual(items.checked(state)["items"][0]["description"], self.over())

    def test_a_limitation_that_stays_too_long_is_kept_beside_what_was_shortened(self):
        answer = two_findings(LONG)
        answer["summary"] = "S" * 4001
        engine, script, state = self.analyze(answer, repairs=[
            {"replacements": {"findings[2].qualification": LONG[:2100], "summary": "Short summary."}},
            {"replacements": {"findings[2].qualification": LONG[:2050]}}])
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        published = items.checked(state)
        self.assertEqual((published["findings"][1]["qualification"], published["summary"]), (LONG, "Short summary."))
        self.assertEqual(published["presentation"]["long_fields"], ["findings[2].qualification"])

    def test_a_later_report_never_gets_the_text_of_an_earlier_one(self):
        """The first report is repaired, then the helper it relies on is read and a new report comes with another option."""
        repo = Settings.parse(self.raw, self.root).repo
        (repo / "records.py").write_text("from rows import update_row\n\ndef save_entry(register, name, username):\n    update_row(register, name, username)\n")
        (repo / "rows.py").write_text("def update_row(register, name, username):\n    register[name] = username\n")
        git = GitRepo(repo)
        git.git("add", "-A")
        git.git("commit", "-m", "Delegate the save")
        first = report(dict(change(), description=self.over()), findings=[finding("save_entry forwards the username to update_row without checking it.")])
        for text, outcome, limit in ((("Strip the spaces, never refuse a name. " * 90)[:3040], "kept_in_full", 3040), ("Strip the spaces.", "repaired", 17)):
            for repairs in ([{"replacements": {"items[1].description": "Refuse it."}}], [{"replacements": {}}]):
                with self.subTest(outcome=outcome, repairs=repairs):
                    second = report(dict(change("Strip spaces", targets=[{"path": "rows.py", "operation": "modify", "change": "Strip the username."}]), description=text),
                                    findings=[finding("update_row stores the username as it is.", evidence=("records.py", "rows.py"))])
                    engine, script, state = self.analyze(first, second, repairs=repairs, request="Assess whether an update can save a blank username. Start with save_entry in records.py.")
                    self.assertEqual(state["status"], "analyzed", state.get("error"))
                    published = items.checked(state)
                    self.assertEqual((published["items"][0]["title"], published["items"][0]["description"]), ("Strip spaces", text))
                    self.assertEqual("long_fields" in published["presentation"], limit > 3000)

    def test_a_repair_that_fails_in_any_way_leaves_the_whole_text(self):
        answer = report(dict(change(), description=self.over()), discuss())
        near = {"replacements": {"items[1].description": "D" * 3050}}
        cases = [(f"first: {bad!r}", [{"replacements": {"items[1].description": bad}}]) for bad in ("", None, 7, "a\ud800")]
        cases += [(f"second: {bad!r}", [near, {"replacements": {"items[1].description": bad}}]) for bad in ("", None)]
        cases += [("no answer", [TemporaryFailure("busy")] * 6), ("no second answer", [near] + [TemporaryFailure("busy")] * 6),
                  ("rate limited", [Stop("limit", category="rate_limit")]), ("no model", [Stop("down", category="model")])]
        for name, repairs in cases:
            with self.subTest(name):
                engine, script, state = self.analyze(answer, repairs=repairs)
                self.assertEqual((state["status"], state["field_repair"]["outcome"]), ("analyzed", "kept_in_full"), state.get("error"))
                self.assertEqual(items.checked(state)["items"][0]["description"], self.over())

    def test_a_finished_answer_waits_for_no_rate_limit(self):
        script = Scripted(report(dict(change(), description=self.over()), discuss()), repairs=[Stop("limit", category="rate_limit")])
        complete = script.model.complete

        def limited(role, system, context):
            script.model.last_call = {"category": "rate_limit", "retry_at": "2099-01-01T00:00:00+00:00"} if "field_repair" in context else None
            return complete(role, system, context)

        script.model.complete = limited
        state = Engine(Settings.parse(self.raw, self.root), script.model).analyze("Assess the save flow.")
        self.assertEqual((state["status"], items.checked(state)["items"][0]["description"]), ("analyzed", self.over()))
        self.assertFalse({"retry_at", "model_diagnostic"} & state.keys())

    def test_each_text_is_the_first_wording_whenever_that_can_be_shown(self):
        answer = report(dict(change(), title="T" * 230, description="D" * 12600), discuss())
        engine, script, state = self.analyze(answer, repairs=[{"replacements": {"items[1].title": "U" * 220, "items[1].description": "E" * 3100}},
                                                              {"replacements": {"items[1].title": "U" * 210, "items[1].description": "E" * 3050}}])
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        option = items.checked(state)["items"][0]
        self.assertEqual((option["title"], option["description"]), ("T" * 230, "E" * 3050))

    def test_the_note_stands_wherever_the_answer_is_shown(self):
        engine, script, state = self.analyze(report(dict(change(), description=self.over()), discuss()), repairs=[{"replacements": {}}])
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            show_turn(engine, state)
            inspect_turn(engine, state)
        self.assertEqual(printed.getvalue().count("Longer than usual: one text is over the length limit."), 2)
        self.assertIn("Longer than usual: one text", run_details._answer({"run": state, "turn": {}}))

    def test_text_beside_a_wrong_field_is_never_kept(self):
        for spoil in (lambda r: r["items"][0].update(support=[9]), lambda r: r["findings"][0].update(claim="C" * 2001),
                      lambda r: r["items"][0]["targets"][0].update(change="C" * 2001), lambda r: r["items"][1].update(title="")):
            broken = report(dict(change(), description=self.over()), discuss())
            spoil(broken)
            engine, script, state = self.analyze(broken, repairs=[{"replacements": {}}] * 2)
            self.assert_nothing_selectable(engine, state)

    def test_continue_after_an_unusable_answer_starts_from_what_was_read(self):
        engine, script, state = self.analyze(two_findings(""), repairs=[{"replacements": {"findings[2].qualification": ""}}])
        self.assertIn("What RockFlow read is kept. Continue asks for the answer again", state["error"])
        script.replies = [two_findings(SHORT)]
        before = len(script.calls)
        with patch.object(Engine, "pause"):
            state = engine.retry(state["id"])
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        (_, payload), = script.calls[before:]  # One call: the file is there from the start.
        self.assertEqual([read["path"] for page in payload["observations"] for read in page["reads"]], ["records.py"])


REQUEST = "Which tracker rows hide what they wait on? Return the options."


class ConversationRepairTests(unittest.TestCase):
    """The route an operator takes: ask in a conversation, then type "Implement option 1"."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        approve_scripted_candidates(self, self.root)
        self.configs = setup(self.root)
        self.answer = mixed_answer()
        self.answer["findings"][1]["qualification"] = LONG
        self.repairs = []
        actual = JourneyModel.complete

        def complete(model, role, system, context):
            if role == "intake" and context.get("message") == REQUEST:
                return {"action": "analysis"}
            if role == "intake" and context.get("message") == "Implement option 1":
                return {"action": "followup", "target": "tracker", "recommendation": 1}
            if role == "intake" and context.get("message") == "Go ahead with that.":
                return {"action": "change", "target": "tracker"}
            if role == "intake" and context.get("message") == "Also do that.":
                return {"action": "revise", "target": "tracker"}
            if role == "intake" and context.get("message") == "Go ahead with that there.":
                return {"action": "change", "target": "history"}
            if role == "analysis" and "field_repair" in context:
                return self.repairs.pop(0)
            if role == "analysis" and context.get("request") == REQUEST:
                return copy.deepcopy(self.answer) if context["observations"] else read("tracker.py", "items.json")
            return actual(model, role, system, context)

        patcher = patch.object(JourneyModel, "complete", complete)
        patcher.start()
        self.addCleanup(patcher.stop)

    def talk(self, message, name=None, code=0):
        args = ["--session", str(self.root / "conversation")]
        if name:
            args.extend(["--config", str(self.configs[name])])
        args += ["talk", message]
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            status = main(args)
        self.assertEqual(status, code, output.getvalue())
        return output.getvalue()

    def branches(self):
        return GitRepo(self.root / "tracker").output("branch", "--list", "rockflow/*")

    def test_a_failed_repair_leaves_no_option_to_implement(self):
        self.answer["findings"][1]["qualification"] = ENDLESS
        self.repairs.append({"replacements": {"findings[2].qualification": ENDLESS}})
        self.talk(REQUEST, "tracker", code=2)
        state = current(self.root)
        self.assertEqual(state["status"], "blocked")
        self.assertNotIn("published", state)
        with patch.object(Engine, "_start", side_effect=AssertionError("a candidate run was started")):
            said = self.talk("Implement option 1", code=1)
        self.assertIn("A turn is pending", said)
        self.assertNotIn(SENTINEL, said)
        self.assertFalse(self.branches())
        with self.assertRaises(Stop):
            project(self.configs["tracker"], model=True).prior_analysis(state["id"])

    def test_an_answer_over_a_limit_is_read_and_refreshed_before_an_option_is_implemented(self):
        self.repairs.append({"replacements": {"findings[2].qualification": ""}})
        shown = self.talk(REQUEST, "tracker")
        self.assertIn(LONG.strip(), shown)
        self.assertIn("No option of it can be implemented. Reply refresh", shown)
        with patch.object(Engine, "_start", side_effect=AssertionError("a candidate run was started")):
            for message in ("Implement option 1", "Go ahead with that."):
                self.assertIn("over the length limit", self.talk(message, code=1))
                self.assertFalse(self.branches())
        self.answer["findings"][1]["qualification"] = "Two sample rows."
        self.talk("refresh")
        self.assertEqual(current(self.root)["status"], "analyzed")
        self.assertNotIn("long_fields", current(self.root)["published"]["presentation"])
        self.talk("Implement option 1")
        self.assertEqual(current(self.root)["status"], "ready", current(self.root).get("error"))

    def test_work_an_earlier_version_started_from_an_answer_over_a_limit_goes_on_no_further(self):
        """The text over the limit need not be in the option: the whole answer went into the implementation context."""
        def summary(answer):
            answer["summary"] = LONG * 3

        def unselected(answer):
            answer["items"][1]["description"] = LONG * 3

        for change_it in (summary, unselected):
            for message in ("Implement option 1", "Go ahead with that."):
                with self.subTest(change_it.__name__, message=message):
                    self.setUp()
                    self.answer = mixed_answer()
                    change_it(self.answer)
                    self.repairs.append({"replacements": {}})
                    with earlier_version():
                        self.talk(REQUEST, "tracker")
                        with patch.object(JourneyModel, "complete", self.stop_at_plan()):
                            self.talk(message, code=2)
                    run = current(self.root)
                    self.assertEqual(run["status"], "interrupted")
                    prior = run["trigger"]["prior_analysis"]
                    engine = project(self.configs["tracker"], model=True)
                    before = self.branches()
                    with self.assertRaisesRegex(Stop, "over the length limit"):
                        engine.retry(run["id"])
                    # Also without the answer's own record, from what was saved of it with a chosen option.
                    if message == "Implement option 1":
                        with self.assertRaisesRegex(Stop, "over the length limit"):
                            items.within_limits(prior)
                    self.assertIn("over the length limit", self.talk("continue", code=1))
                    self.assertEqual(self.branches(), before)

    def ready_from_a_long_answer(self, message):
        """Neither the change itself nor one that was made on top of it is accepted. What was made stays there to read."""
        self.answer = mixed_answer()
        self.answer["summary"] = LONG * 3
        self.repairs.append({"replacements": {}})
        with earlier_version():
            self.talk(REQUEST, "tracker")
            self.talk(message)
            run = current(self.root)
            engine = project(self.configs["tracker"], model=True)
            self.assertTrue(engine.acceptance_status(run["id"], include_diff=True)["eligible"], run.get("error"))
            shown = engine.acceptance_status(run["id"], include_diff=True)["preview_id"]
            later = engine.change("Also say it in the note.", from_change=run["id"])
        repo, record = GitRepo(engine.cfg.repo), engine.status_path(run["id"]).read_bytes()
        before, branches = repo.head("main"), self.branches()
        for made in filter(None, (run, later if later["status"] == "ready" else None)):
            report = engine.acceptance_status(made["id"], include_diff=True)
            self.assertFalse(report["eligible"])
            self.assertIn("over the length limit", report["reason"])
            with self.assertRaises(Stop):
                engine.accept(made["id"], made["commit"], preview_id=shown)
            with self.assertRaisesRegex(Stop, "over the length limit"):
                engine.accept(made["id"], made["commit"])
        with self.assertRaisesRegex(Stop, "over the length limit"):
            engine.revalidate(run["id"])
        self.assertEqual((repo.head("main"), self.branches()), (before, branches))
        self.assertEqual(engine.status_path(run["id"]).read_bytes(), record)
        self.assertTrue(repo.output("diff", before, run["commit"]))

    def test_a_ready_change_an_earlier_version_made_after_an_answer_over_a_limit_is_not_accepted(self):
        self.ready_from_a_long_answer("Go ahead with that.")

    def test_work_from_an_answer_recorded_before_published_options_keeps_its_own_limits(self):
        engine = project(self.configs["tracker"], model=True)
        items.within_limits({"run_id": "old", "findings": {"summary": "s", "findings": [], "support": [[1]], "verification": "v" * 3000,
                                                            "open_questions": ["q" * 2500]}})
        prior = {"run_id": "old", "findings": {"summary": "s" * 5000, "findings": [], "support": [[1]]}}
        with patch.object(Engine, "recorded_run", return_value={"kind": "analysis", "status": "analyzed"}), patch.object(
                Engine, "_analysis"):
            engine._within_limits(prior)
        with self.assertRaisesRegex(Stop, "cannot be read here"):
            engine._within_limits(prior)

    def stop_at_plan(self):
        actual = JourneyModel.complete

        def complete(model, role, system, context):
            if role == "plan":
                raise KeyboardInterrupt
            return actual(model, role, system, context)
        return complete

    def test_an_answer_over_a_limit_about_a_candidate_keeps_it_and_revises_nothing(self):
        self.answer["findings"][1]["qualification"] = "Two sample rows."
        self.talk(REQUEST, "tracker")
        self.talk("Implement option 1")
        candidate = current(self.root)
        self.assertEqual(candidate["status"], "ready", candidate.get("error"))
        self.answer["findings"][1]["qualification"] = LONG
        self.repairs.append({"replacements": {}})
        self.talk(REQUEST)
        self.assertEqual(current(self.root)["previous_candidate"]["id"], candidate["id"])
        with patch.object(Engine, "_start", side_effect=AssertionError("a candidate run was started")):
            self.assertIn("over the length limit", self.talk("Also do that.", code=1))
        self.answer["findings"][1]["qualification"] = "Two sample rows."
        self.talk("refresh")
        self.assertEqual(current(self.root)["previous_candidate"]["id"], candidate["id"])
        self.assertEqual(current(self.root)["base"], candidate["commit"])

    def test_go_ahead_in_another_project_starts_nothing_from_an_answer_over_a_limit(self):
        self.repairs.append({"replacements": {}})
        self.talk(REQUEST, "tracker")
        with patch.object(Engine, "_start", side_effect=AssertionError("a candidate run was started")):
            self.assertIn("over the length limit", self.talk("Go ahead with that there.", "history", code=1))

    def test_refresh_is_advised_only_where_it_can_work(self):
        self.repairs.append({"replacements": {}})
        self.talk(REQUEST, "tracker")
        state = current(self.root)
        self.assertTrue(needs_refresh({"run": state, "turn": {}}))
        for more in (dict(review_preset="bugs"), dict(attachment=dict(kind="screenshot", retained=False))):
            with self.subTest(more):
                run = dict(state, **more)
                self.assertFalse(needs_refresh({"run": run, "turn": {}}))
                self.assertIn("start a new chat", long_note(run))
                self.assertNotIn("efresh", long_note(run) + options_hint({"run": run, "turn": {}}, option_actions({"run": run, "turn": {}})))
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            show_change(project(self.configs["tracker"]), state)
        self.assertIn("Reply refresh", printed.getvalue())

    def test_refresh_right_after_an_answer_over_a_limit_asks_again(self):
        self.repairs.append({"replacements": {}})
        self.talk(REQUEST, "tracker")
        first = current(self.root)["id"]
        self.answer["findings"][1]["qualification"] = "Two sample rows."
        self.talk("refresh")
        self.assertNotEqual(current(self.root)["id"], first)
        self.assertEqual(current(self.root)["contract_validation"]["status"], "valid")

    def test_a_repaired_answer_can_be_implemented_as_published(self):
        self.repairs.append({"replacements": {"findings[2].qualification": "Two sample rows."}})
        self.talk(REQUEST, "tracker")
        state = current(self.root)
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        self.assertEqual(state["published"]["findings"][1]["qualification"], "Two sample rows.")
        self.talk("Implement option 1")
        candidate = current(self.root)
        self.assertEqual(candidate["status"], "ready", candidate.get("error"))
        chosen = candidate["trigger"]["prior_analysis"]["selected_item"]
        self.assertEqual((chosen["item_id"], chosen["digest"]), (items.item_at(state["published"], 1)["id"],
                                                                 state["published"]["digest"]))
        self.assertNotIn("acceptance", candidate)


if __name__ == "__main__":
    unittest.main()
