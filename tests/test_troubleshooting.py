from hashlib import sha256
from pathlib import Path
import json
import tempfile
import unittest

from rockflow.troubleshooting import _source_digest, bundle
from rockflow.workspace import task_status


class TroubleshootingTests(unittest.TestCase):
    def test_older_exit_uses_the_recorded_role_time_and_fixed_exit_message(self):
        call = dict(category="process", role="review", elapsed_seconds=2.25)
        run = dict(status="blocked", runtime_identity={"adapter": "subprocess"}, model_diagnostic=call,
                   failure_category="process", error="Model runner exited with code 1")
        status = task_status({"turn": {"status": "dispatched"}, "run": run})["detail"]
        self.assertIn(status, bundle(run))
        for fact in ("review", "2.250 s elapsed", "exit 1", "Cause unknown", "local logs"):
            self.assertIn(fact, status)
        self.assertNotIn("exit_code", call)
        self.assertNotIn("local logs", bundle(dict(run, failure_category="policy")))
        earlier_timeout = dict(run, error="Model runner timed out after 240 seconds", failure_category="temporary_failure",
                               model_diagnostic=dict(call, category="timeout", elapsed_seconds=240.18))
        self.assertIn("240 s deadline", bundle(earlier_timeout))

        marker = "SECRET_FROM_RECORD"
        call.update(role=marker, provider_code=marker, status_code=marker, elapsed_seconds=marker)
        self.assertNotIn(marker, bundle(run))
        self.assertNotIn("local logs", bundle(dict(run, error="Model runner exited with code 1 " + marker)))

    def test_last_observation_survives_an_interruption_without_guessing_time_or_cause(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory, "events.jsonl")
            run = {"status": "interrupted"}
            def report():
                return bundle(run, run_directory=directory)

            self.assertIn("Event history incomplete or unavailable", report())
            marker = "SENSITIVE_FIXTURE"
            at = "2026-01-01T00:00:01+00:00"
            def write(stage, **fields):
                with log.open("a") as stream:
                    stream.write(json.dumps(dict(time=at, stage=stage, **fields)) + "\n")

            write("model_call", role="analysis", prompt=marker)
            self.assertIn("Last recorded activity: Waiting for model reply (analysis) at " + at, report())
            self.assertIn("transport metadata not available", report())
            write("model_transport", role="analysis", elapsed_seconds=0, finish_reason=marker,
                  category="ok", usage={"total_tokens": 0}, response=marker, thoughts=marker)
            write("inspection", files=["/private/" + marker])
            write("interrupted", error="timed out " + marker)
            with log.open("a") as stream:
                stream.write('{"stage":')
            result = report()
            self.assertIn("outcome: interrupted", result)
            self.assertIn("Last recorded activity: Local source inspection at " + at, result)
            self.assertIn("elapsed: 0.000 s | finish: not available", result)
            self.assertIn("input not available, output not available, total 0", result)
            self.assertIn("Event history incomplete or unavailable", result)
            self.assertNotIn(marker, result)
            self.assertNotIn("timeout", result)

    def test_source_digest_can_be_verified_across_install_locations(self):
        with tempfile.TemporaryDirectory() as directory:
            for install in ("first", "second"):
                root = Path(directory, install)
                (root / "ui").mkdir(parents=True)
                (root / "ui" / "a.py").write_bytes(b"pass\n")
                (root / "engine.py").write_bytes(b"# test\n")
                (root / "other.txt").write_text(install)
                manifest = (b"engine.py\0" + sha256(b"# test\n").digest()
                            + b"ui/a.py\0" + sha256(b"pass\n").digest())
                expected = sha256(manifest).hexdigest()
                self.assertEqual(_source_digest(root), expected)
            (root / "engine.py").write_bytes(b"# different build\n")
            self.assertNotEqual(_source_digest(root), expected)

    def test_unknown_counts_and_build_identity_do_not_expose_unvalidated_values(self):
        row = dict(runner_invoked=True, check_id="check-1", code=0,
                   test_counts={"passed": 2}, count_source="structured runner result")
        run = dict(runtime_identity={"rockflow": None, "source_sha256": "/private/build"},
                   review_calls=[dict(result="prepared", prior_candidate=None)],
                   attempts=[dict(number=1, checks=[row])])
        report = bundle(run)
        self.assertIn("RockFlow package version: not available", report)
        self.assertIn("Run-start RockFlow source SHA-256: not available", report)
        self.assertIn("Review RockFlow source SHA-256: not retained", report)
        self.assertNotIn("/private/build", report)
        self.assertIn("prepared | verdict: not available", report)
        self.assertIn("passed 2, failed not available, errored not available, skipped not available", report)
        self.assertIn("RockFlow package version: not retained", bundle({}))
