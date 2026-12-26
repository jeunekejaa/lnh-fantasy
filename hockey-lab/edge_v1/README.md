# EDGE (patinage, tir, zones) et duel final v1 contre MoneyPuck (2026-12-22)
## EDGE : NON RETENU
test_edge.py dev : reglage 2022-2023 (n=1227). Ajoute a v1, gain moyen sur le talent +0,0001 a +0,0004 (retenue forte), negatif (retenue faible). Points et temps de glace : rien. Moins de 164 matchs en carriere (n=285) : +0,003, intervalles tres larges, non demontre ; points legerement pires. 2024-2025 non lu pour EDGE.
Telechargement 2025-26 et 2026-27 arrete volontairement (l'API limite le debit : code 429). Details avances (acceleration par palier, vitesse moyenne des tirs) NON testes.
## v1 contre MoneyPuck, 2020-2025, v1 inchangee (final_v1.py)
- xG relatif de la saison suivante, mesure par MoneyPuck : 0,4592 vs 0,4430, +0,0162 [+0,0067 ; +0,0258], 6 saisons sur 6 (2024 : +0,0003). Sans 2022-2023, deja vues : +0,0149 [+0,0038 ; +0,0257].
- Buts relatifs : 0,3972 vs 0,3930, +0,0042 [-0,0036 ; +0,0123], non demontre. Changent d'equipe : non demontre sur les deux cibles.
- Reserves : « MoneyPuck » = ses donnees dans NOTRE methode, pas ses propres notes de joueurs ; en 2015-2019 c'etait l'egalite ; xG v2.1 developpe en partie sur 2024-2025 ; talent_v1 avait deja ete lu sur 2017-2025 avec d'autres cibles (egalite en buts).
- Ce test est maintenant utilise : une future version devra etre confirmee sur de nouvelles saisons.