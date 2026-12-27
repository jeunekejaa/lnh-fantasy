# Labo cloud (fantasy) — sauvegarde

Ce dossier est la copie durable du labo cloud de Claude (claude.ai). Le dossier de travail du cloud peut être effacé à tout moment (c'est arrivé le 26 déc. 2026) : **tout ce qui compte doit être poussé ici**. Les gros fichiers (matchs LNH, tirs, MoneyPuck) ne sont pas ici ; ils se rebâtissent.

Branche `labo-cloud` seulement. **L'app (`src/`) n'est jamais touchée depuis cette branche.** Gel des modèles de l'app jusqu'à l'audit du 3 janvier 2027.

## Dossier de décision
Audit du 3 janvier 2027 : https://claude.ai/artifact/S5aqSzbbkewFWZnN2ui7kA (toutes les conclusions et chiffres).

## Noms
- **Professeur Xavier** : modèle actuel de l'app.
- **Doctor Strange** : nouveau modèle des patineurs (formule K par stat et poste, demi-vies, rôle, base v7.1 par stat honnête + corrections : xG, chance façon Kodo, mérite, confiance de l'entraîneur). Reste de saison 14,452 vs Xavier 14,621 (−0,169 [−0,229 ; −0,107], 7/8) ; égalité sur 2026-27 au 22 déc.
- **G6** : FP des gardiens (−7 % vs K20). **g-1.0** : départs des gardiens.
- **xG V4** = xG v2.2 du labo Claude Code (`hockey-lab/xg_v2/`). Remplace xG v3 (abandonné le 26 déc. 2026 : V4 meilleur tir par tir, égalité dans Strange).
- **Règle d'ajout** : valeur = (projection − 1,5) × matchs jusqu'à dimanche ; +180 FP/saison vs W0P, +71 vs « Que faire ? ». Limite de la ligue : autant d'acquisitions par semaine que de jours avec match, plusieurs le même jour permis.

## Règles
Chronologique strict ; IC bootstrap par joueur ; placebo ; données manquantes ≠ 0 ; jamais de clé, cookie ou mot de passe dans un fichier.

## État de la reconstruction (26 déc. 2026, soir)
Scripts récupérés dans `scripts/` (58). À rebâtir : données LNH et MoneyPuck, base v7.1, xG V4, Strange production, G6, portage pour l'app (mode ombre), volet fantasy des cartes.
