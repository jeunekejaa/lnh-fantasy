# Chaîne du labo cloud — reconstruction du 26 déc. 2026

But : tout refaire d'un coup quand les données sont téléchargées, pour l'audit du 3 janvier 2027.
Lancer : `bash run_all.sh` (tout), ou `bash run_all.sh 11 15` (étapes 11 à 15). Journaux : `lab/chaine_logs/`, résultats : `lab/chaine_resultats/`.
Reprise : une étape déjà faite est sautée (`FORCE=1` pour refaire). Le xG reprend année par année.
Test sans vraies données : `bash fake/test_fake.sh` (données factices dans /tmp, étapes 11-18 ; passé le 26 déc.).

## Graphe des dépendances (fichier → script → fichier)

| # | Entrées (dans `lab/`) | Script | Sorties (dans `lab/`) |
|---|---|---|---|
| 1 | tout ce qui suit | contrôle dans `run_all.sh` | liste de ce qui manque |
| 2 | `raw/*_<saison>.json` (fetch_lab.py), 2010-2026 | tronc `scripts/lab_base.py` | `sk.pkl`, `tg.pkl`, `gl.pkl` |
| 3 | `pre/<id>.json` (fetch_preseason.py) | `pre_build.py` **nouveau** | `pre_players.csv` |
| 4 | API LNH skater/bios | `xg_v4/mains.py` **nouveau** | `xg_v4/mains.json` (main G/D) |
| 5 | `nhl_raw/<saison>/*.json.gz` (événements + présences) | `xg_v4/build.py` | `xg_v4/tirs_<s>.parquet`, `jm_<s>.parquet` |
| 6 | tirs 2010-2026 | `xg_v4/train.py` (2012-2020), `train_v21.py` (2021-2026) | `xg_v4/xg_<s>.parquet` (prédiction par tir, hors échantillon), `modele_0/1.txt` |
| 7 | xg_*, jm_*, nhl_raw | `xg_v4/export.py` (→ `post.py`) | `xg_v4/xg_final.parquet` (xg, xg_cal, xg_tal), `xg_v4/donnees_xg/{joueurs,gardiens,equipes}.csv` |
| 8 | xg_final, jm_* | `xg_v4/pg.py` **nouveau** | `xg_v4/player_games.pkl` (pid, season, gameId, teamId, ixg, ishots, igoals, a1, a2, ongf, onga, onxgf, onxga, toi) |
| 9 | xg_final, `mp_shots/shots_2026.zip` | `xg_v4/eval_tirs.py live` | contrôle V4 vs MoneyPuck 2026-27 |
| 10 | `mp/<pid>.pkl` (fetch_mp.py) → tronc `mp_build.py` → `mp_games.pkl` | `mp_pg.py` **nouveau** | `xg_mp/player_games.pkl` (mêmes colonnes) |
| 11 | sk, careers.json, pre_players.csv | `v71ps.py` (= strict_v71_honest + par stat) | `honest_v71ps_parts/<2016..2026>.pkl` (ps_g…ps_blk, v6c, v7c, base, gp, fpg) |
| 12 | sk, honest_v71ps_parts, player_games V4 / MP | `strange_core.py` **nouveau** | `kodo12/P.pkl`, `kodo12/O_core.pkl`, `kodo12/XG_v4.pkl`, `XG_mp.pkl` |
| 13 | O_core, XG_* | `x0_v7ps.py` **nouveau** | `kodo12/x0_v7ps.pkl`, `jan3/A_strange_prod/x0_prod.pkl`, `kodo12/OF5.pkl`, `kodo12/OF9_{v4,mp}.pkl` (+ `_2026`), `kodo12/OF9_honnete.pkl` |
| 14 | OF9_* | `strange_eval.py` **nouveau** (utilise `famtest.py`) | `chaine_resultats/strange_eval.{txt,pkl}` |
| 15 | OF9_v4 (+_2026), P, x0_prod | `strange_prod.py` **nouveau** (j3_A_tune fin + j3_A_hist_spec + j3_A_2026) | `jan3/A_strange_prod/{ridge_prod.pkl, strange_prod_constantes.json, verif_2026.pkl, projections_2026-27.csv, Q_v4_train.pkl}` |
| 16 | gl, tg | `g6.py` **nouveau** | `g6/situations.pkl`, `g6/reglages.json`, `chaine_resultats/g6.txt` |
| 17 | sk, tg, careers, strange_eval.pkl | `dur09.py` **nouveau** (idée 09) | `kodo_idees/09_fourchettes/{U,R_eval,T_ranges}.pkl`, `jan3/D_secondaires/{sk26x,tg26x}.pkl` |
| 18 | projections, constantes, U/R_eval/T_ranges, honest 2026 | `volet_calc.py` (= j3_G_calc) | `jan3/G_cartes/volet_2026-27.csv` → ensuite `j3_G_volet.py fiche.html` (inchangé) |
| 19 | a_dur | `/home/claude/scripts/j3_D_a_dur.py` (inchangé) | `jan3/D_secondaires/a_dur_2026.pkl` |

Étape 0 copie `famtest.py` et `strange_lib.py` dans `/home/claude/scripts/` : les scripts récupérés (ki_*, j3_A_*, xgv3_strange) font `from famtest import famtest, mk`.

## Ce qui a été réécrit ou adapté
- **xG V4** (`xg_v4/`) : copie de `hockey-lab/xg_v2/` (v2.2). Seuls changements : chemins (`lab/xg_v4/`, jamais le dépôt), 2 fils (`XG_THREADS`), reprise année par année, saisons absentes tolérées (avertissement au lieu d'une erreur). Modèles, variables, gel : identiques. `mains.py` remplace `donnees/bios3` (absent du dépôt). L'API demande `seasonId<=…` et un tri (testé).
- **pg.py** : ixg / onxgf / onxga = `xg_cal` (niveau recalé, « sert à mesurer les chances »), tous les tirs non bloqués, filet désert compris, toutes situations. igoals, a1, a2 = points officiels. toi en secondes. Match sans présences : sur-glace manquant (NaN), pas 0.
- **v71ps.py** : strict_v71_honest.py + colonnes ps_* (prédiction par stat, bornée à 0, déjà calculée dans l'original puis jetée), 2026 inclus (comme strict_v71_2026.py), gafdiag.pkl facultatif (jamais une variable). Retire des arbres une variable constante sur le sous-ensemble « base » (sans effet ; évite une erreur de scikit-learn 1.9).
- **famtest.py** : ridge alpha 50 (imputation + indicateurs, standardisation, interactions c/√n = `mk`), pondéré par m, sur le résidu de x0 ; arbres HistGB (profondeur 3, 250 itérations, 300 par feuille, comme ki_05_test2) ; placebo (famille brassée dans saison × n) ; chronologique 2018-2025 ; IC par joueur.
- **strange_lib / strange_core / x0_v7ps** : variables copiées de j3_A_2026.feats (fin, onl, ipp, ipp_car, d_ipp, kluck, d_car, merit_pts, rk_t, rk5, d_rk5, promo/demo ±2, rk_vs_all). Formule x0 et grilles de ki_11_forme.tune. **Reconstruit** : grille des K = (0,25 ; 0,5 ; 1 ; 1,5 ; 2 ; 3 ; 5) ; point de départ K = KD = 1, H = 0, r = 0,5, rh = 0. Le réglage 2026 est comparé au réglage final connu (`FORCE_FINAL=1` l'impose s'il diffère).
- **strange_prod.py** : `c_formule_nette` = c_formule + c_contexte (définition d'origine perdue, utilisée par volet_calc). Statuts ESPN facultatifs (`raw/espn_injuries.json`).
- **g6.py** : formule decomp6 telle que donnée. **Reconstruit** : b_s, b_sv = 3 saisons passées (1 ; 0,5 ; 0,25) + saison en cours ; kk, c_tsa, c_tw = équipe ; k, c_SO, c_OTL = gardien ; grilles de Kb, Ks, Kw, a, b réglées sur < s ; K20 = (S_fp + 20·prior)/(k + 20), prior = FP/départ passés ramenés vers la ligue (25 départs). Si 17,672 / 19,012 ne reviennent pas, c'est d'abord là qu'il faut chercher.
- **dur09.py** : idée 09 **entièrement reconstruite** d'après les colonnes lues par j3_D_a_dur et j3_G_calc.

## Résultats de référence à retrouver (validation)
| Quoi | Attendu | Où le lire |
|---|---|---|
| Strange, xG MoneyPuck, 2018-2025 | **14,452** | étape 14, `strange_eval.txt` |
| Strange, xG V4 | **14,442** (égalité avec MP) | idem |
| Xavier + xG (MP) | **14,621** ; Strange − Xavier −0,169 [−0,229 ; −0,107], 7/8 | idem |
| Formule app seule | **14,764** | idem |
| G6 vs K20 (gardiens) | **17,672 vs 19,012** (−7 %) | étape 16, `g6.txt` |
| xG V4 vs MoneyPuck, 2026-27, log loss | **−3,3 × 10⁻³** | étape 9, journal `9-xg_eval_live.log` (lignes « 5c5 » / « tout sauf AN » ; v2.1 au 22 déc. : 5c5 −0,0023 [−0,0034 ; −0,0011]) |
| Réglage final Strange 2026-27 | K att. g2 a1 ppp1 shp0,5 sog1,5 hit1,5 blk0,5 ; K déf. g3 a1 ppp0,5 shp5 sog1,5 hit1 blk1 ; H g30 a60 ppp0 shp0 sog30 hit20 blk40 ; r 0,5, rh 10 | étape 13, journal |

Les données retéléchargées ne sont pas exactement celles d'origine (saison 2026-27 plus longue, corrections LNH). De petits écarts (au 2ᵉ ou 3ᵉ chiffre après la virgule) sont normaux. Un écart sur l'ordre (Strange < Xavier < app) serait un vrai problème.

## Durées estimées (2 cœurs partagés, nice 15)
lab_base quelques min ; xG : build ≈ 5 min, entraînement ≈ 1 à 2 h (15 saisons × 4 modèles), export ≈ 10 min ; v71ps ≈ 10-20 min ; Strange (12-15) ≈ 15 min ; G6, durabilité, volet : quelques min.

## Environnement
pandas 3.0, scikit-learn 1.9, lightgbm 4.7, pyarrow (installés le 26 déc.). `lab_base.py` du tronc testé sous pandas 3 sur données factices.
