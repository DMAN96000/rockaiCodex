"""RockFlow dashboard: a board of the projects, a page for each project, and an evidence drawer over both.

Entry points, all running main():
- `python -m rockflow.dashboard` (the launcher, with the theme as flags),
- `streamlit run rockflow/dashboard/app.py`,
- a notebook cell `from rockflow.dashboard.app import main` / `main()`, as a Preview App runs it.
Importing this module shows nothing. Everything shown is read from the engine's records through
rockflow.workspace, and acceptance happens only in the confirmation dialog.
"""
from contextlib import nullcontext
from datetime import datetime
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import quote
from uuid import uuid4

import streamlit as st
from streamlit.runtime.scriptrunner import get_script_run_ctx

from rockflow import behaviors, candidates, first_run, outcomes, plan_runs, protected_expectations, release, requested_checks, retirement, reviews
from rockflow.configure import accepts_screenshot, add_missing_check, appearance, missing_check, screenshot_limit
from rockflow.core import Stop
from rockflow.dashboard import board, drafts, run_details, settings_page, theme
from rockflow.dashboard.copy_button import HEIGHT as COPY_HEIGHT, SHORT as COPY_SHORT, copy_button
from rockflow.dashboard.setup_panel import setup_button, setup_panel, unfinished_setup
from rockflow import items as contract
from rockflow.dashboard import view as V
from rockflow.dashboard.preview import preview_frame
from rockflow.troubleshooting import COMPLETED, bundle, stop_kind, time_spent
from rockflow.workspace import AUTOMATIC, NEW_TITLE, RUNNER, Workspace, acceptance_detail, chat_state, has_candidate, task_status

S = st.session_state  # A proxy: each browser session reads its own state.
DETAILS = {"answer": "Answer", "question": "Question", "previews": "Previews", "plan": "Plan", "changes": "Changes",
           "checks": "Checks", "review": "Review", "proof": "Proof", "decision": "Decision", "process": "Process"}
NAV_TITLE_LIMIT = 64
BOARD = "board"  # Where a message box, a draft or a screenshot belongs while no project is open.


# ------------------------------------------------------------------------- pure helpers
md = V.md  # Model and operator text is shown literally: no markdown links, images or HTML.


TRASH_HELP = ("Takes this chat out of your lists. Nothing is deleted: you can restore it under Chats, Trash. "
              "A chat that is working has to be stopped first.")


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


def release_uploads():
    """Drop every file Streamlit holds for this browser session, and what its widgets remember of one.

    The attach control is the dashboard's only uploader. Streamlit keeps a chosen file, with the name it was
    chosen by, in the server's upload store until the browser session ends, even after its widget is gone. So
    once the control is closed nothing uploaded is kept: not the file, not its name."""
    for key in [key for key in S if str(key).startswith("attach-file-")]:
        del S[key]
    context = get_script_run_ctx(suppress_warning=True)
    manager = getattr(context, "uploaded_file_mgr", None)
    if manager is not None:
        manager.remove_session_files(context.session_id)


def place():
    """Where a screenshot attached now belongs: the open project and chat, or the project chosen on the board."""
    if S.get("project"):
        return S["project"], S.get("conversation")
    return S.get("board_project"), BOARD


def draft_place():
    return S.get("project") or BOARD


def count_message(kind, where=None):
    """Tell the page that the message in its box was sent, or refused, so that it drops or keeps the text."""
    counts, where = S.setdefault(kind, {}), where or draft_place()
    counts[where] = counts.get(where, 0) + 1


def attach_key():
    return f"attach-file-{S.get('attach_nonce', 0)}"


def open_attach():
    """Open the attach control for the project and conversation on screen, and for no other."""
    S["attach_open"], S["attach_for"] = True, list(place())


def close_attach():
    """Remove the screenshot: the control closes, and its file and name are released from the server, so
    the next message is text only. Also what happens once it was sent, and on leaving where it was attached."""
    S["attach_open"] = False
    S.pop("attach_for", None)
    S["attach_nonce"] = S.get("attach_nonce", 0) + 1
    release_uploads()


def leave_attach():
    """The operator left the chat a screenshot was attached in: it is removed and released, and they are told."""
    if S.get("attach_open"):
        close_attach()
        flash(V.ATTACH_MOVED)


def tab_row(options, selected, on_click, key_prefix, names=None):
    """A row of plain buttons acting as tabs: the selected one is filled. Native and fully testable."""
    with st.container(horizontal=True, key=f"{key_prefix}-row"):
        for option in options:
            st.button((names or {}).get(option, option), key=f"{key_prefix}-{option}",
                      type="primary" if option == selected else "secondary", on_click=on_click, args=(option,))


# ------------------------------------------------------------------------- navigation callbacks
def open_settings():
    """Open Settings over the current conversation."""
    if S.get("view") == "settings":
        close_settings()
    else:
        S.update(view="settings", sheet=None, detail=None)


def close_settings():
    S.update(view=None, project_form=None, model_form=None)


def open_board():
    """The board of all projects. What runs goes on, and a chat is found again where it was left."""
    leave_attach()
    close_accept()
    S["project"] = None
    S.pop("project_order", None)
    S.pop("conversation", None)
    S.update(sheet=None, detail=None, view=None, project_form=None, model_form=None)


def open_task(project_id, conversation):
    """Open a project on one of its chats."""
    if project_id != S.get("project"):
        select_project(project_id)
    choose_conversation(conversation)


def open_waiting(project_id, conversation, earlier):
    """Open what waits for the person. A change with later messages behind it opens at its decision."""
    open_task(project_id, conversation)
    if earlier:
        open_sheet("task", earlier, "decision")


def trash_chat(ws, conversation, shown):
    """Move one chat to the trash. The page stays where it is, unless that chat was open."""
    try:
        ws.trash(conversation, shown=shown)
    except Stop as exc:
        flash(str(exc))
        return
    if S.get("conversation") == conversation:
        leave_attach()
        close_accept()
        S.pop("conversation", None)  # The chat the project's card shows opens.
        S.update(sheet=None, detail=None)
    flash("Moved to the trash. Restore it under Chats, Trash.")


def restore_chat(ws, conversation):
    try:
        ws.restore(conversation)
    except Stop as exc:
        flash(str(exc))
        return
    flash("Restored from the trash.")


def new_chat_in(project_id):
    if project_id != S.get("project"):
        select_project(project_id)
    new_conversation()


def choose_conversation(key):
    S["conversation"], S["sheet"], S["detail"], S["view"] = key, None, None, None


def new_conversation():
    # A draft that was never sent has no conversation to tell apart from the new one, so New chat always leaves.
    leave_attach()
    S["conversation"], S["sheet"], S["detail"], S["view"] = None, None, None, None


def open_sheet(kind, task=None, detail=None):
    S["sheet"], S["sheet_task"], S["detail"], S["view"] = kind, task, detail, None


def toggle_details(task):
    if S.get("sheet") == "task":
        open_sheet(None)
    else:
        open_sheet("task", task)


def set_detail(key):
    S["detail"] = key


def choose_preview(turn_id, path):
    S[f"preview-{turn_id}"] = path


def select_project(project_id):
    S["project"] = project_id
    S.pop("conversation", None)  # The new project's most recent conversation opens.
    S.pop("accepting", None)
    S.pop("recording", None)
    S.pop("noting", None)
    S.update(sheet=None, detail=None, view=None, project_form=None, model_form=None)


def open_accept(run_key):
    close_accept()
    S["accepting"] = run_key


def open_record(turn):
    close_accept()
    S["recording"] = turn


def open_note(project_id):
    close_accept()
    S["noting"] = project_id


def open_undo(run_key):
    close_accept()
    S["undoing"] = run_key


def close_accept():
    S.pop("undoing", None)
    S.pop("accepting", None)
    S.pop("accept_binding", None)
    S.pop("accept_error", None)
    S.pop("releasing", None)
    S.pop("recording", None)
    S.pop("noting", None)


def open_release(commit):
    close_accept()
    S["releasing"] = commit


# Escape and a click outside close the drawer with its own button. Choosing something in a header menu closes that menu,
# which Streamlit leaves open over the page: its own button only opens and closes it, and nothing is sent to the server.
PAGE_SCRIPT = """(() => {
  let startedInside = false;
  document.addEventListener('pointerdown', event => { startedInside = !!event.target.closest('.st-key-drawer'); }, true);
  function dismiss(event) {
    const drawer = document.querySelector('.st-key-drawer');
    if (!drawer || document.querySelector('[role="dialog"]')) return;
    const target = event.target;
    if (target.closest('[data-baseweb="popover"], [role="listbox"], [data-testid="stPopoverBody"]')) return;
    if (event.type === 'keydown') {
      if (event.key !== 'Escape' || document.querySelector('[aria-expanded="true"][role="combobox"]')) return;
    } else {
      if (startedInside || drawer.contains(target)) return;
      // A button does its own work, and may change the drawer or navigate itself. A second click sent to the close
      // button at the same moment can interrupt the first one's callback, so that it is lost.
      if (target.closest('button, .st-key-project-picker, iframe')) return;
    }
    const close = drawer.querySelector('.st-key-close-sheet button, .st-key-close-notes button, .st-key-settings-back button');
    if (close) close.click();
  }
  document.addEventListener('click', dismiss);
  document.addEventListener('keydown', dismiss);
  document.addEventListener('click', event => {
    const chosen = '[class*="st-key-all-project-"] button, [class*="st-key-conv-"] button, [class*="st-key-trashed-"] button, [class*="st-key-new-chat-in-"] button, .st-key-all-projects button, .st-key-open-notes button';
    if (!event.target.closest('[data-testid="stPopoverBody"]') || !event.target.closest(chosen)) return;
    const menu = document.querySelector('.st-key-topnav [aria-expanded="true"] button[data-testid="stPopoverButton"]');
    if (menu) menu.click();
  });
})()"""


def page_scripts():
    """What the page does by itself, without the server. It is put into the page once and stays: this component's own
    frame is drawn again after each click, and a key pressed meanwhile would find no listener there."""
    st.components.v1.html("""
    <script>
    const page = window.parent;
    if (!page.rockflowMenus) {
      page.rockflowMenus = true;
      for (const text of [PAGE, DRAFTS]) {
        const script = page.document.createElement('script');
        script.textContent = text;
        page.document.head.appendChild(script);
      }
    }
    </script>""".replace("PAGE", json.dumps(PAGE_SCRIPT).replace("<", "\\u003c")).replace("DRAFTS", drafts.script()), height=0)


def reopen_after_restart(chat):
    """Reload this browser page, on the same chat, once the restarted server answers. Streamlit reconnects an idle page without running it
    again, so it would go on showing the previous release. The script runs in the page itself: a component's frame may
    not navigate it, and is gone once the server is."""
    st.components.v1.html("""
    <script>
    const page = window.parent;
    if (!page.rockflowReopens) {
      page.rockflowReopens = true;
      const script = page.document.createElement('script');
      script.textContent = `(() => {
        const health = new URL('_stcore/health', window.location.origin + window.location.pathname.replace(/[^/]*$/, ''));
        let gone = false;
        const poll = setInterval(async () => {
          let up = false;
          try { up = (await fetch(health, {cache: 'no-store'})).ok; } catch (error) {}
          if (!up) gone = true;
          else if (gone) { clearInterval(poll); window.location.search = '?chat=CHAT'; }
        }, 200);
      })()`;
      page.document.head.appendChild(script);
    }
    </script>""".replace("CHAT", quote(chat or "", safe="")), height=0)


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
    sheets = [theme.css_variables(look["preset"], look["accent"], look.get("text")),
              *(Path(__file__).with_name(name).read_text(encoding="utf-8") for name in ("appearance.css", "style.css"))]
    if S.get("view") == "settings":
        sheets.append(theme.swatch_css())
    st.markdown("<style>" + "\n".join(sheets) + "</style>", unsafe_allow_html=True)

    def taken():
        """The task that keeps this project from starting another, or None. Another project's task does not.
        True while a restart waits for the last tasks: nothing new is accepted then, so nothing is offered.
        On the board it is asked of the project chosen for the message."""
        return (RUNNER.taken(ws, target["id"]) if target else None) or RUNNER.closing or trashed or None

    drawn = {}  # Where this page's box and buttons write to.

    def moved():
        """Whether another project or chat was opened since this page was drawn. The old page can still be on screen while
        the next one loads, and what is sent from it must never go to the next one."""
        if drawn.get("place") == place():
            return False
        flash("Nothing was sent, because another page was opening. Open the first one again to send it from there.")
        return True

    def start(message, model=None, selection=None, attachment=None, *, scope_confirmation=None):
        """Hand one message to the background runner. One task runs at a time in a project.

        selection is the binding of the option a button showed (rockflow.items.binding). The engine checks it like
        a typed choice; a binding from an answer that is no longer the latest one starts nothing.
        attachment is one checked PNG screenshot, as bytes, passed straight on and never put in session state.
        While the attach control is open only the composer sends: a button would start its action without the
        screenshot and drop it unseen, so it starts nothing and says why."""
        if moved():
            return
        if S.get("attach_open") and attachment is None:
            flash(V.ATTACH_OPEN)
            return
        if not S.get("conversation"):
            S["conversation"] = ws.create_conversation(S["project"])["id"]
        S["sheet_task"] = None  # An open panel follows the task that is starting.
        if S.get("sheet") == "task":
            S["detail"] = None
        try:
            extra = {"attachment": attachment} if attachment is not None else {}
            if scope_confirmation is not None:
                extra["scope_confirmation"] = scope_confirmation
            RUNNER.start(ws, S["conversation"], message, model or S.get("model_saved", AUTOMATIC),
                         selection=selection, **extra)
        except Stop as exc:
            flash(str(exc))
            return
        return True

    def submit_on_board(message, attachment):
        """Send a message from the board: a new chat in the project chosen for it, and never in one that was guessed."""
        chosen = next((item for item in projects if item["id"] == S.get("board_project")), None)
        problem = (V.CHOOSE_PROJECT if not chosen else f"{chosen['name']} cannot start work. {board.plain_problem(chosen)[0]}" if chosen["error"]
                   else f"RockFlow is already working in {chosen['name']}. Send this when it finishes, or choose another project."
                   if RUNNER.taken(ws, chosen["id"]) else None)
        if not problem:
            try:
                if RUNNER.closing:
                    raise Stop("RockFlow is about to restart. Send this again when the page is back.")
                extra = {"attachment": attachment} if attachment is not None else {}
                RUNNER.start(ws, ws.create_conversation(chosen["id"])["id"], message, S.get("model_saved", AUTOMATIC), **extra)
            except Stop as exc:
                problem = str(exc)
        if problem:
            S["board_problem"] = problem + " " + V.NOT_SENT
            return False
        waits = next((job["waiting"] for job in RUNNER.jobs() if job["project"] == chosen["id"]), False)
        flash(f"{'Waiting for its turn' if waits else 'Started'} in {chosen['name']}.")
        S["board_project"] = S["board_pick"] = None  # The next message is for whichever project is chosen then.
        return True

    def submit_message():
        """chat_input callback: runs before the page reruns, so the page shows the task already running.

        While the attach control is open the message goes only with a PNG RockFlow accepts, checked again here:
        a file that did not arrive, or is not one, sends nothing, and the reason is shown. So does a connection
        that no longer accepts a screenshot, and a control that was opened somewhere else."""
        if moved():
            count_message("refused", drawn["draft"])
            return
        attaching = bool(S.get("attach_open"))
        message, attachment, problem = V.composer_submission(
            S.get("composer"), attaching, S.get(attach_key()),
            supported=not attaching or accepts_screenshot(ws, place()[0]),
            bound=V.attached_here(S.get("attach_for"), *place()))
        sent = False
        if problem:
            flash(problem)
        elif message:
            if S.get("project"):
                if attaching:
                    close_attach()  # Sent once, with this message only.
                sent = start(message, attachment=attachment)
            else:
                sent = submit_on_board(message, attachment)
                if sent and attaching:
                    close_attach()
        count_message("sent" if sent else "refused")

    def open_reviews():
        S["review_for"] = (*place(), S.get("model_saved", AUTOMATIC))
        S.pop("review_choice", None)
        S.pop("review_focus", None)
        open_sheet("reviews")
        close_accept()

    # --------------------------------------------------------------------- top navigation
    def gear():
        st.button("Settings", icon=":material/settings:", key="open-settings", help="Settings",
                  type="secondary", on_click=open_settings)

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
            with st.container(key="board"):
                st.html('<h1 class="rf-headline">No projects yet</h1>')
                st.markdown("Add a Git repository in Settings, and it appears here as a card. "
                            "RockFlow then works on it when you ask.")
                st.button("Add a project", key="first-project", type="primary", on_click=open_settings)
        st.stop()
    ids = [p["id"] for p in projects]
    if "project" not in S and "chat" in st.query_params:  # A page that reopened itself after a restart.
        found = next((c for p in ids for c in ws.conversations(p) if c["id"] == st.query_params["chat"]), None)
        if found:
            S["project"], S["conversation"] = found["project"], found["id"]
        st.query_params.clear()
    if S.get("project") not in ids:
        S["project"] = None  # The board is the first page.
    kept = S.get("project_order")
    if not kept or kept[0] != S["project"] or set(kept[1]) != set(ids):
        # Sorted when a page is opened, and then left: nothing moves under the pointer when something ends meanwhile.
        kept = S["project_order"] = (S["project"], [p["id"] for p in board.recent(projects, ws.conversations(trashed=False), RUNNER.jobs())])
    projects.sort(key=lambda item: kept[1].index(item["id"]))
    ids = [p["id"] for p in projects]
    ready = [p["id"] for p in projects if not p["error"]]
    if S.get("board_project") not in ready:
        S["board_project"] = None
    if len(ids) == 1:
        S["board_project"] = next(iter(ready), None)  # There is only one it can be for, and the page shows it.
    project = next((p for p in projects if p["id"] == S["project"]), None)
    target = project or next((p for p in projects if p["id"] == S["board_project"]), None)
    reader = S.setdefault("board_reader", board.Reader())
    try:
        recorded, in_use, recorded_problem = outcomes.said(ws.home), outcomes.used(ws.home), None
    except Stop as exc:
        recorded, in_use, recorded_problem = {}, {}, str(exc)
    working = RUNNER.jobs()  # Before any record is read, so a page that follows them sees whatever changes from here on.
    cards = [reader.project(ws, item, working, RUNNER.errors) for item in projects]
    card = next((item for item in cards if project and item["id"] == project["id"]), None)
    conversations = ws.conversations(project["id"], trashed=False) if project else []
    in_trash = {c["id"]: c for item in ([project] if project else projects) for c in ws.conversations(item["id"], trashed=True)}
    known = [c["id"] for c in conversations]
    if project and S.get("conversation") not in known and S.get("conversation") not in in_trash and S.get("conversation") is not None:
        S["conversation"] = None
    if project and "conversation" not in S:
        opens = card["conversation"] if card["conversation"] not in in_trash else None  # A trashed one can still be ending.
        S["conversation"] = opens or (known[0] if known else None)  # The task the board shows for it.
    trashed = bool(project) and S.get("conversation") in in_trash  # It can be read, and nothing can be done in it.
    if not S.get("attach_open"):
        release_uploads()  # Closed: nothing uploaded is kept, even a file that arrived after it was removed.
    elif not V.attached_here(S.get("attach_for"), *place()):
        # Another project or conversation: what was attached is removed and released before anything is drawn,
        # so it is never shown here and can never be sent to this project's runner.
        leave_attach()
    drawn.update(place=place(), draft=draft_place())

    def chat_entries(entries, project_id):
        for entry in entries:
            current = entry["id"] == S.get("conversation")
            with st.container(horizontal=True, key=f"chat-row-{entry['id']}", vertical_alignment="center", gap=None):
                st.button(nav_title(entry["title"]), key=f"conv-{entry['id']}", width="stretch",
                          type="secondary" if current else "tertiary", on_click=open_task, args=(project_id, entry["id"]))
                trash_button(f"trash-{entry['id']}", entry)

    def trash_button(key, entry):
        """entry: the chat as this page shows it. A click is for that state of it and no later one."""
        st.button("Move to trash", key=key, icon=":material/delete:", type="tertiary", on_click=trash_chat,
                  disabled=any(job["conversation"] == entry["id"] for job in working), args=(ws, entry["id"], chat_state(entry)),
                  help=TRASH_HELP)

    def trash_menu():
        if not in_trash:
            return
        shown = S.get("trash_shown", 30)
        with st.expander(f"Trash ({len(in_trash)})", icon=":material/delete:"):
            for key, entry in sorted(in_trash.items(), key=lambda pair: pair[1]["trashed"], reverse=True)[:shown]:
                with st.container(horizontal=True, key=f"bin-row-{key}", vertical_alignment="center", gap=None):
                    st.button(nav_title(entry["title"]), key=f"trashed-{key}", width="stretch", type="tertiary",
                              on_click=open_task, args=(entry["project"], key))
                    st.button("Restore", key=f"restore-{key}", type="tertiary", on_click=restore_chat, args=(ws, key))
            if len(in_trash) > shown:
                st.button("Show more", key="trash-more", type="tertiary", on_click=lambda: S.update(trash_shown=shown + 30))

    def chats_menu():
        if project:
            if not conversations:
                st.caption("No chats yet.")
            chat_entries(conversations, project["id"])
            trash_menu()
            return
        listed = [(item, ws.conversations(item["id"], trashed=False)) for item in projects]
        for item, entries in listed:
            if entries:
                st.markdown(f"**{md(item['name'])}**")
                chat_entries(entries[:8], item["id"])
        if not any(entries for _, entries in listed):
            st.caption("No chats yet.")
        trash_menu()

    def run_text(item, turn):
        """Everything one task recorded, as Copy all copies it. Put together again only when its records changed."""
        record = turn.get("run") or {}
        where = turn["run_directory"]
        stamp = [turn["status"]["label"], turn["status"]["detail"], item["name"], len(turn["earlier"])]
        for path in (turn["directory"] / "run.json", item["config"], *((where / "run.json", where / "events.jsonl") if where else ())):
            try:
                stamp.append(path.stat().st_mtime_ns)
            except OSError:
                stamp.append(None)
        kept = S.setdefault("copies", {})
        if kept.get(turn["id"], (None,))[0] != stamp:
            exact = ws.candidate_patch(item["id"], record["id"]) if record.get("id") else None
            report = bundle(record, turn_directory=turn["directory"], run_directory=where) if record else ""
            kept[turn["id"]] = (stamp, run_details.text(turn, project=item["name"], patch=exact, bundle=report,
                                                        visibility=ws.check_visibility(item)))
        return kept[turn["id"]][1]

    def copy_frame(text, name, short=True):
        st.components.v1.html(copy_button(text, theme.palette(look["preset"], look["accent"], look.get("text")), name, short),
                              height=COPY_SHORT if short else COPY_HEIGHT)

    def finished_task(shown):
        """The card's task when its records are complete enough to copy, or None."""
        return shown["task"] if shown["task"] and not shown["job"] and not shown["task"]["status"].get("live") else None

    def copy_top(turns=()):
        """Copy all for Copilot: the task on the project's page, beside its name, or each project's present task in the board's top bar."""
        if project:
            turn = turns[-1] if turns and not turns[-1]["status"].get("live") else None
            text = run_text(project, turn) if turn else ""
        else:
            texts = [run_text(item, finished_task(shown)) for item, shown in zip(projects, cards) if finished_task(shown)]
            text = "\n\n".join(texts)
        if text:
            copy_frame(text, "Copy all for Copilot")
        else:
            st.button("Copy all for Copilot", key="copy-off", disabled=True,
                      help="Copying is offered when a task has stopped or finished." if working else "Nothing to copy yet.")

    def marked(shown, place):
        """Around one project's button in a list: its mark. Only the style sheet draws it, so a refresh leaves it turning."""
        return st.container(key=f"mark-{board.mark(shown)[0]}-{place}-{shown['id']}", gap=None)

    def top_bar():
        with st.container(horizontal=True, key="topnav", vertical_alignment="center", gap="small"):
            st.button("RockFlow", key="home", type="tertiary", on_click=open_board, help="Go to the main page with all projects")
            with st.container(key="project-picker", gap=None):
                with st.popover(md(nav_title(project["name"], 32)) if project else "All projects", icon=":material/folder:"):
                    st.button("All projects", key="all-projects", width="stretch",
                              type="tertiary" if project else "secondary", on_click=open_board)
                    for item, shown in zip(projects, cards):
                        with marked(shown, "menu"):
                            st.button(f"{md(item['name'])}  :gray[{board.mark(shown)[1]}]", key=f"all-project-{item['id']}",
                                      width="stretch", type="secondary" if item == project else "tertiary",
                                      on_click=select_project, args=(item["id"],))
                    if project:
                        st.button("Project notes", key="open-notes", icon=":material/notes:", type="tertiary",
                                  on_click=open_sheet, args=("notes",))
            with st.popover("Chats", icon=":material/chat_bubble_outline:"):
                chats_menu()
            if project or len(ids) == 1:
                st.button("New chat", icon=":material/add:", key="new-conversation", on_click=new_chat_in,
                          args=(project["id"] if project else ids[0],))
            else:
                with st.popover("New chat", icon=":material/add:"):
                    st.caption("In which project?")
                    for item in projects:
                        st.button(md(item["name"]), key=f"new-chat-in-{item['id']}", width="stretch", type="tertiary",
                                  on_click=new_chat_in, args=(item["id"],), disabled=bool(item["error"]))
            if not project:
                with st.container(key="copy-top", gap=None):
                    copy_top()
            tools = st.container(horizontal=True, key="tools", gap="small", vertical_alignment="center")  # The composer's, by name.
            gear()
        return tools

    # --------------------------------------------------------------------- conversation
    def latest_status(view, eligibility=None):
        """The header's single status. A ready candidate is checked against the target branch first."""
        if not view["turns"]:
            return None
        turn = view["turns"][-1]
        status = turn["status"]
        run = turn.get("run") or {}
        if status["key"] in ("ready", "accepted") and run.get("status") == "ready" and not view["live"]:
            status = task_status(turn, eligibility=eligibility or ws.acceptance(project["id"], run["id"]))
        return status

    def header(view):
        turn = view["turns"][-1]
        with st.container(key="task-head"):
            status = view["header_status"]
            if status["live"]:
                # Intake may still be deciding which model to use. Report a model once the run records one.
                run = turn.get("run") or {}
                model = (run.get("model_selection") or {}).get("name") or run.get("model")
                prefix = f"**{md(model)}** · " if model else ""
                help_text = " · ".join(md(value) for value in (model, status["label"], status["detail"]) if value)
                st.markdown(f"{prefix}**{status['label']}**", help=help_text)  # Without a mark: the ring below says that it works.
            else:
                st.markdown(status_line(dict(status, detail="")) + f" · :gray[Model: {md(V.model_used(turn))}]")

    def you(text, key, note=""):
        with st.container(key=f"you-{key}"):
            with st.expander("**You** · " + md(nav_title(text, 105)) + (f" · :gray[{md(note)}]" if note else "")):
                st.markdown(md(text))

    def response_text(text, *, question=False, whole=False):
        """Fold long prose with a preview. Actions and Details stay outside the fold. whole: it is what a button answers."""
        if not text:
            return
        title = "Question" if question else "Read full response"
        long = not whole and (len(text) > 420 or len(text.splitlines()) > 5)
        with (st.expander(f"**{title}** · {md(nav_title(text, 110))}") if long else nullcontext()):
            if question:
                said = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escape(text))
                st.html(f'<div class="rf-question">{said}</div>')
            else:
                st.markdown(md(text))

    def option_heading(item, held, tag, *, recommendation=":gray[recommended]"):
        number = item["number"]
        return (f"**Option {number}**" + (f" {recommendation}" if number == 1 and not held else "")
                + (f" :gray[· {tag}]" if tag else ""))

    def option_action(item, turn, latest, key_prefix):
        if latest and item["button"]:
            prefix = key_prefix if item["kind"] == V.actions.IMPLEMENT else key_prefix.replace("do", "plan")
            st.button(item["button"], key=f"{prefix}-{turn['id']}-{item['number']}", disabled=bool(taken()),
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
        chosen = previews.get(S.get(selection_key))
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

    def options_block(turn, latest, cards=False, key_prefix="do", summary="", wording=None):
        """Use the recorded option numbers, bindings and actions on both surfaces."""
        problem = V.answer_problem(turn)
        if problem:
            st.warning(md(problem))
            return
        items = V.option_actions(turn)
        held = V.read_only(turn)
        shown = V.inline_options(turn, items, summary) if cards else items
        if cards:
            proposal_cards(turn, shown, latest, held)
        else:
            for item in items:
                heading = option_heading(item, held, item["tag"])
                text = wording.get(("option", item["number"]), item["text"]) if wording else item["text"]
                st.markdown(heading + f"  \n{md(text)}")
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
        if latest and hint and (shown or V.needs_refresh(turn) or hint == V.SCREENSHOT_HINT):
            st.caption(md(hint))
        if latest and V.needs_refresh(turn):
            st.button("Refresh this answer", key=f"{key_prefix.replace('do', 'refresh')}-{turn['id']}", disabled=bool(taken()),
                      on_click=start, args=("refresh",))

    def candidate_state(run, latest, status):
        accepted = status["key"] == "accepted"
        acceptance = run.get("acceptance") if accepted else None
        blocked = status.get("blocked", False)
        if status.get("undone"):
            decision = decision_stage = "Undone"
        elif accepted:
            decision = "Accepted" if acceptance else "On target branch"
            decision_stage = "Acceptance recorded" if acceptance else decision
        elif blocked:
            decision = decision_stage = "Acceptance blocked"
        elif latest:
            decision, decision_stage = "Awaiting review", "Acceptance pending"
        else:
            decision, decision_stage = "Candidate ready", "Earlier candidate"
        attempt = V.last_with(run, "checks") or {}
        prior = (run.get("trigger") or {}).get("prior_analysis") or {}
        stages = ["Proposed"] if prior.get("selected_recommendation") else []
        stages.append("Checks recorded" if attempt.get("checks") else "Checks not recorded")
        stages.append(decision_stage)
        return decision, stages

    def show_stages(stages):
        st.html('<ul class="rf-review-stages" aria-label="Candidate lifecycle">' + "".join(
            f"<li>{stage}</li>" for stage in stages) + "</ul>")

    def published(found):
        """What to say once an accepted commit was released, after starting the new process where the host allows it."""
        if found and found["key"] == "starting" and release.restart(RUNNER):
            S["restarting"] = S.get("conversation") or ""
            return f"{found['label']}. RockFlow restarts by itself now."
        return f"{found['label']}. {found['detail']}" if found else ""

    def deployment(turn, commit):
        """For RockFlow's own source repository: what became of the accepted commit in the installed app."""
        found = ws.deployment(project["id"], commit)
        if not found:
            return
        tone = {"deployed": "green", "deployment_failed": "orange", "starting": "orange", "unconfirmed": "orange"}.get(found["key"], "gray")
        with st.container(key=f"deployment-{turn['id']}", gap="small"):
            st.markdown(f":{tone}[●] **{found['label']}**  \n" + md(found["detail"]))
            if found["key"] == "starting" and not release.command_line():
                st.caption("This host does not let RockFlow restart itself. Restart the dashboard where you started it.")
            if found["key"] in ("accepted", "deployment_failed"):
                st.button("Review the release again…" if found["key"] == "deployment_failed" else "Review release…",
                          key=f"release-open-{turn['id']}", disabled=bool(RUNNER.active()), on_click=open_release,
                          args=(commit,), help="Shows what would replace the RockFlow you are using. Nothing is released yet.")

    @st.dialog("Release to the installed RockFlow", width="large", on_dismiss=close_accept)
    def release_dialog(project_id, commit):
        shown = ws.release_proposal(project_id, commit)
        if shown.get("problem"):
            st.error("This commit cannot be released. " + md(shown["problem"]))
            return
        st.markdown("This replaces the RockFlow you are using. It is started once to check it, and then the dashboard "
                    "restarts into it. If it does not start, the installed release stays.")
        st.markdown(f"Installed `{shown['installed']['commit']}`  \nRelease `{shown['release']['commit']}`  \n"
                    f"Tree `{shown['release']['tree']}`")
        label("Accepted changes it brings")
        st.markdown("\n".join(f"- `{row['commit'][:12]}` {md(row['summary'])} · {md(row['checks'])}" for row in shown["accepted"]))
        # The key names the decision, so that a click on an earlier page never confirms another one.
        if st.button(f"Release {commit[:12]}", type="primary", key=f"release-confirm-{shown['id']}",
                     disabled=bool(RUNNER.active())):
            with st.spinner("Starting the release once to check it…"):
                found = ws.publish(project_id, commit, approval=shown["id"])
            close_accept()
            flash(published(found))
            st.rerun()

    def candidate_review(turn, run, latest, status):
        decision, stages = candidate_state(run, latest, status)
        accepted = status["key"] == "accepted"
        acceptance = run.get("acceptance") if accepted and not status.get("undone") else None
        blocked = status.get("blocked", False)
        previews = sum(p.lower().endswith((".html", ".htm")) for p in run.get("files_modified", []))
        attempt = V.last_with(run, "checks") or {}
        with st.container(key=f"candidate-review-{turn['id']}", gap="small"):
            label("Candidate review")
            tone = "gray" if status.get("undone") else "green" if accepted else "orange"
            st.markdown(f":{tone}[●] **{decision}** · `{run['commit'][:12]}`")
            st.markdown(md(attempt.get("summary", run.get("commit_message", "").split("\n")[0])) + ".")
            show_stages(stages)
            if V.confirmed(run):
                st.caption("  \n".join(["You confirmed"] + [f"- {md(line)}" for line in V.confirmed(run)]))
            if acceptance:
                branch = acceptance["branch"].removeprefix("refs/heads/")
                st.caption(f"Accepted into {md(branch)}.")
                deployment(turn, acceptance["commit"])
            if (blocked or (accepted and latest)) and status["detail"]:
                st.caption(md(status["detail"]))
            if latest and status.get("recheck_request"):
                st.button("Recheck original request", key=f"recheck-{turn['id']}", disabled=bool(taken()),
                          on_click=start, args=("--new " + run["request"],))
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
                          "Why it cannot be accepted" if blocked else "See the decision"),
                          key=f"review-{turn['id']}", on_click=open_sheet,
                          args=("task", turn["id"], "previews" if previews else "decision"))

    def expectation_review(run):
        """One edit to a protected test, shown whole with the candidate diff, and the approval that names it."""
        decision = run["protected_expectation_review"]
        location, values = V.expectation_edit(decision["edit"])
        st.markdown("**A protected test expectation needs your approval**")
        st.markdown(md(location))
        st.code(values, language=None, wrap_lines=True)
        replaced, shows, assembled = V.approval_notes(run)
        if replaced:
            st.markdown(":orange[●] " + md(replaced))
        (st.markdown if assembled else st.warning)("**What these checks can show**  \n" + "  \n".join(map(md, shows)))
        st.caption("Only this expected value changes in that file. Approval covers this exact edit in this exact "
                   f"candidate ({decision['tree'][:12]}) on this project's current base and checks, and permits the "
                   "configured checks and baseline comparison. Accepting the change into the target is a separate decision.")
        approval(run, "Approve this expectation change and run checks", f"expectation-review-{run['id']}-{decision['digest'][:16]}",
                 protected_expectations.reply(decision))

    def retirement_review(run):
        """The tests that go with removed behavior, by name, with the complete diff and the one yes that names them."""
        decision = run["retirement_review"]
        st.markdown("**These tests go with the behavior you asked to remove**")
        st.markdown(md(retirement.statement(decision, run["request"])))
        replaced, _, _ = V.approval_notes(run)
        if replaced:
            st.markdown(":orange[●] " + md(replaced))
        st.caption("Nothing has run yet. Your yes covers exactly these tests in this candidate, and runs its checks. "
                   "Accepting the change is a separate decision.")
        approval(run, "Remove these tests and run checks", f"retirement-review-{run['id']}-{decision['digest'][:16]}",
                 retirement.reply(decision))

    def approval(run, name, key, message):
        """The one button that answers for the exact candidate, and the whole change it covers in a box of its own."""
        diff = ws.diff(project["id"], run["id"])
        if not diff or sha256(diff.encode("utf-8")).hexdigest() != run.get("test_review_digest"):
            st.warning("The recorded review diff is unavailable. Start a fresh request.")
            return
        command = (run.get("evidence_plan") or {}).get("command")
        message = plan_runs.bound(message, run)
        if command:
            key += "-" + command["digest"][:16]
            st.warning(md(plan_runs.statement(command)))
        st.button(name, key=key, type="primary", disabled=bool(taken()), on_click=start, args=(message,))
        st.caption("This is the whole change. The button covers exactly this.")
        with st.container(key="decision-diff", height=320):
            st.code(diff, language="diff")

    def correct(number, field, code):
        """Send the correction of one scenario, only to the question it was drawn for."""
        words = " ".join((S.get(field) or "").split())
        turns_now = ws.view(S["conversation"])["turns"] if S.get("conversation") else []
        asked = ((turns_now[-1].get("run") or {}).get("behavior_review") or {}) if turns_now else {}
        if asked.get("digest", "")[:12] != code:
            flash(behaviors.OTHER_QUESTION)
        elif not words:
            flash("Write what should happen instead, then send it.")
        else:
            start(f"{number}: {words}")

    def decision(turn, status):
        """What waits for the person, always in the panel at the top. The conversation below only points here."""
        run = turn.get("run") or {}
        with st.container(key="decision", gap="small"):
            if run.get("test_review_tree"):
                if run.get("retirement_review"):
                    retirement_review(run)
                elif run.get("protected_expectation_review"):
                    expectation_review(run)
                else:
                    checks_review(run)
                return
            response_text(status.get("question") or "", question=True, whole=True)
            choice = requested_checks.scope_choice(turn["turn"])
            code = (run.get("behavior_review") or run.get("scope_review") or run.get("run_review") or run.get("rebuild_review") or {}).get("digest", "")[:12]
            if status.get("behavior"):
                st.button("Yes, that's right", key=f"behavior-yes-{turn['id']}-{code}", type="primary", disabled=bool(taken()),
                          on_click=start, args=(behaviors.button("Yes", code),))
                rows = run["behavior_review"].get("rows") or ()
                if len(rows) > 1 and not (run["behavior_review"].get("files") or run.get("attempts") or run.get("checkpoint")):
                    with st.container(horizontal=True, key="correct-one", gap="small"):
                        for number in range(1, len(rows) + 1):
                            with st.popover(f"Correct {number}", disabled=bool(taken())):
                                field = f"correct-{turn['id']}-{code}-{number}"
                                st.text_input(f"What should happen in {number} instead?", key=field)
                                st.button(f"Send this for {number}", key=f"send-{field}", on_click=correct, args=(number, field, code))
                    st.caption("The others stay as they are. Anything else goes in the message box above.")
                else:
                    st.caption("If something is different, write what should happen in the message box above.")
            elif status.get("scope"):
                with st.container(horizontal=True, key="scope-answers", gap="small"):
                    st.button("Yes, add them", key=f"scope-yes-{turn['id']}-{code}", type="primary", disabled=bool(taken()),
                              on_click=start, args=(behaviors.button("Yes", code),))
                    st.button("No", key=f"scope-no-{turn['id']}-{code}", disabled=bool(taken()), on_click=start,
                              args=(behaviors.button("No", code),))
            elif status.get("rebuild"):
                with st.container(horizontal=True, key="rebuild-answers", gap="small"):
                    st.button("Rebuild it on the current version", key=f"rebuild-yes-{turn['id']}-{code}", type="primary", disabled=bool(taken()),
                              on_click=start, args=(behaviors.button("Yes", code),))
                    st.button("Leave it", key=f"rebuild-no-{turn['id']}-{code}", disabled=bool(taken()), on_click=start,
                              args=(behaviors.button("No", code),))
            elif status.get("runs"):
                with st.container(horizontal=True, key="run-answers", gap="small"):
                    st.button("Go on without it", key=f"run-yes-{turn['id']}-{code}", type="primary", disabled=bool(taken()),
                              on_click=start, args=(behaviors.button("Yes", code),))
                    st.button("Add a check first", key=f"run-no-{turn['id']}-{code}", disabled=bool(taken()), on_click=start,
                              args=(behaviors.button("No", code),))
            elif "listing" in turn["turn"] and not turn.get("settings_changed"):
                for row in turn["turn"]["unfinished"]:
                    if row.get("stopped"):
                        kept_patch({"id": row["run"]}, "listing", f"Export patch of {row['run']}")
                    else:
                        st.button(f"Continue {row['run']}", key=f"unfinished-{turn['id']}-{row['run']}", disabled=bool(taken()),
                                  on_click=start, args=(f"continue {row['run']}",))
            elif turn["turn"].get("unfinished") and not turn.get("settings_changed"):
                rows = turn["turn"]["unfinished"]
                with st.container(horizontal=True, key="unfinished-answers", gap="small"):
                    for number, row in enumerate(rows, 1):
                        st.button("Continue that change" if len(rows) == 1 else f"Continue {number}", key=f"unfinished-{turn['id']}-{row['run']}",
                                  type="primary" if number == 1 else "secondary", disabled=bool(taken()), on_click=start, args=(f"continue {row['run']}",))
                    st.button("Start new", key=f"unfinished-new-{turn['id']}", disabled=bool(taken()), on_click=start, args=("new",))
            elif choice and not turn.get("settings_changed"):
                st.caption(f"If this only asks which project to use, confirm these exact examples for {md(project['name'])}. "
                           "For a change or another answer, use the message box.")
                rows = requested_checks.requested_examples(turn["message"])
                st.code("\n".join(map(requested_checks.describe, rows)), language="text", wrap_lines=True)
                st.button("Use these exact examples in this project", key=f"confirm-scope-{turn['id']}",
                          disabled=bool(taken()), on_click=start, args=(requested_checks.PROJECT_SCOPE_REPLY,),
                          kwargs={"scope_confirmation": choice})
            else:
                st.caption("Answer in the message box above.")

    def add_check(files, key):
        """Save the check that was missing, then check the same change again under it."""
        try:
            ws.engine(project["id"]).candidate_can_be_revalidated(key)  # Before the settings change, not after.
            with st.spinner("Trying the check on the original"):
                add_missing_check(ws, project["id"], files)
        except (Stop, OSError, ValueError) as exc:
            flash(str(exc))
            return
        start("revalidate")

    def unrun_tests(turn, files, key):
        """The one way on for a change some of whose project's tests ran nowhere: a check that runs them."""
        try:
            shown = missing_check(ws, project["id"], files)
        except (Stop, OSError, ValueError) as exc:
            st.caption(md(str(exc)))
            return
        if shown["problems"]:
            st.caption(md(" ".join(shown["problems"])))
            return
        if not shown["added"]:
            return
        st.button("Add this check and check again", key=f"add-check-{turn['id']}", type="primary", disabled=bool(taken()),
                  on_click=add_check, args=(files, key),
                  help="Tries the check on the original first. If it runs tests there, it is added to this project's settings and "
                       "this same change is checked and reviewed again under them.")
        st.code("\n".join(" ".join(map(str, check["argv"])) for check in shown["added"]), language=None, wrap_lines=True)
        st.caption("It runs with later changes too, with your own account's access. " + md(" ".join(shown["impact"][:1])))

    def going_on(turn, status):
        """The ways on from a task that stopped."""
        run, reviewed = turn.get("run") or {}, status["key"] == "review_blocked"
        if turn.get("recovery") and not reviewed:
            recovery(turn, run, turn["recovery"])
        if not (reviewed or status.get("continuable") or status.get("blocker")):
            return
        blocker = run.get("blocker") or {}
        if blocker.get("code") == "unrun_tests" and run.get("status") == "blocked" and not turn.get("settings_changed"):
            unrun_tests(turn, blocker["files"], run["id"])
        with st.container(horizontal=True, key="going-on", gap="small"):
            if blocker.get("carry") and not turn.get("settings_changed"):
                st.button("Carry it over", key=f"carry-{turn['id']}", type="primary", disabled=bool(taken()), on_click=start, args=("revalidate",),
                          help="Starts a new run with this change on the current version. Every check, approval and review is made again.")
            if reviewed or status.get("continuable"):
                st.button("Continue", key=f"continue-{turn['id']}", type="primary", disabled=bool(taken()), on_click=start,
                          args=("continue",), help="Restores this candidate, corrects the open findings and has it reviewed again."
                          if reviewed else "Takes this up again from what is kept. Every check and approval still applies.")
            if status.get("blocker"):
                made = has_candidate(run)
                st.button("Abandon this candidate" if made else "Close this request", key=f"abandon-{turn['id']}",
                          type="tertiary", disabled=bool(taken()), on_click=start, args=("abandon",),
                          help=("Ends this candidate. " if made else "Ends this request. ")
                          + "Its record is kept and nothing is written to the target branch.")

    def checks_review(run):
        """The approval that runs the checks on one exact candidate."""
        tree = run["test_review_tree"]
        st.markdown("**Candidate checks await approval**")
        for row in run.get("first_run_reviews") or ():
            if row["tree"] == tree and row["verdict"] == "stop":
                st.markdown(":orange[●] " + md(first_run.said(row)))
        # Before the button: why this is asked again, and that an approved run cannot show something it should.
        replaced, shows, assembled = V.approval_notes(run)
        limits = "**What these checks can show**  \n" + "  \n".join(map(md, shows))
        if replaced:
            st.markdown(":orange[●] " + md(replaced))
        if assembled:
            st.markdown(limits)
        else:
            st.warning(limits)
        if run.get("size_note"):
            st.caption(md(run["size_note"]))
        st.caption("Approval permits the configured checks and baseline comparison. Accepting the change into the target is "
                   "a separate decision.")
        approval(run, "Approve this candidate to run checks", f"test-review-{run['id']}-{tree}",
                 f"Run reviewed tests {run['id']} {tree}")
        st.caption(f"Candidate tree {tree}")

    def recovery(turn, run, report):
        """What is kept of a candidate whose evidence no longer counts, and the explicit ways on. Nothing starts."""
        st.markdown("\n".join(f"- {md(line)}" for line in candidates.describe(report)))
        possible = report["revalidation"]["possible"]
        with st.container(horizontal=True, key=f"recovery-{turn['id']}", gap="small"):
            if possible:
                st.button("Revalidate using current settings", key=f"revalidate-{turn['id']}", type="primary",
                          disabled=bool(taken()), on_click=start, args=("revalidate",),
                          help="Starts a new run with this exact implementation. Every check, the independent review and "
                               "each approval are made again. Nothing is accepted by it.")
            if report["source"]["recoverable"]:
                kept_patch(run, "recovery")
        if not possible and turn["status"]["key"] != "stopped":  # A stopped turn's status already says it.
            st.caption(md(report["revalidation"]["reason"]))

    def kept_patch(run, where, name="Export patch"):
        try:
            content = ws.export_candidate(project["id"], run["id"])
        except (Stop, OSError, ValueError) as exc:
            st.caption(md(str(exc)))
            return
        st.download_button(name, content, mime="text/x-diff", file_name=f"{run['id']}.patch",
                           key=f"export-patch-{where}-{run['id']}", on_click="ignore",
                           help="The complete change of this candidate, for git apply. It carries no approval.")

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
            summary, _, _ = V.answer_text(turn)
            with st.container(key=f"analysis-summary-{turn['id']}", gap="small"):
                preset = reviews.PRESETS.get(run.get("review_preset"))
                if preset:
                    label(preset.title + " · Read-only review")
                response_text(summary)
                if V.long_note(run):
                    st.caption(V.long_note(run))
                if V.source_changed(run):
                    st.caption("The source changed since the earlier answer.")
                st.button("Details", key=f"answer-details-{turn['id']}", type="tertiary",
                          on_click=open_sheet, args=("task", turn["id"], "answer"))
            options_block(turn, latest, cards=True, summary=summary)
        elif key == "needs_answer":
            if latest and not trashed:
                st.caption("RockFlow waits for you: see the top of this page.")
            else:
                response_text(status.get("question") or "", question=True)
        elif key == "review_blocked":
            with st.container(key=f"candidate-review-{turn['id']}", gap="small"):
                label("Candidate review")
                st.markdown(":orange[●] **Review blocked**")
                st.markdown("I stopped. The independent review did not pass the candidate, and I have used my corrections. "
                            "Nothing has touched the target branch." + (" " + md(run["next_step"]) + "." if run.get("next_step") else ""))
                for finding in V.open_findings(run):
                    st.markdown(f"**{md(finding.get('id', ''))}** `{finding['path']}`  \n{md(finding['issue'])}")
                if latest and not trashed:
                    st.caption("Continue is at the top of this page.")
        elif key == "stopped":
            blocker = status.get("blocker")
            if blocker:
                # Why it stopped, the exact edit when one is involved, and what the operator can do next.
                st.markdown(":orange[●] **This candidate is blocked and needs your decision**" if has_candidate(run) else
                            ":orange[●] **This request stopped before planning. Nothing was changed**"
                            if not run.get("plan") else ":orange[●] **This request is blocked and needs your decision**")
                st.markdown(md(blocker["reason"] + "."))
                if blocker.get("edit"):
                    location, values = V.expectation_edit(blocker["edit"])
                    st.caption(md(location))
                    st.code(values, language=None, wrap_lines=True)
                kind = stop_kind(run)
                if kind:
                    st.markdown("**Where the cause is**  \n" + md(kind))
                st.markdown("**What you can do**  \n" + md(blocker["action"]))
            else:
                st.markdown(md(status["detail"]))
                kind = stop_kind(run)
                if kind:
                    st.markdown("**Where the cause is**  \n" + md(kind))
            if latest and not trashed and (status.get("continuable") or blocker or turn.get("recovery")):
                st.caption("What you can do is at the top of this page.")
        elif key in ("ready", "accepted"):
            candidate_review(turn, run, latest, current or status)
        elif key == "no_change":
            response_text(run.get("summary") or "Nothing to change.")

    def messages(turn, latest, live, current=None):
        you(turn["message"], turn["id"], V.sent_note(turn["turn"]))
        run = turn.get("run") or {}
        intake = turn["turn"].get("answers", [])
        answers = run.get("answers", [])
        # The run starts with a copy of its intake answers. Show each exchange once.
        history = answers if answers[:len(intake)] == intake else intake + answers
        for number, pair in enumerate(history):
            with st.container(key=f"rfq-{turn['id']}-{number}"):
                response_text(pair["question"], question=True)
            you(pair["answer"], f"{turn['id']}-a{number}")
        if live and latest:
            return
        with st.container(key=f"rf-{turn['id']}"):
            reply(turn, latest, live, current)

    def thread(view):
        """Every turn of the chat, the newest first: it stands beside the message box and the panel that are about it."""
        turns = view["turns"]
        for index, turn in reversed(list(enumerate(turns))):
            latest = index == len(turns) - 1
            if index == len(turns) - 2:
                st.html('<h3 class="rf-earlier">Earlier in this chat</h3>')
            with st.container(key=f"task-{turn['id']}"):
                if latest:
                    messages(turn, True, view["live"], view.get("header_status"))
                else:
                    messages(turn, False, False)
                    if turn["status"]["key"] != "answered" or V.answer_problem(turn):
                        st.button("Show details", key=f"past-{turn['id']}", type="tertiary",
                                  on_click=open_sheet, args=("task", turn["id"]))
        if view.get("error") and not view["live"] and (not turns or turns[-1]["status"]["detail"] != view["error"]):
            with st.container(key="rf-error"):
                st.markdown("I stopped: " + md(view["error"]))

    def own_queue():
        """What keeps the shown chat's own project from being worked on elsewhere: another of its chats, or a wait."""
        for job in RUNNER.jobs():
            if job["project"] != project["id"]:
                continue
            if job["conversation"] == S.get("conversation"):
                if job["waiting"]:
                    with st.container(horizontal=True, key="own-wait", vertical_alignment="center", gap="small"):
                        st.caption("Your message waits: other projects are being worked on. It starts by itself "
                                   "while RockFlow stays open.")
                        st.button("Take it back", key="cancel-wait", type="tertiary",
                                  on_click=RUNNER.cancel, args=(job["conversation"],))
                continue
            st.button(f"{'Waiting' if job['waiting'] else 'Working'} in another chat of this project: "
                      + md(nav_title(behaviors.said(job["message"] or "Review"), 60)), key=f"other-{job['conversation']}", type="tertiary",
                      on_click=open_task, args=(job["project"], job["conversation"]))

    def keep_choice(key, value, options):
        """Set a drop-down to the choice the session holds. Streamlit forgets it when the options change."""
        if S.get(key) != value or S.get(key + "_options") != options:
            S[key], S[key + "_options"] = value, list(options)

    def composer(view, tools):
        """The message box, one line until it is clicked (see drafts), with the model beside it. tools: where the top bar
        shows the message's other controls, as icons beside the gear."""
        labels, default = ws.model_options()
        # Streamlit drops a widget's state on runs where it is not shown, so the choice lives in its own key.
        # Until the operator picks a model in this session, the picker follows the default set in Settings.
        if S.get("model_saved") not in labels or (not S.get("model_chosen") and S["model_saved"] != labels[default]):
            S["model_saved"] = labels[default]
        keep_choice("model_pick", S["model_saved"], labels)
        turn = view["turns"][-1] if view and view["turns"] else None
        status = turn["status"] if turn else None
        pending = (status and status["key"] in ("needs_answer", "review_blocked", "stopped") and not view["live"]
                   and not status.get("abandoned"))
        busy = taken()
        if not project:
            placeholder = "What would you like to do?"
            if len(ids) == 1:
                placeholder = f"What would you like to do in {projects[0]['name']}?"
        elif trashed:
            placeholder = "This chat is in the trash. Restore it to go on here…"
        elif view and view["live"]:
            placeholder = "RockFlow is working…"
        elif busy:
            placeholder = ("RockFlow is about to restart. You can write when the page is back…" if busy is True else
                           "Your message is waiting for its turn…" if view and view["waiting"] else
                           "RockFlow is working in another conversation of this project…")
        elif turn and turn.get("settings_changed"):
            placeholder = "This conversation started under earlier settings. Start a new conversation to continue."
        elif not turn:
            placeholder = f"What would you like to do in {project['name']}?"
        elif status.get("approval"):
            placeholder = "Approve below to run the checks, or start with --new for a different request…"
        elif status["key"] == "needs_answer":
            placeholder = "Answer RockFlow's question…"
        elif status.get("evidence_missing"):
            placeholder = "Verification stopped; what is missing is below. Start with --new for a different request…"
        elif status.get("blocker"):
            placeholder = ("Decide below" + (": say “continue”, " if status.get("continuable") else ": say ")
                           + "“abandon”, or “revise: …” with the request as it should be…")
            if not has_candidate(turn.get("run")):
                placeholder = "Say “revise: …” with the request as it should be, or start a new chat…"
        elif status.get("abandoned"):
            placeholder = ("Abandoned" if has_candidate(turn.get("run")) else "Closed") + ". Send the request again, or a revised one…"
        elif status.get("screenshot_gone"):
            placeholder = "Attach the screenshot and send the request again, or start with --new…"
        elif status["key"] == "stopped" and V.separate_request_needed(turn["turn"]):
            placeholder = "Ask about that answer. For a code change, start a new chat…"
        elif status["key"] == "stopped" and turn["turn"].get("error") == contract.TOO_LONG:
            placeholder = "Reply refresh for a shorter answer, or start a new chat for a change of your own…"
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
        review_turn = bool(turn and "review_preset" in turn["turn"])
        closed = review_turn and not (status["key"] == "needs_answer" or status.get("continuable"))
        broken = bool(target and target["error"])
        # On the board the box takes text before a project is chosen: sending without one says so and keeps it.
        disabled = bool(project) and (bool(busy) or bool(turn and turn.get("settings_changed")) or broken)
        # One PNG screenshot, only on a connection set up for it. Pressing Attach opens the control, and from then
        # until the operator removes it the message box works only while RockFlow holds a PNG it accepts: a file
        # that is not one, or an upload that did not arrive, cannot let the text go alone.
        # It stays open, in sight, until the operator removes it, sends it or leaves: a connection that stops
        # accepting screenshots meanwhile blocks the message box, and never lets the text go without it.
        offered = bool(target) and not broken and not review_turn and accepts_screenshot(ws, target["id"])
        attaching = bool(S.get("attach_open")) and not closed
        held = None
        with st.container(key="message", gap="small"):
            if note:
                st.caption(":orange[●] " + md(note))
            if closed:
                st.caption(reviews.SCOPE)
            if attaching:
                with st.container(horizontal=True, key="attach-row", vertical_alignment="center", gap="small"):
                    upload = st.file_uploader("PNG screenshot", type=["png"], key=attach_key(), label_visibility="collapsed")
                    st.button("Remove screenshot", key="attach-remove", icon=":material/close:", on_click=close_attach)
                held, why = V.held_screenshot(upload, supported=offered, **({"limit": screenshot_limit(ws, target["id"])} if offered else {}))
                waiting = bool(turn) and pending and not status.get("screenshot_gone")
                if held is None:
                    st.caption(":orange[●] " + md(why))
                elif waiting:
                    st.caption("A screenshot goes with a new request. This conversation is waiting for a reply, so start "
                               "the message with --new.")
                else:
                    st.caption("Sent with your next message only, for read-only feedback. RockFlow does not keep it.")
            st.html(drafts.marker(draft_place(), S.get("sent", {}).get(draft_place(), 0),
                                  S.get("refused", {}).get(draft_place(), 0), bool(status and status["key"] == "needs_answer" and not (view["live"] or trashed or busy))))
            if not closed:
                with st.container(horizontal=True, key="composer-row", vertical_alignment="center", gap="small"):
                    st.chat_input(placeholder, key="composer", disabled=disabled or (attaching and held is None),
                                  on_submit=submit_message)
                    if not project:
                        names = {item["id"]: item["name"] for item in projects}
                        keep_choice("board_pick", S["board_project"], ready)
                        st.selectbox("Project for this message", ready, index=None, key="board_pick", width=230,
                                     format_func=names.get, placeholder="Choose a project", disabled=not ready,
                                     on_change=lambda: S.update(board_project=S["board_pick"]))
                    if pending:
                        st.selectbox("Model", [V.model_used(turn)], disabled=True, width=170)
                    else:
                        st.selectbox("Model", labels, key="model_pick", disabled=bool(project and busy), width=170,
                                     on_change=lambda: S.update(model_saved=S["model_pick"], model_chosen=True))
            problem = S.pop("board_problem", None)
            if problem and not project:
                st.html(f'<p class="rf-problem" role="alert">{escape(problem)}</p>')
            if target and not broken:
                setup_panel(st, ws, target, md)
        with tools:
            if (offered or not target) and not attaching and not closed:
                st.button("Attach PNG", key="attach-png", icon=":material/image:",
                          help=V.ATTACH_HELP if target else "Attach PNG. " + V.CHOOSE_FIRST,
                          disabled=disabled or not target or bool(busy), on_click=open_attach)
            st.button("Reviews", key="open-reviews", icon=":material/rate_review:", on_click=open_reviews,
                      disabled=broken or not target, help="Reviews" if target else "Reviews. " + V.CHOOSE_FIRST)

    def run_review():
        if S.get("sheet") != "reviews":
            return
        project_id, conversation_id, model = S["review_for"]
        if place() != (project_id, conversation_id):
            flash("The selected chat changed. Reopen Reviews to use the current project and model.")
            return
        if S.get("attach_open"):
            flash("Finish or remove the staged screenshot before starting a review.")
            return
        preset, focus = S.get("review_choice"), S.get("review_focus", "")
        try:
            reviews.request(preset, focus)
            new_chat = ws.create_conversation(project_id)["id"]
            RUNNER.start(ws, new_chat, focus, model, review=preset)
        except Stop as exc:
            flash(str(exc))
        else:
            open_task(project_id, new_chat)

    def reviews_panel():
        panel_head("Reviews", "close-sheet")
        model = S["review_for"][2]
        automatic = ws.models()["automatic"] if model == AUTOMATIC else None
        model_label = f"{model} ({automatic['questions']} for questions)" if automatic else model
        name = next((item["name"] for item in projects if item["id"] == S["review_for"][0]), "")
        st.caption(f"{md(name)}. Model: {md(model_label)}")
        preset = st.radio("Choose a review", tuple(reviews.PRESETS), index=None, key="review_choice",
                          format_func=lambda key: f"**{reviews.PRESETS[key].title}** · {reviews.PRESETS[key].description}")
        if preset is not None:
            st.text_area(reviews.PRESETS[preset].focus_label + " (optional)", key="review_focus", max_chars=2000)
        st.caption("Run reviews the selected project’s source in a new read-only chat. "
                   "Findings and evidence appear in Details.")
        broken = not any(item["id"] == S["review_for"][0] and not item["error"] for item in projects)
        attaching, busy = S.get("attach_open"), taken()
        if attaching:
            st.info("Finish or remove the staged screenshot in the composer before starting a review.")
        elif busy:
            st.info("RockFlow is working on a task. Run the review when it finishes.")
        st.button("Run review", key="run-review", type="primary", on_click=run_review,
                  disabled=preset is None or broken or bool(attaching) or bool(busy))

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

    def detail_changes(turn, run, patch):
        """The exact current candidate patch, read from Git, and its download. Never the cached review diff."""
        if not patch:
            st.markdown("No candidate has been recorded yet.")
        else:
            st.caption(f"{md(patch['label'])}. Read from Git for this run's recorded base and candidate, "
                       "not the branch tip or a saved copy.")
            if patch["state"] == "none":
                st.markdown("**No changes**  \nThe candidate is identical to its base.")
            elif patch["state"] == "unavailable":
                st.warning("**Exact patch unavailable**  \n" + md(patch["reason"]) + "  \nNo patch is offered, "
                           "because anything shown here would not be the exact candidate.")
                report = ws.candidate_report(project["id"], run["id"])
                if report and report["source"]["recoverable"]:
                    st.caption("The complete patch was kept with the run and matches its digest.")
                    kept_patch(run, "changes")
            else:
                files = V.diff_files(patch["diff"])
                st.markdown(f"{V.plural(len(files), 'file')}, +{sum(f[1] for f in files)} −{sum(f[2] for f in files)}")
                st.download_button("Download patch", patch["diff"].encode("utf-8"), mime="text/x-diff",
                                   file_name=f"{run['id']}-{patch['base'][:12]}-{patch['tree'][:12]}.patch",
                                   key=f"download-patch-{run['id']}-{patch['tree']}", on_click="ignore")
                for path, added, removed, new, text in files:
                    with st.expander(f"{path}  +{added} −{removed}" + ("  (new)" if new else ""),
                                     expanded=len(files) <= 2):
                        st.code(text, language="diff")
        if run.get("commit"):
            st.markdown(f"Branch `{run['branch']}`  \nCommit `{run['commit']}`")

    def detail_checks(run):
        attempts = [a for a in run.get("attempts", []) if "checks" in a]
        if not attempts:
            st.markdown("No checks have run yet.")
            return
        rows = ["| Check | Result | Tests | Time | Tested revision |", "| --- | --- | --- | --- | --- |"]
        for row in attempts[-1]["checks"]:
            count = "–" if row.get("tests_run") is None else V.plural(row["tests_run"], "test") + (
                f", {row['tests_skipped']} skipped" if row.get("tests_skipped") else "")
            rows.append(f"| `{row['name']}` | {V.check_outcome(row)} | {count} | {V.check_time(row) or '–'} | `{row.get('tree') or 'unrecorded'}` |")
        st.markdown("\n".join(rows))
        baseline = list((run.get("baseline_checks") or {}).values())
        if baseline:
            st.caption("On the original code: " + "; ".join(
                f"{b['name']} {V.check_outcome(b).lower()} at {b.get('tree') or 'unrecorded'}"
                + (f", {V.plural(b['tests_run'], 'test')}" if b.get("tests_run") is not None else "")
                + (f", observed by run {b['reused_from']['run']} at {b['reused_from']['time']}" if b.get("reused_from") else "")
                for b in baseline))
        for name, found in (run.get("verification_coverage") or {}).items():
            st.caption(f"{name}: " + ("part of the suite" if found["level"] == "focused" else "the whole suite")
                       + ". " + md(found["reason"]))
        for row in attempts[-1]["checks"]:
            if row.get("baseline_inventory_tree"):
                st.caption(f"{row['name']} compared {row['baseline_identity_count']} original unittest identities "
                           f"at {row['baseline_inventory_tree']}. Coverage within each method is unmeasured.")
            elif row.get("runner_invoked") and row.get("kind") == "behavioral" and "inventory_complete" not in row:
                st.caption(f"{row['name']} reported its check result. Per-test coverage was not compared.")
            if row.get("literal_outcomes"):
                with st.expander("Regression examples · " + row["name"]):
                    for name, outcome in row["literal_outcomes"].items():
                        st.text(f"{name}: {outcome}")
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

    def requested_observations(proof):
        for row in proof.get("requested_observations", []):
            st.caption(md(row["check"] + " · " + row["test"]))
            st.code(f'{row["operation"]}({row["input"]!r})\nExpected {row["expected"]!r}\n'
                    f'Original returned {row["original"]!r}\nCandidate returned {row["candidate"]!r}',
                    language=None, wrap_lines=True)
            st.caption(f"Original comparison tree {row['original_tree']} · candidate {row['candidate_tree']}")

    def ui_evidence(run, proof):
        """What each version displayed, and the manual checklist under its own heading, apart from the evidence."""
        observed = V.ui_observations(proof)
        if observed:
            label("UI behavior · the same check on the original and on the candidate")
            for block in observed:
                st.code(block, language=None, wrap_lines=True)
        steps = V.page_steps(run)
        if steps:
            label("Try it yourself")
            st.markdown("\n".join(f"{n}. {md(step)}" for n, step in enumerate(steps, 1)))
        listed = V.manual_preview(run)
        if listed:
            st.markdown(f":orange[●] **{md(listed[0])}**")
            st.markdown("\n".join(f"{n}. {md(step)}" for n, step in enumerate(listed[1], 1)))
            st.caption("HTML Preview runs no scripts: use it to inspect layout only. Verify clicks with the project's "
                       "UI check or in a running disposable copy of the app. RockFlow cannot record a manual check as "
                       "proof or enable Accept from it.")

    def expectation_evidence(proof):
        record = proof.get("protected_expectation")
        if record:
            label("Approved change to a protected expectation")
            location, values = V.expectation_edit(record["edit"])
            st.caption(md(location))
            st.code(values + "\n" + "\n".join(V.expectation_evidence(proof)), language=None, wrap_lines=True)

    def evolved_tests(proof):
        lines = V.test_evolution(proof)
        if lines:
            label("Changed project tests")
            st.code("\n".join(lines), language=None, wrap_lines=True)

    def detail_proof(run):
        proof = run["proof_of_fix"]
        title, tone, sentence = V.proof_copy(run)
        st.markdown(f":{tone}[●] **{title}**  \n{md(sentence)}")
        expectation_evidence(proof)
        evolved_tests(proof)
        requested_observations(proof)
        ui_evidence(run, proof)
        if proof.get("fail_to_pass"):
            label("Failed before, pass now")
            st.markdown("\n".join(f"- `{name.split('::')[-1]}`" for name in proof["fail_to_pass"]))
        attempt = V.last_with(run, "proof") or {}
        for comparison in attempt.get("proof", {}).get("comparisons", []):
            before, after = comparison.get("baseline_with_tests", {}), comparison.get("candidate", {})
            if not before.get("tree") or not after.get("tree"):
                continue
            st.caption(f"{comparison.get('check', 'Check')} · Original comparison tree: {before['tree']} · "
                       f"Candidate: {after['tree']}")
            for name, statuses in comparison.get("cases", {}).items():
                st.text(f"{name.split('::')[-1]}: {statuses['baseline']} → {statuses['candidate']}")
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
                  disabled=not latest or bool(taken()), on_click=start,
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
                                + ([f"**Proof** :{copy[1]}[●] {md(copy[0])}. {md(copy[2])}"] if copy else [])))
        proof = run.get("proof_of_fix") or {}
        expectation_evidence(proof)
        evolved_tests(proof)
        requested_observations(proof)
        ui_evidence(run, proof)
        for row in proof.get("registered_comparisons", []):
            label("Project-owned check · failed before, passed after")
            st.caption(md(row["check"] + " · " + row["case"]))
            st.code("Input " + repr(row["input"]) + "\nExpected " + repr(row["expected"]), language=None, wrap_lines=True)
            st.caption(f"Original {row['original_tree']} · candidate {row['candidate_tree']}")
        if proof.get("fail_to_pass") and not proof.get("registered_comparisons"):
            label("Observed named checks")
            st.code("\n".join(proof["fail_to_pass"]), language=None, wrap_lines=True)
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
                with st.spinner("Accepting…"):
                    ws.accept(project_id, run_key, commit, preview_id=binding)
            except (Stop, OSError, ValueError) as exc:
                S.pop("accept_binding", None)
                S["accept_error"] = f"{exc} Review the refreshed preview before confirming."
            else:
                close_accept()
                found = ws.deployment(project_id, commit)
                flash(f"Accepted {commit[:12]} into {target}." + (f" {found['label']}. {found['detail']}" if found else ""))
            st.rerun()

    @st.dialog("Undo this change", width="large", on_dismiss=close_accept)
    def undo_dialog(project_id, run_key):
        shown = ws.undo_status(project_id, run_key, include_diff=True)
        if not shown["possible"]:
            st.markdown(md(shown["reason"]) + ".")
            if shown.get("later"):
                st.markdown("On top of it now:  \n" + "  \n".join("- " + md(line) for line in shown["later"]))
            return
        st.markdown(f"**{md(project['name'])}** goes back to exactly what it was before this change, on **{md(shown['branch'].replace('refs/heads/', '', 1))}**. The history keeps both: undoing is a new change on top.")
        files = shown["files"]
        st.markdown(md(V.plural(len(files), "file") + ": " + ", ".join(files[:12]) + (", …" if len(files) > 12 else "")))
        if st.button("Undo it", type="primary", key="undo-confirm-" + shown["head"][:12]):
            try:
                ws.undo(project_id, run_key, shown["head"], shown["tree"])
            except (Stop, OSError, ValueError) as exc:
                st.error(md(str(exc)))
                return
            close_accept()
            flash("Undone. The project is as it was before that change.")
            st.rerun()
        if shown["diff"]:
            with st.expander("What goes back"):
                st.code(shown["diff"], language="diff")
        else:
            st.caption("The contents are too long or no text to show here. What goes back is exactly what was there.")

    def detail_decision(turn, run, latest):
        eligibility = ws.acceptance(project["id"], run["id"])
        st.markdown(f"Candidate `{run['commit']}` on `{run['branch']}`  \n"
                    f"Built on `{run['base'][:12]}` · target branch `{eligibility.get('target', '')}`")
        acceptance = run.get("acceptance")
        if acceptance:
            actor = f" by {md(acceptance['actor'])}" if acceptance.get("actor") else ""
            st.success(f"Accepted {when(acceptance['time'])}{actor}: {acceptance['branch'].removeprefix('refs/heads/')} "
                       f"moved from {acceptance['previous'][:12]} to {acceptance['commit'][:12]}.")
            if run.get("undo"):
                st.markdown(f"Undone {when(run['undo']['time'])} with the new change `{run['undo']['commit'][:12]}`. The project went back to what it was before this one.")
                return
            st.markdown(md(acceptance_detail(acceptance, eligibility)))
            found = ws.deployment(project["id"], acceptance["commit"])
            if found:
                st.markdown(f"**{found['label']}**  \n" + md(found["detail"]))
            return
        if eligibility["state"] == "accepted":
            st.success("The target branch already includes this commit.")
            return
        if eligibility["eligible"]:
            st.markdown("Eligible for acceptance now.")
            st.button("Review and accept…", type="primary", key=f"accept-open-{turn['id']}",
                      disabled=bool(taken()), on_click=open_accept, args=(run["id"],))
        else:
            for blocker in eligibility.get("blockers", []):
                message = blocker["message"]
                if blocker["code"] == "target_moved":
                    message = (f"{eligibility.get('target')} has moved to {(eligibility.get('target_head') or '')[:12]} "
                               "since this was reviewed. RockFlow only fast-forwards, so this candidate cannot be "
                               "accepted as it is. Ask for the change again on the current branch.")
                    report = ws.candidate_report(project["id"], run["id"]) if latest else None
                    if report:
                        st.warning(message)
                        recovery(turn, run, report)
                        continue
                st.warning(message)
            if V.manual_preview(run):
                ui_evidence(run, run.get("proof_of_fix") or {})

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
            moved = run.get("rebased_from")
            if index and moved:
                lines.append("- **Continued** on the moved target branch: the earlier candidate's changes were "
                             + ("carried onto the new base unchanged" if moved.get("carried") else "made again on the new base")
                             + ". Its approval and check results were not reused.")
            elif index:
                lines.append("- **Continued**: the last candidate and plan were restored in a fresh checkout, the "
                             "checks ran again, and each earlier finding needed the reviewer's explicit answer.")
            resumed = run.get("resume") or {}
            in_place = ("- **Continued** in place" + (f" ({resumed['count']} times)" if resumed.get("count", 1) > 1 else "")
                        + ": the same candidate, checkout and records. Passing results recorded for an unchanged "
                        "candidate were reused, and each earlier finding needed the reviewer's explicit answer.")
            for answer in run.get("answers", []):
                lines.append(f"- **You were asked**: {md(answer['question'])} **You said**: {md(answer['answer'])}")
            if run.get("plan") and (index == 0 or run["plan"] != runs[index - 1].get("plan")):
                lines.append(f"- **Plan**: {md(run['plan']['summary'])}")
            for position, attempt in enumerate(run.get("attempts", [])):
                if resumed and position == resumed.get("attempts"):
                    lines.append(in_place)
                checks = attempt.get("checks")
                outcome = ("checks failed" if any(V.check_outcome(r) != "Passed" for r in checks)
                           else "checks passed") if checks else ""
                review = attempt.get("review", {}).get("verdict")
                outcome += (", review " + ("passed" if review == "pass" else "blocked")) if review else ""
                lines.append(f"- **Attempt {attempt['number']}**: {md(attempt['summary'])} :gray[{outcome}]")
            if resumed and resumed.get("attempts", 0) >= len(run.get("attempts", [])):
                lines.append(in_place)
            if run.get("status") == "abandoned":
                lines.append(f"- **{'Abandoned' if has_candidate(run) else 'Closed'}**: {md(run.get('error', ''))}")
            elif run.get("status") in ("blocked", "interrupted") or index < len(runs) - 1:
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
        still_open = V.open_items(turn)
        if V.long_note(run):
            st.caption(V.long_note(run))
        wording = dict(V.answer_wording(summary, findings, V.option_actions(turn), still_open))
        if findings:
            label("Evidence and findings")
        for number, _, qualification, evidence, basis in findings:
            claim = wording["finding", number]
            st.markdown(f"**{number}.** {md(claim)} :gray[{md(qualification)}]"
                        + (f" :gray[· {basis}]" if basis else "") + "  \n  "
                        + " ".join(f"`{path}`" for path in evidence))
        label("Options")
        options_block(turn, latest, key_prefix="panel-do", wording=wording)
        if still_open:
            label("Still open")
            for item in still_open:
                st.markdown(f"- {md(wording['open item', item['number']])} :gray[· {item['tag']}]")
                if latest and item["button"]:
                    st.button(item["button"], key=f"panel-experiment-{turn['id']}-{item['number']}", type="tertiary",
                              disabled=bool(taken()), on_click=start, args=(item["message"],))
        if verification and verification != "No report-wide check was suggested.":
            label("Suggested verification")
            st.markdown(md(verification))
        st.caption(f"Source revision `{run['base'][:12]}` · "
                   f"{V.plural(len(run.get('inspected_files', [])), 'file')} inspected · No tests ran.")
        if V.guidance_note(run):
            st.caption(md(V.guidance_note(run)))
        if V.follow_up_note(run):
            st.caption(md(V.follow_up_note(run)))
            anchor = run["follow_up"]["anchor"]
            earlier = next((item for item in turns if (item.get("run") or {}).get("id") == anchor), None)
            if earlier:
                st.button("Earlier answer details", key=f"earlier-answer-{turn['id']}", type="tertiary",
                          on_click=open_sheet, args=("task", earlier["id"], "answer"))
        details = V.engine_details(run)
        if details:
            with st.expander("Engine details"):
                st.markdown("  \n".join(md(line) for line in details))

    def panel_head(title, close_key):
        with st.container(key="panel-head"):
            top = st.columns([6, 1], vertical_alignment="top")
            top[0].subheader(title, anchor=False)
            top[1].button("Close", key=close_key, type="tertiary", on_click=open_sheet, args=(None,))

    def copy_all(turn):
        """One click copies the whole run, to paste into another assistant. A running task has no final record yet."""
        if turn["status"].get("live"):
            st.caption("Copy all is offered when this run stops or finishes.")
            return
        copy_frame(run_text(project, turn), "Copy all", short=False)

    def artifact_panel(view):
        if not selected:
            panel_head("Details", "close-sheet")
            st.caption("Nothing to show yet.")
            return
        turn = selected
        latest = turn is view["turns"][-1]
        run = turn.get("run") or {}
        available = [key for key in DETAILS if key in {row[0] for row in rows}
                     or (key == "process" and run and (turn["earlier"] or run.get("kind") != "analysis"))
                     or (key == "previews" and any(p.lower().endswith((".html", ".htm"))
                                                   for p in run.get("files_modified", [])))]
        if S.get("detail") not in available:
            S["detail"] = "changes" if "changes" in available else next(iter(available), None)
        with st.container(horizontal=True, key="drawer-head", vertical_alignment="center"):
            if available:
                tab_row(available, S.get("detail"), set_detail, "tab", DETAILS)
            else:
                st.subheader("Details", anchor=False)
            st.button("Close", key="close-sheet", on_click=open_sheet, args=(None,))
        st.caption(md(turn["title"]))
        if not latest:
            st.button("Show the latest task", key="show-latest", type="tertiary",
                      on_click=open_sheet, args=("task", view["turns"][-1]["id"]))
        if turn["status"]["key"] == "stopped":
            st.markdown(status_line(turn["status"]))
        if not turn["status"].get("live") and not recorded_problem:
            st.button("Change what you recorded" if turn["id"] in recorded else "Record how it went", key="record-here",
                      on_click=open_record, args=(turn["id"],))
        copy_all(turn)  # This task's, which can be an earlier one than the top bar's.
        if run.get("status") in COMPLETED and not turn["status"].get("live"):
            with st.popover("Copy troubleshooting bundle"):
                st.code(bundle(run, turn_directory=turn["directory"], run_directory=turn["run_directory"]), language=None)
        chosen = S.get("detail")
        if not chosen:
            return
        with st.container(key="drawer-body"):
            st.markdown(f"#### {DETAILS[chosen]}")
            if chosen == "answer":
                detail_answer(turn, run, latest and turn["status"]["key"] == "answered")
            elif chosen == "question":
                st.html(f'<div class="rf-question">{escape(turn["status"].get("question", ""))}</div>')
            elif chosen == "plan":
                detail_plan(turn, run)
            elif chosen == "changes":
                detail_changes(turn, run, patch)
            elif chosen == "checks":
                detail_checks(run)
            elif chosen == "review":
                detail_review(run)
            elif chosen == "proof":
                detail_proof(run)
            elif chosen == "previews":
                detail_previews(turn, run)
            elif chosen == "decision":
                detail_decision(turn, run, latest)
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
        label("What tests should check, as you confirmed it")
        st.markdown("\n".join(f"- {md(row['situation'])}: {md(row['expected'])}" + ("" if row.get("in_project") else " (not in the project yet)")
                              for row in notes["behaviors"]) or ":gray[Nothing yet]")
        for earlier in notes["earlier"]:
            with st.expander(f"Notes kept under earlier project settings ({earlier['file']})"):
                for field, items in earlier["notes"].items():
                    if items:
                        st.markdown(f"**{field.replace('_', ' ').capitalize()}**  \n"
                                    + "\n".join(f"- {md(i)}" for i in items))
        st.caption("Read-only. Notes are a small JSON file in the project's run storage.")

    # --------------------------------------------------------------------- the two pages
    def shown_now(jobs=None):
        """What decides which page and controls are drawn. A part of the page that follows a running task compares it,
        and has the whole page drawn again when a click or a task changed any of it."""
        return ([(job["conversation"], job["waiting"], job.get("stopping")) for job in (RUNNER.jobs() if jobs is None else jobs)],
                [S.get(name) for name in ("project", "conversation", "sheet", "sheet_task", "detail", "view", "accepting", "releasing", "recording", "noting",
                                          "attach_open", "flash", "restarting")])

    def follow(body, seconds):
        """Draw body, and again every so many seconds while something runs. Nothing else on the page is touched then: a
        half-typed message, an open menu and the drawer stay as they are."""
        drawn, first = shown_now(working), [True]

        def part():
            if not first and drawn != shown_now():
                st.rerun()
            body(bool(first))
            first.clear()

        (st.fragment(part, run_every=seconds) if seconds else part)()

    def progress_bar(states):
        st.html('<ol class="rf-progress" aria-label="Progress">' + "".join(
            f'<li class="rf-part-{state}"><span class="rf-part-name">{part}</span>'
            f'<span class="rf-part-word">{board.PART_WORDS[state]}</span></li>' for part, state in states) + "</ol>")

    def state_chip(shown):
        kind, words = board.mark(shown)
        return f'<span class="rf-state rf-is-{kind}">{escape(words)}</span>'

    def project_card(item, shown):
        task = shown["task"]
        with st.container(key=f"card-{item['id']}", gap="small"):
            title = task["title"] if task else (shown["job"] or {}).get("message", "")
            st.html(f'<div class="rf-card-head"><span class="rf-folder" aria-hidden="true"></span>'
                    f'<h2>{escape(item["name"])}</h2>{state_chip(shown)}</div>'
                    + (f'<p class="rf-task">{escape(nav_title(title, 110))}</p>' if title else ""))
            states = board.progress(task)
            if states:
                progress_bar(states)
            sums = outcomes.total(shown["tasks"], recorded)
            st.html(f'<p class="rf-line">{escape(shown["line"])}</p>'
                    + (f'<p class="rf-next"><strong>Next:</strong> {escape(shown["next"])}</p>' if shown["next"] else "")
                    + (f'<p class="rf-tally">{sums["accepted"]} of {V.plural(sums["tried"], "change")} accepted</p>' if sums["tried"] else "")
                    + (f'<p class="rf-more">{shown["more"]} more {"waits" if shown["more"] == 1 else "wait"} for you in this '
                       'project.</p>' if shown["more"] else ""))
            with st.container(horizontal=True, key=f"card-row-{item['id']}", gap="small", vertical_alignment="center"):
                ready_now = shown["state"] == "ready"
                behind = next((row["turn"] for row in shown["waiting"] if task and row["turn"] == task["id"] and row["earlier"]), None)
                st.button("Open to review" if ready_now else "Open", key=f"open-{item['id']}",
                          type="primary" if ready_now else "secondary", on_click=open_waiting if shown["conversation"] else select_project,
                          args=(item["id"], shown["conversation"], behind) if shown["conversation"] else (item["id"],))
                done = finished_task(shown)
                if done:
                    with st.container(key=f"copy-card-{item['id']}", gap=None):
                        copy_frame(run_text(item, done), "Copy all")
                else:
                    st.button("Copy all", key=f"copy-card-off-{item['id']}", disabled=True,
                              help="Copying is offered when this task stops or finishes." if shown["job"] else "Nothing to copy yet.")

    def verdict(turn):
        """What the person said about a finished task, for its line."""
        if recorded_problem:
            return ""
        result = recorded.get(turn, {}).get("result")
        return md(outcomes.RESULTS[result] + ", you said.") if result else "You have not said whether it was right."

    def results_facts(shown):
        """The four figures under the headline: what was finished, whether it was right, and what it cost the person."""
        apps, own = ([task for item, found in zip(projects, shown) if board.own_source(item) == mine for task in found["tasks"]]
                     for mine in (False, True))
        everything = outcomes.total(apps, recorded, own)
        if not apps:
            if own:
                st.html(f'<p class="rf-line">So far only work on RockFlow itself: {escape(V.plural(len(own), "task"))}.</p>')
            return
        saved, basis = board.net_words(everything)
        facts = (("Changes accepted", board.accepted_words(everything), f"{everything['open']} still open" if everything["open"] else ""),
                 ("Right, by your word", board.right_words(everything), "of what was finished" if everything["judged"] else ""),
                 ("Your own time", board.minutes(everything["active"]), f"on {everything['timed']} of {V.plural(everything['tasks'], 'task')}"
                  if everything["timed"] else "Record it on a project's page."),
                 ("Net time", saved, basis))
        with st.container(key="facts", gap="small"):
            st.html('<dl class="rf-facts">' + "".join(
                f"<div><dt>{name}</dt><dd>{escape(value)}</dd>" + (f'<dd class="rf-basis">{escape(note)}</dd>' if note else "") + "</div>"
                for name, value, note in facts) + "</dl>")
            if recorded_problem:
                st.error(md(recorded_problem))

    def use_words(project_id):
        note = in_use.get(project_id)
        return f"{note['used']} (your note, {when(note['time'])})" if note else board.UNKNOWN

    def came_of(project_id, name, tasks):
        """One project's results: a mark for each change, the two things that count, and the rest behind a tap."""
        sums = outcomes.total(tasks, recorded)
        # Oldest first. Only what the person accepted is filled in: passed checks are not a finished change.
        marks = [task["outcome"] for task in sorted(tasks, key=lambda task: task["turn"]) if task["change"]][-24:]
        right = (f"{board.right_words(sums)} right, by your word" if sums["judged"] else
                 f"{V.plural(sums['done'], 'finished task')} not marked right or wrong yet" if sums["done"] else "")
        problems = f'<p class="rf-trouble">{escape(board.problems_words(sums))}</p>' if any(
            sums[name] for name in ("wrong", "regression", "false_check")) else ""
        count = f"{sums['accepted']} of {V.plural(sums['tried'], 'change')} accepted" if sums["tried"] else "No changes, only questions"
        bars = "".join(f'<i class="rf-mark-{mark}"></i>' for mark in marks)
        rest = [("Questions answered", f"{sums['answered']} of {sums['asked']}" if sums["asked"] else "None asked")] + [
            (label, board.partly(words, known, sums["tasks"])) for label, words, known in (
                ("Your own time", board.minutes(sums["active"]), sums["timed"]),
                ("RockFlow worked", board.spent(sums["seconds"]), sums["known"]["seconds"]),
                ("Model calls", board.number(sums["calls"]), sums["known"]["calls"]),
                ("Stopped for you", board.UNKNOWN if sums["stops"] is None else V.plural(sums["stops"], "time"), sums["known"]["stops"]))]
        return (f'<section><h3>{escape(name)}</h3>'
                + (f'<div class="rf-marks" aria-hidden="true">{bars}</div>' if marks else "")
                + f'<p class="rf-count">{count}</p>'
                + (f"<p>{escape(right)}</p>" if right else "") + problems
                + f"<p>In use: {escape(use_words(project_id))}</p>"
                + '<details><summary>Time and cost</summary><dl class="rf-cost">'
                + "".join(f"<div><dt>{label}</dt><dd>{escape(words)}</dd></div>" for label, words in rest) + "</dl></details></section>")

    def results_panel(shown):
        """What was done with RockFlow and what it took, project by project, from its records and the person's own."""
        groups = [[(item, found) for item, found in zip(projects, shown) if found["tasks"] and board.own_source(item) == mine]
                  for mine in (False, True)]
        if not any(groups):
            return
        everything = outcomes.total([task for _, found in groups[0] for task in found["tasks"]], recorded)
        with st.container(key="results", gap="small"):
            for title, group in zip(("What came of it, by project", "Work on RockFlow itself"), groups):
                if group:
                    st.html(f'<h2>{title}</h2><div class="rf-came">' + "".join(
                        came_of(item["id"], item["name"], found["tasks"]) for item, found in group) + "</div>")
            left = sum(found["older"] for found in shown), sum(found["unread"] for found in shown)
            chosen = {name: count for name, count in everything["prefer"].items() if count}
            st.caption((("Next time you would choose: " + ", ".join(f"{outcomes.PREFER[name].lower() if name != 'rockflow' else 'RockFlow'} {count}"
                                                                      for name, count in chosen.items()) + ". ") if chosen else "")
                       + "From RockFlow's own records. A revised request counts as a new try."
                       + (f" {V.plural(left[0], 'older chat')} not counted." if left[0] else "")
                       + (f" {V.plural(left[1], 'chat')} could not be read." if left[1] else ""))

    def cost_panel(view):
        """What the shown task took, and what the person recorded about it."""
        turn = view["turns"][-1] if view and view["turns"] else None
        if not turn:
            return
        spent, mine = outcomes.cost(turn), recorded.get(turn["id"], {})
        rows = [("RockFlow worked", board.spent(spent["seconds"])), ("Model calls", board.number(spent["calls"])),
                ("Tokens", outcomes.tokens_shown(spent)),
                ("Stopped for you", board.UNKNOWN if spent["stops"] is None else V.plural(spent["stops"], "time")),
                ("Your own time", board.minutes(mine.get("active"))),
                ("Your word on it", outcomes.RESULTS.get(mine.get("result"), board.UNKNOWN))]
        with st.container(key="cost-panel", gap="small"):
            st.html("<h2>What it took</h2>" + '<dl class="rf-cost">' + "".join(
                f"<div><dt>{name}</dt><dd>{escape(value)}</dd></div>" for name, value in rows) + "</dl>")
            if recorded_problem:
                st.error(md(recorded_problem))
            elif not view["live"]:
                st.button("Change what you recorded" if mine else "Record how it went", key="record-open", width="stretch",
                          on_click=open_record, args=(turn["id"],))

    def use_panel():
        """Whether the project is in use: only what the person wrote, never worked out from what RockFlow did."""
        with st.container(key="use-panel", gap="small"):
            st.html(f'<h2>In use</h2><p class="rf-line">{escape(use_words(project["id"]))}</p>')
            if not recorded_problem:
                st.button("Change this note" if project["id"] in in_use else "Say who uses it", key="note-open", width="stretch",
                          on_click=open_note, args=(project["id"],))

    @st.dialog("Is it in use?", on_dismiss=close_accept)
    def note_dialog():
        st.caption("RockFlow never works this out by itself. Empty means “not recorded”.")
        with st.form("note-form", border=False):
            words = st.text_input(f"Who uses {project['name']} now?", in_use.get(project["id"], {}).get("used", ""), max_chars=outcomes.LINE,
                                  key=f"note-{project['id']}")
            if st.form_submit_button("Save", key="note-save", type="primary"):
                try:
                    outcomes.record_use(ws.home, project["id"], words)
                except (Stop, OSError) as exc:
                    st.error(md("\n".join(exc.problems) if isinstance(exc, outcomes.Invalid) else str(exc)))
                else:
                    close_accept()
                    flash("Recorded.")
                    st.rerun()

    @st.dialog("How did it go?", on_dismiss=close_accept)
    def record_dialog(turn):
        mine = recorded.get(turn["id"], {})
        st.markdown(f"**{md(nav_title(turn['title'], 160))}**")
        st.caption("Leave out what you do not know. It then stays “not recorded”, and no time is claimed as saved.")
        with st.form("record-form", border=False):
            result = st.radio("Was the result right?", list(outcomes.RESULTS), format_func=outcomes.RESULTS.get, key=f"rec-result-{turn['id']}",
                              index=list(outcomes.RESULTS).index(mine["result"]) if "result" in mine else None)
            active = st.number_input("Your minutes on it: writing, reviewing, sorting out problems", 0, outcomes.LONGEST, mine.get("active"),
                                     step=1, key=f"rec-active-{turn['id']}", placeholder="Not recorded")
            upkeep = st.number_input("Minutes on RockFlow itself, on top: setting up, updating, repairing (0 if none)", 0, outcomes.LONGEST, mine.get("upkeep"),
                                     step=1, key=f"rec-upkeep-{turn['id']}", placeholder="Not recorded")
            usual = st.number_input("Minutes the same task takes your usual way", 0, outcomes.LONGEST, mine.get("usual"),
                                    step=1, key=f"rec-usual-{turn['id']}", placeholder="Not recorded")
            source = st.radio("How do you know that time?", list(outcomes.SOURCES), format_func=outcomes.SOURCES.get, horizontal=True,
                              index=list(outcomes.SOURCES).index(mine["usual_from"]) if "usual_from" in mine else None, key=f"rec-source-{turn['id']}")
            prefer = st.radio("Which would you choose for the next task like this?", list(outcomes.PREFER), format_func=outcomes.PREFER.get,
                              horizontal=True, index=list(outcomes.PREFER).index(mine["prefer"]) if "prefer" in mine else None, key=f"rec-prefer-{turn['id']}")
            solved = st.text_input("What problem did this solve? (optional)", mine.get("solved", ""), max_chars=outcomes.LINE,
                                   key=f"rec-solved-{turn['id']}")
            if st.form_submit_button("Save", key="record-save", type="primary"):
                try:
                    outcomes.record(ws.home, turn["id"], {name: value for name, value in dict(
                        result=result, active=active, upkeep=upkeep, usual=usual, usual_from=source, prefer=prefer, solved=solved or None).items() if value is not None})
                except (Stop, OSError) as exc:
                    st.error(md("\n".join(exc.problems) if isinstance(exc, outcomes.Invalid) else str(exc)))
                else:
                    close_accept()
                    flash("Recorded.")
                    st.rerun()

    def board_page():
        def body(first):
            jobs = working if first else RUNNER.jobs()
            shown = cards if first else [reader.project(ws, item, jobs, RUNNER.errors) for item in projects]
            st.html(f'<h1 class="rf-headline">{escape(board.headline(shown))}</h1>')
            results_facts(shown)
            with st.container(key="cards"):
                for item, found in zip(projects, shown):
                    project_card(item, found)
            results_panel(shown)
            accepted = board.finished(shown)
            if accepted:
                with st.container(key="finished", gap="small"):
                    st.html("<h2>Finished earlier</h2>")
                    for row in accepted:
                        st.button(f"**{md(nav_title(row['title'], 90))}**  \n{md(row['name'])}, accepted {when(row['time'])}. {verdict(row['turn'])}"
                                  + (f"  \nSolved: {md(solved)}" if (solved := recorded.get(row["turn"], {}).get("solved")) else ""),
                                  key=f"finished-{row['turn']}", type="tertiary", width="stretch",
                                  icon=":material/check_circle:", on_click=open_task, args=(row["project"], row["conversation"]))

        with st.container(key="board"):
            follow(body, 2 if working else 10)

    def code_excerpt(diff):
        text, more = board.excerpt(diff)
        if text:
            files = V.diff_files(diff)
            st.html(f'<p class="rf-files">{escape(V.plural(len(files), "file"))} changed: '
                    f'{escape(", ".join(row[0] for row in files[:3]) + (" and more" if len(files) > 3 else ""))}</p>')
            st.code(text, language="diff")
            if more:
                st.caption(f"{V.plural(more, 'more line')} in the whole change.")

    def exact_patch(turn):
        """The candidate's exact patch, read again only when the candidate is another one."""
        record = turn.get("run") or {}
        if not record.get("id"):
            return None
        stamp = (record["id"], record.get("status"), record.get("checkpoint"), record.get("candidate_tree"), record.get("commit"))
        if S.get("panel_patch", (None,))[0] != stamp:
            S["panel_patch"] = (stamp, ws.candidate_patch(project["id"], record["id"]))
        return S["panel_patch"][1]

    def at_work(line):
        """The ring that turns while RockFlow works, and the step beside it. The ring stays as it is while the step changes."""
        with st.container(key="mark-working-now", gap=None):
            st.html(f'<p class="rf-now">{escape(line)}</p>')

    def task_panel(view, shown):
        """The large panel: the chat's latest task, how far it is, and what can be done with it now."""
        turn = view["turns"][-1] if view and view["turns"] else None
        with st.container(key="task-panel", gap="small"):
            if trashed:
                st.info("This chat is in the trash. You can read it. Restore it to go on with it.")
                st.button("Restore", key="restore-open", type="primary", on_click=restore_chat, args=(ws, S["conversation"]))
            own_queue()
            if not turn:
                if view and view.get("error"):
                    st.error(md(view["error"]))
                job = (view or {}).get("job")
                st.html(f"<h2>{escape(nav_title(job['message'] or 'Review', 160))}</h2>" if job else
                        "<h2>This project cannot start</h2>" if project["error"] else "<h2>What would you like to do?</h2>")
                st.empty()  # The place of the header below. Without it the first record would move the ring, and start it anew.
                if view and view["live"]:
                    at_work(shown["line"])
                elif job:
                    st.html(f'<p class="rf-line">{escape(shown["line"])}</p>')
                else:
                    st.markdown("You can work here again once that is put right." if project["error"] else
                                "Ask a question about this project, or describe a change. Write it in the message box above.")
                return
            record, status = turn.get("run") or {}, view["header_status"]
            st.html(f"<h2>{escape(nav_title(turn['title'], 160))}</h2>")
            head = st.empty()  # Always there, so that the ring below keeps its place when the header comes.
            if status["live"] or not view["live"]:  # Otherwise it is still the state of the message before.
                with head.container():
                    header(view)
            job = view["job"]
            if view["live"]:
                at_work(board.at_work(dict(turn, status=status), 900))
                st.html(f'<p class="rf-time">Time so far: {escape(board.elapsed(job["started"]))}</p>')
            elif turn["run_directory"]:
                spent = time_spent(turn["run_directory"], record.get("base"))
                if spent:
                    st.html(f'<p class="rf-time">{escape(spent)}</p>')
            states = board.progress(dict(turn, status=status))
            if states:
                progress_bar(states)
            stopping = bool(job and job.get("stopping"))
            asks = status["key"] == "needs_answer" and not (view["live"] or trashed)
            if not view["live"] and (not asks or status.get("approval")):  # A question is shown whole below instead.
                st.html(f'<p class="rf-line">'
                        f'{escape(board.explanation(dict(turn, status=status), project["base"] or "", 900))}</p>')
            if asks:
                decision(turn, status)
            elif status["key"] in ("stopped", "review_blocked") and not (view["live"] or trashed):
                going_on(turn, status)
            if (record.get("acceptance") or {}).get("status") == "accepted" and not (record.get("undo") or view["live"] or trashed):
                st.button("Undo this change", key=f"undo-open-{turn['id']}", icon=":material/undo:", disabled=bool(taken()),
                          on_click=open_undo, args=(record["id"],))
            if not (view["live"] or trashed or project["error"]):
                said = [status.get("detail") or ""]
                if status.get("approval") and record.get("test_review_tree"):
                    _, lines, assembled = V.approval_notes(record)
                    said += [] if assembled else lines  # With a case to show, the setup is no next step.
                setup_button(st, ws, project, " ".join(said))
            patch = exact_patch(turn) if states else None
            if patch and patch["diff"] and not (asks and status.get("approval")):  # The approval shows it whole.
                code_excerpt(patch["diff"])
            with st.container(horizontal=True, key="panel-actions", gap="small"):
                if status["key"] == "ready" and record.get("status") == "ready":
                    if status.get("blocked"):
                        st.button("Why it cannot be accepted", key="panel-blocked", on_click=open_sheet,
                                  args=("task", turn["id"], "decision"))
                    else:
                        st.button("Review and accept", key="panel-accept", type="primary", disabled=bool(taken()),
                                  on_click=open_accept, args=(record["id"],))
                if patch and patch["diff"]:
                    st.button("See all changes", key="panel-changes", on_click=open_sheet, args=("task", turn["id"], "changes"))
                st.button("Details", key="toggle-details", on_click=toggle_details, args=(turn["id"],))
                if view["live"]:
                    st.button("Stopping…" if stopping else "Stop", key="panel-stop", icon=":material/stop_circle:",
                              disabled=stopping or not any(job["conversation"] == view["conversation"]["id"] for job in working),
                              on_click=RUNNER.stop, args=(
                                  view["conversation"]["id"], next((job["id"] for job in working if job["conversation"]
                                                                    == view["conversation"]["id"]), None)),
                              help="Interrupts this task only. What it has done is kept, and Continue takes it up again.")
                if not trashed:
                    trash_button("panel-trash", view["conversation"])
            if stopping:
                st.caption("The step under way ends first. A model reply that is on its way can take a few minutes.")

    MARKS = {"pass": "✓", "warn": "!", "fail": "✕", "todo": "", "none": "–"}

    def also_waiting(view, shown):
        """What else in this project waits for the person: in another chat, or before the last question of this one."""
        now = view["turns"][-1]["id"] if view and view["turns"] else None
        rows = [item for item in shown["waiting"] if item["turn"] != now]
        if not rows:
            return
        with st.container(key="waiting-panel", gap="small"):
            st.html("<h2>Also waiting for you</h2>")
            for item in rows:
                tone = "green" if item["state"] == "ready" else "orange"
                with st.container(horizontal=True, key=f"wait-row-{item['turn']}", vertical_alignment="center", gap="small"):
                    st.button(f"**{md(nav_title(item['title'], 90))}**  \n:{tone}[{board.STATES[item['state']][0]}]",
                              key=f"waiting-{item['turn']}", width="stretch", on_click=open_waiting,
                              args=(project["id"], item["conversation"], item["turn"] if item["earlier"] else None))
                    if item["conversation"] != S.get("conversation"):  # The open chat has its own button.
                        for entry in (c for c in conversations if c["id"] == item["conversation"]):
                            trash_button(f"trash-waiting-{item['turn']}", entry)

    def checks_panel(view):
        turn = view["turns"][-1] if view and view["turns"] else None
        checks = board.check_rows(turn)
        with st.container(key="checks-panel", gap="small"):
            st.html('<div class="rf-panel-head"><h2>Checks</h2>'
                    + (f"<span>{board.checks_done(checks)}</span>" if checks else "") + "</div>")
            if not checks:
                st.html('<p class="rf-line">' + (
                    "This task changes no code, so no checks run." if turn and (turn.get("run") or {}).get("kind") == "analysis" else
                    "Nothing was changed, so no checks were needed." if turn and turn["status"]["key"] == "no_change" else
                    "They appear here once RockFlow works on a change.") + "</p>")
                return
            st.html('<ul class="rf-checks">' + "".join(
                f'<li class="rf-check-{row["state"]}"><span class="rf-mark" aria-hidden="true">{MARKS[row["state"]]}</span>'
                f'<div><strong>{escape(row["name"])}</strong>'
                f'<span class="rf-sr">{board.CHECK_WORDS[row["state"]]}.</span> <span>{escape(row["text"])}</span></div></li>'
                for row in checks) + "</ul>")
            if V.last_with(turn.get("run"), "checks"):
                st.button("See the test results", key="panel-checks", type="tertiary", on_click=open_sheet,
                          args=("task", turn["id"], "checks"))

    def other_projects(shown):
        others = [(item, found) for item, found in zip(projects, shown) if item["id"] != project["id"]]
        if not others:
            return
        with st.container(key="others-panel", gap="small"):
            st.html("<h2>Other projects</h2>")
            for item, found in others:
                with marked(found, "side"):
                    st.button(f"**{md(item['name'])}**  \n:gray[{board.mark(found)[1]}]", key=f"other-project-{item['id']}",
                              width="stretch", on_click=open_task if found["conversation"] else select_project,
                              args=(item["id"], found["conversation"]) if found["conversation"] else (item["id"],))

    def project_page():
        def body(first):
            jobs = working if first else RUNNER.jobs()
            shown = cards if first else [reader.project(ws, item, jobs, RUNNER.errors) for item in projects]
            mine = next(found for found in shown if found["id"] == project["id"])
            view = current if first else ws.view(conversation_id) if conversation_id else None
            if view and view["turns"]:
                view["header_status"] = latest_status(view, eligibility if first and selected is view["turns"][-1] else None)
            with st.container(horizontal=True, key="project-head", vertical_alignment="center", gap="small"):
                with st.container(key="copy-top", gap=None):
                    copy_top(view["turns"] if view else ())  # Read again on each refresh: never an earlier task's text.
                st.html(f'<div class="rf-project"><h1>{escape(project["name"])}</h1>{state_chip(mine)}</div>')
            raw = project["error"] or mine.get("raw")
            if raw:
                st.error(f"{md(mine['line'])}  \n**Next:** {md(mine['next'])}")
                with st.container(key="problem-details"), st.expander("Details"):
                    st.code(raw, language=None, wrap_lines=True)
            with st.container(key="project-grid"):
                with st.container(key="project-main"):
                    task_panel(view, mine)
                    if not (project["error"] or mine.get("raw")):
                        unfinished_setup(st, ws, project)
                    also_waiting(view, mine)
                    if view and view["turns"]:
                        with st.container(key="conversation"):
                            st.html("<h2>Conversation</h2>")
                            thread(view)
                with st.container(key="project-side"):
                    checks_panel(view)
                    cost_panel(view)
                    if not project["error"]:
                        use_panel()
                    other_projects(shown)

        with st.container(key="project-page"):
            models = ws.models()
            if models["error"]:
                st.warning("The model list could not be read, so only Automatic is offered. " + md(models["error"]))
            follow(body, (1.5 if any(job["project"] == project["id"] for job in working) else 3) if working else None)

    # --------------------------------------------------------------------- layout
    conversation_id = S.get("conversation") if project else None
    current = ws.view(conversation_id) if conversation_id else None
    S["_latest_turn"] = current["turns"][-1]["id"] if current and current["turns"] else None
    sheet = S.get("sheet") if S.get("sheet") in ("task", "notes", "reviews") else None
    if not project and sheet != "reviews":
        sheet = None
    turns = current["turns"] if current else []
    selected = next((t for t in turns if sheet == "task" and t["id"] == S.get("sheet_task")),
                    turns[-1] if turns else None)
    run = (selected or {}).get("run") or {}
    # Changes and its download read the exact candidate from Git. The approval screens keep their recorded diff.
    patch = ws.candidate_patch(project["id"], run["id"]) if run.get("id") and not selected["status"]["live"] else None
    diff = (patch or {}).get("diff", "")
    eligibility = ws.acceptance(project["id"], run["id"]) if run.get("status") == "ready" else None
    if (eligibility or {}).get("manual_preview"):
        # Older runs can lack the checklist. Use the engine's current assessment without rewriting history.
        selected["run"] = dict(run, manual_preview=eligibility["manual_preview"])
    rows = V.summary_rows(selected, diff, eligibility, patch) if selected else []
    tools = top_bar()
    if S.get("flash"):
        st.toast(S.pop("flash"))
    if S.get("restarting") is not None:
        reopen_after_restart(S["restarting"])
    composer(current, tools)
    if project:
        project_page()
    else:
        board_page()
    if sheet or S.get("view") == "settings":
        with st.container(key="drawer"):
            if S.get("view") == "settings":
                settings_page.render(ws, projects, target or projects[0], close_settings)
            elif sheet == "notes":
                notes_panel()
            elif sheet == "reviews":
                reviews_panel()
            else:
                artifact_panel(current)

    page_scripts()

    # The confirmation dialog stays open across reruns until it is accepted or dismissed.
    if not project:
        pass
    elif S.get("accepting"):
        accept_dialog(project["id"], S["accepting"])
    elif S.get("undoing"):
        undo_dialog(project["id"], S["undoing"])
    elif S.get("noting") and project and S["noting"] == project["id"]:
        note_dialog()
    elif S.get("recording"):
        found = next((turn for turn in turns if turn["id"] == S["recording"] and not turn["status"]["live"]), None)
        if found:
            record_dialog(found)
        else:
            close_accept()
    elif S.get("releasing"):
        release_dialog(project["id"], S["releasing"])


if __name__ == "__main__":  # `streamlit run` and the module launcher run this file as __main__.
    main()
