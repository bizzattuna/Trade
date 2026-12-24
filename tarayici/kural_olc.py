"""liste.py'deki iki listenin birebir ayni kurallarini son 40 gunde olcer."""
import sys, numpy as np, pandas as pd
x=pd.read_parquet(sys.argv[1]+"/oz.parquet"); G=86400000; x=x[(x.gunluk_hacim>1e5)&(x.t>=x.t.max()-40*G)]
p=x.groupby("t").oynak24.rank(pct=True)+x.groupby("t").gecmis_patlama.rank(pct=True)
x["ilk50"]=p.groupby(x.t).rank(ascending=False,method="first")<=50
x["hazir"]=x.ilk50&(x.deg24s<5)&(x.deg1s<2)
x["kipir"]=x.deg1s.between(2,10)&(x.deg24s<15)&(x.islem_kat>=5)
def tek(d):
    d=d.sort_values(["s","t"]); keep=[];ps=None;pt=0
    for s,t in zip(d.s,d.t):
        k=s!=ps or t-pt>=G; keep.append(k)
        if k: ps,pt=s,t
    return d[keep]
for ad in ("hazir","kipir"):
    d=x[x[ad]]; a=tek(d) if ad=="kipir" else d
    print(ad,"an basina coin %.1f"%(len(d)/x.t.nunique()),"| kayit",len(a),"(%.1f/gun)"%(len(a)/40),"+20: %.2f%% +10: %.1f%% -5: %.1f%% son medyan %.2f ort %.2f"%(a.y.mean()*100,(a.mfe>=10).mean()*100,(a.mae<=-5).mean()*100,a.son.median(),a.son.mean()))
print("genel +20 %.2f%%"%(x.y.mean()*100))
o=tek(x[x.y&(x.deg24s<5)&(x.deg1s<2)]); K=x[x.kipir].groupby("s").t.apply(np.array).to_dict()
# kipirdama uyarisi: olaydan sonraki 4 saatte, +20 hedefinin en az yarisi (>=%10) hala onundeyken geldi mi
m=x[x.kipir&(x.mfe>=10)].groupby("s").t.apply(np.array).to_dict()
v=np.array([((m.get(s,np.array([]))>=t)&(m.get(s,np.array([]))<=t+4*3600000)).any() for s,t in zip(o.s,o.t)])
print("olay",len(o),"| liste2 onceden %.0f%% | liste1 zamaninda %.0f%% | biri %.0f%%"%(o.ilk50.mean()*100,v.mean()*100,(o.ilk50.values|v).mean()*100))
d=pd.read_parquet(sys.argv[1]+"/mum_15m.parquet",filters=[("s","==","DIAUSDT")]).tail(130)
d["z"]=pd.to_datetime(d.t,unit="ms"); d["artis"]=(d.h/d.o-1)*100
print(d.nlargest(4,"artis")[["z","o","h","l","c","qv","artis"]].to_string()); 
z=d[(d.z>="2026-12-22 22:45")].head(14); print(z[["z","o","h","c","qv","n"]].to_string())
D=x[(x.s=="DIAUSDT")&x.kipir]; print("DIA kipir uyarilari",pd.to_datetime(D.t.tail(6),unit="ms").astype(str).tolist(),D.c.tail(6).tolist())
