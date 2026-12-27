"""Audit G6 : variantes de définition (saisons jugées, cible, K de référence). N'écrit que dans audit/gardiens_xg_ajouts/.
Réutilise chaine/g6.py jusqu'à la construction des situations (aucune sortie de la chaîne n'est touchée)."""
import os, json, sys, numpy as np, pandas as pd
CH = '/home/claude/labo-cloud-wt/labo-cloud/chaine/g6.py'; OUT = os.path.dirname(os.path.abspath(__file__)) + '/'
src = open(CH).read(); exec(src[:src.index('TR = S[S.season <= 2025]')])
KGRID = (5, 10, 15, 20, 30, 40, 60, 80, 120, 200)
def k20p(D, K=20, prior='h'):
    pr = D.lg_fps if prior == 'lg' else (D.h_fp + 25 * D.lg_fps) / (D.h_st + 25)
    return (D.S_fp + K * pr) / (D.k + K)
def run(S, seasons, tag):
    R = []; PR = {}
    for s in seasons:
        tr = S[S.season < s]; p = tune(tr); te = S[S.season == s].copy(); te['G6'] = g6(te, p)
        te['K20'] = k20p(te); te['K20lg'] = k20p(te, prior='lg')
        kb = min(KGRID, key=lambda K: E(k20p(tr, K), tr)); te['Ktun'] = k20p(te, kb); te['Kbest'] = kb
        R.append(te); PR[s] = p
    return pd.concat(R, ignore_index=True), PR
def report(R, lab):
    x = R[R.r_fp.notna()]; out = [f'--- {lab} : {len(x)} situations, saisons {x.season.min()}-{x.season.max()}']
    for c in ('K20', 'K20lg', 'Ktun'):
        g, k = E(x.G6, x), E(x[c], x); w = sum(E(y.G6, y) < E(y[c], y) for _, y in x.groupby('season'))
        out.append(f'  G6 {g:.3f} vs {c} {k:.3f} ({100*(g/k-1):+.1f} %), saisons gagnées {w}/{x.season.nunique()}')
    out.append('  K re-réglé choisi : ' + str(x.groupby('season').Kbest.first().to_dict()))
    return out
L_ = []
S_all = S.copy()
# A. Référence chaîne : 2018-2025
R, _ = run(S_all[S_all.season <= 2025], range(2018, 2026), 'A'); L_ += report(R, 'A chaîne (2018-2025, coupes 5/10/20/30)')
# B. 10 saisons jugées 2016-2025 (« 9/10 » de RECETTES)
R, _ = run(S_all[S_all.season <= 2025], range(2016, 2026), 'B'); L_ += report(R, 'B 10 saisons 2016-2025')
# C. Holdout 2026 (réglage sur <= 2025)
R26, _ = run(S_all, [2026], 'C'); x = R26[R26.m >= 3]; L_ += report(x, 'C 2026-27 (m >= 3)')
# D. métrique par départ (non pondérée par m)
R, _ = run(S_all[S_all.season <= 2025], range(2016, 2026), 'D'); x = R[R.r_fp.notna()]
Eu = lambda p_, D: np.abs(p_ - D.r_fp).mean()
L_.append(f'--- D 2016-2025, erreur par départ non pondérée : G6 {Eu(x.G6, x):.4f} vs K20 {Eu(x.K20, x):.4f} ({100*(Eu(x.G6,x)/Eu(x.K20,x)-1):+.1f} %)')
# E. bsv sans la saison en cours (« le % d'arrêts de la saison en cours n'apporte rien »)
S2 = S_all.copy(); S2['b_s'] = S2.h_sa; S2['b_sv'] = S2.h_sv / S2.h_sa.replace(0, np.nan)
R, _ = run(S2[S2.season <= 2025], range(2016, 2026), 'E'); L_ += report(R, 'E 2016-2025, bsv sans la saison en cours')
print('\n'.join(L_)); open(OUT + 'g6_audit.txt', 'w').write('\n'.join(L_) + '\n')
# F. K20 « comme l'app » : FP par match JOUÉ (temps de glace > 0, relèves comprises) au numérateur et au prior ; cible inchangée (FP/départ)
glp = gl[gl.timeOnIce > 0]
ga = glp.sort_values(['gid', 'season', 'date', 'gameId']).copy(); gg_ = ga.groupby(['gid', 'season'])
ga['A_fp'] = gg_.fp.cumsum(); ga['A_n'] = gg_.cumcount() + 1
S3 = S_all.merge(ga[['gid', 'season', 'gameId', 'A_fp', 'A_n']], on=['gid', 'season', 'gameId'], how='left')
GA = glp.groupby(['gid', 'season']).agg(fpa=('fp', 'sum'), gp=('fp', 'size'))
def hist2(g_, s):
    f = n = 0.0
    for k_, w in ((1, 1), (2, .5), (3, .25)):
        if (g_, s - k_) in GA.index: r = GA.loc[(g_, s - k_)]; f += w * r.fpa; n += w * r.gp
    return f, n
H2 = np.array([hist2(a, b) for a, b in zip(S3.gid, S3.season)]); S3['h_fpa'], S3['h_gp'] = H2.T
lg_all = glp.groupby('season').fp.mean(); lg_all.index += 1; S3['lg_fpa'] = S3.season.map(lg_all)
def kapp(D, K=20): pr = (D.h_fpa + 25 * D.lg_fpa) / (D.h_gp + 25); return (D.A_fp + K * pr) / (D.A_n + K)
L2 = []
for lab, seas in (('2018-2025', range(2018, 2026)), ('2016-2025', range(2016, 2026)), ('2026 m>=3', [2026])):
    R = []
    for s in seas:
        tr = S3[(S3.season < s) & (S3.season <= 2025)]; p = tune(tr); te = S3[S3.season == s].copy(); te['G6'] = g6(te, p); te['K20'] = k20p(te); te['Kapp'] = kapp(te)
        kb = min(KGRID, key=lambda K: E(kapp(tr, K), tr)); te['Kapp_tun'] = kapp(te, kb); te['kb'] = kb; R.append(te)
    x = pd.concat(R); x = x[x.r_fp.notna() & ((x.m >= 3) if seas == [2026] else True)]
    for c in ('K20', 'Kapp', 'Kapp_tun'):
        g, k = E(x.G6, x), E(x[c], x); w = sum(E(y.G6, y) < E(y[c], y) for _, y in x.groupby('season'))
        L2.append(f'F {lab}: G6 {g:.3f} vs {c} {k:.3f} ({100*(g/k-1):+.1f} %), {w}/{x.season.nunique()}' + (f'  K choisis {sorted(set(x.kb))}' if c == 'Kapp_tun' else ''))
print('\n'.join(L2)); open(OUT + 'g6_audit.txt', 'a').write('\n'.join(L2) + '\n')
# G. grille élargie (Kb et Ks butaient au bord : 16000-32000 et 80)
GRID.update(Kb=(1000, 4000, 16000, 32000, 64000, 128000, 1e6), Ks=(20, 40, 80, 160, 320, 1000), Kw=(10, 20, 40, 80, 160, 320))
L3 = []
for lab, seas in (('2018-2025', range(2018, 2026)), ('2016-2025', range(2016, 2026)), ('2026 m>=3', [2026])):
    R = []
    for s in seas:
        tr = S3[(S3.season < s) & (S3.season <= 2025)]; p = tune(tr); te = S3[S3.season == s].copy(); te['G6'] = g6(te, p); te['K20'] = k20p(te)
        kb = min(KGRID, key=lambda K: E(kapp(tr, K), tr)); te['Kapp_tun'] = kapp(te, kb); te['p'] = json.dumps(p); R.append(te)
    x = pd.concat(R); x = x[x.r_fp.notna() & ((x.m >= 3) if seas == [2026] else True)]
    for c in ('K20', 'Kapp_tun'):
        g, k = E(x.G6, x), E(x[c], x); w = sum(E(y.G6, y) < E(y[c], y) for _, y in x.groupby('season'))
        L3.append(f'G {lab}: G6 grille large {g:.3f} vs {c} {k:.3f} ({100*(g/k-1):+.1f} %), {w}/{x.season.nunique()}')
    L3.append('   réglage dernier : ' + x.p.iloc[-1])
print('\n'.join(L3)); open(OUT + 'g6_audit.txt', 'a').write('\n'.join(L3) + '\n')
