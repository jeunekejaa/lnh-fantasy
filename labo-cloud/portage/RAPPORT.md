# Portage J3 (mode ombre) — rapport du 27 déc. 2026

Les brouillons perdus ont été refaits de zéro, à partir des recettes Python de la chaîne validée : `chaine/xg_v4/*`, `strange_lib.py`, `strange_prod.py`, `g6.py`. Le dépôt (`src/`) n'a pas été touché.

## Ce qui est prêt
- **`code/` : 10 fichiers `.gs`**. Le détail et les étapes du 3 janvier sont dans `DEPLOIEMENT.md`. Une seule ligne est à ajouter dans `App.gs`.
- **`outils/`** : les exports du labo vers l'app.
  - `export_model.py` : LightGBM → JSON, seuils exacts.
  - `export_strange.py`, `export_g6.py` : tables, journaux de reprise, références Python.
  - `build_tables.js` : écrit les fichiers de données ; il rejoue les matchs bruts pour l'état de saison du xG.
  - `ref_xg*.py` : références du xG.
- **`test/`** : 7 tests Node (`run_tests.sh`), résultats dans `resultat_*.txt`.

## Résultats des tests
| Test | Résultat |
|---|---|
| Variables du xG V4, 600 matchs 2026-27 rejoués | 71 variables identiques à Python ; seuls écarts : 1 dernier chiffre binaire (≤ 6 × 10⁻¹⁴) |
| Évaluateur des arbres seul | ≤ 1,0 × 10⁻¹⁰ |
| xG de bout en bout | 49 486 tirs sur 49 487 à ≤ 10⁻⁶ ; 1 tir à 2 × 10⁻⁴ (trigonométrie numpy contre V8, au ras d'un seuil) |
| Biais d'aréna | identique, une fois la somme float32 compensée (Kahan) de pandas reproduite |
| Agrégats joueur × match (ixg, ongf, onxgf…), matchs > cut | 10 800 lignes, ≤ 4 × 10⁻¹⁰ |
| Garde-fou `cut` | les 300 matchs vus par le modèle sont refusés |
| Strange, journaux du labo | 833 patineurs, ds ≤ 9 × 10⁻¹⁶, ds0 exact. Fenêtres mobiles reproduites comme pandas (Kahan) : une somme directe diffère dans 38 % des cas |
| Strange, reprise au match 540 puis 60 matchs rejoués comme `j3Tick` | ds ≤ 7 × 10⁻¹², ds0 exact |
| Lignes de match du boxscore contre l'API stats | 2 160 sur 2 160 identiques |
| G6 | exact (83 gardiens) |
| Présences HTML de secours | 700 sur 700 identiques à Python et à l'API, même xG |
| Projet complet chargé dans Node (6 fichiers de l'app + 10 du portage) | aucune collision de noms |
| `J3_ON` absent | rien ajouté |
| `J3_ON` = 1 | `model`, `perGame` et W0 inchangés (écart 0) ; seuls `ds`, `ds0`, `g6`, `snap.j3` sont ajoutés |
| `j3Tick` avec un faux réseau | 4 passages, repli HTML, aucun double comptage |

## Définitions retenues (à valider)
- **`ds0`** = formule Strange seule (`X0sh`), **`ds`** = `X0sh` + ridge, comme `strange_prod.py`.
- **`g6`** = FP par départ, à partir des cumuls du gardien et des cumuls actuels de son équipe. La chaîne n'avait pas de version « production » de G6 : cette définition est la mienne.

## Ce qui manque, et pourquoi
- Rien n'a pu être mesuré **dans Apps Script** (temps, limite de taille du projet). Les durées sont estimées : environ 1,5 s par match, moins de 1 min par soirée.
- Le modèle allégé (taux d'apprentissage 0,1, environ 295 Ko) n'a pas été fait : il faut réentraîner. Seulement si la taille bloque.
- `ship.sh` est absent du dépôt : la publication (`bundle.json`) se fait depuis l'ordi d'Ulysse.
- Pas de correction de situation pour les nouveaux matchs (sans effet en 2026-27).
- Les gros fichiers de référence des tests sont dans `/home/claude/lab/portage/` : ils se rebâtissent avec `outils/`.
