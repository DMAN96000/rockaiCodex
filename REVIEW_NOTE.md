# Review note: the project board and a dashboard for each project

- **Branch:** `review/rockflow-dashboard-dec27`, on `3db3ffe466e8b1b05acc48b438a58701790d51f3` of `review/rockflow-performance-dec27`.
- **Tested code commit:** `9fdfe3ed9706d6f6b98874ab5790d6bfa6e0364d`, tree `754118f57b968d4cb94450616b58f7957c0151f2`. Later commits change only `tests/browser_release.py`,
  `README.md`, `VERIFICATION.md` and this file, and merge `5cfc929`, the performance branch's final notes.
- **Status: READY FOR REVIEW.**
- Not merged, not deployed. Scripted model and fictional projects only. No live model, private runner or notebook host.
- The note of the performance branch is `REVIEW_NOTE.md` at `3db3ffe466e8b1b05acc48b438a58701790d51f3`.

## Tests on the code commit

| Command | Environment | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: |
| every test `unittest discover -s tests` finds | Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 | 1846 | 0 | 0 |
| seven `tests/browser_*.py` scripts in Chromium | same | 14 | 0 | 0 |

- Two of the 1846 were skipped at first because the test environment had no `wheel`. They passed once it was installed.
- The self-update rehearsal failed on the code commit: it still pressed a button that **Review and accept** no longer needs. The
  script was corrected in `125e83a` and passed when run again. No code of the page changed for it.
- The first full run also had one failure, in `test_subprocess_adapter`: two tests running side by side shared one temporary folder.
  With a folder for each it passes.
- The offline smoke and its check exit 0. The two demos and the conversation replay exit 2, as on the base: they stop at an approval.
- Not run on the final code: the whole suite on Python 3.13. There only `test_project_board.Records` and `.Stopping` ran: 21 passed.

## What changed

| File | Change |
| --- | --- |
| `rockflow/dashboard/app.py` | The board, the project page, the top row and the message box. The Run panel, its toggles and the chat title are gone |
| `rockflow/dashboard/board.py` (new) | What the pages say about a task: progress, the four checks, state, headline. Read from the records, no Streamlit |
| `rockflow/dashboard/drafts.py` (new) | Unsent text stays with its page. Kept in the browser page's memory only, gone after a reload |
| `style.css`, `appearance.css`, `theme.py`, `.streamlit/config.toml` | The new look, the RockFlow colors as the default, the fixed help box |
| `copy_button.py`, `setup_panel.py`, `view.py` | A short Copy all button; the setup button apart from its panel; two texts |
| `rockflow/workspace.py` | `TaskRunner.stop`, below |

`engine.py` and everything else outside `rockflow/dashboard` and `workspace.py` is untouched.

## Please look at this one: Stop is new behavior

RockFlow had no way to stop a running task from the page. `TaskRunner.stop` raises `KeyboardInterrupt` in that task's own thread, which
is what Ctrl+C does on the command line. The engine already handles it: the run is recorded as interrupted, its checkout is kept
and **Continue** takes it up. No branch moves. A model call that is under way is answered first, so stopping can take minutes; the
page says so. A message that still waits for its turn is taken back with the button that was already there.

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

## The independent review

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
| A Stop in the instant a check or model program is being started can leave that program running | **Open.** Ctrl+C has the same gap. Closing it means changing `core.py`, which this work leaves alone. The same instant can also keep a place in the check queue taken until a restart (read in the code, not reproduced) |

## Not shown by these tests

- A live model, a private runner and a hosted notebook Preview. Try there: two projects at once, switch while both run, Stop one,
  Continue it; Copy all inside the Preview's frame; half-typed text on each page.
- A screen reader, and browsers other than Chromium.

A private adapter needs no change. Stop reaches an adapter as `KeyboardInterrupt` after the call under way returns; an adapter that
catches `BaseException` would swallow it.
