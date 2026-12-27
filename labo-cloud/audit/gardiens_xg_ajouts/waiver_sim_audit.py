"""Simulateur de ballottage W, saisons 2016-17 à 2025-26, jour par jour, information disponible à chaque date seulement.
Ligue : repêchage honnête (D1 : v7.1 + G5 pour nous, ADP bruité pour les 11 autres), 12 équipes. Agents libres = patineurs non repêchés.
Nous : chaque matin (après les matchs de la veille), on peut ajouter l'agent libre le mieux classé par la stratégie s'il dépasse notre pire patineur
(même stratégie) de 0,15 FP/match ; il prend la place de ce pire patineur (qui retourne au bassin). Au plus 7 ajouts par semaine.
Stratégies : W-1 aucun ajout · W0 Xavier (point de départ v7.1 pour les vétérans, générique sinon) · W1 B2 seul (espoirs appelés, classés par leur
valeur B2 « si joue », sans tenir compte de leur production) · W2 Xavier avec point de départ B2 pour les espoirs · Oracle (FP futurs réels : plafond).
Concurrence : chaque jour, chaque agent libre « en émergence » (7 derniers matchs ≥ seuil, 5 matchs au moins) peut être ramassé par une autre équipe,
avec un risque quotidien fixé par la force de la série (calibré sur 2026-27 : 18 %, 39 %, 80 % en 14 jours) × exp(β·z), où z = score de persistance
appris SUR LES SAISONS PRÉCÉDENTES à partir de signaux observables (série, saison, saison passée, changement de glace et de glace AN, matchs joués).
β : C0 reproduit l'écart observé en 2026-27 (+0,60 FP/match entre ramassés vite et jamais ramassés), C1 +0,80, C2 +1,00. Nous agissons avant eux le matin."""
import glob, sys, numpy as np, pandas as pd
WS = '/home/claude/labo-cloud-wt/labo-cloud/audit/gardiens_xg_ajouts/wsim/'
from sklearn.linear_model import Ridge
SEASONS = range(2016, 2026); TH_RAW = 2.14; MARGIN = .15; ADDS_WK = 7; K = 20
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); sk = sk[sk.season.between(2009, 2025)].copy()
sk['d'] = pd.to_datetime(sk.gameDate); sk['toi'] = sk.toi / 60; sk['pptoi'] = sk.pptoi / 60
sk = sk.sort_values(['pid', 'd'])
V71 = pd.concat([pd.read_pickle(f) for f in glob.glob('/home/claude/lab/honest_v71ps_parts/*.pkl')])
import os
B = pd.read_pickle(WS + 'modelB.pkl') if os.path.exists(WS + 'modelB.pkl') else pd.DataFrame(columns=['year', 'pid', 'D', 'B2', 'fpg_if']); B['season'] = B.year + 1
# AUDIT : goalie_testA.pkl (G4-2) absent -> substitut : FP de la saison passee ramenes a 82 matchs (proj et fp1), gardiens de 20+ departs l'an passe
_gl = pd.read_pickle('/home/claude/lab/gl.pkl'); _gl['fp'] = 3*_gl.wins - _gl.goalsAgainst + .2*_gl.saves + 3*_gl.shutouts + _gl.otLosses
_gs = _gl.groupby(['season', 'gid']).agg(fp=('fp', 'sum'), gs=('gamesStarted', 'sum')).reset_index(); _gs = _gs[_gs.gs >= 20]; _gs['season'] += 1
Gk = _gs.assign(fp1=_gs.fp * 82 / 82, proj=_gs.fp.clip(lower=5))[['season', 'fp1', 'proj']]
GS = sk.groupby(['season', 'team']).gameId.nunique().groupby('season').median().to_dict()
later = sk.groupby('pid').season.max().to_dict()
GRP = sk.groupby('pid').grp.last().to_dict()
LY = sk.groupby(['season', 'pid']).agg(gp=('fp', 'size'), fp=('fp', 'sum'), toi=('toi', 'mean'), pptoi=('pptoi', 'mean')).reset_index()
LY['fpg'] = LY.fp / LY.gp; LY.loc[LY.gp < 20, ['fpg', 'toi', 'pptoi']] = np.nan; LY['season'] += 1
LYd = {(s, p): (f, t, q) for s, p, f, t, q in zip(LY.season, LY.pid, LY.fpg, LY.toi, LY.pptoi)}
# ---------- score de persistance (adversaires) : appris sur des échantillons hebdomadaires de tous les patineurs, saisons antérieures seulement
def feats(fp, toi, pp, i, ly):
    """signaux observables après i matchs (indices 0..i-1)."""
    r7 = fp[max(0, i - 7):i].mean(); sea = fp[:i].mean(); l = ly[0] if ly[0] == ly[0] else sea
    dt = toi[max(0, i - 5):i].mean() - toi[:i].mean(); dp = pp[max(0, i - 5):i].mean() - pp[:i].mean()
    dl = (toi[:i].mean() - ly[1]) if ly[1] == ly[1] else 0.0
    return [r7, sea, l, dt, dp, dl, min(i, 40)]
PS = {}
for s, d in sk.groupby('season'):
    X, Y = [], []
    for p, g in d.groupby('pid'):
        fp, toi, pp = g.fp.values, g.toi.values, g.pptoi.values; ly = LYd.get((s, p), (np.nan, np.nan, np.nan))
        for i in range(5, len(fp) - 5, 4):
            X.append(feats(fp, toi, pp, i, ly)); Y.append(fp[i:i + 20].mean())
    PS[s] = (np.array(X), np.array(Y))
def pmodel(s):
    X = np.vstack([PS[t][0] for t in PS if t < s]); Y = np.concatenate([PS[t][1] for t in PS if t < s])
    return Ridge(alpha=1.0).fit(X, Y)
# ---------- repêchage honnête (D1)
NT, R_ = 12, 21; NEED = {'F': 10, 'D': 6, 'G': 2}
def ok(c, g):
    c2 = dict(c); c2[g] += 1
    if c2['G'] > 3 or c2['F'] > 13 or c2['D'] > 9: return False
    return sum(max(c2[k], NEED[k]) for k in NEED) <= R_
def draft(s, slot):
    G_ = GS[s]; v = V71[V71.season == s].copy(); v['gpa'] = v.gp
    v = v[~((v.gpa == 0) & (v.pid.map(later).fillna(0) <= s))]; v = v[v.gp1.notna() | v.gp2.notna()]
    b = B[(B.season == s) & ~B.pid.isin(v.pid)]
    P = pd.concat([pd.DataFrame({'pid': v.pid, 'grp': v.grp, 'proj': v.v7c * G_, 'adp': (0.6 * v.fpg1.fillna(v.v7c) + 0.4 * v.base.fillna(v.fpg1.fillna(v.v7c))) * G_}),
                   pd.DataFrame({'pid': b.pid, 'grp': np.where(b.D == 1, 'D', 'F'), 'proj': 0.0, 'adp': b.B2}),
                   pd.DataFrame({'pid': -1, 'grp': 'G', 'proj': Gk[Gk.season == s].proj.values, 'adp': Gk[Gk.season == s].fp1.fillna(40).values * G_ / 82})], ignore_index=True)
    n = len(P); grp = P.grp.values; rng = np.random.default_rng(s * 100 + slot * 3)
    o_opp = np.argsort(-(P.adp.fillna(0).values * (1 + rng.normal(0, .12, n)))); o_me = np.argsort(-P.proj.values)
    order = [i for r in range(R_) for i in (range(NT) if r % 2 == 0 else range(NT - 1, -1, -1))]
    tk = np.zeros(n, bool); Cn = [{'F': 0, 'D': 0, 'G': 0} for _ in range(NT)]; mine = []
    for t in order:
        i = next((j for j in (o_me if t == slot else o_opp) if not tk[j] and ok(Cn[t], grp[j])), None)
        if i is None: continue
        tk[i] = True; Cn[t][grp[i]] += 1
        if t == slot: mine.append(i)
    taken = set(P.pid.values[tk]) - {-1}; me = [int(P.pid.values[i]) for i in mine if grp[i] != 'G' and P.pid.values[i] == P.pid.values[i]]
    return taken, me, dict(zip(v.pid, v.v7c))
# ---------- une saison
def season(s, slot, beta, strategies, pm, rng_seed):
    taken, me, v7 = draft(s, slot)
    d = sk[sk.season == s]; days = np.sort(d.d.unique()); wk0 = pd.Timestamp(days[0])
    bb = B[B.season == s].dropna(subset=['pid']); b2 = dict(zip(bb.pid.astype(int), bb.fpg_if)); b2tot = dict(zip(bb.pid.astype(int), bb.B2))
    PL = {}
    for p, g in d.groupby('pid'):
        PL[p] = dict(d=g.d.values, fp=g.fp.values, toi=g.toi.values, pp=g.pptoi.values, ly=LYd.get((s, p), (np.nan, np.nan, np.nan)), tm=g.team.values)
    TS = {t: np.sort(x.d.unique()) for t, x in d.groupby('team')}
    TH = TH_RAW * (GS[2025] / GS[2025])          # seuil en FP/match (barème identique d'une saison à l'autre)
    prior_gen = np.nanpercentile([np.mean(x['fp']) for x in PL.values() if len(x['fp']) >= 20], 35)
    def cfg(strat):
        if strat.startswith('Q:'): return MARGIN, K, 0.0, 3
        if strat.startswith('X:') or strat.startswith('P:'):
            m, k, a, g = strat.split(':')[1:]; return float(m), float(k), float(a), int(g)
        return MARGIN, K, 0.0, (1 if strat == 'W1' else 3)
    def proj(p, i, strat):
        _, K_, A_, _ = cfg(strat)
        x = PL.get(p); obs = x['fp'][:i].sum() if x else 0.0
        if strat == 'W1':
            return b2.get(p, np.nan) if (i >= 1 and p in b2 and p not in v7) else np.nan     # espoirs B2 seulement
        pr = v7.get(p)
        if pr is None or pr != pr: pr = b2.get(p, prior_gen) if strat == 'W2' else prior_gen
        if x is not None and x['ly'][1] == x['ly'][1] and i >= 3: pr *= np.clip(x['toi'][:i].mean() / x['ly'][1], .6, 1.6) ** .5
        v = (K_ * pr + obs) / (K_ + i)
        if A_ and x is not None and i >= 5:                      # réactivité : on rapproche la projection d'une série forte (7 derniers matchs ≥ 2,5)
            r7 = x['fp'][max(0, i - 7):i].mean()
            if r7 >= 2.5 and r7 > v: v += A_ * (r7 - v)
        return v
    out = {}
    for strat in strategies:
        rng = np.random.default_rng(rng_seed)
        fa = set(PL) - taken - set(me); roster = set(me); gone = set()          # gone = ramassé par un adversaire
        on = {p: [(wk0, None)] for p in me}; adds = []; first_sig = {}; desired = {}; lost = 0.0; wk_adds = {}
        idx = {p: 0 for p in PL}
        for day in days:
            day = pd.Timestamp(day)
            for p in PL:
                x = PL[p]; i = idx[p]
                while i < len(x['d']) and x['d'][i] < day.to_datetime64(): i += 1
                idx[p] = i
            # 1) notre décision du matin
            if strat != 'W-1':
                w = (day - wk0).days // 7
                if wk_adds.get(w, 0) < ADDS_WK:
                    MG, _, _, GMIN = cfg(strat); cand = [p for p in fa if p in PL and idx[p] >= GMIN]
                    if strat == 'OR':
                        sc = {p: PL[p]['fp'][idx[p]:].sum() for p in cand}; mine_sc = {p: (PL[p]['fp'][idx[p]:].sum() if p in PL else 0.0) for p in roster}
                    else:
                        sc = {p: proj(p, idx[p], strat) for p in cand}; sc = {p: v for p, v in sc.items() if v == v}
                        mine_sc = {p: proj(p, idx.get(p, 0), 'W0' if strat == 'W1' else strat) for p in roster}
                        mine_sc = {p: (v if v == v else prior_gen) for p, v in mine_sc.items()}
                    if strat.startswith('Q:'):                            # « Que faire ? » : projection × matchs au calendrier
                        mode_, filt = strat.split(':')[1], strat.split(':')[2] == '1'; C_ = float(mode_[5:]) / 10 if mode_.startswith('court') and len(mode_) > 5 else 0.0; mode_ = 'court' if mode_.startswith('court') else mode_   # Q:court15 = constante 1,5
                        sun = day + pd.Timedelta(days=(6 - day.weekday()))
                        end = sun if mode_ == 'court' else sun + pd.Timedelta(days=7) if mode_ == 'best' else day + pd.Timedelta(days=27)
                        def ng(p):
                            x = PL.get(p)
                            if x is None: return 0
                            k = idx.get(p, 0); t_ = x['tm'][k - 1] if k > 0 else x['tm'][0]; ds = TS.get(t_, np.array([], 'datetime64[ns]'))
                            return int(((ds >= day.to_datetime64()) & (ds <= end.to_datetime64())).sum())
                        pr = {p: proj(p, idx[p], 'W0') for p in cand}; pr = {p: v for p, v in pr.items() if v == v}
                        mp = {p: proj(p, idx.get(p, 0), 'W0') for p in roster}; mp = {p: (v if v == v else prior_gen) for p, v in mp.items()}
                        opts = []
                        for g_ in ('F', 'D'):
                            cg = [p for p in pr if GRP.get(p) == g_]; mg = sorted([p for p in mp if GRP.get(p) == g_], key=mp.get)[:3]
                            if not cg or not mg: continue
                            w_ = min(mg, key=lambda p: (mp[p] - C_) * ng(p)); wv = (mp[w_] - C_) * ng(w_); wW0 = min(mg, key=mp.get)
                            for p in cg:
                                n_ = ng(p); v = (pr[p] - C_) * n_
                                if v - wv > MG * max(1, n_) and (not filt or pr[p] > mp[wW0] + MG): opts.append((v - wv, p, w_))
                        if opts:
                            gap, best, worst = max(opts)
                            fa.discard(best); roster.add(best); roster.discard(worst); fa.add(worst)
                            on.setdefault(best, []).append((day, None)); on[worst][-1] = (on[worst][-1][0], day)
                            adds.append((best, day)); wk_adds[w] = wk_adds.get(w, 0) + 1
                        sc = {}
                    if sc and strat.startswith('P:'):                      # W0 positionnel : attaquant contre pire attaquant, défenseur contre pire défenseur
                        opts = []
                        for g_ in ('F', 'D'):
                            cg = {p: v for p, v in sc.items() if GRP.get(p) == g_}; mg = {p: v for p, v in mine_sc.items() if GRP.get(p) == g_}
                            if cg and mg:
                                b_ = max(cg, key=cg.get); w_ = min(mg, key=mg.get); opts.append((cg[b_] - mg[w_], b_, w_))
                                for p in cg:
                                    if cg[p] > mg[w_] + MG and p not in desired: desired[p] = day
                        if opts:
                            gap, best, worst = max(opts)
                            if gap > MG:
                                fa.discard(best); roster.add(best); roster.discard(worst); fa.add(worst)
                                on.setdefault(best, []).append((day, None)); on[worst][-1] = (on[worst][-1][0], day)
                                adds.append((best, day)); wk_adds[w] = wk_adds.get(w, 0) + 1
                        sc = {}
                    if sc:
                        best = max(sc, key=sc.get); worst = min(mine_sc, key=mine_sc.get)
                        for p in sc:
                            if strat != 'OR' and sc[p] > mine_sc[worst] + MG and p not in desired: desired[p] = day
                        if sc[best] > mine_sc[worst] + (MG if strat != 'OR' else 0):
                            fa.discard(best); roster.add(best); roster.discard(worst); fa.add(worst)
                            on.setdefault(best, []).append((day, None)); on[worst][-1] = (on[worst][-1][0], day)
                            adds.append((best, day)); wk_adds[w] = wk_adds.get(w, 0) + 1
            # 2) la concurrence (pendant la journée)
            em = []
            for p in list(fa):
                x = PL.get(p); i = idx.get(p, 0)
                if x is None or i < 5: continue
                r7 = x['fp'][max(0, i - 7):i].mean()
                if r7 < TH: continue
                first_sig.setdefault(p, day)
                em.append((p, r7, pm.predict([feats(x['fp'], x['toi'], x['pp'], i, x['ly'])])[0]))
            if em:
                z = np.array([e[2] for e in em]); z = np.clip((z - ZM) / ZS, -2.5, 2.5)
                for (p, r7, _), zz in zip(em, z):
                    h = (0.014 if r7 < 2.5 else 0.035 if r7 < 3 else 0.109) * np.exp(beta * zz) / NORM[beta]
                    if rng.random() < min(h, .9):
                        fa.discard(p); gone.add(p)
                        if p in desired: lost += PL[p]['fp'][idx[p]:].sum()
        # bilan : chaque soir, seuls 10 A + 6 D + 2 UTIL comptent (choisis selon la projection Xavier du jour), pendant qu'ils sont à nous
        tot = 0.0; addfp = 0.0; good = 0
        for day in days:
            dd = day; on_day = []
            for p, iv in on.items():
                x = PL.get(p)
                if x is None or not any(a.to_datetime64() <= dd and (b is None or dd < b.to_datetime64()) for a, b in iv): continue
                k = np.searchsorted(x['d'], dd)
                if k < len(x['d']) and x['d'][k] == dd:
                    v = proj(p, int(k), 'W0'); on_day.append((v if v == v else prior_gen, GRP.get(p, 'F'), x['fp'][k], p))
            F_ = sorted([o for o in on_day if o[1] == 'F'], reverse=True); D_ = sorted([o for o in on_day if o[1] == 'D'], reverse=True)
            pick = F_[:10] + D_[:6] + sorted(F_[10:] + D_[6:], reverse=True)[:2]
            for v, g_, f_, p in pick:
                tot += f_
                if p not in me: addfp += f_
        LINEUP_TOT = tot

        for p, t in adds:
            x = PL[p]; m = x['d'] >= t.to_datetime64()
            if m.sum() and x['fp'][m][:20].mean() >= TH: good += 1
        delays = [(t - first_sig[p]).days for p, t in adds if p in first_sig and t >= first_sig[p]]
        out[strat] = dict(fp=tot, addfp=addfp, adds=len(adds), good=good, lost=lost, delay=np.median(delays) if delays else np.nan)
    return out
# ---------- calibrage de β et normalisation (sur la saison la plus ancienne, sans stratégie : la concurrence seule)
if __name__ == '__main__':
    mode = sys.argv[1]
    global_ns = globals()
    if mode == 'calib':
        s = 2016; pm = pmodel(s); d = sk[sk.season == s]
        # z des émergences (pour centrer/normaliser), puis écart « ramassés vite − jamais ramassés »
        E = []
        for p, g in d.groupby('pid'):
            fp, toi, pp = g.fp.values, g.toi.values, g.pptoi.values; ly = LYd.get((s, p), (np.nan, np.nan, np.nan))
            for i in range(5, len(fp) - 3):
                if fp[i - 7 if i >= 7 else 0:i].mean() >= TH_RAW:
                    E.append((fp[i - 7 if i >= 7 else 0:i].mean(), pm.predict([feats(fp, toi, pp, i, ly)])[0], fp[i + 1:].mean() if i + 1 < len(fp) else np.nan)); break
        E = np.array(E); ZM, ZS = E[:, 1].mean(), E[:, 1].std()
        print(f'score de persistance (appris avant 2016) — corr. avec FP/m futurs chez les émergents : {np.corrcoef(E[~np.isnan(E[:,2]),1], E[~np.isnan(E[:,2]),2])[0,1]:.3f} · série seule : {np.corrcoef(E[~np.isnan(E[:,2]),0], E[~np.isnan(E[:,2]),2])[0,1]:.3f}')
        rng = np.random.default_rng(0)
        ok_ = ~np.isnan(E[:, 2]); E = E[ok_]; z = np.clip((E[:, 1] - ZM) / ZS, -2.5, 2.5); NRM = {}
        for beta in (0, .25, .5, .75, 1, 1.5, 2, 3):
            nrm = np.mean(np.exp(beta * z)); NRM[beta] = nrm; g = []
            for _ in range(300):
                h = np.where(E[:, 0] < 2.5, .014, np.where(E[:, 0] < 3, .035, .109)) * np.exp(beta * z) / nrm
                fast = rng.random(len(E)) < 1 - (1 - np.minimum(h, .9)) ** 3; never = ~fast & (rng.random(len(E)) > 1 - (1 - np.minimum(h, .9)) ** 40)
                m = fast | never; X = np.column_stack([np.ones(m.sum()), fast[m], E[m, 0]]); g.append(np.linalg.lstsq(X, E[m, 2], rcond=None)[0][1])
            print(f'  β = {beta:<4} écart « ramassé vite » à force de série égale : {np.mean(g):+.2f} FP/m · normalisation {nrm:.3f}')
        np.save(WS + 'zstats.npy', np.array([ZM, ZS])); np.save(WS + 'norm.npy', np.array([[b, v] for b, v in NRM.items()]))
        np.save(WS + 'zstats.npy', np.array([ZM, ZS]))
    if mode == 'run':
        beta = float(sys.argv[2]); seasons = [int(x) for x in sys.argv[3].split(',')]; slots = [int(x) for x in sys.argv[4].split(',')]
        ZM, ZS = np.load(WS + 'zstats.npy'); global_ns['ZM'], global_ns['ZS'] = ZM, ZS; global_ns['NORM'] = {float(b): v for b, v in np.load(WS + 'norm.npy')}
        import pickle, time
        for s in seasons:
            pm = pmodel(s); t0 = time.time(); res = []
            for slot in slots:
                r = season(s, slot, beta, ['W-1', 'W0', 'W1', 'W2', 'OR'], pm, s * 7 + slot)
                for k, v in r.items(): res.append(dict(season=s, slot=slot, beta=beta, strat=k, **v))
            pickle.dump(res, open(WS + f'wsim_{beta}_{s}.pkl', 'wb')); print(s, f'{time.time() - t0:.0f} s', flush=True)

    if mode == 'grid':
        beta = float(sys.argv[2]); seasons = [int(x) for x in sys.argv[3].split(',')]; slots = [0, 5, 11]
        ZM, ZS = np.load(WS + 'zstats.npy'); global_ns['ZM'], global_ns['ZS'] = ZM, ZS
        global_ns['NORM'] = {float(b): v for b, v in np.load(WS + 'norm.npy')}
        G_ = ['W-1'] + [f'X:{m}:{k}:{a}:{g}' for m in (0, .1, .15, .25, .4) for k in (20, 18.2, 16.7) for a in (0, .15, .3) for g in (3,)] + ['X:0.15:20:0:5', 'X:0.15:20:0:7']
        import pickle, time
        for s_ in seasons:
            pm = pmodel(s_); t0 = time.time(); res = []
            for slot in slots:
                r = season(s_, slot, beta, G_, pm, s_ * 7 + slot)
                for k, v in r.items(): res.append(dict(season=s_, slot=slot, beta=beta, strat=k, **v))
            pickle.dump(res, open(WS + f'wgrid_{beta}_{s_}.pkl', 'wb')); print(s_, f'{time.time() - t0:.0f} s', flush=True)
    if mode == 'kset':
        beta = float(sys.argv[2]); seasons = list(range(2016, 2026)); slots = [0, 5, 11]
        ZM, ZS = np.load(WS + 'zstats.npy'); global_ns['ZM'], global_ns['ZS'] = ZM, ZS
        global_ns['NORM'] = {float(b): v for b, v in np.load(WS + 'norm.npy')}
        S_ = ['W-1'] + [f'X:0.15:{k}:0:3' for k in (20, 16.7, 15, 13.3)]
        import pickle
        res = []
        for s_ in seasons:
            pm = pmodel(s_)
            for slot in slots:
                r = season(s_, slot, beta, S_, pm, s_ * 7 + slot)
                for k, v in r.items(): res.append(dict(season=s_, slot=slot, beta=beta, strat=k, **v))
            print(s_, flush=True)
        pickle.dump(res, open(WS + f'wk_{beta}.pkl', 'wb'))

    if mode == 'pos':
        beta = float(sys.argv[2]); seasons = list(range(2016, 2026)); slots = [0, 5, 11]
        ZM, ZS = np.load(WS + 'zstats.npy'); global_ns['ZM'], global_ns['ZS'] = ZM, ZS
        global_ns['NORM'] = {float(b): v for b, v in np.load(WS + 'norm.npy')}
        import pickle; res = []
        for s_ in seasons:
            pm = pmodel(s_)
            for slot in slots:
                r = season(s_, slot, beta, ['W-1', 'X:0.15:20:0:3', 'P:0.15:20:0:3'], pm, s_ * 7 + slot)
                for k, v in r.items(): res.append(dict(season=s_, slot=slot, beta=beta, strat=k, **v))
        pickle.dump(res, open(WS + f'wpos_{beta}.pkl', 'wb')); print('ok', beta, flush=True)

    if mode == 'qf':
        beta = float(sys.argv[2]); seasons = [int(x) for x in sys.argv[3].split(',')]; slots = [0, 5, 11]
        ZM, ZS = np.load(WS + 'zstats.npy'); global_ns['ZM'], global_ns['ZS'] = ZM, ZS
        global_ns['NORM'] = {float(b): v for b, v in np.load(WS + 'norm.npy')}
        ST = ['W-1', 'P:0.15:20:0:3', 'Q:best:0', 'Q:court:0', 'Q:long:0', 'Q:best:1', 'Q:court:1', 'Q:long:1']
        import pickle
        for s_ in seasons:
            pm = pmodel(s_); res = []
            for slot in slots:
                r = season(s_, slot, beta, ST, pm, s_ * 7 + slot)
                for k, v in r.items(): res.append(dict(season=s_, slot=slot, beta=beta, strat=k, **v))
            pickle.dump(res, open(WS + f'wqf_{beta}_{s_}.pkl', 'wb')); print(s_, flush=True)

    if mode == 'main':      # AUDIT : test principal W0P vs « Que faire ? » court vs court + constante 1,5
        beta = float(sys.argv[2]); seasons = [int(x) for x in sys.argv[3].split(',')]; slots = [0, 5, 11]
        ZM, ZS = np.load(WS + 'zstats.npy'); global_ns['ZM'], global_ns['ZS'] = ZM, ZS
        global_ns['NORM'] = {float(b): v for b, v in np.load(WS + 'norm.npy')}
        ST = os.environ.get('WST', 'W-1,P:0.15:20:0:3,Q:court:0,Q:court15:0').split(',')
        import pickle, time
        for s_ in seasons:
            pm = pmodel(s_); res = []; t0 = time.time()
            for slot in slots:
                r = season(s_, slot, beta, ST, pm, s_ * 7 + slot)
                for k, v in r.items(): res.append(dict(season=s_, slot=slot, beta=beta, strat=k, **v))
            pickle.dump(res, open(WS + f'wmain_{beta}_{s_}.pkl', 'wb')); print(s_, f'{time.time() - t0:.0f} s', flush=True)
