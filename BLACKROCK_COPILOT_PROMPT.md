# Paste into the approved BlackRock coding assistant

Finish the company-specific integration of the frozen RockFlow package in
BlackRock Test Studio. Read `BLACKROCK_HANDOFF.md` and
`WORK_SIDE_INTEGRATION.md`. Treat the current approved RockAI implementation,
configuration, model registry, and internal documentation as authoritative.
The paths and labels in the handoff are prior observations to verify.

Start with a read-only assessment. Identify the actual RockFlow source
root, interpreter and Git versions, and the two existing RockAI worktrees.
Record their HEAD and status. Identify and preserve any unrelated local
edits, including the previously reported model-preferences change.
Inspect the approved RockAI runner CLI, request and response schema,
context ingestion, role labels, completion semantics, rate-limit behavior,
and size limits. Inspect the existing approved auth mechanism using
work-side tools. Keep any sensitive material in approved internal systems.

Verify the received source with `MANIFEST.txt` and `SHA256SUMS`. Run the full
portable test suite under actual Test Studio Python and Git before making
live calls. Confirm the CLI, direct demo, weekly demo, and fake-runner smoke
if the runtime permits. The personal environment verified the 38-test suite,
including the 25 original cases, on Python 3.9.23 and Git 2.25.1 with scripted
model replies in the demos and offline smoke. Treat that as portable
evidence only.

Make the smallest approved work-local configuration or wrapper that can
connect the existing runner to `rockflow.subprocess_adapter:SubprocessModel`.
Reuse approved RockAI model and authentication infrastructure. Keep host
settings outside the frozen source. Preserve RockFlow's existing planning,
inspection, editing, behavioral checks, separate review, bounded correction,
and local task commit. Leave portable orchestration and unrelated current
workflows intact. Keep both original RockAI worktrees read-only throughout.
Do not push, merge, publish, or open a pull request.

Use the schema and exact commands in `BLACKROCK_HANDOFF.md`. Confirm that
plan, implement, and weekly route to the verified implementation label and
review routes to a separate verified reviewer label. Exercise `live_smoke.sh
--check` with the real options file and verified worktree roots. After
prerequisites pass and the call is approved, execute one disposable
`live_smoke.sh` run with real inference. Inspect the baseline failure,
actual model calls, plan, changed files, behavioral check, review verdict
and findings, corrections, and local task ref and commit tree. Compare the
before/after worktree evidence. A successfully parsed runner response or
passing prerequisite check alone does not establish live acceptance.

Return the exact commands, runtime versions, test results, safe role and
model labels, call counts, relevant sanitized errors, run ID and status,
check results, review verdict, task-ref verification, and worktree
preservation evidence. Report blockers and partial progress precisely.
Claim live acceptance only after actual approved inference and all smoke
checks pass. If a portable defect appears, prepare the synthetic, sanitized
report described in the handoff. Keep internal files, authentication
material, confidential configuration, and proprietary logs on the work
side. Leave evaluation on real work tasks for after the disposable smoke
passes.
