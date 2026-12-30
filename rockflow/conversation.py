"""One durable operator conversation, with explicit host-selected project configs."""
import re
from pathlib import Path
import uuid

from . import actions, behaviors, candidates, continuity, looking, requested_checks, reviews, undo, unfinished
from . import attachments as screenshots
from . import guidance as specialist
from . import items as contract
from .behavior_examples import require_recoverable_evidence
from .core import Record, Settings, Stop, load, lock, object_keys, run_id, save, text
from .engine import Engine
from .verification import reproduction_request
from .memory import remember
from .model import accepts_png, bind_model, bind_reviewer, choice_selection, load_model, model_choice, png_limit


def project(config, *, model=False):
    cfg = Settings.parse(load(config), config.parent)
    return Engine(cfg, load_model(cfg.adapter, cfg.model_options) if model else None)


def accepts_screenshot(model, choice=None):
    """True when the model that would answer a question takes a PNG screenshot: the project's own adapter, or the
    chosen model bound to it."""
    return accepts_png(bind_model(model, choice_selection(choice, "questions")) if choice else model)


def screenshot_limit(model, choice=None):
    """The largest PNG, in bytes, that the model answering a question takes."""
    return png_limit(bind_model(model, choice_selection(choice, "questions")) if choice else model)


def check_screenshot(attachment, message, selection=None):
    """Refuse a screenshot that is not one PNG RockFlow accepts, or that comes with something it cannot go with.

    Called before anything is recorded or named after the message. Raises Stop (category "attachment").
    """
    screenshots.png(attachment)
    if message is None:
        raise Stop(screenshots.NEW_REQUEST_ONLY, category="attachment")
    if selection is not None or (isinstance(message, str) and selected(message)[2]):
        raise Stop(screenshots.NO_SELECTION, category="attachment")


def options(analysis):
    return [analysis["recommendation"], *analysis.get("alternatives", [])]


REVALIDATE = "revalidate"


def changed(engine, state):
    """' (the base branch and the checks changed)' for a refusal message, or '' when nothing can be named."""
    names = engine.changed_settings(state)
    if not names:
        return ""
    words = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
    return f" ({words} changed since it was recorded, so it cannot continue under the current settings)"


def started(state, exists):
    """The turn as it stands: one that names a revalidation whose run was never made is still at the earlier run."""
    if not state.get("revalidates") or exists:
        return state
    return {**{field: value for field, value in state.items() if field not in ("revalidates", "retry_of", "retry_rebase")},
            **state["revalidates"]}


def kept(engine, state):
    """The way on to name in a refusal when the turn's candidate can be checked again, or ''."""
    try:
        state = started(state, engine.status_path(state["run"]).exists())
        engine.candidate_can_be_revalidated(state["run"])
    except (Stop, OSError, ValueError, KeyError):
        return ""
    return " Its implementation is kept: talk revalidate checks it again, from the beginning, under the current settings."


# A request that holds implementation for this turn ("Analysis only.", "Do not implement yet.", "No implementation
# yet.", "Explain only.") is answered as an analysis without the intake call. Its options may describe changes;
# nothing starts until a later, explicit selection. The same rule is recorded in the published answer's presentation
# policy, so the router and the conversation never disagree about a hold.
ANALYSIS_ONLY = contract.HELD


def confirm_question(examples):
    """The one question of talk --confirm-example, written from the request's own examples and never by a model."""
    lines = "\n".join(f"self.assertEqual({row['operation']}({row['input']!r}), {row['expected']!r})" for row in examples)
    return ("Before this starts, confirm what it must be checked with. Reply with exactly the request's assertions and "
            "nothing else to keep them as its verification:\n" + lines + "\nAny other reply is kept with the request as "
            "your clarification, and these examples alone then no longer verify it.")


PREVIEW = ("The operator asks to see the expected behavior first, so this asks for a change: RockFlow shows that behavior and "
           "waits for a yes before any edit.")


def analysis_only(message):
    """The operator explicitly asked for an assessment and no changes; intake is not consulted."""
    return contract.held(message)


_ORDINAL_WORDS = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth")
_PICK = r"(?:option|recommendation)s?"
_WHICH = r"(?:number\s+|no\.\s*|#\s*)?(\d{1,3})\b"
# "Implement option 2", "Implement recommendation 2", "go with the second option": the operator names one displayed
# item. Only an instruction to implement, apply or take it counts: "add a second option to the menu" does not.
_SELECT = re.compile(r"^\W*(?:please\s+|ok(?:ay)?,?\s+|yes,?\s+)?(?:implement|apply|do|go\s+(?:ahead\s+)?with|proceed\s+with|"
                     r"choose|pick|take|use)\s+(?:the\s+)?(?:" + _PICK + r"\s*" + _WHICH
                     + r"|(" + "|".join(_ORDINAL_WORDS) + r")\s+" + _PICK + r"\b)", re.I)
# "Recommendation 2" anywhere names that item, as it always has.
_RECOMMENDATION = re.compile(r"\b(" + "|".join(_ORDINAL_WORDS) + r") recommendation\b|\brecommendation (?:number |#)?(\d{1,3})\b",
                             re.I)
# Another number joined to a selection: "option 2 or 3", "options 2 and 3". An ordinal joins only with its noun:
# "and the third option", never "and first run the tests".
_ALSO = re.compile(r"\s*(?:,|and|or|&|/|then|plus|to|through|-|–)\s*(?:(?:the\s+)?" + _PICK + r"\s*)?(?:number\s+|#\s*)?"
                   r"(\d{1,3}\b|(?:" + "|".join(_ORDINAL_WORDS) + r")(?=\s+" + _PICK + r"\b))", re.I)
# Any other item an instruction to implement names: "option 2, then option 3", "the second option and the third option".
_ANY = re.compile(r"\b" + _PICK + r"\s*(?:number\s+|no\.\s*|#\s*)?(\d{1,3})\b|\b(" + "|".join(_ORDINAL_WORDS) + r")\s+"
                  + _PICK + r"\b", re.I)


# A reply that is only an item: "2", "option 3", "the second", "2 please".
_BARE = re.compile(r"\W*(?:the\s+)?(?:" + _PICK + r"\s*)?(?:number\s+|#\s*)?(\d{1,3}|" + "|".join(_ORDINAL_WORDS)
                   + r")\b(?:\s+" + _PICK + r"\b)?", re.I)
SELECT_AGAIN = "That names more than one option. Which one displayed option do you want to implement?"
# A reproduction starts only on the operator's explicit reply to this question, never from the words of the request:
# "Reproduce it first; don't fix it yet, then make it pass" reads like a reproduction and asks for a fix.
REPRODUCTION_OFFER = (
    "This reads as a request to reproduce a defect without fixing it. A reproduction run adds new test modules only, "
    "runs the checks once on the original code with those tests, records what they observed and stops: nothing is "
    "fixed, reviewed or offered for Accept. To run it that way, reply: reproduce only. Any other reply handles your "
    "message as an ordinary request.")
# The reply, in any letter case, with or without quotes, a hyphen, a leading "yes," or a trailing "please". "Yes" alone
# is not one: the question asks for these words.
REPRODUCE_ONLY = re.compile(r"[\W_]*(?:(?:yes|ok(?:ay)?|sure)\W+)?reproduce[\s_-]*only(?:\W+please)?[\W_]*", re.I)


def clarifications(answers):
    """The operator's answers that count toward the clarification limit: the reproduction offer's reply does not."""
    return [answer for answer in answers if answer.get("about") != "reproduction"]


def _missing(number, count):
    if not count:
        return (f"There is no answer with numbered options here, so there is no option {number}. Which displayed option "
                "do you mean?")
    return (f"That recommendation is unavailable: the latest answer has "
            f"{'option 1' if count == 1 else f'options 1 to {count}'}, so there is no option {number}. "
            "Which displayed option do you mean?")


def _ordinal(token):
    token = token.lower()
    return int(token) if token.isdigit() else _ORDINAL_WORDS.index(token) + 1


def selected(message, *, bare=False):
    """The displayed item an operator's message selects, as (number, problem, implement).

    number is the item as typed, checked against the displayed items by the caller; problem is "ambiguous" when
    two different numbers are named, and nothing is chosen for the operator then; implement is True when the
    message is an instruction to implement, apply or take it. bare also reads a reply that is only a number, an
    ordinal or "option N": the answer to SELECT_AGAIN or to the missing-item question.
    """
    numbers, implement = set(), False
    for pattern in (_SELECT, _RECOMMENDATION):
        for match in pattern.finditer(message or ""):
            numbers.add(_ordinal(next(group for group in match.groups() if group)))
            implement = implement or pattern is _SELECT
            joined = _ALSO.match(message, match.end())
            if joined:
                numbers.add(_ordinal(joined[1]))
    if implement:  # An instruction to implement one item names no other: a second one makes it ambiguous.
        numbers.update(_ordinal(next(group for group in match.groups() if group)) for match in _ANY.finditer(message))
    if bare and not numbers:
        only = _BARE.match(message or "")
        joined = _ALSO.match(message, only.end()) if only else None
        if joined:
            numbers.update({_ordinal(only[1]), _ordinal(joined[1])})
        elif only and re.fullmatch(r"\W*(?:please)?\W*", message[only.end():], re.I):
            numbers.add(_ordinal(only[1]))
            implement = True
    if len(numbers) > 1:
        return None, "ambiguous", implement
    return (numbers.pop() if numbers else None), None, implement


# A request to explain rather than to change: "Explain the assumption about the unit."
_EXPLAIN = re.compile(r"^\W*(?:please\s+)?(?:explain|describe|challenge|expand\s+on|elaborate\s+on|justify|clarify|discuss|"
                      r"summari[sz]e|tell\s+me|what|why|how|which|is|are|does|do|can|could|would|should)\b", re.I)
# Words that ask for a change: such a message is left to routing, even when it also names an assumption.
_CHANGE = re.compile(r"\b(?:add|remove|delete|change|fix|implement|update|edit|rename|rewrite|refactor|create|write|modify|"
                     r"replace|guard|apply|make)\b", re.I)
_TURN = re.compile(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{10}")
_SEPARATE = re.compile(r"^\s*--new(?:\s+|$)")
TIMED_OUT = re.compile(r"\btimed out\b|\btimeout\b", re.I)


def separate(message):
    """(fresh, message): a message that starts with --new asks for a separate request, as talk --new does.

    For a composer that has no command-line flags, such as the dashboard's. A message that is only --new names
    no request, so it is refused rather than sent empty.
    """
    if not isinstance(message, str) or not _SEPARATE.match(message):
        return False, message
    rest = message[_SEPARATE.match(message).end():].strip()
    if not rest:
        raise Stop("Write the separate request after --new, for example “--new Where is the total computed?”.")
    return True, rest


def smaller_step(state):
    """What to do after a model call timed out. "" otherwise.

    An implementation goes on from what is recorded; any other call would be sent again as it was, so a bounded first
    step as a separate request is suggested. Nothing is retried or planned for the operator.
    """
    if (state or {}).get("status") != "blocked" or not (
            state.get("failure_category") == "local_deadline"
            or state.get("failure_category") == "temporary_failure" and TIMED_OUT.search(str(state.get("error", "")))):
        return ""  # Only a model call that timed out: a Git or check timeout is not helped by a smaller question.
    stopped = state.get("deadline_recovery") or {}
    if "reads" in stopped and "timeout" in (state.get("model_selection") or {}):
        # A selected model's own timeout is recorded with the task and applies ahead of the connection's deadlines.
        return ("Continue keeps the plan, reads the files it had inspected again and asks for a smaller batch of edits. "
                "This task keeps its selected model's own deadline: if it stops again, give that model a longer timeout "
                "and send the request again with --new.")
    if "reads" in stopped and (state.get("runtime_identity") or {}).get("adapter") == "custom":
        # The engine cannot tell a private adapter's deadline from its other options: a changed one ends the turn.
        return ("Continue keeps the plan, reads the files it had inspected again and asks for a smaller batch of edits, "
                "under the same deadline. After any change to this private model connection, a longer deadline included, "
                "this turn cannot be continued: send the request again with --new.")
    if "reads" in stopped:
        return ("Continue keeps the plan, reads the files it had inspected again and asks for a smaller batch of edits. "
                + ("The deadline stopped this more than once: " if stopped.get("times", 0) > 1 else "If it stops again, ")
                + "raise the implementation deadline in the model connection first.")
    return ("Continuing would send the same request again, which may time out again. To make progress, start a separate, "
            "smaller first step with --new, for example: --new Which files implement this? Then ask about those files.")


def route(engine, record, assessment):
    state = record.state
    # A hold counts in the request and in every reply to a question about it, before any model decides anything.
    # A request with a screenshot is read-only feedback, like an explicit hold.
    if (analysis_only(state["message"]) or any(contract.reply_held(answer["answer"]) for answer in state["answers"])
            or screenshots.attached(state)):
        return {"action": "analysis"}
    if state.get("confirm_example"):
        # The operator asked for this question and typed a change made only of exact calls: there is nothing for a
        # model to route. The reply is an ordinary clarification, held to the same rules as any other.
        if not any(answer.get("about") == "example" for answer in state["answers"]):
            return {"question": confirm_question(requested_checks.requested_examples(state["message"])), "about": "example"}
        return {"action": "change", "target": engine.cfg.repo.name}
    if assessment and contract.is_contract(assessment):
        engine.completed_analysis(assessment)  # Its summary is read below only once its snapshot is checked.
    choices = options(assessment["analysis"]) if assessment else []
    same_project = assessment and assessment["repo"] == str(engine.cfg.repo)
    context = {
        "message": state["message"], "selected_project": str(engine.cfg.repo),
        "selected_name": engine.cfg.repo.name, "clarifications": state["answers"],
        "recommendation_count": len(choices), "recommendations": choices if same_project else [],
        "previous_change": state.get("previous_change"),
        "assessment_request": assessment["request"] if same_project else None,
    }
    words = [state["message"], *(answer["answer"] for answer in state["answers"])]
    # Only where the project has such questions asked: elsewhere a change would start without one.
    preview = engine.cfg.ask_about_tests and any(map(behaviors.previewed, words))
    if preview:
        context["preview_requested"] = PREVIEW
    if same_project and specialist.recorded(assessment):  # So a follow-up can be chosen for in the light of it.
        context["assessment_guidance"] = specialist.recorded(assessment)
    # "Implement option 2" selects displayed item 2, deterministically. The latest message or answer that names an
    # item decides, except that once one is an instruction to implement, only another such instruction (or the bare
    # number answering a selection question) replaces it: "keep recommendation 1's wording" selects nothing.
    number, problem, implement = None, None, False
    for said, bare in [(state["message"], False)] + [(answer["answer"], answer.get("about") == "selection")
                                                     for answer in state["answers"]]:
        found = selected(said, bare=bare)
        if found[:2] != (None, None) and (found[2] or not implement):
            number, problem, implement = found
    # A button sends the binding of the option it showed. The message may name it too, but never another one.
    pressed = state.get("selection") if (state.get("selection") or {}).get("origin") == "button" else None
    if reproduction_request(state["message"]) and not implement and pressed is None:
        # Offered from the operator's words and started only by their explicit reply, without a routing call: a
        # change run of its own in this project. An option chosen in the message, a reply or a button is never
        # offered one: the selection is routed as usual (and Engine.change refuses a reproduction with an item).
        # Any reply but "reproduce only" routes the message as usual.
        replies = [answer["answer"] for answer in state["answers"] if answer.get("about") == "reproduction"]
        if not replies:
            return {"question": REPRODUCTION_OFFER, "about": "reproduction"}
        if REPRODUCE_ONLY.fullmatch(replies[-1]):
            return {"action": "change", "target": engine.cfg.repo.name, "reproduction": True}
    if pressed is not None:
        if number is None and not problem:
            number, implement = pressed.get("display_number"), True
        elif problem or number != pressed.get("display_number"):
            raise contract.selection_stop(f"The button selected option {pressed.get('display_number')}, but the "
                                          "message names another (conflicting item).")
        implement = True  # A button is an instruction to implement the option it showed.
    # An instruction to implement an item that is ambiguous or missing is asked about before any routing call.
    # A mention of one ("Explain recommendation 2 of the earlier review") may be about another analysis, so it is
    # checked only if routing turns it into a change.
    if implement and problem:
        return {"question": SELECT_AGAIN, "about": "selection"}
    if implement and number is not None and not 1 <= number <= len(choices):
        return {"question": _missing(number, len(choices)), "about": "selection"}
    if implement and number is not None and contract.is_contract(assessment):
        # "Implement option N" is resolved here, once, through the published display map, and saved before the
        # routing call. Nothing later reads the option's position or wording to decide which item it was.
        published = engine.completed_analysis(assessment)
        if pressed is not None:
            contract.resolve(published, pressed)
        else:
            state["selection"] = contract.binding(published, number, "typed")
        record.note("selection_bound", selection=state["selection"])
    elif pressed is not None:
        raise contract.selection_stop("That button belongs to an answer without published options.")

    asked = []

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
            if problem:
                return {"question": SELECT_AGAIN}
            if number is not None and not 1 <= number <= len(choices):
                return {"question": _missing(number, len(choices))}
            if number is not None and (not followup or reply["recommendation"] != number):
                # Never substitute a different option for the one the operator typed, or start a change in its place.
                raise Stop(f"Honor the operator's explicit recommendation number: return followup with recommendation "
                           f"{number}, or a question.")
            if followup:
                index = reply["recommendation"]
                if type(index) is not int or not 1 <= index <= len(choices):
                    return {"question": "Which assessment and recommendation do you mean?"}
            if state.get("selection") and target != engine.cfg.repo.name:
                # The selected option is carried out in the project selected for this turn, or not at all.
                raise Stop(f"The selected option is for {engine.cfg.repo.name}: return followup with target "
                           f"{engine.cfg.repo.name}, or a question (conflicting destination).")
            if reply["action"] == "revise" and (not state.get("previous_change") or target != engine.cfg.repo.name):
                return {"question": "Which change in the selected project should this revise?"}
            if target != engine.cfg.repo.name:
                return {"select_project": target, "proposed_action": reply}
        else:
            object_keys(reply, ("action",))
            if reply["action"] != "analysis":
                raise Stop("Choose analysis, change, followup, or a question.")
            if implement:  # "Implement option 2" is not answered by an analysis in its place.
                raise Stop(f"Honor the operator's explicit recommendation number: return followup with recommendation "
                           f"{number}, or a question.")
            if preview and not asked:  # An answer has nothing to say yes to.
                asked.append(True)
                raise Stop(PREVIEW + " Return change, followup or revise, or a question if it is unclear what to change.")
            if preview and not any(map(behaviors.asks, words)):  # The same again. Only a message that asks something may be a question.
                return {"question": "What should change? I will show you the expected behavior first, and write nothing before your yes."}
            # The operator's own wording comes first, then the names this reply chose (an empty list is a
            # choice of none), and only a reply without a list leaves it to the narrow keyword.
            reply["guidance"] = specialist.decide(state["message"], nominated=named)
        return reply

    return engine._ask("intake", context, None, record, validate, suffix=specialist.intake_suffix(),
                       # Routing cannot see the files that later steps can.
                       look=lambda decided: looking.ROUTING if looking.asks_for_data(decided.get("question")) else "")


class Conversation:
    def __init__(self, directory, chats=None):
        """chats: a function giving {run: {"title", "trashed"}} of the project's chats. Without it there is one conversation, as on
        the command line, and unfinished work of another is never offered."""
        self.directory, self.chats = directory.resolve(), chats
        self.pointer = self.directory / "current.json"

    def identity(self):
        """This conversation's stable identity, created with its first turn and recorded in published answers."""
        path = self.directory / "identity.json"
        try:
            value = load(path).get("conversation")
            if isinstance(value, str) and re.fullmatch(r"cv-[0-9a-f]{32}", value):
                return value
        except (OSError, ValueError, AttributeError):
            pass
        if path.exists():
            raise Stop(f"The conversation identity in {path} is damaged. Start a new conversation.", category="integrity")
        value = "cv-" + uuid.uuid4().hex
        save(path, {"conversation": value})
        return value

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

    def send(self, message, config=None, *, fresh=False, model=None, selection=None, attachment=None,
             scope_confirmation=None, confirm_example=False):
        """Send one operator message. model applies only to a message that starts a new task.

        selection is the binding a button carries (rockflow.items.binding): the option exactly as it was shown.
        It is checked against the latest answer before anything is recorded, and a stale one is refused.
        scope_confirmation is the dashboard choice for the current intake question and its displayed examples.

        attachment is one PNG screenshot, as bytes, for a new read-only request. It is checked, and the project's
        model connection must accept it, before anything is recorded; a message it cannot go with is refused whole
        and never sent without it. Only that one was attached is recorded (rockflow.attachments.marker).

        confirm_example starts a separate request made only of exact examples with one fixed question, before any
        model call: the operator restates the assertions, or clarifies the request, and the change then starts.
        """
        engine, state = self._send(message, config, fresh=fresh, model=model, selection=selection,
                                   attachment=attachment, scope_confirmation=scope_confirmation,
                                   confirm_example=confirm_example)
        if message is not None and state.get("request") and "review_preset" not in state:
            remember(engine, state)
        return engine, state

    def review(self, config, preset, focus="", *, model=None):
        """Start one explicit review in a fresh conversation."""
        message = reviews.request(preset, focus)
        config = config.resolve()
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        with lock(self.directory / "conversation.lock"):
            if self._record() is not None:
                raise Stop("Start the review in a new review chat.", category="review")
            return self._start_turn(config, project(config, model=True), message, None, model=model, review=preset)

    def _send(self, message, config=None, *, fresh=False, model=None, selection=None, attachment=None,
              scope_confirmation=None, confirm_example=False):
        if attachment is not None:
            check_screenshot(attachment, message, selection)
        if confirm_example:
            if selection is not None or attachment is not None or scope_confirmation is not None or not (
                    requested_checks.requested_examples(message)):
                raise Stop("--confirm-example needs a request made only of exact examples, such as: "
                           'Fix labels.tidy(" Fern ") to return "fern".')
            if self.pointer.exists() and not fresh:
                raise Stop("Start it as a separate request: talk --new --confirm-example ...")
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        if selection is not None and (fresh or message is None or not isinstance(selection, dict)
                                      or selection.get("origin") != "button"):
            raise contract.selection_stop("A button selection must be sent with its message to the latest answer.")
        if message is None and not fresh and scope_confirmation is None:
            record = self._record()
            if record is None:
                raise Stop("Start with --config PROJECT.json talk 'your objective'")
            engine = project(Path(record.state["config"]))
            if config and config.resolve() != Path(record.state["config"]):
                raise Stop("The current turn belongs to " + record.state["config"])
            if not engine.matches_policy(record.state):
                raise Stop("The stored project configuration changed" + changed(engine, record.state)
                           + ". Select the intended config and use talk --new." + kept(engine, record.state))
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
            if behaviors.BUTTON.fullmatch(message.strip()):  # Under the lock: an answer from elsewhere counts first.
                if previous and not engine.matches_policy(previous.state):
                    raise Stop("The stored project configuration changed" + changed(engine, previous.state)
                               + ". Select the intended config and use talk --new." + kept(engine, previous.state))
                behaviors.awaited(message, {} if fresh or not previous else self._result(previous, engine))
            if scope_confirmation is not None:
                expected = requested_checks.scope_choice(previous.state) if previous else None
                if (scope_confirmation != expected or message != requested_checks.PROJECT_SCOPE_REPLY or fresh
                        or selection is not None or attachment is not None or str(config) != previous.state["config"]
                        or engine.identity != previous.state.get("project_identity")):
                    raise Stop("That confirmation does not match the current project, question and examples. "
                               "Review the current question.")
            if previous and "review_preset" in previous.state:
                if fresh or attachment is not None or selection is not None or str(config) != previous.state["config"]:
                    raise Stop(reviews.SCOPE, category="review")
                if not engine.matches_policy(previous.state):
                    raise Stop("Project settings changed. Start another review with Reviews.", category="review")
                result = self._result(previous, engine)
                status = result["status"]
                if status == "blocked":
                    require_recoverable_evidence(result)
                retry = message.strip().lower() in ("retry", "continue", "resume")
                if status != "needs_input" and not (retry and status in ("dispatched", "running", "interrupted", "blocked")):
                    raise Stop(reviews.SCOPE, category="review")
                engine.model = load_model(engine.cfg.adapter, engine.cfg.model_options)
                return engine, self._continue(previous, engine, config, message, status, explicit_config)
            command = message.strip()
            decided = re.match(r"continue:\s*(.*)", command, re.I | re.S)
            if decided and previous and not fresh and attachment is None and selection is None:
                stopped = self._stopped_candidate(previous)
                if stopped and stopped[1]["status"] == "blocked":  # Anything else is an ordinary message that begins so.
                    return self._decide(previous, stopped, decided[1].strip())
            if previous and not fresh and attachment is None and selection is None and command.lower() == REVALIDATE:
                return engine, self._revalidate(previous, engine, config)
            if previous and not fresh and attachment is None and selection is None and (
                    command.lower() == "abandon" or command.lower().startswith("revise:")):
                stopped = self._stopped_candidate(previous)
                if stopped:
                    # The candidate ends here, by the operator's decision. Nothing of it reaches the target, and a
                    # revised request starts on its own: no approval, plan or result of the abandoned one goes with it.
                    revised = command[len("revise:"):].strip() if command.lower() != "abandon" else None
                    if revised == "":
                        raise Stop("Say what the request should be now: revise: <the revised request>")
                    if revised is not None:
                        # Whatever would refuse the revised request before it starts refuses it here, while the
                        # candidate still stands: abandoning cannot be undone.
                        choice = model_choice(model)
                        adapter = load_model(engine.cfg.adapter, engine.cfg.model_options)
                        for purpose in ("questions", "changes") if choice else ():
                            bind_model(adapter, choice_selection(choice, purpose))
                            bind_reviewer(adapter, choice_selection(choice, purpose))
                    abandoned = stopped[0].abandon(stopped[1]["id"])
                    if revised is None:
                        return stopped[0], abandoned
                    message, fresh = revised, True
            # A clarification answer settles its own request and stays with its run. It is not saved as one of the
            # project_decisions for later requests: "assume one open rule" would become a decision. A decisions file
            # written before this is still read, and never rewritten.
            memory = self.directory / (engine.policy + ".decisions.json")
            engine.decisions = load(memory) if memory.exists() else []
            source = None
            candidate = None
            if previous and not fresh:
                old = previous.state
                old_engine = project(Path(old["config"]))
                if not old_engine.matches_policy(old):
                    raise Stop("The previous project's configuration changed" + changed(old_engine, old)
                               + ". Use talk --new for a separate request." + kept(old_engine, old))
                result = self._result(previous, old_engine)
                status = result["status"]
                if status == "blocked":
                    require_recoverable_evidence(result)
                pending = status in ("select_project", "routing", "route_question", "dispatched", "running",
                                     "interrupted", "blocked", "finalizing", "needs_input")
                refresh = message.strip().lower() == "refresh"
                listed = status == "route_question" and "listing" in old
                if listed and not (unfinished.CONTINUE.fullmatch(message) or unfinished.FRESH.fullmatch(message)
                                   or unfinished.asked(message) and unfinished.named(message)):
                    pending = False  # A list asks nothing, so any other message is new work.
                elif pending and not (status == "route_question" and "unfinished" in old) and unfinished.asked(message):
                    key = unfinished.named(message)
                    if key == old["run"] and status in ("interrupted", "blocked"):
                        message = "continue"
                    elif key:
                        raise Stop(f"Run {key} is this chat's own, and it waits for the answer asked above. Nothing was started." if key == old["run"]
                                   else f"This chat has work of its own that is not finished, so run {key} was not started. Open a new chat and "
                                   f"send continue {key} there.", category="selection")
                # A pending request that had a screenshot can never go on, so a message that brings one is that
                # request sent again. Any other pending turn would take the message as its answer.
                again = attachment is not None and pending and screenshots.attached(old)
                if attachment is not None and (refresh or (pending and not again)):
                    # It would be an answer to the pending turn, or a repeat of an earlier request: neither is new.
                    raise Stop(screenshots.NEW_REQUEST_ONLY, category="attachment")
                if screenshots.attached(old) and pending and not again and (
                        status != "running" or message.strip().lower() in ("retry", "continue", "resume")):
                    # The image is gone, so the request cannot go on, be answered or be sent again as it was.
                    raise Stop(screenshots.NOT_KEPT, category="attachment")
                if refresh and (screenshots.attached(result) or (
                        status == "handoff_stopped" and old["source"]
                        and screenshots.attached(project(Path(old["source"]["config"])).status(old["source"]["id"])))):
                    raise Stop(screenshots.NOT_KEPT, category="attachment")  # Asking again needs the screenshot again.
                if status == "handoff_stopped" and refresh and old["source"]:
                    config = Path(old["source"]["config"])
                    engine = project(config, model=True)
                    original = engine.status(old["source"]["id"])
                    return self._start_turn(config, engine, original["request"], None, analysis=original, model=model,
                                            candidate=self._assessed(engine, old_engine, old, original))
                if (status == "analyzed" and message.strip().lower() == "refresh" and selection is None
                        and (not contract.is_contract(result) or contract.overlength(old_engine.completed_analysis(result)))):
                    # An answer recorded before published options, or over a length limit: none of them can be implemented, so
                    # refresh asks its question again, read-only, and the new answer publishes options to choose from.
                    # The earlier record stays as it was.
                    config = Path(old["config"])
                    engine = project(config, model=True)
                    return self._start_turn(config, engine, result["request"], None, analysis=result, model=model,
                                            candidate=self._assessed(engine, old_engine, old, result))
                if selection is not None and (status != "analyzed" or selection.get("run") != result["id"]):
                    # An option of an earlier answer, or of an answer since refreshed, selects nothing now.
                    raise contract.selection_stop("That option belongs to an earlier answer (stale selection).")
                if pending and not again:
                    engine.model = load_model(engine.cfg.adapter, engine.cfg.model_options)
                    return engine, self._continue(previous, engine, config, message, status, explicit_config,
                                                  scope_confirmation=scope_confirmation)
                if status == "ready" and engine.policy == old_engine.policy:
                    candidate = {"id": result["id"], "request": result["request"], "commit": result["commit"],
                                 "summary": result["attempts"][-1]["summary"], "checks": result["plan"]["checks"]}
                if status == "analyzed":
                    if engine.policy == old_engine.policy:
                        candidate = old.get("previous_change")
                    source = {"config": old["config"], "id": result["id"]}
                elif ((status != "handoff_stopped" or old.get("failure_category") in ("unsupported", "selection"))
                      and old.get("source") and engine.policy == old_engine.policy):
                    # A hand-off refused for want of evidence, or a refused selection (stale, mismatched, ineligible),
                    # leaves its assessment there to discuss, with the candidate it assessed, so another of its options
                    # can still be taken up.
                    source = old["source"]
                    if status == "handoff_stopped" or listed:
                        candidate = old.get("previous_change")
            elif selection is not None:
                raise contract.selection_stop("There is no answer in this conversation for that option to select from.")
            if candidate and undo.in_history(engine, candidate):
                candidate = None  # It was taken out again: what is asked now starts from the project as it is.
            engine.model = load_model(engine.cfg.adapter, engine.cfg.model_options)
            return self._start_turn(config, engine, message, source, candidate=candidate, model=model,
                                    selection=selection, attachment=attachment, confirm_example=confirm_example)

    @staticmethod
    def _assessed(engine, old_engine, old, answer):
        """The unaccepted candidate an answer over a length limit was about, for the refresh of that answer. None for any other."""
        candidate = old.get("previous_change") if engine.policy == old_engine.policy else None
        if not candidate or not contract.overlength(answer.get("published")) or not answer.get("previous_candidate") or undo.in_history(engine, candidate):
            return None
        return candidate

    def _start_turn(self, config, engine, message, source, analysis=None, candidate=None, model=None, selection=None,
                    attachment=None, review=None, confirm_example=False):
        choice = model_choice(model)
        purposes = ("questions",) if review is not None else ("questions", "changes")
        for purpose in purposes if choice else ():
            # Refuse an adapter that cannot run the chosen model before anything is recorded.
            bind_model(engine.model, choice_selection(choice, purpose))
            bind_reviewer(engine.model, choice_selection(choice, purpose))
        if attachment is not None and not accepts_screenshot(engine.model, choice):
            # Likewise a connection that takes no screenshot: the message is refused whole, never sent without it.
            raise Stop(screenshots.UNSUPPORTED, category="attachment")
        if attachment is not None:
            screenshots.within(attachment, screenshot_limit(engine.model, choice))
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
        if selection is not None:  # Saved with the turn, before any routing call.
            record.state["selection"] = dict(selection)
        if attachment is not None:  # That a screenshot came with it. The image itself is passed on, never saved.
            record.state["attachment"] = screenshots.marker()
        if confirm_example:
            record.state["confirm_example"] = True
        if self.chats is not None and not self.pointer.exists() and not (source or attachment or selection or confirm_example or review or analysis):
            record.state["first_in_chat"] = True  # Only here may unfinished work of another chat be offered.
        if review is not None:
            record.state["review_preset"] = review
            record.state["decision"] = {"action": "analysis"}
            record.finish("dispatched")
        elif analysis:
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
        return engine, self._dispatch(engine, record, attachment)

    @staticmethod
    def _authorize(record, decision=None):
        """Stop a change, follow-up or revision whose turn follows screenshot feedback, or an answer over a length limit. Analyses pass.

        Called with the decision routing just made, and again before every saved decision is acted on: a turn
        left waiting is handed over, retried, resumed, finalized or moved to another project only after this.
        The check is the recorded source alone, never the wording of the message. The turn ends, nothing is
        planned or written, and the answer stays to ask about.

        The source's record is read as it was saved, whatever the project's settings are now: what it says about
        a screenshot does not depend on them. One that cannot be read at all says nothing, and the hand-off that
        follows deals with it as it always has.
        """
        state = record.state
        decision = decision or state.get("decision") or state.get("proposed_action") or {}
        source = state.get("source")
        if (decision.get("proposed_action") or decision).get("action") not in ("followup", "change", "revise") or not source:
            return
        try:
            answered = load(project(Path(source["config"])).status_path(source["id"]))
        except (OSError, ValueError):
            return
        why = screenshots.SEPARATE_REQUEST if screenshots.attached(answered) else (
            contract.TOO_LONG if contract.overlength(answered.get("published")) else "")
        if why:
            record.finish("handoff_stopped", error=why, failure_category="unsupported")
            raise Stop(why, category="unsupported")

    def _revalidate(self, record, engine, config):
        """Check the turn's candidate again, from the beginning, under the project's current settings and target.

        The one way on for a turn whose settings changed, and always an explicit request. The turn then belongs to
        the current settings and names a new run; the earlier run keeps its record. When none can start, the turn
        stays exactly as it was.
        """
        state = record.state = started(record.state, engine.status_path(record.state["run"]).exists())
        if str(config) != state["config"]:
            raise Stop("This conversation's candidate belongs to " + state["config"] + ". Nothing was checked again.")
        if state["status"] != "dispatched" or "review_preset" in state or not engine.status_path(state["run"]).exists():
            raise Stop("This conversation has no candidate to check again.")
        engine.candidate_can_be_revalidated(state["run"])
        engine.model = load_model(engine.cfg.adapter, engine.cfg.model_options)
        fields = ("policy", "recovery_policy", "source", "previous_change", "run", "retry_of", "retry_rebase", *engine.recorded_context())
        before = {field: state[field] for field in fields if field in state}
        # Journaled with the new run's name first, so an interrupted request goes on with this one instead of another.
        # The answer the turn came from belongs to the earlier settings, so it is no source for what follows.
        state.update(policy=engine.policy, recovery_policy=engine.recovery_policy, source=None, previous_change=None,
                     retry_of=state["run"], run=run_id(), revalidates=before, **engine.recorded_context())
        state.pop("retry_rebase", None)
        record.finish("dispatched", error="")
        return self._start_revalidation(engine, record)

    @staticmethod
    def _start_revalidation(engine, record):
        state = record.state
        try:
            result = engine.revalidate(state["retry_of"], new_key=state["run"])
        except (Stop, OSError) as exc:
            if not engine.status_path(state["run"]).exists():
                before = state.pop("revalidates")
                # An offer that was answered had no decision and no run yet: back at the question, none of this one's stays.
                for field in ("retry_of", "retry_rebase", *(("decision", "continues", "run") if "status_before" in before else ())):
                    state.pop(field, None)
                state.update(before)
                status = state.pop("status_before", "dispatched")
                record.finish(status, **({"error": str(exc), "failure_category": "selection"} if status == "handoff_stopped" else {}))
            raise
        return result

    def _offer_unfinished(self, engine, record):
        """The question about unfinished work of another chat that this first message may be about, or None.

        Looked for once per chat, by the engine and without a model call. Nothing goes on by itself."""
        state = record.state
        if not state.pop("first_in_chat", False):
            return None
        rows = unfinished.find(engine, state["message"], self.chats() if self.chats else {})
        if not rows:
            return None
        record.note("unfinished_offered", runs=[row["run"] for row in rows])
        return record.finish("route_question", question=unfinished.question(rows), unfinished=rows, error="")

    def _answer_unfinished(self, record, engine, message):
        """Go on with exactly the change that was shown, as a new run, or start the request from scratch."""
        state = record.state
        row = unfinished.answer(message, state["unfinished"])
        if row is None and "listing" in state:
            raise Stop("Nothing was started. Write what you want to do, or continue and a run number.")
        if isinstance(row, str):  # Named by its number, and not among those shown.
            row = unfinished.pick(engine, row, self.chats() if self.chats else {})
        if row is None:
            state.pop("question")
            record.note("unfinished_declined", runs=[item["run"] for item in state.pop("unfinished")])
            record.finish("routing")
            return self._dispatch(engine, record)
        if candidates.recorded_tree(engine.recorded_run(row["run"])) != row["tree"]:
            raise Stop("That change went on in its own chat since this question was asked. Nothing was started. Open that chat, or reply new.")
        if "listing" in state:
            unfinished.pick(engine, row["run"])
        engine.candidate_can_be_revalidated(row["run"])
        return self._go_on(record, engine, row, "route_question")

    def _go_on(self, record, engine, row, status_before):
        state = record.state
        fields = ("question", "unfinished", "listing", "pending_decision", "run", "decision")
        before = {field: state.pop(field) for field in fields if field in state}
        # Journaled first, as a revalidation is, so an interrupted answer goes on with this run and starts no other.
        state.update(retry_of=row["run"], run=run_id(), decision={"action": "change", "target": engine.cfg.repo.name}, continues=row["run"],
                     revalidates=dict(before, status_before=status_before))
        record.note("unfinished_continued", run=row["run"], tree=row["tree"])
        record.finish("dispatched", error="")
        return self._start_revalidation(engine, record)

    def _named_or_listed(self, record, engine):
        """Go on with the run the message names, or list what is kept. None for any other message. No model decides either."""
        state = record.state
        chats = self.chats() if self.chats else {}
        try:
            key = unfinished.named(state["message"])
            if key:
                row = unfinished.pick(engine, key, chats)
        except Stop as exc:
            record.finish("handoff_stopped", error=str(exc), failure_category="selection")
            raise
        if key:
            state.pop("first_in_chat", None)
            state.update(source=None, previous_change=None)  # The named change came from neither.
            return self._go_on(record, engine, row, "handoff_stopped")
        if not unfinished.LIST.fullmatch(state["message"]):
            return None
        rows, more = unfinished.kept(engine, chats)
        return record.finish("route_question", question=unfinished.listing(rows, more), unfinished=rows, listing=True, error="")

    def _decide(self, previous, stopped, said):
        """Go on with the stopped change of this chat, with what the operator decided about the stop."""
        if not said or stopped[0].recovery_mode(stopped[1]["id"]) != "resume":
            raise Stop("Nothing was started. " + ("Write your decision after it, continue: <what should happen>." if not said else
                       "continue: and a decision goes to a stopped change whose work is still in place."
                       " Send continue alone, or revise: and "
                       "the request as it should be now."), category="selection")
        if contract.reply_held(said):
            raise Stop(contract.WAITS, category="selection")
        engine, run = stopped
        requested_checks.keep_examples(run, said)
        require_recoverable_evidence(run)
        engine.model = load_model(engine.cfg.adapter, engine.cfg.model_options)
        self._authorize(previous)
        previous.state["recovery_policy"] = engine.recovery_policy
        previous.state.update(engine.recorded_context())
        previous.finish("dispatched")
        return engine, engine.resume_blocked(run["id"], said)

    def _stopped_candidate(self, previous):
        """(engine, run) when the previous turn is a candidate that stopped or waits for an approval. Else None."""
        old = previous.state
        if old.get("status") != "dispatched" or "review_preset" in old:
            return None
        engine = project(Path(old["config"]))
        if not engine.matches_policy(old):
            return None
        run = self._result(previous, engine)
        waiting = run["status"] == "needs_input" and (run.get("test_review_tree") or run.get("behavior_review")
                                                      or run.get("scope_review") or run.get("run_review")
                                                      or run.get("rebuild_review"))
        if "checkout" in run and (run["status"] in ("blocked", "interrupted", "running") or waiting):
            return engine, run
        return None

    def _continue(self, record, engine, config, message, status, explicit_config, *, scope_confirmation=None):
        state = record.state
        self._authorize(record)  # Before the waiting turn is touched: a refused one is not retried or resumed.
        retry = message.strip().lower() in ("retry", "continue", "resume")
        if status == "select_project":
            if not retry or not explicit_config or config == Path(state["config"]):
                raise Stop("Select the requested project with --config, then talk continue, or use talk --new.")
            state.update(config=str(config), policy=engine.policy, recovery_policy=engine.recovery_policy,
                         previous_change=None, decision=state.pop("proposed_action"), **engine.recorded_context())
            record.finish("dispatched", error="")
        elif str(config) != state["config"]:
            raise Stop("Finish the pending turn or use talk --new to start a separate request.")
        elif status == "route_question" and "unfinished" in state:
            return self._answer_unfinished(record, engine, message)
        elif status == "route_question":
            if len(clarifications(state["answers"])) >= 3:
                raise Stop("Clarification limit reached. Use talk --new with a revised objective.")
            about = state.pop("question_about", None)
            about = "reference" if state.get("pending_decision") else about
            answer = {"question": state.pop("question"), "answer": message}
            if about:
                answer["about"] = about
            if scope_confirmation is not None:
                answer["confirmed_scope"] = scope_confirmation["scope"]
            state["answers"].append(answer)
            record.finish("routing")
        elif status == "needs_input":
            return engine.resume(state["run"], message)
        elif not retry:
            raise Stop("A turn is pending. Use talk for status, talk continue to retry, or --new for a separate request "
                       "(in the dashboard, start the message with --new).")
        elif status == "finalizing":
            return engine.resume(state["run"])
        elif status in ("running", "interrupted", "blocked"):
            state["recovery_policy"] = engine.recovery_policy
            state.update(engine.recorded_context())
            try:
                mode = engine.recovery_mode(state["run"])
            except Stop:
                mode = "retry"
            if mode == "resume":
                # The candidate is still staged in its checkout: the same run goes on, with its records.
                record.finish("dispatched")
                return engine.resume_blocked(state["run"])
            # Journal the replacement pointer before starting a fresh run against the preserved base, or against
            # the target as it is now when it moved under this candidate.
            state["retry_of"] = state["run"]
            state["run"] = run_id()
            state.pop("revalidates", None)
            state.pop("retry_rebase", None)
            if mode == "rebase":
                state["retry_rebase"] = True
            record.finish("dispatched")
        return self._dispatch(engine, record)

    @staticmethod
    def _scope(engine, source_engine, assessment):
        """The analyses a follow-up is resolved against by default, earlier first, or None when there are none.

        Only an analysis of the same project in this conversation is in scope: the latest one and, when that
        one was itself a follow-up, the analysis it continued.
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
        return earlier

    def _recent(self, engine, current, limit=6):
        """Completed analyses of this project in this conversation, newest first. Nothing outside it is read."""
        found = []
        turns = sorted((path for path in self.directory.iterdir() if path.is_dir() and _TURN.fullmatch(path.name)), reverse=True)
        for directory in turns[:24]:
            if directory.name == current:
                continue
            try:
                found.append(engine.prior_analysis(load(directory / "run.json")["run"]))
            except (Stop, OSError, ValueError, KeyError, TypeError):
                continue  # Not a completed analysis of this project and settings.
            if len(found) >= limit:
                break
        return found

    @staticmethod
    def _when(engine, found):
        """When an analysis was recorded, for ordering. Run ids and times have one-second resolution, so two runs of
        one second are told apart by when their records were last written."""
        try:
            written = engine.status_path(found["id"]).stat().st_mtime_ns
        except (OSError, Stop):
            written = 0
        return str(found.get("created", "")), written, found["id"]

    @staticmethod
    def _about(earlier, recent, state, progress, answer, order=lambda found: found["id"]):
        """Resolve "the assumption about the unit" against the eligible recent analyses. Returns (progress, states,
        question), or the arguments unchanged when the message names no assumption by what it is about.

        Eligible are the analyses in scope and this conversation's other recent analyses of the project. One that
        states an assumption about those words is chosen; when several do, the operator is asked which.
        """
        words = continuity.topic(state["message"])
        if not words or (progress is not None and not progress.get("pool")):
            return progress, earlier, None
        known = {found["id"]: found for found in recent + earlier}
        if progress is not None:
            pool = [known[key] for key in progress["pool"] if key in known]
            if progress.get("asked") != "assumption":
                return progress, pool or earlier, None  # Already settled; a later question is resolve()'s own.
            chosen = continuity.pick(answer, pool)
            if chosen is None:
                if re.match(r"^\W*(?:both|either|all|none|neither|no|not)\b", answer or "", re.I):
                    return None, earlier, None  # No one analysis is meant: resolved as any other reference.
                return progress, pool, "I could not tell which you mean. " + continuity.which(pool, words)
            pool = [known[chosen]]
        else:
            candidates = sorted(known.values(), key=order)  # Earlier first.
            pool = [found for found in candidates if any(continuity.stated(found, words))]
            if not pool:
                return progress, earlier, None
            if len(pool) > 1:
                return ({"refs": [], "loose": None, "run": None, "asked": "assumption",
                         "pool": [found["id"] for found in pool]}, pool, continuity.which(pool, words))
        numbers, _ = continuity.stated(pool[0], words)
        return ({"refs": [{"kind": "assumption", "number": number} for number in numbers], "loose": None,
                 "run": pool[0]["id"], "asked": None, "pool": [pool[0]["id"]]}, pool, None)

    def _asks_about_assumption(self, engine, source_engine, assessment, state, recent):
        """True when the message asks about an earlier assumption that an eligible analysis states.

        Only a question or a request to explain, never an instruction to change anything or a numbered selection.
        """
        message = state["message"]
        words = continuity.topic(message)
        earlier = self._scope(engine, source_engine, assessment)
        if (not words or earlier is None or selected(message)[:2] != (None, None) or _CHANGE.search(message)
                or not (message.rstrip().endswith("?") or _EXPLAIN.match(message))):
            return False
        return any(any(continuity.stated(found, words)) for found in earlier + list(recent))

    def _refer(self, engine, source_engine, assessment, state, decision, recent=()):
        """Give a new analysis the earlier analysis it follows up on. Returns a question when that is unclear.

        Only an analysis of the same project in this conversation is in scope: see _scope(). A message that names
        an assumption by what it is about may also reach this conversation's other recent analyses of the project.
        Nothing else of the conversation is carried.
        """
        earlier = self._scope(engine, source_engine, assessment)
        if earlier is None:
            return None
        progress = state.get("reference")
        answer = state["answers"][-1]["answer"] if progress and progress.get("asked") and state["answers"] else None
        try:
            progress, earlier, question = self._about(earlier, list(recent), state, progress, answer,
                                                      lambda found: self._when(engine, found))
            if question is None:
                progress, question = continuity.resolve(state["message"], earlier, progress,
                                                        answer if (progress or {}).get("asked") else None,
                                                        limit=engine.follow_up_limit, project=engine.cfg.repo.name)
            if question and len(clarifications(state["answers"])) >= 3:
                # No fourth question: it could not be answered. Both analyses are carried and none is preferred.
                if progress.get("pool"):  # Which analysis an assumption is in was the question: the default scope stands.
                    earlier = self._scope(engine, source_engine, assessment)
                progress = dict(progress, refs=[], loose=None, run=None, asked=None)
                progress.pop("pool", None)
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

    def _dispatch(self, engine, record, attachment=None):
        state = record.state
        self._authorize(record)  # A saved decision is checked again here, whichever way the turn got here.
        if state.get("revalidates"):
            return self._start_revalidation(engine, record)
        if state.get("retry_of"):
            old_key = state["retry_of"]
            try:
                return engine.retry(old_key, new_key=state["run"], rebase=bool(state.get("retry_rebase")))
            except Stop:
                # A separate engine client can still own or finish the original run.
                if not engine.status_path(state["run"]).exists():
                    state["run"] = old_key
                    state.pop("retry_of")
                    record.finish("dispatched")
                raise
        if "review_preset" in state:
            reviews.preset(state["review_preset"])
            return engine.analyze(state["message"], key=state["run"], answers=state["answers"],
                                  model_selection=choice_selection(state.get("model_choice"), "questions"),
                                  origin={"conversation": self.identity(), "turn": record.directory.name},
                                  review=state["review_preset"])
        source = state["source"]
        source_engine = project(Path(source["config"])) if source else None
        decision = state.get("decision")
        if decision is None:
            assessment = source_engine.status(source["id"]) if source else None
            if screenshots.attached(assessment) and (state.get("selection") or selected(state["message"])[2]):
                # Screenshot feedback stays read-only: an option of it is refused here, before any model call, and
                # again by the engine. The answer stays to read and discuss.
                record.finish("handoff_stopped", error=screenshots.READ_ONLY, failure_category="unsupported")
                raise Stop(screenshots.READ_ONLY, category="unsupported")
            # Routing is decided once. A question the engine asks about a reference keeps that decision.
            decision = state.get("pending_decision")
            if decision is None and not state["answers"] and state.get("selection") is None and attachment is None:
                known = self._named_or_listed(record, engine)
                if known:
                    return known
            if state.get("first_in_chat") and unfinished.asked(state["message"]):
                offered = self._offer_unfinished(engine, record)
                if offered:
                    return offered
            try:
                recent = []
                if decision is None or decision.get("action") == "analysis":
                    recent = self._recent(engine, record.directory.name) if continuity.topic(state["message"]) else []
                if decision is None and self._asks_about_assumption(engine, source_engine, assessment, state, recent):
                    # A question about an earlier assumption is a read-only analysis. Routing never sees the earlier
                    # findings, so it could only say that nothing it was shown mentions the assumption.
                    decision = {"action": "analysis"}
                if decision is None:
                    with engine.using_model(choice_selection(state.get("model_choice"), "questions")):
                        decision = route(engine, record, assessment)
                question = None
                if decision.get("action") == "analysis":
                    # Kept before the reference is resolved, so nothing that stops there repeats the routing call.
                    state["pending_decision"] = decision
                    question = self._refer(engine, source_engine, assessment, state, decision, recent)
            except (Stop, OSError) as exc:
                category = getattr(exc, "category", "tool")
                if category in ("selection", "integrity"):
                    # A refused selection or a damaged answer is final for this turn: continuing would refuse it again.
                    # The answer stays to choose from again (or, if damaged, to refresh).
                    record.finish("handoff_stopped", error=str(exc), failure_category=category)
                else:
                    record.finish("routing", error=str(exc), failure_category=category)
                raise
            # What routing made of a message that follows screenshot feedback is no ground for a change: "go
            # ahead with that" names none of its own. Nothing starts, in this project or another, and the turn
            # ends. A change is asked for in a new chat, where it stands alone and is verified against the source.
            self._authorize(record, decision)
            if "select_project" in decision:
                target = decision["select_project"]
                return record.finish("select_project", proposed_action=decision["proposed_action"],
                                     error=f"Requested project: {target}. Select its config, then talk continue.")
            if "question" in decision:
                # Which option was meant is recorded, so the reply can be only its number.
                return record.finish("route_question", question=decision["question"], error="",
                                     **({"question_about": decision["about"]} if decision.get("about") else {}))
            if question:  # No analysis call is made until the operator says which earlier item is meant.
                return record.finish("route_question", question=question, pending_decision=decision, error="")
            if decision.get("action") == "change" and not decision.get("reproduction"):
                state["pending_decision"] = decision  # Kept, so a new start repeats no routing call.
                offered = self._offer_unfinished(engine, record)
                if offered:
                    return offered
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
                                  guidance=chosen, follow_up=decision.get("follow_up"),
                                  origin={"conversation": self.identity(), "turn": record.directory.name},
                                  attachment=attachment)
        selection = choice_selection(choice, "changes")
        if action in ("revise", "followup"):
            try:
                if action == "revise":
                    return engine.change(message, from_change=candidate_id, key=state["run"], answers=state["answers"],
                                         model_selection=selection)
                if state.get("selection") is None:
                    # Routing chose the option ("Implement that recommendation"): bound now, once, before planning.
                    analysis = source_engine.status(source["id"])
                    if contract.is_contract(analysis):
                        state["selection"] = contract.binding(source_engine.completed_analysis(analysis),
                                                              decision["recommendation"], "routed")
                        record.note("selection_bound", selection=state["selection"])
                return engine.change(message, from_analysis=source["id"], source_settings=source_engine.cfg,
                                     key=state["run"], recommendation=decision["recommendation"],
                                     require_current=True, from_change=candidate_id, answers=state["answers"],
                                     model_selection=selection, selection=state.get("selection"))
            except Stop as exc:
                record.finish("handoff_stopped", error=str(exc),
                              **({"failure_category": exc.category}
                                 if exc.category in ("unsupported", "selection", "integrity") else {}))
                raise
        same_source = source_engine and source_engine.cfg.repo == engine.cfg.repo and source_engine.policy == engine.policy
        if same_source:
            try:  # The operator describes this change directly. An assessment of assumptions only is no evidence for it.
                assessed = source_engine.status(source["id"])
                if contract.is_contract(assessed):  # Read from its checked snapshot; a damaged one stops here.
                    same_source = any(finding["counts_as_evidence"]
                                      for finding in source_engine.completed_analysis(assessed)["findings"])
                else:
                    same_source = not actions.assumed_only(assessed.get("analysis") or {})
            except Stop as exc:
                if exc.category == "integrity":
                    record.finish("handoff_stopped", error=str(exc), failure_category=exc.category)
                    raise
                # Otherwise not readable here: the engine refuses it with its own reason, as before.
        return engine.change(message, key=state["run"], answers=state["answers"],
                             from_analysis=source["id"] if same_source else None, model_selection=selection,
                             reproduction=decision.get("reproduction") is True)
