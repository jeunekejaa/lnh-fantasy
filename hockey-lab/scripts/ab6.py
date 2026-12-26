"""Test élargi : Professeur Xavier selon sa base d'avant-saison (2021-22 à 2025-26), tout hors échantillon.
A  = v1 (labo) + GAF        B  = v5 seul        C  = v5 + GAF (poids fixe par stat)
B6 = v6 seul (v5 + carrière : saisons manquées, sommet, saisons d'élite, expérience)
C6 = v6 + GAF (poids fixe par stat)
S6 = v6 + GAF « intelligent » : poids de GAF selon le profil connu avant la saison
"""
import sys, re, unicodedata; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, lab_eval as L
exec(open('/home/claude/scripts/gaf_vs_v5.py').read().split("O = pd.read_pickle")[0])   # chargement de GAF (avec équipe/position)
SEAS = [2021, 2022, 2023, 2024, 2025]
sk = L.load(); sk = sk[sk['season'].isin(SEAS + [2018, 2019, 2020])]
H = L.history(sk)
def vload(f, tag):
    V = pd.read_pickle(f)
    for c in ST: V[tag + '_' + c] = V['s_' + c] * (V['pE'] / V['pC']).clip(0.5, 1.5)
    return V
V5 = vload('/home/claude/lab/v5_stats.pkl', 'v5'); V6 = vload('/home/claude/lab/v6_stats.pkl', 'v6')
G = sk[sk['season'].isin(SEAS)].sort_values(['pid', 'season', 'gameDate'])
tot = G.groupby(['season', 'pid']).agg(name=('name', 'first'), grp=('grp', 'first'), gp=('fp', 'size'), team0=('team', 'first')).reset_index()
tot = tot[tot['gp'] >= 20].merge(H, on=['pid', 'season'], how='left')
tot = tot.merge(V5[['season', 'pid'] + ['v5_' + c for c in ST]], on=['season', 'pid']).merge(
    V6[['season', 'pid'] + ['v6_' + c for c in ST] + ['age', 'pick', 'pp1', 'gp1', 'fpg1', 'fpg2', 'fpg3', 'moved', 'last_gap', 'n_elite']], on=['season', 'pid'])
ly = sk.groupby(['season', 'pid'])['team'].last().reset_index(); ly['season'] += 1; tot = tot.merge(ly.rename(columns={'team': 'team_ly'}), on=['season', 'pid'], how='left')
for c in ST:
    tot['v1_' + c] = (tot['h_' + c].fillna(0) + L.KH * tot['grp'].map(lambda g: L.DEPTH[g][c])) / (tot['h_gp'].fillna(0) + L.KH)
    tot['gaf_' + c] = np.nan
for i, r in tot.iterrows():
    k = ALIAS.get(key(r['name']), key(r['name'])); Lg = GAF[r.season].get(k, [])
    if len(Lg) > 1:
        m = [o for o in Lg if o['team'] in (r.team0, r.team_ly)] or [o for o in Lg if o['pos'].startswith('D') == (r.grp == 'D')]; Lg = m[:1]
    if Lg:
        for c in ST: tot.at[i, 'gaf_' + c] = Lg[0][c]
tot = tot.dropna(subset=['gaf_g']).reset_index(drop=True)
print('joueurs-saisons :', len(tot), flush=True)
CK = [0, 5, 10, 20, 40, 60]
G = G.merge(tot[['season', 'pid']], on=['season', 'pid'])
rows = []
for (s, p), d in G.groupby(['season', 'pid']):
    v = d[ST].values; n_all = len(v); cs = np.vstack([np.zeros(len(ST)), np.cumsum(v, 0)])
    for n in CK:
        if n_all - n < 10: continue
        rows.append([s, p, n, n_all - n] + list(cs[n]) + list((cs[-1] - cs[n]) / (n_all - n)))
O = pd.DataFrame(rows, columns=['season', 'pid', 'n', 'm'] + ['o_' + c for c in ST] + ['r_' + c for c in ST]).merge(tot, on=['season', 'pid'])
O['r_fp'] = sum(SC[c] * O['r_' + c] for c in ST)
fp = lambda d, t: sum(SC[c] * d[t + '_' + c] for c in ST)
P0 = O[O['n'] == 0]; WG = np.linspace(0, 1, 21)
def mixw(s, src, c):
    d = P0[P0['season'] != s]; y = d['r_' + c].values
    return WG[int(np.argmin([np.average((w * d['gaf_' + c] + (1 - w) * d[src + '_' + c] - y) ** 2, weights=d['m']) for w in WG]))]
# profils connus AVANT la saison, pour le poids « intelligent » de GAF
def segs(d):
    v = fp(d, 'v6'); jump = d['fpg1'] - d[['fpg2', 'fpg3']].mean(axis=1)
    return np.column_stack([np.ones(len(d)), d['grp'] == 'D', (d['age'] <= 22) & (d['pick'] <= 32), (d['age'] <= 22) & ~(d['pick'] <= 32),
                            v >= 3.0, d['pp1'] >= .55, d['pp1'].fillna(0) < .2, d['gp1'].between(20, 60), d['last_gap'].fillna(1) >= 2, jump >= .5,
                            d['moved'] == 1, d['n_elite'].fillna(0) >= 2]).astype(float)
SEGN = ['base', 'défenseur', 'jeune 1re ronde', 'jeune choix tardif', 'vedette (v6 ≥ 3)', '1re vague AN an passé', 'peu d\'AN an passé', 'blessé an passé', 'saison manquée', 'gros bond an passé', 'changé d\'équipe', '2+ saisons d\'élite']
def smartw(s, lam=30.0):
    d = P0[P0['season'] != s]; X = segs(d); g = fp(d, 'gaf').values; v = fp(d, 'v6').values; y = d['r_fp'].values; w = d['m'].values
    Z = X * (g - v)[:, None]; A_ = Z.T @ (Z * w[:, None]) + lam * np.eye(X.shape[1]); A_[0, 0] -= lam - 1e-6
    return np.linalg.solve(A_, Z.T @ ((y - v) * w))
BETA = {}
for s in SEAS:
    m = O['season'] == s; d = O[m]
    for c in ST:
        wa, w5, w6 = mixw(s, 'v1', c), mixw(s, 'v5', c), mixw(s, 'v6', c)
        O.loc[m, 'A_' + c] = wa * d['gaf_' + c] + (1 - wa) * d['v1_' + c]
        O.loc[m, 'B_' + c] = d['v5_' + c]; O.loc[m, 'C_' + c] = w5 * d['gaf_' + c] + (1 - w5) * d['v5_' + c]
        O.loc[m, 'B6_' + c] = d['v6_' + c]; O.loc[m, 'C6_' + c] = w6 * d['gaf_' + c] + (1 - w6) * d['v6_' + c]
    b = smartw(s); BETA[s] = b; ww = np.clip(segs(d) @ b, 0, 1)
    for c in ST: O.loc[m, 'S6_' + c] = d['v6_' + c] + ww * (d['gaf_' + c] - d['v6_' + c])
print('\nPoids de GAF appris par profil (moyenne des 5 apprentissages ; effet ajouté à la base) :')
bm = np.mean(list(BETA.values()), 0)
for n_, b in zip(SEGN, bm): print(f'   {n_:24s} {b:+.2f}')
VERS = ['A', 'B', 'C', 'B6', 'C6', 'S6']; KG = [0, 2, 5, 10, 15, 20, 30, 40, 50, 60, 80, 100, 150, 200, 300, 500]
Q = O[O['n'] > 0]
for V in VERS:
    for s in SEAS:
        d = Q[Q['season'] != s]; m = O['season'] == s; nn = O.loc[m, 'n'].values
        for c in ST:
            y = d['r_' + c].values; b = d[V + '_' + c].values; ob = d['o_' + c].values; n = d['n'].values
            k = KG[int(np.argmin([np.average(((k * b + ob) / (k + n) - y) ** 2, weights=d['m']) for k in KG]))]
            O.loc[m, f'X{V}_' + c] = np.where(nn == 0, O.loc[m, V + '_' + c], (k * O.loc[m, V + '_' + c] + O.loc[m, 'o_' + c]) / (k + np.maximum(nn, 1e-9)))
    O['X' + V] = sum(SC[c] * O[f'X{V}_' + c] for c in ST); O['e' + V] = (O['X' + V] - O['r_fp']).abs() * O['m']
O.to_pickle('/home/claude/lab/ab6.pkl')
LAB = {'A': 'A v1+GAF', 'B': 'B v5', 'C': 'C v5+GAF', 'B6': 'B6 v6', 'C6': 'C6 v6+GAF', 'S6': 'S6 v6+GAF malin'}
R = O.groupby('n').apply(lambda d: pd.Series({LAB[V]: d['e' + V].sum() / d['m'].sum() for V in VERS}))
print('\nErreur moyenne, FP/match du reste de la saison (plus bas = mieux) :'); print(R.round(4).to_string())
Sx = O.groupby(['n', 'season']).apply(lambda d: pd.Series({V: d['e' + V].sum() / d['m'].sum() for V in VERS}))
print('\nSaisons gagnées sur 5 :'); print(Sx.groupby('n').apply(lambda d: pd.Series({'B6>B': int((d.B6 < d.B).sum()), 'B6>A': int((d.B6 < d.A).sum()), 'B6>C': int((d.B6 < d.C).sum()), 'S6>C': int((d.S6 < d.C).sum()), 'S6>C6': int((d.S6 < d.C6).sum())})).to_string())
rng = np.random.default_rng(0)
print('\nFiabilité (1000 rééchantillonnages des joueurs) :')
for n in CK:
    g = O[O['n'] == n].groupby(['season', 'pid'])[['e' + V for V in VERS] + ['m']].sum().values; res = {k: [] for k in ['B6<B', 'B6<A', 'B6<C', 'S6<C', 'S6<C6']}
    I = {V: i for i, V in enumerate(VERS)}
    for _ in range(1000):
        x = g[rng.integers(0, len(g), len(g))].sum(0)
        for k in res: a, b = k.split('<'); res[k].append(x[I[a]] < x[I[b]])
    print(f'  {n:2d} matchs : ' + ' · '.join(f'P({k}) {np.mean(v):.2f}' for k, v in res.items()))
d = O[O.n == 0]
t = d.groupby('season').apply(lambda x: pd.Series({V: x['X' + V].rank().corr(x['r_fp'].rank()) for V in VERS}))
print('\nRepêchage — corrélation de rang avant la saison :', t.mean().round(4).to_dict())
t = d.groupby('season').apply(lambda x: pd.Series({V: x.nlargest(150, 'X' + V)['r_fp'].mean() for V in VERS}))
print('Repêchage — FP/m réel des 150 premiers :', t.mean().round(3).to_dict())
