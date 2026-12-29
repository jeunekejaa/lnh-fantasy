# gardiens_A — variables d'équipe, d'adversaire et de match pour les gardiens (28 déc. 2026)

Validation chronologique stricte : saison s apprise sur 2013..s-1, choix ridge/LightGBM et régularisation faits sur s-1 (appris sur < s-1). Toutes les variables sont calculées avec des matchs de date < date prédite (départ) ou < lundi (semaine). xG = V4 hors échantillon (`lab/xg_v4/xg_<s>.parquet`). Référence = APP de `revalidation/g6_reval.py` (recalculée à l'identique : 0,6840).
Scripts : `diag.py` (→ `diag.csv`), `build.py` (variables), `g10_lot.py` (g-1.0 par match, lundis 2016-2026, `lab/gardiens_A/g10_<s>.pkl`), `model.py` (→ `model.txt`, tous les chiffres).

## 0. Pourquoi 0,95 en 2026-27 contre 0,68 ?
Surtout le **moment de la saison**. Si on coupe les saisons passées au même jour (J+84, 22 déc.), avec les mêmes situations (k moyen 9, m moyen 11), l'APP fait **0,878** (0,84 à 0,94 selon la saison), contre 0,684 sur la saison complète. Avec peu de départs à venir, la cible est beaucoup plus bruitée.
Reste +0,07 pour 2026-27 (environ 2 écarts-types d'une saison à l'autre). Une part vient du niveau de la ligue, qui baisse : 3,75 FP par départ en 2025, 3,59 en 2026. L'APP est donc biaisée de +0,25. Corriger ce biais ne retire que 0,02. Le reste ressemble à du bruit propre à la saison. Le modèle n'est pas en cause.

## 1. D'où vient l'erreur (2018-2025)
| composante | part de la variance des FP | signal / bruit par départ | oracle reste de saison |
|---|---|---|---|
| victoires (3 W) | 32 % | 2,8 % | −0,169 |
| tirs reçus (0,2 SA) | 18 % | 7,7 % (la plus stable) | — |
| buts (−1,2 GA) | 41 % | 2,7 % | −0,192 |
| tirs + buts ensemble | | | −0,292 |
| blanchissages | 9 % | 0,6 % | −0,048 |
| défaites en prolongation | 0 % | 0 % | ~0 |

Sur un départ, la part prévisible des FP n'est que de **1,7 %** (écart-type du « vrai » niveau 0,46, contre 3,5 pour un départ). Le signal vient du volume de tirs et de la victoire. Le reste est surtout du bruit, avec des blanchissages imprévisibles.
**Constat clé** : les FP réelles par départ sont **plates** selon le statut, autour de 4,25 que le gardien soit partant ou auxiliaire. L'APP, elle, va de 4,04 à 4,45 : elle sur-différencie les gardiens.

## 2-3. Modèle par départ = APP + ridge (variables d'équipe, d'adversaire, de match et p_victoire)
Variables : APP rapportée à la ligue, % d'arrêts rétréci, xGF/xGA V4, tirs, buts et victoires de l'équipe et de l'adversaire à date (rétrécis, K = 10), domicile, dos à dos, 3 en 4, déplacement, repos des deux équipes, niveau de la ligue à date, p_victoire (logistique).
Variables qui pèsent le plus, dans l'ordre : tirs de l'adversaire (+), xGF de l'adversaire (−), buts de l'adversaire (−), domicile (+), tirs accordés par l'équipe (+). L'APP est fortement ramenée vers la moyenne.

| mesure | APP | MOD | MOD − APP [IC 95 %] | saisons gagnées |
|---|---|---|---|---|
| par départ, MAE, 2018-25 | 2,858 | 2,827 | −0,031 [−0,038 ; −0,025] | 8/8 |
| par départ, MSE, 2018-25 | 12,24 | 12,06 | −0,185 [−0,232 ; −0,140] | 8/8 |
| par départ, MAE, 2026-27 | 2,686 | 2,666 | −0,021 [−0,048 ; +0,004] | 1/1 |
| reste de saison, 2018-25 | 0,684 | **0,645** | −0,039 [−0,058 ; −0,017] | 7/8 |
| reste de saison, 2026-27 | 0,952 | 0,940 | −0,012 [−0,077 ; +0,050] | 1/1 |
| semaine (Σ p g-1.0 × FP), MAE, 2018-25 | 4,446 | 4,484 | **+0,037** [+0,026 ; +0,051] | 0/8 |
| semaine, MAE, 2026-27 | 4,087 | 4,144 | +0,057 [+0,012 ; +0,104] | 0/1 |
| décision (2 actifs parmi 3), FP/semaine, 2018-25 | | | −0,027 [−0,056 ; +0,002] | 1/8 |
| décision, FP/semaine, 2026-27 | | | +0,04 [−0,05 ; +0,14] | |

Même résultat avec g-1.0 recalibré. Sur la semaine, MOD est biaisé à la hausse (+0,16 FP/semaine) : son niveau suit mal la baisse des FP dans la ligue.

## Verdict : ABANDONNER pour l'app
- Le gain par départ et sur le reste de saison est réel, mais petit : −6 % sur le reste de saison.
- Il disparaît sur la valeur de la semaine, la seule qui sert aux décisions.
- Gain pour l'équipe d'Ulysse (2 gardiens actifs) : **≈ 0 FP/semaine** (−0,03, IC [−0,06 ; 0,00]).
- La piste utile est ailleurs. La valeur d'un gardien dépend surtout de ses départs attendus (g-1.0) et du niveau de la ligue, pas de son talent ni de l'adversaire.
- Limites :
  - les spécifications (cible résiduelle, APP rapportée à la ligue) ont été corrigées après avoir vu les résultats 2018-2025 ;
  - le reste de saison utilise les départs réellement joués ;
  - pas de GAF en 2026-27.
