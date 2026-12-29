// Harnais « avant / après » de l'intégration (copie du harnais VITESSE, généralisée) : mêmes réponses enregistrées (world.js), même état de départ,
// horloge figée ; compare octet pour octet la sortie de refreshFromApp(); getAppData() entre AVANT (src de main b9a2569) et APRÈS (src/ de la branche).
// NOUVEAUX champs (mode ombre) : retirés d'APRÈS avant la comparaison s'ils sont listés dans OMBRE=ds,ds0,… (comptés et affichés).
// Usage : AVANT=/tmp/src_b9a2569/src APRES=/home/claude/lnh-fantasy/src OMBRE=… PROPS='{"J3_ON":"1"}' node run.js
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const { makeGas, makeClock, makeSpreadsheet, makeCache, formatDate } = require('./gas_mock');
const W = require('./world');
const DIRS = { avant: process.env.AVANT || '/tmp/src_b9a2569/src', apres: process.env.APRES || '/home/claude/lnh-fantasy/src' };
const FIRST = ['LNH_Live.gs', 'App.gs', 'Projection.gs', 'Backtest.gs', 'MlModel.gs', 'Updater.gs'];
const SANS = false;
const SRC = {}; ['avant', 'apres'].forEach(v => { const all = fs.readdirSync(DIRS[v]).filter(f => f.endsWith('.gs'));
  SRC[v] = FIRST.filter(f => all.includes(f)).concat(all.filter(f => !FIRST.includes(f)).sort()).map(f => [f, fs.readFileSync(path.join(DIRS[v], f), 'utf8')]); });
const OMBRE = (process.env.OMBRE || '').split(',').filter(x => x), XPROPS = JSON.parse(process.env.PROPS || '{}');
const NOUVEAUX = {};
function strip(json) {            // retire les champs d'ombre (nouveaux) d'APRÈS, partout dans l'arbre
  if (!OMBRE.length) return json;
  const o = JSON.parse(json), walk = x => { if (Array.isArray(x)) x.forEach(walk); else if (x && typeof x === 'object') Object.keys(x).forEach(k => { if (OMBRE.includes(k)) { NOUVEAUX[k] = (NOUVEAUX[k] || 0) + 1; delete x[k]; } else walk(x[k]); }); };
  walk(o); return JSON.stringify(o);
}
const toronto = s => Date.parse(s + '-05:00');

// une « exécution » Apps Script = un contexte neuf (variables globales remises à zéro), état persistant partagé
function exec(version, call, state, clock) {
  const router = W.makeRouter(clock, formatDate);
  const { gas, stats } = makeGas({ clock, router, state });
  const ctx = vm.createContext(Object.assign({}, gas));
  SRC[version].forEach(([f, s]) => vm.runInContext(s, ctx, { filename: version + '/' + f }));
  const ret = vm.runInContext(call, ctx);
  return { ret, stats: { read: stats.read, write: stats.write, fetch: stats.fetch, batches: stats.fetchBatches, cacheGet: stats.cacheGet }, urls: stats.urls.slice() };
}
// copie profonde de l'état (classeur, cache, propriétés) pour repartir du MÊME point avec chaque version
function cloneState(st, clock) {
  const n = { props: JSON.parse(JSON.stringify(st.props)), triggers: [] };
  n.stats = {}; n.ss = makeSpreadsheet(n.stats, clock); n.cache = makeCache(clock, n.stats);
  st.ss._sheets.forEach(s => { const c = n.ss.insertSheet(s.getName()); const d = structuredClone(s._data); c._data.length = 0; d.forEach((r, i) => { c._data[i] = r; }); });
  // ids de feuilles : conservés (TEAM_SHEET_IDS en dépend)
  n.ss._sheets.forEach((c, i) => { const id = st.ss._sheets[i].getSheetId(); Object.defineProperty(c, 'getSheetId', { value: () => id }); });
  st.cache._map.forEach((v, k) => n.cache._map.set(k, Object.assign({}, v)));
  return n;
}
function sheetsDigest(st) { return st.ss._sheets.map(s => s.getName() + ':' + JSON.stringify(s._data)).join('\n'); }
function cmp(a, b) {
  if (a === b) return 'IDENTIQUES (' + a.length + ' octets)';
  const A = JSON.parse(a), B = JSON.parse(b), diffs = [];
  const walk = (x, y, p) => { if (diffs.length > 12) return;
    if (typeof x !== typeof y || x === null || y === null || typeof x !== 'object') { if (JSON.stringify(x) !== JSON.stringify(y)) diffs.push(p + ' : ' + String(JSON.stringify(x)).slice(0, 80) + ' ≠ ' + String(JSON.stringify(y)).slice(0, 80)); return; }
    new Set(Object.keys(x).concat(Object.keys(y))).forEach(k => walk(x[k], y[k], p + '.' + k)); };
  walk(A, B, '');
  return 'DIFFÉRENTES\n   ' + diffs.join('\n   ');
}

const out = [];
const log = s => { out.push(s); console.log(s); };
// --- état de départ : l'app tourne depuis le matin (version AVANT), dernier clic à 20 h 39
const clock = makeClock(toronto('2026-12-28T20:39:00'));
let S0 = { props: { doc: {}, script: {}, user: {} } };
{ const { gas } = makeGas({ clock, router: () => null, state: S0 }); W.seedSheets(S0.ss); }
exec('avant', 'refreshFromApp()', S0, clock);          // rattrapage de la saison, caches remplis
clock.tick(30 * 60000); exec('avant', 'refreshFromApp()', S0, clock);    // 21 h 09
const T0 = toronto('2026-12-28T22:39:00');

function scenario(title, prep) {
  log('\n## ' + title);
  const res = {};
  ['avant', 'apres'].forEach(v => {
    const c = makeClock(T0 - 10 * 60000), st = cloneState(S0, c);
    if (v === 'apres') Object.assign(st.props.script, XPROPS);
    if (v === 'apres') st.props.doc.TEAM_SHEET_IDS = JSON.stringify(st.ss._sheets.filter(s => s._data[0] && s._data[0][0] === 'Choix Repêchage' && s._data[0][1] === 'Joueur').map(s => s.getSheetId()));   // mémoire laissée par un clic précédent
    prep(st, c, v);
    if (v === 'apres' && process.env.PREP) exec('apres', process.env.PREP, st, c);    // ex. PREP='j3Backfill()' : magasin du mode ombre rempli avant le clic
    c.tick(10 * 60000);                                  // → 22 h 39 : clic sur « Mettre à jour »
    const r = exec(v, 'refreshFromApp(); getAppData()', st, c);
    res[v] = { raw: r.ret, json: v === 'apres' ? strip(r.ret) : r.ret, stats: r.stats, sheets: sheetsDigest(st) };
  });
  log('- getAppData avant/après : ' + cmp(res.avant.json, res.apres.json));
  if (process.env.DUMP) { fs.writeFileSync(process.env.DUMP + '_' + title[0] + '_avant.json', res.avant.json); fs.writeFileSync(process.env.DUMP + '_' + title[0] + '_apres.json', res.apres.raw); }
  log('- appels pendant le clic   avant : ' + JSON.stringify(res.avant.stats));
  log('                           après : ' + JSON.stringify(res.apres.stats));
  return res;
}
// 1) cache tel que laissé par les clics précédents (arénas, discipline… encore valides : 12 h)
scenario('A. Cache tel quel (frais)', () => {});
// 2) caches expirés (cas réel du 28 déc. : arénas 3,5 s) — AVANT paie au clic ; APRÈS : le déclencheur a tourné à 22 h 29
scenario('B. Caches expirés + déclencheur de préchauffage à 22 h 29 (après seulement)', (st, c, v) => {
  ['ARENA2', 'PEN1', 'GMODEL2', 'OPP_ADJ2', 'TSTR', 'CUR_TEAMS', 'INJ2', 'OWN3', 'ROOKIES', 'LSV'].forEach(k => st.cache._map.delete(k));
  if (v === 'apres') { exec('apres', "typeof warmCaches === 'function' && warmCaches()", st, c); }
});
// 3) déclencheur ABSENT (repli) : APRÈS doit se comporter comme AVANT, fin de mise à jour comprise
const R3 = scenario('C. Caches expirés, AUCUN déclencheur (repli)', st => {
  ['ARENA2', 'PEN1', 'GMODEL2', 'OPP_ADJ2', 'TSTR', 'CUR_TEAMS', 'INJ2', 'OWN3', 'ROOKIES', 'LSV'].forEach(k => st.cache._map.delete(k));
});
log('- classeur entier après le clic (repli) : ' + (R3.avant.sheets === R3.apres.sheets ? 'IDENTIQUE' : 'DIFFÉRENT'));
// 4) premier clic du jour : balayage complet du calendrier (pages lues en parallèle dans APRÈS)
scenario('D. Premier clic du jour (balayage complet du calendrier)', st => { delete st.props.doc.LIVE_FULLSCAN; });
// 5) cache entièrement vide (éviction totale)
scenario('E. Cache entièrement vidé', st => { st.cache._map.clear(); });
// 6) feuille d'équipe dont l'en-tête a changé depuis (filet de la mémoire des feuilles d'équipe)
scenario('F. En-tête d’une feuille d’équipe modifié', st => { const sh = st.ss._sheets.find(s => s.getName() === W.FANT[4]); sh._data[0][0] = 'Autre chose'; });
// 7) présences sur la glace déjà toutes lues (cas normal en saison) : APRÈS ne réécrit plus la feuille « APP Glace »
const R8 = scenario('H. Présences déjà à jour (aucun match à relire)', st => {
  const sh = st.ss._sheets.find(s => s.getName() === 'APP Glace'), gm = st.ss._sheets.find(s => s.getName() === 'LNH Parties');
  const ids = gm._data.slice(1).map(r => +r[0]).filter(x => x).sort((a, b) => a - b);
  sh._data.length = 0; ids.forEach((id, i) => { sh._data[i] = [id, JSON.stringify({ teams: {}, len: 3600, tries: 6 })]; });   // tous lus (6 essais épuisés)
});
log('- classeur entier après le clic : ' + (R8.avant.sheets === R8.apres.sheets ? 'IDENTIQUE' : 'DIFFÉRENT'));
// 8) témoin négatif : le harnais doit VOIR un cache altéré (facteur d'aréna de BOS × 1,001)
if (!SANS) scenario('G. Témoin négatif : préchauffage altéré (doit être DIFFÉRENT)', (st, c, v) => {
  st.cache._map.delete('ARENA2');
  if (v === 'apres') { exec('apres', "typeof warmCaches === 'function' && warmCaches()", st, c); const e = st.cache._map.get('ARENA2'), a = JSON.parse(e.v); a.BOS[0] = Math.round(a.BOS[0] * 1001) / 1000; e.v = JSON.stringify(a); }
});
log('\nchamps d’ombre retirés avant comparaison : ' + JSON.stringify(NOUVEAUX));
fs.writeFileSync(path.join(__dirname, process.env.OUT || 'resultat.txt'), out.join('\n') + '\n');
