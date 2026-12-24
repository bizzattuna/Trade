"""Olay: 4 saat icinde +%20 gidecek VE henuz sakin (24s<%5,1s<%2) coin; coin basina 24s'te bir sayilir.
Soru: olay basladiginda coin, o anki ilk-30 listesinde miydi?"""
import sys, itertools, numpy as np, pandas as pd
x=pd.read_parquet(sys.argv[1]+"/oz.parquet"); x=x[x.gunluk_hacim>1e5]; GUN=86400000
sinir=x.t.max()-40*GUN
A=["oynak24","gecmis_patlama","islem_kat","hacim24_kat","hacim1s_kat","sikisma","deg7g"]
for k in A: x["r_"+k]=x.groupby("t")[k].rank(pct=True).astype("float32")
x["r_-sikisma"]=1-x.r_sikisma
o=x[x.y&(x.deg24s<5)&(x.deg1s<2)].sort_values(["s","t"]); o=o[(o.t-o.groupby("s").t.shift()).fillna(9e15)>GUN]
tr=o.t<sinir-4*3600000; te=o.t>=sinir; idx=o.index; son=[]
adaylar=[c for n in (1,2,3) for c in itertools.combinations(["oynak24","gecmis_patlama","islem_kat","hacim24_kat","hacim1s_kat","-sikisma","deg7g"],n)]
for c in adaylar:
    p=sum(x["r_"+k] for k in c); s=p.groupby(x.t).rank(ascending=False,method="first").loc[idx]
    son.append((c,(s[tr]<=30).mean()*100,(s[te]<=30).mean()*100,(s[te]<=50).mean()*100))
print("sakin olay egitim/test",tr.sum(),te.sum(),"ort. coin",len(x)/x.t.nunique())
son.sort(key=lambda z:-z[1])
for z in son[:6]: print(z[0],"egitim ilk30 %.0f | TEST ilk30 %.0f ilk50 %.0f"%z[1:])
c=son[0][0]; x["p"]=sum(x["r_"+k] for k in c); x["sira"]=x.groupby("t").p.rank(ascending=False,method="first")
T=x[x.t>=sinir]; L=T[T.sira<=30]
t0=T.t.drop_duplicates().sort_values().iloc[::96]; G=L[L.t.isin(t0)]
print("test: gunde bir bakilan 30'luk liste -> 4s icinde +20 yapan coin/liste ort",G.groupby("t").y.sum().mean(),"| liste coin orani %",L.y.mean()*100,"genel %",T.y.mean()*100)
e=T.loc[o[te].index]; tut=e.sira<=30
b=[tut.sample(frac=1,replace=True,random_state=i).mean()*100 for i in range(1000)]; print("yakalama %95 aralik",np.percentile(b,[2.5,97.5]))
d=T[T.s=="DIAUSDT"].tail(130); print(d[["t","c","deg24s","sira","mfe"]].iloc[::6].assign(t=lambda q:pd.to_datetime(q.t,unit="ms")).to_string())
