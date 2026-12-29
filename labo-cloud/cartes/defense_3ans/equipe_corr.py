"""Variante f : retirer une part de l'equipe de la note. note_f = note - beta * defense(attaque) 5c5 de l'equipe (centree-reduite), beta choisi pour chaque saison s
sur les saisons 2017..s-1 seulement, en maximisant la precision chez ceux qui changent d'equipe. Plus une ligne de reference : la verite (saison suivante) elle-meme."""
import sys; sys.argv=['x']; exec(open(__import__('pathlib').Path(__file__).with_name('evalue.py')).read().split("if __name__=='__main__':")[0])
o=pd.read_parquet(O/'preds_mix.parquet')
for c in('xa60','xf60'): o['eq_'+c]=e[c].reindex(pd.MultiIndex.from_arrays([o.team,o.season])).values
for k in('defense','attaque'):
    eqc='eq_xa60' if k=='defense' else 'eq_xf60'; sq=std(o[eqc],o.season>0,o.ctoi).reindex(o.index); base=std(o[f'rev_{k}'],o[f'rev_{k}'].notna(),pd.Series(1.,o.index)).reindex(o.index); w=o[f'w_{k}']
    out=pd.Series(np.nan,o.index); ch={}
    for s in range(2020,2027):
        ok=o[f'ok_{k}'].astype(bool)&o.season.between(2017,s-1)&(o.team!=o.n_team)&o.n_team.notna(); y=std(o[f'y_{k}'],ok,w)
        bt=max(np.round(np.arange(-.2,.61,.05),2),key=lambda b:corr(std(base-b*sq,ok,w).values,y.values,w[ok].values)); ch[s]=float(bt); m=o.season==s; out[m]=(base-bt*sq)[m]
    o[f'f_{k}']=out; print(k,'beta choisi',ch)
    V={'rev':o[f'rev_{k}'],'f_moins_equipe':out,'f_beta_.3':base-.3*sq,'iso_1an_seul':o[f'r{"sd" if k=="defense" else "so"}0'].fillna(0),'verite_y':o[f'y_{k}'].fillna(0)}
    t,n,nm=juge(k,V); print(t.round(3).drop(columns=[]).to_string(),flush=True); t.round(4).to_csv(O/f'resultats_f_{k}.csv')
o.to_parquet(O/'preds_mix.parquet')
