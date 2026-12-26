# Références officielles — gelées le 2026-12-10 (statuts du ballottage précisés le 2026-12-11)

Aucun paramètre ci-dessous ne change pendant la période d'observation, sauf décision explicite d'Ulysse.

## Repêchage (septembre)
- Patineurs : **v7.1** (v7 + C1). C1 améliore la précision sur les recrues, mais n'a aucune valeur mesurée au repêchage.
- Gardiens : **G5**.
- Classement par projection brute. Rejetés : VORP, VONA, stratégies de risque, valeur marginale, espoirs (B2).
- Simulateur de référence : **bassin honnête** (septembre, joueurs à 0 match inclus, retraites connues exclues).
- Fourchettes : information seulement, sans effet sur le classement.

## Saison : Professeur Xavier
- k de l'app inchangés. Combinaisons de signaux, xG sur la glace et présences testés : aucun gain.

## Ballottage — statuts au 2026-12-11
| Élément | Statut |
|---|---|
| **W0P**, +66 FP par saison en C0 | **Référence historique validée** (carte « Décision W0 », journal LAB W0) |
| « Que faire ? » — Meilleurs moves, +174 FP | **Candidat expérimental prioritaire** (pas encore la référence) |
| « Que faire ? » + filtre W0 | Non retenu (coûte de 66 à 110 FP : il bloque la rotation) |
| Xavier K = 20 | Inchangé |

Aucun changement à l'app ni à la référence officielle tant que le candidat n'est pas validé.

**W0P (référence) :**
| Élément | W0P |
|---|---|
| Modèle | Xavier, K = 20 (aucun réglage) |
| Seuil | projection du joueur libre > pire patineur de la même position + 0,15 FP/match |
| Positions | attaquant contre pire attaquant, défenseur contre pire défenseur |
| Exclus | gardiens ; intouchables (côté retrait) ; Carter Hart ; joueurs blessés (non actionnables) |
| Rythme | au plus un ajout par jour, celui qui a le plus grand écart |
| Gain historique | +66 FP par saison en C0 [+26 ; +100] (C1 +103, C2 +94 ; scénarios non indépendants). Recalculé avec alignement quotidien : +65 [+26 ; +98], environ 8 ajouts, 8,7 FP par ajout |

**« Que faire ? » Meilleurs moves (candidat) :** projection Xavier × matchs au calendrier, cette semaine et la suivante ; joueur à retirer parmi les 3 plus faibles de la position.
- Labo (2016-2026, C0, alignement quotidien 10 A + 6 D + 2 UTIL) : +174 FP [+140 ; +214], 10/10 saisons, environ 129 ajouts par saison (1,4 FP par ajout). Gagner cette semaine : +185 ; Long terme : +133.
- À valider avant toute adoption, dans cet ordre :
  1. reproduire plus fidèlement le planificateur de l'app (alignement jour par jour, gardiens, objectif de duel) ;
  2. vérifier que l'avantage tient avec la limite d'acquisitions réelle (anomalie : 26 à 35 ajouts par semaine observés contre 7 lus par l'app) ;
  3. vérifier qu'il tient face à une concurrence qui fait elle aussi de la rotation de calendrier ;
  4. mesurer en victoires de duels, pas seulement en FP totaux.

Modèles A3a-G et B2 : surveillance des espoirs seulement, sans rôle dans les décisions.

## Journaux d'observation (ajout seulement)
- LAB Blessures : statuts ESPN, aux 2 h.
- LAB Transactions (+ contrôle) : toutes les transactions de la ligue, aux 2 h ; import initial de toute la saison.
- LAB W0 : recommandations quotidiennes. La 1re entrée (2026-12-10) vient de la version sans positions ; les suivantes, de W0P.

## Bilan prévu (après quelques semaines)
1. Valeur théorique : le gain simulé de W0P (+66) ; celui du candidat « Que faire ? » (+174), séparément.
2. Valeur des recommandations : FP produits par les joueurs recommandés après la recommandation, en séparant ceux restés disponibles et ceux ramassés par un adversaire.
3. Valeur réalisée : gain réel de ton équipe après les acquisitions et les remplacements, en tenant compte des limites d'ajouts.
4. « Que faire ? » : tes ajouts réels ressemblent-ils à sa rotation ? FP gagnés par ces ajouts, et la limite d'ajouts réelle (anomalie 26-35 ajouts/semaine) permet-elle environ 6 ajouts par semaine ?
