"""The Settings page: Projects, Models, Appearance and Maintenance. Opened from the gear in the top bar.

Everything is read and written through rockflow.configure, which validates, backs up and writes
atomically, and refuses project and model writes while a task runs. This page only collects input,
shows previews and problems, and confirms what changed. Imported by app.py; needs Streamlit.
"""
from pathlib import Path
import sys

import streamlit as st

from rockflow import configure as C, maintenance, release
from rockflow.check_setup import RESULTS, check_time
from rockflow.core import Stop
from rockflow.dashboard import theme
from rockflow.dashboard.view import md, plural
from rockflow.git import GitRepo
from rockflow.workspace import AUTOMATIC, RUNNER

S = st.session_state
SECTIONS = {"projects": "Projects", "models": "Models", "appearance": "Appearance", "maintenance": "Maintenance"}
CHECK_CHOICES = {"detect": "Detect them from the repository", "reuse": "Reuse another project's checks",
                 "manual": "Enter a test command"}
EDIT_CHECK_CHOICES = {"keep": "Keep the current checks", **CHECK_CHOICES}
OWN_MODELS = "Each project's own models"


# ----------------------------------------------------------------------------- small helpers
def code(value):
    """A value shown as code, literally. Markdown escapes do not apply inside a code span, so none are added."""
    text = str(value)
    return md(text) if "`" in text or "\n" in text else f"`{text}`"


def notice(message, kind="success"):
    S["settings_notice"] = (kind, message)


def problems_box(problems):
    if problems:
        st.error(f"{plural(len(problems), 'problem')} to fix before this can be saved:\n\n"
                 + "\n".join(f"- {md(p)}" for p in problems))


def attempt(action, *args, done=None):
    """Run a settings write. A refused or failed write keeps every value and says why."""
    try:
        message = action(*args)
    except C.Invalid as exc:
        S["settings_problems"] = exc.problems
        return False
    except (Stop, OSError, ValueError) as exc:
        S["settings_problems"] = [str(exc)]
        return False
    S["settings_problems"] = []
    notice(message)
    if done:
        done()
    return True


def section_row(current):
    with st.container(horizontal=True, key="settings-sections"):
        for key, name in SECTIONS.items():
            st.button(name, key=f"settings-tab-{key}", type="primary" if key == current else "secondary",
                      on_click=choose_section, args=(key,))


def choose_section(key):
    S["settings_section"] = key
    S["settings_problems"] = []
    S.pop("settings_notice", None)


def short_command(argv):
    first = Path(argv[0]).name if Path(str(argv[0])).is_absolute() else argv[0]
    return " ".join([first, *argv[1:]])


def checks_line(project):
    try:
        checks = C.load(project["config"]).get("checks", [])
    except (OSError, ValueError):
        return "unreadable"
    return "; ".join(f"{code(c['name'])} {md(short_command(c['argv']))}" for c in checks) or "none"


# ----------------------------------------------------------------------------- appearance
def appearance_section(ws):
    current = C.appearance(ws.home)
    if current["error"]:
        st.warning(md(current["error"]))

    def choose(preset=None, accent=None, text=current.get("text")):
        try:
            C.save_appearance(ws.home, preset or current["preset"], accent or current["accent"], text)
        except (Stop, OSError) as exc:
            notice(str(exc), "error")

    # A color of one's own applies as soon as it is picked. It shows the current color, so picking starts from there.
    shown = theme.palette(current["preset"], current["accent"], current.get("text"))

    def pick(kind, color, name):
        st.color_picker(name, color, key=f"own-{kind}-{color}", on_change=lambda: choose(**{kind: S[f"own-{kind}-{color}"]}))

    for dark, title in ((False, "Light themes"), (True, "Dark themes")):
        st.markdown(f"#### {title}")
        with st.container(horizontal=True, key="presets-dark" if dark else "presets-light"):
            for key, preset in theme.PRESETS.items():
                if preset["dark"] == dark:
                    st.button(preset["label"], key=f"preset-{key}", on_click=choose, kwargs={"preset": key},
                              type="primary" if key == current["preset"] else "secondary")
    st.markdown("#### Accent")
    with st.container(horizontal=True, key="accents"):
        for key, accent in theme.ACCENTS.items():
            st.button(accent["label"], key=f"accent-{key}", on_click=choose, kwargs={"accent": key},
                      type="primary" if key == current["accent"] else "secondary")
    st.markdown("#### Your own colors")
    with st.container(horizontal=True, key="own-colors"):
        pick("preset", shown["paper"], "Background")
        pick("accent", shown["accent"], "Accent")
        pick("text", shown["ink"], "Text")
        if current.get("text"):
            st.button("Theme's own text color", key="text-theme", on_click=choose, kwargs={"text": None})
    st.caption("A color that would make text hard to read is made a little lighter or darker.")
    st.caption(f"Changes apply right away and are kept in {C.APPEARANCE} in the dashboard home. Streamlit's own "
               "configuration is not changed.", help=md(ws.home / C.APPEARANCE))


# ----------------------------------------------------------------------------- projects
def start_add(ws):
    connections = C.connections(ws)
    S.update(project_form="add", project_preview=None, settings_problems=[], pf_repo="", pf_name="", pf_base="",
             pf_read="", pf_write="", pf_checks="detect", pf_command="", pf_python="", pf_connection_file="", pf_limit="", checks_tried=None,
             pf_connection=connections[0][0])
    S.pop("settings_notice", None)
    projects = [p for p in ws.projects() if not p["error"]]
    S["pf_reuse"] = projects[0]["id"] if projects else None


def start_edit(ws, project_id):
    S.update(project_form=f"edit:{project_id}", project_preview=None, settings_problems=[], pf_reuse=None, checks_tried=None,
             **{f"pf_{key}": value for key, value in C.edit_form(ws, project_id).items() if key != "reuse"})
    S.pop("settings_notice", None)


def close_project_form():
    S.update(project_form=None, project_preview=None, settings_problems=[], checks_tried=None)


def back_to_editing():
    S.update(project_preview=None, settings_problems=[], checks_tried=None)


LIMIT_HELP = ("The longest one run of the check may take, from 1 to 1800 seconds. A run past it is stopped and reported "
              "as timed out, never as passed. Empty means 120.")


def try_checks(ws, keys, project_id=None):
    try:
        S["checks_tried"] = C.try_checks(ws, project_values(keys), project_id)
    except (Stop, OSError, ValueError) as exc:
        S["checks_tried"] = {"error": str(exc)}


def tried_checks(ws, keys, busy, project_id=None):
    """Run the checks of the previewed form once, and show what each run showed. Nothing is saved by it."""
    tried = S.get("checks_tried")
    if tried and tried.get("error"):
        st.warning(md(tried["error"]))
    elif tried:
        for row in tried["checks"]:
            count = "" if row["tests_run"] is None else f", {plural(row['tests_run'], 'test')}" + (
                f", {row['tests_skipped']} skipped" if row["tests_skipped"] else "")
            taken = f" in {check_time(row)}" if check_time(row) else ""
            (st.success if row["verified"] else st.warning)(
                f"**{md(row['name'])}** {RESULTS[row['result']]}{count}{taken}" + ("" if row["verified"] or not row["error"]
                                                                                 else "  \n" + md(row["error"])))
            if not row["verified"] and row["output"]:
                with st.expander(f"Output of {md(row['name'])}"):
                    st.code(row["output"][-4000:], language=None)
        st.caption(md(tried["coverage"]["statement"]))
    st.button("Run the checks once", key="checks-try", disabled=busy, on_click=try_checks, args=(ws, keys, project_id),
              help="Runs them on the base branch as it is, in a temporary copy. Nothing is saved, the project is not "
                   "changed and no model is called.")


def project_values(keys):
    return {key: S.get(f"pf_{key}") for key in keys}


ADD_KEYS = ("repo", "name", "base", "read", "write", "checks", "reuse", "command", "python", "connection",
            "connection_file", "limit")
EDIT_KEYS = ("name", "base", "checks", "reuse", "command", "python", "limit")


def branches(path):
    try:
        repo = GitRepo(Path(path).expanduser().resolve())
        names = repo.output("for-each-ref", "--format=%(refname:short)", "refs/heads/").splitlines()
        current = repo.output("symbolic-ref", "--short", "-q", "HEAD", ok=(0, 1))
    except (Stop, OSError):
        return [], ""
    return names[:12], current


def preview_rows(rows):
    st.markdown("  \n".join(f"**{md(name)}** {md(value)}" for name, value in rows))


def add_form(ws, projects, busy):
    previewing = S.get("project_preview") is not None
    with st.container(border=True, key="project-form"):
        st.markdown("#### Add a project")
        st.text_input("Repository location", key="pf_repo", disabled=previewing,
                      placeholder="/path/to/an/existing/checkout", help="The top folder of an existing Git checkout.")
        st.text_input("Project name", key="pf_name", disabled=previewing, max_chars=80)
        names, checked_out = branches(S["pf_repo"]) if (S.get("pf_repo") or "").strip() else ([], "")
        st.text_input("Base branch", key="pf_base", disabled=previewing, placeholder=checked_out or "the checked-out branch",
                      help="The branch RockFlow builds on and that acceptance fast-forwards. Empty means the "
                           "checked-out branch.")
        if names:
            st.caption("Branches: " + ", ".join(md(n) for n in names))
        scope = st.columns(2)
        scope[0].text_input("Read scope", key="pf_read", disabled=previewing, placeholder="* (every file)",
                            help="File patterns RockFlow may read, separated by commas.")
        scope[1].text_input("Write scope", key="pf_write", disabled=previewing, placeholder="* (every file)",
                            help="File patterns RockFlow may change on its own task branches, separated by commas.")
        others = [p for p in projects if not p["error"]]
        st.selectbox("Regression checks", list(CHECK_CHOICES), key="pf_checks", disabled=previewing,
                     format_func=CHECK_CHOICES.get)
        if S.get("pf_checks") == "reuse":
            st.selectbox("Reuse the checks of", [p["id"] for p in others], key="pf_reuse", disabled=previewing,
                         format_func=lambda key: next(p["name"] for p in others if p["id"] == key))
        if S.get("pf_checks") == "manual":
            st.text_input("Test command", key="pf_command", disabled=previewing, placeholder="{python} -m pytest -q",
                          help="Runs from the top of the repository. {python} stands for the interpreter below.")
        if S.get("pf_checks") in ("detect", "manual"):
            st.text_input("Python for the checks (optional)", key="pf_python", disabled=previewing,
                          placeholder=f"{sys.executable} (RockFlow's own)")
            st.text_input("Time limit for the checks (seconds)", key="pf_limit", disabled=previewing, placeholder="120",
                          help=LIMIT_HELP)
        options = dict(C.connections(ws))
        if S.get("pf_connection") not in options:
            S["pf_connection"] = next(iter(options))
        st.selectbox("Model connection", list(options), key="pf_connection", disabled=previewing,
                     format_func=options.get)
        if S.get("pf_connection") == "file":
            st.text_input("Model connection file", key="pf_connection_file", disabled=previewing,
                          help="A trusted JSON file with adapter and model_options, as rockflow register "
                               "--model-config uses.")
        problems_box(S.get("settings_problems"))
        preview = S.get("project_preview")
        if preview:
            st.markdown("**This is exactly what will be saved**")
            preview_rows(preview["preview"])
            st.caption(md(preview["note"]))
            tried_checks(ws, ADD_KEYS, busy)
        with st.container(horizontal=True):
            if preview:
                st.button("Register project", key="project-register", type="primary", disabled=busy,
                          on_click=lambda: attempt(C.register_project, ws, project_values(ADD_KEYS),
                                                   done=close_project_form))
                st.button("Back to editing", key="project-back", on_click=back_to_editing)
            else:
                st.button("Check and preview", key="project-check", type="primary",
                          on_click=lambda: preview_add(ws))
            st.button("Cancel", key="project-cancel", type="tertiary", on_click=close_project_form)


def preview_add(ws):
    try:
        checked = C.check_project(ws, project_values(ADD_KEYS))
    except (Stop, OSError, ValueError) as exc:
        checked = {"problems": [str(exc)]}
    S["settings_problems"] = checked["problems"]
    S["project_preview"] = None if checked["problems"] else checked


def preview_edit(ws, project_id):
    try:
        checked = C.check_edit(ws, project_id, project_values(EDIT_KEYS))
    except (Stop, OSError, ValueError) as exc:
        checked = {"problems": [str(exc)]}
    S["settings_problems"] = checked["problems"]
    S["project_preview"] = None if checked["problems"] else checked


def edit_form(ws, project, projects, busy):
    previewing = S.get("project_preview") is not None
    with st.container(border=True, key="project-form"):
        st.markdown(f"#### Edit {md(project['name'])}")
        st.markdown(f"Repository {code(project['repo'] or project['config'])}")
        st.text_input("Project name", key="pf_name", disabled=previewing, max_chars=80)
        st.text_input("Base branch", key="pf_base", disabled=previewing)
        st.selectbox("Regression checks", list(EDIT_CHECK_CHOICES), key="pf_checks", disabled=previewing,
                     format_func=EDIT_CHECK_CHOICES.get)
        st.caption("Now: " + checks_line(project))
        others = [p for p in projects if not p["error"] and p["id"] != project["id"]]
        if S.get("pf_checks") == "reuse":
            if not others:
                st.caption("There is no other project to reuse checks from.")
            else:
                if S.get("pf_reuse") not in [p["id"] for p in others]:
                    S["pf_reuse"] = others[0]["id"]
                st.selectbox("Reuse the checks of", [p["id"] for p in others], key="pf_reuse", disabled=previewing,
                             format_func=lambda key: next(p["name"] for p in others if p["id"] == key))
        if S.get("pf_checks") == "manual":
            st.text_input("Test command", key="pf_command", disabled=previewing, placeholder="{python} -m pytest -q",
                          help="Runs from the top of the repository. {python} stands for the interpreter below.")
        if S.get("pf_checks") in ("detect", "manual"):
            st.text_input("Python for the checks (optional)", key="pf_python", disabled=previewing,
                          placeholder="The interpreter the current checks use")
        if S.get("pf_checks") != "reuse":
            st.text_input("Time limit for the checks (seconds)", key="pf_limit", disabled=previewing, placeholder="120",
                          help=LIMIT_HELP)
        problems_box(S.get("settings_problems"))
        preview = S.get("project_preview")
        if preview:
            st.markdown("**What will change**")
            st.markdown("\n".join(f"- {md(name)}: {md(before)} → **{md(after)}**"
                                  for name, before, after in preview["changes"]))
            warnings, rest = preview["impact"][:-1], preview["impact"][-1]
            if warnings:
                st.warning("\n".join(f"- {md(line)}" for line in warnings))
            st.caption(md(rest))
            tried_checks(ws, EDIT_KEYS, busy, project["id"])
        with st.container(horizontal=True):
            if preview:
                st.button("Save changes", key="project-save", type="primary", disabled=busy,
                          on_click=lambda: attempt(C.save_edit, ws, project["id"], project_values(EDIT_KEYS),
                                                   done=close_project_form))
                st.button("Back to editing", key="project-back", on_click=back_to_editing)
            else:
                st.button("Preview changes", key="project-check", type="primary",
                          on_click=lambda: preview_edit(ws, project["id"]))
            st.button("Cancel", key="project-cancel", type="tertiary", on_click=close_project_form)


@st.dialog("Unregister project", on_dismiss=lambda: S.pop("unregistering", None))
def unregister_dialog(ws, project_id):
    if not S.get("unregistering"):
        st.rerun()  # A dialog-only rerun after a choice must refresh the whole project switcher.
    try:
        info = C.unregister_summary(ws, project_id)
    except Stop as exc:
        st.error(md(exc))
        return
    st.markdown(f"This removes **{md(info['name'])}** from the dashboard's project list. Nothing is deleted:")
    st.markdown("\n".join([
        f"- The repository at {code(info['repo'])} is not touched, including its "
        f"{plural(info['branches'], 'RockFlow task branch', 'RockFlow task branches')}.",
        f"- Its configuration {code(info['config'])} stays where it is.",
        f"- Its {plural(info['runs'], 'run record')}, project notes and "
        f"{plural(info['conversations'], 'conversation')} stay in {code(info['storage'])} and the dashboard home. "
        "The conversations are hidden until the project is registered again.",
    ]))
    st.caption("Register it again at any time from Unregistered projects, with its history.")
    def confirm():
        S.pop("unregistering", None)
        if attempt(C.unregister_project, ws, project_id) and S.get("project") == project_id:
            S.pop("project", None)
            S.pop("conversation", None)

    with st.container(horizontal=True):
        st.button("Cancel", key="unregister-cancel", on_click=lambda: S.pop("unregistering", None))
        st.button(f"Unregister {info['name']}", key="unregister-confirm", type="primary",
                  disabled=bool(RUNNER.active()), on_click=confirm)


def projects_section(ws, projects, busy):
    form = S.get("project_form") or ""
    if form == "add":
        add_form(ws, projects, busy)
    elif not form.startswith("edit:"):
        st.button("Add project", key="project-add", type="primary", on_click=start_add, args=(ws,))
    for project in projects:
        with st.container(key=f"srow-p-{project['id']}"):
            cells = st.columns([3, 2], vertical_alignment="center")
            with cells[0]:
                st.markdown(f"**{md(project['name'])}**")
                if project["error"]:
                    st.caption(":orange[Cannot be read:] " + md(project["error"]))
            with cells[1], st.container(horizontal=True, horizontal_alignment="right"):
                st.button("Edit", key=f"project-edit-{project['id']}", type="tertiary",
                          on_click=start_edit, args=(ws, project["id"]))
                st.button("Unregister", key=f"project-unregister-{project['id']}", type="tertiary", disabled=busy,
                          on_click=lambda key=project["id"]: S.update(unregistering=key))
        if form == f"edit:{project['id']}":
            edit_form(ws, project, projects, busy)
    if not projects:
        st.caption("No projects are registered yet.")
    try:
        hidden = C.unregistered(ws)
    except Stop as exc:
        st.warning(md(exc))
        hidden = []
    if hidden:
        with st.expander(f"Unregistered projects ({len(hidden)})"):
            for item in hidden:
                cells = st.columns([5, 1.7], vertical_alignment="center")
                cells[0].markdown(f"**{md(item.get('name', item['id']))}**  \n{code(item.get('repo') or item['config'])}")
                cells[1].button("Register again", key=f"project-restore-{item['id']}", disabled=busy,
                                on_click=lambda key=item["id"]: attempt(C.restore_project, ws, key))
    if S.get("unregistering"):
        unregister_dialog(ws, S["unregistering"])


# ----------------------------------------------------------------------------- models
def start_model(entry=None):
    S.update(model_form=f"edit:{entry['name']}" if entry else "add", settings_problems=[],
             mf_name=entry["name"] if entry else "", mf_identifier=entry["deployment"] if entry else "",
             mf_api=entry["api_type"] if entry else None, mf_recorded_api=entry["api_type"] if entry else None,
             mf_max_output_tokens=str(entry.get("max_output_tokens", "")) if entry else "",
             mf_timeout=str(entry.get("timeout", "")) if entry else "",
             mf_context_window=str(entry.get("context_window", "")) if entry else "")
    S.pop("settings_notice", None)


def close_model_form():
    S.update(model_form=None, settings_problems=[])


def model_values():
    return {"name": S.get("mf_name"), "identifier": S.get("mf_identifier"), "api_type": S.get("mf_api"),
            "max_output_tokens": S.get("mf_max_output_tokens"), "timeout": S.get("mf_timeout"),
            "context_window": S.get("mf_context_window")}


def ranges(found, field):
    spans = {tuple(item["capabilities"][field]) for item in found if field in item["capabilities"]}
    return ", ".join(f"{low:,} to {high:,}" for low, high in sorted(spans)) or "none declared"


def model_form(ws, found, busy, original=None):
    offered = C.api_types(ws, found)
    with st.container(border=True, key="model-form"):
        st.markdown(f"#### {'Edit ' + md(original) if original else 'Add a model'}")
        st.text_input("Display name", key="mf_name", max_chars=80, help="The name shown in the composer.")
        st.text_input("Model identifier", key="mf_identifier", max_chars=200,
                      help="The model or endpoint name the model connection sends to the provider. The connection "
                           "decides how it is resolved; it is not necessarily a deployment ID.")
        if offered:
            recorded = S.get("mf_recorded_api")
            if recorded and recorded not in offered:
                st.caption(f":orange[●] Its API type {md(recorded)} is not one the model connections declare. "
                           "Choose a declared one to save a change.")
            if S.get("mf_api") not in offered:
                S["mf_api"] = None
            st.selectbox("API type", offered, key="mf_api", placeholder="Choose…",
                         help="Only the API types the registered projects' model connections declare.")
        else:
            st.warning("No registered project's model connection declares the API types it supports, so models "
                       "cannot be added or changed here yet. See SUBPROCESS_RUNNER.md.")
        with st.expander("Advanced"):
            st.caption("Optional properties of this model, for tasks that use it. An empty output capacity or timeout keeps the "
                       "model connection's own values. A timeout set here replaces them for every step, also where the connection "
                       "has one of its own for a step. An empty context window means unknown: the connection's value is for its own "
                       "models and is not used.")
            st.text_input("Output capacity override (tokens)", key="mf_max_output_tokens",
                          placeholder="Not set", help=f"Accepted by the model connections: {ranges(found, 'max_output_tokens')}.")
            st.text_input("Timeout override (seconds)", key="mf_timeout", placeholder="Not set",
                          help=f"Accepted by the model connections: {ranges(found, 'timeout')}.")
            st.text_input("Context window (tokens)", key="mf_context_window", placeholder="Not set",
                          help="The context window the provider documents for this model. RockFlow then keeps room for "
                               f"the answer in every request. Accepted by the model connections: {ranges(found, 'context_window')}.")
        problems_box(S.get("settings_problems"))
        with st.container(horizontal=True):
            st.button("Save", key="model-save", type="primary", disabled=busy or not offered,
                      on_click=lambda: attempt(C.save_model, ws, model_values(), original, done=close_model_form))
            st.button("Cancel", key="model-cancel", type="tertiary", on_click=close_model_form)


@st.dialog("Remove model", on_dismiss=lambda: S.pop("removing", None))
def remove_dialog(ws, name):
    waiting = C.model_uses(ws, name)
    st.markdown(f"**{md(name)}** will no longer be offered in the composer. Tasks that already ran keep showing "
                "the model they ran with.")
    if waiting:
        st.markdown(f"{plural(len(waiting), 'task')} waiting for an answer or Continue "
                    f"{'uses' if len(waiting) == 1 else 'use'} {md(name)}. "
                    "A task keeps its model, so continuing still sends it to the model connection.")
    with st.container(horizontal=True):
        if st.button("Cancel", key="remove-cancel"):
            S.pop("removing", None)
            st.rerun()
        if st.button(f"Remove {name}", key="remove-confirm", type="primary", disabled=bool(RUNNER.active())):
            S.pop("removing", None)
            attempt(C.remove_model, ws, name)
            st.rerun()


def test_line(ws, entry, project_id):
    result = (S.get("model_tests") or {}).get(entry["name"]) or C.current_test(ws, entry, project_id)
    if not result:
        return
    when = result.get("time", "")[11:16]
    mark = ":green[●] Passed" if result.get("ok") else ":red[●] Failed"
    st.caption(f"{mark} {when} UTC · " + md(result.get("summary", "")))
    shown = C.test_words(result)
    if shown:
        st.caption(md(shown))


def automatic_row(ws, models, busy):
    automatic = models["automatic"]
    names = [m["name"] for m in models["models"]]
    with st.container(key="srow-m-automatic"):
        cells = st.columns([2, 5], vertical_alignment="center")
        with cells[0]:
            tag = " :gray[default]" if models["default"] == AUTOMATIC else ""
            st.markdown(f"**{AUTOMATIC}**{tag}")
        with cells[1], st.container(horizontal=True, horizontal_alignment="right"):
            st.button("Configure", key="automatic-edit", type="tertiary",
                      on_click=lambda: S.update(model_form="automatic", settings_problems=[],
                                                auto_questions=(automatic or {}).get("questions", OWN_MODELS),
                                                auto_changes=(automatic or {}).get("changes", OWN_MODELS)))
            st.button("Set default", key="automatic-default", type="tertiary",
                      disabled=busy or models["default"] == AUTOMATIC,
                      on_click=lambda: attempt(C.set_default, ws, AUTOMATIC))
    if S.get("model_form") == "automatic":
        with st.container(border=True, key="automatic-form"):
            st.markdown("#### Automatic")
            choices = [OWN_MODELS] + names
            for key in ("auto_questions", "auto_changes"):
                if S.get(key) not in choices:
                    S[key] = OWN_MODELS
            st.selectbox("Questions", choices, key="auto_questions",
                         help="Questions, explanations and analysis, and the routing of each message.")
            st.selectbox("Changes", choices, key="auto_changes", help="Implementation tasks, including their review.")
            problems_box(S.get("settings_problems"))

            def save():
                questions, changes = (None if S[k] == OWN_MODELS else S[k] for k in ("auto_questions", "auto_changes"))
                attempt(C.set_automatic, ws, questions, changes, done=close_model_form)

            with st.container(horizontal=True):
                st.button("Save", key="automatic-save", type="primary", disabled=busy, on_click=save)
                st.button("Cancel", key="automatic-cancel", type="tertiary", on_click=close_model_form)


SAME_MODEL = "The model that makes the change"


def reviewer_choice(ws, models, busy):
    """Who reviews. Nothing chosen: the model that made the change, asked again in a separate call without its history."""
    choices = [SAME_MODEL] + [m["name"] for m in models["models"]]
    if S.get("reviewer_saved") != models.get("reviewer"):  # Follow the file, also after a rename.
        S.pop("reviewer", None)
    S["reviewer_saved"] = models.get("reviewer")
    S.setdefault("reviewer", models.get("reviewer") or SAME_MODEL)

    def save():
        attempt(C.set_reviewer, ws, None if S["reviewer"] == SAME_MODEL else S["reviewer"])

    st.selectbox("Reviewer", choices, key="reviewer", disabled=busy, on_change=save,
                 help="Used only for the review of a change made with a model of this list. A project that runs on its own "
                      "connection's models keeps the reviewer set there.")


def run_test(ws, name, project_id):
    try:
        result = C.run_model_test(ws, name, project_id)
    except (Stop, OSError, ValueError) as exc:
        result = {"ok": False, "summary": str(exc), "time": ""}
    S.setdefault("model_tests", {})[name] = result


def models_section(ws, project, busy):
    models = ws.models()
    if models["error"]:
        st.warning("The model list could not be read, so it cannot be changed here until models.json is fixed "
                   "or removed. " + md(models["error"]))
        return
    found = C.connections_capabilities(ws)
    form = S.get("model_form") or ""
    if form == "add":
        model_form(ws, found, busy)
    elif not form.startswith("edit:"):
        st.button("Add model", key="model-add", type="primary", on_click=start_model)
    st.caption(f"Model tests use the connection for {md(project['name'])}.")
    automatic_row(ws, models, busy)
    if models["models"]:
        reviewer_choice(ws, models, busy)
    for index, entry in enumerate(models["models"]):
        with st.container(key=f"srow-m-{index}"):
            cells = st.columns([2, 5], vertical_alignment="center")
            with cells[0]:
                tag = " :gray[default]" if models["default"] == entry["name"] else ""
                st.markdown(f"**{md(entry['name'])}**{tag}")
                test_line(ws, entry, project["id"])
            with cells[1], st.container(horizontal=True, horizontal_alignment="right"):
                st.button("Test", key=f"model-test-{index}", type="tertiary", disabled=busy or bool(project["error"]),
                          help="Sends one small text request, and a small test picture if this connection is set up for images. The "
                               "line below the name says what was shown to work. It does not show that the model can do a whole task.",
                          on_click=lambda name=entry["name"]: S.update(testing=name))
                st.button("Edit", key=f"model-edit-{index}", type="tertiary", on_click=start_model, args=(entry,))
                st.button("Set default", key=f"model-default-{index}", type="tertiary",
                          disabled=busy or models["default"] == entry["name"],
                          on_click=lambda name=entry["name"]: attempt(C.set_default, ws, name))
                st.button("Remove", key=f"model-remove-{index}", type="tertiary", disabled=busy,
                          on_click=lambda name=entry["name"]: S.update(removing=name))
        if S.get("testing") == entry["name"]:
            with st.spinner(f"Testing {entry['name']}…"):
                run_test(ws, entry["name"], project["id"])
            S.pop("testing", None)
            st.rerun()
        if form == f"edit:{entry['name']}":
            model_form(ws, found, busy, original=entry["name"])
    broken = [item for item in found if item["error"]]
    for item in broken:
        st.caption(f":orange[●] The model connection of {md(item['name'])} could not be loaded: {md(item['error'])}")
    if S.get("removing"):
        remove_dialog(ws, S["removing"])


# ----------------------------------------------------------------------------- maintenance
MARKS = {maintenance.OK: ":green[●]", maintenance.NOTE: ":gray[●]", maintenance.ATTENTION: ":orange[●]",
         maintenance.UNAVAILABLE: ":orange[●]"}


def health_rows(rows):
    for row in rows:
        detail = f"  \n:gray[{md(row['detail'])}]" if row["detail"] else ""
        st.markdown(f"{MARKS[row['state']]} **{md(row['area'])}** · {md(row['summary'])}{detail}")


def maintenance_section(ws):
    def look():
        try:
            maintenance.run(ws)
        except (Stop, OSError) as exc:
            notice(str(exc), "error")

    st.button("Run health check", key="maintenance-run", type="primary", on_click=look)
    st.caption("It only reads: nothing is repaired, no check or model runs, and the network is not used.")
    report = maintenance.last(ws)
    if report is None:
        st.caption("Not checked yet.")
        return
    st.caption(f"Last check: {md(report['checked_at'][:16].replace('T', ' '))} UTC")
    for number, item in enumerate(report["projects"]):
        with st.container(key=f"srow-h-{number}"):
            st.markdown(f"{MARKS[item['state']]} **{md(item['name'])}** · {maintenance.STATES[item['state']]}")
            for row in item["rows"]:
                if row["state"] in (maintenance.ATTENTION, maintenance.UNAVAILABLE):
                    st.caption(f"{md(row['area'])}: {md(row['summary'])}")
            with st.expander("Details"):
                health_rows(item["rows"])
    with st.expander("This installation"):
        health_rows(report["installation"])
    st.download_button("Download a report to share", maintenance.shared_text(report), file_name="rockflow-health.txt",
                       mime="text/plain", key="maintenance-share",
                       help="Leaves out every project name, path, branch, remote and setting.")


# ----------------------------------------------------------------------------- page
def render(ws, projects, project, back):
    """The whole Settings page. project is the one selected in the top bar, or None when there are none."""
    with st.container(key="settings-page"):
        section = S.get("settings_section") or "projects"
        with st.container(horizontal=True, key="settings-head", vertical_alignment="center"):
            section_row(section)
            st.button("Close", key="settings-back", on_click=back)
        st.subheader(SECTIONS[section], anchor=False)
        busy = bool(RUNNER.active())
        if busy and section in ("projects", "models"):
            st.info(RUNNER.BUSY)
        kind, message = S.pop("settings_notice", (None, None))
        if message:
            (st.success if kind == "success" else st.error)(md(message))
        if not (S.get("project_form") or S.get("model_form")):  # Forms show their own problems.
            problems_box(S.get("settings_problems"))
        if section == "appearance":
            appearance_section(ws)
        elif section == "projects":
            projects_section(ws, projects, busy)
        elif section == "maintenance":
            maintenance_section(ws)
        elif project is not None:
            models_section(ws, project, busy)
        else:
            st.caption("Register a project first: models run through a project's model connection.")
        loaded = release.running()
        if loaded:
            st.caption(f"This page runs release `{loaded['commit'][:12]}`. " + (
                "RockFlow can restart itself here after a release you approve." if release.command_line() else
                "This host does not let RockFlow restart itself: restart the dashboard after a release you approve."))
