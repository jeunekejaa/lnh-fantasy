"""gardiens_B etape 2 : repetabilite (descriptive, aucun reglage).
Taux = GSAx / 100 tirs non bloques (nos comptes de tirs V4 pour toutes les mesures, MP compris, pour comparer a denominateur egal) ;
rebonds : par 100 arrets ; % d'arrets : arrets / tirs cadres (gl.pkl).
Moitie/moitie : matchs pairs/impairs d'une saison (ordre chronologique), >= 400 tirs non bloques par moitie (hd : idem, taux sur ses tirs).
Saison/saison : s -> s+1, >= 800 tirs non bloques chaque saison. Saisons 2013-2025 (2026 en moitie/moitie a part).
Pearson ; IC 95 % bootstrap (2000 tirages) des correlations et de l'ecart a MP all, par paire."""
import numpy as np, pandas as pd
L = '/home/claude/lab/'; OUT = '/home/claude/labo-cloud-wt/labo-cloud/gardiens/B/'
G = pd.read_pickle(L + 'gardiens_B/gg.pkl')
gl = pd.read_pickle(L + 'gl.pkl')[['gid', 'gameId', 'saves', 'shotsAgainst']]
gl = gl.groupby(['gid', 'gameId']).sum().reset_index()
G = G.merge(gl, on=['gid', 'gameId'], how='left'); G = G[G.u_all.notna()].copy()
MEAS = {'V4 all': ('v4_all', 'u_all'), 'V4 5c5': ('v4_5c5', 'u_5c5'), 'V4 AN/IN': ('v4_sp', 'u_sp'), 'V4 haut danger': ('v4_hd', 'u_hd'),
        'V4 rebonds': ('gsax_reb', 'sv_n'), 'MP all': ('mp_all', 'u_all'), 'MP 5c5': ('mp_5c5', 'u_5c5'), 'MP AN/IN': ('mp_sp', 'u_sp'), 'MP haut danger': ('mp_hd', 'u_hd')}
def rates(D):
    s = D.sum(numeric_only=True, min_count=1); out = {}
    for k, (a, b) in MEAS.items(): out[k] = 100 * s[a] / s[b] if s[b] > 0 and pd.notna(s[a]) else np.nan
    out['% arrets'] = s.saves / s.shotsAgainst if s.shotsAgainst > 0 else np.nan; out['u'] = s.u_all; return pd.Series(out)
G = G.sort_values(['gid', 'season', 'gameId']); G['h'] = G.groupby(['gid', 'season']).cumcount() % 2
H = G.groupby(['gid', 'season', 'h']).apply(rates, include_groups=False).reset_index()
A = H[H.h == 0].merge(H[H.h == 1], on=['gid', 'season'], suffixes=('_a', '_b'))
A = A[(A.u_a >= 400) & (A.u_b >= 400)]
S = G.groupby(['gid', 'season']).apply(rates, include_groups=False).reset_index()
Y = S.merge(S.assign(season=S.season - 1), on=['gid', 'season'], suffixes=('_a', '_b')); Y = Y[(Y.u_a >= 800) & (Y.u_b >= 800)]
rng = np.random.default_rng(0); K = list(MEAS) + ['% arrets']; lines = []
def P(*a): s = ' '.join(map(str, a)); print(s, flush=True); lines.append(s)
def table(D, titre):
    D = D.dropna(subset=[f'{k}_{x}' for k in K for x in 'ab']).reset_index(drop=True)
    P(f'\n{titre} : {len(D)} paires')
    r = {k: np.corrcoef(D[f'{k}_a'], D[f'{k}_b'])[0, 1] for k in K}; B = {k: [] for k in K}
    for _ in range(2000):
        ii = rng.integers(0, len(D), len(D)); X = D.iloc[ii]
        for k in K: B[k].append(np.corrcoef(X[f'{k}_a'], X[f'{k}_b'])[0, 1])
    for k in K:
        b = np.array(B[k]); dm = b - np.array(B['MP all'])
        P(f'  {k:15s} r = {r[k]:+.3f} [{np.percentile(b, 2.5):+.3f} ; {np.percentile(b, 97.5):+.3f}]   vs MP all {r[k]-r["MP all"]:+.3f} [{np.percentile(dm, 2.5):+.3f} ; {np.percentile(dm, 97.5):+.3f}]')
    return r
table(A[(A.season >= 2013) & (A.season <= 2025)], 'Moitie/moitie 2013-2025')
table(A[A.season == 2026], 'Moitie/moitie 2026-27 a date (MP AN fuit moins)')
table(Y[(Y.season >= 2013) & (Y.season <= 2024)], 'Saison s -> s+1 (2013->14 ... 2024->25)')
table(A[(A.season >= 2013) & (A.season <= 2025) & (A.u_a >= 800)], 'Moitie/moitie, >= 800 tirs par moitie')
open(OUT + 'b2_repet.txt', 'w').write('\n'.join(lines) + '\n')
