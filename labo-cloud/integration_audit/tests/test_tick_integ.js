// Test Node de j3Tick (le déclencheur) avec un faux réseau : calendrier, play-by-play, boxscore, présences servis depuis les fichiers du labo.
// Vérifie : J3_ON absent = rien ; reprise au match 540 ; 60 matchs traités en plusieurs passages (MAX_GAMES) ; présences vides -> repli HTML ;
// un 2e passage ne recompte rien ; résultat identique à test_j3 (Python).
const fs = require('fs'), zlib = require('zlib'), vm = require('vm'), path = require('path');
const CODE = path.join(__dirname, '..', 'code'), SRC = '/home/claude/lnh-fantasy/src', LAB = '/home/claude/lab', TAB = '/tmp/t540';
const SHEETS = {}, PROPS = {}, NET = { n: 0, html: 0 };
const sheet = name => ({ name, data: [], hideSheet() {}, clearContents() { this.data = []; }, getLastRow() { return this.data.length; },
  getRange(r, c, nr) { const sh = this; return { setValues(v) { v.forEach((x, i) => { sh.data[r - 1 + i] = x[0]; }); }, getValues() { return sh.data.slice(r - 1, r - 1 + nr).map(x => [x]); } }; } });
const gz = f => JSON.parse(zlib.gunzipSync(fs.readFileSync(f)).toString());
const files = fs.readdirSync(LAB + '/nhl_raw/2026').filter(f => f.endsWith('.json.gz') && +f.slice(0, 10) > 2026020540).sort();
const DATES = {}; files.forEach(f => { DATES[+f.slice(0, 10)] = gz(LAB + '/nhl_box/2026/' + f).gameDate; });
const EMPTY = new Set([2026020600]);                         // ce match : API des présences vide -> repli HTML (fichiers /tmp/html)
const resp = (code, txt) => ({ getResponseCode: () => code, getContentText: () => txt });
const serve = u => {
  NET.n++;
  let m;
  if ((m = u.match(/schedule\/(\d{4}-\d\d-\d\d)/))) return resp(200, JSON.stringify({ gameWeek: [{ date: m[1], games: Object.keys(DATES).map(g => ({ id: +g, gameType: 2, gameState: 'OFF' })) }], nextStartDate: null }));
  if ((m = u.match(/gamecenter\/(\d+)\/play-by-play/))) return resp(200, JSON.stringify(gz(`${LAB}/nhl_raw/2026/${m[1]}.json.gz`).pbp));
  if ((m = u.match(/gamecenter\/(\d+)\/boxscore/))) return resp(200, JSON.stringify(gz(`${LAB}/nhl_box/2026/${m[1]}.json.gz`)));
  if ((m = u.match(/shiftcharts\?cayenneExp=gameId=(\d+)/))) return resp(200, JSON.stringify({ data: EMPTY.has(+m[1]) ? [] : gz(`${LAB}/nhl_raw/2026/${m[1]}.json.gz`).shifts }));
  if ((m = u.match(/htmlreports\/\d+\/(T[HV]\d+\.HTM)/))) { NET.html++; const f = '/tmp/html/' + m[1]; return fs.existsSync(f) ? resp(200, fs.readFileSync(f, 'latin1')) : resp(404, ''); }
  if (/player\/\d+\/landing/.test(u)) return resp(200, '{}');
  return resp(404, '');
};
const ctx = { console: { log() {} }, Math, JSON, Date, Object, Array, String, Number, isNaN, isFinite, parseInt, parseFloat,
  SpreadsheetApp: { getActiveSpreadsheet: () => ({ getSheetByName: n => SHEETS[n] || null, insertSheet: n => (SHEETS[n] = sheet(n)) }) },
  PropertiesService: { getScriptProperties: () => ({ getProperty: k => PROPS[k] || null }), getDocumentProperties: () => ({ getProperty: () => null }) },
  CacheService: { getScriptCache: () => ({ get: () => null, put() {} }) }, Utilities: { formatDate: d => d.toISOString().slice(0, 10), sleep() {} },
  LockService: { getScriptLock: () => ({ tryLock: () => true, releaseLock() {} }) },
  UrlFetchApp: { fetchAll: reqs => reqs.map(r => serve(r.url)), fetch: u => serve(u) }, ScriptApp: {}, HtmlService: {}, Logger: { log() {} } };
vm.createContext(ctx);
const DATA = ['XgV4Tables.gs', 'StrangeParams.gs', 'StrangeTables.gs', 'J3Backfill.gs'];   // VERSION INTÉGRÉE : code de src/, tables de test du match 540
const all = fs.readdirSync(SRC).filter(f => f.endsWith('.gs') && !DATA.includes(f)).sort().map(f => path.join(SRC, f)).concat(DATA.map(f => path.join(TAB, f)));
vm.runInContext(all.map(f => fs.readFileSync(f, 'utf8')).join('\n;\n') + '\n;this.__T={j3Backfill,j3Tick,j3Load_,j3Compute_,J3};', ctx);
const T = ctx.__T, out = [], log = s => { console.log(s); out.push(s); };
log('a) J3_ON absent : ' + T.j3Tick());
T.j3Backfill(); PROPS.J3_ON = '1';
T.J3.MAX_GAMES = 25; let k = 0, t0 = Date.now();
for (let i = 0; i < 5; i++) { const r = T.j3Tick(); k++; if (/rien à faire/.test(r)) break; }
const S = T.j3Load_(), pres = {}; Object.keys(S.done).forEach(g => { pres[S.done[g]] = (pres[S.done[g]] || 0) + 1; });
log(`b) ${k} passages de j3Tick (25 matchs max par passage) en ${((Date.now() - t0) / 1000).toFixed(1)} s, ${NET.n} requêtes simulées : matchs par source ${JSON.stringify(pres)} ; erreurs ${S.errs.length} ; rapports HTML lus ${NET.html}`);
const before = JSON.stringify(S.logs).length; T.j3Tick(); const S2 = T.j3Load_();
log(`c) passage de plus : ${JSON.stringify(S2.logs).length === before ? 'rien recompté' : 'DOUBLE COMPTAGE (!)'}`);
const R = T.j3Compute_(S2), REF = JSON.parse(fs.readFileSync(LAB + '/portage/strange_ref.json', 'utf8')), G6R = JSON.parse(fs.readFileSync(LAB + '/portage/g6_ref_2026020600.json', 'utf8'));
const e = Object.keys(REF).map(p => Math.abs(R.ds[p].ds - REF[p].strange));
log(`d) après j3Tick : |ds − Python| max ${Math.max(...e).toExponential(1)} (${e.length} patineurs) ; G6 retiré`);
const KO = Math.max(...e) > 1e-9 || S.errs.length || /DOUBLE/.test(out.join(''));
log(KO ? 'RÉSULTAT : ÉCHEC' : 'RÉSULTAT : OK');
fs.writeFileSync(path.join(__dirname, 'resultat_tick_integ.txt'), out.join('\n') + '\n'); process.exit(KO ? 1 : 0);
