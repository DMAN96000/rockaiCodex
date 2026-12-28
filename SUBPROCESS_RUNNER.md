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
(empty). `config_path` is optional: when it is not configured, the request
has no `config_path` field at all. Only an explicit override adds
`max_output_tokens`. The prompt
includes the role instructions. `main_file` contains a JSON object with
`role` and `context`, including inspection observations and review evidence
where applicable. The default response fields are `success`, `complete`, and
`text`, with optional `error` and `status_code`. The adapter requires both
booleans to be true and preserves strict model JSON parsing after removing
at most one whole JSON fence.

When the dashboard runs a task with a model from its model list, the adapter's
`for_model()` sends that entry's model identifier as `model_label` for every
role, including review, and adds `api_type` from the same entry. Without a
selected model, `api_type` is never sent and the configured role labels apply as
before. [Named models](#named-models) describes the full contract.

Save approved options as a local JSON object. Set `interpreter` and
`runner` to absolute file paths and `models` to all four verified role
labels. Set `config_path` to an absolute file path only if the runner reads a
configuration file; when it is set, it must name a readable file. Set `environment_provider` to the approved host-local hook.
The hook may be omitted for portable use with an existing ambient
environment. The live template requires the hook explicitly.

| Optional key | Default or format |
| --- | --- |
| `request_argument`, `response_argument` | `--request`, `--response` |
| `request_fields`, `response_fields` | Objects mapping supported field names to replacement field names |
| `timeout` | 240 seconds, for every role without its own |
| `role_timeouts` | Omitted by default. Optional map of role to seconds, 1 to 900: see [Deadlines per stage](#deadlines-per-stage). |
| `max_output_tokens` | Omitted by default. Optional integer or per-role map. |
| `context_window` | Omitted by default. The context window of the configured models, in tokens, 1,000 to 100,000,000. Requests are then kept small enough to leave room for the answer: the role's `max_output_tokens`, or a quarter of the window without one. Sizes are estimated at 2 bytes a token, on the safe side. RockFlow never guesses a window from a model's name or from a failure. A [named model](#named-models) states its own. |
| `api_types` | Omitted by default. The API types the runner accepts for a [named model](#named-models). |
| `png_attachments` | `false`. Set to `true` only for a runner that reads a [PNG screenshot](#png-screenshot). |
| `png_max_bytes` | 5,242,880, RockFlow's own limit. State less when the provider takes less: a larger screenshot is refused when it is attached, with this limit named. |
| `max_sent_bytes` | Omitted by default, and then unknown: RockFlow assumes no provider limit. The largest request the provider takes, in bytes, as the runner sends it. RockFlow counts the request, the context written as text inside it, and a screenshot as base64, which is a third larger than the file. A screenshot that can never fit is refused when it is attached; source is left out in time to keep room for one; and a request that would still be larger is not sent, with its size and the limit named. |
| `limit_group` | Omitted by default. Connections that name the same group share the provider's stated waits and remaining quota, whatever model they send. Use it when two connections use one account. Without it, requests share these when they use the same runner, configuration file, environment provider and model identifier, whatever the model is called in Settings. RockFlow does not guess that two different connections share an account. |
| `max_context_bytes` | 340,000 bytes in the serialized main file, more for a stated context window that has room |
| `max_request_bytes` | 44,000 more than that, for the main file and the request JSON together |
| `max_response_bytes` | 1,000,000 bytes in the response envelope |

These are portable defaults. Compare measured UTF-8 file sizes with the
host's per-file, total-file, and prompt limits, including any host-side
envelope overhead. Configure the stricter limits. The existing RockFlow
context and reply bounds still apply.

A response is classified as a rate limit when it carries status `429`, a
rate-limit error code, or error text naming rate limiting, including an SDK
exception name ending in `RateLimitError`. The adapter reports a sanitized
rate-limit failure so the operator can retry when allowed.

For a deadline, runner exit or provider failure, Studio and the troubleshooting
bundle in Details show the failing role and elapsed time. A RockFlow deadline
includes its configured duration. A runner exit includes the process exit
code. A provider failure can also include a reported HTTP status or a
recognized provider error. When the runner exits without usable evidence of a
cause, consult the approved runner's local logs.

### Deadlines per stage

`role_timeouts` gives a role its own deadline; every other role keeps `timeout`:

```json
{"timeout": 240, "role_timeouts": {"analysis": 300, "plan": 240, "implement": 600, "review": 300}}
```

The roles are `intake`, `analysis`, `plan`, `implement`, `review` and `weekly`.
The Codex bridge accepts the same option. A [named model](#named-models)'s own
timeout override still applies to every role of its task, ahead of both.
Changing `timeout` or `role_timeouts` of either built-in adapter keeps stopped
runs and conversations continuable, so a deadline can be raised and the same
run continued. Keep any deadline of the runner or its provider client above
the stage's, or its own stop is reported instead.

### Response contract

The runner writes one JSON object to the response file. Rename any field with
`response_fields`.

| Field | Meaning |
| --- | --- |
| `success`, `complete` | Both must be `true` for the reply to be used. |
| `text` | The model's reply: one JSON object, optionally in a single JSON fence. |
| `finish_reason` | Optional. Compared without case, spaces, `-` and `_`, and without a name before a dot, as in `FinishReason.STOP`. `length`, `max_tokens`, `max_output_tokens` and `model_length` mean the output limit was reached. `stop`, `end_turn` and `stop_sequence` mean a normal finish. `tool_use` and `tool_calls` are also recognized. `refusal`, `refused` and `declined` mean that the model would not answer; `content_filter`, `content_filtered`, `guardrail_intervened`, `safety`, `image_safety`, `prohibited_content`, `blocklist`, `recitation` and `spii` that a filter ended the reply. Neither is used or sent again. `error`, `failed`, `incomplete`, `cancelled`, `canceled` and `aborted` mean that the reply did not end by itself, so it is not used. |
| `usage` | Optional token counts: an object, or a JSON string holding one. Read as input tokens: `input_tokens`, `prompt_tokens`, `inputTokens`, `promptTokens`, `promptTokenCount`. Read as output tokens: `output_tokens`, `completion_tokens`, `outputTokens`, `completionTokens`, `candidatesTokenCount`. Read as total tokens: `total_tokens`, `totalTokens`, `totalTokenCount`. Values are whole numbers, digit strings or whole floats. |
| `error`, `status_code`, `retry_after` | Optional failure details, used for rate limits, quota and context-window errors. Leave `error` empty for a reply that is whole: any other value means the call failed, also beside `success: true` and text. A status alone beside `success: true` does not. A runner that puts words such as "none" there for a whole reply has to stop doing so. |
| `provider_model` | Optional. The model name the provider reports, shown by Model Test. |

**A stream that ends in an error** has no reply, however much text arrived
before it and even when that text is valid JSON. RockFlow uses none of it. The
runner has to pass the error on: RockFlow cannot see a cut that is reported as
`success` and `complete` without one.

**A reply the model declined or a filter ended** is not used either, whatever
text stands beside it. The same request is not sent again, also when a temporary
status such as 503 is reported with it. A cancelled reply (`cancelled`,
`canceled`, `aborted`) may have been stopped by a person, so a status alone does
not repeat it either: only a temporary cause the provider names, such as
`overloaded_error`, does. Pass the provider's finish reason on as
it is: one RockFlow does not know is shown by name and stops nothing.

**A runner that fails** should still write this object before it exits: `success`
`false`, `complete` `false`, `error` with the provider's own error code (such as
`rate_limit_exceeded` or `context_length_exceeded`), `status_code`, and `usage`
and `finish_reason` when the provider gave them. Without that, all RockFlow can
know is the exit code. A failed call records `response_state` (`readable`,
`missing`, `empty`, `malformed`, `too_large`, `not_regular` or `unreadable`),
`provider_error` (`recognized`, `unrecognized` or `absent`) and the size of the
request. A rate limit found only in the runner's console output is marked
`console_text`, and counts only when the response names no other status or cause.
Exit code 1 alone stays an unknown cause.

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
- **RockFlow's own deadline** (`timeout`) stops the call once. It is not
  retried, whatever `temporary_retries` says: the request, with every page
  inspected so far, would be the same and would meet the same deadline. The run
  stops with `failure_category` `local_deadline` and can be continued.
- **Temporary provider failures** are retried within `temporary_retries`
  (default 1, at most 2). Only the failed call is sent again; finished planning,
  edits, checks and reviews are kept.
  - A response with `success` not `true` and a `status_code` of 408, 500, 502,
    503, 504 or 529 (overloaded) is read as the provider being temporarily unavailable. It is retried
    after a 2 second wait, then a 5 second wait.
  - A request the provider refuses as too large (status `413` or the code
    `request_too_large`) ends with `request_size`. It is never sent again as it is.
  - Nothing else is retried automatically: other statuses (including 400, 401,
    403 and 501), a cause RockFlow knows by its code (`invalid_api_key`,
    `permission_denied`, `insufficient_quota`, `context_length_exceeded` and
    the like; an unknown code beside a temporary status is retried), a non-zero exit without such a status, a runner ended
    by a signal, a rate limit or exhausted quota (these stop and wait for you,
    as before), and an invalid reply (corrected with a changed request).
  - Each temporary failure, whether it was retried, and the final cause are
    listed in the troubleshooting bundle as typed facts only: role, call
    number, state, HTTP status, seconds waited.

`example/smoke-project.json` supplies the actual CLI project format. The
smoke project registers its own examples (`test_double_examples.py` and
`double_examples.json`, written by `scripts/smoke.py`), because its request states
no complete example. The smoke scripts populate its `model_options` and write the runnable project
JSON into the disposable directory. To see the fully resolved offline
example, run the offline smoke and open `project.json` there.

## Named models

The dashboard's model list (Settings, Models) names models the operator can
choose in the composer, or that Automatic uses for questions and for changes.
Each entry has a display name, a model identifier, an API type and two optional
overrides. The engine passes the entry to the adapter's `for_model()`; the
subprocess adapter turns it into these request fields, for **every role of the
task**: `intake`, `analysis`, `plan`, `implement`, `review` and `weekly`. Review
stays a separate, fresh call with the actual diff and check results.

| Request field | When a named model is selected |
| --- | --- |
| `model_label` | The entry's model identifier (stored as `deployment` in `models.json`), unchanged. |
| `api_type` | The entry's API type, such as `messages`, `responses` or `chatcompletions`. Sent only for a named model. |
| `max_output_tokens` | The entry's output capacity override, for every role. Without one, the adapter's configured `max_output_tokens` applies as before, or the field is omitted. |
| `context_window` | Not sent. The entry's context window, used as described [above](#configure-the-portable-adapter). Without one it is unknown for this model: the configured window belongs to the configured models. |
| `prompt`, `main_file` | As for any call. `main_file` holds `{"role": ..., "context": ...}`; the role tells the runner which call this is. |

The entry's timeout override replaces the adapter's `timeout` and `role_timeouts` for that task's
runner processes. Precedence, for a task that uses a named model: the entry's
override, then the adapter's configured value, then the runner's own default.
A task that uses the project's own models (Automatic without configured
defaults, or the CLI) never sees a per-model value. The run records the
selection it used, overrides included, in `model_selection`, and keeps it when
it is answered or continued, even if the entry is edited or removed later.

A model identifier is whatever the runner expects: a provider's model name, an
endpoint name, a deployment name or another identifier. RockFlow never assumes
it is a deployment UUID. A private runner may map a configured identifier to the
name the provider accepts, and it must reject an identifier it is not configured
or authorized to use, with `success: false` and an error. The runner keeps
authentication: no credential, token or endpoint secret belongs in a model
entry, the request or the adapter options.

### Declaring what the runner supports

Settings offers only the API types the project's model connection declares. Add
them to the adapter options; for this adapter, declaring them changes no
execution policy, so existing conversations stay continuable:

```json
{"interpreter": "/approved/python", "runner": "/approved/runner.py",
 "config_path": "/approved/runner-config.json",
 "models": {"plan": "birch-std-r4", "implement": "birch-std-r4", "review": "birch-xl-r4", "weekly": "birch-std-r4"},
 "api_types": ["messages", "responses"]}
```

The adapter accepts an output capacity override from 1 to 2,000,000 and a
timeout from 1 to 900 seconds. These are its own validation ranges, not a
provider's limits, and Settings does not guess a model's capacity from its name.
Leave the override empty to let the runner resolve the model's actual output
capacity. A task whose model names an undeclared API type, or an override the
adapter does not accept, stops before anything is recorded.

### Model Test

Settings, Models, **Test** sends one small call through the selected project's
adapter: an `intake` call with the entry's identifier, API type and overrides,
and a short prompt asking for `{"reply": "<random value>"}`. It passes only when
the reply is that exact JSON and the adapter reports that it sent the entry's
identifier and API type. No task, run record, conversation or repository is
created or touched. The result, without any reply text, is kept in the dashboard
home's `model-tests.json`, and it stops counting once the entry or the project's
adapter options change. Errors show the adapter's own sanitized message, never
the runner's output or environment.

The dashboard also says what the test showed, and what it did not:

| Shown as | Verified by |
| --- | --- |
| text | Any text came back from the model that was named. |
| JSON answers | The reply was the requested JSON. This is all RockFlow needs: it does not use or test a provider's own schema-bound output. |
| images | Only for a connection with `png_attachments`: a second small `analysis` call sends a generated picture of three coloured bands, and the model has to name them in order. Otherwise "not set up for this connection", and nothing is sent. |
| Provider limits | "reported" when the reply carried `limits`, else "unknown". |

Anything a test did not reach is listed as not tested, also when the provider was
busy or a limit was met.

### Response contract for named models

The [response contract](#response-contract) is unchanged. Report
`finish_reason` and token `usage` in the shapes listed there, so output limits
and usage are diagnosed rather than guessed. A runner may also report the model
the provider says answered as `provider_model` (rename it with
`response_fields`); it is kept only as a plain name of at most 120 characters,
otherwise only its type. Fields RockFlow does not read are reported by name
only, never by value. A fictional successful reply:

```json
{"success": true, "complete": true, "text": "{\"reply\": \"5f1e2d3c\"}",
 "finish_reason": "stop", "usage": {"input_tokens": 41, "output_tokens": 9},
 "provider_model": "birch-std-r4-2026-11"}
```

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
Before any check runs on the candidate, the live smoke test prints its diff and
waits for you to type the exact approval it shows (`Run reviewed tests RUN_ID TREE`).
Anything else, or no input, ends it without running the candidate. The offline
smoke test approves only its own scripted change, byte for byte.
Success requires the baseline behavioral assertion failure, that approval, recorded plan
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

## PNG screenshot

A connection takes a screenshot only when its adapter options say so, with the
exact boolean `true`:

```json
{"interpreter": "/approved/python", "runner": "/approved/runner.py",
 "config_path": "/approved/runner-config.json",
 "models": {"plan": "birch-std-r4", "implement": "birch-std-r4", "review": "birch-xl-r4", "weekly": "birch-std-r4"},
 "png_attachments": true}
```

Set it only for a runner that reads the attachment and passes it to a model
that accepts images. For this adapter the option changes no execution policy,
so existing conversations stay continuable. Saved Model Test results for the
connection are no longer current, because they are tied to its options: run
Model Test again.

With the option on, the dashboard's composer offers **Attach PNG** for that
project. One PNG of at most 5 MiB and 16,000,000 pixels (no side over 8,000)
can go with a new request, for read-only feedback. The adapter checks the file
again, writes its exact bytes as `attachment-1.png` (its own name, never the
uploaded one) with mode 0600 in the private per-request directory beside
`request.json`, and names it in the request:

```json
"attachments": [
  {"path": "/absolute/per-request/directory/attachment-1.png", "mime_type": "image/png"}
]
```

The runner must refuse a path outside the request's own directory before it
calls the model. Every analysis call of that one request carries the
attachment; the routing, planning, implementation and review roles never do.
A request without a screenshot sends `"attachments": []` exactly as before,
with the option on or off. The directory and the file are removed when the
call returns, fails or times out.

RockFlow never sends a request without its screenshot. With the option off,
more than one attachment, or a file that is not one complete PNG within the
limits, the call is refused before a file or process exists. The adapter's
`last_call` records only the number of attachments. Run records, events, logs
and the troubleshooting bundle hold no image bytes, no file name and no
temporary path: a turn and its run record only
`{"type": "image/png", "retained": false}`. A runner may hand the path it was
given to its model, and the model may repeat it, as evidence or in what it
writes. So for a call that carried a screenshot the adapter replaces every
path through that call's request directory in the reply with
`<temporary-path-removed>` before the reply is used. The runner's working
directory is that directory, so the staged file's own name is replaced as
well, alone or as `./attachment-1.png`; a longer name or path that merely
contains it, such as `docs/attachment-1.png`, is left alone. A citation of it
is then refused like any path that was not inspected, and neither the refusal
nor a saved answer names the directory or the file. Replies to calls without a
screenshot are returned exactly as before.

In the dashboard a staged screenshot belongs to the project and conversation
it was attached in: leaving either removes it, and so does New chat from a
draft that was never sent. Remove, sending, and leaving
each delete the uploaded file and its name from the dashboard server's upload
store, which would otherwise keep them until the browser session ends. If the
connection's `png_attachments` is turned off while a screenshot is staged, the
message box stays blocked until the operator removes the screenshot; the text
is never sent without it.

RockFlow checks the PNG's structure, chunk names, checksums and declared
dimensions, and refuses an animated PNG. It does not decode the pixels or
inflate any chunk, so a runner that decodes the image should bound what it
inflates: the picture by the declared dimensions, and compressed text or
colour-profile chunks by a limit of its own. Text and metadata chunks of the
file reach the runner as they are. RockFlow cannot tell whether a runner used
the attachment, so set `png_attachments` only for one that does.

A process that is killed, or ends on a hang-up or an unhandled termination
signal, while a call is in flight leaves that call's private directory behind
with the request files, including the attachment. The directory is readable
only by its owner. Remove stale `rockflow-runner-*` directories from the
temporary directory after such a stop.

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
5. With `png_attachments` on and a runner that reads attachments, attach a
   fresh synthetic PNG that shows a few lines of code found nowhere in the
   repository or the message, and ask what the screenshot shows. Confirm the
   answer quotes that code, offers no Implement action, and that the run
   record, its events and the troubleshooting bundle hold no image bytes, file
   name or temporary path. The automated tests prove only that the exact bytes
   and descriptor reach a scripted runner, not that a model can see them.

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
