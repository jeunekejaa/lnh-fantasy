# Recettes et résultats de référence du labo cloud (écrit le 26 déc. 2026 après l'effacement)

Tout est chronologique strict (saison s apprise sur les saisons < s). Erreur « reste de saison » = MAE du total de FP restant, pondérée ; situations joueur × saison × n ∈ {5,10,20,30,50}, saisons test 2018-2025.

## Doctor Strange (patineurs)
- Base : v7.1 par stat HONNÊTE (strict_v71_honest + colonnes par stat ps_*), remise au niveau v7c : base_c = ps_c × v7c / Σ(SC·ps). L'ancienne base v6 du labo FUYAIT (engine6_stats.py L110 : tr = season != s) : ne pas la réutiliser sans tr < s.
- Formule par stat : (k·base·rôle + S) / (k + N), S et N = sommes pondérées exponentiellement (demi-vie h ; h = 0 → sommes simples). k = KAPP[stat] × K[stat] (attaquants) ou × KD[stat] (défenseurs). KAPP : g20 a50 ppp50 shp50 sog5 hit12 blk50.
- Réglages finaux 2026-27 : K att. g2 a1 ppp1 shp0,5 sog1,5 hit1,5 blk0,5 ; K déf. g3 a1 ppp0,5 shp5 sog1,5 hit1 blk1 ; demi-vies g30 a60 ppp0 shp0 sog30 hit20 blk40 ; rôle = clip(TOI récent (demi-vie 10) / TOI an passé, 0,6, 1,6)^0,5, appliqué à g, a, sog, hit, blk.
- Corrections (ridge alpha 50 + HistGB sur le résidu ; colonnes × 1/√n ajoutées) : base ['X0sh','base_fp_h','o_fp','n','F','fin','onl'] + ['ipp','ipp_car','d_ipp','kluck','d_car','merit_pts','rk_t','rk5','d_rk5','promo','demo','rk_vs_all'].
  - fin = (G − ixG)/n ; onl = (buts sur glace − xG sur glace)/n ; kluck = (ipp_car·ongf − pts)/n ; merit_pts = rang TOI10 − rang pts/60 (même poste, même équipe, 10 derniers matchs) ; rk5 = rang moyen de TOI sur 5 matchs ; promo/demo = ±2 rangs.
- Résultats : formule app 14,764 · Xavier + xG 14,621 · Strange 14,452 (MoneyPuck) / 14,443 (xG v3) / 14,442 (xG V4). Strange − Xavier −0,169 [−0,229 ; −0,107], 7/8. 20 matchs suivants (duel4h) : Strange 0,4148 vs Xavier 0,4182 ; Strange 75 % + d-1.1 25 % 0,4137. 2026-27 au 22 déc. (1168 projections) : Strange 0,3956, Xavier 0,3950, formule app 0,4042.
- Les demi-vies n'expliquent que ~3 % du gain (idée 11).

## G6 (gardiens) et g-1.0
- decomp6 : bsv = ((b_s·b_sv) + Kb·lg_sv)/(b_s + Kb) ; sa0 = b·tsa_ly + (1−b)·lg_sa ; sa = (Ks·sa0 + c_tsa)/(Ks + kk) ; w0 = a·tw_ly + (1−a)·lg_w ; wp = clip((Kw·w0 + c_tw)/(Kw + kk), 0,15, 0,85) ; so = clip((c_SO + 0,12)/(k + 2), 0, 0,2) ; otl = (c_OTL + 0,5)/(k + 5) ; FP = 3wp + 0,2·sa·bsv − sa·(1−bsv) + 3so + otl. Moyennes de ligue de la saison PRÉCÉDENTE.
- G6 17,672 vs K20 19,012 (−7 %), bat la version simple re-réglée 9/10. Le % d'arrêts de la saison en cours n'apporte rien.
- g-1.0 : logit conditionnel des départs, log loss −0,05 à −0,08 vs le repli de l'app.

## xG
- xG V4 = v2.2 du labo Claude Code (hockey-lab/xg_v2/) : 2014+, poids 0,5 par saison, saison en variable, 2 LightGBM, variables SEQ (3 événements), ZONE, PRESS, FAT, AREN ; tirs ratés « short » retirés. Bat v3 : 2026-27 log loss +1,11×10⁻³ pour v3 [+0,48 ; +1,80] ; vs MoneyPuck 2026-27 : V4 −3,3, v3 −2,2. Réentraînement mensuel au labo (−6,2 en 2023, −1,7 en 2024, −0,4 en 2025, nul en 2026), JAMAIS noter un match déjà vu par le modèle (garde-fou `cut`).
- Le xG MoneyPuck en avantage numérique FUIT jusqu'en 2025-26 (temps de pénalité restant = 0 sur ~51 % des buts en AN).
- xA sur les buts : rejeté (nuit à Strange +0,05 ; qualité des passes non répétable, corr 0,08).

## Règle d'ajout (« Que faire ? »)
- valeur = (projection − 1,5) × matchs jusqu'à dimanche ; retirer le plus faible des 3 plus faibles du poste ; ajouter si écart > 0,15 × max(1, matchs). +180 FP/saison vs W0P, +71 vs « Que faire ? » court (10/10). Une constante 1,5 vaut le 200ᵉ agent libre (placebos). Bonus soirs creux : −65 (rejeté). Simulation limitée à 1 ajout par jour de matchs ; la vraie ligue permet autant d'acquisitions par semaine que de jours avec match, plusieurs le même jour.

## Durabilité, fourchettes, recrues
- Matchs attendus = matchs d'équipe restants × part prévue ; total FP restant −1,0 FP [−1,2 ; −0,8] 8/8, −0,27 sur 2026-27 ; Brier −0,015. Fourchettes P10-P90 : régression quantile + élargissement appris, 82 % de couverture, 70 FP de large. Blessés OUT/IR exclus ; « fragile » ne retire jamais un joueur seul.
- Drapeau 🧪 : < 25 matchs LNH avant la saison et part de la base ≥ 0,60 (coef +0,068 [+0,041 ; +0,094]).

## Rejetés / neutres (ne pas refaire sans idée neuve)
Forme récente (3 %), coéquipiers (perd), chance vs normes de position (doublon ; normes IPP FE sans fuite : 0,653 att., 0,351 déf.), course aux séries (placebo de janvier identique), moyenne du rôle (neutre), correction PPP par signaux d'AN (aide les PPP, rien sur les FP), cotes ESPN patineurs (≈ 0), xG dans la base v7.1 (nul global), équation courte « forme hockey » (égalité ; rejugée en fin de saison), LINEQ de l'app (0/11 sur le reste de saison : à retirer).

## Bogues connus
- stints_build.py (ancien) crédite les buts à la présence qui commence à la seconde du but : corrigé par j3_stints_build_v2.py (début < t ≤ fin).
- API LNH des présences vide pour ~261 des 600 premiers matchs de 2026-27 : repli sur les rapports HTML.
- L'API « stats » de la LNH refuse les requêtes par match : reconstruire depuis les boxscores api-web.
