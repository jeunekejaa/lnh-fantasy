# Gel cases_v1, essai 2 (2026-12-23, ecrit AVANT la lecture 2020-2025 de cet essai)

Demande d'Ulysse : CHAQUE case est une equation de plusieurs statistiques ; Chances creees inclut passes et tirs tentes. Donc les 7 cases sont composees, meme si le gain est nul ; une case qui ferait nettement pire (intervalle entierement sous 0) garderait la stat seule.
Poids appris sur les saisons passees seulement, attaquants et defenseurs separes. Listes de mesures fixees sur 2016-2019.
Cibles : saison suivante. Chances = ses buts attendus + ses premieres passes a 5c5 par 60 ; avantage = buts + premieres passes en AN par 60 ; les autres comme a l'essai 1.
Reserve : 2020-2025 deja lu une fois a l'essai 1 (essai1_conf.txt), avec d'autres listes. Ce n'est donc pas un test vierge.

cases.py 73FC6813B11FF121EAAEE21E1D36D21A3CED209CE40A1AFF8A4A2D1E57BBDC3F
mesures.py A2FCEC9F5BE844FED10E2B4F8476BDCF8F56351139933458430141F0D423E792
bruts.py 9F795CBB9578E34530F6120F541F8BE7FA694A13E753F6CAFFBA857A405DD676

# Gel essai 3 : sans poids negatifs (2026-12-23, ecrit AVANT la lecture)
Accord d'Ulysse. Memes mesures, memes cibles, poids contraints au bon sens, penalite fixe 30 (jamais reglee). Regle : installer partout, sauf si une case perd plus de 0,010 sur 2020-2025 ; dans ce cas, le dire a Ulysse avant.
Reserve : troisieme lecture de 2020-2025, controle de non-regression, pas une preuve nouvelle.
positif.py 78F1EF3E4C41B7BF6C6FA9496AC5C80EE08BD84457F16746FDEFBDBF1FA3265C
