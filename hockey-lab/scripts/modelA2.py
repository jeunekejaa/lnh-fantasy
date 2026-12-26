"""Modèle A, phase 2. Arbres (A3a) : G global (témoin) · R appris sur les repêchés · NR appris sur les non-repêchés ; RNR = R pour les repêchés, NR sinon.
Cibles : R164 (164 matchs LNH dans les 5 saisons suivantes) et R164n (40 % des matchs disponibles dans ces 5 saisons : corrige le lock-out 2012-13 et le COVID).
Calibration chronologique : pour la cohorte y, correcteur appris sur les prédictions HORS ÉCHANTILLON des cohortes ≤ y − 5. Cohortes calibrées jugées : 2013-2020."""
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier as HGBC
from sklearn.linear_model import LogisticRegression
from sklearn.isotonic import IsotonicRegression
src = open('modelA.py').read(); exec(src[:src.index('TEST = range')])
LEN = {y: (84 if y >= 2026 else 82) for y in range(2000, 2040)}; LEN.update({2004: 0, 2012: 48, 2019: 70, 2020: 56})
Y['avail5'] = [sum(LEN[t] for t in range(y + 1, y + 6)) for y in Y.year]; Y['R164n'] = (Y.nhl_next5 >= 0.4 * Y.avail5).astype(int)
def hgb(): return HGBC(max_iter=300, learning_rate=.04, max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=1.0, random_state=0)
def fitpred(tr, te, T):
    F = [c for c in F3 if tr[c].notna().any() and tr[c].nunique() > 1]
    if tr[T].sum() < 5: return np.full(len(te), tr[T].mean())
    return hgb().fit(tr[F], tr[T]).predict_proba(te[F])[:, 1]
out = []
for y in range(2008, 2021):
    tr = Y[Y.year <= y - 5]; te = Y[Y.year == y].copy(); d = te.drafted_known == 1
    for T in ('R164', 'R164n'):
        te[f'G_{T}'] = fitpred(tr, te, T)
        te[f'RNR_{T}'] = np.nan
        te.loc[d, f'RNR_{T}'] = fitpred(tr[tr.drafted_known == 1], te[d], T) if d.any() else []
        te.loc[~d, f'RNR_{T}'] = fitpred(tr[tr.drafted_known == 0], te[~d], T)
    out.append(te); print(y, flush=True)
R = pd.concat(out, ignore_index=True)
lg = lambda p: np.log(np.clip(p, 1e-4, 1 - 1e-4) / (1 - np.clip(p, 1e-4, 1 - 1e-4)))
for T in ('R164', 'R164n'):
    for M in ('G', 'RNR'):
        for c in ('platt', 'iso', 'pop'): R[f'{M}_{T}_{c}'] = np.nan
        for y in range(2013, 2021):
            h = R[R.year <= y - 5]; t = R.year == y; p = f'{M}_{T}'
            pl = LogisticRegression(C=1e4).fit(lg(h[p]).values.reshape(-1, 1), h[T]); R.loc[t, f'{p}_platt'] = pl.predict_proba(lg(R.loc[t, p]).values.reshape(-1, 1))[:, 1]
            iso = IsotonicRegression(out_of_bounds='clip', y_min=0, y_max=1).fit(h[p], h[T]); R.loc[t, f'{p}_iso'] = iso.predict(R.loc[t, p])
            for dk in (0, 1):                                    # Platt séparé repêchés / non-repêchés
                hh = h[h.drafted_known == dk]; tt = t & (R.drafted_known == dk)
                if hh[T].nunique() < 2 or not tt.any(): R.loc[tt, f'{p}_pop'] = R.loc[tt, f'{p}_platt']; continue
                pl = LogisticRegression(C=1e4).fit(lg(hh[p]).values.reshape(-1, 1), hh[T]); R.loc[tt, f'{p}_pop'] = pl.predict_proba(lg(R.loc[tt, p]).values.reshape(-1, 1))[:, 1]
R.to_pickle('/home/claude/lab/modelA2.pkl')
