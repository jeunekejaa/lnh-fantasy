"""gardiens_B etape 4 : 2026-27 a date, GSAx V4 (all) vs GSAx MoneyPuck (all), gardiens de 10 matchs et plus (info, aucun conseil).
Totaux sur les matchs ou les deux mesures existent. Aussi : ecart en 5c5 (MP 5c5 ne fuit pas) pour montrer la part de l'AN."""
import pandas as pd
L = '/home/claude/lab/'; OUT = '/home/claude/labo-cloud-wt/labo-cloud/gardiens/B/'
G = pd.read_pickle(L + 'gardiens_B/gg.pkl'); G = G[(G.season == 2026) & G.v4_all.notna() & G.mp_all.notna()]
nm = pd.read_pickle(L + 'gl.pkl').groupby('gid').goalieFullName.last()
T = G.groupby('gid').agg(mj=('gameId', 'nunique'), tirs=('u_all', 'sum'), v4=('v4_all', 'sum'), mp=('mp_all', 'sum'), v4_5=('v4_5c5', 'sum'), mp_5=('mp_5c5', 'sum'), v4_sp=('v4_sp', 'sum'), mp_sp=('mp_sp', 'sum'))
T = T[T.mj >= 10]; T['ecart'] = T.v4 - T.mp; T['ecart_5c5'] = T.v4_5 - T.mp_5; T['ecart_AN_IN'] = T.v4_sp - T.mp_sp
T['nom'] = T.index.map(nm); T = T.reindex(T.ecart.abs().sort_values(ascending=False).index)
cols = ['nom', 'mj', 'tirs', 'v4', 'mp', 'ecart', 'ecart_5c5', 'ecart_AN_IN']
s = f'{len(T)} gardiens de 10 MJ+ ; corr V4/MP des totaux = {T.v4.corr(T.mp):.3f} ; ecart absolu moyen {T.ecart.abs().mean():.2f} but\n' + T[cols].head(10).round(1).to_string(index=False)
print(s); open(OUT + 'b4_liste.txt', 'w').write(s + '\n')
