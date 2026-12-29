# Bouton « Mettre à jour » plus rapide (côté serveur), brouillon du 28 déc. 2026

Base : `src/` du dépôt (version 2026-12-22 16:18). `avant/` est une copie intacte de cette base. `apres/` contient la version modifiée. Le diff complet est dans `vitesse.diff`.
Fichiers touchés : `LNH_Live.gs`, `App.gs` et un nouveau fichier, `Vitesse.gs`.

## Ce qui change, et le gain estimé (chronométrage du 28 déc. : 31,5 s)
Presque tout ce que le bouton télécharge est **déjà** mis en cache (de 1 h à 12 h selon la donnée). La lenteur vient du clic qui tombe juste après une expiration : c'est lui qui paie le téléchargement. Par exemple, les arénas ont pris 3,5 s le 28 déc. parce que leur cache de 12 h venait d'expirer.

| # | Changement | Gain estimé |
|---|---|---|
| 1 | **Préchauffage** (`warmCaches`, toutes les 30 min) : ces caches sont recalculés environ 45 min **avant** leur expiration. Les durées de vie ne changent pas : arénas et discipline 12 h, modèle de match et adversaires 6 h, force des équipes et % possédé 3 h, équipes LNH et blessures 1 h, recrues et % d'arrêts 12 h, feuilles MoneyPuck et Trios DFO 3 h. Le code du bouton est le même ; il trouve simplement le cache plein. | 2 à 6 s (jusqu'à 3,5 s de plus quand les caches de 12 h expirent) |
| 2 | **Fin de mise à jour hors du bouton** : nouvelles du jour, archives des blessures et des transactions, registre des cotes. Elle s'exécute après l'écriture des données et ne change donc pas ce que l'app reçoit. Le bouton la saute seulement si le préchauffage a tourné depuis moins de 75 min. | 1,6 s (mesuré) |
| 3 | **Feuilles d'équipe déjà reconnues** (`TEAM_SHEET_IDS`) : on ne relit plus 12 fois A1:B1. L'en-tête est revérifié sans coût dans les lectures existantes (A1:B au lieu de B2:B, A1:I au lieu de B2:I). | 0,8 à 1,5 s sur les 2,0 s de « repérer les feuilles » |
| 4 | **Présences** : la feuille « APP Glace » n'est plus effacée puis réécrite quand son contenu serait identique. | 0,3 à 0,8 s |
| 5 | **Calendrier** : au premier clic du jour (balayage de toute la saison), les pages hebdomadaires sont lues d'un seul coup (`fetchAll`). Si la chaîne `nextStartDate` n'est pas celle prévue, on relit page par page comme avant. | 1 à 2 s, une fois par jour |

**Estimation réaliste : 31,5 s → 22 à 25 s.** Les 10 s ne sont **pas** atteintes avec ces seuls changements. Pistes suivantes, par ordre de rentabilité :
- mettre en cache 10 min les transactions ESPN : 17 requêtes à chaque clic, 1,3 s. Ça change la fraîcheur du fil, donc c'est à décider ;
- lire les 12 feuilles d'équipe **avant** les écritures LNH Live / GAF, pour éviter le recalcul forcé (1,1 s sur la première lecture). Il faut d'abord vérifier que la colonne I ne dépend pas de ces feuilles ;
- lire les 12 feuilles en un seul appel avec l'API Sheets avancée (`batchGet`). Ça demande de changer le manifeste ;
- garder « LNH Cache » et « LNH Parties » en mémoire (3,3 s pour la lecture des matchs) ;
- au-delà, il faut changer l'architecture : le calcul complet passerait en arrière-plan et le bouton ne referait que le direct.

## Preuve : `harnais/` (Node, aucune dépendance), à lancer avec `sh harnais/lancer.sh`
Le harnais utilise des réponses enregistrées et déterministes (`world.js` : 32 équipes, 704 joueurs, environ 650 matchs, ligue ESPN de 12 équipes) et une horloge figée. On part du même état pour les deux versions, puis on compare **octet par octet** la sortie de `refreshFromApp(); getAppData()` d'`avant/` et d'`apres/` (`resultat.txt`).
- A. cache frais ; B. caches expirés avec préchauffage ; C. sans déclencheur (repli) ; D. premier clic du jour ; E. cache entièrement vidé ; F. en-tête d'une feuille d'équipe modifié ; H. présences déjà à jour : **IDENTIQUES** (609 474 octets). En C et en H, le classeur entier est aussi identique.
- G. témoin négatif (un facteur d'aréna altéré de 0,001) : DIFFÉRENT, détecté.
- App.gs et LNH_Live.gs modifiés, mais sans Vitesse.gs (`SANS_VITESSE=1 sh harnais/lancer.sh`) : identique.
- Nombre d'appels pendant le clic en B : lectures 57 → 39, écritures 37 → 34, requêtes 471 → 369, lots `fetchAll` 28 → 16.
- Limites : les données sont synthétiques ; ESPN n'a ni calendrier ni transactions, et la simulation et les Gardiens DFO ne sont donc pas exercés (identiques des deux côtés). Les formules du classeur ne sont pas simulées.

## Risques
- Préchauffage : quand le cache vient du déclencheur, il peut dater d'avant le clic, mais jamais plus que la durée de vie qui existe déjà. Si une entrée est évincée tôt, le bouton recalcule comme avant.
- Les entrées qui écrivent une feuille (MoneyPuck, Trios DFO) et la fin de mise à jour s'exécutent sous le verrou de `run_`. Un clic pendant ce temps attend au plus quelques secondes.
- Mémoire des feuilles d'équipe : si un en-tête change, la feuille est retirée de la mémoire au clic suivant. Le résultat est identique (scénario F).
- Quota des déclencheurs : 48 exécutions par jour, d'environ 1 à 8 s chacune.
- Le registre des cotes (11 h) dépend maintenant du préchauffage quand l'app est la seule à cliquer : il passe toutes les 30 min, donc dans le créneau 11 h–midi.

## Déploiement du 3 janvier
1. Rebaser `vitesse.diff` sur le `src/` du jour (le diff part de la version du 22 déc.), puis relancer le harnais.
2. Ajouter `Vitesse.gs` et les deux fichiers modifiés au `bundle.json` (« Mettre à jour le code »).
3. Dans Apps Script, exécuter **`warmInstall()`** une fois. Ça crée le déclencheur et lance un premier préchauffage.
4. Le lendemain, comparer `LAST_TIMING` (`?what=ver`) avec les 31,5 s.

## Retour en arrière
- Immédiat, sans redéployer : exécuter `warmUninstall()`. Le déclencheur est supprimé, et le bouton refait aussitôt la fin de mise à jour et recalcule ses caches comme avant.
- Complet : redéployer l'ancien `bundle.json`. La propriété `TEAM_SHEET_IDS` est inoffensive et peut rester.
