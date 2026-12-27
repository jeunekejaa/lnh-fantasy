/**
 * G6 (gardiens) — portage Apps Script, MODE OMBRE (J3). Recette : labo-cloud/chaine/g6.py (decomp6), réglages 2026 (execution/sorties/g6_reglages.json).
 * g6 = FP attendus par DÉPART :
 *   bsv = (b_s·b_sv + Kb·lg_sv)/(b_s + Kb)          b_s, b_sv : tirs et % d'arrêts (3 saisons passées 1 ; 0,5 ; 0,25 + ses départs de cette saison)
 *   sa  = (Ks·(b·tsa_ly + (1−b)·lg_sa) + c_tsa)/(Ks + kk)   équipe : tirs accordés, an passé et cette saison (kk matchs)
 *   wp  = clip((Kw·(a·tw_ly + (1−a)·lg_w) + c_tw)/(Kw + kk), 0,15, 0,85)
 *   so  = clip((c_SO + 0,12)/(k + 2), 0, 0,2) ; otl = (c_OTL + 0,5)/(k + 5)      k = ses départs
 *   FP  = 3·wp + 0,2·sa·bsv − sa·(1 − bsv) + 3·so + otl
 * Projection courante : ses cumuls de départs + cumuls ACTUELS de son équipe (équipe de son dernier départ). Moyennes de ligue : saison passée.
 * ⚠️ L'avantage de G6 sur K20 n'est que −2,8 % dans la chaîne reconstruite (−7 % annoncé, non confirmé : VALIDATION.md, B) : à rejuger à l'audit.
 */
// glog : [[gameId, date, gid, team, départ 0/1, tirs, arrêts, blanchissage, défaite en prol.], …] ; tlog : [[gameId, date, team, tirs contre, victoire], …]
function g6All_(glog, tlog, T) {
  const p = T.reglages, lg = T.ligue, out = {}, G = {}, TT = {};
  tlog.forEach(r => { const t = TT[r[2]] || (TT[r[2]] = { kk: 0, sa: 0, w: 0 }); t.kk++; t.sa += r[3]; t.w += r[4]; });
  glog.slice().sort((x, y) => (x[1] < y[1] ? -1 : x[1] > y[1] ? 1 : x[0] - y[0])).forEach(r => {
    if (r[4] !== 1) return;
    const g = G[r[2]] || (G[r[2]] = { k: 0, so: 0, otl: 0, sa: 0, sv: 0, team: null });
    g.k++; g.sa += r[5]; g.sv += r[6]; g.so += r[7]; g.otl += r[8]; g.team = r[3];
  });
  Object.keys(G).forEach(gid => {
    const g = G[gid], t = TT[g.team] || { kk: 0, sa: 0, w: 0 }, h = T.historique[gid] || [0, 0], ly = T.equipes_an_passe[g.team];
    const b_s = h[0] + g.sa, b_sv = b_s ? (h[1] + g.sv) / b_s : NaN;
    const tsa_ly = ly ? ly[0] : lg.lg_sa, tw_ly = ly ? ly[1] : lg.lg_w;
    const bsv = (b_s * (b_sv === b_sv ? b_sv : 0) + p.Kb * lg.lg_sv) / (b_s + p.Kb);
    const sa = (p.Ks * (p.b * tsa_ly + (1 - p.b) * lg.lg_sa) + t.sa) / (p.Ks + t.kk);
    const wp = Math.max(0.15, Math.min(0.85, (p.Kw * (p.a * tw_ly + (1 - p.a) * lg.lg_w) + t.w) / (p.Kw + t.kk)));
    const so = Math.max(0, Math.min(0.2, (g.so + 0.12) / (g.k + 2))), otl = (g.otl + 0.5) / (g.k + 5);
    out[gid] = { g6: 3 * wp + 0.2 * sa * bsv - sa * (1 - bsv) + 3 * so + otl, k: g.k, team: g.team, wp: wp, sa: sa, bsv: bsv };
  });
  return out;
}
