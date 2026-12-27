# How RockFlow uses a project's tests

Goal: an ordinary change gets finished. Only the project's behavior may stop it, never RockFlow's own bookkeeping.

## What stops changes today (reproduced on `471db17` with fictional projects)

| Case | What happens | Whose fault |
| --- | --- | --- |
| 1. A passing suite of 80 prints into one result line | "Parsed 79 identities; unittest reported 80." Nothing is written. | RockFlow could not read text |
| 2. The request removes a feature that protected tests require | The plan is refused, or the owner is sent to set up regression examples. | No step exists for it |
| 3. The original's suite is longer than its time limit | "did not complete on the original code". Nothing is written. | RockFlow waits for the wrong thing |

## Three answers, kept apart

A test run ends in one of three ways, and each has one consequence.

1. **The tests said yes or no.** A real failure, or a test that never reports, stops the change as it does now.
2. **RockFlow could not read the answer.** It reads it another way by itself: the same run's structured record, else one
   more run. Only a test still without an outcome stops the change, named in plain words. No settings advice.
3. **There is no answer yet** (time ran out). The change is written and kept. It is not offered as verified, and Continue
   runs only what is missing.

## Where names and results come from

One small driver, started by the project's own interpreter like `unittest_observer.py`, runs the same discovery with a
result object that writes one JSON line per finished test to a private file: identity, outcome, failing frames, missing
names. The text output stays for people to read. When every reader uses that record, these go away: the line parser in
`verification.test_outcomes`, `inventory_diagnostic`, the `-v`/`-b` advice, and the separate collector and observer
entry points. Adapters with their own runner keep the text path until they return the record.

## Removing a feature on purpose (case 2, built on this branch)

1. The implementer changes the program only. Existing tests stay closed to it, also when its plan names them.
2. RockFlow compares the original with the candidate, sees which functions, classes or constants are gone, and finds the
   existing tests that use them.
3. RockFlow writes the test change itself. A test that uses nothing else of the program is removed. In a test that also
   checks something else, only the assertions about the removed code go. Imports of the removed names go with them. Every
   other test stays as it is, byte for byte.
4. The owner sees those tests by name and the complete diff, and is asked **once**. The yes names this exact project,
   base, candidate, checks and list of tests. Any difference asks again. A yes to running tests is not this yes.
5. The usual proof follows: the old tests must fail on the candidate for the removed name, the remaining tests must pass
   on both versions, the independent review judges every changed test, and Accept stays a separate decision.

RockFlow does not guess. A test that cannot be separated safely stops the change before the owner is asked anything, and
the message names the test and why.

There is no new setting. The existing `project_tests` setting keeps working and uses the same proof.

## Order of work

1. Case 2, end to end. **This branch.**
2. Case 1: the performance branch made the narrow repair (one more run with printed text kept apart), merged here. The
   structured record replaces it next.
3. Case 3: one file at a time as the default for RockFlow's own runner, and answer 3 above in place of the stop.

## How we know it works

`python tests/test_everyday_tasks.py --measure` runs five fictional requests on one small shop, and counts those that finish
with nothing from the owner but one approval and Accept. The model's work is scripted and correct.

| | Finished |
| --- | --- |
| Before (`471db17`) | 1 of 5 |
| After case 2 and the narrow repair of case 1 | 2 of 5 |
| Now | 5 of 5 |

The same work worded as "Add ..." finishes 5 of 5 too. Wording no longer decides.

## What counts as evidence for a fix (changed, with the owner's approval)

Until now a request read as a fix did not accept a new project test that failed before and passes after, unless the project
had registered examples. The owner decided on 27 December 2026 that such a test is proof, and no wider than this:

- it is in a new test file, and every failure on the original is at an assertion of the test itself;
- it passes on the exact candidate;
- the independent review confirms, test by test and with its reason, that it shows the request.

A test that errors, turns an error into a value (`except`, `suppress`, `hasattr`, `dir`, `vars`, `getattr` with a default), fails elsewhere,
passed before, or is not confirmed does not count. Neither does it replace what a request
asks for by itself: a stated call and result, a registered example, a control on a page, or named code keep their own evidence.
Accept reads the confirmation again.

## What does not change

Exact candidate checks, fail-before and pass-after evidence, protected tests changed only with the owner's yes,
independent review, separate workspaces, explicit acceptance. Python 3.9, Git 2.25.1, no new dependency.
