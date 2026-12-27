"""Recalcule les variables 2026 (lignes test) avec sk 2026 coupé à une date, et prédit avec les MÊMES arbres (entraînement inchangé : saisons < 2026).
Usage : variante.py AAAA-MM-JJ [nopre]"""
import os, sys, pickle, tempfile
cut = sys.argv[1]; nopre = 'nopre' in sys.argv
import pandas as pd
d = tempfile.mkdtemp(prefix='v71var_')
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); sk = sk[(sk.season < 2026) | (sk.date <= cut)]; sk.to_pickle(d + '/sk.pkl')
os.symlink('/home/claude/lab/careers.json', d + '/careers.json')
P = pd.read_csv('/home/claude/lab/pre_players.csv')
if nopre: P = P[P.y < 2026]
if os.environ.get('DROPGID'): P = P[~P.gid.isin([int(x) for x in os.environ['DROPGID'].split(',')])]
P.to_csv(d + '/pre_players.csv', index=False)
os.environ['LAB'] = d
argv0 = sys.argv[:]; exec(open('/home/claude/labo-cloud-wt/labo-cloud/audit/v71/prep.py').read())
S = pickle.load(open(os.environ.get('MODELS', '/home/claude/lab/audit_v71_models2026.pkl'), 'rb')); M, feats, fR = S['M'], S['feats'], S['fR']
s = 2026; fac = factors(s); LF = lgfeat(D, fac)[['lg1', 'ppg1']]
X = pd.concat([D, nhle(D, fac), LF], axis=1); X['lg1'] = X['lg1'].where(X['lg1'] >= 0, np.nan); X['base'] = D['base']
te = (D['season'] == s).values; Xt = X.loc[te]
R = D.loc[te, ['pid', 'base']].copy()
for c in ST: R['ps_' + c] = np.clip(M[c].predict(Xt[feats]), 0, None)
pc = sum(SC[c] * R['ps_' + c] for c in ST); R['v6c'] = .5 * M['fp'].predict(Xt[feats]) + .5 * pc
pr = R['v6c'].values.copy(); hb = R['base'].notna().values; pr[hb] = R['base'].values[hb] + M['res'].predict(Xt[fR][hb])
R['v7c'] = np.where(R['base'] >= 3.5, pr, R['v6c'])
tag = cut + ('_nopre' if nopre else '') + ('_drop' + os.environ.get('DROPGID', '') if os.environ.get('DROPGID') else ''); R.to_pickle(f'/home/claude/lab/audit_v71_var_{tag}.pkl')
ref = pd.read_pickle('/home/claude/lab/honest_v71ps_parts/2026.pkl')[['pid', 'v7c', 'ps_g']]
J = R.merge(ref, on='pid', suffixes=('', '_ref'))
print(tag, 'lignes', len(R), 'communes', len(J), '| |v7c - prod| moyen', round((J.v7c - J.v7c_ref).abs().mean(), 4), 'max', round((J.v7c - J.v7c_ref).abs().max(), 3))
c = R[R.pid == 8481540].iloc[0]; print('Caufield', {k: round(float(c[k]), 4) for k in ['v7c', 'v6c', 'ps_g', 'ps_a', 'ps_ppp', 'ps_sog', 'ps_hit', 'ps_blk']}, 'somme', round(float(sum(SC[k] * c['ps_' + k] for k in ST)), 4))
xc = Xt[R.pid.values == 8481540].iloc[0]; print('  vars', {k: (round(float(xc[k]), 3) if xc[k] == xc[k] else None) for k in ['moved', 'dep_toi', 'dep_pp', 'dep_fp', 'arr_toi', 'arr_pp', 'arr_fp', 'r_toi', 'r_pp', 'pre_gp', 'pre_pts', 'pre_sogpg', 'pre_ratio']})
