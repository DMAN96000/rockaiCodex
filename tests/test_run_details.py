"""What Copy all in the Run panel copies: the whole run in one text, with credentials masked."""
import time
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
        return run_details.text(record, project="Orchard", patch=patch, bundle="RockFlow troubleshooting bundle v1\n",
                                visibility={"regression": "visible", "style": "visible"})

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

    def test_named_credentials_are_masked_in_every_common_form(self):
        secret = "hunter2-Orchard"
        for form in ("token: {}", "token={}", "api_token = {}", "client_secret: {}", "access_key={}", "db_password: {}",
                     "db_password={}", "export DB_PASSWORD={}", "- password: {}", "X-Api-Key: {}", "api key: {}",
                     '"client_secret": "{}"', "'token': '{}'", 'headers["token"] = "{}"', "password: str = '{}'",
                     'if password == "{}":', 'token="{}"', "token = b'{}'", '{{\\"password\\": \\"{}\\"}}', "--password {}",
                     "--token={}", "https://host.example.invalid/x?access_token={}&page=2", "<password>{}</password>",
                     "DB_PASSWORD: {}", "aws_secret_access_key = {}", "postgres://u:p@{}@h.example.invalid/db", "sk_live_{}",
                     "npm_{}", "Authorization: Token {}", "passphrase: {}", "account_key={};next", "token2: {}",
                     'password = "a\\"{}"', "password = 'it\\'s {}'", 'password = "never closed {}',
                     'password = \"\"\"first\n{}\n\"\"\"', "password: two words {}", "password: '{}", "Cookie: a=1; b={}"):
            line = form.format(secret)
            with self.subTest(line=line):
                found = run_details.masked("before\n" + line + "\nafter it")
                self.assertNotIn(secret, found)
                self.assertNotIn("Orchard", found)
                self.assertIn(run_details.MASK, found)
                self.assertTrue(found.startswith("before\n") and found.endswith("\nafter it"), found)
                self.assertEqual(run_details.masked(found), found)
        self.assertNotIn("123456", run_details.masked('{"password": 123456}'))

    def test_code_about_credentials_stays_readable(self):
        code = ("+token = parts[0]\n+password = read_password()\n+tokens = count(words)\n+max_tokens = 4096\n"
                "+def sign_in(password: str, token: Optional[str] = None):\n+    connect(password=password, token=self.token)\n"
                "+token = value.split(':')[1]\n+password = \"\"\n+tokenizer = 'words'\n+token = os.environ['TOKEN']\n")
        self.assertEqual(run_details.masked(code), code)

    def test_a_private_key_is_masked_when_what_is_kept_begins_or_ends_inside_it(self):
        body = [("A1b2" * 16) for _ in range(3000)]
        key = "-----BEGIN PRIVATE KEY-----\n" + "\n".join(body) + "\n-----END PRIVATE KEY-----"
        for output in ("start\n" + key + "\nthe last line", "\n".join(body[:40]) + "\n-----END PRIVATE KEY-----\nthe last line"):
            found = self.text(turn(attempts=[{"number": 1, "summary": "x", "checks": [check(output=output)]}]))
            self.assertNotIn("A1b2A1b2", found)
            self.assertIn("the last line", found)
        opened = self.text(turn(), dict(PATCH, diff="+x\n" * 10 + key))
        self.assertNotIn("A1b2A1b2", opened)
        self.assertIn("RockFlow troubleshooting bundle v1", opened)
        # A header that stands alone in code takes nothing but itself, in its own part too.
        alone = self.text(turn(), dict(PATCH, diff='+HEADER = "-----BEGIN PRIVATE KEY-----"\n+def used():\n+    return 7\n'))
        self.assertIn("+def used():\n+    return 7", alone)
        # One that never ends takes nothing of the parts after it.
        endless = self.text(turn(), dict(PATCH, diff=key[:5000]))
        self.assertNotIn("A1b2A1b2", endless)
        self.assertIn("RockFlow troubleshooting bundle v1", endless)

    def test_a_credential_at_the_cut_is_masked_whole(self):
        secret = "hunter2" * 6
        for shift in range(0, 60, 3):
            diff = "+" + "x" * (run_details.LIMIT - 40 - shift) + "\n+password = \"" + secret + "\"\n" + "+y\n" * 500
            output = "z\n" * 20000 + "password: " + secret + "\n" + "w" * (run_details.OUTPUT * 3 // 4 - 20 - shift)
            found = self.text(turn(attempts=[{"number": 1, "summary": "x", "checks": [check(output=output)]}]), dict(PATCH, diff=diff))
            self.assertNotIn("hunter2", found)

    def test_long_harmless_text_is_masked_quickly(self):
        for text in ("a" * 400000, "a.b-" * 100000, "token" * 80000, "password " * 40000, "://a:" * 80000, "eyJabcdef-" * 40000,
                     "'\"" * 200000, "A1b2" * 100000, ("A1b2" * 16 + "\n") * 6000, "token: " * 50000, "\\" * 400000,
                     "password=" * 40000, "-----END PRIVATE KEY-----\n" * 15000, " " * 400000):
            started = time.monotonic()
            run_details.masked(text)
            self.assertLess(time.monotonic() - started, 5, text[:20])

    def test_the_output_of_a_hidden_check_is_withheld(self):
        """It stays in operator storage: this text is meant for another assistant."""
        private = "PRIVATE HARNESS expected 7"
        def copied(now=None, **row):
            record = turn(attempts=[{"number": 1, "summary": "x", "checks": [check("harness", output=private, error=private, **row)]}])
            return run_details.text(record, project="Orchard", visibility=now)
        # Rows from before the visibility was recorded are read with the project's settings. What is not known to be shown,
        # such as a check the project has renamed or removed since, is withheld.
        for found in (copied(visibility="hidden"), copied({"harness": "hidden"}), copied(), copied({}), copied({"other": "visible"}),
                      copied({"harness": "visible"}, visibility="unknown"), copied({"harness": "visible"}, visibility=None)):
            self.assertNotIn(private, found)
            self.assertIn("Check harness: Failed (4 tests)", found)
            self.assertIn("Output withheld", found)
        for found in (copied(visibility="visible"), copied(visibility="contract-only"), copied({"harness": "visible"})):
            self.assertIn(private, found)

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
