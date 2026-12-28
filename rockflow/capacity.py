"""What tasks running at the same time in one RockFlow process share: model requests and local checks.

Each has its own places, so a long check never keeps another project's model request waiting. A task that finds none free
waits in line and says so in its record; nothing is refused, restarted or lost. A place is held only while a request or a
check actually runs, never while RockFlow waits for an answer or an approval.

The limits are the owner's, in capacity.json in the dashboard home. Requests and tokens a minute are not limited unless
the owner states them, and then pace what RockFlow sends: sizes are estimated before a call, so they are no guarantee that a
provider's quota is kept. RockFlow never infers a provider's limits. automatic_wait_seconds is how long a wait the provider
itself states may be for RockFlow to sit it out inside a run; a longer one stops the run with its work kept. While one task
waits so, the others that use the same model connection send nothing either: what counts as the same one is told
by rockflow.model.limit_source. Only this process is counted: a command-line task or a second dashboard has places of its own.
"""
from collections import deque
from contextlib import contextmanager
from functools import wraps
import threading
import time

from .core import Stop, checkpoint, load, number, object_keys, pause
from .model import BYTES_PER_TOKEN

# One check at a time by default: two suites at once compete for the same machine and can push each other past their limits.
DEFAULTS = {"projects": 2, "model_requests": 2, "checks": 1, "requests_per_minute": None, "tokens_per_minute": None,
            "automatic_wait_seconds": 60}
RANGES = {"projects": (1, 2), "model_requests": (1, 8), "checks": (1, 4), "requests_per_minute": (1, 100000),
          "tokens_per_minute": (1, 1000000000), "automatic_wait_seconds": (0, 300)}
PER_MODEL = ("requests_per_minute", "tokens_per_minute")  # Also for one model alone, by its name in Settings.
MINUTE = 60.0


def read(path):
    """The limits in capacity.json, or the defaults without one."""
    if not path.exists():
        return dict(DEFAULTS)
    try:
        data = object_keys(load(path), (), (*DEFAULTS, "per_model"))
        per_model = data.pop("per_model", {})
        if not isinstance(per_model, dict):
            raise ValueError("per_model names each model with its limits")
        per_model = {name: {key: number(value, *RANGES[key], f"capacity.json per_model {key}") for key, value in object_keys(
            limits, (), PER_MODEL).items()} for name, limits in per_model.items()}
    except (OSError, ValueError) as exc:
        raise Stop(f"capacity.json cannot be read: {exc}. Correct or remove {path}") from exc
    return dict(DEFAULTS, **{key: None if value is None and DEFAULTS[key] is None else
                             number(value, *RANGES[key], f"capacity.json {key}") for key, value in data.items()},
                **({"per_model": per_model} if per_model else {}))


def _alone(step):
    """A step of Capacity that holds its lock. However it is interrupted, the lock is free afterwards.

    A with statement does not promise that: newer Pythons have moments between two protected blocks that belong to
    neither. Here the lock is taken inside the block that frees it, and freed again if that was interrupted."""
    @wraps(step)
    def held(self, *args, **options):
        try:
            try:
                self._turn.acquire()
                return step(self, *args, **options)
            finally:
                self._free()
        finally:
            self._free()
    return held


class _Request:
    def __init__(self, shared, row):
        self._shared, self._row = shared, row

    def used(self, tokens):
        """The tokens the provider reported replace the estimate. Without a report the estimate stands."""
        self._shared._count(self._row, tokens)


class _Place:
    """A task's place, or its turn in the line for one. It exists before it is taken and names its thread, so whoever took
    it gives it back however it ends, and a thread that is gone holds nothing."""

    def __init__(self):
        self.thread, self.row, self.source, self.model = threading.current_thread(), None, None, None


APART = "apart"
TURN_SECONDS = 30  # How long a check of several test files keeps its place while another project's check waits.


class _Turn:
    """The place of a running check. Between two of its test files it can let another project's check go first, so a
    short check does not wait for the whole of a long one."""

    def __init__(self, shared, place, waiting, ended):
        self._shared, self._place, self._waiting, self._ended = shared, place, waiting, ended
        self.waited, self._since = 0.0, shared._clock()

    def wanted(self):
        """Whether another check waits and this one has had its turn. Changing often would leave workers idle."""
        return self._shared._clock() - self._since >= self._shared._turn_seconds and self._shared._awaited("checks")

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
        self._sent = deque()  # [when, tokens, model, source] of the requests of the last minute.
        self._left = {}  # Model connection to [until when, requests left, tokens left], as its provider reported.
        self._holds = {}  # Model connection to (until when nothing is sent to it, the thread that waits by itself).

    def _free(self):
        try:
            self._turn.release()
        except RuntimeError:  # Not held by this thread: it was given back already, or never taken.
            pass

    @_alone
    def configure(self, limits):
        self._limits = dict(limits)
        self._turn.notify_all()

    @_alone
    def limit(self, name):
        return self._limits[name]

    @_alone
    def hold(self, source, seconds):
        """The provider asked for this wait. The calling task waits by itself; every other one waits in model()."""
        until = self._clock() + seconds
        if until > self._holds.get(source, (0,))[0]:
            self._holds[source] = until, threading.current_thread()

    @_alone
    def reported(self, source, left):
        """What the provider said is left of its own limits, and in how many seconds they start again. Nothing is made up."""
        if left:
            self._left[source] = [self._clock() + left["reset_seconds"], left.get("requests_remaining"), left.get("tokens_remaining")]

    @_alone
    def _wait_for(self, place, tokens):
        return self._apart(place, tokens)

    def _apart(self, place, tokens):
        """(what a request waits for outside the line, how long at most) or None: others need not wait for that."""
        source = place.source
        until, thread = self._holds.get(source, (0, None))
        if until <= self._clock():
            self._holds.pop(source, None)
        elif thread is not threading.current_thread():
            return "provider_wait", until - self._clock()
        until, requests, room = self._left.get(source, (0, None, None))
        left = until - self._clock()
        if left <= 0:
            self._left.pop(source, None)
        elif left <= self._limits["automatic_wait_seconds"] and (requests == 0 or room is not None and tokens > room):
            return "provider_wait", left  # A longer wait is not RockFlow's to impose: the request goes, and its answer decides.
        same = self._limits.get("same_model") or {}
        for name in (place.model, *same.get(place.model, ())):  # Its own limit, and that of the same model under another name.
            limits = (self._limits.get("per_model") or {}).get(name)
            if limits and self._over(limits, tokens, lambda row: (
                    row[2] == name == place.model or row[3] == source and (row[2] == name or name in same.get(row[2], ())))):
                return "model_per_minute", self._poll
        return None

    def _spend(self, source, tokens):
        left = self._left.get(source)
        if left:
            left[1:] = [left[1] and left[1] - 1, None if left[2] is None else max(0, left[2] - tokens)]

    @_alone
    def in_use(self):
        for kind in self._held:
            self._forget(kind)
        return {kind: len(places) for kind, places in self._held.items()}

    @_alone
    def _awaited(self, kind):
        self._forget(kind)
        return bool(self._line[kind])

    @_alone
    def _count(self, row, tokens):
        row[1] = tokens
        self._turn.notify_all()

    def _forget(self, kind):
        """Take back what a thread that ended still held or waited for. Never the asking thread's own: an interruption
        inside is_alive() can leave a running thread marked as ended on Python 3.9."""
        for places in (self._held[kind], self._line[kind]):
            for place in [place for place in places if (
                    place.thread is not threading.current_thread() and not place.thread.is_alive())]:
                places.remove(place)

    def _short(self, kind, tokens):
        """Which limit leaves no room now, or None."""
        if len(self._held[kind]) >= self._limits[kind]:
            return kind
        if kind == "model_requests":
            return self._over(self._limits, tokens)
        return None

    def _over(self, limits, tokens, counts=None):
        """Which limit a minute has no room for this request, or None. counts: which of the requests sent count, or all."""
        while self._sent and self._sent[0][0] <= self._clock() - MINUTE:
            self._sent.popleft()
        sent = [row for row in self._sent if counts is None or counts(row)]
        if limits.get("requests_per_minute") and len(sent) >= limits["requests_per_minute"]:
            return "requests_per_minute"
        # One that alone exceeds the minute is sent once the minute is empty: waiting longer would never help.
        if limits.get("tokens_per_minute") and sent and sum(row[1] for row in sent) + tokens > limits["tokens_per_minute"]:
            return "tokens_per_minute"
        return None

    @_alone
    def _take(self, kind, place, tokens, ended, told):
        """Wait in line for a place and take it. Returns None then, the limit it waits for when nobody was told yet, or
        APART when its turn came and its provider or model has to be waited for first: it is out of the line then."""
        line = self._line[kind]
        if place not in line:
            line.append(place)
        while True:
            if ended and ended():
                raise Stop("This check is no longer needed.")
            checkpoint()
            self._forget(kind)
            short = self._short(kind, tokens) if line[0] is place else kind
            if short is None:
                break
            if not told:
                return short
            self._turn.wait(self._poll)
        if kind == "model_requests":
            if self._apart(place, tokens):  # Changed since it joined the line.
                line.remove(place)
                self._turn.notify_all()
                return APART
            self._spend(place.source, tokens)
            place.row = [self._clock(), tokens, place.model, place.source]
            self._sent.append(place.row)
        self._held[kind].add(place)
        line.remove(place)
        self._turn.notify_all()
        return None

    def _enter(self, kind, place, waiting, tokens=0, ended=None):
        """Wait for a place and take it. ended, when given, is asked about once a second and stops a wait nobody needs.
        The caller leaves it again in every case, also when this is interrupted."""
        told = self._take(kind, place, tokens, ended, False)
        if told not in (None, APART):
            waiting(told)  # Without the lock: the record is a file, and others go on meanwhile.
            told = self._take(kind, place, tokens, ended, True)
            waiting(None)
        return told is None

    @_alone
    def _leave(self, kind, place):
        """Give back a place or a turn in the line. Users ask twice, for the case that the first was interrupted."""
        self._held[kind].discard(place)
        if place in self._line[kind]:
            self._line[kind].remove(place)
        self._turn.notify_all()

    @contextmanager
    def model(self, request_bytes, waiting, source=None, name=None):
        """One model request of about this size. waiting(limit) is called once if it has to wait, then
        waiting(None) once it goes on. source names the model connection, for a wait its provider asked for.
        name is the model's own, for limits stated for it alone."""
        tokens = request_bytes // BYTES_PER_TOKEN
        place = _Place()
        place.source, place.model = source, name
        try:
            try:
                while True:
                    told = False
                    while True:  # Outside the line, where others would wait behind it.
                        wait = self._wait_for(place, tokens)
                        if not wait:
                            break
                        if not told:
                            waiting(wait[0])
                            told = True
                        pause(min(self._poll, wait[1]))
                    if told:
                        waiting(None)
                    if self._enter("model_requests", place, waiting, tokens):
                        break
                yield _Request(self, place.row)
            finally:
                self._leave("model_requests", place)
        finally:
            self._leave("model_requests", place)

    @contextmanager
    def check(self, waiting, ended=None):
        """One run of a local check, with all the parallel workers it may use. Yields its _Turn."""
        place = _Place()
        try:
            try:
                self._enter("checks", place, waiting, ended=ended)
                yield _Turn(self, place, waiting, ended)
            finally:
                self._leave("checks", place)
        finally:
            self._leave("checks", place)


SHARED = Capacity()
