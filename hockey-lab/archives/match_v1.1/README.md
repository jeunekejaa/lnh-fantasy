# Modèle de matchs v1.1 (figé le 2026-12-22)
Paramètres : demi-vie 30 matchs, report de saison 0,35, gardien k=30. Régression logistique, réentraînée par saison sur les saisons précédentes (2011+).
Variables : écart xG pour-contre, écart buts pour-contre, GSAx du partant, b2b domicile/visiteur, écart de repos.
Information utilisée : résultats passés seulement + gardien partant RÉEL (connu à la confirmation, ~quelques heures avant le match).
Référence : cotes de FERMETURE seulement (PuckAPI) ; pas de cotes d'ouverture dans le labo.
Résultat 2020-2026 (7 827 matchs) : 0,2347 vs marché 0,2327, voir resultats.txt.
Correction : victoire = colonne officielle wins (fusillades incluses).
