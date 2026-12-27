"""G6 (gardiens) : tables + journaux de la saison pour l'app, et projection courante de reference (Python).
Projection courante d'un gardien = formule decomp6 (g6.py) avec SES cumuls de departs et les cumuls ACTUELS de son equipe (equipe de son dernier depart).
Usage : export_g6.py [CUT]  -> lab/portage/g6_etat_<CUT>.json, g6_ref_<CUT>.json"""
import sys, os, json, numpy as np, pandas as pd
L = '/home/claude/lab/'; OUTD = L + 'portage/'
gl = pd.read_pickle(L + 'gl.pkl'); tg = pd.read_pickle(L + 'tg.pkl'); PR = json.load(open(L + 'g6/reglages.json'))['2026']
CUT = int(sys.argv[1]) if len(sys.argv) > 1 else int(gl[gl.season == 2026].gameId.max())
for c in ('wins', 'goalsAgainst', 'saves', 'shotsAgainst', 'shutouts', 'otLosses', 'gamesStarted'): gl[c] = pd.to_numeric(gl[c], errors='coerce').fillna(0)
Y = 2026
LG = dict(lg_sa=float(tg[tg.season == Y - 1].sa.mean()), lg_w=float(tg[tg.season == Y - 1].wins.mean()),
          lg_sv=float(1 - gl[gl.season == Y - 1].goalsAgainst.sum() / gl[gl.season == Y - 1].shotsAgainst.sum()))
TS = tg[tg.season == Y - 1].groupby('team').agg(sa=('sa', 'mean'), w=('wins', 'mean'))
GS = gl.groupby(['gid', 'season']).agg(sa=('shotsAgainst', 'sum'), sv=('saves', 'sum'))
hist = {}
for g in gl[gl.season == Y].gid.unique():
    a = b = 0.0
    for k_, w in ((1, 1), (2, .5), (3, .25)):
        if (g, Y - k_) in GS.index: r = GS.loc[(g, Y - k_)]; a += w * r.sa; b += w * r.sv
    hist[str(int(g))] = [a, b]
G = gl[(gl.season == Y) & (gl.gameId <= CUT)].sort_values(['date', 'gameId']); T = tg[(tg.season == Y) & (tg.gameId <= CUT)].sort_values(['date', 'gameId'])
glog = [[int(r.gameId), str(r.date)[:10], int(r.gid), r.team, int(r.gamesStarted), int(r.shotsAgainst), int(r.saves), int(r.shutouts), int(r.otLosses)] for r in G.itertuples()]
tlog = [[int(r.gameId), str(r.date)[:10], r.team, int(r.sa), int(r.wins)] for r in T.itertuples()]
def g6(D, p):
    bsv = ((D.b_s * D.b_sv.fillna(0)) + p['Kb'] * D.lg_sv) / (D.b_s + p['Kb'])
    sa0 = p['b'] * D.tsa_ly + (1 - p['b']) * D.lg_sa; sa = (p['Ks'] * sa0 + D.c_tsa) / (p['Ks'] + D.kk)
    w0 = p['a'] * D.tw_ly + (1 - p['a']) * D.lg_w; wp = ((p['Kw'] * w0 + D.c_tw) / (p['Kw'] + D.kk)).clip(.15, .85)
    so = ((D.c_SO + .12) / (D.k + 2)).clip(0, .2); otl = (D.c_OTL + .5) / (D.k + 5)
    return 3 * wp + .2 * sa * bsv - sa * (1 - bsv) + 3 * so + otl
S = G[G.gamesStarted == 1].groupby('gid').agg(k=('gameId', 'size'), c_SO=('shutouts', 'sum'), c_OTL=('otLosses', 'sum'), c_sa=('shotsAgainst', 'sum'), c_sv=('saves', 'sum'), team=('team', 'last')).reset_index()
TT = T.groupby('team').agg(kk=('gameId', 'size'), c_tsa=('sa', 'sum'), c_tw=('wins', 'sum'))
S = S.join(TT, on='team'); S['h_sa'] = [hist[str(int(g))][0] for g in S.gid]; S['h_sv'] = [hist[str(int(g))][1] for g in S.gid]
S['b_s'] = S.h_sa + S.c_sa; S['b_sv'] = (S.h_sv + S.c_sv) / S.b_s.replace(0, np.nan)
for k, v in LG.items(): S[k] = v
S['tsa_ly'] = S.team.map(TS.sa).fillna(LG['lg_sa']); S['tw_ly'] = S.team.map(TS.w).fillna(LG['lg_w'])
S['g6'] = g6(S, PR)
json.dump({str(int(r.gid)): float(r.g6) for r in S.itertuples()}, open(OUTD + f'g6_ref_{CUT}.json', 'w'))
json.dump(dict(cut=CUT, saison=Y, reglages=PR, ligue=LG, equipes_an_passe={t: [float(r.sa), float(r.w)] for t, r in TS.iterrows()}, historique=hist,
               ordre_gardien=['gameId', 'date', 'gid', 'team', 'depart', 'tirs', 'arrets', 'blanchissage', 'defaite_prol'], gardiens=glog,
               ordre_equipe=['gameId', 'date', 'team', 'tirs_contre', 'victoire'], equipes=tlog), open(OUTD + f'g6_etat_{CUT}.json', 'w'), separators=(',', ':'))
print('G6 :', len(S), 'gardiens ; reglages', PR, '; ligue', {k: round(v, 4) for k, v in LG.items()}); print(S.sort_values('g6', ascending=False).head(5)[['gid', 'team', 'k', 'g6']].to_string(index=False))
print(os.path.getsize(OUTD + f'g6_etat_{CUT}.json') // 1024, 'Ko')
