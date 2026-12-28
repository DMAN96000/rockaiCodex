"""Create the fictional dashboard demo: two Git projects, their configs and a dashboard home.

Every model reply comes from example.dashboard.scripted, a test double. Git, edits, unittest
checks, review records and acceptance are real and stay inside the chosen directory.
"""
from pathlib import Path
import shutil

from rockflow.core import save
from rockflow.git import GitRepo
from rockflow.workspace import Workspace

HERE = Path(__file__).resolve().parent
ADAPTER = "example.dashboard.scripted:PantryModel"
MODELS = {
    "models": [
        {"name": "Birch", "api_type": "dialogue-v2", "deployment": "birch-std-r4"},
        {"name": "Birch Large", "api_type": "dialogue-v2", "deployment": "birch-xl-r4"},
        {"name": "Birch Mini", "api_type": "dialogue-v1", "deployment": "birch-mini-r3"},
    ],
    "automatic": {"questions": "Birch Mini", "changes": "Birch"},
    "default": "Automatic",
}
PROJECTS = {"pantry-planner": ("pantry", ["tests/test_planner.py", "tests/test_recipes.py"]),
            "reading-room": ("reading_room", ["tests/test_catalogue.py"])}


def regression(protected):
    """The check `rockflow register` generates for a unittest project."""
    return {"name": "regression", "kind": "behavioral", "argv": ["{python}", "-m", "unittest", "discover", "-s", "tests"],
            "baseline": True, "visibility": "visible", "purpose": "Run the project's test suite.",
            "applies_when": "Every implementation change.",
            "failure_report": "Report discovery count, failing test names and the failure excerpt.",
            "protect_baseline_tests": True, "protected_paths": protected}


def create(root, adapter=ADAPTER):
    """Build the demo under root (which must not exist yet) and return the dashboard home."""
    root = Path(root).resolve()
    root.mkdir(parents=True)
    projects = []
    for name, (_, protected) in PROJECTS.items():
        app = root / name
        shutil.copytree(HERE / name, app, ignore=shutil.ignore_patterns("__pycache__"))
        repo = GitRepo(app)
        repo.init("main")
        repo.git("config", "user.name", "Fictional demo")
        repo.git("config", "user.email", "demo@example.invalid")
        repo.git("add", ".")
        repo.git("commit", "-m", f"Initialize the fictional {name} project")
        config = root / f"{name}.json"
        save(config, {"repo": name, "storage": f"{name}.runs", "base": "main", "ask_about_tests": False, "read": ["*"], "write": ["*"],
                      "corrections": 1, "adapter": adapter, "model_options": {}, "checks": [regression(protected)]})
        projects.append({"id": name, "name": name, "config": str(config)})
    home = Workspace(root / "dashboard").home
    save(home / "projects.json", {"projects": projects})
    save(home / "models.json", MODELS)
    return home
