// Import des cartes robuste (panne du 29 déc. 2026 : onglet « APP Cartes » VIDE -> « Pas de carte pour ce joueur ») + cartesListe.
// Charge TOUT le projet (SRC=…/src, par défaut le worktree cartes-fix) avec les bouchons Apps Script, et vérifie :
//  import réussi ; import qui échoue au milieu (l'ancien onglet reste intact, aucun onglet vide) ; onglet vide existant (réimport) ;
//  deux appels simultanés (un seul import, l'autre « déjà en cours ») ; CARTES_ERR visible dans ?what=ver ; cartesListe léger et en cache.
'use strict';
process.env.SRC = process.env.SRC || '/home/claude/wt-cartes/src';
const fs = require('fs'), vm = require('vm');
const IA = '/home/claude/labo-cloud-wt/labo-cloud/integration_audit/tests';
const { makeGas, makeClock } = require(IA + '/gas_mock'), PJ = require(IA + '/projet');
const REPO = process.env.SRC.replace(/\/src$/, '');
const JS = fs.readFileSync(REPO + '/cartes/cartes_2026-27.json', 'utf8'), D = JSON.parse(JS), NJ = Object.keys(D.joueurs).length;
const JE = fs.readFileSync(REPO + '/cartes/equipes_2026-27.json', 'utf8'), E = JSON.parse(JE);
let ko = 0; const t = (ok, s) => { if (!ok) ko++; console.log((ok ? 'ok    ' : 'ÉCHEC ') + s); };

function monde() {
  const clock = makeClock(Date.parse('2026-12-29T15:00:00-05:00')), st = { props: { doc: {}, script: { CODE_REPO: 'x/y', CODE_SHA: 'a'.repeat(40), CODE_VER: 'v' }, user: {} } };
  const W = { fetches: 0, onFetch: null, exec: 1, holder: 0 };
  const router = u => {
    let r = null;
    if (/\/cartes\/cartes_2026-27\.json/.test(u)) { W.fetches++; r = [200, JS]; }
    else if (/\/cartes\/equipes_2026-27\.json/.test(u)) r = [200, JE];
    if (r && W.onFetch) { const f = W.onFetch; W.onFetch = null; f(u); }
    return r;
  };
  const { gas, stats } = makeGas({ clock, router, state: st });
  // verrou réaliste : une « exécution » (W.exec) le tient ; une autre exécution ne l'obtient pas (attente écoulée)
  const lock = () => ({ tryLock: () => { if (W.holder && W.holder !== W.exec) return false; W.holder = W.exec; return true; }, waitLock() { if (W.holder && W.holder !== W.exec) throw new Error('timeout'); W.holder = W.exec; },
    releaseLock: () => { if (W.holder === W.exec) W.holder = 0; }, hasLock: () => W.holder === W.exec });
  gas.LockService = { getDocumentLock: lock, getScriptLock: lock, getUserLock: () => ({ tryLock: () => true, releaseLock() {}, hasLock: () => true }) };
  const g = vm.createContext(Object.assign({}, gas));
  PJ.load(g, PJ.gsFiles(), 'this.__=({cartesImporter,carteJoueur,carteParPid,getTeamCard,cartesListe,codeStatus_,autoSetup_,autoTravail,autoChange_,autoState_,cartesValide_,CARTES,CARTES_EQ});');
  return { X: g.__, st, W, stats, clock };
}
const noms = ss => ss.getSheets().map(s => s.getName());

// 1) import réussi
{
  const { X, st } = monde();
  const r = X.cartesImporter();
  const sh = st.ss.getSheetByName('APP Cartes');
  t(r.joueurs === NJ && sh && sh.getLastRow() === NJ + 1 && sh._hidden, `import réussi : ${r.joueurs} joueurs, ${sh && sh.getLastRow()} lignes, onglet caché`);
  t(!noms(st.ss).some(n => /~import/.test(n)), 'aucun onglet temporaire laissé : ' + noms(st.ss).join(' | '));
  t(st.props.script.CARTES_N === String(NJ) && st.props.script.CARTES_EQ_N === '32' && JSON.parse(st.props.script.CARTES_DERNIER).joueurs === NJ, 'CARTES_N, CARTES_EQ_N et CARTES_DERNIER enregistrés');
  t(st.stats.write >= Math.ceil((NJ + 1) / X.CARTES.PAQUET), 'écrit par paquets de ' + X.CARTES.PAQUET + ' lignes (' + Math.ceil((NJ + 1) / X.CARTES.PAQUET) + ' appels setValues au moins)');
  const c = JSON.parse(X.carteJoueur('Lane Hutson', 'MTL', true));
  t(c.ok && JSON.stringify(c.c) === JSON.stringify(D.joueurs['8483457']) && c.meta && c.meta.date === D.meta.date, 'carteJoueur(Lane Hutson) = carte du JSON, meta comprise');
  const p = JSON.parse(X.carteParPid(8483457, false));
  t(p.ok && p.c.n === 'Lane Hutson' && !p.meta, 'carteParPid(8483457) = Lane Hutson');
  t(!JSON.parse(X.carteParPid('1', false)).ok && JSON.parse(X.carteParPid('1', false)).absent, 'carteParPid inconnu : absent (pas de « Réessayer »)');
}
// 2) import qui échoue au milieu : l'ancien onglet reste intact, l'erreur est enregistrée et visible dans ?what=ver
{
  const { X, st } = monde();
  X.cartesImporter();
  const avant = st.ss.getSheetByName('APP Cartes'), lignes = avant.getLastRow(), a5 = avant.getRange(300, 4).getValue();
  const ins = st.ss.insertSheet; let n = 0;
  st.ss.insertSheet = function (nom) { const s = ins.apply(this, arguments); if (/APP Cartes ~import/.test(nom)) { const gr = s.getRange; s.getRange = function () { const rg = gr.apply(s, arguments); const P = new Proxy(rg, { get(o, k) { if (k === 'setValues') return v => { if (++n === 5) throw new Error('Service Spreadsheets timed out (simulé)'); return o.setValues(v); }; if (k === 'setNumberFormat') return () => P; return o[k]; } }); return P; }; } return s; };
  let err = null; try { X.cartesImporter(false); } catch (e) { err = e.message; }
  st.ss.insertSheet = ins;
  const apres = st.ss.getSheetByName('APP Cartes');
  t(/timed out/.test(err || ''), 'import coupé au 5e paquet : erreur remontée (' + err + ')');
  t(apres === avant && apres.getLastRow() === lignes && apres.getRange(300, 4).getValue() === a5, 'ancien onglet intact (' + lignes + ' lignes, même contenu)');
  t(!noms(st.ss).some(n => /~import/.test(n)), 'onglet temporaire retiré');
  const ce = JSON.parse(st.props.script.CARTES_ERR || 'null');
  t(ce && ce.ou === 'joueurs' && /timed out/.test(ce.err) && /^2026-12-29 \d\d:\d\d:\d\d$/.test(ce.t), 'CARTES_ERR = ' + JSON.stringify(ce));
  const v = JSON.parse(X.codeStatus_());
  t(v.ok && v.cartes && v.cartes.err && /timed out/.test(v.cartes.err.err) && v.cartes.joueurs.lignes === NJ + 1 && v.cartes.joueurs.attendu === NJ + 1 && v.cartes.dernier.joueurs === NJ, '?what=ver expose l’erreur, le dernier succès et les lignes : ' + JSON.stringify(v.cartes).slice(0, 220) + '…');
  t(JSON.parse(X.carteJoueur('Lane Hutson', 'MTL', false)).ok, 'les cartes restent servies après l’échec');
  // échec SANS ancien onglet : aucun onglet vide laissé, la page reçoit une erreur avec « Réessayer »
  const w2 = monde(); w2.st.cache._map.clear();
  const ins2 = w2.st.ss.insertSheet;
  w2.st.ss.insertSheet = function (nom) { const s = ins2.apply(this, arguments); if (/APP Cartes ~import/.test(nom)) s.getRange = () => { throw new Error('Argument too large (simulé)'); }; return s; };
  const r2 = JSON.parse(w2.X.carteJoueur('Lane Hutson', 'MTL', true));
  t(!r2.ok && r2.reessayer && /impossible/.test(r2.err) && !w2.st.ss.getSheetByName('APP Cartes') && !noms(w2.st.ss).some(n => /~import/.test(n)), '1er clic, import en échec : aucun onglet vide créé, réponse « ' + r2.err + ' » (reessayer)');
  w2.st.ss.insertSheet = ins2;
  const r3 = JSON.parse(w2.X.carteJoueur('Lane Hutson', 'MTL', true));
  t(r3.ok, '« Réessayer » une fois le problème réglé : carte servie');
}
// 3) onglet vide existant (la panne réelle) : réimport au clic, caches périmés ignorés
{
  const { X, st, W } = monde();
  const vide = st.ss.insertSheet('APP Cartes'); vide.hideSheet();                         // créé, clearContents, puis coupé
  st.cache.put('CARTES_IDX', JSON.stringify({}), 21600);                                   // ancien format de cache (index vide)
  t(!X.cartesValide_(vide, 'CARTES_N'), 'onglet présent mais vide = non valide');
  const r = JSON.parse(X.carteJoueur('Lane Hutson', 'MTL', true));
  const sh = st.ss.getSheetByName('APP Cartes');
  t(r.ok && r.c.n === 'Lane Hutson' && W.fetches === 1 && sh !== vide && sh.getLastRow() === NJ + 1 && st.ss.getSheets().filter(s => s.getName() === 'APP Cartes').length === 1, 'onglet vide : réimporté au clic (1 téléchargement), carte servie, un seul onglet « APP Cartes »');
  // onglet incomplet (lignes < attendu)
  sh.getRange(400, 1, NJ + 2 - 400, 5).clearContent(); st.cache._map.clear();
  t(!X.cartesValide_(sh, 'CARTES_N'), 'onglet incomplet (' + sh.getLastRow() + ' lignes sur ' + (NJ + 1) + ') = non valide');
  const r2 = JSON.parse(X.carteJoueur('Lane Hutson', 'MTL', false));
  t(r2.ok && W.fetches === 2 && st.ss.getSheetByName('APP Cartes').getLastRow() === NJ + 1, 'onglet incomplet : réimporté');
  // Auto.gs : onglet vide = à réimporter même si la version est la même
  X.autoChange_('prechauffage,journal,ombre', '');
  X.autoTravail(); const st0 = X.autoState_();
  const vide2 = st.ss.getSheetByName('APP Cartes'); vide2.clearContents(); st.cache._map.clear();
  const log = X.autoSetup_();
  t(st0.cartes === 'a'.repeat(40) && (st.triggers || []).some(x => x.getHandlerFunction() === 'autoTravail'), 'Auto.gs : onglet vidé, même commit -> autoTravail reprogrammé (' + log.join(' · ') + ')');
  const rr = X.autoTravail();
  t(/cartes importées/.test(rr) && st.ss.getSheetByName('APP Cartes').getLastRow() === NJ + 1, 'autoTravail : ' + rr);
  // cartes d'équipes : onglet vide -> réimport par getTeamCard
  st.ss.getSheetByName('APP Cartes équipes').clearContents(); st.cache._map.clear();
  const tc = JSON.parse(X.getTeamCard('MON'));
  t(tc.ok && tc.c.ab === 'MTL' && st.ss.getSheetByName('APP Cartes équipes').getLastRow() === 33, 'getTeamCard : onglet d’équipes vide -> réimporté, carte MTL servie');
}
// 4) deux appels simultanés : un seul import ; l'autre reçoit « déjà en cours » (avec Réessayer), Auto.gs ne compte pas ça comme une erreur
{
  const { X, st, W } = monde();
  let pendant = null, autoPendant = null;
  W.onFetch = () => { W.exec = 2; pendant = JSON.parse(X.carteJoueur('Nick Suzuki', 'MTL', true)); autoPendant = X.autoTravail(); W.exec = 1; };   // 2e exécution pendant que la 1re télécharge
  X.autoChange_('prechauffage,journal,ombre', '');
  const r1 = JSON.parse(X.carteJoueur('Lane Hutson', 'MTL', true));
  t(r1.ok && W.fetches === 1, '1er clic : import + carte (1 seul téléchargement)');
  t(pendant && !pendant.ok && pendant.reessayer && /déjà en cours/.test(pendant.err), '2e clic simultané : « ' + (pendant && pendant.err) + ' » (reessayer), pas de 2e import');
  t(/déjà en cours ailleurs/.test(autoPendant || '') && X.autoState_().cartes == null && !X.autoState_().err_cartes, 'autoTravail simultané : ' + autoPendant + ' (pas d’erreur 6 h)');
  W.exec = 2; const r2 = JSON.parse(X.carteJoueur('Nick Suzuki', 'MTL', false)); W.exec = 1;
  t(r2.ok && r2.c.n === 'Nick Suzuki' && W.fetches === 1, '« Réessayer » après : carte servie sans réimport');
  t(st.ss.getSheets().filter(s => /^APP Cartes/.test(s.getName())).length === 2 && !st.props.script.CARTES_ERR, 'un onglet joueurs + un onglet équipes, aucune erreur enregistrée');
}
// 5) cartesListe : léger, complet, en cache
{
  const { X, st, W } = monde();
  const L = JSON.parse(X.cartesListe());
  const h = L.joueurs.find(x => x[0] === '8483457'), c = D.joueurs['8483457'];
  t(L.ok && L.joueurs.length === NJ && L.equipes.length === 32 && L.date === D.meta.date && L.ng && L.ng['1'] === D.meta.ng['1'], `cartesListe : ${L.joueurs.length} joueurs, ${L.equipes.length} équipes, données du ${L.date}`);
  t(h && h[1] === c.n && h[2] === c.eq && h[3] === c.pos && h[4] === c.d && h[5] === c.ov.n[0] && h[6] === c.ov.r[0], 'ligne de Lane Hutson = carte (nom, équipe, poste, groupe, note ' + h[5] + ', rang ' + h[6] + ')');
  const ok = Object.keys(D.joueurs).every(p => { const x = L.joueurs.find(y => y[0] === p), cc = D.joueurs[p]; return x && x[1] === cc.n && x[5] === cc.ov.n[0] && x[6] === cc.ov.r[0]; });
  t(ok, 'les ' + NJ + ' lignes = leurs cartes');
  const m = L.equipes.find(x => x[0] === 'MTL'), em = E.equipes.MTL;
  t(m && m[3] === em.ov[0] && m[4] === em.ov[1] && m[5] === em.cl && m[6] === em.pts && m[7] === em.mj, 'équipe MTL = carte (note ' + m[3].toFixed(1) + ', ' + m[4] + 'e, classement ' + m[5] + 'e)');
  const taille = X.cartesListe().length, r0 = st.stats.read; X.cartesListe();
  t(st.stats.read === r0 && taille < 100000, '2e appel servi par le cache (aucune lecture d’onglet) ; réponse de ' + taille + ' car. (les cartes complètes : ' + JS.length + ')');
  // onglet d'avant la colonne « liste » (4 colonnes) : on retombe sur les cartes
  const sh = st.ss.getSheetByName('APP Cartes'); sh._data.forEach(r => { r.length = 4; }); st.cache._map.clear();
  const L2 = JSON.parse(X.cartesListe()); const h2 = L2.joueurs.find(x => x[0] === '8483457');
  t(L2.joueurs.length === NJ && h2 && h2[5] === c.ov.n[0], 'onglet sans colonne « liste » (ancien import) : liste reconstruite depuis les cartes');
}
console.log(ko ? ko + ' ÉCHEC(S)' : 'RÉSULTAT : OK'); process.exit(ko ? 1 : 0);
