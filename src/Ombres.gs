/**
 * Lignes hebdomadaires des MODES OMBRE dans JOURNAL_SCELLÉ (appelées par la capture du lundi, Capture.gs). Ajout seulement ; rien n'est lu par l'app.
 *  - « lineq » : compagnons de trio, RETIRÉS des projections le 3 janv. 2027 (App.gs, modelSkater_) mais toujours calculés :
 *      valeur = mlq (FP/match que donnerait la projection AVEC les compagnons de trio), valeur semaine = mlq × matchs de son équipe (lun.-dim.) ;
 *      note = model affiché (sans LINEQ) et lq. Attaquants avec lq ≠ 0 seulement (les autres : mlq = model).
 *  - « g-gsax » : gardiens, GSAx MoneyPuck avec γ = −1 (labo-cloud/gardiens/B/GARDIENS_B.md : wc = 3, Kg = 10, réglage de la saison test 2026) :
 *      base' = base + γ · Gs, Gs = (6 X₋₁ + 3 X₋₂ + X₋₃ + wc · X_cur) / (Kg + 6 n₋₁ + 3 n₋₂ + n₋₃ + wc · n_cur)   (X = GSAx de la saison, n = MJ avec donnée)
 *      FP/départ d'ombre = mélange de l'app (même k, mêmes FP de la saison) sur base'. Champ gsx du snapshot ; AUCUN affichage ne change.
 *  - « officiel » (bascule, Bascule.gs) : FP/match des patineurs que l'app utilise VRAIMENT (champ model du snapshot : Doctor Strange,
 *      ou Xavier pour un joueur en repli, ou Xavier partout si MODEL_OFFICIEL = 'xavier' ; la note le dit pour chaque ligne).
 *  - « xavier » : Professeur Xavier (mode ombre depuis la bascule : champ mx ; = model si Xavier est officiel).
 *  (La version « app » garde sa définition d'origine : FP/match de PJ Courant, base de m-1.0 et des références Python.)
 */
const GSX = { GAMMA: -1, WC: 3, KG: 10 };
// m : résultat de modelGoalie_ (base, k) ; mpc : MoneyPuck de la saison (gxg, gga, gp) ; past : PJ Courant._gsx ([Σ w·GSAx, Σ w·MJ])
function gsxShadow_(m, p, mpc, past) {
  if (!m || m.base == null || !(m.k > 0)) return null;
  const pa = past && past[p.id];
  let num = pa ? +pa[0] || 0 : 0, den = GSX.KG + (pa ? +pa[1] || 0 : 0);
  if (mpc && mpc.gp > 0 && mpc.gxg !== '' && mpc.gga !== '') { num += GSX.WC * (mpc.gxg - mpc.gga); den += GSX.WC * mpc.gp; }
  const Gs = den > 0 ? num / den : 0, n = p.gp || 0;
  return blend_(m.base + GSX.GAMMA * Gs, n ? p.fpg || 0 : 0, n, m.k);
}
function jnGsax_(ss, W, sch) {
  if (!sch) throw new Error('calendrier manquant');
  const X = jnSnapPlayers_(), n = jnWeekGames_(sch), r3 = v => Math.round(v * 1000) / 1000, rows = [];
  X.list.forEach(p => { if (p.grp !== 'G' || p.gsx == null || !n[p.nhl]) return;
    const sh = p.share != null ? p.share : CONFIG.GOALIE_START_SHARE;
    rows.push({ name: p.name, id: p.id, team: p.nhl, n: n[p.nhl], v: r3(p.gsx), vs: Math.round(p.gsx * sh * n[p.nhl] * 100) / 100, note: 'FP/départ affiché ' + p.model + ' ; part des départs ' + sh }); });
  if (!rows.length) throw new Error('aucun gardien avec gsx dans les données de l’app (PJ Courant pas encore recalculé avec _gsx ?)');
  rows.sort((a, b) => b.vs - a.vs || a.id - b.id);
  return { rows: rows, info: 'mode ombre GSAx (MoneyPuck, γ = ' + GSX.GAMMA + ', wc = ' + GSX.WC + ', Kg = ' + GSX.KG + ') : valeur = FP/départ d’ombre, valeur semaine = × part des départs × matchs du ' + W + ' au ' + sch.end +
    ' ; données de l’app du ' + (X.S.updated || '?') + ' ; ' + rows.length + ' gardiens ; aucun conseil ni projection affichés ne changent' };
}
function jnSnapPlayers_() {
  const S = ajSnap_(), seen = {}, out = [];
  (S.teams || []).forEach(t => (t.players || []).forEach(p => { if (p.id != null && !seen[p.id]) { seen[p.id] = 1; out.push(p); } }));
  (S.waivers || []).forEach(p => { if (p.id != null && !seen[p.id]) { seen[p.id] = 1; out.push(p); } });
  return { S: S, list: out };
}
function jnLineq_(ss, W, sch) {
  if (!sch) throw new Error('calendrier manquant');
  const X = jnSnapPlayers_(), n = jnWeekGames_(sch), r3 = v => Math.round(v * 1000) / 1000, rows = [];
  X.list.forEach(p => { if (p.mlq == null || !n[p.nhl]) return;
    rows.push({ name: p.name, id: p.id, team: p.nhl, n: n[p.nhl], v: r3(p.mlq), vs: Math.round(p.mlq * n[p.nhl] * 100) / 100, note: 'model affiché (sans LINEQ) ' + p.model + ' ; lq ' + p.lq }); });
  rows.sort((a, b) => b.vs - a.vs || a.id - b.id);
  if (!X.list.some(p => 'lq' in p)) throw new Error('données de l’app sans champ lq (code d’avant le 3 janv. ?)');
  return { rows: rows, info: 'mode ombre LINEQ (compagnons de trio, retiré des projections le 3 janv. 2027) : valeur = FP/match AVEC LINEQ (mlq), valeur semaine = × matchs du ' + W + ' au ' + sch.end +
    ' ; données de l’app du ' + (X.S.updated || '?') + ' ; ' + rows.length + ' attaquants avec lq ≠ 0 et un match cette semaine (les autres : identique à la projection affichée)' };
}

// bascule Strange / Xavier : « officiel » = model du snapshot (patineurs), « xavier » = mx (ou model si Xavier est officiel)
function jnModel_(ss, W, sch, which) {
  if (!sch) throw new Error('calendrier manquant');
  const X = jnSnapPlayers_(), n = jnWeekGames_(sch), r3 = v => Math.round(v * 1000) / 1000, rows = [], mo = X.S.mo;
  let fb = 0;
  X.list.forEach(p => { if (p.grp === 'G' || !n[p.nhl]) return;
    const v = which === 'xavier' ? (mo ? p.mx : p.model) : p.model;
    if (v == null || !isFinite(+v)) return;
    const src = !mo ? 'Xavier (MODEL_OFFICIEL = xavier)' : p.fb ? 'Xavier (repli : pas de Strange pour lui)' : 'Doctor Strange';
    if (which !== 'xavier' && mo && p.fb) fb++;
    rows.push({ name: p.name, id: p.id, team: p.nhl, n: n[p.nhl], v: r3(+v), vs: Math.round(v * n[p.nhl] * 100) / 100,
      note: which === 'xavier' ? 'model de l’app ' + p.model + ' (' + src + ')' : src + (mo && p.mx != null ? ' ; Xavier ' + p.mx : '') }); });
  if (!rows.length) throw new Error('aucun patineur avec un match cette semaine dans les données de l’app');
  rows.sort((a, b) => b.vs - a.vs || a.id - b.id);
  return { rows: rows, info: (which === 'xavier' ? 'Professeur Xavier (' + (mo ? 'mode ombre, champ mx' : 'modèle officiel') + ')' : 'projection officielle des patineurs = ce que l’app utilise (' + (mo ? 'Doctor Strange, ' + fb + ' en repli sur Xavier' : 'Xavier, MODEL_OFFICIEL = xavier') + ')') +
    ' : valeur = FP/match, valeur semaine = × matchs du ' + W + ' au ' + sch.end + ' ; données de l’app du ' + (X.S.updated || '?') + ' ; ' + rows.length + ' patineurs avec un match cette semaine ; disponibilité (blessures) non appliquée' };
}
