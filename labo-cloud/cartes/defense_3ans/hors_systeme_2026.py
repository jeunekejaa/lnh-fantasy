"""Note « talent hors système » 2026-27 (défense), pour TOUS les patineurs ayant une carte : défenseurs ET attaquants.
Même calcul que note_2026.py (variante f : note de défense moins 0,25-0,35 x défense de l'équipe, poids choisi sur le passé),
même échelle 0-100 (textes.echelle : 0 = plus bas du groupe, 50 = moyenne, 100 = plus haut ; jamais de centiles), même filtre (>= 20 matchs),
rang dans le groupe (D ou A). Sortie : note_hors_systeme_2026-27.csv. Vérifie que les défenseurs collent à note_defense_2026-27.csv."""
import json, sys, pathlib, numpy as np, pandas as pd
ICI = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, '/home/claude/hl/cases_v1'); from textes import echelle
o = pd.read_parquet(ICI / 'preds_mix.parquet'); D = pd.read_parquet('/home/claude/hl/lab/talent_v1/portrait.parquet'); o['gp'] = D.gp.values
nm = pd.read_csv('/home/claude/hl/donnees_xg/joueurs.csv', encoding='utf-8-sig').drop_duplicates('pid', keep='last').set_index('pid').joueur
J2 = json.load(open('/home/claude/hl/lab/revolution_v1/synthese/defense_v2.json'))['joueurs']
T = []
for d in (1, 0):
    z = o[(o.season == 2026) & (o.isD == d) & (o.gp >= 20)].copy(); g = pd.Series(1, z.index)
    z['note_rev'] = echelle(-z.rev_defense, g); z['note_hors_sys'] = echelle(-z.f_defense, g)
    z['rang_hors_sys'] = (-z.f_defense).rank(ascending=False, method='min').astype(int); z['n_groupe'] = len(z)
    z['carte_v2'] = [J2.get(str(p), {}).get('note', np.nan) for p in z.pid]; z['rang_v2'] = [J2.get(str(p), {}).get('rang', np.nan) for p in z.pid]
    print('isD', d, 'n', len(z), '| corr note rev vs carte v2', round(z.note_rev.corr(z.carte_v2), 4), '| ecart max', round((z.note_rev - z.carte_v2).abs().max(), 3),
          '| manquants v2', int(z.carte_v2.isna().sum()))
    assert z.carte_v2.notna().all() and z.note_rev.corr(z.carte_v2) > 0.999, 'preds_mix.parquet ne colle plus a defense_v2.json : refaire base_calc.py + evalue.py'
    T.append(z)
z = pd.concat(T); z['joueur'] = z.pid.map(nm); z['isD'] = z.isD.astype(int)
C = ['pid', 'joueur', 'isD', 'team', 'carte_v2', 'rang_v2', 'note_hors_sys', 'rang_hors_sys', 'n_groupe']
z = z[C].sort_values(['isD', 'rang_hors_sys'], ascending=[False, True]); z['note_hors_sys'] = z.note_hors_sys.round(1)
ref = pd.read_csv(ICI / 'note_defense_2026-27.csv', encoding='utf-8-sig').set_index('pid'); zd = z[z.isD == 1].set_index('pid')
same = len(ref) == len(zd) and (ref.note_hors_sys - zd.note_hors_sys.reindex(ref.index)).abs().max() < 1e-9 and (ref.rang_hors_sys == zd.rang_hors_sys.reindex(ref.index)).all()
print('defenseurs identiques a note_defense_2026-27.csv (test du 29 dec.) :', 'OK' if same else 'NON (normal si les donnees ont change depuis)')
print(z[z.pid.isin([8482245, 8483457])].to_string(index=False)); print(z[z.isD == 0].head(10).to_string(index=False))
z.to_csv(ICI / 'note_hors_systeme_2026-27.csv', index=False, encoding='utf-8-sig')
