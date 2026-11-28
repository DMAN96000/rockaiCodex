from contextlib import closing
import sqlite3

from .support import DispatchTest


class HoldAcceptance(DispatchTest):
    def test_hold_resume_and_delivery_through_cli(self):
        shipment = self.assigned()
        held = self.run_desk("avery", "hold", shipment, "--reason", "  Road closed  ")
        self.assertEqual((held["state"], held["courier"]), ("held", "lee"))
        self.reject("lee", "dispatch", shipment, message="Cannot move held shipment")
        self.reject("lee", "deliver", shipment, message="Cannot move held shipment")
        self.run_desk("avery", "resume", shipment)
        self.run_desk("lee", "dispatch", shipment)
        self.run_desk("lee", "deliver", shipment)
        persisted = self.run_desk("pat", "show", shipment)
        self.assertEqual(persisted["shipment"]["state"], "delivered")
        self.assertEqual(
            persisted["events"][2:4],
            [{"actor": "avery", "state": "held", "note": "Road closed"},
             {"actor": "avery", "state": "assigned", "note": ""}],
        )

    def test_roles_states_and_reason_are_enforced_without_event_writes(self):
        shipment = self.assigned()
        queued = self.run_desk("pat", "create", "Crate 24")["id"]
        self.reject("pat", "hold", shipment, "--reason", "Closed", message="Forbidden")
        self.reject("lee", "hold", shipment, "--reason", "Closed", message="Forbidden")
        self.reject("avery", "hold", queued, "--reason", "Closed", message="Cannot move queued shipment")
        self.reject("avery", "resume", shipment, message="Cannot move assigned shipment")
        self.reject("avery", "hold", shipment, "--reason", "   ", message="Hold reason is required")
        self.assertEqual(len(self.run_desk("avery", "show", shipment)["events"]), 2)
        self.run_desk("avery", "hold", shipment, "--reason", "Closed")
        self.reject("lee", "resume", shipment, message="Forbidden")
        self.reject("avery", "assign", shipment, "morgan", message="Cannot move held shipment")
        self.reject("avery", "hold", shipment, "--reason", "Closed again", message="Cannot move held shipment")
        persisted = self.run_desk("avery", "show", shipment)
        self.assertEqual(len(persisted["events"]), 3)
        self.assertEqual(persisted["shipment"]["state"], "held")

    def test_manifest_counts_held_shipments_as_outstanding(self):
        shipment = self.assigned()
        self.assertEqual(self.run_desk("avery", "manifest")["by_state"].get("held"), 0)
        self.run_desk("avery", "hold", shipment, "--reason", "Closed")
        manifest = self.run_desk("avery", "manifest")
        self.assertEqual(manifest["by_state"]["held"], 1)
        self.assertEqual(manifest["by_state"]["assigned"], 0)
        self.assertEqual(manifest["outstanding"], 1)
        self.run_desk("avery", "resume", shipment)
        manifest = self.run_desk("avery", "manifest")
        self.assertEqual(manifest["by_state"]["held"], 0)
        self.assertEqual(manifest["by_state"]["assigned"], 1)

    def test_hold_state_rolls_back_when_audit_rejects_the_change(self):
        shipment = self.assigned()
        self.fail_event("held")
        self.reject("avery", "hold", shipment, "--reason", "Closed", message="audit event refused")
        persisted = self.run_desk("avery", "show", shipment)
        self.assertEqual(persisted["shipment"]["state"], "assigned")
        self.assertEqual(len(persisted["events"]), 2)

    def test_initialize_preserves_existing_shipments_and_events(self):
        self.database = self.database.with_name("legacy.sqlite")
        with closing(sqlite3.connect(self.database)) as db, db:
            db.executescript("""
                CREATE TABLE shipments (
                    id INTEGER PRIMARY KEY,
                    label TEXT NOT NULL UNIQUE,
                    courier TEXT,
                    state TEXT NOT NULL CHECK (state IN ('queued', 'assigned', 'dispatched', 'delivered'))
                );
                CREATE TABLE shipment_events (
                    id INTEGER PRIMARY KEY,
                    shipment_id INTEGER NOT NULL REFERENCES shipments(id),
                    actor TEXT NOT NULL,
                    state TEXT NOT NULL,
                    note TEXT NOT NULL
                );
                INSERT INTO shipments VALUES (50, 'Legacy shipment', 'lee', 'assigned');
                INSERT INTO shipment_events VALUES (71, 50, 'avery', 'assigned', '');
            """)
        self.run_desk("avery", "init")
        self.run_desk("avery", "hold", 50, "--reason", "Closed")
        self.run_desk("avery", "init")
        saved = self.run_desk("avery", "show", 50)
        self.assertEqual(saved["shipment"], {
            "id": 50, "label": "Legacy shipment", "courier": "lee", "state": "held",
        })
        self.assertEqual(saved["events"], [
            {"actor": "avery", "state": "assigned", "note": ""},
            {"actor": "avery", "state": "held", "note": "Closed"},
        ])
        with closing(sqlite3.connect(self.database)) as db:
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
