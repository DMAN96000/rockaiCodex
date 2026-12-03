"""What the analysis does today with the two diagnosis scenarios. A report of observations, not a test.

Run `python -m example.diagnosis.probe` from a checkout that has the analysis contract and specialist guidance
(rockflow.items and rockflow.guidance, which arrive with Step 2). Every model reply is scripted from the
scenario files, so this shows what the engine selects, sends, accepts and publishes. It cannot show what a real
model would write: that needs the live environment.
"""
import json
from pathlib import Path
import sys
import tempfile

from example.diagnosis import fixture
from rockflow.core import Settings, load

try:
    from rockflow import guidance, items
    from rockflow.engine import Engine
except ImportError:
    guidance = items = Engine = None

# Words an instruction to compare explanations or to separate them by a test would be expected to use.
WORDS = ("explanation", "distinguish", "predict", "rival", "competing", "rule out", "discriminat")


class Scripted:
    """Names the given guidance when asked to choose, reads the scenario's files, then gives the scripted reply."""
    label = "scripted diagnosis probe"

    def __init__(self, scenario, reply, names):
        self.scenario, self.reply, self.names, self.systems = scenario, reply, list(names), []

    def complete(self, role, system, context):
        self.systems.append((role, system))
        if role == "intake":
            return {"action": "analysis", "guidance": self.names}
        if not context["observations"]:
            return {"inspect": {"reads": [{"path": path} for path in self.scenario["read"]]}}
        return self.reply


def run(name, reply, names, skip=()):
    """One scripted analysis in a temporary directory: (run record, the analysis instructions sent last).

    skip: files the scripted model does not read before it answers.
    """
    scenario = fixture.load(name)
    scenario["read"] = [path for path in scenario["read"] if path not in skip]
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory).resolve()
        model = Scripted(scenario, reply, names)
        state = Engine(Settings.parse(load(fixture.create(root, name)), root), model).analyze(scenario["request"])
    return state, [system for role, system in model.systems if role == "analysis"][-1]


def sentences(system):
    """The sentences of an instruction text that use one of WORDS."""
    flat = " ".join(system.split())
    return [part.strip() for part in flat.replace("? ", ". ").split(". ") if any(word in part.lower() for word in WORDS)]


def main():
    if Engine is None:
        print("This checkout has no rockflow.items or rockflow.guidance. Run the probe from a checkout that includes Step 2.")
        return 2
    name = "methodology-review"
    body = guidance.text(name)
    print("1. Guidance registry")
    print("   texts:", list(guidance.GUIDANCE), "| revision:", guidance.GUIDANCE[name]["revision"])
    print("   %s is %d of %d bytes allowed per text" % (name, len(body.encode("utf-8")), guidance.MAX_BYTES))
    print("\n2. Selection without a model (None means a selector model is asked)")
    for scenario in map(fixture.load, fixture.NAMES):
        request = scenario["request"]
        print("   %s: decide=%s explicit=%s keyword=%s after a selector that names nothing=%s" % (
            scenario["name"], guidance.decide(request), guidance.explicit(request), guidance.matching(request),
            guidance.decide(request, nominated=[])["selected"]))
    print("\n3. Scripted analyses (the engine validates and publishes; the grader reads the published answer)")
    systems = {}
    for scenario in map(fixture.load, fixture.NAMES):
        for names in ([], [name]):
            for label in ("discriminating", "confirm_only"):
                state, system = run(scenario["name"], scenario["replies"][label], names)
                systems[(scenario["name"], bool(names))] = system
                published = state.get("published") or {}
                rows = ["%d:%s/%s" % (number, item["effective_action"], item["validation_status"])
                        for number, item in enumerate(published.get("items", []), 1)]
                print("   %-13s guidance=%-18s reply=%-14s status=%s items=[%s]" % (
                    scenario["name"], (names or ["none"])[0], label, state["status"], ", ".join(rows)))
                for miss in fixture.grade(scenario, published) if published else [state.get("error", "")]:
                    print("      grader: " + miss)
    print("\n4. What the analysis instructions say about explanations and tests")
    plain = systems[("relay-drops", False)]
    print("   ordinary analysis, sentences using any of %s:" % (WORDS,))
    for sentence in sentences(plain) or ["(none)"]:
        print("      - " + sentence[:200])
    added = systems[("relay-drops", True)][len(plain):]
    print("   added by %s (%d bytes), sentences using any of them:" % (name, len(added.encode("utf-8"))))
    for sentence in sentences(added) or ["(none)"]:
        print("      - " + sentence[:200])
    print("   its scope: " + " ".join(body.split()).split("; otherwise")[0] + "; otherwise ignore it.")
    print("\n5. A reply that gives the explanations a field of their own")
    scenario = fixture.load("relay-drops")
    reply = dict(scenario["replies"]["discriminating"],
                 explanations=[{"id": entry["id"], "statement": entry["statement"]} for entry in scenario["explanations"]])
    state, _ = run("relay-drops", reply, [])
    print("   status=%s error=%s" % (state["status"], json.dumps(str(state.get("error", ""))[:220])))
    print("\n6. The expected reply when one file it cites was never read")
    state, _ = run("relay-drops", scenario["replies"]["discriminating"], [], skip=("relay/settings.json",))
    print("   status=%s error=%s" % (state["status"], json.dumps(str(state.get("error", ""))[:220])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
