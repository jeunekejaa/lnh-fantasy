# Ligue sans noms v1 : regles ecrites AVANT toute lecture (2026-12-23)
Question d'Ulysse : si on enleve les noms, nos notes suffisent-elles a recreer la LNH ? Et la defense est-elle sous-evaluee dans l'overall ?

## Donnees
- Notes connues a la fin de la saison s (memes formules que les fiches, apprentissage chronologique), saison recreee s+1.
- Developpement : saisons recreees 2018, 2019, 2020. Confirmation : 2021 a 2025. La periode 2020-2025 a deja ete lue pour d'autres questions : ce n'est pas une preuve vierge.
- Alignements : on donne au test qui a joue ou et combien de minutes en s+1 (vrais temps de glace). On teste les notes, pas la prevision des blessures ou des echanges.
- Joueur sans note (recrue) : 25e percentile de sa position, taux par heure.
- Gardiens : tous moyens (pas de note de gardien). Buts dans un filet desert exclus des buts pour et contre.

## A. Defense sous-evaluee ?
Chaque note est deja en buts : valeur par heure x heures jouees en s+1, additionnee par equipe, par match. Si la note est a la bonne echelle, la pente vaut 1.
- Attaque : xG pour ~ (jo + an) + punitions. Defense : -(xG contre) ~ (jd + dn) + punitions. Tout est centre par saison.
- **Critere** : rapport pente defense / pente attaque, bootstrap par franchise. « Defense sous-evaluee » seulement si l'intervalle a 95 % de la confirmation est au-dessus de 1 ; « surevaluee » s'il est sous 1 ; sinon « non demontre ».
- Secondaire : meme chose avec les vrais buts ; et les joueurs qui ont change d'equipe comptes a part.

## B. Joueurs sans noms
Predire buts, passes et points par 60 min en s+1 avec SEULEMENT les notes (7 cases + jo, jd, finition, an, dn, pun) et la position. Ridge, chronologique. Repere : les vraies statistiques de la saison d'avant avec l'age.

## C. Saison simulee
Force d'equipe = notes x pentes apprises sur les saisons recreees precedentes seulement (premiere saison simulee : 2019). Vrai calendrier, Poisson, avantage du domicile de la saison d'avant, egalites tranchees a 50/50, 1000 saisons.
Compare a : points reels de la saison d'avant, rapproches de la moyenne de moitie. Mesures : correlation, erreur moyenne en points par 82 matchs, ecart entre equipes, part des equipes dans la fourchette de 80 %.
Joueurs : production simulee contre la vraie (meilleur marqueur, joueurs de 40 buts et de 90 points, par 82 matchs).

Aucun changement aux fiches ne sera fait sans l'accord d'Ulysse.