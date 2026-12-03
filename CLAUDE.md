# CLAUDE.md: RockFlow Engine

## What RockFlow is
RockFlow is a generic, model-agnostic coding partner that works on a target Git
repository through conversation. For each implementation it works in an isolated
candidate branch, runs tests, gets an independent model review, evaluates evidence
against the base, and only updates the target's main branch after explicit user
acceptance. It keeps lightweight per-project conversation history and notes.
The goal is a practical engineering partner, not a complicated agent pipeline.

## Personal/company separation (non-negotiable)
- This repository is personal and must stay generic. Never add company code, data,
  internal paths, hostnames, credentials, private configuration, raw company logs, or
  proprietary identifiers, including in tests, docs, fixtures, and commit messages.
- Company-specific pieces (model runners, environment providers, adapter configs) live
  outside this repo and connect only through the generic adapter interface.
- Engine logic must not depend on a specific model vendor or model name. Model choice
  belongs in configuration or adapters.
- If input looks like it came from a company environment, stop and ask before using
  it. Use fictional examples.

## Compatibility constraints (hard requirements)
- The integration environment runs Python 3.9 and Git 2.25.1. Engine code and tests
  must work on both.
- Python: no 3.10+ syntax or stdlib. Common traps: `match`, `X | Y` in annotations
  evaluated at runtime, and `hashlib.file_digest` (3.11).
- Git: no commands or flags newer than 2.25.1. 2.25.1 rejects `git grep -m` /
  `--max-count` and `rev-list --since-as-filter`. `git switch` and `git restore` exist
  there but are marked experimental; use the classic porcelain and plumbing already
  in `rockflow/git.py`. Add or update tests when touching Git invocation.
- Git 2.25.1 exits with a fatal config error if the global config sets
  `gpg.format = ssh`. Run 2.25.1 checks with an isolated `HOME`.
- Passing on newer versions does not establish compatibility. Before claiming it, run
  the suite on Python 3.9 with Git 2.25.1 first on `PATH`, or say it was not run.
- README.md and VERIFICATION.md state the supported versions too. If this section
  changes, change them in the same commit.
- Avoid new third-party dependencies unless discussed first.
- The engine and target application may run on different Python interpreters. Never
  assume the engine's interpreter runs the target's tests.

## Commands
- Engine tests: `python -m unittest discover -s tests -v`
- Offline demos: `python -m rockflow demo` and `python -m rockflow demo --weekly`
- Conversation replay: `python -m example.conversations.demo`
- Subprocess adapter smoke: `./offline_smoke.sh --check`, then `./offline_smoke.sh`
- Run the tests and both demos after changing lifecycle behavior; add the replay for
  conversation, memory, or acceptance changes and the smoke for adapter changes.
- Run relevant tests before reporting completion. Report exact results, including
  failures, skips, and tests that could not run. Never claim success when verification
  is incomplete.

## RockFlow runtime behavior (requirements for what the engine does)
- Autonomy: implement clear requests directly. Discuss genuinely consequential design
  choices first.
- Repository freedom: inside the candidate, read and modify any relevant file. No
  manual file scoping or mode selection by the user.
- External safety: when operating on a target repository, RockFlow must not cause
  external side effects (emails, live-data writes, network actions beyond the model
  call). Git cannot undo them.
- Acceptance: never modify the target's main branch or push without explicit user
  acceptance. Acceptance must be inspectable and safe.
- Memory: per-project history and notes record decisions, rejected approaches,
  preferences, and known issues, clearly separating facts from hypotheses.
- Models: no user-managed token budgets or hand-edited output limits. Capacity and
  limits are the engine's job.
- Setup: normal use must not require per-terminal environment setup such as manual
  PYTHONPATH changes.
- Interface: keep it simple, conversation-first, and focused on everyday use. No
  unnecessary dashboards, configuration panels, or workflow controls.

## Lessons from live pilots (keep these protections in place)
- Characterization tests can pin the very bug the next change is meant to fix. Check
  whether each assertion preserves behavior the request intends to change.
- Invalid or truncated model output needs real diagnostics (response length, stop
  reason, usage when available) so causes are proven, not guessed.
- Do not repeat an identical model call that fails deterministically. Change something
  meaningful, or stop and report.
- A configuration change must not silently strand an in-progress conversation. Explain
  what happened and the safe way forward.
- An import failure on the base is not behavioral proof. Proof-of-fix should use public
  behavior that exists on both base and candidate.
- Tests of date- or policy-sensitive logic must control those inputs and avoid
  real-date assumptions.

## Related instruction files
- This file is authoritative. `AGENTS.md` covers repo mechanics (where lifecycle logic
  lives, which files to read first, what to run after changing behavior) and is not a
  second source of policy. If the two disagree, follow this file and flag the conflict
  instead of silently choosing.

## How Claude Code should work in this repo
- Before implementing, inspect the existing architecture, relevant callers, tests, and
  Git state. Reuse established patterns. Do not invent abstractions or redesign
  working components without a concrete reason.
- Preserve existing behavior unless the task says to change it. Keep diffs focused. No
  drive-by refactors or reformatting.
- Engine tests use scripted model responses only, with no real model calls.
- Normal development tools are fine: GitHub, documentation, package docs, and so on.
  The runtime network restriction above applies to RockFlow's behavior, not to your
  development work.
- Work on feature branches. Do not merge to main, push branches, or force-push
  without my explicit approval.
- If work drifts into unrelated worktree, branch, or dirty-repo workarounds, stop and
  explain instead of piling on fixes.
- Don't guess paths, flags, or APIs. Check the code, or ask.

## Verification standards
- For bug fixes and behavior changes, demonstrate fail-before, pass-after whenever
  practical.
- For behavior-preserving refactors, verify equivalence and regression coverage.
- Never manufacture a failing test merely to satisfy a proof requirement.
- A green suite or a passing model review alone is not proof of a fix.
- Independent review must remain separate from implementation. Never bypass review or
  present an unreviewed candidate as verified.

## Safeguards and approval
- Act autonomously when implementing or strengthening safeguards (isolation, review,
  proof-of-fix, acceptance checks) and improving their tests.
- Get my approval before removing or weakening a safeguard, or changing the
  acceptance contract.

## Reporting at the end of each task
1. What changed and why (brief, by file).
2. Tests added and what each proves.
3. Test results with exact pass, fail, and skip counts.
4. Limitations and anything unverified.
5. Live validation still needed: what scripted tests cannot prove, written as
   concrete scenarios for the real integration environment.
6. Integration notes for private adapters, described generically.

## Communication style
- Direct, concise, practical. No filler.
- For multi-step changes I must run in another environment, prefer one downloadable
  Python updater script (with backups and clear output) over long pasted commands.
- Give combined, correct, copyable commands. Don't make me run many small peek
  commands.

# RockFlow Development Context

Current state of the Step 2C architecture correction. The policy sections above stay
authoritative. Executed evidence lives in [VERIFICATION.md](VERIFICATION.md).

## Product intent
- RockFlow is a conversational engineering partner. The user selects a project, asks
  questions, reviews evidence and may explicitly select a repository change.
- Analysis, discussion, evidence collection, evaluation planning and implementation
  have different effects. Only implementation writes, and only in an isolated
  candidate that is checked, independently reviewed and explicitly accepted.
- The user should not need to phrase recommendations in classifier-friendly language:
  what an option permits comes from structured records, not wording.

## Current lineage
- Base before this session: `955fe9dd6a1f341944411bc96d6aa704bbd35848`
- Commit A: `f47ddfe`
- Commit B: `3735f5a029459aca0da995a45573b8f8776c5479`
- Commit C: `78b81e3` (presentation and behavioral proof)
- Review fixes: `3238426` (Reviewer A and B findings, each reproduced first)
- Evidence record: the documentation commit that follows `3238426`; it changes only
  CLAUDE.md and VERIFICATION.md (a commit cannot name its own hash).
- Branch: `claude/sweet-fermat-qqz8qx`. Unpushed until explicitly approved.
- No earlier Step 1, Step 2 or stabilization commit was rewritten. A + B is the
  supported checkpoint; Commit A alone is not.

## Why this architecture changed
Confirmed defects (all fixed locally, automated-verified; live TST pending):
1. Prose punctuation could change implementation eligibility without changing substance.
2. First-word edit phrasing could bypass outside-action or production-action checks.
3. Detailed repository patches could be classified as discussion.
4. A stored discussion, evidence or evaluation item could reach candidate creation
   through another entry path.
5. Display numbers were not stable identity.
6. Tests could prove Option 2's text was transported while Options 1 and 2 produced
   the same unrelated edit.
7. Candidate planning was not limited by the selected item's validated targets.
8. Button visibility was not an engine-level safety gate.
9. Cross-project evidence and implementation authority were ambiguous.

Conclusion: new analyses use a structured actionable-item contract. The model proposes
intent and content; RockFlow assigns stable identity, validates eligibility and decides
the effective action. New structured records are authoritative. The prose classifier
(`rockflow/actions.py`) remains for historical records only.

## Commit A: contract and compatibility
- Contract `rockflow.analysis.v2` (`rockflow/items.py`), pinned in the run record before
  the first model call; retry and resume keep the pinned version.
- Structured findings (basis observed|inferred|assumed, inspected citations), items
  (intent, support, tradeoffs, blockers, targets, verification), open questions.
- Strict validation with field-named errors through the existing bounded correction.
- Published snapshot: stable IDs, display map, effective actions, reason codes, digest.
- A damaged new-format record is refused (`integrity`); it never falls back to legacy.
- Guidance revision 3. Historical records stay readable and are never rewritten.
- The compatibility projection (`analysis`, `next_actions` in run.json) remains,
  regenerated from and checked against the snapshot on every read.
- Limitation: Commit A alone has 11 Streamlit dashboard fixture/expectation gaps
  (22 test executions, both entry points). They were conversion gaps, not engine
  defects; Commit B migrates them. Do not claim Commit A passed the dashboard suite.

## Commit B: stable selection and authoritative hand-off
- Stable item and finding IDs; immutable display-number-to-item-ID map.
- Binding: project identity, conversation, turn, run, item ID, digest, display number,
  origin (`typed`, `button`, `routed`, `api`), bound before planning.
- One gate in `Engine.change` for every item-based entry: effective action is
  authoritative; discussion, evidence, evaluation, held, suppressed, invalid and damaged
  items never reach candidate creation.
- Retry and resume use the saved item and digest; refresh creates new identities and
  invalidates old selections. Plans and replans cannot exceed validated targets.
- Independent direct changes still work. Legacy untyped answers require a refresh;
  in-progress legacy candidates keep their saved safeguards.
- Cross-project transfer is evidence-only: digest-verified findings, bases,
  qualifications, citations, source commit and provenance. The source item's intent,
  targets, verification, eligibility and write permission never transfer; the
  destination plans its own targets; `transferred_evidence.write_permission` is
  `not_transferred`.
- Evidence at B: default suite 529 tests OK (75 skipped); Streamlit dashboard suite
  74 OK; selection suite 20 OK on Python 3.13 and 3.9; seven-journey replay passed.
  The full compatibility matrix was deferred to the end.

## Commit C: presentation and behavioral proof
- Conversation and Details render from the same verified published item
  (`rockflow.items.checked`, `rockflow.dashboard.view.option_actions`): title,
  description, effective action, held-back reason, tradeoffs, qualifications,
  verification, targets.
- Only an eligible change gets "Implement option N"; its button sends the item's
  binding (`origin: button`) through the same gate as typing. A stale button starts
  nothing. Showing an answer starts nothing.
- Held turns ("Do not implement yet.", "No implementation yet.", "Analysis only.") are
  routed as analyses without intake; options are described, none offered; a later
  explicit selection works. Routing and presentation use one rule (`rockflow.items.held`).
- Legacy answers offer "Refresh this answer" instead of Implement; damaged published
  answers show only why they cannot be used.
- Review enforcement: the reviewer receives `selected_option` (item, targets, required
  verification, engine `target_changes`, unselected alternatives) and must return a
  `selection` comparison. A pass is turned into a block when the selected option is not
  implemented, a required verification is unmet, an unselected option's behavior is
  present, or a target is unchanged. A pass without the comparison is invalid.
- Two-option fixture (`example/conversations/options.py`, `tests/test_options_journey.py`):
  Option 1 (per-row reason) and Option 2 (group-header reason) edit the same file.
  Typed and button selection of Option 2 produce the same diff; rendered HTML proves
  Option 2's behavior and Option 1's absence; required tests pass and the optional
  runner case is reported as skipped; destination unchanged before acceptance and after
  declining; a restart resumes the same binding; Option 1 code under Option 2's identity
  is blocked by review and never eligible for acceptance.

## Review fixes (`3238426`)
Each finding was reproduced on `78b81e3` (a test fails there) before it was fixed.
- Reviewer A (contract and compatibility): a snapshot whose source commit differs from
  the run's base, or whose findings or items are structurally incomplete under a valid
  digest, is damaged; an item recorded as eligible with blockers, no targets or no
  required verification is refused as damaged; unknown field names in validation errors
  are sanitized (a lone surrogate crashed the record write); a created target colliding
  with a directory that differs only in case is refused; routing reads a structured
  answer only through its checked snapshot, and a direct change after a damaged answer
  stops as `integrity`.
- Reviewer B (selection, boundary, dashboard, wrong option): option 1 after option 2's
  unaccepted candidate was layered on it, so acceptance would bring both; it now starts
  from the configured base. A one-file revision of a selected candidate was always
  blocked (its untouched target counted as unchanged); target changes and the reviewer's
  `whole_diff` now cover the whole change from the configured base. Several hold
  phrasings were routed by the model (one started a change) and two change requests were
  shown as held; one rule now serves both. A refused selection left the turn pending in
  routing so every later message was refused; it now ends the turn (`handoff_stopped`,
  `selection`) and the answer stays selectable. The conversation tooltip now names the
  option's files, as Details does.
- Known limitation: when two options edit the same file, telling them apart in the diff
  relies on the independent reviewer's comparison; the engine enforces that the
  comparison exists and is consistent, not its judgment.

## Safety invariants
Future changes must preserve:
1. Analysis-only requests remain read-only.
2. Guidance has no write authority.
3. A displayed button is not the safety boundary.
4. Every item-based candidate route uses the authoritative engine gate.
5. Ineligible or damaged items stop before planning or worktree creation.
6. Stable identity does not depend on list order or mutable prose.
7. Candidate scope cannot silently exceed validated targets.
8. Retry and resume use the saved item and digest.
9. Refresh cannot silently redirect an earlier selection.
10. Cross-project evidence never transfers write permission.
11. Independent review compares the selected item with the actual diff, tests and behavior.
12. The unselected alternative's distinct behavior must be absent.
13. Explicit acceptance remains required.
14. Historical records are never silently rewritten.
15. Damaged structured records never fall back to legacy behavior.

## Review checklist
- Is the structured item still authoritative?
- Can any non-implementation kind reach `Engine._start` or worktree creation?
- Can a list reorder change selection?
- Can a stale or mismatched digest proceed?
- Can planning or replanning add unapproved targets?
- Can cross-project evidence grant write authority?
- Can a test pass while the wrong option's behavior is implemented?
- Do the conversation and Details show the same item, action and reason?
- Is automated evidence being confused with live TST evidence?
- Is any confirmed defect still reachable?

## Status legend
Confirmed defect · Fixed locally · Automated-verified · Live-TST-verified · Deferred ·
Not yet tested. Nothing in this work is Live-TST-verified yet.

## Final evidence (tested commit `3238426`, clean export)
- Python 3.13.18 + Git 2.43.0: 555 tests OK, 79 skipped (78 need Streamlit; 1 needs
  setuptools in a fresh venv).
- Python 3.9.25 + Git 2.25.1 (isolated HOME): 555 OK, 80 skipped (78 Streamlit; 2 need
  `wheel` in the interpreter).
- Python 3.9.25 + Streamlit 1.50.0 + Git 2.25.1: 555 OK, 2 skipped (the same 2 `wheel`).
- Standard demo, weekly demo, seven-journey replay, offline smoke check and smoke: all
  exit 0 (Python 3.13). No failures or errors anywhere. All automated-verified.

## Remaining gates
- Live TST validation (nothing here is Live-TST-verified).
- Push approval.

## Deferred work
- Removal of the compatibility projection (follow-ups, routing and the implementation
  context still read it; moving them all is not bounded here).
- Rendered-UI/browser inspection.
- Additional specialist guidance.
- Generic plugin or prompt-pack systems.
- Broader orchestration.
- Step 3.

## Related documents
- [AGENTS.md](AGENTS.md): repository operating rules.
- [INTEGRATION.md](INTEGRATION.md): host and adapter integration.
- [VERIFICATION.md](VERIFICATION.md): executed test evidence.
- [README.md](README.md): user-facing overview.
