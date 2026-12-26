"""Moteur v3 d'avant-saison sans analystes : v2 + parcours hors LNH (équivalents LNH appris), repêchage, taille, âge exact."""
import sys, json; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
D = pd.read_pickle('/home/claude/lab/engine2.pkl')
C = json.load(open('/home/claude/lab/careers.json')); R = pd.read_pickle('/home/claude/lab/career_rows.pkl')
nhl = R[R['lg'] == 'NHL'].set_index(['pid', 'y'])
def factors(excl):
    x = R[(R['lg'] != 'NHL') & (R['gp'] >= 15)].copy(); x['k'] = list(zip(x['pid'], x['y'] + 1))
    x = x[np.array([k in nhl.index for k in x['k']]) & (x['y'] + 1 != excl).values].copy()
    x['n_gp'] = [nhl.loc[k, 'gp'] for k in x['k']]; x['n_p'] = [nhl.loc[k, 'g'] + nhl.loc[k, 'a'] for k in x['k']]; x['n_g'] = [nhl.loc[k, 'g'] for k in x['k']]
    x = x[x['n_gp'] >= 20]; out = {}
    for lg, d in x.groupby('lg'):
        if len(d) >= 25: out[lg] = ((d['n_p'] / d['n_gp']).sum() / ((d['g'] + d['a']) / d['gp']).sum(), (d['n_g'] / d['n_gp']).sum() / (d['g'] / d['gp']).clip(lower=0.01).sum())
    return out
X = R[R['lg'] != 'NHL']
def feats(F):
    keyed = {}
    for (p, y), d in X.groupby(['pid', 'y']): keyed[(p, y)] = d[['lg', 'gp', 'g', 'a']].values
    rows = []
    for p, s in zip(D['pid'], D['season']):
        r = {}
        for k in (1, 2):
            v = keyed.get((p, s - k)); gp = pts = gl = 0
            if v is not None:
                for lg, g_, g, a in v:
                    fp, fg = F.get(lg, (0.2, 0.2)); gp += g_; pts += (g + a) * fp; gl += g * fg
            r[f'xgp{k}'] = gp; r[f'xp{k}'] = pts / gp if gp >= 10 else np.nan; r[f'xg{k}'] = gl / gp if gp >= 10 else np.nan
        c = C.get(str(p), {}); r['pick'] = c.get('pick') or np.nan; r['dyrs'] = s - c['dy'] if c.get('dy') else np.nan
        r['h'] = c.get('h') or np.nan; r['wt'] = c.get('w') or np.nan
        r['age2'] = (s - int(c['b'][:4]) + (0 if c['b'][5:7] < '09' else -1)) if c.get('b') else np.nan
        rows.append(r)
    return pd.DataFrame(rows, index=D.index)
base = [c for c in D.columns if c in ['D', 'age', 'moved'] or (c[-1] in '123' and c[:-1] in ['gp', 'fpg', 'toi', 'pp', 'att', 'g', 'a', 'ppp', 'shp', 'sog', 'hit', 'blk'])]
P = lambda: HistGradientBoostingRegressor(max_iter=400, learning_rate=0.04, max_leaf_nodes=15, min_samples_leaf=40, loss='absolute_error', random_state=0)
D['v3'] = np.nan; D['v3b'] = np.nan
for s in range(2016, 2026):
    F = factors(s); Z = feats(F)
    extra = ['xgp1', 'xp1', 'xg1', 'xgp2', 'xp2', 'xg2', 'h', 'wt', 'age2', 'dyrs']
    A = pd.concat([D[base], Z[extra]], axis=1); A2 = pd.concat([A, Z[['pick']]], axis=1)
    tr = D['season'] != s; te = D['season'] == s
    m = P(); m.fit(A[tr], D.loc[tr, 'fpg'], sample_weight=D.loc[tr, 'gp']); D.loc[te, 'v3'] = m.predict(A[te])
    m = P(); m.fit(A2[tr], D.loc[tr, 'fpg'], sample_weight=D.loc[tr, 'gp']); D.loc[te, 'v3b'] = m.predict(A2[te])
    print('saison', s, 'faite', flush=True)
E = D[D['gaf'].notna()].copy()
for c in ['gaf', 'v2', 'v3', 'v3b']: E['e_' + c] = (E[c] - E['fpg']).abs()
E['e_mix'] = (0.5 * E['gaf'] + 0.5 * E['v3b'] - E['fpg']).abs()
t = E.groupby('season')[['e_gaf', 'e_v2', 'e_v3', 'e_v3b', 'e_mix']].mean(); t.columns = ['GAF', 'v2', 'v3 (+ parcours hors LNH)', 'v3 + rang au repêchage', '½ GAF + ½ v3']
print(t.round(3).T.to_string()); print('moyenne', t.mean().round(4).to_dict())
for c in t.columns[1:4]: print(f'  {c} bat GAF : {int((t[c] < t["GAF"]).sum())}/5')
E['age_seg'] = pd.cut(E['age2'] if 'age2' in E else E['age'], [0, 22, 25, 29, 50], labels=['≤22', '23-25', '26-29', '30+'])
E['age_seg'] = pd.cut(E['age'], [0, 22, 25, 29, 50], labels=['≤22', '23-25', '26-29', '30+'])
print(E.groupby('age_seg', observed=True)[['e_gaf', 'e_v2', 'e_v3', 'e_v3b']].mean().round(3).T.to_string())
D.to_pickle('/home/claude/lab/engine3.pkl')
