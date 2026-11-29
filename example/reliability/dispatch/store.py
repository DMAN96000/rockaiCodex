"""SQLite connection, schema, and shipment persistence."""
from contextlib import closing, contextmanager
import sqlite3

from .policy import WorkflowError


@contextmanager
def database(path):
    with closing(sqlite3.connect(str(path))) as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.row_factory = sqlite3.Row
        with db:
            yield db


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS shipments (
            id INTEGER PRIMARY KEY,
            label TEXT NOT NULL UNIQUE,
            courier TEXT,
            state TEXT NOT NULL CHECK (state IN ('queued', 'assigned', 'dispatched', 'delivered'))
        );
        CREATE TABLE IF NOT EXISTS shipment_events (
            id INTEGER PRIMARY KEY,
            shipment_id INTEGER NOT NULL REFERENCES shipments(id),
            actor TEXT NOT NULL,
            state TEXT NOT NULL,
            note TEXT NOT NULL
        );
    """)


def get(db, shipment_id):
    row = db.execute("SELECT * FROM shipments WHERE id = ?", (shipment_id,)).fetchone()
    if row is None:
        raise WorkflowError("Shipment does not exist")
    return dict(row)


def append_event(db, shipment_id, actor, state, note=""):
    db.execute(
        "INSERT INTO shipment_events (shipment_id, actor, state, note) VALUES (?, ?, ?, ?)",
        (shipment_id, actor, state, note),
    )


def events(db, shipment_id):
    return [dict(row) for row in db.execute(
        "SELECT actor, state, note FROM shipment_events WHERE shipment_id = ? ORDER BY id",
        (shipment_id,),
    )]
