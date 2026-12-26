import sys; sys.path.insert(0, '/home/claude/scripts')
import numpy as np, pandas as pd, lab_eval as L
d = pd.read_pickle('/home/claude/lab/base2.pkl')
before = (d['c_toi'] - d['l3_toi']) / (d['n'] - 3)
rt = ((d['l3_toi'] / 3) / before).where(d['n'] >= 8).clip(0.5, 1.5).fillna(1)
g, full, tab = L.loso(d, lambda dd, b: dd['pfp'] * rt ** b, [0, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0], 'temps de jeu 3 derniers matchs ÷ avant, en continu (grille large)')
flag = (d['n'] >= 8) & (d['l3_toi'] / 3 <= 0.8 * before)
L.loso(d, lambda dd, th: dd['pfp'] * rt ** th[0] + th[1] * flag, [(a, b) for a in (0.4, 0.5, 0.6) for b in (0, -0.05, -0.1)], 'continu + biais « joue blessé »')
pd.DataFrame({'rt': rt, 'season': d['season'], 'gameId': d['gameId'], 'pid': d['pid']}).to_pickle('/home/claude/lab/idea8.pkl')
