"""Stable item selection and the authoritative, item-based hand-off (fictional tracker projects only)."""
import contextlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rockflow import items
from rockflow.__main__ import main
from rockflow.conversation import REPRODUCTION_OFFER, Conversation, project
from rockflow.core import Stop, load, save
from rockflow.engine import Engine
from rockflow.git import GitRepo
from example.conversations.demo import current, setup
from example.conversations.scripted import DIRECT, HISTORY, MARK, SHOW, TRANSFER, JourneyModel, read

MIX = "List every way the waiting view could change, including the ones to discuss first."


def change_item(title, description, change, blockers=()):
    return {"title": title, "description": description, "intent": "implement_change", "support": [1, 2],
            "tradeoffs": ["Rows get longer."], "blockers": list(blockers),
            "targets": [{"path": "tracker.py", "operation": "modify", "change": change, "locator": "view"}],
            "verification": [{"expectation": "The tracker checks pass with the new line.", "required": True}]}


def other(title, intent):
    return {"title": title, "description": title + " before anything changes.", "intent": intent, "support": [1],
            "tradeoffs": [], "blockers": []}


def mixed_answer():
    """Six options: two eligible changes, a discussion, an evidence request, an evaluation and a blocked change."""
    return {"contract_version": items.CONTRACT, "summary": "The view hides what each item waits on.",
            "findings": [{"claim": "view() prints only title and status.", "basis": "observed", "evidence": ["tracker.py"],
                          "qualification": "Read in view()."},
                         {"claim": "Harbor rollout records Client sign-off.", "basis": "observed",
                          "evidence": ["items.json"], "qualification": "Two sample rows."}],
            "items": [change_item("Show Waiting on beside each item", SHOW, "view() appends Waiting on."),
                      change_item("Mark only missing dependencies in the list", MARK,
                                  "view() marks only an empty dependency."),
                      other("Ask the leads which rows they read", "discuss_or_clarify"),
                      other("Collect dated dependency notes", "collect_evidence"),
                      other("Compare both displays on one export", "prepare_evaluation"),
                      change_item("Hide finished items", "Hide finished items from view().",
                                  "view() skips finished items.",
                                  [{"type": "product_decision", "explanation": "Whether leads need them is open."}])],
            "open_questions": [], "verification": "Run the tracker checks."}


from fixture_review import approve_scripted_candidates


class SelectionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        approve_scripted_candidates(self, self.root)
        self.configs = setup(self.root)
        self.calls = []
        self.routes = {f"Implement {word} {n}": {"action": "followup", "target": "tracker", "recommendation": n}
                       for n in range(1, 7) for word in ("option", "recommendation")}
        self.plan = None
        self.implement = None

        actual = JourneyModel.complete

        def complete(model, role, system, context):
            self.calls.append(role)
            message = context.get("message")
            if role == "intake" and message in self.routes:
                return dict(self.routes[message])
            if role == "intake" and message == MIX:
                return {"action": "analysis"}
            if role == "analysis" and context["request"] == MIX:
                return mixed_answer() if context["observations"] else read("tracker.py", "items.json")
            for name, script in (("plan", self.plan), ("implement", self.implement)):
                if role == name and script and context["observations"]:
                    reply = script(context)
                    if reply is not None:
                        return reply
            return actual(model, role, system, context)

        patcher = patch.object(JourneyModel, "complete", complete)
        patcher.start()
        self.addCleanup(patcher.stop)

    # ------------------------------------------------------------------ helpers
    def talk(self, message=None, name=None, *, code=0, fresh=False):
        args = ["--session", str(self.root / "conversation")]
        if name:
            args.extend(["--config", str(self.configs[name])])
        args.append("talk")
        if fresh:
            args.append("--new")
        if message:
            args.append(message)
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            status = main(args)
        self.assertEqual(status, code, output.getvalue())
        return output.getvalue()

    def turn(self):
        session = self.root / "conversation"
        return load(session / load(session / "current.json")["turn"] / "run.json")

    def branches(self):
        return GitRepo(self.root / "tracker").output("branch", "--list", "rockflow/*")

    def engine(self, name="tracker"):
        return project(self.configs[name], model=True)

    def analysed(self, fresh=False):
        self.talk(MIX, "tracker", fresh=fresh)
        state = current(self.root)
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        return state

    def rewrite(self, engine, key, change):
        path = engine.status_path(key)
        record = load(path)
        change(record)
        save(path, record)

    @contextlib.contextmanager
    def never_started(self):
        """Fails the test if a candidate run or a task worktree is started."""
        with patch.object(Engine, "_start", side_effect=AssertionError("a candidate run was started")) as start, \
                patch.object(GitRepo, "worktree", side_effect=AssertionError("a worktree was created")) as tree:
            yield
        self.assertFalse(start.called or tree.called)

    def refused(self, message, words):
        before = len(self.calls)
        with self.never_started():
            self.assertIn(words, self.talk(message, code=1))
        self.assertNotIn("plan", self.calls[before:])
        self.assertFalse(self.branches())

    # ------------------------------------------------------------------ identity and the display map
    def test_identities_survive_persistence_and_reload(self):
        state = self.analysed()
        stored = load(self.engine().status_path(state["id"]))["published"]
        self.assertEqual(stored, state["published"])
        reloaded = self.engine().prior_analysis(state["id"])["published"]  # A new process reads the same identities.
        self.assertEqual([item["id"] for item in reloaded["items"]], [item["id"] for item in state["published"]["items"]])
        self.assertEqual([finding["id"] for finding in reloaded["findings"]],
                         [finding["id"] for finding in state["published"]["findings"]])
        self.assertIs(items.verify(reloaded), reloaded)

    def test_the_display_map_does_not_change_when_an_option_is_implemented(self):
        state = self.analysed()
        display = list(state["published"]["display"])
        self.talk("Implement option 2")
        self.assertEqual(current(self.root)["status"], "ready")
        self.assertEqual(load(self.engine().status_path(state["id"]))["published"]["display"], display)

    def test_typed_option_2_binds_its_identity_before_intake_and_the_candidate_implements_it(self):
        state = self.analysed()
        expected = items.item_at(state["published"], 2)["id"]
        self.talk("Implement option 2")
        turn = self.turn()
        self.assertEqual(turn["selection"], {
            "project_identity": state["published"]["project_identity"], "conversation": state["published"]["conversation"],
            "turn": state["published"]["turn"], "run": state["id"], "item_id": expected,
            "digest": state["published"]["digest"], "display_number": 2, "origin": "typed"})
        events = (self.root / "conversation" / turn["id"] / "events.jsonl").read_text().splitlines()
        self.assertLess(next(n for n, line in enumerate(events) if '"selection_bound"' in line),
                        next(n for n, line in enumerate(events) if '"model_call"' in line and '"intake"' in line))
        candidate = current(self.root)
        self.assertEqual(candidate["status"], "ready", candidate.get("error"))
        chosen = candidate["trigger"]["prior_analysis"]["selected_item"]
        self.assertEqual((chosen["item_id"], chosen["digest"], chosen["display_number"]),
                         (expected, state["published"]["digest"], 2))
        self.assertEqual(chosen["item"]["targets"][0]["path"], "tracker.py")
        self.assertEqual([finding["basis"] for finding in chosen["linked_findings"]], ["observed", "observed"])
        self.assertEqual(chosen["source_commit"], state["base"])
        self.assertEqual(candidate["attempts"][-1]["target_changes"], {"tracker.py": True})
        self.assertIn("Waiting on: Not recorded", (Path(candidate["checkout"]).parent / "candidate.diff").read_text())
        self.assertNotIn("acceptance", candidate)  # Acceptance stays explicit.

    def test_reordered_stored_items_cannot_substitute_another_option(self):
        state = self.analysed()
        engine = self.engine()
        expected = items.item_at(state["published"], 2)["id"]

        def reorder(record, redigest):
            record["published"]["items"].reverse()
            if redigest:  # Even a consistent rewrite of the list keeps option 2 bound to the item the map names.
                body = {key: value for key, value in record["published"].items() if key != "digest"}
                record["published"]["digest"] = items._digest(body)

        self.rewrite(engine, state["id"], lambda record: reorder(record, False))
        self.refused("Implement option 2", "damaged")
        self.talk(MIX, "tracker", fresh=True)
        again = current(self.root)
        expected = items.item_at(again["published"], 2)["id"]
        self.rewrite(engine, again["id"], lambda record: reorder(record, True))
        self.talk("Implement option 2")
        candidate = current(self.root)
        self.assertEqual(candidate["status"], "ready", candidate.get("error"))
        self.assertEqual(candidate["trigger"]["prior_analysis"]["selected_item"]["item_id"], expected)
        self.assertTrue(candidate["trigger"]["prior_analysis"]["selected_recommendation"].startswith("Mark only missing"))

    # ------------------------------------------------------------------ binding checks, before planning
    def binding(self, state, number=2, **changes):
        return dict(items.binding(state["published"], number, "api"), **changes)

    def test_a_binding_that_does_not_match_the_published_answer_stops_before_planning(self):
        state = self.analysed()
        engine = self.engine()
        other = dict(self.binding(state), item_id=items.item_at(state["published"], 1)["id"])
        cases = {
            "digest mismatch": self.binding(state, digest="0" * 64),
            "stale selection": self.binding(state, run="20200101-000000-0000000000"),
            "another project": self.binding(state, project_identity="elsewhere"),
            "another conversation turn": self.binding(state, turn="20200101-000000-0000000000"),
            "no such option": self.binding(state, item_id="it-0000000000000000"),
            "display number and its stored item disagree": other,
            "conflicting item": self.binding(state),
        }
        for words, selection in cases.items():
            with self.subTest(words=words), self.never_started(), self.assertRaises(Stop) as caught:
                engine.change("Implement it.", from_analysis=state["id"], selection=selection,
                              recommendation=1 if words == "conflicting item" else None)
            self.assertIn(words, str(caught.exception))
        self.assertFalse(self.branches())

    def test_a_moved_source_is_stale_for_an_item_whatever_require_current_says(self):
        state = self.analysed()
        repo = GitRepo(self.root / "tracker")
        (self.root / "tracker" / "notes.txt").write_text("later\n")
        repo.git("add", "notes.txt")
        repo.git("commit", "-m", "Advance the tracker")
        for require in (False, True):
            with self.subTest(require_current=require), self.never_started(), self.assertRaises(Stop) as caught:
                self.engine().change("Implement it.", from_analysis=state["id"], recommendation=2,
                                     require_current=require)
            self.assertEqual(caught.exception.category, "selection")

    def test_intake_that_conflicts_with_the_selection_stops(self):
        for wrong, words in (({"action": "change", "target": "tracker"}, "explicit recommendation number"),
                             ({"action": "followup", "target": "tracker", "recommendation": 1}, "explicit recommendation"),
                             ({"action": "followup", "target": "history", "recommendation": 2}, "conflicting destination")):
            with self.subTest(wrong=wrong):
                self.analysed(fresh=True)
                self.routes["Implement option 2"] = wrong
                self.refused("Implement option 2", words)

    # ------------------------------------------------------------------ the recorded effective action decides
    def test_only_an_eligible_change_reaches_a_candidate_whatever_the_entry(self):
        state = self.analysed()
        engine = self.engine()
        expected = {3: "is a discussion", 4: "is a request for more evidence", 5: "is an evaluation to prepare",
                    6: "held back for discussion: it waits on an unresolved product decision"}
        for number, words in expected.items():
            with self.subTest(option=number):
                self.refused(f"Implement option {number}", words)  # Typed, through the conversation.
                self.talk(MIX, "tracker", fresh=True)
                fresh = current(self.root)
                for kwargs in ({"recommendation": number}, {"recommendation": number, "require_current": True},
                               {"selection": items.binding(fresh["published"], number, "api")}):
                    with self.never_started(), self.assertRaises(Stop) as caught:  # Item-based direct API calls.
                        engine.change("Implement it anyway.", from_analysis=fresh["id"], **kwargs)
                    self.assertEqual(caught.exception.category, "unsupported")
        self.assertFalse(self.branches())

    def test_a_damaged_published_item_never_reaches_a_candidate(self):
        state = self.analysed()
        engine = self.engine()
        self.rewrite(engine, state["id"], lambda record: record["published"]["items"][2].update(
            effective_action="implement_change", validation_status="eligible"))
        self.refused("Implement option 3", "damaged")
        with self.never_started(), self.assertRaises(Stop) as caught:
            engine.change("Implement it.", from_analysis=state["id"], recommendation=3)
        self.assertEqual(caught.exception.category, "integrity")

    def test_an_independent_direct_change_still_works(self):
        self.analysed()
        self.talk(DIRECT, "tracker", fresh=True)
        state = current(self.root)
        self.assertEqual(state["status"], "ready", state.get("error"))
        self.assertNotIn("selected_item", (state["trigger"] or {}).get("prior_analysis", {}))

    def test_a_damaged_answer_is_never_read_through_its_summary(self):
        """Review reproductions: routing and the direct-change path read the stored summary before checking it."""
        damages = {"bases edited": lambda r: [f.update(basis="assumed") for f in r["analysis"]["findings"]],
                   "summary removed": lambda r: r.pop("analysis")}
        for number, (name, damage) in enumerate(damages.items()):
            for message in (DIRECT, "Implement option 2"):
                with self.subTest(name, message=message):
                    state = self.analysed(fresh=True)
                    self.rewrite(self.engine(), state["id"], damage)
                    with self.never_started():
                        output = self.talk(message, code=1)
                    self.assertIn("damaged or incomplete", output)
                    self.assertFalse(self.branches())

    # ------------------------------------------------------------------ typed and button bindings
    def test_typed_and_button_bindings_share_one_structure_and_gate(self):
        state = self.analysed()
        self.talk("Implement option 2")
        typed = self.turn()["selection"]
        typed_item = current(self.root)["trigger"]["prior_analysis"]["selected_item"]["item_id"]
        self.analysed(fresh=True)
        fresh = current(self.root)
        button = items.binding(fresh["published"], 2, "button")
        self.assertEqual(sorted(button), sorted(typed))
        Conversation(self.root / "conversation").send("Implement recommendation 2", selection=button)
        self.assertEqual(self.turn()["selection"], button)
        candidate = current(self.root)
        self.assertEqual(candidate["status"], "ready", candidate.get("error"))
        self.assertEqual(candidate["trigger"]["prior_analysis"]["selected_item"]["item_id"], button["item_id"])
        self.assertNotEqual(button["item_id"], typed_item)  # Another answer: another identity.
        self.assertEqual(items.item_at(state["published"], 2)["title"], items.item_at(fresh["published"], 2)["title"])
        # A button of a discussion item passes the same gate, and a button naming one option cannot carry another.
        self.analysed(fresh=True)
        latest = current(self.root)
        with self.never_started(), self.assertRaises(Stop) as caught:
            Conversation(self.root / "conversation").send("Implement recommendation 3",
                                                          selection=items.binding(latest["published"], 3, "button"))
        self.assertIn("is a discussion", str(caught.exception))
        self.analysed(fresh=True)
        latest = current(self.root)
        with self.never_started(), self.assertRaises(Stop) as caught:
            Conversation(self.root / "conversation").send("Implement recommendation 1",
                                                          selection=items.binding(latest["published"], 2, "button"))
        self.assertIn("conflicting item", str(caught.exception))
        # A button whose message only mentions its number is still that option, through the same gate.
        self.analysed(fresh=True)
        self.routes["Recommendation 2, please"] = {"action": "followup", "target": "tracker", "recommendation": 2}
        latest = current(self.root)
        Conversation(self.root / "conversation").send("Recommendation 2, please",
                                                      selection=items.binding(latest["published"], 2, "button"))
        self.assertEqual(current(self.root)["trigger"]["prior_analysis"]["selected_item"]["run"], latest["id"])

    def test_a_refused_selection_ends_its_turn_and_the_answer_can_still_be_chosen_from(self):
        """Review reproduction: a refused button left the turn pending in routing; every later message was refused."""
        state = self.analysed()
        for stale in (dict(items.binding(state["published"], 2, "button"), digest="0" * 64),
                      items.binding(state["published"], 3, "button")):  # A mismatched digest; a discussion item.
            with self.subTest(stale["display_number"]), self.never_started(), self.assertRaises(Stop) as caught:
                Conversation(self.root / "conversation").send("Implement recommendation %d" % stale["display_number"],
                                                              selection=stale)
            self.assertEqual(caught.exception.category, "selection")
            refused = self.turn()
            self.assertEqual((refused["status"], refused["failure_category"]), ("handoff_stopped", "selection"))
            self.assertEqual(refused["source"]["id"], state["id"])
        self.assertFalse(self.branches())
        self.talk("Implement option 2")  # The same answer, chosen from again: nothing is pending.
        candidate = current(self.root)
        self.assertEqual(candidate["status"], "ready", candidate.get("error"))
        self.assertEqual(candidate["trigger"]["prior_analysis"]["selected_item"]["item_id"],
                         items.item_at(state["published"], 2)["id"])

    def test_a_reproduction_never_implements_a_selected_option(self):
        """A reproduction stands alone: asked of the engine (reproduction=True) with an item, it is refused before
        planning. Words that would offer one never stop an option the operator chose, typed or pressed: no
        reproduction is offered, and the selection is routed and verified as usual."""
        state = self.analysed()
        request = "Reproduce the missing waiting reason with a failing test only; do not fix it."
        engine = self.engine()
        for kwargs in ({"recommendation": 2}, {"selection": items.binding(state["published"], 2, "api")}):
            with self.subTest(sorted(kwargs)), self.never_started(), self.assertRaises(Stop) as caught:
                engine.change(request, from_analysis=state["id"], reproduction=True, **kwargs)
            self.assertEqual(caught.exception.category, "unsupported")
        self.assertFalse(self.branches())
        before = len(self.calls)
        self.talk("Implement option 2. " + request, code=2)
        turn = self.turn()
        self.assertEqual(self.calls[before:], ["intake"])  # Routed by the model, as any selection is.
        self.assertNotEqual(turn.get("question"), REPRODUCTION_OFFER)
        self.assertNotEqual(turn["status"], "handoff_stopped", turn.get("error"))
        self.assertNotIn("reproduction", (turn.get("decision") or {}))
        self.assertFalse(self.branches())

    # ------------------------------------------------------------------ retry, resume and refresh
    def test_retry_uses_the_saved_item_not_the_latest_answer(self):
        state = self.analysed()
        engine = self.engine()
        self.implement = lambda context: {"summary": "Nothing usable.", "edits": [{"path": "tracker.py", "old": "absent",
                                                                                  "new": "x"}]}
        blocked = engine.change("Implement it.", from_analysis=state["id"], recommendation=2)
        self.assertEqual(blocked["status"], "blocked")
        saved = blocked["trigger"]["prior_analysis"]["selected_item"]
        self.analysed(fresh=True)  # A newer answer exists; the retry must not read it.
        self.rewrite(engine, state["id"], lambda record: record.pop("published"))  # Nor the original record.
        self.implement = None
        retried = self.engine().retry(blocked["id"])
        self.assertEqual(retried["status"], "ready", retried.get("error"))
        self.assertEqual(retried["trigger"]["prior_analysis"]["selected_item"], saved)
        self.assertTrue(retried["trigger"]["prior_analysis"]["selected_recommendation"].startswith("Mark only missing"))
        # A saved item that was altered is refused, never used.
        again = engine.change("Implement it.", from_analysis=self.analysed(fresh=True)["id"], recommendation=1)
        self.rewrite(engine, again["id"], lambda record: record.update(status="blocked"))
        self.rewrite(engine, again["id"], lambda record: record["trigger"]["prior_analysis"]["selected_item"]["item"]
                     .update(title="Something nobody selected"))
        refused = self.engine().retry(again["id"])
        self.assertEqual((refused["status"], refused["failure_category"]), ("blocked", "integrity"))

    def test_resume_uses_the_saved_item(self):
        state = self.analysed()
        engine = self.engine()
        self.plan = lambda context: None if context["answers"] else {"question": "Should rows keep their width?"}
        waiting = engine.change("Implement it.", from_analysis=state["id"], recommendation=2)
        self.assertEqual(waiting["status"], "needs_input")
        self.plan = None
        resumed = self.engine().resume(waiting["id"], "Yes.")
        self.assertEqual(resumed["status"], "ready", resumed.get("error"))
        self.assertEqual(resumed["trigger"]["prior_analysis"]["selected_item"]["item_id"],
                         items.item_at(state["published"], 2)["id"])
        self.plan = lambda context: None if context["answers"] else {"question": "Should rows keep their width?"}
        waiting = engine.change("Implement it.", from_analysis=self.analysed(fresh=True)["id"], recommendation=2)
        self.rewrite(engine, waiting["id"], lambda record: record["trigger"]["prior_analysis"]["selected_item"]
                     .update(item_id="it-0000000000000000"))
        self.assertEqual(self.engine().resume(waiting["id"], "Yes.")["failure_category"], "integrity")

    def test_refresh_invalidates_an_old_selection(self):
        old = self.analysed()
        self.refused("Implement option 3", "is a discussion")  # Leaves the answer there to refresh.
        self.talk("refresh")
        new = current(self.root)
        self.assertEqual(new["status"], "analyzed")
        self.assertNotEqual(new["published"]["digest"], old["published"]["digest"])
        conversation = Conversation(self.root / "conversation")
        stale = items.binding(old["published"], 2, "button")
        with self.never_started(), self.assertRaises(Stop) as caught:
            conversation.send("Implement recommendation 2", selection=stale)
        self.assertIn("stale selection", str(caught.exception))
        # An old option cannot be dressed up as one of the refreshed answer.
        forged = dict(items.binding(new["published"], 2, "button"), item_id=stale["item_id"])
        with self.never_started(), self.assertRaises(Stop) as caught:
            conversation.send("Implement recommendation 2", selection=forged)
        self.assertIn("no such option", str(caught.exception))
        with self.never_started(), self.assertRaises(Stop):
            self.engine().change("Implement it.", from_analysis=new["id"], selection=dict(stale, origin="api"))
        self.assertFalse(self.branches())

    # ------------------------------------------------------------------ the selected item's targets bound the plan
    def widen(self):
        """Let the tracker write items.json too, so only the selected option's targets keep a plan off it."""
        config = load(self.configs["tracker"])
        config["write"] = ["tracker.py", "items.json"]
        save(self.configs["tracker"], config)

    def test_a_plan_outside_the_targets_is_refused(self):
        self.widen()
        state = self.analysed()
        self.plan = lambda context: {"summary": "Also tidy the data.", "steps": ["Edit view() and the sample rows."],
                                     "paths": ["tracker.py", "items.json"], "checks": ["missing-only"]}
        result = self.engine().change("Implement it.", from_analysis=state["id"], recommendation=2)
        self.assertEqual(result["status"], "blocked")
        self.assertIn("The plan names items.json, outside the targets of the selected option (tracker.py)",
                      result["error"] + str(result.get("model_diagnostic", "")) + self.events(result))
        self.assertNotIn("plan", result)
        self.assertEqual(result["attempts"], [])

    def events(self, state):
        return (self.engine().status_path(state["id"]).parent / "events.jsonl").read_text()

    def test_a_replan_outside_the_targets_is_refused(self):
        self.widen()
        state = self.analysed()
        asked = []

        def plan(context):
            if context.get("previous_plan"):
                asked.append(context["revision_reason"])
                return {"summary": "Widen.", "steps": ["Edit the data too."], "paths": ["tracker.py", "items.json"],
                        "checks": ["missing-only"]}
            return None

        self.plan = plan
        self.implement = lambda context: {"replan": "The sample rows need a new field."} if not asked else None
        result = self.engine().change("Implement it.", from_analysis=state["id"], recommendation=2)
        self.assertEqual(result["status"], "blocked")
        self.assertIn("outside the targets of the selected option", self.events(result))
        self.assertEqual(list(result["plan"]["paths"]), ["tracker.py"])
        self.assertNotIn("plan_history", result)

    def test_a_needed_extra_file_is_asked_about_and_never_added_silently(self):
        self.widen()
        state = self.analysed()
        self.plan = lambda context: {"question": "items.json also needs a waiting_on field for this. Is that wanted?"}
        result = self.engine().change("Implement it.", from_analysis=state["id"], recommendation=2)
        self.assertEqual(result["status"], "needs_input")
        self.assertIn("items.json", result["question"])
        self.plan = lambda context: {"summary": "Add the field.", "steps": ["Edit both."],
                                     "paths": ["tracker.py", "items.json"], "checks": ["missing-only"]}
        # An answer to the planner's own words widens nothing. Only a yes to RockFlow's question about the exact file does.
        answered = self.engine().resume(result["id"], "Yes, add it.")
        self.assertEqual(answered["status"], "blocked")
        self.assertIn("outside the targets of the selected option", self.events(answered))
        self.assertFalse(GitRepo(self.root / "tracker").output("log", "--oneline", "main..rockflow/" + result["id"]))

    def test_a_test_the_option_did_not_list_is_added_and_named(self):
        self.widen()
        path = self.configs["tracker"]
        save(path, dict(load(path), write=["tracker.py", "test_missing.py"], ask_about_tests=False))
        state = self.analysed()
        self.plan = lambda context: {"summary": "Add a test.", "steps": ["Edit and test."],
                                     "paths": ["tracker.py", "test_missing.py"], "checks": ["missing-only"]}
        result = self.engine().change("Implement it.", from_analysis=state["id"], recommendation=2)
        self.assertNotIn("outside the targets", self.events(result))
        self.assertEqual(result["plan_additions"], ["test_missing.py"])

    def asks_for(self, *rows, paths=("tracker.py", "items.json")):
        self.widen()
        path = self.configs["tracker"]
        save(path, dict(load(path), ask_about_tests=True))
        self.plan = lambda context: {"summary": "Edit both.", "steps": ["Edit both."], "paths": list(paths),
                                     "checks": ["missing-only"], "extra_files": list(rows)}
        return self.engine().change("Implement it.", from_analysis=self.analysed()["id"], recommendation=2)

    NEEDED = {"path": "items.json", "why": "It holds the sample rows, which need the new field."}

    def test_a_file_the_option_missed_is_asked_about_by_name(self):
        asked = self.asks_for(self.NEEDED)
        self.assertEqual((asked["status"], asked["attempts"]), ("needs_input", []))
        self.assertEqual(asked["question"], (
            "The option you picked did not list this file. Should I change it too?\n\n- **items.json**: It holds the sample rows, "
            "which need the new field.\n\nReply yes, or say what should be different."))
        self.assertFalse(GitRepo(self.root / "tracker").output("log", "--oneline", "main..rockflow/" + asked["id"]))
        answered = self.engine().resume(asked["id"], "yes")
        self.assertNotIn("outside the targets", self.events(answered))
        self.assertEqual((answered["option_files"], answered["plan_additions"]), ({"items.json": self.NEEDED["why"]}, ["items.json"]))
        self.assertNotIn("behavior_consent", answered)  # A yes about a file is not one about what the tests check.
        self.assertEqual(Engine._with_reasons({"paths": ["items.json"]}, answered)["extra_files"], [self.NEEDED])  # A retry asks again.
        again = self.engine().change("Implement it.", from_analysis=self.analysed()["id"], recommendation=2)
        self.assertEqual(again["status"], "needs_input")  # For that run only.

    def test_a_retry_adds_no_extra_file_once_nobody_is_asked(self):
        asked = self.asks_for(self.NEEDED)
        self.implement = lambda context: {"summary": "Nothing usable.", "edits": [{"path": "items.json", "old": "absent", "new": "x"}]}
        stopped = self.engine().resume(asked["id"], "yes")
        self.assertEqual(stopped["status"], "blocked")
        path = self.configs["tracker"]
        save(path, dict(load(path), ask_about_tests=False))
        again = self.engine().retry(stopped["id"])
        self.assertEqual((again["status"], again["attempts"]), ("blocked", []))
        self.assertIn("outside the selected option", again["error"])

    def test_a_no_keeps_the_options_own_files(self):
        asked = self.asks_for(self.NEEDED)
        answered = self.engine().resume(asked["id"], "No, leave it.")  # The scripted planner names it again.
        self.assertEqual((answered["status"], answered["refused_files"]), ("blocked", ["items.json"]))
        self.assertIn("outside the targets of the selected option", self.events(answered))
        self.assertNotIn("option_files", answered)

    def test_a_file_without_a_reason_is_refused(self):
        self.assertIn("outside the targets of the selected option", self.events(self.asks_for()))

    def closed(self, change):
        path = self.configs["tracker"]
        raw = dict(load(path), write=["tracker.py", "items.json"])
        change(raw)
        self.widen = lambda: save(path, raw)
        refused = self.asks_for(self.NEEDED)
        self.assertEqual(refused["status"], "blocked")
        self.assertNotIn("behavior_review", refused)
        return self.events(refused)

    def test_no_answer_opens_a_protected_file(self):
        self.closed(lambda raw: raw["checks"][0].update(protected_paths=[*raw["checks"][0].get("protected_paths", []), "items.json"]))

    def test_no_answer_opens_a_file_outside_the_write_scope(self):
        self.closed(lambda raw: raw.update(write=["tracker.py"]))

    # ------------------------------------------------------------------ older records and other projects
    def test_an_answer_recorded_before_structured_items_must_be_refreshed(self):
        state = self.analysed()
        engine = self.engine()

        def older(record):
            for field in ("analysis_contract_version", "published", "contract_validation"):
                record.pop(field)
            record["next_actions"] = {"options": ["implement_change"] * 6, "open_questions": []}

        self.rewrite(engine, state["id"], older)
        before = load(engine.status_path(state["id"]))
        self.refused("Implement option 2", "recorded before RockFlow published structured items")
        self.assertEqual(load(engine.status_path(state["id"])), before)  # Never rewritten.
        self.talk("refresh")
        refreshed = current(self.root)
        self.assertEqual((refreshed["status"], refreshed["analysis_contract_version"]), ("analyzed", items.CONTRACT))
        self.talk("Implement option 2")  # A fresh selection from the new answer.
        self.assertEqual(current(self.root)["trigger"]["prior_analysis"]["selected_item"]["run"], refreshed["id"])

    def test_an_in_progress_candidate_recorded_before_items_keeps_its_saved_behavior(self):
        state = self.analysed()
        engine = self.engine()
        self.implement = lambda context: {"summary": "Nothing usable.", "edits": [{"path": "tracker.py", "old": "absent",
                                                                                  "new": "x"}]}
        blocked = engine.change("Implement it.", from_analysis=state["id"], recommendation=2)

        def older(record):  # What a candidate recorded before items were selected by identity.
            record["trigger"]["prior_analysis"].pop("selected_item")

        self.rewrite(engine, blocked["id"], older)
        self.implement = None
        retried = self.engine().retry(blocked["id"])
        self.assertEqual(retried["status"], "ready", retried.get("error"))
        self.assertNotIn("selected_item", retried["trigger"]["prior_analysis"])
        self.assertNotIn("target_changes", retried["attempts"][-1])

    def test_a_transfer_to_another_project_carries_evidence_and_no_permission(self):
        self.talk(HISTORY, "history", fresh=True)
        source = current(self.root)
        self.talk(TRANSFER, "tranche")
        target = current(self.root)
        self.assertEqual(target["status"], "ready", target.get("error"))
        prior = target["trigger"]["prior_analysis"]
        carried = prior["transferred_evidence"]
        self.assertEqual((carried["run"], carried["write_permission"], carried["binding"]["origin"]),
                         (source["id"], "not_transferred", "routed"))
        self.assertEqual([finding["basis"] for finding in carried["linked_findings"]], ["observed"] * 3)
        for absent in ("selected_item", "selected_recommendation"):
            self.assertNotIn(absent, prior)
        self.assertNotIn("targets", str(carried))
        self.assertEqual(target["files_modified"], ["reviewer.py"])
        self.assertNotIn("target_changes", target["attempts"][-1])


if __name__ == "__main__":
    unittest.main()
