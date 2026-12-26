import sys,pathlib; sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent)); from banc import *
M=pd.read_parquet(R0/'lab/revolution_v1/finition/mesures.parquet'); M=M[M.index.get_level_values(1)<=2019]
for c in (sys.argv[1:] if len(sys.argv)>1 and sys.argv[1]!='x' else M.columns): print(c,end=' : '); juge({c:M[c].dropna()},cas=('finition',),B_=100)
