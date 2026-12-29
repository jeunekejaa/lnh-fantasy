/**
 * BASCULE — modèle officiel des patineurs (décision d'Ulysse, 29 déc. 2026) : Doctor Strange (+ xG V4) devient la projection de l'app ;
 * Professeur Xavier passe en MODE OMBRE (champ mx du snapshot, version « xavier » de la capture du lundi). Gardiens : inchangés.
 *
 * Interrupteur, sans redéployer : propriété du script MODEL_OFFICIEL = 'strange' (défaut, propriété absente) | 'xavier'.
 *   Menu 🏒 LNH Live › « 🤖 Modèle officiel (Strange / revenir à Xavier)… » ; effet à la prochaine mise à jour des données.
 *   'xavier' = l'app d'avant la bascule, à l'identique (aucun champ ajouté : ni mx, ni fb, ni mo).
 *
 * Unités : ds (Strange.gs) et model (Xavier) sont tous deux des FP par match JOUÉ pour le reste de la saison (cible du labo : r_fp),
 *   sans disponibilité (blessures, matchs manqués : gérées en aval par status / ret / avail, comme avant) → aucune conversion.
 *   « Mon info » (total de points visé) : le même écart que chez Xavier est ajouté à Strange.
 *   Les taux par stat (fiche, aréna, adversaire, volatilité) sont ceux de Xavier remis à l'échelle de Strange (même composition, total = Strange).
 * Repli : Strange absent pour un joueur (magasin J3 absent ou pas encore rattrapé, recrue sans base v7.1, aucun match cette saison, erreur)
 *   → valeur Xavier pour CE joueur, p.fb = 1 (indicateur discret dans l'app), compteur dans les avertissements. Jamais de zéro ni de valeur inventée.
 * Le magasin J3 est lu même si J3_ON est absent (un avertissement dit alors que Strange est figé : le déclencheur j3Tick ne tourne plus).
 */
const BASC = { PROP: 'MODEL_OFFICIEL', DEF: 'strange' };
let BASC_J3 = null;            // { S, R } du magasin J3 pour cette mise à jour (réutilisé par j3Annotate_ : un seul calcul)

function modelOfficiel_() {
  let v = null; try { v = PropertiesService.getScriptProperties().getProperty(BASC.PROP); } catch (e) { v = null; }
  v = String(v || BASC.DEF).trim().toLowerCase();
  return v === 'xavier' ? 'xavier' : 'strange';
}
// une fois par mise à jour, avant le calcul des joueurs : null si Xavier est officiel
function basculePrep_() {
  BASC_J3 = null;
  if (modelOfficiel_() !== 'strange') return null;
  const B = { ds: null, why: '', upd: null, n: 0, fb: 0, fbNames: [] };
  try {
    const S = typeof j3Load_ === 'function' ? j3Load_() : null;
    if (!S) B.why = 'magasin J3 absent (installation du mode ombre pas encore faite)';
    else { const R = j3Compute_(S); BASC_J3 = { S: S, R: R }; B.ds = R.ds; B.upd = S.updated; B.games = Object.keys(S.done || {}).length; }
  } catch (e) { B.why = 'erreur Strange : ' + String(e && e.message || e).slice(0, 200); B.ds = null; BASC_J3 = null; }
  try { B.j3on = typeof j3On_ === 'function' ? j3On_() : false; } catch (e) { B.j3on = false; }
  return B;
}
// patineur (après Xavier et « Mon info ») : remplace m.model par Strange, garde Xavier dans m.mx ; repli = Xavier + m.fb
// mx0 = Xavier avant « Mon info »
function basculeApply_(B, p, m, mx0) {
  if (!B || !m) return;
  const xav = m.model;
  m.mx = xav;
  const d = B.ds && p && p.id != null ? B.ds[String(p.id)] : null, v = d ? d.ds : NaN;
  if (!(typeof v === 'number' && isFinite(v))) { m.fb = 1; B.fb++; if (p && p.gp > 0 && B.fbNames.length < 8) B.fbNames.push(p.name); return; }
  const target = v + (xav - mx0);                                 // + écart de « Mon info » (0 sans info)
  if (m.rates && xav > 0) { const f = target / xav; Object.keys(m.rates).forEach(k => { if (typeof m.rates[k] === 'number') m.rates[k] *= f; }); }
  m.model = target; m.strange = v; B.n++;
}
function basculeWarn_(B, warn) {
  if (!B) return;
  if (B.fb) warn.push('Doctor Strange : ' + B.fb + ' patineur(s) en repli sur Xavier (' + (B.why || 'pas de projection Strange pour eux : recrue sans base, aucun match cette saison ou magasin J3 pas encore rattrapé') + ')' +
    (B.fbNames.length ? ', dont ' + B.fbNames.join(', ') : '') + ' ; ' + B.n + ' sur Strange');
  if (B.ds && !B.j3on) warn.push('Doctor Strange figé au ' + (B.upd || '?') + ' : mise à jour du magasin J3 arrêtée (propriété J3_ON absente)');
}
function basculeSnap_(B) {
  return B ? { nom: 'strange', n: B.n, fb: B.fb, upd: B.upd || null, games: B.games || 0, why: B.why || undefined } : undefined;
}

// ---- menu (sans redéployer)
function modeleOfficielMenu() {
  const ui = SpreadsheetApp.getUi(), cur = modelOfficiel_();
  const autre = cur === 'strange' ? 'xavier' : 'strange';
  const r = ui.alert('🤖 Modèle officiel des patineurs',
    'Modèle officiel actuel : ' + (cur === 'strange' ? 'Doctor Strange (Xavier en ombre)' : 'Professeur Xavier (Strange en ombre)') +
    '\n\n' + (cur === 'strange' ? 'Revenir à Xavier ?' : 'Passer à Doctor Strange ?') + ' (effet à la prochaine mise à jour des données ; aucun redéploiement)', ui.ButtonSet.YES_NO);
  if (r !== ui.Button.YES) return;
  ui.alert('🤖 Modèle officiel', modeleOfficiel(autre), ui.ButtonSet.OK);
}
function revenirAXavier() { return modeleOfficiel('xavier'); }
function passerAStrange() { return modeleOfficiel('strange'); }
function modeleOfficiel(v) {
  v = String(v || '').trim().toLowerCase();
  if (v !== 'xavier' && v !== 'strange') return 'valeur inconnue : « strange » ou « xavier »';
  const P = PropertiesService.getScriptProperties();
  P.setProperty(BASC.PROP, v);
  return 'MODEL_OFFICIEL = ' + v + ' : ' + (v === 'xavier' ? 'Professeur Xavier redevient la projection (Strange reste en ombre)' : 'Doctor Strange est la projection (Xavier en ombre)') + ' — à la prochaine mise à jour des données';
}
