# Bilan des prévisions — 15 au 28 déc. 2026 (jour par jour)

Écrit le 29 déc. 2026. Chaque prévision n'utilise que les matchs **d'avant** le jour prédit (chronologie stricte). Prévision = FP/match projeté, comparé aux FP réels du match (barème de la ligue, +1 tour du chapeau).

- **Données** : `lab/sk.pkl` (jusqu'au 22 déc.) + 25 matchs du 26 au 28 déc. téléchargés par `maj_bilan.py` (= `journal_modeles/maj_donnees.py`, sorties dans `lab/bilan_2sem/`, rien d'existant écrasé). Pas de matchs du 23 au 25 ; ceux du 29 n'étaient pas finis.
- **Modèles** : Strange (formule réglée 2026 + ridge de production), Xavier (formule app + ridge Xavier), naïf (moyenne de la saison à date), app journalisée (`journal/2026-12-28_hebdo_app.csv`, le 28 seulement).
- **Contrôle** : projections recalculées au 26 déc. = `projections_2026-27.csv` à 0,0005 près.
- **xG** : le xG V4 s'arrête au 22 déc. Pour les 26-28, les variables xG sont calculées sur les matchs qui ont du xG (un match sans xG ne compte pas comme 0).
- **Patineurs** : 3 231 matchs-joueurs sur 90 matchs (9 sans base v7.1 retirés).

## Jour par jour (patineurs) — `bilan_jour.csv`
| Jour | Matchs | Pat. | FP réels | Biais S / X / naïf | Erreur S / X / naïf | Meilleur |
|---|---|---|---|---|---|---|
| 15 | 11 | 395 | 1,94 | +0,09 / +0,09 / +0,10 | 1,332 / 1,333 / 1,340 | Strange |
| 16 | 4 | 143 | 2,10 | −0,09 / −0,08 / −0,08 | 1,479 / 1,477 / 1,480 | Xavier |
| 17 | 8 | 287 | 1,80 | +0,26 / +0,27 / +0,29 | 1,262 / 1,276 / 1,280 | Strange |
| 18 | 8 | 286 | 2,12 | −0,10 / −0,09 / −0,10 | 1,479 / 1,489 / 1,490 | Strange |
| 19 | 9 | 323 | 1,99 | +0,07 / +0,08 / +0,06 | 1,367 / 1,372 / 1,345 | naïf |
| 20 | 9 | 324 | 2,04 | −0,01 / −0,01 / −0,02 | 1,375 / 1,376 / 1,405 | Strange |
| 21 | 5 | 180 | 2,08 | −0,03 / −0,01 / −0,02 | 1,372 / 1,389 / 1,405 | Strange |
| 22 | 11 | 395 | 2,02 | −0,01 / +0,01 / −0,02 | 1,414 / 1,415 / 1,445 | Strange |
| 26 | 11 | 395 | 1,92 | +0,12 / +0,13 / +0,12 | 1,372 / 1,379 / 1,374 | Strange |
| 27 | 7 | 252 | 1,78 | +0,22 / +0,24 / +0,22 | 1,350 / 1,364 / 1,340 | naïf |
| 28 | 7 | 251 | 1,99 | +0,08 / +0,09 / +0,09 | 1,253 / 1,257 / 1,273 | Strange (app journal 1,279 contre Strange 1,252 sur les mêmes 240 joueurs) |
| **Total** | 90 | 3 231 | 1,97 | +0,06 / +0,07 / +0,07 | **1,366 / 1,372 / 1,377** | Strange 8 jours sur 11 |

Écarts sur l'erreur par match (IC 95 %, bootstrap par match) : Strange − Xavier **−0,006 [−0,009 ; −0,003]** ; Strange − naïf **−0,011 [−0,021 ; −0,001]** ; Xavier − naïf −0,005 [−0,014 ; +0,004].

**Le hasard domine** : environ 1,37 FP d'erreur par match, quel que soit le modèle. Les modèles ne s'écartent que de 0,01 FP. C'est plus clair sur le **total de la période par joueur** (654 joueurs) : Strange 3,15 FP, Xavier 3,19, naïf 3,25, soit 0,64 / 0,65 / 0,66 FP par match. Pour les joueurs qui ont joué au moins 5 matchs : 3,57 / 3,61 / 3,69.

Tous les modèles **surestiment** (+0,06 FP/match). Les avantages numériques ont baissé en décembre : 0,55 PPP par but, contre 0,63 en octobre-novembre.

## Par stat (2 semaines, partie « formule » de Strange, sans la correction ridge ; naïf)
Buts 548 réels contre 549 prévus (+0 %), naïf +2 % · passes 919 contre 951 (+3,5 %), naïf +5,6 % · PPP 293 contre 336 (+15 %), naïf +18 % · SHP 21 contre 30 · tirs 5 056 contre 5 024 (−0,6 %), naïf −2 % · MÉ 3 729 contre 3 758 (+0,8 %), naïf +5,6 % · blocs 2 418 contre 2 552 (+5,5 %), naïf +2,3 %.

## 10 plus grosses surprises (total réel − total prévu par Strange) — `bilan_joueurs.csv`
- **Au-dessus** : Doan +18,4 · Kempe +17,6 · Lafrenière +17,5 · Eberle +15,7 · Beniers +13,2 · Draisaitl +12,7 · Finley +12,1 · Dach +11,8 · T. Thompson +11,6 · Schaefer +11,5.
- **Au-dessous** : J. Hughes −13,6 · Scheifele −12,0 · McKenna −11,5 · Bratt −11,5 · Hischier −11,5 · Matthews −10,5 · Point −10,0 · Schmaltz −9,8 · Marchenko −9,4 · Keller −9,4.
- Les Devils ont trois joueurs dans le bas du classement.

## Gardiens (FP par départ, données < jour) — `bilan_gardiens_jour.csv`
177 départs (3 premiers départs de la saison exclus). FP réels 3,77 par départ. Prévisions : G6 3,85, formule app 3,82, moyenne de saison 3,84. Erreur : **G6 2,55, app 2,61, saison 2,63**. G6 − app −0,06 [−0,11 ; −0,01] (bootstrap par départ). Écart type d'un départ : 3,2 FP, donc le hasard pèse encore plus que chez les patineurs.
La formule app reproduite n'a pas de GAF 2026-27 ni le biais de backtest : c'est une approximation.

Scripts : `maj_bilan.py`, `bilan.py`, `analyse.py` (sortie complète : `analyse.txt`).
