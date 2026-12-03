# Dashboard layout prototypes (A / B / C)

`index.html` is one self-contained, clickable page with three different dashboard layouts, switchable
from a dark bar at the top. It is a design artifact only: it does not touch the engine, the CLI, the
run-record formats or the Streamlit dashboard, and it replaces nothing. All data is fictional.

**Open it:** double-click `index.html` (any current browser; no server, no install, no network).
`index.html#layout=c&narrow=1` opens layout C at the narrow width.

| | Layout | Idea |
| --- | --- | --- |
| A | Chat-first sidebar | A slim left rail holds projects, **+ New Chat**, Chats, History and Settings. It collapses to icons on narrow widths. |
| B | Compact command bar | A shallow top bar holds the project chips, **+ New Chat**, Chats and History menus, a jump palette (Ctrl+K) and Settings. The timeline gets the rest. |
| C | Workspace with a run panel | Project tabs and a second row of chat controls. A right-hand panel shows Run (status, Details) and Settings. On narrow widths the panel becomes a drawer and the status stays beside the composer. |

The same scenario is behind all three: five projects, several chats each, one long chat with a very
long sent prompt and a long answer, and a run you can switch between Running, Interrupted and Ready.

## What is the same in all three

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

## Optional: re-run the browser walkthrough

`walkthrough.cjs` drives all three layouts at both widths and writes `results.json`. It needs Node and
Playwright (it is not part of the engine's tests and nothing in the repo depends on it):

```
node design/dashboard/layouts/walkthrough.cjs OUT_DIR [--shots]
```

`LAYOUT_FILE=path` tests a modified copy; `ONLY=a:desktop` limits the main journeys to one layout and width.

`tests/test_layout_prototypes.py` is the stdlib guard (runs with the normal suite): the page stays
offline and stateless, its palettes equal `theme.PRESETS` / `theme.ACCENTS`, the three layouts and
the engine's status labels are present, and the scenario stays fictional.

## Limits

- This is HTML, not Streamlit. Whether each layout can be built natively is **not verified**: A needs
  `st.sidebar` restyled to a rail, B a custom top bar, C a column or drawer for the panel. Pinning a
  status strip to the composer (all three) is the least certain part.
- The narrow viewport (700×820, and the 680 px toggle) is an assumption about embedded Studio Preview.
