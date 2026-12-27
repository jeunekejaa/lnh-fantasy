"""Inventaire des donnees brutes LNH reconstruites -> labo-cloud/donnees_lnh/inventaire.csv (lu pour INVENTAIRE.md)."""
import json, gzip, glob, os, collections, pandas as pd
from concurrent.futures import ProcessPoolExecutor
L = '/home/claude/lab/'
def one(f):
    d = json.load(gzip.open(f)); P = d['pbp'].get('plays', [])
    pen = sum(p['typeDescKey'] == 'penalty' for p in P); scs = {p.get('situationCode') for p in P if p.get('periodDescriptor', {}).get('periodType') != 'SO'}
    return d.get('source_presences', 'API'), len(d['shifts']), len(P), pen > 2 and len(scs - {None, '0101', '1010'}) <= 1
rows = []
for base, typ in (('nhl_raw', 'saison'), ('nhl_raw_series', 'series')):
    for sd in sorted(glob.glob(f'{L}{base}/20*')):
        fs = sorted(glob.glob(sd + '/*.json.gz'))
        with ProcessPoolExecutor(2) as ex: R = list(ex.map(one, fs, chunksize=50))
        c = collections.Counter(r[0] for r in R); y = int(sd[-4:])
        rows.append(dict(saison=f'{y}-{str(y+1)[2:]}', type=typ, matchs=len(fs), presences_API=c['API'], presences_HTML=c['HTML'],
                         pct_HTML=round(100 * c['HTML'] / len(fs), 1), incompletes=c['API_incomplet'] + c['aucune'],
                         presences_par_match=round(sum(r[1] for r in R) / len(fs)), evenements_par_match=round(sum(r[2] for r in R) / len(fs)),
                         situationCode_fige=sum(r[3] for r in R),
                         boxscores=len(glob.glob(f"{L}{base.replace('raw', 'box')}/{y}/*.gz")),
                         landing=len(glob.glob(f'{L}nhl_landing/{y}/*.gz')) if typ == 'saison' else None))
D = pd.DataFrame(rows); D.to_csv('/home/claude/labo-cloud-wt/labo-cloud/donnees_lnh/inventaire.csv', index=False); print(D.to_string())
