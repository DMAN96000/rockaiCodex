"""Dispatcher dashboard projections."""

OUTSTANDING = ("queued", "assigned", "dispatched")
REPORT_STATES = (*OUTSTANDING, "delivered")


def manifest(db):
    counts = dict.fromkeys(REPORT_STATES, 0)
    for state, count in db.execute("SELECT state, COUNT(*) FROM shipments GROUP BY state"):
        counts[state] = count
    return {"by_state": counts, "outstanding": sum(counts[state] for state in OUTSTANDING)}
