"""Etape 0 : pourquoi APP/G6 font 0,95 en 2026-27 contre 0,68 sur 2018-2025 ? On rejoue chaque saison passee « au meme moment » :
departs predits tronques au meme jour de saison que la fin des donnees 2026-27 (22 dec. = J jours apres le 1er match), m >= 3,
memes situations (k = 5, 10, 20, 30 avant la coupure). Les predictions sont celles de revalidation/g6_situations.pkl (inchangees)."""
import numpy as np, pandas as pd
L = '/home/claude/lab/'; R = pd.read_pickle(L + 'revalidation/g6_situations.pkl')
gl = pd.read_pickle(L + 'gl.pkl'); gl['date'] = pd.to_datetime(gl.gameDate)
for c in ('wins', 'goalsAgainst', 'saves', 'shutouts', 'otLosses', 'gamesStarted'): gl[c] = pd.to_numeric(gl[c], errors='coerce').fillna(0)
gl['fp'] = 3 * gl.wins - gl.goalsAgainst + .2 * gl.saves + 3 * gl.shutouts + gl.otLosses
st = gl[gl.gamesStarted == 1]; d0 = gl.groupby('season').date.min(); J = (gl.date.max() - d0[2026]).days
print(f'fin des donnees 2026-27 : {gl.date.max().date()} = J+{J} jours')
Eps = lambda D, c, t='r_fp', m='m': (np.abs(D[c] - D[t]) * D[m]).sum() / D[m].sum()
out = []
for s, x in R.groupby('season'):
    cut = d0[s] + pd.Timedelta(days=J + 1); S = st[(st.season == s) & (st.date < cut)]
    x = x[x.date < cut].copy(); rr = []
    for r in x.itertuples():
        f = S[(S.gid == r.gid) & (S.date > r.date)].fp; rr.append((len(f), f.mean() if len(f) else np.nan))
    x['m2'], x['r2'] = np.array(rr).T; x = x[x.m2 >= 3]
    out.append(dict(saison=s, n=len(x), k_moy=x.k.mean(), m_moy=x.m2.mean(), APP_tronque=Eps(x, 'APP', 'r2', 'm2'), G6_tronque=Eps(x, 'G6', 'r2', 'm2'),
                    APP_complet=Eps(R[R.season == s], 'APP')))
O = pd.DataFrame(out); print(O.round(3).to_string(index=False))
H = O[O.saison <= 2025]; print('moyenne 2018-2025 tronquee : APP %.3f G6 %.3f (n moyen %.0f)' % ((H.APP_tronque * H.n).sum() / H.n.sum(), (H.G6_tronque * H.n).sum() / H.n.sum(), H.n.mean()))
O.to_csv('/home/claude/labo-cloud-wt/labo-cloud/gardiens/A/diag.csv', index=False)
