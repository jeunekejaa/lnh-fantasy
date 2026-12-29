/**
 * MODE OMBRE de la règle des ajouts « ajouts-1.5 » (installé le 3 janv. 2027). AUCUN conseil affiché ne change : rien ici n'est lu par l'app.
 * Chaque lundi, avec la capture du journal (Capture.gs, JN.VERSIONS), note dans JOURNAL_SCELLÉ (ajout seulement) les ajouts que ferait la règle
 *   valeur = (proj − 1,5) × matchs d'ici dimanche        (revalidation/sim_ajouts.py, rule_moves, c = 1,5)
 * Règles reprises de la simulation :
 *  - patineurs seulement (F contre F, D contre D : le nombre de gardiens ne change pas, max 3 respecté) ;
 *  - mes 3 patineurs les plus faibles du poste (par projection × actif) ; retrait = celui de plus petite valeur ;
 *    ajout = joueur libre actif du poste de plus grande valeur ; accepté si gain > 0,15 × max(1, matchs de l'ajout) ; meilleur gain des 2 postes ;
 *  - répété tant qu'il reste des acquisitions : jours de la semaine (lun.-dim.) avec ≥ 1 match LNH, moins celles déjà faites cette semaine (ESPN) ;
 *  - un ajout compte le LENDEMAIN : fait le lundi matin, il compte du mardi au dimanche (matchs comptés de W+1 à W+6) ;
 *  - proj = FP/match de l'app (champ model du snapshot, celui qu'affiche l'app) ; actif = statut ni OUT, ni IR, ni suspendu (sinon valeur 0).
 * La ★ de « Que faire ? » du jour est notée à côté (version « que-faire ») par la page elle-même, à la 1re ouverture de l'app le lundi
 *   (journalQfNote, appelée par un crochet de Interface.html qui LIT seulement le calcul de « Que faire ? » ; il n'y change rien).
 */
const AJ = { VERSION: 'ajouts-1.5', C: 1.5, MIN_GAIN: 0.15, QF: 'que-faire', OUT: { OUT: 1, INJURY_RESERVE: 1, IR: 1, SUSPENSION: 1 } };

function ajSnap_() {
  const js = typeof getAppData === 'function' ? getAppData() : '';
  if (!js) throw new Error('données de l’app (APP Data) absentes');
  return JSON.parse(js);
}
// Règle pure (testée dans Node contre une copie Python de rule_moves) :
// mine/free : [{ name, id, grp: 'F'|'D'|'G', nhl, proj, active }] ; games : { équipe: matchs comptés } ; left : acquisitions restantes
function ajRule_(mine, free, games, left, c) {
  c = c == null ? AJ.C : c;
  const R = mine.slice(), F = free.slice(), moves = [];
  const val0 = p => (p.active ? p.proj : 0);
  const gm = p => games[p.nhl] || 0, val = p => (val0(p) - c) * gm(p);
  for (let k = 0; k < left; k++) {
    let best = null;
    ['F', 'D'].forEach(pos => {
      const m3 = R.filter(p => p.grp === pos).map((p, i) => [p, i]).sort((a, b) => val0(a[0]) - val0(b[0]) || a[1] - b[1]).slice(0, 3).map(x => x[0]);
      if (!m3.length) return;
      let w = m3[0]; m3.forEach(p => { if (val(p) < val(w)) w = p; });
      const cand = F.filter(p => p.grp === pos && p.active);
      if (!cand.length) return;
      let p = cand[0]; cand.forEach(q => { if (val(q) > val(p)) p = q; });
      const gain = val(p) - val(w);
      if (gain > AJ.MIN_GAIN * Math.max(1, gm(p)) && (!best || gain > best.gain)) best = { gain: gain, p: p, w: w };
    });
    if (!best) break;
    R.splice(R.indexOf(best.w), 1); R.push(best.p); F.splice(F.indexOf(best.p), 1); F.push(best.w);
    moves.push({ add: best.p, drop: best.w, gain: best.gain, vAdd: val(best.p), vDrop: val(best.w), gAdd: gm(best.p), gDrop: gm(best.w) });
  }
  return moves;
}
// Étape de la capture du lundi W : lignes { name, id, team, n, v, vs, choice, note } + info
function jnAjouts_(ss, W, sch) {
  if (!sch) throw new Error('calendrier manquant');
  const S = ajSnap_(), me = (S.teams || []).find(t => t.team === S.me);
  if (!me) throw new Error('mon équipe (' + S.me + ') absente des données de l’app');
  const from = addDays_(W, 1), games = {}, gameDays = {};
  sch.wk.forEach(g => { gameDays[g.d] = 1; if (g.d >= from) { games[g.home] = (games[g.home] || 0) + 1; games[g.away] = (games[g.away] || 0) + 1; } });
  const lim = Object.keys(gameDays).length;
  let used = 0;   // acquisitions déjà faites cette semaine : ESPN, seulement si le snapshot est de cette semaine
  if (S.espn && S.espn.acqUsed != null && S.weekEnd === sch.end && String(S.updated || '').slice(0, 10) >= W) used = +S.espn.acqUsed || 0;
  const left = Math.max(0, lim - used);
  const pl = (p, ir) => ({ name: p.name, id: p.id, grp: p.grp, nhl: p.nhl, proj: +p.model || 0, active: !AJ.OUT[p.status] && !(p.model == null), ir: ir, status: p.status || '' });
  const mine = me.players.map(p => pl(p, p.ir === 1)), free = (S.waivers || []).filter(p => p.grp !== 'G').map(p => pl(p));
  const mv = ajRule_(mine, free, games, left, AJ.C), r2 = v => Math.round(v * 100) / 100;
  const rows = mv.map(m => ({ name: m.add.name, id: m.add.id, team: m.add.nhl, n: m.gAdd, v: r2(m.add.proj), vs: r2(m.vAdd),
    choice: 'ajouter ' + m.add.name + ' / retirer ' + m.drop.name,
    note: 'retrait : ' + m.drop.name + ' (id ' + m.drop.id + ', ' + m.drop.nhl + ', proj ' + r2(m.drop.proj) + (m.drop.active ? '' : ', inactif : ' + (m.drop.status || 'sans projection')) + (m.drop.ir ? ', case IR' : '') +
      ', ' + m.gDrop + ' matchs, valeur ' + r2(m.vDrop) + ') ; gain ' + r2(m.gain) + ' (seuil ' + r2(AJ.MIN_GAIN * Math.max(1, m.gAdd)) + ')' }));
  return { rows: rows, info: 'règle (proj − ' + AJ.C + ') × matchs du ' + from + ' au ' + sch.end + ' (ajout du lundi = compte le lendemain) ; acquisitions ' + left + ' (' + lim + ' jours avec match − ' + used + ' déjà faites) ; ' +
    'données de l’app du ' + (S.updated || '?') + ' ; ' + mine.length + ' joueurs chez moi, ' + free.length + ' patineurs libres (les 900 meilleurs de l’app) ; ' + (rows.length ? rows.length + ' ajout(s)' : 'aucun ajout') +
    ' ; mode ombre : aucun conseil affiché ne change ; la ★ de « Que faire ? » du jour : version ' + AJ.QF };
}

// Appelée par la page (crochet de Interface.html) quand « Que faire ? » a été calculé : note la ★ du LUNDI (1re fois de la semaine), ajout seulement.
// json : { upd, h, star, left, week, season, steps: [{ add, addId, drop, dropId, from }] }. Les autres jours : rien (réponse « pas lundi »).
function journalQfNote(json) {
  try {
    const now = new Date(), W = jnYmd_(now);
    if (jnDow_(W) !== 1) return 'pas lundi';
    const DP = PropertiesService.getDocumentProperties();
    if (DP.getProperty('QF_NOTED') === W) return 'déjà notée';
    const q = JSON.parse(json || '{}');
    const lock = LockService.getUserLock(); if (!lock.tryLock(20000)) return 'occupé';
    try {
      const ss = SpreadsheetApp.getActiveSpreadsheet();
      if (jnDone_(ss, W)[AJ.QF]) { DP.setProperty('QF_NOTED', W); return 'déjà notée'; }
      const ts = Utilities.formatDate(now, JN.TZ, 'yyyy-MM-dd HH:mm'), rows = [];
      const steps = Array.isArray(q.steps) ? q.steps.slice(0, 7) : [];
      steps.forEach((s, i) => rows.push([W + '-H-' + AJ.QF + '-' + ('000' + (i + 1)).slice(-4), ts, 'hebdo', W, AJ.QF, String(s.add || ''), s.addId || '', String(s.addTeam || ''), '', '', '',
        'ajouter ' + s.add + ' / retirer ' + s.drop, 'retrait : ' + s.drop + (s.dropId ? ' (id ' + s.dropId + ')' : '') + ' ; le ' + (s.from || '?') + ' ; voir ' + W + '-H-' + AJ.QF + '-info']));
      rows.push([W + '-H-' + AJ.QF + '-info', ts, 'hebdo', W, AJ.QF, '', '', '', '', '', '', q.star || '',
        '★ de « Que faire ? » vue dans l’app (objectif ' + (q.h || '?') + ', données du ' + (q.upd || '?') + ') : plan ' + (q.star || '?') + ', ' + steps.length + ' transaction(s), ' +
        'cette semaine ' + (q.week != null ? Math.round(q.week * 100) / 100 : '?') + ' FP, saison ' + (q.season != null ? Math.round(q.season) : '?') + ' FP, acquisitions restantes ' + (q.left == null ? '?' : q.left) + ' ; comparer à ' + AJ.VERSION]);
      jnAppend_(ss, rows);
      DP.setProperty('QF_NOTED', W);
      return 'notée (' + steps.length + ' transactions)';
    } finally { lock.releaseLock(); }
  } catch (e) { return 'erreur : ' + e.message; }
}
