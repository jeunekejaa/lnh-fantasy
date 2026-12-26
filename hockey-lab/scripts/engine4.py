"""Moteur v3 d'avant-saison sans analystes : v2 + parcours hors LNH (équivalents LNH appris), repêchage, taille, âge exact."""
import sys, json; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
D = pd.read_pickle('/home/claude/lab/engine3.pkl')
PR = pd.read_csv('/home/claude/lab/pre_players.csv'); PR = PR[PR['toi'] > 0]
PA = PR.groupby(['y', 'pid']).agg(pre_gp=('toi', 'size'), pre_toi=('toi', 'mean'), pre_g=('g', 'sum'), pre_a=('a', 'sum'), pre_sog=('sog', 'sum')).reset_index()
PA['pre_pts'] = (PA['pre_g'] + PA['pre_a']) / PA['pre_gp']; PA['pre_sogpg'] = PA['pre_sog'] / PA['pre_gp']; PA['pre_toi'] /= 60
PA = PA.rename(columns={'y': 'season'})
D = D.drop(columns=[c for c in D.columns if c.startswith('pre_') or c in ('v4',)]).merge(PA[['season', 'pid', 'pre_gp', 'pre_toi', 'pre_pts', 'pre_sogpg']], on=['season', 'pid'], how='left')
D['pre_ratio'] = D['pre_toi'] / D['toi1']
print('couverture préparatoire', round(D['pre_gp'].notna().mean(), 3), 'saisons', sorted(D.loc[D['pre_gp'].notna(), 'season'].unique()))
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
D['v4'] = np.nan; PRE = ['pre_gp', 'pre_toi', 'pre_pts', 'pre_sogpg', 'pre_ratio']; SEAS = [x for x in range(2016, 2026) if x != 2020]
for s in SEAS:
    F = factors(s); Z = feats(F)
    extra = ['xgp1', 'xp1', 'xg1', 'xgp2', 'xp2', 'xg2', 'h', 'wt', 'age2', 'dyrs']
    A = pd.concat([D[base], Z[extra]], axis=1); A2 = pd.concat([A, Z[['pick']]], axis=1)
    tr = D['season'] != s; te = D['season'] == s
    A4 = pd.concat([A2, D[PRE]], axis=1); tr = tr & (D['season'] != 2020)
    m = P(); m.fit(A4[tr], D.loc[tr, 'fpg'], sample_weight=D.loc[tr, 'gp']); D.loc[te, 'v4'] = m.predict(A4[te])
    print('saison', s, 'faite', flush=True)
E = D[D['gaf'].notna()].copy(); E['mix'] = 0.5 * E['gaf'] + 0.5 * E['v4']
cols = {'gaf': 'GAF', 'v3b': 'v3', 'v4': 'v4 (+ préparatoire)', 'mix': '½ GAF + ½ v4'}
lvl = lambda d, k: ((d[k] - (d[k] - d['fpg']).mean()) - d['fpg']).abs().mean()
print('erreur (niveau de saison corrigé) :'); t = E.groupby('season').apply(lambda d: pd.Series({v: lvl(d, k) for k, v in cols.items()})); print(t.round(3).T.to_string()); print('moyenne', t.mean().round(4).to_dict())
print('erreur brute :'); t0 = E.groupby('season').apply(lambda d: pd.Series({v: (d[k] - d['fpg']).abs().mean() for k, v in cols.items()})); print(t0.round(3).T.to_string()); print('moyenne', t0.mean().round(4).to_dict())
t2 = E.groupby('season').apply(lambda d: pd.Series({v: d[k].rank().corr(d['fpg'].rank()) for k, v in cols.items()})); print('corrélation de rang :'); print(t2.round(3).T.to_string()); print('moyenne', t2.mean().round(4).to_dict())
for c in ['v3', 'v4 (+ préparatoire)']: print(f'  {c} bat GAF (classement) : {int((t2[c] > t2["GAF"]).sum())}/5 · (erreur corrigée) : {int((t[c] < t["GAF"]).sum())}/5')
# sur toutes les saisons (pas seulement là où GAF existe) : v4 vs v3
A = D[D['season'].isin(SEAS)]; print('toutes saisons, erreur brute v3 → v4 :', round((A['v3b'] - A['fpg']).abs().mean(), 4), '→', round((A['v4'] - A['fpg']).abs().mean(), 4), '· saisons gagnées', int((A.groupby('season').apply(lambda d: (d['v4'] - d['fpg']).abs().mean() < (d['v3b'] - d['fpg']).abs().mean())).sum()), '/', len(SEAS))
seg = pd.cut(E['toi'] / E['gp'] / 60 / E['toi1'] - 1, [-9, -0.15, -0.05, 0.05, 0.15, 9], labels=['TJ −15 %+', '−15/−5', 'stable', '+5/+15', '+15 %+'])
print(E.groupby(seg, observed=True).apply(lambda d: pd.Series({v: (d[k] - d['fpg']).abs().mean() for k, v in cols.items()})).round(3).to_string())
D.to_pickle('/home/claude/lab/engine4.pkl')
