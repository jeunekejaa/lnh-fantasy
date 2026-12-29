// Cartes d'équipes : (1) la carte légère rendue depuis le JSON a les mêmes chiffres que la carte HTML du labo (cartes.py E), 32 équipes ;
// (2) serveur : projet complet chargé sans collision (+ noms de la page), import GitHub -> onglet caché, getTeamCard, alias, 1er besoin, arrêt.
// node test_equipes.js <equipes_2026-27.json> <dossier des equipe_*.html régénérées>
'use strict';
const fs = require('fs'), vm = require('vm'), path = require('path');
const T = '/home/claude/labo-cloud-wt/labo-cloud/integration_audit/tests';
const { makeGas, makeClock } = require(T + '/gas_mock'), PJ = require(T + '/projet');
const [jsf, dir] = process.argv.slice(2);
const JS = fs.readFileSync(jsf, 'utf8'), D = JSON.parse(JS), PAGE = fs.readFileSync(__dirname + '/Interface_equipes.html', 'utf8');
let ko = 0; const t = (ok, s) => { if (!ok) ko++; if (!ok || !/^  /.test(s)) console.log((ok ? 'ok    ' : 'ÉCHEC ') + s.trim()); };
// (1) rendu : le 1er <script> de la page, exécuté seul (comme dans la page, sans document)
const code = PAGE.match(/<script>([\s\S]*?)<\/script>/)[1], mod = { exports: {} };
vm.runInNewContext(code, { module: mod, Math, String, Object, isFinite, Number });
const R = mod.exports;
const txt = s => s.replace(/<style>[\s\S]*?<\/style>|<script>[\s\S]*?<\/script>|<svg[\s\S]*?<\/svg>/g, ' ').replace(/<[^>]+>/g, ' ').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&').replace(/&#x27;/g, "'").replace(/&quot;/g, '"').replace(/\s+/g, ' ');
const m = (s, re) => { const x = s.match(re); return x ? x.slice(1).join(' | ') : null; };
const rq = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const SIT = ['5 contre 5', 'Avantage, 5 contre 4', 'Désavantage, 4 contre 5', '4 contre 4', '3 contre 3 (prolongation)', '5 contre 3', '3 contre 5', '4 contre 3', '3 contre 4', 'Notre filet désert (on attaque à 6)', 'Filet adverse désert (on protège)', 'Notre filet désert en prolongation', 'Filet adverse désert en prolongation'];
const CIBLES = [
  ['classement', /(\d+(?:er|e)) au classement général/], ['saison', /(\d+) matchs (\d+-\d+-\d+) fiche (\d+) points (\d+) buts pour (\d+) buts contre/],
  ['overall', /(\d+) Overall (\S+) sur 32 équipes/], ['buts par saison', /(\S+) buts par saison/],
  ['cases', /(\d+) Attaque (\d+) Défense (\d+) Avantage num\. (\d+) Désavantage num\. (\d+) Gardiens (\d+) Punitions/],
  ['composantes', /D’où viennent ses (\S+) buts Attaque (\S+) Défense (\S+) Avantage num\. (\S+) Désavantage num\. (\S+) Gardiens (\S+) Punitions (\S+)/],
  ['joueurs', /Ses meilleurs joueurs Joueur Overall Buts (.*?) (?:Comment|Overall du joueur)/],
].concat(SIT.map(n => ['sit ' + n, new RegExp('(?:^| )' + rq(n) + ' (\\S+) min (\\d+-\\d+) (\\S+-\\S+) (\\S+) (fiable|assez fiable|peu fiable|surtout du hasard|pas assez de temps)')]));
let nOk = 0, nT = 0, rendu = 0;
Object.keys(D.equipes).forEach(ab => {
  const ref = path.join(dir, 'equipe_' + ab.toLowerCase() + '.html');
  if (!fs.existsSync(ref)) { t(false, ab + ' : carte HTML absente (' + ref + ')'); return; }
  const out = R.equipeHtml(D.equipes[ab], D.meta); rendu = Math.max(rendu, out.length);
  const F = txt(fs.readFileSync(ref, 'utf8')), O = txt(out); let k0 = ko;
  CIBLES.forEach(([n, re]) => { const a = m(F, re), b = m(O, re); nT++; if (a === b) nOk++; t(a === b, '  ' + ab + ' ' + n + ' : html=' + a + ' carte=' + b); });
  t(m(F, /Labo d’Ulysse, (\d+ \S+ \d{4})/) === m(O, /données du (\d+ \S+ \d{4})/), '  ' + ab + ' date');
  if (ab === 'MTL') { console.log('      MTL : ' + CIBLES.slice(0, 6).map(([n, re]) => n + ' = ' + m(O, re)).join(' ; ')); }
  if (ko === k0) nOk += 0;
});
t(nOk === nT, 'chiffres ciblés identiques carte / HTML du labo : ' + nOk + ' sur ' + nT + ' (32 équipes × ' + CIBLES.length + ' segments)');
// (1b) « Ses gardiens » : chiffres = hl/donnees_xg/gardiens_2026-27.csv (team = id LNH -> abréviation), apports = case Gardiens
const HL = '/home/claude/hl', CSVL = fs.readFileSync(HL + '/donnees_xg/gardiens_2026-27.csv', 'utf8').replace(/^\uFEFF/, '').trim().split(/\r?\n/);
const hd = CSVL[0].split(','), GC = {}; CSVL.slice(1).forEach(l => { const v = l.split(','), o = {}; hd.forEach((h, i) => o[h] = v[i]); GC[+o.goalie] = o; });
const ABI = {}; JSON.parse(fs.readFileSync(HL + '/donnees/nhl_stats/team_summary_2026.json', 'utf8')).forEach(x => ABI[x.teamId] = x.teamAbbrev);
const r3 = x => Math.round(x * 1000) / 1000; let gko = [], nG = 0;
Object.keys(D.equipes).forEach(ab => {
  const c = D.equipes[ab], g = c.g || [], kG = D.meta.cp.indexOf('Gardiens'), sm = g.reduce((a, x) => a + x[9], 0);
  if (!g.length || Math.abs(sm - c.c[kG][2]) > 1e-3) gko.push(ab + ' somme ' + sm + ' != ' + c.c[kG][2]);
  if (Math.abs(g.reduce((a, x) => a + x[4], 0) - 1) > 1e-3) gko.push(ab + ' parts des départs != 100 %');
  g.forEach(x => { const o = GC[x[1]]; nG++;
    if (o ? (x[5] !== +o.ov || x[6] !== +o.rg || r3(x[7]) !== +o.val || r3(x[8]) !== +o.r || x[0] !== o.nom) : (x[5] !== null || x[6] !== null)) gko.push(ab + ' ' + x[0]); });
});
Object.keys(GC).forEach(p => { const ab = ABI[GC[p].team]; if (!ab || !D.equipes[ab].g.some(x => x[1] === +p)) gko.push('CSV ' + GC[p].nom + ' absent de ' + ab); });
t(!gko.length && D.meta.ng === Object.keys(GC).length, 'gardiens : ' + nG + ' lignes ; note, rang, val, r = CSV (' + Object.keys(GC).length + ' gardiens) ; chaque gardien du CSV dans la carte de son équipe ; apports = case Gardiens' + (gko.length ? ' — ' + gko.slice(0, 5).join(' ; ') : ''));
const OM = txt(R.equipeHtml(D.equipes.MTL, D.meta)), GM = m(OM, /Ses gardiens Gardien Matchs Départs Note Prévu En vrai (.*?) Note : de 0/);
const fw = /Jacob Fowler 3e sur 61 gardiens \d+ \d+ % 83 \+6,9 \+11,6/.test(GM || ''), db = /Jakub Dobes 27e sur 61 gardiens \d+ \d+ % 53 \+1,0 −5,1/.test(GM || '');
const mf = D.equipes.MTL.g.find(x => x[1] === 8484170), md = D.equipes.MTL.g.find(x => x[1] === 8482487);
t(fw && db && mf[6] === 3 && mf[7] === 6.897 && mf[8] === 11.552 && md[6] === 27, 'MTL : Fowler 3e (val 6,897, r 11,552), Dobeš 27e — « ' + GM + ' »');
t(/Sa case Gardiens \(73, \+6,2 buts par saison\) = le talent prévu .*Total : \+6,2/.test(GM || '') && /environ 0,1 sur 1/.test(OM), 'MTL : phrase « case Gardiens = talent prévu × part des matchs » + ligne « ramène vers la moyenne (≈ 0,1) »');
const mob = (PAGE.match(/@media\(max-width:560px\)\{([^']*)/) || [])[1] || '', sitRow = PAGE.match(/c\.sit\.forEach[^\n]*/)[0];
t(/\.le-sit \.le-c\{display:none\}/.test(mob) && (sitRow.match(/class="le-c"/g) || []).length === 1 && /<span>Attendus<\/span>/.test(PAGE) && /<b>attendus<\/b>/.test(PAGE), 'téléphone : seule la colonne Temps se cache, « Attendus » reste visible (la légende en parle)');
// (2) serveur
const LIVE = fs.readFileSync(PJ.SRC + '/Interface.html', 'utf8');
const pageNames = s => [...s.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x => PJ.topNames(x[1])).flat();
const pn = pageNames(LIVE), mine = ['equipeHtml', 'lierEquipe', 'EQUIPE_CSS', 'openTeamCard'];
const integ = LIVE.indexOf(PAGE) >= 0, REST = integ ? LIVE.replace(PAGE, '') : LIVE, prn = pageNames(REST);
if (integ) t(LIVE.split(PAGE).length === 2 && LIVE.indexOf(PAGE) > LIVE.indexOf('<!-- 📓 JOURNAL') && /^\s*<\/body>/.test(LIVE.slice(LIVE.indexOf(PAGE) + PAGE.length)), 'page : bloc 🏒 collé tel quel une seule fois, après le journal, juste avant </body>');
const pris = n => prn.includes(n) || (!(integ && n === 'openTeamCard') && new RegExp('\\b' + n + '\\b').test(REST));   // intégré : l'accroche appelle openTeamCard sans la déclarer
t(!mine.some(pris) && !/lemod|class="le-|\.le-/.test(REST), 'page' + (integ ? ' (hors bloc 🏒)' : '') + ' : aucun nom de Interface_equipes.html déjà pris dans Interface.html (' + mine.join(', ') + ', #lemod, .le-*)' + (integ ? ' ; openTeamCard seulement appelé par l’accroche' : ''));
const clock = makeClock(Date.parse('2027-01-03T10:00:00-05:00')), st = { props: { doc: {}, script: { CODE_REPO: 'x/y', CODE_SHA: 'a'.repeat(40), CODE_VER: 'v' }, user: {} } };
const PL = fs.readFileSync('/home/claude/lnh-fantasy/cartes/cartes_2026-27.json', 'utf8'); let fe = 0, fp = 0, eq404 = false;
const router = u => { if (/\/cartes\/equipes_2026-27\.json/.test(u)) { fe++; return eq404 ? [404, ''] : [200, JS]; } if (/\/cartes\/cartes_2026-27\.json/.test(u)) { fp++; return [200, PL]; } return null; };
const { gas } = makeGas({ clock, router, state: st }), g = vm.createContext(Object.assign({}, gas));
const files = PJ.gsFiles(), dup = PJ.collisions(files);
t(!dup.length, 'projet complet (' + files.length + ' fichiers .gs) chargé : noms en double : ' + (dup.join(', ') || 'aucun'));
PJ.load(g, files, 'this.__=({cartesImporter,getTeamCard,carteJoueur,autoSetup_,autoTravail,autoChange_,CARTES_EQ});');
const X = g.__;
let r = X.cartesImporter(true);
const sh = () => st.ss.getSheetByName(X.CARTES_EQ.SHEET);
t(r.equipes && r.equipes.equipes === 32 && sh() && sh().getLastRow() === 33, 'cartesImporter : joueurs ' + r.joueurs + ' + équipes ' + JSON.stringify(r.equipes) + ' (onglet « ' + X.CARTES_EQ.SHEET + ' », 33 lignes)');
const big = Math.max(...Object.values(D.equipes).map(x => JSON.stringify(x).length));
t(big < 49000 && JSON.stringify(D.meta).length < 49000, 'cellules < 50 000 car. (plus grosse équipe ' + big + ', meta ' + JSON.stringify(D.meta).length + ') ; cache ' + JS.length + ' < 100 000');
const a = JSON.parse(X.getTeamCard('MTL'));
t(a.ok && JSON.stringify(a.c) === JSON.stringify(D.equipes.MTL) && JSON.stringify(a.meta) === JSON.stringify(D.meta), 'getTeamCard(MTL) = carte et meta du JSON');
t(R.equipeHtml(a.c, a.meta) === R.equipeHtml(D.equipes.MTL, D.meta), 'rendu de MTL via le serveur = rendu direct');
const al = [['tb', 'TBL'], ['NJ', 'NJD'], ['LA', 'LAK'], ['SJ', 'SJS'], ['UTAH', 'UTA'], [' mtl ', 'MTL']].map(([x, y]) => { const q = JSON.parse(X.getTeamCard(x)); return q.ok && q.c.ab === y; });
t(al.every(Boolean), 'alias ESPN / minuscules : TB, NJ, LA, SJ, UTAH, « mtl »');
const no = JSON.parse(X.getTeamCard('XYZ')), nm = JSON.parse(X.getTeamCard('meta'));
t(!no.ok && /Pas de carte/.test(no.err) && !nm.ok, 'équipe inconnue / « meta » : message, jamais une fausse carte');
const f0 = fe; r = X.cartesImporter(true);
t(fe === f0 + 1 && r.equipes.skip, 'même calcul : équipes pas réécrites (' + JSON.stringify(r.equipes) + ')');
st.ss.deleteSheet(sh()); st.cache._map.clear();
const b = JSON.parse(X.getTeamCard('COL'));
t(b.ok && b.c.ab === 'COL' && sh(), 'onglet supprimé : importé au 1er clic (getTeamCard)');
const fc = fe; X.getTeamCard('CAR'); X.getTeamCard('EDM');
t(fe === fc, 'clics suivants : lus dans le cache, aucun téléchargement');
eq404 = true; st.ss.deleteSheet(sh()); st.cache._map.clear();
r = X.cartesImporter(false);
t(r.joueurs > 500 && r.equipes && /404/.test(r.equipes.err), 'fichier des équipes absent du dépôt : les joueurs s’importent quand même (' + r.equipes.err + ')');
const c4 = JSON.parse(X.getTeamCard('MTL'));
t(!c4.ok && /impossible/.test(c4.err), 'puis getTeamCard : message clair (' + c4.err + ')');
eq404 = false; X.autoChange_('cartes', ''); st.cache._map.clear();
const c5 = JSON.parse(X.getTeamCard('MTL'));
t(!c5.ok && /pas encore importées/.test(c5.err), 'arrêt « cartes » (Auto.gs) : pas d’import au clic, message « pas encore importées »');
console.log('Taille : JSON ' + JS.length + ' car. ; bloc de page ' + PAGE.length + ' car. (' + require('zlib').gzipSync(PAGE).length + ' compressé) ; plus grosse carte rendue ' + rendu + ' car.');
console.log(ko ? ko + ' ÉCHEC(S)' : 'RÉSULTAT : OK — tous les chiffres ciblés identiques'); process.exit(ko ? 1 : 0);
