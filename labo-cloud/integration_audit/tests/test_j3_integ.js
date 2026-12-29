// Test Node de bout en bout du mode ombre J3 — VERSION INTÉGRÉE (code de lnh-fantasy/src/, G6 retiré ; tables de test du match 540 dans /tmp/t540) :
//  1) charge TOUT le projet Apps Script (lnh-fantasy/src/*.gs, en lecture seule) + le portage dans un seul espace global (comme Apps Script) :
//     aucune collision de noms ; 2) j3Backfill avec l'état du labo arrêté au match 540 (tables de /tmp/t540) ;
//  3) rejoue les matchs 541-600 depuis les fichiers bruts (play-by-play + présences + boxscore), comme j3Tick ;
//  4) compare ds / ds0 / g6 aux projections Python calculées sur toutes les données (jusqu'au match 600) ;
//  5) j3Annotate_ sur un snapshot : seuls ds, ds0, g6 et snap.j3 sont ajoutés, model / perGame inchangés (écart 0) ; J3_ON absent = rien.
const fs = require('fs'), zlib = require('zlib'), vm = require('vm'), path = require('path');
const CODE = path.join(__dirname, '..', 'code'), SRC = '/home/claude/lnh-fantasy/src', LAB = '/home/claude/lab', TAB = process.env.TAB || '/tmp/t540';
const out = [], log = s => { console.log(s); out.push(s); };
// --- mocks Apps Script (magasin en mémoire)
const SHEETS = {}, PROPS = {};
const sheet = name => ({ name, data: [], hideSheet() {}, clearContents() { this.data = []; }, getLastRow() { return this.data.length; },
  getRange(r, c, nr) { const sh = this; return { setValues(v) { v.forEach((x, i) => { sh.data[r - 1 + i] = x[0]; }); }, getValues() { return sh.data.slice(r - 1, r - 1 + nr).map(x => [x]); } }; } });
const ctx = { console, Math, JSON, Date, Object, Array, String, Number, isNaN, isFinite, parseInt, parseFloat,
  SpreadsheetApp: { getActiveSpreadsheet: () => ({ getSheetByName: n => SHEETS[n] || null, insertSheet: n => (SHEETS[n] = sheet(n)) }) },
  PropertiesService: { getScriptProperties: () => ({ getProperty: k => PROPS[k] || null }), getDocumentProperties: () => ({ getProperty: () => null }) },
  CacheService: { getScriptCache: () => ({ get: () => null, put() {} }) }, Utilities: { formatDate: d => d.toISOString().slice(0, 10), sleep() {} },
  LockService: { getScriptLock: () => ({ tryLock: () => true, releaseLock() {} }) }, UrlFetchApp: {}, ScriptApp: {}, HtmlService: {}, Logger: { log() {} } };
vm.createContext(ctx);
// --- 1) tout le projet dans un seul espace global
const dataFiles = ['XgV4Tables.gs', 'StrangeParams.gs', 'StrangeTables.gs', 'J3Backfill.gs'];          // remplacées par les tables de test (match 540)
const appFiles = fs.readdirSync(SRC).filter(f => f.endsWith('.gs') && !dataFiles.includes(f)).sort(), portFiles = [];
const files = appFiles.map(f => [f, path.join(SRC, f)]).concat(dataFiles.map(f => [f, path.join(TAB, f)]));
const names = {}, dup = [];
files.forEach(([f, p]) => {
  const src = fs.readFileSync(p, 'utf8');
  for (const m of src.matchAll(/^(?:function\s+([A-Za-z_$][\w$]*)|(?:const|let|var)\s+([A-Za-z_$][\w$]*))/gm)) { const n = m[1] || m[2]; if (names[n] && names[n] !== f) dup.push(n + ' (' + names[n] + ' / ' + f + ')'); names[n] = names[n] || f; }
});
let script = files.map(([f, p]) => fs.readFileSync(p, 'utf8')).join('\n;\n');
script += '\n;this.__T = { j3Backfill, j3ApplyGame_, j3Load_, j3Save_, j3Compute_, j3Annotate_, j3Lines_, j3Tick, XGV4_MODEL };';
try { vm.runInContext(script, ctx, { filename: 'projet.gs' }); log(`1) projet complet chargé : ${appFiles.length} fichiers de l'app + ${portFiles.length + dataFiles.length} du portage, un seul espace global ; noms en double : ${dup.length ? dup.join(', ') : 'aucun'}`); }
catch (e) { log('1) ÉCHEC du chargement du projet complet : ' + e.message); process.exit(1); }
const T = ctx.__T;
// --- 2) reprise
log('2) ' + T.j3Backfill());
// --- 3) matchs 541-600
const raw = fs.readdirSync(LAB + '/nhl_raw/2026').filter(f => f.endsWith('.json.gz')).sort();
const S = T.j3Load_(); const cut = S.labCut; let ng = 0, ms = 0;
const LINES = [];
raw.filter(f => +f.slice(0, 10) > cut).forEach(f => {
  const d = JSON.parse(zlib.gunzipSync(fs.readFileSync(LAB + '/nhl_raw/2026/' + f)).toString()), box = JSON.parse(zlib.gunzipSync(fs.readFileSync(LAB + '/nhl_box/2026/' + f)).toString());
  const t0 = Date.now(); T.j3ApplyGame_(S, d, box); ms += Date.now() - t0; ng++;
  LINES.push(T.j3Lines_(box, d.pbp));
});
T.j3Save_(S);
const SZ = SHEETS['J3 Store'].data.join('').length;
log(`3) ${ng} matchs rejoués (${cut + 1} à ${raw[raw.length - 1].slice(0, 10)}) : ${(ms / ng).toFixed(0)} ms/match dans Node ; magasin ${(SZ / 1024).toFixed(0)} Ko (${SHEETS['J3 Store'].data.length} cellules)`);
// lignes de match JS (boxscore) vs Python (API stats, P.pkl)
const SUITE = JSON.parse(fs.readFileSync(LAB + `/portage/strange_suite_${cut}.json`, 'utf8')), py = {};
SUITE.forEach(r => { py[r[0] + '|' + r[2]] = r; });
let nl = 0, same = 0, diffs = {}, onlyJ = 0;
LINES.forEach(L => L.sk.forEach(r => { const y = py[r[1] + '|' + r[0]]; if (!y) { onlyJ++; return; } nl++;
  const a = [r[5], r[6], r[7], r[8], r[9], r[10], r[11], r[4]], b = [y[6], y[7], y[8], y[9], y[10], y[11], y[12], Math.round(y[5] * 60)];
  let ok = true; ['g', 'a', 'ppp', 'shp', 'sog', 'hit', 'blk', 'toi'].forEach((k, i) => { if (a[i] !== b[i]) { diffs[k] = (diffs[k] || 0) + 1; ok = false; } }); if (ok) same++; }));
log(`   lignes patineurs boxscore vs API stats (Python) : ${same}/${nl} identiques ; écarts par stat ${JSON.stringify(diffs)} ; JS seulement ${onlyJ} ; Python seulement ${SUITE.length - nl}`);
// --- 4) projections vs Python (toutes données)
const R = T.j3Compute_(S), REF = JSON.parse(fs.readFileSync(LAB + '/portage/strange_ref.json', 'utf8')), G6R = JSON.parse(fs.readFileSync(LAB + '/portage/g6_ref_2026020600.json', 'utf8'));
let KO = 0;
const st = (arr) => { arr.sort((a, b) => a - b); const q = p => arr[Math.min(arr.length - 1, Math.floor(p * arr.length))]; return `max ${q(1).toExponential(1)}, P99 ${q(0.99).toExponential(1)}, médiane ${q(0.5).toExponential(1)}`; };
const e1 = [], e0 = []; let miss = 0;
Object.keys(REF).forEach(p => { const r = R.ds[p]; if (!r) { miss++; return; } e1.push(Math.abs(r.ds - REF[p].strange)); e0.push(Math.abs(r.ds0 - REF[p].X0sh)); });
log(`4) Strange après 60 matchs rejoués en JS vs Python : ${e1.length} patineurs (manquants ${miss}) ; |ds − Python| ${st(e1.slice())} ; |ds0 − Python| ${st(e0.slice())}`);
if (miss || Math.max(...e1) > 1e-9 || Math.max(...e0) > 1e-9) KO++;
log(`   G6 : retiré (R.g6 ${R.g6 === undefined ? 'absent' : 'PRÉSENT (!)'})`); if (R.g6 !== undefined) KO++;
// --- 5) annotation du snapshot : model / perGame inchangés
const mk = (pid, grp) => ({ name: 'x', id: +pid, grp: grp, model: 1.234, perGame: 1.111, share: grp === 'G' ? 0.6 : null, rates: { g: 0.3 } });
const snap = { teams: [{ team: 'A', players: Object.keys(REF).slice(0, 300).map(p => mk(p, 'F')).concat(Object.keys(G6R).slice(0, 40).map(g => mk(g, 'G'))) }],
  waivers: Object.keys(REF).slice(300).map(p => mk(p, 'F')), w0: { x: 1 } };
const before = JSON.parse(JSON.stringify(snap));
T.j3Annotate_(snap); const offSame = JSON.stringify(snap) === JSON.stringify(before);
PROPS.J3_ON = '1'; const t1 = Date.now(); T.j3Annotate_(snap); const tA = Date.now() - t1;
let changed = 0, added = {}; const keysB = new Set(['name', 'id', 'grp', 'model', 'perGame', 'share', 'rates']);
const all = s => s.teams[0].players.concat(s.waivers);
all(snap).forEach((p, i) => { const q = all(before)[i]; keysB.forEach(k => { if (JSON.stringify(p[k]) !== JSON.stringify(q[k])) changed++; }); Object.keys(p).forEach(k => { if (!keysB.has(k)) added[k] = (added[k] || 0) + 1; }); });
log(`5) J3_ON absent : snapshot ${offSame ? 'identique (rien ajouté)' : 'MODIFIÉ (!)'} ; J3_ON = 1 : champs existants modifiés ${changed} (model, perGame…) ; champs ajoutés ${JSON.stringify(added)} ; snap.j3 ${snap.j3 ? 'présent' : 'absent'} ; w0 ${JSON.stringify(snap.w0) === JSON.stringify(before.w0) ? 'inchangé' : 'MODIFIÉ'} ; ${tA} ms`);
if (!offSame || changed || added.g6 || !added.ds || !snap.j3 || dup.length) KO++;
log(KO ? 'RÉSULTAT : ÉCHEC' : 'RÉSULTAT : OK');
fs.writeFileSync(path.join(__dirname, 'resultat_j3_integ.txt'), out.join('\n') + '\n'); process.exit(KO ? 1 : 0);
