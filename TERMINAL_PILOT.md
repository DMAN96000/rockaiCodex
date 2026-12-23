# Terminal pilot: deadlines, recovery and clarification

A disposable check of a real, configured model adapter on a fictional project
(`labels.tidy`). It uses the terminal only, writes only under
`SCRATCH/labels-pilot/`, and never accepts or pushes. The scratch directory can
be new or one used before: an unchanged fixture is reused with its sessions, a
changed one is left alone and a new one is made beside it. Nothing is deleted.

You need: this branch checked out, Python 3.9 or later, Git 2.25.1 or later,
and a private JSON file with `adapter` and `model_options`. An existing project
config works: only those two keys are read. Set the first three lines.

```bash
cd /path/to/this/checkout
PY=python3; SCRATCH="$HOME/rockflow-scratch"; ADAPTER=/private/adapter.json
"$PY" -m unittest discover -s tests -p "test_labels_pilot.py" &&
"$PY" -m example.labels_pilot prepare --workspace "$SCRATCH" --adapter-config "$ADAPTER"
```

`prepare` prints `Config:` and the exact commands of each scenario. If it did
not print `nursery.json`, use the name it printed here:

```bash
CONFIG="$SCRATCH/labels-pilot/nursery.json"
turn()  { "$PY" -m rockflow --config "$CONFIG" --session "$SCRATCH/labels-pilot/sessions/$1" talk "${@:2}"; }
check() { "$PY" -m example.labels_pilot check "$1" --config "$CONFIG"; }
REQUEST='Fix labels.tidy(" Fern ") to return "fern".'
EXACT="self.assertEqual(labels.tidy(' Fern '), 'fern')"
```

The `turn` commands exit 2 while a turn waits or has stopped; that is expected.

`check` reads the conversation's record and the run's. It exits 0 for `MET`, 1
for `NOT MET`, and 2 for `INCONCLUSIVE`: the scenario was not exercised, so the
record proves nothing either way. That is the result when the request was not
started with `--new --confirm-example`, the reply is not the scenario's own,
the run is not finished or waits for your approval, tests were skipped, or a
deadline stopped another stage. The line above the result says which.

## 1. The exact assertion keeps its eligibility

```bash
turn exact --new --confirm-example "$REQUEST"
turn exact "$EXACT"
```

The first command asks the fixed question without a model call. The second
plans and implements, then shows a diff and an approval sentence for one exact
tree. Read the diff, then type that sentence yourself:

```bash
turn exact "Run reviewed tests RUN_ID TREE"
check exact
```

Expect `exact: MET`: `ready`, `requested_examples_demonstrated`, at least one
review call, `main` unchanged. Do not run `accept`; it would end the fixture's
reuse.

## 2. An added requirement ends it

```bash
turn extra --new --confirm-example "$REQUEST"
turn extra "$EXACT"$'\nAlso collapse inner spaces.'
check extra
```

Expect `extra: MET`: blocked as `unverified_fix`, with no approval offered and
no review call.

## 3. A deadline stops once, and the turn continues after it is raised

For the built-in adapters only. For a private adapter see
[below](#a-private-adapters-deadline).

```bash
"$PY" -m example.labels_pilot prepare --workspace "$SCRATCH" --adapter-config "$ADAPTER" --implement-deadline 1
turn deadline --new --confirm-example "$REQUEST"
turn deadline "$EXACT"
check deadline
"$PY" -m example.labels_pilot prepare --workspace "$SCRATCH" --adapter-config "$ADAPTER"
turn deadline continue
```

Expect `deadline: MET` with one `implement timeout deadline` row, and after
`continue` an approval question without another planning call. One second
normally stops the first implementation call, before it has read anything. To
see its reads recovered, repeat with a deadline just above one call's usual
time, then look for `deadline_reads_recovered` in the new run's `events.jsonl`.

### A private adapter's deadline

RockFlow cannot tell a deadline from any other option of a private adapter, so
changing one is a changed model connection: `continue` is refused for every turn
and run recorded under the old value, including one that waits for an approval.
This is deliberate and has no override. Use another scratch directory for this
scenario, so the other two keep their connection. Then:

1. Set the short implementation deadline with the adapter's own option in
   `$ADAPTER`, run `prepare` without `--implement-deadline`, run the scenario,
   and `check deadline`. The adapter must report `"category": "timeout"` for it;
   otherwise the call is retried and the result is not `MET`.
2. To go on with a longer deadline, set it, run `prepare` again and start over
   with `turn deadline --new --confirm-example "$REQUEST"`. The request is
   planned again and nothing of the stopped run is reused.
3. To exercise recovery of the same turn, leave the option unchanged and run
   `turn deadline continue`. It keeps the plan, but it can only finish if the
   call now ends within that same deadline.

## What a real model can change

The question, its reply and the start of the change do not depend on a model.
Planning and implementation do. If the model asks a question of its own, answer
it in scenario 1 with the same assertion; in scenario 2 give the same reply. If
it proposes no change or an unusable test, `check` prints `NOT MET` with the
recorded facts: start that scenario again with `--new --confirm-example`.

Report the `check` output only. Run records hold prompts' context and stay
private.
