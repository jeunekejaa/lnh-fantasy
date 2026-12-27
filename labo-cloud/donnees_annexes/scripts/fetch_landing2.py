import json, os, pandas as pd, subprocess, concurrent.futures as cf
# Copie adaptée : pids de sk.pkl s'il existe, sinon pids_skaters.json ; 4 fils.
ids = set(json.load(open('/home/claude/lab/drafted.json')))
P = pd.read_pickle('/home/claude/lab/sk.pkl').pid.unique() if os.path.exists('/home/claude/lab/sk.pkl') else [int(p) for p in json.load(open('/home/claude/lab/pids_skaters.json'))]
todo = [str(p) for p in P if str(p) not in ids]
exec(open('fetch_landing.py').read().split('ids = ')[0]); src = open('fetch_landing.py').read(); exec(src[src.index('def one'):src.index('with cf')])
with cf.ThreadPoolExecutor(4) as ex: res = list(ex.map(one, todo))
print('non repêchés ayant joué dans la LNH :', len(todo), {k: res.count(k) for k in set(res)})
