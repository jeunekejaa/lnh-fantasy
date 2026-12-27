# j3 (G_cartes) : chiffres du volet fantasy des cartes, pour TOUS les patineurs de projections_2026-27.csv (etat au 22 dec. 2026).
# Aucun nouveau reglage : on applique les modeles deja valides.
#  - FP/match Strange et decoupage : A_strange_prod/projections_2026-27.csv (+ contributions propres de Strange recalculees depuis strange_prod_constantes.json)
#  - matchs attendus + pastille de durabilite : regle (a) de D_secondaires (arbres de l'idee 09, sans B3, appris sur 2016-2025)
#  - fourchette P10-P90 du total restant : idee 09, regression quantile + elargissement conforme (cible 80 %)
#  - drapeau recrue (regle e) : recrue (< 25 matchs LNH avant la saison) ET part de la projection venant de la base >= 0,60
# CARTES (27 dec. 2026) : copie de chaine/volet_calc.py (= j3_G_calc.py) adaptee a la chaine rebatie.
#  - projections + constantes Strange : labo-cloud/execution/sorties/ ; durabilite/fourchettes (idee 09) et matchs 2026-27 : /home/claude/lab/
#  - equation d'avant-saison (eq_short) RETIREE (n'existe plus) ; ajout pc_<stat> (melange stat par stat) et tot_saison (FP deja faits)
#  - preuves.json : chiffres de validation recalcules sur la chaine rebatie (textes de la carte)
# Sorties : labo-cloud/cartes/volet_2026-27.csv + preuves.json (copie aussi dans lab/jan3/G_cartes/)
import os, json, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
from sklearn.ensemble import HistGradientBoostingRegressor as HR, HistGradientBoostingClassifier as HC
L = os.environ.get('LAB', '/home/claude/lab') + '/'; A = '/home/claude/labo-cloud-wt/labo-cloud/execution/sorties/'; O = '/home/claude/labo-cloud-wt/labo-cloud/cartes/'; O2 = L + 'jan3/G_cartes/'; NS = 84        # saison 2026-27 : 84 matchs
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4); ST = list(SC)
P = pd.read_csv(A + 'projections_2026-27.csv')
CST = json.load(open(A + 'strange_prod_constantes.json')); os.makedirs(O, exist_ok=True)
# ---------- 1. contributions propres de Strange par famille (centrees sur la moyenne d'entrainement = imputation)
FAM = {'contexte': ['X0sh', 'base_fp_h', 'o_fp', 'n', 'F'], 'xG': ['fin', 'onl'], 'chance': ['ipp', 'ipp_car', 'd_ipp', 'kluck', 'd_car'], 'merite': ['merit_pts', 'rk_t'], 'confiance': ['rk5', 'd_rk5', 'promo', 'demo', 'rk_vs_all']}
P['X0sh'] = P.formule_strange; P['base_fp_h'] = P.base_v71_fp_match; P['o_fp'] = P.fp_match_saison; P['n'] = P.matchs_joues; P['F'] = (P.poste != 'D').astype(int)
P['d_ipp'] = P.ipp - P.ipp_car; P['promo'] = (P.d_rk5 >= 2).astype(float); P['demo'] = (P.d_rk5 <= -2).astype(float)
def contrib(rd):
    out = {f: np.zeros(len(P)) for f in FAM}; cst = rd['constante']
    for c in rd['colonnes']:
        nm = c['nom']; root = nm[:-2] if nm.endswith('_x') else nm; fam = [f for f, v in FAM.items() if root in v][0]
        v = P[root] / np.sqrt(P.n) if nm.endswith('_x') else P[root]
        if root in ('promo', 'demo'): v = v.where(P.d_rk5.notna() | (root in ('promo', 'demo')), np.nan)
        man = v.isna(); x = v.fillna(c['imputation'])
        out[fam] += (c['poids'] * (x - c['imputation'])).values + (c['poids_si_manquant'] * (man.astype(float) - 0)).values
        cst += c['poids'] * c['imputation']
    return out, cst
cs, k0 = contrib(CST['ridge_strange'])
for f in FAM: P['s_' + f] = cs[f]
P['s_contexte'] += k0                                    # constante du ridge rangee avec le recalage du niveau
P['s_tot'] = P[['s_' + f for f in FAM]].sum(axis=1)
err = (P.X0sh + P.s_tot - P.strange_fp_match).abs()
print('controle Strange = formule + corrections : ecart max', round(err.max(), 4), '| moyen', round(err.mean(), 5))
print('controle chance (propre) vs c_chance_kodo :', round((P.s_chance - P.c_chance_kodo).abs().max(), 4), '| confiance', round((P.s_confiance - P.c_confiance).abs().max(), 4))
# ---------- 2. situation actuelle de chaque patineur (meme construction que j3_D_a_dur.py, mais au DERNIER match)
sk = pd.read_pickle(L + 'sk.pkl'); sk = sk[(sk.season >= 2010) & (sk.season <= 2025)]
GPC = sk.groupby('pid').size()                                                     # matchs LNH avant 2026-27 (2010-2025)
T = sk.groupby(['season', 'pid']).agg(gp=('fp', 'size'), fp=('fp', 'sum'), hit=('hit', 'sum'), blk=('blk', 'sum'), toi=('toi', 'sum')).reset_index()
tgo = pd.read_pickle(L + 'tg.pkl'); tgo = tgo[(tgo.season >= 2010) & (tgo.season <= 2025)]
GSm = tgo.groupby(['season', 'team']).size().groupby('season').median(); T['share'] = (T.gp / T.season.map(GSm)).clip(0, 1); Ti = T.set_index(['pid', 'season'])
del sk
C = json.load(open(L + 'careers.json'))
s6 = pd.read_pickle(L + 'jan3/D_secondaires/sk26x.pkl'); t6 = pd.read_pickle(L + 'jan3/D_secondaires/tg26x.pkl'); t6['date'] = pd.to_datetime(t6.date)
t6 = t6.sort_values(['team', 'date']); t6['ti'] = t6.groupby('team').cumcount() + 1; GP_now = t6.groupby('team').ti.max()
s6 = s6.merge(t6[['gameId', 'team', 'ti']], on=['gameId', 'team'], how='left').sort_values(['pid', 'gameDate']); s6 = s6[s6.toi > 0]
BV = pd.read_pickle(L + 'honest_v71ps_parts/2026.pkl').set_index('pid')
FS = CST['formule_strange']; KAPP = CST['KAPP']
rows = []
for p, g in s6.groupby('pid'):
    n = len(g); tm = g.team.iloc[-1]; E = int(GP_now[tm]); R = NS - E; ti = g.ti.values
    gaps = np.diff(np.concatenate([[0], ti])) - 1; F = int(g.grp.iloc[0] != 'D')
    r = dict(pid=p, n_now=n, E=E, R=R, o_fp_now=g.fp.mean(), sd_o=g.fp.std(), sh_cur=min(n / E, 1), miss_so=max(E - n, 0), gap_max=max(gaps.max(), 0),
             hit_g=g.hit.mean(), blk_g=g.blk.mean(), toi_g=g.toi.mean() / 60, F=F, gp_avant=int(GPC.get(p, 0)))
    for k in (1, 2, 3): r[f'sh{k}'] = Ti.share.get((p, 2026 - k), np.nan)
    prev = [Ti.share.get((p, 2026 - k)) for k in range(1, 7) if (p, 2026 - k) in Ti.index]
    r['n_hist'] = len(prev); r['car_sh'] = np.mean(prev) if prev else np.nan; r['car_min'] = np.min(prev) if prev else np.nan
    if (p, 2025) in Ti.index:
        t1 = Ti.loc[(p, 2025)]; r['hit1'] = t1.hit / t1.gp; r['blk1'] = t1.blk / t1.gp; r['fpg1'] = t1.fp / t1.gp
        toi_ly = t1.toi / t1.gp / 60 if t1.gp >= 20 else np.nan
    else: toi_ly = np.nan
    b = C.get(str(p), {}).get('b'); r['age'] = (2026 - int(b[:4]) - (1 if b[5:7] >= '09' else 0)) if b else np.nan
    r['wt'] = C.get(str(p), {}).get('w') or np.nan
    # part de la projection qui vient encore de la base (idee 08) + controle : X0sh recalcule
    if p in BV.index:
        bv = BV.loc[p]; den = sum(SC[c] * bv['ps_' + c] for c in ST); bc = {c: bv['ps_' + c] * bv.v7c / den for c in ST}
        lam10 = .5 ** (1 / 10); w10 = lam10 ** np.arange(n - 1, -1, -1); toi_r = (w10 * g.toi.values / 60).sum() / w10.sum()
        role = np.clip(toi_r / toi_ly, .6, 1.6) ** FS['r'] if pd.notna(toi_ly) else 1.0
        x0 = 0; xb = 0; pcs = {}
        for c in ST:
            k = KAPP[c] * (FS['K'][c] if F else FS['KD'][c]); H = FS['H'][c]; w = (.5 ** (1 / H)) ** np.arange(n - 1, -1, -1) if H else np.ones(n)
            base = bc[c] * (role if c in ('g', 'a', 'sog', 'hit', 'blk') else 1); Nn = w.sum(); S = (w * g[c].values).sum()
            pcs[c] = SC[c] * (k * base + S) / (k + Nn); x0 += pcs[c]; xb += SC[c] * k * base / (k + Nn)
        r.update({'pc_' + c: pcs[c] for c in ST}); r['X0_recalc'] = x0; r['part_base'] = xb / x0 if x0 > 0 else np.nan
    rows.append(r)
V = pd.DataFrame(rows)
# ---------- 3. matchs attendus et durabilite (regle a : D' sans B3, appris sur U de l'idee 09)
U = pd.read_pickle(L + 'kodo_idees/09_fourchettes/U.pkl')
BASEG = ['n', 'R', 'E', 'sh_cur', 'miss_so', 'gap_max', 'F']
DUR = ['sh1', 'sh2', 'sh3', 'car_sh', 'car_min', 'n_hist', 'age', 'wt', 'hit_g', 'blk_g', 'hit1', 'blk1', 'toi_g', 'o_fp']
reg = lambda: HR(max_depth=3, learning_rate=.05, max_iter=250, min_samples_leaf=200, l2_regularization=5.0, random_state=0)
clf = lambda: HC(max_depth=3, learning_rate=.05, max_iter=250, min_samples_leaf=200, l2_regularization=5.0, random_state=0)
X = V.rename(columns={'n_now': 'n', 'o_fp_now': 'o_fp'})
cols = BASEG + DUR
V['sh_D'] = np.clip(reg().fit(U[cols], U.share_r).predict(X[cols]), 0, 1)
V['pd_D'] = clf().fit(U[cols], U.dur).predict_proba(X[cols])[:, 1]
V['pastille'] = pd.cut(V.pd_D, [-1, .4, .65, 2], labels=['fragile', 'moyen', 'solide']).astype(str)
V['matchs_attendus'] = V.sh_D * V.R
# ---------- 4. total restant + fourchette (idee 09 : Q2 + elargissement conforme)
V = V.merge(P[['pid', 'nom', 'equipe', 'poste', 'matchs_joues', 'actif', 'blesse_longue_duree', 'espn_statut', 'strange_fp_match', 'xavier_fp_match', 'formule_strange', 'formule_app',
              'fp_match_saison', 'base_v71_fp_match', 'c_formule_nette', 'c_xG', 'c_chance_kodo', 'c_merite', 'c_confiance', 's_contexte', 's_xG', 's_chance', 's_merite', 's_confiance', 's_tot',
              'fin', 'onl', 'ipp', 'ipp_car', 'kluck', 'rk5', 'rk_t', 'merit_pts', 'explication']], on='pid', how='inner')
V['c'] = V.strange_fp_match; V['of9'] = True
V['total_centre'] = V.matchs_attendus * V.c
RE = pd.read_pickle(L + 'kodo_idees/09_fourchettes/R_eval.pkl'); RE['That'] = RE.sh_D * RE.R * RE.c; RE['ratio'] = RE.fp_rest / RE.That.clip(lower=1)
FQ = ['n', 'R', 'c', 'sh_D', 'pd_D', 'sh_cur', 'car_sh', 'car_min', 'age', 'F', 'sd_o', 'toi_g', 'hit_g', 'blk_g', 'of9', 'miss_so']
Xq = V.rename(columns={'n_now': 'n'})[FQ].astype(float)
for q in (.1, .5, .9):
    m = HR(loss='quantile', quantile=q, max_depth=3, learning_rate=.05, max_iter=200, min_samples_leaf=200, random_state=0).fit(RE[FQ].astype(float), RE.ratio)
    V[f'q{int(q*100)}'] = np.clip(m.predict(Xq), 0, None) * V.total_centre.clip(lower=1)
a = np.sort(V[['q10', 'q50', 'q90']].values, axis=1); V['q10'], V['q50'], V['q90'] = a[:, 0], a[:, 1], a[:, 2]
TR = pd.read_pickle(L + 'kodo_idees/09_fourchettes/T_ranges.pkl'); fC = 1.0
for f in np.arange(1, 1.5, .01):
    lo = TR['Q2_0.5'] - f * (TR['Q2_0.5'] - TR['Q2_0.1']); hi = TR['Q2_0.5'] + f * (TR['Q2_0.9'] - TR['Q2_0.5'])
    if ((TR.y >= lo) & (TR.y <= hi)).mean() >= .80: fC = f; break
print('facteur d elargissement (2018-2025) :', round(fC, 2))
V['p10'] = (V.q50 - fC * (V.q50 - V.q10)).clip(lower=0); V['p50'] = V.q50; V['p90'] = V.q50 + fC * (V.q90 - V.q50)
# ---------- 5. drapeau recrue (regle e)
V['recrue'] = V.gp_avant < 25; V['theorique'] = V.recrue & (V.part_base >= .60)
# blesses / inactifs : le modele de durabilite ne s'applique pas (regle a)
ina = V.actif != 'oui'
for c in ('sh_D', 'pd_D', 'matchs_attendus', 'total_centre', 'p10', 'p50', 'p90'): V.loc[ina, c] = np.nan
V.loc[ina, 'pastille'] = 'blesse_ou_absent'
# ---------- 6. (l'equation d'avant-saison eq_short n'existe plus : bloc retire, aucune colonne pred_*)
# melange stat par stat ramene exactement sur formule_strange (le chiffre affiche) ; FP deja faits cette saison
pcc = ['pc_' + c for c in ST]; ech = V.formule_strange / V[pcc].sum(axis=1)
for c in pcc: V[c] = V[c] * ech
V['tot_saison'] = V.fp_match_saison * V.matchs_joues
# ---------- 7. preuves recalculees (textes de la carte)
RE8 = RE[RE.season >= 2018].copy(); RE8['past'] = pd.cut(RE8.pd_D, [-1, .4, .65, 2], labels=['fragile', 'moyen', 'solide']).astype(str)
D26 = pd.read_pickle(L + 'jan3/D_secondaires/a_dur_2026.pkl'); D26['past'] = pd.cut(D26.pd_D, [-1, .4, .65, 2], labels=['fragile', 'moyen', 'solide']).astype(str)
lo = TR['Q2_0.5'] - fC * (TR['Q2_0.5'] - TR['Q2_0.1']); hi = TR['Q2_0.5'] + fC * (TR['Q2_0.9'] - TR['Q2_0.5'])
PR = dict(part_hist=RE8.groupby('past').share_r.mean().round(3).to_dict(), part_2026=D26.groupby('past').share_h.mean().round(3).to_dict(),
          mae_dur=round(float((RE8.sh_D * RE8.R * RE8.c - RE8.fp_rest).abs().mean()), 2), mae_plein=round(float((RE8.R * RE8.c - RE8.fp_rest).abs().mean()), 2),
          couverture=round(float(((TR.y >= lo) & (TR.y <= hi)).mean()), 3), fC=round(float(fC), 2), saisons='2018-2025')
json.dump(PR, open(O + 'preuves.json', 'w'), ensure_ascii=False, indent=1); print('preuves', PR)
print('controle X0sh recalcule vs CSV : ecart max', round((V.X0_recalc - V.formule_strange).abs().max(), 4), '| median', round((V.X0_recalc - V.formule_strange).abs().median(), 5))
print('joueurs', len(V), '| actifs', int((~ina).sum()), '| pastilles', V.pastille.value_counts().to_dict(), '| theoriques', int(V.theorique.sum()), 'recrues', int(V.recrue.sum()))
V.to_csv(O + 'volet_2026-27.csv', index=False, encoding='utf-8-sig'); os.makedirs(O2, exist_ok=True); V.to_csv(O2 + 'volet_2026-27.csv', index=False, encoding='utf-8-sig')
show = V[V.pid.isin([8481540, 8478402, 8477934, 8480069, 8476958])]
print(show[['nom', 'n_now', 'E', 'R', 'strange_fp_match', 'xavier_fp_match', 'sh_D', 'pd_D', 'pastille', 'matchs_attendus', 'total_centre', 'p10', 'p50', 'p90', 'part_base', 'recrue', 'blesse_longue_duree', 'base_v71_fp_match', 'tot_saison', 'pc_g', 'pc_a',
            's_contexte', 's_xG', 's_chance', 's_merite', 's_confiance']].round(3).T.to_string())
