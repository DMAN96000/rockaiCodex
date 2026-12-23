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

The commands exit 2 while a turn waits or has stopped; that is expected.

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

For the built-in adapters. A private adapter sets its own deadline option in
`$ADAPTER`; run `prepare` without `--implement-deadline` after each change.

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

## What a real model can change

The question, its reply and the start of the change do not depend on a model.
Planning and implementation do. If the model asks a question of its own, answer
it in scenario 1 with the same assertion; in scenario 2 give the same reply. If
it proposes no change or an unusable test, `check` prints `NOT MET` with the
recorded facts: start that scenario again with `--new`.

Report the `check` output only. Run records hold prompts' context and stay
private.
