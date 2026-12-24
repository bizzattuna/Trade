"""Yatay coin listesi icin basit kurallar + hacmin girdigi ilk mum olcumu."""
import sys, numpy as np, pandas as pd
K0=sys.argv[1]; SA=3600000; x=pd.read_parquet(K0+"/yatay.parquet"); x["y24"]=x.m24>=20
r=lambda k:x.groupby("t")[k].rank(pct=True); x["puan"]=r("oynak")+r("patlama"); x["sira"]=x.groupby("t").puan.rank(ascending=False,method="first")
sn=x.t.max()-40*24*SA
K={"tum yatay":x.t>0,"ilk 10":x.sira<=10,"ilk 20":x.sira<=20,"ilk 20 + 1s hacim>=2x":(x.sira<=20)&(x.v1>=2),"ilk 50 + 1s hacim>=3x":(x.sira<=50)&(x.v1>=3),"1s hacim>=3x (tum)":x.v1>=3}
for ad,m in K.items():
    for do,q in (("ilk",x.t<sn-24*SA),("SON40",x.t>=sn)):
        L=x[m&q]; gs=(L.s+(L.t//(24*SA)).astype(str)).nunique()
        print(f"{ad:24s}{do:6s} kayit {len(L):6d} coin-gun {gs:6d} | 4s+20 {L.y.mean()*100:.2f}% 24s+20 {L.y24.mean()*100:.1f}% +10 {(L.m24>=10).mean()*100:.1f}% -10 {(L.dus24<=-10).mean()*100:.1f}% ort {L.son24.mean():+.2f}")
# ilk mum: olaylarda +%20'ye giden yolda yataydan cikan ilk mum
d=pd.read_parquet(K0+"/mum_15m.parquet").sort_values(["s","t"])
o=x[x.y].sort_values(["s","t"]); o=o[(o.groupby("s").t.shift(-1)-o.t).fillna(9e15)>24*SA]; D={s:g.reset_index(drop=True) for s,g in d[d.s.isin(o.s)].groupby("s")}
Z=[]
for s,t,c in zip(o.s,o.t,o.c):
    g=D[s]; i=g.index[g.t==t][0]; w=g.iloc[i+1:i+17]; e=w[w.h>=c*1.03]
    if not len(e): continue
    e=e.iloc[0]; ref=g.qv.iloc[max(0,i-672):i].mean()+1; onc=g[(g.t<e.t)].tail(4).qv.mean()/ref
    Z.append((e.qv/ref,onc,(e.c/c-1)*100,(e.h/c-1)*100,(w.h.max()/e.c-1)*100))
Z=pd.DataFrame(Z,columns=["patlama_mumu_hacim","onceki_1s_hacim","kapanista_artis","mum_zirve","kapanistan_sonra_kalan"]); print(len(Z)); print(Z.describe(percentiles=[.25,.5,.75]).iloc[3:].drop("max").round(2).to_string())
print("ilk mumda zaten +20:%.0f%%  mumda hacim>=5x:%.0f%%  onceki saatte >=3x:%.0f%%"%((Z.mum_zirve>=20).mean()*100,(Z.patlama_mumu_hacim>=5).mean()*100,(Z.onceki_1s_hacim>=3).mean()*100))
