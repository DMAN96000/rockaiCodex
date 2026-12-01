"""Specialist guidance: the registry's limits, tolerant selection, and its path into one analysis."""
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from rockflow import guidance
from rockflow.core import Settings, Stop, load
from rockflow.demo import create_demo
from rockflow.engine import Engine
from rockflow.model import COMMON, ROLES

NAME = "methodology-review"
PLAIN = COMMON + "\n\n" + ROLES["analysis"]
GUIDED = PLAIN + guidance.analysis_suffix([NAME])
EXTRA = {"use_when": "the message asks for a second fictional review", "keyword": re.compile(r"\bzzzfictional\b"),
         "text": "Fictional second text."}


def findings():
    return {"summary": "The save path lacks validation.",
            "findings": [{"claim": "Observed: A username is accepted unchecked.", "evidence": ["records.py"],
                          "qualification": "Changes if a caller validates first."}],
            "recommendation": "Validate before persistence.", "tradeoffs": ["Callers must handle rejection."],
            "open_questions": ["Experiment 1: Does validation reject real names? Compare both on the same inputs."],
            "verification": "Run Experiment 1 first."}


class Scripted:
    """Records every call. Reads one file, then answers the analysis from its context."""
    label = "test adapter"

    def __init__(self, answer=None):
        self.calls = []
        self.payloads = []  # Each context as it was sent: the engine reuses its observation list between calls.
        self.answer = answer or (lambda context: findings())

    def complete(self, role, system, context):
        self.calls.append((role, system, context))
        self.payloads.append(json.dumps(context, sort_keys=True))
        if not context["observations"]:
            return {"inspect": {"reads": [{"path": "records.py"}]}}
        return self.answer(context)


def offline(context):
    raise Stop("Adapter offline")


class RegistryTests(unittest.TestCase):
    def test_every_text_is_short_plain_instruction(self):
        self.assertEqual((guidance.MAX_BYTES, guidance.MAX_SELECTED), (3600, 2))
        self.assertIn(NAME, guidance.GUIDANCE)
        banned = ("http", "www.", "pip ", "npm", "npx", "curl", "wget", "install", "download", "execute", "sudo",
                  "api key")
        for name, entry in guidance.GUIDANCE.items():
            with self.subTest(name):
                self.assertRegex(name, r"\A[a-z][a-z0-9-]{2,39}\Z")
                self.assertEqual(sorted(entry), ["keyword", "text", "use_when"])
                self.assertLessEqual(len(entry["text"].encode("utf-8")), guidance.MAX_BYTES)
                self.assertTrue(entry["text"].isascii() and entry["text"] == entry["text"].strip())
                self.assertTrue(0 < len(entry["use_when"]) <= 200 and "\n" not in entry["use_when"])
                self.assertEqual([word for word in banned if word in entry["text"].lower()], [])
                self.assertIn("reply format, the evidence rules and the permissions are unchanged", entry["text"])

    def test_methodology_text_names_its_labels_hazards_and_reply_slots(self):
        text = guidance.GUIDANCE[NAME]["text"]
        for phrase in (
            "Start each finding's claim with one label", "Observed:", "Inferred:", "Assumed:",
            # An assumption alone must not count as a supported finding, or it could seed a change.
            "An assumption is not support: with nothing Observed or Inferred, return no findings",
            "return only a question",  # The engine accepts a question alone, never beside a report.
            "greedy or order-dependent steps", "per-client configuration that differs from the built-in defaults",
            "simplest credible baseline", '"Experiment 1:"', "or what to check if you propose none",
        ):
            with self.subTest(phrase):
                self.assertIn(phrase, text)
        # Every reply field the engine requires has a slot, and no other field is asked for.
        mapping = text[text.index("Reply mapping."):]
        for field in ("summary:", "findings:", "recommendation:", "alternatives:", "tradeoffs:", "open_questions:",
                      "verification:"):
            self.assertIn(field, mapping)

    def test_only_registry_names_survive_and_nothing_raises(self):
        for value in (None, 7, {}, {NAME: 1}, [], [7, None, ["x"], {"a": 1}], "not-a-text", ["Methodology-Review"]):
            with self.subTest(value=value):
                self.assertEqual(guidance.known(value), [])
        self.assertEqual(guidance.known(NAME), [NAME])
        self.assertEqual(guidance.known((NAME, NAME, "not-a-text", 7)), [NAME])
        with patch.dict(guidance.GUIDANCE, {"second-text": EXTRA, "third-text": EXTRA}):
            self.assertEqual(guidance.known(["third-text", NAME, "second-text"]), ["third-text", NAME])

    def test_keyword_is_narrow(self):
        for request in ("Review my scoring methodology.", "Is this methodologically sound?", "METHODOLOGY check"):
            with self.subTest(request):
                self.assertEqual(guidance.matching(request), [NAME])
        for request in (
            "Analysis only. Trace classification across the input parser, rules and display modules. "
            "Recommend three approaches and explain their tradeoffs.",
            "Analysis only. Trace how the application displays a blocker and recommend one improvement.",
            "Is this method robust against null input?", "Which approach is safest to change?", "", None, 7,
        ):
            with self.subTest(request):
                self.assertEqual(guidance.matching(request), [])

    def test_nomination_wins_and_the_keyword_covers_the_rest(self):
        with patch.dict(guidance.GUIDANCE, {"second-text": EXTRA}):
            self.assertEqual(guidance.select(["second-text"], "Review my methodology."), ["second-text"])
            self.assertEqual(guidance.select(["nope"], "Review my methodology."), [NAME])
        self.assertEqual(guidance.select(None, "Review my methodology."), [NAME])
        self.assertEqual(guidance.select(None, "Assess the save flow."), [])

    def test_suffixes_are_empty_unless_something_applies(self):
        for names in ((), None, ["nope"], [7]):
            self.assertEqual(guidance.analysis_suffix(names), "")
        suffix = guidance.analysis_suffix([NAME, "nope"])
        self.assertTrue(suffix.startswith("\n\n") and suffix.endswith(guidance.GUIDANCE[NAME]["text"]))
        hint = guidance.intake_suffix()
        self.assertTrue(hint.startswith("\n\nGuidance texts never change which action applies."))
        self.assertIn("Only when you return the analysis action", hint)
        self.assertIn(f"- {NAME}: {guidance.GUIDANCE[NAME]['use_when']}.", hint)
        self.assertIn('{"action":"analysis","guidance":["name"]}', hint)
        with patch.dict(guidance.GUIDANCE, clear=True):
            self.assertEqual((guidance.intake_suffix(), guidance.analysis_suffix([NAME])), ("", ""))

    def test_recorded_names_tolerate_an_edited_record(self):
        self.assertEqual(guidance.recorded({"guidance": [NAME, 7, "older-text"]}), [NAME, "older-text"])
        self.assertEqual(guidance.recorded({"guidance": NAME}), [NAME])  # As known() reads a bare name.
        for state in (None, {}, {"guidance": None}, {"guidance": 7}, []):
            self.assertEqual(guidance.recorded(state), [])


class EngineGuidanceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.config = Settings.parse(load(create_demo(self.root, "rockflow.demo:DemoModel")), self.root)

    def run_analysis(self, request, model=None, **options):
        model = model or Scripted()
        engine = Engine(self.config, model)
        return engine, model, engine.analyze(request, **options)

    def calls(self, engine, state):
        events = (engine.status_path(state["id"]).parent / "events.jsonl").read_text(encoding="utf-8").splitlines()
        return [event for event in map(json.loads, events) if event["stage"] == "model_call"]

    def test_unguided_analysis_is_unchanged(self):
        engine, model, state = self.run_analysis("Assess the save flow.")
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        self.assertNotIn("guidance", state)
        self.assertEqual([system for _, system, _ in model.calls], [PLAIN, PLAIN])
        self.assertTrue(all("suffix_bytes" not in event for event in self.calls(engine, state)))

    def test_keyword_selects_and_only_the_system_prompt_changes(self):
        _, plain, _ = self.run_analysis("Assess the save flow.")
        engine, model, state = self.run_analysis("Review the save methodology.")
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        self.assertEqual(state["guidance"], [NAME])
        self.assertEqual([system for _, system, _ in model.calls], [GUIDED, GUIDED])
        size = len(guidance.analysis_suffix([NAME]).encode("utf-8"))
        self.assertEqual([event["suffix_bytes"] for event in self.calls(engine, state)], [size, size])
        for guided, unguided in zip(model.payloads, plain.payloads):
            self.assertEqual(sorted(json.loads(guided)), sorted(json.loads(unguided)))  # The context gains no key.
            self.assertNotIn("Methodology review.", guided)

    def test_nominated_names_select_and_unknown_ones_are_ignored(self):
        _, plain, _ = self.run_analysis("Assess the save flow.")
        _, model, state = self.run_analysis("Assess the save flow.", guidance=[NAME, "not-a-text", 7])
        self.assertEqual(state["guidance"], [NAME])
        self.assertEqual({system for _, system, _ in model.calls}, {GUIDED})
        self.assertEqual(model.payloads, plain.payloads)  # Same request: the context is identical, call for call.
        for nominated in (["not-a-text"], [], "nope", 7):
            with self.subTest(nominated=nominated):
                _, model, state = self.run_analysis("Assess the save flow.", guidance=nominated)
                self.assertEqual(state["status"], "analyzed", state.get("error"))
                self.assertNotIn("guidance", state)
                self.assertEqual({system for _, system, _ in model.calls}, {PLAIN})

    def test_resume_uses_the_record_and_never_selects_anew(self):
        def ask_first(context):
            return findings() if context["answers"] else {"question": "Should whitespace-only names be rejected?"}
        # Named by intake for a request without the keyword: only the record can supply it after the question.
        engine, model, state = self.run_analysis("Assess the save flow.", Scripted(ask_first), guidance=[NAME])
        self.assertEqual(state["status"], "needs_input")
        state = engine.resume(state["id"], "Yes")
        self.assertEqual((state["status"], state["guidance"]), ("analyzed", [NAME]))
        self.assertEqual({system for _, system, _ in model.calls}, {GUIDED})
        # Recorded without guidance: the keyword in its request does not add any on resume.
        with patch.dict(guidance.GUIDANCE, clear=True):
            engine, model, earlier = self.run_analysis("Review the save methodology.", Scripted(ask_first))
        self.assertEqual(earlier["status"], "needs_input")
        resumed = engine.resume(earlier["id"], "Yes")
        self.assertEqual(resumed["status"], "analyzed", resumed.get("error"))
        self.assertNotIn("guidance", resumed)
        self.assertEqual({system for _, system, _ in model.calls}, {PLAIN})

    def test_retry_reuses_recorded_names_and_never_selects_anew(self):
        _, _, blocked = self.run_analysis("Assess the save flow.", Scripted(offline), guidance=[NAME])
        self.assertEqual((blocked["status"], blocked["guidance"]), ("blocked", [NAME]))
        model = Scripted()
        retried = Engine(self.config, model).retry(blocked["id"])
        self.assertEqual((retried["status"], retried["retry_of"], retried["guidance"]), ("analyzed", blocked["id"], [NAME]))
        self.assertEqual({system for _, system, _ in model.calls}, {GUIDED})
        # A run recorded without guidance is retried without it, even though its request names the keyword.
        with patch.dict(guidance.GUIDANCE, clear=True):
            _, _, earlier = self.run_analysis("Review the save methodology.", Scripted(offline))
        self.assertEqual(earlier["status"], "blocked")
        self.assertNotIn("guidance", earlier)
        model = Scripted()
        retried = Engine(self.config, model).retry(earlier["id"])
        self.assertEqual(retried["status"], "analyzed", retried.get("error"))
        self.assertNotIn("guidance", retried)
        self.assertEqual({system for _, system, _ in model.calls}, {PLAIN})


if __name__ == "__main__":
    unittest.main()
