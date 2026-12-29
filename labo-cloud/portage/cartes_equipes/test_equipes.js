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
// (2) serveur
const LIVE = fs.readFileSync(PJ.SRC + '/Interface.html', 'utf8');
const pageNames = s => [...s.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x => PJ.topNames(x[1])).flat();
const pn = pageNames(LIVE), mine = ['equipeHtml', 'lierEquipe', 'EQUIPE_CSS', 'openTeamCard'];
t(!mine.some(n => pn.includes(n) || new RegExp('\\b' + n + '\\b').test(LIVE)) && !/lemod|class="le-|\.le-/.test(LIVE), 'page : aucun nom de Interface_equipes.html déjà pris dans Interface.html (' + mine.join(', ') + ', #lemod, .le-*)');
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
