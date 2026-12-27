// Construit les fichiers de données Apps Script du portage à partir des sorties du labo :
//   XgV4Tables.gs (mains des tireurs), J3Backfill.gs (état de saison du xG au dernier match du labo, rejoué ici sur les matchs bruts ; journaux de reprise Strange et G6),
//   StrangeParams.gs (constantes), StrangeTables.gs (tables d'avant-saison), G6Tables.gs (réglages, tables).
// Usage : node build_tables.js [CUT]   (défaut 2026020600 ; les JSON viennent de export_strange.py et export_g6.py)
const fs = require('fs'), zlib = require('zlib'), vm = require('vm'), path = require('path');
const CODE = path.join(__dirname, '..', 'code'), LAB = '/home/claude/lab', P = LAB + '/portage/', CUT = +(process.argv[2] || 2026020600), OUT = process.argv[3] || CODE;
const ctx = { console: console, Math: Math, JSON: JSON }; vm.createContext(ctx);
['XgV4Model.gs', 'XgV4.gs'].forEach(f => vm.runInContext(fs.readFileSync(path.join(CODE, f), 'utf8') + ';this.XGV4_MODEL=XGV4_MODEL;', ctx));
const hands = JSON.parse(fs.readFileSync(LAB + '/xg_v4/mains.json', 'utf8')), BX = JSON.parse(fs.readFileSync(P + 'ref_game_bx.json', 'utf8'));
let st = { arenas: {}, lg: [0, 0, 0, 0], b: 0, x: 0 }, n = 0;
fs.readdirSync(LAB + '/nhl_raw/2026').filter(f => f.endsWith('.json.gz') && +f.slice(0, 10) <= CUT).sort().forEach(f => {
  const d = JSON.parse(zlib.gunzipSync(fs.readFileSync(LAB + '/nhl_raw/2026/' + f)).toString()), g = ctx.xgv4ParseGame_(d);
  st = ctx.xgv4Feats_(g.rows, st, hands).st; st.b += BX[d.pbp.id][0]; st.x += BX[d.pbp.id][1]; n++;   // b, x : buts et xG bruts Python (post.py)
});
const H = '// Données du portage J3 générées par portage/outils/build_tables.js (' + new Date().toISOString().slice(0, 10) + ', labo jusqu\'au match ' + CUT + '). Ne pas modifier à la main.\n';
const w = (f, body) => { fs.writeFileSync(path.join(OUT, f), H + body); console.log(f, Math.round(fs.statSync(path.join(OUT, f)).size / 1024) + ' Ko'); };
w('XgV4Tables.gs', '// XGV4_HANDS : main des tireurs (L/R), api.nhle.com skater/bios 2010-2026 (xg_v4/mains.json)\n' +
  'const XGV4_HANDS = ' + JSON.stringify(hands) + ';\n');
const BK = []; BK.push('// Reprise J3 (lue UNE fois par j3Backfill ; ce fichier peut être retiré du projet ensuite)\n// XGV4_STATE.st : état de saison du xG V4 (biais d\'aréna en float32 compensé comme pandas, buts b et xG bruts x des matchs déjà joués)\n' +
  'const XGV4_STATE = ' + JSON.stringify({ cut: CUT, matchs: n, st: st }) + ';\n');
const E = JSON.parse(fs.readFileSync(P + `strange_etat_${CUT}.json`, 'utf8'));
// journaux compactés : { s: [[indice, équipe, poste] à chaque changement], r: [[gid − base, TJ s, g, a, ppp, shp, sog, hit, blk], …] } (j3UnpackLogs_ les déplie)
const pack = L => { const o = {}; Object.keys(L).forEach(p => { const s = [], r = []; let k = ''; L[p].forEach((x, i) => { const kk = x[1] + '|' + x[2]; if (kk !== k) { s.push([i, x[1], x[2]]); k = kk; } r.push([x[0], x[3]].concat(x.slice(4))); }); o[p] = { s: s, r: r }; }); return o; };
w('StrangeParams.gs', '// Doctor Strange : constantes de production 2026-27 (execution/sorties/strange_prod_constantes.json, ridge alpha 50 entraîné sur 2018-2025 ; formule réglée sur 2016-2025)\n' +
  'const STRANGE_P = ' + JSON.stringify({ lam: E.lam, formule: E.formule, KAPP: E.KAPP, bareme: E.bareme, ROLE: E.ROLE, ridge: E.ridge }) + ';\n');
w('StrangeTables.gs', '// STRANGE_TABLES.t : { pid: [b_g, b_a, b_ppp, b_shp, b_sog, b_hit, b_blk (base v7.1 par stat), toi_ly (min), ipp_car, ppg_car] } (null = manquant)\n' +
  '// STRANGE_BACKFILL : journaux de la saison jusqu\'au dernier match du labo (gid − base_gid, équipe, poste, TJ s, g a ppp shp sog hit blk), dates, cumuls xG V4 par joueur [ixg, ongf, onxgf, matchs couverts]\n' +
  'const STRANGE_TABLES = ' + JSON.stringify({ saison: E.saison, ordre: E.ordre_table, t: E.tables }) + ';\n');
BK.push('// STRANGE_BACKFILL : journaux de la saison jusqu\'au dernier match du labo (gid − base_gid, équipe, poste, TJ s, g a ppp shp sog hit blk), dates, cumuls xG V4 par joueur [ixg, ongf, onxgf, matchs couverts]\n' +
  'const STRANGE_BACKFILL = ' + JSON.stringify({ cut: E.cut, base_gid: E.base_gid, logs: pack(E.logs), dates: E.dates, xg: E.xg }) + ';\n');
const G = JSON.parse(fs.readFileSync(P + `g6_etat_${CUT}.json`, 'utf8'));
w('G6Tables.gs', '// G6 : réglages 2026 (g6_reglages.json), moyennes de ligue 2025-26, équipes an passé [tirs contre/match, victoires/match], historique des gardiens [tirs, arrêts] pondéré 1 ; 0,5 ; 0,25\n' +
  'const G6_TABLES = ' + JSON.stringify({ reglages: G.reglages, ligue: G.ligue, equipes_an_passe: G.equipes_an_passe, historique: G.historique }) + ';\n');
BK.push('// G6_BACKFILL : départs [gid − base, gardien, équipe, départ, tirs, arrêts, blanchissage, déf. prol.] et matchs d\'équipe [gid − base, équipe, tirs contre, victoire] jusqu\'au dernier match du labo (dates : STRANGE_BACKFILL.dates)\n' +
  'const G6_BACKFILL = ' + JSON.stringify({ cut: G.cut, base_gid: 2026020000, gardiens: G.gardiens.map(r => [r[0] - 2026020000].concat(r.slice(2))), equipes: G.equipes.map(r => [r[0] - 2026020000].concat(r.slice(2))) }) + ';\n');
w('J3Backfill.gs', BK.join(''));
