// Test Node de bout en bout de la capture hebdomadaire (Capture.gs) sur le lundi 28 déc. 2026 — VERSION INTÉGRÉE : tout vient de lnh-fantasy/src/
// (copie de portage/capture/test/test_capture.js ; ajouts : 2e essai de 10 h 30, 2 déclencheurs).
//  1) charge TOUT le projet (lnh-fantasy/src/*.gs en lecture seule + portage/code/*.gs + portage/capture/code/*.gs) dans un seul espace global : aucune collision ;
//  2) journalCapture_ avec des sources simulées (API stats LNH par match, calendrier api-web, PJ Courant) construites à partir des MÊMES données que Python
//     (build_fixtures.py) ; compare aux lignes Python : journal_modeles/test_2026-12-28 (d-1.1, m-1.0, g-1.0) et journal/2026-12-28_hebdo_app.csv (app) ;
//  3) règles : 2e passage = rien réécrit ; semaine du 28 déc. telle que scellée à 10 h 01 = rien écrit ; app seule scellée -> m-1.0 sur les valeurs scellées ;
//     API stats en panne -> lignes « trou » avec la raison, jamais de valeurs ; cache par semaine = mêmes lignes ; déclencheur du lundi 9 h 50.
// Usage : node test_capture.js [lundi=2026-12-28]
const fs = require('fs'), vm = require('vm'), path = require('path'), zlib = require('zlib');
const LUNDI = process.argv[2] || '2026-12-28', CAP = path.join(__dirname, '..', 'code'), PORT = path.join(__dirname, '..', '..', 'code'), SRC = '/home/claude/lnh-fantasy/src';
const LC = '/home/claude/labo-cloud-wt/labo-cloud', FIX = JSON.parse(zlib.gunzipSync(fs.readFileSync(`/home/claude/lab/journal_modeles/capture_test/fixtures_${LUNDI}.json.gz`)).toString());
const out = [], log = s => { console.log(s); out.push(s); };
let OK = true; const check = (c, s) => { if (!c) OK = false; log((c ? '   ok  ' : '   ÉCHEC ') + s); };
// ---------------------------------------------------------------- simulations Apps Script
function makeSS() {
  const S = {};
  const sheet = name => ({ name, data: [], hidden: false, hideSheet() { this.hidden = true; },
    getLastRow() { return this.data.length; }, getLastColumn() { return this.data.reduce((m, r) => Math.max(m, r.length), 0); },
    getRange(r, c, nr, nc) { const sh = this; nr = nr || 1; nc = nc || 1;
      return { setNumberFormat() { return this; },
        setValues(v) { if (v.length !== nr || v.some(x => x.length !== nc)) throw new Error('setValues : dimensions'); v.forEach((x, i) => { const row = sh.data[r - 1 + i] = sh.data[r - 1 + i] || []; x.forEach((y, j) => { row[c - 1 + j] = y; }); }); },
        getValues() { const o = []; for (let i = 0; i < nr; i++) { const row = sh.data[r - 1 + i] || []; const x = []; for (let j = 0; j < nc; j++) x.push(row[c - 1 + j] == null ? '' : row[c - 1 + j]); o.push(x); } return o; } }; } });
  return { S, getSheetByName: n => S[n] || null, insertSheet: n => (S[n] = sheet(n)) };
}
let SS = makeSS(), NET = { fail: false, n: 0 }, TRIG = [];
const fmt = (d, tz, f) => { const p = {}; new Intl.DateTimeFormat('en-CA', { timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' })
  .formatToParts(d).forEach(x => { p[x.type] = x.value; }); return f.replace('yyyy', p.year).replace('MM', p.month).replace('dd', p.day).replace('HH', p.hour).replace('mm', p.minute).replace('ss', p.second); };
// API stats LNH (rapports par match) et calendrier api-web, à partir des données du labo
const REP = {
  'skater/summary': FIX.sk.map(r => ({ gameId: r.gameId, gameDate: r.gameDate, playerId: r.playerId, skaterFullName: r.skaterFullName, teamAbbrev: r.teamAbbrev, positionCode: r.positionCode,
    goals: r.goals, assists: r.assists, ppPoints: r.ppPoints, shPoints: r.shPoints, shots: r.shots, timeOnIcePerGame: r.timeOnIcePerGame })),
  'skater/realtime': FIX.sk.map(r => ({ gameId: r.gameId, gameDate: r.gameDate, playerId: r.playerId, hits: r.hits, blockedShots: r.blockedShots })),
  'skater/timeonice': FIX.sk.map(r => ({ gameId: r.gameId, gameDate: r.gameDate, playerId: r.playerId, ppTimeOnIce: r.ppTimeOnIce, timeOnIce: r.timeOnIcePerGame })),
  'goalie/summary': FIX.gk.slice() };
Object.values(REP).forEach(a => a.sort((x, y) => x.gameId - y.gameId || x.playerId - y.playerId));
function route(url) {
  NET.n++;
  const res = (code, obj) => ({ getResponseCode: () => code, getContentText: () => JSON.stringify(obj) });
  let m = url.match(/^https:\/\/api\.nhle\.com\/stats\/rest\/en\/([a-z]+\/[a-z]+)\?(.*)$/);
  if (m) {
    if (NET.fail) return res(403, { message: 'Forbidden' });
    const q = {}; m[2].split('&').forEach(kv => { const i = kv.indexOf('='); q[kv.slice(0, i)] = decodeURIComponent(kv.slice(i + 1)); });
    const ce = q.cayenneExp, a = (ce.match(/gameDate>="([\d-]+)"/) || [])[1], b = (ce.match(/gameDate<="([\d-]+) 23:59:59"/) || [])[1];
    if (q.isGame !== 'true' || q.isAggregate !== 'false' || /seasonId/.test(ce) || !a || !b) return res(400, { message: 'Unsupported request' });
    const rows = (REP[m[1]] || []).filter(r => r.gameDate >= a && r.gameDate <= b), s = +q.start || 0;
    return res(200, { data: rows.slice(s, s + 100), total: rows.length });
  }
  m = url.match(/^https:\/\/api-web\.nhle\.com\/v1\/schedule\/([\d-]+)$/);
  if (m) { const d0 = m[1], days = [];
    for (let k = 0; k < 7; k++) { const d = new Date(new Date(d0 + 'T12:00:00Z').getTime() + k * 864e5).toISOString().slice(0, 10);
      days.push({ date: d, games: FIX.sched.filter(g => g.date === d).map(g => ({ id: g.gameId, gameType: 2, homeTeam: { abbrev: g.home }, awayTeam: { abbrev: g.away } })) }); }
    return res(200, { gameWeek: days }); }
  return res(404, {});
}
const trig = () => { const t = { fn: null, spec: {} }; const b = { timeBased: () => b, onWeekDay: d => { t.spec.day = d; return b; }, atHour: h => { t.spec.h = h; return b; }, nearMinute: m => { t.spec.m = m; return b; },
  inTimezone: z => { t.spec.tz = z; return b; }, create: () => { TRIG.push(t); return t; } }; return [t, b]; };
const ctx = { console: { log() {} }, Math, JSON, Date, Object, Array, String, Number, isNaN, isFinite, parseInt, parseFloat, Intl,
  SpreadsheetApp: { getActiveSpreadsheet: () => SS, flush() {} },
  PropertiesService: { getScriptProperties: () => ({ getProperty: () => null, setProperty() {} }), getDocumentProperties: () => ({ getProperty: () => null, setProperty() {} }) },
  CacheService: { getScriptCache: () => ({ get: () => null, put() {} }) }, Utilities: { formatDate: fmt, sleep() {}, getUuid: () => 'x' },
  LockService: { getScriptLock: () => ({ tryLock: () => true, releaseLock() {} }), getUserLock: () => ({ tryLock: () => true, releaseLock() {} }) },
  UrlFetchApp: { fetchAll: reqs => reqs.map(r => route(typeof r === 'string' ? r : r.url)), fetch: u => route(u) },
  ScriptApp: { WeekDay: { MONDAY: 'MONDAY' }, newTrigger: fn => { const [t, b] = trig(); t.fn = fn; return b; }, getProjectTriggers: () => TRIG.map(t => ({ getHandlerFunction: () => t.fn, _t: t })),
    deleteTrigger: x => { TRIG = TRIG.filter(t => t !== x._t); } }, HtmlService: {}, Logger: { log() {} } };
vm.createContext(ctx);
// ---------------------------------------------------------------- 1) tout le projet dans un seul espace global
const files = require('./projet').gsFiles();
const names = {}, dup = [];
files.forEach(p => { const src = fs.readFileSync(p, 'utf8');
  for (const m of src.matchAll(/^(?:function\s+([A-Za-z_$][\w$]*)|(?:const|let|var)\s+([A-Za-z_$][\w$]*))/gm)) { const n = m[1] || m[2]; if (names[n] && names[n] !== p) dup.push(n + ' (' + path.basename(names[n]) + ' / ' + path.basename(p) + ')'); names[n] = names[n] || p; } });
try { vm.runInContext(files.map(p => fs.readFileSync(p, 'utf8')).join('\n;\n') + '\n;this.__T = { journalCapture_, journalInstall, journalUninstall, journalPreview, journalCaptureEssai2, JN };', ctx, { filename: 'projet.gs' }); }
catch (e) { log('1) ÉCHEC du chargement : ' + e.message); process.exit(1); }
const T = ctx.__T, size = files.reduce((s, p) => s + fs.statSync(p).size, 0);
log(`1) projet complet chargé (src/) : ${files.length} fichiers .gs, ${(size / 1024).toFixed(0)} Ko, un seul espace global ; noms en double : ${dup.length ? dup.join(', ') : 'aucun'}`);
if (dup.length) OK = false;
// ---------------------------------------------------------------- outils
const putPj = ss => { const js = JSON.stringify(FIX.pj), parts = []; for (let i = 0; i < js.length; i += 45000) parts.push(js.slice(i, i + 45000)); ss.insertSheet('PJ Courant').data = [parts]; };
const header = ['id ligne', 'horodatage', 'type', 'semaine', 'version', 'joueur', 'id LNH', 'équipe', 'matchs prévus', 'valeur', 'valeur semaine', 'conseil ou choix', 'note'];
const fresh = () => { SS = makeSS(); putPj(SS); SS.insertSheet('JOURNAL_SCELLÉ').data = [header.slice()]; NET.n = 0; NET.fail = false; };
const NOW = new Date(LUNDI + 'T14:50:00Z');                                // 9 h 50 à Toronto
const csv = f => { const L = fs.readFileSync(f, 'utf8').replace(/\r/g, '').trim().split('\n'), H = L[0].split(','); return L.slice(1).map(l => { const v = []; let cur = '', q = false;
  for (const ch of l) { if (ch === '"') q = !q; else if (ch === ',' && !q) { v.push(cur); cur = ''; } else cur += ch; } v.push(cur); const o = {}; H.forEach((h, i) => { o[h] = v[i]; }); return o; }); };
const journal = () => SS.S['JOURNAL_SCELLÉ'].data.slice(1);
function compare(ver, js, py, kv, kvs) {
  const P = {}, K = r => String(r['id LNH']).replace(/\.0$/, '') + '|' + r['équipe']; py.forEach(r => { P[K(r)] = r; });   // clé id + équipe (un gardien échangé a une ligne par équipe)
  const J = js.filter(r => r[4] === ver && r[6] !== '');
  let miss = 0, extra = 0, dv = 0, dvs = 0, dn = 0, dt = 0, dname = 0, ties = 0;
  J.forEach(r => { const k = r[6] + '|' + r[7], p = P[k]; if (!p) { extra++; return; } delete P[k];
    dv = Math.max(dv, Math.abs(r[9] - +p[kv]));
    // app : PJ Courant n'est connu ici qu'à 3 décimales ; si FP/match × matchs tombe pile sur ,xx5, l'arrondi dépend des décimales perdues
    const tie = ver === 'app' && Math.abs((r[9] * r[8] * 100) % 1 - 0.5) < 1e-6 && Math.abs(r[10] - +p[kvs]) <= 0.01 + 1e-9;
    if (tie) ties++; else dvs = Math.max(dvs, Math.abs(r[10] - +p[kvs])); if (r[8] !== +p['matchs prévus']) dn++; if (r[7] !== p['équipe']) dt++; if (r[5] !== p.joueur) dname++; });
  miss = Object.keys(P).length;
  const ok = !miss && !extra && dv <= 1e-6 && dvs <= 1e-6 && !dn && !dt;
  check(ok, `${ver} : ${J.length} lignes JS / ${py.length} Python ; absentes ${miss}, en trop ${extra} ; |valeur| max ${dv.toExponential(1)}, |valeur semaine| max ${dvs.toExponential(1)} ; matchs ≠ ${dn}, équipe ≠ ${dt}, nom ≠ ${dname}` + (ver === 'app' ? ` ; ${ties} valeurs semaine indécidables (PJ Courant reconstitué à 3 décimales, produit pile sur ,xx5)` : ''));
  return ok;
}
// ---------------------------------------------------------------- 2) capture du lundi
fresh();
let t = Date.now(); const r1 = T.journalCapture_({ monday: LUNDI, now: NOW }); const ms = Date.now() - t, req1 = NET.n;
log(`2) ${r1} — ${ms} ms dans Node, ${req1} requêtes simulées`);
const J1 = journal().map(r => r.slice());
const PY = csv(`${LC}/journal_modeles/test_${LUNDI}/${LUNDI}_hebdo_modeles.csv`), APP = csv(`${LC}/journal/${LUNDI}_hebdo_app.csv`);
compare('app', J1, APP, 'FP/match', 'FP semaine');
['d-1.1', 'm-1.0', 'g-1.0'].forEach(v => compare(v, J1, PY.filter(r => r.version === v && r['id LNH'] !== ''), 'valeur', 'valeur semaine'));
const ids = J1.map(r => r[0]); check(new Set(ids).size === ids.length && J1.every(r => r.length === 13 && r[2] === 'hebdo' && r[3] === LUNDI && r[1] === LUNDI + ' 09:50'),
  `lignes : 13 colonnes, id uniques (${ids.length}), horodatage Toronto ${J1[0][1]}, type hebdo, semaine ${LUNDI} ; info par version : ${J1.filter(r => /-info$/.test(r[0])).map(r => r[4]).join(', ')}`);
check(J1.every(r => r.every(v => v !== null && v !== undefined && !(typeof v === 'number' && !isFinite(v)))), 'aucune valeur NaN / vide imprévue dans les cellules');
check(!!SS.S['JOURNAL Données'] && SS.S['JOURNAL Données'].hidden, `cache par semaine : feuille cachée « JOURNAL Données », ${SS.S['JOURNAL Données'].data.length} semaines, ${(SS.S['JOURNAL Données'].data.reduce((s, r) => s + r.join('').length, 0) / 1024).toFixed(0)} Ko, cellule max ${Math.max(...SS.S['JOURNAL Données'].data.map(r => Math.max(...r.slice(1).map(x => x.length))))} caractères`);
// ---------------------------------------------------------------- 3) règles
const n1 = journal().length, r2 = T.journalCapture_({ monday: LUNDI, now: NOW });
check(journal().length === n1 && /déjà capturée/.test(r2), `2e passage : « ${r2} » ; lignes ${n1} -> ${journal().length}`);
const req0 = NET.n; SS.S['JOURNAL_SCELLÉ'].data = [header.slice()]; NET.n = 0;
const r3 = T.journalCapture_({ monday: LUNDI, now: NOW, dry: true }), same = JSON.stringify(r3.rows.map(r => r.slice(5))) === JSON.stringify(J1.map(r => r.slice(5)));
check(same, `avec le cache des semaines terminées : mêmes lignes (${r3.rows.length}) ; requêtes ${req1} -> ${NET.n}`);
// semaine telle que scellée à 10 h 01 (app + trous) : rien
const SEALED = JSON.parse(fs.readFileSync('/home/claude/lab/journal_2026-12-28.json', 'utf8'));
SS.S['JOURNAL_SCELLÉ'].data = [header.slice()].concat(SEALED.map(r => r.slice()));
const r4 = T.journalCapture_({ monday: LUNDI, now: NOW });
check(journal().length === SEALED.length, `semaine du ${LUNDI} déjà scellée à 10 h 01 (${SEALED.length} lignes : app + trous d-1.1, g-1.0, m-1.0) : « ${r4} »`);
// seulement app scellée : d-1.1, m-1.0, g-1.0 ajoutés ; m-1.0 sur les valeurs app scellées
const appOnly = SEALED.filter(r => r[4] === 'app');
SS.S['JOURNAL_SCELLÉ'].data = [header.slice()].concat(appOnly.map(r => r.slice()));
const r5 = T.journalCapture_({ monday: LUNDI, now: NOW }), add5 = journal().slice(appOnly.length);
check(!add5.some(r => r[4] === 'app') && compare('m-1.0', add5, PY.filter(r => r.version === 'm-1.0' && r['id LNH'] !== ''), 'valeur', 'valeur semaine'), `app déjà scellée : « ${r5} »`);
// API stats en panne : trous avec raison, aucune valeur
fresh(); NET.fail = true;
{ const L = {}; FIX.sk.forEach(r => { const o = L[r.playerId]; if (!o || r.gameDate >= o.d) L[r.playerId] = { d: r.gameDate, team: r.teamAbbrev, name: r.skaterFullName, gp: ((o && o.gp) || 0) + 1 }; else o.gp++; });
  SS.insertSheet('LNH Cache').data = [['playerId', 'Joueur', 'Équipe', 'Pos', 'gp', 'g', 'a', 'ppp', 'shp', 'sog', 'hit', 'blk', 'w', 'ga', 'sv', 'so', 'otl', 'hat']]
    .concat(Object.keys(L).map(k => [+k, L[k].name, L[k].team, 'C', L[k].gp, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0])); }
const r6 = T.journalCapture_({ monday: LUNDI, now: NOW }), J6 = journal();
const holes = J6.filter(r => r[11] === 'trou');
check(holes.map(r => r[4]).sort().join(',') === 'd-1.1,g-1.0,m-1.0' && J6.filter(r => r[4] !== 'app').every(r => r[11] === 'trou' && r[9] === '' && r[12].length > 10),
  `API stats en panne : « ${r6} » ; trous ${holes.map(r => r[4] + ' (' + r[12].slice(0, 70) + '…)').join(' ; ')}`);
check(compare('app', J6, APP, 'FP/match', 'FP semaine'), `   app en secours avec le cache LNH de l'app (équipe du dernier match lu) : ${J6.filter(r => r[4] === 'app' && r[6] !== '').length} lignes`);
// temps dépassé pendant la lecture des matchs : trous (jamais de valeurs), puis reprise
fresh(); T.JN.BUDGET_MS = 60000;
const r7 = T.journalCapture_({ monday: LUNDI, now: NOW }), J7 = journal(); T.JN.BUDGET_MS = 300000;
const B4 = ['app', 'd-1.1', 'g-1.0', 'm-1.0'];
check(B4.every(v => J7.some(r => r[4] === v && r[11] === 'trou')) && J7.every(r => r[9] === '') && /temps dépassé/.test(J7.find(r => r[4] === 'd-1.1')[12]),
  `temps dépassé (limite simulée, sans cache LNH donc app en trou aussi) : « ${r7} » ; raison d-1.1 : ${J7.find(r => r[4] === 'd-1.1')[12].slice(0, 110)}`);
// ---- 2e essai (10 h 30) : reprend les versions en trou, AJOUTE leurs lignes (les trous restent), ne réécrit rien d'autre
{ const NOW2 = new Date(LUNDI + 'T15:30:00Z'), n7 = journal().length, J7c = journal().map(r => r.slice());
  const r8 = T.journalCapture_({ monday: LUNDI, now: NOW2, retry: true }), J8 = journal(), add8 = J8.slice(n7);
  check(JSON.stringify(J8.slice(0, n7)) === JSON.stringify(J7c), `2e essai : les ${n7} lignes déjà écrites (trous) restent telles quelles`);
  check(compare('app', add8, APP, 'FP/match', 'FP semaine') && ['d-1.1', 'm-1.0', 'g-1.0'].every(v => compare(v, add8, PY.filter(r => r.version === v && r['id LNH'] !== ''), 'valeur', 'valeur semaine')),
    `2e essai après un trou (temps dépassé à 9 h 50) : « ${r8} » ; lignes ajoutées = lignes Python`);
  check(add8.every(r => r[1] === LUNDI + ' 10:30'), '2e essai : horodatage 10:30');
  const n8 = journal().length, r9 = T.journalCapture_({ monday: LUNDI, now: NOW2, retry: true });
  check(journal().length === n8 && /rien réécrit/.test(r9), `3e passage (2e essai relancé) : « ${r9} » ; rien ajouté`);
  const r10 = T.journalCapture_({ monday: LUNDI, now: NOW }); check(journal().length === n8 && /déjà capturée/.test(r10), `capture normale relancée : « ${r10} »`); }
// ---- 2e essai qui échoue aussi : une ligne « …-trou2 », puis plus jamais d'essai
fresh(); NET.fail = true;
{ T.journalCapture_({ monday: LUNDI, now: NOW }); const n1b = journal().length;
  const r11 = T.journalCapture_({ monday: LUNDI, now: new Date(LUNDI + 'T15:30:00Z'), retry: true }), add11 = journal().slice(n1b);
  check(add11.length > 0 && add11.every(r => r[11] === 'trou' && /-trou2$/.test(r[0]) && /2e essai/.test(r[12])), `2e essai encore en panne : « ${r11} » ; ${add11.map(r => r[0]).join(', ')}`);
  const n11 = journal().length, r12 = T.journalCapture_({ monday: LUNDI, now: new Date(LUNDI + 'T15:45:00Z'), retry: true });
  check(journal().length === n11, `après 2 trous : plus d'essai (« ${r12} »)`); NET.fail = false; }
// ---- semaine complète : le 2e essai ne fait rien
fresh(); T.journalCapture_({ monday: LUNDI, now: NOW }); { const n = journal().length, r = T.journalCapture_({ monday: LUNDI, now: new Date(LUNDI + 'T15:30:00Z'), retry: true });
  check(journal().length === n && /aucun trou/.test(r), `semaine sans trou : 2e essai « ${r} »`); }
// essai sans écrire (lundi courant)
fresh(); { const rp = T.journalPreview(); check(/essai \d{4}-\d{2}-\d{2}/.test(rp) && journal().length === 0 && !SS.S['JOURNAL Données'], `journalPreview : « ${rp.slice(0, 120)} » ; rien écrit`); }
// pas lundi
{ const n0 = journal().length, rr = T.journalCapture_({ now: new Date('2026-12-29T14:50:00Z') }); check(/pas (un )?lundi/.test(rr) && journal().length === n0, `un mardi sans date imposée : « ${rr} »`); }
// déclencheur
TRIG = []; T.journalInstall(); T.journalInstall();
check(TRIG.length === 2 && TRIG[0].fn === 'journalCaptureHebdo' && TRIG[0].spec.day === 'MONDAY' && TRIG[0].spec.h === 9 && TRIG[0].spec.m === 50 && TRIG[0].spec.tz === 'America/Toronto'
  && TRIG[1].fn === 'journalCaptureEssai2' && TRIG[1].spec.day === 'MONDAY' && TRIG[1].spec.h === 10 && TRIG[1].spec.m === 30 && TRIG[1].spec.tz === 'America/Toronto',
  `journalInstall (2 fois) : ${TRIG.length} déclencheurs ${JSON.stringify(TRIG)}`);
T.journalUninstall(); check(TRIG.length === 0, 'journalUninstall : 0 déclencheur');
// le 2e essai public (déclencheur) : un mardi, rien
{ const n = journal().length; const rr = T.journalCaptureEssai2(); check(journal().length === n, `journalCaptureEssai2 hors lundi : « ${rr} »`); }
log(OK ? 'RÉSULTAT : OK' : 'RÉSULTAT : ÉCHEC');
fs.writeFileSync(path.join(__dirname, 'resultat_capture_integ.txt'), out.join('\n') + '\n');
process.exit(OK ? 0 : 1);
