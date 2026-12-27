import glob, numpy as np, pandas as pd
R = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob('/home/claude/lab/strict_parts/*.pkl'))], ignore_index=True)
R['moy'] = R['base'].fillna(R['v6'])                  # « moyenne récente seule » (v6 pour ceux sans historique)
M = ['v5', 'v6', 'v7', 'moy']; LAB = {'v5': 'v5', 'v6': 'v6', 'v7': 'v7', 'moy': 'moy. récente'}
R['rk'] = R[R.gp1 >= 40].groupby('season')['fpg1'].rank(ascending=False); R['rk'] = R['rk'].fillna(999)
mae = lambda d, c: np.average((d[c] - d.fpg).abs(), weights=d.gp)
def table(title, groups):
    print(f'\n=== {title} ===')
    print(f'{"":30s} {"n":>5s} ' + ' '.join(f'{LAB[c]:>13s}' for c in M) + '   biais v6 / v7')
    for lab, d in groups:
        if len(d) < 20: continue
        print(f'{lab:30s} {len(d):5d} ' + ' '.join(f'{mae(d, c):13.3f}' for c in M) + f'   {(d.v6 - d.fpg).mean():+.2f} / {(d.v7 - d.fpg).mean():+.2f}')
print('saisons :', sorted(R.season.unique()), '· joueurs-saisons :', len(R))
print('\n=== A. Global (erreur moyenne en FP/match, pondérée par matchs joués) ===')
for c in M:
    e = R[c] - R.fpg
    print(f'  {LAB[c]:13s} erreur {mae(R, c):.4f} · erreur quadratique {np.sqrt(np.average(e ** 2, weights=R.gp)):.4f} · corrélation {R[c].corr(R.fpg):.4f} · biais {e.mean():+.3f}')
nc = R[R.season != 2020]; print('  sans 2020-21 : ' + ' · '.join(f'{LAB[c]} {mae(nc, c):.4f}' for c in M))
table('B. Par niveau (rang de l\'an passé)', [(f'top {a}-{b}', R[R.rk.between(a, b)]) for a, b in [(1, 5), (6, 30), (31, 100), (101, 200)]] + [('201+ ou sans rang', R[R.rk > 200])])
table('C. Par âge', [(f'{a}-{b} ans', R[R.age.between(a, b)]) for a, b in [(18, 22), (23, 25), (26, 29), (30, 33), (34, 45)]])
table('D. Par saison', [(f'{s}-{(s + 1) % 100:02d}', R[R.season == s]) for s in sorted(R.season.unique())])
jump = R.fpg1 - R[['fpg2', 'fpg3']].mean(axis=1)
table('E. Par profil', [('en progression (+0,5 an passé)', R[jump >= .5]), ('en déclin (−0,5)', R[jump <= -.5]), ('établi (60+ MJ, stable ±0,2)', R[(R.gp1 >= 60) & (jump.abs() <= .2)]),
                        ('peu d\'expérience (< 100 MJ)', R[R.car_gp.fillna(0) < 100]), ('a changé d\'équipe', R[R.moved == 1]), ('saison manquée', R[R.last_gap >= 2])])
print('\n=== Saisons gagnées (sur', R.season.nunique(), ') ===')
for a, b in [('v7', 'v6'), ('v7', 'v5'), ('v7', 'moy'), ('v6', 'v5')]:
    w = R.groupby('season').apply(lambda d: mae(d, a) < mae(d, b)); print(f'  {a} bat {LAB[b]} : {int(w.sum())}/{len(w)}')
print('\n=== Rééchantillonnage par joueur (2000 fois, tous les matchs d\'un joueur ensemble) : écart d\'erreur, IC 95 % ===')
rng = np.random.default_rng(0); G = R.groupby('pid'); keys = np.array(list(G.groups.keys())); idx = {k: v.values for k, v in G.groups.items()}
E = {c: ((R[c] - R.fpg).abs() * R.gp).values for c in M}; W = R.gp.values
for a, b in [('v7', 'v6'), ('v7', 'v5'), ('v7', 'moy'), ('v6', 'v5')]:
    diffs = []
    for _ in range(2000):
        ii = np.concatenate([idx[k] for k in rng.choice(keys, len(keys))]); diffs.append((E[a][ii].sum() - E[b][ii].sum()) / W[ii].sum())
    d = np.array(diffs); print(f'  {a} − {LAB[b]} : {d.mean():+.4f}  [{np.percentile(d, 2.5):+.4f} ; {np.percentile(d, 97.5):+.4f}]  · P({a} meilleur) = {(d < 0).mean():.3f}')
print('\n=== Repêchage ===')
for c in M:
    print(f'  {LAB[c]:13s} corrélation de rang {R.groupby("season").apply(lambda d: d[c].rank().corr(d.fpg.rank())).mean():.4f} · FP/m réels des 15 premiers {R.groupby("season").apply(lambda d: d.nlargest(15, c).fpg.mean()).mean():.3f} · des 150 premiers {R.groupby("season").apply(lambda d: d.nlargest(150, c).fpg.mean()).mean():.3f}')
R.to_pickle('/home/claude/lab/strict_all.pkl')
