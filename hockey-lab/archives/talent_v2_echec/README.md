# Talent v2 : joueur separe de son equipe. NON RETENU (2026-12-22)
impact2.py (24 versions : effet equipe-saison, profil individuel, memoire, retenue), duel2.py dev, dev3.py (combinaisons), plafond.py.
Reglage 2015-2019, correlation moyenne avec la saison suivante (xG relatif de MoneyPuck et buts relatifs ; tous et joueurs qui changent d'equipe) :
- MoneyPuck 0,3200 ; v1 0,3189 (-0,0011 [-0,0125 ; +0,0101]) ; meilleure v2 seule 0,3023 ; v1 + v2 0,3168.
- L'effet d'equipe aide un peu le nouveau calcul (0,2960 -> 0,3023), sans depasser v1. Les ecarts entre les 24 versions sont petits.
- Plafond (pairs/impairs, meme saison, donc optimiste d'une saison a l'autre) : buts relatifs 0,407 [0,333 ; 0,472] ; xG relatif 0,657 [0,628 ; 0,683], calcule avec NOTRE xG alors que la cible du duel est celui de MP.
- 2020-2025 N'A PAS ete lu avec ces cibles : le test final reste disponible (duel2.py conf <version>). Reserve : ces saisons ont deja servi dans talent_v1 avec d'autres cibles.
- Piste : EDGE (vitesse, tirs, zones) deja dans donnees/edge, 2021-22 a 2024-25 seulement.