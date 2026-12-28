"""A file the work turns out to need is added to the plan while the work goes on, inside the project's own limits."""
from dataclasses import replace
from pathlib import Path
import unittest

from rockflow.core import Settings, load
from rockflow.demo import REQUEST
from rockflow.engine import Engine
from test_reliability import ReliabilityTests as _Base
from test_workflow import Model, replacement

GUARD = replacement("def save_entry(register, name, username):",
                    "def save_entry(register, name, username):\n    if not username.strip():\n"
                    "        return \"username required\"")
TEST = "test_blank_username.py"
NEW_TEST = {"path": TEST, "old": "", "new": (
    "from pathlib import Path\nimport tempfile\nimport unittest\n\nfrom records import save_entry\n\n\nclass Blank(unittest.TestCase):\n"
    "    def test_a_blank_username_is_refused(self):\n"
    "        with tempfile.TemporaryDirectory() as folder:\n"
    "            self.assertEqual(save_entry(Path(folder) / \"register.json\", \"Ada\", \" \"), \"username required\")\n")}


def approval(context):
    """A review that read the diff and says of each new test that it shows the request."""
    rows = [dict(test=name, shows_request=True, evidence="It saves with a blank username and expects the refusal.")
            for name in (context.get("request_tests") or {}).get("tests", ())]
    prior = [dict(id=item["id"], resolved=True, evidence="A blank username is refused now.")
             for item in context.get("blocking_findings") or ()]
    return {"verdict": "pass", "summary": "The guard refuses a blank username.", "findings": [],
            **({"request_findings": rows} if rows else {}), **({"assessments": prior} if prior else {})}


class AddedFiles(_Base):
    """The demo project with a unittest suite: the plan names records.py alone."""

    def setUp(self):
        super().setUp()
        self.add_tracked({"test_basics.py": "import unittest\n\nfrom records import save_entry\n\n\n"
                          "class Basics(unittest.TestCase):\n    def test_it_loads(self):\n"
                          "        self.assertTrue(callable(save_entry))\n"})
        raw = load(self.root / "config.json")
        raw["checks"].append({"name": "tests", "kind": "behavioral", "baseline": True,
                              "argv": ["{python}", "-m", "unittest", "discover", "-s", ".", "-v"]})
        self.config = Settings.parse(raw, self.root)

    def respond(self, *batches, plan=None):
        left = list(batches)

        def answer(role, context):
            if role == "plan" and plan:
                return plan(context)
            if role == "review":
                return approval(context)
            if role != "implement":
                return None
            self.seen.append(context)
            return {"summary": "Refuse a blank username.", "edits": left.pop(0) if len(left) > 1 else left[0]}
        return answer

    def change(self, *batches, plan=None, config=None, request=REQUEST):
        self.seen, self.model = [], Model(self.respond(*batches, plan=plan))
        return Engine(config or self.config, self.model).change(request)

    def refused(self, run, name, reason):
        """The file was never written, the plan never grew, and the implementer was told why."""
        self.assertEqual(run["status"], "blocked")
        self.assertFalse((Path(run["checkout"]) / name).exists())
        self.assertEqual(list(run["plan"]["paths"]), ["records.py"])
        self.assertIn(reason, self.seen[1]["feedback"]["edit_error"])

    def test_a_new_test_file_the_plan_did_not_name_is_added_without_another_model_call(self):
        run = self.change([GUARD, NEW_TEST])
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(run["files_modified"], ["records.py", TEST])
        self.assertEqual((self.model.calls.count("plan"), self.model.calls.count("implement")), (2, 1))
        self.assertEqual(list(run["plan"]["paths"]), ["records.py", TEST])
        self.assertEqual(run["plan_additions"], [TEST])
        self.assertEqual([event["paths"] for event in self.events(run) if event["stage"] == "plan_extended"], [[TEST]])
        self.assertFalse((self.config.repo / TEST).exists())  # The project itself is untouched until Accept.

    def test_a_file_needed_after_the_one_plan_revision_is_added(self):
        replanned = []

        def plan(context):
            if "previous_plan" in context:
                if not context["observations"]:
                    return {"inspect": {"reads": "gatekeeper.py"}}
                replanned.append(context["revision_reason"])
                return dict(summary="Also the command line.", steps=["Print it."], checks=list(context["previous_plan"]["checks"]),
                            paths=["records.py", "gatekeeper.py"])
            return None

        def answer(role, context):
            if role == "plan":
                return plan(context)
            if role == "implement":
                return ({"replan": "The command line prints the message."} if not replanned else
                        {"summary": "Refuse a blank username.", "edits": [GUARD, NEW_TEST]})
            return approval(context) if role == "review" else None

        run = Engine(self.config, Model(answer)).change(REQUEST)
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(run["files_modified"], ["records.py", TEST])

    def test_a_file_added_by_a_correction_joins_the_staged_work(self):
        weak = dict(GUARD, new=GUARD["new"].replace("username.strip()", "username"))
        fix = replacement("if not username:", "if not username.strip():")
        run = self.change([weak], [fix, NEW_TEST])
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(run["files_modified"], ["records.py", TEST])

    def test_the_independent_review_is_told_which_files_were_added(self):
        seen = []

        def answer(role, context):
            if role == "review":
                seen.append(context)
                return approval(context)
            return {"summary": "Refuse a blank username.", "edits": [GUARD, NEW_TEST]} if role == "implement" else None

        self.assertEqual(Engine(self.config, Model(answer)).change(REQUEST)["status"], "ready")
        self.assertEqual(seen[0]["added_files"]["paths"], [TEST])

    def test_a_file_outside_the_write_scope_stays_refused_and_the_setting_is_named(self):
        self.add_tracked({"notes.txt": "old\n"})
        run = self.change([GUARD, replacement("old", "new", "notes.txt")])
        self.assertEqual(run["status"], "blocked")
        self.assertEqual(list(run["plan"]["paths"]), ["records.py"])
        self.assertEqual((Path(run["checkout"]) / "notes.txt").read_text(), "old\n")
        self.assertIn("The write scope is *.py", self.seen[1]["feedback"]["edit_error"])

    def test_a_protected_file_stays_refused(self):
        self.add_tracked({"guard_rules.py": "LIMIT = 3\n"})
        checks = tuple(replace(check, protected_paths=("guard_rules.py",)) for check in self.config.checks)
        run = self.change([GUARD, replacement("LIMIT = 3", "LIMIT = 9", "guard_rules.py")],
                          config=replace(self.config, checks=checks))
        self.assertEqual(run["status"], "blocked")
        self.assertEqual(list(run["plan"]["paths"]), ["records.py"])
        self.assertEqual((Path(run["checkout"]) / "guard_rules.py").read_text(), "LIMIT = 3\n")
        self.assertIn("protected by check", self.seen[1]["feedback"]["edit_error"])

    def test_a_refused_file_beside_an_allowed_one_adds_neither(self):
        self.add_tracked({"notes.txt": "old\n"})
        self.refused(self.change([GUARD, NEW_TEST, replacement("old", "new", "notes.txt")]), TEST, "write scope")

    def test_a_refused_batch_leaves_no_file_behind_that_the_next_one_must_have(self):
        other = dict(NEW_TEST, path="test_other_name.py")
        for second in ([GUARD, other], [GUARD, NEW_TEST]):
            with self.subTest(second[1]["path"]):
                run = self.change([dict(GUARD, old="no such text"), NEW_TEST], second)
                self.assertEqual(run["status"], "ready", run.get("error"))
                self.assertEqual(sorted(run["plan"]["paths"]), sorted(["records.py", second[1]["path"]]))
                self.assertEqual((run["plan_additions"], len(run["plan_history"])), ([second[1]["path"]], 1))

    def test_a_reproduction_never_grows_past_its_own_plan(self):
        engine = Engine(self.config, Model(lambda role, context: None))
        engine.reproduction_base = {"records.py": "100644"}
        self.assertEqual(engine._added_files({"plan": {"paths": [TEST]}}, [GUARD]), ([], ""))


for _name in [name for name in dir(_Base) if name.startswith("test_")]:
    setattr(AddedFiles, _name, None)
del _Base

if __name__ == "__main__":
    unittest.main()
