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


## Composantes de Xavier présentes dans le code (inventaire du 2026-12-18)
La référence gelée au 2026-12-10 = Xavier tel qu'il était dans l'app ce jour-là, avec TOUTES les composantes ci-dessous.
Aucune n'a changé depuis. Preuve disponible pour chacune (et ce qui manque) :

| Composante | Où | Joueurs touchés (18 déc.) | Preuve documentée | Statut |
|---|---|---|---|---|
| Mélange saison/base, K=20 | modelSkater_ | tous | labo, plusieurs saisons | validé |
| Correction par arbres (ML_W) | MlModel.gs | 740, ±5 % | 5 saisons avec analystes, saison prédite sans elle : +0,0016 à +0,0020 FP/m, 5/5 | validé, gain minuscule |
| Rôle en AN (3 derniers matchs + saison) | ROLES, ppR | 515 | labo 2026-11, 10 saisons hors échantillon : +0,0094 FP²/m (avec TJ 3 matchs), 10/10 | validé |
| Temps de jeu des 3 derniers matchs, puissance 0,3 | ROLES, rt | 511 | même test que ci-dessus (ensemble) ; pas de test séparé | validé ensemble seulement |
| TJ des 30 derniers jours, puissance 0,25 | APP.L30B | variable | labo 5 saisons avec analystes : +0,0010 FP/m, 4/5 | faible |
| Compagnons de trio, coef 0,1 (±10 %) | LINEQ | 482, jusqu'à ±7 % | backtest de l'app 2025-26 SEULEMENT (une saison) ; le labo de déc. (coéquipiers reconstruits des présences, plusieurs saisons) n'a trouvé aucun gain | **à revalider — contradiction** |
| Correction selon la tendance (FN.mult / FN.bias) | B.final | 0 (inactive) | backtest de l'app, 4 dates de 2025-26 | inactive |

À faire après l'audit du 2027-01-03 : tester chaque composante séparément puis ensemble, sur les mêmes dates et joueurs, hors échantillon
sur plusieurs saisons ; priorité aux compagnons de trio (seule composante active dont la preuve se limite à une saison et contredit le labo).

## Autres décisions du 2026-12-18
- Gardiens, départs au lieu de matchs joués (audit externe, point 6) : labo 2016-2025, coupe à 20 et 40 matchs d'équipe :
  erreur 0,797 contre 0,787 (20 matchs, départs perdent 8/10 saisons) et 0,764 = 0,764 (40 matchs). Léger mieux pour les gardiens avec relèves,
  pire dans l'ensemble. **Non retenu** : l'app garde les matchs joués.
- Force par semaine de la simulation : vrai calendrier jour par jour (labo semaines 4-10 de la ligue, effectif du lundi :
  corrélation 0,43 contre 0,33, erreur 18,7 contre 20,0 FP, duels 60 % contre 48 %, n = 42). **Retenu** (simulation seulement, ni Xavier, ni W0P, ni « Que faire ? »).
- Dates des périodes ESPN vérifiées chez ESPN : période 19 = 1er-14 févr. (2 semaines) ; séries 24-26 = 15 mars-4 avril 2027.
- Disponibilité individuelle (availFor_) dans la force future : non testée (pas d'historique des statuts avant le journal LAB Blessures) ; inchangé.

## Passes principales (A1) contre secondaires (A2) — testé le 2026-12-20, NON retenu
Données HockeyStats (abonnement d'Ulysse), 2016-17 à 2025-26, toutes situations ; fichier du labo lab/hockeystats/a1a2_2016-2027.csv (SHA256SUMS).
- En saison (stats au 15 déc. + saison précédente → FP/match du reste de la saison), validation chronologique 2018-19 à 2025-26 :
  attaquants 0,3523 (A ensemble) contre 0,3522 (A1/A2 séparés), 5/8 saisons ; défenseurs 0,2842 contre 0,2866, 3/8. Aucun gain.
- Avant-saison (2 saisons précédentes → saison suivante), 2019-20 à 2025-26 : attaquants 0,3584 contre 0,3580 (5/7), défenseurs 0,2816 contre 0,2818 (3/7). Aucun gain.
- Les passes secondaires de la saison précédente valent moins (coef. 0,48 contre 0,81 pour les attaquants), mais une fois les tirs, les chances de marquer (ixG)
  et le temps de jeu dans le modèle, les séparer n'apporte rien. Modèles simplifiés (FP sans points AN/DN), pas Xavier ni v7.1 exacts.
