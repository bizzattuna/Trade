"""Yukselis BASLAMADAN once ne oluyor? Sadece fiyati yatay coinler; saatlik ornekleme.
Olay: yatay coin, sonraki 4 saatte en az +%20. Olay basina yukselisten onceki son yatay an alinir."""
import sys, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
G=96; SA=3600000
AD={"v1":"Son 1s hacim (x normal)","v4":"Son 4s hacim (x normal)","v12":"Son 12s hacim (x normal)","v24":"Son 24s hacim (x normal)","v72":"Son 3g hacim (x normal)",
"sp24":"24s icinde en buyuk hacim mumu (x normal)","sp72":"3g icinde en buyuk hacim mumu (x normal)","nsp72":"3g'de 10x hacimli mum sayisi","n4":"Son 4s islem sayisi (x normal)",
"al4":"Alici payi 4s","al24":"Alici payi 24s","boyut24":"Ort. islem buyuklugu 24s (x normal)","sik24":"24s bant / normal gunluk bant","sik72":"3g bant / normal 3g bant",
"igne72":"3g'de en uzun ust igne %","dip7":"7g dibinden uzaklik %","zir7":"7g zirvesine uzaklik %","d72":"3g degisim %","d14":"14g degisim %","taban":"24s dip yukseliyor mu %",
"oynak":"Normal oynaklik (14g mum boyu %)","patlama":"14g en buyuk 4s sicrama %","lhacim":"Gunluk hacim (log10 $)","saat":"Saat (UTC)"}
def isle(g, canli=False):   # canli=True: sadece son mum, gelecek bilgisi olmadan
    g=g.sort_values("t").reset_index(drop=True); c,h,l,v,n=g.c,g.h,g.l,g.qv,g.n
    m=lambda s,w:s.rolling(w,min_periods=w); f=pd.DataFrame({"t":g.t,"s":g.s,"c":c})
    ref=m(v,11*G).mean().shift(3*G)+1; med=m(v,7*G).median().shift(3*G)+ref*.1; rn=m(n,11*G).mean().shift(3*G)+1   # normal: 3-14 gun oncesi
    for a,w in (("v1",4),("v4",16),("v12",48),("v24",G),("v72",3*G)): f[a]=m(v,w).mean()/ref
    f["sp24"]=m(v,G).max()/ref; f["sp72"]=m(v,3*G).max()/ref; f["nsp72"]=m((v>10*ref)*1.,3*G).sum(); f["n4"]=m(n,16).mean()/rn
    f["al4"]=m(g.tbq,16).sum()/(m(v,16).sum()+1); f["al24"]=m(g.tbq,G).sum()/(m(v,G).sum()+1)
    f["boyut24"]=(m(v,G).sum()/(m(n,G).sum()+1))/(ref/rn)
    bant=lambda w:(m(h,w).max()/m(l,w).min()-1)*100
    b1,b3=bant(G),bant(3*G); f["sik24"]=b1/(m(b1,11*G).mean().shift(G)+.1); f["sik72"]=b3/(m(b3,8*G).mean().shift(3*G)+.1)
    f["igne72"]=m((h/np.maximum(c,g.o)-1)*100,3*G).max(); f["dip7"]=(c/m(l,7*G).min()-1)*100; f["zir7"]=(c/m(h,7*G).max()-1)*100
    f["d72"]=(c/c.shift(3*G)-1)*100; f["d14"]=(c/c.shift(14*G)-1)*100; f["taban"]=(m(l,48).min()/m(l,48).min().shift(48)-1)*100
    f["oynak"]=m((h-l)/c*100,14*G).mean(); f["patlama"]=m((m(h,16).max()/c.shift(16)-1)*100,14*G).max(); f["lhacim"]=np.log10(m(v,14*G).mean()*G+1); f["saat"]=(g.t//SA)%24
    il=lambda w:(h[::-1].rolling(w,min_periods=w).max()[::-1].shift(-1)/c-1)*100
    f["m4"]=il(16); f["m24"]=il(G); f["dus24"]=(l[::-1].rolling(G,min_periods=G).min()[::-1].shift(-1)/c-1)*100; f["son24"]=(c.shift(-G)/c-1)*100
    y=((c/c.shift(G)-1).abs()<.05)&((c/c.shift(16)-1).abs()<.025)&((c/c.shift(4)-1).abs()<.015)&(b1<12)
    if canli: return f.iloc[-1] if y.iloc[-1] and f.lhacim.iloc[-1]>5 else None
    return f[y&((g.t+15*60000)%SA==0)&(f.lhacim>5)].dropna()
if __name__=="__main__":
    d=pd.read_parquet(sys.argv[1]+"/mum_15m.parquet")
    with ProcessPoolExecutor() as ex: x=pd.concat(ex.map(isle,[g for _,g in d.groupby("s")],chunksize=8),ignore_index=True)
    x["y"]=x.m4>=20; x.to_parquet(sys.argv[1]+"/yatay.parquet")
    o=x[x.y].sort_values(["s","t"]); o=o[(o.groupby("s").t.shift(-1)-o.t).fillna(9e15)>24*SA]   # son yatay an
    sn=x.t.max()-40*24*SA; k=x[~x.y]; R=np.random.default_rng(0)
    # ayni coinin kendi normal anlari
    ks=k[k.s.isin(o.s)]; w=ks.s.map(o.s.value_counts()/ks.s.value_counts()); es=ks.sample(20000,weights=w,random_state=0)
    print(f"yatay an {len(x)}, olay {len(o)} ({(o.t<sn).sum()} ilk donem, {(o.t>=sn).sum()} son 40g), coin {o.s.nunique()}; taban 4s %{x.y.mean()*100:.3f}")
    print(f"{'':44s}{'olay':>8s}{'tum yatay':>10s}{'ayni coin':>10s} | AUC tum: ilk / son | AUC ayni coin")
    def auc(a,b): z=pd.concat([a,b]).rank(); return (z.iloc[:len(a)].sum()-len(a)*(len(a)+1)/2)/len(a)/len(b)
    for q,ad in AD.items():
        print(f"{ad:44s}{o[q].median():8.2f}{k[q].median():10.2f}{es[q].median():10.2f} | {auc(o[q][o.t<sn],k[q][k.t<sn]):.2f} / {auc(o[q][o.t>=sn],k[q][k.t>=sn]):.2f} | {auc(o[q],es[q]):.2f}")
    print("\nKAC OLAYDA VARDI?  olay% | tum yatay% | ayni coin%")
    for ad,fn in {"Son 1s hacim >=3x":lambda z:z.v1>=3,"Son 4s hacim >=3x":lambda z:z.v4>=3,"Son 24s hacim >=3x":lambda z:z.v24>=3,"Son 3g hacim >=2x":lambda z:z.v72>=2,"3g'de 20x hacim mumu":lambda z:z.sp72>=20,
      "Hacim OLU (24s <0.5x)":lambda z:z.v24<.5,"Sikisma (24s bant <0.5)":lambda z:z.sik24<.5,"Alici payi 24s >=%55":lambda z:z.al24>=.55,"3g'de %5+ ust igne":lambda z:z.igne72>=5}.items():
        print(f"{ad:28s}{fn(o).mean()*100:6.1f} |{fn(k).mean()*100:6.1f} |{fn(es).mean()*100:6.1f}")
