/**
 * J3 — magasin du mode ombre (xG V4, Doctor Strange, G6). Nouveaux champs seulement : p.ds, p.ds0 (patineurs), p.g6 (gardiens).
 * Xavier, W0P et « Que faire ? » ne lisent JAMAIS ces champs : model / perGame restent identiques (test Node : écart 0).
 *
 * Interrupteur : propriété du script J3_ON = '1' (absente = tout est éteint : j3Tick ne fait rien, j3Annotate_ n'ajoute rien).
 * Magasin : feuille cachée « J3 Store » (JSON en morceaux de 40 000 caractères, comme « APP Data »).
 *  - j3Backfill()   : (une fois) charge l'état du labo (journaux de la saison jusqu'au dernier match du labo, cumuls xG V4, état de saison du xG)
 *  - j3Tick()       : (déclencheur horaire) traite les matchs terminés pas encore vus : présences (repli HTML), xG V4, lignes de match ; < 4 min 30
 *  - j3Annotate_(snap) : (appelée par buildAppSnapshot_, une ligne) ajoute ds, ds0, g6 aux joueurs du snapshot
 *  - j3Install() / j3Uninstall() : crée / retire le déclencheur horaire
 * Retour en arrière : supprimer la propriété J3_ON (effet immédiat), puis retirer les fichiers J3/XgV4/Strange/G6 et la ligne d'appel.
 */
const J3 = { SHEET: 'J3 Store', PROP: 'J3_ON', BUDGET_MS: 270000, MAX_GAMES: 40, CHUNK: 40000, SEASON: 2026,
  WEB: 'https://api-web.nhle.com/v1', SHIFTS: 'https://api.nhle.com/stats/rest/en/shiftcharts?cayenneExp=gameId=' };

function j3On_() { try { return PropertiesService.getScriptProperties().getProperty(J3.PROP) === '1'; } catch (e) { return false; } }

// ---- magasin (feuille cachée)
function j3Sheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(J3.SHEET);
  if (!sh) { sh = ss.insertSheet(J3.SHEET); sh.hideSheet(); }
  return sh;
}
function j3Load_() {
  const sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(J3.SHEET);
  if (!sh || sh.getLastRow() < 1) return null;
  const v = sh.getRange(1, 1, sh.getLastRow(), 1).getValues().map(r => r[0]).join('');
  return v ? JSON.parse(v) : null;
}
function j3Save_(S) {
  const json = JSON.stringify(S), sh = j3Sheet_(), rows = [];
  for (let i = 0; i < json.length; i += J3.CHUNK) rows.push([json.slice(i, i + J3.CHUNK)]);
  sh.clearContents();
  sh.getRange(1, 1, rows.length, 1).setValues(rows);
}

// ---- état initial = labo (StrangeTables.gs, G6Tables.gs, XgV4Tables.gs). Écrase le magasin : à lancer UNE fois (ou pour tout reprendre).
function j3UnpackLogs_(L, base) {
  const out = {};
  Object.keys(L).forEach(p => {
    const s = L[p].s; let j = 0;
    out[p] = L[p].r.map((x, i) => { while (j + 1 < s.length && s[j + 1][0] <= i) j++; return [x[0] + base, s[j][1], s[j][2]].concat(x.slice(1)); });
  });
  return out;
}
function j3Backfill() {
  const B = STRANGE_BACKFILL, GB = G6_BACKFILL, logs = j3UnpackLogs_(B.logs, B.base_gid);
  const dates = {}; Object.keys(B.dates).forEach(g => { dates[+g + B.base_gid] = B.dates[g]; });
  const gk = GB.gardiens.map(r => [r[0] + GB.base_gid, dates[r[0] + GB.base_gid]].concat(r.slice(1)));
  const tm = GB.equipes.map(r => [r[0] + GB.base_gid, dates[r[0] + GB.base_gid]].concat(r.slice(1)));
  if (XGV4_STATE.cut !== B.cut || GB.cut !== B.cut) throw new Error('J3 : tables de reprise incohérentes (xG ' + XGV4_STATE.cut + ', Strange ' + B.cut + ', G6 ' + GB.cut + ')');
  const S = { v: 1, season: J3.SEASON, labCut: B.cut, modelCut: XGV4_MODEL.cut, done: {}, logs: logs, dates: dates, xg: B.xg,
              xst: XGV4_STATE.st, hands: {}, gk: gk, tm: tm, errs: [], updated: new Date().toISOString() };
  Object.keys(dates).forEach(g => { S.done[g] = 'labo'; });
  j3Save_(S);
  return `J3 : état du labo chargé (${Object.keys(logs).length} patineurs, ${Object.keys(dates).length} matchs jusqu'au ${B.cut})`;
}

// ---- un match terminé -> lignes patineurs, gardiens, équipes (boxscore + play-by-play)
function j3Lines_(box, pbp) {
  const gid = box.id, sk = [], gk = [], tm = [], date = box.gameDate;
  const sides = ['awayTeam', 'homeTeam'], sc = { awayTeam: box.awayTeam.score, homeTeam: box.homeTeam.score }, sog = { awayTeam: box.awayTeam.sog, homeTeam: box.homeTeam.sog };
  const toiS = s => { const a = String(s || '0:00').split(':'); return (+a[0]) * 60 + (+a[1] || 0); };
  const line = {};
  sides.forEach(side => {
    const ab = box[side].abbrev, st = (box.playerByGameStats || {})[side] || {}, opp = side === 'awayTeam' ? 'homeTeam' : 'awayTeam';
    ['forwards', 'defense'].forEach(grp => (st[grp] || []).forEach(p => {
      const t = toiS(p.toi); if (!t) return;
      line[p.playerId] = [gid, ab, p.position === 'D' ? 'D' : 'F', t, p.goals || 0, p.assists || 0, 0, 0, p.sog || 0, p.hits || 0, p.blockedShots || 0];
    }));
    const G = (st.goalies || []).filter(p => toiS(p.toi) > 0);
    G.forEach(p => gk.push([gid, date, p.playerId, ab, p.starter ? 1 : 0, p.shotsAgainst || 0, p.saves || 0,
      p.decision === 'W' && !p.goalsAgainst && G.length === 1 ? 1 : 0, p.decision === 'O' ? 1 : 0]));
    tm.push([gid, date, ab, sog[opp] || 0, sc[side] > sc[opp] ? 1 : 0]);
  });
  // points en AN / DN : même règle que parseGame_ (LNH_Live.gs)
  const awayId = box.awayTeam.id;
  (pbp.plays || []).forEach(pl => {
    if (pl.typeDescKey !== 'goal' || (pl.periodDescriptor && pl.periodDescriptor.periodType === 'SO')) return;
    const c = String(pl.situationCode || ''); if (c.length !== 4) return;
    const ag = +c[0], as = +c[1], hs = +c[2], hg = +c[3]; if (as < 3 || hs < 3) return;
    const d = pl.details || {}, own = d.eventOwnerTeamId, aE = as - (ag === 0 ? 1 : 0), hE = hs - (hg === 0 ? 1 : 0);
    const mine = own === awayId ? aE : hE, opp = own === awayId ? hE : aE, k = mine > opp ? 6 : mine < opp ? 7 : 0;
    if (k) [d.scoringPlayerId, d.assist1PlayerId, d.assist2PlayerId].forEach(id => { if (id && line[id]) line[id][k]++; });
  });
  Object.keys(line).forEach(id => sk.push([+id].concat(line[id])));
  return { gid: gid, date: date, sk: sk, gk: gk, tm: tm };
}

// ---- application d'un match au magasin (fonction pure : testée dans Node)
function j3ApplyGame_(S, raw, box) {
  const gid = raw.pbp.id;
  if (S.done[gid]) return { gid: gid, skip: 'déjà traité' };
  if (gid <= S.modelCut) throw new Error('match ' + gid + ' <= cut du modèle : jamais noté');
  const hands = Object.assign({}, XGV4_HANDS, S.hands || {});
  const X = xgv4Game_(raw, S.xst, hands), L = j3Lines_(box, raw.pbp);
  S.xst = X.st;
  L.sk.forEach(r => {
    const pid = String(r[0]); (S.logs[pid] = S.logs[pid] || []).push(r.slice(1));
    const x = X.players[pid];
    if (x) { const a = S.xg[pid] || (S.xg[pid] = [0, 0, 0, 0]); a[0] += x.ixg; a[1] += x.ongf || 0; a[2] += x.onxgf || 0; a[3] += 1; }
  });
  L.gk.forEach(r => S.gk.push(r)); L.tm.forEach(r => S.tm.push(r));
  S.dates[gid] = L.date; S.done[gid] = X.noPres ? 'sans présences' : (raw.source_presences || 'api');
  return { gid: gid, shots: X.shots.length, noPres: X.noPres, nShifts: X.nShifts };
}

// ---- déclencheur : matchs terminés de la saison pas encore traités
function j3Tick() {
  if (!j3On_()) return 'J3 éteint (propriété J3_ON absente)';
  const lock = LockService.getScriptLock(); if (!lock.tryLock(1000)) return 'J3 : déjà en cours';
  const t0 = Date.now(), msg = [];
  try {
    const S = j3Load_(); if (!S) return 'J3 : magasin vide, lancer j3Backfill()';
    const todo = j3PendingGames_(S).slice(0, J3.MAX_GAMES);
    for (const gid of todo) {
      if (Date.now() - t0 > J3.BUDGET_MS) { msg.push('budget de temps atteint, reprise au prochain passage'); break; }
      try {
        const r = fetchJsonAll_([`${J3.WEB}/gamecenter/${gid}/play-by-play`, `${J3.WEB}/gamecenter/${gid}/boxscore`, J3.SHIFTS + gid]);
        const raw = { pbp: r[0], shifts: (r[2] && r[2].data) || [] };
        if (raw.shifts.length < 400) {                                  // API des présences vide : rapports HTML officiels
          const h = xgv4HtmlShifts_(gid, raw.pbp, u => { const x = UrlFetchApp.fetch(u, { muteHttpExceptions: true }); return x.getResponseCode() === 200 ? x.getContentText() : null; });
          if (h && h.length >= 400) { raw.shifts = h; raw.source_presences = 'HTML'; }
        }
        if (raw.shifts.length < 400 && Date.now() - new Date(raw.pbp.gameDate + 'T12:00:00Z').getTime() < 3 * 86400000) { msg.push(gid + ' : présences pas encore publiées, reporté'); continue; }
        j3HandsFor_(S, raw);
        const o = j3ApplyGame_(S, raw, r[1]); msg.push(gid + ' : ' + (o.skip || o.shots + ' tirs' + (o.noPres ? ' (sans présences)' : '')));
      } catch (e) { S.errs.push([gid, String(e.message || e).slice(0, 200), new Date().toISOString()]); S.errs = S.errs.slice(-50); msg.push(gid + ' : ERREUR ' + e.message); }
    }
    S.updated = new Date().toISOString(); j3Save_(S);
  } finally { lock.releaseLock(); }
  const out = `J3 (${((Date.now() - t0) / 1000).toFixed(0)} s) : ` + (msg.join(' ; ') || 'rien à faire');
  console.log(out); return out;
}
function j3PendingGames_(S) {
  const today = ymd_(new Date()), out = [];
  let d = ymd_(new Date(Date.now() - 6 * 86400000)), guard = 0;
  // matchs manqués plus anciens : on repart du dernier jour traité
  const last = Object.keys(S.dates).map(g => S.dates[g]).sort().pop(); if (last && last < d) d = last;
  while (d && d <= today && guard++ < 30) {
    const j = fetchJsonAll_([`${J3.WEB}/schedule/${d}`])[0];
    (j.gameWeek || []).forEach(day => (day.games || []).forEach(g => {
      if (g.gameType === 2 && Math.floor(g.id / 1000000) === J3.SEASON && (g.gameState === 'OFF' || g.gameState === 'FINAL') && !S.done[g.id] && g.id > S.modelCut) out.push(g.id);
    }));
    d = j.nextStartDate;
  }
  return out.filter((g, i) => out.indexOf(g) === i).sort((a, b) => a - b);
}
// main des tireurs inconnus (nouveaux joueurs) : fiche LNH, gardée dans le magasin
function j3HandsFor_(S, raw) {
  const need = {};
  (raw.pbp.plays || []).forEach(e => { const q = e.details || {}, id = q.scoringPlayerId || q.shootingPlayerId; if (id && !XGV4_HANDS[id] && !(S.hands || {})[id]) need[id] = 1; });
  const ids = Object.keys(need).slice(0, 10); if (!ids.length) return;
  S.hands = S.hands || {};
  try { fetchJsonAll_(ids.map(id => `${J3.WEB}/player/${id}/landing`)).forEach((p, i) => { if (p && (p.shootsCatches === 'L' || p.shootsCatches === 'R')) S.hands[ids[i]] = p.shootsCatches; }); } catch (e) { /* main inconnue = manquante (comme le labo) */ }
}

// ---- calculs du soir (lecture seule du magasin) et annotation du snapshot
function j3Compute_(S) {
  const ds = strangeAll_(S.logs, S.dates, S.xg, STRANGE_TABLES.t, STRANGE_P);
  const g6 = g6All_(S.gk, S.tm, G6_TABLES);
  return { ds: ds, g6: g6 };
}
function j3Annotate_(snap) {
  if (!j3On_()) return;
  const t0 = Date.now(), S = j3Load_(); if (!S) return;
  const R = j3Compute_(S), r3 = v => Math.round(v * 1000) / 1000;
  const put = p => {
    if (!p || p.id == null) return;
    if (p.grp === 'G') { const g = R.g6[String(p.id)]; if (g) p.g6 = r3(g.g6); return; }
    const d = R.ds[String(p.id)]; if (d) { p.ds = r3(d.ds); p.ds0 = r3(d.ds0); }
  };
  (snap.teams || []).forEach(t => (t.players || []).forEach(put));
  (snap.waivers || []).forEach(put);
  snap.j3 = { v: 1, updated: S.updated, labCut: S.labCut, games: Object.keys(S.done).length, errs: (S.errs || []).length, ms: Date.now() - t0 };
}

// ---- déclencheur horaire (installé à la main le 3 janvier)
function j3Install() {
  j3Uninstall();
  ScriptApp.newTrigger('j3Tick').timeBased().everyHours(1).create();
  return 'J3 : déclencheur horaire installé (j3Tick)';
}
function j3Uninstall() {
  ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'j3Tick').forEach(t => ScriptApp.deleteTrigger(t));
  return 'J3 : déclencheur retiré';
}
function j3Status() {
  const S = j3Load_();
  return JSON.stringify({ on: j3On_(), store: !!S, games: S ? Object.keys(S.done).length : 0, updated: S && S.updated, errs: S && S.errs.slice(-5) });
}
// Contrôle à la main (éditeur Apps Script) : 15 meilleurs ds et g6 du magasin, sans rien écrire
function j3Preview() {
  const S = j3Load_(); if (!S) return 'J3 : magasin vide';
  const R = j3Compute_(S), top = Object.keys(R.ds).filter(p => R.ds[p].n >= 5).sort((a, b) => R.ds[b].ds - R.ds[a].ds).slice(0, 15);
  const gt = Object.keys(R.g6).filter(g => R.g6[g].k >= 5).sort((a, b) => R.g6[b].g6 - R.g6[a].g6).slice(0, 8);
  const out = ['ds (FP/match) : ' + top.map(p => p + ' ' + R.ds[p].ds.toFixed(2) + ' (formule ' + R.ds[p].ds0.toFixed(2) + ', ' + R.ds[p].n + ' MJ)').join(' ; '),
               'g6 (FP/départ) : ' + gt.map(g => g + ' ' + R.g6[g].g6.toFixed(2) + ' (' + R.g6[g].k + ' départs)').join(' ; ')];
  console.log(out.join('\n')); return out.join('\n');
}
