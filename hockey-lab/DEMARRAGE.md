# Démarrage du labo hockey sur ton ordinateur

## 1. Installer (une seule fois)
1. Installe **Python 3.11 ou plus récent** (python.org ; sous Windows, coche « Add Python to PATH »).
2. Installe **Claude Code** : suis la page officielle https://docs.anthropic.com/en/docs/claude-code/overview (un installateur, puis connexion avec ton compte Claude).
3. Décompresse ce dossier `hockey-lab` où tu veux (ex. Documents\hockey-lab).

## 2. Ouvrir le labo
Ouvre un terminal dans le dossier `hockey-lab`, puis tape :
```
claude
```
Claude Code lit automatiquement `CLAUDE.md` : il connaît le projet, les règles, l'état des modèles et la prochaine étape.

## 3. Première demande à faire (copie-colle)
> Installe le labo : crée `lab/`, décompresse `donnees/donnees-base.tar.xz` dedans, copie les autres dossiers de `donnees/` dans `lab/`, installe les paquets Python (pandas, numpy, scipy, scikit-learn, pyarrow), adapte les chemins des scripts, puis retélécharge les événements et présences LNH 2010-2026 avec `scripts/nhl_dl.py` (et `scripts/shifts_html.py` pour les présences manquantes), les tirs MoneyPuck 2017-2025, et reconstruis les tirs avec `scripts/xg_build.py`. Vérifie chaque étape et dis-moi quand c'est prêt.

Ensuite :
> On reprend l'étape 1 : nos buts attendus donnent-ils d'aussi bonnes projections que ceux de MoneyPuck ?

## 4. À savoir
- Les clés (clé de l'app, clé PuckAPI) : donne-les dans la conversation au besoin. Elles ne doivent jamais être écrites dans un fichier.
- Pour mettre l'app à jour depuis ton ordi, Claude Code aura besoin de cloner le dépôt `jeunekejaa/lnh-fantasy` et du script de déploiement (il est décrit dans CLAUDE.md).
- Les grosses prédictions archivées (.pkl, environ 1 Go) sont restées dans le cloud ; les scripts permettent de les refaire.
