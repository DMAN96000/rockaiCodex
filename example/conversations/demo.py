"""Replay each operator message in a fresh CLI process against disposable projects."""
import argparse
import csv
from datetime import date
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from rockflow.core import load, save
from rockflow.git import GitRepo
from .scripted import ASSESS, DIRECT, FOLLOW, HISTORY, IMPLEMENT, METHOD, ONLY, TRANSFER, UNFOUNDED, UNKNOWN

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def setup(root, live=False, model_config=None):
    adapter = "rockflow.model:CodexModel" if live else "example.conversations.scripted:JourneyModel"
    model_options = {}
    if model_config:
        approved = load(model_config)
        adapter = approved["adapter"]
        model_options = approved.get("model_options", {})
    configs = {}
    for name in ("tracker", "history", "tranche"):
        app = root / name
        shutil.copytree(HERE / name, app, ignore=shutil.ignore_patterns("__pycache__"))
        repo = GitRepo(app)
        repo.init("main")
        repo.git("config", "user.name", "Fictional project")
        repo.git("config", "user.email", "demo@example.invalid")
        repo.git("add", ".")
        repo.git("commit", "-m", "Initialize fictional project")
        config = root / (name + ".json")
        checks = []
        if name == "tracker":
            for check, suite in (("waiting", "Waiting"), ("reopened", "Reopened"), ("missing-only", "MissingOnly")):
                purposes = {"waiting": "Show populated dependencies and mark missing values Not recorded.",
                            "missing-only": "Mark missing dependencies only. Keep populated rows compact.",
                            "reopened": "Preserve creation date and show the reopen date."}
                applies = {"waiting": "The operator wants the dependency visible for every implementation.",
                           "missing-only": "The operator explicitly selects the compact, missing-only display.",
                           "reopened": "The request changes the reopening lifecycle."}
                group = {} if check == "reopened" else {"exclusive_group": "dependency-display"}
                checks.append(dict(name=check, kind="behavioral", always=False, baseline=True, **group,
                                   purpose=purposes[check], applies_when=applies[check],
                                   argv=["{python}", str(HERE / "tracker_checks.py"), suite]))
        if name == "tranche":
            checks.append(dict(name="tranche", kind="behavioral", argv=["{python}", str(HERE / "tranche_checks.py")]))
        save(config, dict(repo=name, storage=name + "-runs", base="main", ask_about_tests=False, read=["*.py", "*.csv", "*.json"],
                          write=[{"tracker": "tracker.py", "history": "history.csv", "tranche": "reviewer.py"}[name]],
                          checks=checks, adapter=adapter, model_options=model_options))
        configs[name] = config
    return configs


def check_history(app):
    with (app / "history.csv").open(newline="") as stream:
        histories = {}
        for row in csv.DictReader(stream):
            histories.setdefault(row["rule"], {})[row["event"]] = (date.fromisoformat(row["at"]), row["detail"])
    for key, expected in (("R17", 202), ("R23", 14), ("R31", 216)):
        events = histories[key]
        assert (events["closed"][0] - events["intake"][0]).days == expected
    assert "missing" in histories["R17"]["intake"][1]
    assert "available" in histories["R23"]["intake"][1]
    assert "no dependency documented" in histories["R31"]["intake"][1]


def current(root):
    session = root / "conversation"
    turn = load(session / load(session / "current.json")["turn"] / "run.json")
    config = load(Path(turn["config"]))
    return load(root / config["storage"] / "runs" / turn["run"] / "run.json")


def run(root, live=False, model_config=None):
    configs = setup(root, live, model_config)
    print(f"Adapter {load(configs['tracker'])['adapter']} | disposable workspace {root}", flush=True)
    bases = {name: GitRepo(root / name).head("main") for name in configs}

    def talk(message, name=None, fresh=False, expect=0):
        args = [sys.executable, "-m", "rockflow", "--session", str(root / "conversation")]
        if name:
            args += ["--config", str(configs[name])]
        args += ["talk"]
        if fresh:
            args.append("--new")
        args.append(message)
        print("\n> " + message, flush=True)
        done = subprocess.run(args, cwd=ROOT, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        if done.returncode != expect:
            raise subprocess.CalledProcessError(done.returncode, args)
        return current(root) if expect == 0 else None  # A refused turn has no run to read.

    def verified(result, check):
        assert result["status"] == "ready" and result["verification"] == "behavioral", result["status"]
        checks = result["attempts"][-1]["checks"]
        assert any(c["name"] == check and c["tests_run"] and c["code"] == 0 for c in checks)

    assessment = talk(ASSESS, "tracker")
    assert assessment["status"] == "analyzed"
    change = talk(IMPLEMENT)
    verified(change, "waiting")
    assert change["trigger"]["prior_analysis"]["run_id"] == assessment["id"]
    print("Preview from the reviewed task checkout:", flush=True)
    subprocess.run([sys.executable, "-B", "tracker.py"], cwd=change["checkout"], check=True)
    verified(talk(DIRECT, fresh=True), "reopened")
    check_history(root / "history")
    investigation = talk(HISTORY, "history", fresh=True)
    assert investigation["status"] == "analyzed"
    claims = " ".join(f["claim"] + " " + f["qualification"] for f in investigation["analysis"]["findings"])
    assert all(key in claims for key in ("R17", "R23", "R31"))
    target = talk(TRANSFER, "tranche")
    verified(target, "tranche")
    prior = target["trigger"]["prior_analysis"]
    carried = prior["transferred_evidence"]  # Evidence only: the history option's targets give no permission here.
    assert carried["run"] == investigation["id"] and carried["write_permission"] == "not_transferred"
    assert [f["claim"] for f in prior["findings"]["findings"]] == [f["claim"] for f in investigation["analysis"]["findings"]]
    assert "selected_recommendation" not in prior and prior["source_commit"] == bases["history"]
    assert target["files_modified"] == ["reviewer.py"] and Path(target["checkout"]).joinpath("reviewer.py").is_file()
    unknown = talk(UNKNOWN, "history", fresh=True)
    assert unknown["status"] == "analyzed" and unknown["analysis"]["findings"] == []
    review = talk(METHOD, "tracker", fresh=True)
    assert review["status"] == "analyzed"
    if live or model_config:  # A real model's routing and wording are for the operator to read, not asserted here.
        print("Guidance used: " + (", ".join(review.get("guidance", [])) or "none"), flush=True)
    else:
        assert review["guidance"] == ["methodology-review"]
        assert all(f["claim"].startswith(("Observed:", "Inferred:", "Assumed:")) for f in review["analysis"]["findings"])
        assert review["analysis"]["open_questions"][0].startswith("Experiment 1:")
        compact = talk("Implement the second recommendation")
        verified(compact, "missing-only")
        assert compact["trigger"]["prior_analysis"]["run_id"] == review["id"]
    # A follow-up names one finding of a review. It is a new read-only analysis that carries that review, bounded.
    second = talk(METHOD, "tracker", fresh=True)
    assert second["status"] == "analyzed"
    answer = talk(FOLLOW)
    assert answer["status"] == "analyzed" and "branch" not in answer
    if live or model_config:
        print("Followed up on: " + str(answer.get("follow_up", {}).get("focus", "nothing recorded")), flush=True)
    else:
        link = answer["follow_up"]
        assert link["focus"] == {"run": second["id"], "items": [{"kind": "finding", "number": 3}]}
        assert link["anchor"] == second["id"] and not link["source_changed"] and link["context_bytes"] <= 12000
    # An explicit analysis-only question is fixed as read-only first. One small call then chooses its guidance.
    only = talk(ONLY, "tracker", fresh=True)
    assert only["status"] == "analyzed" and "branch" not in only
    chosen = only.get("guidance_selection", {})
    if live or model_config:
        print(f"Guidance chosen: {', '.join(only.get('guidance', [])) or 'none'} ({chosen.get('source', 'unrecorded')})",
              flush=True)
    else:
        assert only["guidance"] == ["methodology-review"] and chosen["source"] == "automatic"
        assert chosen["selector"]["outcome"] == "decided" and type(chosen["selected"][0]["revision"]) is int
    journeys = "Six"
    if not (live or model_config):  # Scripted only: a real model is not asked to produce an unsupported assessment.
        # An assessment that rests only on an assumption cannot seed a candidate. The hand-off is refused.
        unfounded = talk(UNFOUNDED, "tracker", fresh=True)
        assert unfounded["status"] == "analyzed" and unfounded["next_actions"]["options"] == ["discuss_or_clarify"]
        runs = sorted(path.name for path in (root / "tracker-runs" / "runs").iterdir())
        talk(IMPLEMENT, expect=1)
        assert sorted(path.name for path in (root / "tracker-runs" / "runs").iterdir()) == runs  # No change run.
        journeys = "Seven"
    for name, base in bases.items():
        assert GitRepo(root / name).head("main") == base
    print(f"{journeys} journeys completed. Source branches remained at their initial commits.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path)
    adapters = parser.add_mutually_exclusive_group()
    adapters.add_argument("--live-codex", action="store_true")
    adapters.add_argument("--model-config", type=Path, help="Read adapter and model_options from a trusted config")
    args = parser.parse_args()
    root = (args.destination or Path(tempfile.mkdtemp(prefix="rockflow-talk-"))).resolve()
    root.mkdir(parents=True, exist_ok=True)
    try:
        run(root, args.live_codex, args.model_config)
    except subprocess.CalledProcessError as exc:
        parser.exit(exc.returncode, f"Demo stopped. Current conversation and evidence: {root / 'conversation'}\n")
