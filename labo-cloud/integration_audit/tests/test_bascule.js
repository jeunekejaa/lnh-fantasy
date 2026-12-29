// BASCULE (Bascule.gs) : Doctor Strange = projection officielle des patineurs, Xavier en ombre (mx), interrupteur MODEL_OFFICIEL.
//  1) projet complet chargé (aucune collision) ; 2) magasin J3 = état du labo (j3Backfill, tables réelles) → basculePrep_ : ds = labo (strange_ref.json, ≤ 1e-6) ;
//  3) basculeApply_ : model = ds, mx = Xavier, taux par stat remis à l'échelle, « Mon info » = même écart, repli (absent, NaN, joueur inconnu) = Xavier + fb ;
//  4) MODEL_OFFICIEL = 'xavier' → rien (null) ; valeur inconnue → strange ; magasin absent → tous en repli + raison ;
//  5) capture « officiel » / « xavier » (jnModel_) ; 6) couverture : patineurs du magasin sans Strange (raisons).
'use strict';
const vm = require('vm'), fs = require('fs');
const { makeGas, makeClock } = require('./gas_mock'), PJ = require('./projet');
let ko = 0; const t = (ok, s) => { if (!ok) ko++; console.log((ok ? 'ok    ' : 'ÉCHEC ') + s); };
const dup = PJ.collisions(PJ.gsFiles()); t(!dup.length, 'collisions de noms dans le projet : ' + (dup.length ? dup.join(', ') : 'aucune'));
const st = { props: { doc: {}, script: {}, user: {} } }, { gas } = makeGas({ clock: makeClock(Date.parse('2026-12-29T13:00:00-05:00')), router: () => null, state: st });
const g = vm.createContext(Object.assign({}, gas));
PJ.load(g, PJ.gsFiles(), 'this.__ = { basculePrep_, basculeApply_, basculeWarn_, basculeSnap_, modelOfficiel_, modeleOfficiel, autoItems_, j3Backfill, j3Load_, j3Annotate_, jnModel_, STRANGE_TABLES, get BJ() { return BASC_J3; } };');
const X = g.__;
// 4a) sans magasin
let B = X.basculePrep_();
t(B && B.ds === null && /magasin J3 absent/.test(B.why), 'magasin absent : ' + JSON.stringify({ ds: B.ds, why: B.why }));
const m0 = { model: 2.5, rates: { g: 0.3 } }; X.basculeApply_(B, { id: 8478402, name: 'x', gp: 10 }, m0, 2.5);
t(m0.model === 2.5 && m0.mx === 2.5 && m0.fb === 1 && B.fb === 1, 'magasin absent → repli Xavier (model 2,5, fb 1)');
// 2) magasin = labo
console.log('      ' + X.j3Backfill());
B = X.basculePrep_();
const REF = JSON.parse(fs.readFileSync('/home/claude/lab/portage/strange_ref.json', 'utf8'));
let n = 0, mx = 0, miss = 0;
Object.keys(REF).forEach(p => { const d = B.ds[p]; if (!d) { miss++; return; } n++; mx = Math.max(mx, Math.abs(d.ds - REF[p].strange)); });
const extra = Object.keys(B.ds).filter(p => !REF[p]).length;
t(n > 700 && !miss && !extra && mx <= 1e-6, `basculePrep_ (magasin = labo, match 600) vs labo strange_ref.json : ${n} patineurs, manquants ${miss}, en trop ${extra}, |écart| max ${mx.toExponential(1)}`);
t(X.BJ && X.BJ.R && X.BJ.R.ds === B.ds, 'calcul Strange gardé pour j3Annotate_ (un seul calcul par mise à jour)');
// 3) basculeApply_
const pid = '8478402', ds = B.ds[pid].ds, m1 = { model: 5.0, rates: { g: 0.6, a: 1.0, ppp: 0.4, shp: 0, sog: 3.5, hit: 0.5, blk: 0.4 } };
const fp = r => 3 * r.g + 2 * r.a + 0.5 * r.ppp + 0.5 * r.shp + 0.2 * r.sog + 0.2 * r.hit + 0.4 * r.blk, f0 = fp(m1.rates);
m1.model = f0; X.basculeApply_(B, { id: +pid, name: 'McDavid', gp: 39 }, m1, f0);
t(Math.abs(m1.model - ds) < 1e-12 && Math.abs(m1.mx - f0) < 1e-12 && Math.abs(fp(m1.rates) - ds) < 1e-9 && !m1.fb, `model = ds (${ds.toFixed(4)}), mx = Xavier (${f0.toFixed(4)}), taux remis à l'échelle (total ${fp(m1.rates).toFixed(4)})`);
const m2 = { model: 5.3, rates: null }; X.basculeApply_(B, { id: +pid, name: 'McDavid', gp: 39 }, m2, 5.0);
t(Math.abs(m2.model - (ds + 0.3)) < 1e-12 && m2.mx === 5.3, '« Mon info » : même écart que chez Xavier (+0,3)');
[[{ id: 1, name: 'Inconnu', gp: 3 }, 'joueur inconnu'], [null, 'joueur non trouvé'], [{ id: null, name: 'sans id' }, 'sans id']].forEach(([p, why]) => {
  const m = { model: 1.7 }; X.basculeApply_(B, p, m, 1.7); t(m.model === 1.7 && m.mx === 1.7 && m.fb === 1, 'repli Xavier : ' + why); });
const Bn = Object.assign({}, B, { ds: { 5: { ds: NaN } }, fb: 0, n: 0, fbNames: [] }), mn = { model: 1.1 };
X.basculeApply_(Bn, { id: 5, name: 'N', gp: 2 }, mn, 1.1); t(mn.model === 1.1 && mn.fb === 1, 'ds NaN → repli Xavier (jamais NaN ni 0)');
const W = []; X.basculeWarn_(Object.assign({}, B, { fb: 3, n: 700, fbNames: ['A', 'B'], j3on: false }), W);
t(W.length === 2 && /3 patineur\(s\) en repli/.test(W[0]) && /figé/.test(W[1]), 'avertissements : ' + W.join(' | ').slice(0, 220));
// 4b) interrupteur
t(X.modelOfficiel_() === 'strange', 'propriété absente → strange (défaut)');
X.modeleOfficiel('xavier'); t(X.modelOfficiel_() === 'xavier' && X.basculePrep_() === null && X.BJ === null, 'MODEL_OFFICIEL = xavier → basculePrep_ null (app d’avant)');
st.props.script.MODEL_OFFICIEL = 'n’importe quoi'; t(X.modelOfficiel_() === 'strange', 'valeur inconnue → strange');
t(/valeur inconnue/.test(X.modeleOfficiel('autre')), 'modeleOfficiel(« autre ») refusé');
X.modeleOfficiel('strange');
// 4c) « stop ombre » avec Strange officiel : retour à Xavier d'abord (sinon Strange serait figé)
{ st.props.script.J3_ON = '1'; const it = X.autoItems_().find(i => i.f === 'ombre'), msg = it.off();
  t(st.props.script.MODEL_OFFICIEL === 'xavier' && !st.props.script.J3_ON && /MODEL_OFFICIEL = xavier/.test(msg), 'stop ombre (Strange officiel) → MODEL_OFFICIEL = xavier puis J3_ON retiré : ' + msg.slice(0, 120));
  const msg2 = it.off(); t(st.props.script.MODEL_OFFICIEL === 'xavier' && !/MODEL_OFFICIEL/.test(msg2), 'stop ombre (Xavier déjà officiel) : arrêt simple');
  X.modeleOfficiel('strange'); }
// 5) capture
const sch = { end: '2027-01-10', wk: [{ d: '2027-01-05', home: 'MTL', away: 'TOR' }, { d: '2027-01-07', home: 'MTL', away: 'BOS' }] };
const snapS = { updated: 'u', mo: { nom: 'strange' }, teams: [{ team: 'A', players: [{ name: 'S1', id: 1, grp: 'F', nhl: 'MTL', model: 2.4, mx: 2.1 }, { name: 'S2', id: 2, grp: 'D', nhl: 'TOR', model: 1.5, mx: 1.5, fb: 1 }, { name: 'G', id: 3, grp: 'G', nhl: 'MTL', model: 3 }] }], waivers: [] };
const put = s => { const sh = st.ss.getSheetByName('APP Data') || st.ss.insertSheet('APP Data'); sh.clearContents(); sh.getRange(1, 1, 1, 1).setValues([[JSON.stringify(s)]]); };
put(snapS);
const o = X.jnModel_(st.ss, '2027-01-04', sch, 'officiel'), x = X.jnModel_(st.ss, '2027-01-04', sch, 'xavier');
t(o.rows.length === 2 && o.rows[0].v === 2.4 && o.rows[0].vs === 4.8 && /Doctor Strange/.test(o.rows[0].note) && /repli/.test(o.rows[1].note) && /1 en repli/.test(o.info), 'capture officiel : ' + JSON.stringify(o.rows.map(r => [r.id, r.v, r.vs, r.note])));
t(x.rows.length === 2 && x.rows[0].v === 2.1 && x.rows[0].vs === 4.2, 'capture xavier (mx) : ' + JSON.stringify(x.rows.map(r => [r.id, r.v, r.vs])));
put(Object.assign({}, snapS, { mo: undefined }));
const x2 = X.jnModel_(st.ss, '2027-01-04', sch, 'xavier');
t(x2.rows[0].v === 2.4 && /MODEL_OFFICIEL = xavier/.test(x2.rows[0].note), 'capture xavier quand Xavier est officiel : = model');
// 6) couverture du magasin : patineurs avec des matchs mais sans Strange
const S = X.j3Load_(), logs = Object.keys(S.logs), T = X.STRANGE_TABLES.t;
const noDs = logs.filter(p => !B.ds[p]), noBase = noDs.filter(p => !T[p] || T[p][0] == null);
const grpOf = p => (S.logs[p][0] || [])[2];
console.log(`      couverture : ${logs.length} joueurs dans les journaux du magasin, ${Object.keys(B.ds).length} avec Strange ; sans Strange : ${noDs.length} (dont sans base v7.1 : ${noBase.length} ; groupes ${JSON.stringify(noDs.reduce((a, p) => { const k = grpOf(p); a[k] = (a[k] || 0) + 1; return a; }, {}))})`);
fs.writeFileSync(__dirname + '/../bascule_sans_strange.json', JSON.stringify(noDs.map(p => [+p, grpOf(p), S.logs[p].length, !T[p] || T[p][0] == null ? 'sans base v7.1' : 'autre'])));
console.log(ko ? ko + ' ÉCHEC(S)' : 'RÉSULTAT : OK'); process.exit(ko ? 1 : 0);
