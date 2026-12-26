# revolution_v1 (23 dec. 2026) : nouvelle mesure de la DEFENSE, CONFIRMEE et ADOPTEE sur les cartes le 26 dec. 2026 (defense seulement)
Neuf idees testees par neuf sous-agents sur les vieilles saisons (cibles jusqu'a 2020-21), avec un banc commun (banc.py) : une mesure doit ajouter a TOUTES nos stats. Puis une seule lecture de 2020-2025 (GEL.md, synthese/final_conf.txt).

| Correlation avec la saison suivante, 2020-2025 | cartes | condense | revolution | revolution - condense |
|---|---|---|---|---|
| Defense 5c5 | 0,421 | 0,437 | 0,448 | [+0,006 ; +0,017], 5/6 |
| Attaque 5c5 | 0,618 | 0,639 | 0,644 | [+0,002 ; +0,008], 6/6 |
| Difference de buts (secondaire) | - | 0,431 | 0,437 | [+0,002 ; +0,011], 6/6 |
Joueurs qui changent d'equipe (756), defense : 0,317 -> 0,353, revolution - cartes [+0,011 ; +0,065].
Les autres cases ne gagnent rien : garder le condense.

## Dossiers
- rondelle : zone de la rondelle a chaque seconde, reconstruite sans camera. Accord avec EDGE 2022-2025 a forces egales : 0,864 attaquants (part des tirs : 0,821), 0,713 defenseurs (0,691, ecart non prouve). Toutes situations confondues, la part des tirs fait mieux. RETENU.
- chimie : etouffeur (tirs de chaque adversaire) et multiplicateur RETENUS. Chimie des duos minuscule et imprevisible ; styles d'equipe : aucun signe.
- heritage : heritage du joueur, ECHEC. Fins de presence RETENUES. Fatigue : surtout payee en defense.
- futur : valeur des gestes RETENUE pour la defense ; changement de valeur, rien de plus que le xG.
- vote : vote des entraineurs, ECHEC pour prevoir. Le vote adverse existe et se repete chez les attaquants (0,61).
- gardiens : geler la rondelle est une signature stable (0,65 ; 0,72 apres un changement de club) mais ne prevoit pas les buts.
- special : ECHEC en unites speciales. Le simple avec/sans aide en desavantage, fragile une fois le contexte corrige.
- finition : ECHEC. Plafond 0,50 attaquants, 0,17 defenseurs.
- ligue : plafond du classement, environ 7,0 points d'erreur pour un devin parfait. Notes 9,7, points de l'an passe 11,1 (2016-2021). Pas de loi vedette ou maillon faible detectee.
- plafond : precision maximale par case. synthese : table commune, melange final, noms.py -> donnees_xg/defense_revolution_2026-27.csv.

## Limites
Environ 90 essais avant le gel : gain du developpement optimiste, seul le chiffre 2020-2025 compte. Les cibles 2020-2025 avaient deja ete lues pour d'autres modeles. Parametres de la rondelle appris sur EDGE 2021-22 (temps de zone, jamais les resultats a prevoir). Contribution de chaque mesure non separee sur 2020-2025. A confirmer sur 2026-27.
Refaire : cache.py, puis rondelle/heritage/futur/chimie, synthese/table.py, ajout.py, noms.py.
## Cartes
synthese/defense_v2.py ecrit les notes et les explications ; synthese/controle_overall.py compare l'overall avant/apres sur 2020-2025 : buts nets 0,353 -> 0,358 [+0,001 ; +0,009], chances nettes 0,406 -> 0,413 [+0,003 ; +0,012], defense 5c5 0,402 -> 0,428 [+0,012 ; +0,040].
