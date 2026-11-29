"""Scripted responses for three named fictional journeys. Never a production adapter."""

ASSESS = ("Look at how this tracker shows what each implementation is waiting on. "
          "Recommend the most useful improvement for someone running the implementation. "
          "Explain why, show the evidence, and flag meaningful tradeoffs.")
IMPLEMENT = "Implement that recommendation and show me it works."
DIRECT = "When an open item is reopened, preserve its original creation date and show when it was reopened."
HISTORY = "Could anything available at intake have flagged the documented dependency earlier?"
TRANSFER = "Use the supported finding to update my tranche reviewer."
UNKNOWN = "Can we establish from intake why R31 was delayed?"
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


def read(*paths):
    return {"inspect": {"reads": [{"path": path} for path in paths]}}


def finding(claim, path, limit):
    return {"claim": claim, "evidence": [path], "qualification": limit}


def assessment(summary, findings, recommendation, tradeoff, verification):
    return dict(summary=summary, findings=findings, recommendation=recommendation,
                tradeoffs=[tradeoff], open_questions=[], verification=verification)


class JourneyModel:
    label = "scripted conversation fixture"

    def __init__(self, options):
        pass

    def complete(self, role, system, context):
        if role == "intake":
            msg = context["message"]
            if msg in (ASSESS, HISTORY, UNKNOWN):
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
                return read("tracker.py", "items.json") if request == ASSESS else read("history.csv")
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
        second = prior and prior["selected_recommendation"].startswith("Mark only missing")
        if second:
            name = "missing-only"
        if transfer and (not prior or "R31" not in str(prior["findings"])
                         or "missing position-cost" not in prior["selected_recommendation"]):
            raise ValueError("Missing evidence, qualification or selected recommendation")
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
                        findings=[])
        raise ValueError("Unexpected fixture call")
