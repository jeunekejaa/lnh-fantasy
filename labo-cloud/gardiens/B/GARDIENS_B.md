# gardiens_B — GSAx maison (xG V4) contre GSAx MoneyPuck (28 déc. 2026)

Validation chronologique stricte : chaque saison test est réglée sur les saisons 2014 à s−1. Une donnée manquante n'est jamais comptée comme 0 : un match sans mesure est exclu du numérateur et du dénominateur. Le dépôt n'a pas été touché et rien n'a été commité.

## Fichiers
- `b1_build.py` produit `lab/gardiens_B/gg.pkl` : un tableau gardien × match (42 706 lignes).
  - xG V4 = `xg_cal` de `xg_final.parquet`. Chaque tir y est prédit par un modèle entraîné seulement sur des matchs antérieurs : les saisons passées, puis la 1ʳᵉ moitié de la saison pour prédire la 2ᵉ (garde-fou respecté). Le niveau est recalé sur les matchs déjà joués.
  - Aucun modèle mensuel n'est utilisé.
- `b2_repet.py` → `b2_repet.txt` : répétabilité.
- `b3_formule.py` → `b3_formule.txt` : tests dans la formule. Les situations, la cible et l'erreur sont identiques à `g6_reval.py`, et l'APP est reproduite exactement (0,6840 ; 0,9520 en 2026-27).
- `b4_liste.py` → `b4_liste.txt` : liste 2026-27.

## Variantes
- V4 :
  - toutes situations (all) ;
  - 5c5 ;
  - AN/IN, c'est-à-dire tout ce qui n'est pas du 5c5 ;
  - haut danger (xG ≥ 0,15) ;
  - rebonds accordés : rebonds réels contre attendus, avec un taux par type et distance appris sur les 3 saisons précédentes.
- Mêmes découpes pour MoneyPuck (MP).
- GSAA, calculé avec le % d'arrêts de la ligue.
- Régression vers 0 avec Kg (forme de l'app), plus un poids wc pour la saison en cours. Kg et wc sont réglés sur le passé.

## 1. Répétabilité (r de Pearson, 2013-2025)
| Mesure | Moitié/moitié (693 paires) | Saison → suivante (535) |
|---|---|---|
| V4 all | 0,095 | 0,063 |
| MP all | 0,113 | 0,130 |
| V4 5c5 / MP 5c5 | 0,091 / 0,102 | 0,072 / 0,079 |
| V4 AN/IN / MP AN/IN | 0,019 / 0,051 | 0,015 / 0,085 |
| V4 haut danger / MP haut danger | 0,078 / 0,298 | 0,026 / 0,423 |
| V4 rebonds | 0,257 | 0,290 |
| % d'arrêts | 0,273 | 0,319 |

Ce qu'on en tire :
- Toutes les versions du GSAx sont très peu répétables.
- D'une saison à l'autre, V4 all est moins répétable que MP all : −0,067 [−0,113 ; −0,019].
- Trois mesures sont répétables (rebonds, % d'arrêts, haut danger MP) mais ne prédisent rien en §2. Leur répétabilité vient donc probablement d'effets d'équipe ou de compteur, pas du talent.

## 2. Dans la formule de l'app
Résultat clé : le bon γ est **négatif, environ −1**, sans exception. Il est choisi ainsi pour toutes les saisons test. En pratique, le GSAx sert à retirer la chance contenue dans les FP passés : c'est presque comme remplacer les buts accordés par les buts attendus. L'app ne le fait pas : son γ vaut 0 par défaut, et sa grille s'arrête à −0,5.

| 2018-2025 (1887 situations) | Erreur FP/départ | − APP [IC 95 %] | Saisons gagnées | 2026-27 |
|---|---|---|---|---|
| APP | 0,6840 | | | 0,952 |
| APP + MP all | 0,6657 | −0,018 [−0,034 ; −0,002] | 7/8 | 0,924 |
| APP + V4 all | 0,6649 | −0,019 [−0,037 ; −0,002] | 7/8 | 0,929 |
| V4 5c5 + AN/IN | 0,6680 | −0,016 [−0,035 ; +0,004] | 6/8 | 0,929 |
| V4 haut danger | 0,6792 | −0,005 [−0,015 ; +0,006] | 5/8 | 0,932 |
| V4 rebonds | 0,6848 | +0,001 | 5/8 | 0,949 |
| MP + V4 | 0,6654 | −0,019 | 7/8 | 0,929 |

Duel direct V4 all − MP all :
- 2018-2025 : −0,0008 [−0,0095 ; +0,0081], 5/8 saisons ;
- 2026-27 : +0,006 [−0,016 ; +0,027].

## 3. Verdict
- **Notre GSAx V4 ne bat pas celui de MoneyPuck** : c'est une égalité. → **Abandonner** V4 comme remplaçant. Les variantes 5c5, haut danger et rebonds sont à abandonner aussi.
- Une piste est à **garder** : un γ ≈ −1 dans l'app, avec le GSAx MP, wc ≈ 3 et Kg ≈ 0 à 10.
  - Gain : −0,018 FP/départ, soit environ **0,08 FP par semaine** pour 2 gardiens actifs (environ 4,5 départs).
  - Ce qu'apporte V4 par rapport à MP : environ 0,004 FP par semaine, donc rien.
- Limites :
  - le γ réel de l'app est inconnu (propriétés du script) ;
  - le GAF n'est pas disponible pour 2018-2020 ni pour 2026-27.

## 4. Écarts 2026-27 (gardiens de 10 MJ+, à titre d'info)
Les deux mesures sont très proches : corrélation des totaux 0,991. MP est globalement plus généreux cette saison.

| Gardien | MJ | V4 | MP | Écart |
|---|---|---|---|---|
| Karel Vejmelka | 27 | −8,8 | −4,7 | −4,2 |
| Cam Talbot | 20 | +1,3 | +4,7 | −3,3 |
| Joseph Woll | 23 | −4,2 | −0,9 | −3,3 |
| Ilya Sorokin | 26 | +14,9 | +18,1 | −3,2 |
| Devon Levi | 23 | +4,3 | +7,5 | −3,1 |
| Logan Thompson | 27 | −1,3 | +1,8 | −3,1 |
| Jake Oettinger | 28 | +12,3 | +15,1 | −2,9 |
| Linus Ullmark | 23 | +11,3 | +14,0 | −2,7 |
| Sergei Bobrovsky | 20 | −7,0 | −4,5 | −2,5 |
| Ukko-Pekka Luukkonen | 21 | −0,8 | +1,6 | −2,5 |
