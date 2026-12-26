# cases_v1 (2026-12-23)
Les 7 cases de la fiche, chacune une equation de 5 a 15 statistiques (demande d'Ulysse).
Ordre : bruts.py, mesures.py, cases.py dev|conf (tests), notes.py (-> donnees_xg/cases_2026-27.csv et lab/cases_v1/cases.json), puis fiches_v1/fiche.py.

Resultats 2020-2025 (resultats_conf.txt) : passes, attaque, defense, chances et avantage nettement devant la stat seule ; finition et discipline : gain non prouve.
Chances et avantage visent buts + passes, alors que l'ancienne case ignorait les passes : l'ecart juste est celui avec la somme simple a 2 termes (0,582 -> 0,633 et 0,406 -> 0,447, sans intervalle).
Reserve : deuxieme lecture de 2020-2025 (premiere = essai1_*). A confirmer sur les matchs futurs.
Limites : passes tentees non publiees par la LNH ; mesures tres liees entre elles, donc un poids seul s'interprete mal (ex. rondelles perdues en zone offensive : poids positif, signe de possession). La note globale (valeur_v1) n'utilise PAS ces cases.

textes.py : explication de chaque statistique, affichee sur la fiche.
positif.py : essai sans poids negatifs, 2016-2019 seulement. Presque egal partout (chances 0,563 -> 0,558 ; avantage 0,379 -> 0,391). Pas adopte, pas confirme : attendre l'accord d'Ulysse.

## Version installee le 2026-12-23 : sans poids negatifs (accord d'Ulysse)
notes.py utilise positif.py. 2020-2025 : ecart avec la version precedente entre -0,005 (chances) et +0,004 (finition), voir resultats_positif_conf.txt. Troisieme lecture de ces saisons : controle, pas preuve nouvelle. Les statistiques a poids 0 sont nommees sous l'equation. Notes precedentes : lab/cases_v1/cases_avec_negatifs.csv.

## Les poids sont-ils les bons ? (preuve.py, 2026-12-23, mesure seulement)
- preuve_poids.txt : poids appris devant 99,3 a 100 % de 1000 melanges au hasard, tres pres du plafond d'un melange lineaire de ces mesures (ecart 0,002 a 0,019).
- preuve_stable.txt : poids appris sur 2012-18 ou 2019-25 -> notes presque identiques (lien 0,93 a 1,00). Poids INDIVIDUELS flous quand les mesures se ressemblent (ex. buts attendus en chances : 1 a 18 %).
- preuve_equipe.txt : 284 equipes-saisons, temps de jeu reel de la saison suivante utilise. Attaque et passes 0,55, chances 0,52, defense 0,41, discipline 0,08 (non demontre). Note globale 0,59 = points par match 0,59 : EGALITE, donc pas de superiorite prouvee pour predire les equipes.
- Non prouve : superiorite sur les vrais chiffres de HockeyStats (seulement sur leur recette reconstruite, et pour les joueurs seulement).

explique.py (apres notes.py) -> lab/cases_v1/explique.json : familles, raison de chaque poids, traduction de la note en vraies unites, ce qui monte et baisse le joueur. Les notes ne changent pas.
Traduction : pente entre la note predite et la vraie valeur de la saison suivante, saisons 2016-2025 ; estimation, a son temps de jeu actuel.

## Notes en cloche, sans plafond (2026-12-23, accord d'Ulysse)
Note = 50 + 15 x (ecart a la moyenne de la position / ecart type), 20 matchs et plus. Le rang percentile reste dans les colonnes *_rang. Anciennes notes : lab/cases_v1/cases_en_rangs.csv.
La coupe des valeurs a 4 ecarts types est enlevee de cases.py (limite.py, limite.txt) : aucune case ne perd plus de 0,0006 sur 2020-2025 ; gain en avantage numerique (0,446 -> 0,458) non demontre. Les empreintes de cases.py dans GEL.md correspondent a la version d'avant.

## Echelle 0-100 (2026-12-23, demande d'Ulysse) : remplace la cloche sans plafond
0 = le pire, 50 = la moyenne, 100 = le meilleur de la position (20 matchs et plus), lineaire de chaque cote de la moyenne (textes.echelle). Le classement ne change pas. Limite : 100 veut dire « le meilleur ici », donc un 80 dans une case ne vaut pas un 80 dans une autre. Version precedente : lab/cases_v1/cases_sans_plafond.csv.
