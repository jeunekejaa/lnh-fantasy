# Cartes de joueurs dans l'app : déploiement (3 janvier) et mise à jour mensuelle

Principe : les cartes sont calculées **une fois par mois, hors de l'app** (une commande). L'app ne fait que **lire** la carte d'un joueur quand on la demande. Pas de Claude, pas de jetons, pas de calcul dans Apps Script.

## Fichiers
| Fichier | Rôle |
|---|---|
| `labo-cloud/cartes/cartes_lot.sh` | LA commande mensuelle (naissances → données → test Hutson) |
| `labo-cloud/cartes/cartes_naissances.py` | dates de naissance, numéro, photo (API LNH, ≤ 4 req/s, reprise) |
| `labo-cloud/cartes/cartes_donnees.py` | calcule les données de toutes les cartes (code de `fiches_v1/fiche.py` exécuté tel quel + volet fantasy) |
| `labo-cloud/cartes/cartes_2026-27.json` | le résultat (~2,8 Mo, 582 patineurs) |
| `portage/cartes/Cartes.gs` | nouveau fichier serveur : import dans un onglet caché + `carteJoueur()` |
| `portage/cartes/Interface_cartes.html` | bloc à coller dans `src/Interface.html` (rendu + bouton « 🃏 Carte ») |
| `portage/cartes/test_cartes.js` | test Node : mêmes chiffres que `fiche_lane_hutson.html` |

## Le 3 janvier (une seule fois)
1. Dépôt de l'app : copier `Cartes.gs` dans `src/`.
2. Dans `src/Interface.html` : coller **tout** `Interface_cartes.html` juste avant la dernière balise `</body>` (+34 Ko, 12 Ko compressé ; Interface.html passe de 385 à 419 Ko).
3. Dans `src/LNH_Live.gs`, `onOpen()` : ajouter une ligne au menu : `.addItem('🃏 Importer les cartes', 'cartesImporterMenu')`.
4. Déposer `cartes_2026-27.json` dans le dépôt à `cartes/cartes_2026-27.json` (même branche `main` que `bundle.json`).
5. Refaire `bundle.json` comme d'habitude (il doit contenir `Cartes.gs`), monter `version.txt`, pousser.
6. Dans le classeur : 🏒 LNH Live › Mettre à jour le code, F5, puis 🏒 LNH Live › 🃏 Importer les cartes. Attendu : « 582 joueurs ».
7. Vérifier dans l'app : clic sur Lane Hutson → bouton « 🃏 Carte » → Overall 82, 5e sur 197, +8,2 buts, FP 3,23.
8. (Facultatif) Exécuter une fois `cartesInstallerMensuel()` dans l'éditeur : import automatique le 2 de chaque mois vers 6 h.

Aucune nouvelle autorisation Google : la lecture de GitHub (UrlFetchApp) et le classeur sont déjà autorisés.

## Chaque mois
1. Mettre à jour la chaîne du labo d'abord (cases, valeur globale, projections, `volet_2026-27.csv`) : `cartes_lot.sh` **ne recalcule pas les modèles**, il relit leurs sorties.
2. `bash /home/claude/labo-cloud-wt/labo-cloud/cartes/cartes_lot.sh` (≈ 2 min ; `FORCE=1` pour reprendre aussi les photos/numéros, par ex. après des échanges).
3. Le test doit finir par « tous les chiffres ciblés identiques » (sinon le script s'arrête).
4. Déposer le nouveau `cartes_2026-27.json` dans le dépôt de l'app (`cartes/`), pousser.
5. 🏒 LNH Live › 🃏 Importer les cartes (ou attendre le déclencheur du 2).
   Rien d'autre à refaire : ni le code, ni le bundle.
   (Saison 2027-28 : changer le nom du fichier dans `CARTES.FICHIER`.)

## Retour en arrière
- **Cacher les cartes sans toucher au code** : supprimer l'onglet caché « APP Cartes ». Le bouton affiche « Cartes pas encore importées ».
- **Revenir aux données du mois d'avant** : dans GitHub, remettre l'ancienne version de `cartes/cartes_2026-27.json` (historique du fichier), puis Importer les cartes.
- **Tout retirer** : enlever le bloc collé dans `Interface.html`, `Cartes.gs` et la ligne de menu, refaire le bundle, Mettre à jour le code ; supprimer l'onglet « APP Cartes » et le déclencheur `cartesImporter` (Déclencheurs dans l'éditeur). La fiche habituelle du joueur n'a jamais été modifiée : le bloc ne fait qu'y ajouter un bouton.

## Limites connues
- Patineurs de 20 matchs et plus seulement (86 actifs sans carte, tous pour cette raison). Pas de gardiens.
- Lien ESPN → carte par le nom (sans accents) ; si le nom ESPN diffère, on essaie nom de famille + équipe. Un joueur introuvable affiche un message, jamais une fausse carte.
- La carte légère remplace les deux graphiques par saison par de petits tableaux (mêmes chiffres) et n'a pas les bulles d'aide : les explications sont écrites sous les chiffres.
