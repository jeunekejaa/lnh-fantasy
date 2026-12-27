# Validation de la chaîne reconstruite (exécution du 26-27 déc. 2026)

Chaîne complète `run_all.sh 2 99` lancée le 26 déc. à 22 h 49, terminée le 27 déc. à 0 h 14, sans erreur. Elle a tourné sur les vraies données (matchs jusqu'au 22 déc. 2026).
- Journaux : `journaux/` (copie de `lab/chaine_logs/`).
- Résultats bruts : `sorties/strange_eval.txt`, `sorties/g6.txt`.

## Tableau : référence vs reconstruit vs après corrections

Colonne « après corrections » : relance du 27 déc. (12 h-12 h 35) avec les 3 corrections d'audit (voir `chaine/CHAINE.md`, « Corrections d'audit appliquées ») : (1) univers des situations Strange d'origine (≥ 20 matchs, ≥ 10 restants) ; (2) scikit-learn 1.8.0 épinglé ; (3) situation causale (fenêtre passée) des 127 matchs corrigés du xG V4. Relancé : xG V4 (tirs 2010/2018/2019/2020/2022, prédictions 2018-2020 et 2022, export, agrégats, contrôle 2026), v7.1, situations, Strange, réglage final, production 2026-27, durabilité, volet ; portage (`StrangeParams.gs`, `StrangeTables.gs`, 7 tests Node réussis) ; 5 fiches. **G6 non relancé** : aucune de ses entrées n'a changé. Journaux : `journaux/*corr*`, `5c-*`, `6c-*`.

| # | Quoi | Référence | Reconstruit (26-27 déc.) | Après corrections (27 déc.) | Verdict |
|---|---|---|---|---|---|
| 9 | xG V4 vs MoneyPuck 2026-27, log loss, tous les tirs | −3,3 × 10⁻³ | −3,31 × 10⁻³ [−4,41 ; −2,13] | **−3,31 × 10⁻³** [−4,41 ; −2,13] (2026 inchangé) | ✅ identique |
| 9 | idem, 5 contre 5 | −2,3 à −2,5 × 10⁻³ | −2,60 × 10⁻³ [−3,86 ; −1,43] | **−2,60 × 10⁻³** [−3,86 ; −1,43] | ✅ |
| 14 | Formule app seule, 2018-2025 | 14,764 | 13,423 | **14,785** (24 157 lignes) | ✅ écart corrigé (+0,14 %) |
| 14 | Xavier + xG (MP) | 14,621 | 13,297 | **14,639** | ✅ écart corrigé |
| 14 | Strange MP / V4 | 14,452 / 14,442 | 13,144 / 13,131 | **14,468 / 14,455** ; V4 − MP −0,013 [−0,034 ; +0,006] | ✅ écart corrigé ; égalité V4 = MP |
| 14 | Strange / app ; Xavier / app | 0,9789 ; 0,9903 | 0,9792 ; 0,9906 | 0,9786 ; 0,9901 | ✅ |
| 14 | Strange − Xavier | −0,169 [−0,229 ; −0,107], 7/8 | −0,153, 6/8 (MP) ; −0,148, 6/8 (V4) | **−0,172 [−0,231 ; −0,107], 7/8 (MP)** ; −0,163 [−0,224 ; −0,100], 7/8 (V4) | ✅ écart corrigé |
| 13 | Réglage final Strange 2026-27 | K att. ppp 1, shp 0,5, sog 1,5 ; KD ppp 0,5 ; H sog 30, blk 40 | K ppp 1,5, shp 0,25 ; KD ppp 0,25 ; H blk 60 | K ppp 1,5, shp 0,25, sog 2 ; KD ppp 0,25 ; H sog 40, blk 60 ; reste identique (r 0,5, rh 10) | ✅ effet nul : 14,605 contre 14,608 avec le réglage attendu (non imposé) |
| 15 | Vérification 2026-27 (1 168 projections) | Strange 0,3956 · Xavier 0,3950 · app 0,4042 | Strange 0,3939 · Xavier 0,3937 · app 0,4046 | Strange **0,3929** · Xavier 0,3928 · app (X0h) 0,4033 ; 833 projections courantes | ✅ |
| 11 | v7.1, Cole Caufield 2026 (v7c ; g a ppp sog hit blk) | 3,38 ; .455 .435 .301 2.90 .636 .307 | 3,437 (scikit-learn 1.9) | **3,436** ; .446 .475 .316 2.97 .670 .313 (= audit en 1.8.0) | ✅ version corrigée ; écart restant = entrées (préparatoires 2026, audit v71) |
| 16 | G6 vs K20 (gardiens) | 17,672 vs 19,012 (−7 %) | 15,262 vs 15,698 (−2,8 %), 6/8 | non relancé (entrées inchangées) : 15,262 vs 15,698 | ❌ écart inexpliqué (voir B et `audit/gardiens_xg_ajouts`) |
| 17 | Durabilité : total de FP restant, durabilité − base (2018-2025) | −1,0 [−1,2 ; −0,8], 8/8 | −1,18 (MAE 24,02 → 22,83) | **−1,13** (MAE 23,75 → 22,63) | ✅ |
| 19 | Durabilité 2026-27 | −0,27 FP ; Brier −0,015 | −0,31 FP [−0,53 ; −0,09] ; Brier −0,0147 | −0,32 FP [−0,54 ; −0,09] ; Brier −0,0149 [−0,0234 ; −0,0059] | ✅ |
| 17-18 | Fourchettes P10-P90 | 82 % de couverture | 81,9 %, facteur 1,04 | 80,4 %, facteur 1,05 (brut 78 %) | ✅ |
| 6 | xG V4 : effet de la correction causale (saisons relancées) | — | — | agrégats joueur × match 2018-2020 et 2022 : écart relatif 1,4 à 3,4 % (bruit de réentraînement, 1 fil au lieu de 2, compris) ; autres saisons et 2026 : 0 | ✅ voulu |

## A. Patineurs : niveau plus bas de 9 %, structure identique

Formule app, Xavier et Strange sont tous plus bas du même facteur, 0,909. Les rapports entre méthodes sont retrouvés à 3 × 10⁻⁴ près. Le classement Strange < Xavier < app est donc intact.

La vérification 2026-27 retombe exactement sur la référence : mêmes 1 168 projections, mêmes erreurs à 0,002 près.

La différence vient donc de l'univers des situations historiques (27 212 lignes, 2018-2025), pas des méthodes.
- Exemple : en gardant seulement les situations avec 10 matchs suivants ou plus (m ≥ 10), on obtient 14,659 / 14,510 / 14,344, avec les mêmes rapports.
- Le filtre d'origine est perdu : il était dans `kodo12/P.pkl` et dans `x0_v7ps.py`, absents des scripts récupérés.

Je n'ai pas ajusté la chaîne pour coller au chiffre : ce serait choisir un filtre au hasard. Tous les verdicts relatifs restent valides.

**Mise à jour du 27 déc.** : l'audit (`audit/strange/`) a retrouvé le filtre d'origine (≥ 20 matchs dans la saison, ≥ 10 matchs restants, d'après `profx_regime.py` / `engine6_stats.py`). Il est dans la chaîne ; les niveaux sont retrouvés (colonne « après corrections »).

## B. G6 : non retrouvé (pièce reconstituée de mémoire)

Variantes essayées, toutes dans `scripts/g6_var.py` :
- coupes 5/10/20/30(/50) ;
- prior de K20 : la ligue seule ou l'historique ramené vers la ligue ;
- situations au n-ième match **d'équipe** au lieu du n-ième départ ;
- cumuls du gardien au lieu de ceux de l'équipe (kk, c_tsa, c_tw) ;
- FP par match joué au lieu de par départ.

Aucune ne redonne 17,7 / 19,0 ni −7 %. Le niveau reste entre 14,6 et 16,0, et G6 bat K20 de 2,5 à 4 % dans 6 ou 7 saisons sur 8.

La définition la plus probable de l'écart perdu est celle de K20 : la « version simple re-réglée » de l'app. Elle n'a pas pu être reconstituée.

Conclusion : G6 reste meilleur que K20, mais l'ampleur (−7 %) n'est **pas confirmée**. Il faut retrouver le script d'origine du 22-25 déc. sur l'ordi d'Ulysse, ou rejuger G6 avec la définition actuelle.

## C. Situation de jeu faussée dans le play-by-play (correction appliquée dans `xg_v4/build.py`)

Le critère « situationCode figé » de l'inventaire ne trouve **aucun** match dans les données actuelles. Les codes faux ne sont pas figés : ils sont incohérents. Exemple : 2019020144, 1451 à la mise au jeu de 0:00, un but officiellement à 5 contre 5 codé 1451.

Méthode :
1. `scan_sit.py` reconstruit la situation de chaque tir à partir des présences : médiane des comptes sur ±3 s, et 6 patineurs avec un gardien ramenés à 5.
2. Il la compare au play-by-play : accord habituel 99 %.
3. `arbitre_sit.py` tranche avec les pénalités en cours. Un match est déclaré grossièrement faux quand les présences expliquent les avantages numériques bien mieux que le play-by-play : au moins 5 désaccords en faveur des présences, et au moins 3 fois plus que l'inverse.
4. Ces **127 matchs** reprennent la situation des présences pour tous leurs événements : 108 en 2019-20, 11 en 2020-21, 6 en 2010-11, 1 en 2018-19, 1 en 2022-23. Liste : `sorties/situation_corrigee.json`.

**Mise à jour du 27 déc.** : le code de remplacement est maintenant pris sur la fenêtre passée ]t−6, t] (`sitlib.code_past`, audit `audit/gardiens_xg_ajouts/`) : la fenêtre ±3 s voyait l'après-but. Concordance des buts des 127 matchs avec la force officielle : 88,6 % → 98,3 %. Le choix des 127 matchs ne change pas.

Contrôle indépendant : la force officielle des buts (`nhl_landing`).

| Saison | Matchs corrigés | Buts concordants avant | Après |
|---|---|---|---|
| 2019-20 | 108 | 95,32 % | **98,48 %** |
| 2020-21 | 11 | 98,97 % | 99,11 % |
| 2010-11 | 6 | 98,75 % | 98,77 % |
| Autres saisons | 0-1 | 98,7-99,4 % | inchangé |

Une correction événement par événement (même règle des pénalités, appliquée à tous les matchs) a été essayée puis **rejetée** : la concordance tombait de 99,1 à 98,6 %. Je n'ai pas corrigé les buts seuls avec la force officielle : seuls les buts auraient eu une étiquette juste, ce qui crée une fuite dans l'entraînement du xG.

En 2010-11 et 2011-12, les désaccords annoncés (17 et 24 matchs) sont des buts isolés mal codés : 1 but par match, par exemple un code d'avantage numérique resté actif après une majeure. Je les ai laissés tels quels : un ou deux tirs par match, et ces saisons ne servent pas à l'entraînement du V4 (2014+).

## D. Autres constats
- `fetch_careers.py` relancé : 0 joueur de sk.pkl absent de careers.json (2 870 / 3 244 déjà présents).
- `games.pkl` (idea4.py) : aucune étape de la chaîne ne le lit, donc il n'a pas été refait.
- **Performance** : xG et v71ps lancés en même temps ont pris environ 50 fois plus de temps. Les fils OpenMP de LightGBM et de scikit-learn se gênent sur 2 cœurs. Seuls, l'entraînement xG a pris 1 h 07 et v71ps 10 min. Ne jamais lancer deux calculs à arbres en parallèle sur cette machine.
- Étape 18 : « équation d'avant-saison absente (eq_short) → pred_fp manquant ». C'est une entrée facultative que la chaîne ne produit pas ; la colonne est vide dans le volet.
- Étape 15 : pas de statuts ESPN (`raw/espn_injuries.json`). La blessure est déduite des matchs d'équipe manqués.

## Fichiers (`execution/`)
- `sorties/projections_2026-27.csv` : 833 patineurs, Strange V4 et Xavier.
- `sorties/strange_prod_constantes.json`, `ridge_prod.pkl`, `x0_prod.pkl` : constantes du ridge et réglage de production.
- `sorties/volet_2026-27.csv` : volet fantasy des cartes, avec fourchettes.
- `sorties/g6_reglages.json`.
- `sorties/joueurs.csv`, `gardiens.csv`, `equipes.csv` : tables xG V4.
- `sorties/situation_corrigee.json`, `arbitrage_situation.csv`.
- `scripts/` : scripts de détection, de correction, de validation et variantes de G6.
- La chaîne modifiée est dans `chaine/xg_v4/build.py` et `sitlib.py`, recopiés depuis `/home/claude/scripts/chaine/`.
