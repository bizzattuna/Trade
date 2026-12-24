"""1 dk hacmi olagan disi artmaya BASLAYINCA sonra ne oluyor? Karar: o dakikanin kapanisi; giris: sonraki dakikanin acilisi."""
import sys,numpy as np,pandas as pd
z=np.load(sys.argv[1]); o,h,l,c,v,tb=z["A"]; ss=z["ss"]; bas=int(z["bas"]); n,m=c.shape
v0=np.nan_to_num(v); cs=np.vstack([np.zeros((1,m)),np.cumsum(v0.astype(np.float64),0)])
D=1440; t=np.arange(n)
ref=np.full((n,m),np.nan,np.float32); ref[D+5:]=(cs[D:n-5]-cs[:n-D-5])/D      # normal: 24 saatlik ortalama, son 5 dk haric
say=np.vstack([np.zeros((1,m)),np.cumsum(~np.isnan(c),0)]); tam=np.zeros((n,m),bool); tam[D+5:]=(say[D+5:n]-say[:n-D-5])>.9*D
kat=v0/(ref+1); G=(ref*1440>=3e5)&tam&~np.isnan(c)          # gunluk hacim >=300 bin $
def geri(k): x=np.full((n,m),np.nan,np.float32); x[k:]=(c[k:]/c[:-k]-1)*100; return x
d1=(c/o-1)*100; d5=geri(5); d60=geri(60); gir=np.full((n,m),np.nan,np.float32); gir[:-1]=o[1:]
def ileri(k): x=np.full((n,m),np.nan,np.float32); x[:-k]=(c[k:]/gir[:-k]-1)*100; return x
F={k:ileri(k) for k in(5,15,60,240)}; pz={k:np.nanmedian(np.where(G,x,np.nan),axis=1) for k,x in F.items() if True}
def olay(M,ara=240):
    """coin basina: onceki 'ara' dk'da ayni kosul yoksa ilk an"""
    I=[];J=[]
    for j in range(m):
        s=-10**9
        for i in np.flatnonzero(M[:,j]):
            if i-s>=ara and i<n-242: I.append(i);J.append(j);s=i      # ilk an; 4 saat sessizlik degil, 4 saatte bir kayit
    return np.array(I,int),np.array(J,int)
def yol(I,J,hd,st):
    r=np.zeros(len(I))
    for q,(i,j) in enumerate(zip(I,J)):
        e=gir[i,j]; H=h[i+1:i+241,j]>=e*(1+hd/100); L=l[i+1:i+241,j]<=e*(1-st/100); a=H.argmax() if H.any() else 999; b=L.argmax() if L.any() else 999
        r[q]=hd if a<b else (-st if b<999 else F[240][i,j])
    return r
rng=np.random.default_rng(0)
def rapor(ad,I,J,detay=True):
    ok=~np.isnan(F[60][I,J])&~np.isnan(F[240][I,J])&~np.isnan(gir[I,J]); I,J=I[ok],J[ok]
    if len(I)<30: print(f"{ad:38s} n={len(I)}"); return
    mx=np.array([np.nanmax(h[i+1:i+241,j])/gir[i,j]-1 for i,j in zip(I,J)])*100; mn=np.array([np.nanmin(l[i+1:i+241,j])/gir[i,j]-1 for i,j in zip(I,J)])*100
    f=F[60][I,J]; g=pd.Series(f).groupby(I//720); b=[x.values for _,x in g]; bb=[np.concatenate([b[k] for k in rng.integers(0,len(b),len(b))]).mean() for _ in range(300)]
    y=yol(I,J,5,3)
    print(f"{ad:38s} n={len(I):5d} | 1s sonra artan {(f>0).mean()*100:3.0f}% dusen {(f<0).mean()*100:3.0f}% | ort 5dk {F[5][I,J].mean():+.2f} 15dk {F[15][I,J].mean():+.2f} 1s {f.mean():+.2f} [{np.percentile(bb,2.5):+.2f},{np.percentile(bb,97.5):+.2f}] med {np.median(f):+.2f} 4s {F[240][I,J].mean():+.2f} | 4s ici +5 {(mx>=5).mean()*100:4.1f}% +10 {(mx>=10).mean()*100:4.1f}% +20 {(mx>=20).mean()*100:3.1f}% | -5 {(mn<=-5).mean()*100:4.1f}% | +5/-3 {y.mean():+.2f}")
if __name__=="__main__":
    print(m,"coin",n//1440,"gun")
    a,b=np.nonzero(G[:n-242]); s=rng.choice(len(a),20000,replace=False); rapor("NORMAL AN (rastgele)",a[s],b[s])
    T0=(kat>=20)&G&(v0>=3000); I,J=olay(T0); w=rng.choice(len(J),min(20000,len(J)*3)); jj=J[w]; ii=rng.integers(D+10,n-242,len(jj)); k=G[ii,jj]; rapor("AYNI COINLER, rastgele an",ii[k],jj[k])
    for K in(10,20,50,100,200): rapor(f"hacim >= {K}x",*olay((kat>=K)&G&(v0>=3000)))
    I,J=olay(T0); d=d5[I,J]; al=(np.nan_to_num(tb)/(v0+1))[I,J]; art=np.nan_to_num(d60[I,J])
    print("\n-- 20x aninda fiyat ne yapmis (son 5 dk)")
    B={"dusmus (< -1%)":d<-1,"hafif dusmus (-1..-0.3)":(d>=-1)&(d<-.3),"YERINDE (-0.3..+0.3)":abs(d)<=.3,"hafif artmis (0.3..1)":(d>.3)&(d<=1),"artmis (1..3)":(d>1)&(d<=3),"cok artmis (>3)":d>3}
    for ad,q in B.items(): rapor(ad,I[q],J[q])
    print("\n-- 20x + ek kosul")
    o3=np.zeros((n,m),bool); r5=np.full((n,m),np.nan); r5[5:]=(cs[5:n]-cs[:n-5])/5; r5=np.nan_to_num(r5/(ref+1))   # onceki 5 dk hacim
    for ad,q in {"artmis 0.3-3 + alici>=%65":(d>.3)&(d<=3)&(al>=.65),"artmis 0.3-3 + alici<%50":(d>.3)&(d<=3)&(al<.5),"yerinde + alici>=%65":(abs(d)<=.3)&(al>=.65),"onceki 5 dk da hacim >=3x (birikerek)":(r5[I,J]>=3),"onceki 5 dk sessiz (<1x), ani":(r5[I,J]<1)}.items(): rapor(ad,I[q],J[q])
    # suren hacim: son 5 dk'nin tamami yuksek
    k5=np.full((n,m),0.); k5[4:]=np.lib.stride_tricks.sliding_window_view(kat,5,axis=0).min(-1)
    S5=(k5>=5)&G&(v0>=3000); I2,J2=olay(S5); d2=d5[I2,J2]; print("\n-- 5 dk boyunca SUREKLI >=5x"); rapor("hepsi",I2,J2)
    for ad,q in {"fiyat +0.3..3":(d2>.3)&(d2<=3),"fiyat >3":d2>3,"fiyat yerinde":abs(d2)<=.3,"fiyat dusmus":d2<-.3}.items(): rapor(ad,I2[q],J2[q])
    print("\n-- iki donem (ilk 2/3 | son 1/3)"); cut=n*2//3
    for ad,(x,y,q) in {"20x artmis 1-3":(I,J,(d>1)&(d<=3)),"20x >3":(I,J,d>3),"20x yerinde":(I,J,abs(d)<=.3),"20x dusmus":(I,J,d<-1),"surekli +0.3..3":(I2,J2,(d2>.3)&(d2<=3))}.items():
        rapor(ad+" ILK",x[q&(x<cut)],y[q&(x<cut)]); rapor(ad+" SON",x[q&(x>=cut)],y[q&(x>=cut)])
