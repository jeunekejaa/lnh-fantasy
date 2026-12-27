# Données brutes LNH reconstruites (26 déc. 2026)

Matchs terminés jusqu'au 22 déc. 2026 (dernier match avant la pause de Noël). Scripts dans `scripts/` (copies dans `/home/claude/scripts/donnees_lnh/`).

## Ce qui est dans /home/claude/lab
| Fichier | Contenu | Source |
|---|---|---|
| `schedule.pkl` | calendrier 2010-11 → 2026-27, tous types de matchs, scores, REG/OT/SO | api-web `/v1/schedule/<date>` (`sched.py`) |
| `nhl_raw/<saison>/<id>.json.gz` | événements + présences, saison régulière (format de `nhl_dl.py`) | api-web play-by-play + api.nhle.com shiftcharts, sinon rapports HTML TH/TV (`dl_games.py`) |
| `nhl_raw_series/<saison>/` | idem, séries 2010-11 → 2025-26 (à part : les scripts du tronc ne lisent que la saison régulière) | idem |
| `nhl_box/`, `nhl_landing/` | boxscores et force officielle de chaque but | api-web |
| `raw/<type>_<ep>_<saison>.json` | journaux de matchs, mêmes champs que `fetch_lab.py` | reconstruits (`build_logs.py`) |
| `shifts/<saison>/<id>.json` | présences au format `fetch_shifts.py` | tirées de `nhl_raw` |
| `sk.pkl` (710 968 lignes), `tg.pkl` (39 504), `gl.pkl` (79 008) | sortie de `lab_base.py` | `lab_base_recon.py` |
| `tx/cur_logs.pkl` | journaux 2026-27 (833 patineurs, 21 600 lignes) | `cur_logs_recon.py`, tiré de `sk.pkl` |

## Saison régulière
| Saison | Matchs | Présences API | Présences HTML | % HTML |
|---|---|---|---|---|
| 2010-11 | 1230 | 1229 (+1 incomplet) | 0 | 0 |
| 2011-12 | 1230 | 1230 | 0 | 0 |
| 2012-13 | 720 | 720 | 0 | 0 |
| 2013-14 | 1230 | 1229 | 1 | 0,1 |
| 2014-15 → 2020-21 | 1230 / 1230 / 1230 / 1271 / 1271 / 1082 / 868 | toutes | 0 | 0 |
| 2021-22 | 1312 | 1311 | 1 | 0,1 |
| 2022-23, 2023-24 | 1312, 1312 | toutes | 0 | 0 |
| 2024-25 | 1312 | 1255 | 57 | 4,3 |
| 2025-26 | 1312 | 1311 | 1 | 0,1 |
| 2026-27 | 600 | 316 | 284 | 47,3 |

Total : 20 044 matchs. Séries : 1 419 matchs, aucune présence par HTML. Détail : `inventaire.csv`.
Match 2010020124 : présences incomplètes à l'API (286 lignes) comme dans le rapport HTML (316). Gardées telles quelles.

## Ce qui change par rapport aux anciens scripts
- **L'API « stats » refuse maintenant** les requêtes par saison, par date ou par match (`Unsupported request (SEASON / GAME_DATE / GAME_OR_PLAYER_ID)`) ; `/stats/rest/en/game` refuse aussi. Seule `shiftcharts` marche encore. Remplacements : calendrier par api-web `schedule`, journaux reconstruits depuis les boxscores et le play-by-play api-web.
- PPP et SHP : force officielle de chaque but (`landing`). Le `situationCode` du play-by-play est faux dans certains matchs (79 en 2019-20, 24 en 2011-12, 17 en 2010-11 ; il reste figé à 5 contre 5).
- Temps en AN (`pptoi`, `tpp`) : calculé à partir des présences, avec la même règle que `shifts_lib.py` (pas le chiffre officiel). Quand une présence manque, la valeur est NaN, pas 0. `ppOpportunities` est une approximation tirée du situationCode.
- Buts d'équipe = score final officiel (fusillade comprise). La colonne `lpt` (REG/OT/SO) est ajoutée à `tg.pkl`.
- Gardiens sans décision : `wins`, `losses` et `otLosses` valent 0. Quand le boxscore n'a pas de décision du tout, la valeur est None.
- `games.pkl` n'est pas une donnée brute : il sort de `idea4.py` et doit être refait par ce script.

## Vérifications
- Contre les journaux officiels par joueur (api-web `game-log`) : 20 matchs tirés au hasard dans chacune des saisons 2026-27, 2025-26, 2019-20, 2018-19, 2012-13 et 2010-11, soit 4 320 lignes joueur-match. Accord de **100 %** sur les buts, passes, PPP, SHP, tirs, temps de jeu (±1 s) et buts en AN. Deux lignes n'ont pas de journal officiel.
- Exhaustif : buts en AN reconstruits contre le boxscore. Écart dans 4 matchs sur 20 044 (1 en 2012-13, 2 en 2019-20, 1 en 2024-25).
- `nhl_check.py` : 100 % des tirs ont des coordonnées. Entre 750 et 800 présences par match, dans toutes les saisons.
