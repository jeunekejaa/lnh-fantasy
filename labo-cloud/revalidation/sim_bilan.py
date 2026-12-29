"""Bilan de sim_ajouts.py : c choisi sur les saisons passees seulement (2021-22 et suivantes simulees), test 2023-24 a 2026-27 (au 20 dec.)."""
import glob, json, os, numpy as np, pandas as pd
OUT = os.path.dirname(os.path.abspath(__file__)) + '/'; lines = []
def P(*a): s = ' '.join(map(str, a)); print(s); lines.append(s)
R = pd.DataFrame([json.load(open(f)) for f in glob.glob('/home/claude/lab/revalidation/sim/*.json')])
T = R.pivot_table(index=['season', 'slot'], columns='strat', values='fp'); A = R.pivot_table(index=['season', 'slot'], columns='strat', values='adds')
CS = ['c0', 'c1', 'c1.5', 'c2', 'c2.5']
P('FP moyens par equipe-saison (12 equipes ; 2026 = jusqu\'au 20 dec.) et ajouts :')
P(T.groupby('season').mean().round(1).to_string()); P(A.groupby('season').mean().round(0).to_string())
rng = np.random.default_rng(0)
def ci(x, B=4000):
    x = np.asarray(x); b = [x[rng.integers(0, len(x), len(x))].mean() for _ in range(B)]; return x.mean(), np.percentile(b, 2.5), np.percentile(b, 97.5)
rows = []
for s in (2023, 2024, 2025, 2026):
    past = T[T.index.get_level_values(0) < s]; gain = {c: (past[c] - past['none']).mean() for c in CS}; c = max(gain, key=gain.get)
    x = T.loc[s]; rows.append(pd.DataFrame({'season': s, 'c': c, 'regle': x[c], 'qf': x['qf'], 'none': x['none']}))
    P(f'\n{s} : c choisi sur < {s} = {c} (gains passes vs aucun : ' + ', '.join(f'{k} {v:+.0f}' for k, v in gain.items()) + ')')
    for a, b in (('regle', 'none'), ('qf', 'none'), ('regle', 'qf')):
        d = (x[c] if a == 'regle' else x[a]) - (x[c] if b == 'regle' else x[b]); m, lo, hi = ci(d)
        P(f'   {a} - {b} : {m:+.1f} FP [{lo:+.1f} ; {hi:+.1f}], equipes gagnees {(d > 0).sum()}/12')
Z = pd.concat(rows)
P('\nGlobal 2023-2026 (48 equipes-saisons ; IC bootstrap par equipe-saison) :')
for a, b in (('regle', 'none'), ('qf', 'none'), ('regle', 'qf')):
    d = Z[a] - Z[b]; m, lo, hi = ci(d); won = sum((g[a] - g[b]).mean() > 0 for _, g in Z.groupby('season'))
    P(f'   {a} - {b} : {m:+.1f} FP/saison [{lo:+.1f} ; {hi:+.1f}], saisons gagnees {won}/4')
P('\nToutes les constantes, 2023-2026 (a posteriori, pour info, PAS pour choisir) : ' + ', '.join(f'{c} {(T.loc[2023:][c] - T.loc[2023:]["qf"]).mean():+.1f}' for c in CS) + '  (vs qf)')
open(OUT + 'sim_bilan.txt', 'w').write('\n'.join(lines) + '\n')
