"""Moteur v2 d'avant-saison, sans analystes : régression apprise sur les autres saisons (hors échantillon), comparé à GAF."""
import sys, json; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, lab_eval as L
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
sk = L.load(); SC = L.SC; ST = list(SC)
agg = {c: (c, 'sum') for c in ST + ['toi', 'pptoi', 'tpp', 'att']}
T = sk.groupby(['season', 'pid']).agg(gp=('fp', 'size'), fp=('fp', 'sum'), grp=('grp', 'first'), team=('team', 'last'), team0=('team', 'first'), **agg).reset_index()
T['fpg'] = T['fp'] / T['gp']
bios = json.load(open('/home/claude/lab/bios.json'))
# dates de naissance manquantes (saisons avant 2021) : on prend celles qu'on a
def lag(k):
    x = T.copy(); x['season'] += k; return x.set_index(['season', 'pid'])
F = T[['season', 'pid', 'grp', 'gp', 'fpg', 'team0']].set_index(['season', 'pid'])
for k in (1, 2, 3):
    l = lag(k)
    F[f'gp{k}'] = l['gp']; F[f'fpg{k}'] = l['fpg']; F[f'toi{k}'] = l['toi'] / l['gp'] / 60; F[f'pp{k}'] = (l['pptoi'] / l['tpp']).where(l['tpp'] > 0)
    for c in ST: F[f'{c}{k}'] = l[c] / l['gp']
    F[f'att{k}'] = l['att'] / l['gp']
    if k == 1: F['team1'] = l['team']
F = F.reset_index()
F['age'] = [s - int(str(bios[str(p)])[:4]) if bios.get(str(p)) else np.nan for s, p in zip(F['season'], F['pid'])]
F['D'] = (F['grp'] == 'D').astype(int); F['moved'] = ((F['team1'].notna()) & (F['team1'] != F['team0'])).astype(float)
# NB : « a changé d'équipe » est connu avant la saison (transactions de l'été) — on prend sa 1re équipe de la saison
feat = ['D', 'age', 'moved'] + [f'{n}{k}' for k in (1, 2, 3) for n in ['gp', 'fpg', 'toi', 'pp', 'att'] + ST]
D = F[(F['season'] >= 2016) & (F['gp'] >= 20)].copy()
# même projection labo que le diagnostic (base de comparaison)
sys.path.insert(0, '/home/claude/scripts'); H = L.history(sk)
D = D.merge(H[['pid', 'season', 'h_gp'] + ['h_' + c for c in ST]], on=['pid', 'season'], how='left'); hg = D['h_gp'].fillna(0)
D['mot'] = sum(SC[c] * (D['h_' + c].fillna(0) + L.KH * D['grp'].map(lambda g: L.DEPTH[g][c])) / (hg + L.KH) for c in ST)
G = pd.read_pickle('/home/claude/lab/gafdiag.pkl')[['season', 'pid', 'gaf']]
D = D.merge(G, on=['season', 'pid'], how='left')
D['v2'] = np.nan; D['v2gaf'] = np.nan
for s in range(2016, 2026):
    tr = D['season'] != s; te = D['season'] == s
    m = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=40, loss='absolute_error', random_state=0)
    m.fit(D.loc[tr, feat], D.loc[tr, 'fpg'], sample_weight=D.loc[tr, 'gp']); D.loc[te, 'v2'] = m.predict(D.loc[te, feat])
    # v2 + GAF comme variable (pour savoir ce que GAF apporte encore), seulement là où GAF existe
    trg = tr & D['gaf'].notna(); teg = te & D['gaf'].notna()
    if teg.sum() and trg.sum() > 500:
        m2 = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=40, loss='absolute_error', random_state=0)
        m2.fit(D.loc[trg, feat + ['gaf']], D.loc[trg, 'fpg'], sample_weight=D.loc[trg, 'gp']); D.loc[teg, 'v2gaf'] = m2.predict(D.loc[teg, feat + ['gaf']])
E = D[D['gaf'].notna()].copy()
for c in ['gaf', 'mot', 'v2', 'v2gaf']: E['e_' + c] = (E[c] - E['fpg']).abs()
E['e_mix'] = (0.5 * E['gaf'] + 0.5 * E['v2'] - E['fpg']).abs()
print('joueurs comparés (projetés par GAF, 20 matchs et plus) :', len(E))
t = E.groupby('season')[['e_gaf', 'e_mot', 'e_v2', 'e_mix', 'e_v2gaf']].mean()
t.columns = ['GAF', 'moteur labo actuel', 'moteur v2 (sans GAF)', '½ GAF + ½ v2', 'v2 avec GAF en entrée']
print(t.round(3).T.to_string()); print('moyenne :', t.mean().round(3).to_dict())
print('saisons où v2 bat GAF :', int((t['moteur v2 (sans GAF)'] < t['GAF']).sum()), '/', len(t))
E['age_seg'] = pd.cut(E['age'], [0, 22, 25, 29, 50], labels=['≤22', '23-25', '26-29', '30+'])
print(E.groupby('age_seg', observed=True)[['e_gaf', 'e_v2']].mean().round(3).T.to_string())
D.to_pickle('/home/claude/lab/engine2.pkl')
