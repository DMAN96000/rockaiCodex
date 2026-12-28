"""One PNG screenshot with a read-only request: visual evidence for that one answer, never kept or replayed.

Models are scripted and the PNG is synthetic (tests/synthetic_png.py). A scripted model proves what RockFlow
hands to an adapter; it does not prove that a real model can see an image.
"""
import base64
import gc
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from rockflow import attachments
from rockflow import items as contract
from rockflow.conversation import Conversation
from rockflow.core import Settings, Stop, load, save
from rockflow.demo import REQUEST, create_demo
from rockflow.engine import Engine
from rockflow.git import GitRepo
from rockflow.items import CONTRACT
from rockflow import configure
from rockflow.troubleshooting import bundle
from rockflow.workspace import NEW_TITLE, TaskRunner, Workspace, task_status
from example.conversations.demo import setup
from example.dashboard import fixture
from example.conversations.scripted import DIRECT, JourneyModel, read
from test_workflow import Model

import screenshot_project
from synthetic_png import png

MARKER = "PRIVATE_FIXTURE_MARKER"
PNG = png(text=MARKER)
ASK = "What is visible in this screenshot?"


def answer(evidence=(attachments.CITATION,), item=None):
    """A contract reply about the screenshot, as a model that can see it would give."""
    return {
        "contract_version": CONTRACT, "summary": "The screenshot shows a function named settle().",
        "findings": [{"claim": "The screenshot shows settle() returning before it saves.", "basis": "observed",
                      "evidence": list(evidence), "qualification": "Seen in the screenshot only."}],
        "items": [item or {"title": "Discuss the early return", "description": "Decide whether the early return is meant.",
                           "intent": "discuss_or_clarify", "support": [1], "tradeoffs": [], "blockers": []}],
        "open_questions": [],
    }


CHANGE = {"title": "Validate before saving", "description": "Reject an empty username in save_username.",
          "intent": "implement_change", "support": [1], "tradeoffs": [], "blockers": [],
          "targets": [{"path": "records.py", "operation": "modify", "change": "Add the check."}],
          "verification": [{"expectation": "An empty username is refused.", "required": True}]}


class SeeingModel(Model):
    """An adapter that declares it accepts a PNG, and records what each call carried."""

    def __init__(self, override, capable=True):
        super().__init__(override)
        self.capable, self.seen = capable, []

    def capabilities(self):
        return {"png_attachments": True} if self.capable else {}

    def complete(self, role, system, context, attachments=()):
        self.seen.append((role, tuple(attachments), system))
        return super().complete(role, system, context)

    def carried(self, role="analysis"):
        return [images for seen, images, _ in self.seen if seen == role]


class EngineScreenshotTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.config = Settings.parse(load(create_demo(self.root, "rockflow.demo:DemoModel")), self.root)
        self.git = GitRepo(self.config.repo)

    def model(self, reply=None, **options):
        return SeeingModel(lambda role, context: (reply or (lambda context: answer()))(context)
                           if role == "analysis" else None, **options)

    def runs(self):
        folder = self.config.storage / "runs"
        return sorted(path.name for path in folder.iterdir()) if folder.is_dir() else []

    # ------------------------------------------------------------------ visual evidence
    def test_a_screenshot_question_is_answered_without_reading_the_repository(self):
        model = self.model()
        state = Engine(self.config, model).analyze(ASK, attachment=PNG)
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        self.assertEqual(model.carried(), [(PNG,)])  # One analysis call, with the exact bytes.
        self.assertEqual(state["inspected_files"], [])
        self.assertEqual(state["verification"], "screenshot_inspection")
        self.assertEqual(state["attachment"], {"type": "image/png", "retained": False})
        self.assertEqual(state["published"]["findings"][0]["evidence"], [attachments.CITATION])
        self.assertEqual(state["published"]["presentation"]["implementation_held"], True)
        self.assertEqual(state["published"]["presentation"]["screenshot"], True)
        [(_, _, system)] = [seen for seen in model.seen if seen[0] == "analysis"]
        self.assertTrue(system.endswith(attachments.INSTRUCTION))

    def test_only_the_analysis_calls_carry_the_screenshot_and_every_round_does(self):
        def reply(context):
            if not context["observations"]:
                return {"inspect": {"reads": [{"path": "records.py"}]}}
            if not context.get("response_error"):
                return {"summary": "Not the contract."}  # One correction round.
            return answer(evidence=("records.py", attachments.CITATION))

        model = self.model(reply)
        state = Engine(self.config, model).analyze("Does this screenshot match records.py?", attachment=PNG)
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        self.assertEqual(model.carried(), [(PNG,)] * 3)
        self.assertTrue(any(role != "analysis" for role, _, _ in model.seen))  # The guidance choice is a call too.
        self.assertEqual([images for role, images, _ in model.seen if role != "analysis" and images], [])
        self.assertEqual(state["inspected_files"], ["records.py"])
        self.assertEqual(state["verification"], "screenshot_and_source_inspection")

    def test_ordinary_analysis_keeps_its_evidence_requirements(self):
        # The same answers, without a screenshot: source must be inspected, and the screenshot cannot be cited.
        model = self.model()
        state = Engine(self.config, model).analyze(ASK)
        self.assertEqual(state["status"], "blocked")
        self.assertIn("Inspect relevant source before completing this role", state["error"])
        self.assertNotIn("attachment", state)
        self.assertEqual(set(model.carried()), {()})
        self.assertFalse(any(attachments.INSTRUCTION in system for _, _, system in model.seen))

        def cites_screenshot(context):
            if not context["observations"]:
                return {"inspect": {"reads": [{"path": "records.py"}]}}
            return answer(evidence=("records.py", attachments.CITATION))

        state = Engine(self.config, self.model(cites_screenshot)).analyze("Assess saves")
        self.assertEqual(state["status"], "blocked")
        self.assertIn("findings[1].evidence cites a path that was not inspected during this analysis: <screenshot>",
                      state["error"])
        self.assertNotIn("published", state)

    def test_a_screenshot_run_still_cannot_cite_a_file_it_did_not_inspect(self):
        state = Engine(self.config, self.model(lambda context: answer(evidence=("records.py",)))).analyze(
            ASK, attachment=PNG)
        self.assertEqual(state["status"], "blocked")
        self.assertIn("findings[1].evidence cites a path that was not inspected during this analysis: records.py",
                      state["error"])
        self.assertNotIn("published", state)

    def test_a_change_that_rests_on_the_screenshot_is_held_back(self):
        def reply(context):
            if not context["observations"]:
                return {"inspect": {"reads": [{"path": "records.py"}]}}
            return answer(item=CHANGE)

        state = Engine(self.config, self.model(reply)).analyze(ASK, attachment=PNG)
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        [item] = state["published"]["items"]
        self.assertEqual((item["validation_status"], item["reason_codes"]), ("suppressed", ["uncited_support"]))

    # ------------------------------------------------------------------ refusals
    def test_an_adapter_that_does_not_declare_screenshots_gets_none_and_nothing_is_recorded(self):
        for model in (self.model(capable=False), Model(lambda role, context: None)):
            with self.assertRaises(Stop) as caught:
                Engine(self.config, model).analyze(ASK, attachment=PNG)
            self.assertEqual((str(caught.exception), caught.exception.category), (attachments.UNSUPPORTED, "attachment"))
            self.assertEqual(model.calls, [])
        self.assertEqual(self.runs(), [])

    def test_an_invalid_attachment_is_refused_before_a_run_exists(self):
        model = self.model()
        for data, message in ((MARKER.encode(), attachments.NOT_PNG), (PNG[:-2], attachments.DAMAGED),
                              (png(size=attachments.MAX_BYTES + 1), attachments.TOO_LARGE),
                              (png(declared=(8000, 8000)), attachments.TOO_MANY_PIXELS)):
            with self.assertRaises(Stop) as caught:
                Engine(self.config, model).analyze(ASK, attachment=data)
            self.assertEqual(str(caught.exception), message)
        self.assertEqual((model.calls, self.runs()), ([], []))

    def test_a_screenshot_run_is_never_resumed_or_retried_without_its_image(self):
        asks = self.model(lambda context: {"contract_version": CONTRACT, "question": "Which panel do you mean?"})
        waiting = Engine(self.config, asks).analyze(ASK, attachment=PNG)
        self.assertEqual(waiting["status"], "needs_input")
        fails = self.model(lambda context: {"summary": "Never the contract."})
        blocked = Engine(self.config, fails).analyze(ASK, attachment=PNG)
        self.assertEqual(blocked["status"], "blocked")
        before = {key: (self.config.storage / "runs" / key / "run.json").read_bytes() for key in self.runs()}
        model = self.model()
        engine = Engine(self.config, model)
        for attempt in (lambda: engine.resume(waiting["id"], "The left one."), lambda: engine.retry(blocked["id"])):
            with self.assertRaises(Stop) as caught:
                attempt()
            self.assertEqual((str(caught.exception), caught.exception.category), (attachments.NOT_KEPT, "attachment"))
        self.assertEqual(model.calls, [])
        self.assertEqual({key: (self.config.storage / "runs" / key / "run.json").read_bytes() for key in self.runs()},
                         before)

    def test_a_screenshot_answer_starts_no_change(self):
        def reply(context):
            if not context["observations"]:
                return {"inspect": {"reads": [{"path": "records.py"}]}}
            return answer(evidence=("records.py",), item=CHANGE)  # Eligible by its evidence, held by its screenshot.

        analysis = Engine(self.config, self.model(reply)).analyze(ASK, attachment=PNG)
        self.assertEqual(analysis["published"]["items"][0]["validation_status"], "eligible")
        model = Model(lambda role, context: None)
        for extra in ({}, {"recommendation": 1}):
            with self.assertRaises(Stop) as caught:
                Engine(self.config, model).change(REQUEST, from_analysis=analysis["id"], **extra)
            self.assertEqual((str(caught.exception), caught.exception.category), (attachments.READ_ONLY, "unsupported"))
        self.assertEqual(model.calls, [])
        self.assertEqual(self.git.head("main"), analysis["base"])


TRACKER_CHANGE = dict(CHANGE, targets=[{"path": "tracker.py", "operation": "modify", "change": "Add the check."}])
GO = "Go ahead with that."
NEXT = "Explain finding 1 of that answer."


class ConversationScreenshotTests(unittest.TestCase):
    """Through Conversation.send, as the dashboard and the CLI reach the engine."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.configs = setup(self.root)
        self.session = self.root / "conversation"
        self.seen, self.capable, self.limit = [], True, attachments.MAX_BYTES
        self.script = lambda context: (answer(evidence=("tracker.py",), item=TRACKER_CHANGE) if context["observations"]
                                       else read("tracker.py"))
        self.routes = {GO: {"action": "followup", "target": "tracker", "recommendation": 1},
                       "Implement option 1": {"action": "followup", "target": "tracker", "recommendation": 1},
                       DIRECT: {"action": "change", "target": "tracker"}}
        actual = JourneyModel.complete

        def complete(model, role, system, context, attachments=()):
            self.seen.append((role, tuple(attachments), context))
            if role == "intake":
                return dict(self.routes.get(context["message"], {"action": "analysis"}))
            if role == "analysis":
                return self.script(context)
            return actual(model, role, system, context)

        for name, value in (("complete", complete),
                            ("capabilities", lambda model: {"png_attachments": True, "png_max_bytes": self.limit}
                             if self.capable else {})):
            patcher = patch.object(JourneyModel, name, value, create=True)
            patcher.start()
            self.addCleanup(patcher.stop)

    def send(self, message, **options):
        return Conversation(self.session).send(message, self.configs["tracker"], **options)[1]

    def refused(self, message, text, category="attachment", **options):
        calls, records = len(self.seen), self.records()
        with self.assertRaises(Stop) as caught:
            self.send(message, **options)
        self.assertEqual((str(caught.exception), caught.exception.category), (text, category))
        return len(self.seen) - calls, self.records() == records

    def records(self):
        """Every record under the conversation and the project's runs, as bytes."""
        return {str(path): path.read_bytes() for folder in (self.session, self.root / "tracker-runs")
                if folder.is_dir() for path in sorted(folder.rglob("*")) if path.is_file() and path.suffix != ".lock"}

    def turn(self):
        return load(self.session / load(self.session / "current.json")["turn"] / "run.json")

    def roles(self, start=0):
        # The routing call has no "action" in its context; the guidance choice inside an analysis does.
        return ["routing" if role == "intake" and "action" not in context else role
                for role, _, context in self.seen[start:]]

    # ------------------------------------------------------------------ the request itself
    def test_a_screenshot_request_is_a_read_only_analysis_and_only_a_marker_is_recorded(self):
        state = self.send(ASK, attachment=PNG)
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        self.assertNotIn("routing", self.roles())  # Routed as an analysis without asking.
        self.assertEqual([images for role, images, _ in self.seen if role == "analysis"], [(PNG,), (PNG,)])
        self.assertEqual([images for role, images, _ in self.seen if role != "analysis" and images], [])
        marker = {"type": "image/png", "retained": False}
        self.assertEqual((self.turn()["attachment"], state["attachment"]), (marker, marker))
        self.assertTrue(state["published"]["presentation"]["implementation_held"])
        for name, data in self.records().items():
            for secret in (PNG, PNG[:16], MARKER.encode()):
                self.assertNotIn(secret, data, name)

    def test_the_same_request_without_a_screenshot_is_unchanged(self):
        state = self.send(ASK)
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        self.assertIn("routing", self.roles())
        self.assertEqual({images for _, images, _ in self.seen}, {()})
        self.assertNotIn("attachment", self.turn())
        self.assertNotIn("attachment", state)
        self.assertEqual(state["published"]["presentation"], {"recommended": state["published"]["items"][0]["id"],
                                                              "implementation_held": False})
        self.assertEqual(state["verification"], "source_inspection")

    def test_a_screenshot_that_cannot_be_sent_stops_the_whole_message_before_anything_is_recorded(self):
        self.capable = False
        self.assertEqual(self.refused(ASK, attachments.UNSUPPORTED, attachment=PNG), (0, True))
        self.capable = True
        for data, text in ((MARKER.encode(), attachments.NOT_PNG), (PNG[:-1], attachments.DAMAGED),
                           (png(size=attachments.MAX_BYTES + 1), attachments.TOO_LARGE),
                           (png(declared=(8001, 8001)), attachments.TOO_MANY_PIXELS)):
            self.assertEqual(self.refused(ASK, text, attachment=data), (0, True))
        self.assertEqual(self.refused("Implement option 1", attachments.NO_SELECTION, attachment=PNG), (0, True))
        self.limit = len(PNG) - 1  # The connection states less than RockFlow accepts: named, and nothing is sent.
        self.assertEqual(self.refused(ASK, f"The attached PNG has {len(PNG):,} bytes, and this project's model connection takes at "
                                      f"most {len(PNG) - 1:,}. Nothing was sent. Attach a smaller one.", attachment=PNG), (0, True))
        self.assertFalse((self.session / "current.json").exists())  # No turn was started by any of them.

    def test_a_screenshot_is_only_for_a_new_request(self):
        self.script = lambda context: ({"contract_version": CONTRACT, "question": "Which module?"}
                                       if context["observations"] else read("tracker.py"))
        self.assertEqual(self.send("Where is the total computed?")["status"], "needs_input")
        self.assertEqual(self.refused("The tracker.", attachments.NEW_REQUEST_ONLY, attachment=PNG), (0, True))
        self.script = lambda context: answer()
        state = self.send(ASK, attachment=PNG, fresh=True)  # As --new does: a separate request.
        self.assertEqual(state["status"], "analyzed", state.get("error"))

    def test_a_pending_screenshot_request_is_not_continued_without_its_image(self):
        self.script = lambda context: {"contract_version": CONTRACT, "question": "Which panel do you mean?"}
        self.assertEqual(self.send(ASK, attachment=PNG)["status"], "needs_input")
        for message in ("The left one.", "continue"):
            self.assertEqual(self.refused(message, attachments.NOT_KEPT), (0, True))
        # It can never go on, so a message that brings a screenshot is the request sent again, not an answer to it.
        self.script = lambda context: {"summary": "Never the contract."}
        pending = self.turn()["id"]
        self.assertEqual(self.send(ASK, attachment=PNG)["status"], "blocked")
        self.assertNotEqual(self.turn()["id"], pending)
        self.assertEqual(self.refused("continue", attachments.NOT_KEPT), (0, True))
        self.script = lambda context: answer()
        self.assertEqual(self.send(ASK, attachment=PNG)["status"], "analyzed")

    # ------------------------------------------------------------------ afterwards
    def test_a_screenshot_answer_is_never_implemented_by_any_kind_of_selection(self):
        state = self.send(ASK, attachment=PNG)
        self.assertEqual(state["published"]["items"][0]["validation_status"], "eligible")
        start = len(self.seen)
        button = contract.binding(state["published"], 1, "button")
        # The button first: a button is only ever accepted for the answer just given.
        for message, options in (("Implement recommendation 1", {"selection": button}), ("Implement option 1", {})):
            with self.assertRaises(Stop) as caught:
                self.send(message, **options)
            self.assertEqual(str(caught.exception), attachments.READ_ONLY)
            self.assertEqual((self.turn()["status"], self.turn()["failure_category"]), ("handoff_stopped", "unsupported"))
        self.assertEqual(self.roles(start), [])  # Refused as typed or pressed: no model was asked.
        self.assertEqual(self.refused("refresh", attachments.NOT_KEPT), (0, True))

    def handed(self):
        """Stand in for Engine.change. Returns the list each change it was asked to start is added to."""
        started = []

        def change(engine, request, **options):
            started.append(dict(options, request=request))
            return {"status": "blocked", "id": options["key"]}

        patcher = patch.object(Engine, "change", change)
        patcher.start()
        self.addCleanup(patcher.stop)
        return started

    def test_a_message_after_a_screenshot_answer_starts_no_change_however_it_is_routed(self):
        self.send(ASK, attachment=PNG)
        started = self.handed()
        # "Go ahead with that." names no change of its own. Whatever routing makes of it, and of a change written
        # out in full in the same breath, nothing starts: only a separate request does.
        for message, route in ((GO, {"action": "followup", "target": "tracker", "recommendation": 1}),
                               (GO, {"action": "change", "target": "tracker"}),
                               (GO, {"action": "change", "target": "history"}),
                               (DIRECT, {"action": "change", "target": "tracker"})):
            self.routes[message] = route
            with self.assertRaises(Stop) as caught:
                self.send(message)
            self.assertEqual((str(caught.exception), caught.exception.category),
                             (attachments.SEPARATE_REQUEST, "unsupported"))
            self.assertEqual((self.turn()["status"], self.turn()["failure_category"], self.turn()["error"]),
                             ("handoff_stopped", "unsupported", attachments.SEPARATE_REQUEST))
        self.assertEqual(started, [])
        # The answer stays to read and ask about, and the turn that was refused is not left waiting.
        self.assertEqual(self.send(NEXT)["status"], "analyzed")

    def test_a_separate_request_after_a_screenshot_answer_stands_alone(self):
        self.send(ASK, attachment=PNG)
        started = self.handed()
        self.send(DIRECT, fresh=True)  # As --new does.
        [change] = started
        self.assertEqual((change["request"], change["from_analysis"]), (DIRECT, None))  # Verified against source alone.

    def test_a_vague_go_ahead_after_an_ordinary_answer_is_handed_over_as_before(self):
        state = self.send(ASK)
        started = self.handed()
        self.send(GO)
        [change] = started
        self.assertEqual((change["from_analysis"], change["recommendation"], change["selection"]["origin"]),
                         (state["id"], 1, "routed"))

    def saved_turn(self, status="dispatched", **fields):
        """A change turn that follows a screenshot answer and was saved before RockFlow refused such a message,
        left waiting in the given state. Returns its record's path."""
        from rockflow import conversation
        with patch.object(conversation.screenshots, "attached", lambda state: False):
            self.send(DIRECT)
        path = self.session / load(self.session / "current.json")["turn"] / "run.json"
        state = dict(load(path), status=status, **fields)
        if status == "select_project":
            state["proposed_action"] = state.pop("decision")
        save(path, state)
        return path

    def test_a_saved_change_after_a_screenshot_answer_is_refused_again_before_it_is_dispatched(self):
        # However the turn was left waiting, and whatever it would do next (hand over, retry, resume, finalize,
        # move to another project), it is checked again first: nothing is planned, retried, resumed or written.
        self.send(ASK, attachment=PNG)
        started = self.handed()
        for name in ("retry", "resume"):
            patcher = patch.object(Engine, name, lambda engine, *args, _name=name, **options: started.append(_name))
            patcher.start()
            self.addCleanup(patcher.stop)
        followup = {"action": "followup", "target": "tracker", "recommendation": 1}
        for status, fields, message, options in (
                ("dispatched", {}, "continue", {}),
                ("dispatched", {"decision": followup}, "continue", {}),
                ("dispatched", {"decision": {"action": "revise", "target": "tracker"}}, "continue", {}),
                ("blocked", {}, "continue", {}),
                ("interrupted", {}, "retry", {}),
                ("needs_input", {}, "Use the creation date.", {}),
                ("finalizing", {}, "continue", {}),
                ("select_project", {}, "continue", {"config": self.configs["history"]})):
            with self.subTest(status=status, fields=fields):
                path = self.saved_turn(status, **fields)
                del started[:]
                calls, runs = len(self.seen), sorted((self.root / "tracker-runs").rglob("*"))
                with self.assertRaises(Stop) as caught:
                    Conversation(self.session).send(message, options.get("config", self.configs["tracker"]))
                self.assertEqual((str(caught.exception), caught.exception.category),
                                 (attachments.SEPARATE_REQUEST, "unsupported"))
                saved = load(path)
                self.assertEqual((saved["status"], saved["failure_category"], saved["error"]),
                                 ("handoff_stopped", "unsupported", attachments.SEPARATE_REQUEST))
                self.assertNotIn("retry_of", saved)  # Refused before the turn was touched.
                self.assertEqual((started, len(self.seen) - calls), ([], 0))
                self.assertEqual(sorted((self.root / "tracker-runs").rglob("*")), runs)
        self.assertIn("start a new chat", attachments.SEPARATE_REQUEST)
        self.assertIn("start a new chat", attachments.READ_ONLY)
        self.assertEqual(self.send(NEXT)["status"], "analyzed")  # The answer is still there to ask about.

    def test_a_saved_change_is_refused_by_the_recorded_marker_whatever_the_settings_are_now(self):
        # The project's settings changed after the screenshot answer, so its record no longer matches them. What
        # the record says about the screenshot still decides: the saved change is refused and its turn ends.
        from rockflow.conversation import project
        self.send(ASK, attachment=PNG)
        started = self.handed()
        path = self.saved_turn()
        del started[:]  # What saving that turn handed over, before RockFlow refused such a message.
        source = load(path)["source"]
        answer = project(Path(source["config"])).status_path(source["id"])
        save(answer, dict(load(answer), policy="settings-since-changed", recovery_policy="settings-since-changed"))
        with self.assertRaises(Stop) as caught:
            self.send("continue")
        self.assertEqual((str(caught.exception), caught.exception.category),
                         (attachments.SEPARATE_REQUEST, "unsupported"))
        self.assertEqual((load(path)["status"], started), ("handoff_stopped", []))

    def test_a_saved_change_after_an_ordinary_answer_is_continued_as_before(self):
        state = self.send(ASK)
        started = self.handed()
        self.send(DIRECT)
        self.send("continue")
        self.assertEqual([change["from_analysis"] for change in started], [state["id"]] * 2)

    def test_a_text_only_held_answer_still_accepts_a_later_selection(self):
        state = self.send("Analysis only. " + ASK)
        self.assertEqual(state["published"]["presentation"], {"recommended": state["published"]["items"][0]["id"],
                                                              "implementation_held": True})
        handed = {}

        def change(engine, request, **options):
            handed.update(options)
            return {"status": "blocked", "id": options["key"]}

        with patch.object(Engine, "change", change):
            self.send("Implement option 1")
        self.assertEqual((handed["from_analysis"], handed["selection"]["display_number"]), (state["id"], 1))

    def test_a_later_question_carries_no_image_and_is_told_the_screenshot_is_gone(self):
        first = self.send(ASK, attachment=PNG)
        start = len(self.seen)
        state = self.send(NEXT)
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        self.assertEqual({images for _, images, _ in self.seen[start:]}, {()})
        [block] = [context["follow_up"]["analyses"][0] for role, _, context in self.seen[start:]
                   if role == "analysis"][:1]
        self.assertEqual((block["run_id"], block["screenshot"]), (first["id"], attachments.EARLIER))
        self.assertNotIn("attachment", state)
        # And in another conversation, an earlier answer without a screenshot says nothing of one.
        self.session = self.root / "another"
        plain, start = self.send(ASK), len(self.seen)
        self.assertEqual(self.send(NEXT)["status"], "analyzed")
        block = [context["follow_up"]["analyses"][0] for role, _, context in self.seen[start:] if role == "analysis"][-1]
        self.assertEqual((block["run_id"], "screenshot" in block, block["basis"]),
                         (plain["id"], False, "Source inspection only. No tests or commands ran."))

    def test_screenshot_findings_are_not_written_to_the_project_notes(self):
        from rockflow.memory import read_notes
        _, plain = Conversation(self.session).send(ASK, self.configs["tracker"])
        engine = Conversation(self.session).send(ASK, self.configs["tracker"], attachment=PNG, fresh=True)[0]
        hypotheses = read_notes(engine)["hypotheses"]
        self.assertEqual(len(hypotheses), 1)
        self.assertIn(plain["id"], hypotheses[0])


class WorkspaceScreenshotTests(unittest.TestCase):
    """As the dashboard sends it: the real subprocess adapter and the fictional runner, which proves transport only."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.ws = Workspace(fixture.create(self.root / "demo"))
        self.runner, self.log = screenshot_project.use_runner(self.ws, self.root)
        self.conversation = self.ws.create_conversation("reading-room")["id"]
        self.addCleanup(self.no_task_left_running)  # Registered last, so it runs before the folder is removed.

    def no_task_left_running(self):
        """A background task writes records under the test's folder, so a test waits for every one it starts.
        One still running here is joined, so removing the folder cannot race it, and the test fails."""
        running = [thread for thread in threading.enumerate() if thread.name == "rockflow-task"]
        for thread in running:
            thread.join(60)
        self.assertEqual(running, [], "a background task was still running when the test ended")

    def latest(self):
        return self.ws.view(self.conversation)["turns"][-1]

    def assert_nothing_kept(self):
        """No record, log or export holds the image, its marker, its staged name or the request directory."""
        secrets = (PNG, PNG[:16], MARKER.encode(), base64.b64encode(PNG), base64.b64encode(PNG)[:24],
                   b"rockflow-runner-", b"attachment-1")
        scanned = 0
        for path in sorted(self.root.rglob("*")):
            # All but the fictional runner's own script and its trace of what it was handed.
            if (path.is_file() and ".git" not in path.parts and path != self.runner
                    and not path.name.startswith(self.log.stem)):
                scanned += 1
                for secret in secrets:
                    self.assertNotIn(secret, path.read_bytes(), path)
        self.assertGreater(scanned, 20)
        for turn in self.ws.view(self.conversation)["turns"]:
            exported = bundle(turn["run"]) if turn.get("run") else ""
            for secret in secrets:
                self.assertNotIn(secret, (exported + repr(turn)).encode(), turn["id"])
        for call in screenshot_project.calls(self.log):  # And the private request directory of every call is gone.
            self.assertFalse(Path(call["request"]).parent.exists(), call["request"])

    def test_the_runner_reads_the_exact_bytes_and_nothing_of_the_image_is_kept(self):
        state = self.ws.send(self.conversation, ASK, attachment=PNG)
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        self.assertEqual((state["inspected_files"], state["verification"]), ([], "screenshot_inspection"))
        calls = screenshot_project.calls(self.log)
        analysis = [call for call in calls if call["role"] == "analysis"]
        self.assertEqual(len(analysis), 1)  # Answered from the image: no round was spent reading a file.
        [described], [read] = analysis[0]["attachments"], analysis[0]["attachment_files"]
        folder = Path(analysis[0]["request"]).parent
        self.assertEqual(described, {"path": str(folder / "attachment-1.png"), "mime_type": "image/png"})
        self.assertEqual((base64.b64decode(read["base64"]), read["name"], read["mode"]), (PNG, "attachment-1.png", 0o600))
        self.assertEqual([call["attachments"] for call in calls if call["role"] != "analysis"],
                         [[]] * (len(calls) - 1))
        self.assertEqual(self.latest()["turn"]["attachment"], {"type": "image/png", "retained": False})
        self.assert_nothing_kept()

    def test_a_request_without_a_screenshot_is_sent_and_answered_as_before(self):
        state = self.ws.send(self.conversation, "How is the catalogue kept?")
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        self.assertEqual((state["inspected_files"], state["verification"]),
                         ([screenshot_project.SOURCE], "source_inspection"))
        calls = screenshot_project.calls(self.log)
        self.assertEqual({str(call["attachments"]) for call in calls}, {"[]"})
        self.assertNotIn("attachment_files", calls[-1])
        self.assertNotIn("attachment", self.latest()["turn"])

    def test_nothing_is_kept_when_the_call_fails_and_the_request_is_not_continued(self):
        screenshot_project.script(self.runner, self.log, "process_failure", exit=1, stderr=MARKER)
        state = self.ws.send(self.conversation, ASK, attachment=PNG)
        self.assertEqual(state["status"], "blocked")
        [failed] = [call for call in screenshot_project.calls(self.log) if call["role"] == "analysis"]
        self.assertEqual(base64.b64decode(failed["attachment_files"][0]["base64"]), PNG)  # It was sent, then it failed.
        self.assert_nothing_kept()
        status = self.latest()["status"]
        self.assertEqual((status["key"], status["continuable"], status["screenshot_gone"]), ("stopped", False, True))
        self.assertIn("Send the request again with the screenshot attached.", status["detail"])
        calls = len(screenshot_project.calls(self.log))
        with self.assertRaises(Stop) as caught:
            self.ws.send(self.conversation, "continue")
        self.assertEqual(str(caught.exception), attachments.NOT_KEPT)
        self.assertEqual(len(screenshot_project.calls(self.log)), calls)
        # Sent again with its screenshot, it is a new request and is answered.
        screenshot_project.script(self.runner, self.log)
        self.assertEqual(self.ws.send(self.conversation, ASK, attachment=PNG)["status"], "analyzed")
        self.assert_nothing_kept()

    def test_nothing_is_kept_when_the_call_times_out(self):
        self.runner, self.log = screenshot_project.use_runner(self.ws, self.root, mode="timeout", timeout=1)
        state = self.ws.send(self.conversation, ASK, attachment=PNG)
        self.assertEqual((state["status"], state["failure_category"]), ("blocked", "local_deadline"))
        timed_out = [call for call in screenshot_project.calls(self.log) if call["role"] == "analysis"]
        self.assertEqual(len(timed_out), 1)  # Its own deadline is not tried again.
        for call in timed_out:  # The try staged the image for the runner, and its directory is gone.
            self.assertEqual(base64.b64decode(call["attachment_files"][0]["base64"]), PNG)
        self.assertEqual(list(Path(tempfile.gettempdir()).glob("rockflow-runner-*/attachment-*.png")), [])
        self.assert_nothing_kept()
        status = self.latest()["status"]
        self.assertEqual((status["key"], status["continuable"], status["screenshot_gone"]), ("stopped", False, True))

    def test_the_background_runner_lets_go_of_the_screenshot_when_its_task_ends(self):
        for mode in ("scripted", "process_failure"):
            screenshot_project.script(self.runner, self.log, mode, exit=1)
            data = bytes(bytearray(PNG))  # An object of this test's own, so every reference to it can be counted.
            before = sys.getrefcount(data)
            runner = TaskRunner()
            runner.start(self.ws, self.ws.create_conversation("reading-room")["id"], ASK, attachment=data)
            self.assertTrue(runner.wait(60))
            gc.collect()
            self.assertEqual(sys.getrefcount(data), before, mode)

    def test_a_temporary_image_path_the_model_repeats_never_reaches_a_record(self):
        # The runner is handed the staged file's path, so a model can repeat it: as evidence, which RockFlow refuses
        # and reports, or in what it writes, which RockFlow saves. Neither may carry the path into a record.
        cited = screenshot_project.answer(["{staged}"], screenshot_project.SEEN)
        screenshot_project.script(self.runner, self.log, replies=dict(
            screenshot_project.REPLIES, **{"analysis+attachment": cited}))
        state = self.ws.send(self.conversation, ASK, attachment=PNG)
        self.assertEqual((state["status"], state["failure_category"]), ("blocked", "invalid_response"))
        self.assertIn(attachments.PATH_REMOVED, state["error"])  # The refusal names what was cited, without the path.
        self.assertIn(attachments.PATH_REMOVED, self.latest()["status"]["detail"])
        self.assert_nothing_kept()
        # Named from inside the request directory, where the runner works: no directory in it, and still not kept.
        for relative in ("./attachment-1.png", "attachment-1.png"):
            screenshot_project.script(self.runner, self.log, replies=dict(
                screenshot_project.REPLIES,
                **{"analysis+attachment": screenshot_project.answer([relative], screenshot_project.SEEN)}))
            state = self.ws.send(self.conversation, ASK, attachment=PNG)
            self.assertEqual((state["status"], state["failure_category"]), ("blocked", "invalid_response"), relative)
            self.assertIn(attachments.PATH_REMOVED, state["error"])
            self.assert_nothing_kept()
        written = screenshot_project.answer([attachments.CITATION], "The image at {staged} shows settle().")
        screenshot_project.script(self.runner, self.log, replies=dict(
            screenshot_project.REPLIES, **{"analysis+attachment": written}))
        state = self.ws.send(self.conversation, ASK, attachment=PNG)
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        self.assertEqual(state["analysis"]["summary"], f"The image at {attachments.PATH_REMOVED} shows settle().")
        self.assert_nothing_kept()

    def test_a_question_asked_of_a_screenshot_request_is_shown_with_what_to_do(self):
        screenshot_project.script(self.runner, self.log, replies=dict(
            screenshot_project.REPLIES, **{"analysis+attachment": {"contract_version": CONTRACT,
                                                                   "question": "Which panel do you mean?"}}))
        self.assertEqual(self.ws.send(self.conversation, ASK, attachment=PNG)["status"], "needs_input")
        status = self.latest()["status"]
        self.assertEqual((status["key"], status["continuable"], status["screenshot_gone"]), ("stopped", False, True))
        self.assertEqual(status["detail"], "RockFlow asked: Which panel do you mean? " + attachments.NOT_KEPT)
        # A request without a screenshot keeps its question to answer.
        screenshot_project.script(self.runner, self.log, replies=dict(
            screenshot_project.REPLIES, analysis=[screenshot_project.REPLIES["analysis"][0],
                                                  {"contract_version": CONTRACT, "question": "Which module?"}]))
        other = self.ws.create_conversation("reading-room")["id"]
        self.ws.send(other, "How is the catalogue kept?")
        plain = self.ws.view(other)["turns"][-1]["status"]
        self.assertEqual((plain["key"], "screenshot_gone" in plain), ("needs_answer", False))

    def test_a_screenshot_that_cannot_be_sent_starts_nothing_and_renames_nothing(self):
        other = self.ws.create_conversation("pantry-planner")["id"]  # Its connection is not set up for screenshots.
        for conversation, data, text in ((self.conversation, MARKER.encode(), attachments.NOT_PNG),
                                         (self.conversation, png(declared=(9000, 10)), attachments.TOO_MANY_PIXELS),
                                         (other, PNG, attachments.UNSUPPORTED),
                                         (self.conversation, PNG, attachments.NO_SELECTION)):
            message = "Implement option 1" if text == attachments.NO_SELECTION else ASK
            with self.assertRaises(Stop) as caught:
                self.ws.send(conversation, message, attachment=data)
            self.assertEqual(str(caught.exception), text)
            found = self.ws.conversation(conversation)
            self.assertEqual((found["title"], self.ws.view(conversation)["turns"]), (NEW_TITLE, []))
        self.assertEqual(screenshot_project.calls(self.log), [])

    def test_the_background_runner_passes_the_screenshot_and_its_job_holds_no_bytes(self):
        runner = TaskRunner()
        job = runner.start(self.ws, self.conversation, ASK, attachment=PNG)
        self.assertTrue(runner.wait(60))
        self.assertEqual(runner.errors, {})
        self.assertIs(job["screenshot"], True)
        self.assertEqual([value for value in job.values() if isinstance(value, (bytes, bytearray))], [])
        self.assertEqual(self.latest()["status"]["key"], "answered")
        [analysis] = [call for call in screenshot_project.calls(self.log) if call["role"] == "analysis"]
        self.assertEqual(base64.b64decode(analysis["attachment_files"][0]["base64"]), PNG)
        plain = TaskRunner()
        self.assertNotIn("screenshot", plain.start(self.ws, self.conversation, "Explain finding 1."))
        self.assertTrue(plain.wait(60))  # It writes under this test's folder until it is done.

    def test_only_a_connection_set_up_for_screenshots_is_reported_as_accepting_them(self):
        self.assertIs(configure.accepts_screenshot(self.ws, "reading-room"), True)
        self.assertIs(configure.accepts_screenshot(self.ws, "pantry-planner"), False)
        screenshot_project.use_runner(self.ws, self.root, capable=False)
        self.assertIs(configure.accepts_screenshot(self.ws, "reading-room"), False)
        self.assertIs(configure.accepts_screenshot(self.ws, "no-such-project"), False)

    def test_a_screenshot_answer_offers_nothing_to_implement(self):
        from rockflow.dashboard import view as V
        # An answer that also read the source, so its option would be an eligible change in an ordinary answer.
        screenshot_project.script(self.runner, self.log, replies=dict(
            screenshot_project.REPLIES, **{"analysis+attachment": screenshot_project.REPLIES["analysis"]}))
        self.ws.send(self.conversation, ASK, attachment=PNG)
        shown = self.latest()
        item = shown["run"]["published"]["items"][0]
        self.assertEqual((item["effective_action"], item["validation_status"]), (contract.IMPLEMENT, "eligible"))
        self.assertEqual(shown["run"]["verification"], "screenshot_and_source_inspection")
        items = V.option_actions(shown)
        self.assertEqual([entry["button"] for entry in items], [None])
        self.assertFalse(V.offers_change(shown))
        self.assertEqual(V.options_hint(shown, items), V.SCREENSHOT_HINT)
        self.assertEqual(V.sent_note(shown["turn"]), "Screenshot attached (not kept)")
        self.assertEqual(V.sent_note({"message": "plain"}), "")


if __name__ == "__main__":
    unittest.main()
