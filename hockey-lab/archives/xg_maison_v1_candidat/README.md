# Buts attendus maison v1, candidat (2026-12-22)
Source : evenements et presences LNH 2010-2026 (19 471 matchs ; 318 presences recuperees via rapports HTML officiels). 1 676 384 tirs non bloques.
Gradient boosting, ~41 variables (distance, angle, type, rebond, montee, vitesse, angle de rebond, situation, filet desert, score, temps depuis la mise en jeu, cote et position du tireur, fatigue sur la glace, arena, biais d'arena et niveau de la ligue estimes sans fuite).
Reentraine chaque saison sur toutes les saisons precedentes, poids 0,9 par saison d'anciennete.
DEV 2017-2018 : logloss 0,2077 vs MoneyPuck 0,2012 (AUC 0,788 vs 0,801). Diagnostic : entraine en voyant les saisons testees, egalite (+0,0009).
CONFIRMATION 2021-2025 (563 360 tirs apparies) : logloss 0,2210 vs 0,2165 (+0,0044 [+0,0039;+0,0049]), AUC 0,776 vs 0,787, somme xG/buts 1,045 (surestime les tirs dangereux).
