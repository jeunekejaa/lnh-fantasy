"""Par patineur et par match : temps à 5 c 5 et en AN, qualité des coéquipiers (base d'avant-saison v6, pondérée par le temps partagé),
part du temps avec les 2 meilleurs de l'équipe, concentration des compagnons (HHI), compagnon principal."""
import glob, numpy as np, pandas as pd, sys, concurrent.futures as cf
sys.path.insert(0, '/home/claude/scripts'); from shifts_lib import game, GOALIES
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4)
V = pd.read_pickle('/home/claude/lab/v6_stats.pkl'); V['b'] = sum(SC[c] * V['s_' + c] * (V['pE'] / V['pC']).clip(.5, 1.5) for c in SC)
BASE = {(s, p): b for s, p, b in zip(V.season, V.pid, V.b)}
def one(f):
    s = int(f.split('/')[-2]); g = int(f.split('/')[-1][:-5]); G = game(f)
    if G is None: return []
    rows = []
    for t, o in G.items():
        pl = o['players']; sk = [i for i, p in enumerate(pl) if p not in GOALIES]
        b = np.array([BASE.get((s, pl[i]), np.nan) for i in sk]); bb = np.nan_to_num(b, nan=np.nanmedian(b) if np.isfinite(b).any() else 1.0)
        top2 = set(np.argsort(-bb)[:2])
        E = o['share_ev'][np.ix_(sk, sk)].astype(float); Pp = o['share_pp'][np.ix_(sk, sk)].astype(float)
        np.fill_diagonal(E, 0); np.fill_diagonal(Pp, 0)
        for a, i in enumerate(sk):
            e = E[a]; pp = Pp[a]; se = e.sum(); sp = pp.sum()
            w = e / se if se > 0 else e
            rows.append((s, g, pl[i], t, o['ev'][i], o['pp'][i], se, (e * bb).sum(), sp, (pp * bb).sum(),
                         sum(e[k] for k in top2 if k != a), (w ** 2).sum() if se > 0 else np.nan, pl[sk[int(np.argmax(e))]] if se > 0 else 0))
    return rows
files = sorted(glob.glob('/home/claude/lab/shifts/20*/*.json'))
with cf.ProcessPoolExecutor(8) as ex: res = [r for rr in ex.map(one, files, chunksize=50) for r in rr]
D = pd.DataFrame(res, columns=['season', 'gameId', 'pid', 'team', 'ev', 'pp', 'sh_ev', 'qn_ev', 'sh_pp', 'qn_pp', 'sh_top2', 'hhi', 'mate1'])
D.to_pickle('/home/claude/lab/shift_games.pkl'); print(len(D), D.season.value_counts().sort_index().to_dict())
