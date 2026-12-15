"""The two-option journey: option 1 and option 2 edit the same UI file, and only option 2's behavior may arrive.

Selection is made through the public conversation (a typed message, and a button's binding in a separate run).
The candidate's diff, tests and rendered HTML prove which option was implemented; a candidate that implements the
other option under option 2's identity is never acceptable. Model replies are scripted; Git, checks, review gating
and acceptance status are real.
"""
import contextlib
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
import unittest

from fixture_review import approve_scripted_candidates
from unittest.mock import patch

from rockflow import items
from rockflow.__main__ import main
from rockflow.conversation import Conversation, project
from rockflow.core import load, save
from rockflow.dashboard import view as V
from rockflow.git import GitRepo
from rockflow.troubleshooting import EFFECTIVE_DIFF, PRIOR_DIFF
from example.conversations import options
from example.conversations.options import HEADER_TITLE, NOT_YET, REQUEST, ROW_TITLE, OptionsModel, rendered


class OptionsJourneyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        approve_scripted_candidates(self, self.root)
        self.config = options.setup(self.root)
        self.repo = GitRepo(self.root / "rulebook")
        self.base = self.repo.head("main")
        for flag, value in (("WRONG", False), ("LAZY", False), ("PASS_ANYWAY", False), ("EAGER", False), ("INTERRUPT", 0)):
            setattr(OptionsModel, flag, value)
        OptionsModel.calls = []
        self.addCleanup(setattr, OptionsModel, "calls", [])
        for flag in ("WRONG", "LAZY", "PASS_ANYWAY", "EAGER"):
            self.addCleanup(setattr, OptionsModel, flag, False)
        self.addCleanup(setattr, OptionsModel, "INTERRUPT", 0)

    # ------------------------------------------------------------------ helpers
    def talk(self, message, *, code=0, fresh=False, session="conversation"):
        args = ["--session", str(self.root / session), "--config", str(self.config), "talk"]
        if fresh:
            args.append("--new")
        args.append(message)
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            status = main(args)
        if code is not None:
            self.assertEqual(status, code, output.getvalue())
        return output.getvalue()

    def current(self, session="conversation"):
        directory = self.root / session
        turn = load(directory / load(directory / "current.json")["turn"] / "run.json")
        return load(self.root / "rulebook.runs" / "runs" / turn["run"] / "run.json")

    def answered(self, message=REQUEST, session="conversation"):
        self.talk(message, session=session)
        state = self.current(session)
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        return state

    def option_2(self, state):
        return items.item_at(items.checked(state), 2)

    def diff(self, run):
        return self.repo.output("diff", self.base, run["commit"])

    def assert_destination_unchanged(self):
        self.assertEqual(self.repo.head("main"), self.base)
        self.assertEqual(self.repo.git("status", "--porcelain"), b"")

    def assert_option_2_only(self, run, files=("rulebook/panel.py", "tests/test_panel_summary.py")):
        """Option 2's diff, tests and behavior are in the candidate; option 1's are not."""
        code = "\n".join(options.added_code(self.diff(run)))  # What the candidate adds outside its tests.
        self.assertIn("def why_summary(members):", code)
        self.assertIn('class="why-summary"', code)
        self.assertNotIn("why_grouped", code)
        self.assertNotIn("why-grouped", code)
        self.assertNotIn("tests/test_panel_why.py", self.diff(run))
        self.assertEqual(sorted(run["files_modified"]), list(files))  # This candidate's own layer.
        html = rendered(self.root / "rulebook", run["commit"])
        self.assertEqual(html.count('<span class="why-summary">All 2 share type concentration; subgroups: issuer, '
                                    'sector.</span>'), 1)
        self.assertEqual(html.count('class="why-summary"'), 2)  # One per group header.
        self.assertEqual(html.count('<li class="rule">'), 3)
        self.assertNotIn("why-grouped", html)  # Option 1's behavior: absent.
        self.assertNotIn("why-summary", rendered(self.root / "rulebook", self.base))  # The base had neither.
        checks = run["attempts"][-1]["checks"]
        self.assertEqual([(row["name"], row["code"], row["tests_run"], row["tests_skipped"]) for row in checks],
                         [("regression", 0, 5, 1)])
        # The optional browser-runner case is reported as skipped, never as passed.
        self.assertEqual(V.checks_summary(run), "4 passed, 1 skipped")
        self.assertIn("1 test skipped in regression.", V.caveats(run))

    # ------------------------------------------------------------------ the journey
    def test_typed_option_2_implements_the_group_header_and_not_the_row_reason(self):
        state = self.answered()
        published = items.checked(state)
        self.assertEqual([(entry["number"], items.by_id(published, entry["item"])["title"],
                           items.by_id(published, entry["item"])["effective_action"]) for entry in published["display"]],
                         [(1, ROW_TITLE, "implement_change"), (2, HEADER_TITLE, "implement_change")])
        # Showing the answer started nothing.
        self.assertNotIn("plan", OptionsModel.calls)
        self.assertFalse(self.repo.output("branch", "--list", "rockflow/*"))
        shown = V.option_actions({"run": state, "turn": {}})
        self.assertEqual([item["button"] for item in shown], ["Implement option 1", "Implement option 2"])
        # The conversation's tooltip names the files each option may change, as Details does.
        self.assertEqual([V.option_note(item).split("\n\n")[1] for item in shown],
                         ["Files: rulebook/panel.py, tests/test_panel_why.py",
                          "Files: rulebook/panel.py, tests/test_panel_summary.py"])
        self.talk("Implement option 2")
        run = self.current()
        self.assertEqual(run["status"], "ready", run.get("error"))
        chosen = run["trigger"]["prior_analysis"]["selected_item"]
        self.assertEqual((chosen["item_id"], chosen["display_number"], chosen["digest"], chosen["binding"]["origin"]),
                         (self.option_2(state)["id"], 2, published["digest"], "typed"))
        self.assertEqual([other["title"] for other in chosen["unselected"]], [ROW_TITLE])
        self.assert_option_2_only(run)
        review = run["attempts"][-1]["review"]
        self.assertEqual((review["verdict"], review["selection"]["item_id"], review["selection"]["implements_selected"]),
                         ("pass", chosen["item_id"], True))
        self.assertEqual([(row["item_id"], row["absent"]) for row in review["selection"]["unselected"]],
                         [(items.item_at(published, 1)["id"], True)])
        self.assertEqual([row["expectation"] for row in review["selection"]["verification"]],
                         ["Each group header shows one summary of what its rules share.",
                          "Rule rows carry no per-row reason."])
        self.assert_destination_unchanged()  # Before acceptance, the destination has not moved.
        engine = project(self.config, model=True)
        self.assertTrue(engine.acceptance_status(run["id"])["eligible"])
        # Declining: the operator moves on to something else. The candidate stays unaccepted and the base unchanged.
        self.talk("What else could explain the grouping?", fresh=True)
        self.assert_destination_unchanged()
        self.assertEqual(engine.status(run["id"]).get("acceptance"), None)

    def test_option_2_from_a_button_in_a_separate_run_is_the_same_change(self):
        typed = self.answered()
        self.talk("Implement option 2")
        by_typing = self.current()
        conversation = Conversation(self.root / "dashboard-session")
        conversation.send(REQUEST, self.config)
        state = self.current("dashboard-session")
        self.assertNotEqual(state["id"], typed["id"])
        button = V.option_actions({"run": state, "turn": {}})[1]  # What the dashboard's button carries.
        self.assertEqual((button["button"], button["selection"]["origin"]), ("Implement option 2", "button"))
        conversation.send(button["message"], self.config, selection=button["selection"])
        run = self.current("dashboard-session")
        self.assertEqual(run["status"], "ready", run.get("error"))
        chosen = run["trigger"]["prior_analysis"]["selected_item"]
        self.assertEqual(chosen["binding"], button["selection"])  # Saved exactly as the button showed it.
        self.assertEqual(chosen["item_id"], self.option_2(state)["id"])
        self.assertEqual(set(chosen["binding"]), set(by_typing["trigger"]["prior_analysis"]["selected_item"]["binding"]))
        self.assert_option_2_only(run)
        self.assertEqual(self.diff(run), self.diff(by_typing))  # The same change, by either entry.
        self.assert_destination_unchanged()

    def test_a_restart_resumes_the_selected_option(self):
        state = self.answered()
        OptionsModel.INTERRUPT = 1  # The process stops while the change is being written.
        self.talk("Implement option 2", code=None)
        stopped = self.current()
        self.assertEqual(stopped["status"], "interrupted")
        saved = stopped["trigger"]["prior_analysis"]["selected_item"]
        self.assert_destination_unchanged()
        self.talk("continue")  # A new process, reading only the records.
        run = self.current()
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertNotEqual(run["id"], stopped["id"])
        self.assertEqual(run["trigger"]["prior_analysis"]["selected_item"], saved)  # The binding survived intact.
        self.assertEqual(saved["item_id"], self.option_2(state)["id"])
        self.assert_option_2_only(run)
        self.assert_destination_unchanged()

    def test_a_restart_refuses_a_saved_selection_whose_alternatives_were_altered(self):
        self.answered()
        OptionsModel.INTERRUPT = 1
        self.talk("Implement option 2", code=None)
        stopped = self.current()
        path = self.root / "rulebook.runs" / "runs" / stopped["id"] / "run.json"
        record = load(path)
        record["trigger"]["prior_analysis"]["selected_item"]["unselected"] = []  # Nothing left for review to rule out.
        save(path, record)
        self.talk("continue", code=None)
        run = self.current()
        self.assertEqual((run["status"], run.get("failure_category")), ("blocked", "integrity"))
        self.assertNotIn("plan", OptionsModel.calls[OptionsModel.calls.index("implement"):])
        self.assert_never_acceptable(run)

    def test_both_held_phrasings_describe_options_and_implement_nothing_until_asked(self):
        OptionsModel.EAGER = True  # Were routing asked, it would start a change.
        for number, message in enumerate((options.HELD, NOT_YET)):
            with self.subTest(message):
                OptionsModel.calls = []
                session = f"held-{number}"
                before = self.repo.output("branch", "--list", "rockflow/*")
                state = self.answered(message, session=session)  # Routed as an analysis without asking.
                published = items.checked(state)
                self.assertTrue(published["presentation"]["implementation_held"])
                shown = V.option_actions({"run": state, "turn": {}})
                self.assertEqual([(item["kind"], item["tag"], item["button"]) for item in shown],
                                 [("implement_change", "code change", None)] * 2)  # Described, not offered.
                self.assertIn("“Implement recommendation 2”", V.options_hint({"run": state, "turn": {}}, shown))
                self.assertEqual(self.repo.output("branch", "--list", "rockflow/*"), before)
                self.assertNotIn("plan", OptionsModel.calls)
                self.talk("Implement recommendation 2", session=session)  # A later, explicit selection.
                run = self.current(session)
                self.assertEqual(run["status"], "ready", run.get("error"))
                self.assertEqual(run["trigger"]["prior_analysis"]["selected_item"]["item_id"], self.option_2(state)["id"])
                self.assert_option_2_only(run)
                self.assert_destination_unchanged()

    def test_other_ways_of_holding_implementation_are_routed_and_shown_the_same_way(self):
        """Review reproduction: these were answered by routing (which could start a change) or shown as held while
        a change started. The router and the published answer now use one rule."""
        OptionsModel.EAGER = True  # Were routing asked to decide, it would start a change.
        for number, hold in enumerate(("Do not implement it yet.", "Don't implement anything yet, just list options.",
                                       "Do not implement yet; compare them first.", "No implementation yet, please.",
                                       "No implementation for now.", "Explain only. Do not change anything, just list options.")):
            with self.subTest(hold):
                self.assertTrue(items.held(hold))
                state = self.answered(REQUEST + " " + hold, session=f"hold-{number}")
                self.assertTrue(items.checked(state)["presentation"]["implementation_held"])
                self.assertEqual([item["button"] for item in V.option_actions({"run": state, "turn": {}})], [None, None])
                self.assertEqual(self.repo.output("branch", "--list", "rockflow/*"), "")
                self.assert_destination_unchanged()
        for request in ("Don't change the API, but make saving faster.", "Which of these is safest to change?",
                        "Make the export read-only.", "Just investigate the crash and fix it.",
                        "Don't change it, but make saving faster.", "Fix the bug. Don't modify the tests."):
            with self.subTest(request):  # Change requests and questions still reach routing.
                self.assertFalse(items.held(request))

    def test_option_1_after_option_2_is_an_alternative_never_a_layer_on_it(self):
        """Review reproduction: option 1 was built on option 2's unaccepted candidate, and both reached acceptance."""
        self.answered()
        self.talk("Implement option 2")
        first = self.current()
        self.assertEqual(first["status"], "ready", first.get("error"))
        self.talk("Implement option 1")
        run = self.current()
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(run["base"], self.base)  # From the configured base, not from option 2's commit.
        self.assertNotIn("prior_change", run["trigger"])
        html = rendered(self.root / "rulebook", run["commit"])
        self.assertEqual(html.count('class="why-grouped"'), 3)
        self.assertNotIn("why-summary", html)  # Option 2's behavior is not carried along.
        self.assertNotIn("why_summary", "\n".join(options.added_code(self.diff(run))))
        self.assert_destination_unchanged()

    def test_a_revision_of_the_selected_option_is_reviewed_as_the_whole_change(self):
        """Review reproduction: a one-file revision was always blocked, its untouched target counted as unchanged."""
        self.answered()
        self.talk("Implement option 2")
        first = self.current()
        self.talk("Revise the module docstring wording")
        run = self.current()
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(run["base"], first["commit"])  # A revision builds on its candidate.
        self.assertEqual(run["attempts"][-1]["target_changes"],
                         {"rulebook/panel.py": True, "tests/test_panel_summary.py": True})
        self.assertEqual(run["trigger"]["prior_analysis"]["selected_item"],
                         first["trigger"]["prior_analysis"]["selected_item"])
        # The whole change from the configured base is still option 2 alone; this layer touched one file.
        self.assert_option_2_only(run, files=("rulebook/panel.py",))

    def test_revision_evidence_binds_both_ranges_and_verdict_to_actual_adapter_calls(self):
        self.answered()
        self.talk("Implement option 2")
        first = self.current()
        self.assertEqual(first["status"], "ready", first.get("error"))
        adapter_inputs = []
        original = OptionsModel.complete
        request = "Revise the module docstring wording"

        def capture(model, role, system, payload):
            if role != "review":
                return original(model, role, system, payload)
            adapter_inputs.append((system, deepcopy(payload)))
            # Evidence is already durable when the adapter receives the call.
            runs = self.root / "rulebook.runs" / "runs"
            record = next(run for path in runs.glob("*/run.json") if (run := load(path))["request"] == request)
            self.assertEqual(record["review_calls"][-1]["result"], "prepared")
            if len(adapter_inputs) == 2:
                return {"verdict": "pass", "summary": "Incomplete review", "findings": []}
            return original(model, role, system, payload)

        with patch.object(OptionsModel, "complete", capture):
            self.talk(request)
        run = self.current()
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assertEqual(len(adapter_inputs), 3)
        self.assertEqual([c["result"] for c in run["review_calls"]], ["inspection", "invalid reply", "verdict"])
        self.assertEqual([c.get("verdict") for c in run["review_calls"]], [None, None, "pass"])
        self.assertEqual(len({c["call"] for c in run["review_calls"]}), 3)
        self.assertIn("response_error", adapter_inputs[-1][1])
        for (system, payload), call in zip(adapter_inputs, run["review_calls"]):
            tree = run["candidate_tree"]
            self.assertEqual(payload["diff"], self.repo.diff(first["commit"], tree))
            self.assertEqual(payload["selected_option"]["whole_diff"], self.repo.diff(self.base, tree))
            self.assertEqual((call["effective_base"], call["prior_candidate"], call["reviewed_tree"]),
                             (self.base, first["commit"], tree))
            self.assertEqual([(d["scope"], d["start"], d["files"]) for d in call["diffs"]],
                             [(PRIOR_DIFF, first["commit"], 1), (EFFECTIVE_DIFF, self.base, 2)])
            self.assertEqual((call["diffs"][0]["added"], call["diffs"][0]["removed"]), (1, 1))
            self.assertEqual(call["prompt_sha256"], sha256(system.encode()).hexdigest())
            expected = sha256(json.dumps(payload, ensure_ascii=True, separators=(",", ":")).encode()).hexdigest()
            self.assertEqual(call["payload_sha256"], expected)
            self.assertNotIn(request, json.dumps(call))
            self.assertNotIn("rulebook/panel.py", json.dumps(call))
        self.assertEqual(first["review_calls"][-1]["diffs"][0]["scope"], EFFECTIVE_DIFF)
        self.assert_destination_unchanged()

    def test_revision_reviewer_sees_the_header_beyond_a_large_earlier_hunk(self):
        edits = [dict(edit) for edit in options.EDITS[HEADER_TITLE]]
        # A large but reviewable first layer. The header change sorts after this hunk.
        edits.append({"path": "rulebook/panel.py", "old": "from html import escape\n",
                      "new": "from html import escape\n" + "# Fictional catalogue entry.\n" * 1500})
        with patch.dict(options.EDITS, {HEADER_TITLE: edits}):
            self.answered()
            self.talk("Implement option 2")
        first = self.current()
        self.assertEqual(first["status"], "ready", first.get("error"))
        self.assertGreater(self.diff(first).index('class="why-summary"'), 40000)
        self.talk("Revise the module docstring wording", code=None)
        run = self.current()
        self.assertEqual(run["status"], "ready", run.get("error"))
        self.assert_option_2_only(run, files=("rulebook/panel.py",))

    def test_revision_counts_a_non_ascii_target_from_the_first_layer(self):
        path = "rulebook/résumé.py"
        answer = options.answer()
        header = answer["items"][1]
        header["targets"].append({"path": path, "operation": "create", "change": "Document the header summary."})
        edits = options.EDITS[HEADER_TITLE] + [{"path": path, "old": "", "new": '"""Group summaries."""\n'}]
        with patch.object(options, "answer", return_value=answer), patch.dict(options.EDITS, {HEADER_TITLE: edits}):
            self.answered()
            self.talk("Implement option 2")
        self.assertEqual(self.current()["status"], "ready")
        self.talk("Revise the module docstring wording", code=None)
        run = self.current()
        self.assertTrue(run["attempts"][0]["target_changes"][path])
        self.assertEqual(run["status"], "ready", run.get("error"))

    # ------------------------------------------------------------------ the wrong option is never acceptable
    def assert_never_acceptable(self, run):
        self.assertNotEqual(run["status"], "ready")
        self.assertNotIn("commit", run)
        self.assertFalse(project(self.config, model=True).acceptance_status(run["id"])["eligible"])
        self.assert_destination_unchanged()

    def test_option_1_code_under_option_2_identity_is_blocked_by_review(self):
        self.answered()
        OptionsModel.WRONG = True
        self.talk("Implement option 2", code=None)
        run = self.current()
        self.assert_never_acceptable(run)
        first = run["attempts"][0]
        self.assertIn("why-grouped", "\n".join(options.added_code(self.repo.output("diff", self.base, first["tree"]))))
        self.assertEqual([row["code"] for row in first["checks"]], [0])  # Its own tests passed: not enough.
        review = first["review"]
        self.assertEqual(review["verdict"], "block")
        self.assertEqual(review["selection"]["implements_selected"], False)
        self.assertEqual([row["absent"] for row in review["selection"]["unselected"]], [False])
        self.assertTrue(any("behavior of unselected option 1" in finding["issue"] for finding in review["findings"]))

    def test_a_reviewer_that_reports_the_wrong_option_and_passes_anyway_is_overruled(self):
        self.answered()
        OptionsModel.WRONG = OptionsModel.PASS_ANYWAY = True
        self.talk("Implement option 2", code=None)
        run = self.current()
        self.assert_never_acceptable(run)
        review = run["attempts"][0]["review"]
        self.assertEqual(review["verdict"], "block")  # The engine refused the reviewer's pass.
        issues = " ".join(finding["issue"] for finding in review["findings"])
        self.assertIn("does not implement option 2", issues)
        self.assertIn("Required verification not met", issues)
        self.assertIn("behavior of unselected option 1", issues)

    def test_a_pass_without_comparing_the_selected_option_is_not_accepted(self):
        self.answered()
        OptionsModel.LAZY = True  # The right code, and a pass that never says which option it checked.
        self.talk("Implement option 2", code=None)
        run = self.current()
        self.assert_never_acceptable(run)
        self.assertIn("Return selection: compare the candidate with the selected option", run["error"])

    def test_a_target_the_candidate_leaves_unchanged_blocks_a_pass(self):
        self.answered()
        actual = options.EDITS[HEADER_TITLE]
        self.addCleanup(options.EDITS.__setitem__, HEADER_TITLE, actual)
        # The panel gains its helper; its promised test file is never created. Only the helper is added, so the
        # change does not alter existing code and the candidate reaches its checks (a rewrite of render would stop
        # earlier, before any approval, for want of a check run on both versions).
        options.EDITS[HEADER_TITLE] = actual[1:2]
        self.talk("Implement option 2", code=None)
        run = self.current()
        self.assert_never_acceptable(run)
        first = run["attempts"][0]
        self.assertEqual(first["target_changes"], {"rulebook/panel.py": True, "tests/test_panel_summary.py": False})
        self.assertIn("tests/test_panel_summary.py", first["missing_required_tests"])
        self.assertNotIn("review", first)


if __name__ == "__main__":
    unittest.main()
