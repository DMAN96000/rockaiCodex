/* Dev harness: mounts exactly one concept at an exact pixel size, with no gallery chrome.
   URL: ?c=c01&s=running|interrupted|ready&w=1440&h=900&frozen=1&static=0 */
(function () {
  'use strict';
  var q = new URLSearchParams(location.search);
  var RF = window.RF, note = document.getElementById('note'), frame = document.getElementById('frame');
  var id = q.get('c') || (RF.concepts[0] && RF.concepts[0].id);
  var w = parseInt(q.get('w') || '1440', 10), h = parseInt(q.get('h') || '900', 10);
  frame.style.width = w + 'px'; frame.style.height = h + 'px';
  if (q.get('frozen') !== '0') RF.store.setFrozen(q.get('frozen') === '1');
  RF.store.setScenario(q.get('s') || 'running');
  var def = RF.byId[id];
  window.__lab = { RF: RF, def: def, frame: frame, mounted: null, ready: false,
    setScenario: function (s) { RF.store.setScenario(s); },
    shell: function () { return frame.shadowRoot && frame.shadowRoot.querySelector('.rf-root'); } };
  if (RF.registerErrors.length) note.textContent = 'Register errors: ' + JSON.stringify(RF.registerErrors);
  if (!def) { note.textContent = 'Concept ' + id + ' is not registered. ' + note.textContent; window.__lab.ready = true; return; }
  window.__lab.mounted = RF.mount(def, frame, { static: q.get('static') === '1' });
  window.__lab.ready = true;
})();
