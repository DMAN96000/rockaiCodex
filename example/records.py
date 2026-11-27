"""Persistence for the fictional Gatekeeper register."""
import json


def save_entry(register, name, username):
    rows = json.loads(register.read_text(encoding="utf-8")) if register.exists() else []
    rows.append({"name": name, "username": username})
    register.write_text(json.dumps(rows), encoding="utf-8")
    return "saved"
