# j3 (audit du 3 janvier) : rejeu chronologique de LINEQ (compagnons de trio, App.gs lineQuality_ + modelSkater_), 2016-17 a 2025-26 (+ 2026-27 partiel).
# Regle de l'app reproduite :
#   - par match, les 3 coequipiers avec qui il a passe le plus de secondes a 5 c. 5 (gardiens exclus, toutes positions) ;
#   - on garde, dans cet ordre, ceux qui sont des ATTAQUANTS avec 5 matchs ou plus cette saison ; les 2 premiers -> moyenne de leur
#     « FP d'attaque par match » de la saison A LA DATE (3 B + 2 P + 0,5 PPP + 0,5 SHP + 0,2 tirs) ; match sans 2 tels compagnons = ignore ;
#   - lq = (valeur du DERNIER match / moyenne de tous ses matchs) - 1, borne [-1 ; 1], 3 matchs ou plus ; attaquants seulement ;
#   - projection : buts, passes, PPP, SHP, tirs x (1 + 0,1 x lq).
# Base : « Xavier allege » = (K x base v7.1 par stat x role + total) / (K + matchs), K de l'app (B 20, P 50, PPP 50, SHP 5, tirs 5, MÉ 12, blocs 50),
#   role = (TJ saison / TJ an passe)^0,5 borne 0,6-1,6 (5 matchs, 15 l'an passe). Les buts sont les buts reels (pas de xG).
# Dates de coupe : tous les 7 jours, des que les equipes ont ~10 matchs, jusqu'a 14 jours avant la fin. Cibles : FP du match suivant, FP/match
#   des 7 et 14 jours suivants. Rien du futur n'entre dans lq ni dans la base.
import numpy as np, pandas as pd, sys, os
L = '/home/claude/lab/'; OUT = L + 'jan3/E_audit/'
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4); OFF = ['g', 'a', 'ppp', 'shp', 'sog']; ST = list(SC)
K = dict(g=20, a=50, ppp=50, shp=5, sog=5, hit=12, blk=50)
sk = pd.read_pickle(L + 'sk.pkl')[['pid', 'gameId', 'gameDate', 'season', 'team', 'positionCode', 'toi'] + ST]
sk['d'] = pd.to_datetime(sk.gameDate.astype(str)); sk['F'] = sk.positionCode.isin(['C', 'L', 'R'])
sk['off'] = sum(SC[k] * sk[k] for k in OFF); sk['fpx'] = sum(SC[k] * sk[k] for k in ST)
ly = sk.groupby(['pid', 'season']).agg(toi_ly=('toi', 'mean'), gp_ly=('gameId', 'size')).reset_index(); ly['season'] += 1
SEAS = [int(a) for a in sys.argv[1:]] or list(range(2016, 2027))
def top3(y):
    p = L + f'kodo12/stints_{y}.pkl'
    if not os.path.exists(p): p = OUT + f'stints_v2_{y}.pkl'
    D = pd.read_pickle(p); D = D[(D.hp.map(len) == 5) & (D.ap.map(len) == 5) & (D.dur > 0)]
    rows = []
    for side in ('hp', 'ap'):
        A = np.array(D[side].tolist()); g = D.gameId.values; w = D.dur.values
        for i in range(5):
            for j in range(5):
                if i != j: rows.append(pd.DataFrame({'gameId': g, 'pid': A[:, i], 'mate': A[:, j], 'sec': w}))
    P = pd.concat(rows).groupby(['gameId', 'pid', 'mate'], sort=False).sec.sum().reset_index()
    P = P.sort_values(['gameId', 'pid', 'sec'], ascending=[True, True, False]); P['r'] = P.groupby(['gameId', 'pid']).cumcount()
    P = P[P.r < 3].pivot_table(index=['gameId', 'pid'], columns='r', values='mate').reset_index()
    P.columns = ['gameId', 'pid'] + [f'm{c + 1}' for c in P.columns[2:]]
    for c in ('m1', 'm2', 'm3'):
        if c not in P: P[c] = np.nan
    return P
res = []
for y in SEAS:
    B = pd.read_pickle(L + f'honest_v71ps_parts/{y}.pkl')[['pid'] + [f'ps_{k}' for k in ST]]
    S = sk[sk.season == y].sort_values(['d', 'gameId']).copy()
    T3 = top3(y); S = S.merge(T3, on=['gameId', 'pid'], how='left')
    S = S.merge(ly, on=['pid', 'season'], how='left').merge(B, on='pid', how='left')
    tg = S.groupby(['team', 'd']).size().reset_index(); tg['k'] = tg.groupby('team').cumcount() + 1
    d0 = tg[tg.k == 10].d.median(); dend = S.d.max()
    cuts = pd.date_range(d0.normalize(), dend - pd.Timedelta(days=14 if y < 2026 else 7), freq='7D')
    for c in cuts:
        pre = S[S.d < c]; post = S[S.d >= c]
        if not len(post): continue
        agg = pre.groupby('pid').agg(n=('gameId', 'size'), F=('F', 'last'), toi=('toi', 'mean'), **{f'c_{k}': (k, 'sum') for k in ST}, offs=('off', 'sum'))
        offv = (agg.offs / agg.n).where((agg.n >= 5) & agg.F)                       # FP d'attaque/match des attaquants, 5 matchs et plus
        # valeur du trio par match (2 premiers compagnons « attaquants a 5 matchs et plus » parmi les 3 principaux)
        pf = pre[pre.F & pre.m1.notna()][['pid', 'd', 'gameId', 'm1', 'm2', 'm3']].copy()
        V = np.column_stack([pf[m].map(offv).values for m in ('m1', 'm2', 'm3')])
        ok = ~np.isnan(V); cs = np.cumsum(ok, 1); take = ok & (cs <= 2)
        pf['v'] = np.where(cs[:, -1] >= 2, np.nansum(np.where(take, V, 0), 1) / 2, np.nan)
        pf = pf[pf.v.notna()].sort_values(['pid', 'd', 'gameId'])
        h = pf.groupby('pid').v.agg(['last', 'mean', 'size'])
        lq = ((h['last'] / h['mean'] - 1).clip(-1, 1)).where((h['size'] >= 3) & (h['mean'] > 0)).round(2)
        # base Xavier allege
        X = agg[agg.n >= 5].join(S.drop_duplicates('pid').set_index('pid')[['toi_ly', 'gp_ly'] + [f'ps_{k}' for k in ST]])
        X = X[X[[f'ps_{k}' for k in ST]].notna().all(1)]
        role = np.where((X.gp_ly >= 15) & (X.toi_ly > 0), (X.toi / X.toi_ly).clip(lower=1e-9) ** .5, 1.0).clip(.6, 1.6)
        for k in ST:
            b = X[f'ps_{k}'] * (role if k in ('g', 'a', 'sog', 'hit', 'blk') else 1)
            X['p_' + k] = (K[k] * b + X[f'c_{k}']) / (K[k] + X.n)
        X['base_off'] = sum(SC[k] * X['p_' + k] for k in OFF); X['base'] = X.base_off + sum(SC[k] * X['p_' + k] for k in ('hit', 'blk'))
        X['lq'] = lq.reindex(X.index)
        # autres facteurs de temps de jeu de l'app (pour tester LINEQ PAR-DESSUS) : rt = (TJ 3 derniers / TJ d'avant)^0,3 (8 matchs et plus),
        # rec = (TJ 30 derniers jours / TJ saison)^0,25 (5 matchs et plus dans les 30 jours)
        ps = pre.sort_values(['pid', 'd', 'gameId']); l3 = ps.groupby('pid').tail(3).groupby('pid').toi.mean()
        tot = ps.groupby('pid').toi.sum(); bef = (tot - 3 * l3) / (X.n.reindex(tot.index) - 3)
        rt = (l3 / bef).clip(.5, 1.5) ** .3; X['rt'] = rt.reindex(X.index).where(X.n >= 8).fillna(1.0)
        r30 = ps[ps.d >= c - pd.Timedelta(days=30)].groupby('pid').toi.agg(['mean', 'size'])
        rec = ((r30['mean'] / X.toi.reindex(r30.index)) ** .25).clip(.7, 1.4).where(r30['size'] >= 5); X['rec'] = rec.reindex(X.index).fillna(1.0)
        # cibles
        nx = post.sort_values(['d', 'gameId']).groupby('pid').first()
        w7 = post[post.d < c + pd.Timedelta(days=7)].groupby('pid').fpx.agg(['sum', 'size'])
        w14 = post[post.d < c + pd.Timedelta(days=14)].groupby('pid').fpx.agg(['sum', 'size'])
        X['y1'] = nx.fpx.reindex(X.index); X['y7'] = w7['sum'].reindex(X.index); X['n7'] = w7['size'].reindex(X.index)
        X['y14'] = w14['sum'].reindex(X.index); X['n14'] = w14['size'].reindex(X.index)
        X = X[X.F & X.y1.notna()]
        res.append(X[['n', 'base', 'base_off', 'lq', 'rt', 'rec', 'y1', 'y7', 'n7', 'y14', 'n14']].assign(season=y, cut=c).reset_index())
    print(y, len(cuts), 'coupes', sum(len(r) for r in res if r.season.iloc[0] == y), 'situations', flush=True)
R = pd.concat(res, ignore_index=True); R.to_pickle(OUT + 'lineq_replay.pkl'); print(R.shape, 'lq dispo', R.lq.notna().mean().round(3))
