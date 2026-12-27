"""Test A / B / C : Professeur Xavier selon sa base d'avant-saison (saisons 2021-22 à 2025-26).
A = v1 (version labo : 3 saisons pondérées ramenées vers la profondeur) mélangé avec GAF
B = v5 seul (hors échantillon : chaque saison prédite par un moteur entraîné sans elle)
C = v5 mélangé avec GAF
Les poids des mélanges et les k de Professeur Xavier sont appris sur les AUTRES saisons (hors échantillon), stat par stat.
Moments : 0 (avant la saison), 5, 10, 20, 40, 60 matchs du joueur ; on prédit les FP/match du reste de sa saison (10 matchs et plus).
Professeur Xavier simplifié au cœur commun : (k × base + n × réel) ÷ (k + n), stat par stat. Les autres ajustements de l'app
(temps de glace récent, AN, apprentissage automatique) sont les mêmes pour A, B et C et ne départagent pas les versions.
"""
import sys, csv, re, unicodedata; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, lab_eval as L
ST = ['g', 'a', 'ppp', 'shp', 'sog', 'hit', 'blk']; SC = L.SC; SEAS = [2021, 2022, 2023, 2024, 2025]
def key(n):
    n = unicodedata.normalize('NFD', str(n)).encode('ascii', 'ignore').decode().lower(); n = re.sub(r'\(.*?\)', '', n); return re.sub(r'[^a-z]', '', n)
ALIAS = {'mackcelebrini': 'macklincelebrini', 'matthewboldy': 'mattboldy', 'mitchmarner': 'mitchellmarner'}
COL = dict(g='G', a='A', ppp='PPP', shp='SHP', sog='SOG', hit='HIT', blk='BLK')
def load(path, scaled):
    rows = list(csv.reader(open(path, encoding='utf-8-sig')))
    hi = next(i for i, r in enumerate(rows) if 'PLAYER' in r and 'GP' in r); h = rows[hi]; w = rows[hi - 1] if hi > 0 else None; out = {}
    for r in rows[hi + 1:]:
        d = dict(zip(h, r))
        try: gp = float(d.get('GP') or 0)
        except ValueError: continue
        if not gp or d.get('POS') == 'G' or not d.get('PLAYER'): continue
        o = {}
        for k in ST:
            v = float(d.get(COL[k]) or 0)
            if scaled: v /= float(w[h.index(COL[k])])
            o[k] = v / gp
        kk = key(d['PLAYER']); out[ALIAS.get(kk, kk)] = o
    return out
GAF = {2021: load('/home/claude/lab/gaf/gaf2122.csv', True)}
for y in (2022, 2023, 2024, 2025): GAF[y] = load(f'/home/claude/lab/gaf/gaf{y % 100:02d}{(y + 1) % 100:02d}.csv', False)

sk = L.load(); sk = sk[sk['season'].isin(SEAS + [2018, 2019, 2020])]
H = L.history(sk)
V5 = pd.read_pickle('/home/claude/lab/v5_stats.pkl')
# v5 final = moyenne B (modèle FP) et C (stat par stat) → on garde la répartition stat par stat de C, mise à l'échelle de E
for c in ST: V5['v5_' + c] = V5['s_' + c] * (V5['pE'] / V5['pC']).clip(0.5, 1.5)
G = sk[sk['season'].isin(SEAS)].sort_values(['pid', 'season', 'gameDate'])
tot = G.groupby(['season', 'pid']).agg(name=('name', 'first'), grp=('grp', 'first'), gp=('fp', 'size')).reset_index()
tot = tot[tot['gp'] >= 20].merge(H, on=['pid', 'season'], how='left').merge(V5[['season', 'pid'] + ['v5_' + c for c in ST]], on=['season', 'pid'], how='inner')
tot['k'] = tot['name'].map(key).map(lambda k: ALIAS.get(k, k))
for c in ST:
    tot['v1_' + c] = (tot['h_' + c].fillna(0) + L.KH * tot['grp'].map(lambda g: L.DEPTH[g][c])) / (tot['h_gp'].fillna(0) + L.KH)
    tot['gaf_' + c] = [GAF[s][k][c] if k in GAF[s] else np.nan for s, k in zip(tot['season'], tot['k'])]
tot = tot.dropna(subset=['gaf_g']).reset_index(drop=True)
print('joueurs-saisons (GAF + v5 + 20 MJ) :', len(tot), tot.groupby('season').size().to_dict(), flush=True)

# ---- observations : cumul des n premiers matchs et taux du reste de la saison
CK = [0, 5, 10, 20, 40, 60]
G = G.merge(tot[['season', 'pid']], on=['season', 'pid'])
G['i'] = G.groupby(['season', 'pid']).cumcount()
rows = []
for (s, p), d in G.groupby(['season', 'pid']):
    v = d[ST].values; n_all = len(v); cs = np.vstack([np.zeros(len(ST)), np.cumsum(v, 0)])
    for n in CK:
        if n_all - n < 10: continue
        rest = (cs[-1] - cs[n]) / (n_all - n)
        rows.append([s, p, n, n_all - n] + list(cs[n]) + list(rest))
O = pd.DataFrame(rows, columns=['season', 'pid', 'n', 'm'] + ['o_' + c for c in ST] + ['r_' + c for c in ST]).merge(tot, on=['season', 'pid'])
O['r_fp'] = sum(SC[c] * O['r_' + c] for c in ST)
print('situations :', len(O), O.groupby('n').size().to_dict(), flush=True)

# ---- mélanges avec GAF : poids par stat, appris sur les autres saisons (erreur de la saison complète, n = 0)
P0 = O[O['n'] == 0]
WG = np.linspace(0, 1, 21)
def mixw(s, src, c):
    d = P0[P0['season'] != s]; y = d['r_' + c].values; wt = d['m'].values
    e = [np.average((w * d['gaf_' + c] + (1 - w) * d[src + '_' + c] - y) ** 2, weights=wt) for w in WG]; return WG[int(np.argmin(e))]
for s in SEAS:
    m = O['season'] == s
    for c in ST:
        wa, wc = mixw(s, 'v1', c), mixw(s, 'v5', c)
        O.loc[m, 'A_' + c] = wa * O.loc[m, 'gaf_' + c] + (1 - wa) * O.loc[m, 'v1_' + c]
        O.loc[m, 'C_' + c] = wc * O.loc[m, 'gaf_' + c] + (1 - wc) * O.loc[m, 'v5_' + c]
        O.loc[m, 'B_' + c] = O.loc[m, 'v5_' + c]
        if c in ('g', 'a', 'sog', 'blk'): print(f'  saison {s} {c}: poids GAF dans A = {wa:.2f}, dans C = {wc:.2f}')
# ---- k de Professeur Xavier, par version et par stat, appris sur les autres saisons
KG = [0, 2, 5, 10, 15, 20, 30, 40, 50, 60, 80, 100, 150, 200, 300, 500]
Q = O[O['n'] > 0]
for V in 'ABC':
    for s in SEAS:
        d = Q[Q['season'] != s]; m = O['season'] == s
        for c in ST:
            y = d['r_' + c].values; wt = d['m'].values; b = d[V + '_' + c].values; ob = d['o_' + c].values; n = d['n'].values
            e = [np.average(((k * b + ob) / (k + n) - y) ** 2, weights=wt) for k in KG]; k = KG[int(np.argmin(e))]
            O.loc[m, f'k{V}_' + c] = k
            nn = O.loc[m, 'n'].values
            O.loc[m, f'X{V}_' + c] = np.where(nn == 0, O.loc[m, V + '_' + c], (k * O.loc[m, V + '_' + c] + O.loc[m, 'o_' + c]) / (k + np.maximum(nn, 1e-9)))
    O['X' + V] = sum(SC[c] * O[f'X{V}_' + c] for c in ST)
print('k moyens appris :', {V: {c: round(O[f'k{V}_' + c].mean()) for c in ST} for V in 'ABC'}, flush=True)
O.to_pickle('/home/claude/lab/ab_test.pkl')

# ---- résultats
def mae(d, V): return np.average((d['X' + V] - d['r_fp']).abs(), weights=d['m'])
R = O.groupby('n').apply(lambda d: pd.Series({'situations': len(d), 'A (v1+GAF)': mae(d, 'A'), 'B (v5)': mae(d, 'B'), 'C (v5+GAF)': mae(d, 'C')}))
print('\nErreur moyenne sur les FP/match du reste de la saison (pondérée par matchs restants ; plus bas = mieux)'); print(R.round(4).to_string())
S = O.groupby(['n', 'season']).apply(lambda d: pd.Series({V: mae(d, V) for V in 'ABC'}))
print('\nSaisons gagnées (sur 5) :'); print(S.groupby('n').apply(lambda d: pd.Series({'B bat A': int((d['B'] < d['A']).sum()), 'C bat A': int((d['C'] < d['A']).sum()), 'C bat B': int((d['C'] < d['B']).sum())})).to_string())
# bootstrap par joueur (les situations d'un même joueur-saison restent ensemble)
rng = np.random.default_rng(0); keys = O[['season', 'pid']].drop_duplicates().values
idx = {tuple(k): g.index.values for k, g in O.groupby(['season', 'pid'])}
O['eA'] = (O['XA'] - O['r_fp']).abs() * O['m']; O['eB'] = (O['XB'] - O['r_fp']).abs() * O['m']; O['eC'] = (O['XC'] - O['r_fp']).abs() * O['m']
print('\nFiabilité (rééchantillonnage des joueurs, 1000 fois) : P(B meilleur que A), P(C meilleur que B)')
for n in CK:
    d = O[O['n'] == n]; g = d.groupby(['season', 'pid'])[['eA', 'eB', 'eC', 'm']].sum().values
    bb = []; cc = []
    for _ in range(1000):
        x = g[rng.integers(0, len(g), len(g))].sum(0); bb.append(x[1] < x[0]); cc.append(x[2] < x[1])
    print(f'  {n:2d} matchs : P(B<A) = {np.mean(bb):.2f} · P(C<B) = {np.mean(cc):.2f}')
