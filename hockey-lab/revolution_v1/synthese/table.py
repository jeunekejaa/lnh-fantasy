"""Reunit toutes les mesures retenues dans lab/revolution_v1/synthese/table.parquet, index (pid, season), 2012-2026. Aucun jugement ici."""
import sys,pathlib,importlib.util; H=pathlib.Path(__file__).resolve().parent.parent; sys.path[:0]=[str(H)]
def mod(d):
    for k in('mesure','regle','base'): sys.modules.pop(k,None)
    sys.path.insert(0,str(H/d)); s=importlib.util.spec_from_file_location('m_'+d,H/d/'mesure.py'); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); sys.path.remove(str(H/d)); return m
r=mod('rondelle'); src=(H/'rondelle/controle2.py').read_text(encoding='utf-8'); i=src.index('def tirs(y)'); j=src.index('W=pd.concat'); exec(src[i:j],r.__dict__)
pd=r.pd; W=pd.concat([r.iso_tirs(y,15000.) for y in range(2012,2027)]); print('tirs isoles',len(W),flush=True); L=[W,pd.DataFrame(r.mesures())]; print('rondelle',flush=True)
for d in('heritage','futur','vote'):
    q=mod(d).mesures(); f=pd.DataFrame({k:v for k,v in q.items()}); f.index.names=['pid','season']; L.append(f.add_prefix(d[0]+'_')); print(d,f.shape,list(f.columns),flush=True)
for f in L: f.index.names=['pid','season']
t=pd.concat([f[~f.index.duplicated()] for f in L],axis=1).sort_index(); t.to_parquet(H.parent/'lab/revolution_v1/synthese/table.parquet'); print(t.shape)