"""Repos de fin de saison : les vedettes et gardiens n° 1 des équipes déjà qualifiées manquent-ils des matchs dans les 7 derniers jours ?
Qualification connue 8 jours avant la fin (classement LNH à cette date, indicateur clinch). Saisons 2016-17 à 2025-26 sauf 2019-20 et 2020-21."""
import json, subprocess, numpy as np, pandas as pd
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); gl = pd.read_pickle('/home/claude/lab/gl.pkl')
sk['d'] = pd.to_datetime(sk.gameDate); gl['d'] = pd.to_datetime(gl.gameDate)
rows, grows = [], []
for s in [2016, 2017, 2018, 2021, 2022, 2023, 2024, 2025]:
    S = sk[sk.season == s]; end = S.d.max(); cut = end - pd.Timedelta(days=7); sd = (end - pd.Timedelta(days=8)).strftime('%Y-%m-%d')
    st = json.loads(subprocess.run(['curl', '-s', '-m', '60', f'https://api-web.nhle.com/v1/standings/{sd}'], capture_output=True, text=True).stdout).get('standings', [])
    cl = {x['teamAbbrev']['default']: (x.get('clinchIndicator') or '') for x in st}
    tg = S.groupby(['team', 'gameId']).d.first().reset_index()
    for t, g in S.groupby('team'):
        c = cl.get(t, '?'); cat = 'qualifiée' if c in ('x', 'y', 'z', 'p') else 'éliminée' if c == 'e' else 'dans la course'
        games = tg[tg.team == t]; late = games[games.d > cut].gameId; early = games[games.d <= cut].gameId
        if len(late) == 0: continue
        pre = g[g.gameId.isin(early)].groupby('pid').agg(gp=('fp', 'size'), fpg=('fp', 'mean'))
        stars = pre[pre.gp >= 50].nlargest(4, 'fpg').index
        for p in stars:
            gp_late = g[(g.pid == p) & g.gameId.isin(late)].shape[0]; gp_early = pre.loc[p, 'gp']
            rows.append(dict(season=s, team=t, cat=cat, late_share=gp_late / len(late), early_share=gp_early / len(early), n_late=len(late)))
        G = gl[(gl.season == s) & (gl.team == t)]
        if len(G):
            pre_st = G[G.gameId.isin(early)].groupby('gid').gamesStarted.sum()
            if len(pre_st):
                g1 = pre_st.idxmax(); lst = G[G.gameId.isin(late) & (G.gid == g1)].gamesStarted.sum()
                grows.append(dict(season=s, team=t, cat=cat, late=lst / len(late), early=pre_st.max() / len(early)))
R = pd.DataFrame(rows); Q = pd.DataFrame(grows)
print('Vedettes (4 meilleurs patineurs de l\'équipe, 50 matchs et +) : part des matchs de l\'équipe joués')
print(R.groupby('cat').agg(n=('late_share', 'size'), avant=('early_share', 'mean'), derniers_7_jours=('late_share', 'mean')).round(3).to_string())
print('\nGardien n° 1 : part des départs')
print(Q.groupby('cat').agg(n=('late', 'size'), avant=('early', 'mean'), derniers_7_jours=('late', 'mean')).round(3).to_string())
q = R[R.cat == 'qualifiée']; print(f"\nvedettes d'équipes qualifiées ayant manqué au moins un match des 7 derniers jours : {(q.late_share < 1).mean():.0%} (autres équipes : {(R[R.cat != 'qualifiée'].late_share < 1).mean():.0%})")
print('matchs d\'équipe dans les 7 derniers jours (moyenne) :', round(R.n_late.mean(), 1))
