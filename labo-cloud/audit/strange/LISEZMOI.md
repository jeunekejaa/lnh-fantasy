# Audit Strange (27 déc. 2026) — univers des situations

Cause de l'écart 0,909 : univers des situations. Origine (tronc `profx_regime.py` / `profx_signals.py`, dont OF5/OF9_honnete descendent : colonnes toi_n, X0_ppp, pp_n, pp_ly) :
- joueur-saison présent dans `v6_stats.pkl` = `engine6_stats.py` L98 : **gp ≥ 20 dans la saison** (même saison, pas l'an passé) ;
- coupes n ∈ {5,10,20,30,50} avec **N − n ≥ 10 matchs restants** (`if N - n < 10: continue`) ; 2016-2025 ; F/D = grp ; gardiens absents (sk = patineurs).
La chaîne rebâtie gardait tout (N quelconque, m ≥ 1) : 27 212 lignes de test au lieu de 24 157.

Correction (copie seulement) : `strange_core.py` ligne « AUDIT » (MIN_N=20, MIN_M=10, saisons ≤ 2025 ; 2026 inchangé).
Situations par saison (test) : 2018 3089 · 2019 2854 · 2020 2340 · 2021 3198 · 2022 3145 · 2023 3195 · 2024 3146 · 2025 3190 (2016 2969, 2017 3084).

| | Référence | Chaîne actuelle | Corrigé (toi_ly ≥ 10 matchs) | Variante toi_ly ≥ 20 |
|---|---|---|---|---|
| Formule app | 14,764 | 13,423 | 14,759 | 14,766 |
| Xavier + xG MP | 14,621 | 13,297 | 14,617 | 14,626 |
| Strange MP | 14,452 | 13,144 | 14,450 | 14,453 |
| Strange V4 | 14,442 | 13,131 | 14,435 | 14,438 |
| Strange − Xavier (MP) | −0,169 [−0,229 ; −0,107] 7/8 | −0,153 6/8 | −0,167 [−0,226 ; −0,105] 7/8 | −0,173 [−0,232 ; −0,109] 7/8 |

Lancer : `LAB=/home/claude/lab_audit_strange NOTREES=1 python3 strange_core.py && python3 x0_v7ps.py && python3 strange_eval.py` (NOTREES : les chiffres de référence sont ceux du ridge rF ; les arbres ne sont qu'un contrôle). `TOILY_GP=20` pour la variante.
Duel 20 matchs : `duel20_approx.py` = approximation (duel4_honnete.pkl et d-1.1 historique perdus).
