# Idee 05 (Kodo Luck Radar) : chance en points, 5 composantes, normes de position SANS fuite (saisons < s), carriere regressee.
# Sortie : lab/kodo_idees/05_chance_normes/feat.pkl (pid, season, n, nouvelles variables) + norms.csv + K.csv
import numpy as np, pandas as pd
L = '/home/claude/lab/'; OUT = L + 'kodo_idees/05_chance_normes/'
# 1) buts sur la glace a forces egales par joueur-match (presences). 6c5 / 5c6 (gardien retire) = forces egales au sens LNH.
rows = []
for y in range(2015, 2026):
    s = pd.read_pickle(L + f'kodo12/stints_{y}.pkl'); s = s[(s.gh + s.ga) > 0]
    nh = s.hp.map(len); na = s.ap.map(len)
    es = (nh == na) | ((np.maximum(nh, na) == 6) & (np.minimum(nh, na) == 5)); s = s[es]
    for side, gf in (('hp', 'gh'), ('ap', 'ga')):
        e = s[['gameId', side, gf]].explode(side); e = e[e[gf] > 0]
        rows.append(e.rename(columns={side: 'pid', gf: 'es_gf'}).groupby(['pid', 'gameId']).es_gf.sum().reset_index())
ES = pd.concat(rows).groupby(['pid', 'gameId']).es_gf.sum().reset_index(); ES['pid'] = ES.pid.astype('int64')
P = pd.read_pickle(L + 'kodo12/P.pkl')[['pid', 'season', 'gameId', 'k', 'grp', 'g', 'a', 'sog', 'ongf']]
sk = pd.read_pickle(L + 'sk.pkl')[['pid', 'gameId', 'ppp', 'shp']]
P = P.merge(sk, on=['pid', 'gameId'], how='left').merge(ES, on=['pid', 'gameId'], how='left')
P = P[P.season <= 2025].copy()
# match sans presences dans les stints -> manquant (pas zero) ; on garde les matchs dont le match a des stints
gid_ok = set(ES.gameId.unique()); P.loc[~P.gameId.isin(gid_ok), 'es_gf'] = np.nan
P.loc[P.gameId.isin(gid_ok) & P.es_gf.isna(), 'es_gf'] = 0.0
P['pts'] = P.g + P.a; P['es_pts'] = (P.pts - P.ppp - P.shp).where(P.es_gf.notna())
print('couverture forces egales', round(P.es_gf.notna().mean(), 4), '| IPP AF global F/D :', P.groupby('grp').apply(lambda d: d.es_pts.sum() / d.es_gf[d.es_pts.notna()].sum()).round(3).to_dict())
# 2) totaux saison par joueur -> normes de position et carriere (saisons < s)
W = P.groupby(['pid', 'season', 'grp']).agg(g=('g', 'sum'), a=('a', 'sum'), sog=('sog', 'sum'), ongf=('ongf', 'sum'), es_pts=('es_pts', 'sum'), es_gf=('es_gf', 'sum'), gp=('gameId', 'size')).reset_index()
W['pts'] = W.g + W.a; W['tm'] = W.ongf - W.g  # buts des coequipiers sur la glace (base des passes)
grpmain = W.groupby('pid').grp.agg(lambda x: x.mode().iloc[0])
def norms(s):  # 3 saisons precedentes, pas de fuite
    w = W[(W.season < s) & (W.season >= s - 3)]; g = w.groupby('grp')[['pts', 'ongf', 'es_pts', 'es_gf', 'g', 'sog', 'a', 'tm']].sum()
    return pd.DataFrame({'n_ipp': g.pts / g.ongf, 'n_ipp_es': g.es_pts / g.es_gf, 'n_sh': g.g / g.sog, 'n_ar': g.a / g.tm})
NORM = {s: norms(s) for s in range(2016, 2026)}
pd.concat({s: v for s, v in NORM.items()}).round(4).to_csv(OUT + 'norms.csv'); print(NORM[2025].round(3))
# rates : (num, den, norme)
RT = {'ipp': ('pts', 'ongf', 'n_ipp'), 'ipp_es': ('es_pts', 'es_gf', 'n_ipp_es'), 'sh': ('g', 'sog', 'n_sh'), 'ar': ('a', 'tm', 'n_ar')}
def career(s):
    w = W[W.season < s].groupby('pid')[['pts', 'ongf', 'es_pts', 'es_gf', 'g', 'sog', 'a', 'tm']].sum(); return w
# 3) K de regression choisi sur les saisons < s uniquement : carriere (<t) regressee -> taux de la saison t, t < s
KG = [0, 5, 10, 20, 40, 80, 150, 300, 600, 1200]
def pick_K(s, r):
    num, den, nm = RT[r]; best = None
    for K in KG:
        err = 0; wt = 0
        for t in range(2017, s):
            c = career(t); x = W[W.season == t].set_index('pid'); x = x[x[den] >= 10]
            cc = c.reindex(x.index).fillna(0); nrm = NORM[t].reindex(grpmain.reindex(x.index).values)[nm].values
            pr = (cc[num] + K * nrm) / (cc[den] + K).replace(0, np.nan); pr = pr.fillna(pd.Series(nrm, index=x.index))
            e = (x[num] / x[den] - pr) ** 2 * x[den]; err += e.sum(); wt += x[den].sum()
        if best is None or err / wt < best[1]: best = (K, err / wt)
    return best[0]
KS = {}
for s in range(2018, 2026):
    for r in RT: KS[(s, r)] = pick_K(s, r)
KS[(2016, 'ipp')] = KS[(2017, 'ipp')] = None
Kdf = pd.Series({k: v for k, v in KS.items() if v is not None}).unstack(); Kdf.to_csv(OUT + 'K.csv'); print('K choisis\n', Kdf)
# 4) cumuls en saison aux points n et variables de chance (en points/buts PAR MATCH, signe + = chanceux)
P = P.sort_values(['pid', 'season', 'k']); gb = P.groupby(['pid', 'season'])
for c in ['g', 'a', 'sog', 'ongf', 'es_pts', 'es_gf', 'pts']: P['c_' + c] = gb[c].transform(lambda x: x.fillna(0).cumsum())
C = P[P.k.isin([5, 10, 20, 30, 50]) & (P.season >= 2018)].rename(columns={'k': 'n'}).copy()
out = []
for s, d in C.groupby('season'):
    c = career(s).reindex(d.pid.values).fillna(0); nr = NORM[s].reindex(d.grp.values); d = d.copy()
    for r, (num, den, nm) in RT.items():
        K = KS[(s, r)]; d[r + '_reg'] = ((c[num].values + K * nr[nm].values) / np.maximum(c[den].values + K, 1e-9))
        d[r + '_reg'] = np.where(c[den].values + K > 0, d[r + '_reg'], nr[nm].values); d[r + '_car_n'] = c[den].values  # taille de l'historique
    d['ipp_nrm'] = nr['n_ipp'].values; d['ipp_es_nrm'] = nr['n_ipp_es'].values
    out.append(d)
C = pd.concat(out); n = C.n
C['lk_ipp'] = (C.c_pts - C.ipp_reg * C.c_ongf) / n               # chance d'IPP toutes situations (vs carriere regressee vers norme de position)
C['lk_ipp_es'] = (C.c_es_pts - C.ipp_es_reg * C.c_es_gf) / n      # idem a forces egales (norme Kodo)
C['lk_sh'] = (C.c_g - C.sh_reg * C.c_sog) / n                     # chance de % de tir (buts)
C['lk_a'] = (C.c_a - C.ar_reg * (C.c_ongf - C.c_g)) / n           # chance de passes (passes vs part habituelle des buts des coequipiers)
C['d_ipp_reg'] = C.c_pts / C.c_ongf.replace(0, np.nan) - C.ipp_reg
C['ipp_vs_nrm'] = C.ipp_reg - C.ipp_nrm                            # talent de creation regresse vs norme de position
F = C[['pid', 'season', 'n', 'ipp_reg', 'ipp_es_reg', 'sh_reg', 'ar_reg', 'ipp_car_n', 'lk_ipp', 'lk_ipp_es', 'lk_sh', 'lk_a', 'd_ipp_reg', 'ipp_vs_nrm', 'c_ongf', 'c_es_gf']]
F.to_pickle(OUT + 'feat.pkl'); print(F.describe().T.round(3))
