"""Ilk patlama mumu: yatay coinde ani, hacimli 15 dk mumu. Alarm mum KAPANISINDA; giris o kapanis fiyati.
Tum boyle mumlar sayilir (devam eden + sonen). Ayni coin icin 24s'te tek alarm."""
import sys, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
G=96; GUN=86400000
def ozellik(g):
    """Her mum icin alarm ozellikleri; sadece o mumun kapanisina kadarki veri."""
    c,h,l,o,v=g.c,g.h,g.l,g.o,g.qv; m=lambda s,w:s.rolling(w,min_periods=w); p=c.shift(1); f=pd.DataFrame({"t":g.t,"s":g.s,"c":c})
    f["mum"]=(c/p-1)*100; ref=m(v,7*G).mean().shift(1)+1; f["hk"]=v/ref; f["hacim$"]=v
    f["on1s"]=(p/c.shift(5)-1)*100; f["on1s_hk"]=m(v,4).mean().shift(1)/ref
    f["on24"]=(p/c.shift(97)-1)*100; f["bant24"]=(m(h,G).max()/m(l,G).min()-1).shift(1)*100
    f["alici"]=g.tbq/(v+1); f["govde"]=(c-l)/(h-l+1e-12); f["gunluk"]=ref*G
    f["oynak"]=m((h-l)/c*100,14*G).mean().shift(1); f["patlama"]=m((m(h,16).max()/c.shift(16)-1)*100,14*G).max().shift(1)
    f["zirve7"]=(c/m(h,7*G).max().shift(1)-1)*100
    return f
def yatay(f): return (f.on24.abs()<8)&(f.bant24<15)&(f.on1s.between(-2,3))&(f.gunluk>1e5)
def isle(g):
    g=g.sort_values("t").reset_index(drop=True); f=ozellik(g); i=np.flatnonzero((yatay(f)&(f.mum>=2)&(f.hk>=3)).values)
    i=i[i+G<len(g)]; out=[]; H,L,C=g.h.values,g.l.values,g.c.values
    for j in i:
        h=H[j+1:j+1+G]/C[j]*100-100; l=L[j+1:j+1+G]/C[j]*100-100; z=dict(m4=h[:16].max(),m24=h.max(),d4=l[:16].min(),d24=l.min(),s4=C[j+16]/C[j]*100-100,s24=C[j+G]/C[j]*100-100)
        for hd,st in ((10,5),(20,5),(20,8)):   # ayni mumda ikisi de olursa STOP sayilir
            a=np.argmax(h>=hd) if (h>=hd).any() else 999; b=np.argmax(l<=-st) if (l<=-st).any() else 999
            z[f"k{hd}_{st}"]=hd if a<b else (-st if b<999 else z["s24"])
        out.append(z)
    return pd.concat([f.iloc[i].reset_index(drop=True),pd.DataFrame(out)],axis=1) if len(i) else None
def tek(d):
    d=d.sort_values(["s","t"]); k=[];ps=None;pt=0
    for s,t in zip(d.s,d.t):
        ok=s!=ps or t-pt>=GUN; k.append(ok)
        if ok: ps,pt=s,t
    return d[k]
def satir(ad,a,gun):
    if len(a)<5: print(f"{ad:44s} n={len(a)}"); return
    print(f"{ad:44s}{len(a):5d} {len(a)/gun:5.1f}/gun | 24s +10 {(a.m24>=10).mean()*100:4.0f}% +20 {(a.m24>=20).mean()*100:4.1f}% +50 {(a.m24>=50).mean()*100:4.1f}% | -5 {(a.d24<=-5).mean()*100:3.0f}% -10 {(a.d24<=-10).mean()*100:3.0f}% | son24 ort {a.s24.mean():+.2f} med {a.s24.median():+.2f} | hedef/stop 10/5 {a.k10_5.mean():+.2f} 20/5 {a.k20_5.mean():+.2f} 20/8 {a.k20_8.mean():+.2f}")
if __name__=="__main__":
    d=pd.read_parquet(sys.argv[1]+"/mum_15m.parquet")
    with ProcessPoolExecutor() as ex: x=pd.concat([z for z in ex.map(isle,[g for _,g in d.groupby("s")],chunksize=8) if z is not None],ignore_index=True)
    x.to_parquet(sys.argv[1]+"/ilk.parquet"); son=d.t.max(); sn=son-40*GUN; g1=(sn-d.t.min())/GUN-15
    sz=(x.oynak>=.7)|(x.patlama>=20)
    K={"mum 2-3%, hacim>=5x":x.mum.between(2,3)&(x.hk>=5),"mum 3-5%, hacim>=5x":x.mum.between(3,5)&(x.hk>=5),"mum 3-5%, hacim>=10x":x.mum.between(3,5)&(x.hk>=10),"mum 3-5%, hacim>=25x":x.mum.between(3,5)&(x.hk>=25),"mum 3-5%, hacim>=50x":x.mum.between(3,5)&(x.hk>=50),
     "mum 5-10%, hacim>=10x":x.mum.between(5,10)&(x.hk>=10),"mum >=10%, hacim>=10x":(x.mum>=10)&(x.hk>=10)}
    b=x.mum.between(3,8)&(x.hk>=10)
    K|={"TEMEL: 3-8%, >=10x":b,"T + once ufak yukselis (.5-3%)":b&(x.on1s>=.5),"T + once yukselis YOK":b&(x.on1s<.5),"T + onceki 1s hacim>=2x":b&(x.on1s_hk>=2),"T + alici>=%60":b&(x.alici>=.6),"T + zirveye yakin kapanis":b&(x.govde>=.8),"T + 7g zirvesini kirdi":b&(x.zirve7>=0),"T + oynak/sicramis coin":b&sz,"T + sakin coin":b&~sz,"T + kucuk coin (<1M$)":b&(x.gunluk<1e6)}
    for do,q,gn in (("ILK DONEM",x.t<sn-GUN,g1),("SON 40 GUN",x.t>=sn,39)):
        print("==",do)
        for ad,m in K.items(): satir(ad,tek(x[m&q]),gn)
