import sys, numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from ozellikler import hesapla, ISIM
def isle(g):
    g=g.sort_values("t").reset_index(drop=True); f=hesapla(g)
    f["t"]=g.t; f["s"]=g.s; f["c"]=g.c
    n=16; ileri=g.h[::-1].rolling(n,min_periods=n).max()[::-1].shift(-1)
    dip=g.l[::-1].rolling(n,min_periods=n).min()[::-1].shift(-1)
    f["mfe"]=(ileri/g.c-1)*100; f["mae"]=(dip/g.c-1)*100; f["son"]=(g.c.shift(-n)/g.c-1)*100
    return f.dropna().astype({k:"float32" for k in f.columns if k not in("t","s","c")})
if __name__=="__main__":
    d=pd.read_parquet(sys.argv[1]+"/mum_15m.parquet")
    b=d[d.s=="BTCUSDT"].set_index("t").c
    btc=pd.DataFrame({"btc4s":(b/b.shift(16)-1)*100,"btc24s":(b/b.shift(96)-1)*100}).astype("float32")
    with ProcessPoolExecutor() as ex: x=pd.concat(ex.map(isle,[g for _,g in d.groupby("s")],chunksize=8),ignore_index=True)
    x=x.merge(btc,left_on="t",right_index=True); x["y"]=x.mfe>=20
    x.to_parquet(sys.argv[1]+"/oz.parquet")
    sinir=x.t.max()-40*86400000; tr=x[x.t<sinir-4*3600000]; te=x[x.t>=sinir]
    print("satir",len(tr),len(te),"taban oran %",tr.y.mean()*100,te.y.mean()*100)
    # olaylar: coin basina 24s ara ile ilk y ani
    o=x[x.y].sort_values(["s","t"]); o=o[(o.t-o.groupby("s").t.shift()).fillna(9e15)>86400000]
    print("ayri olay",len(o),"coin",o.s.nunique(),"egitim/test",(o.t<sinir).sum(),(o.t>=sinir).sum()); print(o.s.value_counts().head(8).to_dict())
    print("\nHER OZELLIK: en ust %1 dilimde kat artis (egitim | test), en alt %10")
    for k in ISIM:
        q=tr[k].quantile(.99); a=tr[k].quantile(.1)
        print(f"{k:15s} esik {q:12.2f}  {tr.y[tr[k]>=q].mean()/tr.y.mean():6.1f}x | {te.y[te[k]>=q].mean()/te.y.mean():6.1f}x   alt10 {tr.y[tr[k]<=a].mean()/tr.y.mean():5.1f}x | {te.y[te[k]<=a].mean()/te.y.mean():5.1f}x  medyan olay {o[k].median():.2f} normal {tr[k].median():.2f}")
