"""Tableaux du bilan (lit lab/bilan_2sem/R.pkl de bilan.py) + gardiens (G6 et formule app de revalidation/g6_reval.py, donnees < jour)."""
import os, numpy as np, pandas as pd
L = '/home/claude/lab/'; OUT = os.path.dirname(os.path.abspath(__file__)) + '/'
R = pd.read_pickle(L + 'bilan_2sem/R.pkl'); M = ['strange', 'xavier', 'naif']
nb0 = len(R); R = R[R[M].notna().all(axis=1)].copy(); print('patineurs-matchs', nb0, '; avec les 3 previsions', len(R))
for m in M: R['e_' + m] = (R[m] - R.fp_reel).abs()
rows = []
for d, x in R.groupby('jour'):
    r = dict(jour=d.date().isoformat(), matchs=x.gameId.nunique(), patineurs=len(x), fp_reel=x.fp_reel.mean())
    for m in M: r['prevu_' + m] = x[m].mean(); r['biais_' + m] = x[m].mean() - x.fp_reel.mean(); r['mae_' + m] = x['e_' + m].mean()
    xa = x[x.app_journal.notna()]
    if len(xa): r['n_app'] = len(xa); r['mae_app_journal'] = (xa.app_journal - xa.fp_reel).abs().mean(); r['mae_strange_meme_ech'] = xa.e_strange.mean()
    r['meilleur'] = min(M, key=lambda m: r['mae_' + m]); rows.append(r)
x = R; tot = dict(jour='TOTAL', matchs=x.gameId.nunique(), patineurs=len(x), fp_reel=x.fp_reel.mean())
for m in M: tot['prevu_' + m] = x[m].mean(); tot['biais_' + m] = x[m].mean() - x.fp_reel.mean(); tot['mae_' + m] = x['e_' + m].mean()
tot['meilleur'] = min(M, key=lambda m: tot['mae_' + m]); rows.append(tot)
D = pd.DataFrame(rows); D.round(4).to_csv(OUT + 'bilan_jour.csv', index=False)
pd.set_option('display.width', 250); print(D.round(3).to_string(index=False))
# bootstrap par match
G = list(R.groupby('gameId').indices.values()); rng = np.random.default_rng(0)
for a, b in (('strange', 'xavier'), ('strange', 'naif'), ('xavier', 'naif')):
    d = (R['e_' + a] - R['e_' + b]).values; bs = [d[np.concatenate([G[j] for j in rng.integers(0, len(G), len(G))])].mean() for _ in range(4000)]
    print(f'{a} - {b} : {d.mean():+.4f} [{np.percentile(bs, 2.5):+.4f} ; {np.percentile(bs, 97.5):+.4f}] (par match, {len(G)} matchs)')
wins = D[D.jour != 'TOTAL'].meilleur.value_counts().to_dict(); print('meilleur du jour :', wins)
# totaux par joueur sur la periode
T = R.groupby('pid').agg(nom=('nom', 'last'), equipe=('team', 'last'), mj=('fp_reel', 'size'), reel=('fp_reel', 'sum'), strange=('strange', 'sum'), xavier=('xavier', 'sum'), naif=('naif', 'sum'))
print('\nerreur sur le TOTAL de la periode par joueur (FP), joueurs', len(T), ' | ramenee par match')
for m in M: print(f'  {m:8s} {(T[m] - T.reel).abs().mean():.3f} FP  | {(T[m] - T.reel).abs().sum() / T.mj.sum():.3f} FP/match')
Tb = T[T.mj >= 5]; print(f'  joueurs >= 5 matchs ({len(Tb)}) : ' + ', '.join(f'{m} {(Tb[m] - Tb.reel).abs().mean():.3f}' for m in M))
T['ecart'] = T.reel - T.strange
print('\nau-dessus :'); print(T.sort_values('ecart', ascending=False).head(10)[['nom', 'equipe', 'mj', 'reel', 'strange', 'ecart']].round(1).to_string())
print('au-dessous :'); print(T.sort_values('ecart').head(10)[['nom', 'equipe', 'mj', 'reel', 'strange', 'ecart']].round(1).to_string())
T.round(3).to_csv(OUT + 'bilan_joueurs.csv')
# par stat (formule Strange avant correction ridge, et naif) - en nombres
print('\npar stat sur la periode (total ; formule Strange = partie formule sans la correction ridge ; naif = moyenne saison)')
for c in ['g', 'a', 'ppp', 'shp', 'sog', 'hit', 'blk']:
    print(f'  {c:4s} reel {R[c].sum():6.0f} | formule Strange {R["px_" + c].sum():7.1f} ({100*(R["px_"+c].sum()/R[c].sum()-1):+.1f} %) | naif {R["pn_" + c].sum():7.1f} ({100*(R["pn_"+c].sum()/R[c].sum()-1):+.1f} %)')
print(f'  correction ridge Strange moyenne {(R.strange - R.X0sh).mean():+.3f} FP/match ; tours du chapeau {int((R.g >= 3).sum())} ; xG complet {R.xg_complet.mean():.2f}')
# ---------------- gardiens ----------------
gl = pd.concat([pd.read_pickle(L + 'gl.pkl'), pd.read_pickle(L + 'bilan_2sem/gl_ext.pkl')], ignore_index=True).drop_duplicates(['gameId', 'gid'])
gl['date'] = pd.to_datetime(gl.gameDate)
for c in ('wins', 'goalsAgainst', 'saves', 'shotsAgainst', 'shutouts', 'otLosses', 'gamesStarted', 'timeOnIce'): gl[c] = pd.to_numeric(gl[c], errors='coerce').fillna(0)
gl['fp'] = 3 * gl.wins - gl.goalsAgainst + 0.2 * gl.saves + 3 * gl.shutouts + gl.otLosses
gl['played'] = ((gl.timeOnIce > 0) | (gl.gamesStarted == 1)).astype(int)
tg = pd.read_pickle(L + 'tg.pkl'); tg['date'] = pd.to_datetime(tg.date)
ext = gl[gl.gameId.isin(set(pd.read_pickle(L + 'bilan_2sem/gl_ext.pkl').gameId))].groupby(['gameId', 'team']).agg(date=('date', 'first'), sa=('shotsAgainst', 'sum'), wins=('wins', 'max')).reset_index().assign(season=2026)
tg = pd.concat([tg[['season', 'gameId', 'team', 'date', 'sa', 'wins']], ext], ignore_index=True)
GS = gl.groupby(['gid', 'season']).agg(sa=('shotsAgainst', 'sum'), sv=('saves', 'sum'), fp=('fp', 'sum'), gp=('played', 'sum'))
lg_sa = tg[tg.season == 2025].sa.mean(); lg_w = tg[tg.season == 2025].wins.mean(); g25 = gl[gl.season == 2025]; lg_sv = 1 - g25.goalsAgainst.sum() / g25.shotsAgainst.sum()
TS = tg[tg.season == 2025].groupby('team').agg(sa=('sa', 'mean'), w=('wins', 'mean'))
GSs = GS.reset_index(); x25 = GSs[(GSs.season == 2025) & (GSs.gp >= 20)]; lgfp = x25.fp.sum() / x25.gp.sum()
p = {"Kb": 16000, "Ks": 80, "Kw": 40, "a": 0.75, "b": 0.25}       # reglage G6 2026 (g6_reval.txt)
def engine(gg):
    num, den, has = 50 * lgfp, 50, False
    for w, k_ in ((6, 1), (3, 2), (1, 3)):
        if (gg, 2026 - k_) in GS.index:
            r = GS.loc[(gg, 2026 - k_)]
            if r.gp: num += w * r.fp; den += w * r.gp; has = True
    return num / den if has else lgfp
g26 = gl[gl.season == 2026]; t26 = tg[tg.season == 2026]; GR = []
for d in sorted(g26[(g26.date >= '2026-12-15') & (g26.date <= '2026-12-29')].date.unique()):
    st = g26[(g26.date == d) & (g26.gamesStarted == 1)]; H = g26[g26.date < d]; TH = t26[t26.date < d]
    for r in st.itertuples():
        h = H[H.gid == r.gid]; hs = h[h.gamesStarted == 1]; th = TH[TH.team == r.team]
        a_ = b_ = 0.0
        for k_, w in ((1, 1), (2, .5), (3, .25)):
            if (r.gid, 2026 - k_) in GS.index: q = GS.loc[(r.gid, 2026 - k_)]; a_ += w * q.sa; b_ += w * q.sv
        b_s = a_ + hs.shotsAgainst.sum(); b_sv = (b_ + hs.saves.sum()) / b_s if b_s else 0
        bsv = (b_s * b_sv + p['Kb'] * lg_sv) / (b_s + p['Kb']); kk = len(th)
        tsa_ly, tw_ly = (TS.loc[r.team].sa, TS.loc[r.team].w) if r.team in TS.index else (lg_sa, lg_w)
        sa = (p['Ks'] * (p['b'] * tsa_ly + (1 - p['b']) * lg_sa) + th.sa.sum()) / (p['Ks'] + kk)
        wp = np.clip((p['Kw'] * (p['a'] * tw_ly + (1 - p['a']) * lg_w) + th.wins.sum()) / (p['Kw'] + kk), .15, .85)
        k = len(hs); so = np.clip((hs.shutouts.sum() + .12) / (k + 2), 0, .2); otl = (hs.otLosses.sum() + .5) / (k + 5)
        G6 = 3 * wp + .2 * sa * bsv - sa * (1 - bsv) + 3 * so + otl
        APP = (80 * engine(r.gid) + h.fp.sum()) / (80 + h.played.sum())
        GR.append(dict(jour=d, gid=r.gid, nom=r.goalieFullName, team=r.team, k=k, reel=r.fp, G6=G6, APP=APP, SAIS=hs.fp.mean() if k else np.nan))
GR = pd.DataFrame(GR); GR.to_csv(OUT + 'bilan_gardiens.csv', index=False)
print('\ngardiens : departs', len(GR), '; sans moyenne de saison', int(GR.SAIS.isna().sum()))
Gk = GR[GR.SAIS.notna()]
gr = Gk.groupby('jour').apply(lambda x: pd.Series(dict(departs=len(x), reel=x.reel.mean(), G6=x.G6.mean(), APP=x.APP.mean(), SAIS=x.SAIS.mean(),
        mae_G6=(x.G6 - x.reel).abs().mean(), mae_APP=(x.APP - x.reel).abs().mean(), mae_SAIS=(x.SAIS - x.reel).abs().mean())), include_groups=False)
print(gr.round(2).to_string()); print('TOTAL', ' '.join(f'{c} {v:.3f}' for c, v in dict(reel=Gk.reel.mean(), G6=Gk.G6.mean(), APP=Gk.APP.mean(), SAIS=Gk.SAIS.mean(),
        mae_G6=(Gk.G6 - Gk.reel).abs().mean(), mae_APP=(Gk.APP - Gk.reel).abs().mean(), mae_SAIS=(Gk.SAIS - Gk.reel).abs().mean()).items()))
dd = ((Gk.G6 - Gk.reel).abs() - (Gk.APP - Gk.reel).abs()).values; bs = [dd[rng.integers(0, len(dd), len(dd))].mean() for _ in range(4000)]
print(f'G6 - APP : {dd.mean():+.3f} [{np.percentile(bs, 2.5):+.3f} ; {np.percentile(bs, 97.5):+.3f}] (bootstrap par depart) ; ET des FP par depart {Gk.reel.std():.2f}')
gr.round(3).to_csv(OUT + 'bilan_gardiens_jour.csv')
