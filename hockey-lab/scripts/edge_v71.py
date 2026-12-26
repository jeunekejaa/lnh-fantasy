"""EDGE (saison précédente) corrige-t-il la prévision d'avant-saison v7.1 ? Cible : FP/m réels − v7.1. Validation chronologique : entraînement sur les saisons jugées antérieures seulement."""
import json, glob, os, numpy as np, pandas as pd
from sklearn.linear_model import Ridge
rows = []
for f in glob.glob('/home/claude/lab/edge/*.json'):
    p, s = os.path.basename(f)[:-5].split('_'); d = json.load(open(f)); pl = d.get('player', {}); gp = pl.get('gamesPlayed') or 0
    if gp < 20: continue
    ss = d.get('skatingSpeed', {}); z = d.get('zoneTimeDetails', {})
    rows.append(dict(pid=int(p), season=int(s[:4]) + 1, spd=ss.get('speedMax', {}).get('imperial'), burst=(ss.get('burstsOver20', {}).get('value') or 0) / gp,
                     dist=(d.get('totalDistanceSkated', {}).get('imperial') or 0) / gp, shot=d.get('topShotSpeed', {}).get('imperial'),
                     oz=z.get('offensiveZonePctg'), ozev=z.get('offensiveZoneEvPctg'), dz=z.get('defensiveZonePctg')))
E = pd.DataFrame(rows)
V = pd.concat(pd.read_pickle(f'/home/claude/lab/honest_v71_parts/{s}.pkl') for s in range(2022, 2026))
V = V[V.gp >= 20].merge(E, on=['pid', 'season'])
V['res'] = V.fpg - V.v7c
feats = ['spd', 'burst', 'dist', 'shot', 'oz', 'ozev', 'dz']
V = V.dropna(subset=feats)
for c in feats: V[c + '_z'] = V.groupby(['season', 'grp'])[c].transform(lambda x: (x - x.mean()) / x.std())
V['spd_age'] = V.spd_z * (V.age >= 30); V['burst_age'] = V.burst_z * (V.age >= 30)
X = [c + '_z' for c in feats] + ['spd_age', 'burst_age']
print('n =', len(V), 'par saison', V.season.value_counts().sort_index().to_dict())
print('corrélation avec l\'erreur de v7.1 :', {c: round(np.corrcoef(V[c + '_z'], V.res)[0, 1], 3) for c in feats})
w = lambda d, e: np.abs(e) @ d.gp / d.gp.sum()
for s in [2023, 2024, 2025]:
    tr, te = V[V.season < s], V[V.season == s]; out = []
    for grp in ['F', 'D']:
        a, b = tr[tr.grp == grp], te[te.grp == grp]
        m = Ridge(alpha=10, fit_intercept=False).fit(a[X], a.res, sample_weight=a.gp); out.append(b.assign(cor=m.predict(b[X])))
    te = pd.concat(out)
    print(f'{s}-{(s+1)%100:02d} : v7.1 {w(te, te.res):.4f}   v7.1 + EDGE {w(te, te.res - te.cor):.4f}   écart {w(te, te.res - te.cor) - w(te, te.res):+.4f}  (n={len(te)})')
