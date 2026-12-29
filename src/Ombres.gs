/**
 * Lignes hebdomadaires des MODES OMBRE dans JOURNAL_SCELLÉ (appelées par la capture du lundi, Capture.gs). Ajout seulement ; rien n'est lu par l'app.
 *  - « lineq » : compagnons de trio, RETIRÉS des projections le 3 janv. 2027 (App.gs, modelSkater_) mais toujours calculés :
 *      valeur = mlq (FP/match que donnerait la projection AVEC les compagnons de trio), valeur semaine = mlq × matchs de son équipe (lun.-dim.) ;
 *      note = model affiché (sans LINEQ) et lq. Attaquants avec lq ≠ 0 seulement (les autres : mlq = model).
 */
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
