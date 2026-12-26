import sys; sys.path.insert(0, '/home/claude/scripts')
import pandas as pd, lab_eval as L
d = pd.read_pickle('/home/claude/lab/base.pkl').sort_values(['pid', 'date', 'gameId'])
d['l10_toi'] = d.groupby(['season', 'pid'])['toi'].transform(lambda x: x.shift(1).rolling(10, min_periods=10).sum())
b0 = L.mse_by_season(d, d['pfp'])
d2 = L.roles(d)
b1 = L.mse_by_season(d2, d2['pfp'])
print('gain des rôles de l\'app sur la base du labo :', ' '.join(f'{s%100:02d}:{v:+.4f}' for s, v in (b0 - b1).items()), '· moyenne', round((b0 - b1).mean(), 4))
d2.to_pickle('/home/claude/lab/base2.pkl')
