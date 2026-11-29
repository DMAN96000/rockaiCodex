from .support import DispatchTest


class DispatchBaseline(DispatchTest):
    def test_normal_lifecycle_and_manifest(self):
        shipment = self.assigned()
        self.assertEqual(self.run_desk("avery", "manifest")["outstanding"], 1)
        self.run_desk("lee", "dispatch", shipment)
        self.run_desk("lee", "deliver", shipment)
        persisted = self.run_desk("pat", "show", shipment)
        self.assertEqual(persisted["shipment"]["courier"], "lee")
        self.assertEqual([event["state"] for event in persisted["events"]],
                         ["queued", "assigned", "dispatched", "delivered"])
        self.assertEqual(self.run_desk("avery", "manifest")["outstanding"], 0)

    def test_clerk_cannot_assign(self):
        shipment = self.run_desk("pat", "create", "Crate 8")["id"]
        self.reject("pat", "assign", shipment, "lee", message="Forbidden")
        self.assertEqual(self.run_desk("avery", "show", shipment)["shipment"]["state"], "queued")

    def test_other_courier_cannot_dispatch(self):
        shipment = self.assigned()
        self.reject("morgan", "dispatch", shipment, message="Forbidden")
        self.assertEqual(len(self.run_desk("avery", "show", shipment)["events"]), 2)

    def test_transition_rolls_back_if_audit_cannot_be_written(self):
        shipment = self.assigned()
        self.fail_event("dispatched")
        self.reject("lee", "dispatch", shipment, message="audit event refused")
        persisted = self.run_desk("avery", "show", shipment)
        self.assertEqual(persisted["shipment"]["state"], "assigned")
        self.assertEqual(len(persisted["events"]), 2)
