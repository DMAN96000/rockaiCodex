"""Two implementable options that edit the same UI file: the journey that proves which one was implemented.

A fictional rule catalogue renders a grouped breakdown panel (rulebook/panel.py). The question asks for two ways to
explain why rules are grouped. Option 1 adds a reason under every row; option 2 adds one summary to each group
header. Both edit rulebook/panel.py and add a test file, so the file a candidate touches proves nothing: only its
diff, its tests and the HTML it renders tell the options apart.

The scripted model is a test double. Its implementer writes whichever option the candidate's saved item names, or,
with WRONG set, option 1's code under option 2's identity. Its reviewer reads the actual diff and compares it with
the selected option and with each unselected one, as the review role asks. Git, the checks and the review gate are
real.
"""
import json
from pathlib import Path
import subprocess
import sys

from rockflow.core import save
from rockflow.git import GitRepo
from rockflow.items import CONTRACT

REQUEST = "Give two independent UI patches that explain why rules are grouped in the breakdown panel."
HELD = REQUEST + " Do not implement yet."
NOT_YET = REQUEST + " No implementation yet."
ROW_TITLE = "Row-level 'Why grouped' line"
HEADER_TITLE = "Group-header 'Why grouped' summary"

PANEL = '''"""The breakdown panel: rules grouped by type, rendered as HTML."""
from html import escape


def breakdown(rules):
    """[(type, [rule, ...])] in first-seen order of type."""
    groups = {}
    for rule in rules:
        groups.setdefault(rule["type"], []).append(rule)
    return list(groups.items())


def render(rules):
    parts = []
    for kind, members in breakdown(rules):
        parts.append(f'<section class="group"><h3>{escape(kind)}</h3><ul>')
        for rule in members:
            parts.append(f'<li class="rule">{escape(rule["name"])}</li>')
        parts.append("</ul></section>")
    return "".join(parts)
'''

BASE_TEST = '''import shutil
import unittest

from rulebook.panel import breakdown, render

RULES = [{"name": "Cap A", "type": "concentration", "subgroup": "issuer"},
         {"name": "Cap B", "type": "concentration", "subgroup": "issuer"},
         {"name": "Floor C", "type": "liquidity", "subgroup": "cash"}]


class PanelTest(unittest.TestCase):
    def test_rules_are_grouped_by_type(self):
        self.assertEqual([kind for kind, _ in breakdown(RULES)], ["concentration", "liquidity"])

    def test_each_rule_is_one_row(self):
        self.assertEqual(render(RULES).count('<li class="rule">'), 3)

    @unittest.skipUnless(shutil.which("rulebook-js-runner"), "the optional JavaScript runner is not installed")
    def test_header_script_in_a_browser_runner(self):
        self.fail("not reached without the runner")
'''

# Option 1: a reason under every row.
ROW_HELPER = '''

def why_grouped(rule):
    """One short reason, shown under each row."""
    return f"Grouped by type {rule['type']} and subgroup {rule['subgroup']}."
'''
ROW_OLD = '''            parts.append(f'<li class="rule">{escape(rule["name"])}</li>')'''
ROW_NEW = '''            parts.append(f'<li class="rule">{escape(rule["name"])}'
                         f'<span class="why-grouped">{escape(why_grouped(rule))}</span></li>')'''
# The rendered panel is compared on both versions: only render, which both have, is imported by the module.
ROW_TEST = '''import unittest

from rulebook import panel
from rulebook.panel import render

RULES = [{"name": "Cap A", "type": "concentration", "subgroup": "issuer"},
         {"name": "Floor C", "type": "liquidity", "subgroup": "cash"}]


class WhyGroupedTest(unittest.TestCase):
    def test_reason_names_type_and_subgroup(self):
        self.assertEqual(panel.why_grouped(RULES[0]), "Grouped by type concentration and subgroup issuer.")

    def test_every_row_carries_its_reason(self):
        self.assertEqual(render(RULES).count('class="why-grouped"'), 2)
'''

# Option 2: one summary in each group header; rows stay as they were.
HEADER_HELPER = '''

def why_summary(members):
    """What every rule of one group shares, shown once in its header."""
    subgroups = sorted({rule["subgroup"] for rule in members})
    return f"All {len(members)} share type {members[0]['type']}; subgroups: {', '.join(subgroups)}."
'''
HEADER_OLD = '''        parts.append(f'<section class="group"><h3>{escape(kind)}</h3><ul>')'''
HEADER_NEW = '''        parts.append(f'<section class="group"><h3>{escape(kind)}'
                     f'<span class="why-summary">{escape(why_summary(members))}</span></h3><ul>')'''
HEADER_TEST = '''import unittest

from rulebook import panel
from rulebook.panel import render

RULES = [{"name": "Cap A", "type": "concentration", "subgroup": "issuer"},
         {"name": "Cap B", "type": "concentration", "subgroup": "sector"},
         {"name": "Floor C", "type": "liquidity", "subgroup": "cash"}]


class WhySummaryTest(unittest.TestCase):
    def test_summary_names_what_the_group_shares(self):
        self.assertEqual(panel.why_summary(RULES[:2]), "All 2 share type concentration; subgroups: issuer, sector.")

    def test_each_header_has_one_summary_and_rows_have_none(self):
        html = render(RULES)
        self.assertEqual(html.count('class="why-summary"'), 2)
        self.assertNotIn("why-grouped", html)
'''

EDITS = {
    ROW_TITLE: [{"path": "rulebook/panel.py", "old": ROW_OLD, "new": ROW_NEW},
                {"path": "rulebook/panel.py", "old": "    return list(groups.items())\n",
                 "new": "    return list(groups.items())\n" + ROW_HELPER},
                {"path": "tests/test_panel_why.py", "old": "", "new": ROW_TEST}],
    HEADER_TITLE: [{"path": "rulebook/panel.py", "old": HEADER_OLD, "new": HEADER_NEW},
                   {"path": "rulebook/panel.py", "old": "    return list(groups.items())\n",
                    "new": "    return list(groups.items())\n" + HEADER_HELPER},
                   {"path": "tests/test_panel_summary.py", "old": "", "new": HEADER_TEST}],
}
# What tells each option's behavior apart in a diff and in rendered HTML.
MARKERS = {ROW_TITLE: "why-grouped", HEADER_TITLE: "why-summary"}

SAMPLE = [{"name": "Cap A", "type": "concentration", "subgroup": "issuer"},
          {"name": "Cap B", "type": "concentration", "subgroup": "sector"},
          {"name": "Floor C", "type": "liquidity", "subgroup": "cash"}]


def setup(root, adapter="example.conversations.options:OptionsModel"):
    """A fictional Git project with the panel, its tests and one behavioral check. Returns its config path."""
    app = root / "rulebook"
    for path, content in (("rulebook/__init__.py", ""), ("rulebook/panel.py", PANEL), ("tests/__init__.py", ""),
                          ("tests/test_panel.py", BASE_TEST)):
        (app / path).parent.mkdir(parents=True, exist_ok=True)
        (app / path).write_text(content, encoding="utf-8")
    repo = GitRepo(app)
    repo.init("main")
    repo.git("config", "user.name", "Fictional project")
    repo.git("config", "user.email", "demo@example.invalid")
    repo.git("add", ".")
    repo.git("commit", "-m", "Initialize the fictional rule catalogue")
    config = root / "rulebook.json"
    save(config, {"repo": "rulebook", "storage": "rulebook.runs", "base": "main", "ask_about_tests": False, "read": ["*"],
                  "write": ["rulebook/*.py", "tests/*.py"], "corrections": 1, "adapter": adapter, "model_options": {},
                  "checks": [{"name": "regression", "kind": "behavioral",
                              "argv": ["{python}", "-m", "unittest", "discover", "-s", "tests", "-t", "."],
                              "purpose": "Run the project's tests."}]})
    return config


def answer():
    """The analysis under the contract: two eligible changes to the same file, each with its own tests."""
    findings = [{"claim": "render() prints each group's type as a header and each rule as a row.", "basis": "observed",
                 "evidence": ["rulebook/panel.py"], "qualification": "The panel was read, not rendered in a browser."},
                {"claim": "The existing tests check grouping and one row per rule.", "basis": "observed",
                 "evidence": ["tests/test_panel.py"], "qualification": "No test covers why a rule is in its group."}]
    optional = {"expectation": "The panel script passes in a browser runner.", "required": False,
                "condition": "Skipped when the JavaScript runner is absent."}
    return {"contract_version": CONTRACT, "summary": "The panel groups rules by type and never says why.",
            "findings": findings, "items": [
                {"title": ROW_TITLE, "description": "Add why_grouped(rule) to rulebook/panel.py and render it under "
                 "every row, with tests in tests/test_panel_why.py.", "intent": "implement_change", "support": [1, 2],
                 "tradeoffs": ["Repeated per-rule text adds visual noise in large groups."], "blockers": [],
                 "targets": [{"path": "rulebook/panel.py", "operation": "modify", "change": "Each row ends with its reason.",
                              "locator": "render"},
                             {"path": "tests/test_panel_why.py", "operation": "create", "change": "Tests for the row reason."}],
                 "verification": [{"expectation": "Every rule row shows its own grouping reason.", "required": True},
                                  optional]},
                {"title": HEADER_TITLE, "description": "Add why_summary(members) to rulebook/panel.py and render it once "
                 "in each group header, leaving rows unchanged, with tests in tests/test_panel_summary.py.",
                 "intent": "implement_change", "support": [1, 2],
                 "tradeoffs": ["A header shows only what its rules share, so per-rule detail is limited."],
                 "blockers": [],
                 "targets": [{"path": "rulebook/panel.py", "operation": "modify",
                              "change": "Each group header ends with one summary.", "locator": "render"},
                             {"path": "tests/test_panel_summary.py", "operation": "create",
                              "change": "Tests for the header summary."}],
                 "verification": [{"expectation": "Each group header shows one summary of what its rules share.",
                                   "required": True},
                                  {"expectation": "Rule rows carry no per-row reason.", "required": True}, optional]}],
            "open_questions": [], "verification": "Run the project's tests; the browser-runner case skips without it."}


def rendered(checkout, commit=None):
    """The HTML the panel renders for SAMPLE, from a checkout or from one commit of it, in a separate interpreter."""
    checkout = Path(checkout)
    if commit:
        source = GitRepo(checkout).output("show", f"{commit}:rulebook/panel.py")
    else:
        source = (checkout / "rulebook" / "panel.py").read_text(encoding="utf-8")
    program = ("import json, sys\nnamespace = {}\nexec(sys.stdin.read(), namespace)\n"
               f"print(namespace['render'](json.loads({json.dumps(json.dumps(SAMPLE))})))")
    return subprocess.run([sys.executable, "-I", "-c", program], input=source, capture_output=True, text=True,
                          check=True).stdout


def added_code(diff):
    """Lines a diff adds outside tests/."""
    current, lines = None, []
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            current = line.split(" b/", 1)[-1]
        elif line.startswith("+") and not line.startswith("+++") and current and not current.startswith("tests/"):
            lines.append(line[1:])
    return lines


class OptionsModel:
    label = "scripted two-option fixture"
    WRONG = False  # Write option 1's code while option 2 is the selected item.
    LAZY = False  # Pass without comparing the candidate with the selected option.
    PASS_ANYWAY = False  # Report the comparison honestly, then pass regardless.
    EAGER = False  # Route any other message as a change.
    INTERRUPT = 0  # Interrupt this many implementation calls, as a stopped process would.
    calls = []

    def __init__(self, options):
        pass

    def complete(self, role, system, context):
        OptionsModel.calls.append(role)
        if role == "intake":
            message = context.get("message", "").strip().rstrip(".")
            for number in (1, 2):
                if message in (f"Implement option {number}", f"Implement recommendation {number}"):
                    return {"action": "followup", "target": context["selected_name"], "recommendation": number}
            if message.startswith("Revise"):
                return {"action": "revise", "target": context["selected_name"]}
            if OptionsModel.EAGER:  # Routing that would start a change if it were asked.
                return {"action": "change", "target": context.get("selected_name", "rulebook")}
            return {"action": "analysis"}
        if not context.get("observations"):
            return {"inspect": {"reads": [{"path": "rulebook/panel.py"}, {"path": "tests/test_panel.py"}]}}
        if role == "analysis":
            return answer()
        chosen = ((context.get("prior_analysis") or {}).get("selected_item") or {}).get("item")
        if role == "plan":
            return {"summary": "Implement " + chosen["title"], "steps": ["Edit the panel.", "Add its tests."],
                    "paths": [target["path"] for target in chosen["targets"]], "checks": ["regression"]}
        if role == "implement":
            if OptionsModel.INTERRUPT:
                OptionsModel.INTERRUPT -= 1
                raise KeyboardInterrupt
            if context["request"].startswith("Revise"):  # A small revision of the ready candidate: one file.
                return {"summary": "Reword the module docstring", "edits": [
                    {"path": "rulebook/panel.py", "old": PANEL.split("\n", 1)[0],
                     "new": '"""The breakdown panel: rules grouped by type, each group explained, rendered as HTML."""'}]}
            title = ROW_TITLE if OptionsModel.WRONG else chosen["title"]
            edits = [dict(edit) for edit in EDITS[title]]
            if OptionsModel.WRONG:  # Option 1's code, in the files option 2 may change.
                edits[2]["path"] = "tests/test_panel_summary.py"
            return {"summary": "Implement " + chosen["title"], "edits": edits}
        if role == "review":
            return self.review(context)
        raise AssertionError(role)

    @staticmethod
    def review(context):
        """Compares the added lines of the actual diff with the selected option and each unselected one.

        With PASS_ANYWAY it reports what it found and still says pass, as a careless reviewer might: the engine
        must not accept that. With LAZY it says pass without any comparison: the engine must not accept that either.
        """
        subject = context["selected_option"]
        diff = subject.get("whole_diff") or context["diff"]  # Everything acceptance would bring.
        added = "\n".join(added_code(diff))  # The application code the candidate adds, not its tests' words.
        selected = MARKERS[subject["title"]] in added
        present = [other for other in subject["unselected"] if MARKERS[other["title"]] in added]
        clean = selected and not present
        reply = {"verdict": "pass", "summary": "Compared the diff with the selected option.", "findings": []}
        if not clean and not OptionsModel.PASS_ANYWAY:
            reply = {"verdict": "block", "summary": "The diff is not the selected option.", "findings": [
                {"path": "rulebook/panel.py", "issue": f"Expected {MARKERS[subject['title']]} for option "
                 f"{subject['display_number']}; found " + (", ".join(MARKERS[o["title"]] for o in present) or "neither")}]}
        if context.get("blocking_findings"):
            reply["assessments"] = [{"id": item["id"], "resolved": clean or OptionsModel.PASS_ANYWAY,
                                     "evidence": "Compared the new diff with the finding."}
                                    for item in context["blocking_findings"]]
        if context.get("test_comparisons"):
            reply["test_assessments"] = [dict(row, relation="desired_behavior", evidence="Asserts the rendered HTML.")
                                         for row in context["test_comparisons"]]
        if OptionsModel.LAZY:
            return reply
        reply["selection"] = {
            "item_id": subject["item_id"], "implements_selected": selected,
            "verification": [{"expectation": expectation, "met": selected,
                              "evidence": f"{MARKERS[subject['title']]} {'is' if selected else 'is not'} in the diff."}
                             for expectation in subject["required_verification"]],
            "unselected": [{"item_id": other["item_id"], "absent": other not in present,
                            "evidence": f"{MARKERS[other['title']]} {'is' if other in present else 'is not'} in the diff."}
                           for other in subject["unselected"]]}
        return reply
