"""1-2 dk'lik anormal hacimden sonra 30 dk icinde IKI YONDEN BIRINE >=%10 hareket edenlerin ortak ozellikleri.
Giris/olcum: tetik dakikasindan sonraki dakikanin acilisi. Kural ilk 20 gunde secilir, son 10 gunde sinanir."""
import sys,itertools,numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier as GB
z=np.load(sys.argv[1]); o,h,l,c,v,tb=z["A"]; ss=z["ss"]; bas=int(z["bas"]); n,m=c.shape; D=1440; rng=np.random.default_rng(0)
v0=np.nan_to_num(v); t0=np.nan_to_num(tb); C=lambda x:np.vstack([np.zeros((1,m)),np.cumsum(x.astype(np.float64),0)])
cv,ct,cn=C(v0),C(t0),C(~np.isnan(c)); cr=C(np.nan_to_num((h-l)/c*100))
def top(cs,k,g=0): x=np.full((n,m),np.nan); x[k+g-1:]=cs[k:n-g+1]-cs[:n-k-g+1]; return x     # son k dk toplami, g dk geriden
ref=top(cv,D,5)/D; G=(ref*D>=3e5)&(top(cn,D,5)>.9*D)&~np.isnan(c)
k2=top(cv,2)/2/(ref+1); top2=top(cv,2)
P=lambda x:pd.DataFrame(x); cf=P(c).ffill(limit=30).values
def deg(k): x=np.full((n,m),np.nan); x[k:]=(cf[k:]/cf[:-k]-1)*100; return x
hi=lambda k:P(h).rolling(k,min_periods=1).max().values; lo=lambda k:P(l).rolling(k,min_periods=1).min().values
gir=np.full((n,m),np.nan); gir[:-1]=o[1:]
def ilr(x,k,f): r=getattr(P(x[::-1]).rolling(k,min_periods=1),f)().values[::-1]; y=np.full((n,m),np.nan); y[:-1]=r[1:]; return y
U={k:(ilr(h,k,"max")/gir-1)*100 for k in(15,30)}; A={k:(ilr(l,k,"min")/gir-1)*100 for k in(15,30)}
h30,l30=hi(30),lo(30); b30=(h30/l30-1)*100; g3=P(b30).rolling(3*D,min_periods=D).max().shift(30).values   # son 3 gunun en buyuk 30 dk bandi
T=(k2>=10)&G&(top2>=5000); say=T.sum(1)
def olay(M,ara=60):
    I=[];J=[]
    for j in range(m):
        s=-10**9
        for i in np.flatnonzero(M[:,j]):
            if i-s>=ara and i<n-31: I.append(i);J.append(j);s=i
    return np.array(I),np.array(J)
AD={"kat":"2 dk hacim (x normal)","dolar":"2 dk hacim ($)","a2":"|2 dk fiyat hareketi| %","a5":"|5 dk fiyat hareketi| %","a60":"|60 dk hareket| %","bant5":"5 dk mum bandi %","oynak":"24s ort. 1dk mum boyu %","g3":"3 gunde en buyuk 30dk bandi %",
 "gunluk":"Gunluk normal hacim ($)","alici":"Alici payi","once10":"Onceki 10 dk hacim (x normal)","once60":"Onceki 60 dk hacim (x normal)","z24":"24s zirveye uzaklik %","d24":"24s dibe uzaklik %","ayni":"Ayni anda hacmi patlayan coin sayisi","yon2":"2 dk yon % (isaretli)"}
d2,d5,d60=deg(2),deg(5),deg(60); H24,L24=hi(D),lo(D); o10=top(cv,10,2)/10/(ref+1); o60=top(cv,60,2)/60/(ref+1); os=top(cr,D,5)/D; bt5=(hi(5)/lo(5)-1)*100; al=top(ct,2)/(top2+1)
def tablo(M):
    I,J=olay(M); q=lambda x:x[I,J]
    d=pd.DataFrame(dict(i=I,j=J,kat=q(k2),dolar=q(top2),a2=abs(q(d2)),a5=abs(q(d5)),a60=abs(q(d60)),bant5=q(bt5),oynak=q(os),g3=q(g3),gunluk=q(ref)*D,alici=q(al),once10=q(o10),once60=q(o60),z24=(c[I,J]/q(H24)-1)*100,d24=(c[I,J]/q(L24)-1)*100,ayni=say[I],yon2=q(d2),
        u15=q(U[15]),u30=q(U[30]),d15=q(A[15]),d30=q(A[30]))).dropna()
    d["y"]=(d.u30>=10)|(d.d30<=-10); d["y15"]=(d.u15>=10)|(d.d15<=-10); d["y5"]=(d.u30>=5)|(d.d30<=-5); return d
x=tablo(T); cut=20*D; tr,te=x[x.i<cut],x[x.i>=cut]; gtr,gte=(cut-D)/D,(n-cut)/D
print(f"{m} coin; tetik (>=10x) {len(x)}, 30dk'da >=%10: {x.y.sum()} (ilk 20g {tr.y.sum()}, son 10g {te.y.sum()}), coin {ss[x.j[x.y]].size and len(set(x.j[x.y]))}, 15dk'da {x.y15.sum()}, >=%5: {x.y5.sum()}")
r=rng.choice(np.flatnonzero((G&~np.isnan(U[30])&~np.isnan(gir)).ravel()),400000); print("rastgele an >=%%10: %.4f%% >=%%5 %.3f%% | tetik sonrasi %.3f%% / %.2f%%"%((((U[30].ravel()[r]>=10)|(A[30].ravel()[r]<=-10)).mean()*100),((U[30].ravel()[r]>=5)|(A[30].ravel()[r]<=-5)).mean()*100,x.y.mean()*100,x.y5.mean()*100))
def auc(a,b): r=pd.concat([a,b]).rank(); return (r.iloc[:len(a)].sum()-len(a)*(len(a)+1)/2)/len(a)/len(b)
print(f"\n{'':40s}{'hareket eden':>13s}{'etmeyen':>12s}  AUC ilk/son")
for k,a in AD.items(): print(f"{a:40s}{x[k][x.y].median():13.2f}{x[k][~x.y].median():12.2f}  {auc(tr[k][tr.y],tr[k][~tr.y]):.2f} / {auc(te[k][te.y],te[k][~te.y]):.2f}")
print("\nYON: hareket edenler icinde"); s=x[x.y]; up=s.u30>=10; dn=s.d30<=-10; print(f"yukari {up.mean()*100:.0f}% asagi {dn.mean()*100:.0f}% ikisi de {(up&dn).mean()*100:.0f}%")
for ad,q in {"2dk fiyat >+1":s.yon2>1,"2dk fiyat -1..1":abs(s.yon2)<=1,"2dk fiyat <-1":s.yon2<-1}.items(): print(f"  {ad:18s} n={q.sum():4d} yukari {up[q].mean()*100:.0f}% asagi {dn[q].mean()*100:.0f}%")
ho=[(np.argmax((h[i+1:i+31,j]>=gir[i,j]*1.1)|(l[i+1:i+31,j]<=gir[i,j]*.9))+1) for i,j in zip(s.i,s.j)]; print("tetikten %10'a kadar gecen dk: medyan",np.median(ho),"ceyrekler",np.percentile(ho,[25,75]))
def yaz(ad,q,g):
    if len(q)<5: print(f"  {ad:58s} n={len(q)}"); return
    gg=q.groupby(q.i//720).y.agg(["sum","count"]).values; b=[(lambda w:w[:,0].sum()/max(w[:,1].sum(),1))(gg[rng.integers(0,len(gg),len(gg))])*100 for _ in range(500)]
    print(f"  {ad:58s} {len(q)/g:5.1f}/gun | >=%10: 30dk {q.y.mean()*100:4.1f}% [{np.percentile(b,2.5):.1f}-{np.percentile(b,97.5):.1f}] ({q.y.sum()}) 15dk {q.y15.mean()*100:4.1f}% | >=%5 {q.y5.mean()*100:4.1f}% | yukari10 {(q.u30>=10).mean()*100:.1f}% asagi10 {(q.d30<=-10).mean()*100:.1f}% | coin {q.j.nunique()}")
print("\nTEK KOSUL (tum donem)")
for K in(10,20,50,100,200): yaz(f"hacim >={K}x",tablo((k2>=K)&G&(top2>=5000)),(n-D)/D)
print("\nIKI-UC KOSULLU KURALLAR: ilk 20 gunde en iyiler -> son 10 gun")
Q={k:[tr[k].quantile(p) for p in(.8,.9,.95,.98)] for k in("kat","dolar","a2","a5","bant5","oynak","g3","once10","once60","a60","ayni")}; R=[]
for r_ in(2,3):
    for ks in itertools.combinations(Q,r_):
        for es in itertools.product(*[Q[k][::2] if r_==3 else Q[k] for k in ks]):
            q=np.ones(len(tr),bool)
            for k,e in zip(ks,es): q&=tr[k].values>=e
            if q.sum()>=3*gtr: R.append((tr.y.values[q].mean(),q.sum(),ks,es))
R.sort(key=lambda a:-a[0]); gor=set(); kac=0
for p,_,ks,es in R:
    if ks in gor: continue
    gor.add(ks); kac+=1; f=lambda d:d[np.logical_and.reduce([d[k]>=e for k,e in zip(ks,es)])]; ad=" & ".join(f"{k}>={e:.3g}" for k,e in zip(ks,es)); yaz("ILK "+ad,f(tr),gtr); yaz("SON "+ad,f(te),gte)
    if kac==5: break
print("\nMODEL (tum ozellikler)"); K=list(AD); pt=0
for sd in range(4): pt=pt+GB(max_iter=80,learning_rate=.05,max_leaf_nodes=6,min_samples_leaf=60,l2_regularization=20,early_stopping=False,random_state=sd).fit(tr[K],tr.y5).predict_proba(te[K])[:,1]
for g in(3,10,25,50): yaz(f"SON model ~{g}/gun",te[pt>=np.sort(pt)[-int(g*gte)]],gte)
# kapsama: butun >=%10 30dk hareketlerin ne kadarinda once tetik vardi
mv=G&((U[30]>=10)|(A[30]<=-10)); I,J=olay(mv,240); T20=(k2>=20)&G&(top2>=5000)
print(f"\nKAPSAMA: 30dk'da >=%10 hareket {len(I)}; hareketin basladigi 30dk penceresinde ya da oncesindeki 10dk'da hala %10 yol varken 10x tetik: {np.mean([(T&mv)[max(0,i-10):i+31,j].any() for i,j in zip(I,J)])*100:.0f}%, 20x: {np.mean([(T20&mv)[max(0,i-10):i+31,j].any() for i,j in zip(I,J)])*100:.0f}%")
x.assign(s=ss[x.j]).to_parquet(sys.argv[2])
