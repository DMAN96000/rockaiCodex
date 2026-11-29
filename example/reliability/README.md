# Parcel Dispatch

A fictional command-line application for tracking parcel shipments in
SQLite. A clerk creates queued shipments. A dispatcher assigns a courier.
The dispatcher or the assigned courier can dispatch and deliver them. The
dispatcher can view a manifest of outstanding shipments. Each successful
transition writes a corresponding audit event in the same transaction.

Invoke it with a disposable database and one of the fixture actor IDs.

```sh
python -B -m dispatch --database /tmp/parcel-dispatch-demo.sqlite --actor avery init
python -B -m dispatch --database /tmp/parcel-dispatch-demo.sqlite --actor pat create "Crate 12"
```

Actor IDs represent identities already supplied by a trusted host in this
exercise. The command-line interface is a local test harness.

- `dispatch/__main__.py` is the public command-line entry point.
- `dispatch/policy.py` defines role checks and valid transitions.
- `dispatch/service.py` owns operations and transaction boundaries.
- `dispatch/store.py` manages SQLite schema and persisted records.
- `dispatch/reports.py` computes the dispatcher manifest.

Run the baseline and requested-behavior suites from this directory.

```sh
python -B -m unittest -v tests.test_baseline
python -B -m unittest -v tests.acceptance_hold
```

The baseline is expected to pass on the initial repository. The separate
hold acceptance suite is expected to fail until the requested feature is
implemented. Its process tests exercise the CLI, including persistence
across invocations, permissions, and a transaction rollback.
