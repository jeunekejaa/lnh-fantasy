# Buts attendus maison v2.1, candidat (2026-12-22)
Source : 19 740 matchs LNH (evenements + presences ; presences absentes de l'API comblees par les rapports HTML). 1,68 M tirs non bloques.
Ordre : dl_nhl.py, fill_shifts.py, build.py, train.py (2012-2020), train_v21.py (2021-2026), post.py, export.py. Protocole et choix figes : GEL.md.

| 5 contre 5 | log loss nous / MP | AUC nous / MP | statut |
|---|---|---|---|
| 2026-27 (37 842 tirs) | 0,19794 / 0,20026 ; ecart -0,0023 [-0,0034 ; -0,0011] | 0,801 / 0,791 | presque propre (ventilations v2 deja vues) |
| 2021-2025 (441 919 tirs) | 0,19512 / 0,20696 ; ecart -0,0118 | 0,790 / 0,752 | developpement pour v2.1 |

- Avantage numerique : jusqu'en 2025-26, le xG publie par MoneyPuck contient de l'information d'apres le but (minuterie de penalite effacee ; ~46 % des buts en 5c4) : comparaison impossible. 2026-27 : +0,0022 [-0,0002 ; +0,0042], egalite ou leger retard.
- Projections (modele P, 2021-2025, ecart de deviance vs MP, maison enrichi) : buts -0,0062 [-0,0199 ; +0,0069], passes -0,0042 [-0,0152 ; +0,0071], points -0,0124 [-0,0273 ; +0,0025], 5/5 saisons pour les points. Tendance favorable, NON demontree.
- Confirmation unique de la v2 (fichiers resultats_eval_*_conf.txt et _live.txt ; v2.1 : resultats_v21.txt) : ecarts 5c5 2021-25 -0,0076, 5c5 2026 +0,0031, projections de buts -0,0028, egalite.
- Defauts : niveau 2026-27 trop bas (somme xG/buts 0,971 a 5c5) ; moyenne ; saisie LNH changee vers 2022-2023, a surveiller.
- Vraie confirmation : matchs joues apres le 2026-12-22.
Mise a jour 2026-12-23 : build.py et feat.py = v2.2 (tirs trop courts retires). Les chiffres ci-dessus sont ceux de v2.1. SHA256SUMS_GEL correspond a v2.1 (scripts dans lab/sauvegarde_v2.1/scripts_xg_v2).
