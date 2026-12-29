# Capture hebdomadaire automatique du journal scellé — déploiement du samedi 3 janvier 2027

But : chaque lundi vers 9 h 50 (heure de Toronto), avant les matchs, l'app écrit elle-même dans `JOURNAL_SCELLÉ` les lignes **app**, **d-1.1**, **m-1.0** et **g-1.0**. Claude n'intervient pas.

Règles :
- **ajout seulement** ;
- une version déjà capturée pour une semaine n'est **jamais réécrite** (vérifié deux fois : au début, puis juste avant d'écrire) ;
- une étape qui échoue donne une ligne `…-trou` avec la raison (colonne « conseil ou choix » = `trou`, colonne « note » = raison). On n'invente jamais de valeurs.

## Fichiers (dans `portage/capture/code/`)
| Fichier | Taille | Rôle |
|---|---|---|
| `Capture.gs` | 30 Ko | `journalCapture_`, déclencheur, lecture des matchs (API stats LNH, par match), d-1.1, m-1.0, g-1.0, app |
| `D11Model.gs` | 460 Ko | 185 arbres de d-1.1 (seuils exacts), exportés de `lab/journal_modeles/d11_model.pkl` |
| `D11Tables.gs` | 211 Ko | constantes 2026-27 : saison passée et deux saisons avant par patineur (1 196), défense adverse 2025-26 |

Aucune ligne à ajouter dans `App.gs` : la capture a son propre déclencheur et ne lit que `PJ Courant`. Xavier, W0, « Que faire ? » et le snapshot ne sont pas touchés.

## d-1.1 dans l'app : les 36 variables
Elles sont **toutes calculables**. Il n'y a donc **pas de variante « d-1.1 app »** : ce sont les arbres de d-1.1 tels quels.
- **Saison en cours** : `c_gp`, `c_fp`, `c_g`, `c_a`, `c_ppp`, `c_shp`, `c_sog`, `c_hit`, `c_blk`. Le cache LNH les contient déjà, mais la capture les recalcule match par match, comme Python.
- **Temps de jeu de la saison** : `c_toi`, `c_pptoi`. Ils ne sont pas dans le cache LNH. Ils viennent des rapports par match de l'API stats LNH (`skater/summary`, `skater/timeonice`, `isGame=true`, filtre par dates). Cette requête a été vérifiée le 28 déc. Le filtre par joueur reste refusé.
- **10 derniers matchs** : `r_gp`, `r_fp`, `r_toi`, `r_pptoi`. Mêmes rapports par match. `skater/realtime` donne les mises en échec et les tirs bloqués.
- **Saison passée et deux saisons avant** : `y_*` (11), `z_gp`, `z_fp`, `z_toi`. Ces valeurs sont fixes toute la saison. Elles sont gelées dans `D11Tables.gs`, calculées par le code de `d11.py` lui-même.
- **Activité, poste, semaine** : `days_since` et `D` viennent du dernier match joué. `wk` se calcule à partir de la date.
- **Calendrier de la semaine** : `w_n`, `w_home`, `w_b2b` (calendrier api-web).
- **Défense adverse** : `w_oga`. La saison en cours vient de `goalie/summary` par match ; la saison passée est gelée dans `D11Tables.gs`.

## g-1.0
- `startProb_` et `A.G10` ne sont **pas dans l'app actuelle** : ils sont dans l'assistant-1.0 (`lab/_recup_Code.gs`). Ils sont donc **repris à l'identique** dans `jnStartProb_` : mêmes variables et mêmes coefficients (`JN.G10`).
- L'historique (30 derniers matchs) vient de `goalie/summary` par match. L'assistant-1.0 lisait plutôt 30 boxscores par équipe.
- La semaine et les suites de partants viennent de `g10.py`.

## Vérifications (Node, données du labo, `test/run_tests.sh`)
- **Arbres** (`resultat_d11.txt`) : JS = Python au bit près sur le lundi 28 déc. (728 patineurs, 772 valeurs manquantes).
- **De bout en bout** (`resultat_capture.txt`), sur le 28 déc., avec des sources simulées construites à partir des mêmes données que Python. Écart max 0 :
  - d-1.1 : 728/728 lignes ;
  - m-1.0 : 684/684 ;
  - g-1.0 : 99/99 ;
  - app : 774/774. Le PJ Courant du test est reconstitué à 3 décimales : pour 35 joueurs, FP/match × matchs tombe pile sur ,xx5, et le test ne peut pas trancher l'arrondi. 6 d'entre eux ont une « valeur semaine » à ±0,01.
- **Projet complet chargé** : 6 fichiers de l'app + 10 du portage J3 + 3 de la capture, sans aucune collision de noms.
- **Règles testées** :
  - 2e passage : rien n'est réécrit ;
  - semaine du 28 déc. déjà scellée à 10 h 01 : rien n'est écrit ;
  - app seule déjà scellée : m-1.0 reprend les valeurs scellées ;
  - API stats en panne : trous, et app en secours à partir du cache LNH ;
  - temps dépassé : trous ;
  - un mardi : rien ;
  - déclencheur unique, le lundi à 9 h 50, fuseau de Toronto.

## Étapes du 3 janvier (environ 15 min)
1. **(Facultatif)** Si `d11_model.pkl` a changé, refaire l'export (voir plus bas).
2. **Copier** `Capture.gs`, `D11Model.gs` et `D11Tables.gs` dans `src/` (branche `main`).
3. **Publier** : `ship.sh` (`bundle.json` et `version.txt`), pousser sur `main`, puis menu 🏒 › « Mettre à jour le code ».
4. **Dans l'éditeur Apps Script, une fois** :
   - lancer `journalPreview()` : un essai complet pour le dernier lundi, qui n'écrit rien (ni dans le journal, ni dans le cache). Le journal d'exécution affiche le nombre de lignes par version, les trous et la durée (c'est la 1re mesure réelle du temps dans Apps Script) ;
   - lancer `journalInstall()` : autoriser les accès si Google les demande.
   - ⚠️ Les fonctions qui finissent par `_` ne peuvent être **ni lancées depuis le menu Exécuter ni servir de déclencheur**. D'où les fonctions publiques `journalInstall`, `journalUninstall`, `journalCaptureHebdo` et `journalPreview`.
5. **Lundi 4 janvier, après 10 h 05**, vérifier :
   - dans « Exécutions » : `journalCaptureHebdo`, sa durée, aucune erreur ;
   - dans `JOURNAL_SCELLÉ` : des lignes `2027-01-04-H-…` pour app, d-1.1, m-1.0 et g-1.0, plus 4 lignes `-info`.
   La 1re fois, toute la saison est lue (environ 730 requêtes, estimé à 1 à 2 min). Ensuite, environ 45 requêtes par semaine.

## Retour en arrière
1. Lancer `journalUninstall()` : plus aucune capture.
2. Retirer les 3 fichiers à la main dans l'éditeur. « Mettre à jour le code » garde les fichiers absents du paquet.
3. La feuille cachée `JOURNAL Données` peut être supprimée : c'est seulement un cache.

Les lignes déjà écrites dans `JOURNAL_SCELLÉ` restent : c'est le journal scellé, on ne les efface pas.

## Mettre à jour les arbres de d-1.1 plus tard
1. Au labo, réapprendre au besoin : supprimer `lab/journal_modeles/d11_model.pkl` (et `d11_train.pkl` si les variables changent). `d11.py` le réapprend (environ 5 min, un seul calcul à arbres, `OMP_NUM_THREADS=1`).
2. `OMP_NUM_THREADS=1 python3 portage/capture/outils/export_d11.py <lundi> --test` : réécrit `D11Model.gs` et `D11Tables.gs`.
3. `python3 portage/capture/outils/build_fixtures.py <lundi>`, puis `portage/capture/test/run_tests.sh <lundi>` : tout doit être OK.
4. Copier les 2 fichiers dans `src/` et publier comme ci-dessus.
5. **Changer de nom de version** si le modèle change (par exemple d-1.2) : `version` dans l'export et `JN.VERSIONS` dans `Capture.gs`. Les semaines déjà scellées gardent ainsi leur sens.
6. **Nouvelle saison** (2027-28) : relancer l'export avec un lundi de la nouvelle saison. Sinon, d-1.1 écrit un trou (« tables d'une autre saison »).

## Limites et risques
- **Durées Apps Script estimées, non mesurées** :
  - la capture s'arrête d'elle-même avant 5 min ;
  - la lecture des matchs se fait par paquets de 4 semaines, et les semaines terminées sont gardées au fur et à mesure : une 1re capture trop longue reprend où elle s'est arrêtée.
- **Trous définitifs** : un trou écrit à 9 h 50 bloque la semaine. Il n'y a pas de 2e essai automatique : un trou est un trou. Pour un essai de secours, il faudrait un 2e déclencheur.
- **Données plus complètes que celles de Python le 28 déc.** : les rapports par match donnent le temps en AN de tous les matchs. À Python, il manquait celui des matchs du 26 et du 27 déc.
- **Taille** :
  - `JOURNAL Données` fait environ 1,6 Mo au 28 déc. et environ 3,5 Mo en fin de saison (cellules de 45 000 caractères au plus) ;
  - le code ajoute 0,7 Mo, à cumuler avec les 2,4 Mo du portage J3. La limite totale d'Apps Script n'a pas été vérifiée.
- **Heure de la capture** : le déclencheur est « vers » 9 h 50, à ±15 min.
- **Équipe** : c'est celle du dernier match joué. Les blessures ne sont pas appliquées, comme pour les captures du labo.
- **PJ Courant** : c'est l'état de l'onglet à 9 h 50. La date du calcul est notée dans la ligne `app-info`.
