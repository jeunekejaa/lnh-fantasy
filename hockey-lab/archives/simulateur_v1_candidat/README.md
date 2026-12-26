# Simulateur classement + series, candidat v1 (2026-12-22)
V2.1 (victoire) + structure D (egalite a 60 min, a=0,2403 b=-0,4355 en (P-0,5)^2, ajuste sur DEV) ; prolongation = taux domicile appris sur l'entrainement ; victoire reg. deduite pour reproduire V2.1.
Forces figees a la date de depart + incertitude de force par simulation et par equipe, sigma=0,2 (choisi sur 2016-2018 au critere fixe d'avance : log loss des qualifications), confirme une fois sur 2021-2025.
Regles verifiees : qualifies, rangs de division et confrontations de 1re ronde identiques aux donnees officielles sur les 8 saisons.
Limites : ROW simule sans distinguer la fusillade (depart 2016-2018), departages tete-a-tete et differentiel non simules (hasard), series jouees avec forces figees.
10 000 simulations : ecart moyen 0,1-0,3 pt vs 50 000, max 1,8 pt.
