"""The analysis contract: strict validation, engine-decided eligibility, publication, and compatibility."""
import copy
from pathlib import Path
import tempfile
import unittest

from rockflow import items
from rockflow.core import Settings, Stop, load, save
from rockflow.demo import create_demo
from rockflow.engine import Engine
from test_workflow import Model

INSPECTED = {"records.py", "gatekeeper.py"}


def finding(claim="save_entry() accepts an empty username.", basis="observed", evidence=("records.py",)):
    return {"claim": claim, "basis": basis, "evidence": list(evidence), "qualification": "Source inspection only."}


def change(title="Reject empty usernames", support=(1,), targets=None, verification=None, blockers=()):
    return {"title": title, "description": title + " in save_entry() before writing.", "intent": "implement_change",
            "support": list(support), "tradeoffs": ["Callers must handle the refusal."], "blockers": list(blockers),
            "targets": [{"path": "records.py", "operation": "modify", "change": "Return an error for an empty username.",
                         "locator": "save_entry"}] if targets is None else targets,
            "verification": [{"expectation": "An empty username is refused and nothing is saved.", "required": True}]
            if verification is None else verification}


def discuss(title="Ask whether whitespace counts as empty"):
    return {"title": title, "description": "The product owner decides.", "intent": "discuss_or_clarify",
            "support": [], "tradeoffs": [], "blockers": []}


def report(*options, findings=None):
    return {"contract_version": items.CONTRACT, "summary": "The save path lacks validation.",
            "findings": [finding()] if findings is None else findings,
            "items": list(options) or [change()], "open_questions": [{"text": "Is whitespace empty?", "kind": "question"}],
            "verification": "Run the save-flow check."}


def scope(**overrides):
    values = dict(entries={"records.py": "100644", "gatekeeper.py": "100644", "README.md": "100644",
                           "tests/test_save.py": "100644", "data": "040000", "tool": "120000"},
                  read=("*",), write=("*.py", "tests/*.py"), excluded=("tests/hidden_check.py",),
                  local_read={"settings_local.py"}, protected=("gatekeeper.py",), baseline_tests=set(),
                  inspected=set(INSPECTED) | {"tool"})
    values.update(overrides)
    return items.Scope(**values)


def published(reply, run="20261202-000000-aaaaaaaaaa", **kwargs):
    return items.publish(items.parse(reply, INSPECTED | {"tool"}), kwargs.pop("scope", scope()), run=run,
                         project="sample", source_commit="0" * 40, **kwargs)


class ParseTests(unittest.TestCase):
    def refused(self, reply, message):
        with self.assertRaises(Stop) as caught:
            items.parse(reply, INSPECTED)
        self.assertEqual(caught.exception.category, "invalid_response")
        self.assertIn(message, str(caught.exception))

    def test_a_valid_report_is_returned_unchanged(self):
        reply = report(change(), discuss())
        self.assertIs(items.parse(reply, INSPECTED), reply)

    def test_a_question_only_reply_is_accepted_with_or_without_the_version(self):
        for reply in ({"question": "Which writer owns the register?"},
                      {"contract_version": items.CONTRACT, "question": "Which writer owns the register?"}):
            self.assertIs(items.parse(reply, INSPECTED), reply)
        self.refused({"question": "Which?", "summary": "x"}, "The reply has unknown field(s) summary")
        self.refused({"contract_version": "rockflow.analysis.v1", "question": "Which?"}, "contract_version must be")

    def test_a_wrong_or_missing_version_is_refused(self):
        self.refused(dict(report(), contract_version="rockflow.analysis.v9"),
                     'contract_version must be "rockflow.analysis.v2"')
        reply = report()
        del reply["contract_version"]
        self.refused(reply, "The reply is missing contract_version")

    def test_unknown_and_missing_fields_are_named(self):
        self.refused(dict(report(), recommendation="Do it."), "The reply has unknown field(s) recommendation")
        option = change()
        option["command"] = "rm -rf build"  # Model-supplied commands are not part of the contract.
        self.refused(report(option), "items[1] has unknown field(s) command")
        option = change()
        del option["verification"]
        self.refused(report(option), "items[1] is missing verification")
        missing = finding()
        del missing["basis"]
        self.refused(report(findings=[missing]), "findings[1] is missing basis")

    def test_wrong_types_and_boolean_references_are_refused(self):
        self.refused(dict(report(), findings={}), "findings must be a list")
        self.refused(report(change(support=[True])), "items[1].support[1] must be a finding number (an integer)")
        self.refused(report(change(support=["1"])), "items[1].support[1] must be a finding number")
        check = {"expectation": "Refused.", "required": 1}  # An integer is not a boolean either.
        self.refused(report(change(verification=[check])), "items[1].verification[1].required must be true or false")
        self.refused(report(dict(change(), title="")), "items[1].title must be nonempty text")

    def test_duplicate_and_dangling_support_are_refused(self):
        self.refused(report(change(support=[1, 1])), "items[1].support names a finding twice")
        self.refused(report(change(support=[2])), "items[1].support[1] must name a finding from 1 to 1")
        self.refused(report(change(support=[1]), findings=[]), "names a finding, but the reply has none")
        self.refused(report(findings=[finding(evidence=["records.py", "records.py"])]), "lists a path twice")
        self.refused(report(findings=[finding(evidence=["unseen.py"])]),
                     "findings[1].evidence cites a path that was not inspected during this analysis: unseen.py")

    def test_unknown_enums_are_refused(self):
        self.refused(report(dict(change(), intent="refactor")), "items[1].intent must be one of")
        self.refused(report(findings=[finding(basis="likely")]), "findings[1].basis must be one of")
        self.refused(report(change(blockers=[{"type": "legal", "explanation": "Needs review."}])),
                     "items[1].blockers[1].type must be one of")
        target = {"path": "records.py", "operation": "delete", "change": "Remove it."}
        self.refused(report(change(targets=[target])), "items[1].targets[1].operation must be one of")
        self.refused(dict(report(), open_questions=[{"text": "Why?", "kind": "survey"}]),
                     "open_questions[1].kind must be one of")

    def test_bounds_are_enforced(self):
        self.refused(report(*[discuss()] * 10), "items must be a list of at most 9 entries")
        self.refused(report(findings=[finding()] * 21), "findings must be a list of at most 20 entries")
        self.refused(dict(report(), open_questions=[{"text": "Why?", "kind": "question"}] * 13),
                     "open_questions must be a list of at most 12 entries")
        self.refused(dict(report(), items=[]), "items must hold at least one item")
        self.refused(report(dict(change(), description="x" * 3001)), "items[1].description must be nonempty text")
        # The whole reply is held to the model reply limit, counted in characters: non-ASCII text is not penalized.
        wide = [finding(claim="é" * 2000) for _ in range(20)]
        self.assertIs(items.parse(report(findings=wide), INSPECTED)["findings"], wide)
        many = [finding(claim="c" * 2000) for _ in range(20)]
        heavy = [dict(change(support=[1]), description="d" * 3000, tradeoffs=["t" * 600] * 6,
                      targets=[{"path": f"m{n}.py", "operation": "create", "change": "x" * 2000} for n in range(12)])
                 for _ in range(9)]
        self.refused(report(*heavy, findings=many), "The reply exceeds 200000 characters as JSON")


class EligibilityTests(unittest.TestCase):
    def outcome(self, option, findings=None, **overrides):
        snapshot = published(report(option, findings=findings), scope=scope(**overrides))
        item = snapshot["items"][0]
        return item["effective_action"], item["validation_status"], item["reason_codes"]

    def test_valid_modify_and_create_targets_are_eligible(self):
        create = {"path": "tests/test_empty_username.py", "operation": "create", "change": "A test of the refusal."}
        modify = change()["targets"][0]
        self.assertEqual(self.outcome(change(targets=[modify, create])), ("implement_change", "eligible", []))

    def test_question_and_evidence_items_are_ordinary_discussion_not_suppressed(self):
        self.assertEqual(self.outcome(discuss()), ("discuss_or_clarify", "valid", []))
        evidence = dict(discuss(), intent="collect_evidence")
        self.assertEqual(self.outcome(evidence), ("collect_evidence", "valid", []))

    def test_assumption_only_support_is_suppressed(self):
        self.assertEqual(self.outcome(change(), findings=[finding(basis="assumed")]),
                         ("discuss_or_clarify", "suppressed", ["assumption_only_support"]))
        # A label that says assumption, with a basis that says observed, is read as the assumption.
        labelled = finding(claim="Assumed: leads read this list daily.", basis="observed")
        self.assertEqual(self.outcome(change(), findings=[labelled])[2], ["assumption_only_support"])
        self.assertEqual(self.outcome(change(support=[]))[2], ["no_support"])

    def test_an_unrelated_observed_finding_does_not_make_an_item_eligible(self):
        findings = [finding(), finding(claim="Leads read this list daily.", basis="assumed")]
        self.assertEqual(self.outcome(change(support=[2]), findings=findings),
                         ("discuss_or_clarify", "suppressed", ["assumption_only_support"]))
        self.assertEqual(self.outcome(change(support=[1, 2]), findings=findings)[1], "eligible")

    def test_each_blocker_type_holds_the_change_with_its_own_reason(self):
        for kind in items.BLOCKERS:
            with self.subTest(kind=kind):
                action, status, reasons = self.outcome(change(blockers=[{"type": kind, "explanation": "Pending."}]))
                self.assertEqual((status, reasons), ("suppressed", ["blocker_" + kind]))
                self.assertEqual(action, "collect_evidence" if kind == "missing_evidence" else "discuss_or_clarify")

    def test_verification_must_include_a_required_check(self):
        optional = [{"expectation": "Node cases pass.", "required": False, "condition": "Only if node is installed."}]
        self.assertEqual(self.outcome(change(verification=optional))[2], ["no_required_verification"])
        self.assertEqual(self.outcome(change(verification=[]))[2], ["no_required_verification"])
        self.assertEqual(self.outcome(change(targets=[]))[2], ["no_target"])
        required = optional + [{"expectation": "The refusal test passes.", "required": True}]
        self.assertEqual(self.outcome(change(verification=required))[1], "eligible")

    def test_targets_are_checked_against_the_pinned_tree_and_project_protections(self):
        def target(path, operation="modify"):
            return change(targets=[{"path": path, "operation": operation, "change": "Change it."}])
        cases = [
            (target("gatekeeper.py"), {}, ["target_protected"]),
            (target("records.py"), {"baseline_tests": {"records.py"}}, ["target_protected"]),
            (target("tests/hidden_check.py", "create"), {}, ["target_excluded"]),
            (target("settings_local.py", "create"), {}, ["target_local_input"]),
            (target("README.md"), {"inspected": {"README.md", "records.py"}}, ["target_outside_write_scope"]),
            (target("records.py"), {"read": ("gatekeeper.py",)}, ["target_outside_read_scope"]),
            (target("absent.py"), {}, ["target_missing"]),  # Stale or absent at the analysed revision.
            (target("data"), {"write": ("*",)}, ["target_not_regular"]),
            (target("tool"), {"write": ("*",)}, ["target_not_regular"]),
            (target("tests/test_save.py"), {}, ["target_not_inspected"]),
            (target("records.py", "create"), {}, ["target_exists"]),
            (target("RECORDS.py", "create"), {}, ["target_collision"]),
            (target("data/new.py", "create"), {}, ["target_collision"]),
            (target("../outside.py"), {}, ["target_invalid_path"]),
            (target("/etc/passwd.py"), {}, ["target_invalid_path"]),
            (change(targets=[change()["targets"][0]] * 2), {}, ["conflicting_targets"]),
        ]
        for option, overrides, reasons in cases:
            with self.subTest(path=option["targets"][0]["path"], overrides=overrides):
                self.assertEqual(self.outcome(option, **overrides), ("discuss_or_clarify", "suppressed", reasons))


class PublicationTests(unittest.TestCase):
    def test_identities_display_map_and_digest_are_assigned_by_rockflow(self):
        snapshot = published(report(change(), discuss()), origin={"conversation": "cv-" + "a" * 32, "turn": "t1"})
        self.assertEqual([entry["number"] for entry in snapshot["display"]], [1, 2])
        self.assertEqual([entry["item"] for entry in snapshot["display"]], [item["id"] for item in snapshot["items"]])
        self.assertTrue(all(item["id"].startswith("it-") for item in snapshot["items"]))
        self.assertEqual(snapshot["items"][0]["support"], [snapshot["findings"][0]["id"]])
        self.assertEqual(snapshot["presentation"]["recommended"], snapshot["items"][0]["id"])
        self.assertEqual((snapshot["conversation"], snapshot["turn"]), ("cv-" + "a" * 32, "t1"))
        self.assertIs(items.verify(snapshot), snapshot)
        # The same reply in the same run gets the same identities; another run gets others.
        self.assertEqual(published(report(change(), discuss()))["items"][0]["id"], snapshot["items"][0]["id"])
        self.assertNotEqual(published(report(change()), run="20261202-000000-bbbbbbbbbb")["items"][0]["id"],
                            snapshot["items"][0]["id"])
        self.assertEqual(items.item_at(snapshot, 2)["title"], "Ask whether whitespace counts as empty")
        self.assertIsNone(items.item_at(snapshot, 3))

    def test_a_tampered_snapshot_is_refused(self):
        snapshot = published(report(change(), discuss()))
        for damage in (lambda s: s["items"][1].update(effective_action="implement_change"),
                       lambda s: s["display"].reverse(),
                       lambda s: s.update(contract_version="rockflow.analysis.v9"),
                       lambda s: s.pop("digest")):
            broken = copy.deepcopy(snapshot)
            damage(broken)
            with self.subTest(broken=broken.get("display")), self.assertRaises(Stop) as caught:
                items.verify(broken)
            self.assertEqual(caught.exception.category, "integrity")

    def test_the_compatibility_projection_comes_from_the_snapshot(self):
        snapshot = published(report(change(), discuss()))
        projection = items.project(snapshot)
        self.assertEqual(projection["recommendation"], "Reject empty usernames in save_entry() before writing.")
        self.assertEqual(projection["alternatives"], ["Ask whether whitespace counts as empty. The product owner decides."])
        self.assertEqual(projection["tradeoffs"], ["Callers must handle the refusal.", "No tradeoff stated."])
        self.assertEqual(projection["support"], [[1], []])
        self.assertEqual(items.next_actions(snapshot),
                         {"options": ["implement_change", "discuss_or_clarify"], "open_questions": ["discuss_or_clarify"]})

    def test_held_wording_is_recorded_for_presentation_only(self):
        for request, held in (("Do not implement yet. What would fix saves?", True),
                              ("No implementation yet.", True), ("What would fix saves?", False)):
            with self.subTest(request=request):
                snapshot = published(report(change()), request=request)
                self.assertEqual(snapshot["presentation"]["implementation_held"], held)
                self.assertEqual(snapshot["items"][0]["effective_action"], "implement_change")


class EngineContractTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.config = Settings.parse(load(create_demo(self.root, "rockflow.demo:DemoModel")), self.root)
        self.systems = []

    def engine(self, *replies, question=False):
        replies = list(replies)

        def reply(role, context):
            if role != "analysis":
                return None
            if not context["observations"]:
                return {"inspect": {"reads": [{"path": "records.py"}]}}
            if question and not context["answers"]:
                return {"contract_version": items.CONTRACT, "question": "Should whitespace count as empty?"}
            return replies.pop(0) if len(replies) > 1 else replies[0]

        model = Model(reply)
        actual = model.complete

        def complete(role, system, context):
            if role == "analysis":
                self.systems.append(system)
            return actual(role, system, context)

        model.complete = complete
        return Engine(self.config, model)

    def test_a_valid_reply_is_published_with_effective_actions(self):
        state = self.engine(report(change(), discuss())).analyze("Assess the save flow.")
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        self.assertEqual(state["analysis_contract_version"], items.CONTRACT)
        self.assertEqual(state["contract_validation"], {"contract_version": items.CONTRACT, "status": "valid"})
        self.assertEqual([item["validation_status"] for item in state["published"]["items"]], ["eligible", "valid"])
        self.assertEqual(state["next_actions"]["options"], ["implement_change", "discuss_or_clarify"])
        self.assertIn('"contract_version":"rockflow.analysis.v2"', self.systems[-1])

    def test_targets_are_checked_against_the_projects_write_scope(self):
        target = {"path": "README.md", "operation": "modify", "change": "Document the refusal."}
        state = self.engine(report(change(targets=[target]))).analyze("Assess the save flow.")
        item = state["published"]["items"][0]
        self.assertEqual((item["effective_action"], item["reason_codes"]),
                         ("discuss_or_clarify", ["target_outside_write_scope", "target_not_inspected"]))

    def test_a_malformed_reply_is_corrected_with_the_field_named(self):
        broken = report(change(support=[True]))
        errors = []
        engine = self.engine(broken, report(change()))
        actual = engine.model.complete

        def complete(role, system, context):
            errors.append(context.get("response_error", ""))
            return actual(role, system, context)

        engine.model.complete = complete
        state = engine.analyze("Assess the save flow.")
        self.assertEqual(state["status"], "analyzed", state.get("error"))
        self.assertIn("items[1].support[1] must be a finding number (an integer)", errors[-1])

    def test_an_exhausted_correction_publishes_nothing_and_never_falls_back(self):
        legacy = {"summary": "s", "findings": [], "recommendation": "Do it.", "tradeoffs": ["t"], "open_questions": [],
                  "verification": "v"}
        engine = self.engine(legacy)
        state = engine.analyze("Assess the save flow.")
        self.assertEqual(state["status"], "blocked")
        self.assertEqual(state["contract_validation"]["status"], "failed")
        self.assertIn("missing contract_version", state["contract_validation"]["error"])
        self.assertNotIn("published", state)
        self.assertNotIn("analysis", state)
        with self.assertRaises(Stop):
            engine.prior_analysis(state["id"])

    def damage(self, engine, state, change):
        path = engine.status_path(state["id"])
        record = load(path)
        change(record)
        save(path, record)

    def test_a_damaged_contract_record_is_refused_never_read_as_an_older_record(self):
        engine = self.engine(report(change()))
        state = engine.analyze("Assess the save flow.")
        self.assertEqual(engine.prior_analysis(state["id"])["id"], state["id"])
        damages = {
            "snapshot removed": lambda r: r.pop("published"),
            "item edited": lambda r: r["published"]["items"][0].update(title="Something else"),
            "summary edited": lambda r: r["analysis"].update(recommendation="Drop the register."),
            "actions edited": lambda r: r["next_actions"].update(options=["discuss_or_clarify"]),
            "version unknown": lambda r: r.update(analysis_contract_version="rockflow.analysis.v9"),
            "other run": lambda r: r["published"].update(run="20261202-000000-zzzzzzzzzz"),
        }
        for name, damage in damages.items():
            with self.subTest(damage=name):
                fresh = engine.analyze("Assess the save flow.")
                self.damage(engine, fresh, damage)
                with self.assertRaises(Stop) as caught:
                    engine.prior_analysis(fresh["id"])
                self.assertEqual(caught.exception.category, "integrity")

    def test_a_record_without_a_contract_version_is_read_as_recorded(self):
        engine = self.engine(report(change()))
        state = engine.analyze("Assess the save flow.")
        legacy = {"summary": "The save path lacks validation.",
                  "findings": [{"claim": "save_entry() accepts an empty username.", "evidence": ["records.py"],
                                "qualification": "Source inspection only."}],
                  "recommendation": "Validate before persistence.", "tradeoffs": ["Callers change."],
                  "open_questions": [], "verification": "Run the save-flow check."}

        def as_older(record):
            for field in ("analysis_contract_version", "published", "contract_validation", "next_actions"):
                record.pop(field, None)
            record["analysis"] = legacy

        self.damage(engine, state, as_older)
        before = load(engine.status_path(state["id"]))
        self.assertEqual(engine.prior_analysis(state["id"])["analysis"], legacy)
        self.assertEqual(load(engine.status_path(state["id"])), before)  # Read, never rewritten.

    def test_resume_and_retry_keep_the_pinned_contract(self):
        engine = self.engine(report(change()), question=True)
        state = engine.analyze("Assess the save flow.")
        self.assertEqual((state["status"], state["analysis_contract_version"]), ("needs_input", items.CONTRACT))
        self.systems.clear()
        resumed = engine.resume(state["id"], "Yes")
        self.assertEqual(resumed["status"], "analyzed", resumed.get("error"))
        self.assertTrue(self.systems and all(items.PROMPT in system for system in self.systems))
        # A blocked run is retried under the contract it recorded, even when this RockFlow's default differs.
        blocked = self.engine({"summary": "not the contract"}).analyze("Assess the save flow.")
        self.assertEqual(blocked["status"], "blocked")
        self.systems.clear()
        retried = self.engine(report(change())).retry(blocked["id"])
        self.assertEqual(retried["analysis_contract_version"], items.CONTRACT)
        self.assertEqual(retried["status"], "analyzed", retried.get("error"))
        self.assertTrue(all(items.PROMPT in system for system in self.systems))
        # A recorded version this RockFlow does not know stops the retry: it is never answered under another one.
        self.damage(engine, blocked, lambda r: r.update(analysis_contract_version="rockflow.analysis.v9"))
        with self.assertRaises(Stop) as caught:
            engine.retry(blocked["id"])
        self.assertIn("rockflow.analysis.v9", str(caught.exception))


if __name__ == "__main__":
    unittest.main()


class ReviewFindingTests(unittest.TestCase):
    """Reproductions from the targeted contract review, each fixed in the review-fixes commit."""
    setUp, engine, damage = EngineContractTests.setUp, EngineContractTests.engine, EngineContractTests.damage

    def test_an_unknown_field_named_with_a_lone_surrogate_is_refused_not_a_crash(self):
        broken = report(change())
        broken["note\ud800"] = "x"
        engine = self.engine(broken)
        state = engine.analyze("Assess the save flow.")
        self.assertEqual(state["status"], "blocked")
        self.assertIn("unknown field", state["contract_validation"]["error"])
        self.assertEqual(load(engine.status_path(state["id"]))["status"], "blocked")

    def test_a_record_whose_base_differs_from_its_snapshot_is_damaged(self):
        engine = self.engine(report(change()))
        state = engine.analyze("Assess the save flow.")
        self.damage(engine, state, lambda r: r.update(base="f" * 40))
        with self.assertRaises(Stop) as caught:
            engine.prior_analysis(state["id"])
        self.assertEqual(caught.exception.category, "integrity")

    def redigest(self, record):
        published = record["published"]
        published.pop("digest")
        published["digest"] = items._digest(published)
        record["analysis"] = items.project(published)
        record["next_actions"] = items.next_actions(published)

    def test_a_structurally_broken_snapshot_with_a_matching_digest_is_damaged(self):
        engine = self.engine(report(change()))
        damages = {"missing title": lambda p: p["items"][0].pop("title"),
                   "dangling support": lambda p: p["items"][0].update(support=["fd-nonexistent"]),
                   "finding without basis": lambda p: p["findings"][0].pop("basis")}
        for name, damage in damages.items():
            with self.subTest(name):
                state = engine.analyze("Assess the save flow.")
                path = engine.status_path(state["id"])
                record = load(path)
                damage(record["published"])
                record["published"].pop("digest")
                record["published"]["digest"] = items._digest(record["published"])
                save(path, record)  # analysis/next_actions left as they were, or regenerated: both must refuse.
                with self.assertRaises(Stop) as caught:
                    engine.prior_analysis(state["id"])
                self.assertEqual(caught.exception.category, "integrity")

    def test_an_item_marked_eligible_while_it_declares_a_blocker_is_never_implementable(self):
        blocked = change(blockers=[{"type": "production_action", "explanation": "Run it on the live server."}])
        engine = self.engine(report(blocked))
        state = engine.analyze("Assess the save flow.")
        path = engine.status_path(state["id"])
        record = load(path)
        record["published"]["items"][0].update(effective_action="implement_change", validation_status="eligible",
                                               reason_codes=[])
        self.redigest(record)
        save(path, record)
        published = engine.completed_analysis(load(path))
        with self.assertRaises(Stop) as caught:
            items.refusal(published, published["items"][0])
        self.assertEqual(caught.exception.category, "integrity")

    def test_a_created_file_under_a_directory_that_differs_only_in_case_collides(self):
        scope = items.Scope({"data/a.csv": "100644", "records.py": "100644"}, ("*",), ("*.py", "*/*.py"), (), set(),
                            (), set(), {"records.py"})
        self.assertEqual(items.target_problems({"path": "DATA/b.py", "operation": "create", "change": "x"}, scope),
                         ["target_collision"])
        self.assertEqual(items.target_problems({"path": "data/b.py", "operation": "create", "change": "x"}, scope), [])
