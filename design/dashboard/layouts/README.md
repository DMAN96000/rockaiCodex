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
screenshots (a Run view, a Settings view and an Appearance view per variant and width). For C2 it also runs a
"C2 refined" section at 1440, 700 and the Narrow-680 toggle (see below).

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

## C2, refined (the chosen direction)

C2 keeps its slim right-hand Run panel and its wide Details drawer. Three things changed; nothing else did (compact sent
prompts, the status by the composer, and the simple Projects and Models rows are as before).

- **Settings and New Chat are in the conversation.** A thin bar at the top of the chat holds **Settings · History · Chats · + New Chat** (Settings moved out of the project bar),
  starting on the left edge of the message column (not the app's edge), with the chat title after them and the
  **Run panel** toggle at the right. It stays put while the conversation scrolls. A recent project (always visible) then
  New Chat is still **2 clicks**; New Chat alone is 1.
- **The Run panel uses its space for the run.** **Details** is a button in the panel header (the empty footer is gone), so
  Plan, Changes, Checks and Review start higher; Changes shows four lines and Review the rest of what it showed before.
  There is no standalone "Details" heading or timestamp line; the timestamp is in the drawer's Process tab (run metadata)
  and in History. Every wording and value in the panel is exactly what it was (the 17 text lines match the earlier C2),
  and the panel needs no scrolling in a 720 px-high window. Text size is unchanged.
- **Details dismisses properly.** It closes on its X, **Esc**, a click outside it, its Run panel closing (the panel's X
  or the toolbar toggle), or any move to another chat, project or New Chat. A click in the composer or on another control
  both closes it and does what that control does; a press that starts inside the drawer (selecting text) and ends outside
  does not close it. Focus goes back to the control that opened it (the Details button, a rail row, or the timeline's
  Review and accept… link); Esc with the cursor in the composer leaves it there. Closing never moves the conversation, and
  moving focus onto something the drawer covers (Shift+Tab out of it) closes it so focus is never hidden. The separate
  **Accept** confirmation is untouched: clicks inside it are never "outside", Esc closes only it, and confirming is
  still explicit and simulated.

Covered by `walkthrough-c.cjs` ("C2 refined"): placement and alignment, panel content and order, every dismissal path
at three widths (closed, same place in the chat, focus where it should be), the two-click path with Details open,
the drag-select guard, the Accept dialog, keyboard order with no trap, accessible names and states, and target size.
The checks were run against deliberately broken copies of the page (outside-click off, Esc off, panel close leaves
Details, focus return lost, reveal-on-focus off, alignment padding, a timestamp line back in the panel, drag guard off,
dialogs counted as outside, a generic Close name, a stuck `aria-expanded`, extra panel padding, scroll jumping to the
bottom on close, and navigation that leaves Details open); each one fails at least one check.

### C1–C5: limits and what may not translate to Streamlit

- Not verified in Streamlit (it is not installed here). The splitter drag (C1) has no native Streamlit equivalent and would
  need a custom component; the keyboard resize and the 340 px minimum come with it. In-layout drawers that cover only the
  conversation (C2, and every variant when narrow) and the sticky composer status are the least certain parts. C4's full
  Settings page is natural in Streamlit (a separate page), the others' dialogs map to `st.dialog` with less control over size.
  For C2 specifically: a conversation bar that sits above the scrolling chat inside the main column, a non-modal drawer that
  dismisses on an outside click, Esc and its parent panel closing, and focus return to its opener have no native Streamlit
  equivalent; `st.dialog` is modal and `st.sidebar` cannot hold a second, wider panel. Expect a custom component.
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
