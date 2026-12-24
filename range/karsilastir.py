import sys,numpy as np,pandas as pd
r=pd.read_parquet(sys.argv[1]); MAL=float(sys.argv[2]) if len(sys.argv)>2 else .2; r["R"]=r.R0-MAL/r.risk; rng=np.random.default_rng(0); HF=7*86400000
def oz(ad,q):
    k=q[q.durum!=0]
    if len(k)<15: print(f"{ad:24s} n={len(k)}"); return
    g=[z.values for _,z in k.groupby(k.t//HF)[["R","R0"]]]; b=np.array([np.concatenate([g[i] for i in rng.integers(0,len(g),len(g))]).mean(0) for _ in range(500)]); w=k.durum==1
    print(f"{ad:24s} n={len(k):5d} win {w.mean()*100:4.1f}% (rastgele {(1/(1+k.rr)).mean()*100:4.1f}%) kazanc {k.R[w].mean():+.2f} kayip {k.R[~w].mean():+.2f} RRmed {k.rr.median():.1f} stop% {k.risk.median():.1f} | brut {k.R0.mean():+.3f} [{np.percentile(b[:,1],2.5):+.2f},{np.percentile(b[:,1],97.5):+.2f}] net {k.R.mean():+.3f} [{np.percentile(b[:,0],2.5):+.2f},{np.percentile(b[:,0],97.5):+.2f}]")
def port(q,azami=5,ri=.01):
    acik=[];kasa=1.;E=[1.];n=0
    def kap(T):
        nonlocal kasa,acik,n
        for a in sorted(a for a in acik if a[0]<=T): kasa+=a[1]*a[2]; E.append(kasa); n+=1
        acik=[a for a in acik if a[0]>T]
    for z in q.sort_values(["t","skor"],ascending=[True,False]).itertuples():
        kap(z.t)
        if len(acik)<azami and all(a[3]!=z.s for a in acik): acik.append((z.cik,kasa*ri,z.R,z.s))
    kap(9e18); e=np.array(E); m=np.maximum.accumulate(e); return f"islem {n:4d} 100$->{kasa*100:.0f}$ maksDD %{((m-e)/m).max()*100:.0f}"
for hd in("h2","EQ"):
    print("\n## hedef",hd); x=r[r.hedef==hd]
    for ku in("temel","fvg","choch","ikisi"): oz(ku,x[x.kural==ku])
x=r[(r.hedef=="h2")&(r.kural=="ikisi")]; print("\n## IKISI, hedef h2")
for t in("15m","30m","1h","4h"):
    q=x[x.tf==t]; oz(t,q); print("     portfoy",port(q))
    m=q.t.median(); oz("   ilk yari",q[q.t<m]); oz("   ikinci yari",q[q.t>=m])
for y in("LONG","SHORT"): oz(y,x[x.yon==y])
