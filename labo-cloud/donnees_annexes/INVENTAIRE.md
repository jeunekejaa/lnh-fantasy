# Données annexes (hors play-by-play) — inventaire du 26 déc. 2026

Lecteurs vérifiés : `strict_v71_honest.py`, `engine5_stats.py`, `engine6_stats.py` (mêmes 4 entrées) + `lab_eval.py` (sk.pkl) + `gafdiag.py`.

## Entrées directes de la base d'avant-saison v7.1

| Fichier (/home/claude/lab/…) | État | Producteur | Volume / vérification |
|---|---|---|---|
| `sk.pkl` (patineurs × match) | **dépend des données LNH (autre agent)** | fetch_lab.py + lab_base.py | — |
| `careers.json` | **prêt** | fetch_careers.py (copie adaptée) | 3 244 patineurs LNH 2007-08→2026-27, 0 manquant ; 3 244 dates de naissance, 2 574 repêchés |
| `pre_players.csv` | **prêt** | fetch_preseason.py → pre_ice.js | 34 744 lignes, 965 matchs préparatoires 2016-2026 (sans 2020) ; présences (`ok`) seulement 2024+ comme avant |
| `gafdiag.pkl` | **dépend des données LNH** (sk.pkl) ; ses autres entrées sont prêtes | gafdiag.py | — |
| `gaf/gaf2122…gaf2526.csv` | **prêt** | copie des téléversements | chargement OK : 804/450/513/763/579 joueurs |
| `bios.json` | **prêt** | fetch_bios.py (copie adaptée) | 1 481 dates de naissance 2021-2026 |

`careers.json` a été rempli à partir de la liste des patineurs de l'API stats (pas de sk.pkl). Quand sk.pkl existera, relancer `fetch_careers.py` : il ne téléchargera que les absents.

## Dérivés / annexes

| Fichier | État | Note |
|---|---|---|
| `career_rows.pkl` + facteurs NHLe | **prêt** | nhle.py : AHL 0,442 (n=2 773), KHL 0,630, SHL 0,479, NCAA 0,375 |
| `drafted.json` | **prêt** (reconstruit) | script d'origine introuvable ; records.nhl.com, repêchages 2000-2026, 6 187 joueurs |
| `prospects/nhl/*.json` | **prêt** | 7 225 fiches (6 187 repêchés + 1 038 non repêchés) |
| `prospects/ht/{ahl,ohl,whl,lhjmq}` + `links.pkl` etc. | **prêt** | prospects_dict.py : 27 245 saisons comparables, points identiques 96,1 %, couverture 97,5 % |
| `mp/*.pkl`, `mp_games.pkl` (MoneyPuck patineurs × match) | **prêt** (étalon) | 2 193 joueurs (17 absents de MoneyPuck), 690 278 lignes 2008-2026 ; vérif. contre sk.pkl à refaire (mp_build.py, 2e moitié) |
| `mpg/*.pkl`, `mpg_games.pkl` (gardiens) | **prêt** (étalon) | 246/247 gardiens 2015+ ; vérif. contre gl.pkl à refaire |
| `mp_shots/shots_2007…2026.zip` | **prêt** (étalon) | 20 fichiers, zip valides (2026 = saison en cours) |

## À savoir
- **API stats LNH (api.nhle.com/stats/rest)** : refuse maintenant les requêtes « non canoniques » (`Unsupported request (SEASON)` / `(GAME_DATE)`). Forme acceptée : `gameTypeId=2 and seasonId<=X and seasonId>=X` + tri explicite en JSON compact. Les requêtes par match par date (forme de `fetch_lab.py`/`fetch_pre.py`) échouent aussi : à signaler à l'agent LNH.
- Copies adaptées dans `scripts/` (ici et /home/claude/scripts) ; `fetch_ht.py` lancé tel quel depuis le dépôt (non copié : il contient des clés).
