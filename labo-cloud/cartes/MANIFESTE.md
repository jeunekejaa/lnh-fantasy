# MANIFESTE — fichiers nécessaires pour faire tourner fiches_v1/fiche.py dans le cloud

Tracé par strace sur `python3 fiche.py 8483457` (Lane Hutson), le 2026-12-28. Copie de travail : /home/claude/hl.
Le chemin source PC est C:\Users\phili\OneDrive\Documents\hockey-lab\<même chemin relatif>.

## Rapatriés du PC (stagés, aujourd'hui)
| chemin sous hl/ | octets |
|---|---|
| lab/talent_v1/portrait.parquet | 6 876 445 |
| lab/talent_v2/cibles.parquet | 257 606 |
| lab/idees_v1/gestes.parquet | 2 517 097 |
| lab/idees_v1/avant.parquet | 781 585 |

## Déjà présents dans la copie (lus par la fiche)
- donnees_xg/joueurs.csv, projection_2026-27.csv, cases_2026-27.csv, valeur_globale_2026-27.csv
- lab/cases_v1/cases.json, lab/cases_v1/explique.json
- lab/revolution_v1/synthese/defense_v2.json
- fiches_v1/modele.html
- lab/xg_v2/jm_2026.parquet → lien vers /home/claude/lab/xg_v4 (seule la colonne `date` est lue, pour la date de fin ; colonnes compatibles, pas besoin du jm du PC)
- donnees/bios3/<pid>.json (date de naissance, clé `b`) — UN PAR JOUEUR

## Pas nécessaires (non lus)
match_v3/matchs_*, seq_*, mp_games.pkl, revolution_v1/ev_*/pr_*, valeur_v1, situations_v1 (pour les fiches patineurs).
(talent_v2/base.py ne lit matchs_* et jm 2018+ que dans son bloc __main__.)

## Réseau
fiche.py appelle https://api-web.nhle.com/v1/player/<pid>/landing (photo, numéro). Si l'API ne répond pas, la fiche se fait quand même (sans ces infos).

## Pour toute la ligue
1. bios3 : le PC en a 2857 (donnees/bios3/*.json, ~44 o chacun). Stager par paquets de 50, ou les recréer via l'API LNH (birthDate).
2. `python3 fiche.py <pid1> <pid2> ...` (plusieurs pids par appel = données chargées une seule fois).
3. Volet fantasy : `python3 /home/claude/scripts/j3_G_volet.py fiches_v1/fiche_*.html --out <dossier>` (lit /home/claude/lab/jan3/G_cartes/volet_2026-27.csv, identique à cartes/volet_2026-27.csv).

## Temps mesuré
- fiche.py, 1 joueur : 2,8 s (dont ~2 s de chargement commun + appel API).
- volet fantasy : 0,35 s.
