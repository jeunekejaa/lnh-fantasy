import os, sys, pickle; exec(open('/home/claude/labo-cloud-wt/labo-cloud/audit/v71/prep.py').read())
import shap, sklearn; print('sklearn', sklearn.__version__)
PID = 8481540; s = 2026
fac = factors(s); LF = lgfeat(D, fac)[['lg1', 'ppg1']]
X = pd.concat([D, nhle(D, fac), LF], axis=1); XF = ['xgp1', 'xp1', 'xgp2', 'xp2']
X['lg1'] = X['lg1'].where(X['lg1'] >= 0, np.nan)
tr = ((D['season'] < s) & (D['gp'] >= 20)).values; te = (D['season'] == s).values; w = D.loc[tr, 'gp']
usable = lambda fs: [f for f in fs if X.loc[tr, f].nunique(dropna=True) > 1]
feats = usable(BASE + XF + VAC + V6 + ['lg1', 'ppg1']); cat = [feats.index('lg1')] if 'lg1' in feats else None
print('n train', tr.sum(), 'n test', te.sum(), 'nfeats', len(feats))
ic = np.where(te & (D['pid'] == PID).values)[0]
xc = X.iloc[ic][feats]; print(xc.T.to_string())
M = {}
m = mkc('absolute_error', cat); m.fit(X.loc[tr, feats], D.loc[tr, 'fpg'], sample_weight=w); M['fp'] = m
for c_ in ST:
    m = mkc('squared_error', cat); m.fit(X.loc[tr, feats], D.loc[tr, 'y_' + c_], sample_weight=w); M[c_] = m
X['base'] = D['base']; hb = D['base'].notna().values
fR = [f for f in usable(BASE + XF + VAC + V6 + ['lg1', 'ppg1', 'base']) if X.loc[tr & hb, f].nunique(dropna=True) > 1]
catR = [fR.index('lg1')] if 'lg1' in fR else None
m = mkc('squared_error', catR); m.fit(X.loc[tr & hb, fR], (D['fpg'] - D['base'])[tr & hb], sample_weight=D.loc[tr & hb, 'gp']); M['res'] = m
ps = {c: max(0, M[c].predict(xc)[0]) for c in ST}; pb = M['fp'].predict(xc)[0]; pc = sum(SC[c] * ps[c] for c in ST)
v6c = .5 * pb + .5 * pc; b = X.iloc[ic]['base'].values[0]; res = M['res'].predict(X.iloc[ic][fR])[0]
print('ps', {c: round(v, 4) for c, v in ps.items()}, 'pb', round(pb, 4), 'pc', round(pc, 4), 'v6c', round(v6c, 4), 'base', round(b, 4), 'res', round(res, 4), 'v7c', round(b + res, 4))
for k in ['g', 'res']:
    ff = feats if k == 'g' else fR
    E = shap.TreeExplainer(M[k]); sv = E.shap_values(X.iloc[ic][ff].astype(float)); ev = E.expected_value
    o = pd.Series(sv[0], index=ff).sort_values(key=abs, ascending=False)
    print(k, 'départ', np.round(ev, 4), 'somme', round(float(np.ravel(ev)[0] + sv[0].sum()), 4)); print(o.head(12).round(4).to_string())
pickle.dump(dict(M=M, feats=feats, fR=fR), open(os.environ.get('MODELS', '/home/claude/lab/audit_v71_models2026.pkl'), 'wb'))
X.to_pickle('/home/claude/lab/audit_v71_X2026.pkl'); pd.Series(tr).to_pickle('/home/claude/lab/audit_v71_tr.pkl')
