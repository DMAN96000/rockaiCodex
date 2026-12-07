"""Print what a user does and what the dashboard shows, step by step, on the two fictional workflow projects.

    python tests/workflow_audit.py              every scenario
    python tests/workflow_audit.py A F G        only these
    python tests/workflow_audit.py --proof DIR  write the source-only before-and-after pair to DIR and stop

Run separately, with Streamlit installed (--proof needs only the standard library); it is not a test and asserts nothing. It drives the dashboard with
Streamlit's AppTest, so it shows the page a browser would receive without a browser or a server. Model replies
are scripted (tests/workflow_apps.py); Git, the unittest runs on the local runner, approvals and acceptance are
real, inside a temporary directory. It says nothing about a live model, a hosted dashboard or another runner.

Each HUMAN STEP is one thing a person does. The lines under it are the text the page then shows, the actions it
offers, the message box's hint, and the run record. TALLY counts the steps and the execution approvals.
"""
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
os.environ.setdefault("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")

import workflow_apps as apps  # noqa: E402
from rockflow.git import GitRepo  # noqa: E402
from rockflow.workspace import RUNNER, Workspace  # noqa: E402

FEATURE = apps.INITIATIVES["feature_on_existing"]
ACTIONS = ("test-review-", "review-", "continue-", "accept-", "do-", "rail-decision")


class Session:
    def __init__(self, name, model, **options):
        self.name, self.model, self.steps, self.approvals = name, model, 0, 0
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "demo"
        self.ws = Workspace(apps.create(self.root, **options))
        os.environ["ROCKFLOW_DASHBOARD_HOME"] = str(self.ws.home)
        self.patch = patch("rockflow.conversation.load_model", return_value=model)
        self.patch.start()
        print(f"\n{'=' * 100}\n{name}\n{'=' * 100}")
        from streamlit.testing.v1 import AppTest
        self.at = AppTest.from_file(str(ROOT / "rockflow" / "dashboard" / "app.py"), default_timeout=60)
        self.at.run()

    def close(self):
        self.patch.stop()
        self.temp.cleanup()

    def human(self, text):
        self.steps += 1
        print(f"\n  HUMAN STEP {self.steps}: {text}")

    def settle(self):
        assert RUNNER.wait(120), "task did not finish"
        self.at.run()
        for error in self.at.exception:
            print("    [exception]", error.value)
        self.show()

    def project(self, name):
        self.human(f"select project {name}")
        self.button(key=f"project-tab-{name}").click().run()
        self.repo = GitRepo(self.root / name)
        self.base = self.repo.head("main")
        self.show()

    def button(self, label=None, key=None, prefix=None):
        found = [b for b in self.at.button if (label is None or b.label == label) and (key is None or b.key == key)
                 and (prefix is None or (b.key or "").startswith(prefix))]
        assert found, f"the page offers no {label or key or prefix}"
        return found[0]

    def offers(self, prefix):
        return [b for b in self.at.button if (b.key or "").startswith(prefix)]

    def say(self, text):
        self.human(f"type: {text!r}")
        self.at.chat_input(key="composer").set_value(text).run()
        self.settle()

    def click(self, why, **how):
        self.human(f"click: {why}")
        self.button(**how).click().run()
        self.settle()

    def approve_while_asked(self):
        while self.offers("test-review-"):
            self.approvals += 1
            self.click("Approve this candidate to run checks", prefix="test-review-")

    def run(self):
        chat = self.at.session_state["conversation"] if "conversation" in self.at.session_state else None
        turns = self.ws.view(chat)["turns"] if chat else []
        return (turns[-1].get("run") or {}) if turns else {}

    def show(self):
        seen = []

        def walk(node):
            for child in getattr(node, "children", {}).values():
                kind = getattr(child, "type", "")
                if kind in ("markdown", "caption", "warning", "error", "html"):
                    value = " ".join((child.proto.body if kind == "html" else child.value).split()).replace("\\", "")
                    wanted = kind != "html" or "rf-question" in value
                    if value and wanted and value not in seen and not value.startswith("<style>"):
                        seen.append(value)
                        print(f"    [{kind}] {value[:700]}")
                elif kind == "code":
                    files = [line[6:] for line in child.value.splitlines() if line.startswith("+++ b/")]
                    print(f"    [diff] {len(child.value.splitlines())} lines; files: {files}")
                walk(child)

        walk(self.at.main)
        print(f"    [actions] {[b.label for b in self.at.button if (b.key or '').startswith(ACTIONS)]}"
              f"  [message box] {self.at.chat_input(key='composer').placeholder!r}")
        run = self.run()
        if run:
            checks = [(c["tree"][:8], c["code"]) for a in run.get("attempts", []) for c in a.get("checks", [])]
            print(f"    [record] status={run.get('status')} verification={run.get('verification')} "
                  f"proof={(run.get('proof_of_fix') or {}).get('status')} candidate checks (tree, exit)={checks} "
                  f"target unchanged={self.repo.head('main') == self.base}")

    def tally(self):
        calls = {role: self.model.calls.count(role) for role in sorted(set(self.model.calls))}
        print(f"\n  TALLY {self.name.split(':')[0]}: human steps={self.steps}, execution approvals={self.approvals}, "
              f"final={self.run().get('status')}, scripted model calls={calls}")


def direct(s):
    s.project("metrics-board")
    s.say(apps.METRICS["request"])
    s.approve_while_asked()
    if s.offers("review-"):
        s.click("Review and accept…", prefix="review-")
        s.click("Accept … into main", prefix="accept-open")
        s.click("confirm the acceptance", prefix="accept-confirm")
        print("    target now at the candidate commit:", s.repo.head("main") == s.run().get("commit"))


def recommendation(s):
    s.project("initiatives-tracker")
    s.say(apps.INITIATIVES["question"])
    s.click("Implement option 1", label="Implement option 1")
    s.approve_while_asked()


def request(project, text, *more):
    def steps(s):
        s.project(project)
        s.say(text)
        for line in more:
            s.say(line)
        s.approve_while_asked()
    return steps


def missing_then_continue(s):
    s.project("metrics-board")
    s.say(apps.METRICS["request"])
    if s.offers("continue-"):
        before = len(s.model.calls)
        s.click("Continue", prefix="continue-")
        print("    scripted model calls spent by Continue:", len(s.model.calls) - before)


SCENARIOS = {
    "A": ("Metrics, direct request, evidence setup registered", direct, {}, {}),
    "B": ("Initiatives, selected recommendation, evidence setup registered", recommendation, {}, {}),
    "C": ("Initiatives, a recommendation whose files omit the example file", recommendation,
          dict(targets_cases=False), {}),
    "D": ("Metrics, fix request, evidence setup MISSING (and Continue, when offered)", missing_then_continue, {},
          dict(harness=False)),
    "E": ("Initiatives, feature wording, evidence setup MISSING", request("initiatives-tracker", FEATURE), {},
          dict(harness=False)),
    "F": ("Metrics, revised candidate: a wrong change, corrected after its approved check fails",
          request("metrics-board", apps.METRICS["request"]), dict(fix="wrong_then_right"), {}),
    "G": ("Initiatives, a run that really fails: no revision fixes the defect",
          request("initiatives-tracker", apps.INITIATIVES["request"]), dict(fix="wrong"), {}),
    "H": ("Metrics, unclear request", request("metrics-board", apps.METRICS["unclear"],
                                              "Ignore upper and lower case in the team name."), {}, {}),
    "I": ("Metrics, text typed at the approval instead of approving",
          request("metrics-board", apps.METRICS["request"], "Also ignore spaces around the team name."), {}, {}),
    "J": ("Metrics, the approved check passes and the independent review then asks for a correction",
          request("metrics-board", apps.METRICS["request"]), dict(fix="review_fix"), {}),
    "L": ("Initiatives, feature wording, evidence setup registered", request("initiatives-tracker", FEATURE), {}, {}),
    "M": ("Metrics, the recorded example never failed: an unverified fix",
          request("metrics-board", apps.METRICS["request"]), dict(example="passing_example"), {}),
}


def main(keys):
    print("Scripted model replies; real Git and unittest runs on the local runner; Streamlit AppTest, not a browser "
          "and not a hosted dashboard.")
    for key in keys or SCENARIOS:
        title, steps, model, options = SCENARIOS[key]
        session = Session(f"{key}: {title}", apps.AppModel(**model), **options)
        try:
            steps(session)
        except AssertionError as exc:
            print("  !! stopped:", exc)
        finally:
            session.tally()
            session.close()


def proof(directory):
    """The two plain directories a host uses to try another command runner. Nothing runs here."""
    for label, path in apps.write_proof(directory).items():
        print(f"{label}: {path}")
    name = "test_" + apps.METRICS["example"]["id"]
    print("In each directory run: <python> " + " ".join(apps.PROOF_ARGV))
    print(f"Expected: original-with-example exits 1 and reports {name} FAIL; candidate exits 0 and reports it ok.")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--proof"]:
        proof(sys.argv[2])
    else:
        main(sys.argv[1:])
