// Monde synthétique DÉTERMINISTE (réponses « enregistrées ») : 32 équipes LNH, ~700 joueurs, saison depuis le 7 oct.,
// ligue ESPN de 12 équipes, feuilles d'équipe du classeur. Même graine → mêmes réponses, octet pour octet.
'use strict';
const TEAMS = ['ANA','BOS','BUF','CGY','CAR','CHI','COL','CBJ','DAL','DET','EDM','FLA','LAK','MIN','MTL','NSH','NJD','NYI','NYR','OTT','PHI','PIT','SJS','SEA','STL','TBL','TOR','UTA','VAN','VGK','WSH','WPG'];
const FULL = { ANA: 'Anaheim Ducks', BOS: 'Boston Bruins', BUF: 'Buffalo Sabres', CGY: 'Calgary Flames', CAR: 'Carolina Hurricanes', CHI: 'Chicago Blackhawks', COL: 'Colorado Avalanche', CBJ: 'Columbus Blue Jackets', DAL: 'Dallas Stars', DET: 'Detroit Red Wings', EDM: 'Edmonton Oilers', FLA: 'Florida Panthers', LAK: 'Los Angeles Kings', MIN: 'Minnesota Wild', MTL: 'Montréal Canadiens', NSH: 'Nashville Predators', NJD: 'New Jersey Devils', NYI: 'New York Islanders', NYR: 'New York Rangers', OTT: 'Ottawa Senators', PHI: 'Philadelphia Flyers', PIT: 'Pittsburgh Penguins', SJS: 'San Jose Sharks', SEA: 'Seattle Kraken', STL: 'St. Louis Blues', TBL: 'Tampa Bay Lightning', TOR: 'Toronto Maple Leafs', UTA: 'Utah Mammoth', VAN: 'Vancouver Canucks', VGK: 'Vegas Golden Knights', WSH: 'Washington Capitals', WPG: 'Winnipeg Jets' };
const FANT = ['dans mon inoxtag kaizen era', 'Les Glorieux du Plateau', 'Rimouski Oceanic Fan Club', 'Team Bergevin Regrets', 'Puck Daddies', 'Les Tabarnaks', 'Hab Lagoon', 'Sauce Bleue', 'Les Draveurs', 'Ice Ice Baby', 'Bad Bounces', 'Goalie Goalie'];
const h32 = (...a) => { let h = 2166136261; for (const ch of a.join('|')) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619) >>> 0; } return h; };
const rnd = (...a) => h32(...a) / 4294967296;
const SY = ['ba', 'ko', 'mi', 'ra', 'te', 'lu', 'no', 'si', 'da', 've', 'jo', 'pa', 'ri', 'go', 'fe', 'zu'];
const word = (n, k) => { let s = ''; for (let i = 0; i < k; i++) { s += SY[n % 16]; n = Math.floor(n / 16); } return s[0].toUpperCase() + s.slice(1); };

// joueurs
const PLAYERS = [];
TEAMS.forEach((t, ti) => { for (let j = 0; j < 22; j++) { const n = ti * 22 + j, id = 8480000 + n;
  const pos = j < 13 ? ['C', 'L', 'R'][j % 3] : j < 20 ? 'D' : 'G';
  PLAYERS.push({ id, first: word(n * 7 + 3, 2), last: word(n, 3), team: t, tid: ti + 1, pos, skill: 0.3 + rnd('sk', id) * 1.4 }); } });
const byTeam = {}; PLAYERS.forEach(p => { (byTeam[p.team] = byTeam[p.team] || []).push(p); });
const fullName = p => p.first + ' ' + p.last;

// calendrier : 8 matchs par jour, du 2026-10-07 au 2027-04-15
const addD = (s, k) => new Date(Date.parse(s + 'T12:00:00Z') + k * 86400000).toISOString().slice(0, 10);
const GAMES = [];
for (let d = 0, day = '2026-10-07'; day <= '2027-04-15'; d++, day = addD('2026-10-07', d)) {
  const perm = TEAMS.map((t, i) => [rnd('perm', day, i), i]).sort((a, b) => a[0] - b[0]).map(x => x[1]);
  for (let k = 0; k < 8; k++) GAMES.push({ id: 2026020000 + GAMES.length + 1, date: day, away: perm[2 * k] + 1, home: perm[2 * k + 1] + 1 });
}
function gameState(g, today, nowHour) { return g.date < today ? 'OFF' : g.date > today ? 'FUT' : (nowHour >= 19 ? (g.id % 3 === 0 ? 'LIVE' : 'FUT') : 'FUT'); }

function boxscore(g) {
  const side = tid => { const t = TEAMS[tid - 1], L = byTeam[t];
    const mk = p => ({ playerId: p.id, position: p.pos, toi: '15:00', goals: rnd('g', g.id, p.id) < 0.12 * p.skill ? 1 : 0, assists: rnd('a', g.id, p.id) < 0.18 * p.skill ? 1 : 0,
      sog: Math.floor(rnd('s', g.id, p.id) * 5 * p.skill), hits: Math.floor(rnd('h', g.id, p.id) * 4), blockedShots: Math.floor(rnd('b', g.id, p.id) * 3) });
    const gk = L.filter(p => p.pos === 'G'), starter = gk[g.id % 2];
    return { abbrev: t, id: tid, forwards: L.filter(p => /[CLR]/.test(p.pos)).map(mk), defense: L.filter(p => p.pos === 'D').map(mk),
      goalies: [{ playerId: starter.id, toi: '60:00', goalsAgainst: Math.floor(rnd('ga', g.id, tid) * 5), saves: 20 + Math.floor(rnd('sv', g.id, tid) * 15), decision: '' }] }; };
  const A = side(g.away), H = side(g.home);
  if (rnd('w', g.id) < 0.5) { A.goalies[0].decision = 'W'; H.goalies[0].decision = rnd('ot', g.id) < 0.2 ? 'O' : 'L'; } else { H.goalies[0].decision = 'W'; A.goalies[0].decision = 'L'; }
  return { id: g.id, awayTeam: { id: g.away, abbrev: A.abbrev, score: 2 }, homeTeam: { id: g.home, abbrev: H.abbrev, score: 3 },
    playerByGameStats: { awayTeam: { forwards: A.forwards, defense: A.defense, goalies: A.goalies }, homeTeam: { forwards: H.forwards, defense: H.defense, goalies: H.goalies } } };
}
function pbp(g) {
  const ps = byTeam[TEAMS[g.away - 1]].concat(byTeam[TEAMS[g.home - 1]]);
  const sc = byTeam[TEAMS[g.away - 1]][g.id % 13];
  return { id: g.id, awayTeam: { id: g.away }, homeTeam: { id: g.home },
    rosterSpots: ps.map(p => ({ playerId: p.id, teamId: p.tid, firstName: { default: p.first }, lastName: { default: p.last }, positionCode: p.pos })),
    plays: [{ typeDescKey: 'goal', situationCode: '1451', periodDescriptor: { number: 1, periodType: 'REG' }, details: { eventOwnerTeamId: g.away, scoringPlayerId: sc.id } }] };
}
function seasonTotals(today) {
  const tot = {};
  GAMES.filter(g => g.date < today).forEach(g => { const b = boxscore(g);
    ['awayTeam', 'homeTeam'].forEach(s => { const st = b.playerByGameStats[s];
      st.forwards.concat(st.defense).forEach(x => { const t = tot[x.playerId] || (tot[x.playerId] = { gp: 0, g: 0, a: 0, sog: 0, hit: 0, blk: 0 }); t.gp++; t.g += x.goals; t.a += x.assists; t.sog += x.sog; t.hit += x.hits; t.blk += x.blockedShots; });
      st.goalies.forEach(x => { const t = tot[x.playerId] || (tot[x.playerId] = { gp: 0, w: 0, ga: 0, sv: 0, so: 0, otl: 0 }); t.gp++; t.w += x.decision === 'W' ? 1 : 0; t.ga += x.goalsAgainst; t.sv += x.saves; t.otl += x.decision === 'O' ? 1 : 0; }); }); });
  return tot;
}
const page = (rows, url) => { const st = +(String(url).match(/[?&]start=(\d+)/) || [0, 0])[1]; return { data: rows.slice(st, st + 100), total: rows.length }; };

function makeRouter(clock, gasFormat) {
  const ymdT = () => gasFormat(new Date(clock.now), 'America/Toronto', 'yyyy-MM-dd'), hourT = () => +gasFormat(new Date(clock.now), 'America/Toronto', 'H');
  const cacheTot = {};
  return (url) => {
    const today = ymdT(), hour = hourT();
    let m;
    if ((m = url.match(/api-web\.nhle\.com\/v1\/schedule\/(\d{4}-\d\d-\d\d)/))) {
      const d0 = m[1], days = [];
      for (let k = 0; k < 7; k++) { const d = addD(d0, k); days.push({ date: d, games: GAMES.filter(g => g.date === d).map(g => ({ id: g.id, season: 20262027, gameType: 2, gameState: gameState(g, today, hour),
        startTimeUTC: d + 'T23:00:00Z', awayTeam: { id: g.away, abbrev: TEAMS[g.away - 1] }, homeTeam: { id: g.home, abbrev: TEAMS[g.home - 1] } })) }); }
      return [200, { gameWeek: days, nextStartDate: addD(d0, 7), previousStartDate: addD(d0, -7) }];
    }
    if ((m = url.match(/gamecenter\/(\d+)\/boxscore/))) { const g = GAMES.find(x => x.id === +m[1]); return g ? [200, boxscore(g)] : [404, '']; }
    if ((m = url.match(/gamecenter\/(\d+)\/play-by-play/))) { const g = GAMES.find(x => x.id === +m[1]); return g ? [200, pbp(g)] : [404, '']; }
    if ((m = url.match(/v1\/roster\/([A-Z]{3})\/current/))) { const L = byTeam[m[1]] || [];
      const f = p => ({ id: p.id, firstName: { default: p.first }, lastName: { default: p.last }, positionCode: p.pos });
      return [200, { forwards: L.filter(p => /[CLR]/.test(p.pos)).map(f), defensemen: L.filter(p => p.pos === 'D').map(f), goalies: L.filter(p => p.pos === 'G').map(f) }]; }
    if (/v1\/standings\/now/.test(url)) return [200, { standings: TEAMS.map((t, i) => ({ teamAbbrev: { default: t }, gamesPlayed: 36, goalFor: 100 + i, goalAgainst: 110 - i })) }];
    if ((m = url.match(/v1\/player\/(\d+)\/landing/))) { const p = PLAYERS.find(x => x.id === +m[1]); return p ? [200, { firstName: { default: p.first }, lastName: { default: p.last } }] : [404, '']; }
    if (/stats\/rest\/en\/team\?|stats\/rest\/en\/team$/.test(url)) return [200, { data: TEAMS.map((t, i) => ({ id: i + 1, triCode: t, fullName: FULL[t] })) }];
    if ((m = url.match(/stats\/rest\/en\/(skater|goalie|team)\/(summary|realtime|penalties)\?/))) {
      const kind = m[1] + '/' + m[2], dec = decodeURIComponent(url), season = (dec.match(/seasonId<=(\d+)/) || [0, '20262027'])[1], cur = season === '20262027';
      const tkey = cur ? today : 'prev'; const tot = cacheTot[tkey] || (cacheTot[tkey] = cur ? seasonTotals(today) : {});
      let rows = [];
      if (kind === 'team/realtime' && /isGame=true/.test(url)) {
        const GL = cur ? GAMES.filter(g => g.date < today) : GAMES.slice(0, 1312).map(g => Object.assign({}, g, { id: g.id - 10000 }));
        GL.forEach(g => [[g.away, g.home, 'R'], [g.home, g.away, 'H']].forEach(([a, b, hr]) => rows.push({ gameId: g.id, teamId: a, opponentTeamAbbrev: TEAMS[b - 1], homeRoad: hr,
          hits: 15 + Math.floor(rnd('th', g.id, a) * 20) + (hr === 'H' && g.home % 5 === 0 ? 6 : 0), blockedShots: 10 + Math.floor(rnd('tb', g.id, a) * 10), shots: 25 + Math.floor(rnd('ts', g.id, a) * 12) })));
        rows.sort((x, y) => x.gameId - y.gameId || x.teamId - y.teamId);
      } else if (m[1] === 'team') {
        rows = TEAMS.map((t, i) => ({ teamId: i + 1, teamFullName: FULL[t], gamesPlayed: cur ? 36 : 82, penalties: (cur ? 120 : 280) + i * 3, goalsForPerGame: 3 + i / 100, goalsAgainstPerGame: 3.1 - i / 100,
          shotsForPerGame: 29 + i / 10, shotsAgainstPerGame: 30 - i / 10 }));
      } else if (m[1] === 'skater') {
        rows = PLAYERS.filter(p => p.pos !== 'G').map(p => { const t = cur ? tot[p.id] || {} : { gp: 80, g: Math.round(20 * p.skill), a: Math.round(30 * p.skill), sog: 200, hit: 60, blk: 40 };
          return m[2] === 'summary' ? { playerId: p.id, skaterFullName: fullName(p), teamAbbrevs: p.team, positionCode: p.pos, gamesPlayed: t.gp || 0, goals: t.g || 0, assists: t.a || 0, ppPoints: 0, shPoints: 0, shots: t.sog || 0 }
            : { playerId: p.id, hits: t.hit || 0, blockedShots: t.blk || 0 }; });
        if (/isRookie/.test(dec)) rows = rows.filter(r => r.playerId % 17 === 0);
      } else {
        rows = PLAYERS.filter(p => p.pos === 'G').map(p => { const t = cur ? tot[p.id] || {} : { gp: 50, w: 25, ga: 140, sv: 1300, so: 3, otl: 5 };
          return { playerId: p.id, goalieFullName: fullName(p), teamAbbrevs: p.team, gamesPlayed: t.gp || 0, gamesStarted: t.gp || 0, wins: t.w || 0, goalsAgainst: t.ga || 0, saves: t.sv || 0, shotsAgainst: (t.sv || 0) + (t.ga || 0), shutouts: 0, otLosses: t.otl || 0 }; });
        if (/isRookie/.test(dec)) rows = rows.filter(r => r.playerId % 17 === 0);
      }
      return [200, page(rows, url)];
    }
    if (/stats\/rest\/en\/shiftcharts/.test(url)) return [200, { data: [] }];
    if (/stats\/rest\/en\/season/.test(url)) return [200, { data: [] }];
    if (/site\.web\.api\.espn\.com\/apis\/site\/v2\/sports\/hockey\/nhl\/injuries/.test(url)) {
      const inj = PLAYERS.filter(p => p.id % 41 === 0).map(p => ({ athlete: { displayName: fullName(p) }, status: 'Out', date: '2026-12-20', shortComment: 'Blessé (' + p.id + ')', details: { type: 'Knee', returnDate: '2027-01-10', fantasyStatus: { abbreviation: 'OUT' } } }));
      return [200, { injuries: [{ injuries: inj }] }];
    }
    if (/moneypuck\.com\/moneypuck\/playerData\/seasonSummary\/\d+\/regular\/skaters\.csv/.test(url)) {
      const H = 'playerId,name,team,position,situation,games_played,icetime,I_F_xGoals,OnIce_F_xGoals,OnIce_F_goals,I_F_primaryAssists,I_F_secondaryAssists,I_F_shotAttempts,I_F_shotsOnGoal';
      const L = [H]; PLAYERS.filter(p => p.pos !== 'G').forEach(p => ['all', '5on4'].forEach(s => L.push([p.id, fullName(p), p.team, p.pos, s, 34, s === 'all' ? 40000 : 3000, (p.skill * 8).toFixed(3), (p.skill * 20).toFixed(3), 18, 6, 4, 150, 70].join(','))));
      return [200, L.join('\n')];
    }
    if (/moneypuck\.com\/moneypuck\/playerData\/seasonSummary\/\d+\/regular\/goalies\.csv/.test(url)) {
      const L = ['playerId,name,team,position,situation,games_played,icetime,xGoals,goals'];
      PLAYERS.filter(p => p.pos === 'G').forEach(p => L.push([p.id, fullName(p), p.team, 'G', 'all', 18, 60000, 50.5, 48].join(',')));
      return [200, L.join('\n')];
    }
    if (/fantasy\.espn\.com\/apis\/v3\/games\/fhl\/seasons\/\d+\/segments\/0\/leagues\/\d+\?view=mTeam/.test(url)) return [200, espnLeague()];
    if (/lm-api-reads\.fantasy\.espn\.com.*view=kona_player_info/.test(url)) {
      return [200, { players: PLAYERS.slice(264, 400).map(p => ({ player: { fullName: fullName(p), ownership: { percentOwned: p.skill * 30, percentChange: 0.5 } }, status: 'FREEAGENT' })) }];
    }
    return null;   // 404
  };
}
function espnLeague() {
  return { scoringPeriodId: 84, status: { currentMatchupPeriod: 12, latestScoringPeriod: 84, currentScoringPeriod: 84 }, settings: { name: 'Ligue test' },
    teams: FANT.map((n, i) => ({ id: i + 1, name: n, record: { overall: { wins: 6 + (i % 4), losses: 5, ties: 0, pointsFor: 1500 + i * 10, pointsAgainst: 1490 } },
      roster: { entries: PLAYERS.slice(i * 22, i * 22 + 22).map((p, k) => ({ lineupSlotId: k === 21 ? 8 : 0, playerPoolEntry: { player: { id: 3000000 + p.id, fullName: fullName(p), injuryStatus: p.id % 41 === 0 ? 'OUT' : 'ACTIVE', injured: false } } })) } })),
    schedule: [] };
}
// classeur de départ : 12 feuilles d'équipe (alignements = ESPN, sauf 1 joueur différent dans la 3e) + quelques feuilles diverses
function seedSheets(ss) {
  ['Accueil', 'Notes'].forEach(n => ss.insertSheet(n).getRange('A1:B1').setValues([['Bonjour', 'x']]));
  FANT.forEach((n, i) => {
    const sh = ss.insertSheet(n), rows = [['Choix Repêchage', 'Joueur', 'Équipe', 'Pos', '', '', '', '', 'FP/Match projeté']];
    const ps = PLAYERS.slice(i * 22, i * 22 + 22);
    if (i === 2) ps[5] = PLAYERS[600];
    for (let r = 0; r < 29; r++) { const p = ps[r]; rows.push(p ? [r + 1, fullName(p), p.team, p.pos === 'L' ? 'LW' : p.pos === 'R' ? 'RW' : p.pos, '', '', '', '', Math.round(p.skill * 250) / 100] : ['', '', '', '', '', '', '', '', '']); }
    sh.getRange(1, 1, 30, 9).setValues(rows);
  });
  ss.insertSheet('ESPN');
}
module.exports = { makeRouter, seedSheets, PLAYERS, GAMES, FANT };
