"""hareket_1dk.py ciktisindan sade kural: piyasa geneli patlamalar (ayni anda >=40 coin) haric."""
import sys,itertools,numpy as np,pandas as pd
x=pd.read_parquet(sys.argv[1]); D=1440; print("piyasa geneli anlar: tetik",(x.ayni>=40).sum(),"hareket",x.y[x.ayni>=40].sum(),"gun",sorted(set(x.i[(x.ayni>=40)&x.y]//D)))
x=x[x.ayni<40]; tr,te=x[x.i<20*D],x[x.i>=20*D]; rng=np.random.default_rng(0); GS=dict(ilk=19,son=10)
def yaz(ad,q,g):
    if len(q)<8: print(f"  {ad:52s} n={len(q)}"); return
    a=q.groupby(q.i//720).y.agg(["sum","count"]).values; b=[(lambda w:w[:,0].sum()/max(1,w[:,1].sum()))(a[rng.integers(0,len(a),len(a))])*100 for _ in range(500)]
    s=q[q.y]; ayn=((s.yon2>0)&(s.u30>=10))|((s.yon2<0)&(s.d30<=-10))
    print(f"  {ad:52s} {len(q)/g:5.1f}/gun >=%10 {q.y.mean()*100:4.1f}% [{np.percentile(b,2.5):.0f}-{np.percentile(b,97.5):.0f}] (n={q.y.sum()}) 15dk {q.y15.mean()*100:4.1f}% >=%5 {q.y5.mean()*100:3.0f}% | yuk {(q.u30>=10).mean()*100:3.0f}% asg {(q.d30<=-10).mean()*100:3.0f}% | ayni yonde {ayn.mean()*100 if len(s) else 0:3.0f}% | coin {q.s.nunique()}")
yaz("tum tetik ilk",tr,19); yaz("tum tetik son",te,10)
R=[]
for K,b5,a6 in itertools.product((10,20,30,50,100),(0,2,3,5,7),(0,3,5,8)):
    f=lambda d:d[(d.kat>=K)&(d.bant5>=b5)&(d.a60>=a6)]; q=f(tr)
    for h in(3,10,20):
        if h*.7<=len(q)/19<=h*1.4: R.append((h,q.y.mean(),K,b5,a6))
for h in(3,10,20):
    for r in sorted([r for r in R if r[0]==h],key=lambda r:-r[1])[:2]:
        _,_,K,b5,a6=r; ad=f"hacim>={K}x, 5dk bant>=%{b5}, 60dk>=%{a6}"; f=lambda d:d[(d.kat>=K)&(d.bant5>=b5)&(d.a60>=a6)]; yaz("ILK "+ad,f(tr),19); yaz("SON "+ad,f(te),10)
print("ERKEN: 60 dk'da henuz <%3 hareket")
for K in(20,50,100,200):
    for b5 in(0,2):
        e=x[(x.a60<3)&(x.kat>=K)&(x.bant5>=b5)]; yaz(f"hacim>={K}x bant5>=%{b5}",e,29)
print("\nEN COK HAREKET EDEN COINLER",x[x.y].s.value_counts().head(8).to_dict())
print("gun ici saat (TR) tetik sonrasi oran",(x.groupby((((x.i+0)//60)%24)).y.mean()*100).round(1).to_dict() if 0 else "")
