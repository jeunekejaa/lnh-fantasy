"""Évaluation v71xg vs référence honest_v71ps_parts (MAE pondérée par gp)."""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, '/home/claude/scripts'); import lab_eval as L
SC = L.SC; ST = list(SC)
NEW = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/lab/v71xg/parts'
sk = L.load()
Y = sk.groupby(['season', 'pid']).agg(gpY=('fp', 'size'), **{c: (c, 'sum') for c in ST}).reset_index()
for c in ST: Y['y_' + c] = Y[c] / Y['gpY']
def load(d, s): return pd.read_pickle(f'{d}/{s}.pkl')
rows = []
for s in range(2016, 2027):
    if not os.path.exists(f'{NEW}/{s}.pkl'): continue
    n = load(NEW, s); o = load('/home/claude/lab/honest_v71ps_parts', s)
    keep = ['season', 'pid', 'v7c', 'v6c'] + ['ps_' + c for c in ST] + [c for c in ['v7c_aux', 'ps_g_aux'] if c in n]
    j = o[['season', 'pid', 'gp', 'fpg', 'base', 'v7c', 'v6c'] + ['ps_' + c for c in ST]].merge(n[keep], on=['season', 'pid'], suffixes=('_o', '_n'))
    j = j.merge(Y[['season', 'pid'] + ['y_' + c for c in ST]], on=['season', 'pid'], how='left')
    rows.append(j)
J = pd.concat(rows, ignore_index=True)
def mae(e, w): return np.average(np.abs(e), weights=w)
def report(J, mingp, label, aux):
    H = J[J['gp'] >= mingp]
    print(f'\n== {label} (gp ≥ {mingp}, n={len(H)})')
    comps = [('FP/match v7c', 'v7c_o', 'v7c_n', 'fpg'), ('FP/match v6c', 'v6c_o', 'v6c_n', 'fpg')]
    if aux: comps.append(('FP v7c cible aux.', 'v7c_o', 'v7c_aux', 'fpg'))
    comps += [(c, 'ps_' + c + '_o', 'ps_' + c + '_n', 'y_' + c) for c in ST]
    if aux: comps.append(('g cible aux.', 'ps_g_o', 'ps_g_aux', 'y_g'))
    for nm, a, b, y in comps:
        mo, mn = mae(H[a] - H[y], H['gp']), mae(H[b] - H[y], H['gp'])
        print(f'{nm:20s} réf {mo:.4f}  xG {mn:.4f}  gain {100 * (mo - mn) / mo:+.2f} %')
for aux in [True]:
    T = J[J['season'] <= 2025]; aux = 'v7c_aux' in J
    report(T, 20, '2016-2025', aux)
    H = T[T['gp'] >= 20].copy(); H['eo'] = (H['v7c_o'] - H['fpg']).abs(); H['en'] = (H['v7c_n'] - H['fpg']).abs()
    if aux: H['ea'] = (H['v7c_aux'] - H['fpg']).abs()
    for col, nm in [('en', 'xG')] + ([('ea', 'xG+aux')] if aux else []):
        per = H.groupby('season').apply(lambda d: np.average(d['eo'] - d[col], weights=d['gp']))
        print(f'{nm}: saisons gagnées {int((per > 0).sum())}/{len(per)} ;', ' '.join(f'{s % 100}:{v:+.4f}' for s, v in per.items()))
        g = H.groupby('pid').apply(lambda d: pd.Series({'d': ((d['eo'] - d[col]) * d['gp']).sum(), 'w': d['gp'].sum()}))
        rng = np.random.default_rng(0); bs = []
        for _ in range(2000):
            i = rng.integers(0, len(g), len(g)); bs.append(g['d'].values[i].sum() / g['w'].values[i].sum())
        base = H['eo'].mul(H['gp']).sum() / H['gp'].sum()
        print(f'  gain MAE {g["d"].sum() / g["w"].sum():+.4f} (IC95 {np.percentile(bs, 2.5):+.4f} à {np.percentile(bs, 97.5):+.4f}) sur réf {base:.4f}')
    report(T[T['base'] >= 3.5], 20, 'vedettes base ≥ 3,5', aux)
    report(J[J['season'] == 2026], 15, '2026 (à ce jour)', aux)
