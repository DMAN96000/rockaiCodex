"""Two fictional diagnosis scenarios: a small repository, a request, the expected outcome and a grader.

Each scenario asks why something happened. The repository holds evidence in several places (code, settings,
data, notes, tests) for two plausible explanations, and the expected answer names both, weighs the evidence for
and against each, and proposes one cheap test whose result differs depending on which explanation is true.

A scenario directory holds `repo/` (what becomes the Git repository) and `scenario.json` (the request, the
expected outcome and two scripted replies). scenario.json is never copied into the repository: it is the answer.
The replies are test inputs in the analysis reply shape (findings with a basis and inspected paths, items with
an intent, support and verification): `discriminating` meets the expected outcome, `confirm_only` is a plausible
answer that names one explanation and a test that cannot tell it from the other.

Nothing here calls a model, and nothing here is part of the engine.
"""
import json
from pathlib import Path
import re
import shutil

from rockflow.core import save
from rockflow.git import GitRepo

HERE = Path(__file__).resolve().parent
NAMES = ("orchard-yield", "relay-drops")
TESTS = ("prepare_evaluation", "collect_evidence")  # The intents a distinguishing test may carry.


def load(name):
    """One scenario: its request, explanations, expected outcome and scripted replies."""
    if name not in NAMES:
        raise ValueError("Unknown diagnosis scenario: " + str(name))
    return json.loads((HERE / name / "scenario.json").read_text(encoding="utf-8"))


def create(root, name, adapter=""):
    """Build the scenario's repository and project configuration under root. Returns the configuration path."""
    load(name)
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    app = root / name
    shutil.copytree(HERE / name / "repo", app, ignore=shutil.ignore_patterns("__pycache__"))
    repo = GitRepo(app)
    repo.init("main")
    repo.git("config", "user.name", "Fictional demo")
    repo.git("config", "user.email", "demo@example.invalid")
    repo.git("add", ".")
    repo.git("commit", "-m", "Add the fictional " + name + " project")
    config = root / (name + ".json")
    settings = {"repo": name, "storage": name + ".runs", "base": "main", "read": ["*"], "write": ["*"],
                "model_options": {}, "checks": [{"name": "regression", "kind": "behavioral",
                                                 "argv": ["{python}", "-m", "unittest", "discover", "-s", "tests"]}]}
    if adapter:
        settings["adapter"] = adapter
    save(config, settings)
    return config


def _support(answer, item):
    """The 0-based positions of the findings an item rests on, for a reply (numbers) or a published answer (ids)."""
    ids = [finding.get("id") for finding in answer["findings"]]
    positions = []
    for reference in item.get("support", []):
        if type(reference) is int and 1 <= reference <= len(ids):
            positions.append(reference - 1)
        elif isinstance(reference, str) and reference in ids:
            positions.append(ids.index(reference))
    return positions


def grade(scenario, answer):
    """What an analysis answer lacks against the scenario's expected outcome. [] when it meets it.

    answer is a reply in the analysis reply shape, or the published answer RockFlow made from one. Three things
    are checked. The first reads claim wording against the scenario's own patterns, so it is a heuristic; the
    other two read structure only.

    1. Every expected explanation is the subject of at least one finding.
    2. The findings cite every source the explanations rest on, and at least one finding joins two sources.
    3. One test item (an evaluation, or evidence to collect) rests on findings for at least two explanations
       and states at least two different expected results: what each explanation predicts.
    """
    findings = answer.get("findings", [])
    misses = []
    about = {}
    for explanation in scenario["explanations"]:
        pattern = re.compile(explanation["mentions"], re.IGNORECASE)
        about[explanation["id"]] = {number for number, finding in enumerate(findings) if pattern.search(finding["claim"])}
        if not about[explanation["id"]]:
            misses.append("explanation not considered: " + explanation["id"])
    cited = {path for finding in findings for path in finding["evidence"]}
    for path in scenario["must_cite"]:
        if path not in cited:
            misses.append("source not cited: " + path)
    if not any(len(set(finding["evidence"])) >= 2 for finding in findings):
        misses.append("no finding joins two sources")
    for item in answer.get("items", []):
        if item.get("intent", item.get("proposed_intent")) not in TESTS:
            continue
        support = set(_support(answer, item))
        separated = [name for name, numbers in about.items() if numbers & support]
        results = {check["expectation"].strip() for check in item.get("verification", [])}
        if len(support) >= 2 and len(separated) >= 2 and len(results) >= 2:
            break
    else:
        misses.append("no test distinguishes the explanations: none rests on findings for two of them and states "
                      "a different expected result for each")
    return misses
