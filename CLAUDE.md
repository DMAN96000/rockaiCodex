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
