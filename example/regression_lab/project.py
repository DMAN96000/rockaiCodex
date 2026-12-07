"""The fictional Initiatives board, registered the way a project is once regression setup is complete.

create() copies example/regression_lab/initiatives-board into a new directory, commits it to a real Git
repository and registers it with a dashboard home: a mandatory unittest discovery check, the owner's harness
class, the example file it reads and a write scope that holds the source and that file. Nothing here builds a
setup flow: the lab starts where setup ends.

Everything is synthetic. Model replies come from example.regression_lab.model (a test double); Git, the
project's own unittest runs, approvals and acceptance are real and stay inside the chosen directory.
"""
from pathlib import Path
import shutil
import sys

from example.dashboard.fixture import MODELS
from rockflow.core import save
from rockflow.git import GitRepo
from rockflow.onboarding import regression_check
from rockflow.workspace import Workspace

HERE = Path(__file__).resolve().parent
PROJECT = "initiatives-board"
SOURCE = "initiatives/board.py"
CASES = "examples.json"
HARNESS = "tests/test_examples.py"
CASE_CLASS = "test_examples.InitiativeExamples"
ADAPTER = "example.regression_lab.model:InitiativesModel"

# What a user types, and what the board does with the steps the examples use.
REPORT = "When I edit an initiative I end up with two of them: the old one and the edited one. Fix it."
STEPS = "add Kickoff; add Launch; edit 1 Kickoff v2"
TODAY = "1 Kickoff | 2 Launch | 3 Kickoff v2"   # the defect: the edit is stored as a third initiative
IN_PLACE = "1 Kickoff v2 | 2 Launch"            # the original entry changes
REPLACED = "2 Launch | 3 Kickoff v2"            # the old entry is dropped and the edited one added
EXAMPLE = dict(id="edit_keeps_one_entry", input=STEPS, expected=IN_PLACE)


def create(root, *, script="right", corrections=1, write=(SOURCE, CASES), lab=True, held_out=True, reading=True,
           red=False, helper=False, guard=False, python=sys.executable):
    """Build the project under root (which must not exist yet) and return the dashboard home.

    script names what the scripted model does (see example.regression_lab.model). lab=False leaves the
    regression lab switched off for this dashboard home, which is the pilot exactly as it is. held_out lets the
    lab run rows the implementer never saw on a candidate the operator approved, and reading asks the model for
    a second reading of the report (see rockflow.regression_lab.store.options). red gives the board a test
    that already fails for a reason nobody reported. helper makes the owner's harness compare results through
    a helper module beside the tests instead of calling assertEqual itself. guard gives the owner's harness
    class a hand-written test of its own, test_first_stays_first, beside the tests made from the example file.
    """
    root = Path(root).resolve()
    root.mkdir(parents=True)
    app = root / PROJECT
    shutil.copytree(HERE / PROJECT, app, ignore=shutil.ignore_patterns("__pycache__"))
    if red:
        path = app / "tests" / "test_board.py"
        path.write_text(path.read_text().replace("""play(""), "error: unknown step ''")""", """play(""), "(empty)")"""))
    if helper:
        (app / "tests" / "support.py").write_text(
            '"""Shared by the tests: one place that compares what the board shows."""\n\n\n'
            'def same(case, shown, expected):\n    case.assertEqual(shown, expected)\n')
        path = app / HARNESS
        path.write_text(path.read_text().replace('self.assertEqual(play(row["input"]), row["expected"])',
                                                 'same(self, play(row["input"]), row["expected"])')
                        .replace("from initiatives.board import play", "from initiatives.board import play\nfrom support import same"))
    if guard:
        path = app / HARNESS
        path.write_text(path.read_text().replace(
            "class InitiativeExamples(unittest.TestCase):\n    pass\n",
            "class InitiativeExamples(unittest.TestCase):\n    def test_first_stays_first(self):\n"
            "        # Hand-written by the owner: an edit never moves the first initiative.\n"
            f"        self.assertTrue(play({STEPS!r}).startswith(\"1 Kickoff\"))\n"))
    repo = GitRepo(app)
    repo.init("main")
    repo.git("config", "user.name", "Fictional demo")
    repo.git("config", "user.email", "demo@example.invalid")
    repo.git("add", ".")
    repo.git("commit", "-m", "Initialize the fictional initiatives board")
    paths = sorted(repo.entries(repo.head("main")))
    check = regression_check(python, "unittest", paths, [p for p in paths if p.startswith("tests/test_")])
    check.update(regression_cases=CASES, case_test_class=CASE_CLASS)
    config = root / f"{PROJECT}.json"
    save(config, {"repo": PROJECT, "storage": f"{PROJECT}.runs", "base": "main", "read": ["*"], "write": list(write),
                  "corrections": corrections, "adapter": ADAPTER, "model_options": {"script": script},
                  "checks": [check]})
    home = Workspace(root / "dashboard").home
    save(home / "projects.json", {"projects": [{"id": PROJECT, "name": "Initiatives board", "config": str(config)}]})
    save(home / "models.json", MODELS)
    if lab:
        save(home / "regression-lab.json", {"enabled": True, "held_out": held_out, "reading": reading})
    return home


def owner_commits(root, message, edit):
    """The project owner changes the board on main, outside RockFlow: edit(the repository's directory)."""
    app = Path(root) / PROJECT
    edit(app)
    GitRepo(app).git("commit", "-q", "-a", "-m", message)


def weaken_harness(app):
    """The owner's harness stops comparing: every example passes whatever the board shows."""
    path = app / HARNESS
    path.write_text(path.read_text().replace('self.assertEqual(play(row["input"]), row["expected"])',
                                             'self.assertTrue(play(row["input"]) or row["expected"])'))
