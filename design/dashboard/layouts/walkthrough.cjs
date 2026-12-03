/* Optional browser walkthrough for the layout prototype. Not part of the engine or its tests.
 *
 *   node design/dashboard/layouts/walkthrough.cjs [OUT_DIR] [--shots]
 *
 * Needs Playwright with Chromium (the engine does not). Drives each layout with real clicks at a desktop
 * width and at a narrow 700 px viewport, counts clicks, and checks the behaviours the prototype claims.
 * It never leaves the page and never touches RockFlow: every state is simulated inside index.html.
 */
const {chromium} = require('playwright');
const path = require('path');
const os = require('os');
const fs = require('fs');

const URL = 'file://' + (process.env.LAYOUT_FILE ? path.resolve(process.env.LAYOUT_FILE) : path.resolve(__dirname, 'index.html'));   // LAYOUT_FILE: test a modified copy
const ONLY = process.env.ONLY || '';   // e.g. ONLY=a:desktop limits the main journeys to one layout and width
const OUT = process.argv[2] && !process.argv[2].startsWith('--') ? process.argv[2] : path.join(os.tmpdir(), 'rockflow-layout-walkthrough');
const SHOTS = process.argv.includes('--shots');
fs.mkdirSync(OUT, {recursive: true});

const results = [];
const check = (name, ok, detail) => { results.push({name, ok: !!ok, detail: detail === undefined ? '' : String(detail)}); if (!ok) console.log('  FAIL', name, detail === undefined ? '' : detail); };
const NAMES = {a: 'A sidebar', b: 'B command bar', c: 'C run panel'};

async function state(page, fn, arg) { return page.evaluate(`(${fn.toString()})(window.__rf.state, ${JSON.stringify(arg === undefined ? null : arg)})`); }
async function inView(page, loc) {
  const box = await loc.boundingBox(), vp = page.viewportSize();
  return !!box && box.x >= -1 && box.y >= -1 && box.x + box.width <= vp.width + 1 && box.y + box.height <= vp.height + 1 && box.width > 0 && box.height > 0;
}
async function load(page, layout, narrow) {
  await page.goto(URL + '#layout=' + layout + (narrow ? '&narrow=1' : ''));
  await page.reload();
  await page.waitForSelector('#app *');
  await page.waitForTimeout(120);
}

/* A click the way a person does it, counted twice: here and by the prototype's own counter. */
function counter(page) {
  const log = [];
  return {
    log,
    async click(loc, label) { await loc.click({timeout: 4000}); log.push(label); },
    async inPage() { return page.evaluate('window.__rf.clicks.length'); },
  };
}

async function journey(browser, layout, width, height, tag) {
  const ctx = await browser.newContext({viewport: {width, height}, deviceScaleFactor: 1});
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', m => { if (['error', 'warning'].includes(m.type())) errors.push(m.text()); });
  page.on('pageerror', e => errors.push('pageerror: ' + e.message));
  const T = `${NAMES[layout]} @${tag}`;
  const c = counter(page);
  let total = 0;
  await load(page, layout, false);
  await page.click('[data-h="zero"]');

  // landing: three recents, active marked, the rest behind All projects
  const recents = await page.locator('[data-act="project"][aria-current]').count();
  const chipNames = await state(page, s => s.slots.map(id => id));
  check(`${T}: landing shows 3 recent projects`, chipNames.length === 3, chipNames.join(','));
  check(`${T}: active project is marked (aria-current)`, recents === 1);
  check(`${T}: project switcher + New Chat + Settings visible without opening anything`,
    await inView(page, page.locator('[data-act="project"][data-id="reading"]').first()) && await inView(page, page.locator('[data-act="new-chat"]').first())
    && await inView(page, page.locator('[data-fk="settings"]').first()));

  // 1. switch to a recent project: one click, no confirmation
  await c.click(page.locator('[data-act="project"][data-id="reading"]').first(), 'Reading Room');
  check(`${T}: 1 click switches to Reading Room`, await state(page, s => s.project) === 'reading' && await page.locator('[role="dialog"]').count() === 0);
  const chatsBefore = await state(page, s => s.chats.length);

  // 2. New Chat: second click, blank composer in this project, nothing sent
  await c.click(page.locator('[data-act="new-chat"]').first(), 'New Chat');
  const blank = await state(page, s => ({chat: s.chatId, project: s.project, n: s.chats.length, live: !!s.live}));
  check(`${T}: 2 clicks total reach a blank composer in Reading Room`, c.log.length === 2 && blank.chat === null && blank.project === 'reading');
  check(`${T}: New Chat creates no chat and starts no run until Send`, blank.n === chatsBefore && !blank.live);
  check(`${T}: composer is empty, enabled and focused`, await page.locator('#composer').inputValue() === '' && await page.locator('#composer').isEnabled()
    && await page.evaluate("document.activeElement && document.activeElement.id === 'composer'"));
  if (SHOTS && layout) await page.screenshot({path: path.join(OUT, `blank-${layout}-${tag}.png`)});

  // 3. send a long prompt (pasting is free: it stands in for typing)
  await page.click('[data-h="paste"]');
  const sample = await state(page, s => s.drafts['new:reading']);
  check(`${T}: composer holds the sample long prompt`, (await page.locator('#composer').inputValue()) === sample && sample.split('\n').length > 30, sample.split('\n').length + ' lines');
  await c.click(page.locator('#send'), 'Send');
  const sent = await state(page, s => { const ch = s.chats.find(x => x.id === s.chatId); return {project: ch.project, turns: ch.turns.length, msg: ch.turns[0].message, status: ch.turns[0].status, title: ch.title}; });
  check(`${T}: sent prompt is stored verbatim in a new Reading Room chat`, sent.project === 'reading' && sent.msg === sample && sent.turns === 1, sent.title);
  const chip = page.locator('.prompt-chip').first();
  const preview = await chip.locator('.pc-lines span').allTextContents();
  check(`${T}: timeline shows a compact 2-line preview, not the whole prompt`, preview.length === 2 && await chip.count() === 1 && (await chip.innerText()).length < 600, JSON.stringify(preview));
  const separated = await state(page, s => ['pantry', 'reading', 'tides'].map(p => s.chats.filter(x => x.project === p).length));
  check(`${T}: chats stay in their projects (pantry 3, reading 4, tides 2)`, separated.join() === '3,4,2', separated.join());

  // 4. status beside the composer while it runs
  const strip = page.locator('[data-strip]').first();
  check(`${T}: Running is shown beside the composer`, (await strip.getAttribute('data-strip')) === 'running' && await inView(page, strip));
  check(`${T}: while running the composer is disabled and says why`, await page.locator('#composer').isDisabled() && (await page.locator('#composer').getAttribute('placeholder')) === 'RockFlow is working…');
  const near = await page.evaluate(() => { const s = document.querySelector('[data-strip]').getBoundingClientRect(), t = document.querySelector('.composer').getBoundingClientRect(); return {inDock: !!document.querySelector('.dock [data-strip], .dock[data-strip]'), dy: Math.abs((s.top + s.height / 2) - (t.top + t.height / 2))}; });
  check(`${T}: status is part of the composer dock, ${Math.round(near.dy)} px from the composer's centre`, near.inDock && near.dy < 120);

  // 5. reopen the prompt: exact text, scrollable, Close returns focus
  const tlTop = await page.evaluate("document.querySelector('.timeline').scrollTop");
  await c.click(chip, 'Open prompt');
  const dlg = page.locator('[role="dialog"] .prompt-full');
  const shown = await dlg.evaluate(el => el.textContent);
  check(`${T}: dialog shows the exact original prompt`, shown === sample, shown.length + ' vs ' + sample.length);
  const scrolls = await dlg.evaluate(el => ({sh: el.scrollHeight, ch: el.clientHeight, overflowY: getComputedStyle(el).overflowY}));
  check(`${T}: dialog text is scrollable and readable`, scrolls.sh > scrolls.ch && ['auto', 'scroll'].includes(scrolls.overflowY), JSON.stringify(scrolls));
  const dbox = await page.locator('[role="dialog"]').first().boundingBox();
  check(`${T}: dialog fits the viewport`, dbox.x >= -1 && dbox.x + dbox.width <= width + 1 && dbox.y >= -1 && dbox.y + dbox.height <= height + 1, JSON.stringify(dbox));
  if (SHOTS) await page.screenshot({path: path.join(OUT, `prompt-dialog-${layout}-${tag}.png`)});
  await c.click(page.locator('[role="dialog"] .m-head [data-act="close-modal"]'), 'Close prompt');
  check(`${T}: Close returns focus to the prompt and leaves the timeline where it was`,
    await page.evaluate("document.activeElement && document.activeElement.dataset.fk && document.activeElement.dataset.fk.startsWith('prompt:')")
    && (await page.evaluate("document.querySelector('.timeline').scrollTop")) === tlTop && await page.locator('[role="dialog"]').count() === 0);

  // 6. interrupted: the status and Continue are beside the composer, no hunting
  await page.click('[data-h="sim"][data-v="stopped"]');
  const stripS = page.locator('[data-strip]').first();
  check(`${T}: Stopped shown beside the composer`, (await stripS.getAttribute('data-strip')) === 'stopped' && await inView(page, stripS));
  const cont = page.locator('.dock [data-act="continue"]');
  check(`${T}: Continue is visible in the dock with no navigation`, await inView(page, cont));
  await c.click(cont, 'Continue');
  check(`${T}: Continue puts the run back to Running`, await state(page, s => s.chats.find(x => x.id === s.chatId).turns[0].status) === 'running');

  // 7. Settings: one visible, labelled entry
  const settingsBtn = page.locator('[data-fk="settings"]').first();
  check(`${T}: Settings entry has a visible text label`, /Settings/.test((await settingsBtn.innerText()).trim()), (await settingsBtn.innerText()).trim());
  await c.click(settingsBtn, 'Settings');
  const secs = await page.locator('[data-act="section"]').allInnerTexts();
  check(`${T}: Settings opens on Projects / Models / Appearance, all one click away`, secs.join('|') === 'Projects|Models|Appearance', secs.join('|'));
  total = c.log.length;
  check(`${T}: journey total = 7 clicks (the prototype's own counter says ${await c.inPage()})`, total === 7 && await c.inPage() === 7, c.log.join(' > '));
  if (SHOTS) await page.screenshot({path: path.join(OUT, `settings-${layout}-${tag}.png`)});

  // extras: one more click each for Models and Appearance; theme really applies; not a new store
  await c.click(page.locator('[data-act="section"][data-id="appearance"]'), 'Appearance');
  await c.click(page.locator('[data-act="theme"][data-preset="dark"]'), 'Dark');
  check(`${T}: Appearance applies the real Dark palette from theme.py`, await page.evaluate("getComputedStyle(document.getElementById('stage')).getPropertyValue('--paper').trim()") === '#1b1a18');
  if (SHOTS) await page.screenshot({path: path.join(OUT, `dark-${layout}-${tag}.png`)});
  await page.click('[data-h="reset"]');

  check(`${T}: no horizontal overflow`, await page.evaluate(() => document.scrollingElement.scrollWidth <= window.innerWidth + 1 && document.getElementById('app').scrollWidth <= document.getElementById('app').clientWidth + 1));
  check(`${T}: no console errors`, errors.length === 0, errors.join(' | '));
  await ctx.close();
  return total;
}

async function reading(browser, layout, width, height, tag) {
  const ctx = await browser.newContext({viewport: {width, height}, deviceScaleFactor: SHOTS ? 2 : 1});
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  const T = `${NAMES[layout]} @${tag}`;
  await load(page, layout, false);
  const tl = page.locator('.timeline');
  const info = await tl.evaluate(el => ({sh: el.scrollHeight, ch: el.clientHeight}));
  check(`${T}: the seeded conversation is long (${info.sh} px in a ${info.ch} px view)`, info.sh > info.ch * 2.2);

  // an old message is on screen: scroll to the long sent prompt, then change the run state three times
  const chip = page.locator('.prompt-chip').first();
  await chip.scrollIntoViewIfNeeded();
  await tl.evaluate(el => { el.scrollTop = Math.max(0, el.scrollTop - 140); });
  await page.waitForTimeout(80);
  const top0 = await tl.evaluate(el => el.scrollTop);
  for (const [v, label, want] of [['stopped', 'Stopped', 'stopped'], ['running', 'Running', 'running'], ['ready', 'Candidate ready', 'ready']]) {
    await page.click(`[data-h="sim"][data-v="${v}"]`);
    const top = await tl.evaluate(el => el.scrollTop);
    check(`${T}: status → ${label} without moving the reader (scrollTop ${Math.round(top0)}→${Math.round(top)})`, Math.abs(top - top0) <= 1);
    check(`${T}: dock status updated to ${want} while reading an old message`, (await page.locator('[data-strip]').first().getAttribute('data-strip')) === want && await inView(page, page.locator('[data-strip]').first()));
  }
  await page.click('[data-h="sim"][data-v="stopped"]');
  const jump = page.locator('#jump');
  check(`${T}: a "Jump to latest" pill says there is news instead of scrolling`, await jump.isVisible() && /New activity/.test(await jump.innerText()));
  check(`${T}: Continue is visible in the dock mid-conversation`, await inView(page, page.locator('.dock [data-act="continue"]')));
  if (SHOTS) { await chip.scrollIntoViewIfNeeded(); await page.waitForTimeout(100); await page.screenshot({path: path.join(OUT, `layout-${layout}-${tag}.png`)}); }

  // reopen the old long prompt: exact text, and Close returns to the same spot
  const before = await tl.evaluate(el => el.scrollTop);
  const original = await state(page, s => s.chats.find(x => x.id === 'c-scale').turns[2].message);
  await chip.click();
  const text = await page.locator('[role="dialog"] .prompt-full').evaluate(el => el.textContent);
  check(`${T}: old long prompt opens with its exact text (${original.split('\n').length} lines)`, text === original);
  await page.keyboard.press('Escape');
  check(`${T}: Esc closes it and you are back where you were`, await page.locator('[role="dialog"]').count() === 0 && Math.abs(await tl.evaluate(el => el.scrollTop) - before) <= 1
    && await page.evaluate("document.activeElement.dataset.fk && document.activeElement.dataset.fk.startsWith('prompt:')"));

  // jump to latest
  await jump.click();
  check(`${T}: Jump to latest reaches the end`, await tl.evaluate(el => el.scrollHeight - el.clientHeight - el.scrollTop <= 24) && await jump.isHidden());
  check(`${T}: no page errors`, errors.length === 0, errors.join(' | '));
  await ctx.close();
}

async function everyday(browser, layout, width, height, tag) {
  const ctx = await browser.newContext({viewport: {width, height}, deviceScaleFactor: 1});
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  const T = `${NAMES[layout]} @${tag}`;
  const c = counter(page);
  await load(page, layout, false);

  // Chats vs History: Chats resumes a conversation; History opens a task in its chat
  const openMenu = async id => { const trig = page.locator(`[data-act="menu"][data-id="${id}"]`).first(); if (await trig.isVisible()) { await c.click(trig, id); return true; } return false; };
  if (layout === 'a' && tag === 'desktop') {
    check(`${T}: Chats are listed in the rail, only this project's`, (await page.locator('.rail-chats .row .ttl').allInnerTexts()).join('|') === 'Scaling recipes past six servings|Merging duplicate ingredients|Weekly plan: which week?');
  } else {
    await openMenu('chats');
    const titles = await page.locator('.pop .row .ttl').allInnerTexts();
    check(`${T}: Chats menu lists only this project's chats`, titles.join('|') === 'Scaling recipes past six servings|Merging duplicate ingredients|Weekly plan: which week?', titles.join('|'));
    await c.click(page.locator('.pop [data-act="chat"][data-id="c-week"]'), 'Weekly plan');
  }
  if (layout === 'a' && tag === 'desktop') await c.click(page.locator('.rail-chats [data-act="chat"][data-id="c-week"]'), 'Weekly plan');
  check(`${T}: picking a chat opens it`, await state(page, s => s.chatId) === 'c-week' && await page.locator('[data-strip]').first().getAttribute('data-strip') === 'needs_answer');
  if (layout === 'a' && tag === 'desktop') await c.click(page.locator('[data-act="rail-history"]'), 'History');
  else await openMenu('history');
  const hist = await page.locator('.pop .row, .rail-hist .row').allInnerTexts();
  check(`${T}: History lists tasks with how they ended`, hist.length >= 5 && hist.some(t => /Candidate ready/.test(t)) && hist.some(t => /Accepted/.test(t)), hist.length + ' tasks');
  await c.click(page.locator('[data-act="task"]').filter({hasText: 'Rework how Pantry Planner scales'}).first(), 'History task');
  check(`${T}: a History task opens its chat at that task`, await state(page, s => s.chatId) === 'c-scale');
  const vis = await page.evaluate(() => { const el = document.querySelector('.turn.flash') || document.querySelector('.turn'); const r = el.getBoundingClientRect(), t = document.querySelector('.timeline').getBoundingClientRect(); return r.top >= t.top - 2 && r.top < t.bottom; });
  check(`${T}: the task is scrolled into view`, vis);

  // project separation of drafts
  await page.locator('#composer').fill('half-written note for pantry');
  await c.click(page.locator('[data-act="project"][data-id="reading"]').first(), 'Reading');
  check(`${T}: another project's composer does not inherit the draft`, (await page.locator('#composer').inputValue()) === '');
  await c.click(page.locator('[data-act="project"][data-id="pantry"]').first(), 'Pantry');
  check(`${T}: the draft is still there when you come back`, (await page.locator('#composer').inputValue()) === 'half-written note for pantry');
  await page.locator('#composer').fill('');

  // All projects: the rest, one popover, replaces the least recent chip in place
  await c.click(page.locator('[data-act="menu"][data-id="projects"]').first(), 'All projects');
  const items = await page.locator('.pop .row .ttl').allInnerTexts();
  check(`${T}: All projects lists every project`, items.slice(0, 5).join('|') === 'Pantry Planner|Reading Room|Tide Tables|Seed Catalog|Kite Club Signup', items.join('|'));
  await c.click(page.locator('.pop [data-act="project"][data-id="seeds"]'), 'Seed Catalog');
  check(`${T}: picking a project from All projects takes the least recent slot`, (await state(page, s => s.slots)).join() === 'pantry,reading,seeds' && await state(page, s => s.project) === 'seeds');
  const stripSeeds = await page.locator('[data-strip]').first().getAttribute('data-strip');
  check(`${T}: Review blocked shows Continue beside the composer`, stripSeeds === 'review_blocked' && await inView(page, page.locator('.dock [data-act="continue"]')));

  // honest states elsewhere: not continuable, rate limit, target moved
  await c.click(page.locator('[data-act="project"][data-id="tides"]').first().or(page.locator('[data-act="menu"][data-id="projects"]').first()), 'Tides or All');
  if (await page.locator('.pop').count()) await c.click(page.locator('.pop [data-act="project"][data-id="tides"]'), 'Tide Tables');
  const tides = await page.locator('[data-strip]').first().getAttribute('data-strip');
  check(`${T}: a chat started under earlier settings is Stopped with no Continue, and says what to do`, tides === 'stopped'
    && await page.locator('.dock [data-act="continue"]').count() === 0 && await page.locator('.dock [data-act="new-chat"]').count() === 1 && await page.locator('#composer').isDisabled());
  await c.click(page.locator('[data-act="project"][data-id="reading"]').first().or(page.locator('[data-act="menu"][data-id="projects"]').first()), 'Reading or All');
  if (await page.locator('.pop').count()) await c.click(page.locator('.pop [data-act="project"][data-id="reading"]'), 'Reading Room');
  await page.evaluate("document.querySelector('.timeline').scrollTop = 0");
  // open the moved candidate's Decision: cannot be accepted, and says why in the existing words
  await c.click(page.locator('.dock [data-act="detail"][data-tab="decision"]'), 'Why it cannot be accepted');
  const decisionText = await page.locator('.box').innerText();
  check(`${T}: target-moved candidate cannot be accepted and says why`, /has moved to/.test(decisionText) && /only fast-forwards/.test(decisionText) && await page.locator('[data-act="accept-open"]').count() === 0);
  await page.keyboard.press('Escape');
  await page.evaluate("1"); // let layout settle
  // eligible candidate: accept dialog is simulated, never changes the candidate
  await c.click(page.locator('[data-act="project"][data-id="pantry"]').first().or(page.locator('[data-act="menu"][data-id="projects"]').first()), 'Pantry or All');
  if (await page.locator('.pop').count()) await c.click(page.locator('.pop [data-act="project"][data-id="pantry"]'), 'Pantry Planner');
  await c.click(page.locator('.dock [data-act="detail"][data-tab="decision"]'), 'Review and accept…');
  await c.click(page.locator('[data-act="accept-open"]'), 'Review and accept… (Decision)');
  const accepting = await page.locator('[role="dialog"]').last().innerText();
  check(`${T}: Accept dialog keeps the existing wording (fast-forward main, nothing merged, rewritten or pushed)`, /Fast-forward main/.test(accepting) && /Nothing is merged, rewritten or pushed/.test(accepting) && /17 passed, 1 skipped/.test(accepting) && /Eligible: the target is at a permitted reviewed base/.test(accepting));
  await c.click(page.locator('[data-act="accept-confirm"]'), 'Accept');
  const after = await state(page, s => ({status: s.chats.find(x => x.id === 'c-scale').turns.slice(-1)[0].status, live: !!s.live, notice: s.stack[s.stack.length - 1].simulated}));
  check(`${T}: pressing Accept only shows a simulated notice; nothing is accepted`, after.status === 'ready' && after.notice === true && /Simulated/.test(await page.locator('[role="dialog"]').last().innerText()));
  // honest check counts: the same numbers in the card, Details, the Checks table (summed from its rows) and the dialog
  while (await page.locator('[role="dialog"]').count()) await page.keyboard.press('Escape');   // Accept sits on Details: close both
  const card = await page.locator('.turn').last().innerText();
  await c.click(page.locator('.dock [data-act="detail"][data-tab="decision"]'), 'Details');
  await c.click(page.locator('[data-act="tab"][data-tab="checks"][data-toggle]'), 'Checks tab');
  const rows = await page.locator('.box .grid tbody tr').allInnerTexts();
  const parsed = rows.map(r => { const m = r.match(/(\d+) tests?(?:, (\d+) skipped)?/); return {run: +m[1], skipped: +(m[2] || 0)}; });
  const run = parsed.reduce((n, r) => n + r.run, 0), skipped = parsed.reduce((n, r) => n + r.skipped, 0);
  const rowText = await page.locator('.d-row').filter({hasText: 'Checks'}).first().innerText();
  check(`${T}: check counts agree: table sums to ${run - skipped} passed, ${skipped} skipped (${run} run)`,
    `${run - skipped} passed, ${skipped} skipped` === '17 passed, 1 skipped' && /17 passed, 1 skipped/.test(card) && /17 passed, 1 skipped/.test(rowText) && /17 passed, 1 skipped/.test(accepting));
  while (await page.locator('[role="dialog"]').count()) await page.keyboard.press('Escape');
  check(`${T}: no page errors`, errors.length === 0, errors.join(' | '));
  await ctx.close();
}

async function layoutSpecific(browser) {
  // B: keyboard palette
  let ctx = await browser.newContext({viewport: {width: 1440, height: 900}}), page = await ctx.newPage();
  await load(page, 'b', false);
  await page.keyboard.press('Control+k');
  await page.keyboard.type('tide');
  await page.keyboard.press('Enter');
  check('B command bar: Ctrl K, type, Enter switches project with 0 clicks', await state(page, s => s.project) === 'tides' && (await page.evaluate('window.__rf.clicks.length')) === 0);
  const barH = await page.locator('.b-bar').evaluate(el => el.getBoundingClientRect().height);
  check(`B command bar: the bar is shallow at desktop (${Math.round(barH)} px)`, barH <= 56);
  await ctx.close();

  // C: panel folds away, status stays beside the composer; opens as a drawer
  for (const [w, h, tag] of [[1440, 900, 'desktop'], [700, 820, 'narrow']]) {
    ctx = await browser.newContext({viewport: {width: w, height: h}}); page = await ctx.newPage();
    await load(page, 'c', false);
    const docked = await page.locator('.c-panel.docked').count(), shown = docked ? await page.locator('.c-panel.docked').isVisible() : false;
    check(`C run panel @${tag}: panel ${tag === 'desktop' ? 'docked and visible' : 'folded away'}`, tag === 'desktop' ? shown : !shown);
    if (tag === 'desktop') {
      await page.click('[data-act="panel-toggle"]');
      check('C run panel @desktop: collapsing it gives the conversation the full width', await page.locator('.c-panel.docked').count() === 0);
      check('C run panel @desktop: status stays beside the composer when the panel is collapsed', await inView(page, page.locator('[data-strip]').first()) && (await page.locator('.dock').innerText()).includes('Candidate ready'));
      await page.click('[data-act="panel-toggle"]');
    } else {
      check('C run panel @narrow: status + action still beside the composer', await inView(page, page.locator('.dock [data-act="detail"][data-tab="decision"]')) && (await page.locator('.dock').innerText()).includes('Candidate ready'));
      await page.click('[data-act="panel-toggle"]');
      check('C run panel @narrow: the panel opens as a drawer and closes again', await page.locator('.modal.drawer').isVisible());
      await page.keyboard.press('Escape');
      check('C run panel @narrow: Esc closes the drawer', await page.locator('.modal.drawer').count() === 0);
    }
    await ctx.close();
  }
  // C: Settings opens beside the conversation at desktop
  ctx = await browser.newContext({viewport: {width: 1440, height: 900}}); page = await ctx.newPage();
  await load(page, 'c', false);
  await page.click('[data-fk="settings"]');
  check('C run panel @desktop: Settings opens in the panel, conversation stays visible', await page.locator('.c-panel [data-act="section"]').count() === 3 && await inView(page, page.locator('[data-strip]').first()));
  await ctx.close();

  // the harness "Narrow 680" toggle gives the same result as a real narrow viewport
  ctx = await browser.newContext({viewport: {width: 1440, height: 900}}); page = await ctx.newPage();
  for (const l of ['a', 'b', 'c']) {
    await load(page, l, true);
    const w = await page.locator('#stage').evaluate(el => el.getBoundingClientRect().width);
    await page.click('[data-h="zero"]');
    await page.locator('[data-act="project"][data-id="reading"]').first().click();
    await page.locator('[data-act="new-chat"]').first().click();
    check(`${NAMES[l]} @Narrow 680 toggle (stage ${Math.round(w)} px): 2 clicks to a blank composer`, Math.round(w) === 680 && (await page.evaluate('window.__rf.clicks.length')) === 2 && await state(page, s => s.chatId) === null);
    if (SHOTS) await page.screenshot({path: path.join(OUT, `toggle-narrow-${l}.png`)});
  }
  await ctx.close();
}

(async () => {
  const browser = await chromium.launch();
  const table = [];
  for (const l of ['a', 'b', 'c']) {
    for (const [w, h, tag] of [[1440, 900, 'desktop'], [700, 820, 'narrow']]) {
      if (ONLY && ONLY !== `${l}:${tag}`) continue;
      console.log(`${NAMES[l]} @${tag} (${w}x${h})`);
      const n = await journey(browser, l, w, h, tag);
      await reading(browser, l, w, h, tag);
      await everyday(browser, l, w, h, tag);
      table.push([NAMES[l], tag, n]);
    }
  }
  if (!ONLY) await layoutSpecific(browser);
  await browser.close();
  const failed = results.filter(r => !r.ok);
  fs.writeFileSync(path.join(OUT, 'results.json'), JSON.stringify({results, table}, null, 1));
  console.log('\nJourney clicks (switch, New Chat, Send, open prompt, close, Continue, Settings):');
  table.forEach(r => console.log(`  ${r[0].padEnd(14)} ${r[1].padEnd(8)} ${r[2]} clicks`));
  console.log(`\n${results.length - failed.length}/${results.length} checks passed`);
  failed.forEach(f => console.log('FAILED:', f.name, f.detail));
  process.exit(failed.length ? 1 : 0);
})();
