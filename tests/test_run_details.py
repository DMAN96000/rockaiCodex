"""What Copy all in the Run panel copies: the whole run in one text, with credentials masked."""
import unittest

from rockflow.dashboard import run_details


def turn(**run):
    record = dict(id="20260101-000000-abcdef0123", status="blocked", request="Show the total above the list.",
                  error="The review found a problem", **run)
    return dict(id="20260101-000000-abcdef0123", turn={"answers": [{"question": "Which list?", "answer": "The long one."}]},
                run=record, earlier=[], message="Show the total above the list.",
                status=dict(key="stopped", label="Stopped", detail="The review found a problem", live=False))


def check(name="regression", code=1, output="AssertionError: 3 != 4", **more):
    return dict(name=name, code=code, output=output, tests_run=4, **more)


PATCH = {"state": "changes", "label": "Base aaa → checkpoint bbb", "diff": "diff --git a/page.py b/page.py\n+total = 4\n", "reason": ""}


class RunDetailsTests(unittest.TestCase):
    def text(self, record, patch=PATCH):
        return run_details.text(record, project="Orchard", patch=patch, bundle="RockFlow troubleshooting bundle v1\n")

    def test_one_text_holds_the_whole_run(self):
        found = self.text(turn(
            plan={"summary": "Add the total.", "steps": ["Edit page.py"], "paths": ["page.py"]},
            attempts=[{"number": 1, "summary": "First try", "tree": "t1", "checks": [check(output="ValueError: early")]},
                      {"number": 2, "summary": "Second try", "tree": "t2", "checks": [check(), check("style", 0, "fine")],
                       "review": {"verdict": "block", "summary": "Not above the list.", "findings": [
                           {"path": "page.py", "issue": "It is below."}]}}],
            blocker={"reason": "It needs a decision", "action": "Say revise."},
            proof_of_fix={"status": "not_demonstrated", "category": "bug_fix", "reason_code": "passes_on_both",
                          "reason": "Nothing failed before.", "pass_on_both": ["test_page.T.test_total"]}))
        for part in ("Orchard", "Stopped", "The review found a problem", "Show the total above the list.", "Which list?",
                     "The long one.", "Add the total.", "Edit page.py", "+total = 4", "ValueError: early",
                     "AssertionError: 3 != 4", "Not above the list.", "It is below.", "It needs a decision", "Say revise.",
                     "Nothing failed before.", "test_page.T.test_total", "RockFlow troubleshooting bundle v1"):
            self.assertIn(part, found)
        self.assertIn("project code", found)

    def test_a_request_that_stopped_before_a_run_still_says_why(self):
        record = dict(turn(), run=None)
        found = self.text(record, None)
        self.assertIn("The review found a problem", found)
        self.assertIn("Show the total above the list.", found)
        self.assertNotIn("## Plan", found)

    def test_an_exact_patch_that_cannot_be_read_is_said_not_left_out(self):
        found = self.text(turn(), dict(PATCH, state="unavailable", diff="", reason="The base is gone."))
        self.assertIn("The base is gone.", found)

    def test_credentials_are_masked_wherever_they_stand_and_code_stays_readable(self):
        secrets = ("sk-" + "a1B2" * 8, "ghp_" + "A1b2" * 9, "AKIA" + "ABCDEFGH23456789", "hunter2-hunter2", "s3cr3t-value",
                   "eyJhbGciOi.eyJzdWIiOi.c2lnbmF0dXJl", "MIIEpAIBAAKCAQEA", "p4ssw0rd!x", "Zm9vOmJhcg==", "plainword")
        output = "\n".join((
            f"key {secrets[0]} and {secrets[1]} and {secrets[2]}", f'password = "{secrets[3]}"', f"DB_PASSWORD={secrets[4]}",
            f"Authorization: Bearer {secrets[5]}", f"-----BEGIN RSA PRIVATE KEY-----\n{secrets[6]}\n-----END RSA PRIVATE KEY-----",
            f"https://user:{secrets[7]}@host.example.invalid/x", f"Authorization: Basic {secrets[8]}",
            f"'api_key': '{secrets[9]}'"))
        code = "+token = parts[0]\n+password = read_password()\n+tokens = count(words)\n"
        found = self.text(turn(attempts=[{"number": 1, "summary": "x", "checks": [check(output=output)]}], answers=[
            {"question": "Which?", "answer": f"password: {secrets[3]}"}]), dict(PATCH, diff=PATCH["diff"] + code))
        for secret in secrets:
            self.assertNotIn(secret, found)
        self.assertIn(code, found)
        self.assertIn("host.example.invalid/x", found)
        self.assertIn(run_details.MASK, found)

    def test_a_very_long_part_is_cut_and_says_so(self):
        diff = "diff --git a/page.py b/page.py\n" + "+line\n" * 100000
        found = self.text(turn(attempts=[{"number": 1, "summary": "x", "checks": [
            check(output="early\n" * 100000 + "the last line")]}]), dict(PATCH, diff=diff))
        self.assertLess(len(found), 400000)
        self.assertIn("characters left out", found)
        self.assertIn("the last line", found)  # A failure is at the end of its output.

    def test_a_fence_inside_the_text_does_not_end_its_block(self):
        found = self.text(turn(), dict(PATCH, diff="+```\n+still the diff\n"))
        self.assertIn("````diff\n+```\n+still the diff\n````", found)

    def test_an_answer_is_copied_with_its_findings(self):
        record = turn(kind="analysis", analysis={
            "summary": "There are two ways.", "recommendation": "Total first.", "alternatives": ["Total last."], "verification": "Try both.", "open_questions": [], "next_actions": [],
            "findings": [{"claim": "The list is long.", "qualification": "Seen in the code.", "evidence": ["page.py"]}]})
        record["run"]["status"] = "analyzed"
        record["status"].update(key="answered", label="Answered", detail="")
        found = self.text(record, None)
        for part in ("There are two ways.", "The list is long.", "page.py"):
            self.assertIn(part, found)


if __name__ == "__main__":
    unittest.main()
