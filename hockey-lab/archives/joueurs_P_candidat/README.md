# Modele P (production par match joue), candidat (2026-12-22)
Gradient boosting Poisson, buts et passes separes, variables : rythmes saison en cours / 2 saisons precedentes / 10 derniers matchs (buts, passes A1 A2, xG, tirs, TOI, AN, sur la glace), matchs joues, mois.
Reference B1 : moyenne ponderee 1/0,6/0,3 ramenee vers la ligue, K=10 (meilleur K en DEV).
Distribution : facteur de talent commun Gamma(alpha=70) partage par buts et passes (choisi sur DEV, critere fixe d'avance), puis Poisson.
DEV 2016-2018, confirmation unique 2021-2025. Diagnostic non preenregistre : pour les joueurs projetes >=0,8 pt/match, B1 legerement meilleur sur le rythme (0,174 vs 0,181).
