# Work-side runner and live validation

## Applying the Pilot 2 update in TST Studio

From the clean **RockFlow engine checkout** on `engineering-pilot-refinements`, run:

```sh
git pull --ff-only origin engineering-pilot-refinements
python -m unittest discover -s tests -v
```

Use the existing application checkout, project JSON, private runner, session and
run storage. The generic engine needs no company SDK. In a new terminal, run
`python -m rockflow --session /path/to/session talk show` to check the selected
project. Then make a model-backed analysis call to verify the provider actually
loads. For a standalone environment hook outside the Python import path, the
project can use an absolute file reference such as
`/approved/integration/environment.py:build_env`. An installed module reference
still works. A simple module name can also resolve to a Python file beside the
configured runner. Install package dependencies in the RockFlow interpreter.

Confirm once that the private runner accepts an omitted `max_output_tokens`
and resolves the selected deployment's supported output capacity within its
remaining context window. Some SDKs choose a smaller default or require an
integer. In that case resolve the value in the approved runner or wrapper.
Keep an existing explicit scalar override for a legacy runner until its
optional-field contract has been verified. The portable engine cannot discover
a private deployment's limits from its label.

Use a disposable application branch for these live checks:

1. Have the reviewer return a substantive block. Continue the turn, verify each
   original finding is assessed against the correction, and confirm the target
   branch stays at its original commit until explicit acceptance.
2. Fix a known boundary case through an existing public function. Confirm
   `talk show` names the same test failing an assertion on the baseline and
   passing on the candidate. Record the trees and check name.
3. Request an analysis with two recommendations. Start a fresh shell in the
   same session and request “Implement recommendation 2”. Compare the plan,
   diff and tests with the selected recommendation.
4. For an incomplete review, inspect `talk show`, then use `talk continue`.
   Confirm the saved tree, rerun check results and fresh review. Ask for an
   explanation and compare its cited implementation with the candidate diff.

## Verification and recovery pilot

1. Fetch `verification-recovery` into a separate RockFlow checkout. Use the
   approved RockAI adapter config that completed the earlier Sonnet analysis.
   Keep its interpreter, authentication and environment provider in TST.
2. Run `python -m unittest discover -s tests -v`. Then run
   `python -m example.conversations.demo --model-config /path/to/approved.json`.
   This creates fresh fictional targets using the updated verification catalog.
   Compare Sonnet's selected checks and baseline/candidate outcomes with the
   operator objective. The primary tracker display calls for `waiting`, the
   compact alternative for `missing-only`, and reopening for `reopened`.
3. To exercise the previously paused TST run, use this RockFlow version with
   the original session, run storage and **original project config**. Run
   `python -m rockflow --session /path/to/original-session talk`. If the
   product question is pending, run the following command.

   ```sh
   python -m rockflow --session /path/to/original-session talk "Show populated dependencies and mark missing ones as Not recorded. Do not change reopening yet. Only the waiting behavior applies to this request."
   ```

   Confirm the run ID and checkout stay the same, the revised selection retains
   mandatory gates, and the waiting check passes before review. Keep the run
   record for the comparison.
4. Register Activities using the preview and registration commands in
   [README.md](README.md#register-an-existing-checkout). Substitute its actual base
   branch and project Python executable (on Windows, typically
   `path/to/venv/Scripts/python.exe`). Supply `--checks-from` if Activities
   uses an external harness or custom runner command. Verify that baseline
   counts match the project team's known suite and dependencies load from
   the intended environment. Use one small objective and review the candidate
   diff and test evidence before the normal internal Git review.


`rockflow.subprocess_adapter:SubprocessModel` executes a configured runner
once per model call. The default request and response shape is a portable
contract exercised against a fake runner. Verify the actual host contract
using approved tools inside the work environment.

## Confirm the contract

1. Inspect the approved runner CLI, schema, main-file ingestion, registry,
   output limits, completion semantics, and error fields. The reported file
   arguments are `--request` and `--response`. Confirm that the runner puts
   the main-file contents into model input and retains the prompt instructions.
2. Confirm the available labels in the approved registry and configure all
   four roles. The reviewer receives a separate call with the actual diff
   and check results, including when it uses the implementation model.
   Same-model review can share implementation blind spots.
3. Point the adapter at the approved interpreter, runner, and config. Use an
   approved `module:callable` environment provider that returns the complete
   child environment. Implement that callable on the work side using the
   existing approved auth and CA settings. Keep secret values out of options
   files, prompts, and diagnostics. Keep Python bytecode out of monitored
   checkouts by retaining `PYTHONDONTWRITEBYTECODE=1` in the child environment
   or directing its bytecode cache outside both worktrees. Keep the hook and
   runner read-only with respect to both worktrees.
4. Confirm complete success, partial output, retry guidance, and rate-limit
   behavior against the approved runner. Use a narrow work-local wrapper if
   the actual schema requires structural remapping. Keep that wrapper and
   internal configuration in the work environment.

## Configure the portable adapter

The runner must accept the arguments as an argv array with two absolute
file paths and write to the precreated empty response file. Its working
directory is a private temporary directory. The
default request has `model_label`, `prompt`, `main_file`, `config_path`,
and `attachments` (empty). Only an explicit override adds `max_output_tokens`. The prompt includes the
role instructions. `main_file` contains a JSON object with `role` and
`context`, including inspection observations and review evidence where
applicable. The default response fields are `success`, `complete`, and
`text`, with optional `error` and `status_code`. The adapter requires
both booleans to be true and preserves strict model JSON parsing after
removing at most one whole JSON fence.

Save approved options as a local JSON object. Set `interpreter`, `runner`,
and `config_path` to absolute file paths and `models` to all four verified
role labels. Set `environment_provider` to the approved work-local hook.
The hook may be omitted for portable use with an existing ambient
environment. The live template requires the hook explicitly.

| Optional key | Default or format |
| --- | --- |
| `request_argument`, `response_argument` | `--request`, `--response` |
| `request_fields`, `response_fields` | Objects mapping supported field names to replacement field names |
| `timeout` | 240 seconds |
| `max_output_tokens` | Omitted by default. Optional integer or per-role map. |
| `max_context_bytes` | 340,000 bytes in the serialized main file |
| `max_request_bytes` | 384,000 combined main-file and request JSON bytes |
| `max_response_bytes` | 1,000,000 bytes in the response envelope |

These are portable defaults. Compare measured UTF-8 file sizes with the
host's per-file, total-file, and prompt limits, including any host-side
envelope overhead. Configure the stricter limits. The existing RockFlow
context and reply bounds still apply. The adapter reports a sanitized
rate-limit failure so the operator can retry when allowed.

`example/smoke-project.json` supplies the actual CLI project format. The
smoke scripts populate its `model_options` and write the runnable project
JSON into the disposable directory. To see the fully resolved offline
example, run the offline smoke and open `project.json` there.

## Run in Test Studio

Transfer the changed source through approved channels. Start from the
RockFlow source root. Verify the runtime and portable baseline first.

```bash
export ROCKFLOW_PYTHON="$approved_python"
"$ROCKFLOW_PYTHON" --version
git --version
"$ROCKFLOW_PYTHON" -B -m rockflow --help
"$ROCKFLOW_PYTHON" -B -m unittest discover -s tests -v
"$ROCKFLOW_PYTHON" -B -m rockflow demo
"$ROCKFLOW_PYTHON" -B -m rockflow demo --weekly
./offline_smoke.sh --check
./offline_smoke.sh
```

After work-side approval and runner validation, set `approved_options` to
the path of the work-local options JSON. Run the prerequisite check with
both actual worktree roots, then rerun the command without `--check` to
run the live smoke test.

```bash
./live_smoke.sh --check --model-options "$approved_options" \
  --worktree "$approved_source_worktree" --worktree "$approved_agent_worktree"
```

The prerequisite command checks local files, the environment hook's return
shape, and worktree access. Only the live run establishes service access.
Success requires the baseline behavioral assertion failure, recorded plan
and implementation calls, a fresh reviewer call, a passing behavioral
check, and a local task ref matching the verified candidate tree. Compare
the two worktree status records and tracked-diff digests. Together they
detect changes to previously dirty tracked files as well as new status
changes. The script prints the retained diagnostics directory and exits
nonzero if acceptance fails. Read the blocked run's `run.json` and its
sanitized `model_transport` and `inspection_failed` events. Remove only
the exact retained disposable directory when finished. Live RockAI
inference remains pending until this acceptance is observed at work.

## Transfer and evaluate the reliability branch

Use an approved checkout on the work machine. From the portable repository
root, fetch the new branch and open a separate worktree:

```bash
git fetch origin refs/heads/reliability:refs/remotes/origin/reliability
git worktree add --detach ../rockflow-reliability origin/reliability
cd ../rockflow-reliability
```

Set `approved_python` to the work-side Python entry point and
`approved_options` to the existing approved runner options JSON. Use the
work-side Git from `PATH`. Run the portable checks above. To evaluate the
fictional Parcel Dispatch challenge through the approved runner:

```bash
challenge="$(mktemp -d)/dispatch"
"$approved_python" -B -m example.reliability_demo \
  --destination "$challenge" \
  --adapter rockflow.subprocess_adapter:SubprocessModel \
  --model-options "$approved_options"
"$approved_python" -B -m rockflow --config "$challenge/project.json" \
  change "$(cat "$challenge/request.txt")"
```

Open the reported run record and inspect its discovery, candidate diff,
check evidence, and separate review. Require both configured suites to
pass and the task commit to match the verified tree. Use the disposable
app for this trial. Keep work credentials and runtime configuration
in their approved environment.
