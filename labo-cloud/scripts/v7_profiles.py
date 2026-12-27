"""v7, test A : y a-t-il des profils de joueurs systématiquement mal projetés, et est-ce prévisible avant la saison ?
Données : prédictions strictes de v7 (2016-17 à 2025-26). Profils définis avec la saison passée seulement.
Pour chaque profil : biais moyen (projeté − réel), sa stabilité d'une saison à l'autre, et une correction apprise sur les saisons passées."""
import numpy as np, pandas as pd
R = pd.read_pickle('/home/claude/lab/strict_all.pkl')
sk = pd.read_pickle('/home/claude/lab/sk.pkl')
SC = dict(g=3, a=2, ppp=.5, shp=.5, sog=.2, hit=.2, blk=.4)
L = sk.groupby(['season', 'pid']).agg(gp=('fp', 'size'), g=('g', 'sum'), a=('a', 'sum'), ppp=('ppp', 'sum'), sog=('sog', 'sum'), hit=('hit', 'sum'), blk=('blk', 'sum'), fp=('fp', 'sum'), toi=('toi', 'mean')).reset_index()
for c in ['g', 'a', 'ppp', 'sog', 'hit', 'blk']: L[c + 'pg'] = L[c] / L.gp
L['sh'] = L.g / L.sog.where(L.sog > 0); L['gshare'] = 3 * L.g / L.fp.where(L.fp > 0); L['ashare'] = 2 * L.a / L.fp.where(L.fp > 0)
L['physshare'] = (0.2 * L.hit + 0.4 * L.blk) / L.fp.where(L.fp > 0); L['season'] += 1
R = R.merge(L[['season', 'pid', 'gp', 'gpg', 'apg', 'pppg', 'sogpg', 'hitpg', 'blkpg', 'sh', 'gshare', 'ashare', 'physshare']].rename(columns={'gp': 'gp_ly'}), on=['season', 'pid'], how='left')
R['err'] = R.v7 - R.fpg                          # > 0 = surestimé
h = R[R.gp_ly >= 40].copy()
q = lambda c, p: h.groupby('season')[c].transform(lambda v: v.quantile(p))
PROF = {
    'buteurs (part des buts dans les FP, 20 % du haut)': h.gshare >= q('gshare', .8),
    'passeurs (part des passes, 20 % du haut)': h.ashare >= q('ashare', .8),
    'tireurs élites (tirs/match, 10 % du haut)': h.sogpg >= q('sogpg', .9),
    'gros % de tirs l\'an passé (≥ 16 %, 50+ tirs)': (h.sh >= .16) & (h.sogpg * h.gp_ly >= 50),
    'faible % de tirs l\'an passé (≤ 7 %, 100+ tirs)': (h.sh <= .07) & (h.sogpg * h.gp_ly >= 100),
    'physiques (MEÉ + TB ≥ 40 % des FP)': h.physshare >= .40,
    'défenseurs offensifs (D, 20 % du haut en FP/m)': (h.grp == 'D') & (h.fpg1 >= h[h.grp == 'D'].groupby('season').fpg1.transform(lambda v: v.quantile(.8))),
    'une seule bonne saison (an passé ≥ +0,6 vs moyenne d\'avant)': (h.fpg1 - h[['fpg2', 'fpg3']].mean(axis=1)) >= .6,
    'plusieurs saisons d\'élite (car_best ≥ 4 et base ≥ 3,5)': (h.car_best >= 4) & (h.base >= 3.5),
    'gros AN l\'an passé (PPP/match, 10 % du haut)': h.pppg >= q('pppg', .9),
}
print(f'joueurs-saisons avec 40+ matchs l\'an passé : {len(h)} · biais global v7 {np.average(h.err, weights=h.gp):+.3f}')
print(f'\n{"profil":58s} {"n":>5s} {"biais":>7s} {"saisons même signe":>19s}  biais par saison')
rows = []
for lab, m in PROF.items():
    x = h[m]; by = x.groupby('season').apply(lambda d: np.average(d.err, weights=d.gp)); b = np.average(x.err, weights=x.gp)
    same = int((np.sign(by) == np.sign(b)).sum())
    print(f'{lab:58s} {len(x):5d} {b:+7.3f} {same:>12d}/{len(by)}       ' + ' '.join(f'{v:+.2f}' for v in by.values))
    rows.append((lab, m))
# correction apprise sur les saisons passées : biais moyen du profil (ramené vers 0 selon le nombre de cas) soustrait
print('\nCorrection hors échantillon (biais du profil appris sur les saisons passées, soustrait) :')
for lab, m in rows:
    x = h[m].copy(); out = []
    for s in sorted(x.season.unique()):
        p = x[x.season < s]
        if len(p) < 40: continue
        b = np.average(p.err, weights=p.gp) * len(p) / (len(p) + 100)
        t = x[x.season == s]; out.append((np.average((t.v7 - t.fpg).abs(), weights=t.gp), np.average((t.v7 - b - t.fpg).abs(), weights=t.gp)))
    if out:
        o = np.array(out); print(f'  {lab:58s} erreur {o[:, 0].mean():.4f} → {o[:, 1].mean():.4f} · saisons améliorées {int((o[:, 1] < o[:, 0]).sum())}/{len(o)}')
h.to_pickle('/home/claude/lab/v7_profiles.pkl')
