"""Oruntu tanima: yatay coinlerde son 24s fiyat/hacim SEKLI + ozellikler. Ilk ~80 gunde egitilir, son 40 gunde sinanir."""
import sys, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier as GB, ExtraTreesClassifier as ET
from oncesi import AD
K0=sys.argv[1]; SA=3600000; x=pd.read_parquet(K0+"/yatay.parquet")
d=pd.read_parquet(K0+"/mum_15m.parquet",columns=["t","s","c","h","l","qv"]).sort_values(["s","t"])
P=[]
for s,g in d.groupby("s"):           # saatlik 24 adim: normalize fiyat, hacim
    i=x.index[x.s==s]
    if not len(i): continue
    pos=np.searchsorted(g.t.values,x.t[i].values); w=pos[:,None]-np.arange(96)[::-1]
    c=g.c.values[w]; v=g.qv.values[w].reshape(len(i),24,4).sum(2); son=c[:,-1:]; b=(g.h.values[w].max(1)/g.l.values[w].min(1)-1)[:,None]+1e-4
    P.append(pd.DataFrame(np.hstack([(c[:,3::4]/son-1)/b,np.log((v+1)/(v.mean(1,keepdims=True)+1))]).astype("float32"),index=i))
S=pd.concat(P).loc[x.index]; S.columns=[f"p{i}" for i in range(24)]+[f"h{i}" for i in range(24)]
x=pd.concat([x,S],axis=1); sn=x.t.max()-40*24*SA
tr=x[x.t<sn-24*SA]; te=x[x.t>=sn].copy(); te["y24"]=te.m24>=20
kar=["oynak","patlama","lhacim"]; hac=["v1","v4","v12","v24","v72","sp24","sp72","nsp72","n4","al4","al24","boyut24"]
kume={"yalniz hacim":hac,"yalniz sekil":list(S.columns),"yalniz oynaklik":kar,"HEPSI":list(AD)+list(S.columns)}
R=np.random.default_rng(0); sec=(tr.m4>=10).values|(R.random(len(tr))<.25); t=tr[sec]; y=(t.m4>=10)
def rapor(ad,p):
    te["p"]=p; te["r"]=te.groupby("t").p.rank(ascending=False,method="first"); L=te[te.r<=10]
    g=L.groupby(L.t//(24*SA)).y.agg(["sum","count"]).values
    b=[(lambda z:z[:,0].sum()/z[:,1].sum()*100)(g[R.integers(0,len(g),len(g))]) for _ in range(500)]
    o=te[te.y].sort_values(["s","t"]); o=o[(o.groupby("s").t.shift(-1)-o.t).fillna(9e15)>24*SA]
    gun=L[(L.t//SA)%24==0]
    print(f"{ad:18s} 4s +20: {L.y.mean()*100:.2f}% [{np.percentile(b,2.5):.2f}-{np.percentile(b,97.5):.2f}] | 24s +20: {L.y24.mean()*100:.1f}%  +10: {(L.m24>=10).mean()*100:.1f}%  -10 gordu: {(L.dus24<=-10).mean()*100:.1f}%  24s sonuc ort {L.son24.mean():+.2f} medyan {L.son24.median():+.2f} | olaylarin {(o.r<=10).mean()*100:.0f}% (n={len(o)}) ilk10'da")
print("test yatay coin/saat %.0f"%(len(te)/te.t.nunique())); rapor("rastgele 10",R.random(len(te)))
for ad,k in kume.items():
    p=0
    for sd in range(2): p=p+GB(max_iter=120,learning_rate=.05,max_leaf_nodes=12,min_samples_leaf=150,l2_regularization=10,early_stopping=False,random_state=sd).fit(t[k],y).predict_proba(te[k])[:,1]
    rapor(ad,p)
k=kume["HEPSI"]; rapor("HEPSI (orman)",ET(300,min_samples_leaf=20,max_features=.3,n_jobs=-1,random_state=0).fit(t[k],y).predict_proba(te[k])[:,1])
rapor("oynak+hacim1s",(te.groupby("t").oynak.rank(pct=True)+te.groupby("t").v1.rank(pct=True)))
