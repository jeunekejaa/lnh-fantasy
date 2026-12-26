import pandas as pd
for f in ['revolution_v1/ev_2018','revolution_v1/pr_2018','xg_v2/jm_2018','xg_v2/xg_final']:
    d=pd.read_parquet('lab/'+f+'.parquet'); print(f,d.shape); print(d.dtypes.to_dict()); print(d.head(3).to_string())
d=pd.read_parquet('lab/revolution_v1/ev_2018.parquet'); print(d.typ.value_counts().to_dict()); print(d.sit.value_counts().head(12).to_dict())
