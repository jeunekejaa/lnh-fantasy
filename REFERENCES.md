# Références officielles — gelées le 2026-12-10

Aucun paramètre ci-dessous ne change pendant la période d'observation, sauf décision explicite d'Ulysse.

## Repêchage (septembre)
- Patineurs : **v7.1** (v7 + C1). C1 améliore la précision sur les recrues, mais n'a aucune valeur mesurée au repêchage.
- Gardiens : **G5**.
- Classement par projection brute. Rejetés : VORP, VONA, stratégies de risque, valeur marginale, espoirs (B2).
- Simulateur de référence : **bassin honnête** (septembre, joueurs à 0 match inclus, retraites connues exclues).
- Fourchettes : information seulement, sans effet sur le classement.

## Saison : Professeur Xavier
- k de l'app inchangés. Combinaisons de signaux, xG sur la glace et présences testés : aucun gain.

## Ballottage : W0P
| Élément | Référence |
|---|---|
| Modèle | Xavier, K = 20 (aucun réglage) |
| Seuil | projection du joueur libre > pire patineur de la même position + 0,15 FP/match |
| Positions | attaquant contre pire attaquant, défenseur contre pire défenseur |
| Exclus | gardiens ; intouchables (côté retrait) ; Carter Hart ; joueurs blessés (non actionnables) |
| Rythme | au plus un ajout par jour, celui qui a le plus grand écart |
| Gain historique de référence | **+66 FP par saison** en concurrence réaliste C0 [+26 ; +100] (C1 +103, C2 +94 ; scénarios non indépendants : mêmes saisons et mêmes tirages) |

Modèles A3a-G et B2 : surveillance des espoirs seulement, sans rôle dans les décisions.

## Journaux d'observation (ajout seulement)
- LAB Blessures : statuts ESPN, aux 2 h.
- LAB Transactions (+ contrôle) : toutes les transactions de la ligue, aux 2 h ; import initial de toute la saison.
- LAB W0 : recommandations quotidiennes. La 1re entrée (2026-12-10) vient de la version sans positions ; les suivantes, de W0P.

## Bilan prévu (après quelques semaines)
1. Valeur théorique : le gain simulé de W0P (ci-dessus).
2. Valeur des recommandations : FP produits par les joueurs recommandés après la recommandation, en séparant ceux restés disponibles et ceux ramassés par un adversaire.
3. Valeur réalisée : gain réel de ton équipe après les acquisitions et les remplacements, en tenant compte des limites d'ajouts.
