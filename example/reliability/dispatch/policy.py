"""Permissions and allowed shipment transitions."""

ROLES = {
    "avery": "dispatcher",
    "pat": "clerk",
    "lee": "courier",
    "morgan": "courier",
}

NEXT = {
    "queued": {"assigned"},
    "assigned": {"dispatched"},
    "dispatched": {"delivered"},
    "delivered": set(),
}


class WorkflowError(ValueError):
    pass


def require_role(actor, *allowed):
    if ROLES.get(actor) not in allowed:
        raise WorkflowError("Forbidden for this actor")


def require_transition(actor, shipment, target):
    if target == "assigned":
        require_role(actor, "dispatcher")
    else:
        require_role(actor, "dispatcher", "courier")
        if ROLES[actor] == "courier" and actor != shipment["courier"]:
            raise WorkflowError("Forbidden for this actor")
    if target not in NEXT[shipment["state"]]:
        raise WorkflowError(f"Cannot move {shipment['state']} shipment to {target}")
