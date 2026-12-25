"""Precise field diagnostics and the one field-only repair of an analysis report (fictional projects only).

A report that breaks only the text rule of finding qualifications gets one call that asks for those fields alone. The
replacements are merged into the reply as returned and the whole is validated again before anything is published.
Anything else, or a repair that does not give a valid report, publishes nothing and leaves nothing to select.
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
from rockflow.__main__ import main
from rockflow.conversation import project
from rockflow.core import Settings, Stop, TemporaryFailure, load
from rockflow.dashboard.view import option_actions
from rockflow.demo import create_demo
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
SHORT = "Read in save_entry() only; callers were not traced."


def two_findings(qualification):
    """A report that meets the contract except, possibly, for finding 2's qualification."""
    first = finding()
    second = dict(finding(claim="save_entry() writes before it validates."), qualification=qualification)
    return report(change(support=[1, 2]), discuss(), findings=[first, second])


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
        for words in (f"claim is nonempty text of at most {items.CLAIM_CHARS} characters",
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
            if isinstance(answer, Exception):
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

    def analyze(self, *replies, repairs=(), budgets=None):
        raw = dict(self.raw, budgets=budgets) if budgets else self.raw
        script = Scripted(*replies, repairs=repairs)
        engine = Engine(Settings.parse(raw, self.root), script.model)
        with patch.object(Engine, "pause"):
            state = engine.analyze("Assess the save flow.")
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
        for qualification, cause in ((LONG, "it has 2424 characters, 424 over the limit"), ("", "it is empty")):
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
                                 "2424 characters, 424 over the limit"}],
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
            "not an object of replacements": ({"findings[2].qualification": SHORT}, "The field repair is missing replacements"),
            "a whole new report": (two_findings(SHORT), "The field repair is missing replacements"),
            "an inspection": ({"inspect": {"reads": [{"path": "records.py"}]}}, "The field repair is missing replacements"),
            "another field as well": ({"replacements": {"findings[2].qualification": SHORT, "findings[1].claim": "Other."}},
                                      "The field repair's replacements has unknown field(s) findings[1].claim"),
            "a field left out": ({"replacements": {}}, "The field repair's replacements is missing findings[2].qualification"),
            "still over the limit": ({"replacements": {"findings[2].qualification": LONG}},
                                     "findings[2].qualification must be nonempty text of at most 2000 characters; it "
                                     "has 2424 characters, 424 over the limit"),
            "not text": ({"replacements": {"findings[2].qualification": 7}},
                         "findings[2].qualification must be nonempty text of at most 2000 characters; it is a JSON "
                         "number, not text"),
        }
        for name, (answer, words) in cases.items():
            with self.subTest(repair=name):
                engine, script, state = self.analyze(two_findings(LONG), repairs=[answer])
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
        engine, script, state = self.analyze(report(change(support=[True])), two_findings(LONG))
        self.assertEqual(state["status"], "blocked")
        self.assertEqual(script.repair_calls(), [])
        self.assertEqual(len(script.calls), 3)
        self.assertIn("findings[2].qualification must be nonempty text of at most 2000 characters; it has 2424 "
                      "characters, 424 over the limit", state["error"])
        self.assert_nothing_selectable(engine, state)

    # ------------------------------------------------------------------ (e) budgets
    def test_no_repair_is_made_without_a_model_call_or_correction_left(self):
        rule = "findings[2].qualification must be nonempty text of at most 2000 characters; it has 2424 characters"
        for name, budgets, category in (("role", {"calls_per_role": 2}, "budget"), ("run", {"calls_per_run": 2}, "budget"),
                                        ("corrections", {"invalid_responses": 1}, "invalid_response")):
            with self.subTest(budget=name):
                engine, script, state = self.analyze(two_findings(LONG), budgets=budgets)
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

    def test_a_shortened_field_that_is_still_too_long_publishes_nothing(self):
        long, short = self.too_long()
        engine, script, state = self.analyze(long, repairs=[{"replacements": dict(short, summary="S" * 4001)}])
        self.assertEqual((state["status"], state["field_repair"]["outcome"]), ("blocked", "failed"))
        self.assert_nothing_selectable(engine, state)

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
        self.repairs.append({"replacements": {"findings[2].qualification": LONG}})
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
