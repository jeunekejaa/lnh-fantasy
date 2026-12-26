"""mesures() -> dict nom -> Series (pid, season), cumul 3 saisons ramene vers la moyenne. Ne juge rien.
Prealable : python base.py <saisons> (deja fait 2012-2026 ; pas de xG maison avant 2012, donc rien en 2010-2011 ; index limite aux joueurs-saisons du banc, 2014-2026)."""
import sys,pathlib,numpy as np,pandas as pd
R=pathlib.Path(__file__).resolve().parents[2]; O=R/'lab/revolution_v1/heritage'; sys.path.insert(0,str(R/'revolution_v1'))
def brut():
    j=pd.concat([pd.read_parquet(f) for f in sorted(O.glob('j_*.parquet'))]); t=j.groupby(['season','team','pos'])
    j['tlaisse']=j.laisse-j.n*t.laisse.transform('sum')/t.n.transform('sum')   # moins la moyenne de l'equipe a sa position
    return j.groupby(['pid','season']).sum(numeric_only=True)
def mesures(k=20000):
    from banc import cumul
    q=brut(); r=lambda n,d,k=k:cumul(n,d,k); ti,ta=q.ae40+q.ae60,q.ae0+q.ae20
    return dict(
     herit_net30=r(q.tf30-q.tg30,q.e30), herit_pour30=r(q.tf30,q.e30), herit_contre30=r(q.tg30,q.e30), herit_net10=r(q.tf10-q.tg10,q.e10,k/3), herit_net20=r(q.tf20-q.tg20,q.e20,k*2/3), herit_net45=r(q.tf45-q.tg45,q.e45,k*1.5),
     herit_etat_controle=r(q.tcf30-q.tcg30,q.e30), herit_au_vol=r(q.tff30-q.tfg30,q.fe30,k/2), etat_laisse=r(q.laisse,q.n,300), etat_laisse_centre=r(q.tlaisse,q.n,300), etat_recu=r(q.recu,q.na,300), etat_laisse_moins_recu=r(q.laisse-q.recu*q.n/q.na.clip(lower=1),q.n,300),
     fatigue_net=r(((q.af40+q.af60-q.ag40-q.ag60)/ti.clip(lower=1)-(q.af0+q.af20-q.ag0-q.ag20)/ta.clip(lower=1))*ti,ti,k/2), part_60s=r(q.ae60,ti+ta), temoin_avant_arrivee=r(q.tbf-q.tbg,q.be))
