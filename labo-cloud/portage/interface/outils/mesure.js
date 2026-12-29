// Mesure + preuve d'identité pour Interface.html (téléphone simulé : 390×844, CPU ×4), dérivé de portage/vitesse/client/outils/mesure.js.
// node mesure.js <Interface.html> <instantané.json> <sortie.json> [--reps=3] [--cpu=4] [--now=ISO] [--capture=<dossier captures>] [--tag=avant]
// Sortie : temps médians (ouverture à froid, chaque onglet principal, « Mettre à jour ») ; avec --capture : HTML rendu de chaque onglet
// (<sortie>.html.json) et une capture d'écran téléphone par onglet (<dossier>/<tag>_<onglet>.jpg).
// Les instantanés (données de la ligue) restent dans /home/claude/lab/interface (jamais dans ce dossier).
'use strict';
const fs = require('fs'), path = require('path'), zlib = require('zlib');
const puppeteer = require('/opt/npm-tools/node_modules/puppeteer');
const [HTML, SNAP, OUT] = process.argv.slice(2);
const opt = Object.fromEntries(process.argv.slice(5).map(a => { const [k, v] = a.replace(/^--/, '').split('='); return [k, v === undefined ? true : v]; }));
const REPS = +(opt.reps || 3), CPU = +(opt.cpu || 4), TAG = opt.tag || 'x';
// onglets principaux (usage réel d'Ulysse) ; « cal » = la carte Calibration (avant : dans Stratégie ; après : son propre onglet)
const TABS = ['week', 'todo', 'team', 'board', 'tx', 'search', 'cal'].concat(opt.tous ? ['trade', 'waivers', 'pred', 'strat', 'about', 'trend', 'log'] : []);   // --tous : aussi les pages de « Plus »
const snapTxt = fs.readFileSync(SNAP, 'utf8'), snap = JSON.parse(snapTxt);
const NOW = Date.parse(opt.now || (snap.updated.replace(' ', 'T') + ':00-05:00'));
const snap2 = Object.assign({}, snap, { updated: snap.updated + ' (2)' });   // « Mettre à jour » : mêmes données, horodatage différent
const gz = t => zlib.gzipSync(Buffer.from(t, 'utf8')).toString('base64');
const Z1 = gz(snapTxt), Z2 = gz(JSON.stringify(snap2));
const STUB = fs.readFileSync(path.join(__dirname, 'stub.js'), 'utf8');
const med = a => { const b = a.filter(x => x != null).sort((x, y) => x - y); return b.length ? +b[Math.floor(b.length / 2)].toFixed(1) : null; };
// « complet » : plus aucune tâche longue (> 50 ms) depuis 300 ms (le travail différé est fini)
const quiet = page => page.evaluate(() => new Promise(r => { const t0 = performance.now(); let last = performance.now();
  const po = new PerformanceObserver(l => l.getEntries().forEach(e => { last = Math.max(last, e.startTime + e.duration); })); po.observe({ type: 'longtask' });
  const chk = () => performance.now() - last > 300 ? (po.disconnect(), r(last - t0)) : setTimeout(chk, 50); setTimeout(chk, 50); }));
const frame = () => new Promise(r => requestAnimationFrame(() => setTimeout(r, 0)));

async function newPage(browser, dsf) {
  const ctx = await (browser.createBrowserContext ? browser.createBrowserContext() : browser.createIncognitoBrowserContext());   // copie locale vide à chaque essai
  const page = await ctx.newPage();
  const cdp = await page.target().createCDPSession();
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: CPU });
  await page.setViewport({ width: 390, height: 844, deviceScaleFactor: dsf, isMobile: true, hasTouch: true });
  await page.setRequestInterception(true);
  page.on('request', r => /^https?:/.test(r.url()) ? r.abort() : r.continue());
  const errs = []; page.on('pageerror', e => errs.push(e.message));
  await page.evaluateOnNewDocument(`window.__SNAPZ=${JSON.stringify(Z1)};window.__SNAPZ2=${JSON.stringify(Z2)};window.__NOW=${NOW};`);
  await page.evaluateOnNewDocument(STUB);
  return { page, cdp, errs };
}
const waitRenders = (page, n) => page.waitForFunction(n => window.__LOG && window.__LOG.renders.length >= n && window.__LOG.renders.slice(-1)[0].frame != null, { timeout: 120000, polling: 50 }, n);
// ouvre un onglet : setTab (avant : « cal » = Stratégie, on garde la carte Calibration)
async function openTab(page, t) {
  return page.evaluate(async t => {
    window.__seed(777); const n = window.__LOG.renders.length, t0 = performance.now();
    const real = t === 'cal' && !(typeof TLABEL !== 'undefined' && TLABEL.cal) ? 'strat' : t;
    setTab(real);
    await new Promise(r => requestAnimationFrame(() => setTimeout(r, 0)));
    const e = window.__LOG.renders[n];
    return { shown: performance.now() - t0, js: e ? e.js : null, real };
  }, t);
}
const grab = (page, t) => page.evaluate(t => {
  const v = document.getElementById('view');
  if (t === 'cal') { const c = [...v.querySelectorAll('.card')].find(x => (x.querySelector('h2') || {}).textContent === 'Calibration des chances de victoire'); return c ? c.outerHTML : '(absente)'; }
  return document.getElementById('stamp').textContent + '\n' + v.innerHTML;
}, t);

async function one(browser, rep) {
  const { page, errs } = await newPage(browser, 3);
  const res = { rep };
  // 1) ouverture à froid (aucune copie locale) : premier affichage utile = 1re image après le 1er rendu ; complet = travail différé fini
  await page.goto('file://' + path.resolve(HTML), { waitUntil: 'load' });
  await waitRenders(page, 1);
  const q0 = await quiet(page);
  Object.assign(res, await page.evaluate(() => {
    const L = window.__LOG, r0 = L.renders[0], a = L.arrive.find(x => x.k === 'getAppDataZ');
    return { cold_arrive: a && a.t, cold_firstUseful: r0.t0 + r0.frame, cold_arriveToShow: r0.t0 + r0.frame - a.t, cold_renderJs: r0.js };
  }));
  res.cold_complete = await page.evaluate(() => { const a = window.__LOG.arrive.find(x => x.k === 'getAppDataZ'); return a ? performance.now() - a.t : null; }) - 300;
  // 2) chaque onglet principal
  res.tabs = {}; const html = {};
  for (const t of TABS) {
    const r = await openTab(page, t); const done = await quiet(page);
    if (opt.tous) { await openTab(page, t); await quiet(page); }   // 2e ouverture : les données chargées à part (matchs d'un joueur…) sont arrivées
    res.tabs[t] = { shown: +r.shown.toFixed(1), js: r.js && +r.js.toFixed(1), complete: +Math.max(r.shown, done).toFixed(1) };
    html['tab:' + t] = await grab(page, t);
  }
  // 2b) scénarios de plus (mêmes chiffres attendus) : recherche, autre équipe, chaque objectif de « Que faire », autre point de vue, fiches
  if (opt.extra !== 'non') {
    const ex = await page.evaluate(async () => {
      const out = {}, fr = () => new Promise(r => requestAnimationFrame(() => setTimeout(r, 0))), wait = ms => new Promise(r => setTimeout(r, ms));
      const v = () => document.getElementById('stamp').textContent + '\n' + document.getElementById('view').innerHTML;
      window.__seed(777); setTab('search'); SQ = 'ma'; render(); await fr(); await wait(400); out['x:search:ma'] = v();
      SQ = 'MTL'; render(); await fr(); await wait(400); out['x:search:MTL'] = v(); SQ = '';
      const others = D.teams.map(t => t.team).filter(t => t !== D.me);
      setTab('team'); TEAMV = others[2]; render(); await fr(); await wait(400); out['x:team:autre'] = v(); TEAMV = '';
      for (const h of ['best', 'court', 'hail', 'long']) { WK.h = h; QF.plan = ''; setTab('todo'); await fr(); await wait(400); out['x:todo:' + h] = v(); }
      WK.h = 'best'; POV = others[0]; setTab('todo'); await fr(); await wait(400); out['x:todo:pov'] = v(); POV = '';
      setTab('week'); WKV.sel = others[3]; render(); await fr(); await wait(400); out['x:week:autreduel'] = v(); WKV.sel = null;
      setTab('week'); await fr(); await wait(400);
      const m = D.teams.find(t => t.team === D.me);
      [m.players[0], m.players[5], m.players.find(p => p.grp === 'G'), D.waivers[0]].forEach((p, i) => { window.__seed(99); openSheet(p); out['x:fiche:' + i] = document.getElementById('psheet').innerHTML; closeSheet(); });
      return out;
    });
    Object.assign(html, ex);
  }
  // 3) « Mettre à jour » depuis Semaine
  await page.evaluate(() => { window.__seed(777); setTab('week'); }); await quiet(page);
  const nR = await page.evaluate(() => window.__LOG.renders.length);
  await page.evaluate(() => { window.__seed(777); document.getElementById('refresh').click(); });
  await waitRenders(page, nR + 1);
  await quiet(page);
  Object.assign(res, await page.evaluate(nR => { const L = window.__LOG, a = L.arrive.filter(x => x.k === 'refreshFromAppZ').slice(-1)[0], r = L.renders[nR];
    return { refresh_arriveToShow: r.t0 + r.frame - a.t, refresh_renderJs: r.js, refresh_complete: performance.now() - a.t - 300 }; }, nR));
  html['refresh:week'] = await grab(page, 'week');
  res.errs = errs.slice(0, 10);
  await page.close();
  return { res, html };
}
async function shots(browser, dir) {
  const { page } = await newPage(browser, 2);
  await page.goto('file://' + path.resolve(HTML), { waitUntil: 'load' }); await waitRenders(page, 1); await quiet(page);
  for (const t of TABS) {
    const r = await openTab(page, t); await quiet(page);
    if (t === 'cal' && r.real === 'strat') await page.evaluate(() => { const c = [...document.querySelectorAll('#view .card')].find(x => (x.querySelector('h2') || {}).textContent === 'Calibration des chances de victoire'); if (c) window.scrollTo(0, c.getBoundingClientRect().top + window.scrollY - 120); });
    await new Promise(r => setTimeout(r, 200));
    await page.screenshot({ path: path.join(dir, TAG + '_' + t + '.jpg'), type: 'jpeg', quality: 70 });
  }
  if (await page.evaluate(() => typeof TLABEL !== 'undefined' && !!TLABEL.plus)) {   // nouveau menu « Plus »
    await page.evaluate(() => document.querySelector('#tabs [data-g="outils"]').click()); await quiet(page);
    await page.screenshot({ path: path.join(dir, TAG + '_plus.jpg'), type: 'jpeg', quality: 70 });
  }
  await page.close();
}
(async () => {
  const browser = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: 'new', args: ['--no-sandbox', '--disable-dev-shm-usage'] });
  const runs = []; let html = null;
  for (let i = 0; i < REPS; i++) { const r = await one(browser, i); runs.push(r.res); if (!html) html = r.html; else Object.keys(html).forEach(k => { if (html[k] !== r.html[k]) console.error('ATTENTION : rendu non déterministe', k); });
    console.error('rep', i, JSON.stringify(r.res.tabs), r.res.errs); }
  if (opt.capture) await shots(browser, opt.capture);
  await browser.close();
  const keys = Object.keys(runs[0]).filter(k => typeof runs[0][k] === 'number');
  const sum = {}; keys.forEach(k => sum[k] = med(runs.map(r => r[k])));
  sum.tabs = {}; TABS.forEach(t => sum.tabs[t] = { shown: med(runs.map(r => r.tabs[t].shown)), js: med(runs.map(r => r.tabs[t].js)), complete: med(runs.map(r => r.tabs[t].complete)) });
  fs.writeFileSync(OUT, JSON.stringify({ html: HTML, cpu: CPU, reps: REPS, median: sum, errs: runs[0].errs, runs }, null, 1));
  fs.writeFileSync(OUT.replace(/\.json$/, '.html.json'), JSON.stringify(html));
  console.log(JSON.stringify(sum));
})();
