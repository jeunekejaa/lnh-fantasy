# Modele de matchs V3, candidat (2026-12-22)
Regression logistique sur : force d'equipe (xG maison ajuste au pointage), impact isole de chaque joueur (regression ridge sur 5,6 M de sequences), production, avantage numerique, penalites, gardien partant, calendrier. 100 % donnees LNH + xG maison.
Ordre : seq.py, impact.py ev|pp, traits.py, dev.py, dev2.py, marche.py ; choix figes : GEL.md ; controles : traits_audit.py, impact_audit.py, audit_cmp.py.

| 2020-2026, 7 955 matchs | Brier | ecart vs fermeture |
|---|---|---|
| Cotes de fermeture | 0,23242 | |
| V3 soir (joueurs habilles + partant reels) | 0,23234 | -0,00009 [-0,00111 ; +0,00098] : egalite |
| V3 matin (alignement precedent, partant reel) | 0,23274 | +0,00032 [-0,00071 ; +0,00133] : egalite |
| V3 sans joueurs | 0,23352 | +0,00110 [+0,00020 ; +0,00203] |

- Melange marche + V3 (2021-2026) : -0,00040 [-0,00101 ; +0,00024] vs marche recalibre ; poids appris 0,57 / 0,47. Prometteur, NON demontre.
- Mises simulees a la fermeture : +1 a +2 %, intervalles qui contiennent zero. NON demontre.
- DEV 2016-2019 : 0,23824 (4 854 matchs) ; V2.1 y etait a 0,2408 (4 640 matchs, pas exactement les memes).
- Fuites : variables identiques quand le futur est efface (11 428 et 14 717 matchs) ; meme controle sur l'impact des joueurs.
- Reserves : 2021-2025 a servi a regler le xG v2.1 ; « matin » connait encore le vrai partant ; vraie preuve = matchs futurs horodates.