import sys, numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier as GB
from ozellikler import ISIM
x=pd.read_parquet(sys.argv[1]+"/oz.parquet"); K=list(ISIM); GUN=86400000
x=x[x.gunluk_hacim>1e5]
sinir=x.t.max()-40*GUN; dog=sinir-20*GUN
def alarm(d,m,bekle=24):   # ayni coin icin 'bekle' saat icinde tekrar alarm yok
    d=d[m].sort_values(["s","t"]); tut=[];ps=None;pt=0
    for s,t in zip(d.s.values,d.t.values):
        ok = s!=ps or t-pt>=bekle*3600000
        if ok: ps,pt=s,t
        tut.append(ok)
    return d[np.array(tut,bool)] if len(d) else d
def yaz(ad,a,gun,taban):
    if not len(a): print(ad,"alarm yok"); return
    g=a.groupby(a.t//GUN).y.agg(["sum","count"]).values; R=np.random.default_rng(0)
    b=[(lambda z:z[:,0].sum()/z[:,1].sum())(g[R.integers(0,len(g),len(g))])*100 for _ in range(1000)]
    print(f"{ad:34s} {len(a)/gun:6.1f}/gun  +20%: {a.y.mean()*100:5.1f}% [{np.percentile(b,2.5):.1f}-{np.percentile(b,97.5):.1f}] ({a.y.sum()} adet, {a.y.mean()/taban:.0f}x)  +10%: {(a.mfe>=10).mean()*100:4.1f}%  -5% gordu: {(a.mae<=-5).mean()*100:4.1f}%  4s sonra medyan {a.son.median():+.2f} ort {a.son.mean():+.2f}")
bol={"SAKIN (24s<%5, 1s<%2)":(x.deg24s<5)&(x.deg1s<2)&(x.deg4s<3),
     "KIPIRDAMIS (1s %2-10, 24s<%15)":(x.deg1s.between(2,10))&(x.deg24s<15), "HEPSI":x.t>0}
for ad,m in bol.items():
    d=x[m]; tr=d[d.t<dog-4*3600000]; va=d[(d.t>=dog)&(d.t<sinir-4*3600000)]; te=d[d.t>=sinir]
    print(f"\n== {ad}: egitim {len(tr)} test {len(te)} test taban %{te.y.mean()*100:.3f}, testte tum pozitif satirlarin %{te.y.sum()/x[x.t>=sinir].y.sum()*100:.0f}i")
    yaz("rastgele",alarm(te.sample(min(len(te),4000),random_state=1),slice(None)) if 0 else te.sample(min(len(te),4000),random_state=1),40,te.y.mean())
    r=np.random.default_rng(0); sec=tr.y.values|(r.random(len(tr))<.15); t=tr[sec]
    p=np.zeros(len(va));q=np.zeros(len(te))
    for sd in range(3):
        g=GB(max_iter=150,learning_rate=.05,max_leaf_nodes=15,min_samples_leaf=200,l2_regularization=5,early_stopping=False,random_state=sd).fit(t[K],t.y)
        p+=g.predict_proba(va[K])[:,1]; q+=g.predict_proba(te[K])[:,1]
    for hedef in (3,10,25):  # esik SADECE dogrulama doneminde secilir
        es=min((np.quantile(p,z) for z in 1-np.logspace(-6,-1.5,40)),key=lambda e:abs(len(alarm(va,p>=e))/20-hedef))
        yaz(f"  model ~{hedef}/gun",alarm(te,q>=es),40,te.y.mean())
    kural=(te.gecmis_patlama>=20)&(te.oynak24>=1)&(te.islem_kat>=5)
    yaz("  basit kural",alarm(te,kural),40,te.y.mean())
