# Step 3 brief: a test that tells explanations apart

Prepared against the Step 2 tip `80fe25f` (branch `claude/sweet-fermat-qqz8qx`), read-only. No engine code
changed. Fixtures: `example/diagnosis/` (`orchard-yield`, `relay-drops`). Evidence: `python -m example.diagnosis.probe`.

## What exists

The hypothesis and experiment guidance is one text, `methodology-review` (revision 3), plus the analysis contract.

| Wanted behavior | Today | Basis |
| --- | --- | --- |
| Connect evidence across sources | Covered. A finding cites several files; a reply citing a file that was not read is refused. Both expected outcomes publish unchanged. | Tested |
| Keep observed, inferred and assumed apart | Covered: every finding carries a basis. | Read in the contract; Step 2's own tests not re-run |
| Carry a test without offering it as a change | Covered. Test items publish as evaluation or evidence, not as a change. | Tested |
| Review a method and propose an experiment | Covered for method questions, when the selector names the text. | Text read; model behavior inferred |
| Compare explanations of something that happened | No instruction asks for it. `methodology-review` tells the model to ignore it unless a method is being judged. | Tested (instructions sent); what a model does anyway is inferred |
| Propose a test that tells them apart | Not asked for and not checked. | Tested, below |

## The gap

RockFlow cannot tell a test that separates two explanations from one that only confirms the favorite. On
`relay-drops`, a reply that names one cause, skips the settings file and proposes a test that passes under
either cause is published exactly like the expected answer, and its fix is option 1, eligible to implement.
That `confirm_only` reply also publishes with `methodology-review` selected, and on `orchard-yield`. Only the fixture
grader separates them.

Tested with scripted replies on Python 3.13.18 and 3.9.25 (Git 2.43.0). Also tested: neither request selects
guidance without a model; `methodology-review` is 3963 of 4000 bytes, so it cannot absorb this; a reply with its
own `explanations` field is refused, while the expected outcome fits the existing fields.

Inferred, not tested: how often a real model compares explanations unprompted; whether the selector picks
`methodology-review` for `orchard-yield`; that an analysis cannot read Git history or run code (read in the
role instructions, not exercised). The size of the gap in practice is unknown until the baseline below is run.

## Smallest change

No new role, agent or contract version.

1. One second guidance text (working name `competing-explanations`) for "why did this happen" requests. It maps
   onto existing fields: each plausible explanation is its own finding, with the evidence against it in the
   qualification; the test is one evaluation or evidence item whose `support` lists the findings it separates
   and whose `verification` holds one expected result per explanation.
2. One rule, applied only when that text is the primary guidance: a test item must rest on at least two
   findings and state at least two different expected results, or the existing bounded correction names the
   field. A reply with no test item stays valid.

Part 2 needs your decision: guidance is "instruction text only" today, and this attaches one structural rule to
one text. Without it the behavior is requested but still unverifiable.

## Can start before Step 2 passes

- The fixtures and grader (done; they use only code already on `main`).
- A live baseline on the Step 2 build: both requests, unguided, five runs each, graded with `fixture.grade`.
  If `relay-drops` passes every run, there is no meaningful gap: keep the existing skill and add nothing.
- Drafting the text's words, name, fit and near-miss examples.

Must wait: the registry entry, the rule, revision pins and docs. They touch files the Step 2 release is changing.

## Pass/fail test

Scripted, `relay-drops`, new text selected. Pass when both hold:

- the `confirm_only` reply is not published: the run asks for a correction naming the test item, then stops with
  nothing offered;
- the `discriminating` reply publishes, `fixture.grade` returns `[]`, and no test item can be implemented.

Today the first clause fails (observed: `analyzed`, option 1 `implement_change/eligible`).

Live counterpart: the same request against the real model, five runs, `fixture.grade` returns `[]` in all five.
