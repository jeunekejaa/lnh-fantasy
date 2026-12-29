// Mesure du travail du navigateur pour Interface.html (téléphone simulé : 390×844, CPU ×4).
// node mesure.js <Interface.html> <instantané.json> <sortie.json> [--reps=3] [--cpu=4] [--fonts] [--capture] [--profile=tab]
// Les données personnelles de la ligue restent dans /home/claude/lab/vitesse_client (jamais dans ce dossier).
const fs = require('fs'), path = require('path'), zlib = require('zlib');
const puppeteer = require('/opt/npm-tools/node_modules/puppeteer');
const [HTML, SNAP, OUT] = process.argv.slice(2);
const opt = Object.fromEntries(process.argv.slice(5).map(a => { const [k, v] = a.replace(/^--/, '').split('='); return [k, v === undefined ? true : v]; }));
const REPS = +(opt.reps || 3), CPU = +(opt.cpu || 4);
const TABS = ['week', 'todo', 'board', 'tx', 'team', 'trade', 'waivers', 'search', 'pred', 'strat', 'about', 'trend', 'log'];
const snapTxt = fs.readFileSync(SNAP, 'utf8'), snap = JSON.parse(snapTxt);
const snap2 = Object.assign({}, snap, { updated: snap.updated + ' (2)' });   // « Mettre à jour » : mêmes données, horodatage différent → rendu complet
const gz = t => zlib.gzipSync(Buffer.from(t, 'utf8')).toString('base64');
const Z1 = gz(snapTxt), Z2 = gz(JSON.stringify(snap2));
const STUB = fs.readFileSync(path.join(__dirname, 'stub.js'), 'utf8');
const med = a => { const b = a.filter(x => x != null).sort((x, y) => x - y); return b.length ? +b[Math.floor(b.length / 2)].toFixed(1) : null; };
const settle = page => page.evaluate(() => new Promise(r => { let n = 0; const tick = () => (++n >= 3 ? r() : requestAnimationFrame(() => setTimeout(tick, 0))); tick(); }));

async function newPage(browser) {
  const page = await browser.newPage();
  const cdp = await page.target().createCDPSession();
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: CPU });
  await page.setViewport({ width: 390, height: 844, deviceScaleFactor: 3, isMobile: true, hasTouch: true });
  await page.setRequestInterception(true);
  page.on('request', r => (/^https?:/.test(r.url()) && !opt.fonts) ? r.abort() : r.continue());
  const errs = []; page.on('pageerror', e => errs.push(e.message)); page.on('console', m => { if (m.type() === 'error') errs.push('console: ' + m.text()); });
  await page.evaluateOnNewDocument(`window.__SNAPZ=${JSON.stringify(Z1)};window.__SNAPZ2=${JSON.stringify(Z2)};window.__NOW=${Date.parse('2026-11-26T15:30:00-05:00')};`);
  await page.evaluateOnNewDocument(STUB);
  return { page, cdp, errs };
}
const waitRenders = (page, n) => page.waitForFunction(n => window.__LOG && window.__LOG.renders.length >= n && window.__LOG.renders.slice(-1)[0].frame != null, { timeout: 120000, polling: 50 }, n);

async function one(browser, rep) {
  const { page, cdp, errs } = await newPage(browser);
  const res = { rep };
  // 1) ouverture à froid (aucune copie locale)
  let trace = null;
  if (opt.trace) await page.tracing.start({ categories: ['devtools.timeline', 'v8', 'disabled-by-default-v8.compile', 'blink.user_timing'] });
  await page.goto('file://' + path.resolve(HTML), { waitUntil: 'load' });
  await waitRenders(page, 1); await settle(page);
  if (opt.trace) trace = JSON.parse(Buffer.from(await page.tracing.stop()).toString("utf8"));
  Object.assign(res, await page.evaluate(() => {
    const L = window.__LOG, r0 = L.renders[0], a = L.arrive.find(x => x.k === 'getAppDataZ');
    const nav = performance.getEntriesByType('navigation')[0], fcp = performance.getEntriesByName('first-contentful-paint')[0];
    return { cold_dcl: nav.domContentLoadedEventEnd, cold_fcp: fcp ? fcp.startTime : null, cold_arrive: a && a.t,
             cold_firstUseful: r0.t0 + r0.frame, cold_arriveToShow: r0.t0 + r0.frame - a.t, cold_renderJs: r0.js, cold_renders: L.renders.length };
  }));
  if (trace) {
    const ev = trace.traceEvents; let comp = 0, evalS = 0, parse = 0;
    ev.forEach(e => { if (e.ph !== 'X' || !e.dur) return;
      if (e.name === 'EvaluateScript') evalS = Math.max(evalS, e.dur / 1000);
      if (/^(v8\.compile|V8\.CompileCode|v8\.compileModule)$/.test(e.name)) comp += e.dur / 1000;
      if (/^(v8\.parseOnBackground|V8\.ParseProgram|v8\.parseScript|V8\.ParseFunction)$/.test(e.name)) parse += e.dur / 1000; });
    res.script_evaluate = +evalS.toFixed(1); res.script_compile = +comp.toFixed(1); res.script_parse = +parse.toFixed(1);
  }
  // 2) chaque onglet : rendu complet (JS + mise en page + peinture)
  res.tabs = {}; const html = {};
  for (const t of TABS) {
    const r = await page.evaluate(async t => {
      window.__seed(777); const n = window.__LOG.renders.length, t0 = performance.now();
      setTab(t);
      await new Promise(r => requestAnimationFrame(() => setTimeout(r, 0)));
      const e = window.__LOG.renders[n];
      return { all: performance.now() - t0, js: e ? e.js : null, html: document.getElementById('view').innerHTML, stamp: document.getElementById('stamp').textContent };
    }, t);
    res.tabs[t] = { all: +r.all.toFixed(1), js: r.js && +r.js.toFixed(1) }; html['tab:' + t] = r.stamp + '\n' + r.html;
  }
  // fiches joueur (3 de mon équipe, 1 joueur libre)
  if (opt.capture) {
    const sh = await page.evaluate(() => { const out = {}, m = D.teams.find(t => t.team === D.me);
      [m.players[0], m.players[5], m.players.find(p => p.grp === 'G'), D.waivers[0]].forEach((p, i) => { window.__seed(99); openSheet(p); out['sheet:' + i + ':' + p.name] = document.getElementById('psheet').innerHTML; closeSheet(); });
      return out; });
    Object.assign(html, sh);
  }
  // 3) « Mettre à jour » depuis l'onglet Semaine : réception des nouvelles données → affichage
  await page.evaluate(() => { window.__seed(777); setTab('week'); }); await settle(page);
  const nR = await page.evaluate(() => window.__LOG.renders.length);
  await page.evaluate(() => { window.__seed(777); document.getElementById('refresh').click(); });
  await waitRenders(page, nR + 1); await settle(page);
  Object.assign(res, await page.evaluate(nR => { const L = window.__LOG, a = L.arrive.filter(x => x.k === 'refreshFromAppZ').slice(-1)[0], r = L.renders[L.renders.length - 1];
    return { refresh_arriveToShow: r.t0 + r.frame - a.t, refresh_renderJs: r.js, refresh_renders: L.renders.length - nR }; }, nR));
  html['refresh:week'] = await page.evaluate(() => document.getElementById('stamp').textContent + '\n' + document.getElementById('view').innerHTML);
  // 4) ouverture « chaude » (copie locale présente, puis données fraîches identiques)
  await page.evaluate(() => { localStorage.setItem('snap', JSON.stringify(D)); localStorage.setItem('snapTs', String(Date.now())); });
  await page.reload({ waitUntil: 'load' });
  await page.waitForFunction(() => window.__LOG && window.__LOG.arrive.some(x => x.k === 'getAppDataZ') && window.__LOG.renders.length >= 2 && window.__LOG.renders.slice(-1)[0].frame != null, { timeout: 120000, polling: 50 }).catch(() => {});
  await settle(page);
  Object.assign(res, await page.evaluate(() => { const L = window.__LOG, r0 = L.renders[0], a = L.arrive.find(x => x.k === 'getAppDataZ'), rl = L.renders[L.renders.length - 1];
    return { warm_firstUseful: r0 && r0.t0 + r0.frame, warm_renders: L.renders.length, warm_freshToShow: a && rl ? rl.t0 + rl.frame - a.t : null }; }));
  res.errs = errs.slice(0, 10);
  if (opt.profile) {   // profil CPU d'un onglet
    await page.evaluate(() => { setTab('week'); }); await settle(page);
    await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval', { interval: 200 }); await cdp.send('Profiler.start');
    if (opt.profile === 'refresh') { const n = await page.evaluate(() => window.__LOG.renders.length); await page.evaluate(() => document.getElementById('refresh').click()); await waitRenders(page, n + 1); }
    else if (opt.profile === 'cold') { await page.evaluate(() => { localStorage.clear(); }); await page.reload({ waitUntil: 'load' }); await waitRenders(page, 1); }
    else await page.evaluate(t => setTab(t), opt.profile);
    const { profile } = await cdp.send('Profiler.stop');
    res.profile = selfTimes(profile);
  }
  await page.close();
  return { res, html };
}
function selfTimes(p) {   // temps propre et total (ms) par fonction
  const byId = {}; p.nodes.forEach(n => byId[n.id] = n);
  const dt = {}; p.samples.forEach((s, i) => { dt[s] = (dt[s] || 0) + (p.timeDeltas[i + 1] || 0) / 1000; });
  const self = {}, tot = {}, parent = {};
  p.nodes.forEach(n => (n.children || []).forEach(c => parent[c] = n.id));
  p.nodes.forEach(n => { const k = (n.callFrame.functionName || '(anon)') + ':' + n.callFrame.lineNumber; self[k] = (self[k] || 0) + (dt[n.id] || 0);
    const seen = new Set(); let x = n.id; while (x != null) { const c = byId[x].callFrame, kk = (c.functionName || '(anon)') + ':' + c.lineNumber; if (!seen.has(kk)) { tot[kk] = (tot[kk] || 0) + (dt[n.id] || 0); seen.add(kk); } x = parent[x]; } });
  const top = o => Object.entries(o).sort((a, b) => b[1] - a[1]).slice(0, 40).map(([k, v]) => k + ' ' + v.toFixed(1));
  return { self: top(self), total: top(tot) };
}
(async () => {
  const browser = await puppeteer.launch({ executablePath: '/usr/bin/google-chrome', headless: 'new', args: ['--no-sandbox', '--disable-dev-shm-usage', '--js-flags=--no-opt-on-low-end'] .slice(0, 2) });
  const runs = []; let html = null;
  for (let i = 0; i < REPS; i++) { const r = await one(browser, i); runs.push(r.res); if (!html) html = r.html; console.error('rep', i, JSON.stringify(r.res.tabs), r.res.errs); }
  await browser.close();
  const keys = Object.keys(runs[0]).filter(k => typeof runs[0][k] === 'number');
  const sum = {}; keys.forEach(k => sum[k] = med(runs.map(r => r[k])));
  sum.tabs = {}; TABS.forEach(t => sum.tabs[t] = { all: med(runs.map(r => r.tabs[t].all)), js: med(runs.map(r => r.tabs[t].js)) });
  fs.writeFileSync(OUT, JSON.stringify({ html: HTML, cpu: CPU, reps: REPS, median: sum, errs: runs[0].errs, profile: runs[0].profile, runs }, null, 1));
  if (opt.capture) fs.writeFileSync(OUT.replace(/\.json$/, '.html.json'), JSON.stringify(html));
  console.log(JSON.stringify(sum, null, 1));
})();
