# Dashboard layout prototypes (A / B / C, and C1–C5)

`index.html` is one self-contained, clickable page with three different dashboard layouts (A, B, C) and five
variations of C (C1–C5), switchable from a dark bar at the top. It is a design artifact only: it does not touch the engine, the CLI, the
run-record formats or the Streamlit dashboard, and it replaces nothing. All data is fictional.

**Open it:** double-click `index.html` (any current browser; no server, no install, no network).
`index.html#layout=c&narrow=1` opens layout C at the narrow width; `#layout=c3` opens variant C3 (c1 … c5).

| | Layout | Idea |
| --- | --- | --- |
| A | Chat-first sidebar | A slim left rail holds projects, **+ New Chat**, Chats, History and Settings. It collapses to icons on narrow widths. |
| B | Compact command bar | A shallow top bar holds the project chips, **+ New Chat**, Chats and History menus, a jump palette (Ctrl+K) and Settings. The timeline gets the rest. |
| C | Workspace with a run panel | Project tabs and a second row of chat controls. A right-hand panel shows Run (status, Details) and Settings. On narrow widths the panel becomes a drawer and the status stays beside the composer. |

The same scenario is behind all three: five projects, several chats each, one long chat with a very
long sent prompt and a long answer, and a run you can switch between Running, Interrupted and Ready.

## What is the same in all of them

- Up to three recent projects as one-click choices, the active one marked, **All projects** for the rest.
  Choosing from All projects replaces the least recently used slot in place, so the others do not move.
- **+ New Chat**, then **Chats** (pick up a conversation), then **History** (find a task by how it ended).
  New Chat opens a blank composer in the current project; nothing runs until Send.
- A long sent prompt shows its first couple of lines; clicking opens the exact text in a scrollable
  dialog. Closing returns focus and scroll position.
- Run status and its action sit by the composer: Running, Stopped (with **Continue** only when the
  run can be continued), Ready, and so on, using the dashboard's own status wording. Nothing shows
  progress it does not have. If you are reading an older message, new activity does not move you;
  a "New activity below · Jump to latest" pill appears instead.
- One labeled **Settings** entry with three sections: Projects, Models, Appearance.

## What is simulated

Nothing here is real: no model is called, no Git command runs, nothing is accepted or saved, and
reloading resets everything.

- **Run state** comes from the Simulate buttons, from Send (starts Running, which stays Running) and
  from Continue (back to Running). Nothing advances by itself.
- **Accept**: the dialog uses the existing wording and rules; its button only shows a notice.
- **Settings**: Appearance really restyles the preview (palettes are read from
  `rockflow/dashboard/theme.py`). Every other settings control shows a "Simulated" note. Nothing is
  stored, including the Appearance choice.
- **Troubleshooting bundle** text is made up. **Model Test** never calls a model.
- **Paste sample long prompt** (harness bar) stands in for typing or pasting; harness buttons are not
  counted as clicks.

## Try the same tasks in each layout

The "Try the same tasks" box in the harness bar lists them. The click counter counts only clicks inside the layout.

1. From landing, click **Reading Room**, then **New Chat**: two clicks to a blank composer.
2. Paste the sample long prompt, press **Send**.
3. Click the compact prompt, scroll the full text, close it. You are where you were.
4. Press **Interrupted**. Find the status by the composer and press **Continue**.
5. In Pantry Planner › *Scaling recipes past six servings*, scroll up to an old message, then press
   Interrupted / Ready. You are not moved.
6. Open **Settings**.

Measured in a browser (Playwright, Chromium), project switch → New Chat → Send → open prompt → close
→ Continue → Settings is **7 clicks** in A, B and C at both 1440×900 and 700×820. Project switch +
New Chat alone is **2 clicks**.

## Optional: re-run the browser walkthroughs

`walkthrough.cjs` drives A, B and C at both widths and writes `results.json`. It needs Node and
Playwright (it is not part of the engine's tests and nothing in the repo depends on it):

```
node design/dashboard/layouts/walkthrough.cjs OUT_DIR [--shots]
```

`LAYOUT_FILE=path` tests a modified copy; `ONLY=a:desktop` limits the main journeys to one layout and width.

`walkthrough-c.cjs` does the same for C1–C5 (same journeys, plus checks specific to each variant) and writes
`results-c.json`. `ONLY=c3` limits it to one variant, `LAYOUT_FILE=path` tests a modified copy, `--shots` saves
screenshots (a Run view, a Settings view and an Appearance view per variant and width).

```
node design/dashboard/layouts/walkthrough-c.cjs OUT_DIR [--shots]
```

`tests/test_layout_prototypes.py` is the stdlib guard (runs with the normal suite): the page stays
offline and stateless, its palettes equal `theme.PRESETS` / `theme.ACCENTS`, all eight layout buttons and
the engine's status labels are present, Unregister never implies deleting files and a project row offers only
Edit and Unregister, no secret field exists, and the scenario stays fictional.

## C1–C5: five variations of the run panel

C keeps the right-hand run panel. The five variants differ in how Run, Details and Settings share the screen, so
they stop competing. None of them shrinks type to make room: row text is 14–14.5 px everywhere.

| | Variant | Run panel | Details | Settings | Appearance |
| --- | --- | --- | --- | --- | --- |
| C1 | Split pane | Wider (default 440 px, 340 minimum), **drag or keyboard-resize** the splitter. Grouped Task / Change / Evidence / Outcome. | Open in place, one row at a time. | Dialog, roomy. | Large theme cards, accent chips. |
| C2 | Compact rail, big drawer | Slim summary rail (stage, next action, one line per fact). | **Details** opens a wide drawer over the conversation, with tabs. The chat is never squeezed. | The same drawer. | Whole-stage preview on hover or focus, click to keep. |
| C3 | Expandable workspace | Balanced split (about half). **Expand** gives a list plus a reading pane for a long diff or deep review; **Restore** returns to the same message and open row. | In place, or in the expanded reading pane. | Opens in the expanded panel, with its own list. | Studio: list of themes plus one large live sample. |
| C4 | Run sidebar, separate Settings | Sidebar only for the run; rows drill in (›) and Back returns to the row. | Drill-in inside the sidebar. | **Its own full page** with a section list, **Back to chat**. The run panel is gone while you edit. | A wall of large theme "posters". |
| C5 | Tiles, sticky next action | Evidence tiles in two columns (text clamped to 4 lines, **Open** expands one inline); the next action is pinned at the bottom of the panel. | In place, in the tile. | One sheet with Projects, Models and Appearance side by side (tabs when the stage is under 860 px). | Theme × accent matrix: one click sets both. |

In all five, at narrow widths (the stage is under 860 px) the panel is a drawer over the conversation only; the status,
**Continue** and the composer stay visible and clickable under it. Near the composer: the live status (with its
recorded detail) and **Continue** when the run can continue. In the panel: the current stage, the next action and
optional Details. Another chat's run is a separate dashed bar by the composer, with one **Go there** link on the whole page,
never in the panel and never merged into the viewed chat's status.

Layout rules applied to all five (placement only; wording and values come from the existing dashboard):

- No standalone "Details" heading and no timestamp line. The original timestamp is in **Run info** (collapsed) and History.
- Each fact appears once in the panel: the primary status is by the composer only, there is no Status row, no second
  Continue, no Details button inside a panel that already shows Details (C2's rail has the one button that opens its drawer),
  and **Review and accept…** is in the panel *or* the dock, never both.
- Plan, Changes, Checks, Review (and Proof, Decision, Process) get the room instead.

Settings in all five: **Projects** and **Models** are calm rows, `name · Edit · Unregister` (models:
`Test · Edit · Set default · Remove`, with **Configure** for Automatic). No paths, descriptions or configuration text appear in
the list. **Edit** reveals the existing fields with Save and Cancel (Cancel discards typing and returns focus to Edit);
Models show connection, capacity and timeout only after Edit and invent no secret field. **Unregister** asks first, is
visually secondary, and says nothing is deleted (it only removes the project from the dashboard's list). Appearance
changes the whole preview instantly, marks the selected theme in text as well as colour, and stores nothing.

### Click counts (measured, Playwright, Chromium)

Project switch → New Chat is **2 clicks** in all five at 1440×900, 700×820 and the Narrow-680 toggle. The sample prompt
opens in full in 1 click and closing it returns focus and scroll position. Continue is one click, by the composer, with no
navigation. The harness's Simulate and Paste buttons are not counted.

### C1–C5: limits and what may not translate to Streamlit

- Not verified in Streamlit (it is not installed here). The splitter drag (C1) has no native Streamlit equivalent and would
  need a custom component; the keyboard resize and the 340 px minimum come with it. In-layout drawers that cover only the
  conversation (C2, and every variant when narrow) and the sticky composer status are the least certain parts. C4's full
  Settings page is natural in Streamlit (a separate page), the others' dialogs map to `st.dialog` with less control over size.
  The hover preview (C2) and the matrix cells (C5) need custom HTML; Streamlit's widgets cannot preview on hover.
- C5's side-by-side sheet needs width; under 860 px it falls back to tabs.
- Hover previews do not exist on touch screens; the click still sets the theme.
- The prototype is one global simulated run; a second live run in another chat is a canned scenario, not a real scheduler.
- Python 3.9 / Git 2.25.1 are not involved (the page is HTML); the guard test parses its Python with `feature_version=(3, 9)` only.

## Limits

- This is HTML, not Streamlit. Whether each layout can be built natively is **not verified**: A needs
  `st.sidebar` restyled to a rail, B a custom top bar, C a column or drawer for the panel. Pinning a
  status strip to the composer (all three) is the least certain part.
- The narrow viewport (700×820, and the 680 px toggle) is an assumption about embedded Studio Preview.
