"""Scripted responses for seven named fictional journeys. Never a production adapter."""

ASSESS = ("Look at how this tracker shows what each implementation is waiting on. "
          "Recommend the most useful improvement for someone running the implementation. "
          "Explain why, show the evidence, and flag meaningful tradeoffs.")
METHOD = ("Review how this tracker decides what each implementation is waiting on. Is the approach sound, "
          "what are its weaknesses, and what experiments would show whether a better method improves it?")
FOLLOW = "Challenge finding 3."
ONLY = "Analysis only. Is the way this tracker decides what each implementation is waiting on defensible?"
UNFOUNDED = "Should this tracker show an owner for each implementation?"
IMPLEMENT = "Implement that recommendation and show me it works."
DIRECT = "When an open item is reopened, preserve its original creation date and show when it was reopened."
HISTORY = "Could anything available at intake have flagged the documented dependency earlier?"
TRANSFER = "Use the supported finding to update my tranche reviewer."
UNKNOWN = "Can we establish from intake why R31 was delayed?"
# Two detailed, implementation-ready UI patches, as a model may write them: a label first, the instruction after a
# location, and a tradeoff or qualification that says "could" or "would". Fictional; tracker_ui does not exist.
PATCH_ONE = ('REPOSITORY CODE CHANGE. In tracker_ui/waiting_panel.py add a helper `summarize_waiting(items)` that '
             'returns, per status, the count of open items and how many have no recorded dependency, and include it in'
             ' the panel payload as `waiting_summary`. Python: call summarize_waiting() from build_panel_payload() and'
             ' add the key; existing keys stay as they are. JavaScript: in the panel script, render waiting_summary as'
             ' a small table above the list and show "Not recorded" when a count is zero. CSS: add a .waiting-summary '
             'rule with a compact grid. Tests: add tests/test_waiting_panel.py with four fixture items that asserts '
             'the counts, the payload key and the fallback text. This does not change grouping membership, the '
             'cascade, saved data, schemas, configuration, warehouse access or production data. Tradeoff: the panel '
             'gets taller, which could push the list below the fold on small screens.')
PATCH_TWO = ('REPOSITORY CODE CHANGE. In tracker_ui/waiting_panel.py add `dependency_badge(item)`, returning the badge'
             " text and CSS class for an item's waiting_on value, and use it in build_panel_payload() so each row "
             'carries `badge`. JavaScript: add a click handler that filters the list to rows with the same badge, and '
             'a Clear link that restores all rows; the filter only runs in the browser and is not saved. CSS: add '
             '.badge and .badge-missing styles. Tests: add tests/test_dependency_badge.py covering an empty value, a '
             'recorded dependency and the payload field. No product decision is needed; grouping, the cascade, saved '
             'data, schemas and configuration are unchanged. Qualification: if waiting_on holds very long text the '
             'badge would need truncation, which the helper handles by cutting it at 40 characters.')
PATCHES = "Propose exactly two independent, implementation-ready UI patches for the waiting panel."
# The shape of a live answer, kept in order with fictional names: qualifications before the options, a title before
# each option's instruction, numbered steps naming Python, JavaScript, CSS and a test file, conditional Node tests, a
# tradeoff after the option, and the model listing option 2's tradeoff as a third option ("Tradeoff for 2: ...").
LIVE_PATCHES = "Give exactly two independent, implementation-ready UI repository patches that explain why rules are grouped."
LIVE_ONE = ("Row-level 'Why grouped' line. This is a repository code change. Edit only tracker_ui/breakdown_panel.py. "
            "1. Add a helper why_grouped(rec, type_label, subgroup) that returns one short sentence naming the type and "
            "subgroup that placed the rule in its group. 2. Modify breakdown_data() to append a sixth payload element, the "
            "why_grouped() text, to each per-rule entry while preserving indexes 0 through 4. 3. In the panel JavaScript, "
            "modify groups() and nested() to read index 5 and render it as a muted line under each row. 4. Add a CSS rule "
            ".why-grouped with a smaller, muted font. 5. Add tests/test_breakdown_why.py with parametrized tests for "
            "why_grouped(), a breakdown_data() compatibility test that asserts indexes 0 through 4 are unchanged, and a "
            "Node-based test of nested() that is skipped if node is absent. Repeated per-rule text adds visual noise in "
            "large groups.")
LIVE_TWO = ("Group-header 'Why grouped' line. This is a repository code change. Edit only tracker_ui/breakdown_panel.py. "
            "1. Add a helper why_fields(rec) that returns the compact fields used for grouping. 2. Modify breakdown_data() "
            "to append those compact fields to each per-rule entry while preserving indexes 0 through 4. 3. In the panel "
            "JavaScript, modify groups() to collect the fields per group, add whySummary(group) to describe what a group's "
            "rules share, and modify html() to render that summary in each group header. 4. Add CSS rules .why-summary "
            "and .why-summary .field. 5. Add tests/test_breakdown_summary.py with tests for why_fields(), a payload "
            "compatibility test for indexes 0 through 4, and Node-based cases for whySummary() that are skipped without "
            "node.")
LIVE_TRADEOFF_TWO = ("Tradeoff for 2: header summaries are derived in JS, which adds client-side complexity, and a header "
                     "shows only what its rules share, so per-rule detail is limited.")


def live_shaped_answer():
    """The live answer as the model returned it: its tradeoff for option 2 listed as a third option."""
    qualified = [
        ("Observed: breakdown_data() returns five elements per rule, read by groups() and nested().",
         "Other callers of the compact per-rule payload were not read."),
        ("Observed: The panel styles rows with plain CSS classes.",
         "Layout was judged from CSS text only. It was not rendered."),
        ("Observed: No existing tests were found for the breakdown panel.", "Node availability was unknown."),
    ]
    return {"summary": "Both alternatives are repository code changes limited to UI code in tracker_ui/breakdown_panel.py. "
                       "Other callers of the compact per-rule payload were not read, layout was not rendered, and Node "
                       "availability was unknown.",
            "findings": [{"claim": claim, "evidence": ["tracker.py"], "qualification": limit} for claim, limit in qualified],
            "recommendation": LIVE_ONE, "alternatives": [LIVE_TWO, LIVE_TRADEOFF_TWO],
            "tradeoffs": ["Repeated per-rule text adds visual noise in large groups.",
                          "Header summaries add JavaScript and show less per-rule detail."],
            "open_questions": [], "verification": "Run the two new test files; the Node cases skip where node is absent."}


def live_contract_answer():
    """The same live answer as a model writes it under the analysis contract: two items, each with its own tradeoff,
    targets and verification. The tradeoff the older shape listed as a third option stays inside item 2."""
    from rockflow.items import CONTRACT
    older = live_shaped_answer()
    findings = [dict(item, claim=item["claim"].split(": ", 1)[1], basis="observed") for item in older["findings"]]
    node = {"expectation": "The Node cases pass where node is installed.", "required": False,
            "condition": "Skipped when node is absent."}

    def item(text, tradeoffs, test, change):
        title = text.split(". ", 1)[0]
        return {"title": title, "description": text, "intent": "implement_change", "support": [1, 2, 3],
                "tradeoffs": tradeoffs, "blockers": [],
                "targets": [{"path": "tracker.py", "operation": "modify", "change": change}],
                "verification": [{"expectation": test, "required": True}, node]}

    return {"contract_version": CONTRACT, "summary": older["summary"], "findings": findings,
            "items": [item(LIVE_ONE, [older["tradeoffs"][0]], "Each row carries its own grouping reason.",
                           "Each rendered row ends with its own reason."),
                      item(LIVE_TWO, [older["tradeoffs"][1], LIVE_TRADEOFF_TWO.split(": ", 1)[1]],
                           "Each group header states what its rules share.",
                           "Each group header states what its rules share.")],
            "open_questions": [], "verification": older["verification"]}


VIEW = '''    return f"{item['title']} | {item['status']}"'''
WAIT_VIEW = '''    waiting = item.get("waiting_on") or "Not recorded"
    return f"{item['title']} | {item['status']} | Waiting on: {waiting}"'''
REOPEN_VIEW = '''    label = f" | Reopened {item['reopened']}" if item.get("reopened") else ""
    return f"{item['title']} | {item['status']}{label}"'''
FEED_RULE = '''        elif (row["rule_type"] == "concentration" and row["denominator"].strip().lower() == "book value"
              and "position-cost feed requested and missing" in row["additional_details"].lower()):
            disposition = "internal dependency check"
            comment = "Confirm availability of the position-cost feed before coding."
'''


def selection_account(context, implements=True, met=True, absent=True):
    """A scripted reviewer's comparison with the selected option, when the engine supplies one: {} otherwise.

    Fixtures that are not about which option was implemented give a plain account. The two-option journey's
    reviewer reads the diff instead (example.conversations.options).
    """
    subject = context.get("selected_option")
    if not subject:
        return {}
    return {"selection": {
        "item_id": subject["item_id"], "implements_selected": implements,
        "verification": [{"expectation": expectation, "met": met, "evidence": "Scripted: the diff and checks."}
                         for expectation in subject["required_verification"]],
        "unselected": [{"item_id": other["item_id"], "absent": absent, "evidence": "Scripted: not in the diff."}
                       for other in subject["unselected"]]}}


def read(*paths):
    return {"inspect": {"reads": [{"path": path} for path in paths]}}


def finding(claim, path, limit):
    return {"claim": claim, "evidence": [path], "qualification": limit}


def assessment(summary, findings, recommendation, tradeoff, verification):
    return dict(summary=summary, findings=findings, recommendation=recommendation,
                tradeoffs=[tradeoff], open_questions=[], verification=verification)


def comply(reply, system):
    """What a compliant model adds when the engine asks a guided analysis for its evidence structure: each finding's
    basis, read from its label, and the findings behind each option (all of them, unless the script says)."""
    if "Evidence structure." not in system or not isinstance(reply, dict) or "findings" not in reply:
        return reply
    reply = dict(reply, findings=[dict(item) for item in reply["findings"]])
    for item in reply["findings"]:
        label = item["claim"].split(":", 1)[0].strip("*_ ").lower()
        item.setdefault("basis", {"assumed": "assumed", "assumption": "assumed", "inferred": "inferred"}.get(label, "observed"))
    every = list(range(1, len(reply["findings"]) + 1))
    reply.setdefault("support", [list(every) for _ in range(1 + len(reply.get("alternatives", [])))])
    return reply


# What the scripted model proposes for each option it writes, under the analysis contract. An option not listed is
# proposed for discussion. Targets and verification are data: RockFlow decides what each item permits.
SHOW = "Show Waiting on beside each item so the lead can see the next dependency."
MARK = "Mark only missing dependencies in the list and keep populated rows compact."
OWNER = "Add an owner column to view() in tracker.py."
PLANS = {
    SHOW: ("implement_change", [("tracker.py", "modify", "view() shows Waiting on with the recorded dependency, or "
                                                       "Not recorded when it is empty.")],
           [("Every row shows Waiting on, with Not recorded for an empty dependency.", True)]),
    MARK: ("implement_change", [("tracker.py", "modify", "view() appends Waiting on: Not recorded only when the "
                                                       "dependency is empty.")],
           [("Rows with a recorded dependency are unchanged; only empty ones are marked Not recorded.", True)]),
    OWNER: ("implement_change", [("tracker.py", "modify", "view() appends the owner of each item.")],
            [("Every row shows its owner.", True)]),
    "Collect dated dependency notes.": ("collect_evidence", [], []),
}


def contract_item(text, tradeoff, support, plans=PLANS):
    """One contract item for an option the script wrote as text."""
    intent, targets, checks = plans.get(text, ("discuss_or_clarify", [], []))
    title, _, rest = text.partition(". ")
    item = {"title": title.rstrip(".") or text[:60], "description": text, "intent": intent, "support": list(support),
            "tradeoffs": [tradeoff] if tradeoff else [], "blockers": []}
    if intent == "implement_change" or targets or checks:
        item["targets"] = [{"path": path, "operation": operation, "change": change} for path, operation, change in targets]
        item["verification"] = [{"expectation": expectation, "required": required} for expectation, required in checks]
    return item


def to_contract(reply, plans=PLANS):
    """A reply the script wrote in the older shape, as a compliant model writes it under the analysis contract.

    Each finding's basis is read from its label (as comply() does), each option becomes one item with its own
    tradeoff and support, and each open question is typed. Replies already in the contract shape are unchanged.
    """
    if not isinstance(reply, dict) or "contract_version" in reply or "inspect" in reply:
        return reply
    from rockflow.items import CONTRACT
    if "question" in reply:
        return {"contract_version": CONTRACT, "question": reply["question"]}
    findings = [dict(item) for item in reply["findings"]]
    for item in findings:
        label = item["claim"].split(":", 1)[0].strip("*_ ").lower()
        item.setdefault("basis", {"assumed": "assumed", "assumption": "assumed", "inferred": "inferred"}.get(label, "observed"))
    options = [reply["recommendation"], *reply.get("alternatives", [])]
    support = reply.get("support") or [list(range(1, len(findings) + 1)) for _ in options]
    tradeoffs = list(reply.get("tradeoffs", [])) + [None] * len(options)
    questions = [{"text": text, "kind": "experiment" if text.lower().startswith("experiment") else
                  "evidence" if text.lower().startswith(("obtain", "collect")) else "question"}
                 for text in reply.get("open_questions", [])]
    return {"contract_version": CONTRACT, "summary": reply["summary"], "findings": findings,
            "items": [contract_item(text, tradeoff, numbers, plans)
                      for text, tradeoff, numbers in zip(options, tradeoffs, support)],
            "open_questions": questions, "verification": reply["verification"]}


def answer_for(reply, system, plans=PLANS):
    """The reply a compliant model gives for this system prompt: the contract shape for a contract run."""
    from rockflow.items import CONTRACT
    if '"contract_version":"' + CONTRACT + '"' in system:
        return to_contract(reply, plans)
    return comply(reply, system)


class JourneyModel:
    label = "scripted conversation fixture"

    def __init__(self, options):
        pass

    def complete(self, role, system, context):
        reply = self._complete(role, system, context)
        return answer_for(reply, system) if role == "analysis" else reply

    def _complete(self, role, system, context):
        if role == "intake":
            msg = context["message"]
            if msg in (METHOD, ONLY):  # ONLY arrives here only to choose guidance: its action is already fixed.
                return {"action": "analysis", "guidance": ["methodology-review"]}
            if msg in (ASSESS, HISTORY, UNKNOWN, FOLLOW, UNFOUNDED):
                return {"action": "analysis"}
            if msg == DIRECT:
                return {"action": "change", "target": context["selected_name"]}
            if msg in (TRANSFER, IMPLEMENT):
                return {"action": "followup", "target": "tranche" if msg == TRANSFER else context["selected_name"],
                        "recommendation": 1}
            if "second recommendation" in msg.lower() and len(context["recommendations"]) >= 2:
                return {"action": "followup", "target": context["selected_name"], "recommendation": 2}
            return {"question": "Which displayed recommendation should I implement?"}
        request = context["request"]
        if role == "analysis":
            if not context["observations"]:
                return (read("tracker.py", "items.json") if request in (ASSESS, METHOD, FOLLOW, ONLY, UNFOUNDED)
                        else read("history.csv"))
            if request == UNFOUNDED:  # Nothing read supports it: the one finding is an assumption.
                return assessment("Nothing in the tracker says who reads this view.",
                                  [finding("Assumed: Every implementation has an owner who reads this view.", "tracker.py",
                                           "No owner is stored or shown anywhere in the files read.")],
                                  "Add an owner column to view() in tracker.py.",
                                  "Every row gets longer for a reader who may not exist.",
                                  "Ask the people who run implementations whether they use this view.")
            if request == FOLLOW:
                carried = context.get("follow_up") or {}
                if (carried.get("focus") or {}).get("items") != [{"kind": "finding", "number": 3}]:
                    raise ValueError("The follow-up did not receive the finding it points at")
                earlier = carried["analyses"][0]["findings"][2]
                return assessment(
                    "Finding 3 of the earlier review still holds: create() writes an empty dependency by default.",
                    [finding("Observed: create() stores an empty string when no dependency is given.", "tracker.py",
                             "Read again for this follow-up. The earlier limit still applies: " + earlier["qualification"])],
                    "Keep finding 3 as it stands until another writer of the field is found.",
                    "The ambiguity stays in the review until that search is done.",
                    "Search for other code that sets waiting_on.")
            if request in (METHOD, ONLY):
                if "Methodology review." not in system:
                    raise ValueError("The methodology guidance did not reach the analysis role")
                result = assessment(
                    "The tracker records one free-text dependency per item and never shows it. The main weakness "
                    "is that an empty value cannot tell no blocker from a blocker nobody recorded.",
                    [finding("Observed: The view prints only title and status.", "tracker.py",
                             "Changes if another view prints the dependency."),
                     finding("Observed: Harbor rollout records Client sign-off and North rollout records nothing.",
                             "items.json", "Two sample rows; they do not show how often the value is empty."),
                     finding("Inferred: An empty value is ambiguous, because create() writes an empty string by default.",
                             "tracker.py", "Does not hold if another writer always fills the field."),
                     finding("Assumed: A lead reads this list to decide which dependency to chase next.", "tracker.py",
                             "If the list is only an archive, the hidden dependency matters less.")],
                    "Show Waiting on beside each item so the lead can see the next dependency.",
                    "Every row gets longer, including rows with nothing to chase.",
                    "Run Experiment 1 on a larger sample of items before choosing a display.")
                result["alternatives"] = ["Mark only missing dependencies in the list and keep populated rows compact."]
                # A guided review records each finding's basis and the findings behind each option.
                for item, basis in zip(result["findings"], ("observed", "observed", "inferred", "assumed")):
                    item["basis"] = basis
                result["support"] = [[1, 4], [3]]
                result["tradeoffs"].append("A recorded dependency stays hidden, so the lead must open the item to see it.")
                result["open_questions"] = [
                    "Experiment 1: Does marking only missing dependencies hide what a lead needs? Compare both displays "
                    "on the same items. Measure the share of open items whose next dependency is visible. A difference "
                    "of one item in ten would matter. The repository holds two sample rows, so this needs a larger export.",
                    "Should an empty dependency mean none, or not recorded?"]
                return result
            if request == ASSESS:
                result = assessment(
                    "The tracker stores a dependency but omits it from the implementation view.",
                    [finding("Harbor rollout records Client sign-off.", "items.json", "North has no recorded value."),
                     finding("The view prints only title and status.", "tracker.py", "Source inspection only.")],
                    "Show Waiting on beside each item so the lead can see the next dependency.",
                    "A blank field cannot distinguish no blocker from an unrecorded blocker.",
                    "Check populated, legacy and newly created rows.")
                result["alternatives"] = ["Mark only missing dependencies in the list and keep populated rows compact."]
                return result
            if request == UNKNOWN:
                return assessment("Insufficient evidence to explain R31's delay.", [],
                                  "Collect dated dependency notes.", "Retrospective recollections may be inaccurate.",
                                  "Look for records dated at intake.")
            return assessment("An explicit missing-feed note was available at intake for R17.", [
                finding("R17 requested the missing position-cost feed on 2024-01-02 and closed on 2024-07-22.",
                        "history.csv", "The note predates closure; it does not establish sole cause."),
                finding("R23 had the feed at intake and cleared in 14 days.", "history.csv", "One comparator."),
                finding("R31 stayed open over six months with no cause recorded.", "history.csv",
                        "Its delay cannot be attributed to the feed.")],
                "Flag explicit missing position-cost feed evidence on book-value concentration rules for internal review.",
                "Book value alone would also flag the quick comparator.",
                "Check the explicit missing, available and unknown cases independently.")
        direct = request == DIRECT
        transfer = request == TRANSFER
        path = "reviewer.py" if transfer else "tracker.py"
        name = "tranche" if transfer else ("reopened" if direct else "waiting")
        if role in ("plan", "implement") and not context["observations"]:
            return read("reviewer.py", "template.py") if transfer else read("tracker.py", "items.json")
        prior = context.get("prior_analysis")
        second = prior and prior.get("selected_recommendation", "").startswith("Mark only missing")
        if second:
            name = "missing-only"
        # Into another project only the selected option's findings are carried, as evidence: never the option itself.
        if transfer and (not prior or "R31" not in str(prior["findings"]) or "selected_recommendation" in prior
                         or "missing position-cost" not in str((prior.get("transferred_evidence") or {}).get("linked_findings"))):
            raise ValueError("Missing carried evidence or qualification, or an option carried into another project")
        if role == "plan":
            return dict(summary=request, steps=["Update the inspected behavior and exercise the protected fixture."],
                        paths=[path], checks=[name])
        if role == "implement":
            if transfer:
                anchor = "        results.append("
                changes = [(anchor, FEED_RULE + anchor)]
                summary = "Flag explicit missing-feed notes for internal review and retain source rows."
            elif direct:
                changes = [('item.update(status="open", created=today)', 'item.update(status="open", reopened=today)'),
                           (VIEW, REOPEN_VIEW)]
                summary = "Preserve creation dates and display the reopen date."
            elif second:
                changes = [(VIEW, '''    marker = "" if item.get("waiting_on") else " | Waiting on: Not recorded"
    return f"{item['title']} | {item['status']}{marker}"''')]
                summary = "Mark only unrecorded dependencies."
            else:
                changes = [(VIEW, WAIT_VIEW)]
                summary = "Show the recorded dependency or Not recorded for each implementation."
            return {"summary": summary, "edits": [dict(path=path, old=a, new=b) for a, b in changes]}
        if role == "review" and path in context["diff"] and any(
            check["name"] == name and check["tests_run"] > 0 and check["code"] == 0 for check in context["checks"]
        ):
            return dict(verdict="pass", summary="Scripted reviewer checked the diff path and executed test evidence.",
                        findings=[], **selection_account(context))
        raise ValueError("Unexpected fixture call")
