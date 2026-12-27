"""Comble les presences absentes de l'API avec les rapports HTML officiels de la LNH. Usage : fill_shifts.py 2024 2026"""
import sys,gzip,json,os; from concurrent.futures import ThreadPoolExecutor
from paths import LAB,ROOT; sys.path.append(str(ROOT/'scripts')); import shifts_html as sh
def one(f):
    if os.path.getsize(f)>22000 and False: return 'x'
    d=json.load(gzip.open(f,'rt',encoding='utf-8'))
    if d['shifts']: return 'deja la'
    R,i=sh.html_shifts(d['pbp']['id'],d['pbp'])
    if not R or len(R)<400: return f'echec {f.name[:10]} {i}'
    d['shifts']=R; d['source_presences']='HTML'; t=f.with_suffix('.tmp')
    with gzip.open(t,'wt',compresslevel=4,encoding='utf-8') as o: json.dump(d,o)
    os.replace(t,f); return 'comble'
if __name__=='__main__':
    import collections
    for y in sys.argv[1:]:
        with ThreadPoolExecutor(8) as ex: c=collections.Counter(ex.map(one,sorted((LAB/'nhl_raw'/y).glob('*.json.gz'))))
        print(y,dict(c),flush=True)
