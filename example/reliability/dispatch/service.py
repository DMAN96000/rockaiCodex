"""Application operations, including atomic state and event writes."""
from . import policy, reports, store


class Dispatch:
    def __init__(self, path):
        self.path = path

    def initialize(self, actor):
        policy.require_role(actor, "dispatcher")
        with store.database(self.path) as db:
            store.initialize(db)
        return {"initialized": True}

    def create(self, actor, label):
        policy.require_role(actor, "dispatcher", "clerk")
        label = label.strip()
        if not label:
            raise policy.WorkflowError("Shipment label is required")
        with store.database(self.path) as db:
            shipment_id = db.execute(
                "INSERT INTO shipments (label, state) VALUES (?, 'queued')", (label,),
            ).lastrowid
            store.append_event(db, shipment_id, actor, "queued")
            return store.get(db, shipment_id)

    def move(self, actor, shipment_id, target, courier=None):
        with store.database(self.path) as db:
            db.execute("BEGIN IMMEDIATE")
            shipment = store.get(db, shipment_id)
            policy.require_transition(actor, shipment, target)
            if courier is not None:
                policy.require_role(courier, "courier")
            courier = shipment["courier"] if courier is None else courier
            db.execute(
                "UPDATE shipments SET state = ?, courier = ? WHERE id = ?",
                (target, courier, shipment_id),
            )
            store.append_event(db, shipment_id, actor, target)
            return store.get(db, shipment_id)

    def show(self, actor, shipment_id):
        policy.require_role(actor, "dispatcher", "clerk", "courier")
        with store.database(self.path) as db:
            db.execute("BEGIN")
            return {"shipment": store.get(db, shipment_id), "events": store.events(db, shipment_id)}

    def manifest(self, actor):
        policy.require_role(actor, "dispatcher")
        with store.database(self.path) as db:
            return reports.manifest(db)
