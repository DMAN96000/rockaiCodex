"""A paired count result cannot establish status filtering or whether a record was updated."""
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from rockflow.dashboard.view import proof_copy
from test_regression_setup import CASES, Fixture, Model, SOURCE
from test_verification_workflow import approval


class MisdirectedModel(Model):
    def __init__(self, drop=False):
        super().__init__()
        self.drop = drop

    def complete(self, role, system, ctx):
        reply = super().complete(role, system, ctx)
        if role == "implement" and reply.get("edits"):
            if self.drop:
                reply["edits"].append(dict(path=SOURCE, old='            row["title"] = "Revised"\n', new=""))
            else:
                reply["edits"].append(dict(path=SOURCE, old="item.status == status",
                                           new="item.status.casefold() == status.casefold()"))
        return reply


class AssertionScopeTests(Fixture):
    def activate(self):
        state = self.approved()
        self.service.act(state["id"], "accept", self.service.preview(state)[1]["preview_id"])
        self.service.act(state["id"], "activate", state["commit"])
        return state

    def repair(self, model, request):
        self.activate()
        chat = self.ws.create_conversation(self.project)["id"]
        with patch("rockflow.conversation.load_model", return_value=model):
            pending = self.ws.send(chat, request)
            ready = self.ws.send(chat, approval(pending)) if pending.get("test_review_tree") else pending
        return pending, ready

    def test_status_filter_and_incidental_edit_are_unverified(self):
        pending, final = self.repair(MisdirectedModel(), "Fix the status filter ignoring mixed-case status.")
        self.assertEqual(final["status"], "blocked", final.get("proof_of_fix", {}).get("status"))
        self.assertNotIn("test_review_tree", pending)
        self.assertIn("status_view", final["error"])
        self.assertIn("named project assertion", final["error"])

    def test_request_names_another_operation_but_only_edit_title_changed(self):
        pending, final = self.repair(Model(), "Fix status_view when status uses mixed case.")
        self.assertEqual(final["status"], "blocked")
        self.assertNotIn("test_review_tree", pending)
        self.assertIn("status_view", final["error"])

    def test_silently_dropped_edit_only_proves_count(self):
        pending, ready = self.repair(MisdirectedModel(drop=True), "Fix editing an existing key creating duplicates.")
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        proof = ready["proof_of_fix"]
        self.assertEqual(proof["status"], "example_demonstrated")
        self.assertEqual(proof["request_coverage"], "unverified")
        self.assertIn("whether edits persisted are unverified", pending["question"])
        self.assertIn("Only the returned count", proof_copy(ready)[2])
        self.assertIn("edit_title", proof_copy(ready)[2])
        self.assertEqual(proof["assertion_scopes"], pending["evidence_plan"]["assertion_scopes"])
        scope, = proof["assertion_scopes"].values()
        self.assertEqual(scope["blob"], self.repo.head(ready["commit"] + ":" + scope["module"]))
        self.assertNotIn('row["title"] = "Revised"', self.repo.output("show", ready["commit"] + ":" + SOURCE))

    def test_registered_native_harness_without_descriptor_remains_unknown(self):
        state = self.activate()
        module = state["trigger"]["setup"]["module"]
        path = self.repo.root / module
        path.write_text("".join(row for row in path.read_text().splitlines(True) if not row.startswith("ASSERTION_SCOPE =")))
        self.repo.git("commit", "-am", "Pin earlier harness without assertion description")
        chat = self.ws.create_conversation(self.project)["id"]
        pending = self.ws.send(chat, "Fix editing an existing key creating a duplicate.")
        self.assertIn("coverage of the request is unknown", pending["question"])
        ready = self.ws.send(chat, approval(pending))
        self.assertEqual(ready["status"], "ready", ready.get("error"))
        self.assertEqual(ready["proof_of_fix"]["assertion_scopes"], {CASES: None})
        self.assertEqual(ready["proof_of_fix"]["request_coverage"], "unverified")

    def test_old_paired_literal_receipt_has_unknown_request_coverage(self):
        label = "cases.json::Examples.test_name"
        old = {"status": "demonstrated", "fail_to_pass": [label],
               "runs": [{"module": "cases.json", "cases": {label: {"baseline": "FAIL", "candidate": "ok"}}}]}
        rendered = proof_copy({"proof_of_fix": old})
        self.assertEqual(rendered[0], "Registered example demonstrated")
        self.assertIn("coverage of the request is unknown", rendered[2])
        self.assertEqual(old["status"], "demonstrated")

    def test_generated_harness_runs_from_unrelated_directory(self):
        state = self.activate()
        module = state["trigger"]["setup"]["module"]
        result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-v", "-s",
                                 str((self.repo.root / module).parent), "-p", Path(module).name],
                                cwd=self.ws.home, env=dict(os.environ, PYTHONPATH=str(self.repo.root),
                                                           PYTHONDONTWRITEBYTECODE="1"),
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("test_baseline_example", result.stdout)
