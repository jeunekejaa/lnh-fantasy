"""Volet 2 : régression symbolique (gplearn) pour buts et passes, chronologique (ajusté sur season < s, gp >= 20, poids gp).
Usage : python eq_short_eleve_sr.py <parsimonie> <saisons...>"""
import sys; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, pickle, os, time
from eq_short_eleve_feat import *
from gplearn.genetic import SymbolicRegressor
OUT = '/home/claude/lab/eq_short/eleve'
VARS = {'g': ['S_g', 'M_g', 'M_sog', 'M_att', 'M_pp', 'M_toi', 'M_a', 'a27', 'D', 'exp', 'd1_g', 'rook', 'xp1', 'car_best', 'young', 'net_pp', 'r_pp', 'gp1f', 'pre_pts', 'last_gap'],
        'a': ['S_a', 'M_a', 'M_ppp', 'M_g', 'M_pp', 'M_toi', 'M_sog', 'a27', 'D', 'exp', 'd1_a', 'rook', 'xp1', 'car_best', 'young', 'net_pp', 'r_pp', 'gp1f', 'pre_pts', 'last_gap']}
pc = float(sys.argv[1]); SEAS = [int(a) for a in sys.argv[2:]]
for s in SEAS:
    X = load(s); tr = ((X.season < s) & (X.gp >= 20)).values; te = (X.season == s).values; w = X.loc[tr, 'gp'].values.astype(float)
    F = build(X, tr); P = X.loc[te, ['season', 'pid', 'gp']].copy(); INFO = {}
    for c in ('g', 'a'):
        t0 = time.time(); y = X.loc[tr, 'y_' + c].values
        m = SymbolicRegressor(population_size=1500, generations=25, tournament_size=20, function_set=('add', 'sub', 'mul', 'div', 'sqrt'),
                              metric='mean absolute error', parsimony_coefficient=pc, p_crossover=0.7, p_subtree_mutation=0.1,
                              p_hoist_mutation=0.08, p_point_mutation=0.1, max_samples=0.7, const_range=(-1., 1.), init_depth=(2, 4),
                              feature_names=VARS[c], random_state=s, n_jobs=1)
        A = F.loc[tr, VARS[c]].values; m.fit(A, y, sample_weight=w)
        ftr = m.predict(A); b = np.polyfit(ftr, y, 1, w=np.sqrt(w))   # recalibration linéaire a + b·f (sur l'entraînement)
        P['sr_' + c] = np.clip(np.polyval(b, m.predict(F.loc[te, VARS[c]].values)), 0, None)
        INFO[c] = (str(m._program), m._program.length_, b)
        print(s, c, f'{time.time() - t0:.0f}s', 'longueur', m._program.length_, str(m._program), flush=True)
    P.to_pickle(f'{OUT}/sr{pc}_{s}.pkl'); pickle.dump(INFO, open(f'{OUT}/sr{pc}_eq_{s}.pkl', 'wb'))
