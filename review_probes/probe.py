"""Run one synthetic scenario against a RockFlow checkout and print one JSON observation line.

Normally started by run_probes.py. Direct use, from the repository root:

    python review_probes/probe.py --id canon-unrelated-new [--dialog] [--checkout PATH]

The unregistered "initiatives-tracker" project comes from the checkout's own fixture
(tests/test_regression_setup.py). Every model reply is scripted. Git and the unittest runs are real and stay in a
temporary directory. The checkout is never modified, nothing is pushed, and Accept is never pressed.
Python 3.9 compatible: no match statements, no X | Y annotations.
"""
import argparse
import contextlib
import importlib.util
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def arguments():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--checkout", default=str(HERE.parent), help="RockFlow checkout to probe (default: this one)")
    parser.add_argument("--scenarios", default=str(HERE / "scenarios.json"))
    parser.add_argument("--id", required=True)
    parser.add_argument("--dialog", action="store_true", help="also open the Accept dialog through Streamlit AppTest")
    return parser.parse_args()


def main():
    args = arguments()
    checkout = Path(args.checkout).resolve()
    entry = next(e for e in json.loads(Path(args.scenarios).read_text()) if e["id"] == args.id)
    scenario = dict(entry["scenario"], name=args.id)
    sys.path[:0] = [str(checkout), str(checkout / "tests")]
    os.chdir(str(checkout))

    from rockflow.core import LocalRunner, load, save
    from rockflow.dashboard import view as V
    from rockflow.workspace import RUNNER
    from test_regression_setup import Fixture, Model, SOURCE
    from test_verification_workflow import approval

    class ProbeModel(Model):
        def complete(self, role, system, ctx):
            if role in ("plan", "implement") and not ctx.get("observations") and scenario.get("reads"):
                return {"inspect": {"reads": list(scenario["reads"])}}
            if role == "review" and scenario.get("review"):
                return dict(scenario["review"])
            result = super().complete(role, system, ctx)
            if role == "plan" and "paths" in result:
                result["paths"] = list(scenario["plan_paths"])
                if scenario.get("summary"):
                    result["summary"] = scenario["summary"]
            if role == "implement" and "edits" in result:
                result["edits"] = [dict(e) for e in scenario["edits"]]
                if scenario.get("summary"):
                    result["summary"] = scenario["summary"]
            return result

    class Probe(Fixture):
        def runTest(self):
            pass

    def elsewhere():
        """Stand-in for a command runner that executes the same snapshot under another directory: only the path
        prefix in the captured output changes, the results are real."""
        from dataclasses import replace
        real = LocalRunner.run

        def run(runner, check, cwd):
            result = real(runner, check, cwd)
            return replace(result, output=result.output.replace(str(cwd), "/elsewhere/checkout"))
        return patch.object(LocalRunner, "run", run)

    def open_dialog(case, project):
        """What the Accept dialog shows before anything is expanded. Stops at the confirm button."""
        from streamlit.testing.v1 import AppTest
        with patch.dict(os.environ, {"ROCKFLOW_DASHBOARD_HOME": str(case.ws.home)}):
            at = AppTest.from_file(str(checkout / "rockflow/dashboard/app.py"), default_timeout=60).run()
            at.button(key="project-tab-" + project).click().run()
            RUNNER.wait(60)
            at.run()
            for prefix in ("review-", "accept-open-"):
                found = [b for b in at.button if (b.key or "").startswith(prefix)]
                if not found:
                    return {"error": "no " + prefix + " button"}
                found[-1].click().run()
            codes = [c.value for c in at.code
                     if not c.value.startswith(("RockFlow troubleshooting bundle", "diff --git"))]
            return {"exceptions": [str(e.value) for e in at.exception],
                    "assertion_shown": "\n".join(codes),
                    "captions": [c.value for c in at.caption if "Other changes" in c.value or "count" in c.value],
                    "proof_line": next((m.value.split("**Proof**")[1].strip() for m in at.markdown
                                        if "**Proof**" in m.value), None),
                    "full_diff_open": any(e.label == "Full diff" and bool(getattr(e.proto, "expanded", False))
                                          for e in at.expander),
                    "accept_button": [b.label for b in at.button if (b.key or "").startswith("accept-confirm-")]}

    out = {"id": args.id}
    with contextlib.ExitStack() as stack:
        if scenario.get("remote_paths"):
            stack.enter_context(elsewhere())
        case = Probe()
        case.setUp()
        try:
            repo, ws = case.repo, case.ws
            if scenario.get("registered"):
                ready = case.approved()
                case.service.act(ready["id"], "accept", case.service.preview(ready)[1]["preview_id"])
                case.service.act(ready["id"], "activate", ready["commit"])
            config = load(case.entry["config"])
            check = config["checks"][0]
            config["write"].extend(scenario.get("write", []))
            check["protected_paths"].extend(scenario.get("protected", []))
            dirty = False
            if scenario.get("base_source_append"):
                path = repo.root / SOURCE
                path.write_text(path.read_text() + scenario["base_source_append"])
                dirty = True
            for old, new in scenario.get("base_source_replace", []):
                path = repo.root / SOURCE
                text = path.read_text()
                assert old in text, old
                path.write_text(text.replace(old, new))
                dirty = True
            for name, content in scenario.get("base_files", {}).items():
                target = repo.root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content)
                dirty = True
            if dirty:
                repo.git("add", ".")
                repo.git("commit", "-m", "Pin synthetic review fixture")
            save(case.entry["config"], config)
            base = repo.head("main")
            chat = ws.create_conversation(case.project)["id"]
            raised = None
            with patch("rockflow.conversation.load_model", return_value=ProbeModel()):
                try:
                    run = ws.send(chat, scenario["request"])
                    if run.get("test_review_tree"):
                        run = ws.send(chat, approval(run))
                except BaseException as exc:  # an escape from the engine is itself an observation
                    raised = {"type": type(exc).__name__, "message": str(exc)[:120]}
                    run = ws.view(chat)["turns"][-1].get("run") or {}
            proof = run.get("proof_of_fix") or {}
            copy = V.proof_copy(run)
            credit = proof.get("credited_assertions") or []
            out.update(
                status=run.get("status"), error=(run.get("error") or "")[:200], raised=raised,
                label=copy[0] if copy else None, tone=copy[1] if copy else None,
                sentence=copy[2] if copy else None,
                proof_status=proof.get("status"), category=proof.get("category"), reason_code=proof.get("reason_code"),
                credit_functions=sorted({row["operation"].rsplit("::", 1)[-1] for row in credit}),
                credit_tests=sorted(row["case"] for row in credit), other_changes=proof.get("other_changes") or [],
                fail_to_pass=proof.get("fail_to_pass") or [], target_unchanged=repo.head("main") == base,
                dialog=None)
            if args.dialog and run.get("status") == "ready" and importlib.util.find_spec("streamlit"):
                out["dialog"] = open_dialog(case, case.project)
        finally:
            case.doCleanups()
    sys.stdout.write(json.dumps(out) + "\n")


main()
