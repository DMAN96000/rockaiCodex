"""Prepare a parcel dispatch challenge for a configured model adapter."""
import argparse
from pathlib import Path
import shutil
import tempfile

from rockflow.core import load, save
from rockflow.git import GitRepo


SOURCE = Path(__file__).resolve().with_name("reliability")
REQUEST = """Add shipment holds to the Parcel Dispatch workflow.

A dispatcher can run `hold <shipment> --reason <reason>` on an assigned
shipment and `resume <shipment>` on a held shipment. Resume returns it to
assigned. A hold requires a trimmed, nonblank reason. Keep the assigned
courier through both operations. Held shipments can leave hold only through
resume. Attempts by unauthorized actors, invalid transitions, and blank
reasons must leave both the shipment and its audit history untouched.

Expose both operations in the existing CLI. Return the updated shipment as
for other transitions. Preserve status 1 for business rejections. Use
"Forbidden" for unauthorized actors, "Cannot move <state> shipment" for
invalid transitions, and "Hold reason is required" for blank reasons.

Persist the state and audit event atomically. The hold event carries the
trimmed reason. The resume event has an empty note. Include held shipments
in the manifest's by-state counts, including zero, and in its outstanding
total. Make `init` safely upgrade databases created by the existing schema
while preserving shipments, couriers, and audit history. Initialization
must remain safe to rerun. Existing workflow behavior must continue to
work. Run the configured baseline and hold acceptance checks.
"""
PROTECTED = ["tests/__init__.py", "tests/support.py", "tests/test_baseline.py", "tests/acceptance_hold.py"]


def setup(destination, adapter, options):
    root = destination / "app"
    shutil.copytree(SOURCE, root, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    repo = GitRepo(root)
    repo.init("main")
    repo.git("config", "--local", "user.name", "Parcel Dispatch Demo")
    repo.git("config", "--local", "user.email", "dispatch-demo@example.invalid")
    repo.git("add", "--", "README.md", "dispatch", "tests")
    repo.git("commit", "-m", "Add the initial parcel dispatch application")
    config = destination / "project.json"
    save(config, {
        "repo": "app", "storage": "runs-and-reviews", "base": "main", "ask_about_tests": False,
        "read": ["README.md", "dispatch/*.py", "tests/*.py"],
        "write": ["dispatch/*.py", "tests/test_*.py"],
        "adapter": adapter, "model_options": options,
        "checks": [
            {
                "name": "dispatch-baseline", "kind": "behavioral", "protected_paths": PROTECTED,
                "argv": ["{python}", "-B", "-m", "unittest", "discover", "-v", "-s", "tests", "-t", "."],
            },
            {
                "name": "shipment-hold-acceptance", "kind": "behavioral", "protected_paths": PROTECTED,
                "argv": ["{python}", "-B", "-m", "unittest", "-v", "tests.acceptance_hold"],
            },
        ],
    })
    (destination / "request.txt").write_text(REQUEST, encoding="utf-8")
    return config


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, help="Create a new directory at this path")
    parser.add_argument("--adapter", required=True, help="Approved module:factory for real inference")
    parser.add_argument("--model-options", type=Path, help="Approved adapter options JSON outside the sample repository")
    args = parser.parse_args()
    try:
        options = load(args.model_options) if args.model_options else {}
    except (OSError, ValueError):
        parser.error("Model options must be a readable JSON file")
    if not isinstance(options, dict):
        parser.error("Model options must be a JSON object")
    if args.destination is None:
        destination = Path(tempfile.mkdtemp(prefix="rockflow-dispatch-"))
    else:
        destination = args.destination.resolve()
        destination.mkdir(parents=True)
    config = setup(destination, args.adapter, options)
    print(f"Project configuration {config}")
    print(f"Development request {destination / 'request.txt'}")
    print(f"Disposable application repository {destination / 'app'}")


if __name__ == "__main__":
    main()
