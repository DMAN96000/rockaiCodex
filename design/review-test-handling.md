<!-- Kept as the note of one part. The results that count are in ../REVIEW_NOTE.md. -->
# Review note: tests that no longer describe the project, and what proves a fix

- **Branch:** `review/rockflow-test-handling-dec27`, from `review/rockflow-performance-dec27` (`471db17`, merged again up to `42d376f`).
- **Tested code commit:** `21991f35dd4304ef3b6c028c4cfe752602b9a382`, tree `f1875bf6706fe31e17273532d40f088564e67071`. Later commits change only this note and `VERIFICATION.md`.
- **Status: READY FOR REVIEW.** Not merged, not deployed. Scripted model and fictional projects only.
- Direction and order of work, one page: [design/test-handling.md](test-handling.md).
- The performance branch's own note is `REVIEW_NOTE.md` at `42d376f`.

## Please check this specifically: what counts as evidence has changed

Commit `ae93145`, alone. The owner approved it on 27 December 2026, as worded here and no wider. A request read as a fix now
accepts the project's own **new** test as proof when all of this holds:

1. it is in a file the original does not have, and in **every** check that ran it, each failure on the original is at an
   assertion written in the test itself;
2. it passes on the exact candidate;
3. the independent review passes and confirms, for that test and with a reason, that it shows the request.

An error, an error reported as a failure, a failure in setup, a helper or the program, a test that already passed, and a test
the review does not confirm (or says nothing about) do not count. Stated calls that are the whole request, registered examples,
page controls and declared page checks keep their own evidence. Code the request names needs a test of that code. Accept reads
the confirmation again. Code: `behavior_examples.own_tests`, `confirm`, `confirmation_matches`. Cases that must stop:
`tests/test_own_test_evidence.py`, class `StillStops`.

## The other change: removing a feature that protected tests describe

RockFlow finds the tests that use what the candidate no longer defines, writes their removal itself, and asks the owner once,
by name. The yes names the exact project, base, candidate, checks and tests. Every other test stays byte for byte. A test that
cannot be separated stops the run before any question. Fail-before and pass-after runs, the review and Accept are as before.
Code: `rockflow/retirement.py`, `Engine._retire`; tests: `tests/test_removed_behavior.py`. Accept now also asks Git which
protected tests a candidate changed, instead of trusting the record.

## The measure: five everyday requests on one fictional shop

`python tests/test_everyday_tasks.py --measure`. Finished means: nothing from the owner but one approval and Accept.

| | In the owner's words | Worded as "Add ..." |
| --- | ---: | ---: |
| Before (`471db17`) | 1 of 5 | not measured |
| With the feature removal (`fe57e8f`) | 2 of 5 | 5 of 5 |
| With the evidence rule | 5 of 5 | 5 of 5 |

Same result on one CPU with a 2 GB limit. The model's work is scripted and correct, so this shows what RockFlow does with good work, not how good a model's work is.

## Tests on the code commit

| Command | Environment | Passed | Failed | Skipped |
| --- | --- | ---: | ---: | ---: |
| every test `unittest discover -s tests` finds, one process per class | Python 3.9.25, Git 2.25.1, Streamlit 1.50.0 | 1892 | 0 | 3 |
| same | Python 3.13.18, Git 2.43.0, no Streamlit | 1718 | 0 | 177 |

The three skipped on 3.9 need Playwright (1) or `wheel` (2) in that Python. The offline smoke and its check exit 0. The two demos
and the conversation replay exit 2, as on the base: they stop at an approval.

## Findings of two separate reviews

Sixteen reproduced, fifteen fixed with a test that failed first, one fixed in part. The ones that mattered most: a check of kept
code was dropped with the removed one; a removal of something else was not named in the question; an ordinary request containing
"removes" dead-ended; the evidence rule skipped the named-code rule, trusted one of two checks, and credited an assertion the
program made on import. In part: "ship free instead of costing 5" is still read as swapping two page controls.

## Choices made here, for Dot to judge

- A test that asserts through a helper method does not count as proof. Strict, and it may stop ordinary work.
- A stated call inside a longer sentence is not held to that call by the engine. The reviewer is told to require exactly it.
- "20 percent instead of 10" compares two values, so it no longer needs a check of the page.
- A reply without `request_findings` confirms nothing. A private reviewer adapter that rewrites replies has to pass it through.
- A removal covers functions, classes and constants of a module. Not methods, `pytest` suites or projects with `regression_cases`.

## Open

- The offline helper is the performance branch's and does not contain this branch. It has to be rebuilt from the combined commit.
- Accept trusts a run record that was edited consistently to another kind of proof. Older than this branch as far as the code
  shows; not tested on the older code.
- A test that fails only sometimes can count: the original runs once for each check.
- Case 3 (a suite longer than its time limit) and structured test results are designed, not built.
- Not run: the browser scripts, a live model, a private runner, a notebook host.
- To try live: remove a small feature with its own tests; fix a numeric rule in plain words; send a follow-up to an accepted change.
