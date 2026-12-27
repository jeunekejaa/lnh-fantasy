"""Volet 1 : équation élève (distillation du professeur ½ arbres + ½ ridge196), sélection pas-à-pas, K = 3,5,8,10,15.
Variantes : 'dist' = cible professeur (hors-échantillon, saisons 2016..s-1) + vrai y pour 2011-2015 ; 'dir' = cible vrai y partout."""
import sys; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, pickle, os
from eq_short_eleve_feat import *
OUT = '/home/claude/lab/eq_short/eleve'; os.makedirs(OUT, exist_ok=True)
KS = (3, 5, 8, 10, 15)
TT = teacher_table()
SEAS = [int(a) for a in sys.argv[1:]] or list(range(2016, 2027))
for s in SEAS:
    X = load(s).merge(TT, on=['season', 'pid'], how='left')
    tr = ((X.season < s) & (X.gp >= 20)).values; te = (X.season == s).values; w = X.loc[tr, 'gp'].values
    F = build(X, tr)
    P = X.loc[te, ['season', 'pid', 'gp']].copy(); EQ = {}
    for c in ST:
        C = cands(F, c)
        for var in ('dist', 'dir'):
            y = X.loc[tr, 'y_' + c].values
            if var == 'dist': y = np.where(np.isfinite(X.loc[tr, 't_' + c].values), X.loc[tr, 't_' + c].values, y)
            order = forward(C[tr], y, w, 15)
            for K in KS:
                b = wls(C.loc[tr, order[:K]].values, y, w)
                P[f'{var}{K}_{c}'] = np.clip(b[0] + C.loc[te, order[:K]].values @ b[1:], 0, None)
                EQ[(var, K, c)] = (order[:K], b)
    P.to_pickle(f'{OUT}/v1_{s}.pkl'); pickle.dump(EQ, open(f'{OUT}/v1_eq_{s}.pkl', 'wb')); print('saison', s, 'ok', flush=True)
