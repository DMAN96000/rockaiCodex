# Integrating RockFlow into a host project

For the source-change regression pilot, follow the [detached dashboard port guide](STUDIO_PILOT.md).

The supplied engine and sample are generic Python. Keep the host project's
existing request entry points, model SDK, authentication, model selection,
project configuration, job infrastructure, and version-control conventions.
Use the approved way to bring this package into the host environment.
Repository conventions discovered there should guide the integration.

| Boundary | Portable implementation | Host responsibility |
| --- | --- | --- |
| Model and auth | `rockflow.model.Model`, JSON contracts, stateless workflow roles, bounded source discovery | Adapt the existing approved SDK, authenticate and select a model through existing code, set call timeouts, and map service errors |
| Repo and Git | `rockflow.git.GitRepo`, `Explorer`, scoped text edits, local task worktrees, tree export, and ref CAS | Supply the intended existing local clone and base ref; reuse the host's Git identity, fetch, branch policy, and authorized publishing/PR code |
| Commands | `rockflow.core.Check`, `CommandRunner`, `Result`, and a local trusted-code runner | Provide executable checks and isolation, choose dependencies and credentials, and establish precise markers for weekly reproductions |
| Configuration and records | `Settings.parse`, `run.json`, `events.jsonl`, and the last candidate diff | Map existing project config and access-controlled log storage; set code scope, retention, and run identity |
| Scheduling and input | `Engine.change`, `Engine.weekly`, `Engine.resume`, and `Engine.retry` | Connect those methods to existing request, clarification, and scheduler entry points |

`Engine.analyze(request)` produces a read-only source assessment and a
durable run ID. After human review, `Engine.change(request, from_analysis=id)`
passes that result into the same implementation workflow. An explicit
`source_settings` selects a different project's stored analysis. The
caller owns project selection and authorization for both project scopes.
Treat earlier findings as context with a pinned source revision and
revalidate them against the current target, including when the two projects
differ. Run records can contain source-derived findings and should use the
host's existing access control and retention settings.

Analysis inspects tracked text and optional exact local files. SQLite inspection provides
schema and bounded samples of ordinary tables. Source inspection does not establish
historical data conclusions. The host needs an approved data interface,
reproducible query execution and provenance, and visualization/preview
integration to support those workflows. Review questions may require
more than the currently available source evidence.

## Conversation entry point

`Conversation(session_directory).send(message, config_path)` returns the
selected engine and the current result. A host project picker supplies the
trusted config path. Later turns can omit it. A new OS process can reopen
the same directory and call `send(None)` to display the latest result without
inference. Use one private directory per conversation and operator. The
session stores messages, config paths and pointers to project run records.
Keep the session and project run stores together for recovery and retention.

Route the `intake` role through the approved SDK. It receives the operator's
message, selected project name/path, clarification answers, and available
recommendation text for the same project. Cross-project intake receives just
the number of available recommendations from the assessment. A follow-up supplies the full source
assessment to the target planner, implementer and reviewer. Bind project
selection and cross-project read access to the signed-in operator in the host.
The intake contract accepts an analysis, change, numbered follow-up, or one
product question. Paths and executable commands still come from host controls.
For an analysis that advances to another source revision, the operator reviews
the refreshed result before implementation. Workflows that require arbitrary database queries or
generate previews still need their own approved data and execution interfaces.

**Follow-up analyses.** When an analysis follows an earlier one in the same conversation and
project, `rockflow/continuity.py` gives it a bounded copy of that answer. What an adapter and a
host see:

- The analysis `context` gains one key, `follow_up`, on a follow-up only. It holds one or two
  earlier analyses (`run_id`, `source_commit`, the request, numbered `findings` with claim,
  qualification, evidence and the cited files that `changed`, `options`, `tradeoffs`,
  `open_questions`, `verification`, recorded guidance), an optional `focus` and the
  `current_commit`. A finding that cites a read-only input outside the commit lists it under
  `local`. The whole is at most 12,000 bytes, or a quarter of `context_bytes` if that is
  smaller. An item is carried whole or listed under `omitted`, and an item the operator names
  when the model asks which omitted one is needed is carried ahead of the rest when the run
  resumes. A first analysis is unchanged. If the budget cannot hold even the outline of an
  earlier analysis, the conversation answers the request on its own, as before this step.
  An earlier analysis that came with a PNG screenshot is carried the same way, without the
  image: its entry adds a fixed `screenshot` sentence saying one was attached, was not kept and
  can be attached again to a new request, and its `basis` says it rested on a screenshot.
- The analysis `system` of a follow-up includes the engine's provenance
  instructions before any guidance text. For contract replies, a short
  instruction after guidance asks for a direct answer to the new question
  and only the findings and decisions it needs. Earlier model output never
  enters `system`. The response schema and call sequence are unchanged.
- The conversation resolves the reference after routing and only for an analysis. A numbered
  item that is missing, present in both recent analyses, or one of more than 12, becomes a
  `route_question` turn. A phrase names an analysis only where it is attached to the item
  ("the review's option 1", "option 1 of the latest answer"). The turn keeps
  `pending_decision` and `reference`, so routing is not repeated, whatever stops meanwhile,
  and no analysis call is made until the operator answers. Such an answer is recorded with
  `"about": "reference"` and is not saved as a project decision or note. After three unclear
  answers no fourth question is asked: both analyses are carried and neither is preferred.
- A host can call `Engine.analyze(request, follow_up={"anchor": RUN_ID, "focus": {"run":
  RUN_ID, "items": [{"kind": "finding", "number": 3}]}})`. Only a completed analysis of the
  same project is accepted, and a refused reference leaves no run behind.
- The run record gains `follow_up`: `anchor`, `latest`, `focus`, `sources` (run, commit,
  `changed_files`, and `local_files` for cited inputs outside the commit), `source_changed`,
  `context_bytes`, `omitted`, `reread` and, when a required file could not be delivered,
  `unreadable`. `talk` and `talk show` print what was continued and, when the source changed,
  which cited files changed and whether they were read again. A cited input outside the
  commit is never reported as unchanged.
- When the focus is a finding whose cited files changed, or that cites an input outside the
  commit, a final answer is rejected until those files have been read in the new run. A file
  the engine itself refuses to deliver (over the read limit, or not text) satisfies the rule
  once the read was asked for, and is recorded under `unreadable`. Resume and retry rebuild
  the same context from the records. A refresh keeps the reference and works out the changed
  files again.

**The analysis contract (`rockflow.analysis.v2`).** A new analysis is answered under a contract
version that is recorded as `analysis_contract_version` before the first model call and kept for
corrections, resume and retry (a retry of a record whose version this RockFlow does not know is
refused). The analysis role then uses `rockflow/items.py` `PROMPT` instead of the older role text,
and the reply must be exactly: `contract_version`, `summary`, `findings` (each `claim`, `basis` of
`observed`, `inferred` or `assumed`, `evidence` paths inspected in this run, `qualification`; at most
20), `items` (at least one, the recommended first, at most 9; each `title`, `description`, `intent`
of `discuss_or_clarify`, `collect_evidence`, `prepare_evaluation` or `implement_change`, `support`
as 1-based finding numbers, `tradeoffs`, `blockers` of `{type, explanation}` with type
`missing_evidence`, `product_decision`, `external_action`, `production_action` or `other`; an
`implement_change` item also has `targets` of `{path, operation: modify|create, change, locator?}`
and `verification` of `{expectation, required: bool, condition?}`), `open_questions` (each `text`
and `kind` of `question`, `experiment` or `evidence`; at most 12) and an optional report-wide
`verification`. Unknown, missing, mistyped or out-of-range fields, booleans used as numbers,
duplicate or dangling finding references and unknown enum values are refused with the field named,
through the existing bounded correction. A finding's `claim` and `qualification` are each at most
2000 characters and its `evidence` lists 1 to 12 paths of at most 400; `PROMPT` states these limits
from the validator's own constants. A text field that breaks its rule is refused with its path and
what is wrong, never its text: empty, blank, the length and how far it is over the limit, the JSON
type it has instead, a NUL character or invalid UTF-8. A reply that never meets the contract records
`contract_validation: {status: "failed", error}`, publishes nothing and is never read as an older
reply.

A report whose only problems are finding `qualification` values that break the text rule gets one
field repair in place of the whole-reply correction it would otherwise get. "Only" is established by
the validator itself: the reply must pass with each of those fields provisionally satisfied. The
repair is one `analysis` call whose system prompt is `items.REPAIR_PROMPT` and whose context holds
only `field_repair`: each named field with its limit and diagnostic, and the findings they belong to
(a current value is sent back only when it is text that is merely too long). The reply must be
exactly `{"replacements": {"findings[N].qualification": "..."}}` with one entry per named field. The
replacements are merged into the reply as returned, every other field unchanged, and the merged report
goes through every check a report gets before it is published. The repair is made only where that
correction would be, within the same `invalid_responses`, per-role and per-run call budgets, and a
temporary failure of it is retried like any call. `field_repair` in `run.json` records the fields
(paths, limits, problem codes, lengths) and the outcome.

The same call shortens a report's other prose that is merely too long: its summary and report-wide
check, an item's title, description and tradeoffs, an open question. For text that is too long it gives the
current length and a target of 80% of the limit. When the text comes back changed but still too long, it is asked
once more with a target of 60%. That is one call beyond `invalid_responses`, within the per-role and per-run call
budgets. After that, or when a repair is unusable, has no call left or gets no answer (a temporary failure, a rate limit
or an unavailable model), the whole text as the model first
wrote it is published, up to four times the limit (or its shorter wording, when only that fits). The outcome is
`kept_in_full`, `presentation.long_fields` names the fields, and `contract_validation.status` is `over_length`. The limits, and the four times, are RockFlow's own. A change that an earlier
version already made ready from such an answer, or on top of one, is not accepted either: `acceptance_status` says why, and its patch, branch and record stay. What was already accepted is left alone.
A change records that its answer was measured (`prior_analysis.within_limits`). Without that, an answer that is gone, damaged or another project's holds the work too.
Such an answer is there to be read: nothing of it is cut, its changes are `suppressed` (`text_too_long`), and no option, typed message,
button, hand-off to another project, retry or resume starts a change from it. The length is measured on the published text, so an answer that an earlier version
recorded as eligible is held too. The answer says so and what comes next: `refresh` asks again for one within the limits.
No claim, citation, target, blocker, required result or
support is ever repaired or kept this way, and every other check stays the same. A field that is empty or not text,
or that is longer still, stops the analysis with the precise diagnostic when its repair fails: nothing is
published and no option can be selected. The files read are kept, so Continue asks for the answer again and starts
from them.

RockFlow, not the model, decides what each item permits. A proposed change is `eligible` only when
it names at least one target, has at least one required verification, declares no blocker, and rests
on at least one linked finding recorded as observed or inferred (a claim labelled as an assumption
is an assumption whatever its basis) whose citations were read in the run; a finding the item does
not link never counts. Every target must be a plain repository path inside the read and write
scopes, not a hidden check file, a local input or a path the project's checks protect; a `modify`
target must be a regular file at the analysed commit that was read during the analysis, and a
`create` target must not exist or collide with an existing path. A change that fails any rule is
`suppressed` with recorded `reason_codes`, and its effective action is `collect_evidence` when a
blocker says evidence is missing, otherwise `discuss_or_clarify`. Other items are ordinary
discussion (`valid`). The run records the snapshot as `published`: stable finding, item and open
question identities, the display map from number to item identity, each item's proposed intent,
effective action, validation status and reasons, the project identity, conversation and turn, the
source commit, the presentation policy (recommended item, and whether the request held
implementation for this turn) and a digest over all of it. `analysis` and `next_actions` are
generated from that snapshot for older readers. A record that carries a contract version but whose
snapshot, digest, display map or generated fields do not agree is refused as damaged
(`integrity`), never read as an older record. `rockflow.items.checked(record)` is that one check;
the engine and the dashboard both read a contract record through it. The generated fields stay in
`run.json` for now, so the answer is stored twice: follow-ups, routing and the implementation context
still read `analysis`, and moving every such reader onto the snapshot is deferred. Nothing decides
from the generated fields what an item permits.

**Selecting an option and handing it off.** An option of a published answer is selected by a
binding (`rockflow/items.py` `binding`): `project_identity`, `conversation`, `turn`, `run`, `item_id`,
`digest`, `display_number` and `origin` (`typed`, `button`, `routed` when intake chose the number from
the operator's words, or `api`). "Implement option N" is resolved once through the published display
map and saved in the turn record before the intake call (event `selection_bound`); a routed choice is
bound after intake and before planning. `Conversation.send` and `Workspace.send` accept a button's
binding as `selection`; it is refused before any turn is recorded unless it names the latest answer in
the conversation, and a message that names another number conflicts with it. Intake must still agree:
another action, another option number or another destination project stops the turn.

Every item-based hand-off passes one gate in `Engine.change` (the conversation, `recommendation=` or
`selection=` from a host, retry, resume and a refresh all reach it or the copy it saves): the source
record must be an intact contract record, the binding must match its run, digest, project,
conversation turn, item identity and display number, and the source must not have moved since the
analysis (whatever `require_current` says). In its own project only an item recorded as an eligible
`implement_change` starts a candidate; a discussion, evidence request, evaluation or held-back change
stops with the recorded reason, and no wording is read again. The candidate's
`trigger.prior_analysis.selected_item` saves the contract version, run, digest, display number, a copy
of the item (targets and verification included) with `item_digest`, its linked findings with basis
and qualification, the source commit and the binding; `selected_recommendation` is the item's text.
Every plan and replan must stay within the item's target paths: a plan naming another file is
rejected, and the model may instead ask, but an answer cannot widen the selection. Each attempt
records `target_changes` (which targets the diff changed) for the review. Resume and retry check the
saved copy against its digest and never read the latest answer.

An item selected while another project is selected is evidence only: the candidate carries
`transferred_evidence` (the item's linked findings, their digest, `write_permission: "not_transferred"`)
and no item text, targets or `selected_item`, and is planned under its own project's scope. It needs
an intact, current binding, an item without blockers and at least one linked observed or inferred
finding. An answer recorded before the contract cannot be implemented by option: the hand-off stops
(`refresh_required`) and asks for `refresh`, a read-only reassessment whose new answer must be selected
from again. A candidate recorded before selections existed resumes and retries as it was recorded.

**Reviewing the selected item.** For a candidate that implements a selected item, the review
context adds `selected_option`: the item's identity, display number, title, description and targets,
its required and optional verification, the engine's `target_changes` record, and `unselected`,
every other proposed change of the same answer (saved with the selection under `unselected_digest`,
so a resume checks it too). The review must then return `selection`: the `item_id`,
`implements_selected`, one `{expectation, met, evidence}` row per required verification and one
`{item_id, absent, evidence}` row per unselected option, in order. A review without it, or one that
misidentifies an item or skips a row, is invalid and asked again through the usual correction. A
`pass` becomes `block`, with findings naming the gap, when the review says the selected option is not
what was implemented, a required verification is not met, an unselected option's behavior is
present, or the engine recorded a target the candidate did not change. A candidate for a selected
item therefore never reaches `ready` without a review that compared the actual diff, checks and
behavior with that item and found the alternatives absent. The comparison is still the reviewer's
judgment; the engine enforces that it was made, that it agrees with the recorded targets, and that
any gap it reports blocks.

For a revision of a selected option, `review_ranges.latest_request` names `diff`, the edit
from the prior candidate. The reviewer checks this edit against the latest request.
`review_ranges.combined_change` names `selected_option.whole_diff`, the full change from
the effective base. The reviewer checks that it preserves the selected behavior and
satisfies the original target boundaries, continuing constraints and explicit revisions.
A conflicting request or an unexplained edit in either range blocks the candidate.

**Held turns.** A request that holds implementation for its turn ("Analysis only.", "Do not
implement yet.", "No implementation yet.", `rockflow.items.HELD`) is routed as an analysis without
the intake call. Its answer may describe changes and is published with
`presentation.implementation_held: true`; nothing starts until a later message or button selects an
option explicitly.

**What an option leads to (records made before the contract).** When an analysis without a
contract version completes, `rockflow/actions.py` reads each
option and open question and the run records the result as `next_actions`: `options` and
`open_questions`, each a list of `discuss_or_clarify`, `collect_evidence`,
`prepare_evaluation` or `implement_change` (never the last for an open question). The reading
is deliberately conservative: only wording that plainly asks for a repository change is
`implement_change`, and anything unclear is a discussion. A detailed option that this reading
leaves a discussion only because its instruction is not the first word, or because a hedge such as
"could" appears in it, is also read as a concrete patch: it names a file or function, a sentence
orders an edit whose object is named code, it names a test file or says what its tests check, and
every other sentence is a plain scope statement ("This does not change ...", "... are unchanged") or
is free of the reading's evidence, evaluation and discussion words and of words of waiting, deciding,
vagueness or acting outside the repository. "Could" and "would" are allowed outside the edit order,
and words of later work only in a sentence labelled as a tradeoff or qualification. A label grants
nothing, and nothing the first-word reading offered is refused. The reading's own rules, including its
rule that a sentence starting "Why", "Should" or "Do" asks, see each sentence of a patch with only code
masked, so a title such as "Row-level 'Why grouped' line." is a title. An alternative that is an option's
tradeoff ("Tradeoff for 2: ...") is not recorded as an option: before the analysis is recorded it is moved
beside the option it names or follows (into that option's place in `tradeoffs`, or onto the option's text
where the list has no such place), and the run records `attached_tradeoffs`. The dashboard renders its buttons
from the recorded kinds, so a later change to the reading does not alter what a past answer
offered. A record without `next_actions` is read from its wording each time and is never
rewritten. No prompt and no reply field changed.

A guided analysis (one that carries specialist guidance) is also asked, by an engine-owned
instruction after the guidance text, for its evidence structure: a `basis` on every finding
(`observed`, `inferred` or `assumed`) and a top-level `support`, one list per option in option
order holding the 1-based numbers of the findings that option rests on. The run records
`evidence_structure: "requested"` and the analysis validator then requires both fields; an
unguided reply may include them and they are checked when present. When an analysis has that
structure, support is read from it alone: an option may seed a change only when its support
names a finding recorded as observed or inferred whose claim is not labelled as an assumption.
A run recorded without `evidence_structure` (including its retry) is never asked for it, and
the rules below apply to it unchanged.

Without that structure, a follow-up that implements a recommendation is refused, before any candidate exists, when
the assessment has no finding or when every finding's claim starts with the label "Assumed"
or "Assumption" (followed by a colon, a dash or a closing bracket; markup and a list number
may come first). When some findings carry that label and others do not, the chosen option is
refused if the findings it cites by number are all assumptions, or if it is worded as resting
on an assumption and cites no finding. The reply has no field linking an option to its
findings, so an option that states no basis is accepted as before, and in an assessment that
labels no assumption every option is accepted as before. The turn ends as `handoff_stopped`
with `failure_category: "unsupported"`, and the assessment, with the candidate it assessed,
stays available to the next message.

`Engine.change(request, from_analysis=id)` applies the first rule on every route: an
assessment whose findings are all labelled as assumptions raises `Stop` with category
`unsupported`. The conversation does not attach such an assessment to a change the operator
describes directly, so that change starts with no `prior_analysis`.

**Specialist guidance.** `rockflow/guidance.py` holds short instruction texts for analyses.
It has three: `methodology-review` (revision 3), `rethink-a-workflow` and `rethink-a-report` (both revision 1). What an adapter and a host see:

- While the registry holds a text, the intake role's `system` ends with one line per text:
  what it is for, when it applies, a request that fits and one that does not. On an analysis
  reply the model may add `"guidance": ["name"]`, or `"guidance": []` to choose none. Only
  registry names are kept: one primary, and a second only as a complementary check that the
  registry declares. The key is ignored on any other reply, and the routing checks run
  unchanged. That suffix is about 1.8 KB.
- An explicit analysis-only message, and `Engine.analyze` called without a selection, now
  make **one extra `intake`-role call** inside the analysis run. The action is fixed before
  it. Its `system` says so and asks only for the list, and its `context` has the routing keys
  with `message` set to the request and `action` set to `analysis`. The engine reads the list
  and nothing else from the reply. It is a single call: a reply that cannot be used, or a
  temporary failure, is not tried again, and the call is skipped when the run has fewer than
  three model calls left, so it never takes a call the analysis needs. A failed, refused or
  malformed reply does not fail the analysis: the keyword decides and the record says the
  call failed. A provider rate limit is different, because the analysis could not run
  either: the run stops as for any rate-limited call with the selection still pending, and
  the retry asks again. A retry also asks again when the earlier run chose nothing only
  because its selector call failed.
- Order of precedence for a new analysis: a trusted host's choice, the operator's own wording
  (which can also choose none, including by declining the text: "no methodology review,
  please"), the names a routing or selector reply chose (an empty list is a choice of none),
  and only when that reply named nothing at all, a narrow keyword: the word stem "methodolog", or "rethink",
  "reimagine" or "reinvent" shortly before a workflow, process, report or dashboard.
- A host can call `Engine.analyze(request, guidance=["methodology-review"])`, or pass
  `guidance="none"` for ordinary analysis whatever the request says. A value that names
  nothing registered is handled as if none was given, and `guidance=None` lets the engine
  choose.
- For a guided analysis the text is appended to the analysis role's `system` on every call
  of that run. `methodology-review` revision 3 adds about 4.0 KB (revision 1 added 3.6 KB) and the two others 3.6 to 3.9 KB;
  revision 3 only maps its report sections onto the analysis contract's fields. Under the
  contract the analysis role text is about 3.1 KB instead of 1.4 KB, so an unguided analysis's
  instructions are about 5.1 KB and a guided one's at most about 9.1 KB. The limits are 4,000 bytes per text and
  6,000 bytes for everything one request selects. Pass `system` through unchanged and compare
  that size with any host prompt limit. `context` gains no key.
- The run record keeps `guidance` (the names, as before) and adds `guidance_selection`:
  `source` (`automatic`, `keyword`, `explicit_user` or `trusted_host`; `unrecorded` for a run
  recorded before this), each text's `id`, `revision`, `role` and `sha256`, then
  `suffix_bytes` and `suffix_sha256`. The extra call is described under `selector`:
  `outcome`, `calls`, `elapsed_seconds` and `token_usage` when the adapter reports usage.
  The exact suffix is saved as `guidance.json` beside `run.json`, written atomically and
  before the record that names it. The selection, or `{"source": "pending"}` while it is still
  to be made, is in the record from its first save. `talk` and `talk show` print the name,
  revision and source.
- Resume uses the saved suffix after checking its digest. Retry copies it to the new run and
  records `reused_from`. Neither takes newer words from the registry: if the saved text is
  missing or altered, the run stops and says so. A run that Step 1 recorded has no saved
  text. It resumes and retries with the revision-1 text, which the registry keeps for that
  purpose, and the record then says so. A refresh is a new analysis of new source: it keeps
  what was chosen and what chose it, records `refreshed_from`, and takes each text at the
  revision registered now. An analysis that was recorded with no guidance stays without one:
  a refresh never selects anew.

A guidance text changes how an analysis investigates and reports. It cannot change the reply
format, the citation rule or any permission. Notes are unchanged: findings are still saved as
hypotheses, including those labelled Observed. The text is written for RockFlow and restates
common review practice. Its ideas were informed by these MIT-licensed skill collections for
coding agents: K-Dense-AI/scientific-agent-skills (scientific-critical-thinking,
hypothesis-generation, exploratory-data-analysis, statistical-analysis, statistical-power),
addyosmani/agent-skills (performance-optimization) and wshobson/agents
(backtesting-frameworks). No text was copied from them.

`send(message, config, model=choice)` starts a new task with a model choice:
`{"mode": "manual", "name", "api_type", "deployment"}`, or
`{"mode": "automatic", "questions": entry, "changes": entry}` with an entry of
the same three fields. Automatic answers intake and analyses with the questions
model and changes, follow-ups and revisions with the changes model, as intake
routes them. A manual choice answers every role. The turn records
`model_choice`, and each run records its `model_selection`. Answers, `continue`
and `retry` keep the recorded selection, so a choice sent with an answer is
ignored. Without `model`, the project adapter's own role models apply as before.

## Model adapter

Provide `complete(role, system, context)` on an object with a nonempty `label`.
Pass the instructions in `system` through the provider's instruction channel and
serialize `context` as input data. Return a JSON string or a decoded dictionary.
Use a fresh request context per call and no model-side tools. The engine supplies
the observations from earlier steps within the current role when it calls the role
again. The review call receives the actual candidate diff and executed results.
It can inspect the candidate tree independently of the implementer's rationale.
Use the same approved model for several roles if that is how the host is
configured. The reviewer still receives a separate request, with the staged
diff and check outcomes. Same-model review can share implementation blind spots.
An adapter may expose its last call's transport details as a `last_call`
dictionary. The engine reads its `finish_reason` and `usage` in the shapes the
[runner response contract](SUBPROCESS_RUNNER.md#response-contract) lists. A
reply whose JSON was cut off at a reported output limit gets one shorter
attempt, and an identical invalid reply is never requested again. A reply
whose finish reason says that the model declined, a filter ended it or it
failed is not used and not requested again.
An adapter may raise `TemporaryFailure` for a confirmed safe-to-retry
transport failure. Keep rate limits and authorization failures actionable
for the operator. Ordinary adapter errors stop the model call sequence.
The engine never guesses that an error was temporary: only `TemporaryFailure`
is retried, unless its reported cause is the adapter's own deadline, within `temporary_retries`, and only the failed call is sent
again. An adapter that sets `last_call = {"category": "provider_unavailable",
"status_code": 503}` (any of 408, 500, 502, 503, 504, 529) before raising it gets a
2 second and then a 5 second wait between tries; no reported cause is retried
at once. `"category": "timeout"` means the adapter's own deadline, which it can
name with `"deadline_seconds"`: that call is never retried, because the same
request would meet the same deadline. A private adapter that raises
`TemporaryFailure` for its own deadline without setting this category is still
retried at once, because the engine does not read messages. Deadlines belong to
the adapter: the built-in ones accept an optional `role_timeouts` map
([Deadlines per stage](SUBPROCESS_RUNNER.md#deadlines-per-stage)), and a private
one can offer the same with `rockflow.model.role_timeouts(options, default, low,
high)`, applying the result by the `role` it is called with. The engine treats a
private adapter's options as opaque, so changing one, a deadline included, still
ends the continuation of recorded work: start again with `--new`, or restore the
option to continue. See
[Temporary model failures](#temporary-model-failures).
The subprocess adapter accepts an optional `analysis` model label and
defaults it to the configured `plan` label for existing configurations.

For the CLI, put a trusted adapter module on the Python import path and set
`adapter` to its `module:factory`. The factory takes the `model_options` dict and
returns the object above. The library entry point is equally direct.

```python
from pathlib import Path
from rockflow.core import Settings
from rockflow.engine import Engine

settings = Settings.parse(validated_project_config, Path(config_directory))
engine = Engine(settings, approved_model_adapter, runner=approved_command_runner)
run = engine.change(request_text)
```

The variables are supplied by the host. Authentication stays with the existing
model client. The optional Codex CLI bridge is an example for environments that
already approve and authenticate that CLI. It uses the installed CLI's configured
model and tools policy. Prefer a text-only SDK adapter for production isolation.

To run a selected model, the adapter also provides `for_model(entry)`, where
`entry` has `name`, `api_type` and `deployment`. Return a separate adapter
object that answers every role with that deployment and has its own `label`
of at most 120 characters. Leave the original object unchanged. The engine
binds the returned adapter for one task and restores the project adapter
afterwards. Review remains a separate fresh call, now to the selected model,
with the same diff and check evidence. `SubprocessModel.for_model` sends the
deployment as `model_label` and adds `api_type`. A task with a selected model
stops before anything is recorded when the adapter has no `for_model`.

The entry may also carry `max_output_tokens` and `timeout`, the model's
optional overrides. The engine passes them only to an adapter that declares
them with an optional `capabilities()` method, which returns any of
`{"api_types": [...], "max_output_tokens": [lowest, highest], "timeout":
[lowest, highest]}`. A selection that uses an undeclared override, an override
outside the declared range, or an API type missing from a declared
`api_types` stops before anything is recorded. Without overrides, `for_model`
receives exactly `name`, `api_type` and `deployment`, as before. An adapter
that applies an override uses it for every role of that task, ahead of its own
configured value. `SubprocessModel` declares both ranges and, when its options
list `api_types`, those types. The dashboard's Model Test calls the bound
adapter's `complete("intake", ...)` once with a short prompt and checks the
reply and the adapter's `last_call` (`model_label` and `api_type`); see
[Named models](SUBPROCESS_RUNNER.md#named-models).

Which requests share a provider's stated wait and remaining quota is decided by
the adapter, the options that make its connection and the model identifier. An
adapter that knows better may provide `limit_source(role)` and return the same
text for requests that share them. Anything but text is read as not stated.

An adapter that knows the largest request its provider takes may declare it as
`"max_sent_bytes"` in `capabilities()`. RockFlow then keeps the context, the
instructions and a screenshot as base64 within it. It cannot see what the
adapter adds, so the adapter makes the final check and refuses a larger request
before it is sent, with a `Stop`. `SubprocessModel` does.

An adapter that can pass one PNG screenshot to its model declares
`{"png_attachments": True}` in `capabilities()` (the exact boolean), optionally
`"png_max_bytes"` with the largest one it takes and `"max_sent_bytes"` with the
largest whole request its provider takes, and accepts
an `attachments` keyword: `complete(role, system, context, attachments=())`.
The engine passes it only for the analysis calls of a request that came with a
screenshot, as a tuple holding the image's bytes, already checked as one
complete PNG of at most 5 MiB and 16,000,000 pixels. Every other call is made
with three arguments, as before, so an adapter that does not declare the
capability needs no change. A request with a screenshot is refused before
anything is recorded when the adapter that would answer does not declare it,
and is never sent without the image. The adapter must not keep the bytes, a
file name or a path in `last_call`, on itself or in an error message: RockFlow
records `last_call` and error text as given. Nor may it return a path it
staged the image under in its reply: RockFlow saves a reply's text, and names
a citation it refuses. The subprocess adapter removes its own, absolute and
relative to the directory its runner works in
(`rockflow.attachments.without_path(text, directory_name, staged_names)`); an
adapter that stages the image elsewhere removes its own in the same way.
Conversation and dashboard hosts
pass the image as `attachment=` to `Conversation.send`, `Workspace.send` or
`TaskRunner.start`. The answer is read-only: no change is started from it by
any route, including a message that follows it and is routed as a change
(the turn ends as `handoff_stopped`, category `unsupported`, and the operator
is told to start a new chat). The conversation checks this from the turn's
recorded source, not from its wording, when the message is routed and again
each time a saved turn is dispatched, continued, retried or resumed, before
any engine call. The image is not kept, and a later request never carries
it. A host that holds the upload for the operator binds it to the project and
conversation it was attached in and releases it on remove, send and leave,
including leaving a draft that has no conversation yet; see
[PNG screenshot](SUBPROCESS_RUNNER.md#png-screenshot).

## Repository and checkout

Supply an approved clone with the configured base branch already available.
`GitRepo` is the default local adapter. `Engine(repository=...)` accepts a
compatible factory produced from the repo root and optional run record. Reuse
`GitRepo` for ordinary Git checkouts. If the host has an existing task checkout
or ref service, adapt the GitRepo operations while preserving pinned reads,
candidate-tree checks, throwaway check exports, and conditional task-ref updates.

The source checkout can contain unrelated developer changes. The workflow reads
the chosen committed base, stages only its own planned paths inside the task
worktree, and commits the checked candidate tree. The local adapter disables Git
hooks and commit signing on engine-owned operations. If host policy requires a
signed commit or a specific branch prefix, implement that rule in the host
adapter and verify the final tree still matches the reviewed tree. Use storage
owned by the workflow's account. Apply host retention to records and archived
worktrees according to the project's conventions.

The current editor covers existing UTF-8 text replacements and new text files.
It preserves uniform CRLF, UTF-8 BOMs, and existing modes. Plan any file deletion,
rename, binary changes, or multi-repo edits through an authorized host path.
The local snapshot adapter expects portable regular Git files and an available
local Git object store. Repositories that require symlinks, submodules, or
history-aware checks need a compatible export or check adapter.

## Verification contracts

A trusted check may describe `purpose`, `applies_when` and `failure_report`. These reach
planning, implementation and review. Visible checks also expose their configured argv. Use plain product
behavior, including how existing records should behave. `always: true` makes
a check mandatory. Weekly reproductions can also force checks. Use the same
`exclusive_group` on optional checks that implement competing requirements.
Selecting both gives the planner bounded correction feedback before edits.
Applicability of other optional checks still depends on the planner.

| Visibility | Model evidence |
| --- | --- |
| `visible` | The contract includes configured protected source patterns. The explorer enforces the repository read scope. Check results include bounded output. |
| `contract-only` | The contract describes the behavior. Declared protected paths are excluded from inspection. The command can report approved diagnostic output. |
| `hidden` | Declared protected paths are excluded from inspection. The model receives the contract, exit status, measured counts and evidence status. Raw output and command arguments stay in operator storage. |

Supply all private harness paths through `protected_paths` or keep the harness
outside the target. An external contract-only harness must emit output that the
model is permitted to read, including any tracebacks. Use hidden for sensitive
diagnostics. Legacy configs retain their scope and original run policy hashes
when left as configured. Annotating a config changes the policy for new runs.

Set `baseline: true` to run that check once per run on the pinned original
tree when it is selected. Baseline and candidate use the same command runner.
The model can see which checks failed before editing and must still pass each
selected candidate check. Passing mandatory regressions alone does not
establish a particular new feature. Audit the plan, actual diff and selected
behavioral evidence for coverage.

The local runner starts tests in a temporary export with the project interpreter
specified by registration or by an absolute argv path. It preserves the venv
entry point even when it is a symlink. Without an explicit selection,
`{python}` uses RockFlow's own interpreter. Install dependencies into the
project environment using host procedures. A repository-local editable install
can import from the original checkout. Confirm the module under test loads
from the candidate export. The model runner's interpreter and environment
provider apply to model calls. Tests that need other services or environment
variables require an approved project check wrapper or host command adapter.

## Command runner and reproducible findings

Implement `run(check, cwd) -> Result` and return the real exit code plus captured
output. Use `code=None` with an error for missing tools, timeout, or infrastructure
failure. Commands are configured as exact argv arrays by the host. Launch them
with execution scope limited to the supplied export, attached test dependencies,
and host-provisioned scratch space. For production or untrusted inputs, use the
approved sandbox or CI execution service with read, write, process, and network
boundaries. The local runner provides per-command workspace exports, environment
filtering, and best-effort process cleanup, with filesystem access inherited from
the invoking account. Bless only actual behavioral checks as `behavioral`.
Record a recognizable `unittest` summary when using that test runner. The
engine checks the count separately from the exit status and gives the reviewer
both fields. Configure `protected_paths` for existing tests whose assertions
must remain fixed across planning, correction, and review.

For the Details troubleshooting bundle, a command adapter can supply
`Result(..., test_counts={"passed": 3, "failed": 0, "errored": 0, "skipped": 1})`.
Use observed nonnegative integer counts and omit any category the runner does
not report. Verification continues to use the existing exit status and evidence
fields.
RockFlow also recognizes pytest and unittest summaries. The bundle uses check
IDs based on configuration order so check names and commands stay private.
Review digests cover the UTF-8 system prompt and the compact ASCII JSON
representation of the context passed to `complete()`, preserving key order.
The reviewed tree identifies the Git snapshot used to assemble the input.
The adapter can change what it sends to the provider.

The bundle labels the installed RockFlow package version and records a separate
RockFlow source SHA-256 at run start and on each review call. To verify the
fingerprint, start in the imported `rockflow` package directory. For every
`.py` file, in sorted order of its package-relative POSIX name, hash the file's
bytes with SHA-256. Feed its UTF-8 name, a NUL byte, and its 32-byte binary
digest into a single SHA-256 hash. Its hex digest identifies the source tree
when the engine process imported the troubleshooting module. Only the digest
is exported. Each review retains its dispatching process's fingerprint across
resumes. Older calls without that field display “not retained”.

For weekly routing, bind a check to relevant paths and reserve the exact marker
and exit code for a known application behavior. Make the check's assertions and
setup immutable to the repair by supplying an external harness or configuring
its in-repo `protected_paths`. Keep paths, marker and exit semantics, and access
to test data under host control. Fixes are checked against the same reproduction.
Findings outside these checks stay in the weekly reviewer summary.

Schedule the weekly entry point with the existing job infrastructure, including
the host's model and Git auth, the intended local base ref, and trusted
project-specific configuration. It can run manually first to confirm the wiring.
Configured `corrections` (default 4) permits zero to five corrections after the first
candidate. Failed checks and review findings share them. When they are used up, the first review finding of the round, about a
candidate whose checks passed, still gets one correction, except with 0. A ref/config pair deduplicates recurring invocations. When a run
needs clarification, surface its question, pass the answer through `resume`,
and keep the associated run ID.

Each result also records `result` (`rockflow.check_setup.RESULTS`), `timeout`
and `elapsed_seconds`. A runner that ends a check itself can set
`Result.stopped` to `"timeout"` or `"output"`; one that does not is read as
before, from its error text. `regression_coverage` on the run says what the
checks support about the whole suite: `full`, `partial`, `focused`,
`exit_status` or `none`. It is information and gates nothing.
When a check collected no tests on the original, the run stops
(`no_tests_collected`) if another start directory or file pattern does collect
some. Only a run of the check decides that: the configured pattern is tried
first, then `test*.py` and `*_test.py`, up to 12 starts. If one of them could not
be loaded, or more are left, the run stops too (`original_suite_unresolved`).
Only when every one was tried and collected none does it go on: `first_suite`
names the check, and the statement says that nothing shows the earlier behavior
is kept.
`Engine.validate_checks()` runs the checks on the base branch alone and keeps its
report under `check-runs/` in the project's storage.

## Dashboard API

`rockflow.workspace.Workspace(home)` is the Python API behind the optional
dashboard. It never imports Streamlit, and the engine never imports it. Session
and run records stay authoritative. The home adds `projects.json`,
`models.json`, a conversation index and one session directory per conversation.

| Call | Result |
| --- | --- |
| `projects()`, `project(id)` | Registered configs with repo, base and storage, or the problem with each entry |
| `models()`, `model_options()`, `model_choice(label)` | The model list, the picker labels and default, and the engine choice for a label |
| `create_conversation(project)`, `conversations(project)` | Index entries; each conversation has its own engine session |
| `send(conversation, message, model)` | One `Conversation.send` with the chosen model; blocks until RockFlow stops |
| `send(conversation, focus, model, review=preset)` | One source-only review in a fresh conversation, using the questions model when Automatic |
| `view(conversation)`, `turns(conversation)` | Each task with its turn, run record, earlier retries and one derived status |
| `acceptance(project, run, include_diff=True)`, `accept(project, run, commit, preview_id=...)` | The complete destination-to-candidate diff and the confirmation bound to that preview |
| `previews(project, run)` | HTML files read from a ready candidate's commit, unrendered |
| `candidate_report(project, run)`, `export_candidate(project, run)` | What of a candidate still counts under the current settings, and its exact patch as bytes |
| `notes(project)`, `history(project)` | Read-only notes, including notes kept under earlier settings, and every task newest first |

The explicit review preset keys are `simplify`, `bugs`, `ux` and `fit`.
The conversation records the preset before running the existing analysis role.
Its options publish as discussion or requests for evidence. RockFlow refuses
to use a completed review as a source for a change or a follow-up in another
chat. The review has its own clarification and retry history.

`TaskRunner` runs one `send` at a time on a background thread, so a UI can poll
the records while a task runs. When a project's settings change, its
conversations stay listed and readable. Their tasks report that they started
under earlier settings, and which settings changed, because the engine does not
continue a run under a different policy. A candidate among them can be exported,
or checked again from the beginning by an explicit `revalidate`. Its `exclusive()` holds off a new task
during a settings write and refuses the write while a task runs.

`rockflow.configure` is the settings layer behind the dashboard's Settings
page. It never imports Streamlit.

| Call | Result |
| --- | --- |
| `appearance(home)`, `save_appearance(home, preset, accent, text=None)` | The saved appearance, with `text` only where a text color was picked, or the default with the reason a file could not be used |
| `check_project(ws, form)`, `register_project(ws, form)` | Every problem, or a preview of exactly what registering saves; then the registration, through `onboarding`'s validation and never-replace file creation |
| `check_edit(ws, id, form)`, `save_edit(ws, id, form)` | The changes and their effect on existing conversations; then the edit, with the project's notes carried to its identity first |
| `unregister_summary`, `unregister_project`, `restore_project` | What unregistering keeps; removal from the list only; registering it again with its history |
| `check_model`, `save_model`, `remove_model`, `set_default`, `set_automatic` | The model list, validated against what the registered projects' adapters declare |
| `run_model_test(ws, name, project)` | One connection test through that project's adapter, kept in `model-tests.json` only |

Each write validates the whole new file first, copies the replaced file to
`backups/` in the dashboard home and replaces it atomically, keeping its
permissions. A second dependent write that fails puts the first file back.
Project and model writes go through `TaskRunner.exclusive()`.

Records add three fields, without changing existing ones. Run records and
conversation turn records written now carry `project_identity` (a digest of the
repository and run storage, which project edits keep) and `execution_context`
(one short digest per group of execution settings: repository, storage, base
branch, read and write scope, checks, model connection, limits and weekly
review). `Engine.changed_settings(record)` names the groups that changed, for
explanation only: whether a record can continue is still `matches_policy`, the
existing policy comparison. Older records carry neither field and are explained
as "the project settings". Project notes are now kept in
`project-notes-<identity>.json`; notes written before are read from their
policy-named file until the first write copies them, and that file is never
changed.

A successful `Engine.accept(run, commit)` now records `acceptance` in
`run.json`: `status` (`accepted`), `time`, `commit`, `branch`, `previous` and
`method` (`fast-forward`), plus `actor` only when the caller passes `actor=`
with an identity the host has established. The run status stays `ready`, and
preview and CLI output are unchanged. Under the run lock, Accept re-reads
the record, locks the destination worktree's HEAD and index, and checks the
branch, checkout cleanliness and absence of an in-progress Git operation. It
prepares the candidate checkout privately, then uses Git's compare-and-swap
to advance the exact previewed branch from the exact previewed commit. A
stale confirmation leaves the checkout and run history untouched. This write
path requires Git's files ref backend.

Accept records success after it installs the files and index. If installation
fails, it restores the original files and conditionally restores the branch
if it still points at the candidate. Git's reflog retains both successful
movements. If a concurrent file edit prevents safe restoration, Accept keeps
the edit and reports where it saved the original file.

An answered analysis is shown from its published snapshot (`rockflow.dashboard.view.option_actions`,
which the conversation and Details both render): each option's title and description, effective
action, the reason a proposed change is held back, its tradeoffs, the qualifications of the findings
it rests on, its verification and targets. Only an eligible change in a turn that did not hold
implementation gets "Implement option N", and the button sends that option's binding
(`origin: "button"`) with its message; the engine checks it like a typed choice, and a button from an
answer that is no longer the latest starts nothing (stale selection). Showing an answer starts
nothing. A damaged published answer shows only why it cannot be used, with no options or actions. An
answer recorded before the contract shows its options without "Implement" and offers "Refresh this
answer", which sends `refresh`: a read-only reassessment of the same question whose new answer is
published with new identities. The older record is not changed.

`Engine.acceptance_status(run)` is read-only. It reports `eligible`, a `state`,
every blocker as `{code, message}`, the target and its head, the candidate
commit and the permitted bases. The codes are `not_ready`, `wrong_branch`,
`candidate_changed`, `target_moved`, `dirty_checkout`, `operation_in_progress`,
`manual_preview` and `unavailable`. The optional `include_diff=True` requests a complete Git diff.
An eligible preview includes a `preview_id` bound to the project, run, checked-out
ref, head, candidate and diff. Pass it with the exact commit to `accept` so the
engine checks the same preview under the run lock. A `preview_unavailable`
blocker prevents confirmation when the full diff cannot be displayed.

`contains_candidate` is true or false when Git can establish ancestry, and
null when it cannot. A destination that contains the candidate reports
`accepted`. A recorded acceptance prevents a second fast-forward even after
a rollback (`previously_accepted`). Reading current status preserves the event.

`proof_of_fix` keeps `status`, `category` and `reason`, and adds `reason_code`,
one of the keys of `rockflow.verification.PROOF_REASON_CODES`. Branch on the
code and show the reason. Records written before the code existed have none.

## Verification and recovery

Five additions to how a candidate is verified and how a stopped run goes on.
They preserve existing project configuration and the runner protocol.

### What a test should check is the owner's word

When a change adds a test or changes what one expects, RockFlow stops once after planning, before any edit, and asks in
plain words: the situation, the expected result with an example, and what happens today if that changes. No file name, hash or
diff is in the question; a plan whose words contain one is refused. A change without tests is not asked about.

- **Yes** (`yes`, `ok`, `that's right`, or the button) confirms exactly what was shown. Anything else is a correction: the plan is
  made again and the question asked again. `abandon` ends the request.
- **A yes runs nothing.** RockFlow makes the change, shows the complete diff and asks for the approval of that exact candidate, as for every other
  run. A corrected candidate is another one and is shown again. This is the default, because a test can do more than what it checks, and a check
  runs with the access of the account that runs RockFlow.
- **A project may let the yes run the checks as well:** `"run_checks_after_yes": true` in its configuration. Then code that nobody has read yet runs with
  that access, and the question says so. That yes is bound to the run, project, base, check configuration and confirmed behaviors
  (`behavior_consent`), and counts only while the tests assert those behaviors. Each exact tree that ran is recorded in `consented_trees` and shown
  in the result. A run without such a yes, one that cites only behaviors confirmed earlier included, keeps the approval of the exact candidate. So do a
  candidate that removes or changes an existing test the question did not show, one edited by hand, and an edit to a protected expectation.
  Changing this setting makes open conversations of the project read-only. Independent review, protected and hidden files and Accept are the same either way.
- **The work is held to it.** The implementer and the reviewer receive `confirmed_behaviors`. Before the approval is asked for,
  RockFlow reads the changed tests: each confirmed value must be asserted by one of them. If not, the implementer is told once, then the
  change stops (`blocker.code` `not_the_confirmed_behavior`). The reviewer returns `behavior_findings`, one row per changed test; a test that checks
  another result, or fails on the original without being confirmed, blocks. Only the reviewer can tell that the value is asserted for the
  confirmed input, that an expected error (no literal value) is the right one, and that a further new test asserts nothing unconfirmed.
- **Existing tests.** When the request contradicts one, the question says what that test expects today, read from the test itself. The yes
  opens that one expectation in that one test for that request, without a `project_tests` entry. Each expectation that changes is its own row in the question,
  and one inside a loop, a table or an assertion whose change cannot be compared is never opened. A file listed in `project_tests` is asked about as well. The rules, runs and review of
  [Letting a change revise the project's own tests](#letting-a-change-revise-the-projects-own-tests) apply, and any other change in
  the file is refused. A file that a hidden check, another check, a probe, a command or other Python code uses stays closed whatever the
  answer is, and so does a suite that is not run by a mandatory, visible, baseline `python -m unittest discover` check.
- **Not asked twice.** Confirmed behaviors are kept per project in `confirmed-behaviors-<project>.json` beside the notes, shown under Project
  notes, and given to the planner with the tests as they are. A later test of the same behavior cites it. A new answer can replace an earlier one, and
  the question says so. What the planner only read from the code is marked as not confirmed.
- **A selected option** may add a test file it did not list. It is named to the reviewer and in the result. For any other file it turns out to need, RockFlow
  asks, in the same stop, naming the exact file and why it is needed (`extra_files` in the plan reply). A yes opens those files for that run
  only; a no keeps the option's own files. Files outside the write scope and protected, hidden and probe files stay closed whatever the answer is.

A request, or an answer to it, that asks in words to see the expected behavior before coding (`behaviors.previewed`) is held to it: a plan without `behaviors`
is refused, a behavior confirmed in another request is shown again, and no implementation call is made before the yes. Without a planned test the question says
so, and the confirmed row then requires none. The usual proof of a fix, the approval of the exact change and the independent review stay as they are.

Not asked: weekly repairs, reproductions, regression setups, and runs planned by an earlier version. `"ask_about_tests": false` in the
project configuration leaves the question out, for work nobody is there to answer; then no existing test opens by an answer either.
The plan reply has the additional field `behaviors` and the review reply `behavior_findings`; both are described to the model in the request.

### A separate review before the first run (off by default)

**Keep it off until the project's owner decides otherwise.** Without it, nobody's new code runs before the owner approved that exact candidate.
With `"review_before_first_run": true`, a candidate whose diff nobody has read may run its checks when two things are both clear
(`rockflow.first_run`):

1. **A fixed screen**, read as text by the engine. It stops for the owner at a changed existing test or protected file, a removed file, a file it does
   not judge (anything but plain UTF-8 Python, Markdown, reStructuredText and CSV; `conftest.py` and the like), and at anything in the changed code that is not on
   a short list: harmless parts of some standard modules, plain values and their methods, unittest assertions, and functions the project itself defines. A file with
   another import, such as `os`, `pathlib` or an installed package, stops even where that line is old, and so does one that needs such a project file. Many ordinary changes
   therefore still ask.
2. **One review by the review model**, in a call of its own that does not see the implementer's reasoning. It must open every changed file, say what running it does
   and return `clear`. An unusable reply, a failed call or an unopened file is not clear.

If either is not clear, the usual approval of the exact candidate is asked for, with the reason. The result is bound to the run, project, base, exact
tree, difference and checks (`first_run_reviews`), so a corrected candidate is reviewed on its own. Weekly repairs, removed or changed existing tests and
protected expectations stay the owner's. Where `run_checks_after_yes` is on too, a behavior the owner confirmed counts first, and that candidate has neither the
screen nor this review. Changing the setting makes open conversations read-only. The tests, the independent review after them and Accept are the
same either way, and the result says that the owner was not asked first.

**What it cannot do.** It is no sandbox, and reading code does not prove what it does. In each of four review rounds a reviewer found ways past the screen. The
ones reported are closed and tested. Expect more. The checks run with the account's access. Code written to deceive can pass both. An installed package with the name of a
project file, and what fixtures, `conftest.py` or plugins already do, are not seen. A project whose tests can reach live data, credentials or a network should keep the
approval.

### Removing a feature that existing tests describe

No setting. When a request asks to remove something ("Remove the label function"), the implementer changes only the
program. RockFlow finds the existing tests that use a module-level function, class or constant that is gone, and writes
the test change itself: a test that uses nothing else of the program is removed, and a test that also checks something
else loses only the statements about what was removed. The owner sees the tests by name and answers once, in the
dashboard with **Remove these tests and run checks** or with the reply shown in the question. That yes names the exact
project, base, candidate, checks and tests. The runs, the independent review and Accept are those of the next section.

It stops without asking, and names the test and the reason, when a test cannot be separated: it runs with shared
setup, teardown or inherited code, or one statement is about both what was removed and something else. It also stops
when the candidate changes other code of the program: ask for that in a second request. Not covered: a removed method,
a feature known only by its text on a page, `pytest` suites, checks with `regression_cases`, and the tests a hidden
check, a probe or a command depends on.

### Letting a change revise the project's own tests

A generated check protects every existing test, and that does not change. The project owner can name the test modules
that belong to the project's behavior rather than to independent verification, on the check that runs them:

```json
{"name": "regression", "argv": ["{python}", "-m", "unittest", "discover", "-v", "-b", "-s", "tests"],
 "kind": "behavioral", "baseline": true, "visibility": "visible", "protect_baseline_tests": true,
 "protected_paths": ["tests/test_notes.py", "tests/test_tags.py"], "project_tests": ["tests/test_notes.py"]}
```

`register --project-test PATTERN` (repeatable) writes the same field. It needs a mandatory, visible, baseline check
that runs `python -m unittest discover`. Changing it is a change to the checks: finish or abandon waiting runs first.

**What it opens.** A tracked, regular test module that this check discovers, inside the read and write scope. It stays
closed when another check protects it, may run it without declaring it (another discovery, bare `unittest`, a `pytest`, `tox` or `nox` command), hides it, names
it in its command or uses it as a probe or example harness; when it is a local reference input; or when other tracked
Python code, or a script a check runs, imports it or names its path. RockFlow cannot see what an opaque command
(`make test`) runs: declare a module only when no such check depends on it.
Fixtures, helpers, example files, probes and commands never open, whatever the pattern. Planning, option targets,
edits and the staged candidate use the same answer (`rockflow.evolution.eligible`). The first edit of one outside the plan is
refused and needs a replan. A weekly repair opens nothing.

**What may change there.** Test methods only:

| Change | Rule |
| --- | --- |
| Revised expectation | Same assertion method, same tested expression, another literal; in `assertIn`, a text at least as long. `assertTrue`/`assertFalse` may flip unless the operand is a comparison or `and`/`or`, and `assertNotIn` to `assertIn` and `assertIsNotNone` to `assertIsNone` may flip. At most six in one test, none in a loop. |
| Stronger assertion | `assertTrue`, `assertIn` or `assertIsNotNone` replaced by `assertEqual` on the same expression. The original assertion must still hold on the candidate. |
| Added assertion or test | An assertion goes at the end of an existing test. A new test may also set local names, loop over a written-out list and use `self.subTest`. Any other statement is refused, and so are imports, patching and libraries that can replace a function (`unittest`, `mock`, `functools`, `sys` and similar), whatever name they were imported as or assigned to in that test, so an assertion added about a mock the test holds is refused too. A call can still change state through the program itself; the reviewer judges that. |
| Rename | The body stays, or differs only by the changes above. The new name hides no test the original runs, and the module does not ask for the running test's name (`_testMethodName`, `self.id()`, `str(self)`) or pass `self` on. A base class from elsewhere that does is not seen. |
| Retirement | The request names the function, class or constant to remove ("Remove the label function"), the program no longer defines it, and the test uses nothing else of the program. A test that runs with setup, teardown or inherited code of its class or module is not retired, even when other tests stay: that code can assert something for this test alone. |

Anything else is refused before a check runs: a weaker or removed assertion, another input, a skip or decorator, setup,
imports, helpers, a duplicate name, or a module that is removed. A test that asserts from a table or in a loop, or
whose value becomes an exception, cannot be revised yet. A name imported with `from module import name` cannot be
retired, and a new test cannot bring a new import, because imports may not change; add a test method, or change it in the project's own review.

**What is run.** After the ordinary approval of the exact tree, whole suites on isolated trees: original tests on the
original code, revised on the candidate, revised on the original, original on the candidate. The revised suite includes
new test modules, and each check accounts for the tests it collects. A new module that needs new code may fail to load on
the original; that is recognized for modules directly in the discovery folder. With `-t`, in a package, or when its class
or module setup needs the new code, the change stops as unverified. So does a new module that
needs a new helper or data file, or whose tests are not all written in it as methods of a collected class (assigned,
conditional, or imported or inherited from another module). As in any candidate, a new module can still replace a test
of another module while it runs, or its own through a decorator; the reviewer judges that. The original tests are also
run on the candidate without the new modules. The engine also composes
modules from the original's text with one revised assertion at a time, and with all of them and nothing the candidate
added or strengthened, so a first failure cannot hide a second one. Every collected identity must have the expected outcome, and every
expected failure must be at its revised assertion. With `n` the most revisions in one test, that is up to `2n + 3`
suite runs beyond the usual two, fewer when trees are identical.

**What decides.** The reviewer returns one finding per changed or new test (relevance, retained coverage, whether a wrong
implementation still fails) and any "no" blocks. There is no second approval; the ordinary Accept is still required.
The record is bound to the project, request, run, base, candidate tree, check configuration, selected checks and that review,
and is compared with a fresh reading of the Git trees when the run finishes, when it is revised, and at Accept.

### Approving an edit to a protected test expectation

When a direct request names a new expected value for a behavior that a
protected test pins (`labels.format_label("fern")` should return `"FERN"`,
while the protected test expects `"Fern"`), the candidate may change that one
expected string literal. The run stops as `needs_input` with
`protected_expectation_review` (`edit`: path, test, line, operation, input,
old, new; `digest`). Nothing has run. The reply
`Approve protected expectation <run> <digest>` approves exactly that edit on
exactly that tree and runs the checks. The approval is bound to the project,
base, candidate tree and check configuration, is recorded in
`proof_of_fix.protected_expectation`, and is checked again at acceptance. The
original suite is run unchanged first, and the revised assertion is run on the
original (it must fail) and on the candidate (it must pass). Limits: one
assertion with a plain string literal, a directly typed request, and the local
runner with no setup of its own.

### Blockers that need a decision

A stop that another model attempt cannot resolve is recorded as
`state["blocker"]` = `{kind, code, reason, action, ...}` and is not retried.
The candidate is kept exactly as staged. `workspace.task_status` returns it as
`blocker`, with `continuable` false where another attempt on the same base
cannot change the outcome. Show `reason` and `action` as given. A run of the
original suite that did not complete (a timeout, a runner that never started)
is not such a decision: it stops as an ordinary `verification` failure, and
Continue runs the original suite again, or only its unfinished test files when
the check has `workers`.

### How much of a suite runs, and for how long

By default nothing here applies: a unittest check runs its whole command in one process on the original and on every
candidate. For a suite that takes minutes, the project owner can add three fields to that check. Only a mandatory,
visible, baseline check that runs `python -m unittest discover` with only `-s`, `-t`, `-p`, `-v`, `-q` and `-b` accepts
them, and only RockFlow's own runner applies them. The model cannot choose or widen any of them, and a plan that mentions them changes nothing.

```json
{"name": "regression", "argv": ["{python}", "-m", "unittest", "discover", "-b", "-s", "tests"],
 "kind": "behavioral", "baseline": true, "visibility": "visible", "timeout": 1800,
 "workers": 4,
 "reuse_baseline": ["git"],
 "focused": [{"name": "page", "paths": ["shop/page.py", "shop/*.css"], "tests": ["tests/test_page.py"],
              "unaffected": ["shop/launcher.py"]}]}
```

`timeout` is at most 1,800 seconds, and a check with any of the three fields cannot also have `regression_cases` or
`ui_probe`: put those in a check of their own.

- **`workers`** (1 to 16) runs each test file in its own process, that many at a time, each worker in its own checkout.
  The time limit still covers the whole check. First RockFlow lists the tests of the whole suite and of each file. Only
  when both lists hold the same tests is the suite divided; otherwise it runs whole and the record says why. Every
  listed test must then report an outcome. Tests that share a port, a fixed path or a service outside the checkout
  are not safe to run at the same time: give them `workers: 1`. That is also the setting for one CPU. It makes nothing faster
  by itself (each file starts a Python process and gets a checkout), but a check that runs out of time keeps the files that
  finished and passed, and **Continue runs only the others**. So a suite longer than its limit completes over several
  Continues, each within the limit, instead of starting over. A kept file is used only in the same run, for the identical
  tree, command and environment, for at most 24 hours. The row says how many files were kept (`files_kept`).
- **`focused`** names areas: the files, the test modules that verify them and, under `unaffected`, files that refer to
  them without being affected. A change runs an area's tests, plus the new test modules it adds, on both versions when
  every planned file is in an area. The whole suite runs for anything else: a file in no area, an existing test, a
  dependency or build file, a file that cannot be read, or any file outside the area that imports or names a changed
  one and is not in `unaffected`. So does a file outside the area that loads modules by a name that cannot be read from it (`import_module`,
  `__import__`, `runpy`, `find_spec`, `spec_from_file_location`, `SourceFileLoader`, `loadTestsFromName` with a joined, read or relative name). Comment lines in Python files do not count. A data file does, also when nothing
  refers to it by name: a program can find it by a pattern. Files that refer to one of the area's test modules count as well, and so does a weekly
  repair: the check that reproduced the defect runs whole. The whole suite is still listed on both versions, so a test
  that disappears stops the candidate. The approval question, the reviewer, Details and the coverage statement say
  that only part of the suite ran.
- **`reuse_baseline`** keeps a passing result of the original for 24 hours, for later runs. It lists the programs
  besides Python that the tests use (`[]` for none). The result is used again only for the same tree, command, areas,
  interpreter, installed files, environment variables, listed programs and RockFlow build. Anything that cannot be told,
  such as an editable installation, means it runs. The record names the key it was kept under, and must show a passing outcome for
  exactly the tests this run needs. A candidate's results are never taken from another run. The other way round, a
  candidate's complete passing suite is kept as well: after Accept that tree is the next request's original, which need not run again.

Two more things happen by themselves:

- **The change is written while a long original suite still runs** (RockFlow's own runner, after the first 20 seconds of it).
  Nothing of the candidate runs before the original has its complete result. An original that fails or runs out of time
  stops the run as before; the change written meanwhile is kept, and Continue goes on with it.
- **A correction first runs the test files that failed**, when the suite runs file by file (`workers`) and took more than 30
  seconds. In one process a file can depend on those before it, so there the whole suite runs. If one still fails,
  the implementer hears so at once, and the row says `narrowed`. When they pass, the complete check runs and alone decides.

`python -m rockflow check --collect-only` lists the tests without running one. With file names it also says what a change
of exactly those files would run and why, which is the way to write an area. What a reference search cannot see is the
owner's to know, because the search is not complete: a command, a patch target or a file name put together at run time, `exec`, `pkgutil`, a plugin system, a notebook, a test that reads every file, and whatever depends on a file listed
under `unaffected`. Leave such code out of areas.
[`example/self_update/regression_check.json`](example/self_update/regression_check.json) is RockFlow's own.

**A check that runs out of time** is neither passed nor failed. Its row keeps `partial_run`: how many tests completed, the
last one, the one that was running and the time; the run directory's `partial-*.json` has each completed test. None of it
is read as evidence. On the original, the run stops before anything of a candidate runs. On a candidate, the
candidate and its approval are kept and Continue runs the check again without another implementation. The exception is
an original that finished within half the limit: the change itself is then the likely cause, and the implementer is told.
After raising a limit or adding `workers`, revalidate the kept candidate (see below): a changed setting carries no result over.

When a run goes on, RockFlow first compares what its checks run with. If the interpreter, an installed file, an
environment variable or a program listed in `reuse_baseline` changed or cannot be told, the results it kept are dropped and both versions are observed again.

**Tests that print.** unittest reports each result on a line that whatever a test prints can break up. When a completed run counted more
tests than its lines show, RockFlow's own runner repeats it once in a fresh checkout with `-b` and without the program's
standard output, within the same time limit. The first run stays the evidence. The second only supplies the results that were hidden, and only when
its exit status, its totals and every result that both show are the same. Otherwise the check stays incomplete and stops the run, as before.
Put `-b` in the registered command of a suite that prints: most then need no second run.
A check with `failure_line` or `ui_probe` is not repeated: what it prints is its evidence.

**Stopping a task.** Ctrl-C, or code that runs a task on a thread of its own inside `with rockflow.core.stoppable(event):` and sets the
event, interrupts it: the run is recorded as `interrupted`, the checkout stays and Continue takes it up. The event is looked at
where RockFlow waits or records a step, never in the middle of taking a place. Do not raise an exception in the thread from outside:
that can arrive while it holds a lock. A check or a program started through `rockflow.core.capture` ends with everything it started before
the task is over, also when RockFlow's main thread ends, whatever other threads still do (but not when the process is killed outright). It takes about two seconds. A model call inside an adapter's own code is answered first. A program started with `input_text` finds it in a file on its standard input.

### Files the plan did not name

An implementation may edit a file its plan did not name when the plan could have named it: inside the write scope, not
protected, not a local reference, and inside the targets of a selected option. The plan is extended before anything is
written, the checks of the original are chosen again for the new list, and the implementer is not asked twice
(`plan_extended` event, `plan_additions`, `plan_history`). The independent review is told which files were added
(`added_files`) and blocks one the request does not need. One file outside those limits refuses the whole batch, with the
reason. A test the project may revise (`project_tests`) is asked for as a plan revision first, while one is left. A
reproduction never grows.

### Unfinished work and a new chat

The first message of a new chat can be answered with an offer (`rockflow.unfinished`): a `route_question` whose `unfinished` lists at most three
runs, each with `run`, `tree`, `request`, `created`, `why` and `chat`. The engine finds them itself, from the newest 200 runs of the same
project: stopped or waiting, with a staged change that `Engine.candidate_can_be_revalidated` accepts, not being worked on, not taken up
or finished since, and not in a trashed chat. A change request must share at least two words, and half of the words of the shorter text, with the
earlier request; a message that starts with `continue` or `finish` needs two or all of its own, one that says `unfinished` needs one, and none when it names nothing. This
decides only what is offered.

- `continue` (with its number when several are shown) starts `Engine.revalidate` in the new chat: the same change under the earlier request, with
  every check, review and approval made again. The earlier run and chat are not changed. A change that went on in its own chat since is refused.
- `new` starts the message as its own request, from the target. Any other reply starts nothing and is asked for again.
- `continue <run ID>` (also `resume`, `finish`, `pick up`) is read before routing, in any message of a chat, without a model call. `unfinished.pick` resolves exactly that run or stops
  with the reason and `candidate export`. A question for unfinished work gets `unfinished.kept`: also the runs that cannot be revalidated, each with its
  reason. A list asks nothing, so any other message starts new work.
- Not offered by itself: later messages of a chat, `--new`, a screenshot, an option or a review, and callers of `Conversation` that do not pass `chats`, such as
  the command line.

### Steps that need something run

A plan may list `runs` (`rockflow.plan_runs`): rows with `step` and either `check` (a configured check, which is then selected) or, in one row, `command`
(`file`, `args`, `timeout`) with its `inputs`. The engine adds steps that say to run something and have no row. It goes by their wording and may miss one or ask once too often.

- A row that nothing covers ends in `needs_input` with `run_review` before any edit. The answer is to go on without it (`agreed_runs`, given to the reviewer as
  `agreed_without_running`) or to add a check, which ends the run (`check_to_add`): checks are settings, and changed settings start a new request.
- The command is a `.py` file of the project, at most 12 arguments, no path or address outside it, none that names a file the models may not read, at most 600 seconds. It runs in a
  throwaway copy of the approved change with the interpreter of the checks, after the required tests, only when `approved_command` holds its digest and `approved_test_tree` the exact tree. The
  approval shows it. A plan with a command is never approved by `run_checks_after_yes` or `review_before_first_run`.
- **It is not contained.** It has the account's access, like the tests. A private runner is not given commands: only the built-in local runner runs one, and with another
  runner the step counts as not covered.
- The whole output is `command-<tree>.txt` in the run's folder. The reviewer gets exit status, digests of file and inputs and at most 6000 characters, marked when cut (`planned_command`). A
  command that fails goes to the implementer like a failed check, and its output goes along when the review asks for a correction; one without a result ends the run (`command_unfinished`).
- After `revalidate` a command that the current settings no longer allow counts as not covered, and what was agreed to go without is asked again.
- A check whose script, or whose file after an option such as `--input` or among its `protected_paths`, is missing (`check_input_missing`; other arguments may be its output) or a program that is not installed (`check_program_missing`) stops the run before edits.

An answer whose every line starts with a number, such as `2: it should be 10`, and speaks of no other scenario, given to the question about several behaviors keeps the others (`kept_behaviors`): the engine puts them into the new plan
unchanged and asks about all again. It confirms none of them.

`troubleshooting.stop_kind(run)` says where the cause of a stop lies, from its recorded category and code. It says nothing when those do not show it.

### Data and examples: look first

A model question that calls data missing or asks for a file or an example (`rockflow.looking`) goes back once per run while a data file or a
`local_read` input in its read scope is unread, or when nothing was read. The correction names those files and does not count as an unusable
reply. Without an inspection and two calls left for it, the question is asked as it is. If it is asked after all, the
engine adds what was read and searched, and which of those files were not opened. Routing, which sees no files, is told once to leave
such a question to the later steps. Scopes, hidden checks and local inputs are as configured.

**Database files.** RockFlow opens a SQLite file only when `local_read` names it, committed or not. A committed one is copied out of Git at the revision the
request works on and read from the copy, up to 64 MB; an untracked one is read as it is on disk. A model gets the schema and, for a table it names, 25 rows of up to 12 columns with the number
of rows and the columns left out, which it can ask for by name. It cannot send SQL, so it sees samples and cannot run a query of its own. A database that is not approved, or a data file of a kind
RockFlow cannot open (such as `.xlsx` or `.parquet`), is said to be there, with the setting that would open it. No server or live database is ever contacted.
Naming a file in `local_read` also means that no change may edit it, so do not name a test database that requests should be able to update.

The question is recognized by its words, so another wording can pass as before.

### A chat in the trash

`Workspace.trash(conversation)` sets `trashed` on its entry in `conversations.json` and nothing else: messages, runs, patches,
checkouts, approvals and branches stay as they are. `send`, `RUNNER.start` and `accept` refuse it. A chat whose
task runs, stops or waits is refused: stop it first, and move it once it has ended. `shown` is the newest turn the page drew; a chat
that went on since is refused too. `Workspace.restore(conversation)` removes the mark. Accepted work of a trashed chat
still counts in the results. The command line's own `talk` and `accept` do not read this list.

### Undoing an accepted change

`Workspace.undo_status(project, run, include_diff=False)` says whether an accepted run can be undone now (`possible`, `reason`, `later`, the
`head` it would be undone on, and with the difference the `files`). `Workspace.undo(project, run, head, tree)` does it, with the `head` and `tree` that were shown: one new commit on the branch
the run was accepted into, with the exact tree recorded as `acceptance.previous`. It runs only while that branch still has the accepted run's
exact tree, `acceptance.previous` is what the run's `accepted` event says and lies in its history, the branch is the
project's and the one checked out, and the folder is clean, under the same locks as acceptance. A `head` or `tree` other than shown
and a chat in the trash are refused. The run keeps its acceptance and gets `undo` (`time`, `commit`, `previous`, `branch`). The new commit is
recorded as `undoing` before the branch moves, so an interruption is finished from what the branch holds. Where the interruption
left the folder unfinished, `undo.folder` says what is left there, and the task says not to commit before it is put right.

No check runs, because the tree is the one the project had. Nothing of an earlier check or approval is used either, so settings edited since the
acceptance do not prevent it; the project identity does. The next message of that chat starts from the project as it is, also after a revision
that was built on the undone change. Confirmed behaviors the run brought are marked as not in the project, and those it replaced hold again.
The installed RockFlow's own source is refused.

`state["size_note"]` is the sentence about a large plan and `state["next_step"]` the simplest way on after the tries ran out. Neither decides anything.

### Continuing, abandoning or revising a stopped candidate

- `continue` on a blocked or interrupted change resumes the same run in place
  when its candidate still matches (`Engine.recovery_mode(run)` returns
  `resume`; `Engine.resume_blocked(run)`): same run id, checkout, tree, audit
  trail and review records, with a fresh bounded correction and model-call
  allowance recorded in `state["resume"]`. A passing check result is reused
  only for the identical tree, check definition, check configuration and
  reviewed paths (`check_reused` event); review calls are never reused. A
  recorded run of the original suite that did not complete is dropped and
  observed again (`baseline_rerun` on the `resumed` event).
- A candidate tree changed by hand drops its approvals and is verified again
  (`resume_invalidated`, reason `candidate_changed`).
- When the target branch moved, a directly typed request is rebuilt on the new
  base by carrying the candidate's diff over (`recovery_mode` returns `rebase`;
  `state["rebased_from"]`; events `resume_invalidated` with reason
  `baseline_moved`, `candidate_carried` or `candidate_not_carried`). No
  approval, check result or review is carried. What the candidate still owed
  is: a candidate the review blocked is corrected before it is reviewed again
  (`correction_owed` on `candidate_carried`), and a change the operator staged
  in the kept checkout is carried with it (`rebased_from.changed_from`).
- When files the plan does not name were staged in the checkout by hand, Continue asks whether exactly those belong to the change
  (`scope_review`, bound to run, project, base, plan and candidate tree). A yes adds them to the plan of the same run and the whole
  candidate is then approved, checked and reviewed anew; it approves nothing by itself. Any other answer, a changed candidate or a
  file no plan may name leaves the run stopped with its candidate and records as they were.
- When the checkout is gone, Continue starts a separate run from the kept
  candidate, on the target as it is now if it moved. A candidate Git has
  collected is rebuilt from its patch first, or refused with the reason.
- A checkout with unstaged or untracked changes is refused and changes
  nothing, whether or not the target moved. The exception is a stop the
  engine itself caused mid-write (an edit that stopped while its files were
  being written, recorded as `mid_write`, or an interrupted process):
  `recovery_mode` returns `retry`, and a separate run starts from the
  recorded candidate. The failure category alone never decides this.
- A separate run that stops while it is still restoring or carrying the
  recorded candidate into its own checkout is recorded as `restoring`.
  Whatever reached that checkout is nobody's candidate: Continue restores or
  carries the same recorded candidate again in another run, and never resumes
  in place there.
- `abandon` ends the candidate: run status `abandoned`, nothing written to the
  target, nothing continuable or acceptable afterwards
  (`Engine.abandon(run)`).
- `revise: <the request as it should be>` abandons the candidate and starts
  the restated request. A revised request that would be refused before it
  starts (too long, or a model pick the adapter cannot run) is refused first,
  and the candidate stays as it stopped.

### Keeping a candidate and checking it again under other settings

`rockflow/candidates.py` keeps each staged candidate before anything can stop
the pass that made it: a commit under `refs/rockflow/candidates/RUN` (parents:
the run's base and the candidate kept before it) and `candidate.patch` with its
digest in `candidate.json`. A failure to keep one is the event
`candidate_not_kept` and never stops the run. The refs are no branches, so an
ordinary push does not send them; `git push --mirror` does. They keep their
objects until an operator deletes them.

- `Engine.candidate_report(run)` is read-only. It lists the source, each kind of
  evidence with `counts` (`valid`, `no longer valid`, `not reused`, `none`) and
  the settings behind it, the checks that changed, a comparison with the target
  (`same_base`, `applies`, `conflicts`, `contained`, `unknown`) and whether a
  new verification can start.
- A settings change still ends a run as a whole: `accept`, `resume` and `retry`
  refuse it, as before. `INVALIDATED_BY` only names which evidence a change bears
  on. A display name is not a setting in this sense and invalidates nothing.
- `Engine.revalidate(run)` starts a new run (`revalidated_from`, event
  `revalidation_started` with everything it dropped). It keeps the request, the
  answers, the plan, the exact source and the reviewer's open findings. It keeps
  no check result, passed review, approval or proof. The implementer is called
  only when work was still open. When the changes no longer apply to the target, the run first ends in `needs_input` with `rebuild_review`:
  `rebuild it` has them made again there, `no` leaves them (`not_rebuilt`). The same holds for `retry` on a moved target.
- It refuses another project's run, an accepted or abandoned one, a path outside
  the current scopes, a candidate built on another unaccepted candidate, a weekly
  repair, and a chosen option whose target moved when a file of the change, a file its findings cite or the answer itself is no longer as it was. When none
  of them changed, the option is carried over (blocker field `carry`), and the reviewer is told. The refused ones can be exported.
- `Engine.resume_blocked(run, said)` is `continue: <decision>` in a chat. The words are recorded as an answer to the stop for the implementer and the
  reviewer. A candidate that was blocked or failed stays so. A request with stated examples refuses them (`requested_checks.keep_examples`): its proof
  would be about examples the words may have changed.

### Explicit test-only characterization

A request is an explicit characterization when the operator's own words
(`verification.characterization`) both limit the change to tests (the
tests-only expression: `tests only`, `test-only`, `only add|write|modify
tests`, `do not edit|modify|change (application) source`) and name
characterization (`characteri[sz]\w*`). A selected option's text, a weekly
task and any model wording never count. In such a request "regression
test(s)" (or "regression test cases", "regression suite") names a kind of test
and is not read as defect wording; every other defect word ("fix", "bug",
"broken", "a regression in") still makes it a fix
(`verification.characterization_intent`).

Whether the candidate is that characterization is decided from facts
(`verification.characterizes`): it adds only new test modules (and empty
package markers under a tests directory), changes no file the original has,
every new module has identified tests, and every added test was compared on
both versions with complete inventories and passed on both. It is then
recorded as `proof_of_fix` status `not_applicable`, category and reason code
`characterization`, and goes on to the independent review and the normal
`ready` state and Accept. The mandatory checks, the test-run approval of the
exact tree, protected tests, the asset guard and the review's
`preserves_defect` comparison (and the `keep characterization` reply) are
unchanged. A candidate that is not such a characterization is read as its words
always were: when they said "regression tests" it is a fix, and tests that pass
on both versions leave it an unverified fix that cannot be accepted. A request
with any other defect wording is a fix whatever else it says.

### Deliberate reproduction (evidence only)

A reproduction runs only when the operator explicitly chooses it. Words cannot
tell "only reproduce it" from "reproduce it first; don't fix it yet, then make
it pass", or a request from a question about reproducing, so they decide
nothing. They only offer one: when the operator's own words
(`verification.reproduction_request`) ask to reproduce (`reproduc\w*`) and
either limit the change to tests (the tests-only expression above) or negate a
fix, correct or repair verb ("do not fix it", "without fixing", "no fix yet";
"no fixtures" and "not correctly rounded" are not one), the conversation asks,
without any model call, whether to run it as a reproduction
(`conversation.REPRODUCTION_OFFER`). Only the reply `reproduce only` starts one
(`conversation.REPRODUCE_ONLY`: any letter case, with or without quotes, a
hyphen, a leading "yes," or a trailing "please"; "yes" alone is not it). Any
other reply routes the message as an ordinary request, through the routing call
and every usual check. A message that does not offer one is routed at once, and
so is one that chooses an option, typed, in a reply or with a button: a
reproduction never implements an option. The reply to the offer does not count
toward the three clarification answers.
`Engine.change` never reads a reproduction from the request's words: it runs
one only with `reproduction=True`, which the conversation passes on that reply
and the command line passes with `change --reproduce-only`.

On that reply the conversation routes a reproduction as a change in the
selected project without a routing call. It stands alone: `Engine.change`
refuses it (`unsupported`, before anything is read or written) with a selected
option, an item binding or an earlier candidate. The run records `reproduction_request` (version 2: the explicit choice),
which resume, retry and a restart read; the words are never read again.

A reproduction plans and stages only new test modules that a mandatory,
visible unittest discovery check collects. A plan that names program source, an
existing test or any other file is refused before any edit; a refused edit or
an empty candidate stops without a correction. A project without such a check
stops before planning (`reproduction_unsupported`). Before anything runs
on the candidate, the engine checks that its tree is the original plus the new
test blobs (`GitRepo.overlay_tests`) and asks for the usual approval of that
exact tree (`Run reviewed tests <run> <tree>`, and the command's digest after it
when the approval also covers a command of the plan); the question says it is a
reproduction run, names the new modules and says nothing is offered for
Accept. An approval of an earlier tree runs nothing.

After approval the selected checks run once on that tree, beside the original's
recorded runs. `verification.reproduction` classifies them, without running
anything, into one outcome: `defect_reproduced` (a new test failed with its
`AssertionError` raised in a new module, and every original test and other
check kept its result), or `reproduction_incomplete`,
`reproduction_import_error`, `reproduction_not_collected`,
`reproduction_error`, `reproduction_unrelated_failure`,
`reproduction_unattributed`, `reproduction_skipped` or `not_reproduced`. The
run record keeps `reproduction`: the outcome and reason, base commit and tree,
approved tree, each new test (path, blob, identity, status, assertion site,
bounded expected and observed values when a direct literal `assertEqual` shows
them), each check (name, contract and argv digests, exit code, tests run,
inventory completeness, output digest, and the original's), the time,
`observed_by: engine` and `claim: unreviewed`. The test-run approval is
withdrawn.

Every outcome then stops the run as `blocked` with a blocker of kind
`evidence`, its outcome as code and `continuable: false`. Nothing is corrected,
no independent review runs, nothing is committed, and the run is never
`ready`: `acceptance_status` lists the `reproduction` blocker and `accept`
refuses it. Once `reproduction` is recorded, Continue, retry and the
dashboard's Continue are refused, and `candidate_patch` shows the exact staged
patch. A reproduction run that stops before then (a refused edit, an empty
candidate, an interruption) is still a reproduction: a resume or retry of it
reads `reproduction_request` and stages new test modules only. A retry is a new
run and asks for approval again; a resume keeps an approval only for the exact
tree it named. The record and the stop say
what RockFlow observed of an unreviewed test; neither claims a confirmed
defect. A fix is a new request, held to the usual fail-before, pass-after
proof.

### Declared UI observations

A request about how something looks or reads ("improve how the status
reads", "tidy the layout") that rewrites existing program code needs this kind
of evidence. An ordinary assertion that fails on the original and passes on
the candidate does not say what was displayed and never verifies it. When a
candidate has only such assertions, RockFlow asks the implementer once,
before any approval, for a declared check, and says how to write one. Without
it the candidate still stops as unverified, with its patch kept.

A declaration that cannot be read, or that names a fixture which is missing or
changed by the candidate, goes back to the implementer with the exact problem
and the format, before anything runs. This happens at most twice in a run and
takes no correction from the change. A report line that cannot be read is
found only by the approved run; it goes back once, within the correction
limit. The corrected candidate is a new one and needs its own approval.

What a declared check observes must also be what the request names: the words
of its `control` have to be in what the request asks for, not in an aside such
as "leave Print as it is". Its action and the texts its own code uses may not
name another button, link or field label of the changed page, and every such
label the request names needs a declared check. Otherwise RockFlow says so to
the implementer once and then stops before any approval. A request that names
nothing ("make it clearer") cannot be verified this way: name the part of the
page. Labels are read from markup and `label=` or `text=` arguments only.

A project test module can declare what one of its tests observes in the UI as
a literal that RockFlow reads without importing the module:

```python
ROCKFLOW_UI_OBSERVATIONS = {
    "TeamFilter.test_selecting_garden_shows_its_tasks": {
        "fixture": "tests/fixtures/orchard_tasks.json",
        "control": "Team",
        "action": "select Garden",
        "expected": {"rows": ["Prune the apple trees", "Mulch the beds"], "count": "2 of 5 tasks"},
    },
}
```

The test drives the UI with the project's own driver and that fixture, and
reports what the UI displayed as one line of the check's output, written when
the test process ends (an `atexit` handler writing to `sys.__stdout__`, so
unittest's `-b` buffering does not swallow it):

```text
ROCKFLOW_UI_OBSERVATION {"test": "TeamFilter.test_selecting_garden_shows_its_tasks", "status": "displayed", "displayed": {...}}
```

or `{"status": "missing_control"}` when the control is not on the page.
A declaration must name tests the module itself defines, as
`Class.test_method`, and only a declaration added or changed together with its
test is compared; anything else stops the run instead of being dropped. The
fixture is one regular data file named by a normalized relative path with a
data suffix (`.json`, `.csv`, `.tsv`, `.txt`, `.yaml`, `.yml`, `.xml`,
`.html`, `.toml`, `.ini`): never a directory or a module. Declarations that
are not bounded plain data are refused. A reported display must be plain data
with at most 500 items in a list, 4000 characters in a text and 20000
characters in the report line; a larger one is recorded as `unobserved` with
that reason, so report a smaller view such as the count and the first rows.
The report lines of the declared tests are read from the run's complete
output (`ui_reports` on the check result), not from the last part of it that
is kept for display. A line over the length bound is not parsed: it is
attributed to its test only when the line names the test first, as in the
example above. The run record keeps each displayed value whole. The
independent reviewer, and a later question about the candidate, are given a
short view of a long value (its first 600 characters, its length and whether
it equals the expected value), so several large reports do not take the
review's context.
RockFlow runs the same narrowed command on the original, with the candidate's
test module, and on the candidate. `proof_of_fix.ui_behavior.observations`
holds, per test, the fixture (`origin` `project` for the project's own file,
`approved` for a data file new with the approved candidate, which is fed to
the original run as well), both sides' status and displayed value, and an
`outcome`:

| Proof status | Reason code | Meaning |
| --- | --- | --- |
| `ui_behavior_demonstrated` | `ui_displayed_result_changed` | The original displayed something else and the candidate displays the expected result. |
| `not_demonstrated` | `ui_wrong_result` | The candidate displayed another result. |
| `not_demonstrated` | `ui_setup_failure` | An import or setup error stopped the check before anything was displayed. |
| `not_demonstrated` | `ui_missing_control` | The control was not found. |
| `not_demonstrated` | `ui_unobserved` | The test ran without reporting what was displayed, or the two runs were not the same check. |
| `not_demonstrated` | `ui_unchanged` | The original already displayed the expected result. |
| `ui_behavior_demonstrated` | `ui_control_introduced` | A control declared `"original": "absent"`: the original's check ran and reported it missing; the candidate displays the expected result. |
| `ui_behavior_demonstrated` | `ui_control_moved` | A control declared `"original": "moved"` moved and still does what it did (see below). |
| `not_demonstrated` | `ui_not_kept` | A result declared to stay the same, or a moved control's result, differs on the original. |
| `not_demonstrated` | `ui_not_moved` | A control declared moved is already where the candidate shows it on the original. |
| `manual_preview` | `ui_check_not_automated` | The declared check was skipped here. |
| `manual_preview` | `ui_move_unproven` | A declared moved check could not establish what operating its control does. The candidate and its patch are kept; Accept is refused. |
| `ui_behavior_demonstrated` | `ui_request_verified` | The project's UI probe showed the requested control where the request puts it, doing what it did (see below). |
| `not_demonstrated` | `ui_request_not_met` | The requested control stayed where it was, its result changed, or the requested replacement is not there. |
| `ui_behavior_demonstrated` | `ui_check_reviewed` | No probe is registered. The change's own declared check opened the page on both versions, and the independent review confirmed that it shows the request (see "A page change without a probe"). |
| `page_reviewed` | `page_not_opened` | No probe is registered and no check opened the page. The change alters only what a page shows, the mandatory tests pass and the independent review confirmed it. |
| `manual_preview` | `ui_request_unverified` | No probe and no confirmed page change, a probe that failed or reported nothing on the original (the control is unresolved), an unreadable probe report, a control that changed id, or an action the probe did not operate. The candidate and its patch are kept; Accept is refused. |

A declaration may add `"original"`: `"same"` for a result this change keeps
(both versions must display it), `"absent"` for a control new with this change
(the original's check must run and report `missing_control`), or `"moved"` for
an existing control this change moves. A moved control is one check of one
control: with the same fixture on both versions it finds the control, reports
where it is, operates it and reports what the page displayed just before and
just after, as `{"location": ..., "before_action": ..., "result": ...}`. Its
expected value is `{"location": ..., "result": ...}`. The candidate must show
it at the expected location and the original elsewhere, operating it must
change what is displayed on both versions, and the result must be the same on
both. A declared moved check is evidence about the control it operates; it never
decides a request by itself (see the next section).

### Regression tests of new features

A request that adds or changes behavior, and is neither a fix (which has a stricter rule) nor a refactoring, brings its test
(`rockflow/regression_tests.py`). This applies to projects with a mandatory, visible unittest discovery.

- The planner and the implementer get `regression_tests`: look first for a test that already checks it, then add to the test file of that area
  where `project_tests` opens it, otherwise a new file; assert the literal result. The existing tests that name the changed modules are listed.
- A first try without one is asked for a test once. With `ask_about_tests` on, that is done while planning, so the one question about what the
  test should expect comes before any edit; of that second plan only the new test and its behaviors are taken. A test missing from the finished
  candidate is asked for before the approval: only new modules that discovery finds, that no check protects and that state the confirmed values are taken,
  it uses up no correction, and a reply that cannot be used leaves the candidate as it was. It needs six model calls left in the run. With `corrections` at 0 it is not asked for. A test of the feature that then fails stops the change like any failing test.
- The review gets `new_tests` and may return `regression_findings`: what each test checks and whether it would notice the feature breaking.
  A missing or malformed account refuses nothing. A test that also passes on the original does not count as a guard.
- `regression_tests` in the run record holds the result, and the page shows it as **Regression test**. A feature that brought no test, or only one
  that would not notice, is not stopped, and the line says so. Accepted tests belong to the suite that every later change runs.

Not asked for: changes of only prose, comments, docstrings, settings, styles or what `page_changes` calls the page alone, weekly repairs, reproductions, setups and requests for tests only.

### Requested controls and the project's UI probe

A request that moves, places or replaces a control decides what counts as
proof: the requested control, its place and its click result. RockFlow resolves
them from the request and the original page before any model call
(`rockflow/ui_requests.py`), and the candidate's own tests cannot substitute
another control, place or result. The original page is observed by a check the
project registers with `"ui_probe": true`: a behavioral baseline check whose
files are protected paths (no plan may touch them). Each run prints one line:

```
ROCKFLOW_UI_PROBE {"fixture": "tests/fixtures/board_tasks.json",
                   "elements": [{"id": "tasks", "role": "table", "label": "Tasks", "region": "main"},
                                {"id": "export", "role": "button", "label": "Export", "region": "main"}],
                   "actions": {"export": {"before": {"status": ""}, "after": {"status": "Exported 3 tasks"}}}}
```

`elements` lists the page in reading order with a stable `id`, `role`, visible
`label` and containing `region`. It may add an integer `row` that elements side by
side share; only then can "onto the same row as the title" be checked. A probe that cannot
observe any page on this host, for example without a browser, prints
`{"unavailable": "why"}` instead: a request that moves or replaces a control
then stops before planning (`ui_probe_unavailable`) and can be continued once
the host is corrected. A probe that reads a page model instead of the drawn
page cannot notice what a style sheet hides or moves. RockFlow's
own probe is `tests/ui_probe_dashboard.py`. `actions` holds what the page displayed just
before and after the probe operated each control. At most one probe per project.
It runs on the original when a request places something on the page, and on the
candidate after approval. A probe that exits nonzero or prints no usable report
on the original leaves the requested control unresolved. That is missing
evidence, not a finding: no control, place or result is assumed from the probe's
name, the reason says what the probe did (its exit code, its error output, or
why its report could not be read), the candidate is kept with its exact patch,
Accept is refused, and the probe is not run as the candidate's comparison. If
the candidate was already stopped for a reason of its own, it stays stopped and
the unresolved control is named as well.

The kind is resolved from the original page, not from a verb. A control the
original has, given a place it is not in, moves ("Put Export above the task
table instead of below it" is a move; a stated earlier place must be true on the
original). "In place of", "instead of" a control, or "replace X with Y" replaces
it. A control the original lacks, given a place, is added (unless the request
reports a defect or keeps behavior). A place the control already has only says
which control is meant. When labels collide, the request's region, a stated
earlier place or one answer picks one id; otherwise one focused question is
asked before planning, and an answer that still does not single one out stops.
Bare "before" and "after" are not read as places.

A project without a probe takes the path in "A page change without a probe" below. Records of earlier
versions that stopped before planning with `ui_probe_missing` stay readable.

Several controls, a shared row, or a place together with controls to remove are
one arrangement: every named control must be in its place and still do the same,
what the request keeps must be there and still work, what it removes must be
gone, and nothing else may disappear, appear or change its row relative to the
place. A part that names nothing the probe lists, or that is worded in a way
RockFlow does not read, stops the request before planning
(`ui_request_unread`) and is quoted: nothing could verify it.

A move or replacement is verified only when, with one fixture on both versions,
the same control (by id; for a replacement, the control now in the old one's
place) was where the request says on the original, is where it puts it on the
candidate, and operating it displays the same result on both, different from
what each displayed just before. A result the request changes is verified only
against text the request quotes; otherwise it stays unverified. A control that
stayed put, a changed result or a missing replacement stops the candidate
(`ui_request_not_met`); a declared check that already stopped it keeps its own
code and the request's finding is added to the reason. Missing or inconclusive
evidence keeps the candidate and its exact patch, refuses Accept with the
`manual_preview` blocker and names the unverified control, location or action
(`ui_request_unverified`). Without a probe, what the request names is
resolved against the original's parsed program instead of a page. A request
that names code as code is written (`open_count`, `` `Board` ``, `page()`,
`board.py`: a backtick, underscore, inner capital, dot, path or call
parentheses, never a plain word), where the original defines that code and
none of the text it can show is text the request also names, changes that
code. The text code can show is read by name from the original's own files,
wherever it is kept: its own constants and its module's, a module it imports
them from (`labels.EXPORT`, `from labels import EXPORT`, a table of labels),
the class of a method, what the original's own callers pass it, and data
files it names. Code whose text could not all be read (a name bound nowhere,
a module that does not parse) is not established as code. Such a request
needs no UI probe: the usual evidence rules decide, and a test that fails
before and passes after counts only if its failing assertion (located by
the recorded traceback, otherwise any assertion in the test) depends on what
that code returns or changes: its result, an argument it changes, the error
it raises, or what the project's own code that runs it displays. Referring to
the code, or calling it and ignoring the result, does not count (otherwise
`unverified_request_scope`, with the exact patch kept). Every other
placement, move or replacement is decided by the control it names, however
the original's source writes its label (`st.button("Export")`,
`st.button(label="Export")`, `st.button(labels.EXPORT)` or markup), and
whatever else the candidate's tests show. That includes a request naming
code that can show text it names (a page function that shows "Export", read
from another module or not). An ordinary test that fails before and
passes after does not say which control it observed, so it cannot unlock
Accept: the candidate is kept with its exact patch, Accept is withheld, and
the reason says in everyday words what is unproven. Nobody is asked to write
configuration for it. With a probe, the page decides: a
request that names nothing on it is left to the usual evidence rules.

#### A page change without a probe

No setup is needed. When a request is about what a page shows and the project registers no probe,
the implementer is asked once, before the approval to run checks, to add a declared UI check of the
requested part in a new test module, with made-up data (for Streamlit, `streamlit.testing.v1.AppTest`,
which runs offline). It runs on the original and on the candidate under the same approval as the other tests. A
check that is wrong or observes something else is corrected within the ordinary correction limit. The
independent review gets `page_change` and must return `page_findings` (`shows_request`, `page_only`,
`evidence`, `steps`); without its confirmation the change is kept and cannot be accepted.

`rockflow/page_changes.py` sorts the change by comparing both versions' parsed source, never by the
request's words or the reviewer's answer. Every changed file outside new tests must be a style sheet or a Python module
that uses Streamlit directly, and every step of its program must be the same, in the same order. Only this may differ:

- a button's name, tooltip, icon or emphasis, unless it takes the name or a word of another control;
- the place of a button, or of an input whose name tells it apart, under the same words (a button also under none), and not into, out of or
  within a column that shows something of its own, or across a line (`st.divider()`);
- new columns and containers for these;
- in a style sheet, other plain values of `color`, `background-color`, `font-weight`, `font-family`, `padding` and `border`. Colours are
  compared as `#rrggbb` whatever their spelling. Text that had a contrast of 3:1 with its background must keep it, and other text must not
  get worse. The background is that of the rule, of what the selector is a kind of or stands in, or of the page, also under each `@media`
  rule; where the sheet says nothing it is white, or black with a dark Streamlit theme.

The only new files may be test modules, under `tests/` or beside the project's other tests, with their made-up data written in them. Both
versions are given the same new files, so no check would show what else a new file changes in a program that finds it. The project's
modules are therefore read, and the new test counts only when none of them could find it. It is held when a module:

- names it, or `tests/` as a path, or imports from a tests package;
- lists folders, unless that is plainly in another folder, finds only files that are no Python modules, or is of one named folder while the new test is below `tests/`, in a folder that was there;
- starts another program, other than a few of Git's questions (`rev-parse`, `describe`, `branch`, `config`, `remote`, `log`);
- loads or runs code that its source does not name, other than from a named package;
- has `tests` as a text while some module opens, lists or asks about a path that cannot be told;
- cannot be read.

A project's own tests are left out, unless the program loads one: then it is read as part of the program, and so is what it loads. A module in
`pages/` is always part of it. The same holds at acceptance. A name put together only while the program runs, a listing made inside another library, or a program that is not Python, is not seen.

A table that stands elsewhere is logic in this version, whatever a check reports about it, and so is a caption with any value, a time among them, also when the value is used only there: nothing in the source tells a number from a text. Lines that divide the page stay as they are, and nothing crosses one.

Everything else is logic, and so is whatever RockFlow cannot read: any value, message or words, where they stand and when they show.
That a check opened the page does not widen the list. It shows that the requested part changed, not that nothing else did.

- **The page was opened**: `ui_check_reviewed`.
- **The page could not be opened** (the check is skipped on both versions, or none could be written): the change
  may be accepted on passing mandatory tests and the confirming review (`page_not_opened`). The result says that the page
  was not opened and lists what to click and what should happen. A person still accepts it.
- **A change that mixes page and logic, and any contradicting check**: kept, never accepted this way. The page part can be asked for on its own.
- **A request about a calculation, data or something wrong**, with no control to place: the usual evidence rules, as before.

Acceptance sorts the exact candidate again from Git and refuses a record that no longer fits. A registered
probe always decides instead of this path.

A request worded as an addition whose patch changes existing program code
needs a result observed on both versions (a test that fails on the original
and passes on the candidate, or a declared UI check run on both). RockFlow
reads this from the parsed program, not from the wording or the diff's lines:
existing code is untouched only when every existing statement is still there,
unchanged and in order, and new code next to it binds names the original does
not use (a new function, class, method, import or constant). An insertion into
an existing function, such as `len(tasks)` becoming `len(tasks[1:])`, changes
it. A new parameter with a literal default, used only where that literal was,
is the one change to an existing function that counts as untouched.

A candidate that passes its mandatory checks and independent review can
still be `ready` for inspection while Accept is blocked. Each required UI
check needs a comparison on its own base and candidate with the same
fixture and a reported display on both versions. The candidate must pass
with the expected display. If both versions already show that display,
the observation shows unchanged behavior and cannot demonstrate a fix.
A skipped check remains outstanding even when a missing or changed fixture
or an unavailable paired run gives it the outcome `unobserved`.

The dashboard shows the `manual_preview` checklist under Proof and Decision.
HTML Preview renders a candidate's HTML with scripts disabled, so the checklist
uses it only to inspect layout; it asks for clicks to be verified with the
project's UI check or in a running disposable copy of the app. RockFlow never
enables scripts in HTML Preview.
While any comparison is outstanding, `task_status` reports `manual_preview: True`
and `blocked: True`, and the engine refuses Accept with the `manual_preview`
blocker. Completing the checklist by hand cannot authorize acceptance.
Leave the candidate unaccepted and start a new request from the target branch
where the UI check can run against both versions with the same fixture.
Any other newly added test that is skipped is refused as before.

The project test reports the displayed value. RockFlow checks that the same
command, the same fixture and a failing-then-passing run stand behind it.
Source text alone cannot establish what the UI displayed.

Where other evidence decides the proof (requested examples, a registered
example), a declared observation is still assessed beside it: it can take the
proof away, but it never replaces that evidence's status. A skipped check is
listed in `state["manual_preview"]` whenever the candidate finishes, whatever
the other observations and the proof say. A
request to keep behavior the same keeps its own wording too: a page that
displays the same on both versions is recorded as `unchanged` without
becoming `not_demonstrated`. A revision of a candidate that still owes a
manual check carries the check (`manual_preview.inherited_from`). A revision
compares against its parent's commit and cannot supply the missing comparison
against the original base. Acceptance rechecks earlier records even if they
were saved without a checklist.

### Temporary model failures

Each temporary model failure is kept in `state["model_retries"]` as typed
facts (`role`, `call`, `attempt`, `cause`, `status_code`, `wait_seconds` as
planned, `waited_seconds` as measured, `outcome` of `planned` until the request
is really sent again, then `retried`; or `exhausted`, `budget`, `deadline` or `recovered`,
`retries`, `limit`) and listed in the troubleshooting bundle. A failed call's row also
has `elapsed_seconds`, measured by the engine around the call, and
`stopped_by`: `local_deadline` for a `timeout`, `provider_reported` for
`provider_unavailable`, `not_reported` when the adapter named no cause. A
timeout row adds `deadline_seconds` when the adapter reported it: the
subprocess runner's effective timeout, including a selected model's override,
or the Codex bridge's timeout. A row with outcome `deadline` was not retried. The bundle names a final
cause only while the run is stopped on it; once the run went on, the same row
reads as the last temporary failure. A run
that used up its retries stops as `blocked` with `failure_category`
`temporary_failure`, and one stopped at the adapter's own deadline with
`local_deadline`; both can be continued. A reply that could not be used stops
under its own category (such as `malformed_json`, `output_limit` or
`invalid_response`) and a request outside the project's scope or checks under
`policy`. What is and is not retried is listed
in the [runner response contract](SUBPROCESS_RUNNER.md#response-contract).

#### An implementation stopped at its deadline

`state["deadline_recovery"]` then records which file windows the request had
read (paths and line cursors, never text), its searches, the staged tree and a
digest of the base, tree, plan, request, answers and read scope. On Continue
the engine reads those windows again from the staged candidate, so nothing
saved is ever shown as source:

- Planned files always come. Other files come newest first within a quarter
  of `context_bytes`. What is left out, and every search, is named under
  `implementation_recovery.not_repeated`.
- The request asks for a small batch with `more_edits`, and carries the diff
  of any batch already staged. A batch that repeats an insertion this
  candidate already has is refused before it is written. That holds when the
  candidate is carried onto a newer base, and its requests there show the
  carried diff. When it cannot be carried, nothing is staged and an insertion
  may be made again, unless the new base already contains it.
- With another base, candidate, plan, request, answer or scope the record is
  dropped (`deadline_reads_dropped`, or `resume_invalidated`) and the
  implementer inspects again.
- Nothing about approval changes: an approval names one exact tree, and a
  recovered implementation makes a new one.

A review stopped at its deadline is asked again alone, on the same tree.

#### A plan or answer that stopped

`state["read_windows"]` and `state["searches_made"]` record which parts of which
files the request had read and what it had searched for, never the text. Continue
reads those parts again from the source as it is then, also on a moved target,
within a quarter of the context. The model gets them with its first request and is
told which searches were made. Files the request is about come before others when
room is short; what was left out is named. The same record gives an implementation
what its plan had read, and a follow-up the sources of the findings it is about.
A file that changed is delivered as it is now; one that is gone is named.

RockFlow makes these reads itself, so a temporary failure of one must not stop the
work: it is tried once more, then left to the model to ask for.

## What to validate in the host environment

Exercise one small application change with the real SDK against a disposable
checkout and one behavior-specific weekly reproduction. Check the scope of the
exported data, SDK model calls, check environment, redaction and retention,
task-ref handling, and branch naming. Then verify the scheduler trigger and any
authorized push or PR interaction through the actual host systems. Keep
verification statuses and logs available for human review.

### What a request carries

- **Source once.** A page wholly inside another page of the same request, from the
  same source tree, is not sent twice. Nothing is dropped that is not there in
  full elsewhere. A model that remembers nothing between calls still gets, in
  every request, all the source it has not given up.
- **Giving up a file.** An inspection may name `release`: files the model is done
  with. Their text is no longer sent, and they no longer count as read: they
  cannot be cited or edited until they are read again.
- **`source_map`** names files and tests whose import lines mention a delivered
  file. It is a text search, so a lead and never evidence.
- **Room.** The limit is `context_bytes`, or less when the adapter can say so:
  an optional `input_capacity(role, system_bytes)` returns the bytes there is room
  for beside the instructions and the reserved answer, or `None` for unknown.
  Oldest pages go first, and the request names what was left out. An answer that
  needs a file it no longer has is told to read it again
  (`read_before_answering`).
- **Repair.** Where an answer is valid except for a finding's qualification, or a
  summary, title, description, tradeoff or question that is too long, only those
  texts are asked for, once, and the whole answer is validated again. A claim, a
  basis, a citation, a target, a blocker, a required result or an intent decides
  what an option permits: a mistake there asks for the whole answer.
  The `invalid_response` event has the reason and `correction_scope`.

[`example/performance`](example/performance/README.md) measures all of this on
fixed tasks.

### Reading a slow or stopped run

**Copy all for Copilot** in the top bar includes this bundle together with the project's code and messages. The bundle alone holds
only identifiers, fixed labels and numbers.

In Details, **Copy troubleshooting bundle** reads the selected turn and run's
existing event logs. A turn can route via an intake model call before it
dispatches a run. A read-only run can use another intake-role call to select
guidance. A change run typically alternates planning and implementation calls
with local inspection, staging and checks, then calls the independent reviewer.
The two activity sections number calls within their own log. Retries have
separate rows. For a run opened outside the dashboard, the same read-only
formatter accepts `bundle(run, run_directory=directory)` with an optional
`turn_directory` argument.

Read **Last recorded activity** with the run outcome. A call-start event marks
the start of a wait. An interrupted log ending there establishes only the last
observed step. The live task view already measures the current wait. The
history shows UTC event times at the writer's one-second resolution. Each
call's elapsed time comes from its adapter when supplied and includes wrapper
overhead. Check start and finish timestamps bracket the local check and its
snapshot. If an event log is missing or ends mid-write, the local `run.json`
fields `stage` and `updated` identify its most recent saved checkpoint. A
terminal checkpoint can contain only the outcome. No duration is assigned to
an unobserved interval.

Each call shows its recognized finish reason and any reported input, output
and total counts. Zero is a reported count. Missing values stay unavailable,
including a total when both component counts exist. The adapter's transport
status describes the call boundary. The engine can subsequently reject the
reply. A known length finish can establish output exhaustion even before any
visible answer. An incomplete reply without that signal has an uncertain
cause. A wrapper deadline, a process exit code and a provider HTTP status are
distinct evidence. HTTP 400 alone leaves the cause unknown, and 5xx alone
cannot establish deployment support. No retry decision follows from this
bundle. The new activity section includes only fixed labels, validated times
and numbers. Event logs and run records themselves remain private.

Each call's line also says where it stands in its role's request: the request
call number, its temporary-failure retry and its correction, and for an
implementation or review the candidate attempt it serves. It then gives the
context sent, in bytes, and the inspection pages it carried with their bytes,
so growth across a long inspection is visible. A call that failed temporarily
ends with what stopped it, the local deadline when one was reported, and the
engine's own elapsed time; a provider-reported failure is never shown as a
local deadline. These are counts and fixed codes from the `model_call` and
`temporary_failure` events; no prompt or reply text is logged for them.

### Offline answer comparison

The [offline quality benchmark](example/quality/README.md) runs a scripted
baseline across source investigation, screenshot critique and insufficient
evidence. Its manual collection template compares approved models and local
guidance revisions with fixed prompts, fixtures and comparable settings.
The local report includes the full answers and a blind pairwise judging
workflow. Quality ratings and verdicts are recorded separately from elapsed
time and provider-reported tokens. Synthetic results verify the comparison
tool's behavior. Collect actual comparisons separately on the approved host.

## Continuous repository pilot

Run from the RockFlow checkout. Substitute paths to the local clone, its test
interpreter and a working adapter configuration. Store the registration, run
artifacts and conversation in a private directory outside the project. Select a
local destination branch for built-in acceptance.

```sh
PILOT="$HOME/.rockflow/classifier-pilot"
mkdir -p "$PILOT"
python -m rockflow --config "$PILOT/project.json" register /path/to/application \
  --base main --python /path/to/project-venv/bin/python \
  --model-config /path/to/approved-adapter.json --suite unittest

python -m rockflow --session "$PILOT/chat" --config "$PILOT/project.json" talk \
  "Analysis only. Trace classification across the input parser, rules and display modules. Recommend three approaches and explain their tradeoffs."
python -m rockflow --session "$PILOT/chat" talk "Implement recommendation 2. Include a test for the reported defect."
python -m rockflow --session "$PILOT/chat" talk show
python -m rockflow --session "$PILOT/chat" talk "Explain what changed and whether the tests prove the issue was fixed."
python -m rockflow --session "$PILOT/chat" accept
```

`accept` previews the diff from the destination checkout. To accept it, pass
the full reviewed commit from the preview. The destination must be clean, on
the configured local branch and at a reviewed base. Git must be able to fast-forward
without overwriting ignored files. A completed candidate already has a local
commit before acceptance. RockFlow does not push.

```sh
python -m rockflow --session "$PILOT/chat" accept --commit FULL_REVIEWED_COMMIT
# In a later shell:
PILOT="$HOME/.rockflow/classifier-pilot"
python -m rockflow --session "$PILOT/chat" talk show
# For blocked or interrupted work, after resolving the reported cause:
python -m rockflow --session "$PILOT/chat" talk continue
```

A follow-up explanation inspects the reviewed commit and receives its recorded
checks, review and proof summary. An independent new objective can start with
`talk --new "objective"`. Use a tests-only request to restrict an ordinary
Python turn to test modules and files under `tests/`. Newly generated regression
checks protect test files present in each pinned baseline, including tests added
by an accepted candidate. Custom registrations retain their own protection
policy. For unrelated projects use distinct session directories.

### Observing explicit string examples

A direct fix request can state up to eight complete examples, such as
`Fix copper.parse("  Lime  ") to return "lime" and indigo.parse("  Plum  ") to return "plum".`
Two functions can share one example with `Fix copper.parse and indigo.parse: both should return "mint" for input " MINT ".`
The whole request must specify those examples. Additional requirements, ambiguous names and partial matches receive no credit on this path.
Ordinary formatting of the same examples is read the same way: Python single-quoted or typographic quotes,
code spans around the call and the expected value, `=>` or "so it returns", one closing full stop or
exclamation mark, and one example per line with optional list bullets. A bare function name without its module
and a request with any other text receive no credit on this path.

If intake asks which project contains the calls, the dashboard shows the exact examples with **Use these exact examples in this project**. This answers the first clarification on a fresh direct request. The choice binds the selected project, turn, question and original request. A typed reply or a later clarification can change the requirements. A clarification answer that consists only of the same examples again, in the request's example wording or as test text (bare `self.assertEqual(...)` lines or a direct unittest module, optionally in a fence marked `python` or unmarked, with only imports of unittest and the requested modules and an optional `unittest.main()` guard), keeps them. Such an answer may hold no comments, docstrings, other strings or assertion messages: Python ignores that text, but it can state another requirement; its exact text is part of the observation binding. Any other answer, including one that restates the examples beside other words or changes, drops or adds a call, input or expected value, does not. For an unregistered fix needing those measurements, RockFlow then stops before execution approval and asks for the complete revised request with `--new`.
The execution plan records these examples under `requested_calls`. Its `examples` list describes project-registered fixture cases.

The built-in local runner supports a visible, mandatory baseline check using the project interpreter's
`-m unittest discover`. RockFlow measures a new direct test method per example, or existing protected failing
methods when no tests were proposed. Each method directly compares a literal-string call to its expected string
with standard `self.assertEqual` (a literal failure message is allowed). The test module may also hold
docstrings, an `if __name__ == "__main__": unittest.main()` guard, `from unittest import TestCase`,
`__future__` imports and aliased imports of unittest and the requested modules; any other module-level code,
setup, helper or rebinding leaves the module uncredited. An approved edit to a protected expectation is still
offered only for the plain shape: one undecorated assertion with no message, in a `unittest.TestCase` class.
The implementation must be a tracked module-level function on both revisions
that returns a string literal, its argument, or a chain of supported built-in string transformations.
A source check admits that closed form so that setup or ambient state cannot supply the result.

The original full checks run normally. Explicit execution approval covers the displayed candidate and the
same test blobs over the pinned original. Only the two already-scheduled narrowed comparison runs use the
RockFlow-owned unittest observer, with the configured interpreter, timeout, scrubbed environment and temporary
snapshot. The observer watches the call's code location, immutable argument, actual return and the operands
entering the standard equality assertion. It never looks up and invokes an operation from request text.
Receipts travel separately from stdout. A complete inventory, a located original assertion failure and a
passing candidate test are still required. Accept shows the compared values after independent review.
The target moves only on separate acceptance.

This measures the stated examples within the local trusted-code runner's existing assumptions. Custom runners,
pytest, fixture-based or mutable inputs, composite assertions and other return forms need another supported
evidence path. Existing registered checks keep their policy. No observer is installed into the selected project.

### Automatic functional regression examples

RockFlow preflights the selected project's registration before the first dashboard message
and in the CLI registration preview. A generated unittest registration supports per-method
coverage comparison. For unattended changes, the owner registers a trusted, fixed local
unittest harness with a visible, mandatory baseline discovery check. Set `regression_cases`
to a tracked JSON file and `case_test_class` to its full unittest class name. To let the
same candidate change a data setting, declare its literal JSON string values once,
for example `"literal_choices": {"title_matching.json": ["literal", "words"]}`.
The paths must be readable and writable under the selected project policy. The harness
must treat input as data for one fixed local operation. The enum selects between
already reviewed behaviors. The owner must review that interpretation before registration.

The input and expected fields are text, and **Set up regression testing** writes a harness only for functions that take
text. For numbers and other values the owner writes the harness, which converts each row, as in
`self.assertEqual(double(int(row["input"])), int(row["expected"]))`. Such converted rows guard later changes but are not
proof of a fix: RockFlow cannot tell what they assert. In a project with a registration the proof can come from a named
test that asserts the value directly, as in `self.assertEqual(double(5), 10)`, and fails before and passes after. Give the
harness rows that pass on the original; a converted row that fails there leaves the fix unverified.
`scripts/smoke.py` holds a complete small harness and `example/smoke-project.json` its check. Without a registration, a
fix whose request states no complete [string example](#observing-explicit-string-examples) can be proven by the project's own
new test. It counts only when it is in a new test file, fails on the original at its own assertion (never through an error, a
helper or the program, and never when the test turns an error into a value: `except`, `suppress`, `hasattr`, `dir`, `vars`, or `getattr` with a
default), passes on the candidate, and the independent review confirms that it shows the request. The reviewer
receives `request_tests` and returns one `request_findings` row per test (`test`, `shows_request`, `evidence`); without a
confirmed row the fix stays unverified. Accept checks that confirmation again.

When the change is right but its own test does not show it (the test raised an error on the original, could not be
imported there, or passed there too), RockFlow asks the implementer once for a corrected test (`test_form` feedback). The
corrected candidate is another one: it needs its own approval, checks and review. When that does not settle it, the stop
says what the test lacks, and Continue takes up the same candidate (`evidence_blocker` code `test_form`). New data files
beside the tests (`.json`, `.csv` and similar) are given to both versions; a new helper module or a changed file is not.

A catalogue example is `{"id":"repeat_space","input":"blue  moon","expected":"Blue Moon"}`.
The harness exposes a method named `test_<id>` for each case. RockFlow validates
append-only case data (up to 128 cases, 256 characters per string and 64 KiB per file).
The normal change and selected-recommendation paths rerun configured checks at the exact
candidate and can compare the same literal example on original and changed behavior.
Existing failing registered cases can supply the comparison. The original project
branch changes only through explicit change acceptance. Future changes rerun the
accepted cases. Analysis can propose the case file in an option's targets; choosing
that option cannot widen its recorded scope.

All check dispatches require the pinned project snapshot, this check's approved literal
delta, or execution review tied to the exact candidate and checks. Source, helpers and
unknown inputs require review even when the write patterns list their paths. Generated
test code never runs unattended. An approval of a candidate and its comparison covers
the displayed diffs only. A revised candidate must meet the boundary again.

Before a candidate waits for that review, its run record gains `evidence_plan`: the
examples, changed tests or existing failures an approved run can compare, or `status`
`none` with the setup that is missing. `rockflow.case_data.evidence_statement` turns it
into the sentences the question and the dashboard show above the approval. A candidate
that replaces an earlier checked one records `test_review_supersedes` with that tree and
why it was replaced. A fix that stops for want of a comparison records `evidence_blocker`
with a stable `code` (`no_example_file`, `not_editable`, `unsupported_runner`,
`outside_selection` or `not_supplied`) beside the sentence. A host reads these fields;
none of them grants or widens an approval. A request worded as a feature that changes
existing Python source is asked once for a registered example as well. Its own evidence
rule is unchanged when the model supplies none.

For mandatory direct unittest discovery, RockFlow compares original and candidate
identities and outcomes, checks required changed methods actually ran, and flags changes
to existing assets in the known discovery directory. A known skip already on the original
remains visible. A previously passing method that disappears or starts skipping blocks
readiness. Tests with unrelated identities cannot replace it. Local check evidence uses
the complete UTF-8 stream up to 1 MiB; overflow, ambiguous identity or incomplete
inventories leave verification incomplete. The displayed log is shortened independently.
Custom check adapters must positively report `Result.output_complete` for identity
comparison. Mandatory pytest comparison is unsupported and blocks candidate verification.

Beside a measured suite, a project test file that no check ran holds the change back: it is kept, and nothing can be
accepted (`blocker.code` is `unrun_tests`, with the `files`). An optional check whose command covers such files is selected
by itself when its `applies_when` is empty or exactly `Every implementation change.`; one with another occasion never is, but the result names it. Without
one, the page offers a check for these files, tries it on the original, saves it only when it passes there, and checks the same
change again. It protects only the files it runs. A pytest check has to stay optional (`"always": false`). RockFlow reads the files
pytest ran from its progress lines (it adds `--verbosity=0` to a command that is not verbose; one that spreads its tests over
processes with `-n` names none unless it is verbose). When a selection or the project's own settings left tests out, that run
counts for no file. No button turns such tests on, as they can reach a live service: the owner sets up a check that selects them. A command
of the project's own counts for the test files and folders it names; `python -m` with another tool does not. Files that a hidden
check protects are counted and never named. A file whose tests a check found and all skipped is named in the result and holds
nothing back. Tests that a program makes while it runs or takes from another module, and
classes that no runner collects, cannot be read from a file.

Other custom check types can report their execution status without providing a
unittest inventory or automatic data-case proof.

Coverage is measured at method and registered-case granularity. A fixture loop within one
method can run fewer inputs with an unchanged identity. Put each required input in the
registered data harness or identify and protect its source under `protected_paths`.
Root discovery and custom commands cannot identify every helper or data dependency by
name. A green suite alone supplies no fail-before/pass-after evidence for a fix.

**Characterization and proof.** A direct change following a same-project
analysis carries its findings into planning, implementation and review. With
conventional Python test changes the reviewer must compare each identified
changed test with each prior finding and cite assertion evidence. A review that
labels an assertion as preserving a defect cannot approve it silently. If that
is the only objection, the pending question names the conflict. Describe a
correction or explicitly reply `keep characterization` for that candidate tree.
The classifications are model judgments; an inaccurate classification is still possible.

For direct unittest discovery, RockFlow builds a private Git index with the
candidate test modules on the original source tree. For each changed module
the check's own discovery would run, it then runs that check narrowed to the
module (`-p <file> -v`, same interpreter, directories and options) in
separate exports of that tree and the candidate. The check's
`protected_paths` (shown as `source_patterns`) do not limit which new tests are
compared. Results come from verbose status lines and from unittest's failure
listing, which names every failing test and subtest, so a method with several
failing `subTest` blocks counts once with its failure total. A baseline result
counts only as an assertion failure: any error in the same method, an import
error, a fixture error, a skip, or a run that is not a normal unittest exit
yields no proof. A failure also needs the output to attribute every error the
summary reports, so truncated output cannot hide an error.
`talk show` names changed test methods observed to fail on the original and
pass on the candidate, with failure counts, and the paired run counts. The
`proof_of_fix` summary keeps per-case statuses under `runs`, incomplete runs
under `incomplete`, and modules the selected discovery does not run under
`not_discovered`. The per-attempt `proof.comparisons` entries in `run.json`
retain the commands, trees, exits and output. The engine does not overlay
application code or test helpers to force an old version to run. Empty new
package markers may be needed for discovery. Relevance to the reported behavior
still needs independent review. Use trusted offline checks, temporary data and
mocked services; production isolation is a host responsibility.

The proof also records a `category`, inferred without any operator setting.
Request wording, including a selected recommendation, sets `request_intent`:
fix, refactor (for example "without changing behavior"), feature, or
unstated. Weekly repairs are fixes.
- `bug_fix`: fail-before/pass-after is expected. Status is `demonstrated` or
  `not_demonstrated`. A fix request keeps this bar even when its tests use new
  APIs, and is told to assert through an entry point the original already has.
- `new_feature`: the changed tests need an API the original source lacks. Both
  sides must agree: the baseline error names a missing import, attribute,
  module or keyword argument, and the candidate diff adds that definition
  outside test code. The tests involved must have no assertion failures. When
  every observed changed test is explained, status is `not_applicable`: no
  comparable baseline behavior exists.
- `refactor`: no fail-before is expected. `regression` records each baseline
  check's paired counts, and changed tests that pass on both appear under
  `pass_on_both`. Status is `not_applicable` only when nothing is unexplained.
  A refactor whose tests fail before and pass after keeps `demonstrated` and
  adds a warning that behavior changed.

`not_applicable` never counts as proof. Incomplete runs keep `not_demonstrated`.
Records written before categories existed display unchanged.

Candidate commits take their message from the implementer's summaries; no
extra model call is made. One summary becomes the subject. Several summaries,
from edit batches or corrections, are listed under the plan summary. The
truncated request is used only when no summary exists. The full request stays
in `run.json`, and the message is recorded as `commit_message`.

The installed `rockflow` command adds the RockFlow checkout root to the import
path, matching `python -m rockflow` run from the checkout. It never adds the
directory it runs in, which may be an untrusted application checkout. Install
private adapters as packages, keep them beside the RockFlow package, or use an
absolute file reference for environment providers.

**Model diagnostics and usage.** The subprocess adapter accepts either an
integer or a partial role map such as `"max_output_tokens": {"implement": 24000}`
in `model_options`. Without an explicit value for a role, RockFlow delegates
capacity selection to the approved runner. The serialized subprocess response
stays bounded by `max_response_bytes`. An implementer can stage multiple bounded edit batches using
`more_edits: true`; checks and review cover the final complete tree. Later batches
can inspect previously staged files without receiving their entire diff again.
The hard limits for a single reply, file and review diff still apply.

Runner envelopes may supply `limits` (`requests_remaining`, `tokens_remaining` and `reset_seconds`, whole numbers as the provider
reported them: nothing is sent to a spent connection until its limit starts again, if that is within `automatic_wait_seconds`),
`request_id` (letters, digits, `_` and `-` only), `status_code`, `retry_after` (seconds or HTTP date; also kept to for a temporary failure such as 503:
waited for up to 60 seconds, beyond that the run stops with its work and the earliest time to continue),
`finish_reason`, and `usage` containing input/output/total counts. Prompt and
completion aliases are recognized. `response_fields` supports alternate field
names. Missing counters stay unknown. `events.jsonl` records per-call metadata
and context byte counts. `talk show` displays run totals and the failed call’s
role, finish reason, output tokens, response length and masked excerpts when available.
Retries produce separately attributable run records. Rate limits pause for
operator continuation and an explicit future retry time is respected. Exhausted
quota requires restoring provider capacity. Malformed text diagnostics preserve
length and bounded punctuation-only excerpts. An apparent end-of-input error
is a truncation hypothesis. A provider length stop produces `output_limit`.
An invalid JSON reply with a normal finish reason is classified as malformed.

New runs and conversation turns accept changes to the built-in subprocess
adapter's output-token setting during recovery. The stored policy still binds
the repository, scopes, checks, model routing, runner and environment provider.
For pre-upgrade records with explicit token overrides, first continue with the
original settings. The resulting retry records carry the compatible fingerprint.
A failed model response at review keeps the recorded tree eligible for fresh
verification and review. A substantive block still requires correction.

Candidate explanations receive a scoped diff between the recorded base and
reviewed commit, including Git function context. When extended context is too
large the engine supplies the ordinary diff and requires a changed-file read.
Check results, prior summaries and review conclusions are labeled separately
in the model input.

**Project notes.** `talk show` prints the editable JSON path scoped to the
registration policy. It contains preferences, user decisions, rejected approaches,
known issues, verified facts and hypotheses. Clarification answers are not saved as
decisions: they settle one request and are kept only with that run, never in the notes
and never as `project_decisions` for later requests. Notes and conversation decision files
written by earlier versions may still hold such answers (under `user_decisions`, as
"question — answer"); they are read as before and never rewritten, so review them and
remove any that were not decisions. Recorded commits are facts
about specific runs; analysis findings are hypotheses, each with its finding number, its
kind ("assumption, not evidence" for an assumption) and its whole qualification, or a
marked cut when a qualification is too long for one note. Edit the notes directly for durable
preferences or design decisions. The newest entries are included within the model
context budget. Each list has room for 32 notes; prune it when full.

## Two-turn Python pilot

These POSIX shell commands run from the RockFlow checkout. Substitute the three
paths below. The adapter JSON selects the model adapter and its options (for a
subprocess adapter, its executable and per-role models). Use a trusted private
directory outside both Git repositories for configuration, sessions and logs.

```sh
APP=/absolute/path/to/application
PROJECT_PY=/absolute/path/to/application-venv/bin/python
MODEL_CONFIG=/absolute/path/to/approved-adapter.json
BASE=$(git -C "$APP" symbolic-ref --short HEAD)
PILOT=$(mktemp -d)
rf() { python -m rockflow --session "$PILOT/session" "$@"; }

cat > "$PILOT/checks.json" <<'JSON'
{"checks":[{
  "name":"regression", "kind":"behavioral", "always":true, "baseline":true,
  "argv":["{python}","-m","unittest","discover","-s","."],
  "purpose":"Verify existing invoice totals and the requested change through the public calculation function.",
  "applies_when":"Every implementation candidate.",
  "visibility":"visible",
  "failure_report":"Name the failing test, expected and actual values, and discovery count."
}]}
JSON
rf --config "$PILOT/tests.json" register "$APP" --base "$BASE" \
  --model-config "$MODEL_CONFIG" --python "$PROJECT_PY" --checks-from "$PILOT/checks.json" \
  --read '*.py' --read '*.md' --write 'tests/*.py'
rf --config "$PILOT/tests.json" talk --new \
  'Inspect invoice totals and characterize existing behavior. Add tests/__init__.py and standard-library tests under tests/. Use temporary databases and mock external services where needed.'
rf talk show
```

Replace the example behavior and file scopes with the pilot's actual ones.
With root unittest discovery on Python 3.9 the new tests directory needs an
`__init__.py`. A baseline can discover zero tests. Candidate verification
requires a passing suite. Only the configured test paths are writable on turn
one. For a repository with existing regressions and a custom check catalog,
list their exact paths under the check's `protected_paths`.

To inspect a local file, add both its read scope and its exact local name to
registration, for example `--read 'data/reference.db' --local-read 'data/reference.db'`.
Repeat for an approved untracked source or documentation file. The explorer
reads local UTF-8 text up to 500,000 bytes. Its SQLite reader opens a stationary
database in immutable read-only mode, shows schema and accepts a table name
for a bounded row sample. Close the database and checkpoint its WAL first.
SQLite inputs, including any sampled values, are visible to the selected model.
Use approved data and restrict the session/run stores accordingly.
Local references never enter the candidate export. Tests create their own
temporary data or use a host-supplied check wrapper. The local runner executes
trusted project code with the operating system permissions of its account.
Use the host's isolated runner if executing untrusted code.

After `talk show` reports **ready**, use its full candidate commit to inspect
and manually accept the tests. Run the merge in a clean checkout on the same
base branch. A diverged base requires a new candidate.

```sh
printf 'Reviewed tests candidate commit: '
read -r TEST_COMMIT
git -C "$APP" diff "$BASE" "$TEST_COMMIT"
# Run after accepting the displayed test changes:
test "$(git -C "$APP" symbolic-ref --short HEAD)" = "$BASE" && git -C "$APP" merge --ff-only "$TEST_COMMIT"
```

Register the accepted baseline for turn two. In this example `invoice.py` is
the application's flat source file. Replace it with the project paths approved
for this change. The generated unittest check protects existing test filenames
and files already under `tests/`, permits new tests, and runs baseline and
candidate suites. Customize its `purpose`, `applies_when` and `failure_report`
in the generated JSON before starting the turn when project-specific wording
is needed. Repeat any local reference options needed for this turn.

```sh
rf --config "$PILOT/change.json" register "$APP" --base "$BASE" \
  --model-config "$MODEL_CONFIG" --python "$PROJECT_PY" --suite unittest \
  --read '*.py' --read '*.md' --write invoice.py --write 'tests/*.py'
rf --config "$PILOT/change.json" talk --new \
  'Floor negative invoice totals at zero. Preserve the accepted tests, add a targeted test and report what was verified.'
rf talk show
```

Keep the base branch, interpreter paths, adapter, check arguments and scopes
under host control. The two registrations express different write policies.
A new turn pins the current accepted base. After a block, use `rf talk continue`
under the original policy. Recovery uses the latest **recorded** candidate
tree and its plan on a new isolated branch. Checks run again. Re-review must
return an ordered `assessments` array for prior finding IDs with a boolean
`resolved` and concrete `evidence` for each. An unchanged blocked tree cannot
be marked corrected. The operator can inspect dispositions with `rf talk show`.
A passing model assessment of a changed tree still needs meaningful regression
checks to establish the behavior.
