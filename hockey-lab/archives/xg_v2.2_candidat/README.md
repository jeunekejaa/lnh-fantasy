# xG v2.2, candidat (2026-12-23) : tirs trop courts retires
Copie separee du labo (memes scripts, sorties dans v22/lab). ATTENTION : v22/lab/nhl_raw et v22/donnees sont des JONCTIONS vers les vraies donnees ; ne pas supprimer v22 avec une commande recursive sans retirer d'abord ces deux liens.
Changement unique : raison « short » = evenement, plus un tir. Regle ecrite avant : GEL.md. Resultats : resultats_comparaison.txt, resultats_effet.txt.
- 3 828 tirs retires depuis 2023-24, 0 but, environ 278 buts attendus en trop.
- Memes tirs, hors filet desert (n=381 347) : log loss -0,00001 [-0,00009 ; +0,00007] : egalite, regle respectee.
- Buts reels 5c5 de la saison suivante 2023-2025 : 0,4005 -> 0,4012, sans intervalle : aucun gain demontre.
- Notes de talent 2026-27 : changement moyen 1,2 rang sur 100, maximum 7,6. Caufield 79 -> 77.
- « failed-bank-attempt » garde : vraies tentatives, 13 pieds du but en moyenne.
- Pas refait avec v2.2 : saison_v1, valeur_v1, donnees_xg, comparaison MoneyPuck.
## Adoption (2026-12-23, accord d'Ulysse)
Installe dans xg_v2/ et lab/ ; ancienne version dans lab/sauvegarde_v2.1/ (35 fichiers verifies). Toute la chaine refaite. Matchs V3 : 0,23234 -> 0,23232 (cotes 0,23242), egalite inchangee.
