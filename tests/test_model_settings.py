"""Named models through the adapter interface: API types, per-model overrides, precedence and Model Test.

The runner is a fictional subprocess (tests/fixtures/fake_runner.py) and the task adapter is scripted.
Identifiers and API types are fictional.
"""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

from rockflow.core import Settings, Stop
from rockflow.engine import Engine
from rockflow.model import adapter_capabilities, bind_model, load_model, model_choice, probe_model

ADAPTER = "rockflow.subprocess_adapter:SubprocessModel"
BIRCH = {"name": "Birch", "api_type": "messages", "deployment": "birch-std-r4"}
ROLES = ("intake", "analysis", "plan", "implement", "review", "weekly")


class RunnerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.config = self.root / "runner.json"
        self.trace = self.root / "trace.json"
        self.runner = self.root / "runner.py"
        shutil.copyfile(Path(__file__).parent / "fixtures/fake_runner.py", self.runner)
        self.options = {"interpreter": sys.executable, "runner": str(self.runner), "config_path": str(self.config),
                        "models": {"plan": "birch-plan", "implement": "birch-build", "review": "birch-review",
                                   "weekly": "birch-plan"}}

    def model(self, mode="ok", runner=None, **options):
        self.config.write_text(json.dumps({"mode": mode, "record": str(self.trace), **(runner or {})}))
        return load_model(ADAPTER, {**self.options, **options})

    def sent(self):
        return json.loads(self.trace.read_text())

    # ------------------------------------------------------------------ declarations
    def test_capabilities_declare_override_ranges_and_only_configured_api_types(self):
        self.assertEqual(adapter_capabilities(self.model()), {"max_output_tokens": [1, 2000000], "timeout": [1, 900],
                                                              "context_window": [1000, 100000000]})
        declared = self.model(api_types=["messages", "responses"])
        self.assertEqual(adapter_capabilities(declared)["api_types"], ["messages", "responses"])
        for bad in ([], ["messages", "messages"], "messages", ["chat completions"], [1]):
            with self.subTest(bad=bad), self.assertRaisesRegex(Stop, "api_types"):
                self.model(api_types=bad)

    def test_declaring_api_types_changes_no_execution_policy(self):
        def engine(adapter, options):
            raw = dict(repo="app", storage="app.runs", base="main", ask_about_tests=False, write=["*"], checks=[], adapter=adapter,
                       model_options=options)
            return Engine(Settings.parse(raw, self.root), None)

        plain = engine(ADAPTER, self.options)
        declared = engine(ADAPTER, {**self.options, "api_types": ["messages"]})
        self.assertEqual((plain.policy, plain.recovery_policy, plain.context),
                         (declared.policy, declared.recovery_policy, declared.context))
        # Another adapter may give the same key a meaning of its own, so there it still counts.
        self.assertNotEqual(engine("private.adapter:Model", {}).policy,
                            engine("private.adapter:Model", {"api_types": ["messages"]}).policy)

    def test_png_attachments_is_an_explicit_boolean_option_declared_only_when_on(self):
        self.assertNotIn("png_attachments", adapter_capabilities(self.model()))
        self.assertNotIn("png_attachments", adapter_capabilities(self.model(png_attachments=False)))
        self.assertIs(adapter_capabilities(self.model(png_attachments=True))["png_attachments"], True)
        for bad in (1, 0, "true", "yes", None, [True]):
            with self.subTest(bad=bad), self.assertRaisesRegex(Stop, "png_attachments must be true or false"):
                self.model(png_attachments=bad)

    def test_an_adapter_declares_png_attachments_only_as_a_boolean(self):
        class Declares:
            def __init__(self, value):
                self.value = value

            def capabilities(self):
                return {"png_attachments": self.value}

        self.assertEqual(adapter_capabilities(Declares(True)), {"png_attachments": True})
        self.assertEqual(adapter_capabilities(Declares(False)), {})
        for bad in (1, "true", None, ["image/png"]):
            with self.subTest(bad=bad), self.assertRaisesRegex(Stop, "png_attachments must be true or false"):
                adapter_capabilities(Declares(bad))

    def test_enabling_png_attachments_changes_no_execution_policy(self):
        def engine(adapter, options):
            raw = dict(repo="app", storage="app.runs", base="main", ask_about_tests=False, write=["*"], checks=[], adapter=adapter,
                       model_options=options)
            return Engine(Settings.parse(raw, self.root), None)

        plain = engine(ADAPTER, self.options)
        for value in (True, False):
            enabled = engine(ADAPTER, {**self.options, "png_attachments": value})
            self.assertEqual((plain.policy, plain.recovery_policy, plain.context),
                             (enabled.policy, enabled.recovery_policy, enabled.context))
        # Another adapter may give the same key a meaning of its own, so there it still counts.
        self.assertNotEqual(engine("private.adapter:Model", {}).policy,
                            engine("private.adapter:Model", {"png_attachments": True}).policy)

    def test_a_declared_api_type_list_is_enforced_before_anything_runs(self):
        declared = self.model(api_types=["responses"])
        with self.assertRaisesRegex(Stop, "API type messages is not one this model connection supports"):
            bind_model(declared, {"mode": "manual", **BIRCH})
        self.assertFalse(self.trace.exists())
        bind_model(self.model(), {"mode": "manual", **BIRCH})  # Undeclared: forwarded as before.

    # ------------------------------------------------------------------ overrides and precedence
    def test_without_overrides_the_configured_values_apply_unchanged(self):
        model = self.model(max_output_tokens={"review": 900}, timeout=200)
        bound = bind_model(model, {"mode": "manual", **BIRCH})
        self.assertEqual((bound.timeout, bound.tokens), (200, {"review": 900}))
        bound.complete("plan", "instructions", {})
        self.assertEqual((self.sent()["label"], self.sent()["api_type"]), ("birch-std-r4", "messages"))
        self.assertNotIn("max_output_tokens", self.sent())
        bound.complete("review", "instructions", {})
        self.assertEqual(self.sent()["max_output_tokens"], 900)
        model.complete("plan", "instructions", {})  # The project adapter itself never sends an API type.
        self.assertEqual(self.sent()["label"], "birch-plan")
        self.assertNotIn("api_type", self.sent())

    def test_a_model_override_replaces_the_configured_value_for_every_role(self):
        model = self.model(max_output_tokens={"plan": 1000, "review": 900}, timeout=200)
        bound = bind_model(model, {"mode": "manual", **BIRCH, "max_output_tokens": 4000, "timeout": 600})
        self.assertEqual(bound.timeout, 600)
        for role in ROLES:
            bound.complete(role, "instructions", {})
            self.assertEqual((self.sent()["label"], self.sent()["max_output_tokens"]), ("birch-std-r4", 4000), role)
        self.assertEqual((model.timeout, model.tokens), (200, {"plan": 1000, "review": 900}))  # Untouched.
        with self.assertRaisesRegex(Stop, "timeout override must be from 1 to 900"):
            bind_model(model, {"mode": "manual", **BIRCH, "timeout": 901})

    def test_an_adapter_that_declares_no_override_refuses_one(self):
        class Plain:
            label = "plain adapter (scripted)"

            def for_model(self, entry):
                raise AssertionError("must not be called with an undeclared override")

        with self.assertRaisesRegex(Stop, "does not accept a per-model output capacity override"):
            bind_model(Plain(), {"mode": "manual", **BIRCH, "max_output_tokens": 4000})
        self.assertEqual(model_choice({"mode": "manual", **BIRCH, "timeout": 30})["timeout"], 30)
        for bad in ({"timeout": 0}, {"max_output_tokens": "4000"}, {"max_output_tokens": True}, {"budget": 5}):
            with self.subTest(bad=bad), self.assertRaises(Stop):
                model_choice({"mode": "manual", **BIRCH, **bad})

    def test_the_provider_model_is_reported_as_a_plain_name_only(self):
        model = self.model("provider_meta", {"fields": {"provider_model": "birch-std-r4-2026-11"}})
        bound = bind_model(model, {"mode": "manual", **BIRCH})
        bound.complete("plan", "instructions", {})
        self.assertEqual((bound.last_call["provider_model"], bound.last_call["api_type"]),
                         ("birch-std-r4-2026-11", "messages"))
        self.assertNotIn("unrecognized_fields", bound.last_call)
        odd = bind_model(self.model("provider_meta", {"fields": {"provider_model": {"key": "private value"}}}),
                         {"mode": "manual", **BIRCH})
        odd.complete("plan", "instructions", {})
        self.assertEqual(odd.last_call["provider_model"], "<dict>")

    # ------------------------------------------------------------------ Model Test
    def test_model_test_sends_the_identifier_and_api_type_and_checks_the_reply(self):
        model = self.model("probe", {"serves": ["birch-std-r4"], "fields": {"provider_model": "birch-std-r4-2026"}},
                           api_types=["messages", "responses"], max_output_tokens=2000)
        result = probe_model(model, dict(BIRCH, max_output_tokens=4000), nonce="5f1e2d3c")
        self.assertTrue(result["ok"], result)
        sent = self.sent()
        self.assertEqual((sent["label"], sent["api_type"], sent["max_output_tokens"]), ("birch-std-r4", "messages", 4000))
        self.assertEqual(sent["context"], {"role": "intake", "context": {"connection_test": True, "reply_with": "5f1e2d3c"}})
        self.assertEqual(result["details"]["usage"], {"input_tokens": 41, "output_tokens": 9})
        self.assertEqual(result["summary"].split(" in ")[0], "Replied")
        self.assertTrue(result["summary"].endswith("using birch-std-r4 with API type messages; the provider "
                                                   "reported model birch-std-r4-2026."))

    def test_model_test_failures_are_useful_and_never_show_secrets(self):
        unknown = probe_model(self.model("probe", {"serves": ["birch-std-r4"]}, api_types=["messages"]),
                              dict(BIRCH, deployment="oak-1"), nonce="ab12")
        self.assertFalse(unknown["ok"])
        self.assertIn("Model runner reported failure with a provider error RockFlow does not recognize", unknown["summary"])
        self.assertIn("Cause unknown", unknown["summary"])
        self.assertEqual(self.sent()["label"], "oak-1")
        undeclared = probe_model(self.model("probe", api_types=["responses"]), BIRCH, nonce="ab12")
        self.assertIn("API type messages is not one this model connection supports", undeclared["summary"])
        prose = probe_model(self.model("probe", {"serves": ["birch-std-r4"], "reply": "Hello there!"}), BIRCH,
                            nonce="ab12")
        self.assertIn("not with the requested JSON object", prose["summary"])
        wrong = probe_model(self.model("probe", {"serves": ["birch-std-r4"], "reply": '{"reply": "other"}'}), BIRCH,
                            nonce="ab12")
        self.assertIn("not with the requested test value", wrong["summary"])
        for result in (unknown, undeclared, prose, wrong):
            self.assertNotIn("private-fixture-value", json.dumps(result))
            self.assertFalse(result["ok"])

    def test_a_reply_is_not_confirmed_unless_the_adapter_reports_what_it_sent(self):
        class Silent:
            label = "silent adapter (scripted)"

            def for_model(self, entry):
                return self

            def complete(self, role, system, context):
                return {"reply": context["reply_with"]}

        result = probe_model(Silent(), BIRCH, nonce="77")
        self.assertFalse(result["ok"])
        self.assertIn("did not report sending this model's identifier and API type", result["summary"])


if __name__ == "__main__":
    unittest.main()
