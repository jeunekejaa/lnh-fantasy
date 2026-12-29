# Effet défense sur 3 saisons — résultats (29 déc. 2026)

Cible : défense isolée (RAPM 5c5) de la saison SUIVANTE, 2020-2025, n = 3590 (dont 756 qui changent d'équipe). Chronologie stricte : la saison s est toujours prédite par des modèles entraînés sur les saisons < s.
Reproduction : revolution 0,448 (changent d'équipe 0,353), attaque 0,645 (0,603). Ce sont les chiffres de final_conf.txt. Les notes 2026-27 recalculées collent à defense_v2.json (corrélation 1,0).

## Constat clé
La note n'est PAS « surtout la saison en cours ». Ses entrées sont déjà sur 3 saisons :
- mesures de cases_v1 et de revolution_v1 : poids 1 / 0,5 / 0,25 (≈ 57/29/14 %) ;
- portrait : demi-vie de 400 jours sur 1500 jours ;
- impact isolé : RAPM multi-saisons.

## Défense (écart contre revolution, IC bootstrap par joueur)
| variante | précision | IC | saisons | chg. équipe | r équipe | biais chg. |
|---|---|---|---|---|---|---|
| revolution (carte) | 0,448 | — | — | 0,353 | 0,33 | −0,12 |
| a 66/25/9 (× temps de jeu) | 0,446 | [−0,007 ; +0,004] | 2/6 | 0,359 | 0,30 | −0,11 |
| b poids choisis sur le passé | 0,447 | [−0,003 ; +0,002] | 1/6 | 0,354 | 0,32 | −0,12 |
| c entrées sur 3 ans | 0,447 | [−0,007 ; +0,005] | 2/6 | 0,362 | 0,30 | −0,11 |
| d + RAPM retardé 1-3 ans | 0,448 | [−0,002 ; +0,002] | 2/6 | 0,355 | 0,33 | −0,12 |
| f note − 0,25-0,35 × défense de l'équipe (β choisi sur les joueurs du passé qui ont changé d'équipe) | 0,425 | [−0,032 ; −0,014] | 0/6 | **0,371** [−0,001 ; +0,033] | **0,06** | **+0,01** |
| référence : la vérité (saison suivante) | — | — | — | — | 0,16 | — |

Pour b, le passé choisit les poids (1 ; 0,1 ; 0-0,1) : presque rien de plus sur les vieilles saisons.
Attaque : même portrait. a et c perdent −0,004 (IC qui exclut 0) ; f perd −0,012, gagne +0,006 chez ceux qui changent d'équipe (non significatif) et ramène r équipe de 0,28 à 0,12.

## Verdict
- 66/25/9 : rien à gagner. Le résultat est égal ou un peu pire, parce que la mémoire de 3 ans est déjà dans la note.
- Biais d'équipe réel : la note colle 2 fois plus à l'équipe (0,33) que la vraie défense future (0,16). Chez ceux qui changent d'équipe, les joueurs qui viennent d'une équipe faible font mieux que prévu (−0,12).
- f est la seule variante qui enlève ce biais. Elle coûte 0,023 de précision globale. Elle gagne +0,018 chez ceux qui changent d'équipe, à la limite de la significativité. À garder pour une note « talent hors système » à part, pas pour la carte de prévision.

## Note 2026-27 (défenseurs ≥ 20 matchs, n = 197) : note_defense_2026-27.csv
- Hutson : 33e (70,5), 64e en 66/25/9 (59,8), 31e hors système (72,8).
- Zub : 1er dans les trois versions.

Scripts : base_calc.py, evalue.py, equipe_corr.py, note_2026.py. Résultats : resultats_*.csv et les fichiers *.log.
