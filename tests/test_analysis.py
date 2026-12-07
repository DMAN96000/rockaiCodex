from pathlib import Path
import tempfile
import unittest

from rockflow.core import Settings, Stop, load
from rockflow.demo import REQUEST, create_demo
from rockflow.engine import Engine
from rockflow.git import GitRepo
from example.conversations.scripted import answer_for
from test_workflow import Model


class ContractModel(Model):
    """The workflow test model, answering an analysis as a compliant model does under the analysis contract."""

    def complete(self, role, system, context):
        reply = super().complete(role, system, context)
        return answer_for(reply, system) if role == "analysis" else reply


from fixture_review import approve_scripted_candidates


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        approve_scripted_candidates(self, self.root)
        self.config = Settings.parse(load(create_demo(self.root, "rockflow.demo:DemoModel")), self.root)
        self.git = GitRepo(self.config.repo)
        self.base = self.git.head("main")

    @staticmethod
    def findings(path="records.py"):
        return {
            "summary": "The save path lacks validation.",
            "findings": [{"claim": "A username is accepted unchecked.", "evidence": [path],
                          "qualification": "Source inspection only."}],
            "recommendation": "Validate before persistence.",
            "tradeoffs": ["Existing callers may need to handle rejection."],
            "open_questions": [], "verification": "Run behavioral tests after changes.",
        }

    def model(self, *, question=False, wrong_citation=False):
        def reply(role, context):
            if role != "analysis":
                return None
            if not context["observations"]:
                return {"inspect": {"reads": [{"path": "records.py"}]}}
            if question and not context["answers"]:
                return {"question": "Should whitespace-only usernames be rejected?"}
            return self.findings("unseen.py" if wrong_citation else "records.py")
        return ContractModel(reply)

    def test_analysis_is_read_only_and_handoff_uses_actual_record(self):
        engine = Engine(self.config, self.model())
        before = self.git.git("status", "--porcelain")
        analysis = engine.analyze("Assess the save flow.")
        self.assertEqual(analysis["status"], "analyzed")
        self.assertEqual(analysis["verification"], "source_inspection")
        self.assertEqual(analysis["base"], self.base)
        self.assertEqual(self.git.git("status", "--porcelain"), before)
        self.assertEqual(self.git.head("main"), self.base)
        self.assertNotIn("branch", analysis)
        self.assertEqual(analysis["analysis"]["findings"][0]["evidence"], ["records.py"])
        contexts = []
        def respond(role, payload):
            if role == "plan":
                contexts.append(payload)
            return None
        state = Engine(self.config, Model(respond)).change(REQUEST, from_analysis=analysis["id"])
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(contexts[0]["prior_analysis"]["source_commit"], self.base)
        self.assertEqual(contexts[0]["prior_analysis"]["findings"], analysis["analysis"])
        self.assertEqual(contexts[0]["target_base"], self.base)

    def test_cross_project_uses_explicit_source_configuration(self):
        source = Engine(self.config, self.model()).analyze("Inspect saves")
        target_dir = self.root / "other"
        target_dir.mkdir()
        target = Settings.parse(load(create_demo(target_dir, "rockflow.demo:DemoModel")), target_dir)
        contexts = []
        def reply(role, payload):
            if role == "plan":
                contexts.append(payload)
            return None
        state = Engine(target, Model(reply)).change(REQUEST, from_analysis=source["id"], source_settings=self.config)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertEqual(contexts[0]["prior_analysis"]["source_repo"], str(self.config.repo))
        self.assertEqual(contexts[0]["prior_analysis"]["source_commit"], self.base)
        with self.assertRaises(Stop):
            Engine(target, Model(reply)).change(REQUEST, from_analysis=source["id"])

    def test_question_resumes_and_answers_carry_forward(self):
        engine = Engine(self.config, self.model(question=True))
        state = engine.analyze("Assess saves")
        self.assertEqual(state["status"], "needs_input")
        state = engine.resume(state["id"], "Yes")
        self.assertEqual(state["status"], "analyzed")
        self.assertEqual(state["answers"][0]["answer"], "Yes")
        contexts = []
        def reply(role, payload):
            if role == "plan":
                contexts.append(payload)
            return None
        result = Engine(self.config, Model(reply)).change(REQUEST, from_analysis=state["id"])
        self.assertEqual(result["status"], "ready", result.get("error"))
        self.assertEqual(contexts[0]["prior_analysis"]["answers"][0]["answer"], "Yes")

    def test_uninspected_citations_are_rejected_and_unfinished_analysis_cannot_be_used(self):
        engine = Engine(self.config, self.model(wrong_citation=True))
        state = engine.analyze("Assess saves")
        self.assertEqual(state["status"], "blocked")
        # The contract names the field and the path: corrections were exhausted and nothing was published.
        self.assertIn("findings[1].evidence cites a path that was not inspected during this analysis: unseen.py", state["error"])
        self.assertEqual(state["contract_validation"]["status"], "failed")
        self.assertNotIn("published", state)
        with self.assertRaises(Stop):
            engine.change(REQUEST, from_analysis=state["id"])
        self.assertEqual(self.git.head("main"), self.base)

    def test_changed_target_warns_planner_and_retains_original_commit(self):
        source = Engine(self.config, self.model()).analyze("Inspect saves")
        self.git.git("commit", "--allow-empty", "-m", "Advance target")
        contexts = []
        def reply(role, payload):
            if role == "plan":
                contexts.append(payload)
            return None
        result = Engine(self.config, Model(reply)).change(REQUEST, from_analysis=source["id"])
        self.assertEqual(result["status"], "ready", result.get("error"))
        self.assertIn("changed since", contexts[0]["prior_analysis"]["note"])
        self.assertEqual(contexts[0]["prior_analysis"]["source_commit"], self.base)
        self.assertNotEqual(contexts[0]["target_base"], self.base)
