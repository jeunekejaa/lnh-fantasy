import urllib.parse, subprocess, json, sys
B='https://api.nhle.com/stats/rest/en/'
def q(path, params):
    u=B+path+'?'+'&'.join(k+'='+urllib.parse.quote(v,safe='') for k,v in params)
    r=subprocess.run(['curl','-s','-m','60','-w','\n%{http_code}',u],capture_output=True,text=True).stdout
    body,code=r.rsplit('\n',1)
    try: j=json.loads(body)
    except: j={}
    return code, (j.get('message') or (str(len(j.get('data',[])))+' lignes, total '+str(j.get('total'))))
S=lambda *p: json.dumps([{"property":x,"direction":d} for x,d in p],separators=(',',':'))
