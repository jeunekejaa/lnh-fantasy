# journal_modeles — d-1.1, m-1.0, g-1.0 reconstruits (28 déc. 2026)

Les scripts du labo cloud (r6_d2026, r6_gk, r6_start_build, r6_start_week) ont été perdus le 26 déc. Reconstruction :

- **g-1.0** (`g10.py`) : formule **exacte** de `startProb_` (assistant-1.0, `lab/_recup_Code.gs`, coefficients `A.G10`). Reconstruits : la fenêtre hebdo (historique = 30 derniers matchs avant le lundi ; valeur = % de partir au 1er match ; valeur semaine = départs attendus, suites de partants énumérées) et le repli de comparaison (part des départs sur 10 matchs, lissée), dont la définition de l'app est perdue.
- **d-1.1** (`d11.py`) : définition **perdue** ; seul reste « instantanés du lundi, données < date », colonne `fp_d11`, « lourd à porter ». Reconstruit comme modèle direct à arbres (HistGradientBoosting) appris sur les lundis 2012-2025 : cible = FP/match de la semaine, variables = saison en cours, 10 derniers matchs, saison précédente, 2 saisons avant, calendrier de la semaine. Ce n'est PAS le d-1.1 d'origine : il porte le même nom de version faute de mieux (à renommer si Ulysse préfère, p. ex. d-1.1r).
- **m-1.0** : 50 % app (export PJ Courant fourni) + 50 % d-1.1.

## Lundi 4 janvier 2027
```
cd /home/claude/lab/journal_modeles
OMP_NUM_THREADS=1 nice -n 15 python3 /home/claude/labo-cloud-wt/labo-cloud/journal_modeles/capture.py 2027-01-04 --maj --pj <export_PJ_Courant.json|csv>
```
Sortie : `journal_modeles/captures/2027-01-04_hebdo_modeles.{csv,json,csv.sha256}`. Sans `--pj`, pas de m-1.0 (ligne « trou »).
Le modèle d-1.1 est en cache dans `lab/journal_modeles/d11_model.pkl` (réappris en ~5 min s'il manque).

## Vérification rétrospective (2026-27, `retro.py`, `retro_resultats.txt`)
- d-1.1 hebdo, 12 semaines (5 oct. au 27 déc.), 7 288 joueurs-semaines : erreur 0,864 FP/match contre 0,965 pour la moyenne de la saison (−0,101 [−0,114 ; −0,090]) et 1,005 pour les 10 derniers matchs.
- Duel « matchs suivants » (1 168 projections, cible recalculée : Strange 0,3929 / Xavier 0,3928 au lieu de 0,3956 / 0,3950 avant) : d-1.1 seul 0,3972 ; Strange 75 % + d-1.1 25 % 0,3898, soit −0,0031 contre Strange (avant : −0,003).
- g-1.0, 1 095 départs : 1er match de la semaine, log loss multinomial 0,626 contre 0,720 pour le repli (−0,094), binaire −0,063 (avant : −0,05 à −0,08). Matchs 2 à 4 (partants précédents inconnus) : −0,035.

## Doutes
Cible du duel légèrement différente de l'original ; « repli de l'app » inconnu ; d-1.1 sans blessures ni temps en AN pour les matchs du 26-27 déc. (absents des boxscores : manquants, pas 0) ; horodatage = heure de lancement.
