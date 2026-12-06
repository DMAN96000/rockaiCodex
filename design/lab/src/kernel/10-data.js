/* RockFlow Design Lab: the one shared, fictional scenario.
   Project: "Tideline Ferry", a made-up booking service. All names, files, numbers and code are invented.
   Concepts never read this directly for display state; they read RF.store view(), which applies the scenario. */
(function (g) {
  'use strict';
  var RF = g.RF;

  /* ---------- models ---------- */
  var models = [
    { id: 'meridian-l', name: 'Meridian-L', size: 'Large', roles: ['implement', 'review'], speed: 2, depth: 5, context: '200k tokens', blurb: 'Careful and thorough. Best when a change touches several files.', pace: 'Expect 12 to 18 minutes for a change like this one.' },
    { id: 'meridian-s', name: 'Meridian-S', size: 'Small', roles: ['implement', 'review'], speed: 5, depth: 3, context: '100k tokens', blurb: 'Fast and light. Good for small, well-scoped edits.', pace: 'Expect 4 to 7 minutes for a change like this one.' },
    { id: 'ember-xl', name: 'Ember-XL', size: 'Extra large', roles: ['implement'], speed: 1, depth: 5, context: '1M tokens', blurb: 'Reads the whole repository at once. Slowest. Use it when missing context is the problem.', pace: 'Expect 20 minutes or more.' },
    { id: 'quill-m', name: 'Quill-M', size: 'Medium', roles: ['review'], speed: 3, depth: 4, context: '200k tokens', blurb: 'Tuned for review. Always a different model from the one that wrote the change.', pace: 'Reviews take 1 to 2 minutes.' }
  ];

  /* ---------- skills ---------- */
  var skills = [
    { id: 'minimal-diff', name: 'Minimal diff', mono: 'Md', appliedToRun: true,
      short: 'Keep the change small.',
      contributes: 'Edits only what the request needs. Leaves unrelated code, names and formatting alone, so the diff stays easy to review.',
      did: { running: 'So far: two files edited, one created. Left the seats_free naming alone.', interrupted: 'Six files touched. No renames, no reformatting. A tempting cleanup in fares.py was skipped.', ready: 'Six files touched. No renames, no reformatting. A tempting cleanup in fares.py was skipped.' } },
    { id: 'test-first', name: 'Test first', mono: 'Tf', appliedToRun: true,
      short: 'Write the failing test before the fix.',
      contributes: 'Writes a test that fails on main before any fix is written. That failure is the "before" half of the proof that the fix works.',
      did: { running: 'Wrote test_rebook_when_next_sailing_full first. It fails on main with KeyError.', interrupted: 'Wrote test_rebook_when_next_sailing_full first. It fails on main with KeyError. The "after" run never finished.', ready: 'Wrote test_rebook_when_next_sailing_full first. It fails on main and passes on the candidate.' } },
    { id: 'minor-units', name: 'Money in minor units', mono: 'Mu', appliedToRun: true,
      short: 'Fares stay in whole cents.',
      contributes: 'Project skill. Money is an integer number of cents everywhere. Blocks float arithmetic and rounding on fares.',
      did: { running: 'Rebooked fares go through fares.keep_original, which returns integer cents.', interrupted: 'Rebooked fares go through fares.keep_original, which returns integer cents. No float maths added.', ready: 'Rebooked fares go through fares.keep_original, which returns integer cents. No float maths added.' } },
    { id: 'no-side-effects', name: 'No external side effects', mono: 'Ns', appliedToRun: true,
      short: 'No email, network or live-data writes.',
      contributes: 'Safeguard. Keeps the run from sending messages, calling live services or writing to live data. Notifications stay stubbed.',
      did: { running: 'Waitlist events are recorded in memory only. No network calls so far.', interrupted: 'Waitlist events are recorded in memory only. No network calls recorded.', ready: 'Waitlist events are recorded in memory only. 0 network calls recorded during the run.' } },
    { id: 'docs-sync', name: 'Docs sync', mono: 'Ds', appliedToRun: true,
      short: 'Update the doc that owns the behavior.',
      contributes: 'When behavior changes, updates the page that documents it, so docs and code do not drift apart.',
      did: { running: 'Queued. docs/policies.md is updated at the end of the implementation step.', interrupted: 'Updated the Cancellations section of docs/policies.md.', ready: 'Updated the Cancellations section of docs/policies.md.' } },
    { id: 'release-note', name: 'Release note', mono: 'Rn', appliedToRun: false,
      short: 'Draft a one-line changelog entry.',
      contributes: 'Would add a line to CHANGELOG.md such as "Rebooking joins a waitlist when the next sailing is full."',
      did: { running: 'Not applied to this run.', interrupted: 'Not applied to this run.', ready: 'Not applied to this run.' } },
    { id: 'type-hints', name: 'Type hints on touched code', mono: 'Th', appliedToRun: false,
      short: 'Annotate the functions the change touches.',
      contributes: 'Would annotate rebook_after_cancellation and waitlist.join. Adds about six changed lines and nothing else.',
      did: { running: 'Not applied to this run.', interrupted: 'Not applied to this run.', ready: 'Not applied to this run.' } },
    { id: 'query-budget', name: 'Query budget', mono: 'Qb', appliedToRun: false,
      short: 'Flag database calls inside loops.',
      contributes: 'Would flag any database call made inside a loop. This change adds none, so it would pass without comment.',
      did: { running: 'Not applied to this run.', interrupted: 'Not applied to this run.', ready: 'Not applied to this run.' } }
  ];

  /* ---------- the seven steps of a run ---------- */
  var steps = [
    { n: 1, id: 'read', label: 'Read the request and the repository', short: 'Read' },
    { n: 2, id: 'plan', label: 'Plan and check scope', short: 'Plan' },
    { n: 3, id: 'test', label: 'Write the failing test first', short: 'Test' },
    { n: 4, id: 'implement', label: 'Implement the change', short: 'Implement' },
    { n: 5, id: 'checks', label: 'Run the project’s checks', short: 'Checks' },
    { n: 6, id: 'review', label: 'Independent review', short: 'Review' },
    { n: 7, id: 'candidate', label: 'Prepare the candidate', short: 'Candidate' }
  ];

  /* What each step shows, per scenario. state: done | current | stopped | pending | notreached */
  var stepState = {
    running: ['done', 'done', 'done', 'current', 'pending', 'pending', 'pending'],
    interrupted: ['done', 'done', 'done', 'done', 'stopped', 'notreached', 'notreached'],
    ready: ['done', 'done', 'done', 'done', 'done', 'done', 'done']
  };
  var stepNote = {
    running: ['Read 14 files', 'Plan covers 6 files. All inside project scope.', 'Test written. It fails on main, as expected.', 'Writing booking/waitlist.py', 'Waiting for step 4', 'Waiting for step 5', 'Waiting for step 6'],
    interrupted: ['Read 14 files', 'Plan covers 6 files. All inside project scope.', 'Test written. It fails on main, as expected.', '6 files written', 'Started at 09:08. No result was recorded.', 'Not reached', 'Not reached'],
    ready: ['Read 14 files', 'Plan covers 6 files. All inside project scope.', 'Test written. It fails on main, as expected.', '6 files written', '52 of 52 checks pass', 'Passed with one caveat', 'Branch rockflow/run-42-waitlist at c7d19ab']
  };

  var scenarios = {
    running: { id: 'running', label: 'Running', stepNo: 4, elapsedMs: 402000, tEnd: 402, phase: 1, tone: 'live' },
    interrupted: { id: 'interrupted', label: 'Interrupted', stepNo: 5, elapsedMs: 588000, tEnd: 588, phase: 2, tone: 'stop' },
    ready: { id: 'ready', label: 'Ready', stepNo: 7, elapsedMs: 866000, tEnd: 866, phase: 2, tone: 'ok' }
  };

  /* ---------- the recorded events of run #42 (t in seconds from start) ---------- */
  var events = [
    { t: 0, step: 1, kind: 'run', text: 'Run started. Request: rebooking crashes when the next sailing is full.' },
    { t: 9, step: 1, kind: 'read', text: 'Read 14 files in booking/ and tests/.' },
    { t: 31, step: 2, kind: 'plan', text: 'Plan drafted: change rebook.py, add waitlist.py, add tests, update one doc.' },
    { t: 48, step: 2, kind: 'plan', text: 'Plan checked against project scope. All 6 files are inside it.' },
    { t: 62, step: 2, kind: 'skill', text: 'Five skills applied to this run.' },
    { t: 118, step: 3, kind: 'test', text: 'Wrote tests/test_rebook.py::test_rebook_when_next_sailing_full.' },
    { t: 141, step: 3, kind: 'check', text: 'New test fails on main with KeyError. Recorded as the "before" half of the proof.' },
    { t: 168, step: 4, kind: 'edit', text: 'Started implementing. Editing booking/rebook.py.' },
    { t: 233, step: 4, kind: 'edit', text: 'rebook.py: next-sailing lookup can no longer raise.' },
    { t: 310, step: 4, kind: 'edit', text: 'rebook.py: full sailing now returns a waitlist position.' },
    { t: 372, step: 4, kind: 'file', text: 'Created booking/waitlist.py.' },
    { t: 402, step: 4, kind: 'edit', text: 'waitlist.py: join() written.' },
    { t: 455, step: 4, kind: 'edit', text: 'waitlist.py: position() and leave() written. Edited booking/events.py.' },
    { t: 502, step: 4, kind: 'edit', text: 'Updated docs/policies.md. Added tests/test_waitlist.py.' },
    { t: 531, step: 4, kind: 'step', text: 'Step 4 done. 6 files changed.' },
    { t: 548, step: 5, kind: 'check', text: 'Step 5 started: running the project checks (52 checks).' },
    { t: 588, step: 5, kind: 'beat', text: 'Last heartbeat from the runner.' },
    { t: 640, step: 5, kind: 'check', text: 'Checks finished: 52 pass, 0 fail.' },
    { t: 702, step: 6, kind: 'review', text: 'Independent review requested from Quill-M.' },
    { t: 776, step: 6, kind: 'review', text: 'Review passed with one caveat.' },
    { t: 812, step: 6, kind: 'proof', text: 'Proof of fix: the new test fails on main and passes on the candidate.' },
    { t: 866, step: 7, kind: 'ready', text: 'Candidate ready on branch rockflow/run-42-waitlist.' }
  ];

  /* ---------- the diff. phase 1 exists while Running, phase 2 is added by the time it is Interrupted or Ready ---------- */
  function L(kind, text) { return [kind, text]; }
  var diffFiles = [
    { path: 'booking/rebook.py', status: 'M', kind: 'source', hunks: [
      { id: 'rebook-0', phase: 1, start: 3, header: 'imports', skills: ['minimal-diff'], why: 'One import. Nothing else at the top of the file moved.',
        lines: [L(' ', 'from booking.models import Booking'), L(' ', 'from booking.results import RebookResult'), L('+', 'from booking import waitlist')] },
      { id: 'rebook-1', phase: 1, start: 21, header: 'def rebook_after_cancellation', skills: ['minimal-diff', 'test-first'], why: 'The crash. seats_free["standard"] raised KeyError when the cabin was full or missing. Found by the failing test.',
        lines: [L(' ', 'def rebook_after_cancellation(booking, sailings, fares):'), L(' ', '    """Move a traveler to the next sailing after theirs is cancelled."""'), L(' ', '    next_sailing = sailings.next_after(booking.sailing)'),
          L('-', '    seats = next_sailing.seats_free["standard"]'), L('+', '    if next_sailing is None:'), L('+', '        return RebookResult.no_sailing(booking)'), L('+', '    seats = next_sailing.seats_free.get(booking.cabin, 0)')] },
      { id: 'rebook-2', phase: 1, start: 27, header: 'def rebook_after_cancellation', skills: ['minor-units', 'minimal-diff'], why: 'A full sailing now returns a waitlist position. The fare is kept in integer cents.',
        lines: [L('-', '    booking.move_to(next_sailing, fare=booking.fare)'), L('-', '    return RebookResult.moved(booking, next_sailing)'),
          L('+', '    if seats >= booking.party_size:'), L('+', '        booking.move_to(next_sailing, fare=fares.keep_original(booking))'), L('+', '        return RebookResult.moved(booking, next_sailing)'),
          L('+', '    position = waitlist.join(next_sailing, booking)'), L('+', '    return RebookResult.waitlisted(booking, next_sailing, position)')] }
    ] },
    { path: 'booking/waitlist.py', status: 'A', kind: 'source', hunks: [
      { id: 'waitlist-1', phase: 1, start: 1, header: 'new file: join()', skills: ['no-side-effects', 'minimal-diff'], why: 'In-memory queue per sailing. No storage and no notifications, on purpose.',
        lines: [L('+', '"""A first-come waitlist for sailings that are full."""'), L('+', 'from collections import defaultdict'), L('+', ''), L('+', '_queues = defaultdict(list)'), L('+', ''), L('+', ''),
          L('+', 'def join(sailing, booking):'), L('+', '    """Add a booking to a sailing’s waitlist and return its 1-based position."""'), L('+', '    queue = _queues[sailing.id]'),
          L('+', '    if booking.id not in queue:'), L('+', '        queue.append(booking.id)'), L('+', '    return queue.index(booking.id) + 1')] },
      { id: 'waitlist-2', phase: 2, start: 13, header: 'new file: position(), leave()', skills: ['no-side-effects'], why: 'Lookup and removal. leave() returns the next booking in line so a caller can promote it later.',
        lines: [L('+', ''), L('+', ''), L('+', 'def position(sailing, booking):'), L('+', '    queue = _queues[sailing.id]'), L('+', '    return queue.index(booking.id) + 1 if booking.id in queue else None'), L('+', ''), L('+', ''),
          L('+', 'def leave(sailing, booking):'), L('+', '    """Remove a booking and return the next booking in line, if any."""'), L('+', '    queue = _queues[sailing.id]'), L('+', '    if booking.id in queue:'), L('+', '        queue.remove(booking.id)'), L('+', '    return queue[0] if queue else None')] }
    ] },
    { path: 'booking/events.py', status: 'M', kind: 'source', hunks: [
      { id: 'events-1', phase: 2, start: 18, header: 'class SailingCancelled', skills: ['minimal-diff'], why: 'One new event type so other code can react to a waitlist join later.',
        lines: [L(' ', 'class SailingCancelled(Event):'), L(' ', '    sailing_id: str'), L('+', ''), L('+', ''), L('+', 'class WaitlistJoined(Event):'), L('+', '    sailing_id: str'), L('+', '    booking_id: str'), L('+', '    position: int')] }
    ] },
    { path: 'tests/test_rebook.py', status: 'M', kind: 'test', hunks: [
      { id: 'trebook-1', phase: 1, start: 52, header: 'class RebookTests', skills: ['test-first'], why: 'Written before any fix. The first test is the one that fails on main.',
        lines: [L(' ', '    def test_rebook_moves_when_seats_free(self):'), L(' ', '        ...'), L('+', ''), L('+', '    def test_rebook_when_next_sailing_full(self):'), L('+', '        sailings = FakeSailings(next_free={"standard": 0})'),
          L('+', '        result = rebook_after_cancellation(self.booking, sailings, FakeFares())'), L('+', '        self.assertEqual(result.kind, "waitlisted")'), L('+', '        self.assertEqual(result.position, 1)'), L('+', ''),
          L('+', '    def test_rebook_no_next_sailing(self):'), L('+', '        result = rebook_after_cancellation(self.booking, FakeSailings(next=None), FakeFares())'), L('+', '        self.assertEqual(result.kind, "no_sailing")')] }
    ] },
    { path: 'tests/test_waitlist.py', status: 'A', kind: 'test', hunks: [
      { id: 'twait-1', phase: 2, start: 1, header: 'new file', skills: ['test-first', 'no-side-effects'], why: 'Pins the order rule: first in, first served. Uses a fake sailing, so nothing touches real data.',
        lines: [L('+', 'import unittest'), L('+', 'from booking import waitlist'), L('+', 'from tests.fakes import FakeBooking, FakeSailing'), L('+', ''), L('+', ''), L('+', 'class WaitlistTests(unittest.TestCase):'),
          L('+', '    def test_orders_by_join_time(self):'), L('+', '        sailing = FakeSailing("S-1530")'), L('+', '        first, second = FakeBooking("B1"), FakeBooking("B2")'),
          L('+', '        self.assertEqual(waitlist.join(sailing, first), 1)'), L('+', '        self.assertEqual(waitlist.join(sailing, second), 2)'), L('+', ''),
          L('+', '    def test_leave_returns_next_in_line(self):'), L('+', '        sailing = FakeSailing("S-1600")'), L('+', '        a, b = FakeBooking("B3"), FakeBooking("B4")'),
          L('+', '        waitlist.join(sailing, a)'), L('+', '        waitlist.join(sailing, b)'), L('+', '        self.assertEqual(waitlist.leave(sailing, a), "B4")')] }
    ] },
    { path: 'docs/policies.md', status: 'M', kind: 'doc', hunks: [
      { id: 'docs-1', phase: 2, start: 31, header: '## Cancellations', skills: ['docs-sync'], why: 'The policy page now says what travelers can expect when the next sailing is full.',
        lines: [L(' ', '## Cancellations'), L('-', 'If a sailing is cancelled, travelers can rebook onto the next sailing.'), L('+', 'If a sailing is cancelled, travelers can rebook onto the next sailing at their'), L('+', 'original fare. When that sailing is full they join its waitlist and keep their'), L('+', 'place in booking order. Nothing is refunded automatically.')] }
    ] }
  ];
  diffFiles.forEach(function (f) { f.hunks.forEach(function (h) {
    h.add = h.lines.filter(function (l) { return l[0] === '+'; }).length;
    h.del = h.lines.filter(function (l) { return l[0] === '-'; }).length;
  }); });

  /* ---------- repository tree (for file-first concepts) ---------- */
  var repoFiles = [
    { path: 'booking/__init__.py', loc: 12 }, { path: 'booking/fares.py', loc: 112 }, { path: 'booking/models.py', loc: 96 },
    { path: 'booking/sailings.py', loc: 88 }, { path: 'booking/rebook.py', loc: 64 }, { path: 'booking/waitlist.py', loc: 0, isNew: true },
    { path: 'booking/events.py', loc: 41 }, { path: 'booking/results.py', loc: 37 }, { path: 'booking/notify.py', loc: 58, note: 'Sends traveler messages in production. Stubbed in tests and in every run.' },
    { path: 'tests/conftest.py', loc: 30 }, { path: 'tests/test_fares.py', loc: 74 }, { path: 'tests/test_models.py', loc: 60 },
    { path: 'tests/test_rebook.py', loc: 88 }, { path: 'tests/test_waitlist.py', loc: 0, isNew: true }, { path: 'tests/test_events.py', loc: 35 },
    { path: 'docs/policies.md', loc: 54 }, { path: 'docs/api.md', loc: 80 }, { path: 'README.md', loc: 40 }
  ];

  /* ---------- project brief and notes ---------- */
  var brief = {
    goal: 'Keep travelers moving when a sailing is cancelled.',
    request: 'Rebooking a cancelled sailing crashes if the next sailing is full. Travelers see a 500 error. Put them on a waitlist instead.',
    constraints: ['Engine must not send email or write live data. Notifications stay stubbed.', 'Money stays in integer minor units (cents).', 'No new dependencies.'],
    conventions: ['Plain Python 3.9. Small functions.', 'Tests live in tests/test_<module>.py.', 'docs/policies.md owns the cancellation policy.'],
    done: ['Looking up the next sailing never raises.', 'A full sailing gives the traveler a waitlist position.', 'The fare does not change on rebooking.', 'Checks pass and an independent review passes.']
  };
  var notes = [
    { id: 'n1', kind: 'fact', text: 'Fares are stored as integer cents. float fares were removed in 2.3.', source: 'fares.py, tests/test_fares.py' },
    { id: 'n2', kind: 'fact', text: 'Cancellations arrive as SailingCancelled events from the scheduler.', source: 'booking/events.py' },
    { id: 'n3', kind: 'hypothesis', text: 'Ordering the waitlist by booking time is enough. Priority tiers may be needed for accessible-travel bookings.', source: 'Not verified. Ask the ops lead.' },
    { id: 'n4', kind: 'rejected', text: 'Per-sailing seat locks. They deadlocked the test harness and add a lock to every booking.', source: 'Decision, 3 runs ago' },
    { id: 'n5', kind: 'preference', text: 'Prefer small functions over new classes.', source: 'Stated in the brief' },
    { id: 'n6', kind: 'issue', text: 'tests/test_fares.py::test_rounding_dst fails once a year around the clock change.', source: 'Known issue, not caused by runs' }
  ];

  /* ---------- evidence ---------- */
  var checkList = [
    { name: 'test_rebook_moves_when_seats_free', file: 'tests/test_rebook.py', base: 'pass', isNew: false },
    { name: 'test_rebook_when_next_sailing_full', file: 'tests/test_rebook.py', base: 'fail', baseMessage: 'KeyError: \'standard\' at booking/rebook.py:24', isNew: true, proof: true },
    { name: 'test_rebook_no_next_sailing', file: 'tests/test_rebook.py', base: 'fail', baseMessage: 'AttributeError: \'NoneType\' has no attribute \'seats_free\'', isNew: true },
    { name: 'test_waitlist_orders_by_join_time', file: 'tests/test_waitlist.py', base: 'na', isNew: true },
    { name: 'test_waitlist_leave_returns_next_in_line', file: 'tests/test_waitlist.py', base: 'na', isNew: true },
    { name: 'test_fares_stay_in_minor_units', file: 'tests/test_fares.py', base: 'pass', isNew: false },
    { name: 'test_cancel_refund_total', file: 'tests/test_models.py', base: 'pass', isNew: false },
    { name: 'test_events_serialise', file: 'tests/test_events.py', base: 'pass', isNew: false }
  ];

  var behavior = {
    request: 'Booking TL-2291 (party of 2, standard cabin). The 14:30 sailing is cancelled. The 15:45 sailing has 1 standard seat free.',
    before: { label: 'On main', ok: false, headline: 'Something went wrong', lines: ['Error 500 while rebooking', 'KeyError: \'standard\'', 'The booking stays on the cancelled sailing.'] },
    after: { label: 'On the candidate', ok: true, headline: 'You’re on the waitlist', lines: ['The 15:45 sailing is full for a party of 2.', 'You are 1st on its waitlist.', 'Your fare is unchanged. Nothing is charged or refunded.'] }
  };

  /* ---------- runs ---------- */
  var run42 = { id: 42, num: '#42', title: 'Waitlist when the next sailing is full', request: brief.request, startedAt: '14:02', branch: 'rockflow/run-42-waitlist', commit: 'c7d19ab', baseBranch: 'main', baseCommit: 'a41c9e2', modelId: 'meridian-l', reviewerId: 'quill-m', plannedFiles: 6 };
  var run41 = {
    id: 41, num: '#41', title: 'Fare rounding in minor units', startedAt: 'Thursday 16:40', stoppedAgo: '2 days ago', status: 'interrupted', statusLabel: 'Interrupted',
    stepNo: 3, modelId: 'meridian-s', elapsedMs: 192000, branch: 'rockflow/run-41-fare-rounding',
    cause: 'The provider rate limit was reached. The retry time was not recorded.',
    lastRecorded: 'Step 3 · Write the failing test first · started 02:31, no result recorded',
    events: [
      { t: 0, text: 'Run started. Request: round fares in the currency’s minor units.' },
      { t: 12, text: 'Read 9 files in booking/.' },
      { t: 58, text: 'Plan drafted: change fares.py and tests/test_fares.py.' },
      { t: 95, text: 'Plan checked against project scope.' },
      { t: 151, text: 'Started writing tests/test_fares.py::test_round_fare_minor_units.' },
      { t: 192, text: 'Last heartbeat. Stopped by a provider rate limit.' }
    ],
    diff: { path: 'booking/fares.py', status: 'M', lines: [
      L(' ', 'def round_fare(amount_minor, currency):'), L('-', '    return round(amount * 100) / 100'), L('+', '    exponent = CURRENCY_EXPONENTS[currency]'), L('+', '    factor = 10 ** (2 - exponent)'), L('+', '    return (amount_minor // factor) * factor')] },
    evidence: 'No checks were recorded. The run stopped before step 5.'
  };
  run41.diff.add = run41.diff.lines.filter(function (l) { return l[0] === '+'; }).length;
  run41.diff.del = run41.diff.lines.filter(function (l) { return l[0] === '-'; }).length;

  /* ---------- decisions (the primary one depends on the scenario) ---------- */
  var decisionsByScenario = {
    running: { id: 'confirm-waitlist', priority: 'soon', blocking: false, due: 'Before review (step 6)',
      question: 'When the next sailing is full, should travelers join a waitlist or be offered a refund?',
      why: 'The run is assuming a waitlist and will keep going on that. Change it now and step 4 is re-planned. Confirm it and nothing changes.',
      options: [
        { id: 'waitlist', label: 'Waitlist', hint: 'Keep the fare. First come, first served.', recommended: true, consequence: 'Confirmed. The run continues unchanged.' },
        { id: 'refund', label: 'Offer a refund', hint: 'Needs a refund path that does not exist yet.', consequence: 'Simulated: step 4 would be re-planned and about 5 minutes added.' },
        { id: 'ask', label: 'Ask me at review', hint: 'Keeps the waitlist for now and asks again with the evidence in front of you.', consequence: 'Simulated: the question comes back at step 6.' }
      ] },
    interrupted: { id: 'resume-or-restart', priority: 'now', blocking: true, due: 'Needed to continue',
      question: 'Run #42 stopped while running the checks. Resume from step 5, or start again from the plan?',
      why: 'Everything up to step 4 is saved on the candidate branch: 6 files written. Only the checks were lost, and they take about 90 seconds.',
      options: [
        { id: 'resume', label: 'Resume from step 5', hint: 'Keeps the 6 written files and re-runs the checks.', recommended: true, consequence: 'Simulated: the run would restart at step 5 with the same model.' },
        { id: 'restart', label: 'Start again from the plan', hint: 'Throws away the 6 files. Costs about 8 more minutes.', consequence: 'Simulated: the candidate branch would be reset to main.' },
        { id: 'discard', label: 'Discard the run', hint: 'Deletes the candidate branch. Main is never touched.', consequence: 'Simulated: the run and its branch would be removed.' }
      ] },
    ready: { id: 'accept-candidate', priority: 'now', blocking: true, due: 'Needed to finish',
      question: 'Accept candidate rockflow/run-42-waitlist into main?',
      why: 'Checks pass, the independent review passed with one caveat, and main has not moved since the run started.',
      checklist: [
        { label: 'Checks', ok: true, detail: '52 of 52 pass' },
        { label: 'Proof of fix', ok: true, detail: 'Fails on main, passes on the candidate' },
        { label: 'Independent review', ok: true, detail: 'Passed. One caveat: waitlist order resets on restart.' },
        { label: 'Scope', ok: true, detail: '6 files, all inside booking/, tests/, docs/' },
        { label: 'Main unchanged', ok: true, detail: 'Still at a41c9e2' }
      ],
      options: [
        { id: 'accept', label: 'Accept into main', hint: 'Moves main from a41c9e2 to c7d19ab.', recommended: true, consequence: 'Accepted (simulated). In the real product main would now be at c7d19ab. Here nothing changed.' },
        { id: 'changes', label: 'Ask for changes', hint: 'Keeps the candidate and opens the conversation.', consequence: 'Simulated: the candidate stays open and the chat gets your request.' },
        { id: 'reject', label: 'Reject', hint: 'Deletes the candidate. Notes keep what was learned.', consequence: 'Rejected (simulated). The candidate would be deleted and a note saved.' }
      ] }
  };
  var otherDecisions = [
    { id: 'resume-41', priority: 'later', blocking: false, due: 'Whenever you like',
      question: 'Run #41 stopped two days ago with half a change to booking/fares.py. Resume it later, or discard it?',
      why: 'It is unrelated to #42 and touches a different file. Keeping it costs nothing.',
      options: [
        { id: 'park', label: 'Keep it parked', hint: 'Leave the partial diff where it is.', recommended: true, consequence: 'Parked. It stays in the run list.' },
        { id: 'resume', label: 'Resume after #42', hint: 'Queue it behind this run.', consequence: 'Simulated: #41 would be queued after #42.' },
        { id: 'discard', label: 'Discard it', hint: 'Deletes its branch.', consequence: 'Simulated: run #41 and its branch would be removed.' }
      ] },
    { id: 'save-note', priority: 'later', blocking: false, due: 'Optional',
      question: 'Save "per-sailing seat locks" as a rejected approach in the project notes?',
      why: 'The plan considered it and set it aside. A note stops a later run from trying it again.',
      options: [
        { id: 'save', label: 'Save the note', hint: 'Adds it under Rejected approaches.', recommended: true, consequence: 'Saved (simulated) to project notes.' },
        { id: 'skip', label: 'Skip', hint: 'Nothing is recorded.', consequence: 'Skipped.' }
      ] }
  ];

  /* ---------- chat ---------- */
  var chatSeed = [
    { who: 'you', at: '14:02', text: 'Rebooking a cancelled sailing crashes if the next sailing is full. Travelers see a 500. Can you put them on a waitlist instead?' },
    { who: 'rockflow', at: '14:02', text: 'Yes. I’ll guard the next-sailing lookup, add a small in-memory waitlist, and write the failing test first. Fares stay as they are and I won’t touch notifications.' }
  ];
  var chatByScenario = {
    running: [{ who: 'rockflow', at: '14:08', text: 'Writing the waitlist module now (step 4 of 7). One question, not blocking: waitlist or refund when the next sailing is full? I’m assuming a waitlist.' }],
    interrupted: [{ who: 'rockflow', at: '14:11', text: 'This run stopped while running the checks (step 5). Your work is saved on the candidate branch. Resume from step 5, or start again from the plan?' }],
    ready: [{ who: 'rockflow', at: '14:16', text: 'The candidate is ready. 52 of 52 checks pass and the review passed with one caveat: the waitlist resets when the service restarts. Nothing is on main yet.' }]
  };
  var chatReplies = [
    { match: /why|explain|how/i, text: 'Short version: the old code assumed a seat was always free in the "standard" cabin, so a full sailing raised KeyError. The candidate checks first and falls back to a waitlist. (Simulated reply. No model was called.)' },
    { match: /test|check|evidence|proof/i, text: 'The new test fails on main with KeyError and passes on the candidate. The evidence panel has the details. (Simulated reply. No model was called.)' },
    { match: /.*/, text: 'Noted. (Simulated reply. No model was called and nothing in the project changed.)' }
  ];

  RF.data = {
    project: { id: 'tideline-ferry', name: 'Tideline Ferry', tagline: 'Booking service for island ferry crossings', path: '~/projects/tideline-ferry', language: 'Python 3.9', baseBranch: 'main', baseCommit: 'a41c9e2', baseSubject: 'Use the return date for round-trip fares', checkCommand: 'python -m unittest', baseChecks: 41 },
    models: models, skills: skills, steps: steps, stepState: stepState, stepNote: stepNote, scenarios: scenarios, events: events,
    diffFiles: diffFiles, repoFiles: repoFiles, brief: brief, notes: notes, checkList: checkList, behavior: behavior,
    run42: run42, run41: run41, decisionsByScenario: decisionsByScenario, otherDecisions: otherDecisions,
    chatSeed: chatSeed, chatByScenario: chatByScenario, chatReplies: chatReplies,
    reviewer: { caveat: 'The waitlist is held in memory, so its order resets when the booking service restarts. That is acceptable here because the service restarts only during deploys, but a follow-up should persist it.', findings: [] }
  };
})(typeof window !== 'undefined' ? window : globalThis);
