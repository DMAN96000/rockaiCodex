/* RockFlow Design Lab: core namespace, concept registry, small utilities.
   Everything here is synthetic and offline. Nothing calls a model or changes a project. */
(function (g) {
  'use strict';
  var RF = g.RF = g.RF || {};
  RF.version = '1';

  RF.families = [
    { id: 'expand', n: 1, name: 'Expandable workspaces', blurb: 'Click a module and it grows while the others shrink or dock. Each concept has its own rule for what stays visible and how you get back.' },
    { id: 'popout', n: 2, name: 'Pop-out workspaces', blurb: 'Keep two things open at once: a real second window, floating inspectors, peek and latch, tear-off tabs.' },
    { id: 'workbench', n: 3, name: 'Project workbenches', blurb: 'The brief, the files or the decision queue is the surface you work on. No transcript in the middle.' },
    { id: 'desk', n: 4, name: 'Run and review desks', blurb: 'The run, the result or the before and after is the main surface.' },
    { id: 'wild', n: 5, name: 'Wildcards', blurb: 'Strange but usable. The metaphor changes how the modules behave, not only how they look.' }
  ];
  RF.MODULE_KEYS = ['chat', 'model', 'skills', 'project', 'run', 'evidence', 'decisions'];
  RF.MODULE_LABELS = { chat: 'Chat', model: 'Model', skills: 'Skills', project: 'Project', run: 'Active run', evidence: 'Results and evidence', decisions: 'Decisions' };

  RF.concepts = [];
  RF.byId = {};
  RF.registerErrors = [];

  var REQUIRED = ['id', 'n', 'family', 'name', 'oneLine', 'howItWorks', 'tryThis', 'bestFor', 'tradeoff', 'visual', 'accent', 'modules', 'css', 'mount'];

  RF.register = function (def) {
    var problems = [];
    REQUIRED.forEach(function (k) { if (def[k] === undefined || def[k] === null || def[k] === '') problems.push('missing ' + k); });
    if (def.family && !RF.families.some(function (f) { return f.id === def.family; })) problems.push('unknown family ' + def.family);
    if (def.modules) RF.MODULE_KEYS.forEach(function (k) { if (!def.modules[k]) problems.push('modules.' + k + ' missing'); });
    if (def.tryThis && (!Array.isArray(def.tryThis) || def.tryThis.length < 3)) problems.push('tryThis needs 3 or more entries');
    if (def.oneLine && def.oneLine.length > 140) problems.push('oneLine is over 140 characters');
    if (problems.length) {
      var err = { id: def.id || '?', problems: problems };
      RF.registerErrors.push(err);
      if (g.console) console.error('[RF.register] ' + err.id + ': ' + problems.join('; '));
      return;
    }
    RF.concepts.push(def);
    RF.concepts.sort(function (a, b) { return a.n - b.n; });
    RF.byId[def.id] = def;
  };

  RF.esc = function (s) {
    return String(s === undefined || s === null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };

  RF.clamp = function (v, lo, hi) { return Math.max(lo, Math.min(hi, v)); };

  RF.copy = {
    sim: 'Simulation only. Nothing was merged, saved or sent.',
    simShort: 'Simulated',
    popoutReal: 'Real second browser window',
    popoutFallback: 'In-app window (simulated). This browser blocked a second window.',
    unavailable: 'Not available'
  };

  RF.fmt = {
    clock: function (ms) {
      var s = Math.max(0, Math.floor(ms / 1000));
      var m = Math.floor(s / 60);
      var r = s % 60;
      return (m < 10 ? '0' : '') + m + ':' + (r < 10 ? '0' : '') + r;
    },
    duration: function (ms) {
      var s = Math.max(0, Math.floor(ms / 1000));
      var m = Math.floor(s / 60);
      var r = s % 60;
      return m + 'm ' + (r < 10 ? '0' : '') + r + 's';
    },
    signed: function (add, del) { return '+' + add + ' −' + del; }
  };
})(typeof window !== 'undefined' ? window : globalThis);
