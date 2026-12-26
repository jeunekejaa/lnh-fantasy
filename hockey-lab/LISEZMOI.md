# Labo hockey : modèles, preuves et cartes
Copie publique du labo, pour les agents qui travaillent sur l'app. Réponds en français, simplement.

## Où regarder d'abord
| Besoin | Fichier |
|---|---|
| Notes des joueurs, 0 à 100, 2026-27 | `donnees_xg/valeur_globale_2026-27.csv` (`ov`, `ov_att`, `ov_def`, buts par 84 matchs) |
| Les 7 cases d'une carte | `donnees_xg/cases_2026-27.csv` |
| Projections de fin de saison | `donnees_xg/projection_2026-27.csv` |
| Gardiens et équipes | `donnees_xg/gardiens_2026-27.csv`, `donnees_xg/equipes_2026-27.csv` |
| Nouvelle défense, avec explications | `lab_essentiel/revolution_v1/synthese/defense_v2.json`, `revolution_v1/README.md` |
| Cartes HTML déjà faites | `fiches_v1/*.html` |

Notes : 100 = le meilleur de sa position, 50 = la moyenne, 0 = le dernier. Matchs jusqu'au 21 décembre 2026.

## Règles
- Tout changement de modèle : choix sur les vieilles saisons, gel, puis **une seule** lecture de confirmation. Comparaisons appariées, intervalles groupés.
- Toute nouvelle idée passe par `revolution_v1/banc.py` (2020 et après verrouillé).
- **Gel d'observation jusqu'à l'audit du 3 janvier 2027** : aucun changement aux paramètres de Xavier, W0P ou « Que faire ? ». Ces notes ne sont pas branchées dans l'app.
- Une donnée absente n'est jamais une valeur nulle.

## Ce qui n'est pas ici
- Les gros fichiers (environ 5 Go : matchs bruts, tirs, présences). Ils se rebâtissent, voir `DEMARRAGE.md`. Sans eux, les scripts ne tournent pas.
- Les cotes achetées, les données de HockeyStats, les archives de la ligue fantasy et les adresses de l'app.
- `lab_essentiel/` : petits fichiers à remettre dans `lab/`.
## État des modèles (22 déc. 2026) — tous « candidats », aucun validé prospectivement
Archives dans `archives/` (chaque dossier : README, scripts, résultats, SHA256SUMS ; les prédictions .pkl sont restées dans le cloud).
- **match_v1.1** (référence) et **match_v2_candidat.1** (V2.1 = V1 + force de l'alignement attendu) : V2.1 bat V1 (−0,0008 Brier) mais reste derrière les cotes de fermeture (+0,0015 [+0,0006 ; +0,0025]). Note : les archives match_v1 et match_v2_candidat sont INVALIDES (fusillades mal étiquetées).
- **match_v2.2_11h** : gardien probable sans annonce ; mélange pondéré ≈ V2.1. Le gardien vaut très peu dans notre modèle.
- **scores_D_candidat** : Poisson + prime aux égalités + filet désert (2 transferts). Bon sur les scores exacts ; défaut : totaux surestimés.
- **simulateur_v1_candidat** : classement + séries, incertitude de force σ=0,2 ; qualification validée ; finale/Coupe non démontrées. Limites : départages tête-à-tête et différentiel tirés au hasard ; ROW 2016-2018 approximé.
- **joueurs_P_candidat** (production par match), **joueurs_D_candidat** (disponibilité, D2 ; « D2 complet » = challenger), **joueurs_PxD_candidat** (fourchettes à 73 % au lieu de 80 % ; sous-estimation liée au niveau de marque de la ligue).
- **prochain_match_candidat** : but / passe / point, très bien calibré.
- **trophees_candidat** : Art Ross / Rocket Richard, meilleur que le rythme actuel, peu de cas.
- **xg_maison_v1_candidat** : nos propres buts attendus (événements + présences LNH 2010-2026). Confirmation 2021-2025 sur 563 360 tirs : log loss 0,2210 vs MoneyPuck 0,2165 (+0,0044), AUC 0,776 vs 0,787. Avec le même avantage que MoneyPuck (saisons vues), égalité. Défaut : somme xG / buts = 1,045.
- **xg_maison_v2.1_candidat** (code dans `xg_v2/`, tables dans `donnees_xg/`) : bat MoneyPuck à 5 contre 5 en 2026-27 (−0,0023 [−0,0034 ; −0,0011], test presque propre). Projections : tendance favorable, non démontrée. **Attention : jusqu'en 2025-26, le xG de MoneyPuck en avantage numérique contient de l'information d'après le but ; ne pas s'en servir comme étalon en AN.** Le retard de v1 ci-dessus était mesuré avec ces tirs. À confirmer sur les matchs après le 22 déc. 2026.
- **match_v3_candidat** (code dans `match_v3/`) : impact isolé des joueurs + xG maison. **Égalité avec les cotes de fermeture** 2020-2026 (0,23234 vs 0,23242, 7 955 matchs ; −0,00009 [−0,00111 ; +0,00098]). Mélange marché + V3 prometteur, non démontré. Remplace V2.1 comme meilleur candidat ; à confirmer sur des prédictions horodatées avant les matchs.
- **saison_v1_candidat** (code dans `saison_v1/`) : totaux de saison des joueurs avec fourchettes ; erreur 2,51 buts et 5,38 points (2021-2025). Projection : `donnees_xg/projection_2026-27.csv`. But précisé par Ulysse le 22 déc. 2026 : prédire juste à long terme et comprendre le sport, **pas les paris** ; les cotes ne servent que d'étalon.
- **talent_v1_candidat** (code dans `talent_v1/`) : talent caché. Les joueurs jugés sous-estimés dépassent les attentes la saison suivante, mais à égalité avec MoneyPuck, et l'effet d'équipe n'est pas entièrement retiré. Liste : `donnees_xg/talents_caches_2026-27.csv`.
- **talent_v2_echec** (code dans `talent_v2/`) : effet d'équipe retiré explicitement ; **non retenu**, ne bat ni v1 ni MoneyPuck sur 2015-2019. Version v2 jamais lue sur 2020-2025.
- **edge_v1_echec** (code dans `edge_v1/`) : patinage / tir / zones EDGE, **non retenu**, n'ajoute rien à talent_v1. Même dossier, duel final **talent_v1 contre données MoneyPuck, 2020-2025** : v1 devant sur le xG relatif de la saison suivante (+0,016 [+0,007 ; +0,026]), égalité sur les buts réels. Test 2020-2025 maintenant utilisé.
- **idees_v1_candidat** (code dans `idees_v1/`) : gestes (vols, revirements, mises en échec), confiance de l'entraîneur et contexte. Améliore talent_v1 **chez les joueurs de moins de 164 matchs** (critère secondaire, à confirmer) ; non prouvé pour l'ensemble. Liste : `donnees_xg/jeunes_talents_2026-27.csv`. Attention : la LNH note 2 fois plus de revirements depuis 2023-24.
- **style_v1** (code dans `style_v1/`) : jumeaux de style. **N'améliore pas la prévision** ; utile seulement pour expliquer (éventail sur 3 ans juste 78 % du temps chez les jeunes, 2017-2019). Liste : `donnees_xg/jumeaux_jeunes_2026-27.csv`. L'impact se prévoit mieux sur 3 ans que sur 1 an : à montrer dans les fiches.
- **progression_v1_echec** (code dans `progression_v1/`) : trajectoire du joueur et cible sur 3 ans, **non retenu**. À retenir : une hausse en 2e moitié de saison ne se conserve qu'à moitié (points 46 %), sauf que le temps de glace récent compte plus. Pistes avec les données actuelles presque épuisées ; le prochain gain demande des données nouvelles.
- **video_v1** (`video_v1/notation_video.html` et `video.py`) : outil de notation manuelle des entrées, sorties et passes. Prêt, aucune donnée réelle encore. Source existante à étudier : AllThreeZones (payant).
- **fiches_v1** (code dans `fiches_v1/`) : fiche HTML d'un joueur (`python fiche.py <pid>`) à partir des modèles gelés. Lancer `valeur_v1/note.py` avant (note globale en buts ajoutés par 84 matchs, `donnees_xg/valeur_globale_2026-27.csv`). **Note principale : l’overall de 0 à 100** (même valeur que les buts ajoutés ; échelle 50 à 100 style jeu vidéo refusée par Ulysse), puis Attaque et Défense (avec le désavantage numérique), puis les buts ajoutés en petit. Faites : Caufield, McDavid, Makar, Draisaitl, Slavin ; attendre l'accord d'Ulysse avant toute la ligue.
- **valeur_v1_candidat** (code dans `valeur_v1/`) : note globale contre la **recette publiée** de HockeyStats, reconstruite avec nos données (pas leurs chiffres). 2020-2025 : **devant pour juger un joueur** (0,353 contre 0,299, +0,054 [+0,034 ; +0,074]), **égalité pour les équipes**. Leurs conditions interdisent de copier leurs données en masse ou de s'en servir pour un produit concurrent.
- **xg_v2.2 : ADOPTÉ au labo le 23 déc. 2026 (accord d'Ulysse)**, remplace xg_maison_v2.1. Tirs ratés « trop courts » (code LNH « short », depuis 2023-24) retirés des tirs, gardés comme événement. Même précision que v2.1. Refaits avec v2.2 : impact, matchs V3 (Brier 0,23232), talents, jeunes, jumeaux, projections, valeur_v1, fiche. Ancienne version complète : `lab/sauvegarde_v2.1/`. L'app (Xavier, W0P) n'est PAS touchée. Le dossier `v22/` contient deux jonctions vers les vraies données : ne pas le supprimer récursivement.
- **cases_v1_candidat** (code dans `cases_v1/`) : chaque case de la fiche est une **équation de 4 à 10 statistiques, sans poids négatif** (exigences d'Ulysse : jamais une case sur une seule stat, et chaque statistique expliquée en mots simples, `textes.py`). 2020-2025 : 5 cases sur 7 prévoient mieux qu'une stat seule ; finition et discipline non prouvées. Deuxième lecture de 2020-2025, à confirmer sur les matchs futurs. Lancer `bruts.py`, `mesures.py`, `notes.py`, `explique.py` avant `fiche.py`. Notes **de 0 à 100** : 100 = le meilleur de la position, 50 = la moyenne, 0 = le pire, vrais écarts gardés (jamais de percentiles, qui écrasent les joueurs à part ; jamais plus de 100). Le panneau de chaque case doit dire ce que la note vaut en vrai, pourquoi le joueur l'a, les familles et leurs proportions, et la raison de chaque poids (demande d'Ulysse).
- **ligue_v1** (code dans `ligue_v1/`) : test de la ligue sans noms. Joueurs : les notes seules valent les vraies stats. Équipes : égalité avec les points de la saison d'avant. Défense sous-évaluée : **non démontré**. Changer les échelles n'aide pas (exploration). Plus gros trou : les gardiens, sans note.
- **gardiens_v1_candidat** (code dans `gardiens_v1/`) : note de gardien, mieux qu'un gardien moyen sur 2020-2026 (6 saisons sur 7), mais effet petit et instable.
- **situations_v1** (code dans `situations_v1/`) : toutes les situations de jeu, nouvelles familles de stats et **le condensé** (équations + toutes les stats + arbres). 2020-2025 : meilleur pour 6 cases sur 7, finition non prouvée. **Pas adopté** : moins explicable, utilise l'âge et la glace ; accord d'Ulysse requis. N'améliore pas l'overall.
- **Cartes de gardiens et d'équipes** : `python fiches_v1/cartes.py G <pid>` ou `E <ABR>`. Faites : Fowler, Sorokin, Hellebuyck, MTL, COL, CAR.
- **Échecs du 23 déc. 2026** : `invisible_v1` (coéquipiers et défenseurs), `arena_v1` (biais des arénas), `ligue_v2` (gardiens et système dans la ligue simulée, aucun gain).
- **revolution_v1** (code dans `revolution_v1/`, lire son README) : nouvelle mesure de la **défense** (étouffeur, rondelle reconstruite, gestes, fins de présence). **Confirmée** sur 2020-2025 : défense 0,421 → 0,448, attaque 0,618 → 0,644, et tient chez les joueurs qui changent d'équipe. **Adoptée sur les cartes le 26 déc. 2026 (accord d'Ulysse)** pour la case « Effet défense » et la défense à 5 contre 5 de l'overall (buts nets de la saison suivante : 0,353 → 0,358 [+0,001 ; +0,009]). Avant `valeur_v1/note.py` et `fiches_v1/fiche.py`, lancer `revolution_v1/synthese/defense_v2.py`. Ancienne version : `archives/cartes_avant_defense_v2`. L'attaque n'est pas changée sur les cartes. Échecs : vote des entraîneurs, héritage, unités spéciales, finition, chimie. Toute nouvelle idée passe par `revolution_v1/banc.py` (2020+ verrouillé).
**But à terme des notes (Ulysse, 23 déc. 2026)** : sans les noms, les notes seules doivent suffire à recréer une LNH simulée fidèle. Elles doivent donc couvrir tout le talent d’un joueur, attaque et défense, et bien séparer bon, très bon, excellent et élite.
Voir aussi `REFERENCES.md` (décisions et preuves du modèle fantasy Xavier).
