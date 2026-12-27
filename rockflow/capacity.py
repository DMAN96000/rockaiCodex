"""What tasks running at the same time in one RockFlow process share: model requests and local checks.

Each has its own places, so a long check never keeps another project's model request waiting. A task that finds none free
waits in line and says so in its record; nothing is refused, restarted or lost. A place is held only while a request or a
check actually runs, never while RockFlow waits for an answer or an approval.

The limits are the owner's, in capacity.json in the dashboard home. Requests and tokens a minute are not limited unless
the owner states them: RockFlow never infers a provider's limits, and a rate limit the provider reports is still handled
where it always was. Only this process is counted: a command-line task or a second dashboard has places of its own.
"""
from collections import deque
from contextlib import contextmanager
import threading
import time

from .core import Stop, checkpoint, load, number, object_keys
from .model import BYTES_PER_TOKEN

# One check at a time by default: two suites at once compete for the same machine and can push each other past their limits.
DEFAULTS = {"projects": 2, "model_requests": 2, "checks": 1, "requests_per_minute": None, "tokens_per_minute": None}
RANGES = {"projects": (1, 2), "model_requests": (1, 8), "checks": (1, 4), "requests_per_minute": (1, 100000),
          "tokens_per_minute": (1, 1000000000)}
MINUTE = 60.0


def read(path):
    """The limits in capacity.json, or the defaults without one."""
    if not path.exists():
        return dict(DEFAULTS)
    try:
        data = object_keys(load(path), (), tuple(DEFAULTS))
    except (OSError, ValueError) as exc:
        raise Stop(f"capacity.json cannot be read: {exc}. Correct or remove {path}") from exc
    return dict(DEFAULTS, **{key: None if value is None and DEFAULTS[key] is None else
                             number(value, *RANGES[key], f"capacity.json {key}") for key, value in data.items()})


class _Request:
    def __init__(self, shared, row):
        self._shared, self._row = shared, row

    def used(self, tokens):
        """The tokens the provider reported replace the estimate. Without a report the estimate stands."""
        with self._shared._turn:
            self._row[1] = tokens
            self._shared._turn.notify_all()


class _Place:
    """A task's place, or its turn in the line for one. It exists before it is taken and names its thread, so whoever took
    it gives it back however it ends, and a thread that is gone holds nothing."""

    def __init__(self):
        self.thread, self.row = threading.current_thread(), None


TURN_SECONDS = 30  # How long a check of several test files keeps its place while another project's check waits.


class _Turn:
    """The place of a running check. Between two of its test files it can let another project's check go first, so a
    short check does not wait for the whole of a long one."""

    def __init__(self, shared, place, waiting, ended):
        self._shared, self._place, self._waiting, self._ended = shared, place, waiting, ended
        self.waited, self._since = 0.0, shared._clock()

    def wanted(self):
        """Whether another check waits and this one has had its turn. Changing often would leave workers idle."""
        with self._shared._turn:
            self._shared._forget("checks")
            return bool(self._shared._line["checks"]) and self._shared._clock() - self._since >= self._shared._turn_seconds

    def give(self):
        """Give the place up and wait in line for it again. Returns the seconds that took, which are not the check's."""
        began = self._shared._clock()
        self._shared._leave("checks", self._place)
        self._shared._enter("checks", self._place, self._waiting, ended=self._ended)
        self._since = self._shared._clock()
        paused = self._since - began
        self.waited += paused
        return paused


class Capacity:
    def __init__(self, clock=time.monotonic, poll=1.0, turn_seconds=TURN_SECONDS):
        self._turn_seconds = turn_seconds
        self._turn = threading.Condition()
        self._clock, self._poll = clock, poll
        self._limits = dict(DEFAULTS)
        self._held = {"model_requests": set(), "checks": set()}
        self._line = {"model_requests": deque(), "checks": deque()}
        self._sent = deque()  # [when, tokens] of the requests of the last minute.

    def configure(self, limits):
        with self._turn:
            self._limits = dict(limits)
            self._turn.notify_all()

    def in_use(self):
        with self._turn:
            for kind in self._held:
                self._forget(kind)
            return {kind: len(places) for kind, places in self._held.items()}

    def _forget(self, kind):
        """Take back what a thread that ended still held or waited for."""
        for places in (self._held[kind], self._line[kind]):
            for place in [place for place in places if not place.thread.is_alive()]:
                places.remove(place)

    def _short(self, kind, tokens):
        """Which limit leaves no room now, or None."""
        if len(self._held[kind]) >= self._limits[kind]:
            return kind
        if kind == "model_requests":
            while self._sent and self._sent[0][0] <= self._clock() - MINUTE:
                self._sent.popleft()
            limit = self._limits["requests_per_minute"]
            if limit and len(self._sent) >= limit:
                return "requests_per_minute"
            limit = self._limits["tokens_per_minute"]
            # One that alone exceeds the minute is sent once the minute is empty: waiting longer would never help.
            if limit and self._sent and sum(row[1] for row in self._sent) + tokens > limit:
                return "tokens_per_minute"
        return None

    def _enter(self, kind, place, waiting, tokens=0, ended=None):
        """Wait for a place and take it. ended, when given, is asked about once a second and stops a wait nobody needs.
        The caller leaves it again in every case, also when this is interrupted."""
        told = None
        with self._turn:
            line = self._line[kind]
            try:
                line.append(place)
                while True:
                    if ended and ended():
                        raise Stop("This check is no longer needed.")
                    checkpoint()
                    self._forget(kind)
                    short = self._short(kind, tokens) if line[0] is place else kind
                    if short is None:
                        break
                    if told is None:
                        told = short
                        # The record is written without the lock: it is a file, and others go on meanwhile.
                        self._turn.release()
                        try:
                            waiting(short)
                        finally:
                            self._turn.acquire()
                        continue
                    self._turn.wait(self._poll)
                if kind == "model_requests":
                    place.row = [self._clock(), tokens]
                    self._sent.append(place.row)
                self._held[kind].add(place)
            finally:
                if place in line:
                    line.remove(place)
                self._turn.notify_all()
        if told is not None:
            waiting(None)

    def _leave(self, kind, place):
        with self._turn:
            self._held[kind].discard(place)
            if place in self._line[kind]:
                self._line[kind].remove(place)
            self._turn.notify_all()

    @contextmanager
    def model(self, request_bytes, waiting):
        """One model request of about this size. waiting(limit) is called once if it has to wait, then
        waiting(None) once it goes on."""
        place = _Place()
        try:
            self._enter("model_requests", place, waiting, request_bytes // BYTES_PER_TOKEN)
            yield _Request(self, place.row)
        finally:
            self._leave("model_requests", place)

    @contextmanager
    def check(self, waiting, ended=None):
        """One run of a local check, with all the parallel workers it may use. Yields its _Turn."""
        place = _Place()
        try:
            self._enter("checks", place, waiting, ended=ended)
            yield _Turn(self, place, waiting, ended)
        finally:
            self._leave("checks", place)


SHARED = Capacity()
