# Ligue sans noms v1 (2026-12-23)
Recreer la saison suivante avec seulement nos notes. Regles ecrites avant lecture : GEL.md. ligue.py dev|conf ; resultats_*.txt. Une seule lecture de 2021-2025. Entre dev et conf, seul un nom de colonne en double a ete corrige.
- **Critere (chances contre) : defense sous-evaluee NON DEMONTRE.** Rapport defense / attaque 1,15 [0,91 ; 1,38]. Secondaire, vrais buts : 2,00 [1,25 ; 2,89], mais 1,03 [0,37 ; 1,91] sur 2018-2020 et les gardiens s'y melangent.
- Attaque et defense sont toutes les deux trop prudentes en chances : pentes 1,68 et 1,92 (1 = juste).
- Joueurs : les notes seules prevoient aussi bien que les vraies statistiques + age (points 0,818 contre 0,818).
- Equipes : erreur 11,0 points par 82 matchs, contre 11,1 pour les points de la saison d'avant (egalite) et 13,6 si toutes egales. Fourchette de 80 % juste 60 % du temps : simulation trop sure d'elle.
- 45 % des ecarts de buts contre ne viennent pas des chances accordees : gardiens et hasard, absents de nos notes.
- Limites : vrais temps de glace de la saison recreee donnes au test ; recrues = 11 % des minutes, note fixe.
## Exploration apres lecture (exploration.py)
Multiplier attaque, defense et finition (1,57 / 1,97 / 2,05, appris sur 2018-2020) fait un peu MOINS bien sur 2021-2025 (0,668 contre 0,681 ; ecart [-0,024 ; -0,004]). Non retenu. Slavin passerait de 16e a 14e, Hughes de 2e a 3e. La finition est instable : pente 2,05 puis 0,75.