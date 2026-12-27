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

from .core import Stop, load, number, object_keys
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


TURN_SECONDS = 30  # How long a check of several test files keeps its place while another project's check waits.


class _Turn:
    """The place of a running check. Between two of its test files it can let another project's check go first, so a
    short check does not wait for the whole of a long one."""

    def __init__(self, shared, waiting, ended):
        self._shared, self._waiting, self._ended = shared, waiting, ended
        self.held, self.waited, self._since = True, 0.0, shared._clock()

    def wanted(self):
        """Whether another check waits and this one has had its turn. Changing often would leave workers idle."""
        with self._shared._turn:
            return bool(self._shared._line["checks"]) and self._shared._clock() - self._since >= self._shared._turn_seconds

    def give(self):
        """Give the place up and wait in line for it again. Returns the seconds that took, which are not the check's."""
        began = self._shared._clock()
        self.held = False
        self._shared._leave("checks")
        self._shared._enter("checks", self._waiting, ended=self._ended)
        self.held, self._since = True, self._shared._clock()
        paused = self._since - began
        self.waited += paused
        return paused


class Capacity:
    def __init__(self, clock=time.monotonic, poll=1.0, turn_seconds=TURN_SECONDS):
        self._turn_seconds = turn_seconds
        self._turn = threading.Condition()
        self._clock, self._poll = clock, poll
        self._limits = dict(DEFAULTS)
        self._used = {"model_requests": 0, "checks": 0}
        self._line = {"model_requests": deque(), "checks": deque()}
        self._sent = deque()  # [when, tokens] of the requests of the last minute.

    def configure(self, limits):
        with self._turn:
            self._limits = dict(limits)
            self._turn.notify_all()

    def in_use(self):
        with self._turn:
            return dict(self._used)

    def _short(self, kind, tokens):
        """Which limit leaves no room now, or None."""
        if self._used[kind] >= self._limits[kind]:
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

    def _enter(self, kind, waiting, tokens=0, ended=None):
        """Wait for a place and take it. ended, when given, is asked about once a second and stops a wait nobody needs."""
        ticket, told, row = object(), None, None
        with self._turn:
            line = self._line[kind]
            line.append(ticket)
            try:
                while True:
                    if ended and ended():
                        raise Stop("This check is no longer needed.")
                    short = self._short(kind, tokens) if line[0] is ticket else kind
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
                self._used[kind] += 1
                if kind == "model_requests":
                    row = [self._clock(), tokens]
                    self._sent.append(row)
            finally:
                line.remove(ticket)
                self._turn.notify_all()
        try:
            if told is not None:
                waiting(None)
        except BaseException:
            self._leave(kind)
            raise
        return row

    def _leave(self, kind):
        with self._turn:
            self._used[kind] -= 1
            self._turn.notify_all()

    @contextmanager
    def model(self, request_bytes, waiting):
        """One model request of about this size. waiting(limit) is called once if it has to wait, then
        waiting(None) once it goes on."""
        row = self._enter("model_requests", waiting, request_bytes // BYTES_PER_TOKEN)
        try:
            yield _Request(self, row)
        finally:
            self._leave("model_requests")

    @contextmanager
    def check(self, waiting, ended=None):
        """One run of a local check, with all the parallel workers it may use. Yields its _Turn."""
        self._enter("checks", waiting, ended=ended)
        turn = _Turn(self, waiting, ended)
        try:
            yield turn
        finally:
            if turn.held:
                self._leave("checks")


SHARED = Capacity()
