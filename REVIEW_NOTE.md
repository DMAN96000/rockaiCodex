# Review note: one branch for reliability, verification time, context, and two projects at once

- **Branch:** `review/rockflow-reliability-dec24`, from `ea9f510aeb468baf17aaf1d52f3bbe403a516cfc`.
- **Tested code commit:** `d821c53d4abd4834badfe6256e1566012f20d8a2`, tree `04e6d7e543e30ae003e5df0c62472451c4fcb647`.
- **Status: READY FOR REVIEW.** Commits after it change only this file and `VERIFICATION.md`. The independent review reports no
  remaining blocker, on condition of the full and browser runs below.
- Not merged, not deployed. Scripted model and fictional projects only. No live model, private runner or notebook host.

## Tests on the tested commit

| Command | Environment | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: |
| every test `unittest discover -s tests` finds, one process per class | Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 | 1740 | 0 | 0 |
| same, with `example/self_update/header.patch` applied | same | 1740 | 0 | 0 |
| same, without the patch | Python 3.13.18, Git 2.43.0, no Streamlit | 1564 | 0 | 176 |
| six `tests/browser_*.py` scripts in Chromium | Python 3.9.25, Git 2.25.1 | 11 | 0 | 0 |
| the self-update rehearsal in Chromium, six more times, two at once | same | 6 | 0 | 0 |

175 of the skipped tests need Streamlit, 1 needs setuptools. The offline smoke and its check exit 0. The two demos and the
conversation replay exit 2, as on the base: they stop at an approval. The suite as RockFlow's own check runs it, 4 workers, was
last run on `c418689` (1699 passed).

## The helper for a local integration checkout (`rockflow_offline_integration.py`)

It is not part of the tested code above. The first version applied a strict patch to one commit, so a checkout that had moved on
could not use it. This one works from any clean, pinned commit, in a disposable copy:

- `--also-merge COMMIT` names a second local commit that holds the public foundation `c418689`, when the first does not. Without
  the foundation, by ancestry or by content (95% of its code files present and 70% identical), it stops.
- The second commit may have been made by carrying the first one's changes over by hand, so the two are not simply merged. Each file
  is compared with the public version it is nearest to, because a checkout can hold copies of later public code. A change that the
  second commit has already stays there once, also when it was moved; one that is absent is carried over by a three-way merge; one
  that is only partly there is named with its line numbers, and the run stops.
- The public change is a three-way merge from the foundation's files to those at `d821c53`, so it needs no shared history. It leaves
  every file outside the change as it was, and leaves `REVIEW_NOTE.md` and `VERIFICATION.md` out.
- A conflict replaces nothing and exits 3. One run names every conflicting file, without contents: those between the two local
  commits and those the public change would meet after them. `--resolved` then checks a commit in which the latter were resolved.
- After a clean merge, each line is counted against both changes without Git. Then settings, offline smoke and the 24
  targeted tests all run, and every failure is named. A local time limit above 1,800 seconds must come through unchanged.
- Programs run with an empty home (the settings step excepted, which only reads) and no `GIT_*` or `ROCKFLOW_*` variables.
- The file ends without a newline: a transfer had dropped the last one and changed its checksum.

- **Found after `44554d2`:** an executable bit set only by the first commit was dropped when the second changed the content (Dot). A
  mode is merged on its own now, or named. A random comparison of 12,500 files with known results then found two more silent
  errors in about 2% of dense edits: a removal beside an addition that was already there, and a block that moved beside an
  addition. Both are named or right now, with 0 wrong in the same 12,500; a file the helper is unsure of is named. The last two
  are also tested by unit cases that fail on `44554d2`.
- `--resolved` checks a resolution as it is. It cannot show that all of the public change survived, and says so.

`tests/test_offline_integration.py`: 23 passed on Python 3.9.25 with Git 2.25.1, and on 3.13.18. The helper itself, on fictional local
work over the real code (Python 3.9.25, Git 2.25.1, Streamlit 1.50.0): foundation contained, exit 0; diverged and clean, exit 0;
foundation not named, exit 1; same lines edited, exit 3. The reported shape, two commits diverged at `6077be4`, the first with copied
public code and local edits in 17 files, the second with those edits carried by hand except the latest: exit 0, all 24 tests, and
every file equal to the same edits made directly on `d821c53`.

Not known: whether a real checkout conflicts. A change that was carried over both moved and reworded can look absent; it would then be
added again, so the listed files under "Carried over" are worth a look. Local test files are only named unless `--local-tests` is
given, because they could call a live service.

## What to look at first

1. The findings on `d1a93c9` are fixed in `bcf80ff` (section 5), those on `b881e26` in `c418689` (at the end).
2. Two projects at once: `rockflow/capacity.py`, `TaskRunner` in `rockflow/workspace.py` (section 7).
3. What a request leaves out, and when: `_ask`, `_send_once`, `_supply` in `rockflow/engine.py` (section 6).

## 1. What a check collects (`7b0d9ec`)

- **Cause:** `unittest` does not enter a directory without `__init__.py`, so detection could propose a command that collects
  nothing and exits 0. That was found only after planning and implementing.
- **Now:** each run of a check has one named result. Detection chooses a start directory that reaches the tests. A request
  stops before any model call when its check collects none and another start directory really does. `regression_coverage`
  says what the results support; only a complete discovery supports a claim about the suite. `check` and Settings run the
  checks once on request.
- **Kept:** a zero-test or incomplete check still cannot make a candidate ready. Exit-status-only checks work as before.

## 2. Keeping a candidate (`4e55988`)

- **Cause:** until a candidate was ready, only its checkout's index named its files. Without the checkout Git could collect them.
- **Now:** each candidate is kept as `refs/rockflow/candidates/<run>` and as a digested binary patch. `candidate list`, `show`
  and `export` work after the checkout, the branch or the settings are gone. Continue uses the kept copy, on the current
  target if it moved.
- **Kept:** recovering applies nothing to the project and accepts nothing. A damaged patch is refused.

## 3. Changed settings (`91b1b4e`)

- **Cause:** any settings change refused the whole run, so the only way on was a new request and a new implementation.
- **Now:** `revalidate` makes a new run with the same source under the current settings and target. The report names which
  evidence no longer counts and why.
- **Kept:** no check result, review, proof, approval or preview is reused. The old run can never be accepted. A blocked
  candidate goes to its open findings first. A narrower read or write scope is enforced before anything starts.

## Found by a separate reviewing agent, fixed in `342c968`

Seven findings, each reproduced first. The serious one: revalidating could step over the reviewer's open question and have a
second review pass the same tree. `26d6d8d` fixes three further cases from the baseline notes.

## Findings of the independent review on `342c968`, fixed in `1b1b87b`

- A patch swapped together with its digest was exported as exact. The export is now written from the recorded tree only.
- `spec/testcounts.py` was not seen as a test, so a check that collected nothing could end ready as a first suite. Every
  other start directory and pattern that could collect tests is now run on the original first.
- Coverage could say "full" beside a mandatory check that failed. It now claims nothing.

## 4. Release separate from Accept (its own commit, after `740c3b7`)

- **Before:** accepting a change of RockFlow's own repository also published it.
- **Now:** Accept moves only the development branch. `release.publish` refuses without the approval of the exact step from the
  installed release to the new one, and that approval is good for one attempt. The browser rehearsal accepts, reloads, sees
  nothing change, and then releases.
- **Kept:** every check before the switch, the way back after a failed start, and the refusal of commits nobody accepted.
- **Migration:** an installed release from before this commit still publishes on Accept. The new rule applies once a release
  that contains it runs.

## 5. Verification time (`d1a93c9`, `bcf80ff`)

- **Cause:** a whole suite ran in one process, twice for each candidate, whatever had changed. RockFlow's own did not end
  within its limit of 1,800 s: 1,405 of its tests were done.
- **Now, only where the owner's settings ask for it:** test files run side by side (`workers`), a change of named files runs
  the tests named for them (`focused`), and a passing result of the unchanged original is kept 24 hours (`reuse_baseline`).
  A timeout names what ran and what did not.
- **Kept:** the model cannot choose any of it. A focused run is never called the full suite. A file that something outside
  the area refers to widens the run. Skipped, unfinished and uncollected tests are not passes.
- **The review's findings on `d1a93c9`, each reproduced first:** groups shared a checkout that one could change for the next:
  each has its own now. A kept result survived Continue when the environment could not be told: now it does not. The
  fingerprint used size and time, so an equal-looking edit passed: it reads content now, and a kept result names the run,
  tree and base it came from.

| RockFlow's own suite, 4 cores | Tests | Seconds |
| --- | ---: | ---: |
| Before, one process, limit 1,800 s | 1,405 done, not ended | 1,800 |
| Whole suite, 4 workers | 1,699 passed | 614 |
| The same again, result reused | 1,699 | 1 |
| Change of the page only, `focused` | 517 of 1,697 | 266 |

The first row was measured on `d1a93c9` and the last on `b881e26`. The slowest file alone takes 282 s.

## 6. Context (`48c22c2`, `7d10ec5`, `dd506f5`)

- **Cause of growth:** a model call remembers nothing, so every call carries all evidence so far. The same lines were sent
  several times in one request when windows overlapped, each stage asked again for files RockFlow knew it needed, and one
  too long sentence asked for the whole answer again.
- **Now:** an excerpt inside another one of the same source is sent once. The next stage starts with what the earlier one
  still used, read again from the current source. The model may give up a file by name. A stated context window reserves
  room for the answer. One invalid text field is repaired alone, and the whole answer is validated again.
- **Kept:** nothing is summarized or cut by RockFlow. What is left out for room is named in the request. A file given up can
  be neither cited nor edited until it is read again. Claims, citations, targets and blockers are never repaired alone.
- **Stops:** context overflow, a cut-off reply, a provider deadline, RockFlow's own deadline, a rate limit and an exhausted
  quota have their own category. A runner that says nothing is "unknown", also with exit code 1. Continue after a plan or
  answer that stopped reads its files again and does not start over.

## 7. Two projects at once (`65e14b2`)

- **Cause:** one lock for the whole dashboard.
- **Now:** one task for each physical repository and storage, two projects at a time, a third waits in line. Model requests
  have two places and checks one, held only while they run. Requests and tokens a minute can be limited by the owner.
- **Kept:** two registrations of one repository, or two chats of one project, never run together. Settings changes and a
  restart need everything finished; nothing new starts while a restart waits. State, log and approval stay with a project.
- **Shown by barrier tests:** two implementations are inside their model call at the same moment and each ends with its own
  candidate. A rate limit in one leaves the other working. It does not show that a provider works on both at once.

## 8. Smaller parts

- **Assertion evidence (`d7c6b62`).** The suspected cause, a snapshot removed too early, is not one: a real run keeps the
  location, because it is read from the output. A mock's own assertion was the reproducible loss: it ends in the standard
  library. It is now attributed to the test line that called it, and to nothing else outside the project.
- **Tests that change with behavior.** Already here from `review/rockflow-regression-evolution-dec24`: `project_tests`,
  `rockflow/evolution.py`, 78 tests. Unchanged.
- **Health check (`bda98b0`).** Settings, Maintenance, and `python -m rockflow.maintenance`. It only reads.
- **UI probe (`f401efe`).** It drew and operated the header, project picker, chats, history, New Chat and Run panel. It now
  also opens each section of Settings. A missing browser still stops only requests about the page.
- **Release (`f401efe`).** Import, exact approval, start check, rollback and the kept previous release were here. The review
  and the record now also say which run, tree and check result each accepted change rests on.

## Measured: seven fixed tasks, before (`edfa994`) and after

`python example/performance/benchmark.py`, the middle of three runs, 4 cores, same scripted engineer for both.
Measured on `b881e26`; what came later changes a test, admission, Accept and one error rule, and nothing that is sent.

| Task | Correct before / after | Bytes sent | Largest request | Model calls | Seconds |
| --- | --- | ---: | ---: | ---: | ---: |
| B01 small change | yes / yes | 39,920 → 38,651 | 7,968 → 8,275 | 7 → 6 | 1.2 → 1.4 |
| B02 in 600 files | yes / yes | 91,288 → 76,922 (−16%) | 12,341 → 13,127 | 9 → 7 | 1.9 → 2.2 |
| B03 investigation and follow-up | yes / yes | 275,942 → 191,609 (−31%) | 45,296 → 23,238 (−49%) | 13 → 12 | 0.3 → 0.3 |
| B04 two projects | yes / yes | 79,832 → 77,295 | 7,969 → 8,276 | 14 → 12 | 16.4 → 8.0 |
| B05 killed while checking | yes / yes | 8,070 → 8,377 | 8,070 → 8,377 | 1 → 1 | 1.4 → 1.9 |
| B06 rendered page | yes / yes | 41,922 → 40,507 | 7,965 → 8,272 | 7 → 6 | 6.5 → 6.7 |
| B07 limits | **no** / yes | 419,231 → 302,443 | 40,664 → 23,238 | 36 → 31 | 3.8 → 5.5 |

- Large investigations gain; small changes hardly do. The hoped-for 40 to 60% fewer bytes is not reached: 31% is the most.
- RockFlow itself takes a little longer: 0.2 to 0.5 s in most tasks and 1.7 s in B07, which it did not finish before. No real
  model was timed. B04 is faster because the two overlap, with a scripted wait of 1 s a call.
- Part of the gain in B03 needs a model that gives up files it is done with. The scripted one does. A real one may not.
- The agreed tests run by name (`--fixed-tests`): 29 of 29 pass on both versions. They show behavior, not speed.

## Questions asked about this design

- **Is evidence kept effectively?** Within a request, yes: each line once while it is needed. Between requests it is read
  again, never remembered. Source sent again fell 64% in B03 and 69% in B07.
- **Is sending source repeatedly necessary?** With calls that remember nothing, yes. Only copies and unneeded files went.
- **Can repairing one field make an answer inconsistent?** Only text that decides nothing can be replaced, its current words
  are in front of the model, and the merged answer passes the full validation. Whether the new words mean the same is the
  model's judgment, as with a whole answer.
- **Do follow-ups keep limits and sources when findings are left out?** Yes. What is left out is named, and a file that
  changed must be read again before it is cited.
- **Do budgets match real models?** Only what the owner states is used. An unknown window stays unknown. Three bytes a token
  is an estimate.
- **Does working on two projects add shared trouble?** Both count against the same places and minute limits. A second
  RockFlow process is not counted.
- **Can any of this weaken verification, review or Accept?** None of it touches the review call, the acceptance check or an
  approval. The reviewer cannot give up evidence, and what a focused run did not cover is said.
- **Does the benchmark measure development?** It judges the finished change and exits 1 on a wrong one. With scripts it
  measures what RockFlow sends and asks, not how well a model works. `--live` exists for that and was not run.

## Separate review of `69878da..7d10ec5`, fixed in `dd506f5`

A reviewing agent with its own clone reproduced nine defects. The serious one: a long file supplied in part did not count
as read although the model was told not to ask again, so a change to it lost its Implement button. Also: a supplied excerpt
was lost with the wider one that held it; a released file could not always be read again; windows beyond the fourth went
missing unnamed; a damaged release record stopped the health check; a damaged `capacity.json` stopped the page; a message
could stay shown as waiting; text could be typed away during a restart; harmless console words became a rate limit.
Its second pass confirmed all nine fixes and found three smaller cases, fixed in `b881e26`: the widest of three nested
readings could be left out for the narrowest; a narrowed reading was not remembered; a named rate limit beside a vague
error was ignored.

## Independent review of `b881e26`, fixed in `c418689`

- **Admission race.** What a project uses was read before the lock was taken, so a settings write in between could let two
  tasks into one repository. Both are one step now. The barrier test fails on `b881e26`.
- **Stale Accept dialog.** Confirming in a dialog that was open before a task started ran beside that task. An Accept now
  holds the repository and its records: it is refused while a task runs or waits there, and no task or settings write
  starts while it runs. The comparison with the reviewed commit is unchanged.
- **Reported cause.** An error with a code of its own is no longer overruled by a rate limit named on the console.

## The offline smoke did not reach ready, fixed in `9829d19`

- **When:** it last passed on `0ce10df` (6 December) and fails from the next commit, `ef5c24f`, which made a candidate wait for
  its approval. Five versions sampled after that, up to `c418689`, fail as well. No later change caused it.
- **Cause:** the smoke project and script, in three parts. Its check named one module instead of using discovery. Its script
  never answered the approval. Its request, "returns twice the input", states no complete example and its project registered none.
- **Not the cause:** how numbers are read. A fix is credited through examples its request states in full (text only) or through a
  project that registered examples. In a registered project `registered_proof` credits a named assertion on any literal.

Same candidate and same unchanged `test_arithmetic.py`, engine of `c418689`, exact approval given, reviewer passes:

| Project | Change | Result |
| --- | --- | --- |
| No registered examples | `value * 2` | blocked, `unverified_request_scope`, though the test fails before and passes after |
| Registered examples | `value * 2` | ready, `assertion_demonstrated`, from `double(5) == 10` |
| Registered examples | `value * 3`, `value + 5` | blocked |

- **Registering numbers:** the harness **Set up regression testing** writes takes text only, so it cannot do this one. A harness
  the owner writes can: its rows are text and it converts them. The smoke project now has one (`scripts/smoke.py`).
- **Approval in the smoke:** offline it approves only the scripted file, byte for byte. Live it shows the diff and waits for a
  person to type the exact approval.
- **In the engine:** two messages now say what numbers need. No rule changed.
- **What the proof covers:** the first assertion is the one seen failing on the original. `double(-3) == -6` ran only on the
  candidate, where it passed. The run says that coverage is limited to the observed assertion.
- **Tests:** `tests/test_offline_smoke.py`, five tests: the whole smoke; wrong arithmetic and a skip blocked although approved
  and passed by the reviewer; the same candidate without the registration; a blocking review and an approval of another tree;
  what the script approves by itself.

**Should numbers stated in the request count too?** They could, safely, if held to the rule for text: typed literals only, no
expressions, `True` not equal to `1`, and values measured on both versions. It is not needed here: this request states no numbers,
and this test has two assertions in one method, which that path does not take. It would widen what counts as proof of a
fix, so it waits for the owner's decision.

**Settings:** `timeout` above 1,800 is refused, and so are `workers`, `focused` or `reuse_baseline` on a check with
`regression_cases`. The reason is printed on standard error as `Stopped: ...`; a script that keeps only standard output loses it.

## Lost clicks beside an open drawer, fixed in `ca234c7`

The handler that closes the Details drawer on an outside click sent a second click. When the first one was on a button, the
server got both together and dropped the button's work. A button outside the drawer now does only its own work.

## One header row, Copy all, colors (`7a10b8b`, `c3bd733`, `77899b9`)

- **Header:** title, projects menu, Chats, New Chat, chat title, Run panel, Settings. The History menu is gone from the page;
  nothing stored is removed, and each task stays in its chat. Notes open from the projects menu.
- **Found on the way:** in every theme but the default one, the page framework's own bar covered the header row.
- **Copy all** in the Run panel copies the whole run and the troubleshooting bundle. It says that it holds project code. It works in
  an embedded page without clipboard access.
- **Findings, all reproduced first:** named credentials in common forms, an escaped quote, and a key cut by truncation were copied
  (Dot, who also found that an unknown visibility counted as visible); long unbroken text made the page slow, a hidden check's output was included, a lone key header blanked what followed,
  captions were too faint on tinted areas with some accents (separate reviewer).
- **Menus:** the projects and chats menus stayed open after a choice; they close now. The full run on `bcf22c2` failed only in the
  self-update rehearsal: two tests pinned where Reviews is, which is what that rehearsal moves. Fixed in `47d4e45`.
- **Colors:** more themes and accents, and a background and accent of one's own, moved only as far as reading needs.

## A display change that passed everything and stopped at proof (`9336b19`, `ebebeb4`, `bcf22c2`)

**Reproduced** with a fictional board: "Improve how the export status reads: put the number of tasks first." One page module changed,
one new ordinary test that failed before and passed after, suite and review passed. Result: "Fix unverified. A named assertion was
recorded..."

- **Cause:** a request worded as an appearance change that rewrites existing code needs a comparison observed on both versions. That
  is deliberate (`174872d`). An ordinary assertion never says what was displayed, so it can never meet it. RockFlow knew this before
  it asked for approval, and still asked, ran everything and then stopped. Nothing told the implementer about the declared
  display check that does meet it, or its format.
- **Change:** the implementer is asked once, before approval, for that check, with the exact format. The rule is the same. Without
  the check the run stops as before, and the message says what would verify it.
- **Wrong subject (Dot):** a faithful check of Print verified a request about Export. This was possible before too. The declared
  control's own words must now be in what the request asks for, asides removed. Its action and its test's own texts may not name
  another button, link or field label of the changed page. Every such label the request names needs a check. Applied before approval
  and to the finished proof (`ui_requests.unobserved`).

| Same page, suite passes, reviewer passes | Result |
| --- | --- |
| Export changed, Export observed on both versions | ready, accepted |
| Ordinary test only; a check that reports nothing; one that shows no change or another result | blocked |
| Print changed and observed; the same beside an unchanged Export; a check named Export that presses Print | stopped before approval |
| Export and Print both named, only Export observed | stopped before approval |
| Approval of the candidate from before the check was added | refused, nothing runs |

- **Formats and fixtures (Dot):** a declaration that cannot be read, or whose fixture is missing or changed, ended the run. It goes back
  to the implementer now, before anything runs, at most twice. A report line that cannot be read goes back once after the
  approved run. The corrected candidate needs a new approval. One end-to-end test meets the protected-test policy, a
  missing fixture, a malformed declaration and a missing report line in one request and reaches Ready; the operator only
  approves candidates. A declaration that stays malformed stops before any approval. So does a fix whose fixture
  stays missing (`47d4e45`).

**Not done:** counting an ordinary before-and-after assertion as proof here. That would lower the bar set in `174872d`.

## Limits

- Which subject a display check observes is decided by words the request and the check share. A request that names nothing
  ("make it clearer") stops. Labels are read from markup and `label=` or `text=` arguments, not from positional ones.
- Masking in Copy all is by pattern. Read the text before sharing it. Its embedded copying was tried in Chromium only.

- `workers`, `focused` and `reuse_baseline` are off until the owner sets them. Changing settings makes older chats of the
  project read-only; a kept candidate can be revalidated.
- Side by side is only as fast as the slowest file. References built at run time are not seen by the coverage rule.
- Settings changes wait until no project works. A waiting message is lost if RockFlow is closed.
- The health check reads. It does not show that a check passes or that a browser starts.
- `source_map` is a text search, never proof.
- A runner that hides a provider's error still leaves "unknown". SUBPROCESS_RUNNER.md, "Response contract", says what it should write.
- Evidence is dropped as a whole for a changed group of settings. Unaffected results are run again, not reused.
- "Full" means every file named like a test contributed a test that ran, not that every behavior is tested.
- A run stacked on an unaccepted candidate, a repair, a setup and one with a screenshot cannot be revalidated, only exported.
- Kept refs stay until someone deletes them, and `git push --mirror` would send them.
- Runs made before this branch can be recovered only while Git or their checkout still has the files.

- Not verified: a live model, a private runner, a real notebook host, provider-side overlap, two RockFlow processes at once.

## Moving to this branch

Nothing has to change. New settings are optional. An installed release from before `80e2419` still releases on Accept once.
A script that calls `Workspace.publish` needs the approval from `release_proposal`.

## For the reviewer

1. Can a kept result of the original be used where it should not (`_same_environment`, the fingerprint)?
2. Can evidence leave a request without being named (`_ask`, the compaction and `released` blocks)?
3. Can two tasks reach one repository or storage (`_shares`, `Workspace.uses`)?
4. Can `revalidate` carry anything that counts as an approval (`Engine._revalidation`, `Engine.revalidate`)?
5. Can anything but `Workspace.publish` with a current approval change what the next start loads?
