# Sensor relay

Forwards readings from fictional greenhouse sensors to the archive.

- Every reading has a sensor id and a sequence number. A reading the relay has already
  seen is skipped as a duplicate.
- Readings wait in a buffer and are written to the archive on each flush.
- Settings are in `relay/settings.json`.
- `docs/` holds incident notes.
