# RockFlow dashboard: design mockup (round 2)

> **Stage 1 revision (built, not re-mocked).** The Streamlit dashboard replaces this mockup's left
> rail with a top bar: **RockFlow | project | Chats | History | Notes**. Chats and History are
> drop-down lists, Notes opens in the side panel, and the conversation is centered at a reading
> width and grows with the page instead of sitting in a fixed frame. The sheet, its summary
> rows, the status line, the accept dialog and the typography below are unchanged. Stage 2 built
> the Settings page behind a gear at the end of that top bar, with Appearance, Projects and Models
> as its sections; the README's dashboard section describes it.

`dashboard.html` is a clickable, self-contained mockup of the everyday interface: Concept A
(conversation plus artifact sheet), refined, with a Settings page. Open it by double-clicking.
It makes no network requests and loads no fonts. All content is fictional. This is a design
artifact only: nothing here changes the engine, the CLI or the run-record formats, and there is
no Streamlit code yet.

State lives in memory, so reload to reset. The one exception is the chosen theme and accent,
which are kept in `localStorage` so you can judge them across reloads.

## What to try

| Scenario | Where |
| --- | --- |
| Options, then "Do option 2", then candidate ready, then accept | *Scaling recipes* |
| Accepted (already on `main`) | *Shopping list* |
| Clarification question (answer it in the composer) | *Weekly plan* |
| Review blocked, then Continue, then recovered; proof `not_demonstrated` | *Missing servings* |
| HTML previews, pick one to continue with | *Recipe cards* |
| Refactor: proof not applicable; target branch moved since the run | `reading-room`: *Catalogue search*, *Member search* |
| Stopped by a provider rate limit | `reading-room`: *Overdue notices* |
| Settings: Appearance, Projects, Models | gear icon, bottom left |

Accepting one candidate moves `main`, which makes the other ready candidates in that project
"moved since the run", exactly as `Engine.accept` would treat them.

## Refinements from round 1

- Concept bar removed.
- **Status appears once**, in the task header (dot, label, one sentence). Removed from the
  conversation list, the composer, the sheet, past-task rows and the project menu. The History
  panel still lists past outcomes, because that is the history.
- **Sheet opens on a summary** (Plan, Changes, Checks, Review, Proof, Decision; one or two lines
  each, each with Details). Full-detail tabs sit below it, none selected, and clicking the open
  tab closes it. "Decision" holds the only path to the accept dialog; the chat has no accept control.
- **Two-column sheet, not an overlay.** See below.
- **Accept dialog:** target branch, exact full commit, tests, review verdict and caveats first,
  the full diff in a collapsed section, one explicit Accept button naming the short commit.
  Round 1's typed confirmation is removed as requested.
- Typography kept (serif headings, system sans body, system mono). Nothing in the refinements
  weakened it, and it already reads well in all four themes.

## How the sheet would be built in Streamlit

**Chosen: the two-column version.** Streamlit has no side-sheet primitive. `st.dialog` is modal
(it blocks the chat), and a true overlay would need injected fixed-position CSS keyed to
Streamlit's generated test ids, which can break on any upgrade. Two columns are native, the chat
narrows when the sheet opens, and Streamlit stacks columns on narrow screens by itself.

| Part | Native | Notes |
| --- | --- | --- |
| Layout | `st.sidebar` (rail), `st.columns([3, 2])` for chat and sheet, the sheet column rendered only when `session_state.sheet` is set | none |
| Header | `st.container`, `st.markdown`, a "Details" `st.button` | none |
| Conversation | `st.container(height=...)` with `st.chat_message`; `st.chat_input` | In a column, `st.chat_input` renders inline rather than pinned to the page bottom (check against the pinned version). |
| Summary rows | per row `st.columns([1, 5, 1])` with `st.markdown` and a Details `st.button` | Button callbacks set `session_state.tab`. |
| Full-detail tabs | `st.segmented_control(..., default=None)` | **Not `st.tabs`**: the Details buttons must choose the tab, and `st.tabs` cannot be selected from code. |
| Diff | `st.code(diff, language="diff")` | none |
| Accept | `@st.dialog` with `st.markdown`, `st.expander("Full diff")`, `st.button(type="primary")` | none |
| HTML previews | `components.html(html, height=340)` | The iframe's sandbox attribute cannot be set. Inject a `<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">` into the preview HTML so scripts and network stay blocked. |
| Gear | `st.button(icon=":material/settings:")` toggling a view flag | none |
| Settings | `st.segmented_control` for the three sections, `st.text_input`, `st.selectbox`, `st.radio`, `st.error` for the problem list, `st.code` for the preview, `st.dialog` for confirmations | none |

**Needs custom CSS (and is the fragile part): live themes.** As far as I know, Streamlit's theme
config (`[theme]` in `config.toml`) is read at startup, and users can only switch light/dark at
runtime. Presets and an accent that switch live mean injecting a `<style>` block that overrides
Streamlit's own CSS variables and a handful of selectors. It works, but it is the one part of
this mockup that depends on Streamlit internals. Light and Dark could be native; Grey, Red and a
free accent are the CSS part.

Streamlit's version matters on the Python 3.9 integration interpreter: per its release notes
Streamlit 1.51.0 dropped Python 3.9, so a dashboard there is limited to 1.50.x or older.
`st.segmented_control` and `st.pills` arrived in 1.40.0. Confirm `st.dialog` and `st.popover` in
the pinned version before building.

## Engine states and data the mockup designs around

Statuses come from `run.json` `status` (`running`, `needs_input`, `blocked`, `interrupted`,
`finalizing`, `ready`, `no_change`, `analyzed`) and the conversation turn statuses
(`routing`, `route_question`, `select_project`, `dispatched`, `handoff_stopped`). Plain-English
mapping used:

| Shown | From |
| --- | --- |
| Investigating | analysis running, or routing / planning |
| Needs your answer | `needs_input` or `route_question` |
| Implementing / Checking | last `model_call` role in `events.jsonl`, or `check_start` |
| Review blocked | `blocked` with `failure_category: budget` and `blocking_findings` |
| Stopped | other `blocked`, `interrupted`, `handoff_stopped` (a rate limit shows `retry_at`) |
| Candidate ready | `ready` |
| Accepted | **derived from Git**, not recorded (gap 4) |
| Answered | `analyzed` |

Proof of fix uses `proof_of_fix.status` (`demonstrated`, `not_demonstrated`, `not_applicable`)
and `category` (`bug_fix`, `refactor`, `new_feature`).

## Engine and adapter gaps

Each is the smallest change I can see. None is implemented.

1. **Project list and unregister.** There is no registry: a project is a standalone config JSON
   anywhere on disk. *Smallest:* a dashboard-owned `~/.rockflow/projects.json` holding config
   paths and display names. Registering calls the existing `register` and then adds the path;
   unregistering removes the entry only. The validation shown (all problems at once) is
   `onboarding._problems`, which takes an argparse namespace, so the dashboard can reuse it.
   Check detection is inline in `register`; factor it into a function with no behavior change.
2. **Editing project settings.** `register` refuses to overwrite a config, and, more important,
   the engine's `policy` hash covers the whole settings object. I checked: changing
   `model_options` alone gives a different `policy`, a different notes file
   (`project-notes-<policy[:16]>.json`) and `matches_policy` false, so the conversation
   cannot resume and the notes are orphaned. Editing the base branch or checks would do the same.
   The mockup assumes edits keep conversations and notes. *Smallest:* an atomic
   config-rewrite helper with a backup, plus keying notes and decisions by a stable project id
   (a hash of the repo path) instead of `policy`. Whether an in-flight run should survive an edit
   is a decision (below).
3. **Model list and test call.** The adapter reads per-role labels from `model_options.models`
   inside the config, and the choice cannot vary per task. *Smallest:* the adapter reads a
   dashboard-owned `models.json` named by `model_options.models_file` (the path is hashed, the
   contents are not, so editing the list never strands anything); a per-task selection passed to
   the adapter factory outside the policy hash; the chosen name recorded in `run.json`
   (today `model` is a generic adapter label); an adapter `supported_api_types()` for the
   dropdown; and an adapter `test()` that sends one tiny request and returns success or the real
   error. Saves go through the existing atomic `save` plus a timestamped `.bak` copy.
4. **Target branch moved, and accepted.** The engine learns this only when `accept` raises
   "Destination branch diverged from the reviewed base", and `accept` records nothing.
   *Smallest:* a read-only `Engine.accept_status(key)` reusing the checks in `accept`
   (returns acceptable, reason, current head, reviewed base), and an `accepted` entry
   (`commit`, `time`, `branch`) noted in `run.json` when `accept` succeeds. Without the second,
   "accepted" can only be derived with `merge-base --is-ancestor`.
5. **Review caveats on a pass.** A passing review must have `findings: []`, so caveats live only
   in the free-text `summary`, which the mockup shows in full. *Smallest:* an optional validated
   `caveats` list on the review reply.
6. **Proof reasons are free text.** The wording for `not_demonstrated` keys off a few phrases in
   `reason`. *Smallest:* a short `reason_code` beside it.
7. **Conversations.** A session directory has one active pointer and no title or project index.
   *Smallest:* one session directory per conversation, plus a dashboard-owned index for title,
   project and last update.
8. **Live progress.** `run.json` `stage` has no role, so Investigating, Implementing and
   Checking come from the last `model_call` in `events.jsonl`.
9. **"Do option 2".** The explicit-number guard in `conversation.route` matches only "recommendation N"
   or "second recommendation", not "option N", so an ambiguous model reply is not caught.
   *Smallest:* accept "option N" in that regex.
10. **Nothing records a declined candidate.** Only manual notes can.

## Decisions before the Streamlit build

1. **Streamlit as a dependency, and its Python.** It is a new third-party dependency (CLAUDE.md
   says to discuss those first), and on Python 3.9 it caps at 1.50.x. An optional extra, or a
   separate environment calling the engine, are the two shapes.
2. **How one model picker maps to roles.** Today review has its own label so it can be an
   independent model. A single list needs a rule: the reviewer stays configured in the adapter,
   or the review is always a different entry than the one chosen.
3. **Edit semantics** (gap 2): do notes and decisions follow a project through an edit, and what
   happens to an in-flight run.
4. **Where dashboard state lives** (`projects.json`, `models.json`, conversations index, theme)
   and who can write it. These sit outside the repositories.
5. **Live themes:** keep Grey, Red and a free accent (injected CSS), or ship native Light and Dark.
6. **Notes editing.** The mockup shows notes read-only; the file is hand-editable today.
