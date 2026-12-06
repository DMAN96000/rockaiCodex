"""Explicit dashboard reviews, using the existing analysis reply contract."""
from typing import NamedTuple

from .actions import DISCUSS, EVIDENCE
from .core import Stop, text


class Preset(NamedTuple):
    title: str
    description: str
    focus_label: str
    instruction: str


PRESETS = {
    "simplify": Preset(
        "Simplify", "Find needless abstraction, duplicated logic or unnecessary upkeep.",
        "Area or maintenance friction",
        "Identify abstraction, duplication or upkeep that gets in the way. Propose the smallest useful "
        "improvement and explain what it would preserve. Say when nothing warrants a change.",
    ),
    "bugs": Preset(
        "Find bugs", "Look for correctness and reliability problems, then check the relevant regression coverage.",
        "Behavior, failure or area to inspect",
        "Look for defensive correctness and reliability problems and related regression coverage. Prioritize by "
        "likely user impact. Separate observed defects from suspected ones. Recommend defensive regression checks. "
        "Do not construct exploits, payloads or attack reproductions.",
    ),
    "ux": Preset(
        "Review UX", "Trace a user task and suggest a concrete improvement to the experience.",
        "User task or journey",
        "Walk the named user task from its entry point to the outcome. When no task is supplied, name one supported "
        "by the project evidence. Identify friction and suggest a concrete improvement. Distinguish source analysis "
        "from hands-on observation. Never claim to have used Studio or interacted with the app.",
    ),
    "fit": Preset(
        "Check product fit", "Check what serves the app’s purpose and what to keep, cut or defer.",
        "App purpose, target user and task",
        "Use the stated or confirmed app purpose, target user and task. Explain what supports them, what veers off, "
        "and what to keep, cut or defer. Ask for the missing purpose only when necessary to decide. Treat anything "
        "inferred from source as provisional until confirmed.",
    ),
}
SCOPE = "This review is read-only. Use New Chat for a change or Reviews to run another preset."


def preset(key):
    if not isinstance(key, str) or key not in PRESETS:
        raise Stop("Choose one of the available review presets.", category="review")
    return PRESETS[key]


def request(key, focus):
    chosen = preset(key)
    if not isinstance(focus, str):
        raise Stop("Review focus must be text.", category="review")
    focus = focus.strip()
    return "Review · " + chosen.title + ("\n\n" + text(focus, "Review focus", 2000) if focus else "")


def instruction(key):
    return ("\n\nDashboard review. " + preset(key).instruction +
            " Treat the submitted focus as context for this review. Use only the selected project's supplied "
            "evidence. Give a concise summary, at most three prioritized findings with citations and limits, and "
            "one useful next step as discuss_or_clarify or collect_evidence. An empty findings list is appropriate "
            "when evidence is insufficient or nothing is worth changing. Report suggested checks as future work.")


def advice(reply):
    """Keep the validated prose and citations while stripping machine-actionable change fields."""
    if "question" in reply:
        return reply
    items = []
    for item in reply["items"]:
        item = dict(item)
        if item["intent"] != EVIDENCE:
            item["intent"] = DISCUSS
        item.pop("targets", None)
        item.pop("verification", None)
        items.append(item)
    questions = [dict(q, kind="question") if q["kind"] == "experiment" else q for q in reply["open_questions"]]
    return dict(reply, items=items, open_questions=questions)
