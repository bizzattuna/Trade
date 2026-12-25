"""Hacim botu alarmlari icin stop/cikis karsilastirmasi. Giris: alarm sonrasi dakikanin acilisi (+gecikme), hareketin basladigi yonde.
Ayni dakikada stop ve hedef varsa STOP sayilir; acilis stopun otesindeyse acilistan cikilir. python stop_testi.py dk1.npz [maliyet%=0.2]"""
import sys,numpy as np,pandas as pd
from hacim_bot import kosul,ARA
z=np.load(sys.argv[1]); o,h,l,c,v,_=z["A"].astype(np.float64); n,m=c.shape; MAL=float(sys.argv[2]) if len(sys.argv)>2 else .2; T=kosul(h,l,c,v,True); A=[]
for j in range(m):
    s=-10**9
    for i in np.flatnonzero(T[:,j]):
        if i-s>=ARA:
            s=i
            if i<n-250: A.append((i,j,1 if c[i,j]>c[i-10,j] else -1))
def islem(i,j,g,stop,hedef,sure,gec=0):
    b=i+1+gec; e=o[b,j]
    if e!=e: return None
    O,H,L,K=o[b:b+sure,j],h[b:b+sure,j],l[b:b+sure,j],c[b:b+sure,j]
    if g<0: O,H,L,K,e=-O,-L,-H,-K,-e
    a=abs(e); iz=None
    if stop[0]=="sabit": S=e-a*stop[1]/100
    elif stop[0]=="iz": iz=stop[1]; S=e-a*iz/100
    else:
        w=slice(i-1,i+1) if stop[0]=="mum" else slice(i-10,i+1); S=np.nanmin(l[w,j]) if g>0 else -np.nanmax(h[w,j])
        if S>=e: return None
    r0=(e-S)/a*100; tp=e+a*hedef/100 if hedef else np.inf; tepe=e; son=e
    for x in range(len(K)):
        if K[x]!=K[x]: continue
        if L[x]<=S: return (min(O[x],S)-e)/a*100,1,r0
        if H[x]>=tp: return hedef,2,r0
        tepe=max(tepe,H[x]); son=K[x]
        if iz: S=max(S,tepe-a*iz/100)
    return (son-e)/a*100,0,r0
rng=np.random.default_rng(0); cut=20*1440
def olc(st,hd,su,gec=0,f=lambda a:True):
    q=[(a[0],islem(*a,st,hd,su,gec)) for a in A if f(a)]; q=[(i,*r) for i,r in q if r]; d=pd.DataFrame(q,columns="i r c r0".split()); d["r"]-=MAL; return d
def sat(ad,d):
    g=[x.values for _,x in d.groupby(d.i//1440).r]; b=[np.concatenate([g[k] for k in rng.integers(0,len(g),len(g))]).mean() for _ in range(500)]
    d=d.sort_values("i"); e=np.r_[0,d.r.cumsum()]; print(f"{ad:42s} n={len(d):3d} stop {(d.c==1).mean()*100:3.0f}% kazanan {(d.r>0).mean()*100:3.0f}% | ort kazanc {d.r[d.r>0].mean():+5.2f} kayip {d.r[d.r<=0].mean():+5.2f} | islem basi {d.r.mean():+.2f}% [{np.percentile(b,2.5):+.2f},{np.percentile(b,97.5):+.2f}] ilk20g {d.r[d.i<cut].mean():+.2f} son10g {d.r[d.i>=cut].mean():+.2f} | en iyi 3 haric {d.r.sort_values()[:-3].mean():+.2f} | stop uzak med %{d.r0.median():.1f} | maksDD %{(np.maximum.accumulate(e)-e).max():.0f} puan")
ST={"sabit %2":("sabit",2),"sabit %3":("sabit",3),"sabit %5":("sabit",5),"mum alti (son 2 dk)":("mum",),"hareket baslangici alti":("bas",),"takip eden %2":("iz",2),"takip eden %3":("iz",3),"takip eden %5":("iz",5)}
print(len(A),"alarm; yukari",sum(a[2]>0 for a in A)); 
for hd,su in((10,60),(5,60),(None,60),(None,240)):
    print(f"\n== hedef {'%'+str(hd) if hd else 'yok'}, en fazla {su} dk")
    for ad,st in ST.items(): sat(ad,olc(st,hd,su))
print("\n== yalniz YUKARI (spot), hedef %10, 60 dk"); [sat(ad,olc(st,10,60,0,lambda a:a[2]>0)) for ad,st in ST.items()]
print("\n== gecikme etkisi, hedef %10 60 dk"); [sat(f"{ad} +{g} dk",olc(st,10,60,g)) for ad,st in ST.items() if ad in("sabit %3","sabit %5","hareket baslangici alti") for g in(0,1,3)]
mae=[]
for i,j,g in A:
    e=o[i+1,j]; H=(h[i+1:i+61,j]/e-1)*100; L=(l[i+1:i+61,j]/e-1)*100; H,L=(H,L) if g>0 else (-L,-H)
    if (H>=10).any(): mae.append(-np.nanmin(L[:np.argmax(H>=10)+1]))
print(f"\n%10'a giden {len(mae)} alarmda, oraya varmadan once en fazla geri cekilme: medyan %{np.median(mae):.1f}, %75i %{np.percentile(mae,75):.1f} alti, %90i %{np.percentile(mae,90):.1f} alti")
