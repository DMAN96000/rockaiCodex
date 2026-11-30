# Subprocess runner adapter and live validation

`rockflow.subprocess_adapter:SubprocessModel` executes a configured runner
once per model call. The default request and response shape is a portable
contract exercised against a fake runner. Verify the actual host contract
using approved tools inside the integration environment.

## Confirm the contract

1. Inspect the approved runner CLI, schema, main-file ingestion, registry,
   output limits, completion semantics, and error fields. The default file
   arguments are `--request` and `--response`. Confirm that the runner puts
   the main-file contents into model input and retains the prompt instructions.
2. Confirm the available labels in the approved registry and configure all
   four roles. The reviewer receives a separate call with the actual diff
   and check results, including when it uses the implementation model.
   Same-model review can share implementation blind spots.
3. Point the adapter at the approved interpreter, runner, and config. Use an
   approved `module:callable` environment provider that returns the complete
   child environment. Implement that callable in the integration environment
   using the existing approved auth and CA settings. Keep secret values out of
   options files, prompts, and diagnostics. Keep Python bytecode out of
   monitored checkouts by retaining `PYTHONDONTWRITEBYTECODE=1` in the child
   environment or directing its bytecode cache outside both worktrees. Keep
   the hook and runner read-only with respect to both worktrees.
4. Confirm complete success, partial output, retry guidance, and rate-limit
   behavior against the approved runner. Use a narrow host-local wrapper if
   the actual schema requires structural remapping. Keep that wrapper and
   any private configuration in the integration environment.

Confirm once that the runner accepts an omitted `max_output_tokens` and
resolves the selected deployment's supported output capacity within its
remaining context window. Some SDKs choose a smaller default or require an
integer. In that case resolve the value in the approved runner or wrapper.
Keep an existing explicit scalar override for a legacy runner until its
optional-field contract has been verified. The portable engine cannot
discover a private deployment's limits from its label.

For a standalone environment hook outside the Python import path, the
project can use an absolute file reference such as
`/approved/integration/environment.py:build_env`. An installed module
reference still works. A simple module name can also resolve to a Python
file beside the configured runner. Install package dependencies in the
RockFlow interpreter.

## Configure the portable adapter

The runner must accept the arguments as an argv array with two absolute
file paths and write to the precreated empty response file. Its working
directory is a private temporary directory. The default request has
`model_label`, `prompt`, `main_file`, `config_path`, and `attachments`
(empty). Only an explicit override adds `max_output_tokens`. The prompt
includes the role instructions. `main_file` contains a JSON object with
`role` and `context`, including inspection observations and review evidence
where applicable. The default response fields are `success`, `complete`, and
`text`, with optional `error` and `status_code`. The adapter requires both
booleans to be true and preserves strict model JSON parsing after removing
at most one whole JSON fence.

When the dashboard runs a task with a model from its model list, the adapter's
`for_model()` sends that entry's `deployment` as `model_label` for every role,
including review, and adds `api_type` from the same entry. Without a selected
model, `api_type` is never sent and the configured role labels apply as before.
Rename the field with `request_fields` like any other request field. Confirm
in the integration environment that the runner accepts `api_type` and routes
each listed deployment, or leave the dashboard's model list without that entry.

Save approved options as a local JSON object. Set `interpreter`, `runner`,
and `config_path` to absolute file paths and `models` to all four verified
role labels. Set `environment_provider` to the approved host-local hook.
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
context and reply bounds still apply.

A response is classified as a rate limit when it carries status `429`, a
rate-limit error code, or error text naming rate limiting, including an SDK
exception name ending in `RateLimitError`. The adapter reports a sanitized
rate-limit failure so the operator can retry when allowed.

### Response contract

The runner writes one JSON object to the response file. Rename any field with
`response_fields`.

| Field | Meaning |
| --- | --- |
| `success`, `complete` | Both must be `true` for the reply to be used. |
| `text` | The model's reply: one JSON object, optionally in a single JSON fence. |
| `finish_reason` | Optional. Compared case-insensitively. `length`, `max_tokens`, `max_output_tokens` and `model_length` mean the output limit was reached. `stop`, `end_turn` and `stop_sequence` mean a normal finish. `content_filter`, `tool_use`, `tool_calls` and `refusal` are also recognized. |
| `usage` | Optional token counts: an object, or a JSON string holding one. Read as input tokens: `input_tokens`, `prompt_tokens`, `inputTokens`, `promptTokens`, `promptTokenCount`. Read as output tokens: `output_tokens`, `completion_tokens`, `outputTokens`, `completionTokens`, `candidatesTokenCount`. Read as total tokens: `total_tokens`, `totalTokens`, `totalTokenCount`. Values are whole numbers, digit strings or whole floats. |
| `error`, `status_code`, `retry_after` | Optional failure details, used for rate limits, quota and context-window errors. |

Anything RockFlow cannot read is reported rather than dropped. The run's
model diagnostics and `talk show` list:

- **Unmapped runner fields:** envelope fields with no mapping, such as a
  `stop_reason` that needs `"finish_reason": "stop_reason"` in `response_fields`.
- **Unrecognized usage shape:** usage that holds none of the names above, as its
  type and key names.
- **Unrecognized finish reason:** a finish reason outside the list above.

Only names and short enum values are kept, never field values or reply text.

How a reply that cannot be used is handled:

- **Output limit reported by the runner** (`finish_reason` is an output-limit
  reason): the call stops at once with `output_limit`. The same request cannot
  fit more output, so it is not repeated. RockFlow never raises the limit
  itself; ask for a smaller step, or raise it in the runner's own configuration.
- **Reply cut off without such a report:** the reply is invalid JSON. The next
  attempt carries the error and asks for a shorter, complete object.
  - The role stops early if the model sends the identical reply again.
  - It also stops after two replies that hit a confirmed output limit, from an
    adapter that reports the limit without failing.
  - Otherwise it stops when the configured `invalid_responses` budget is spent.
  - The final error names the likely cause: no `finish_reason` reported, an
    unrecognized one, or a normal finish, which means malformed JSON rather than
    truncation.
- **Timeouts and other temporary failures** are still retried within
  `temporary_retries`.

`example/smoke-project.json` supplies the actual CLI project format. The
smoke scripts populate its `model_options` and write the runnable project
JSON into the disposable directory. To see the fully resolved offline
example, run the offline smoke and open `project.json` there.

## Run the portable checks in the integration environment

Start from the RockFlow source root. Verify the runtime and portable
baseline first.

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

After runner validation, set `approved_options` to the path of the
host-local options JSON. Run the prerequisite check with both actual
worktree roots, then rerun the command without `--check` to run the live
smoke test.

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
the exact retained disposable directory when finished. Live inference
remains unverified until this acceptance is observed in the integration
environment.

## Live validation scenarios

Use a disposable application branch for these live checks:

1. Have the reviewer return a substantive block. Continue the turn, verify
   each original finding is assessed against the correction, and confirm the
   target branch stays at its original commit until explicit acceptance.
2. Fix a known boundary case through an existing public function. Confirm
   `talk show` names the same test failing an assertion on the baseline and
   passing on the candidate. Record the trees and check name.
3. Request an analysis with two recommendations. Start a fresh shell in the
   same session and request "Implement recommendation 2". Compare the plan,
   diff and tests with the selected recommendation.
4. For an incomplete review, inspect `talk show`, then use `talk continue`.
   Confirm the saved tree, rerun check results and fresh review. Ask for an
   explanation and compare its cited implementation with the candidate diff.

## Evaluate the Parcel Dispatch challenge

Set `approved_python` to the integration environment's Python entry point
and `approved_options` to the approved runner options JSON. Use that
environment's Git from `PATH`. Run the portable checks above, then evaluate
the fictional challenge through the approved runner:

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
app for this trial. Keep credentials and runtime configuration in their
approved environment.
