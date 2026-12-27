# Déploiement du mode ombre J3 — samedi 3 janvier 2027

Mode ombre : l'app calcule en plus **p.ds** (Doctor Strange, FP/match), **p.ds0** (formule Strange seule, sans corrections) et **p.g6** (gardiens, FP/départ), visibles dans le JSON de l'app (`?k=…`, champ `snap.j3` pour l'état). Xavier (`model`, `perGame`), W0P et « Que faire ? » ne les lisent pas : **écart 0** (test Node `test_j3.js`, étape 5).

## Fichiers (dans `portage/code/`)
| Fichier | Taille | Rôle |
|---|---|---|
| `XgV4.gs` | 17 Ko | variables du xG V4, évaluateur des arbres, recalage, agrégats joueur × match, présences de secours (HTML) |
| `XgV4Model.gs` | 1,4 Mo | 2 LightGBM (400 + 300 arbres), `cut` = 2026020300 |
| `XgV4Tables.gs` | 39 Ko | main des tireurs |
| `Strange.gs`, `StrangeParams.gs`, `StrangeTables.gs` | 8 + 5 + 213 Ko | formule + ridge, constantes, bases v7.1 / TJ an passé / carrière |
| `G6.gs`, `G6Tables.gs` | 3 + 4 Ko | G6 et ses tables |
| `J3Store.gs` | 12 Ko | magasin, `j3Tick`, `j3Backfill`, `j3Annotate_`, `J3_ON` |
| `J3Backfill.gs` | 694 Ko | état du labo au match 2026020600 (22 déc.) ; lu une fois, retirable ensuite |

Total ajouté : environ 2,4 Mo (bundle.json passe d'environ 1,5 à 3,9 Mo).

## Étapes (environ 45 min, dont environ 15 min de rattrapage automatique)
1. **(Facultatif) Rafraîchir les données du labo.** Si le labo a été mis à jour après le 22 déc. :
   - `python3 portage/outils/export_strange.py` puis `export_g6.py` ;
   - `node portage/outils/build_tables.js` ;
   - `node portage/test/run_tests.sh`.

   Si le xG V4 a été réentraîné, faire aussi `export_model.py` avec le nouveau `CUT`. Sinon, garder les fichiers tels quels : `j3Tick` rattrape les matchs depuis le 23 déc.
2. **Copier** les 10 fichiers `.gs` de `portage/code/` dans `src/` (branche `main`).
3. **Ajouter une seule ligne dans `src/App.gs`**, dans `buildAppSnapshot_`, juste après la ligne `try { snap.w0 = w0Compute_(snap); … }` (ligne 901 au 22 déc.) :
   ```js
   try { if (typeof j3Annotate_ === 'function') j3Annotate_(snap); } catch (e) { console.log('J3 : ' + e.message); }
   ```
   Placée après W0, elle ne peut rien changer à W0. Si `J3_ON` est absent, elle ne fait rien.
4. **Publier.**
   - Régénérer `bundle.json` et `version.txt` avec `ship.sh`. Il est sur l'ordi d'Ulysse : il n'est pas dans le dépôt.
   - Pousser sur `main`.
   - Dans le classeur : menu 🏒 › « Mettre à jour le code ».
5. **Dans l'éditeur Apps Script**, une fois :
   - lancer `j3Backfill()` (moins d'une minute) ;
   - Paramètres du projet › Propriétés du script : ajouter `J3_ON` = `1` ;
   - lancer `j3Tick()` **à la main** jusqu'à voir « rien à faire ». Il faut 3 ou 4 passages pour les quelque 120 matchs du 23 déc. au 3 janv. ; chaque passage prend au plus 4 min 30 et reprend où il s'est arrêté ;
   - lancer `j3Install()` : déclencheur toutes les heures.
6. **Contrôles.**
   - `j3Status()` : 0 erreur.
   - `j3Preview()` : les 15 meilleurs `ds` doivent ressembler à `execution/sorties/projections_2026-27.csv`.
   - Faire une mise à jour des données de l'app, puis vérifier dans le JSON `?k=` que `ds`, `ds0` et `g6` sont présents et que `model` et `perGame` sont inchangés (comparer avec le JSON d'avant).

## Temps par soirée (cible : moins de 6 min)
- Mesuré dans Node : 50 à 63 ms de calcul par match, avec le xG.
- Estimé dans Apps Script : environ 1,5 s par match, en comptant 3 requêtes en parallèle (+ 2 si les rapports HTML servent de secours). Pour 16 matchs, plus la lecture et l'écriture du magasin (1,1 à 2,5 Mo) : **moins de 1 min**, réparti sur les passages horaires.
- Un passage s'arrête de lui-même à 4 min 30 (`J3.BUDGET_MS`) et traite au plus 40 matchs.
- `j3Annotate_` ajoute environ 1 à 3 s à chaque mise à jour de l'app (0,1 s dans Node).
- ⚠️ Ces durées Apps Script sont des **estimations** : rien n'a pu être mesuré sur Google. Vérifier le 3 janvier dans « Exécutions ».
- Un match sans présences (API vide et rapports HTML absents) est reporté jusqu'à 3 jours. Ensuite, il est traité sans les variables de présence, comme le labo.

## Retour en arrière
1. **Immédiat** : supprimer la propriété `J3_ON`. `j3Tick` et `j3Annotate_` ne font alors plus rien, et l'app redevient exactement celle d'avant.
2. Lancer `j3Uninstall()` (retire le déclencheur).
3. **Retirer les fichiers à la main** dans l'éditeur Apps Script : « Mettre à jour le code » **garde** les fichiers absents du paquet (Updater.gs). Ensuite, retirer la ligne de `App.gs` (sans danger si elle reste : `typeof` la protège) et la feuille cachée « J3 Store ».

## Risques connus
- **Taille du projet** (+2,4 Mo, dont 1,4 Mo de modèle). `MlModel.gs` fait déjà 720 Ko et fonctionne, mais la limite totale d'Apps Script n'a pas été vérifiée.
  - Plan B : `J3Backfill.gs` peut être retiré juste après `j3Backfill()`.
  - Plan C : modèle allégé (taux d'apprentissage 0,1, environ 295 Ko). Il faut le réentraîner au labo : un calcul à arbres, seul sur la machine.
- **xG** : 1 tir sur 49 487 diffère de 2 × 10⁻⁴. La cause est un écart d'un dernier chiffre binaire dans la trigonométrie (numpy contre V8) au ras d'un seuil. Partout ailleurs, l'écart est au plus 10⁻¹⁰.
- **Pas de correction de situation** (`situation_corrigee.json`) pour les nouveaux matchs : elle ne touche que 127 vieux matchs.
- **G6** : avantage sur K20 non confirmé (−2,8 % au lieu de −7 %). Ombre seulement, à rejuger.
- **Lignes de match** : elles viennent du boxscore de l'app (`api-web`). Le labo, lui, utilisait l'API stats. Sur 2 160 lignes, elles sont identiques ; points en AN/DN : même règle que `parseGame_`.
