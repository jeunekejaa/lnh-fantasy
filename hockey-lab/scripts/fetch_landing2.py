import json, os, pandas as pd, subprocess, concurrent.futures as cf
sk = pd.read_pickle('/home/claude/lab/sk.pkl'); ids = set(json.load(open('/home/claude/lab/drafted.json')))
todo = [str(p) for p in sk.pid.unique() if str(p) not in ids]
exec(open('fetch_landing.py').read().split('ids = ')[0]); src = open('fetch_landing.py').read(); exec(src[src.index('def one'):src.index('with cf')])
with cf.ThreadPoolExecutor(10) as ex: res = list(ex.map(one, todo))
print('non repêchés ayant joué dans la LNH :', len(todo), {k: res.count(k) for k in set(res)})
