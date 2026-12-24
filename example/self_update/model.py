"""Scripted model for the self-update rehearsal: a test double that knows two requests to RockFlow's own repository.

The header request gets the edits of header.patch; the note request adds one file to design/. Git, the checks, the
UI probe, the approvals, Accept and publishing are real.
"""
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
HEADER = (HERE / "request.txt").read_text(encoding="utf-8").strip()
NOTE = "Create a standalone HTML note in design/ that greets the reader. Don't change the app."
NOTE_PATH = "design/welcome-note.html"


def edits(patch):
    """The exact-text replacements of a unified diff, one for each hunk."""
    found, path = [], None
    for line in patch.splitlines():
        if line.startswith("+++ b/"):
            path = line[6:]
        elif line.startswith("@@"):
            found.append(dict(path=path, old=[], new=[]))
        elif path and found and not line.startswith(("diff --git", "index ", "--- ")):
            if line[:1] in (" ", "-", ""):
                found[-1]["old"].append(line[1:])
            if line[:1] in (" ", "+", ""):
                found[-1]["new"].append(line[1:])
    return [dict(edit, old="\n".join(edit["old"]) + "\n", new="\n".join(edit["new"]) + "\n") for edit in found]


class SelfUpdateModel:
    label = "scripted self-update rehearsal (test double)"

    def __init__(self, options=None):
        self.last_call = None

    def for_model(self, entry):
        return self

    def complete(self, role, system, ctx):
        self.last_call = {"role": role, "category": "ok", "elapsed_seconds": 0.01}
        return getattr(self, "_" + role)(ctx)

    @staticmethod
    def _intake(ctx):
        return {"action": "change", "target": ctx["selected_name"]}

    @staticmethod
    def _change(ctx):
        if re.sub(r"\s+", " ", ctx["request"]).strip() == HEADER:
            return edits((HERE / "header.patch").read_text(encoding="utf-8"))
        return [dict(path=NOTE_PATH, old="", new="<!doctype html>\n<title>Welcome</title>\n<p>Welcome to RockFlow.</p>\n")]

    def _plan(self, ctx):
        changed = sorted({edit["path"] for edit in self._change(ctx)})
        if not ctx["observations"]:
            return {"inspect": {"reads": [path for path in changed if path != NOTE_PATH] or ["README.md"]}}
        return dict(summary="Make the requested change.", steps=["Edit " + path for path in changed], paths=changed, checks=[])

    def _implement(self, ctx):
        change = self._change(ctx)
        if not ctx["observations"]:
            return {"inspect": {"reads": sorted({edit["path"] for edit in change if edit["old"]}) or ["README.md"]}}
        return dict(summary="Make the requested change", edits=change)

    @staticmethod
    def _review(ctx):
        return dict(verdict="pass", summary="The change matches the request.", findings=[])
