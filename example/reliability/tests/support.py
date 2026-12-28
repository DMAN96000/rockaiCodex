"""Run each behavioral step through a separate CLI process."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


class DispatchTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database = Path(directory.name) / "dispatch.sqlite"
        self.run_desk("avery", "init")

    def command(self, actor, *args):
        return subprocess.run(
            [sys.executable, "-B", "-m", "dispatch", "--database", str(self.database), "--actor", actor,
             *map(str, args)],
            capture_output=True, text=True, timeout=10, cwd=Path(__file__).resolve().parents[1],
        )

    def run_desk(self, actor, *args):
        result = self.command(actor, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def reject(self, actor, *args, message):
        result = self.command(actor, *args)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(message, result.stderr)

    def assigned(self):
        shipment_id = self.run_desk("pat", "create", "Crate 12")["id"]
        self.run_desk("avery", "assign", shipment_id, "lee")
        return shipment_id

    def fail_event(self, state):
        self.assertIn(state, ("dispatched", "held"))
        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute(
                f"CREATE TRIGGER fail_event BEFORE INSERT ON shipment_events WHEN NEW.state = '{state}' "
                "BEGIN SELECT RAISE(ABORT, 'audit event refused'); END"
            )
