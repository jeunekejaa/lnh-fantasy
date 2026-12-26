# Gel match V3 (2026-12-22), ecrit AVANT toute comparaison aux cotes
- Modele principal : regression logistique, ensemble « tout », C=0,003, entrainee sur toutes les saisons passees depuis 2013 (choisi sur 2016-2019).
- Version soir (r_) = joueurs habilles et gardien partant reels : meme information que la cote de fermeture. Version matin (e_) = alignement du match precedent, gardien partant reel.
- Marche : cotes de fermeture 2020-2026, marge retiree proportionnellement (comme V2.1). Etalon plus dur : marche recalibre sur les saisons passees.
- Critere 1 : Brier V3 soir contre marche, IC par date. Critere 2 : melange marche + V3 (poids appris sur saisons passees) contre marche recalibre.
- Reserve : 2021-2025 a servi a regler le xG v2.1 (pas le modele de matchs) ; la constante d'effet du pointage vient de toutes les saisons. Confirmation finale = matchs futurs.
