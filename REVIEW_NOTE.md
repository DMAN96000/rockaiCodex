# Review note: the project board and a dashboard for each project

- **Branch:** `review/rockflow-dashboard-dec27`, on `bbd6f6abfdeb74589b42fe5d5d3c73e7a294ac6f` of `review/rockflow-performance-dec27` (merged in).
- **Tested code commit:** `1a136f211ad1ece8df8e6c231510df657d0797d3`, tree `8cfddfeaaca4d0ef7d6d2ddda27b4e0fa85734b2`. Later commits change only
  notes.
- **Status: READY FOR REVIEW.**
- Not merged, not deployed. Scripted model and fictional projects only. No live model, private runner or notebook host.

## Tests on the code commit

| Command | Environment | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: |
| every test `unittest discover -s tests` finds | Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 | 1905 | 0 | 0 |
| seven `tests/browser_*.py` scripts in Chromium | same | 14 | 0 | 0 |

- On an earlier commit, `browser_dashboard` failed once: it pressed Escape in the instant before the panel's close button was there. The
  test now waits for the button.
- On an earlier commit, the offline smoke and its check exited 0. The two demos and the conversation replay exited 2, where the
  performance branch stops too (compared at `531992e`): at an approval or for want of a before-and-after case.
- Not run on the final code: Python 3.13. `test_outcomes` ran there on an earlier commit: 20 passed, 3 skipped (no Streamlit).

## Independent retest, and what is still open

The retest on issue 1 (2026-12-27 07:18 UTC) covered `0b63446`, the version before the last additions. It found the four earlier blockers
fixed: a conditional go for a disposable pilot on Python 3.9, from the exact checkout. It does not cover this code commit. It holds the
final bundle for two things, neither changed here:

- `rockflow_offline_integration.py` was built from the performance branch and lacks the dashboard's new files. Do not install this version
  with it. It has to be built from the final merged commit.
- `test_stopping.Places.test_no_step_of_a_check_keeps_its_place` hangs on Python 3.12 and 3.13. The normal Stop passes on 3.9.

`review/rockflow-performance-dec27` has since moved to `d3f8012`. That is not merged here: its tested version is not on issue 1 yet.

Choices made in the last additions: a project counts as RockFlow itself when its folder has `rockflow/engine.py` and
`rockflow/release.py`; a note is one line of at most 200 characters; the minutes on RockFlow's own tasks count as upkeep.

## Newest part: what came of the work

The board says what RockFlow led to, and what it cost, from the records that already exist. `rockflow/outcomes.py` (new, no
Streamlit) reads them. The engine writes nothing new.

| Figure | From |
| --- | --- |
| Changes accepted of tried, questions answered | The run and turn records. Accepted work stays accepted after a settings change |
| RockFlow worked, model calls, stopped for you | Event logs and run records, over retries and revisions. Waiting for the person and time after a crash are left out |
| Tokens | Only when every call reported them |
| Right or wrong, own minutes, RockFlow upkeep, usual way, which to choose | **Record how it went**, a short form. Kept in `outcomes.json` in the dashboard home |
| Net time | Usual way minus own minutes, only for finished tasks called right with every figure given. A task that failed counts as lost minutes. All recorded upkeep comes off |

- Work on RockFlow's own source (a project with `rockflow/engine.py` and `rockflow/release.py`) is listed apart and is in none of the
  results. The person's minutes on it come off the net time.
- Two lines of the person's own words: what problem a task solved (**Finished earlier**), and who uses a project now (**In use**).
  Neither is ever worked out from records.
- A missing figure reads "not recorded". A sum that lacks some tasks says from how many it is. Passing checks never count as "right".
- Each card has a **Next** line, and a project's page has **What it took**.
- **By project** the board shows a mark for each change (filled only when the person accepted it), what they said about the results, and
  the rest behind **Time and cost**.
- A project that cannot start says what is wrong and what to do in plain words. The exact message and the path are in **Details** on its page.
- The board now reads 100 chats a project instead of 30, and says when there are older ones. 100 small chats took 0.2 s the first
  time and 5 ms after.
- A revised request counts as a new try. The first try is then "revised", so neither accepted nor open.

A helper that had not written it checked the first version. All eight findings are fixed, and each has a test, except the
wording for a damaged file, which was read only: accepted work turned "unfinished" after a settings change; blank upkeep counted as
none; tokens left out some calls; sums hid missing parts; idle time after a crash counted as work; a chat running in a freshly
opened page lost its earlier results; two dashboards could lose a record; a change merged through its revision stayed open.

| New test | Shows |
| --- | --- |
| `test_outcomes.Recorded` | The person's record: kept, changed, removed; nonsense refused; a damaged file never overwritten; two processes keep both |
| `test_outcomes.Net` | Nothing is called saved without every figure; losses, upkeep and partial sums are said |
| `test_outcomes.Costs` | The figures against real runs: crash, lost log, tokens, settings change, revision, merge outside RockFlow |
| `test_project_board.Problems` | Each way a project's settings can be unusable has its own plain words, without a path |
| `test_project_board.Stopping` (extended) | Stop from the dashboard ends a running check's program and frees its place |
| `test_outcomes.Recording` | The form and the board together in the page; a damaged file offers no form |
| `browser_board` (extended) | The form and figures readable in four color choices, and nothing runs off at three widths |

## What changed

| File | Change |
| --- | --- |
| `rockflow/dashboard/app.py` | The board, the project page, the top row and the message box. The Run panel, its toggles and the chat title are gone |
| `rockflow/dashboard/board.py` (new) | What the pages say about a task: progress, the four checks, state, headline. Read from the records, no Streamlit |
| `rockflow/dashboard/drafts.py` (new) | Unsent text stays with its page. Kept in the browser page's memory only, gone after a reload |
| `style.css`, `appearance.css`, `theme.py`, `.streamlit/config.toml` | The new look, the RockFlow colors as the default, the fixed help box |
| `copy_button.py`, `setup_panel.py`, `view.py` | A short Copy all button; the setup button apart from its panel; two texts |
| `rockflow/workspace.py` | `TaskRunner.stop`, below |

`engine.py` and everything else outside `rockflow/dashboard`, `workspace.py` and `outcomes.py` is as on the performance branch.

## Please look at this one: Stop is new behavior

RockFlow had no way to stop a running task from the page. `TaskRunner.stop` sets the event of `rockflow.core.stoppable`, the
performance branch's way to stop a task. The task looks at it where it waits or records a step, and then ends as with Ctrl+C: the run
is recorded as interrupted, its checkout is kept and **Continue** takes it up. No branch moves. A model call that is under way is
answered first, so stopping can take minutes; the page says so. A message that still waits for its turn is taken back with the
button that was already there. The first version raised an exception in the task's thread from outside. That is gone.

## Choices worth knowing

- **Your saved colors stay.** Only someone who never chose colors sees the new default.
- **A question has no bar and no checks.** They belong to a change. The panel says so.
- **"Done" in the Checks panel means it has a result.** Each row says which: passed, failed, skipped, or not needed for this change. A
  result that belongs to an earlier version of the change counts as not run.
- **An older chat that only stopped** does not count as needing you; one that waits for an answer, an approval or a decision does.
- **An older finished change that can no longer be accepted** (the branch moved) does not keep its project at "Needs you". It is in Chats.
- **Copy all on the board** copies each project's present task, one after another. While a task runs there is nothing to copy yet, as before.
- **Sending from the board** starts a new chat in the chosen project and stays on the board.
- **On a narrow window** Details and Settings cover the page, top row included, until they are closed.

## Tests changed because the layout changed on purpose

| Test | What changed |
| --- | --- |
| `test_dashboard_app`: set-up and `restart` | Opens the project first; the board is now the first page |
| `test_top_navigation_replaces_the_sidebar` | The new controls of the top row, and the menu's entries with their state |
| `test_project_selection_and_conversations_resume`, `test_new_conversation_starts_empty_and_is_listed_once_named`, `EntryPointTests.test_the_dashboard_reads_the_configured_home` | "New chat"; menu entries carry a state |
| `test_every_earlier_task_is_reached_through_its_chat`, `test_notes_open_and_close_over_the_same_conversation`, `test_details_drawer_opens_for_the_current_task_and_closes` | The names of the page's parts |
| `test_artifact_details_open_from_the_summary` | The Run panel's five links are gone: Details has the same tabs, and the Checks panel opens the results |
| `test_run_panel_can_be_hidden_without_losing_the_conversation` | **Removed.** There is no Run panel |
| `test_live_composer_shows_the_recorded_model_and_step` | The step is in the line under the bar instead of the status line |
| `test_appearance_applies_at_once_and_survives_a_restart`, `test_settings` (default colors, damaged choice) | The new default colors |
| `test_without_projects_settings_offer_to_add_one` | The page without projects has its own button |
| `AppearanceCouplingTests` | Also checks the colors Streamlit uses on a dark base |
| `test_two_projects` (`Page`), `test_verification_workflow`, `test_ui_observations` (`Dashboard`) | The other project's button; "below" instead of "above"; the explanation is read where it is now |
| `test_dashboard_header` (`RegisteredProbe`, `NoProbe`), `tests/ui_probe_dashboard.py` | The probe opens the project first, reads no chat title, and also operates RockFlow, which opens the board |
| `example/self_update/` | The rehearsed request and patch, rewritten for the new top row; the list of page tests has the new module |
| `browser_accept`, `browser_continuity`, `browser_dashboard`, `browser_release`, `browser_reviews`, `browser_screenshot`, `workflow_audit.py` | Open the project first; the new places. The top row may take two lines on a 680 px window |

## New tests

| Test | Shows |
| --- | --- |
| `test_project_board.Records` | Each check row against a real run's records. Not run, unfinished, partial, of another version, waiting for approval, failed and skipped never look passed. What waits is counted in every chat. Damaged records stay on their own card. States, headline, time, preview |
| `test_project_board.Stopping` | Stop ends one project's task only, keeps the checkout, moves no branch, frees its place, and Continue finishes the work. A stop that arrives as a task ends does no harm |
| `test_project_board.Pages` | No, one, idle and broken projects; opening and switching with two tasks running; a message without a project, or from a page that is being left, sends nothing; Copy all on cards, board and project; Accept only inside the project |
| `test_project_board.Colors` | Every state is readable in every preset and accent |
| `browser_board` | In Chromium: unsent text over switching, refusal and sending; the help box and other text at 4.5:1 or better in four color choices; controls of 44 px, the focus ring and no overflow at 1440, 820 and 390 px |

## The independent review of the first part

A helper that had not written the code read the first complete version and ran its own probes. It found no weakened test and no
fault in the engine's side of Stop, in Accept or in the escaping of names. What it found, and what became of it:

| Finding | Now |
| --- | --- |
| Stopped between two checks, the panel called the first one's result the full run | It says "1 of 2 checks finished", and Checks is not done. A test failed before the fix |
| Before a change is ready, a run of only some tests, or one that reported none, looked like a full pass | It says so with a note |
| "Nothing needs you" while an older chat waited for an answer, or a finished change had a later question behind it | Both count, and are listed under **Also waiting for you** |
| A message sent in the moment the next project loads could go to that project | Nothing is sent, the page says so, and the text stays where it was typed. Buttons too |
| A request that failed before anything was recorded was missing from the board | Its card says why |
| One damaged record could take down every page | Only its own card says so |
| Reading files in a later step moved the bar back to Plan; "nothing to change" looked like a failure | Fixed |
| A Stop in the instant a check or model program is being started could leave it running, or keep a place in the check queue | Fixed: `core.py` and `capacity.py` on the performance branch, and the way Stop asks here. `test_stopping` stops at every such step |

## Not shown by these tests

- A live model, a private runner and a hosted notebook Preview. Try there: two projects at once, switch while both run, Stop one,
  Continue it; Copy all inside the Preview's frame; half-typed text on each page.
- Real figures. Do one real task, record it, and compare the numbers on the page with what you saw.
- A screen reader, and browsers other than Chromium.

A private adapter needs no change. A Stop waits until the adapter's call under way returns. A program an adapter starts through
`rockflow.core.capture` is ended at once.
