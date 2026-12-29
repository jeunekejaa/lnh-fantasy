// Test : la carte légère rendue depuis le JSON contient les mêmes chiffres que la fiche HTML de référence (Lane Hutson).
// node test_cartes.js <cartes_2026-27.json> <fiche_lane_hutson.html> [note_hors_systeme_2026-27.csv]
const fs = require('fs'), R = require('./cartes_rendu.js');
const [js, ref] = process.argv.slice(2);
const D = JSON.parse(fs.readFileSync(js, 'utf8')), c = D.joueurs['8483457'];
const out = R.carteHtml(c, D.meta);
const txt = s => s.replace(/<1 %/g, '&lt;1 %').replace(/<style>[\s\S]*?<\/style>|<script>[\s\S]*?<\/script>|<svg[\s\S]*?<\/svg>/g, ' ').replace(/<[^>]+>/g, ' ').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&').replace(/&#x27;/g, "'").replace(/&quot;/g, '"').replace(/\s+/g, ' ');
const F = txt(fs.readFileSync(ref, 'utf8')), O = txt(out);
let ko = 0; const t = (nom, a, b) => { const ok = a === b; if (!ok) ko++; console.log((ok ? 'OK  ' : 'ÉCHEC ') + nom + ' : fiche=' + a + ' carte=' + b); };
const m = (s, re) => { const x = s.match(re); return x ? x.slice(1).join(' | ') : null; };
// 1) chiffres ciblés, lus dans les deux textes avec la même expression
const CIBLES = [
  ['âge', /Défenseur, (\d+) ans/], ['saison', /(\d+) matchs (\d+) buts (\d+) passes (\d+) points ([\d:]+) par match/],
  ['overall', /(\d+) Overall (\S+) sur (\d+) défenseurs/], ['attaque', /(\d+) Attaque (\S+)/], ['défense', /(\d+) Défense (\S+)/],
  ['buts ajoutés', /(\S+) buts ajoutés par saison/], ['talent', /(\d+) Talent à 5 contre 5 (?:· )?(\S+) sur (\d+)/], ['valeur', /(SOUS-ESTIMÉ|SURESTIMÉ|À SA JUSTE VALEUR)/],
  ['case chances', /(\d+) Chances créées/], ['case finition', /(\d+) Finition (?!Sa)/], ['case passes', /(\d+) Passes (?!×)/], ['case AN', /(\d+) Avantage num\. (?!Son|Sa)/],
  ['case effet att.', /(\d+) Effet attaque/], ['case effet déf.', /(\d+) Effet défense (?!:)/], ['case discipline', /(\d+) Discipline/], ['adversaires', /(\d+) Adversaires/],
  ['composantes', /Attaque à 5 c\. 5 (\S+) Défense à 5 c\. 5 (\S+) Finition (\S+) Avantage num\. (\S+) Désavantage num\. (\S+) Punitions (\S+)/],
  ['overall lead', /Overall : (\d+) (\S+) sur 197 défenseurs\. En vrai, son jeu complet vaut (\S+) buts/], ['overall addition', /Attaque \+ Défense \+ Punitions = ([^=]+) = (\S+)/],
  ['meilleur', /Le meilleur des défenseurs, ([^(]+) \((\S+)\), a 100/], ['attaque addition', /Attaque à 5 contre 5 \+ Finition \+ Avantage num\. = ([^=]+) = (\S+)/],
  ['passes lead', /Passes : (\d+) (\S+) sur 197 défenseurs\. (En vrai[^.]+\.)/], ['passes monte', /Passes : 91[\s\S]*?Ce qui le monte : ([^.]+)\./],
  ['défense lead', /Effet défense : (\d+) (\S+) sur 197 défenseurs\. En vrai, chaque adversaire tire (\S+) % de moins contre lui, et la rondelle sort de sa zone (\S+) %/],
  ['défense monte', /Effet défense : 71[\s\S]*?Ce qui le monte : ([^,]+ \(\S+\)), ([^,]+ \(\S+\)), ([^,]+ \(\S+\)), en points/], ['défense baisse', /Effet défense : 71[\s\S]*?Ce qui le baisse : (ses fins de présence \(\S+\))/],
  ['adv lead', /par (\d+) % des défenseurs/], ['jumeaux', /environ (\d+) points par 84 matchs, et 8 cas sur 10 entre (\d+) et (\d+)/],
  ['jumeau 1', /(Adam Fox) (2019-20) (\S+) (\S+)/], ['jumeau 4', /(Miro Heiskanen) (2022-23) (\S+) (\S+)/],
  ['FP/match', /(\S+) FP par match prévus Note fantasy (\d+) (\S+) sur (\d+) défenseurs\. Cette saison : (\S+) par match/],
  ['FP fin', /(\d+) FP d’ici la fin/], ['FP déjà', /Déjà (\d+) FP en (\d+) matchs\. Saison complète : environ (\d+)/], ['matchs attendus', /(\d+) matchs attendus sur (\d+) (SOLIDE|MOYEN|FRAGILE) (\d+) % de chances/],
  ['pont avant', /Avant la saison .*? (\d,\d\d) Sa saison/], ['pont saison', /Sa saison Ce qu’il produit vraiment cette année, en (\d+) matchs\. (\d,\d\d)/], ['pont mélange', /Le mélange des deux .*? (\d,\d\d) Ajustement/],
  ['ajustement', /Ajustement du mélange [^−+]+([−+]\d,\d\d|0,00)/], ['buts attendus', /Lui : (\S+) buts? par rapport à ses chances\. Son équipe, avec lui sur la glace : (\S+)\. Au-dessus des chances, ça redescend souvent\. (\S+)/],
  ['chance points', /un point sur (\d+) % des buts de son équipe quand il est sur la glace, contre (\d+) % en carrière\. Un écart se corrige souvent\. (\S+)/],
  ['mérite', /Son temps de glace comparé à sa production, dans son équipe\. (\S+)/], ['confiance', /sur ses 5 derniers matchs : (\S+)\. Plus il joue, plus il produit\. (\S+)|sur ses 5 derniers matchs : (\S+)\. (\S+)/],
  ['Strange', /Doctor Strange Le mélange plus les cinq corrections\. C’est le chiffre du haut\. (\S+)/], ['Xavier', /Le modèle de l’app prévoit (\S+) \((\S+)\)/],
  ['FP stats', /Buts ×3 : (\S+) Passes ×2 : (\S+) Points en AN ×0,5 : (\S+) Tirs ×0,2 : (\S+) Mises en échec ×0,2 : (\S+) Tirs bloqués ×0,4 : (\S+) Points en DN ×0,5 : (\S+)/],
];
for (const [n, re] of CIBLES) { let a = m(F, re), b = m(O, re); if (n === 'confiance') { a = a && a.split(' | ').filter(x => x !== 'undefined' && x).slice(0, 1).join(); b = b && b.split(' | ').filter(x => x !== 'undefined' && x).slice(0, 1).join(); } t(n, a, b); }
// projections : la fiche affiche « 13 buts 6 déjà, entre 9 et 17 » et « 74 points 34 déjà 59 91 »
t('proj buts', m(F, /(\d+) buts (\d+) déjà, entre (\d+) et (\d+) à la fin/), m(O, /(\d+) buts (\d+) déjà, entre (\d+) et (\d+) à la fin/));
t('proj points', m(F, /(\d+) points (\d+) déjà (\d+) (\d+)/), m(O, /(\d+) points (\d+) déjà, entre (\d+) et (\d+)/));
t('P40/P50/P100', m(F, /(\S+ %) ?40 buts (\S+ %) ?50 buts (\S+ %) ?100 points/), m(O, /(\S+ %) ?40 buts (\S+ %) ?50 buts (\S+ %) ?100 points/));
// 2) chaque note de statistique des cases (ligne « Statistique  valeur ... note ») : mêmes valeurs dans le même ordre
const nb = s => (s.match(/[−+]?\d+(?:,\d+)?/g) || []);
const ens = s => { const o = {}; nb(s).forEach(x => o[x] = (o[x] || 0) + 1); return o; };
const eF = ens(F), eO = ens(O), manque = Object.keys(eF).filter(k => !eO[k]);
console.log('\nNombres distincts dans la fiche : ' + Object.keys(eF).length + ' ; présents dans la carte : ' + (Object.keys(eF).length - manque.length));
console.log('Absents de la carte (textes fixes de méthode, graphiques remplacés par des tableaux) : ' + manque.join(' '));
// 3) note défense « hors système » (29 déc.) : JSON = CSV (defense_3ans/note_hors_systeme_2026-27.csv) pour chaque joueur, et rendue sur la carte
const HSF = process.argv[4] || __dirname + '/../../cartes/defense_3ans/note_hors_systeme_2026-27.csv';
const HS = {}; fs.readFileSync(HSF, 'utf8').replace(/^\uFEFF/, '').trim().split('\n').slice(1).forEach(l => { const x = l.split(','); HS[x[0]] = [+x[6], +x[7], +x[8]]; });
let hsKo = 0, hsN = 0;
for (const [p, j] of Object.entries(D.joueurs)) {
  const h = j.cases.defense.hs, e = HS[p];
  if (!e) { if (h) { hsKo++; console.log('ÉCHEC hs sans ligne CSV : ' + p); } continue; }
  hsN++; if (!h || h[0] !== e[0] || h[1] !== e[1] || h[2] !== e[2]) { hsKo++; if (hsKo < 6) console.log('ÉCHEC hs ' + p + ' json=' + JSON.stringify(h) + ' csv=' + JSON.stringify(e)); continue; }
  const T = txt(R.carteHtml(j, D.meta)), nE = e[0] >= 99.999 ? 100 : e[0] <= 0.001 ? 0 : Math.min(99, Math.max(1, +R.pyFixed(e[0], 0))), rg = e[1] === 1 ? '1er' : e[1] + 'e';
  if (!T.includes('Effet défense Hors système : ' + nE + ' (' + rg + ')') || !T.includes('Hors système : ' + nE + ' (' + rg + ' sur ' + e[2] + ' ' + (j.d ? 'défenseurs' : 'attaquants') + ').')) { hsKo++; if (hsKo < 6) console.log('ÉCHEC rendu hs ' + p); }
}
if (hsKo) ko++;
console.log((hsKo ? 'ÉCHEC ' : 'OK  ') + 'hors système : ' + hsN + ' cartes, JSON = CSV et rendu (case + panneau) ; ' + hsKo + ' écart(s)');
for (const [p, nom, att] of [['8483457', 'Hutson', '31e'], ['8482245', 'Zub', '1er']]) { const h = D.joueurs[p].cases.defense.hs; t('hors système ' + nom + ' (rang attendu ' + att + ')', att, h ? (h[1] === 1 ? '1er' : h[1] + 'e') : null); }
console.log('\nTaille de la carte rendue : ' + out.length + ' caractères ; ' + (ko ? ko + ' ÉCHEC(S)' : 'tous les chiffres ciblés identiques'));
const apercu = (f, html) => fs.writeFileSync(__dirname + '/' + f, '<!DOCTYPE html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>body{background:#090c13;margin:0;padding:10px}' + R.CARTE_CSS + '</style>' + html + '<script>' + fs.readFileSync(__dirname + '/cartes_rendu.js', 'utf8') + ';lierCarte(document)</script>');
apercu('apercu_hutson.html', out); apercu('apercu_zub.html', R.carteHtml(D.joueurs['8482245'], D.meta));
process.exit(ko ? 1 : 0);
