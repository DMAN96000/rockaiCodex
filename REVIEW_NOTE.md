# Review note: one combined release

- **Branch:** `review/rockflow-combined-dec27`, from `00a20abbde09267069664699b89eb180b149e64f`. The one candidate to review.
- **Tested commit:** `6739ac08e84526dd28da247561c27667fc329911`, tree `fd51b8341050d7e72b74031de5b0c005fe8f5796`. The code is `b2297f7675a8c1eadef38512b2f406938f973427`; the tested commit adds only the offline helper made from it.
  Later commits change only documentation.
- **Status: waiting for review.** `e3ad44c2ebb9c19e6d7c17b4e18703e3ec1adefc`, the version before, has a GO for a bounded, disposable Studio
  trial only (comment 8243289567), with both options off, and stays the version for that trial. That GO does not cover this version. No GO for a
  merge, a deployment or Live. Not merged, not deployed. Scripted model and fictional projects only. No live model, private runner or notebook host.

## Since `e3ad44c`: each project shows its state, and work in progress moves

This replaces `e3ad44c` as the version to review. It changes only how the dashboard looks. No check, approval, review or record is touched, and `run_checks_after_yes` and `review_before_first_run` stay **off**.
The project owner asked for colors in the projects menu, and for something that moves while RockFlow works.

| Before | Now | Tests |
| --- | --- | --- |
| In the projects menu the name and the state ran together in one color | A mark, the name, and the state in smaller text at the end of the row. Green: ready to review or done. Yellow: needs you. Red: stopped or cannot start. A light ring that turns: working. An outline: nothing running, or waiting its turn. The cards, a project's title and the list beside it use the same marks | `test_every_state_has_its_mark_and_what_waits_for_the_person_comes_first`, `test_the_marks_of_real_records` |
| "Working", or a colored dot, stood still | A larger ring turns beside the current step. It stops with the work, and stands still when the page has lost RockFlow or when the computer is set to reduced motion | `tests/browser_marks.py`: the ring goes on through refreshes with the menu open, ends with a question, and is still in both other cases |
| (Found before publishing.) When the first record of a message arrived, the browser drew the ring anew and it jumped back once | The line above the ring has its own place, filled or not, so the ring stays the same one | `test_the_ring_goes_on_when_the_first_record_of_a_message_arrives`, for a new chat and for a follow-up. It failed before |

**Choices.**

- Working is not red, because red reads as broken, and not in the accent color, which can be close to yellow or red.
- A project that works while another of its tasks waits for an answer shows yellow, and says "Needs you, working".
- A project that works again after a stop shows the ring, not red. The new work is the answer to the stop, and red would hide that it goes on.
- "Done" is new: the newest chat has been answered or accepted. Before, it said "Nothing running".

**Review.** A reviewer without part in the work found that the ring was missing until the first record of a new chat, and stood beside the answer of the message before for up to two seconds after a follow-up. Both are fixed, with
`test_the_ring_is_there_from_the_moment_a_message_is_sent_and_never_beside_the_last_answer`, which failed before. A long state no longer squeezes a project's name.

**Limits.**

- The menu is drawn with the page. When another program changes a project's records while nothing runs here, the cards follow after a few seconds and the menu with the next click. That was so before.
- The colors are each theme's own readable ones. On light themes the yellow is a dark ocher.
- The page can tell that the connection is gone, not that a connected server hangs.

**The lost click on Details is explained.** `browser_continuity` failed about once in 36 runs. The test chose an older chat and pressed Details at once. The page still showed the newer chat, whose answer reads the same, so it pressed the
button of the chat that was being left. When the new page arrived before the browser had sent that press, the button was gone and the press with it. Recorded twice: the button pressed belonged to the other chat. A press on the page that is shown is not lost.
The test now waits until the chosen chat is shown and the other one is gone. What it checks is the same.

## Since `6f5ef11`: a new feature brings its own regression test

This replaces `6f5ef11` as the version to review. `run_checks_after_yes` and `review_before_first_run` stay **off**. No check, approval or review is eased.
The project owner asked for this: a project grows change by change, and each feature should leave a test that a later change can break.

Part of it was there: a fix already needed a test that fails before and passes after, new test files already joined the suite with Accept, and with `ask_about_tests` the owner was already asked what a test should expect.
A feature could still become ready with no test and without a word about it.

| Before | Now | Tests |
| --- | --- | --- |
| Nothing asked for a test of a feature | The planner and the implementer are told to bring one, to look first at the existing tests that name the changed modules, and to assert what was asked for. Existing test files open only through the project's own settings, as before | `test_an_early_feature_that_a_later_change_breaks_is_caught_by_its_own_test`: a made-up library app grows by two features, the third breaks the first, and only the first one's own test says so |
| A feature without a test was ready, silently | RockFlow asks for the missing test once, before the approval. It takes only new unittest modules that the project's discovery finds, that no check protects and that state the values the owner confirmed. It uses none of the corrections, and a reply that cannot be used leaves the change exactly as it was | `AskedOnce`: eleven kinds of unusable replies, a protected folder, few model calls left |
| | The page and the terminal have a line **Regression test** with each new test in plain words, or the sentence that the change brought none. That is no new stop | `test_growing_project.py` |
| | The reviewer says for each new test whether it would notice if the behavior broke. A test that passes on the original as well is not called a guard | the same file |

**Choices.**

- With `ask_about_tests` on, the missing test is asked for at the plan, so there is one question and it comes before any edit. Of the second plan only the test and its expected behavior are taken, and none of the first plan's behaviors may be missing from it.
- A confirmed behavior still has to be checked by the test. Only when nobody could write the test RockFlow itself had asked for, the change goes on, with the line and with the approval of the exact candidate.
- Changes of only looks, comments, docstrings, settings or prose are not asked for a test.

**Review.** A reviewer without part in the work attacked this twice, with 10 findings and then 7. The main ones: the extra request could turn a ready change into a blocked one, and could end in a protected folder with no way on. All are fixed with a test that failed before, except the limits below.

**Limits.**

- One browser test, `tests/browser_continuity.py`, failed in the full run of this version: a click on Details right after a saved chat was opened showed no drawer. Repeated, it passed 35 of 36 times here and 35 of 36 times on
  `6f5ef11`, where the same line failed. So it is older than this version (VERIFICATION.md lists it for earlier ones), and its cause is explained above. The other seven browser scripts passed.
- A new test that runs and does not pass, with a wrong expected value or a mistake of its own, stops the change like any failing test. It may be the feature that is wrong. Corrections and Continue work as before.
- Whether a test would notice a break is the reviewer's judgment, not proof.
- An existing test that already covers the feature but cannot even run on the original is not recognized. RockFlow then asks once for a test, and the line says that this change brought none.
- A project without a visible, mandatory unittest discovery is not asked for a test.

## Since `635c89e`: ready work from a long answer, and no lighter proof for captions

This replaces `635c89e` as the version to review. `run_checks_after_yes` and `review_before_first_run` stay **off**. Nothing is eased here. Both rules are stricter, and one lighter proof is taken out.

| Before | Now | Tests |
| --- | --- | --- |
| A change that an earlier version had already made ready from an answer over a length limit could still be accepted (Dot's first finding on `635c89e`) | The preview and Accept apply the same rule as every other route, to the change and to every change it stands on. The reason is shown, and patch, branch and record stay as they are. A fresh answer within the limits, with a new change and review of its own, is the way on. What was already accepted is left alone | `test_a_ready_option_of_an_answer_over_a_limit_is_not_accepted` is Dot's case; `test_a_ready_change_an_earlier_version_made_after_an_answer_over_a_limit_is_not_accepted` also has a revision on top. Both failed before. `test_what_was_already_accepted_from_such_an_answer_stays_accepted` |
| A caption with a number that is used only there could be moved, opened or not (second finding) | **Taken out:** the lighter proof for moving a caption with a value, into a tooltip too. Every such move needs the ordinary proof, times such as "Last refresh 10:40" included | `test_a_count_that_moves_needs_the_ordinary_proof_opened_or_not` runs Dot's case with Streamlit itself, opened and skipped, and failed before; `test_no_caption_with_a_value_moves` |
| A line across the page (`st.divider()`) was not looked at, so a caption, a table or a control could end up in another section | **Taken out as well:** anything that crosses a line, and a line that is added, moved or removed, needs the ordinary proof | `test_nothing_crosses_a_divider` |

A narrower rule, for captions that plainly show a time, was tried first. A reviewer without part in the work kept finding ways a number could pass through it, so the exception went instead of getting another patch.
The same reviewer found that work carried into another project was still accepted, as was work whose answer is damaged or gone. Both were there before this version and are fixed: `test_an_answer_that_cannot_be_read_again_counts_only_when_its_length_was_recorded`.
The tests in `tests/test_page_evidence.py` that moved a time into a tooltip now move a button into the sidebar. What they check is the same.

**Limits.**

- Moving a "Last refresh" text into a tooltip, an earlier example of a page change, is held again without a registered page check.
- Work that an earlier version carried over from another project is held even when its answer was short, because that version did not record the length. The request has to be sent again.
- An input, or a button whose press is not a step of its own, may still be moved past a caption with a number on the same side of a line.
- The last limit of the section below, on work an earlier version finished from a long answer, no longer holds.

## Since `b008c93`: tests the program could find, moved tables taken out, and long answers for reading only

This replaces `b008c93` as the version to review. `run_checks_after_yes` and `review_before_first_run` stay **off**. Nothing is eased here. One exception of `b008c93` is taken back.

| Before | Now | Tests |
| --- | --- | --- |
| A new test beside a page change could change what the program does, through a module of the program in a folder named `tests` (Dot's first finding) | Every module is read, and those of the tests that the program loads. The new test counts only when each folder that is listed, each program that is started and each module that is loaded is plainly elsewhere. What cannot be told holds it | `test_a_test_module_that_the_program_loads_is_part_of_the_program` is Dot's case; `test_a_new_file_the_program_could_find_is_logic` has the others |
| A moved table was accepted on a count of its rows (second finding) | The exception is out of this version. A table, or a caption whose number is also used elsewhere, stops as it did before `b008c93`, whatever the check reports. It may come back as a change of its own, once the check compares the identities, values and scope that are shown | `test_a_table_that_moves_is_held_whatever_the_check_reports`, `test_a_moved_table_or_caption_with_a_number_is_logic`, `test_a_record_of_a_moved_table_from_an_earlier_version_counts_no_more` |
| An answer with a text over its limit was marked valid and could be implemented (third finding) | It is shown whole, for reading only: `contract_validation` is `over_length`, no option has a button, and no route starts a change from it: typed, button, API, another project, revision, retry or resume. The answer says so and what to do: refresh, or a new chat where refresh cannot work. The length is measured on the text itself, so answers and candidates of `b008c93` are held too | `test_a_description_that_stays_too_long_is_shown_whole_and_no_option_can_be_implemented`, `test_an_answer_an_earlier_version_recorded_as_eligible_is_held_by_its_own_length`, `test_work_an_earlier_version_started_from_an_answer_over_a_limit_goes_on_no_further`, `test_an_answer_over_a_limit_is_read_and_refreshed_before_an_option_is_implemented`, `test_go_ahead_in_another_project_starts_nothing_from_an_answer_over_a_limit`, `test_an_answer_over_a_limit_about_a_candidate_keeps_it_and_revises_nothing`, `test_refresh_is_advised_only_where_it_can_work` |
| The first prompt did not state the limits of a description, summary, title, tradeoff or question | It states each, from the values that are checked | `test_the_prompt_states_the_limits_the_validator_enforces` |
| Ctrl+C or Stop while a text was being shortened lost the list of files that were read | It is kept, and Continue asks for the answer without reading again | `test_an_interruption_while_a_text_is_shortened_keeps_what_was_read` |

The limits, 3,000 characters for a description among them, are RockFlow's own, not the model's. So is four times the limit, up to which a text is shown whole.

Two reviewers without part in the work attacked it before the full run. The first form of the reach rule looked for names of calls one by one, and a reviewer found ordinary programs it missed: a folder passed to a function, `find` in a shell, a glob inside the
package, a page whose name looks like a test. The rule was then turned round, as in the table. The other reviewer found that work started by an earlier version from a long answer still went on, and that refresh lost the candidate the answer was about. All of these are cases in the tests now.

**Limits.**

- A page change with a new test is held more often than before: when the project starts other programs, lists a folder that is passed to it, or has a module that Python cannot read. Without the new test, or with a registered probe, it goes on as before.
- A name put together only while the program runs, a listing made inside another library, and programs that are not Python are not seen.
- An answer about a candidate that is refreshed describes the candidate. An option of it that starts from the project instead asks for one more refresh, as with any answer about a candidate.
- A finding of a long answer may still stand in the project's notes, marked as not verified.
- A candidate that an earlier version finished from a long answer can still be accepted by its owner. It was checked and reviewed; it cannot be revised.

## Since `714d275`: Dot's three findings, a table that moves once it was seen, and an answer that is a little too long

This replaces `714d275` as the version to review. `run_checks_after_yes` and `review_before_first_run` stay **off**.

**One more check is eased, with the owner's approval of 30 December 2026.** A table, or a caption that shows a number, may stand elsewhere on the page and be accepted without a registered probe, only when RockFlow opened the page
before and after, saw it at another place showing the same, and the independent review agreed. The owner still accepts it, and the first thing to try is to look at the heading and the numbers. This is the first thing to review.

| Before | Now | Tests |
| --- | --- | --- |
| A page change could bring a data file that the program reads too. Both versions were given it, so no check showed that a price changed (Dot's first finding on `714d275`) | A page change brings no new files but test modules, with their made-up data written in them. A new test module is held too when the program names it or goes through folders where it could find it. Acceptance reads this again from Git | `test_new_check_data_that_the_program_reads_is_logic` with both of Dot's cases, `test_a_new_file_the_program_could_find_is_logic`. Both failed before |
| A changed record could make Undo put back another state than the one shown (second finding) | The earlier commit must be the one written down in the run's events when it was accepted, and lie in its history. The confirmation names the commit and the tree that were shown | `test_a_record_that_names_another_earlier_state_is_refused`, `test_only_what_was_written_down_when_it_was_accepted_counts`, `test_what_was_shown_is_what_is_undone` |
| White text on a white page passed as a new look (third finding) | Colours are compared whatever their spelling. Text that stood out 3:1 from its background must still do so, and other text must not get worse, also under `@media`, for hover and for what stands inside | `test_text_that_can_no_longer_be_read_is_not_a_new_look` |
| A moved table or number caption was always held | The rule above. The source must show the same value, in the same case, with no step, computed value or unit passed, under its own heading or none, and everything else under the heading it had | `test_a_table_moves_when_rockflow_saw_it_and_the_review_agrees`, `test_a_table_that_moves_without_being_seen_or_agreed_is_held`, `test_a_moved_table_or_caption_that_is_not_the_same_or_in_the_right_place_is_logic` |
| A read-only answer with one text a little over its length limit was asked to shorten it once. When it was still too long, the whole answer was thrown away (seen in real use) | The request gives the current length and a target of 80% of the limit, then once more 60%. After that the text is shown whole, up to four times its limit, and the answer says that it is longer than usual. Nothing is cut. What decides an option is as strict as before | `test_text_that_is_still_too_long_gets_one_more_try_for_that_field_alone`, `test_a_description_that_stays_too_long_is_shown_whole_and_the_option_keeps_its_rules`, `test_a_limitation_that_stays_too_long_is_kept_beside_what_was_shortened`, `test_without_a_call_left_text_that_is_only_too_long_is_shown_whole` `test_a_repair_that_fails_in_any_way_leaves_the_whole_text` all failed before; `test_text_beside_a_wrong_field_is_never_kept` holds the rest strict |
| A stop on the format of an answer did not say that its reading was kept | It says so, and Continue starts from the files that were read, as it did | `test_continue_after_an_unusable_answer_starts_from_what_was_read` |

A first version of the data fix judged whether a program could read a new data file. A reviewer without part in it found ordinary programs it missed and ordinary names it held, so data files are now left out altogether. The same reviewer
found that a record could still name an earlier commit of the same chain of revisions, and colours that dark mode, hover or a surrounding card hid. These are fixed and tested. A second reviewer attacked the move rule: in two rounds it found moves that
the first form let through, such as a heading in a container that then stood over the next item, a table put between an input and its words, a unit left without its table, and the last heading of a function over what follows its call. All are held now
and are cases in the tests. It also found ways a program could still reach a new test (its own walk through folders, copying them, starting another program) and text that only the old background made readable. These are fixed too.

**A decision on length limits, for Dot to judge.** The limit of a description, summary, title, tradeoff, question or qualification is about readability. Eligibility never reads its length. So after two tries the text stands, rather than cutting it or losing
the analysis. Claims, citations, targets, blockers, required results and supports keep their limits and are never repaired or kept this way. An empty field still stops. The second try is one call beyond `invalid_responses`, within the call limits. A third reviewer found that the first wording could reach an option of a later report of the same run, that an unusable repair still lost the answer, and that the note was missing in the terminal; all are fixed, each with a test that failed before. Four tests that expected a stop for text that is only too long now use text over four times the limit.

**Limits.**

- An option with very long text may be too large to implement. RockFlow then says to ask for a shorter answer first.
- A program that goes through folders whose place RockFlow cannot tell holds a new test beside a page change, even when it would never reach it. The change then needs a registered probe as before.
- A path put together only while the program runs, and programs that are not Python, are not searched for a new test module.
- A move that passes a step of the program, or that puts a table under another section's heading, is still held.
- Colours are judged from the style sheet and the Streamlit theme. What a page puts behind a text in other ways is for the person to see.

## Since `b72f0c8`: the message box, page changes that bring their own check, and Undo

This replaces `b72f0c8` as the version to review. `run_checks_after_yes` and `review_before_first_run` stay **off**.

**One rule for proof changed, with the owner's approval of 29 December 2026, 11:40 PM Eastern.** It is one widening, and it is the first thing to review.
A change to how a page looks or what a person clicks, when RockFlow could not open the page, may reach Ready on passing tests plus the second model's review. The owner still
approves it and tries it. The owner's approval does not cover logic, data, calculations or mappings. Their rules are as strict as before.

| Before | Now | Tests |
| --- | --- | --- |
| A page change in a project without a registered UI probe stopped before planning and asked for a registration | The implementer writes the declared check itself, with made-up data. It runs on the original and on the candidate, and the independent review must confirm that it shows the request. A wrong check is corrected once within the normal limit | `tests/test_page_evidence.py`, also with Streamlit's own `AppTest` |
| When the page could not be opened, nothing could be accepted | The rule above. The result says that the page was not opened and lists what to click and what should happen | `test_a_page_that_cannot_be_opened_needs_tests_and_the_review` |
| | `rockflow/page_changes.py` sorts page from logic by both versions' parsed source. What is unclear is logic. A change that mixes both is held, whatever tests come with it. Acceptance sorts it again from Git | `tests/test_page_changes.py`, `test_a_test_beside_it_does_not_cover_the_logic`, `test_a_changed_record_is_never_accepted` |
| "Do not make any edits" held in neither a request nor a reply, while "do not make any changes" did (Dot's finding on `b72f0c8`) | Both rules share one list of words: changes, edits and modifications, also "a change" and "any more". A named object, such as "any edits to the API", stays part of a change request | `test_every_word_for_a_change_holds_alike`, `test_a_reply_that_asks_for_no_change_is_kept_whatever_routing_says`, `test_a_hold_after_continue_starts_nothing`. Each failed before |
| A stop for want of a UI check spoke of configuration | It says in everyday words what is unproven and that the change is kept | `held` in `tests/test_page_evidence.py` |
| A log line with its time inside a unittest result line hid the result, as Streamlit prints for every page test | The result is read | `test_a_log_line_with_its_time_does_not_hide_the_status_after_it` |
| The message box took much of the page | It is one line. A click opens it over the page, a click outside closes it and keeps the text. While RockFlow works it says so in that line | `tests/browser_message_box.py`, at 1440, 820 and 390 pixels |
| Attach PNG, Reviews and Set up regression testing stood in a row | The first two are icons beside the gear, with a tooltip and a name for screen readers. The setup is offered only on a task whose stop names it, and while a begun setup waits | the same, `tests/test_regression_setup.py` |
| An accepted change could only be taken back by another request | **Undo this change** puts back the exact tree the branch had before it, as one new commit. It shows the files, asks once, and is refused with the reason when newer changes are on top, the folder is not clean or another branch is open. An interruption is finished from what the branch holds. RockFlow's own source is refused | `tests/test_undo.py`, two tests in `tests/test_dashboard_app.py` |
| A large request was planned without a word | One sentence suggests smaller requests at six files, or at four with the page and the code behind it. It stops nothing | `tests/test_correction_limit.py` |
| After the tries ran out, the stop named only Continue | It names the simplest next step for what kept failing | the same |
| A new test that waits for a log line (`assertLogs`) never counted, because Python reports that failure from its own file | The failure belongs to the line of the test that asked, as for a mock's assertion since `d7c6b62` | `test_a_log_line_the_test_waits_for`. It failed before |
| Two stops for want of a test spoke of regression cases and probes | They say that nothing shows yet that the change works, and what to answer | `tests/test_dashboard_app.py` |

**What counts as the page** is a short list, and everything else is logic (INTEGRATION.md, "A page change without a probe"). Every step of the program must be the same, in the same order. Only this may differ: a button's name,
tooltip and look; the place of a button, of an input whose name tells it apart and of a caption that says itself what its value is, under the same words; new columns for these; and colours, borders, padding and fonts. That a check
opened the page does not widen the list.

The page check is asked for only where the request names something on a page. "Move the search into its own module" brings none.

A reviewer without part in the change attacked this sorting four times with real runs. The first two versions listed what was forbidden, and each round found new cases: exchanged "Saved" and "Not saved", tables under each
other's heading, a secret shown before the step that checks who is asking, a deleted error message. The third still allowed other words beside values. The fourth allowed more when a check had opened the page, and RockFlow cannot
prove what a check looked at. The list above is the answer: it only takes away from what the fourth round saw. Each case has a test, and all the reviewer's scripts were run again on it: nothing harmful passes, except new names and
tooltips of buttons, which are the reviewer's and the owner's to judge.

A reviewer attacked Undo twice, the second time by stopping the process after each of its 51 steps. No work was lost in any case. What the reviewer found is fixed and tested: an undo interrupted after the branch moved stayed
unrecorded, the page did not say that the folder was unfinished, a change whose contents cannot be shown could not be undone, and the list of confirmed behaviors was wrong after going back to an earlier one.

**Limits.**

- A new name or tooltip of a button is the page: "Delete all" renamed "Refresh" is sorted as a page change. The reviewer and the person see it.
- The list is short on purpose. Other words, or a table that moves, count as logic. Without a registered probe such a change can still be held, and it says so in everyday words.
- Also when the change's own check opened both versions and saw the requested move, a table, or a caption that leaves its heading, is held. Easing this is the owner's decision and has not been asked for here.
- Undo restores files in the project, not data the program wrote meanwhile. An undone change still counts as accepted in the results. It reads the run by project, branch and exact trees, so settings edited since do not prevent it. Putting the accepted commit back by hand after an undo does not offer Undo again.
- Only Streamlit pages imported by one name are read. Other pages are logic.
- A project test that prints a line shaped like Streamlit's log and then `ok` can make its own skipped result read as passed. A line shaped like Python's own log could do so before.
- A reload of the browser loses text and a screenshot that were not sent. RockFlow's own redraws keep them.
- The sample of the self-update rehearsal now moves the model menu, because Reviews is already in the top bar.

## Since `208fe9c`: a hold in a reply, the text color, and the offline helper

This answers your comment 8208861923 and replaces `208fe9c` as the version to review. `208fe9c` itself is unchanged. `run_checks_after_yes` and `review_before_first_run` stay **off**.

| Before, on `208fe9c` | Now | Tests |
| --- | --- | --- |
| "Analysis only." or "Do not change anything." as a reply to "Which total?" still reached plan and implement when sorting said change | the reply decides, before any model is asked. The answer that follows offers no button | `test_a_reply_that_asks_for_no_change_is_kept_whatever_routing_says` |
| "No changes, please." was no hold | it is, as a sentence of its own. "No other changes", "no changes to page.py" and quoted text are not | `test_no_changes_please_in_the_request_itself_starts_none` |
| The same reply to a question during a change (plain, expected behavior, added files, runs), or after `continue:`, went to the model | nothing is written, no model is asked, and the question stays | `test_a_hold_in_reply_to_a_question_during_the_change_writes_nothing`, `..._to_what_should_be_expected_plans_nothing`, `..._after_continue_starts_nothing` |
| The text had the theme's color only | Settings > Appearance has a text color beside the background and the accent, for all text and the copy buttons. It is moved only as far as reading needs, and can be taken back. Without a pick nothing looks different | `AppearanceTests` in `tests/test_settings.py`, `tests/test_dashboard_app.py`, `tests/browser_board.py` |
| The offline helper merged from the foundation `d821c53` only. A checkout of `ea0fb3f` without its history and with one own line ended in 26 conflicts | it carries every released version, finds the one the checkout is built on, prints it and merges from there | `InstalledVersions` and `test_copies_of_released_versions_with_local_edits` in `tests/test_offline_integration.py` |

**The helper in more detail.** The version comes from the checkout's history and from its files, whichever is newer. It stops when too few files fit any version. A file that is exactly as in another version is
merged from that one and named. A file nearer to another version, where the two give different results, is named and left to the person. So are local removals, retired files and
older text put back on purpose. No option changed. The checkout is still only read, and the same smoke and 192 targeted tests run after a merge.

**Limits.**

- A hold is still read from words. "No changes." or "Do not change it." without quotes counts as one, also when it was meant as the text of a label or as the answer to "Should page.py change too?". It costs a reworded reply.
- A dashboard put back to an earlier version cannot read a saved text color. It then shows its default colors and says why.
- In an older file, an edit on a line that the public text later removed looks the same as an own added line. It stays, and the helper does not name it.
- The helper does not follow local renames.

- Quoted text with a hold in it, such as `Show "Saved. No changes." after a save.`, is taken for a hold, as before. So is a correction like "2: Shipping stays 5, do not change it".

A reviewer without part in the change looked at the helper twice and at the rest twice. In the helper they found, among others, a public change dropped without a word where Git writes other line
endings, and a missing file that a second commit after a resolution let through. In the rest: a hold after `continue:` and in reply to the expected-behavior question reached the model. These are fixed
with tests. What they left is in the limits. The last wordings added after their report ("until I say so", "Yes but analysis only") had no further review.

## Since `14ebf78`: the wording you found, requests taken for questions, and the order of the projects

This answers your comment 8205140364. `14ebf78` itself is unchanged. `run_checks_after_yes` and `review_before_first_run` stay **off**.

| Before, on `14ebf78` | Now | Tests |
| --- | --- | --- |
| "Show expected behavior first." and "Before editing orders.py, show me the expected behavior." were not recognized: code was staged before any behavior was confirmed | both count, and so do further ordinary forms: lower case, as the end of a sentence, "before editing", another verb, a file without an extension. Negated, quoted and most page wording does not | `AskedToSee` in `tests/test_behavior_questions.py` |
| The first sorting could take such a request for a question. It ended as an answer with nothing to say yes to | sorting is told that it asks for a change, and an answer is sent back once. If it comes again, the owner is asked what should change | the same |
| The projects were listed as registered | by latest activity, on the board and in every menu. Those without any stay last. The order is made when a page is opened and then stays | `Pages` in `tests/test_project_board.py` |

**What sorting still leaves an answer:** "Analysis only", in the request or in a reply; a message that asks or wants something explained, when sorting says so twice; a project with `ask_about_tests` off.
No new way to write: a change that starts this way has every gate of any other change, and no code before the yes.

**Limits.**

- It is still read from words. Unusual wording can be missed. More wordings are recognized now, so one question too many is more likely than before.
- A request with a screenshot is read-only feedback, as before, whatever its words are.
- Activity is what the dashboard started: a message, its run or an acceptance. Work from the command line does not move a project.

A reviewer without part in the change found eight points in it, two of high weight: a reply of "Analysis only" could be turned into a change, and the sorting rule also held where the project has these
questions off. All but one are fixed, with tests. What stays: two page wordings that lead to one question too many. The fixes had no further review.

## Since `4dfc78e`: your two follow-ups, and less sent in long chats and corrections

This answers your comment 8201653492. `4dfc78e` itself is unchanged. `run_checks_after_yes` and `review_before_first_run` stay **off**.

| Before, on `4dfc78e` | Now | Tests |
| --- | --- | --- |
| **1.** After the command of a plan had changed and was shown again, the first saved reply approved it | the approval and the button name the digest of the command shown. Any other reply is refused, runs nothing and shows the current command. The approvals of a removed test and of a protected expectation do the same | `tests/test_plan_runs.py`, `OneCommand` |
| **2.** "Show expected behavior before coding" was dropped when the plan had no behavior row | such a plan is refused, and no implementation call is made before the yes. It holds without a planned test, for a behavior confirmed in another request, for words in a later answer, and with a part already staged | `AskedToSee` in `tests/test_behavior_questions.py` |
| A question that went on with a whole answer searched for everything again | starts with the files that answer cites, read now | `tests/test_continuity.py` |
| A correction of a new file carried its text twice, and all passing tests of a failed run | the text once; passing tests as a count, every failure whole | `NewFiles`, `FailedRuns` in `tests/test_context_efficiency.py` |
| A blank at the end of a line or file stopped a finished change at its last step with "Git diff exited 2" | the lines are named and corrected before anything runs. This is asked once and uses no correction. Windows line endings are named as the cause | `UntidyLines` |

**What it saves** (`example/performance/`, scripted model, bytes, no statement about billing):

| Scenario | Calls before | after | Bytes sent before | after |
| --- | ---: | ---: | ---: | ---: |
| B01 Small change in one file | 6 | 6 | 44,461 | 44,200 |
| B02 Small change in a large repository | 7 | 7 | 84,182 | 83,834 |
| B03 Investigation and a follow-up | 12 | 12 | 199,017 | 199,017 |
| B04 Two projects at once | 12 | 12 | 88,915 | 88,393 |
| B05 Interrupted check | 1 | 1 | 8,377 | 8,377 |
| B06 Rendered page | 6 | 6 | 46,317 | 46,056 |
| B07 Context, output, rate and time limits | 31 | 31 | 327,504 | 326,721 |
| B12 A chat that comes back to its earlier answers (new) | 22 | 14 | 409,324 | 232,643 |
| B13 Three corrections of a large new file (new) | 8 | 8 | 229,801 | 177,210 |

The first seven scenarios were lean already: what they send is mostly the fixed instructions, and that did not change apart from a shorter text about planned runs. The gain is in the two
that are new, a chat that comes back to its earlier answers and repeated corrections of a large new file. B13 is wrong when the failure is withheld from the implementer, so a smaller number there
is not lost evidence.

**Limits.**

- Whether a request asks to see the behavior first is read from its words. Unusual wording can be missed, and one question too many is possible.
- With `ask_about_tests` off, such words are not held to: the project leaves these questions out.
- A behavior shown without a planned test is checked by the project's own checks and the review, not by a test of its own. The question says so. The proof that a fix needs is unchanged.
- An approval typed from an earlier version for a change with a command is refused once, with the reply to send instead.
- One existing test's fixture lost a blank at the end of a line, because such a line is now corrected earlier. No assertion changed.
- Scripted model and fictional projects only.

Two reviewers without part in the change read it. One found that a file supplied by RockFlow counted as reading a change that lies outside the supplied part, which would have loosened a check of this branch,
and nine smaller faults. The other found no way to run a command that was not shown with its approval, and eight faults in the second follow-up, two of high weight. All are fixed, with tests for those that change behavior. The fixes had
no further review.

## Since `c586642`: kept work, what a plan cannot run, and a next step at every stop

This answers your comments 8185716349 and 8185830860 and three gaps the owner named after reading `c586642`. `c586642` itself is unchanged. Regression rules, approvals and the
independent review are as strict as before. `run_checks_after_yes` and `review_before_first_run` stay **off** (your answer (c)).

| Before, on `c586642` | Now | Tests |
| --- | --- | --- |
| `continue <run ID>` in a chat found nothing or offered others; nothing listed the kept work | takes up exactly that run or says why not; the list also has the runs that cannot be checked again, with the reason and the patch export | `tests/test_kept_work.py` |
| A plan could promise a run nothing configured can do, and nobody noticed | said before any edit, with two choices; the reviewer is told what was agreed. A missing declared input or program stops before edits too | `tests/test_plan_runs.py` |
| Nothing could run a program of the project on its real input | one named command, on the exact approved change, shown in the approval, with a time limit and bounded output for the reviewer | `tests/test_plan_runs.py`, `OneCommand` |
| An option whose target moved could only be asked for again | carried over when neither its files nor its evidence changed; checks, approval and review are made again | `tests/test_next_step.py` |
| A conflicting line on the target led straight to a new implementation | stops first and names the files; nothing is made again without **rebuild it** | `AConflictIsDecidedFirst` |
| The repeat stop did not name the finding | names it and the one step: `continue: <decision>`, which approves nothing | `TheRepeatStop` |
| "An evaluation to prepare" was a dead end | has the message ready to send | `AnEvaluation` |
| Correcting one of several scenarios asked about meant writing the answer to all again | `2: it should be 10` or **Correct 2** changes that one; the others stay as they were, and all are asked about again. Nothing kept counts as confirmed | `CorrectOne` in `tests/test_behavior_questions.py` |
| A stop did not say whether the application, the setup, this host or a model reply is the cause | says so where the record shows it, and nothing where it does not | `WhereTheCauseIs` |
| The output of a run was not there when the review's findings were corrected | the implementer gets it with the findings, bounded as for the reviewer | `test_a_correction_after_the_review_gets_the_output_too` |
| "What it took" said that tokens were not recorded although some calls reported them | shows at least what was reported, and by how many calls | `tests/test_outcomes.py` |
| The page had a button to all projects beside the project's name | the copy button is there now; the title RockFlow goes to all projects, by keyboard too, and says so when read out | `tests/browser_dashboard.py` |
| "Don't rethink the report" got rethink guidance, a quoted phrase too | neither does; a direct wish still does | `WhichGuidance` |

**Please also check realistic sessions of several steps**, not only the unit tests: a run that was interrupted, a review that failed, a correction that follows, a host that cannot run
something, and a context that grows over many turns. The candidate and its evidence should survive each of them, with no safeguard looser than before.

**Context and tokens are the next version, not this one.** It will be measured before and after with the seven scenarios of `example/performance/`.

The known-input test uses an invented ledger of over 14,000 rows. Its total cannot be guessed from an excerpt, and the reviewer gets it from the command's own output.

**Limits.**

- **The command is not contained.** It has the account's access, as the project's tests do. "Read only" in a plan is no boundary. The approval says so.
- Only the built-in local runner runs a command, only a Python file of the project, one per plan. With another runner the step counts as not covered, and the person is asked.
- Steps are recognized by wording. One can be missed, and one can be asked about without need.
- Missing inputs are found when a plan names them, or a check has them after an option such as `--input` or among its protected files, not when a program opens them by itself.
- To add a check, settings are edited and the request is sent again: a run belongs to the settings it started with.
- Whether an option still holds on a moved target is judged by the files its findings cite. A change elsewhere can still matter, so the reviewer is told the change was carried over.
- A program that gives no result is started again only by the owner's Continue, under the same approval of the same change.
- Scripted model and fictional projects only.

A reviewer without part in the change read it twice, on fictional projects. The first reading found two faults of high weight (a plan with a run could take no further file; a decision after a stop
ended a request with stated examples), seven of medium and seven of low weight. The second read the fixes and the later additions and found one more of high weight: free words after a stop could leave
a proof credited for examples they had changed. Such words are now refused for a request with stated examples. Three of medium and six of low weight came with it. They are fixed with tests that failed before, except these:

- A program without a result can be started again by Continue, as said above.
- A correction sent from a field of the page is checked against its question on the page only. If the question changes in that moment, the words answer the new one, which is then shown again before anything counts.
- "Which tasks are unfinished?" lists the kept work.

The fixes after the second reading had no further review. The reviewer found no way that runs a command or a test without the approval of exactly that tree and command.

## Since `4ae8cdb`: a finished candidate with fewer stops

The owner met this at work: the tests passed, the review found two things that could be corrected, the run stood still, and a new chat could not take the
work up. It is reproduced here with a fictional shop, scripted model replies and real Git, test runs, approvals and Accept.

| Journey | `3d45147` (the code of `4ae8cdb`) | This version |
| --- | --- | --- |
| One failed test, then two findings, `corrections: 1` | stops, blocked, both findings open | corrects both by itself, tested and reviewed again, Ready |
| A stalled run, then a new chat about it | plans from the beginning, the stalled candidate is not mentioned | offers it with both findings; on `continue` the same candidate goes to Ready without a new plan |
| One failed test and one finding, `corrections: 4`: stops for the person | 4: one about behavior, three approvals before a test run | 4, or **1** with `review_before_first_run` on |

The first two rows are `tests/test_stalled_review.py`, which runs unchanged on both versions: both tests fail there and pass here. With corrections left, a finding was already
corrected by itself before. That part is not new.

- **A, B. Corrections** (`_may_correct`): when failed tests used the corrections up, the first finding about a candidate whose checks passed gets one of its own. A second one does not,
  and `corrections: 0` stays none.
- **C. A new chat** (`rockflow/unfinished.py`): only its first message, only the same project, at most three changes, never silently. `continue` is a revalidation: a new run under the earlier
  request, with every check, review and approval made again. The earlier run and chat stay as they are.
- **D. Look first** (`rockflow/looking.py`): a question that calls data missing goes back once while files that may hold it are unread, and otherwise says where was looked.
  **A committed SQLite file could not be read at all**, even when `local_read` named it: it was "Binary file" to RockFlow. Now it is read at the pinned revision from a temporary copy, only when
  `local_read` names it. A model gets the schema, 25 rows, the number of rows and columns it can choose by name. It cannot send SQL, so it still runs no query of its own. A database that is not
  approved, or an `.xlsx`, is said to be there, with what would open it. Tests: `tests/test_explorer.py`.
- **E. `review_before_first_run`** (`rockflow/first_run.py`): **off by default and on nowhere.** Off, the settings a run records are the same as before.

**Question for Dot, about E, answered in comment 8185716349: (c), it stays off.** The question was: may a project's owner turn this on? Comment 8143916680 refused automatic approval of new code. This is meant as something else, and it does not go on
before you clear it and the owner agrees. A candidate runs without the person only when both are clear:

1. A fixed screen by the engine: an allow list for changed code, the imports of the whole file and of every project file it needs, UTF-8 only, no existing or protected test. It stops often:
   any file that needs `os`, `pathlib` or an installed package still asks.
2. One call of the review model on exactly that tree, apart from the implementer. It opens every changed file. An unusable or failed review is not clear.

The result is bound to run, project, base, tree, difference and checks. Tests, the independent review after them and Accept are unchanged. **Its limit: it is no sandbox.** The tests run with the
account's access, and code written to deceive can pass both. In each of four rounds our own reviewer found ways past the screen. Those reported are closed and tested, the last ones without another review. Expect more. Options: (a) clear it for disposable copies first, (b) clear it as it is, (c) keep it off until there is a real sandbox.
My pick is (a), only for copies without credentials or live data, and (c) for everything else.

**Also please look at:** wrong offers in a new chat, and business questions that are taken for a request for data. Both are recognized by words.

A reviewer without part in the change read it in three rounds. Outside E: no fault of high weight, four of medium weight in the code and one in a test, all fixed. A failed `continue` could turn a question into a
change, the look-first correction could end a run, a damaged record broke new chats, and the last call was not kept for the question. For E: the ways past the screen above. A fourth reading, of the database part, found two
faults of high weight (one crafted file could crash a run, another could keep it counting rows without end), two of medium and four of low weight, and one more way past E's screen. All are fixed with
tests that failed before; those fixes had no further review. The reviewer did
not run the full suite, a real model, weekly runs or stacked candidates with E.


## Since `ea0fb3f`: rethink a workflow, rethink a report

The owner asked for RockFlow to be creative enough to reimagine how work is done, mostly workflows and reporting. The change is two guidance
texts for an analysis (`rockflow/guidance.py`), their choice, tests and documentation. Nothing else differs from `ea0fb3f`.

- An answer has three options that differ in kind: a small fix, a redesign, and dropping the step or the report. The recommended one has a worked example
  that is called invented, and a trial that can start by hand. What the user tells in the chat is used as their account.
- No evidence, permission or acceptance rule changed. A change still needs a finding that cites a file and is not an assumption. A model that
  calls the account an observation and cites a file it did read is not caught by the engine, as before.
- **Trial:** [design/rethink-trial.md](design/rethink-trial.md). On new cases both blind judges preferred the answer with the shipped text in 16 of 16
  pairs, with a stronger and a weaker model. An earlier draft lost to no text with the stronger model and was rewritten. Agents stood in for the
  models: no private runner took part.
- A request that mentions rethinking no longer switches guidance off by accident: only the name declines one of these texts.
  Declining one text still declines all, unless another is asked for by name.

**Please look at:** the wording of the two texts, and whether a change request could be read as a request to rethink (none was in 32 messages).
Your GO for `ea0fb3f` does not cover this version. The owner's trial steps stay pinned to `ea0fb3f`.

A reviewer without part in the change read it in three rounds: no fault of high weight, two of medium and ten of low weight. All but two are fixed.
Left as they are, both only when the model that chooses a text fails or names none: "There is no reason to rethink the report" still picks the
report text, and "Instead of patching it rethink the report" picks none. The reviewer did not run the full suite or use a real model.

## Since the earlier version `271cc1d`

`271cc1ded45d6922fb38aaaa4ec2efb2fce4b4d2` is superseded and not recommended: it has the refusal gap below. Its GO for a disposable Studio copy
(comment 8146117741) is history. This version adds the four points you deferred, at the owner's word, and closes that gap. Tests: `tests/test_connection_limits.py`.

**Your no-go on `ac03ae7` (comment 8148106729).** A review that came back with the finish reason `refusal` beside a whole passing verdict made a change
eligible. Now a reply the model declined, or a filter ended, is refused before its status or its text is read: one call, no retry, not eligible, also with
503 or 429 beside it. The engine holds an adapter that does not use the built-in runner to the same rule. A `cancelled` reply may have been stopped by a person: it is never used, and it
is asked again only when the provider names a temporary cause of its own, such as `overloaded_error` (your comment 8148276316). A status alone is not enough.
Finish reasons are compared without case, spaces, `-` and `_`, and without a name before a dot (`FinishReason.SAFETY`). A runner that reported success and then exited with an error stopped with a `KeyError`; it now names the exit code. Tests:
`Recovery` in `tests/test_transient_recovery.py`. `271cc1d` has the refusal gap too: it is inherited. A finish reason RockFlow does not know is named in the
diagnostics and stops nothing, as before.

| Point | Now | Files |
| --- | --- | --- |
| Request size with an image | A connection may state `max_sent_bytes`. The request is measured as it is sent: the context as text inside it, the image as base64. Too large: never sent, never repeated, with its size and the limit named. Older source is left out first. A provider's own "too large" ends the request the same way. Without a stated limit none is assumed | `rockflow/subprocess_adapter.py`, `rockflow/model.py`, `rockflow/engine.py` |
| A stream that ends in an error | An error beside `success: true`, or a finish reason such as `error`, `cancelled` or `incomplete`, is a failed call. Nothing of the text is used. A temporary status with it is retried as before | `rockflow/subprocess_adapter.py`, `rockflow/troubleshooting.py` |
| One pace for one endpoint | Requests share a provider's stated wait and remaining quota by the adapter, the options that make the connection and the model identifier, not by the name in Settings. A limit stated for one name holds for its other name on the same connection. `limit_group` joins connections of one account. Nothing else is joined, and no provider limit is guessed | `rockflow/capacity.py`, `rockflow/model.py`, `rockflow/workspace.py` |
| What a model test shows | Text, JSON answers and images are said apart as shown to work, not working or not tested. Images are asked about only where the connection is set up for them, with a generated picture whose colours the model has to name. Provider limits are "unknown" unless reported | `rockflow/model.py`, `rockflow/configure.py`, `rockflow/dashboard/settings_page.py` |

**Please look at these.**

- A status such as 503 beside `success: true`, without an error, still counts as an answer. An existing test holds that on purpose
  (`test_an_answer_that_carries_a_transient_status_is_an_answer`): it can be the status of an earlier attempt the runner made itself.
- A runner that reports a cut stream as `success` and `complete` without an error cannot be caught here. The runner's contract says so.
- **For private runners:** `error` must be empty for a whole reply. A runner that always puts a word there, such as "none", now fails.
- JSON answers are what RockFlow asks for in words. A provider's own schema-bound output is neither used nor tested.

A reviewer without part in the code read the four points in three rounds and the change for your no-go in two more. They found no fault of high weight, five of
medium and sixteen of low weight, and most were reproduced. All but one are fixed. Left as it is: a status 429 with a short stated wait beside a permanent error code is
still read as a rate limit, as before this version. The last fix, for `FinishReason.SAFETY`, came after their last round. They did not run the full suite, open
the Settings page or use a real provider.

## Before that: since `606cbbe`

`git diff ef69c91..2079227` is the whole change. It was built on the owner's word; the owner decided the points marked *owner*.

**Your no-go on `606cbbe` (comment 8139367402), point by point:**

| Finding | Now | Files |
| --- | --- | --- |
| 1. A regression only a test nobody ran would find reached eligibility | Your answer 1B (comment 8139704852) is built. Such a change is held, kept and never committed, and no reply passes over it. An optional check for every change that covers the files runs by itself. Otherwise the page offers the smallest check for exactly these tests, tries it on the original, saves it only if it passes there, and checks the same candidate again with a new approval and review. What pytest ran is read from its own closing list; tests left out by a selection or a setting count as not run | `rockflow/check_setup.py` (`holds_tests`, `unrun`, `completing`), `rockflow/configure.py` (`add_missing_check`), `rockflow/engine.py` |
| 2. No bound decision for a file staged by hand | Continue asks about exactly those files, bound to run, project, base, plan and candidate. A yes adds them to the same run; the new candidate gets its own approval, checks and review. No, another answer, a changed candidate, a second file and a file no plan may name are tested in `ChangedCandidate` | `rockflow/engine.py` (`_ask_unplanned`, `_answer_unplanned`) |
| 3. A stale Trash click stopped newer work, and a chat was marked while its task ended | Trash refuses a chat whose task runs, stops or waits, and a chat that has a newer turn than the page showed. Stop is its own step, and it too is only for the task the page showed | `rockflow/workspace.py` (`trash`, `idle`, `stop`), `rockflow/dashboard/app.py` |

Tests: `tests/test_unrun_tests.py`, `tests/test_resume_blocked.py`, `tests/test_trash.py`.

**What point 1 means in practice.** A project with test files that no check runs is held until a check covers them. If pytest is not installed for the
project's Python, a file fails on the original, or every test of an uncovered file is skipped, the owner has to repair that or set up a check in
Settings. A candidate built on another unaccepted one cannot be checked again: its patch can be exported. Adding a check changes the settings, so other
open chats of that project become read-only. Not seen: tests a program makes while it runs, or takes from another module, and a test class that pytest cannot
collect (one with an `__init__`) in a file whose other tests ran. A project without
any check that reports its tests one by one is not held; its result says that the suite was not shown to pass.

| Asked for | Now | Files |
| --- | --- | --- |
| The owner should confirm what a test checks, not manage test files | After planning and before any edit, one plain question: the situation, the expected result with an example, and what happens today if that changes. No question when no test changes. The answer goes to the implementer and the reviewer, and the run stops if the final test asserts something else | `rockflow/behaviors.py`, `rockflow/engine.py` |
| Do not ask the same thing twice | Confirmed behaviors are kept per project and used with the current tests when planning. What was only read from code is marked as inferred | `rockflow/behaviors.py`, `rockflow/memory.py` |
| Decisions were spread down the page | Everything that waits for the owner is in one place at the top. No check is loosened by it | `rockflow/dashboard/` |
| Corrections ran out too soon | Four by default instead of two. A step refused before anything was tested is counted apart, and that count is limited too | `rockflow/engine.py`, `rockflow/core.py` |
| Your follow-up of 28 December: a file staged by hand | Continue asks about exactly those files; a yes adds them to the same run, which then goes on with its checks | `rockflow/engine.py` |
| Your follow-up: tests that never ran | A missing import on both versions is said as what it is. Test files written for another runner are named at registration | `rockflow/check_setup.py`, `rockflow/onboarding.py`, `rockflow/engine.py` |
| Your configuration audit | A stated wait of up to 60 seconds is kept to for temporary failures; a longer one stops with the earliest time. A model test counts as one of the requests a minute. The settings page says what an empty field and a passed test mean | `rockflow/engine.py`, `rockflow/configure.py`, `rockflow/dashboard/` |

**Please look at these. They change a safeguard, or stand close to one.**

1. **A yes to the behavior question runs nothing** (your NO-GO on `be528ed`, comment 8143916680). The change is made, its complete diff is shown, and
   the exact candidate is approved before any of it runs. A corrected candidate is shown and approved again.
   *Owner, open:* the owner had chosen that this yes also runs the checks. It is kept as the project setting `run_checks_after_yes`, off by default, until the
   owner decides again. With it, code nobody has read yet runs with the account's own access, bound as described in INTEGRATION.md.
2. *Owner.* **A yes opens one expectation of an existing test**, for that request, without listing the file in `project_tests`. Hidden checks, fixtures,
   helpers and probes stay closed. No test is dropped or weakened without that yes.
3. *Owner.* **A yes can add one named app file that a selected option did not list**, for that run. A no keeps the limits and the work. A test file
   that the option did not list is added without asking, told to the reviewer and listed in the result.
4. **Raising only the correction limit keeps open conversations open.** Every other change of settings strands them as before. This relaxes the check that
   settings did not change under a run; it is not extended to budgets or any other limit.
5. **The offered check does not close other tests.** With an answer of the owner, a visible discovery that neither runs nor protects a file, and only
   stands for tests of the same folder, no longer keeps that file closed. Without an answer the rule is as before.
6. The setting `ask_about_tests` (on unless a project turns it off) leaves out the question only. With it off, the exact candidate is still shown and approved
   before its checks run, and no existing test opens by an answer.
7. What the engine cannot compare with a confirmed behavior by itself is left to the reviewer, who must answer for each behavior.

Independent review, protected files, exact-tree checks and the final Accept are as before.

**Also in this version, from the owner's list of model-connection improvements:**

| Improvement | How | Files |
| --- | --- | --- |
| Your answer 2A: wait out a short rate limit | Only a delay the provider states, up to `automatic_wait_seconds` in `capacity.json` (60 by default, 0 turns it off, at most 300). The model slot is free during the wait, Stop works, the delay is never shortened, and each retry counts against `temporary_retries`. A longer or unstated delay, a spent quota or a permanent error ends the run with the earliest time to go on. Retries inside a runner cannot be seen, so they are not counted | `rockflow/engine.py`, `rockflow/capacity.py` |
| Plain causes for failed model calls | Known codes and error classes only, never the provider's text. A request ID is kept for support | `rockflow/troubleshooting.py`, `rockflow/subprocess_adapter.py` |
| A correct reply with text around it is read | Only after normal reading failed. For a review only a closed reasoning block or a fence around it is taken off, so nothing said beside a verdict is passed over. The event is recorded | `rockflow/model.py` |
| Limits that follow the provider | Sizes are estimated at 2 bytes a token instead of 3, on the safe side. A stated context window can raise the request size; without one the old limit stays. Limits a runner reports as spent hold requests until they start again. Limits a minute can be stated for one model | `rockflow/model.py`, `rockflow/capacity.py`, `rockflow/subprocess_adapter.py` |
| Another model can review | Chosen in Settings, used only for the review, recorded with the run. Without one nothing changes. If only the reviewer is gone, Continue says so, and `revalidate` lets the model that made the change review it in a call of its own, as without a reviewer. A project that runs on its connection's own models keeps the reviewer set there | `rockflow/engine.py`, `rockflow/configure.py` |
| A connection can state its image limit | A larger screenshot is refused when it is attached, with the limit named | `rockflow/attachments.py` |

No settings panel was added for the minute limits: they are in `capacity.json`, and the context window already has a field on the model form.

**Not built, from your configuration audit:** one shared pace for two projects on the same connection under different names, a clear stop for an oversized
request with an image, a check that a stream ending in an error is never an answer, and tests of image or structured output support.

A reviewer without part in the code looked at this version in ten rounds. The last one read the change of point 1 and the check for nested projects, and found one gap: a run that an earlier version had stopped between a yes and its checks went on without showing its candidate. That is fixed, with a test; the reviewer has not read that last fix. Each finding of high or medium weight has a fix, with a test that failed before it, or
is a limit named above.

**`019406d` was posted by mistake as passing all browser tests. Two of `browser_release` did not pass.** The rehearsal of a RockFlow self-update was held by
the new rule of point 1. Two causes, both fixed:

- The tests of a project inside the project (RockFlow's bundled examples are such) import its program from its own folder. The check that the page offers
  started them from the top of the repository, so it was refused and the change could not go on. It starts from the right folder now (`rockflow/configure.py`, `_covering`).
  For RockFlow itself the checks are given in `example/self_update/example_checks.json`, and a test shows that the documented checks reach every test file.
- The rehearsal registered one test file of many, on purpose, to be short. Its source now holds only that file. What it expects is unchanged.

## `606cbbe`, since `446dacd`

`git diff 5a95031..76ef86b` is the whole change. It answers reports from use; each was reproduced on fictional projects first.

| Report | Now | Files |
| --- | --- | --- |
| Edits of a file the plan did not name were refused again and again | The plan is extended when it could have named the file: write scope, protected files and the targets of a selected option are as strict as before. One file outside them refuses the batch, with the reason. The checks of the original are chosen again, and the reviewer is told which files were added | `rockflow/engine.py` (`_added_files`, `_withdraw_files`) |
| A right change ended as unverified, and Continue was refused, because its new test raised an error on the original, could not be imported there or passed there too | One request for a corrected test, then a stop that Continue can take up. The corrected candidate has its own approval, checks and review. What counts as proof is unchanged | `rockflow/verification.py` (`test_form`), `rockflow/engine.py`, `rockflow/workspace.py` |
| A new test that reads its own new data file could never be compared | New data files (`.json`, `.csv` and similar) beside the tests are given to both versions. Changed files and helper modules are not | `rockflow/verification.py` (`TEST_DATA`) |
| Chats that are not needed any more could not be put away | Trash and Restore. Only a mark in the chat list changes; nothing is deleted | `rockflow/workspace.py`, `rockflow/dashboard/` |

Tests: `tests/test_added_files.py`, `tests/test_correctable_proof.py`, `tests/test_trash.py`, one test in `tests/browser_board.py`,
`BlockedBeside` in `tests/test_ui_observations.py`.

A reviewer without part in the code found two crashes and five smaller faults, and no way past write scope, protected files, option targets,
baseline tests, approval or review. Each has a fix and a test that failed before it. They have not looked at the code after those fixes.
The full run on that code then found one more fault: a tests-only request was offered a corrected test, although no program change was there to
show. It stops as before now (`test_characterization_intent`, unchanged, failed before the fix).
Five existing test modules changed: scripted models in `test_named_registration`, `test_refinements` and `test_layout_and_additive` now answer the request for a corrected
test with no edit, and still end unproven. `test_ui_observations` uses another kind of file for its case without a paired run. One fixture in
`test_check_discovery` has a `tests/__init__.py`, for a Python that has a package named `tests`.
`example/self_update/regression_check.json` lists the two new test files that open the page, so a page change runs them.

**Please look at these.** New data files are now fed to the original as well. And a planned file is no longer the limit of an
implementation's edits; the write scope, the protected files and the review are.

**Left alone on purpose.** A selected option stays within the files it named, also when the owner says yes to one more. A bug whose only sign on the
original is an exception is still not proof. Both would widen what the owner allows, so they need the owner's word. "Release" of a commit that was
already accepted stays possible in a trashed chat.

**Your follow-up on issue 1 (28 December, two comments).** It was read after this version was frozen, so this is what the version does and does not do:

| Point | This version | Next version, being built on this branch's code |
| --- | --- | --- |
| Same-task scope amendment | Files the implementer needs are added by the rules above. A file staged by hand outside the plan is still refused | Continue asks about exactly those files, bound to run, project, base, plan and candidate; a yes adds them to the same run |
| Mixed discovery | The result names the test files no test ran from and claims `partial`, never `full`. It does not block, and registration does not name them | Registration names the test files written for another runner |
| A missing import on both versions | Still ends as used-up corrections; the check rows say `import_failure` | Said as what it is, apart from a failed change |
| Archive | Trash and Restore, as above. Moving a chat whose task runs to the trash also stops that task, in one click whose help says so; there is no separate Stop first | The button itself says that it stops the task |

Your two later comments of the same night (configuration audit) are not in this version either. Built for the next one: a stated wait is kept to for
temporary failures, a model test counts as one of the requests a minute, and the settings page says what an empty field and a passed test mean.
The four points that were left then (shared pace, oversized images, broken streams, model tests) are built now, as described at the top.

## Since the version reviewed on issue 1 (`22d1ad3`)

**The rule for removing a feature changed more widely than the two findings.** Every fix has a test that
failed before it.

| Finding | Now | Files |
| --- | --- | --- |
| Blocker: `out.extend(label(t) for t in ts)` left with `label`, and the caller returned an empty list or a count of 0 | A line leaves only if what stays does not depend on it. The one exception is the feature's own single entry, text or number in a value that surely has other content on every way. A value handed to the removed code must clearly have content already, also when it is an attribute, or declared by the module or a class. Otherwise it stops before the owner is asked | `rockflow/evolution.py` (`left_out`, `handed`, `_empty`, `_has_content`, `_emptied`, `_never_filled`, `_by_position`, `_is_list`) |
| Medium: a retry stopped during its wait was logged as `waited 2 s, retried` | The row is `planned` with the measured wait until the request really goes out: `waited 0.1 s of 2 s, retry planned, not sent`. Older records read as before | `rockflow/engine.py`, `rockflow/troubleshooting.py`, `INTEGRATION.md` |
| Found by the full run, not new: with two projects at once a run could stop with `Already active`. A program just starting for one project had a copy of the other's lock for an instant | The lock is released explicitly, not only by closing the file | `rockflow/core.py` |

Commits: `9065873`, `fc5a953`, `1ab1bf2`, `a37120f`, `ec871b5` and `09bad8f` (rule), `9065873` (retry record), `e75edb9` (lock); the others
only rebuild the helper. Tests: `tests/test_removed_behavior.py` (`ACallerThatWouldComeBackEmpty` takes your case through the engine,
`WhatACallerLoses` holds the forms), `tests/test_transient_recovery.py` (`StoppedBeforeTheRetry`), `tests/test_two_projects.py` (`Locks`).
A reviewer without part in the code tried to get past the rule in six rounds; the last gap they named is closed, and they have not looked at the
code after that. Versions between `22d1ad3` and `446dacd` are not candidates: one of them failed the full run.

## What is in it

| Part | From | Its own note |
| --- | --- | --- |
| Begin a change sooner, verify less often what is already known, two projects at once, model retries and token counts | `review/rockflow-performance-dec27` | [design/review-performance.md](design/review-performance.md) |
| The project board, one dashboard for each project, what came of the work, Stop | `review/rockflow-dashboard-dec27` | [design/review-dashboard.md](design/review-dashboard.md) |
| Removing a feature with its tests, a project's own new test as proof of a fix | `review/rockflow-test-handling-dec27` | [design/review-test-handling.md](design/review-test-handling.md) |

The part notes keep the results of their own versions. For this version only the results below count. Do not use the part branches alone.

## Tests on the tested commit

| Command | Environment | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: |
| every test `unittest discover -s tests` finds, one process per class | Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 | 2518 | 0 | 1 |
| same | Python 3.13.18, Git 2.43.0, no Streamlit | 2289 | 0 | 230 |
| nine `tests/browser_*.py` scripts in Chromium | Python 3.9.25, Git 2.25.1 | 22 | 0 | 0 |
| `test_stopping` | Python 3.11 and 3.12 | 15 each | 0 | 0 |
| `test_unrun_tests` with a real pytest | Python 3.13.18 | 19 | 0 | 1 |

All from fresh clones of the tested commit. The skipped tests on 3.13 need Streamlit, setuptools or pytest; the one on 3.9 needs pytest. The offline smoke and its check exit 0.
The two demos and the conversation replay exit 2, as on the base: they stop at an approval or for want of a before-and-after case.

One CPU and 2 GB for all processes, `python example/performance/benchmark.py --only B08,B09,B10,B11`, seconds in all, `00a20ab` (measured
earlier the same day) → the earlier candidate `446dacd`; not repeated since: 40-second suite 141.6 → 131.7; suite longer than its limit 230.9 (blocked) → 126.3 (correct, four
Continues); two wrong attempts first 165.4 → 126.2; second change after Accept 163.7 → 124.7. The last three need the settings `workers`
or `reuse_baseline`; without them the gain is modest. The suites sleep, so this shows what is run and when, not how fast a machine is.

## The two points left open on issue 1

1. **The offline helper** `rockflow_offline_integration.py` is built from the final code of this branch, dashboard files included. Its 161
   files equal the code commit in content and mode; the review notes, the verification record, the helper and its test are left out on
   purpose. It also holds the text of these files in the 23 versions before, to find what a checkout is built on. For this version it was rehearsed on
   fictional checkouts of `271cc1d` and `ea0fb3f` without the public history and with one own line: both merged without a conflict, and the smoke and
   192 targeted tests passed with none skipped. A real overlap named only its file (`test_copies_of_released_versions_with_local_edits`).
2. **The test that hung on Python 3.12 and 3.13** (`test_stopping.Places`). The lock of the shared places is now freed however a step is
   interrupted (`_alone` in `rockflow/capacity.py`). The test interrupts every line and every bytecode step, with bounded waits, and
   nothing is skipped. It passes on 3.9, 3.11, 3.12 and 3.13.

## Please look at these

- **A project's own new test can now prove a fix.** This widens what counts as evidence. The session that built it records the owner's
  approval of 27 December 2026. This session did not see that approval itself; please have the owner confirm it before a merge. It counts only when it is in
  a new test file, fails at its own assertion on the original, passes on the exact candidate, and the independent review confirms it.
- **Protected tests can be removed with the feature they describe**, after one yes of the owner to exactly those tests. RockFlow writes
  that edit, never the implementer.
- **Stop** in the dashboard is new behavior; see the dashboard note.
- **HTTP 500 and 529** are retried like 503, and the tokens a model reports count against the minute's limit.

## Found and fixed while combining

Before `22d1ad3`. A reviewer without part in the code checked the combined version four times. Each fix below has a test that failed before it.

| Finding | Now |
| --- | --- |
| Removing a function counted as "only a removal" also when a caller was left broken: its `return` gone, or a value still read. No test of that caller, no alarm | Only a statement about nothing else may go with it (`left_out` and `alone` in `rockflow/evolution.py`, a list of what is allowed). A `return`, a value still read, a conversion or default around the call, other data in the same line, or a call of other code of the program stops it before the owner is asked |
| A check of code that stays could go with a removed test: through an assertion method of the project's own, an import named like a Python builtin, or a second name for a list | Each is recognized. RockFlow names the test and asks nothing |
| A new test that hides an error (`except`, `suppress`, `hasattr`, `dir`, `vars`, `getattr` with a default) could look like a failed assertion | It does not count as proof |
| A test of the removed code in a file outside the owner's focused area stopped the change by mistake | The original is measured again for what the change really needs |
| An interruption could mark a running thread as ended on Python 3.9, and its next check failed | A thread never takes back its own place |
| One test was found through two files, so RockFlow's own tests could not run file by file | Found once |

## Tried and left out: four guidance texts

`find-the-cause`, `plan-a-feature`, `usefulness-review` and `explain-it`. A model chose the right text 20 times out of 20, but in a blind
comparison of eight pairs the answers without a text were judged better six times, always slightly. They are on
`review/rockflow-skills-dec27` with the trial, not here. A guide for checking data and assumptions was not tried either; `methodology-review`
covers part of that.

## Limits

- The rule for removing reads the source, it does not run it. Still accepted, and possibly wrong: an empty value from a function of the project
  (`out = new()`) or copied from another empty one, something only `label()` prepares in a resource such as a database connection, an
  attribute declared in another file, and a removed step or side call that changed a value which has content. The owner and the reviewer
  see every dropped line.
- It stops for some harmless removals too: a printed line in a loop that stays, and a line added to a list that is filled only under a condition.
- Removing a feature is careful to a fault: a caller that needs something in the place of what is removed must be changed first, in its own request. A line to a logger the module keeps in a variable, or into `row["label"]`, is refused too, although it would be harmless.
- Nothing here ran with a live model, a private runner or a notebook host. `browser_continuity` loses a click now and then on a busy machine, as before.
- The limits of each part are in its note.
