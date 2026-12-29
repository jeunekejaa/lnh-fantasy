# Interface « idéale » pour téléphone — branche `interface` de lnh-fantasy (depuis `bascule-strange`, 3c51546)

But : l'app est trop chargée et lente sur téléphone. Ulysse n'utilise que Semaine, Que faire, parfois Équipes, Ligue, Chercher,
et dans Stratégie seulement la carte « Calibration des chances de victoire ». **Règle : chiffres et conseils affichés identiques.**

## Ce qui a bougé où

| Avant | Après |
|---|---|
| Barre : Semaine · Que faire · Équipes · Ligue (Classement, Transactions) · Plus (Échanges, Joueurs libres, **Chercher**, Prédictions, Stratégie, Modèle) | Barre : Semaine · Que faire · Équipes · Ligue (Classement, Transactions, **Calibration**) · **Chercher** · Plus |
| Toucher « Plus » ouvrait (et calculait) Échanges | Toucher « Plus » ouvre un **menu sans calcul** : Échanges, Joueurs libres, Prédictions, Stratégie, Modèle, Calibration. Chaque page se calcule seulement quand on l'ouvre |
| Calibration : au milieu de Stratégie (10 cartes) | **Ligue › Calibration** (la même carte, seule : `stratCal()`), aussi dans le menu Plus ; elle reste aussi dans Stratégie |

Rien n'est supprimé. Le bouton ↻ **Mettre à jour** (données + nouvelle version du code, et la bannière ⬆️ « nouvelle version installée ») est dans l'en-tête de **toutes** les pages : il n'a pas bougé. Aucun bouton essentiel ne vivait dans les pages déplacées (Stratégie : seulement le journal des cotes ; Modèle : texte).
Ordinateur (≥ 900 px) : même menu latéral, avec Calibration sous Ligue et Chercher au premier niveau.

**Accroche des cartes d'équipes** : si une fonction `openTeamCard(abr)` existe (déclarée avec `function` ou `const`, n'importe quel `<script>` de la page), toucher une équipe LNH (« C · MTL » dans `.pos`, une puce « vs TOR », ou tout élément `data-nhl="MTL"`) l'appelle avec l'abréviation ; les équipes sont alors soulignées en pointillé (classe `tc-on` sur `body`). Sans `openTeamCard` : aucun effet, aucun changement de HTML. Le nom d'un joueur ouvre toujours sa fiche. Test : `outils/test_accroche.js` (OK).

## Vitesse (Chrome sans écran, 390×844, CPU ×4, médiane de 5 essais, ms)

Instantané réel du 26 nov. (jeudi, 12 équipes, 602 joueurs libres, duels) :

| Mesure | Avant | Après |
|---|---|---|
| Ouverture : données reçues → premier affichage utile | 858 | **397** |
| Ouverture : tout fini (bandeau ★ compris) | 914 | 602 |
| « Mettre à jour » : données reçues → affichage | 642 | **217** |
| Semaine / Que faire / Équipes | 73 / 430 / 145 | 63 / **236** / 138 |
| Classement / Transactions / Chercher | 70 / 142 / 23 | 68 / 145 / 22 |
| Calibration (avant : tout Stratégie) | 283 | **46** |

Instantané du lundi 28 déc. (semaine complète à planifier, Strange) : **Que faire 9 154 → 1 664**, Calibration 86 → 15 ; le reste est pareil (± 20 ms, bruit).
Fichiers : `mesures/final_*.json` ; outils : `outils/mesure.js`, `outils/profil.js` (profil CPU), `outils/stub.js`.

### D'où vient le gain
1. `dayLineup` (meilleur alignement d'un soir, appelé des dizaines de milliers de fois par le plan de la semaine) : la valeur joueur × soir et « joue ce soir » sont gardées en mémoire (`dlvCache`) ; tri par insertion stable sur des paires (joueur, valeur) ; `planFp` ne fabrique plus les listes, seulement le total. Mêmes comparaisons, mêmes additions dans le même ordre.
2. `powerH` (échanges) et `duelOdds` (chances des 6 duels, aussi utilisé par la Calibration) : mêmes valeurs, gardées dans la même mémoire.
3. Semaine s'affiche **avant** le calcul de « Que faire » ; le bandeau ★ (« N gestes recommandés ») est inséré juste après, à la même place, avec le même texte. Le calcul reste en mémoire : ouvrir Que faire ensuite ne le refait pas.
4. `mobileFit` mesure tous les tableaux en une seule mise en page.
5. Rien de « Plus » n'est calculé avant d'être ouvert ; Calibration n'affiche que sa carte. Aucun nombre de tirages aléatoires n'a été réduit.

La mémoire est vidée quand les données changent (nouvel instantané), au changement de jour fantasy, et par `applyPending` / `applyOvr` (seuls endroits où statut, blessure « Mon info » ou alignement d'un joueur changent).

## Preuve : chiffres identiques
- `outils/compare.js` : HTML rendu avant/après, **identique** pour Semaine, Que faire, Équipes, Classement, Transactions, Chercher, Calibration, « Mettre à jour », plus : recherche « ma » et « MTL », une autre équipe, les 4 objectifs de Que faire, le point de vue d'une autre équipe, le duel d'une autre équipe, 4 fiches de joueur (21 rendus), sur 2 instantanés (jeudi et lundi). Avec `--tous`, les 7 pages de Plus aussi (Prédictions avec graine fixée) : 28/28 identiques. Seule différence voulue : la barre de sous-onglets de Ligue (bouton « Calibration » en plus), retirée avant la comparaison (`--sansseg`) ; Chercher n'a plus la barre de Plus au-dessus.
- Calcul serveur des chances (`calOdds_`, même code évalué avec des bouchons) : mêmes chances qu'avant (`outils/test_calodds.js`).
- Captures téléphone 390×844 : `captures/avant_*.jpg` et `captures/apres_*.jpg` (+ `apres_plus.jpg`, le menu).
- `integration_audit/run_tous.sh` : tout au vert ; projet chargé sans collision de noms.

## Correctif trouvé en route (commit séparé 9d10af5, src/App.gs)
`calOdds_` (prédiction du lundi + feuille « APP Cal jour », qui nourrissent la carte Calibration) prenait le **dernier** `<script>` de Interface.html. Depuis l'ajout des blocs cartes et journal (92c7c8f), ce n'est plus le script principal : « duelOdds is not defined », plus aucune prédiction du lundi ni ligne « APP Cal jour » notée côté serveur. Il prend maintenant le bloc qui contient `function duelOdds(`. Le journal du navigateur (`logCal`) n'était pas touché.

## Risques
- Mémoire de `dayLineup`/`duelOdds` : si un futur code change un joueur (statut, équipe, `_ov`) ailleurs que dans `applyPending`/`applyOvr` sans nouvel instantané, il devra vider `DLV = null`.
- Bandeau ★ différé : pendant ~0,3 s (jeudi) à ~1,5 s (lundi, CPU ×4) après l'affichage de Semaine, la page calcule encore (un toucher attend la fin du calcul). Avant, rien ne s'affichait pendant ce temps.
- Barre à 6 boutons : étiquettes en 11 px, testées à 390 px de large ; sur un écran de 320 px elles se serrent.

## Retour en arrière
Tout est sur `interface` en 7 commits. Tout annuler : ne pas fusionner. Garder la vitesse sans la nouvelle navigation : `git revert 2b19fe8`. Garder seulement le correctif serveur : `git cherry-pick 9d10af5`. À la publication, reconstruire `bundle.json`/`version.txt` (tools/build_bundle.py) comme d'habitude.
