# Valeur globale v1, candidat (2026-12-23) : duel contre la methode de HockeyStats
saisons.py (composantes par saison), duel_hs.py dev|conf. Gel : GEL.md, SHA256SUMS_GEL. Lecture unique 2020-2025 : resultats_conf.txt.
L'adversaire est leur recette PUBLIEE (RAPM a memoire, AN, DN, punitions, buts - buts attendus, moyenne 3 ans), reconstruite avec nos donnees et reglee a son avantage. Ce ne sont PAS leurs chiffres ni leur xG.
| 2020-2025 | leur recette | nous (fige) | ecart |
|---|---|---|---|
| Joueur, buts reels 5c5 relatifs saison suivante (n=3 665) | 0,299 | 0,353 | +0,054 [+0,034 ; +0,074], 6/6 saisons : critere 1 ATTEINT |
| Equipes, diff. de buts saison suivante (n=192) | 0,695 | 0,691 | -0,005 [-0,062 ; +0,062] : critere 2 NON atteint, egalite |
- Leur recette + stats visibles + apprentissage : 0,388 ; notre version apprise (secondaire) 0,397. Une bonne part de l'avance vient des stats visibles, de l'age et de l'apprentissage.
- Points/60 seuls : 0,297, egal a leur recette.
- Changent d'equipe (n=773) : 0,238 contre 0,210, sans intervalle calcule.
- Retirer la chance au filet de leur note : pas mieux chez les joueurs (hypothese de depart fausse).
- « GLOBALE nous » (joueur 0,380, equipes 0,725) semble meilleure en 2020-2025 mais PAS choisie avant lecture : a confirmer sur des matchs futurs.
- Conditions de hockeystats.com (2 avril 2026) : pas de copie en masse, pas d'outil automatise, pas de produit concurrent avec leurs donnees. Rien de leur site n'est utilise ici, ni donnees/hockeystats/.
- A corriger ensuite : tirs rates « trop courts » (depuis 2023-24) encore comptes dans notre xG.
## Note globale (2026-12-23)
note.py -> donnees_xg/valeur_globale_2026-27.csv : formule figee « NOUS addition » en buts par 84 matchs, contre un joueur moyen de la meme position. Echelle prudente (pente de 1,9 chez les equipes) : bonne pour classer, moins pour le chiffre exact. Finition creditee au tireur : passeurs probablement sous-estimes. resultats_conf_xg22.txt = relecture de controle apres l'adoption du xG v2.2, pas une nouvelle preuve.

## Overall, Attaque, Defense (2026-12-23, accord d'Ulysse)
Le total ne change pas. Attaque = jeu offensif 5c5 + finition + AN ; Defense = jeu defensif 5c5 + DN ; Punitions a part. Attaque + Defense + Punitions = total. Le jeu 5c5 est coupe en prevoyant separement chances creees et accordees (memes variables, reste nul). Echelle 0-100 par position (cases_v1/textes.echelle).
Controle : overall_test.py, resultats_overall.txt. 2020-2025, face a l'effet isole seul : attaque 5c5 meilleure (att. 0,673 contre 0,623 ; def. 0,576 contre 0,513) ; defense 5c5 un peu meilleure chez les attaquants (0,425 contre 0,407), egalite chez les defenseurs (0,387 contre 0,382). Valeur totale par minute : egalite. Partie DN non testee ici. Periode deja lue plusieurs fois.
