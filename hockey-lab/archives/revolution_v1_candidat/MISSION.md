# Regles communes de l'equipe (lire en entier, une fois)
But : trouver une mesure de hockey que personne ne publie et qui ajoute de l'information a TOUTES nos statistiques. Un echec bien prouve vaut mieux qu'un faux succes. Ne jamais embellir.
Racine du projet = <racine du labo> ; Python = <dossier de travail>\.venv\Scripts\python.exe ; Windows PowerShell 5.1.
Avant Python : $env:PYTHONIOENCODING='utf-8'; $env:OMP_NUM_THREADS='1'
## Donnees (lecture seule), saison y = annee de debut (2016 = 2016-17), saison reguliere
- lab/revolution_v1/ev_{y}.parquet : tous les evenements. game per t typ own(equipe) H A x y zone sit hs as_ p1 p2 goalie reason. t = secondes depuis le debut du match. x,y tournes : la LOCALE attaque toujours vers x>0 (filet a x=89, bleue a 25). zone = du point de vue de own. sit = 4 chiffres : gardien visiteur, patineurs visiteurs, patineurs locaux, gardien local (1551 = 5 contre 5). hs/as_ = score AVANT l'evenement. typ : faceoff hit shot-on-goal missed-shot blocked-shot goal giveaway takeaway penalty stoppage period-start period-end...
  p1 = gagnant mise au jeu, frappeur, tireur, fautif, ou auteur du revirement/vol ; p2 = perdant, frappe, bloqueur, victime, ou passe 1 sur un but. Pieges : blocked-shot, own = equipe du BLOQUEUR ou du TIREUR selon l'epoque (verifie avec l'equipe de p1) ; passes notees seulement sur les buts ; revirements 2 fois plus notes depuis 2023.
- lab/revolution_v1/pr_{y}.parquet : toutes les presences. game team pid G(gardien) a b (secondes debut/fin).
- lab/xg_v2/xg_final.parquet : tirs non bloques avec buts attendus. season game t team opp shooter goalie goal ev X Y dist sk_for sk_ag en F0..F5 (attaquants sur la glace) A0..A5 xg_cal (xG) xg_tal (xG + talent du tireur).
- lab/xg_v2/jm_{y}.parquet : joueur-match (game date pid team opp pos toi toi_ev...). lab/match_v3/matchs_{y}.parquet : game date H A hs as_ fin (chemins a verifier avec Glob).
- donnees/edge/{pid}_{saison}.json : vrai suivi officiel LNH (vitesse, distance, zoneTimeDetails...), 2021-22 et apres. donnees/nhl_stats/*.json : rapports officiels.
## Banc d'essai obligatoire : revolution_v1/banc.py (lis son docstring)
from banc import juge, D, cumul, key. juge({nom: serie}) dit si la mesure ajoute a nos 62 stats + age + glace pour prevoir la saison suivante (2016-2019). Le bruit pur donne environ +/-0,002. Dis combien de variantes tu as essayees.
## Interdits
- 2020 et apres est VERROUILLE pour tout choix ou score de prevision (pas de variable CONF). Exception : verifier une reconstruction contre EDGE, qui n'existe qu'apres 2021.
- N'ecris QUE dans revolution_v1/<ton dossier>/ et lab/revolution_v1/<ton dossier>/. Ne modifie ni ne supprime rien d'autre. Aucun acces internet, aucune installation, aucun sous-agent.
- N'utilise jamais une information posterieure a ce qu'elle doit prevoir.
## Economie
Ordinateur partage par 6 agents : un seul processus a la fois, 1 fil, moins de 3 Go de memoire, numpy vectorise, chaque commande en environ une minute. Economise les jetons : sorties courtes, environ 25 appels d'outils au plus, scripts plutot que longues reflexions. Arrete-toi des que la reponse est claire.
## Rapport final (moins de 350 mots)
1) verdict : tient / ne tient pas / fragile. 2) chiffres exacts du banc pour ta meilleure mesure et nombre de variantes essayees. 3) le fait le plus surprenant sur le hockey, avec intervalle. 4) 5 noms du haut et 5 du bas en 2019 si c'est une mesure de joueur. 5) la fonction a appeler pour refaire la mesure sur toute saison : fichier mesure.py avec mesures() qui renvoie un dict nom -> Series (pid, season) pour 2010-2026, sans rien juger. 6) limites.