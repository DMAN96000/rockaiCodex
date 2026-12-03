from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from rockflow.troubleshooting import _source_digest, bundle


class TroubleshootingTests(unittest.TestCase):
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
