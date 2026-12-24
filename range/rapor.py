import sys,numpy as np,pandas as pd
r=pd.read_parquet(sys.argv[1]); MAL=float(sys.argv[2]) if len(sys.argv)>2 else .2   # gidis-donus komisyon+kayma %
r["R"]=r.R0-MAL/r.risk; HF=7*86400000; rng=np.random.default_rng(0)
def dd(x): e=np.r_[0,np.cumsum(x)]; return (np.maximum.accumulate(e)-e).max()
def seri(w):
    m=k=0
    for v in w: k=0 if v>0 else k+1; m=max(m,k)
    return m
def ozet(ad,q):
    k=q[q.durum!=0].sort_values("cik")
    if len(k)<20: print(f"{ad:20s} n={len(k)}"); return
    g=[z.values for _,z in k.groupby(k.t//HF).R]; b=[np.concatenate([g[i] for i in rng.integers(0,len(g),len(g))]).mean() for _ in range(500)]
    w=k.durum==1; bek=(1/(1+k.rr)).mean()
    print(f"{ad:20s} n={len(k):5d} acik={int((q.durum==0).sum()):4d} | win {w.mean()*100:4.1f}% (rastgele {bek*100:4.1f}%) | RR med {k.rr.median():4.1f} | kazanc {k.R[w].mean():+5.2f}R kayip {k.R[~w].mean():+5.2f}R | brut {k.R0.mean():+.3f} net {k.R.mean():+.3f}R [{np.percentile(b,2.5):+.2f},{np.percentile(b,97.5):+.2f}] | PF {k.R[k.R>0].sum()/-k.R[k.R<0].sum():.2f} | ust uste zarar {seri(k.R.values)} | stop% med {k.risk.median():.1f} | sure med {((k.cik-k.t)/3600000).median():.0f}s")
def portfoy(ad,q,azami=5,ri=.01):
    """her islemde kasanin %1'i risk; coin basina 1, toplam en fazla 5 acik islem; ayni anda gelenlerde yuksek skor once"""
    q=q.sort_values(["t","skor"],ascending=[True,False]); acik=[]; kasa=1.; E=[(0,1.)]; n=w=0; bas=q.t.min()
    def kapat(T):
        nonlocal kasa,acik,n,w
        for a in sorted([a for a in acik if a[0]<=T]): kasa+=a[1]*a[2]; E.append((a[0],kasa)); n+=1; w+=a[2]>0
        acik=[a for a in acik if a[0]>T]
    for z in q.itertuples():
        kapat(z.t)
        if len(acik)<azami and all(a[3]!=z.s for a in acik): acik.append((z.cik,kasa*ri,z.R,z.s))
    kapat(9e18); e=np.array([v for _,v in E]); print(f"  portfoy {ad:12s} islem {n:4d} win {w/max(n,1)*100:.0f}% | 100$ -> {kasa*100:.0f}$ | maks DD %{((np.maximum.accumulate(e)-e)/np.maximum.accumulate(e)).max()*100:.0f} | {(q.cik.max()-bas)/86400000:.0f} gun")
for hd in ("h2","h1","EQ"):
    x=r[r.hedef==hd]; print("\n#####",{"h2":"HEDEF: en uzak likidite (Range High/Low)","h1":"HEDEF: ilk likidite","EQ":"HEDEF: EQ"}[hd])
    ozet("HEPSI",x)
    if hd=="h2":
        for t in ("15m","30m","1h","4h"):
            for y in("LONG","SHORT"): ozet(t+" "+y,x[(x.tf==t)&(x.yon==y)])
        for y in("LONG","SHORT"): ozet(y,x[x.yon==y])
        md=x.t.median(); ozet("15/30m ilk yari",x[x.tf.isin(["15m","30m"])&(x.t<x[x.tf=="15m"].t.median())]); ozet("15/30m ikinci",x[x.tf.isin(["15m","30m"])&(x.t>=x[x.tf=="15m"].t.median())])
        h=x[x.tf.isin(["1h","4h"])]; m=h.t.median(); ozet("1/4h ilk yari",h[h.t<m]); ozet("1/4h ikinci",h[h.t>=m])
        ozet("stop>=%2",x[x.risk>=2]); ozet("stop>=%4",x[x.risk>=4]); ozet("skor ust %20",x[x.skor>=x.skor.quantile(.8)])
    for t in ("15m","30m","1h","4h"): portfoy(t,x[x.tf==t])
    portfoy("hepsi son120g",x[x.t>=r[r.tf=="15m"].t.min()])
