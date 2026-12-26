import glob, pickle, numpy as np, pandas as pd
R = pd.DataFrame([r for f in glob.glob('/home/claude/lab/tx/wgrid_1.5_*.pkl') for r in pickle.load(open(f, 'rb'))])
P = R.pivot_table(index=['season', 'slot'], columns='strat', values='fp'); G = P.sub(P['W-1'], axis=0).drop(columns='W-1')
A = R.pivot_table(index=['season', 'slot'], columns='strat', values='adds')
REF = 'X:0.15:20:0:3'; NAMES = {REF: 'W0 actuel', 'X:0.15:20:0.3:3': 'W0 réactif', 'X:0:16.7:0:3': 'W0 agressif'}
print(f'saisons : {sorted(R.season.unique())} · {len(P)} saisons-équipes · scénario C0\n')
print('=== Les trois variantes demandées (toutes saisons — à titre descriptif, pas une sélection) ===')
for k, n in NAMES.items(): print(f'  {n:12s} gain moyen {G[k].mean():+6.1f} FP · ajouts {A[k].mean():5.1f} · vs W0 actuel {(G[k] - G[REF]).mean():+6.1f}')
print('\n=== Validation chronologique imbriquée : pour la saison t, réglage choisi sur les saisons < t (au moins 2), jugé sur t ===')
seasons = sorted(R.season.unique()); rows = []
for t in seasons:
    past = [s for s in seasons if s < t]
    if len(past) < 2: continue
    m = G[G.index.get_level_values(0).isin(past)].mean()
    # garde-fou : on n'accepte un réglage plus ajouteur que la référence que s'il gagne d'au moins 5 FP en moyenne sur le passé
    best = m.idxmax() if m.max() > m[REF] + 5 else REF
    cur = G[G.index.get_level_values(0) == t]
    rows.append(dict(t=t, choix=best, gain_choix=cur[best].mean(), gain_ref=cur[REF].mean(), ajouts_choix=A.loc[t][best].mean(), ajouts_ref=A.loc[t][REF].mean()))
O = pd.DataFrame(rows); O['écart'] = O.gain_choix - O.gain_ref
print(O.round(1).to_string(index=False))
rng = np.random.default_rng(0); d = O['écart'].values
bs = [rng.choice(d, len(d)).mean() for _ in range(5000)]
print(f'\nhors échantillon ({len(O)} saisons) : réglage choisi − W0 actuel = {d.mean():+.1f} FP [IC {np.percentile(bs, 2.5):+.1f} ; {np.percentile(bs, 97.5):+.1f}] · saisons gagnées {int((d > 0).sum())}/{len(d)}, égales {int((d == 0).sum())}')
print('\n=== Par position de repêchage (réglage le plus souvent choisi vs W0 actuel, saisons hors échantillon) ===')
top = O.choix.mode()[0]
for sl in (0, 5, 11):
    x = G[(G.index.get_level_values(1) == sl) & G.index.get_level_values(0).isin(O.t)]
    print(f'  position {sl + 1:2d} : {top} {x[top].mean():+.1f} · W0 actuel {x[REF].mean():+.1f}')
print('\n=== Sensibilité de chaque levier (moyenne toutes saisons, autres leviers à la référence) ===')
for lab, keys in [('marge', [f'X:{m}:20:0:3' for m in (0, .1, .15, .25, .4)]), ('K (poids observé)', [f'X:0.15:{k}:0:3' for k in (20, 18.2, 16.7)]),
                  ('réactivité', [f'X:0.15:20:{a}:3' for a in (0, .15, .3)]), ('matchs minimum', ['X:0.15:20:0:3', 'X:0.15:20:0:5', 'X:0.15:20:0:7'])]:
    print(f'  {lab:18s}', ' · '.join(f'{k.split(":", 1)[1]} {G[k].mean():+.0f} ({A[k].mean():.0f} ajouts)' for k in keys))
