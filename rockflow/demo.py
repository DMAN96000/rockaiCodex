"""Fictional repository setup and explicitly scripted model responses."""
from pathlib import Path
import shutil

from .core import save
from .git import GitRepo


REQUEST = "Require username when saving."
FAILURE = "GATEKEEPER_MISSING_USERNAME_PERSISTED"
SAMPLE = Path(__file__).resolve().parents[1] / "example"


class DemoModel:
    label = "deterministic demo (simulated model)"

    def __init__(self, options=None):
        if options:
            raise ValueError("The demo model accepts no options")

    def complete(self, role, system, context):
        observations = context["observations"]
        if role == "plan":
            if not observations:
                return {"inspect": {"reads": [
                    {"path": "README.md"}, {"path": "gatekeeper.py"}, {"path": "records.py"},
                ]}}
            return {
                "summary": "Reject empty and whitespace-only usernames before saving.",
                "steps": ["Trace the CLI to save_entry.", "Validate username before touching the register."],
                "paths": ["records.py"], "checks": ["save-flow"],
            }
        if role == "implement":
            if not observations:
                return {"inspect": {"reads": [{"path": "records.py"}]}}
            source = observations[-1]["reads"][0]["text"]
            if "if not username:" in source:
                old, new = "    if not username:", "    if not username.strip():"
            elif "if not username.strip():" in source:
                return {"summary": "Retain the current guard.", "edits": []}
            else:
                old = "def save_entry(register, name, username):"
                new = old + '\n    if not username:\n        return "username required"'
            return {
                "summary": "Check username before reading or writing the register.",
                "edits": [{"path": "records.py", "old": old, "new": new}],
            }
        if role == "review":
            if "+    if not username.strip():" not in context["diff"]:
                return {
                    "verdict": "block", "summary": "Missing whitespace validation.",
                    "findings": [{"path": "records.py", "issue": "Whitespace-only usernames are accepted."}],
                }
            review = {
                "verdict": "pass", "summary": "Scripted review matched the guard in the actual diff.", "findings": [],
            }
            if context.get("blocking_findings"):
                review["assessments"] = [
                    {"id": item["id"], "resolved": True, "evidence": "The guard rejects a stripped empty username."}
                    for item in context["blocking_findings"] if item["issue"] == "Whitespace-only usernames are accepted."
                ]
            return review
        findings = []
        if "empty-username-repro" in context["confirmed"]:
            findings.append({
                "check": "empty-username-repro", "path": "records.py", "task": REQUEST,
                "evidence": "Both CLI runs returned the exact marker after persisting the invalid row.",
            })
        return {"summary": "Scripted weekly review of the Gatekeeper save flow.", "findings": findings}


def create_demo(directory, adapter, model=None):
    root = directory / "sample-app"
    root.mkdir(parents=True, exist_ok=False)
    repo = GitRepo(root)
    repo.init("main")
    repo.git("config", "--local", "user.name", "Gatekeeper Demo")
    repo.git("config", "--local", "user.email", "demo@example.invalid")
    for name in ("gatekeeper.py", "records.py", "README.md"):
        shutil.copyfile(SAMPLE / name, root / name)
    repo.git("add", "--", "README.md", "gatekeeper.py", "records.py")
    repo.git("commit", "-m", "Add the sample Gatekeeper register")
    config = directory / "config.json"
    save(config, {
        "repo": "sample-app", "storage": "runs-and-reviews", "base": "main", "ask_about_tests": False,
        "read": ["*"], "write": ["*.py"], "adapter": adapter,
        "model_options": {"model": model} if model else {},
        "checks": [
            {"name": "save-flow", "kind": "behavioral", "argv": ["{python}", str(SAMPLE / "acceptance.py")]},
            {
                "name": "empty-username-repro", "kind": "behavioral", "always": False,
                "argv": ["{python}", str(SAMPLE / "acceptance.py"), "--probe"],
                "weekly_paths": ["records.py", "gatekeeper.py"], "failure_line": FAILURE,
            },
        ],
    })
    return config
