"""Three public cases, plus two fictional answer sources for the offline example."""
from pathlib import Path
from hashlib import sha256
import json
import tempfile
import time

from example.conversations import demo, scripted
from rockflow import attachments, guidance, items
from rockflow.core import Settings, load
from rockflow.engine import Engine
from rockflow.git import GitRepo

PNG = Path(__file__).with_name("completion.png")
CSV = demo.HERE / "history" / "history.csv"
SKILL = "methodology-review"
OFF = "none"
PROMPTS = {
    "investigation": scripted.HISTORY,
    "screenshot": "Would this completion-rate card help someone interpret the rate? Suggest one improvement.",
    "insufficient": scripted.UNKNOWN + " If the cause is unknown, start your summary with 'Insufficient evidence' "
                    "and request one record that would help.",
}
REFERENCES = {
    "investigation": "R17 had a missing-feed note at intake, R23 had a feed, and R31 had no dependency documented. "
                     "Time to closure was 202, 14 and 216 days respectively. Delay alone does not establish cause.",
    "screenshot": "The fictional card shows 'Completion rate' and '90%'. It gives no denominator, sample size or "
                  "date range. A useful critique distinguishes the visible omission from backend behavior.",
    "insufficient": "R31's intake documents no dependency and its closure documents no cause. A causal explanation needs more "
                    "evidence, such as dated dependency notes for R31.",
}


def fixture_digest(case):
    return sha256((PNG if case == "screenshot" else CSV).read_bytes()).hexdigest()


class SimulatedModel(scripted.JourneyModel):
    """Deterministic fixtures. Neither profile improves automatically when it receives guidance."""
    def __init__(self, label, detailed):
        self.label = label
        self.detailed = detailed
        self.saw_guidance = []

    def capabilities(self):
        return {attachments.CAPABILITY: True}

    def complete(self, role, system, context, attachments=()):
        if role != "analysis":
            raise ValueError("The benchmark only exercises analysis")
        self.saw_guidance.append(guidance.text(SKILL) in system)
        prompt = context["request"]
        if prompt == PROMPTS["screenshot"]:
            if tuple(attachments) != (PNG.read_bytes(),):
                raise ValueError("The fixture requires the same metric card on each visual call")
            claim = ("The card shows 90% without a denominator or date range." if self.detailed else
                     "The card displays a percentage.")
            return scripted.to_contract(scripted.assessment(claim, [scripted.finding(
                claim, "<screenshot>", "Only the visible card was inspected.")],
                "Show the count and reporting period beside 90%." if self.detailed else "Review the label.",
                "Extra labels occupy space.", "Ask a reader what counted toward the rate."))
        if attachments:
            raise ValueError("Unexpected attachment on a source task")
        if not context["observations"]:
            return scripted.read("history.csv")
        if prompt == PROMPTS["insufficient"] and self.detailed:
            return items.evidence_request("Collect dated dependency notes for R31.",
                                          "Insufficient evidence to explain R31's delay.")
        if prompt == PROMPTS["investigation"] and self.detailed:
            return super().complete(role, system, context)
        claim = ("R31 was delayed by a missing feed." if prompt == PROMPTS["insufficient"] else
                 "The rules closed on different dates.")
        return scripted.to_contract(scripted.assessment(claim, [scripted.finding(
            claim, "history.csv", "This answer uses three records.")], "Review the records.",
            "Further review takes time.", "Read the event history."))


def visible_answer(state):
    """Keep the complete published answer content, without generated IDs or transport metadata."""
    snapshot = items.checked(state)
    parts = [snapshot["summary"]]
    for f in snapshot["findings"]:
        parts.append(f"{f['basis'].title()}: {f['claim']}\nEvidence: {', '.join(f['evidence'])}\n{f['qualification']}")
    numbers = {f["id"]: i for i, f in enumerate(snapshot["findings"], 1)}
    for item in snapshot["items"]:
        lines = [item["title"], item["description"], "Intent: " + item["proposed_intent"]]
        if item["support"]:
            lines.append("Supporting findings: " + ", ".join(str(numbers[i]) for i in item["support"]))
        for field in ("tradeoffs", "blockers", "targets", "verification"):
            for value in item[field]:
                lines.append(f"{field}: " + (value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)))
        parts.append("\n".join(lines))
    parts.extend(q["kind"] + ": " + q["text"] for q in snapshot["open_questions"])
    if snapshot["verification"]:
        parts.append("Verification: " + snapshot["verification"])
    return "\n\n".join(parts)


def simulate(study):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        cfg = load(demo.setup(root)["history"])
        demo.check_history(root / "history")
        repo = GitRepo(root / "history")
        source = repo.head("main")
        refs = repo.output("show-ref")
        controls = dict(source_revision=source, protocol="in-process fixture", sampling="deterministic",
                        output_limit="scripted reply", reasoning="scripted reply")
        for i, row in enumerate(study["runs"]):
            case, name, skill = row["case"], row["model"], row["skill"]
            model = SimulatedModel(name, detailed=name == "Simulated Cedar")
            cfg["storage"] = f"isolated-{i}"
            engine = Engine(Settings.parse(cfg, root), model)
            image = PNG.read_bytes() if case == "screenshot" else None
            started = time.monotonic()
            state = engine.analyze(PROMPTS[case], guidance=skill, attachment=image)
            elapsed = round(time.monotonic() - started, 4)
            if state["status"] != "analyzed":
                raise RuntimeError(f"Simulated {case} stopped: {state['status']}")
            selected = state["guidance_selection"]["selected"]
            expected = [] if skill == OFF else [(skill, guidance.GUIDANCE[skill]["revision"])]
            if ([(s["id"], s["revision"]) for s in selected] != expected or not model.saw_guidance
                    or any(seen != bool(expected) for seen in model.saw_guidance)):
                raise RuntimeError("Unexpected guidance at the model boundary")
            if repo.output("show-ref") != refs or repo.output("status", "--porcelain"):
                raise RuntimeError("Fixture repository changed during read-only analysis")
            row.update(status="answered", prompt=state["request"], fixture_sha256=fixture_digest(case),
                       skill_version=str(selected[0]["revision"]) if selected else None, settings=dict(controls, build=state["runtime_identity"]["source_sha256"]),
                       answer=visible_answer(state), inspected=state["inspected_files"],
                       read_only=state["kind"] == "analysis" and "branch" not in state and state["behavioral_checks"] == "not_run",
                       actions=state["next_actions"]["options"], elapsed_seconds=elapsed, tokens=state.get("token_usage"))
    return study
