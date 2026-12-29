# Revalidation G6 et règle des ajouts (28 déc. 2026)

Tests refaits de zéro. La validation est chronologique stricte : chaque saison est réglée sur les saisons d'avant, et chaque prédiction ne voit que les matchs qui la précèdent. Une donnée manquante n'est jamais remplacée par 0. Le dépôt n'a pas été modifié.
Fichiers : `g6_reval.py` → `g6_reval.txt` ; `sim_ajouts.py` + `sim_bilan.py` → `sim_bilan.txt` (les résultats bruts sont dans `/home/claude/lab/revalidation/`).

## 1. G6 (gardiens) — verdict : ABANDONNER comme remplaçant (aucun gain sur l'app)

Cible : FP par départ sur les départs suivants de la saison. On se place après le 5ᵉ, 10ᵉ, 20ᵉ et 30ᵉ départ. Erreur = Σ m·|erreur| / Σ m, en FP par départ, où m = nombre de départs restants. IC : bootstrap par gardien, stratifié par saison.

Références, telles qu'écrites dans le code :
- **APP** : formule de `modelGoalie_` et `pjProjectGoalies_`, soit (80·base + FP saison)/(80 + matchs joués). La base vient du moteur : 3 saisons pondérées 6/3/1, ramenées vers la ligue avec 50 matchs. Pour 2021-2025, on y mélange 50 % de (GAF − 0,5).
- **K20** (redéfini) : moyenne simple des 20 derniers départs, toutes saisons confondues.
- **SAIS** : moyenne de la saison en cours.

| 2018-2025 (1887 situations, 42 112 départs) | Erreur | G6 − réf. [IC 95 %] | Saisons gagnées par G6 |
|---|---|---|---|
| G6 | 0,684 | | |
| APP | 0,684 | −0,000 [−0,028 ; +0,028] | 4/8 |
| K20 | 0,870 | −0,186 [−0,225 ; −0,144] (−21 %) | 8/8 |
| SAIS | 1,078 | −0,394 [−0,449 ; −0,339] | 8/8 |

En 2026-27 à date (131 situations, au moins 3 départs à venir) : G6 0,953, APP 0,952, K20 1,000, SAIS 1,321. Sur 2021-2025, avec GAF, l'APP fait même un peu mieux que G6 (+0,013 [−0,021 ; +0,046]).
Ce qui change par rapport à l'ancien test : le « −7 % vs K20 » dépendait de la définition de K20, qui est perdue. Avec une moyenne des 20 derniers départs, G6 gagne nettement (−21 %), mais K20 n'est pas ce que l'app utilise. Face à la vraie formule de l'app, l'écart est nul.

## 2. Règle des ajouts — verdict : GARDER la règle avec c = 1,5 ; AJUSTER « Que faire ? »

Simulation (`sim_ajouts.py`, détaillée dans son en-tête) :
- **Ligue** : 12 équipes de 21 joueurs, repêchage serpent sur des projections d'avant-saison honnêtes. Alignement de 10 attaquants, 6 défenseurs, 2 UTIL et 2 gardiens ; barème de la ligue avec le boni de tour du chapeau.
- **Règles** : alignement verrouillé avant les matchs du jour. Un ajout décidé le soir compte le lendemain. Acquisitions par semaine = nombre de jours avec au moins un match LNH ; plusieurs ajouts le même jour sont permis. Maximum 3 gardiens.
- **Projections** disponibles à la date :
  - patineurs : (40·v7c + FP)/(40 + MJ) ;
  - gardiens : la formule de l'app, multipliée par leur part des départs.
- **Constante c** : choisie sur les saisons passées seulement (2021-22 et 2022-23 simulées pour ça). c = 1,5 est choisi les 4 fois.

| 2023-24 à 2026-27 (48 équipes-saisons) | FP par saison [IC 95 %] | Saisons |
|---|---|---|
| Règle − aucun ajout | +672 [+613 ; +730] | 4/4 |
| « Que faire ? » − aucun ajout | +609 [+541 ; +679] | 4/4 |
| **Règle − « Que faire ? »** | **+63 [+28 ; +95]** | 4/4 (2024 : +124 et 2026 : +97 sont nets ; 2023 : +27 et 2025 : +3 sont nuls) |

Les autres valeurs de c, vues après coup : c0 +6, c1 +30, c2 −21, c2,5 −364 par rapport à « Que faire ? ».
Ce qui change par rapport aux anciens tests (+71, puis −10 à l'audit) : on compare maintenant au `weekPlan` actuel, et non plus à l'ancien « court ». Les vraies règles d'acquisition sont appliquées, au lieu d'un seul ajout par jour.

## Limites
- Dans la simulation, les 11 autres équipes ne font aucun ajout : les gains par rapport à « aucun ajout » sont gonflés. La comparaison règle contre « Que faire ? » reste équitable, puisque les deux ont le même bassin.
- « Que faire ? » est reproduit sous forme de `weekPlan`, plan « Meilleur mélange », poids long terme 3, recherche en faisceau, sur les mêmes projections. Éléments **non reproduits** :
  - les facteurs de match (adversaire, aréna, domicile, 2ᵉ soir) ;
  - les gardiens partants DailyFaceoff/MoneyPuck ;
  - les statuts de blessure et les dates de retour ;
  - le filtre « en panne », les listes PROTECT et AVOID, les cases blessés, le ballottage ;
  - les 3 autres plans et l'étoile ;
  - la disponibilité par joueur (0,88 fixe pour tous).
- La règle c ne touche pas aux gardiens.
- Les 12 équipes d'une même saison partagent le même bassin : l'IC global est probablement trop étroit.
- Pour l'APP gardiens, plusieurs éléments manquent : le biais `B.gk.b` (mis à 0), le GAF 2018-2020 et 2026-27, et le GSAx du moteur (γ = 0). k = 80 a été réglé à l'origine sur des saisons de ce test, ce qui peut avantager l'APP.
- Le bassin du repêchage ne compte que les joueurs qui jouent au moins un match dans la saison (légère fuite, la même pour toutes les stratégies).
