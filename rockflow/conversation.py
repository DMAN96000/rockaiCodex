"""One durable operator conversation, with explicit host-selected project configs."""
import re
from pathlib import Path

from . import actions, continuity
from . import guidance as specialist
from .core import Record, Settings, Stop, load, lock, object_keys, run_id, save, text
from .engine import Engine
from .memory import remember
from .model import bind_model, choice_selection, load_model, model_choice


def project(config, *, model=False):
    cfg = Settings.parse(load(config), config.parent)
    return Engine(cfg, load_model(cfg.adapter, cfg.model_options) if model else None)


def options(analysis):
    return [analysis["recommendation"], *analysis.get("alternatives", [])]


def changed(engine, state):
    """' (the base branch and the checks changed)' for a refusal message, or '' when nothing can be named."""
    names = engine.changed_settings(state)
    if not names:
        return ""
    words = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    return f" ({words} changed since it was recorded, so it cannot continue under the current settings)"


ANALYSIS_ONLY = re.compile(r"(?:^|[.!?]\s*)(?:analysis[ -]only|read[ -]only assessment)\b"
                           r"|\b(?:do not|don’t|don't) (?:edit|implement|make changes|modify)"
                           r"(?: anything| any files)?(?: yet)?\s*(?:[.!?]|$)", re.I)


def analysis_only(message):
    """The operator explicitly asked for an assessment and no changes; intake is not consulted."""
    return bool(ANALYSIS_ONLY.search(message or ""))


def route(engine, record, assessment):
    state = record.state
    if analysis_only(state["message"]):
        return {"action": "analysis"}
    choices = options(assessment["analysis"]) if assessment else []
    same_project = assessment and assessment["repo"] == str(engine.cfg.repo)
    context = {
        "message": state["message"], "selected_project": str(engine.cfg.repo),
        "selected_name": engine.cfg.repo.name, "clarifications": state["answers"],
        "recommendation_count": len(choices), "recommendations": choices if same_project else [],
        "previous_change": state.get("previous_change"),
        "assessment_request": assessment["request"] if same_project else None,
    }
    if same_project and specialist.recorded(assessment):  # So a follow-up can be chosen for in the light of it.
        context["assessment_guidance"] = specialist.recorded(assessment)

    def validate(reply):
        # Specialist guidance is optional and never part of routing: it is taken out before the strict checks,
        # only registry names survive, and it is kept for an analysis alone.
        named = specialist.nominated(reply)
        reply.pop("guidance", None)
        if "question" in reply:
            object_keys(reply, ("question",))
            text(reply["question"], "Routing question")
        elif reply.get("action") in ("followup", "change", "revise"):
            followup = reply["action"] == "followup"
            fields = ("action", "target", "recommendation") if followup else ("action", "target")
            object_keys(reply, fields)
            target = text(reply["target"], "Intended project name", 200)
            # Never silently substitute a different option for a numbered user choice.
            operator_text = state["answers"][-1]["answer"] if state["answers"] else state["message"]
            ordinal = re.search(r"\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth) recommendation\b"
                                r"|\brecommendation (?:number |#)?([1-9]\d?)\b", operator_text, re.I)
            if ordinal:
                words = "first second third fourth fifth sixth seventh eighth ninth".split()
                selected = words.index(ordinal[1].lower()) + 1 if ordinal[1] else int(ordinal[2])
                if not 1 <= selected <= len(choices):
                    return {"question": "That recommendation is unavailable. Which displayed option do you mean?"}
                if not followup or selected != reply["recommendation"]:
                    raise Stop("Honor the operator's explicit recommendation number.")
            if followup:
                index = reply["recommendation"]
                if type(index) is not int or not 1 <= index <= len(choices):
                    return {"question": "Which assessment and recommendation do you mean?"}
            if reply["action"] == "revise" and (not state.get("previous_change") or target != engine.cfg.repo.name):
                return {"question": "Which change in the selected project should this revise?"}
            if target != engine.cfg.repo.name:
                return {"select_project": target, "proposed_action": reply}
        else:
            object_keys(reply, ("action",))
            if reply["action"] != "analysis":
                raise Stop("Choose analysis, change, followup, or a question.")
            # The operator's own wording comes first, then the names this reply chose (an empty list is a
            # choice of none), and only a reply without a list leaves it to the narrow keyword.
            reply["guidance"] = specialist.decide(state["message"], nominated=named)
        return reply

    return engine._ask("intake", context, None, record, validate, suffix=specialist.intake_suffix())


class Conversation:
    def __init__(self, directory):
        self.directory = directory.resolve()
        self.pointer = self.directory / "current.json"

    def _record(self):
        if self.pointer.exists():
            directory = self.directory / load(self.pointer)["turn"]
            return Record(directory, load(directory / "run.json"))
        return None

    @staticmethod
    def _result(record, engine):
        state = record.state
        key = state["run"]
        if state["status"] == "dispatched" and engine.status_path(key).exists():
            return engine.status(key)
        return state

    def _remember_answers(self, previous):
        if not previous:
            return
        config = Path(previous.state["config"])
        if not config.is_file():
            return
        owner = project(config)
        if not owner.matches_policy(previous.state):
            return
        prior = self._result(previous, owner)
        if not prior.get("answers") or not prior.get("request"):
            return
        memory = self.directory / (owner.policy + ".decisions.json")
        decisions = load(memory) if memory.exists() else []
        for answer in prior["answers"]:
            if answer.get("about") == "reference":
                continue  # Which earlier item a follow-up meant settles that one message and decides nothing else.
            item = {"request": prior["request"], **answer}
            if item not in decisions:
                decisions.append(item)
        save(memory, decisions[-12:])

    def send(self, message, config=None, *, fresh=False, model=None):
        """Send one operator message. model applies only to a message that starts a new task."""
        engine, state = self._send(message, config, fresh=fresh, model=model)
        if message is not None and state.get("request"):
            remember(engine, state)
        return engine, state

    def _send(self, message, config=None, *, fresh=False, model=None):
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        if message is None and not fresh:
            record = self._record()
            if record is None:
                raise Stop("Start with --config PROJECT.json talk 'your objective'")
            engine = project(Path(record.state["config"]))
            if config and config.resolve() != Path(record.state["config"]):
                raise Stop("The current turn belongs to " + record.state["config"])
            if not engine.matches_policy(record.state):
                raise Stop("The stored project configuration changed" + changed(engine, record.state)
                           + ". Select the intended config and use talk --new.")
            return engine, self._result(record, engine)
        message = text(message, "Message", 8000)
        explicit_config = config is not None
        with lock(self.directory / "conversation.lock"):
            previous = self._record()
            if config is None and previous:
                config = Path(previous.state["config"])
            if config is None:
                raise Stop("Select a project with --config PROJECT.json on the first turn")
            config = config.resolve()
            engine = project(config)
            # The authoritative answer is already in the run, including after an interrupted resume.
            self._remember_answers(previous)
            memory = self.directory / (engine.policy + ".decisions.json")
            engine.decisions = load(memory) if memory.exists() else []
            source = None
            candidate = None
            if previous and not fresh:
                old = previous.state
                old_engine = project(Path(old["config"]))
                if not old_engine.matches_policy(old):
                    raise Stop("The previous project's configuration changed" + changed(old_engine, old)
                               + ". Use talk --new for a separate request.")
                result = self._result(previous, old_engine)
                status = result["status"]
                if status == "handoff_stopped" and message.strip().lower() == "refresh" and old["source"]:
                    config = Path(old["source"]["config"])
                    engine = project(config, model=True)
                    original = engine.status(old["source"]["id"])
                    return self._start_turn(config, engine, original["request"], None, analysis=original, model=model)
                if status in ("select_project", "routing", "route_question", "dispatched", "running",
                              "interrupted", "blocked", "finalizing", "needs_input"):
                    engine.model = load_model(engine.cfg.adapter, engine.cfg.model_options)
                    return engine, self._continue(previous, engine, config, message, status, explicit_config)
                if status == "ready" and engine.policy == old_engine.policy:
                    candidate = {"id": result["id"], "request": result["request"], "commit": result["commit"],
                                 "summary": result["attempts"][-1]["summary"], "checks": result["plan"]["checks"]}
                if status == "analyzed":
                    if engine.policy == old_engine.policy:
                        candidate = old.get("previous_change")
                    source = {"config": old["config"], "id": result["id"]}
                elif ((status != "handoff_stopped" or old.get("failure_category") == "unsupported")
                      and old.get("source") and engine.policy == old_engine.policy):
                    # A hand-off refused for want of evidence leaves its assessment there to discuss, with the
                    # candidate it assessed, so another of its options can still be taken up.
                    source = old["source"]
                    if status == "handoff_stopped":
                        candidate = old.get("previous_change")
            engine.model = load_model(engine.cfg.adapter, engine.cfg.model_options)
            return self._start_turn(config, engine, message, source, candidate=candidate, model=model)

    def _start_turn(self, config, engine, message, source, analysis=None, candidate=None, model=None):
        choice = model_choice(model)
        for purpose in ("questions", "changes") if choice else ():
            # Refuse an adapter that cannot run the chosen model before anything is recorded.
            bind_model(engine.model, choice_selection(choice, purpose))
        key = run_id()
        directory = self.directory / key
        directory.mkdir(mode=0o700)
        record = Record(directory, {
            "id": key, "config": str(config), "policy": engine.policy, "recovery_policy": engine.recovery_policy, "message": message,
            "previous_change": candidate, "source": source, "run": run_id(), "answers": analysis["answers"] if analysis else [],
            **engine.recorded_context(),
        })
        if choice:
            record.state["model_choice"] = choice
        if analysis:
            record.state["decision"] = {"action": "analysis"}
            # A refreshed assessment is a new analysis of new source. It keeps what its original was given and
            # what chose it, and takes each text at the revision registered now, which the new run records.
            # An analysis recorded with none stays without one: a refresh never selects anew.
            names, selection = specialist.provenance(analysis)
            record.state["decision"]["guidance"] = {"source": selection.get("source", "unrecorded"),
                                                    "selected": [{"id": name} for name in names],
                                                    "refreshed_from": analysis["id"]}
            link = analysis.get("follow_up")
            if link:  # And what it followed up on. Which cited files changed is worked out again for the new source.
                record.state["decision"]["follow_up"] = {field: link[field] for field in ("anchor", "latest", "focus")
                                                         if field in link}
            record.finish("dispatched")
        else:
            record.finish("routing")
        save(self.pointer, {"turn": key})
        return engine, self._dispatch(engine, record)

    def _continue(self, record, engine, config, message, status, explicit_config):
        state = record.state
        retry = message.strip().lower() in ("retry", "continue", "resume")
        if status == "select_project":
            if not retry or not explicit_config or config == Path(state["config"]):
                raise Stop("Select the requested project with --config, then talk continue, or use talk --new.")
            state.update(config=str(config), policy=engine.policy, recovery_policy=engine.recovery_policy,
                         previous_change=None, decision=state.pop("proposed_action"), **engine.recorded_context())
            record.finish("dispatched", error="")
        elif str(config) != state["config"]:
            raise Stop("Finish the pending turn or use talk --new to start a separate request.")
        elif status == "route_question":
            if len(state["answers"]) >= 3:
                raise Stop("Clarification limit reached. Use talk --new with a revised objective.")
            state["answers"].append({"question": state.pop("question"), "answer": message,
                                     **({"about": "reference"} if state.get("pending_decision") else {})})
            record.finish("routing")
        elif status == "needs_input":
            return engine.resume(state["run"], message)
        elif not retry:
            raise Stop("A turn is pending. Use talk for status, talk continue to retry, or --new for a separate request.")
        elif status == "finalizing":
            return engine.resume(state["run"])
        elif status in ("running", "interrupted", "blocked"):
            # Journal the replacement pointer before starting a fresh run against the preserved base.
            state["recovery_policy"] = engine.recovery_policy
            state.update(engine.recorded_context())
            state["retry_of"] = state["run"]
            state["run"] = run_id()
            record.finish("dispatched")
        return self._dispatch(engine, record)

    @staticmethod
    def _refer(engine, source_engine, assessment, state, decision):
        """Give a new analysis the earlier analysis it follows up on. Returns a question when that is unclear.

        Only an analysis of the same project in this conversation is in scope: the latest one and, when that
        one was itself a follow-up, the analysis it continued. Nothing else of the conversation is carried.
        """
        if not assessment or source_engine.cfg.repo != engine.cfg.repo or source_engine.policy != engine.policy:
            return None
        try:
            earlier = [engine.prior_analysis(assessment["id"])]
        except Stop:
            return None  # Not a completed analysis that can be continued: the request stands alone, as before.
        anchor = (earlier[0].get("follow_up") or {}).get("anchor")
        if isinstance(anchor, str) and anchor != earlier[0]["id"]:
            try:
                earlier.insert(0, engine.prior_analysis(anchor))
            except Stop:
                pass  # The analysis it continued is gone; the latest answer is still in scope.
        progress = state.get("reference")
        answer = state["answers"][-1]["answer"] if progress and progress.get("asked") and state["answers"] else None
        try:
            progress, question = continuity.resolve(state["message"], earlier, progress, answer,
                                                    limit=engine.follow_up_limit, project=engine.cfg.repo.name)
            if question and len(state["answers"]) >= 3:
                # No fourth question: it could not be answered. Both analyses are carried and none is preferred.
                progress.update(refs=[], loose=None, run=None, asked=None)
                question = None
            link = continuity.link(progress, earlier) if question is None else None
            if link:  # Whether even the outline fits is settled here, before a run exists.
                continuity.context([found for found in earlier if found["id"] in (link["anchor"], link.get("latest"))],
                                   dict(link, focus=continuity.focus(link.get("focus"), earlier)),
                                   {found["id"]: continuity.cited(found) for found in earlier}, "0" * 64,
                                   engine.follow_up_limit)
        except Stop as exc:
            if exc.category != "budget":
                raise
            # The project's context budget is too small to carry an earlier analysis: the request stands alone, as before.
            state.pop("reference", None)
            return None
        state["reference"] = progress
        if link:
            decision["follow_up"] = link
        return question

    def _dispatch(self, engine, record):
        state = record.state
        if state.get("retry_of"):
            old_key = state["retry_of"]
            try:
                return engine.retry(old_key, new_key=state["run"])
            except Stop:
                # A separate engine client can still own or finish the original run.
                if not engine.status_path(state["run"]).exists():
                    state["run"] = old_key
                    state.pop("retry_of")
                    record.finish("dispatched")
                raise
        source = state["source"]
        source_engine = project(Path(source["config"])) if source else None
        decision = state.get("decision")
        if decision is None:
            assessment = source_engine.status(source["id"]) if source else None
            # Routing is decided once. A question the engine asks about a reference keeps that decision.
            decision = state.get("pending_decision")
            try:
                if decision is None:
                    with engine.using_model(choice_selection(state.get("model_choice"), "questions")):
                        decision = route(engine, record, assessment)
                question = None
                if decision.get("action") == "analysis":
                    # Kept before the reference is resolved, so nothing that stops there repeats the routing call.
                    state["pending_decision"] = decision
                    question = self._refer(engine, source_engine, assessment, state, decision)
            except (Stop, OSError) as exc:
                record.finish("routing", error=str(exc), failure_category=getattr(exc, "category", "tool"))
                raise
            if "select_project" in decision:
                target = decision["select_project"]
                return record.finish("select_project", proposed_action=decision["proposed_action"],
                                     error=f"Requested project: {target}. Select its config, then talk continue.")
            if "question" in decision:
                return record.finish("route_question", question=decision["question"], error="")
            if question:  # No analysis call is made until the operator says which earlier item is meant.
                return record.finish("route_question", question=question, pending_decision=decision, error="")
            state.pop("pending_decision", None)
            state["decision"] = decision
            record.finish("dispatched", error="")
        action = decision["action"]
        message = state["message"]
        candidate_id = (state.get("previous_change") or {}).get("id")
        choice = state.get("model_choice")
        if action == "analysis":
            chosen = decision.get("guidance")
            if isinstance(chosen, list):  # A turn routed before selections were recorded named its texts in a list.
                chosen = {"source": "unrecorded", "selected": [{"id": name} for name in chosen]}
            return engine.analyze(message, key=state["run"], answers=state["answers"], from_change=candidate_id,
                                  model_selection=choice_selection(choice, "questions"),
                                  guidance=chosen, follow_up=decision.get("follow_up"))
        selection = choice_selection(choice, "changes")
        if action in ("revise", "followup"):
            try:
                if action == "revise":
                    return engine.change(message, from_change=candidate_id, key=state["run"], answers=state["answers"],
                                         model_selection=selection)
                return engine.change(message, from_analysis=source["id"], source_settings=source_engine.cfg,
                                     key=state["run"], recommendation=decision["recommendation"],
                                     require_current=True, from_change=candidate_id, answers=state["answers"],
                                     model_selection=selection)
            except Stop as exc:
                record.finish("handoff_stopped", error=str(exc),
                              **({"failure_category": exc.category} if exc.category == "unsupported" else {}))
                raise
        same_source = source_engine and source_engine.cfg.repo == engine.cfg.repo and source_engine.policy == engine.policy
        if same_source:
            try:  # The operator describes this change directly. An assessment of assumptions only is no evidence for it.
                same_source = not actions.assumed_only(source_engine.status(source["id"]).get("analysis") or {})
            except Stop:
                pass  # Not readable here: the engine refuses it with its own reason, as before.
        return engine.change(message, key=state["run"], answers=state["answers"],
                             from_analysis=source["id"] if same_source else None, model_selection=selection)
