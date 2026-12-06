/* RockFlow Design Lab: the shared store.
   One store per page. The scenario (Running, Interrupted, Ready) and every answer live here,
   so the gallery, previews and pop-out windows all agree. view() derives everything a concept draws. */
(function (g) {
  'use strict';
  var RF = g.RF;
  var D = RF.data;

  var S = {
    scenario: 'running',
    frozen: false,
    version: 0,
    nextModel: D.run42.modelId,
    queuedSkills: {},
    answers: { running: {}, interrupted: {}, ready: {} },
    chatExtra: [],
    runningSince: 0,
    nowFn: function () { return (g.performance ? g.performance.now() : 0); }
  };
  D.skills.forEach(function (s) { S.queuedSkills[s.id] = !!s.appliedToRun; });

  var listeners = [];
  var tickers = [];
  var cache = null;
  var cacheKey = '';

  function bump() { S.version++; cache = null; }
  function emit() {
    var v = view();
    listeners.slice().forEach(function (fn) { try { fn(v); } catch (e) { if (g.console) console.error(e); } });
  }

  function elapsedFor(sc) {
    var base = D.scenarios[sc].elapsedMs;
    if (sc === 'running' && !S.frozen) return base + Math.max(0, S.nowFn() - S.runningSince);
    return base;
  }

  function stepsFor(sc) {
    return D.steps.map(function (s, i) {
      return { n: s.n, id: s.id, label: s.label, short: s.short, state: D.stepState[sc][i], note: D.stepNote[sc][i] };
    });
  }

  function diffFor(sc) {
    var phase = D.scenarios[sc].phase;
    var files = [];
    var planned = [];
    D.diffFiles.forEach(function (f) {
      var hunks = f.hunks.filter(function (h) { return h.phase <= phase; });
      if (!hunks.length) { planned.push({ path: f.path, status: f.status, kind: f.kind }); return; }
      var add = 0, del = 0;
      hunks.forEach(function (h) { add += h.add; del += h.del; });
      var allCount = f.hunks.length;
      files.push({ path: f.path, status: f.status, kind: f.kind, hunks: hunks, add: add, del: del, complete: hunks.length === allCount });
    });
    var tAdd = 0, tDel = 0;
    files.forEach(function (f) { tAdd += f.add; tDel += f.del; });
    var partial = files.some(function (f) { return !f.complete; }) || planned.length > 0;
    return { files: files, planned: planned, totals: { files: files.length, add: tAdd, del: tDel }, partial: partial,
      note: partial ? 'Partial. The run is still writing: ' + (planned.length + files.filter(function (f) { return !f.complete; }).length) + ' of ' + D.diffFiles.length + ' files are unfinished or not started.' : 'Complete. All ' + files.length + ' planned files are written.' };
  }

  function evidenceFor(sc) {
    var cl = D.checkList;
    var tests = cl.map(function (c) {
      var cand = sc === 'ready' ? 'pass' : (sc === 'interrupted' ? 'not_run' : 'pending');
      return { name: c.name, file: c.file, base: c.base, baseMessage: c.baseMessage || '', isNew: c.isNew, proof: !!c.proof, candidate: cand };
    });
    var checks = {
      base: { status: 'pass', passed: D.project.baseChecks, failed: 0, total: D.project.baseChecks, label: D.project.baseChecks + ' of ' + D.project.baseChecks + ' pass on main' },
      candidate: sc === 'ready' ? { status: 'pass', passed: 52, failed: 0, total: 52, label: '52 of 52 pass on the candidate' }
        : sc === 'interrupted' ? { status: 'not_run', passed: null, failed: null, total: 52, label: 'Not run. The run stopped while the checks were starting.' }
          : { status: 'pending', passed: null, failed: null, total: 52, label: 'Not run yet. Checks start at step 5.' }
    };
    var proof = {
      category: 'Bug fix', test: 'tests/test_rebook.py::test_rebook_when_next_sailing_full',
      before: { recorded: true, result: 'fail', detail: 'Fails on main with KeyError: \'standard\' at booking/rebook.py:24' },
      after: sc === 'ready' ? { recorded: true, result: 'pass', detail: 'Passes on the candidate' } : { recorded: false, result: 'unknown', detail: sc === 'interrupted' ? 'Not recorded. The checks never finished.' : 'Not recorded yet.' },
      status: sc === 'ready' ? 'demonstrated' : 'incomplete'
    };
    proof.statusLabel = sc === 'ready' ? 'Demonstrated' : 'Half recorded';
    var review = sc === 'ready'
      ? { status: 'pass_caveat', statusLabel: 'Passed with one caveat', reviewer: 'Quill-M', caveat: D.reviewer.caveat, findings: [] }
      : { status: 'not_started', statusLabel: 'Not started', reviewer: 'Quill-M', caveat: '', findings: [] };
    var behavior = {
      request: D.behavior.request,
      before: D.behavior.before,
      after: sc === 'ready' ? D.behavior.after : null,
      afterNote: sc === 'ready' ? '' : (sc === 'interrupted' ? 'Not recorded. The candidate was never exercised.' : 'Not recorded yet.')
    };
    var diff = diffFor(sc);
    var scope = { ok: true, label: diff.totals.files + ' of 6 planned files written, all inside booking/, tests/ and docs/' };
    var verdict = sc === 'ready' ? { tone: 'ok', text: 'Everything required is in. Safe to accept.' }
      : sc === 'interrupted' ? { tone: 'stop', text: 'Unverified. The checks and the review never ran.' }
        : { tone: 'live', text: 'In progress. There is nothing to accept yet.' };
    return { checks: checks, tests: tests, proof: proof, review: review, behavior: behavior, scope: scope, verdict: verdict, diff: diff,
      safety: { ok: true, label: sc === 'running' ? 'No network calls so far' : '0 network calls, 0 live writes recorded' } };
  }

  function metricsFor(sc) {
    var diff = diffFor(sc);
    var ms = elapsedFor(sc);
    var calls = { running: 9, interrupted: 14, ready: 21 }[sc];
    return [
      { key: 'elapsed', label: 'Elapsed', value: RF.fmt.clock(ms), available: true, live: sc === 'running', note: sc === 'running' ? 'Still counting' : (sc === 'interrupted' ? 'Stopped at the last heartbeat' : 'Final') },
      { key: 'modelCalls', label: 'Model calls', value: String(calls), available: true },
      { key: 'files', label: 'Files changed', value: String(diff.totals.files), available: true },
      { key: 'lines', label: 'Lines changed', value: RF.fmt.signed(diff.totals.add, diff.totals.del), available: true },
      { key: 'checkTime', label: 'Check time', value: sc === 'ready' ? '92 s' : null, available: sc === 'ready', reason: sc === 'running' ? 'The checks have not run yet.' : 'The checks never finished.' },
      { key: 'tokens', label: 'Tokens used', value: null, available: false, reason: 'This runner does not report token usage.' },
      { key: 'cost', label: 'Estimated cost', value: null, available: false, reason: 'Needs token usage, which this runner does not report.' },
      { key: 'coverage', label: 'Test coverage', value: null, available: false, reason: 'No coverage tool is configured for this project.' }
    ];
  }

  function decisionsFor(sc) {
    var a = S.answers[sc];
    var list = [D.decisionsByScenario[sc]].concat(D.otherDecisions).map(function (d, i) {
      var ans = a[d.id] || null;
      var opt = ans ? d.options.filter(function (o) { return o.id === ans; })[0] : null;
      return Object.assign({}, d, { primary: i === 0, answered: ans, answeredOption: opt || null, pending: !ans });
    });
    return list;
  }

  function skillsFor(sc) {
    return D.skills.map(function (s) {
      return { id: s.id, name: s.name, mono: s.mono, short: s.short, contributes: s.contributes, did: s.did[sc], applied: s.appliedToRun, queued: !!S.queuedSkills[s.id] };
    });
  }

  function modelsFor() {
    var active = D.models.filter(function (m) { return m.id === D.run42.modelId; })[0];
    var next = D.models.filter(function (m) { return m.id === S.nextModel; })[0];
    var reviewer = D.models.filter(function (m) { return m.id === D.run42.reviewerId; })[0];
    var changed = S.nextModel !== D.run42.modelId;
    return {
      list: D.models, active: active, next: next, reviewer: reviewer, changed: changed,
      note: changed ? 'Run #42 keeps ' + active.name + '. ' + next.name + ' applies from the next run.' : 'Run #42 uses ' + active.name + '. Pick another to use it from the next run.',
      reviewerRule: 'The reviewer is always a different model from the one that wrote the change.'
    };
  }

  function view() {
    var key = S.version + ':' + S.scenario + (S.scenario === 'running' && !S.frozen ? ':' + Math.floor(elapsedFor('running') / 1000) : '');
    if (cache && cacheKey === key) return cache;
    var sc = S.scenario;
    var meta = D.scenarios[sc];
    var accepted = sc === 'ready' && S.answers.ready['accept-candidate'] === 'accept';
    var steps = stepsFor(sc);
    var cur = steps[meta.stepNo - 1];
    var statusLabel = accepted ? 'Accepted (simulated)' : (sc === 'ready' ? 'Candidate ready' : meta.label);
    var sentence = {
      running: 'Step 4 of 7: writing booking/waitlist.py.',
      interrupted: 'Stopped at step 5 of 7: running the checks. The runner ended unexpectedly.',
      ready: accepted ? 'Accepted into main (simulated). Nothing was actually merged.' : 'All 7 steps done. Candidate is waiting for your decision.'
    }[sc];
    var lastRecorded = {
      running: { at: '06:42', text: 'waitlist.py: join() written.' },
      interrupted: { at: '09:48', text: 'Step 5 started at 09:08. The last heartbeat was at 09:48. No check result was recorded.' },
      ready: { at: '14:26', text: 'Candidate ready on branch rockflow/run-42-waitlist.' }
    }[sc];
    var evts = D.events.filter(function (e) { return e.t <= meta.tEnd; }).map(function (e) { return Object.assign({}, e, { at: RF.fmt.clock(e.t * 1000) }); });
    var decisions = decisionsFor(sc);
    var run = {
      id: 42, num: '#42', title: D.run42.title, request: D.run42.request, status: accepted ? 'accepted' : sc, statusLabel: statusLabel, tone: meta.tone, sentence: sentence,
      stepNo: meta.stepNo, stepsTotal: 7, step: cur, steps: steps, lastRecorded: lastRecorded, startedAt: D.run42.startedAt,
      elapsedMs: elapsedFor(sc), elapsedText: RF.fmt.clock(elapsedFor(sc)), clockRunning: sc === 'running' && !S.frozen,
      branch: D.run42.branch, commit: D.run42.commit, baseBranch: D.run42.baseBranch, baseCommit: D.run42.baseCommit,
      progress: sc === 'ready' ? 1 : (sc === 'running' ? 3.55 / 7 : 4.3 / 7), events: evts, model: D.models[0], reviewer: D.models[3],
      cause: sc === 'interrupted' ? 'The runner process ended unexpectedly. The cause was not recorded.' : ''
    };
    var older = Object.assign({}, D.run41, { tone: 'stop', steps: D.steps.map(function (s, i) { return { n: s.n, id: s.id, label: s.label, short: s.short, state: i < 2 ? 'done' : (i === 2 ? 'stopped' : 'notreached') }; }), elapsedText: RF.fmt.clock(D.run41.elapsedMs), model: D.models[1] });
    cache = {
      scenario: sc, scenarioLabel: meta.label, tone: meta.tone, frozen: S.frozen, version: S.version,
      project: D.project, brief: D.brief, notes: D.notes,
      files: D.repoFiles.map(function (f) {
        var diffF = diffFor(sc).files.filter(function (d) { return d.path === f.path; })[0];
        var planned = diffFor(sc).planned.filter(function (d) { return d.path === f.path; })[0];
        return { path: f.path, loc: f.loc, note: f.note || '', status: diffF ? diffF.status : (planned ? 'planned' : (f.path === 'booking/fares.py' ? 'older' : '')), add: diffF ? diffF.add : 0, del: diffF ? diffF.del : 0, isNew: !!f.isNew };
      }),
      models: modelsFor(), skills: skillsFor(sc), steps: steps, run: run, older: older,
      diff: diffFor(sc), evidence: evidenceFor(sc), metrics: metricsFor(sc),
      decisions: decisions, decision: decisions[0], pendingCount: decisions.filter(function (d) { return d.pending; }).length,
      chat: { messages: D.chatSeed.concat(D.chatByScenario[sc]).concat(S.chatExtra) }
    };
    cacheKey = key;
    return cache;
  }

  var store = {
    view: view,
    get scenario() { return S.scenario; },
    get frozen() { return S.frozen; },
    setFrozen: function (b) { S.frozen = !!b; bump(); emit(); },
    setScenario: function (sc) {
      if (!D.scenarios[sc] || sc === S.scenario) return;
      S.scenario = sc;
      S.runningSince = S.nowFn();
      S.chatExtra = [];
      bump(); emit();
    },
    pickModel: function (id) {
      var m = D.models.filter(function (x) { return x.id === id; })[0];
      if (!m) return { ok: false, reason: 'Unknown model.' };
      if (m.roles.indexOf('implement') < 0) return { ok: false, reason: m.name + ' is a review model. It cannot write the change, so the reviewer stays independent.' };
      S.nextModel = id; bump(); emit();
      return { ok: true, reason: id === D.run42.modelId ? 'Next run uses ' + m.name + ' as well.' : m.name + ' will be used from the next run. Run #42 is not affected.' };
    },
    toggleSkill: function (id) {
      var sk = D.skills.filter(function (x) { return x.id === id; })[0];
      if (!sk) return { ok: false, reason: 'Unknown skill.' };
      S.queuedSkills[id] = !S.queuedSkills[id]; bump(); emit();
      return { ok: true, queued: S.queuedSkills[id], reason: S.queuedSkills[id] ? sk.name + ' is queued for the next run. Run #42 keeps its current skills.' : sk.name + ' will be left out of the next run.' };
    },
    answer: function (decisionId, optionId) {
      var sc = S.scenario;
      var d = decisionsFor(sc).filter(function (x) { return x.id === decisionId; })[0];
      if (!d) return { ok: false, reason: 'Unknown decision.' };
      var o = d.options.filter(function (x) { return x.id === optionId; })[0];
      if (!o) return { ok: false, reason: 'Unknown option.' };
      S.answers[sc][decisionId] = optionId; bump(); emit();
      return { ok: true, reason: o.consequence, option: o };
    },
    clearAnswer: function (decisionId) { delete S.answers[S.scenario][decisionId]; bump(); emit(); },
    resetDemo: function () {
      S.answers = { running: {}, interrupted: {}, ready: {} }; S.chatExtra = []; S.nextModel = D.run42.modelId;
      D.skills.forEach(function (s) { S.queuedSkills[s.id] = !!s.appliedToRun; });
      S.runningSince = S.nowFn(); bump(); emit();
    },
    sendChat: function (text) {
      text = String(text || '').trim();
      if (!text) return;
      S.chatExtra.push({ who: 'you', at: 'now', text: text }); bump(); emit();
      var reply = D.chatReplies.filter(function (r) { return r.match.test(text); })[0];
      var delay = S.frozen ? 0 : 650;
      g.setTimeout(function () { S.chatExtra.push({ who: 'rockflow', at: 'now', text: reply.text, simulated: true }); bump(); emit(); }, delay);
    },
    subscribe: function (fn) {
      listeners.push(fn);
      return function () { listeners = listeners.filter(function (x) { return x !== fn; }); };
    },
    onTick: function (fn) {
      tickers.push(fn);
      return function () { tickers = tickers.filter(function (x) { return x !== fn; }); };
    },
    elapsedText: function () { return RF.fmt.clock(elapsedFor(S.scenario)); }
  };
  S.runningSince = S.nowFn();

  setInterval(function () {
    if (S.frozen || S.scenario !== 'running') return;
    tickers.slice().forEach(function (fn) { try { fn(); } catch (e) { /* ignore */ } });
  }, 1000);

  RF.store = store;
})(typeof window !== 'undefined' ? window : globalThis);
