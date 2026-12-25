"""ERKEN hacim: fiyat henuz oynamamisken 1-2 dk hacmi patlayanlar. Sonraki 30/60 dk'da iki yonden birine %10+ / %5+.
Kural ilk 20 gunde secilir, son 10 gunde sinanir. python erken_1dk.py dk1.npz"""
import sys,itertools,numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier as GB
z=np.load(sys.argv[1]); o,h,l,c,v,tb=z["A"]; ss=z["ss"]; n,m=c.shape; D=1440; rng=np.random.default_rng(0)
C=lambda x:np.vstack([np.zeros((1,m)),np.cumsum(np.nan_to_num(x).astype(np.float64),0)])
cv,ct,cn,cr=C(v),C(tb),C(~np.isnan(c)*1.),C((h-l)/c*100)
def top(cs,k,g=0): x=np.full((n,m),np.nan); x[k+g-1:]=cs[k:n-g+1]-cs[:n-k-g+1]; return x
ref=top(cv,D,5)/D; iki=top(cv,2); kat=iki/2/(ref+1); cf=pd.DataFrame(c).ffill(limit=30).values
def deg(k): x=np.full((n,m),np.nan); x[k:]=(cf[k:]/cf[:-k]-1)*100; return x
R=lambda x,k,f:getattr(pd.DataFrame(x).rolling(k,min_periods=1),f)().values
bant=lambda k:(R(h,k,"max")/R(l,k,"min")-1)*100
d2,d60,d240,d24=deg(2),deg(60),deg(240),deg(D); b5,b60=bant(5),bant(60)
T=(kat>=10)&(ref*D>=3e5)&(top(cn,D,5)>.9*D)&~np.isnan(c)&(iki>=5000); say=T.sum(1)
E=T&(abs(d60)<=3)&(b60<=5)&(abs(d240)<=5)&(abs(d24)<=10)&(say[:,None]<40)
b30=bant(30); g3=pd.DataFrame(b30).rolling(3*D,min_periods=D).max().shift(60).values; os=top(cr,D,5)/D
I,J=np.nonzero(E); k=(I<n-61); I,J=I[k],J[k]; q=lambda x:x[I,J]
sik=q(b60)/(q(os)*np.sqrt(60)+1e-9)
x=pd.DataFrame(dict(i=I,j=J,kat=q(kat),dolar=q(iki),a2=abs(q(d2)),yon2=q(d2),b5=q(b5),b60=q(b60),oynak=q(os),g3=q(g3),gunluk=q(ref)*D,alici=q(top(ct,2))/q(iki),o10=q(top(cv,10,2))/10/(q(ref)+1),o60=q(top(cv,60,2))/60/(q(ref)+1),g60=q(d60),d240=q(d240),d24=q(d24),ayni=say[I],sik=sik,e=o[np.minimum(I+1,n-1),J]))
for K in(30,60):
    H=pd.DataFrame(h[::-1]).rolling(K,min_periods=1).max().values[::-1]; L=pd.DataFrame(l[::-1]).rolling(K,min_periods=1).min().values[::-1]; x[f"u{K}"]=(H[I+1,J]/x.e-1)*100; x[f"d{K}"]=(L[I+1,J]/x.e-1)*100
x=x.dropna().reset_index(drop=True)
for K in(30,60):
    for p in(5,10): x[f"y{K}_{p}"]=(x[f"u{K}"]>=p)|(x[f"d{K}"]<=-p)
def sog(d,ara=60):
    d=d.sort_values(["j","i"]); kp=[];pj=-1;s=0
    for i,j in zip(d.i.values,d.j.values):
        k=j!=pj or i-s>=ara; kp.append(k)
        if k: pj,s=j,i
    return d[np.array(kp,bool)]
cut=20*D; tr,te=x[x.i<cut],x[x.i>=cut]
def yaz(ad,d,g):
    d=sog(d)
    if len(d)<8: print(f"  {ad:60s} n={len(d)}"); return
    a=d.groupby(d.i//720).y30_10.agg(["sum","count"]).values; b=[(lambda w:w[:,0].sum()/w[:,1].sum()*100)(a[rng.integers(0,len(a),len(a))]) for _ in range(400)]
    print(f"  {ad:60s} {len(d)/g:5.1f}/gun | 30dk %10+ {d.y30_10.mean()*100:4.1f}% [{np.percentile(b,2.5):.0f}-{np.percentile(b,97.5):.0f}] ({d.y30_10.sum()}) %5+ {d.y30_5.mean()*100:3.0f}% | 60dk %10+ {d.y60_10.mean()*100:4.1f}% %5+ {d.y60_5.mean()*100:3.0f}% | 60dk yuk10 {(d.u60>=10).mean()*100:.1f} | coin {d.j.nunique()}")
print("erken aday dakika",len(x)); yaz("TABAN 10x ilk",tr,19); yaz("TABAN 10x son",te,10)
s=sog(x); f=["kat","dolar","a2","b5","b60","oynak","g3","gunluk","alici","o10","o60","ayni","sik"]
def auc(a,b): r=pd.concat([a,b]).rank(); return (r.iloc[:len(a)].sum()-len(a)*(len(a)+1)/2)/len(a)/len(b)
print("\nozellik AUC (60dk %5+)  ilk/son"); [print(f"  {k:8s} {auc(s[k][s.y60_5&(s.i<cut)],s[k][~s.y60_5&(s.i<cut)]):.2f} / {auc(s[k][s.y60_5&(s.i>=cut)],s[k][~s.y60_5&(s.i>=cut)]):.2f}  medyan {s[k][s.y60_5].median():.2f} vs {s[k][~s.y60_5].median():.2f}") for k in f]
print("\nBASIT KURALLAR"); O=[]
for K,g,b,dl in itertools.product((10,20,50,100,200),(0,8,12,20),(0,1,2,3),(5e3,2e4,5e4,1e5)):
    fn=lambda d:d[(d.kat>=K)&(d.g3>=g)&(d.b5>=b)&(d.dolar>=dl)]; a=sog(fn(tr)); 
    if len(a)>=2*19: O.append((len(a)/19,a.y60_5.mean(),a.y30_10.mean(),K,g,b,dl))
for lo,hi in((2,4),(4,8),(8,16),(16,35)):
    for r in sorted([r for r in O if lo<=r[0]<hi],key=lambda r:-r[1])[:2]:
        _,_,_,K,g,b,dl=r; fn=lambda d:d[(d.kat>=K)&(d.g3>=g)&(d.b5>=b)&(d.dolar>=dl)]; ad=f"hacim>={K}x 3g30dkbant>=%{g} 5dkbant>=%{b} >={dl/1000:.0f}k$"; yaz("ILK "+ad,fn(tr),19); yaz("SON "+ad,fn(te),10)
print("\nMODEL"); p=0
for sd in range(4): p=p+GB(max_iter=120,learning_rate=.04,max_leaf_nodes=7,min_samples_leaf=80,l2_regularization=20,early_stopping=False,random_state=sd).fit(tr[f],tr.y60_5).predict_proba(te[f])[:,1]
for t in(3,6,12,25):
    e=min(np.quantile(p,np.linspace(.5,.9995,200)),key=lambda e:abs(len(sog(te[p>=e]))/10-t)); yaz(f"SON model ~{t}/gun",te[p>=e],10)
