/* Optional browser walkthrough for the C1–C5 variants. Not part of the engine or its tests.
 *
 *   node design/dashboard/layouts/walkthrough-c.cjs [OUT_DIR] [--shots]
 *
 * Needs Playwright with Chromium (the engine does not). It drives each variant with real clicks at 1440x900
 * and at a narrow 700x820 viewport (plus the page's own "Narrow 680" toggle), and checks the journeys and the
 * layout rules the variants promise. It never leaves the page and never touches RockFlow: all state is simulated
 * inside index.html. LAYOUT_FILE=path tests a modified copy; ONLY=c3 limits the run to one variant.
 */
const {chromium} = require('playwright');
const path = require('path');
const os = require('os');
const fs = require('fs');

const URL = 'file://' + (process.env.LAYOUT_FILE ? path.resolve(process.env.LAYOUT_FILE) : path.resolve(__dirname, 'index.html'));
const ONLY = process.env.ONLY || '';
const OUT = process.argv[2] && !process.argv[2].startsWith('--') ? process.argv[2] : path.join(os.tmpdir(), 'rockflow-c-walkthrough');
const SHOTS = process.argv.includes('--shots');
fs.mkdirSync(OUT, {recursive: true});

const results = [];
const check = (name, ok, detail) => { results.push({name, ok: !!ok, detail: detail === undefined ? '' : String(detail)}); if (!ok) console.log('  FAIL', name, detail === undefined ? '' : detail); };
const NAMES = {c1: 'C1 split pane', c2: 'C2 rail+drawer', c3: 'C3 expand', c4: 'C4 drill-in+page', c5: 'C5 tiles'};
const VARIANTS = Object.keys(NAMES).filter(v => !ONLY || ONLY === v);

const state = (page, fn, arg) => page.evaluate(`(${fn.toString()})(window.__rf.state, ${JSON.stringify(arg === undefined ? null : arg)})`);
async function inView(page, loc) {
  const box = await loc.boundingBox(), vp = page.viewportSize();
  return !!box && box.x >= -1 && box.y >= -1 && box.x + box.width <= vp.width + 1 && box.y + box.height <= vp.height + 1 && box.width > 0 && box.height > 0;
}
async function load(page, v, narrowToggle) {
  await page.goto(URL + '#layout=' + v + (narrowToggle ? '&narrow=1' : ''));
  await page.reload();
  await page.waitForSelector('#app *');
  // Chromium's own scroll anchoring would hide a broken restore in the page; turn it off so the checks test the page's code.
  await page.addStyleTag({content: '.timeline{overflow-anchor:none !important}'});
  await page.waitForTimeout(150);
}
const lines = async loc => (await loc.innerText()).split('\n').map(s => s.trim()).filter(Boolean);
const panelOf = (page, v) => v === 'c2' ? page.locator('.cv-rail') : page.locator('.cv-body > .cv-panel');
const sheetOf = page => page.locator('.cv-drawer');
const anchor = page => page.evaluate(() => {
  const tl = document.querySelector('.timeline'), top = tl.getBoundingClientRect().top;
  for (const el of tl.querySelectorAll('section.turn')) { const r = el.getBoundingClientRect(); if (r.bottom > top + 1) return {id: el.dataset.turn, off: Math.round(r.top - top)}; }
  return null;
});
const scrollTL = async (page, y) => { await page.evaluate(`document.querySelector('.timeline').scrollTop = ${y}`); await page.waitForTimeout(80); };
const topOf = async (page, sel) => (await page.locator(sel).first().boundingBox());
const css = (page, sel, prop) => page.locator(sel).first().evaluate((el, p) => getComputedStyle(el).getPropertyValue(p).trim(), prop);
const stageVar = (page, name) => page.evaluate(n => document.querySelector('#stage').style.getPropertyValue(n).trim(), '--' + name);
const clicks = page => page.evaluate('window.__rf.clicks.length');
// Screenshots are for people: a toast left over from an earlier click would sit on top of the design, so hide it first.
const snap = async (page, file) => { await page.evaluate(() => { const t = document.querySelector('#toast'); if (t) t.hidden = true; }); await page.screenshot({path: file}); };
const toastText = async page => (await page.locator('#toast').innerText()).trim();

/* the dock must never be covered by anything the variant opens */
async function dockClear(page) {
  return page.evaluate(() => {
    const c = document.querySelector('.composer'), r = c.getBoundingClientRect();
    const hit = document.elementFromPoint(r.left + r.width / 2, r.top + Math.min(20, r.height / 2));
    const st = document.querySelector('.c-stat'), sr = st && st.getBoundingClientRect();
    const hit2 = sr && document.elementFromPoint(sr.left + 10, sr.top + sr.height / 2);
    return {composer: !!hit && c.contains(hit), status: !!hit2 && st.contains(hit2), inView: r.bottom <= innerHeight + 1 && r.top >= 0};
  });
}

/* ---------- Settings helpers ---------- */
const settingsRoot = (page, v) => ({c1: page.locator('.modal[role="dialog"]').first(), c2: page.locator('.cv-drawer[aria-label="Settings"]'), c3: page.locator('.cv-panel[aria-label="Settings"]'),
  c4: page.locator('.cv4-page'), c5: page.locator('.modal.xl')}[v]);
async function openSettings(page, v) { await page.locator('[data-fk="settings"]').first().click(); await page.waitForTimeout(120); }
async function gotoSection(page, root, sec) {
  const b = root.locator(`[data-act="sx-sec"][data-id="${sec}"]:visible`);
  if (await b.count()) await b.first().click();
  await page.waitForTimeout(80);
}
async function closeSettings(page, v) {
  if (v === 'c1' || v === 'c5') await page.locator('.modal [data-act="close-modal"]').first().click();
  else if (v === 'c2') await page.locator('.cv-drawer [data-act="cv-drawer-close"]').click();
  else if (v === 'c3') await page.locator('[data-act="cv3-back"]').click();
  else await page.locator('[data-act="settings-close"]').click();
  await page.waitForTimeout(100);
}
async function pickTheme(page, v, preset, accent) {
  if (v === 'c5') await page.locator(`[data-act="theme"][data-preset="${preset}"][data-accent="${accent}"]`).click();
  else { await page.locator(`[data-act="theme"][data-preset="${preset}"]`).first().click(); await page.locator(`[data-act="theme"][data-accent="${accent}"]`).first().click(); }
  await page.waitForTimeout(80);
}

/* ---------- the journeys every variant must pass, at one viewport ---------- */
async function journey(browser, v, width, height, tag, narrowToggle) {
  const T = `${NAMES[v]} @${tag}`, compact = width < 860 || narrowToggle;
  const ctx = await browser.newContext({viewport: {width: narrowToggle ? 1440 : width, height: narrowToggle ? 900 : height}, deviceScaleFactor: 1});
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', m => { if (['error', 'warning'].includes(m.type())) errors.push(m.text()); });
  page.on('pageerror', e => errors.push('pageerror: ' + e.message));
  await load(page, v, narrowToggle);
  const vp = page.viewportSize();
  const shot = async name => { if (SHOTS) await snap(page, path.join(OUT, `${v}-${name}-${tag}.png`)); };
  const overflowX = () => page.evaluate('document.documentElement.scrollWidth - innerWidth');

  /* -- landing: the status lives by the composer; the panel is open on desktop and out of the way when compact -- */
  check(`${T}: opens as ${v}`, await state(page, s => s.layout) === v);
  const stat = page.locator('.dock .c-stat');
  const dockLabel = (await stat.locator('.c-chip b').innerText()).trim();
  check(`${T}: live status "${dockLabel}" and its recorded detail sit by the composer`, dockLabel === 'Candidate ready' && (await stat.locator('.det').innerText()).includes('Checked and reviewed.') && await inView(page, stat));
  if (compact) {
    check(`${T}: panel is out of the way at this width (no two tiny columns)`, await page.locator('.cv-panel, .cv-rail').count() === 0 && await page.locator('.cv-body.has-panel').count() === 0);
    check(`${T}: Review and accept… is by the composer while the panel is closed`, await page.locator('.dock [data-act="detail"]').count() === 1);
  } else {
    const panel = panelOf(page, v);
    check(`${T}: panel is open beside the chat`, await panel.count() === 1 && await inView(page, panel));
    const tw = (await topOf(page, '.timeline')).width;
    check(`${T}: chat stays usable beside the panel (${Math.round(tw)} px wide)`, tw >= 380, Math.round(tw));
    check(`${T}: Review and accept… appears once, in the panel, not also in the dock`, await panel.locator('[data-act="detail"][data-tab="decision"]').count() === 1 && await page.locator('.dock [data-act="detail"]').count() === 0);
  }
  const noOverflow = await overflowX();
  check(`${T}: no horizontal overflow`, noOverflow <= 0, noOverflow);

  /* -- open the Run view -- */
  if (compact) {
    await page.locator('[data-act="cv-toggle"]').click();
    await page.waitForTimeout(120);
    check(`${T}: Run panel opens a drawer over the conversation`, await sheetOf(page).count() === 1 && await state(page, s => s.cv.sheet) === true);
    const d = await dockClear(page);
    check(`${T}: status and composer stay visible and clickable under the open drawer`, d.composer && d.status && d.inView, JSON.stringify(d));
  }
  const root = compact ? sheetOf(page) : panelOf(page, v);
  const text = (await lines(root)).join('\n');

  /* -- hierarchy: no Details heading or timestamp line, each fact once, no redundant Details button, no status duplicate -- */
  const heads = (await root.locator('h1, h2, h3, h4, .label, .cv-gh, .cv-ph, .cv-ph *:not(button)').allTextContents()).map(s => s.trim());   // the Details button may sit in a header; a heading or text line may not
  check(`${T}: no standalone Details heading and no standalone timestamp line`, !heads.some(h => /^Details$/i.test(h)) && !/^(Today|Yesterday|Mon|Tue) \d\d:\d\d$/m.test(text), heads.join('|'));
  const dupBtn = await root.locator('button:text-is("Details")').count();
  check(`${T}: ${v === 'c2' && !compact ? 'the rail has one Details button (it opens the drawer)' : 'no redundant Details button where Details are shown'}`, dupBtn === (v === 'c2' && !compact ? 1 : 0), dupBtn);
  check(`${T}: panel does not repeat the primary status ("Candidate ready") or add a Status row`, !/^Candidate ready$/m.test(text) && !/^Status$/mi.test(text) && !text.includes('Checked and reviewed.'));
  const nms = (await root.locator('.rr .nm, .rail-row .nm, .tile .nm, .cv-dh [role="tab"]').allTextContents()).map(s => s.replace(/Open|Close/g, '').trim().toUpperCase());
  const dupNames = nms.filter((n, i) => n && nms.indexOf(n) !== i);
  check(`${T}: each row appears once in the panel`, dupNames.length === 0, dupNames.join(','));
  check(`${T}: Plan, Changes, Checks and Review are all there`, ['Plan', 'Changes', 'Checks', 'Review'].every(n => new RegExp('^' + n + '$', 'im').test(text)));
  const fs14 = await css(page, '.rr-tx, .rail-row .tx, .tile .tx, .cv-db', 'font-size');
  check(`${T}: row text is not shrunk (${fs14})`, parseFloat(fs14) >= 14);
  await shot('run');

  /* -- the other chat running is its own bar by the composer, never in the panel -- */
  await page.click('[data-h="sim"][data-v="running"]');
  await page.locator('[data-act="project"][data-id="reading"]').first().click();
  await page.waitForTimeout(100);
  const other = page.locator('.dock .other-run');
  check(`${T}: another chat's run is a separate bar by the composer`, await other.count() === 1 && (await other.innerText()).includes('Running in Pantry Planner'), await other.count());
  check(`${T}: that link appears once on the whole page, and not in the panel`, await page.locator('.els').count() === 1 && await page.locator('.cv-panel .els, .cv-rail .els, .cv-drawer .els').count() === 0);
  const statNow = (await page.locator('.dock .c-stat .c-chip b').innerText()).trim();
  check(`${T}: the viewed chat keeps its own status ("${statNow}"), separate from the other run`, statNow !== 'Running');
  await page.locator('.dock .els').click();
  check(`${T}: "Go there" returns to the running chat`, await state(page, s => s.chatId) === 'c-scale' && await page.locator('.dock .other-run').count() === 0);
  await page.click('[data-h="sim"][data-v="ready"]');
  await page.waitForTimeout(80);

  /* -- switch project, then New Chat: two clicks to a blank composer -- */
  await page.click('[data-h="zero"]');
  await page.locator('[data-act="project"][data-id="reading"]').first().click();
  await page.locator('[data-act="new-chat"]').first().click();
  const blank = await state(page, s => ({chat: s.chatId, project: s.project, live: !!s.live}));
  check(`${T}: two clicks go from another project to a blank Reading Room composer`, await clicks(page) === 2 && blank.chat === null && blank.project === 'reading' && !blank.live, await clicks(page));
  check(`${T}: the composer is empty, enabled and focused`, await page.locator('#composer').inputValue() === '' && await page.evaluate("document.activeElement && document.activeElement.id === 'composer'"));
  check(`${T}: no drawer is left open over the new chat`, await page.locator('.cv-drawer').count() === 0);

  /* -- reopen a long prompt: exact text, and you are exactly where you were -- */
  await page.locator('[data-act="project"][data-id="pantry"]').first().click();
  await page.waitForTimeout(120);
  const chip = page.locator('.prompt-chip').first();
  await chip.scrollIntoViewIfNeeded();
  await page.waitForTimeout(80);
  const tlTop = await page.evaluate("document.querySelector('.timeline').scrollTop");
  const a0 = await anchor(page);
  await chip.click();
  const dlg = page.locator('[role="dialog"] .prompt-full');
  const shown = await dlg.evaluate(el => el.textContent);
  check(`${T}: the full prompt opens exactly as sent (${shown.length} characters)`, shown.length === (await state(page, st => st.chats.find(c => c.id === 'c-scale').turns[2].message.length)) && shown.includes('<b>"1 can (400 g)"</b>') && shown.startsWith('I want to rework'));
  await dlg.evaluate(el => { el.scrollTop = 400; });
  await page.keyboard.press('Escape');
  await page.waitForTimeout(100);
  check(`${T}: closing the prompt returns focus to it and keeps the scroll position`, await page.evaluate("document.activeElement && document.activeElement.dataset.fk && document.activeElement.dataset.fk.startsWith('prompt:')")
    && Math.abs((await page.evaluate("document.querySelector('.timeline').scrollTop")) - tlTop) <= 1, tlTop);
  check(`${T}: the sent prompt is a compact two-line chip`, (await chip.locator('.pc-lines span').count()) === 2);

  /* -- Continue in a long chat: scrolled away from the bottom, the status and Continue are still by the composer -- */
  await scrollTL(page, 300);
  const before = await page.evaluate("document.querySelector('.timeline').scrollTop");
  await page.click('[data-h="sim"][data-v="stopped"]');
  await page.waitForTimeout(100);
  const cont = page.locator('.dock [data-act="continue"]');
  check(`${T}: Stopped and Continue are by the composer, found with no scrolling or navigation`, (await page.locator('.dock .c-stat .c-chip b').innerText()) === 'Stopped' && await inView(page, cont) && await cont.isEnabled());
  check(`${T}: reading an old message, new status does not move you; a Jump pill says so`, Math.abs((await page.evaluate("document.querySelector('.timeline').scrollTop")) - before) <= 1 && await page.locator('#jump.fresh').count() === 1);
  if (!compact) check(`${T}: panel has no second Continue and no status line for the stopped run`, await panelOf(page, v).locator('button:text-is("Continue")').count() === 0 && !/^Stopped$/m.test((await lines(panelOf(page, v))).join('\n')));
  await cont.click();
  check(`${T}: Continue puts the run back to Running`, (await page.locator('.dock .c-stat .c-chip b').innerText()) === 'Running');
  if (!compact) {
    const t2 = (await lines(panelOf(page, v))).join('\n');
    check(`${T}: while running the panel shows the stage and not a second "Running"`, await panelOf(page, v).locator('.stages.live').count() === 1 && !/^Running$/m.test(t2));
  }
  await page.click('[data-h="sim"][data-v="ready"]');

  /* -- Settings: Projects as calm rows, Edit reveals the fields -- */
  await page.keyboard.press('Escape');
  await openSettings(page, v);
  const sroot = settingsRoot(page, v);
  check(`${T}: Settings opens in its own surface`, await sroot.count() >= 1 && await sroot.first().isVisible());
  const rowsP = sroot.locator('.sx-list[aria-label="Projects"] .sx-row');
  check(`${T}: Projects: five calm rows`, await rowsP.count() === 5, await rowsP.count());
  const rowText = (await rowsP.allInnerTexts()).map(s => s.replace(/\s+/g, ' ').trim());
  check(`${T}: each project row is just its name · Edit · Unregister`, rowText.every((s, i) => s === ['Pantry Planner', 'Reading Room', 'Tide Tables', 'Seed Catalog', 'Kite Club Signup'][i] + ' Edit Unregister'), rowText.join(' | '));
  const listText = (await sroot.locator('.sx-list').first().innerText());
  check(`${T}: no paths, descriptions or configuration text in the list`, !/~\/code|main|python|runner|Base|Checks/i.test(listText), listText.slice(0, 80));
  check(`${T}: no field is visible until Edit`, await sroot.locator('.form2, input:visible').count() === 0);
  const editBtn = sroot.locator('[data-fk="fe:project:reading"]');
  await editBtn.click();
  const form = sroot.locator('.form2');
  const labels = await form.locator('label').allInnerTexts();
  check(`${T}: Edit reveals the existing project fields with Save and Cancel`, await form.count() === 1 && ['Project name', 'Base branch', 'Regression checks'].every(l => labels.includes(l))
    && await form.locator('button:text-is("Save changes")').count() === 1 && await form.locator('button:text-is("Cancel")').count() === 1, labels.join(','));
  check(`${T}: the edit form fits the width`, await form.evaluate(el => el.getBoundingClientRect().right <= innerWidth + 1) && await overflowX() <= 0);
  await form.locator('#f-name').fill('Reading Room (edited)');
  await sroot.locator('select#f-checks').selectOption('manual');
  check(`${T}: choosing "Enter a test command" shows the command field`, await form.locator('#f-command').count() === 1);
  check(`${T}: typing is not lost when the form redraws`, await form.locator('#f-name').inputValue() === 'Reading Room (edited)');
  await shot('settings');
  await form.locator('button:text-is("Cancel")').click();
  check(`${T}: Cancel hides the fields and the list is unchanged`, await sroot.locator('.form2').count() === 0 && (await rowsP.allInnerTexts()).map(s => s.replace(/\s+/g, ' ').trim()).join('|') === rowText.join('|'));
  check(`${T}: Cancel returns focus to Edit and discards the typed name`, await page.evaluate("document.activeElement && document.activeElement.dataset.fk") === 'fe:project:reading');
  await editBtn.click();
  check(`${T}: reopening Edit shows the saved value, not the discarded one`, await sroot.locator('#f-name').inputValue() === 'Reading Room');
  await sroot.locator('button:text-is("Save changes")').click();
  check(`${T}: Save is simulated: a notice, the fields close, nothing changes`, (await toastText(page)).startsWith('Simulated: Save changes to Reading Room') && await sroot.locator('.form2').count() === 0 && await state(page, s => s.chats.length) > 0);

  /* -- Unregister: secondary, asks first, never implies files are deleted -- */
  await sroot.locator('[data-fk="ur:tides"]').click();
  const dlgU = page.locator('.modal[aria-labelledby]').last();
  const ut = await dlgU.innerText();
  check(`${T}: Unregister asks for confirmation and says nothing is deleted`, ut.includes('Unregister project') && ut.includes('Nothing is deleted') && ut.includes('is not touched') && ut.includes('stays where it is') && !/will be deleted|permanently|erase/i.test(ut), ut.slice(0, 120));
  check(`${T}: the confirmation names the project and offers Cancel`, ut.includes('Tide Tables') && await dlgU.locator('button:text-is("Cancel")').count() === 1 && await dlgU.locator('button:text-is("Unregister Tide Tables")').count() === 1);
  await dlgU.locator('button:text-is("Cancel")').click();
  check(`${T}: Cancel closes it, returns focus to Unregister and removes nothing`, await page.evaluate("document.activeElement && document.activeElement.dataset.fk") === 'ur:tides' && await rowsP.count() === 5, await page.evaluate("document.activeElement && document.activeElement.dataset.fk"));
  await sroot.locator('[data-fk="ur:tides"]').click();
  await page.locator('[data-act="unreg-confirm"]').click();
  check(`${T}: confirming is simulated: the notice says nothing was removed or deleted`, (await toastText(page)).includes('Nothing was removed or deleted') && await rowsP.count() === 5);

  /* -- Models: same rows and Edit pattern; connection fields and timeout only on Edit; no secrets -- */
  await gotoSection(page, sroot, 'models');
  const rowsM = sroot.locator('.sx-list[aria-label="Models"] .sx-row');
  const mt = (await rowsM.allInnerTexts()).map(s => s.replace(/\s+/g, ' ').trim());
  check(`${T}: Models: name and actions first (Automatic, Quick model, Careful model)`, mt.length === 3 && mt[0] === 'Automatic default Configure Set default'
    && mt[1] === 'Quick model Test Edit Set default Remove' && mt[2] === 'Careful model Test Edit Set default Remove', mt.join(' | '));
  const mTxt = await sroot.locator('.sx-list[aria-label="Models"]').innerText();
  check(`${T}: no connection, timeout or capacity text until Edit`, !/chat-completions|quick-1|timeout|capacity|4,?000/i.test(mTxt));
  await sroot.locator('[data-fk="mt:quick-1"]').click();
  check(`${T}: Test is simulated and says no model was called`, (await sroot.locator('.sx-note').first().innerText()).includes('simulated: no model was called'));
  await sroot.locator('[data-fk="fe:model:quick-1"]').click();
  const mf = sroot.locator('.form2');
  const mLabels = await mf.locator('label').allInnerTexts();
  check(`${T}: Edit reveals name, identifier, API type, capacity and timeout, with Save and Cancel`, ['Display name', 'Model identifier', 'API type', 'Output capacity override (tokens)', 'Timeout override (seconds)'].every(l => mLabels.includes(l))
    && await mf.locator('button:text-is("Save")').count() === 1 && await mf.locator('button:text-is("Cancel")').count() === 1, mLabels.join(','));
  check(`${T}: the existing values are shown (quick-1, 4000, 60) and no secret field is invented`, await mf.locator('#f-identifier').inputValue() === 'quick-1' && await mf.locator('#f-timeout').inputValue() === '60'
    && await mf.locator('input[type="password"]').count() === 0 && !/secret|password|credential|api key/i.test(await mf.innerText()));
  await mf.locator('button:text-is("Cancel")').click();
  check(`${T}: Cancel closes the model form`, await sroot.locator('.form2').count() === 0);
  await sroot.locator('[data-fk="rm:careful-1"]').click();
  const rm = page.locator('.modal[aria-labelledby]').last();
  check(`${T}: Remove asks first, in the existing words`, (await rm.innerText()).includes('will no longer be offered in the composer') && await rm.locator('button:text-is("Cancel")').count() === 1);
  await rm.locator('button:text-is("Cancel")').click();

  /* -- Appearance: the selected theme is obvious, the preview is instant -- */
  await gotoSection(page, sroot, 'appearance');
  const selPre = await sroot.locator('[data-act="theme"][data-preset][aria-pressed="true"], [data-act="theme"][role="radio"][aria-checked="true"], .ap-cell.sel').count();
  check(`${T}: exactly one selected theme control, marked in text and by state`, selPre === 1 && (await sroot.locator('.ap-badge, .ap-ribbon, .ap-band .st, .ap-cell.sel').count()) >= 1, selPre);
  const before2 = await stageVar(page, 'paper');
  await pickTheme(page, v, 'dark', 'violet');
  check(`${T}: picking Dark + Violet restyles the whole app at once`, await stageVar(page, 'paper') === '#1b1a18' && await stageVar(page, 'accent') === '#bba5ee' && await page.locator('#stage.dark').count() === 1 && before2 === '#f6f3ed');
  check(`${T}: the new selection is marked`, (await state(page, s => s.theme.preset + '/' + s.theme.accent)) === 'dark/violet' && await sroot.locator('[aria-pressed="true"], [aria-checked="true"], .ap-cell.sel').count() >= 1);
  if (v === 'c1') {
    const mins = await sroot.locator('.ap-card .mini').evaluateAll(els => els.map(e => e.style.getPropertyValue('--paper')));
    check(`${T}: every theme card previews its own colours`, mins.join() === '#f6f3ed,#1b1a18,#e9ebee,#62181c', mins.join());
  }
  if (v === 'c2') {
    const band = sroot.locator('.ap-band[data-preset="red"]');
    await band.hover();
    check(`${T}: pointing at a band previews it on the whole app, before any click`, await stageVar(page, 'paper') === '#62181c' && await state(page, s => s.theme.preset) === 'dark' && (await page.locator('#ap-hint').innerText()).startsWith('Previewing Red background'));
    await page.mouse.move(5, 300);
    check(`${T}: moving away restores the kept theme`, await stageVar(page, 'paper') === '#1b1a18');
    await band.focus();
    check(`${T}: keyboard focus previews too`, await stageVar(page, 'paper') === '#62181c');
    await page.locator('.cv-drawer').focus();
    check(`${T}: leaving focus restores it`, await stageVar(page, 'paper') === '#1b1a18');
  }
  if (v === 'c3') {
    await sroot.locator('.ap-row[data-preset="grey"]').hover();
    check(`${T}: the big sample previews a hovered theme without changing the app`, (await page.locator('#ap-bigcap').innerText()).startsWith('Grey') && (await page.locator('#ap-bigbadge').innerText()) === 'Preview' && await stageVar(page, 'paper') === '#1b1a18');
    await page.mouse.move(5, 300);
    check(`${T}: and returns to the selected theme`, (await page.locator('#ap-bigcap').innerText()).startsWith('Dark') && (await page.locator('#ap-bigbadge').innerText()).includes('Selected'));
  }
  if (v === 'c5') {
    check(`${T}: the matrix offers every theme × accent pair (24) and one click set both`, await sroot.locator('.ap-cell').count() === 24);
  }
  await shot('appearance');
  await pickTheme(page, v, 'light', 'teal');
  check(`${T}: back to Light + Teal`, await stageVar(page, 'paper') === '#f6f3ed' && await stageVar(page, 'accent') === '#2b5c58');
  check(`${T}: no horizontal overflow in Settings`, await overflowX() <= 0);
  await closeSettings(page, v);
  check(`${T}: closing Settings returns to the conversation`, await page.locator('.dock .composer').count() === 1 && await page.locator('.modal').count() === 0);

  check(`${T}: no console errors or warnings`, errors.length === 0, errors.join(' | '));
  await ctx.close();
}

/* ---------- what only one variant does ---------- */
async function onlyC1(browser) {
  const T = 'C1 split pane';
  const ctx = await browser.newContext({viewport: {width: 1440, height: 900}});
  const page = await ctx.newPage(); await load(page, 'c1');
  const w = async () => (await topOf(page, '.cv-body > .cv-panel')).width;
  check(`${T}: default panel is wide and readable (${Math.round(await w())} px, minimum 340)`, Math.abs(await w() - 440) <= 2);
  check(`${T}: Details are grouped (Task, Change, Evidence, Outcome)`, (await page.locator('.cv-gh').allTextContents()).join() === 'Task,Change,Evidence,Outcome');
  await scrollTL(page, 700);
  const a0 = await anchor(page);
  const grab = async dx => { const b = await page.locator('.cv-split').boundingBox(), y = b.y + b.height / 2, x = b.x + b.width / 2; await page.mouse.move(x, y); await page.mouse.down(); await page.mouse.move(dx(x), y, {steps: 8}); await page.mouse.up(); await page.waitForTimeout(100); };
  await grab(x => x - 120);
  check(`${T}: dragging the splitter widens the panel by the distance dragged`, Math.abs(await w() - 560) <= 4, Math.round(await w()));
  const a1 = await anchor(page);
  check(`${T}: the conversation keeps the same message in place while resizing`, a0 && a1 && a0.id === a1.id && Math.abs(a0.off - a1.off) <= 3, JSON.stringify([a0, a1]));
  await grab(() => 1400);
  check(`${T}: it cannot be dragged narrower than a readable 340 px`, Math.abs(await w() - 340) <= 2, Math.round(await w()));
  await grab(() => 10);
  check(`${T}: nor wide enough to starve the chat (panel ${Math.round(await w())}, chat ${Math.round((await topOf(page, '.timeline')).width)})`, (await topOf(page, '.timeline')).width >= 380 && await w() <= 720);
  await page.locator('.cv-split').focus(); await page.keyboard.press('Home');
  const wHome = await w(); await page.keyboard.press('ArrowLeft');
  check(`${T}: the splitter works from the keyboard (Home = 340, ← widens by 24)`, Math.abs(wHome - 340) <= 2 && Math.abs(await w() - 364) <= 2, [wHome, await w()].join());
  check(`${T}: the splitter keeps keyboard focus and exposes its value`, await page.evaluate("document.activeElement.className") === 'cv-split' && (await page.locator('.cv-split').getAttribute('aria-valuenow')) === '364');
  await page.locator('[data-act="rowtab"][data-tab="changes"]').click();
  check(`${T}: Changes opens inline with the diff and is marked expanded`, await page.locator('.rr-body .diff').count() >= 1 && await page.locator('[data-tab="changes"][aria-expanded="true"]').count() === 1);
  await page.evaluate("document.querySelector('.cv-pb').scrollTop = 150");
  await page.evaluate("document.querySelector('[data-act=\"rowtab\"][data-tab=\"checks\"]').click()");   // a scripted click: Playwright's own scroll-into-view would move the panel first
  const kept = await page.evaluate("document.querySelector('.cv-pb').scrollTop");
  check(`${T}: opening another row keeps the panel's scroll place (${kept})`, Math.abs(kept - 150) <= 2 && await page.locator('[data-tab="checks"][aria-expanded="true"]').count() === 1, kept);
  await ctx.close();
}
async function onlyC2(browser) {
  const T = 'C2 rail+drawer';
  const ctx = await browser.newContext({viewport: {width: 1440, height: 900}});
  const page = await ctx.newPage(); await load(page, 'c2');
  const rail = page.locator('.cv-rail');
  check(`${T}: the rail is slim (${Math.round((await rail.boundingBox()).width)} px)`, Math.abs((await rail.boundingBox()).width - 304) <= 2);
  const before = (await topOf(page, '.timeline')).width;
  await rail.locator('[data-fk="rail-details"]').click();
  const dr = page.locator('.cv-drawer'), db = await dr.boundingBox(), dock = await topOf(page, '.dock');
  check(`${T}: Details opens a wide drawer (${Math.round(db.width)} px) over the conversation, not beside it`, db.width >= 600 && await dr.count() === 1);
  check(`${T}: the rail did not squeeze the chat (${Math.round(before)} px before, ${Math.round((await topOf(page, '.timeline')).width)} after)`, Math.abs((await topOf(page, '.timeline')).width - before) <= 1);
  check(`${T}: the drawer stops above the composer; status and Continue area stay visible`, db.y + db.height <= dock.y + 1 && (await dockClear(page)).composer && (await dockClear(page)).status);
  const tl = await topOf(page, '.timeline');
  check(`${T}: part of the chat stays visible and usable beside the drawer (${Math.round(db.x - tl.x)} px)`, db.x - tl.x >= 300);
  const tabs = await dr.locator('[role="tab"]').allTextContents();
  check(`${T}: the drawer has Plan, Changes, Checks, Review as tabs`, ['Plan', 'Changes', 'Checks', 'Review'].every(t => tabs.includes(t)), tabs.join());
  check(`${T}: opened at the first tab, one tab selected`, await dr.locator('[aria-selected="true"]').count() === 1);
  await dr.locator('[role="tab"]:text-is("Review")').click();
  check(`${T}: Review tab shows the reviewer's note`, (await dr.innerText()).includes('Reviewed in a separate request'));
  await snap(page, path.join(OUT, `c2-drawer-run-d.png`)).catch(() => {});
  await page.keyboard.press('Escape');
  check(`${T}: Esc closes the drawer and returns focus to Details`, await page.locator('.cv-drawer').count() === 0 && await page.evaluate("document.activeElement.dataset.fk") === 'rail-details');
  await rail.locator('[data-fk="rr:checks"]').click();
  check(`${T}: a rail row opens the drawer straight at that tab (one click)`, await page.locator('.cv-drawer [role="tab"][aria-selected="true"]:text-is("Checks")').count() === 1);
  await ctx.close();
}
/* ---------- C2 refinements: New Chat in the conversation, a denser Run panel, and a Details drawer that dismisses properly ---------- */
async function c2Refine(browser, width, height, tag, narrowToggle) {
  const T = `C2 refined @${tag}`, compact = width < 860 || narrowToggle;
  const ctx = await browser.newContext({viewport: {width: narrowToggle ? 1440 : width, height: narrowToggle ? 900 : height}, deviceScaleFactor: 1});
  const page = await ctx.newPage();
  const errors = [];
  page.on('console', m => { if (['error', 'warning'].includes(m.type())) errors.push(m.text()); });
  page.on('pageerror', e => errors.push('pageerror: ' + e.message));
  const fresh = () => load(page, 'c2', narrowToggle);
  const opener = compact ? 'cv-toggle' : 'rail-details';                       // the control that opens Details at this width
  const openD = async () => { await page.locator(`[data-fk="${opener}"]`).click(); await page.waitForTimeout(120); };
  const drawerCount = () => page.locator('.cv-drawer').count();
  const detailsState = () => state(page, s => !!(s.cv.drawer || s.cv.sheet));
  const gone = async () => (await drawerCount()) === 0 && !(await detailsState());
  const focusId = () => page.evaluate(() => { const a = document.activeElement; return !a || a === document.body ? 'BODY' : (a.dataset.fk || a.id || a.tagName); });
  const same = (a, b) => !!a && !!b && a.id === b.id && Math.abs(a.off - b.off) <= 2;
  const box = sel => page.locator(sel).first().boundingBox();
  const shot = async name => { if (SHOTS) await snap(page, path.join(OUT, `c2r-${name}-${tag}.png`)); };
  await fresh();

  /* -- New Chat sits in the conversation, on the message column's left edge, beside Chats and History -- */
  check(`${T}: New Chat appears once on the page, in the conversation bar and not in the app header`, await page.locator('[data-act="new-chat"]').count() === 1 && await page.locator('.cv-pane .cv-bar [data-fk="new-chat"]').count() === 1 && await page.locator('.c-head [data-act="new-chat"]').count() === 0);
  const se = await box('.cv-bar [data-fk="settings"]'), nc = await box('[data-fk="new-chat"]'), ch = await box('[data-fk="menu:chats"]'), hi = await box('[data-fk="menu:history"]'), ttl = await box('.cv-bar .ttl'), turn = await box('.timeline section.turn');
  check(`${T}: the row starts on the message column's left edge (${Math.round(se.x)} px vs ${Math.round(turn.x)} px)`, Math.abs(se.x - turn.x) <= 2, `${se.x} ${turn.x}`);
  if (!compact) check(`${T}: it is not pinned to the far-left edge of the app (${Math.round(se.x)} px in)`, se.x >= 200, se.x);
  check(`${T}: Settings is in the chat toolbar and not in the project bar`, await page.locator('.cv-bar [data-act="settings"]').count() === 1 && await page.locator('.c-head [data-act="settings"]').count() === 0 && await page.locator('[data-act="settings"]').count() === 1);
  check(`${T}: the row reads Settings · History · Chats · New Chat | chat name, on one line, close together`, [se, hi, ch, nc, ttl].every(b => Math.abs(b.y + b.height / 2 - (se.y + se.height / 2)) <= 4) && se.x < hi.x && hi.x < ch.x && ch.x < nc.x && nc.x < ttl.x && [[se, hi], [hi, ch], [ch, nc]].every(([a, b]) => b.x - (a.x + a.width) <= 16), JSON.stringify([se.x, hi.x, ch.x, nc.x, ttl.x]));
  check(`${T}: the Run panel control stays at the right of the bar`, (await box('[data-fk="cv-toggle"]')).x > ttl.x + ttl.width - 1);
  check(`${T}: New Chat is in view and stays put while the conversation scrolls`, await inView(page, page.locator('[data-fk="new-chat"]')) && await (async () => { await scrollTL(page, 0); const a = await box('[data-fk="new-chat"]'); await scrollTL(page, 99999); const b = await box('[data-fk="new-chat"]'); return a.y === b.y && a.x === b.x; })());
  const sizes = await page.evaluate(cmp => ['settings', 'new-chat', 'menu:chats', 'menu:history', 'cv-toggle', 'rail-details'].map(k => { const e = document.querySelector(`[data-fk="${k}"]`); if (!e) return k + ':absent'; const r = e.getBoundingClientRect(); return r.width >= 24 && r.height >= 24 ? 'ok' : k + ':' + Math.round(r.width) + 'x' + Math.round(r.height); }).filter(s => s !== 'ok' && !(cmp && s === 'rail-details:absent')), compact);
  check(`${T}: the changed controls are at least 24x24 px`, sizes.length === 0, sizes.join());
  check(`${T}: the conversation bar is a labelled group`, await page.locator('.cv-bar[role="group"][aria-label="Conversation"]').count() === 1);

  /* -- the Run panel: Details moved into its header, every fact once, nothing lost -- */
  if (!compact) {
    const rail = page.locator('.cv-rail'), hd = rail.locator('.cv-ph');
    check(`${T}: Details is a button in the Run panel header, and the empty footer is gone`, await hd.locator('button:text-is("Details")').count() === 1 && await rail.locator('button:text-is("Details")').count() === 1 && await rail.locator('.cv-rail-foot').count() === 0);
    const rl = await lines(rail);
    check(`${T}: no standalone Details heading and no timestamp line in the panel`, rl.filter(l => /^Details$/i.test(l)).length === 1 && !rl.some(l => /^(Today|Yesterday|Mon|Tue)\b.*\d\d:\d\d$/.test(l)), rl.join('|'));
    const dups = rl.filter((l, i) => l.length > 12 && rl.indexOf(l) !== i);
    check(`${T}: each fact appears once in the panel`, dups.length === 0, dups.join('|'));
    check(`${T}: the existing wording and values are all still there`, ['Have the shopping list use scale() output as it is, and delete its own rounding.', '2 files, +8 −3: shopping.py, test_shopping.py', '17 passed, 1 skipped',
      'Passed. The list now reuses the scaled result and the double rounding is gone.', 'Proposed', 'Checks recorded', 'Acceptance pending', 'Review and accept…'].every(x => rl.includes(x)), rl.join('|'));
    const ys = await page.evaluate(() => ['plan', 'changes', 'checks', 'review'].map(k => { const e = document.querySelector(`[data-fk="rr:${k}"]`); return e ? Math.round(e.getBoundingClientRect().top) : -1; }));
    check(`${T}: Plan, Changes, Checks, Review come first, in that order`, ys.every(y => y > 0) && ys.every((y, i) => i === 0 || y > ys[i - 1]), ys.join());
    await page.setViewportSize({width: 1440, height: 720}); await page.waitForTimeout(150);            // a laptop-sized window: the slack at 900 px would hide a regression
    const sc = await page.evaluate(() => { const b = document.querySelector('.cv-rail .cv-pb'); return b.scrollHeight - b.clientHeight; });
    check(`${T}: the panel needs no scrolling in a 720 px-high window`, sc <= 1, sc);
    await page.setViewportSize({width: 1440, height: 900}); await page.waitForTimeout(150);
    const rb = await rail.boundingBox(), bb = await box('.cv-bar'), hb = await hd.boundingBox();
    check(`${T}: the panel header and the conversation bar line up (${Math.round(hb.height)} px, same top)`, Math.abs(hb.height - bb.height) <= 1 && Math.abs(rb.y - bb.y) <= 1, JSON.stringify([hb, bb]));
    const fs = await page.evaluate(() => [...document.querySelectorAll('.cv-rail .rail-row .tx')].map(e => parseFloat(getComputedStyle(e).fontSize)));
    check(`${T}: text was trimmed by spacing, not shrunk (smallest ${Math.min(...fs)} px)`, Math.min(...fs) >= 14, fs.join());
    await shot('run');
  }

  /* -- the timestamp is still reachable: expanded metadata and History -- */
  await openD();
  const dtab = page.locator('.cv-drawer [role="tab"][data-tab="process"]');
  if (await dtab.count()) { await dtab.click(); await page.waitForTimeout(60); }
  check(`${T}: the timestamp is in the expanded metadata`, /(Today|Yesterday)\s+\d\d:\d\d/.test(await page.locator('.cv-db').innerText()));
  await shot('drawer');
  await page.keyboard.press('Escape'); await page.waitForTimeout(80);
  await page.locator('[data-fk="menu:history"]').click();
  check(`${T}: the timestamp is in History`, /(Today|Yesterday)\s+\d\d:\d\d/.test(await page.locator('.pop').innerText()));
  await page.keyboard.press('Escape');

  /* -- Details semantics -- */
  await fresh();
  const names = async () => ({exp: !compact ? await page.locator('[data-fk="rail-details"]').getAttribute('aria-expanded') : await page.locator('[data-fk="cv-toggle"]').getAttribute('aria-expanded')});
  const e0 = (await names()).exp; await openD();
  check(`${T}: the opener reports closed, then open, then closed again`, e0 === 'false' && (await names()).exp === 'true' && (await page.keyboard.press('Escape'), await page.waitForTimeout(80), (await names()).exp) === 'false', e0);
  await openD();
  check(`${T}: Details is a labelled dialog with a specific Close name`, await page.locator('.cv-drawer[role="dialog"][aria-label="Details"]').count() === 1 && await page.locator('.cv-drawer [data-act="cv-drawer-close"][aria-label="Close Details"]').count() === 1);
  const visited = new Set(); let reached = false;
  for (let i = 0; i < 30 && !reached; i++) { await page.keyboard.press('Tab'); visited.add(await focusId()); reached = await page.evaluate(() => !document.activeElement.closest('.cv-drawer') && document.activeElement !== document.body); }
  check(`${T}: Tab leaves the drawer (no keyboard trap) after ${visited.size} stops`, reached && visited.size >= 2, [...visited].join());
  check(`${T}: tabbing to the composer leaves Details open (the composer is not covered)`, await (async () => { await page.locator('#composer').focus(); await page.waitForTimeout(80); return (await drawerCount()) === 1; })());

  /* -- focus is never left hidden under Details: moving onto covered content dismisses it, focus and place kept -- */
  await fresh(); await scrollTL(page, 99999);
  await page.evaluate(() => { document.addEventListener('focusin', () => { window.__ft = Math.round(document.querySelector('.timeline').scrollTop); }, true); });
  await openD();
  let revealed = false;
  for (let i = 0; i < 20 && !revealed; i++) { await page.keyboard.press('Shift+Tab'); await page.waitForTimeout(90); revealed = (await drawerCount()) === 0; }
  const seen = await page.evaluate(() => { const a = document.activeElement, r = a.getBoundingClientRect(), h = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return {vis: !!h && (a === h || a.contains(h) || h.contains(a)), top: Math.round(document.querySelector('.timeline').scrollTop), was: window.__ft, drawerFlag: !!(window.__rf.state.cv.drawer || window.__rf.state.cv.sheet)}; });
  check(`${T}: Shift+Tab onto covered content closes Details, keeps focus visible and the scroll where it was`, revealed && seen.vis && seen.top === seen.was && !seen.drawerFlag, JSON.stringify(seen));

  /* -- every way out, each checked for: closed, same place in the conversation, focus -- */
  const timelineBlank = async () => { const t = await box('.timeline'); await page.mouse.click(compact ? 6 : 40, t.y + 120); };   // empty space: left of the chat column (desktop); the bar's left margin sits above the drawer when compact
  const paths = [
    ['its X', () => page.locator('.cv-drawer [data-act="cv-drawer-close"]').click(), opener],
    ['Escape (focus in the drawer)', async () => { await page.locator('.cv-drawer [aria-selected="true"]').focus(); await page.keyboard.press('Escape'); }, opener],
    ['Escape (focus in the composer)', async () => { await page.locator('#composer').focus(); await page.keyboard.press('Escape'); }, 'composer'],
    ['a click on empty space outside it', compact ? async () => { const b = await box('.cv-bar'); await page.mouse.click(b.x + 3, b.y + 3); } : timelineBlank, opener],
    ['a click in the composer', () => page.locator('#composer').click(), 'composer'],
    ['the opener pressed again', () => page.locator(`[data-fk="${opener}"]`).click(), opener]];
  if (!compact) paths.push(['its Run panel closing (the panel X)', () => page.locator('.cv-rail [data-act="cv-close"]').click(), 'cv-toggle'], ['its Run panel closing (the toolbar toggle)', () => page.locator('[data-fk="cv-toggle"]').click(), 'cv-toggle']);
  for (const [name, how, want] of paths) {
    await fresh(); await scrollTL(page, 700); const a0 = await anchor(page);
    await openD(); check(`${T}: [${name}] Details opened first`, (await drawerCount()) === 1);
    await how(); await page.waitForTimeout(140);
    const a1 = await anchor(page), f = await focusId();
    check(`${T}: ${name} closes Details`, await gone());
    check(`${T}: ${name} keeps the place in the conversation`, same(a0, a1), JSON.stringify([a0, a1]));
    check(`${T}: ${name} leaves keyboard focus on "${want}"`, f === want, f);
    if (name.startsWith('its Run panel')) {
      await page.locator('[data-fk="cv-toggle"]').click(); await page.waitForTimeout(100);
      check(`${T}: after ${name}, reopening the panel does not bring Details back`, (await drawerCount()) === 0 && await page.locator('.cv-rail').count() === 1);
    }
  }
  if (!compact) {
    for (const [fk, how] of [['rr:checks', 'a rail row'], ['review-t5', 'a Review and accept… link in the conversation']]) {
      await fresh(); await scrollTL(page, 99999);
      const el = page.locator(`[data-fk="${fk}"]`).first(); await el.scrollIntoViewIfNeeded(); await el.click(); await page.waitForTimeout(120);
      check(`${T}: [${how}] opens Details`, (await drawerCount()) === 1);
      await page.keyboard.press('Escape'); await page.waitForTimeout(100);
      check(`${T}: Escape after opening from ${how} returns focus to that control`, await gone() && (await focusId()) === fk, await focusId());
    }
  }

  /* -- moving on: switching chat or project, or New Chat, never leaves Details behind -- */
  await fresh(); await openD();
  await page.locator('[data-fk="menu:chats"]').click(); await page.waitForTimeout(100);
  const pop = page.locator('.pop'), items = pop.locator('[data-act="chat"]');
  const reach = await page.evaluate(() => { const p = document.querySelector('.pop .pop-i, .pop [data-act="chat"]'); if (!p) return false; const r = p.getBoundingClientRect(), h = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return !!h && p.contains(h); });
  check(`${T}: opening Chats closes Details and the menu is on top and clickable`, (await drawerCount()) === 0 && await pop.count() === 1 && reach);
  const before = await state(page, s => s.chatId);
  await items.nth(1).click().catch(() => {}); await page.waitForTimeout(100);
  const after = await state(page, s => s.chatId);
  check(`${T}: picking another chat switches to it and Details is not there`, after !== before && await gone(), `${before} -> ${after}`);
  await fresh(); await openD(); const c0 = await clicks(page);
  await page.locator('[data-act="project"][data-id="reading"]').first().click();
  await page.locator('[data-act="new-chat"]').first().click(); await page.waitForTimeout(100);
  const blank = await state(page, s => ({chat: s.chatId, project: s.project}));
  check(`${T}: with Details open, a recent project then New Chat is still two clicks to a blank Reading Room chat`, (await clicks(page)) - c0 === 2 && blank.chat === null && blank.project === 'reading' && await gone() && await focusId() === 'composer', JSON.stringify(blank));
  await shot('newchat');
  await fresh(); const c1 = await clicks(page);
  await page.locator('[data-act="new-chat"]').first().click(); await page.waitForTimeout(80);
  check(`${T}: New Chat in the same project is one click`, (await clicks(page)) - c1 === 1 && await state(page, s => s.chatId) === null);

  for (const k of ['project', 'new-chat', 'chat']) {                           // a route that bypasses the click handler must not leave Details behind either
    await fresh(); await openD();
    await page.evaluate(`(() => { const o = S.chats.find(c => c.project === S.project && c.id !== S.chatId); ACT[${JSON.stringify(k)}]({id: ${JSON.stringify(k)} === 'project' ? 'reading' : o.id}); render(); })()`);
    check(`${T}: moving on by "${k}" without a click still leaves no Details open`, await gone());
  }

  /* -- inside the drawer is not outside -- */
  await fresh(); await openD();
  await page.locator('.cv-db').click({position: {x: 30, y: 30}}); await page.locator('.cv-drawer [role="tab"]').nth(1).click(); await page.waitForTimeout(80);
  check(`${T}: clicking inside the drawer, or on one of its tabs, keeps it open`, (await drawerCount()) === 1 && await page.locator('.cv-drawer [aria-selected="true"]').count() === 1);
  const drb = await page.locator('.cv-db').boundingBox(), outX = compact ? 6 : 40, outY = compact ? (await box('.cv-bar')).y + 4 : (await box('.timeline')).y + 120;
  await page.mouse.move(drb.x + 40, drb.y + 20); await page.mouse.down(); await page.mouse.move(outX, outY, {steps: 6}); await page.mouse.up(); await page.waitForTimeout(100);
  check(`${T}: a drag-select that starts inside and ends outside does not close it`, (await drawerCount()) === 1);

  /* -- the Accept confirmation is a separate dialog and is unchanged -- */
  await fresh(); await openD();
  const st0 = await state(page, s => s.chats.map(c => c.turns.map(t => t.status).join()).join('|'));
  await page.locator('.cv-drawer [data-act="detail"][data-tab="decision"], [data-fk="cv-next"]').first().click(); await page.waitForTimeout(100);
  await page.locator('.cv-drawer [data-act="accept-open"]').click(); await page.waitForTimeout(120);
  const modal = page.locator('#overlay .modal');
  const mt = await modal.innerText();
  check(`${T}: Accept still opens its own confirmation, over Details, with its text and the explicit Accept button`, await modal.count() === 1 && mt.includes('Accept candidate') && mt.includes('Nothing is merged, rewritten or pushed.') && await modal.locator('[data-act="accept-confirm"]').count() === 1 && (await drawerCount()) === 1);
  await modal.locator('p').first().click(); await page.waitForTimeout(80);
  check(`${T}: clicking inside that dialog neither closes it nor closes Details`, await modal.count() === 1 && (await drawerCount()) === 1);
  await page.keyboard.press('Escape'); await page.waitForTimeout(100);
  check(`${T}: Escape closes only the Accept dialog (Details stays, focus returns to the button that opened it)`, await modal.count() === 0 && (await drawerCount()) === 1 && await focusId() === 'accept-open', await focusId());
  await page.locator('.cv-drawer [data-act="accept-open"]').click(); await page.waitForTimeout(100);
  await modal.locator('[data-act="accept-confirm"]').click(); await page.waitForTimeout(100);
  check(`${T}: confirming is still explicit, simulated and changes nothing`, (await modal.innerText()).includes('This prototype never accepts anything.') && await state(page, s => s.chats.map(c => c.turns.map(t => t.status).join()).join('|')) === st0);
  await page.keyboard.press('Escape'); await page.waitForTimeout(60);
  check(`${T}: no way of dismissing Details accepted or changed any task (${st0.split('|').length} chats unchanged)`, await state(page, s => s.chats.map(c => c.turns.map(t => t.status).join()).join('|')) === st0);

  check(`${T}: no horizontal overflow and no console errors or warnings`, (await page.evaluate('document.documentElement.scrollWidth - innerWidth')) <= 0 && errors.length === 0, errors.join(' | '));
  await ctx.close();
}
async function onlyC3(browser) {
  const T = 'C3 expand';
  const ctx = await browser.newContext({viewport: {width: 1440, height: 900}});
  const page = await ctx.newPage(); await load(page, 'c3');
  const pw = async () => (await topOf(page, '.cv-body > .cv-panel')).width;
  const r0 = (await pw()) / 1440;
  check(`${T}: starts as a balanced split (panel ${Math.round(r0 * 100)}%)`, r0 > 0.4 && r0 < 0.52, r0);
  await scrollTL(page, 700);
  const a0 = await anchor(page);
  await page.locator('[data-fk="cv3-expand"]').click();
  const r1 = (await pw()) / 1440, tw = (await topOf(page, '.timeline')).width;
  const aMid = await anchor(page);
  check(`${T}: the chat is reflowed to ${Math.round(tw)} px but the message you were reading stays in place`, a0 && aMid && a0.id === aMid.id && Math.abs(a0.off - aMid.off) <= 3, JSON.stringify([a0, aMid]));
  check(`${T}: Expand gives the panel most of the width (${Math.round(r1 * 100)}%) and keeps a usable chat (${Math.round(tw)} px)`, r1 > 0.62 && tw >= 340);
  check(`${T}: expanded is a list plus a reading pane, opened at Changes`, await page.locator('.cv3-md').count() === 1 && (await page.locator('.cv3-detail h3').innerText()) === 'Changes');
  const diff = await page.locator('.cv3-detail .diff').first().evaluate(el => ({sh: el.scrollHeight, ch: el.clientHeight, mh: getComputedStyle(el).maxHeight}));
  check(`${T}: the diff is shown whole, not in a 300 px box`, diff.mh === 'none' && diff.sh <= diff.ch + 1, JSON.stringify(diff));
  const dc = await dockClear(page);
  check(`${T}: status and composer stay visible while expanded`, dc.composer && dc.status && dc.inView);
  await snap(page, path.join(OUT, `c3-expanded-d.png`)).catch(() => {});
  await page.locator('[data-fk="rr:review"]').click();
  check(`${T}: picking a row changes the reading pane`, (await page.locator('.cv3-detail h3').innerText()) === 'Review');
  await page.locator('[data-fk="cv3-expand"]').click();
  const a2 = await anchor(page), r2 = (await pw()) / 1440;
  check(`${T}: Restore returns to the balanced split`, Math.abs(r2 - r0) < 0.01, r2);
  check(`${T}: and to the very message you were reading`, a0 && a2 && a0.id === a2.id && Math.abs(a0.off - a2.off) <= 3, JSON.stringify([a0, a2]));
  check(`${T}: the row you were reading is still open`, await page.locator('[data-fk="rr:review"][aria-expanded="true"]').count() === 1);
  await page.locator('[data-fk="cv3-expand"]').click(); await page.keyboard.press('Escape');
  check(`${T}: Esc also restores`, Math.abs((await pw()) / 1440 - r0) < 0.01);
  await page.locator('[data-fk="settings"]').click();
  check(`${T}: Settings opens in the expanded panel with its own list, not squeezed beside Details`, await page.locator('.cv-panel[aria-label="Settings"] .cv3-md').count() === 1 && (await pw()) / 1440 > 0.62);
  await page.locator('[data-act="cv3-back"]').click();
  check(`${T}: Back to run returns to the Run view`, await page.locator('.cv-panel[aria-label="Run panel"]').count() === 1);
  await ctx.close();
}
async function onlyC4(browser) {
  const T = 'C4 drill-in+page';
  const ctx = await browser.newContext({viewport: {width: 1440, height: 900}});
  const page = await ctx.newPage(); await load(page, 'c4');
  await page.locator('[data-fk="rr:plan"]').click();
  const panel = page.locator('.cv-body > .cv-panel');
  check(`${T}: a row drills into its section with a Back control`, await panel.locator('.back').count() === 1 && (await panel.locator('h3').first().innerText()) === 'Plan' && await panel.locator('.rr').count() === 0);
  check(`${T}: while drilled in, Review and accept… is back by the composer (it is not in view in the panel)`, await page.locator('.dock [data-act="detail"]').count() === 1 && await panel.locator('[data-fk="cv-next"]').count() === 0);
  await page.locator('.back').click();
  check(`${T}: Back returns to the run overview with focus on the row`, await panel.locator('.rr').count() >= 5 && await page.evaluate("document.activeElement.dataset.fk") === 'rr:plan' && await page.locator('.dock [data-act="detail"]').count() === 0);
  await scrollTL(page, 500);
  const a0 = await anchor(page);
  await page.locator('[data-fk="settings"]').click();
  const pg = page.locator('.cv4-page');
  check(`${T}: Settings is its own page: the run panel is gone, so nothing competes`, await pg.count() === 1 && await page.locator('.cv-panel, .cv-rail').count() === 0 && await page.locator('.cv-body > .cv-pane').count() === 0);
  const inner = await pg.locator('.cv4-main .in').boundingBox();
  check(`${T}: the page is roomy (${Math.round(inner.width)} px of content, section list beside it)`, inner.width >= 700 && await pg.locator('.cv4-nav button').count() === 4);
  await snap(page, path.join(OUT, `c4-page-d.png`)).catch(() => {});
  await page.locator('[data-act="settings-close"]').click();
  const a1 = await anchor(page);
  check(`${T}: Back to chat returns to the same message`, a0 && a1 && a0.id === a1.id && Math.abs(a0.off - a1.off) <= 3, JSON.stringify([a0, a1]));
  await page.locator('[data-fk="settings"]').click(); await page.keyboard.press('Escape');
  check(`${T}: Esc leaves the Settings page`, await page.locator('.cv4-page').count() === 0);
  await page.locator('[data-fk="settings"]').click();
  await page.locator('[data-act="new-chat"]').click();
  check(`${T}: New Chat from the Settings page goes straight to a blank composer`, await page.locator('.cv4-page').count() === 0 && await page.evaluate("document.activeElement.id") === 'composer');
  await ctx.close();
}
async function onlyC5(browser) {
  const T = 'C5 tiles';
  const ctx = await browser.newContext({viewport: {width: 1440, height: 900}});
  const page = await ctx.newPage(); await load(page, 'c5');
  const t1 = await page.locator('[data-fk="rr:plan"]').boundingBox(), t2 = await page.locator('[data-fk="rr:changes"]').boundingBox();
  check(`${T}: evidence is a two-column grid of tiles (Plan beside Changes)`, Math.abs(t1.y - t2.y) <= 2 && t2.x > t1.x + 60);
  const nx = page.locator('.cv5-next');
  const pb = await page.locator('.cv-body > .cv-panel').boundingBox(), nb = await nx.boundingBox();
  check(`${T}: the next action is pinned to the foot of the panel`, nb.y + nb.height >= pb.y + pb.height - 2 && await nx.locator('button:text-is("Review and accept…")').count() === 1);
  await page.locator('[data-fk="rr:changes"]').click();
  const open = await page.locator('.tile.open').boundingBox();
  check(`${T}: an opened tile spans the panel and shows its detail inline`, open.width > t1.width * 1.8 && await page.locator('.tile-body .diff').count() >= 1);
  await page.evaluate("document.querySelector('.cv-pb').scrollTop = 400");
  check(`${T}: the pinned next action stays in view while the evidence scrolls`, (await nx.boundingBox()).y + (await nx.boundingBox()).height >= pb.y + pb.height - 2 && await inView(page, nx));
  await snap(page, path.join(OUT, `c5-tile-open-d.png`)).catch(() => {});
  await nx.locator('button').click();
  check(`${T}: Next opens the Decision tile, and the pinned bar then steps aside (no duplicate action)`, await page.locator('.tile.open[data-tab="decision"]').count() === 1 && await page.locator('.cv5-next').count() === 0 && await page.locator('.tile-body button:text-is("Review and accept…")').count() === 1);
  await page.locator('[data-fk="settings"]').click();
  const sh = page.locator('.modal.xl');
  const heads = await sh.locator('.sx3 > section > h3').allTextContents();
  check(`${T}: Settings shows Projects, Models and Appearance together on one sheet`, heads.join() === 'Projects,Models,Appearance' && (await Promise.all([0, 1, 2].map(i => sh.locator('.sx3 > section').nth(i).isVisible()))).every(Boolean));
  const cols = await sh.locator('.sx3 > section').evaluateAll(els => els.map(e => Math.round(e.getBoundingClientRect().width)));
  check(`${T}: three roomy columns (${cols.join(' / ')} px)`, cols.every(w => w >= 340));
  await sh.locator('.ap-cell[data-preset="red"][data-accent="amber"]').click();
  check(`${T}: one matrix click sets both theme and accent`, (await state(page, s => s.theme.preset + '/' + s.theme.accent)) === 'red/amber');
  await snap(page, path.join(OUT, `c5-sheet-d.png`)).catch(() => {});
  await ctx.close();
}

/* ---------- every state at desktop: the panel never repeats the dock ---------- */
async function states(browser, v) {
  const T = `${NAMES[v]} states`;
  const ctx = await browser.newContext({viewport: {width: 1440, height: 900}});
  const page = await ctx.newPage(); await load(page, v);
  const panel = panelOf(page, v);
  const get = async () => ({p: (await lines(panel)).join('\n'), dock: (await lines(page.locator('.dock'))).join('\n'), label: (await page.locator('.dock .c-stat .c-chip b').innerText()).trim(), det: (await page.locator('.dock .c-stat .det').innerText()).trim()});
  const once = (s, sub) => s.split(sub).length - 1;
  /* accepted: the case from the review */
  await page.locator('[data-act="project"][data-id="tides"]').first().click();
  await page.locator('[data-fk="menu:chats"]').click();
  await page.locator('[data-fk="chat:c-moon"]').click();
  let s = await get();
  check(`${T}: Accepted shows "Accepted into main." once in the sidebar and the label "Accepted" not at all`, s.label === 'Accepted' && once(s.p, 'Accepted into main.') === 1 && !/^Accepted$/m.test(s.p), s.p.slice(0, 200));
  check(`${T}: the dock carries the status once (label and detail)`, s.dock.includes('Accepted') && once(s.dock, 'Accepted into main.') === 1);
  check(`${T}: an accepted task has no Next button and no redundant Details button`, await panel.locator('[data-fk="cv-next"]').count() === 0 && await page.locator('.dock [data-act="detail"]').count() === 0 && await panel.locator('button:text-is("Details")').count() === (v === 'c2' ? 1 : 0));
  /* moved */
  await page.locator('[data-act="project"][data-id="reading"]').first().click();
  s = await get();
  check(`${T}: a candidate that cannot be accepted: one "Why it cannot be accepted", in the panel`, s.label === 'Candidate ready' && await panel.locator('button:text-is("Why it cannot be accepted")').count() === 1 && await page.locator('.dock button:text-is("Why it cannot be accepted")').count() === 0, s.label);
  check(`${T}: its stage says Acceptance blocked once`, once(s.p, 'Acceptance blocked') === 1);
  /* needs an answer and stopped-unrecoverable chats show no Next and no status in the panel */
  await page.locator('[data-act="project"][data-id="pantry"]').first().click();
  await page.locator('[data-fk="menu:chats"]').click();
  await page.locator('[data-fk="chat:c-week"]').click();
  s = await get();
  check(`${T}: a question waiting for you: status by the composer, nothing repeated in the panel`, s.label === 'Needs your answer' && !s.p.includes('Needs your answer') && !s.p.includes('One question before'));
  /* run states from the harness on the long chat */
  await page.locator('[data-fk="menu:chats"]').click();
  await page.locator('[data-fk="chat:c-scale"]').click();
  await page.click('[data-h="sim"][data-v="running"]');
  s = await get();
  check(`${T}: Running: the panel shows the current stage, the dock shows Running`, s.label === 'Running' && await panel.locator('.stages.live').innerText() === 'Checking' && !/^Running$/m.test(s.p));
  await page.click('[data-h="sim"][data-v="stopped"]');
  s = await get();
  check(`${T}: Stopped: Continue only beside the composer; no stage and no duplicate in the panel`, s.label === 'Stopped' && await page.locator('.dock [data-act="continue"]').count() === 1 && await panel.locator('.stages').count() === 0 && !s.p.includes('interrupted'));
  await ctx.close();
}

(async () => {
  const browser = await chromium.launch();
  for (const v of VARIANTS) {
    console.log('·', NAMES[v], 'desktop');
    await journey(browser, v, 1440, 900, 'desktop', false);
    console.log('·', NAMES[v], 'narrow 700');
    await journey(browser, v, 700, 820, 'narrow', false);
    console.log('·', NAMES[v], 'Narrow 680 toggle');
    await journey(browser, v, 700, 820, 'toggle680', true);
    await states(browser, v);
  }
  const only = {c1: onlyC1, c2: onlyC2, c3: onlyC3, c4: onlyC4, c5: onlyC5};
  for (const v of VARIANTS) { console.log('·', NAMES[v], 'specific'); await only[v](browser); }
  if (VARIANTS.includes('c2')) for (const [w, h, tag, tog] of [[1440, 900, 'desktop', false], [700, 820, 'narrow', false], [700, 820, 'toggle680', true]]) { console.log('·', NAMES.c2, 'refinements', tag); await c2Refine(browser, w, h, tag, tog); }
  await browser.close();
  const failed = results.filter(r => !r.ok);
  fs.writeFileSync(path.join(OUT, 'results-c.json'), JSON.stringify({total: results.length, failed: failed.length, results}, null, 1));
  console.log(`\n${results.length - failed.length}/${results.length} checks passed` + (failed.length ? `, ${failed.length} FAILED` : ''));
  process.exit(failed.length ? 1 : 0);
})();
