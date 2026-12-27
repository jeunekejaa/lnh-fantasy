"""Effet de la correction des 127 matchs sur le xG V4 (prédictions hors échantillon brutes, colonne xg) : avec (chaîne), sans, causale.
2019-20 et 2020-21 : modèles train.py ; 2021-22 : train_v21.py (appris sur des saisons qui contiennent les matchs corrigés)."""
import json, numpy as np, pandas as pd
G = set(json.load(open('/home/claude/lab/xg_v4/situation_corrigee.json')))
V = {'chaine': '/home/claude/lab/xg_v4/', 'avec': '/home/claude/lab_audit_gx_avec/xg_v4/', 'sans': '/home/claude/lab_audit_gx/xg_v4/', 'causale': '/home/claude/lab_audit_gx_causal/xg_v4/'}
ll = lambda p, y: -np.where(y == 1, np.log(np.clip(p, 1e-6, 1)), np.log(np.clip(1 - p, 1e-6, 1)))
rng = np.random.default_rng(0)
def ci(d, g):
    u, i = np.unique(g, return_inverse=True); S, N = np.bincount(i, d), np.bincount(i)
    b = [S[j].sum() / N[j].sum() for j in (rng.integers(0, len(S), len(S)) for _ in range(500))]; return np.percentile(b, [2.5, 97.5])
out = []
for y in (2019, 2020, 2021):
    X = {k: pd.read_parquet(v + f'xg_{y}.parquet', columns=['game', 'per', 't', 'shooter', 'X', 'Y', 'goal', 'sk_for', 'sk_ag', 'en', 'own_en', 'xg']).sort_values(['game', 'per', 't', 'shooter', 'X', 'Y', 'goal'], kind='stable').reset_index(drop=True) for k, v in V.items()}
    base = X['avec']; assert all(len(x) == len(base) and (x.goal.values == base.goal.values).all() for x in X.values())
    for lab, m in (('matchs corrigés', base.game.isin(G).values), ('autres matchs', ~base.game.isin(G).values)):
        if m.sum() == 0: continue
        y_ = base.goal.values[m]; L = {k: ll(x.xg.values[m], y_) for k, x in X.items()}
        line = f'{y} {lab:16s} n={m.sum():6d} buts={int(y_.sum()):4d} | LL chaine {L["chaine"].mean():.5f} avec {L["avec"].mean():.5f} sans {L["sans"].mean():.5f} causale {L["causale"].mean():.5f}'
        for a, b in (('chaine', 'avec'), ('avec', 'sans'), ('avec', 'causale'), ('causale', 'sans')):
            d = L[a] - L[b]; lo, hi = ci(d, base.game.values[m]); line += f' | {a}-{b} {d.mean()*1e3:+.2f} [{lo*1e3:+.2f};{hi*1e3:+.2f}]e-3'
        line += ' | somme xG/buts ' + ' '.join(f'{k} {x.xg.values[m].sum() / y_.sum():.3f}' for k, x in X.items())
        out.append(line)
    # buts seulement, matchs corrigés : la correction actuelle donne-t-elle un xG plus haut aux buts qu'aux non-buts (signe de fuite) ?
    m = base.game.isin(G).values
    if m.sum():
        for k, x in X.items():
            out.append(f'   {y} {k:8s} matchs corrigés : xG moyen buts {x.xg.values[m & (base.goal.values == 1)].mean():.4f} · non-buts {x.xg.values[m & (base.goal.values == 0)].mean():.4f}')
print('\n'.join(out)); open('/home/claude/labo-cloud-wt/labo-cloud/audit/gardiens_xg_ajouts/xg_fix_compare.txt', 'w').write('\n'.join(out) + '\n')
