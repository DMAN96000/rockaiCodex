"""What a model connection can carry, what counts as an answer, who shares its limits and what a test of it shows."""
import base64
import json
from pathlib import Path
import shutil
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import zlib

from rockflow import attachments, capacity, configure
from rockflow.core import Settings, Stop, TemporaryFailure, load, save
from rockflow.engine import Engine
from rockflow.git import GitRepo
from rockflow.model import finish_reason, adapter_capabilities, bind_model, limit_source, load_model, png_limit, probe_image, probe_model
from rockflow.workspace import Workspace

from synthetic_png import png

ADAPTER = "rockflow.subprocess_adapter:SubprocessModel"
BIRCH = {"name": "Birch", "api_type": "messages", "deployment": "birch-std-r4"}


class Runner(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.config, self.log = self.root / "runner.json", self.root / "calls.jsonl"
        self.runner = self.root / "runner.py"
        shutil.copyfile(Path(__file__).parent / "fixtures/fake_runner.py", self.runner)
        self.options = {"interpreter": sys.executable, "runner": str(self.runner), "config_path": str(self.config),
                        "models": {"plan": "birch-plan", "implement": "birch-build", "review": "birch-review", "weekly": "birch-plan"}}

    def model(self, mode="ok", runner=None, **options):
        self.config.write_text(json.dumps({"mode": mode, "record": str(self.root / "last.json"), "log": str(self.log), **(runner or {})}))
        return load_model(ADAPTER, {**self.options, **options})

    def calls(self):
        return len(self.log.read_text().splitlines()) if self.log.exists() else 0


class RequestSize(Runner):
    def test_a_screenshot_counts_as_it_is_sent_and_an_oversized_request_never_starts_the_runner(self):
        image = png(size=30000)  # 40,000 characters as base64.
        model = self.model(png_attachments=True, max_sent_bytes=40000)
        with self.assertRaises(Stop) as caught:
            model.complete("analysis", "instructions", {}, attachments=(image,))
        self.assertEqual((caught.exception.category, self.calls()), ("request_size", 0))
        self.assertNotIsInstance(caught.exception, TemporaryFailure)
        for words in ("40,000", "at most 40,000 bytes", "Nothing was sent", "smaller"):
            self.assertIn(words, str(caught.exception))
        self.assertGreater(model.last_call["sent_bytes"], len(base64.b64encode(image)))
        model = self.model(png_attachments=True, max_sent_bytes=42000)
        model.complete("analysis", "instructions", {}, attachments=(image,))
        self.assertEqual((model.last_call["category"], self.calls()), ("ok", 1))

    def test_the_text_counts_as_it_is_written_inside_the_request(self):
        context = {"text": '"' * 10000}  # Escaped once in the context file, and again inside the request.
        with self.assertRaisesRegex(Stop, "Split the task"):
            self.model(max_sent_bytes=30000).complete("plan", "instructions", context)
        self.model(max_sent_bytes=60000).complete("plan", "instructions", context)
        self.assertEqual(self.calls(), 1)

    def test_no_limit_is_assumed_when_none_was_stated(self):
        model = self.model(png_attachments=True)
        self.assertNotIn("max_sent_bytes", adapter_capabilities(model))
        self.assertEqual(png_limit(model), attachments.MAX_BYTES)
        model.complete("analysis", "instructions", {}, attachments=(png(size=2000000),))
        self.assertEqual(model.last_call["category"], "ok")

    def test_a_screenshot_that_can_never_fit_is_refused_when_it_is_attached(self):
        self.assertEqual(png_limit(self.model(png_attachments=True, max_sent_bytes=40000)), 30000)
        self.assertEqual(png_limit(self.model(png_attachments=True, max_sent_bytes=40000, png_max_bytes=9000)), 9000)

    def test_a_provider_that_finds_a_request_too_large_ends_it_with_a_clear_reason(self):
        for fields in ({"status_code": 413}, {"error": {"type": "request_too_large", "message": "private provider words"}}):
            for exit_code in (0, 1):
                with self.subTest(fields=fields, exit=exit_code):
                    model = self.model("provider_meta", {"exit": exit_code, "fields": dict(fields, success=False, provider_model="private-name")},
                                       png_attachments=True)
                    with self.assertRaises(Stop) as caught:
                        model.complete("analysis", "instructions", {}, attachments=(png(),))
                    self.assertEqual(caught.exception.category, "request_size")
                    self.assertNotIsInstance(caught.exception, TemporaryFailure)
                    self.assertIn("too large", str(caught.exception))
                    self.assertIn("smaller screenshot", str(caught.exception))
                    self.assertNotIn("private", str(caught.exception) + json.dumps(model.last_call))


class EngineSize(Runner):
    """The same through an analysis of a small project."""

    def analyze(self, model, image=None, line="line {} " + "x" * 60, decisions=()):
        app = self.root / "app"
        app.mkdir()
        repo = GitRepo(app)
        repo.init("main")
        repo.git("config", "user.name", "Fictional")
        repo.git("config", "user.email", "fictional@example.invalid")
        (app / "words.txt").write_text("".join(line.format(number) + "\n" for number in range(4000)))
        repo.git("add", ".")
        repo.git("commit", "-qm", "Words")
        raw = dict(repo="app", storage="app.runs", base="main", write=["*"], checks=[], adapter=ADAPTER, model_options=self.options)
        engine = Engine(Settings.parse(raw, self.root), model)
        engine.decisions = list(decisions)
        return engine.analyze("What does this show?", attachment=image)

    def test_remembered_decisions_shrink_to_what_the_connection_takes(self):
        model = self.model("scripted", {"replies": {"analysis": [{"inspect": {"reads": [{"path": "words.txt"}]}},
                                                                 {"question": "Which part do you mean?"}]}}, max_sent_bytes=70000)
        state = self.analyze(model, decisions=[f"Decision {number} " + "y" * 900 for number in range(70)])
        self.assertEqual(state["status"], "needs_input", state.get("error"))
        self.assertIn("project_decisions", json.loads((self.root / "last.json").read_text())["context"]["context"])

    def test_a_screenshot_is_blamed_only_when_it_is_what_does_not_fit(self):
        for limit, blamed in ((900000000, False), (45000, True)):
            shutil.rmtree(self.root / "app", ignore_errors=True)
            model = self.model(png_attachments=True, max_sent_bytes=limit)
            with patch("rockflow.engine.CONTEXT_BYTES_UNSTATED", 300 if not blamed else 340000):
                state = self.analyze(model, png(size=30000))
            self.assertIn("exceeded the source context limit", state["error"])
            self.assertEqual("attached screenshot" in state["error"], blamed)

    def test_a_request_that_is_too_large_is_never_sent_again(self):
        counted = self.model("provider_meta", {"fields": {"success": False, "status_code": 413}}, png_attachments=True)
        state = self.analyze(counted, png())
        # The first only asks which guidance fits, and an analysis goes on without it.
        self.assertEqual((state["status"], [json.loads(line)["role"] for line in self.log.read_text().splitlines()]), ("blocked", ["intake", "analysis"]))
        self.assertIn("too large", state["error"])

    def test_inspected_source_makes_room_for_the_screenshot(self):
        """Pages of source are left out before the request would grow over the limit, as for a context window."""
        pages = [{"inspect": {"reads": [{"path": "words.txt", "start": 1 + 240 * number, "lines": 240}]}} for number in range(6)]
        final = {"question": "Which part do you mean?"}
        image = png(size=30000)
        model = self.model("scripted", {"replies": {"analysis": [*pages, final]}}, png_attachments=True, max_sent_bytes=100000)
        state = self.analyze(model, image)
        self.assertNotEqual(state.get("failure_category"), "request_size", state.get("error"))
        self.assertGreater(self.calls(), 2)

    def test_source_full_of_quotes_is_measured_as_it_is_sent(self):
        """Every quote is written with a backslash in the context, and with three in the request."""
        pages = [{"inspect": {"reads": [{"path": "words.txt", "start": 1 + 240 * number, "lines": 240}]}} for number in range(6)]
        model = self.model("scripted", {"replies": {"analysis": [*pages, {"question": "Which part do you mean?"}]}}, max_sent_bytes=100000)
        state = self.analyze(model, line='"{}": "' + '","' * 14 + '"')
        self.assertNotEqual(state.get("failure_category"), "request_size", state.get("error"))
        self.assertGreater(self.calls(), 3)

    def test_an_adapter_with_odd_declarations_works_as_before_without_a_limit(self):
        for declared in ({"streaming": True}, None):
            with self.subTest(declared):
                shutil.rmtree(self.root / "app", ignore_errors=True)
                model = self.model("scripted", {"replies": {"analysis": [{"inspect": {"reads": [{"path": "words.txt"}]}}, {"question": "Which part do you mean?"}]}})
                with patch.object(type(model), "capabilities", lambda self: declared):
                    state = self.analyze(model)
                self.assertEqual(state["status"], "needs_input", state.get("error"))

    def test_what_an_adapter_says_of_its_pace_never_breaks_a_run(self):
        def broken(self, role):
            raise KeyError("PRIVATE")

        for answer in (broken, lambda self, role: None, lambda self, role: ("a", "b")):
            shutil.rmtree(self.root / "app", ignore_errors=True)
            model = self.model("scripted", {"replies": {"analysis": [{"inspect": {"reads": [{"path": "words.txt"}]}}, {"question": "Which part do you mean?"}]}})
            with patch.object(type(model), "limit_source", answer):
                state = self.analyze(model)
                self.assertEqual(state["status"], "needs_input", state.get("error"))


class AnErrorIsNoAnswer(Runner):
    def refused(self, fields, **runner):
        model = self.model("provider_meta", {"fields": dict({"text": '{"partial": "PRIVATE PART"}'}, **fields), **runner})
        with self.assertRaises(Stop) as caught:
            model.complete("plan", "instructions", {})
        self.assertNotIn("PRIVATE", str(caught.exception) + json.dumps(model.last_call))
        self.assertNotEqual(model.last_call["category"], "ok")
        return caught.exception, model.last_call

    def test_valid_text_before_an_error_is_never_taken_as_the_reply(self):
        for fields in ({"error": {"message": "PRIVATE"}}, {"error": "PRIVATE"}, {"error": {"type": "stream_error"}}, {"error": ["PRIVATE"]},
                       {"finish_reason": "error"}, {"finish_reason": "cancelled"},
                       {"finish_reason": "FAILED"}, {"finish_reason": "incomplete"}):
            with self.subTest(fields):
                stopped, call = self.refused(fields)
                self.assertNotIsInstance(stopped, TemporaryFailure)
                self.assertTrue(call["ended_with_error"])
                self.assertIn("was not used", str(stopped))

    def test_a_temporary_error_in_the_middle_is_a_temporary_failure(self):
        for status in (500, 503, 529):
            stopped, call = self.refused({"status_code": status, "error": {"type": "overloaded_error"}})
            self.assertIsInstance(stopped, TemporaryFailure)
            self.assertEqual(call["category"], "provider_unavailable")

    def test_a_reply_the_filter_cut_is_not_whole(self):
        self.assertIn("content filter", str(self.refused({"finish_reason": "content_filter"})[0]))

    def test_a_finish_reason_is_known_however_it_is_spelled(self):
        for spelled, known in (("content-filter", "content_filter"), ("contentFilter", "content_filter"), (" Content Filter ", "content_filter"),
                               ("IMAGE_SAFETY", "image_safety"), ("FinishReason.SAFETY", "safety"), ("sdk.types.StopReason.end_turn", "end_turn"), ("guardrail_intervened", "guardrail_intervened"), ("REFUSAL", "refusal"),
                               ("maxTokens", "max_tokens"), ("END-TURN", "end_turn"), ("tool_use", "tool_use")):
            self.assertEqual(finish_reason(spelled), (known, None))
        for other in ("safety.unknown", "safe", "unfiltered", "somethingnew", "", "_"):
            self.assertIsNone(finish_reason(other)[0], other)

    def test_a_declined_reply_leaves_only_what_a_failure_leaves(self):
        for code in (0, 1):
            stopped, call = self.refused({"finish_reason": "refusal", "provider_model": "PRIVATE-name", "PRIVATE_field": 1}, exit=code)
            self.assertIn("declined", str(stopped))
            self.assertEqual((call["finish_reason"], call["exit_code"]), ("refusal", code))

    def test_a_whole_reply_from_a_runner_that_then_failed_names_its_exit_code(self):
        for fields in ({}, {"status_code": 503}, {"finish_reason": "stop"}):
            stopped, call = self.refused(fields, exit=7)
            self.assertIn("exit 7", str(stopped))
            self.assertEqual((call["category"], call["exit_code"]), ("process", 7))

    def test_an_empty_error_field_beside_a_whole_reply_is_none(self):
        for fields in ({"error": None}, {"status_code": 503}, {"error": ""}, {"error": {}}, {"error": {"code": None, "message": ""}}, {"error": False}, {"error": [None, {}]}, {"status_code": 200},
                       {"finish_reason": "stop"}, {"finish_reason": "somethingnew"}):
            with self.subTest(fields):
                model = self.model("provider_meta", {"fields": fields})
                self.assertEqual(json.loads(model.complete("plan", "instructions", {})), {"ok": True})


class SharedPace(Runner):
    def source(self, entry=None, role="plan", **options):
        model = self.model(**options)
        return limit_source(bind_model(model, {"mode": "manual", **entry}) if entry else model, role, ADAPTER, {**self.options, **options})

    def test_two_names_of_one_model_share_and_others_do_not(self):
        birch = self.source(BIRCH)
        self.assertEqual(self.source(dict(BIRCH, name="Birch again", api_type="responses", max_output_tokens=500)), birch)
        self.assertNotEqual(self.source(dict(BIRCH, deployment="birch-xl-r4")), birch)
        other = self.root / "other.json"
        other.write_text("{}")
        self.assertNotEqual(self.source(BIRCH, config_path=str(other)), birch)
        provider = self.root / "account.py"
        provider.write_text("def environment():\n    return {}\n")
        self.assertNotEqual(self.source(BIRCH, environment_provider=str(provider) + ":environment"), birch)

    def test_a_project_on_the_connections_own_models_shares_with_the_same_named_model(self):
        self.assertEqual(self.source(role="plan"), self.source(dict(BIRCH, deployment="birch-plan")))
        self.assertNotEqual(self.source(role="plan"), self.source(role="review"))

    def test_connections_the_owner_puts_in_one_group_share(self):
        other = self.root / "other.json"
        other.write_text("{}")
        one = self.source(BIRCH, limit_group="team")
        self.assertEqual(self.source(dict(BIRCH, deployment="birch-xl-r4"), limit_group="team", config_path=str(other)), one)
        self.assertNotEqual(self.source(BIRCH, limit_group="second team"), one)
        for wrong in ("", 3, "two\nlines"):
            with self.subTest(wrong), self.assertRaises(Stop):
                self.model(limit_group=wrong)

    def test_an_adapter_without_the_method_is_told_apart_by_its_options(self):
        class Plain:
            label = "plain"

        near, far = ({"endpoint": name} for name in ("near", "far"))
        self.assertEqual(limit_source(Plain(), "plan", "mine:Model", near), limit_source(Plain(), "review", "mine:Model", dict(near)))
        self.assertNotEqual(limit_source(Plain(), "plan", "mine:Model", near), limit_source(Plain(), "plan", "mine:Model", far))
        one, two = ({"endpoint": "near", "models": {"plan": name}} for name in ("oak", "birch"))
        self.assertNotEqual(limit_source(Plain(), "plan", "mine:Model", one), limit_source(Plain(), "plan", "mine:Model", two))
        self.assertEqual(limit_source(Plain(), "plan", "mine:Model", one, "elm"), limit_source(Plain(), "plan", "mine:Model", two, "elm"))
        near, far = (dict(options, runner="/approved/runner.py") for options in (near, far))
        self.assertNotEqual(limit_source(Plain(), "plan", "mine:Model", near), limit_source(Plain(), "plan", "mine:Model", far))
        self.assertEqual(limit_source(Plain(), "plan", "mine:Model", near), limit_source(Plain(), "plan", "mine:Model", dict(near, timeout=600)))

    def test_stating_what_a_connection_takes_strands_no_open_conversation(self):
        def policy(**more):
            raw = dict(repo="app", storage="app.runs", base="main", write=["*"], checks=[], adapter=ADAPTER, model_options={**self.options, **more})
            return Engine(Settings.parse(raw, self.root), None).policy

        self.assertEqual(policy(), policy(max_sent_bytes=5000000, limit_group="team"))

    def shared(self, **limits):
        self.now = 1000.0
        shared = capacity.Capacity(clock=lambda: self.now, poll=0.01)
        shared.configure(dict(capacity.DEFAULTS, **limits))
        return shared

    def asks(self, shared, source, name):
        """What a request had to wait for, or None when it went at once."""
        reasons, gone = [], threading.Event()

        def ask():
            with shared.model(300, reasons.append, source, name):
                gone.set()

        thread = threading.Thread(target=ask, daemon=True)
        thread.start()
        gone.wait(0.3)
        found = None if gone.is_set() and not reasons else reasons[0]
        self.now += 61
        thread.join(10)
        self.assertTrue(gone.is_set())
        return found

    def test_a_limit_stated_for_one_name_holds_for_its_other_name_on_the_same_connection_only(self):
        limits = dict(per_model={"Birch": {"requests_per_minute": 1}}, same_model={"Birch again": ["Birch"], "Birch": ["Birch again"]})
        for first, second in (("Birch", "Birch again"), ("Birch again", "Birch")):
            shared = self.shared(**limits)
            with shared.model(300, self.fail, "here", first):
                pass
            self.assertEqual(self.asks(shared, "here", second), "model_per_minute", second)
        shared = self.shared(**limits)
        with shared.model(300, self.fail, "here", "Birch"):
            pass
        self.assertIsNone(self.asks(shared, "elsewhere", "Birch again"))
        with shared.model(300, self.fail, "here", "Birch"):
            pass
        self.assertIsNone(self.asks(shared, "here too", "Oak"))

    def test_the_workspace_knows_which_names_are_one_model(self):
        home = self.root / "home"
        ws = Workspace(home)
        save(home / "models.json", {"models": [BIRCH, dict(BIRCH, name="Birch again"), dict(BIRCH, name="Oak", deployment="oak-1")],
                                    "default": "Automatic", "automatic": None})
        self.assertEqual(ws.capacity(), capacity.DEFAULTS)  # Nothing stated for one model, so nothing to share.
        save(home / "capacity.json", {"per_model": {"Birch": {"requests_per_minute": 1}}})
        self.assertEqual(ws.capacity()["same_model"], {"Birch again": ["Birch"]})


class WhatATestShows(Runner):
    def test_text_and_json_are_told_apart(self):
        serves = {"serves": ["birch-std-r4"]}
        good = probe_model(self.model("probe", serves), BIRCH, nonce="5f1e")
        self.assertEqual(good["capabilities"], {"text": "verified", "structured": "verified"})
        prose = probe_model(self.model("probe", dict(serves, reply="Hello there!")), BIRCH, nonce="5f1e")
        self.assertEqual(prose["capabilities"], {"text": "verified", "structured": "failed"})
        silent = probe_model(self.model("probe", {}), BIRCH, nonce="5f1e")
        self.assertEqual(silent["capabilities"], {"text": "failed", "structured": "untested"})
        refused = probe_model(self.model("probe", serves, api_types=["responses"]), BIRCH, nonce="5f1e")
        self.assertEqual(refused["capabilities"], {"text": "untested", "structured": "untested"})
        for answer, found in (("  ", "failed"), (None, "failed"), ("Hello there!", "untested")):  # The last names no model it asked.
            model = self.model("probe", serves)
            with patch.object(type(model), "complete", lambda self, *given: answer):
                self.assertEqual(probe_model(model, BIRCH, nonce="5f1e")["capabilities"], {"text": found, "structured": "untested"})

    def test_a_reply_an_adapter_reports_as_declined_shows_no_capability(self):
        class Own:
            label, last_call = "own", None
            capabilities = staticmethod(lambda: {"png_attachments": True})

            def for_model(self, entry):
                return self

            def complete(self, role, system, context, attachments=()):
                self.last_call = {"model_label": BIRCH["deployment"], "api_type": BIRCH["api_type"], "finish_reason": reason}
                return {"reply": "5f1e", "bands": ["red", "blue", "green"]}

        for reason, state in (("stop", "verified"), ("refusal", "failed"), ("cancelled", "failed")):
            found = probe_model(Own(), BIRCH, nonce="5f1e")
            self.assertEqual((found["ok"], found["capabilities"]["text"]), (reason == "stop", state))
            self.assertEqual(probe_image(Own(), BIRCH, nonce="5f1e", colours=("red", "blue", "green"))["state"], state)

    def test_a_busy_provider_shows_nothing_of_the_model(self):
        for fields in ({"status_code": 503}, {"status_code": 429}):
            busy = {"fields": dict(fields, success=False)}
            self.assertEqual(probe_model(self.model("provider_meta", busy), BIRCH, nonce="5f1e")["capabilities"]["text"], "untested")
            found = probe_image(self.model("provider_meta", busy, png_attachments=True), BIRCH, nonce="5f1e", colours=("red", "blue", "green"))
            self.assertEqual(found["state"], "untested")
            self.assertTrue(found["reason"])

    def test_the_providers_limits_are_said_to_be_unknown_unless_it_reports_them(self):
        serves = {"serves": ["birch-std-r4"]}
        self.assertEqual(probe_model(self.model("probe", serves), BIRCH, nonce="5f1e")["limits"], "unknown")
        told = dict(serves, fields={"limits": {"requests_remaining": 40, "reset_seconds": 20}})
        self.assertEqual(probe_model(self.model("probe", told), BIRCH, nonce="5f1e")["limits"], "reported")

    def image(self, reply, **options):
        return probe_image(self.model("scripted", {"replies": {"analysis": reply}}, **{"png_attachments": True, **options}),
                           BIRCH, nonce="5f1e", colours=("red", "blue", "green"))

    def test_an_image_counts_as_read_only_when_its_colours_come_back(self):
        self.assertEqual(self.image({"reply": "5f1e", "bands": ["red", "blue", "green"]})["state"], "verified")
        self.assertEqual(self.image({"reply": "5f1e", "bands": ["Red", "blue ", "GREEN"]})["state"], "verified")
        for reply in ({"reply": "5f1e", "bands": ["red", "green", "blue"]}, {"reply": "other", "bands": ["red", "blue", "green"]},
                      {"reply": "5f1e", "bands": "I cannot see an image"}, "PRIVATE prose"):
            with self.subTest(reply):
                found = self.image(reply)
                self.assertEqual(found["state"], "failed")
                self.assertNotIn("PRIVATE", json.dumps(found))
        sent = json.loads((self.root / "last.json").read_text())
        self.assertEqual(len(sent["attachment_files"]), 1)
        self.assertEqual(sent["context"]["context"]["colours"], sorted(attachments.BANDS))  # Every word, so not which or in what order.

    def test_an_image_another_model_read_shows_nothing_of_this_one(self):
        class Other:
            label, last_call = "other", {"model_label": "oak-1", "api_type": "messages"}
            capabilities = staticmethod(lambda: {"png_attachments": True})

            def for_model(self, entry):
                return self

            def complete(self, role, system, context, attachments=()):
                return {"reply": "5f1e", "bands": ["red", "blue", "green"]}

        found = probe_image(Other(), BIRCH, nonce="5f1e", colours=("red", "blue", "green"))
        self.assertEqual(found["state"], "untested")
        self.assertIn("did not report", found["reason"])

    def test_an_odd_declaration_keeps_the_result_of_the_text_test(self):
        """The bound adapter may declare something else than the one it was made from."""
        ws = self.workspace()
        self.model("scripted", {"replies": {"intake": {"reply": "5f1e"}}})
        with patch.object(configure.secrets, "token_hex", return_value="5f1e"), patch.object(
                configure, "accepts_png", side_effect=Stop("Unknown field streaming")):
            configure.run_model_test(ws, "Birch", "reading-room")
        kept = configure.current_test(ws, BIRCH, "reading-room")
        self.assertEqual((kept["ok"], kept["capabilities"]["image"], kept["image_reason"]), (True, "untested", "Unknown field streaming"))

    def test_a_connection_not_set_up_for_images_is_not_asked(self):
        found = self.image({"reply": "5f1e", "bands": []}, png_attachments=False)
        self.assertEqual((found["state"], self.calls()), ("off", 0))

    def test_the_test_picture_shows_the_named_colours(self):
        data = attachments.png(attachments.bands(("red", "blue", "green")))
        start = data.index(b"IDAT") + 4
        rows = zlib.decompress(data[start:start + int.from_bytes(data[start - 8:start - 4], "big")])
        side = 96
        self.assertEqual([rows[row * (1 + 3 * side) + 1:row * (1 + 3 * side) + 4] for row in (0, 40, 95)],
                         [b"\xff\x00\x00", b"\x00\x00\xff", b"\x00\x80\x00"])

    def workspace(self, **options):
        from example.dashboard import fixture
        home = fixture.create(self.root / "demo")
        path = self.root / "demo" / "reading-room.json"
        save(path, dict(load(path), adapter=ADAPTER, model_options={**self.options, **options}))
        save(home / "models.json", {"models": [BIRCH], "default": "Automatic", "automatic": None})
        return Workspace(home)

    def tested(self, colours=("red", "blue", "green"), **options):
        ws = self.workspace(**options)
        self.model("scripted", {"replies": {"intake": {"reply": "5f1e"}, "analysis": {"reply": "5f1e", "bands": ["red", "blue", "green"]}}})
        with patch.object(configure.secrets, "token_hex", return_value="5f1e"), patch.object(configure, "band_colours", return_value=colours):
            configure.run_model_test(ws, "Birch", "reading-room")
        return configure.current_test(ws, BIRCH, "reading-room")

    def test_settings_keep_what_was_shown_and_what_was_not(self):
        self.assertEqual(self.tested()["capabilities"], {"text": "verified", "structured": "verified", "image": "off"})
        self.assertEqual(self.calls(), 1)

    def test_a_connection_without_images_uses_one_request_of_the_minute(self):
        limited = capacity.Capacity()
        limited.configure(dict(capacity.DEFAULTS, requests_per_minute=1))
        with patch.object(configure, "SHARED", limited):
            self.assertEqual(self.tested()["capabilities"]["image"], "off")

    def test_a_connection_for_images_is_asked_to_read_one(self):
        kept = self.tested(png_attachments=True)
        self.assertEqual((kept["ok"], kept["capabilities"]["image"], self.calls()), (True, "verified", 2))

    def test_an_unread_image_does_not_hide_that_text_works(self):
        kept = self.tested(colours=("green", "red", "blue"), png_attachments=True)
        self.assertEqual((kept["ok"], kept["capabilities"]), (True, {"text": "verified", "structured": "verified", "image": "failed"}))
        self.assertIn("image", kept["image_reason"])

    def test_the_page_says_it_in_plain_words(self):
        words = configure.test_words({"capabilities": {"text": "verified", "structured": "verified", "image": "off"}, "limits": "unknown"})
        self.assertEqual(words, "Shown to work: text, JSON answers. Images: not set up for this connection. "
                                "Provider limits: unknown, none were reported.")
        words = configure.test_words({"capabilities": {"text": "verified", "structured": "failed", "image": "untested"}, "limits": "reported"})
        self.assertEqual(words, "Shown to work: text. Did not work: JSON answers. Not tested: images. Provider limits: reported.")
        self.assertEqual(configure.test_words({"ok": True}), "")  # A result of an earlier version.


if __name__ == "__main__":
    unittest.main()
