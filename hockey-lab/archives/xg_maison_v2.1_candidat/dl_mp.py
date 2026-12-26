"""Tirs publies par MoneyPuck (comparaison seulement, credit : moneypuck.com)."""
import requests, os
from concurrent.futures import ThreadPoolExecutor
from paths import LAB
D=LAB/'mp_shots'; D.mkdir(exist_ok=True)
def one(y):
    f=D/f'shots_{y}.zip'
    if f.exists(): return y,'deja la'
    r=requests.get(f'https://peter-tanner.com/moneypuck/downloads/shots_{y}.zip',timeout=300)
    if r.status_code!=200: return y,r.status_code
    f.write_bytes(r.content); return y,len(r.content)
with ThreadPoolExecutor(4) as ex: print(*ex.map(one,range(2007,2027)),sep='\n')
