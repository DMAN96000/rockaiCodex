"""Buffer sensor readings and flush them to the archive."""
import json
from pathlib import Path

SETTINGS = json.loads((Path(__file__).parent / "settings.json").read_text(encoding="utf-8"))


class Relay:
    def __init__(self, archive, buffer_limit=None):
        self.archive = archive
        self.buffer_limit = SETTINGS["buffer_limit"] if buffer_limit is None else buffer_limit
        self.seen = set()
        self.buffer = []

    def accept(self, sensor, seq, value):
        key = sensor + str(seq)
        if key in self.seen:
            return "duplicate"
        self.seen.add(key)
        if len(self.buffer) >= self.buffer_limit:
            self.buffer.pop(0)
        self.buffer.append((sensor, seq, value))
        return "buffered"

    def flush(self):
        self.archive.extend(self.buffer)
        self.buffer = []
