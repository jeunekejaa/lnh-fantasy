import pandas as pd; from paths import OUT
for m in('ev','pp'):
    a=pd.read_parquet(OUT/f'impact_{m}.parquet').set_index(['bloc','pid']); b=pd.read_parquet(OUT/f'audit_impact_{m}.parquet').set_index(['bloc','pid']); c=[k for k in b if k!='sec']; i=b.index.intersection(a.index); print(m,'lignes',len(b),'communes',len(i),'ecart max',(a.loc[i,c]-b.loc[i,c]).abs().max().max())
