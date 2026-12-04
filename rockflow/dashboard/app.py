"""RockFlow dashboard, Concept A: one conversation, with an artifact panel when you want detail.

Entry points, all running main():
- `python -m rockflow.dashboard` (the launcher, with the theme as flags),
- `streamlit run rockflow/dashboard/app.py`,
- a notebook cell `from rockflow.dashboard.app import main` / `main()`, as a Preview App runs it.
Importing this module shows nothing. Everything shown is read from the engine's records through
rockflow.workspace, and acceptance happens only in the confirmation dialog.
"""
from contextlib import nullcontext
from datetime import datetime
from html import escape
from pathlib import Path
from uuid import uuid4

import streamlit as st

from rockflow.configure import appearance
from rockflow.core import Stop
from rockflow.dashboard import settings_page, theme
from rockflow.dashboard import view as V
from rockflow.dashboard.preview import preview_frame
from rockflow.troubleshooting import COMPLETED, bundle
from rockflow.workspace import AUTOMATIC, NEW_TITLE, RUNNER, Workspace, acceptance_detail, task_status

S = st.session_state  # A proxy: each browser session reads its own state.
DETAILS = {"answer": "Answer", "question": "Question", "previews": "Previews", "plan": "Plan", "changes": "Changes",
           "checks": "Checks", "review": "Review", "proof": "Proof", "decision": "Decision", "process": "Process"}
NAV_TITLE_LIMIT = 64


# ------------------------------------------------------------------------- pure helpers
md = V.md  # Model and operator text is shown literally: no markdown links, images or HTML.


def label(text):
    st.html(f'<span class="rf-label">{escape(text)}</span>')


def when(iso):
    try:
        moment = datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return ""
    return moment.astimezone().strftime("%d %b %H:%M")


def nav_title(title, limit=NAV_TITLE_LIMIT):
    """One line in a menu: long titles end in an ellipsis instead of wrapping."""
    flat = " ".join(str(title).split())
    return flat if len(flat) <= limit else flat[:limit - 1].rstrip() + "…"


def status_line(status):
    tone = "orange" if status.get("blocked") else V.TONES[status["key"]]
    return f":{tone}[●] **{status['label']}**" + (f" · {md(status['detail'])}" if status["detail"] else "")


def flash(message):
    S["flash"] = message


def tab_row(options, selected, on_click, key_prefix, names=None):
    """A row of plain buttons acting as tabs: the selected one is filled. Native and fully testable."""
    with st.container(horizontal=True, key=f"{key_prefix}-row"):
        for option in options:
            st.button((names or {}).get(option, option), key=f"{key_prefix}-{option}",
                      type="primary" if option == selected else "secondary", on_click=on_click, args=(option,))


# ------------------------------------------------------------------------- navigation callbacks
def open_settings():
    """Settings replace the conversation area. The conversation, its panel and the model choice stay as they were."""
    S["view"] = None if S.get("view") == "settings" else "settings"


def close_settings():
    S["view"] = None


def choose_conversation(key):
    S["conversation"], S["sheet"], S["detail"], S["view"] = key, None, None, None


def new_conversation():
    S["conversation"], S["sheet"], S["detail"], S["view"] = None, None, None, None


def open_sheet(kind, task=None, detail=None):
    S["sheet"], S["sheet_task"], S["detail"], S["view"] = kind, task, detail, None


def toggle_details(task):
    if S.get("sheet") == "task":
        S["sheet"] = None
    else:
        open_sheet("task", task)


def set_detail(key):
    S["detail"] = key


def toggle_detail(key):
    S["detail"] = None if S.get("detail") == key else key


def choose_preview(turn_id, path):
    S[f"preview-{turn_id}"] = path


def project_changed():
    S.pop("conversation", None)  # The new project's most recent conversation opens.
    S.pop("accepting", None)
    S.update(sheet=None, detail=None)


def open_accept(run_key):
    close_accept()
    S["accepting"] = run_key


def close_accept():
    S.pop("accepting", None)
    S.pop("accept_binding", None)
    S.pop("accept_error", None)


def go_to(conversation, task):
    S["conversation"] = conversation
    open_sheet("task", task)


# ------------------------------------------------------------------------- the page
def main():
    """One run of the dashboard. Streamlit calls the whole page again on every interaction.

    The functions below read this run's workspace and project, so they are defined per run, as a
    script file's would be. A module imported by a notebook entry point is shared by every browser
    session; nothing session-specific is kept at module level.
    """
    st.set_page_config(page_title="RockFlow", layout="wide", initial_sidebar_state="collapsed")
    ws = Workspace()
    # st.html sanitizes away <style> and <iframe>; markdown with unsafe_allow_html is Streamlit's way to add CSS.
    # The saved appearance is read on every run, so a change in Settings applies on the next rerun.
    look = appearance(ws.home)
    sheets = [theme.css_variables(look["preset"], look["accent"]),
              Path(__file__).with_name("style.css").read_text(encoding="utf-8")]
    if not theme.is_native(look["preset"], look["accent"]):
        sheets.append(Path(__file__).with_name("appearance.css").read_text(encoding="utf-8"))
    if S.get("view") == "settings":
        sheets.append(theme.swatch_css())
    st.markdown("<style>" + "\n".join(sheets) + "</style>", unsafe_allow_html=True)

    def start(message, model=None, selection=None):
        """Hand one message to the background runner. One task runs at a time.

        selection is the binding of the option a button showed (rockflow.items.binding). The engine checks it like
        a typed choice; a binding from an answer that is no longer the latest one starts nothing."""
        if not S.get("conversation"):
            S["conversation"] = ws.create_conversation(S["project"])["id"]
        S["sheet_task"] = None  # An open panel follows the task that is starting.
        if S.get("sheet") == "task":
            S["detail"] = None
        try:
            RUNNER.start(ws, S["conversation"], message, model or S.get("model_saved", AUTOMATIC), selection=selection)
        except Stop as exc:
            flash(str(exc))

    def submit_message():
        """chat_input callback: runs before the page reruns, so the page shows the task already running."""
        message = S.get("composer")
        if message and message.strip():
            start(message)

    # --------------------------------------------------------------------- top navigation
    def gear():
        st.button("", icon=":material/settings:", key="open-settings", help="Settings",
                  type="secondary" if S.get("view") == "settings" else "tertiary", on_click=open_settings)

    try:
        projects, problem = ws.projects(), None
    except Stop as exc:  # A hand-edited project list with a mistake: say what is wrong instead of failing.
        projects, problem = [], str(exc)
    if not projects:
        with st.container(horizontal=True, key="topnav", vertical_alignment="center", gap="small"):
            st.html('<span class="rf-brand">RockFlow</span>')
            if not problem:
                gear()
        if problem:
            st.error(md(problem))
        elif S.get("view") == "settings":
            settings_page.render(ws, [], None, close_settings)
        else:
            st.info("No projects are registered yet. Open Settings with the gear above to add one.")
        st.stop()
    ids = [p["id"] for p in projects]
    if S.get("project") not in ids:
        S["project"] = ids[0]
    project = next(p for p in projects if p["id"] == S["project"])
    conversations = ws.conversations(project["id"])
    known = [c["id"] for c in conversations]
    if S.get("conversation") not in known and S.get("conversation") is not None:
        S["conversation"] = None
    if "conversation" not in S:
        S["conversation"] = known[0] if known else None

    def chats_menu():
        st.button("New conversation", key="new-conversation", type="tertiary", on_click=new_conversation)
        if not conversations:
            st.caption("No conversations yet.")
        for entry in conversations:
            current = entry["id"] == S.get("conversation")
            st.button(nav_title(entry["title"]), key=f"conv-{entry['id']}", width="stretch",
                      type="secondary" if current else "tertiary", on_click=choose_conversation, args=(entry["id"],))

    def history_menu():
        tasks = ws.history(project["id"])
        if not tasks:
            st.caption("No tasks yet.")
        for task in tasks:
            status = task["status"]
            st.button(nav_title(task["title"]), key=f"history-{task['id']}", type="tertiary", width="stretch",
                      on_click=go_to, args=(task["conversation"]["id"], task["id"]))
            st.caption(f":{V.TONES[status['key']]}[●] {status['label']} · {when(task['turn'].get('updated', ''))} · "
                       f"{md(nav_title(task['conversation']['title'], 40))}")

    with st.container(horizontal=True, key="topnav", vertical_alignment="center", gap="small"):
        st.html('<span class="rf-brand">RockFlow</span>')
        st.selectbox("Project", ids, key="project", label_visibility="collapsed", width=220,
                     format_func=lambda key: next(p["name"] for p in projects if p["id"] == key),
                     on_change=project_changed)
        with st.popover("Chats"):
            chats_menu()
        with st.popover("History"):
            history_menu()
        st.button("Notes", key="open-notes", type="tertiary", on_click=open_sheet, args=("notes",))
        gear()

    if S.get("flash"):
        st.toast(S.pop("flash"))
    if S.get("view") == "settings":
        settings_page.render(ws, projects, project, close_settings)
        return

    # --------------------------------------------------------------------- conversation
    def latest_status(view):
        """The header's single status. A ready candidate is checked against the target branch first."""
        if not view["turns"]:
            return None
        turn = view["turns"][-1]
        status = turn["status"]
        run = turn.get("run") or {}
        if status["key"] in ("ready", "accepted") and run.get("status") == "ready" and not view["live"]:
            status = task_status(turn, eligibility=ws.acceptance(project["id"], run["id"]))
        return status

    def header(view):
        turn = view["turns"][-1] if view and view["turns"] else None
        if view is not None:
            view["header_status"] = latest_status(view)
        with st.container(key="task-head"):
            if not turn:
                st.subheader("What would you like to do?", anchor=False)
                return
            columns = st.columns([6, 1], vertical_alignment="top")
            with columns[0]:
                st.subheader(md(turn["title"]), anchor=False)
                st.markdown(status_line(view["header_status"]) + f"  \n:gray[Model: {md(V.model_used(turn))}]")
            if not view["live"]:
                columns[1].button("Hide details" if S.get("sheet") == "task" else "Details", key="toggle-details",
                                  on_click=toggle_details, args=(turn["id"],))

    def you(text, key):
        with st.container(key=f"you-{key}"):
            label("You")
            st.markdown(md(text))

    def option_heading(item, held, tag, *, recommendation=":gray[recommended]"):
        number = item["number"]
        return (f"**Option {number}**" + (f" {recommendation}" if number == 1 and not held else "")
                + (f" :gray[· {tag}]" if tag else ""))

    def option_action(item, turn, latest, key_prefix):
        if latest and item["button"]:
            prefix = key_prefix if item["kind"] == V.actions.IMPLEMENT else key_prefix.replace("do", "plan")
            st.button(item["button"], key=f"{prefix}-{turn['id']}-{item['number']}", disabled=bool(RUNNER.active()),
                      on_click=start, args=(item["message"],), kwargs={"selection": item["selection"]})

    def change_preview(turn, item):
        with st.container(key=f"change-preview-{turn['id']}", gap="small"):
            label(f"Change preview · Option {item['number']}")
            if item["title"] != item["description"]:
                st.markdown(f"**{md(item['title'])}**")
            label("Expected behavior")
            st.markdown(md(item["description"]))
            label("Affected files")
            st.html('<ul class="rf-preview-files">' + "".join(
                f"<li><code>{escape(path)}</code></li>" for path in item["targets"]) + "</ul>")
            label("Verification plan")
            st.markdown("\n".join(f"- {md(check)}" for check in item["verification"]))

    def proposal_cards(turn, items, latest, held):
        # Changing the preview only updates browser session state. Implementation still uses option_action.
        previews = {item["item_id"]: item for item in items
                    if item["proposed"] == V.actions.IMPLEMENT and item["status"] == "eligible"}
        selection_key = f"proposal-{S['conversation']}-{turn['run']['id']}"
        chosen = previews.get(S.get(selection_key)) or next(iter(previews.values()), None)
        if chosen and S.get("sheet") not in ("task", "notes"):
            cards, preview = st.columns([3, 2], gap="medium")
        else:
            cards, preview = nullcontext(), nullcontext()
        with cards:
            if items:
                label("Action options")
            for item in items:
                number, item_id = item["number"], item["item_id"]
                selected = item is chosen
                blocked = item["status"] == "suppressed"
                tag = "Blocked" if blocked else item["tag"]
                if item_id in previews:
                    tag = "Proposed · read-only" if held else "Proposed"
                variant = "selected" if selected else "blocked" if blocked else "default"
                with st.container(key=f"option-card-{variant}-{turn['id']}-{number}", gap="small"):
                    note = V.option_note(item)
                    st.markdown(option_heading(item, held, tag, recommendation=":blue[**Recommended**]"),
                                help=md(note) if note else None)
                    st.markdown(md(item["text"]))
                    if item["reason"]:
                        st.caption(md(item["reason"].capitalize()) + ".")
                        for explanation in item["blockers"]:
                            st.caption(md(explanation))
                    if item_id in previews or (latest and item["button"]):
                        with st.container(horizontal=True, gap="small"):
                            if item_id in previews:
                                st.button(f"Preview change {number}", key=f"proposal-preview-{turn['id']}-{item_id}",
                                          icon=":material/visibility:", type="primary" if selected else "secondary",
                                          on_click=S.update, kwargs={selection_key: item_id})
                            option_action(item, turn, latest, "do")
        if chosen:
            with preview:
                change_preview(turn, chosen)

    def options_block(turn, latest, cards=False, key_prefix="do"):
        """Show the same published options and actions in the conversation and Details."""
        problem = V.answer_problem(turn)
        if problem:
            st.warning(md(problem))
            return
        items = V.option_actions(turn)
        held = V.read_only(turn)
        if cards:
            proposal_cards(turn, items, latest, held)
        else:
            for item in items:
                heading = option_heading(item, held, item["tag"])
                st.markdown(heading + f"  \n{md(item['text'])}")
                for tradeoff in item["tradeoffs"]:
                    st.caption(md(tradeoff))
                if item["qualifications"]:
                    st.caption("Rests on findings with these limits: " + md(" ".join(item["qualifications"])))
                if item["verification"]:
                    st.caption("Verification: " + md(" ".join(item["verification"])))
                if item["targets"]:
                    st.caption("Files: " + ", ".join(f"`{path}`" for path in item["targets"]))
                if item["reason"]:
                    st.caption("Held back: " + md(item["reason"]) + ".")
                option_action(item, turn, latest, key_prefix)
        hint = V.options_hint(turn, items)
        if latest and hint:
            st.caption(md(hint))
        if latest and V.needs_refresh(turn):
            st.button("Refresh this answer", key=f"{key_prefix.replace('do', 'refresh')}-{turn['id']}", disabled=bool(RUNNER.active()),
                      on_click=start, args=("refresh",))

    def candidate_review(turn, run, latest, status):
        accepted = status["key"] == "accepted"
        acceptance = run.get("acceptance") if accepted else None
        blocked = status.get("blocked", False)
        if accepted:
            decision = "Accepted" if acceptance else "On target branch"
            decision_stage = "Acceptance recorded" if acceptance else decision
        elif blocked:
            decision = decision_stage = "Acceptance blocked"
        elif latest:
            decision, decision_stage = "Awaiting review", "Acceptance pending"
        else:
            decision, decision_stage = "Candidate ready", "Earlier candidate"
        previews = sum(p.lower().endswith((".html", ".htm")) for p in run.get("files_modified", []))
        attempt = V.last_with(run, "checks") or {}
        prior = (run.get("trigger") or {}).get("prior_analysis") or {}
        with st.container(key=f"candidate-review-{turn['id']}", gap="small"):
            label("Candidate review")
            tone = "green" if accepted else "orange"
            st.markdown(f":{tone}[●] **{decision}** · `{run['commit'][:12]}`")
            st.markdown(md(attempt.get("summary", run.get("commit_message", "").split("\n")[0])) + ".")
            stages = ["Proposed"] if prior.get("selected_recommendation") else []
            stages.append("Checks recorded" if attempt.get("checks") else "Checks not recorded")
            stages.append(decision_stage)
            st.html('<ul class="rf-review-stages" aria-label="Candidate lifecycle">' + "".join(
                f"<li>{stage}</li>" for stage in stages) + "</ul>")
            if acceptance:
                branch = acceptance["branch"].removeprefix("refs/heads/")
                st.caption(f"Accepted into {md(branch)}.")
            if (blocked or (accepted and latest)) and status["detail"]:
                st.caption(md(status["detail"]))
            if previews:
                st.markdown(f"{V.plural(previews, 'HTML preview')} to look at. Say which one to continue with.")
            # Full evidence and the acceptance confirmation remain in Details.
            lines = [f"**{name}** " + (f":{tone}[●] " if tone else "") + md(text)
                     for name, text, tone in V.evidence_lines(run)]
            hint = V.caveat_hint(run)
            if hint:
                lines.append(f":gray[{md(hint)}]")
            st.markdown("  \n".join(lines))
            if latest:
                st.button("Open the previews" if previews else ("Details" if accepted else
                          "Why it cannot be accepted" if blocked else "Review and accept…"),
                          key=f"review-{turn['id']}", on_click=open_sheet,
                          args=("task", turn["id"], "previews" if previews else "decision"))

    def reply(turn, latest, live, current=None):
        """RockFlow's side of one task, from its records."""
        run, status = turn.get("run") or {}, turn["status"]
        if live and latest:
            return
        key = status["key"]
        if key == "answered" and run.get("analysis"):
            if V.answer_problem(turn):  # A damaged published answer: nothing of it is shown or offered.
                options_block(turn, latest)
                return
            with st.container(key=f"analysis-summary-{turn['id']}", gap="small"):
                label("RockFlow analysis")
                st.markdown(md(V.answer_text(turn)[0]))
                st.caption(f"Read {V.plural(len(run.get('inspected_files', [])), 'file')}. No tests ran.")
            if V.source_changed(run):  # An answer built on an earlier one says when the source moved underneath it.
                st.caption(md(V.follow_up_note(run)))
            options_block(turn, latest, cards=True)
        elif key == "needs_answer":
            st.html(f'<div class="rf-question">{escape(status.get("question", ""))}</div>')
            if latest:
                st.caption("Answer in the box below.")
        elif key == "review_blocked":
            with st.container(key=f"candidate-review-{turn['id']}", gap="small"):
                label("Candidate review")
                st.markdown(":orange[●] **Review blocked**")
                st.markdown("I stopped. The independent review did not pass the candidate, and I have used my corrections. "
                            "Nothing has touched the target branch.")
                for finding in V.open_findings(run):
                    st.markdown(f"**{md(finding.get('id', ''))}** `{finding['path']}`  \n{md(finding['issue'])}")
                if latest:
                    st.button("Continue", key=f"continue-{turn['id']}", type="primary", disabled=bool(RUNNER.active()),
                              on_click=start, args=("continue",), help="Restores this candidate, corrects the open "
                                                                     "findings and has it reviewed again.")
        elif key == "stopped":
            st.markdown(md(status["detail"]))
            if latest and status.get("continuable"):
                st.button("Continue", key=f"continue-{turn['id']}", disabled=bool(RUNNER.active()),
                          on_click=start, args=("continue",))
        elif key in ("ready", "accepted"):
            candidate_review(turn, run, latest, current or status)
        elif key == "no_change":
            st.markdown(md(run.get("summary", "Nothing to change.")))

    def messages(turn, latest, live, current=None):
        you(turn["message"], turn["id"])
        run = turn.get("run") or {}
        for number, pair in enumerate(turn["turn"].get("answers", []) + run.get("answers", [])):
            with st.container(key=f"rfq-{turn['id']}-{number}"):
                st.html(f'<div class="rf-question">{escape(pair["question"])}</div>')
            you(pair["answer"], f"{turn['id']}-a{number}")
        if live and latest:
            return
        with st.container(key=f"rf-{turn['id']}"):
            reply(turn, latest, live, current)

    def thread(view):
        """The whole conversation in page flow: it grows with the messages and the page scrolls."""
        turns = view["turns"]
        for index, turn in enumerate(turns):
            latest = index == len(turns) - 1
            with st.container(key=f"task-{turn['id']}"):
                if latest:
                    messages(turn, True, view["live"], view.get("header_status"))
                else:
                    messages(turn, False, False)
                    st.button("Show details", key=f"past-{turn['id']}", type="tertiary",
                              on_click=open_sheet, args=("task", turn["id"]))
        if view.get("error") and not view["live"] and (not turns or turns[-1]["status"]["detail"] != view["error"]):
            with st.container(key="rf-error"):
                st.markdown("I stopped: " + md(view["error"]))

    @st.fragment(run_every=1.5)
    def live_conversation(conversation_id):
        """While a task runs, re-read its records so the header's status follows the engine."""
        view = ws.view(conversation_id)
        header(view)
        thread(view)
        if not view["live"]:
            st.rerun()

    def composer(view):
        labels, default = ws.model_options()
        # Streamlit drops a widget's state on runs where it is not shown, so the choice lives in its own key.
        # Until the operator picks a model in this session, the picker follows the default set in Settings.
        if S.get("model_saved") not in labels or (not S.get("model_chosen") and S["model_saved"] != labels[default]):
            S["model_saved"] = labels[default]
            S["model_pick"] = S["model_saved"]
        if S.get("model_pick") not in labels:
            S["model_pick"] = S["model_saved"]
        turn = view["turns"][-1] if view and view["turns"] else None
        status = turn["status"] if turn else None
        pending = status and status["key"] in ("needs_answer", "review_blocked", "stopped") and not view["live"]
        busy = RUNNER.active()
        if view and view["live"]:
            placeholder = "RockFlow is working…"
        elif busy:
            placeholder = "RockFlow is working in another conversation…"
        elif turn and turn.get("settings_changed"):
            placeholder = "This conversation started under earlier settings. Start a new conversation to continue."
        elif not turn:
            placeholder = f"What would you like to do in {project['name']}?"
        elif status["key"] == "needs_answer":
            placeholder = "Answer RockFlow's question…"
        elif status["key"] == "stopped" and turn["turn"].get("failure_category") == "unsupported":
            # Refused for want of evidence. Nothing is there to retry, and the answer is still there to discuss.
            placeholder = "Ask about that answer, or describe the change you want…"
        elif status["key"] in ("review_blocked", "stopped"):
            placeholder = "Say “continue” to retry, or start with --new for a separate request…"
        elif status["key"] == "answered":
            placeholder = ("Say which option to do, or ask something else…" if V.offers_change(turn)
                           else "Ask a follow-up question…")
        else:
            placeholder = "Ask about this work, or describe the next change…"
        note = V.model_note(turn, ws.models()["models"]) if pending and (
            status["key"] == "needs_answer" or status.get("continuable")) else ""
        if note:
            st.caption(":orange[●] " + md(note))
        with st.container(horizontal=True, key="composer-row", vertical_alignment="bottom", gap="small"):
            if pending:
                st.selectbox("Model", [V.model_used(turn)], disabled=True, width=170)
            else:
                st.selectbox("Model", labels, key="model_pick", disabled=bool(busy), width=170,
                             on_change=lambda: S.update(model_saved=S["model_pick"], model_chosen=True))
            disabled = bool(busy) or bool(turn and turn.get("settings_changed")) or bool(project["error"])
            st.chat_input(placeholder, key="composer", disabled=disabled, on_submit=submit_message)

    # --------------------------------------------------------------------- artifact panel
    def detail_plan(turn, run):
        plan = run["plan"]
        st.markdown(md(plan["summary"]))
        trigger = run.get("trigger") or {}
        chosen = (trigger.get("prior_analysis") or {}).get("selected_recommendation")
        if chosen:
            label("Selected approach")
            st.markdown(md(chosen))
        if (trigger.get("prior_change") or {}).get("request"):
            label("Builds on")
            st.markdown(md(trigger["prior_change"]["request"]) + f" (`{trigger['prior_change']['commit'][:12]}`)")
        label("Requirements")
        rows = [f"- Request: {md(run['request'])}"] + [f"- {md(a['question'])} **{md(a['answer'])}**"
                                                       for a in run.get("answers", [])]
        rows += [f"- `{c['name']}`: {md(c['purpose'])}" for c in run.get("selected_checks", [])]
        st.markdown("\n".join(rows))
        label("Steps")
        st.markdown("\n".join(f"{i}. {md(step)}" for i, step in enumerate(plan["steps"], 1)))
        label("Files it may change")
        st.markdown("\n".join(f"- `{path}`" for path in plan["paths"]))

    def detail_changes(turn, run, diff):
        files = V.diff_files(diff)
        st.markdown(f"{V.plural(len(files), 'file')}, +{sum(f[1] for f in files)} −{sum(f[2] for f in files)}")
        for path, added, removed, new, text in files:
            with st.expander(f"{path}  +{added} −{removed}" + ("  (new)" if new else ""), expanded=len(files) <= 2):
                st.code(text, language="diff")
        if run.get("commit"):
            st.markdown(f"Branch `{run['branch']}`  \nCommit `{run['commit']}`")

    def detail_checks(run):
        attempts = [a for a in run.get("attempts", []) if "checks" in a]
        if not attempts:
            st.markdown("No checks have run yet.")
            return
        rows = ["| Check | Result | Tests |", "| --- | --- | --- |"]
        for row in attempts[-1]["checks"]:
            count = "–" if row.get("tests_run") is None else V.plural(row["tests_run"], "test") + (
                f", {row['tests_skipped']} skipped" if row.get("tests_skipped") else "")
            rows.append(f"| `{row['name']}` | {V.check_outcome(row)} | {count} |")
        st.markdown("\n".join(rows))
        baseline = list((run.get("baseline_checks") or {}).values())
        if baseline:
            st.caption("On the original code: " + "; ".join(
                f"{b['name']} {V.check_outcome(b).lower()}"
                + (f", {V.plural(b['tests_run'], 'test')}" if b.get("tests_run") is not None else "")
                for b in baseline))
        for row in attempts[-1]["checks"]:
            if V.check_outcome(row) != "Passed":
                with st.expander(f"Output of {row['name']}", expanded=True):
                    st.code((row.get("error", "") + "\n" + row.get("output", "")).strip(), language=None)
        for attempt in attempts[:-1]:
            with st.expander(f"Attempt {attempt['number']}: "
                             + ", ".join(V.check_outcome(r).lower() for r in attempt["checks"])):
                st.code("\n".join(r.get("output", "") for r in attempt["checks"]), language=None)

    def detail_review(run):
        attempt = V.last_with(run, "review")
        if not attempt:
            st.markdown("No review yet.")
            return
        review = attempt["review"]
        st.caption("Reviewed in a separate request from the one that wrote the change, with the actual diff and "
                   "check results.")
        st.markdown(f"**{'Passed' if review['verdict'] == 'pass' else 'Blocked'}**")
        if review["verdict"] == "pass":
            label("Reviewer's note")
        st.markdown(md(review["summary"]))
        findings = V.open_findings(run)
        if findings:
            label("Open findings")
            for finding in findings:
                st.markdown(f"**{md(finding.get('id', ''))}** `{finding['path']}`  \n{md(finding['issue'])}")
        if review.get("assessments"):
            label("Earlier findings")
            for item in review["assessments"]:
                state = ":green[resolved]" if item["resolved"] else ":orange[still open]"
                st.markdown(f"**{md(item['id'])}** {state}  \n{md(item['evidence'])}")
        earlier = [a for a in run.get("attempts", []) if "review" in a and a is not attempt]
        for item in earlier:
            st.caption(f"Attempt {item['number']}: {'passed' if item['review']['verdict'] == 'pass' else 'blocked'}. "
                       + md(item["review"]["summary"]))

    def detail_proof(run):
        proof = run["proof_of_fix"]
        title, tone, sentence = V.proof_copy(run)
        st.markdown(f":{tone}[●] **{title}**  \n{md(sentence)}")
        if proof.get("fail_to_pass"):
            label("Failed before, pass now")
            st.markdown("\n".join(f"- `{name.split('::')[-1]}`" for name in proof["fail_to_pass"]))
        if proof.get("pass_on_both"):
            label("Passed on both")
            st.markdown("\n".join(f"- `{name.split('::')[-1]}`" for name in proof["pass_on_both"]))
        for warning in proof.get("warnings", []):
            st.warning(warning)
        with st.expander("Engine details"):
            st.markdown(f"Status `{proof['status']}` · category `{proof.get('category', 'unrecorded')}` · "
                        f"reason code `{proof.get('reason_code', 'unrecorded')}`")
            if proof.get("reason"):
                st.markdown(md(proof["reason"]))

    def detail_previews(turn, run):
        files = ws.previews(project["id"], run)
        if not files:
            st.markdown("This candidate has no HTML files to preview.")
            return
        names = [f["path"] for f in files]
        choice = S.get(f"preview-{turn['id']}") if S.get(f"preview-{turn['id']}") in names else names[0]
        label("Layout")
        tab_row(names, choice, lambda path: choose_preview(turn["id"], path), f"layout-{turn['id']}",
                {path: path.rsplit("/", 1)[-1] for path in names})
        chosen = next(f for f in files if f["path"] == choice)
        if chosen["html"] is None:
            st.warning(chosen["error"])
        else:
            # A sandboxed iframe of sanitized HTML. st.html would strip the iframe itself.
            st.markdown(preview_frame(chosen["html"], title=chosen["path"]), unsafe_allow_html=True)
            st.caption(f"`{chosen['path']}` from commit `{run['commit'][:12]}`. "
                       "Shown without scripts, forms or network access.")
        latest = turn["id"] == S.get("_latest_turn")
        st.button(f"Continue with {chosen['path'].rsplit('/', 1)[-1]}", key=f"pick-{turn['id']}",
                  disabled=not latest or bool(RUNNER.active()), on_click=start,
                  args=(f"Continue with {chosen['path']}",),
                  help=None if latest else "Only the latest task in a conversation can continue.")

    @st.dialog("Accept candidate", width="large", on_dismiss=close_accept)
    def accept_dialog(project_id, run_key):
        run = ws.read_run(project["storage"], run_key)
        preview = ws.acceptance(project_id, run_key, include_diff=True)
        binding = preview.get("preview_id") if run and run.get("commit") == preview.get("commit") else None
        previous = S.get("accept_binding")
        if previous is None or previous[0] != binding:
            # A click on an old Streamlit widget must never submit the newly rendered preview.
            S["accept_binding"] = (binding, uuid4().hex)
            if previous is not None:
                st.warning("The acceptance preview changed. Review it again before confirming.")
        if S.get("accept_error"):
            st.error(S.pop("accept_error"))
        if not binding:
            st.error("Complete acceptance preview unavailable. " + md(preview.get("reason", "")))
            st.button("Refresh preview", key="accept-refresh", on_click=open_accept, args=(run_key,))
            return
        target, commit = preview["checked_out"].removeprefix("refs/heads/"), preview["commit"]
        st.markdown(f"Fast-forward **{md(target)}** in **{md(project['name'])}**. Nothing is merged, rewritten or pushed.")
        st.markdown(f"From `{preview['target_head']}`  \nTo exactly `{commit}`")
        copy = V.proof_copy(run)
        st.markdown("  \n".join([f"**Tests** {md(V.checks_summary(run))}", f"**Review** {md(V.review_summary(run))}"]
                                + ([f"**Proof** :{copy[1]}[●] {md(copy[0])}"] if copy else [])))
        note, caveats = V.reviewer_note(run), V.caveats(run)
        if note or caveats:
            label("Caveats")
            st.markdown("\n".join(([f"- Reviewer's note: {md(note)}"] if note else []) + [f"- {md(c)}" for c in caveats]))
        st.success("Eligible: the target is at a permitted reviewed base and the checkout is clean.")
        with st.expander("Full diff"):
            if preview["diff"]:
                st.code(preview["diff"], language="diff")
            else:
                st.caption("The two commits have identical file contents.")
        st.button("Refresh preview", key="accept-refresh", on_click=open_accept, args=(run_key,))
        if st.button(f"Accept {commit[:12]} into {target}", type="primary",
                     key=f"accept-confirm-{S['accept_binding'][1]}"):
            try:
                ws.accept(project_id, run_key, commit, preview_id=binding)
            except (Stop, OSError, ValueError) as exc:
                S.pop("accept_binding", None)
                S["accept_error"] = f"{exc} Review the refreshed preview before confirming."
            else:
                close_accept()
                flash(f"Accepted {commit[:12]} into {target}.")
            st.rerun()

    def detail_decision(turn, run):
        eligibility = ws.acceptance(project["id"], run["id"])
        st.markdown(f"Candidate `{run['commit']}` on `{run['branch']}`  \n"
                    f"Built on `{run['base'][:12]}` · target branch `{eligibility.get('target', '')}`")
        acceptance = run.get("acceptance")
        if acceptance:
            actor = f" by {md(acceptance['actor'])}" if acceptance.get("actor") else ""
            st.success(f"Accepted {when(acceptance['time'])}{actor}: {acceptance['branch'].removeprefix('refs/heads/')} "
                       f"moved from {acceptance['previous'][:12]} to {acceptance['commit'][:12]}.")
            st.markdown(md(acceptance_detail(acceptance, eligibility)))
            return
        if eligibility["state"] == "accepted":
            st.success("The target branch already includes this commit.")
            return
        if eligibility["eligible"]:
            st.markdown("Eligible for acceptance now.")
            st.button("Review and accept…", type="primary", key=f"accept-open-{turn['id']}",
                      disabled=bool(RUNNER.active()), on_click=open_accept, args=(run["id"],))
        else:
            for blocker in eligibility.get("blockers", []):
                message = blocker["message"]
                if blocker["code"] == "target_moved":
                    message = (f"{eligibility.get('target')} has moved to {(eligibility.get('target_head') or '')[:12]} "
                               "since this was reviewed. RockFlow only fast-forwards, so this candidate cannot be "
                               "accepted as it is. Ask for the change again on the current branch.")
                st.warning(message)

    def detail_process(turn):
        runs = turn["earlier"] + ([turn["run"]] if turn.get("run") else [])
        lines = [f"- **Request**: {md(turn['message'])}"]
        for index, run in enumerate(runs):
            if run.get("kind") == "analysis":
                if index:
                    lines.append("- **Continued** with a fresh analysis of the same revision.")
                outcome = run.get("status", "")
                if outcome == "running" and (index < len(runs) - 1 or not turn["status"]["live"]):
                    outcome = "interrupted"
                lines.append(f"- **Analysis run** `{run['id']}` · {md(outcome)}")
                continue
            if index:
                lines.append("- **Continued**: the last candidate and plan were restored in a fresh checkout, the "
                             "checks ran again, and each earlier finding needed the reviewer's explicit answer.")
            for answer in run.get("answers", []):
                lines.append(f"- **You were asked**: {md(answer['question'])} **You said**: {md(answer['answer'])}")
            if run.get("plan") and (index == 0 or run["plan"] != runs[index - 1].get("plan")):
                lines.append(f"- **Plan**: {md(run['plan']['summary'])}")
            for attempt in run.get("attempts", []):
                checks = attempt.get("checks")
                outcome = ("checks failed" if any(V.check_outcome(r) != "Passed" for r in checks)
                           else "checks passed") if checks else ""
                review = attempt.get("review", {}).get("verdict")
                outcome += (", review " + ("passed" if review == "pass" else "blocked")) if review else ""
                lines.append(f"- **Attempt {attempt['number']}**: {md(attempt['summary'])} :gray[{outcome}]")
            if run.get("status") in ("blocked", "interrupted") or index < len(runs) - 1:
                lines.append(f"- **Stopped**: {md(run.get('error', ''))}")
        final = turn.get("run") or {}
        if final.get("status") == "ready":
            lines.append(f"- **Candidate**: `{final['commit'][:12]}` on `{final['branch']}`")
        if final.get("acceptance"):
            lines.append(f"- **Accepted** {when(final['acceptance']['time'])}")
        st.markdown("\n".join(lines))

    def detail_answer(turn, run, latest):
        if V.answer_problem(turn):
            options_block(turn, latest, key_prefix="panel-do")
            return
        summary, findings, verification = V.answer_text(turn)
        st.markdown(md(summary))
        label("What was found")
        # Numbered as a follow-up refers to them: "finding 2" is the second one shown here.
        for number, claim, qualification, evidence, basis in findings:
            st.markdown(f"**{number}.** {md(claim)} :gray[{md(qualification)}]"
                        + (f" :gray[· {basis}]" if basis else "") + "  \n  "
                        + " ".join(f"`{path}`" for path in evidence))
        label("Options")
        options_block(turn, latest, key_prefix="panel-do")  # The same actions as in the conversation.
        still_open = V.open_items(turn)
        if still_open:
            label("Still open")
            for item in still_open:
                st.markdown(f"- {md(item['text'])} :gray[· {item['tag']}]")
                if latest and item["button"]:  # Planning an experiment is a read-only follow-up. Nothing is run.
                    st.button(item["button"], key=f"panel-experiment-{turn['id']}-{item['number']}", type="tertiary",
                              disabled=bool(RUNNER.active()), on_click=start, args=(item["message"],))
        label("Suggested verification")
        st.markdown(md(verification))
        st.caption(f"Read from source at `{run['base'][:12]}`. No tests ran.")
        if V.guidance_note(run):
            st.caption(md(V.guidance_note(run)))
        if V.follow_up_note(run):
            st.caption(md(V.follow_up_note(run)))
        details = V.engine_details(run)
        if details:
            with st.expander("Engine details"):
                st.markdown("  \n".join(md(line) for line in details))

    def panel_head(title, close_key):
        with st.container(key="panel-head"):
            top = st.columns([6, 1], vertical_alignment="top")
            top[0].subheader(title, anchor=False)
            top[1].button("Close", key=close_key, type="tertiary", on_click=open_sheet, args=(None,))

    def artifact_panel(view):
        turns = view["turns"] if view else []
        if not turns:
            panel_head("Details", "close-sheet")
            st.markdown("Nothing to show yet.")
            return
        turn = next((t for t in turns if t["id"] == S.get("sheet_task")), turns[-1])
        latest = turn is turns[-1]
        run = turn.get("run") or {}
        panel_head(md(turn["title"]), "close-sheet")
        if run.get("status") in COMPLETED and not turn["status"].get("live"):
            with st.popover("Copy troubleshooting bundle"):
                st.code(bundle(run), language=None)
        diff = ws.diff(project["id"], run["id"]) if run.get("id") else ""
        eligibility = ws.acceptance(project["id"], run["id"]) if run.get("status") == "ready" else None
        rows = V.summary_rows(turn, diff, eligibility)
        for key, name, text in rows:
            with st.container(key=f"row-{key}-{name.lower()}"):
                cells = st.columns([1.25, 5, 0.9], vertical_alignment="top")
                with cells[0]:
                    label(name)
                cells[1].markdown(md(text))
                cells[2].button("Open", key=f"detail-btn-{name.lower()}", type="tertiary", on_click=set_detail,
                                args=(key,), help=f"Full detail: {DETAILS[key]}")
        available = [key for key in DETAILS if key in {row[0] for row in rows}
                     or (key == "process" and run and (turn["earlier"] or run.get("kind") != "analysis"))
                     or (key == "previews" and any(p.lower().endswith((".html", ".htm"))
                                                   for p in run.get("files_modified", [])))]
        if S.get("detail") not in available:
            S["detail"] = None
        label("Full detail")
        tab_row(available, S.get("detail"), toggle_detail, "tab", DETAILS)
        chosen = S.get("detail")
        if not chosen:
            return
        with st.container(border=True):
            st.markdown(f"#### {DETAILS[chosen]}")
            if chosen == "answer":
                detail_answer(turn, run, latest and turn["status"]["key"] == "answered")
            elif chosen == "question":
                st.html(f'<div class="rf-question">{escape(turn["status"].get("question", ""))}</div>')
            elif chosen == "plan":
                detail_plan(turn, run)
            elif chosen == "changes":
                detail_changes(turn, run, diff)
            elif chosen == "checks":
                detail_checks(run)
            elif chosen == "review":
                detail_review(run)
            elif chosen == "proof":
                detail_proof(run)
            elif chosen == "previews":
                detail_previews(turn, run)
            elif chosen == "decision":
                detail_decision(turn, run)
            elif chosen == "process":
                detail_process(turn)

    def notes_panel():
        panel_head(f"Project notes · {md(project['name'])}", "close-notes")
        try:
            notes = ws.notes(project["id"])
        except Stop as exc:
            st.warning(str(exc))
            return
        groups = [("What you have told RockFlow", [("Preferences", "preferences"), ("Decisions", "user_decisions"),
                                                  ("Approaches you rejected", "rejected_approaches")]),
                  ("Verified", [("Facts about a specific run or revision", "verified_facts")]),
                  ("Leads, not yet verified", [("Known issues", "known_issues"), ("Hypotheses", "hypotheses")])]
        for group, fields in groups:
            label(group)
            for name, field in fields:
                items = notes["current"].get(field, [])
                st.markdown(f"**{name}**  \n" + ("\n".join(f"- {md(i)}" for i in items) if items else ":gray[Nothing yet]"))
        for earlier in notes["earlier"]:
            with st.expander(f"Notes kept under earlier project settings ({earlier['file']})"):
                for field, items in earlier["notes"].items():
                    if items:
                        st.markdown(f"**{field.replace('_', ' ').capitalize()}**  \n"
                                    + "\n".join(f"- {md(i)}" for i in items))
        st.caption("Read-only. Notes are a small JSON file in the project's run storage.")

    # --------------------------------------------------------------------- layout
    conversation_id = S.get("conversation")
    current = ws.view(conversation_id) if conversation_id else None
    S["_latest_turn"] = current["turns"][-1]["id"] if current and current["turns"] else None
    sheet = S.get("sheet") if S.get("sheet") in ("task", "notes") else None
    if sheet:
        chat, panel = st.columns([5, 4], gap="large")
    else:
        chat, panel = st.container(key="chat-wide"), None

    with chat:
        if project["error"]:
            st.error(md(project["error"]))
        models = ws.models()
        if models["error"]:
            st.warning("The model list could not be read, so only Automatic is offered. " + md(models["error"]))
        if current and current["live"]:
            live_conversation(conversation_id)
        else:
            header(current)
            if current and current["turns"]:
                thread(current)
            elif current and current.get("error"):
                st.error(md(current["error"]))
            else:
                st.caption("Ask a question, request a change, or ask for options. The same box handles all of them.")
            if RUNNER.active() and not (current and current["live"]):
                st.caption("RockFlow is working in another conversation. One task runs at a time.")
        composer(current)

    if panel is not None:
        with panel:
            if sheet == "notes":
                notes_panel()
            else:
                artifact_panel(current)

    # The confirmation dialog stays open across reruns until it is accepted or dismissed.
    if S.get("accepting"):
        accept_dialog(project["id"], S["accepting"])


if __name__ == "__main__":  # `streamlit run` and the module launcher run this file as __main__.
    main()
