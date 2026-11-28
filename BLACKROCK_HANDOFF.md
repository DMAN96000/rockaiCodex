# RockFlow handoff for BlackRock Test Studio

RockFlow is a portable Python coding-agent workflow. It plans and inspects a
requested change, edits an isolated Git task worktree, runs configured checks
against a pinned candidate, and gets a separate review of the actual diff and
check results. Bounded corrections can precede a verified local task commit.
Its weekly entry point feeds confirmed reproductions into the same workflow.

## Verification and release state

The frozen source has 25 files. Compared with the original RockFlow tree at
commit `8d2ff19eb2f2e6e58ff6866860fbcc80a33cf4d2`, eight are new, eight
modified, and nine unchanged. `MANIFEST.txt` and `SHA256SUMS` identify
the exact bytes. Keep host-specific configuration outside this source tree.

| Evidence | Result on Python 3.9.23 and Git 2.25.1 |
| --- | --- |
| Final-tree CLI help and full unit discovery | Passed all 38 tests, including the 25 original cases |
| Issue 8 regressions | Grep and source-read failures retain their cause and stop after one model call. Malformed JSON and invalid inspection shape exercise bounded feedback. |
| Subprocess adapter regression suite | All eight cases passed, including routing, schema validation, timeout, rate limits, cleanup, and redaction |
| Original direct and weekly demos | Both passed with real Git and behavioral checks and scripted model decisions |
| Offline subprocess smoke | Expected baseline assertion failed, then the corrected candidate passed its behavioral check and scripted review. The local task ref matched the verified candidate tree. |
| Live prerequisite mode without work-side options | Exited 1 with missing-configuration guidance |

The final run executed actual Git commands, file edits, subprocesses, and
behavioral checks in the personal cloud workspace. Model responses and
review in the demos and subprocess smoke came from scripted fixtures.
Company-specific runner integration, approved authentication, model registry
entries, and live RockAI inference all require Test Studio validation.

## Compatibility and failure classification

The reported Test Studio targets are Python **3.9.23** and Git **2.25.1**.
The final suite was run with those exact versions in the personal workspace.

| Issue | Final behavior |
| --- | --- |
| 1. Python 3.9 runtime union annotations | Uses `Optional[int]` for the command exit code and defers evaluation of the model protocol annotation. |
| 2. `hashlib.file_digest` | Incremental SHA-256 over bounded chunks gives the same digest, including for empty files. |
| 3. `Path.write_text(newline=...)` | Writes the candidate diff through a file opened with explicit UTF-8 and newline handling. |
| 4. `git init -b` | Validates the branch ref, initializes the disposable repository, and sets symbolic `HEAD`. |
| 5. `rev-list --since-as-filter` | Filters Git committer timestamps in bounded first-parent batches, includes eligible ancestors behind older timestamps, and caps eligible commits at 1,000. |
| 6. `checkout-index --ignore-skip-worktree-bits` | Loads a private index with sparse checkout disabled and exports it. A regression verifies files excluded by the source checkout still appear in the snapshot. |
| 7. `git grep -m` | Git 2.25.1 returned exit 129 and identified `-m` as the unknown switch. RockFlow limits returned matches in Python to three per file and 35 per query and keeps literal matching and read scope. |

**Issue 8.** The engine validates inspection requests before performing Git
operations. An execution failure records `inspection_failed`, retains the
underlying cause, and stops without using the invalid-response budget or
repeating the model call. Invalid JSON and contract violations still receive
bounded feedback. A read outside scope returns a safe observation.

## Generic runner contract

Set the CLI adapter to `rockflow.subprocess_adapter:SubprocessModel`.
`example/smoke-project.json` shows the project shape. The smoke harness
populates its `model_options` from a separate options JSON file.

| Options | Contract |
| --- | --- |
| `interpreter`, `runner`, `config_path` | Required absolute file paths. The interpreter must be executable. The configured virtual environment entry point is preserved. |
| `models` | Required object mapping all four roles `plan`, `implement`, `weekly`, and `review` to verified labels. Use a separate reviewer label for live smoke. |
| `request_argument`, `response_argument` | Distinct long flags, defaulting to `--request` and `--response`. |
| `request_fields`, `response_fields` | Optional key-renaming objects. Use a small approved host wrapper if the schema differs structurally. |
| `environment_provider` | Optional approved `module:callable` returning the complete child environment. The live smoke template requires it. Keep it read-only and silent. |
| `timeout`, `max_output_tokens` | Default 240 seconds and 16,000 requested output tokens. |
| `max_context_bytes`, `max_request_bytes`, `max_response_bytes` | Defaults 340,000 bytes of context, 384,000 bytes for context plus request JSON, and 1,000,000 response-envelope bytes. RockFlow also caps model text at 200,000 characters and applies its own context bound. |

Each call uses a fresh subprocess and a private temporary directory. It
passes request and response paths as argv. Default request fields are
`model_label`, `prompt`, `main_file`, `config_path`, `attachments`
(empty), and `max_output_tokens`. The prompt preserves the role instructions,
and the separate main file contains the role and JSON context, including
inspection observations or review evidence. The runner writes its response
into the precreated, empty response file. Success requires JSON booleans
`success: true` and `complete: true` and nonempty string `text`. Optional
`error` and `status_code` support failure classification.

The adapter removes at most one whole JSON fence. RockFlow parses the inner
result and rejects malformed JSON and duplicate keys. Timeout, missing or
oversized responses, nonzero exit codes, incomplete completion, and rate
limits surface as sanitized failures. A reported 429 stops the call so the
operator can follow approved retry guidance. `model_transport` records role,
label, call count, elapsed time, and category. Runner transcripts and raw
provider errors stay out of this event. The approved runner executes with
its supplied environment. Treat runner, interpreter, configuration, and
the silent authentication hook as trusted work-side inputs. Preserve
`PYTHONDONTWRITEBYTECODE=1` in the child environment or use a cache outside
both monitored worktrees.

Verify the real runner's argv, schema, context ingestion, request and
response limits, completion semantics, errors, model registry, and approved
auth with work-side tools. Confirm the reviewer receives the actual
candidate diff and check evidence. `WORK_SIDE_INTEGRATION.md` contains the
code-level contract and template details.

## Work-side observations to re-check

These locations and labels were reported during a prior work-side
investigation. Use the current work-side source and approved documentation
to verify them.

| Item | Reported observation |
| --- | --- |
| Runner entry point | `~/rockai/rockai_runner.py` |
| Runner Python | `~/rockai-env-v15/bin/python` |
| Model configuration | `~/rockai/config/rockai_config.yaml` |
| Model registry | `rockai_model_registry.py` |
| Plan, implement, weekly | `claude-opus-5.5 \| Messages` |
| Review | `gpt-6.1-sol \| Responses` |
| Existing worktrees | `~/rockai` and `~/rockai_agent`, with a previously reported uncommitted model-preferences change in the latter |

## Integration sequence

1. Use an approved transfer method for the frozen source and handoff text.
   From the source root, run `sha256sum -c /absolute/path/to/SHA256SUMS`.
   Expect 25 matching files. For approved manual text transfer, reconstruct
   from the original source plus all chunks in `SOURCE-PARTS/`. Verify the
   complete file hashes after reassembly. Restore executable mode on both
   smoke scripts using `chmod +x offline_smoke.sh live_smoke.sh` if needed.
2. In the same source directory, select the verified interpreter and run
   the portable baseline with the actual Test Studio Git on `PATH`.

   ```bash
   export ROCKFLOW_PYTHON="$HOME/rockai-env-v15/bin/python"
   "$ROCKFLOW_PYTHON" --version
   git --version
   "$ROCKFLOW_PYTHON" -B -m rockflow --help
   "$ROCKFLOW_PYTHON" -B -m unittest discover -s tests -v
   "$ROCKFLOW_PYTHON" -B -m rockflow demo
   "$ROCKFLOW_PYTHON" -B -m rockflow demo --weekly
   ./offline_smoke.sh --check
   ./offline_smoke.sh
   ```

3. Read the current runner and registry using approved internal tools.
   Record the actual CLI, input and output contract, completion semantics,
   error markers, limits, and role labels.
4. Inspect the current approved authentication mechanism on the work side.
   Verify the environment requirements and keep authentication material
   inside approved systems.
5. Map the verified settings in a work-local options JSON and connect the
   environment provider. Use the smallest mapping or wrapper required.
   Preserve existing worktree edits, host authentication, and execution
   controls. Keep publication outside this exercise.
6. Set `approved_options` to the verified work-local options file. Run
   prerequisite validation with both verified worktree roots. Only proceed
   to the second command after it passes and access is approved.

   ```bash
   ./live_smoke.sh --check --model-options "$approved_options" \
     --worktree "$HOME/rockai" --worktree "$HOME/rockai_agent"
   ./live_smoke.sh --model-options "$approved_options" \
     --worktree "$HOME/rockai" --worktree "$HOME/rockai_agent"
   ```

7. Review the retained disposable run directory. Inspect `baseline.log`,
   `run.json`, `events.jsonl`, the diff, checks, reviewer verdict and
   findings, corrections, and local task ref. Compare each worktree's
   before/after status, HEAD, and tracked-diff digests. Preserve the
   existing model-preferences edit exactly.
8. Evaluate representative real coding tasks only after the smoke passes.

## Live smoke acceptance

- The initial test failed on the intended behavioral assertion.
- The approved service completed real plan and implementation calls and
  a fresh independent reviewer call with the verified role labels.
- The candidate fixes the expected behavior. The mandatory behavioral
  check exited 0, and review returned `pass`. Any correction attempts are
  visible in the record.
- The workflow reported `ready` with behavioral verification. The local
  task ref points to the reported commit, and its tree matches the checked
  candidate. The disposable base still points to the original fixture.
- The two existing worktree evidence sets match before and after. The
  implementation remains a local task commit.

## Reporting a portable defect

Bring back only an approved, sanitized report. Include the RockFlow baseline
and affected portable file hashes, Python and Git versions, the command
shape and exit status, and whether the first failure was setup, runner
transport, model output, inspection, verification, review, or commit
finalization. Include the smallest synthetic reproduction, the expected
behavior, and relevant sanitized categories or error text. Include a
review verdict or check result only when needed to reproduce the issue.
Keep internal source, prompts, diffs, logs, infrastructure identifiers,
configuration, personal data, and authentication material in the approved
work environment. If an error cannot be shared safely, describe its
observable behavior using synthetic names and values.
