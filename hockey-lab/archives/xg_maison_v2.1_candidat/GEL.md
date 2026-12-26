# Gel avant confirmation — xG v2 (2026-12-22)
Ecrit AVANT d'avoir regarde un seul resultat de notre modele v2 sur 2020-2026.
Exception declaree : `diag_vu.py` a compare MoneyPuck a un etalon fixe (pas un candidat) sur 2014-2026 ; aucun choix n'en decoule.
- Variables : FULL de feat.py sans tstate ; meme seconde = 1 s (prudent). Minuteries de penalite interdites.
- Modele : moyenne de 2 LightGBM (31 feuilles x400, 63 feuilles x300), poids 0,9 par saison, reentrainement a la mi-saison.
- Niveau : K=1500 buts. Talent du tireur : K=60 buts attendus.
- Critere 1 : log loss contre MoneyPuck hors avantage numerique (l'AN de MoneyPuck contient la fuite des minuteries), IC par match.
- Critere 2 : modele P, buts du reste de la saison, variante « maison enrichi » contre MoneyPuck, IC par joueur. Passes et points : secondaires.
- Une seule lecture : conf = 2021-2025 ; live = 2026-27 (tirs seulement).

# Gel v2.1 (2026-12-22, apres lecture de la confirmation v2)
Defauts trouves dans v2 : type de tir vide = but (fuite minime) ; changement de saisie LNH vers 2022-2023 non suivi.
- v2.1 = v2 + type vide remplace par le type le plus courant + saison en variable + poids 0,5 par saison + entrainement depuis 2014.
- Choisi sur 2024 et 2025, qui deviennent donc des saisons de DEVELOPPEMENT pour v2.1 (2021-2025 n'est plus une confirmation).
- 2026-27 : aucune prediction v2.1 vue avant ce gel, mais ventilations v2 deja regardees (elles ont inspire la correction). Test presque propre, une seule lecture.
- Vraie confirmation : matchs joues APRES le 2026-12-22.
