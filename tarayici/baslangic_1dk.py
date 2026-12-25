"""HAREKET YENI BASLARKEN: 10 dk oncesine kadar sakin coin, son dakikalarda hacimle ilk kipirdama.
Alarm ani fiyat ne kadar gitmisse, ondan sonra ne kadar daha gidiyor? python baslangic_1dk.py dk1.npz"""
import sys,itertools,numpy as np,pandas as pd
z=np.load(sys.argv[1]); o,h,l,c,v,tb=z["A"]; ss=z["ss"]; n,m=c.shape; D=1440; rng=np.random.default_rng(0)
C=lambda x:np.vstack([np.zeros((1,m)),np.cumsum(np.nan_to_num(x).astype(np.float64),0)]); cv,cn=C(v),C(~np.isnan(c)*1.)
def top(cs,k,g=0): x=np.full((n,m),np.nan); x[k+g-1:]=cs[k:n-g+1]-cs[:n-k-g+1]; return x
ref=top(cv,D,5)/D; iki=top(cv,2); kat=iki/2/(ref+1); cf=pd.DataFrame(c).ffill(limit=30).values
def kay(x,k): y=np.full((n,m),np.nan); y[k:]=x[:-k]; return y
R=lambda x,k,f:getattr(pd.DataFrame(x).rolling(k,min_periods=1),f)().values
T=(kat>=10)&(ref*D>=3e5)&(top(cn,D,5)>.9*D)&~np.isnan(c)&(iki>=5000); say=T.sum(1)
once=kay(cf,10); b60=(kay(R(h,60,"max"),10)/kay(R(l,60,"min"),10)-1)*100        # 70..10 dk once bant
d24=(once/kay(cf,D+10)-1)*100; git=(cf/once-1)*100                               # 10 dk'da gidilen (isaretli)
S=T&(b60<=4)&(abs(d24)<=10)&(say[:,None]<40); I,J=np.nonzero(S); k=I<n-61; I,J=I[k],J[k]; q=lambda x:x[I,J]
x=pd.DataFrame(dict(i=I,j=J,kat=q(kat),dolar=q(iki),git=q(git),b60=q(b60),e=o[I+1,J]))
for K in(15,30,60):
    x[f"u{K}"]=(np.array(pd.DataFrame(h[::-1]).rolling(K,min_periods=1).max())[::-1][I+1,J]/x.e-1)*100; x[f"d{K}"]=(np.array(pd.DataFrame(l[::-1]).rolling(K,min_periods=1).min())[::-1][I+1,J]/x.e-1)*100
x=x.dropna(); g=x.git.abs()
def sog(d,ara=60):
    d=d.sort_values(["j","i"]); kp=[];pj=-1;s=0
    for i,j in zip(d.i.values,d.j.values):
        k=j!=pj or i-s>=ara; kp.append(k)
        if k: pj,s=j,i
    return d[np.array(kp,bool)]
Y=lambda d,K,p:(d[f"u{K}"]>=p)|(d[f"d{K}"]<=-p)
def yaz(ad,d,gn):
    d=sog(d)
    if len(d)<8: print(f"  {ad:46s} n={len(d)}"); return
    y=Y(d,30,10); a=y.groupby(d.i//720).agg(["sum","count"]).values; b=[(lambda w:w[:,0].sum()/w[:,1].sum()*100)(a[rng.integers(0,len(a),len(a))]) for _ in range(400)]
    yon=np.sign(d.git); dev=np.where(yon>0,d.u30>=10,d.d30<=-10); ters=np.where(yon>0,d.d30<=-10,d.u30>=10)
    print(f"  {ad:46s} {len(d)/gn:5.1f}/gun n={len(d):4d} gidilen med %{d.git.abs().median():.1f} | %10+ 15dk {Y(d,15,10).mean()*100:3.0f}% 30dk {y.mean()*100:3.0f}% [{np.percentile(b,2.5):.0f}-{np.percentile(b,97.5):.0f}] 60dk {Y(d,60,10).mean()*100:3.0f}% | %5+ 30dk {Y(d,30,5).mean()*100:3.0f}% | ayni yone {dev.mean()*100:3.0f}% ters {ters.mean()*100:3.0f}% | yukari {(d.git>0).mean()*100:.0f}%")
cut=20*D; A=x.i<cut
print("ALARM ANINDA NE KADAR GITMIS (hacim >=10x), 30 gun")
for a,b in((0,1),(1,2),(2,3),(3,4),(4,6),(6,8),(8,12),(12,99)): yaz(f"%{a}-{b}",x[(g>=a)&(g<b)],29)
print("KURAL: ilk kez en az %a gittigi an, ust sinir %8 (ilk 20 gun | son 10 gun)")
for K,a,dl in itertools.product((10,30,60,100),(2,3,4,5),(5e3,5e4)):
    f=(x.kat>=K)&(g>=a)&(g<=8)&(x.dolar>=dl); yaz(f"ILK {K}x %{a}-8 >={dl/1e3:.0f}k$",x[f&A],19); yaz(f"SON {K}x %{a}-8 >={dl/1e3:.0f}k$",x[f&~A],10)
