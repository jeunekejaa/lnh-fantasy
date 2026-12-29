"""Probabilites de depart g-1.0 PAR MATCH de la semaine, figees au lundi (journal_modeles/g10.py, week_game_probs), pour tous les lundis 2018-2026.
Garde-fou : historique strictement avant le lundi (hist_of filtre date < lundi). Sortie : lab/gardiens_A/g10_<saison>.pkl (reprise si deja fait)."""
import os, sys, time, pandas as pd, numpy as np
sys.path.insert(0, '/home/claude/labo-cloud-wt/labo-cloud/journal_modeles'); import g10 as G
L = '/home/claude/lab/'; O = L + 'gardiens_A/'
gl = G.load_gl(); S_all = pd.read_pickle(L + 'schedule.pkl'); S_all = S_all[S_all.gameType == 2]
seasons = [int(a) for a in sys.argv[1:]] or list(range(2018, 2027))
for s in seasons:
    f = f'{O}g10_{s}.pkl'
    if os.path.exists(f): continue
    S = S_all[S_all.season == s][['gameId', 'date', 'home', 'away']]; d0 = pd.to_datetime(S.date).min(); d1 = pd.to_datetime(S.date).max()
    d1 = min(d1, gl.date.max() - pd.Timedelta(days=6))
    m = d0 + pd.Timedelta(days=(7 - d0.weekday()) % 7 + 7); rows = []; t0 = time.time()
    while m <= d1:
        for team in sorted(set(S.home) | set(S.away)):
            T = G.team_sched(team, s, S); wk = T[(T.d >= m) & (T.d < m + pd.Timedelta(days=7))]
            if not len(wk): continue
            H = G.hist_of(gl, team, m, s)
            if len(H) < 3: continue
            PW = G.week_game_probs(H, T, wk)
            for j, (g, P) in enumerate(zip(wk.itertuples(), PW)):
                for gid, p in P.items(): rows.append((m, s, team, g.gameId, g.d, j, gid, p))
        m += pd.Timedelta(days=7)
    pd.DataFrame(rows, columns=['monday', 'season', 'team', 'gameId', 'date', 'j', 'gid', 'p']).to_pickle(f)
    print(s, len(rows), f'{time.time()-t0:.0f}s', flush=True)
