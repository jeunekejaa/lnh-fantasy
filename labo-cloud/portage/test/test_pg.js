// Test Node : agrégats joueur × match (xgv4Game_ : ixg, ongf, onxgf, …, xg_cal recalé) contre lab/xg_v4/player_games.pkl (2026),
// pour les matchs que l'app notera (> cut). Les matchs <= cut alimentent l'état avec les xG Python (comme j3Backfill).
const fs = require('fs'), zlib = require('zlib'), vm = require('vm'), path = require('path');
const CODE = path.join(__dirname, '..', 'code'), LAB = '/home/claude/lab';
const ctx = { console: console, Math: Math, JSON: JSON }; vm.createContext(ctx);
['XgV4Model.gs', 'XgV4.gs'].forEach(f => vm.runInContext(fs.readFileSync(path.join(CODE, f), 'utf8') + '\n;this.XGV4_MODEL=XGV4_MODEL;', ctx, { filename: f }));
const hands = JSON.parse(fs.readFileSync(LAB + '/xg_v4/mains.json', 'utf8')), BX = JSON.parse(fs.readFileSync(LAB + '/portage/ref_game_bx.json', 'utf8'));
const L = fs.readFileSync(LAB + '/portage/ref_pg_2026.csv', 'utf8').trim().split('\n'), H = L[0].split(','), ref = {};
L.slice(1).forEach(l => { const v = l.split(','), o = {}; H.forEach((h, j) => { o[h] = v[j]; }); ref[o.gameId + '|' + o.pid] = o; });
const files = fs.readdirSync(LAB + '/nhl_raw/2026').filter(f => f.endsWith('.json.gz')).sort();
let st = { arenas: {}, lg: [0, 0, 0, 0], b: 0, x: 0 }, cut = ctx.XGV4_MODEL.cut, n = 0, miss = 0, extra = 0, mx = {}, guard = 0, t0 = Date.now();
for (const f of files) {
  const d = JSON.parse(zlib.gunzipSync(fs.readFileSync(LAB + '/nhl_raw/2026/' + f)).toString()), gid = d.pbp.id;
  if (gid <= cut) {
    try { ctx.xgv4Game_(d, st, hands); } catch (e) { guard++; }        // garde-fou : doit refuser
    const g = ctx.xgv4ParseGame_(d); st = ctx.xgv4Feats_(g.rows, st, hands).st; st.b += BX[gid][0]; st.x += BX[gid][1];   // (Feats_ recopie b et x)
    continue;
  }
  const r = ctx.xgv4Game_(d, st, hands); st = r.st;
  Object.keys(r.players).forEach(pid => {
    const o = r.players[pid], y = ref[gid + '|' + pid];
    if (!y) { extra++; return; }
    n++;
    ['ixg', 'ishots', 'ongf', 'onga', 'onxgf', 'onxga'].forEach(k => { const e = Math.abs(o[k] - +y[k]); if (!(e <= (mx[k] || 0))) mx[k] = e; });
  });
  Object.keys(ref).filter(k => k.startsWith(gid + '|')).forEach(k => { if (!r.players[k.split('|')[1]]) miss++; });
}
const out = [`agrégats joueur × match, matchs > cut (${cut}) : ${n} lignes comparées ; JS seulement ${extra} ; Python seulement ${miss}`,
  `écart max : ${Object.keys(mx).map(k => k + ' ' + mx[k].toExponential(2)).join(' ; ')}`,
  `garde-fou : ${guard} matchs <= cut refusés par xgv4Game_ (attendu : ${files.filter(f => +f.slice(0, 10) <= cut).length})`, `temps ${((Date.now() - t0) / 1000).toFixed(1)} s`];
console.log(out.join('\n')); fs.writeFileSync(path.join(__dirname, 'resultat_pg.txt'), out.join('\n') + '\n');
