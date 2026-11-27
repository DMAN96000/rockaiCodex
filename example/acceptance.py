"""Trusted black-box checks run from the Gatekeeper checkout."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest


FAILURE = "GATEKEEPER_MISSING_USERNAME_PERSISTED"


def save(register, name, username):
    return subprocess.check_output(
        [sys.executable, "gatekeeper.py", str(register), name, username],
        text=True, encoding="utf-8", timeout=10,
    ).strip()


def read(register):
    return json.loads(register.read_text(encoding="utf-8")) if register.exists() else []


def probe():
    """Emit the weekly marker only after observing the specific persisted invalid row."""
    with tempfile.TemporaryDirectory() as directory:
        register = Path(directory) / "register.json"
        if save(register, "Ana", "ana") != "saved" or read(register) != [{"name": "Ana", "username": "ana"}]:
            raise RuntimeError("The positive control failed")
        result = save(register, "Quinn", "")
        rows = read(register)
        if result == "saved" and rows == [
            {"name": "Ana", "username": "ana"}, {"name": "Quinn", "username": ""},
        ]:
            print(FAILURE)
            return 1
        if result != "username required" or rows != [{"name": "Ana", "username": "ana"}]:
            raise RuntimeError("Unexpected username validation or persistence result")
    return 0


class SaveFlow(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.register = Path(folder.name) / "register.json"

    def test_missing_username_does_not_overwrite_records(self):
        self.assertEqual(save(self.register, "Ana", "ana"), "saved")
        for username in ("", "  ", "\t\u2003"):
            with self.subTest(username=username):
                self.assertEqual(save(self.register, "Quinn", username), "username required")
                self.assertEqual(read(self.register), [{"name": "Ana", "username": "ana"}])

    def test_missing_username_does_not_create_register(self):
        self.assertEqual(save(self.register, "Ana", ""), "username required")
        self.assertFalse(self.register.exists())

    def test_existing_fields_and_valid_whitespace_are_preserved(self):
        self.assertEqual(save(self.register, "", "ana"), "saved")
        self.assertEqual(save(self.register, "Quinn", " quinn "), "saved")
        self.assertEqual(read(self.register), [
            {"name": "", "username": "ana"}, {"name": "Quinn", "username": " quinn "},
        ])


if __name__ == "__main__":
    if sys.argv[1:] == ["--probe"]:
        sys.exit(probe())
    unittest.main(verbosity=2)
