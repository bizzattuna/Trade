"""Range + deviation + alinmamis likidite kurulumunun geriye donuk testi (ileri bakma yok).
Kullanim: python backtest.py 15DK_PARQUET 1H_PARQUET CIKTI.parquet   (dosyalar: tarayici/veri_indir.py)
Giris: deviation sonrasi range icine ilk mum KAPANISI. Stop: deviation ucu. Hedef: en uzak alinmamis likidite (h2) / ilk (h1) / EQ.
Ayni mumda stop ve hedef varsa STOP sayilir; acilis stopun otesindeyse acilis fiyatindan cikilir."""
import sys, numpy as np, pandas as pd
from numba import njit
from concurrent.futures import ProcessPoolExecutor
HISSE="AAPL AMD ANT AVGO AXTI BABA BMNR BNC COIN CRCL CRWV DRAM EWY GOOGL INTC KORU LITE MINIMAX MSTR MU NBIS NVDA QQQ SKDD SKHY SNDK SNXX SOXL SOXS SPCX TQQQ TSLA TSM USAR GPRO CYPH".split()
HARIC={x+"BUSDT" for x in HISSE}|{"PAXGUSDT","XAUTUSDT"}

@njit(cache=True)
def kurulum(h,l,c,v,tr,gunmum,minhac,fvg,choch):
    """Her satir: t(giris mumu), stop, h1, h2, EQ, RL, RH, skor, b, q, fvg alt, fvg ust, choch seviyesi
    fvg: deviation ucu, soldaki (en cok 300 mum) doldurulmamis boslugun kalan kismina girmeli, altinda kapanis olmamali
    choch: giris icin deviation dibinden onceki son tepenin ustunde kapanis gerekir"""
    n=len(c); out=[]; k=2
    ph=np.zeros(n,np.bool_); pl=np.zeros(n,np.bool_)
    for i in range(k,n-k):
        ph[i]=h[i]==h[i-k:i+k+1].max(); pl[i]=l[i]==l[i-k:i+k+1].min()
    PH=np.flatnonzero(ph); ctr=np.append(0.0,np.cumsum(tr)); cv=np.append(0.0,np.cumsum(v))
    ih=np.zeros(400,np.int64); il=np.zeros(400,np.int64)
    for j in np.flatnonzero(pl):
        RL=l[j]; q0=-1
        for x in range(j+1,min(n,j+301)):
            if l[x]<RL: q0=x; break
        if q0<0: continue
        for i in PH[np.searchsorted(PH,max(0,q0-300)):np.searchsorted(PH,min(n,j+301))]:
            RH=h[i]; H=RH-RL
            if H<=0 or H/abs(RL)<.015: continue
            b=min(i,j); q=-1
            for x in range(q0,min(n,b+301)):
                if l[x]<RL-.04*H: q=x; break
            if q<0 or q-b<35 or q-b>300 or i+k>=q or j+k>=q: continue
            L=q-b
            if H<5*(ctr[q]-ctr[b])/L or (cv[q]-cv[b])/L*gunmum<minhac: continue
            ok=True; ust=0; alt=0; olu=0; sx=0.;sy=0.;sxy=0.;sxx=0.
            nh=0;nl=0;ne=0;ah=True;ab=True;ae=True;gec=0;sonT=0
            for x in range(b,q):
                y=(c[x]-RL)/H; yh=(h[x]-RL)/H; yl=(l[x]-RL)/H
                if y<-.02 or y>1.04 or yh>1.12: ok=False; break
                ust+=y>.62; alt+=y<.38; olu+=h[x]==l[x]; z=(x-b)/(L-1); sx+=z;sy+=y;sxy+=z*y;sxx+=z*z
                if yh>=.85 and ah:
                    ih[nh]=x-b; nh+=1; ah=False
                    if sonT==-1: gec+=1
                    sonT=1
                elif yl<.5: ah=True
                if yl<=.15 and ab:
                    nl+=1; ab=False
                    if sonT==1: gec+=1
                    sonT=-1
                elif yh>.5: ab=True
                if yl<=.52 and yh>=.48:
                    if ae: ne+=1; ae=False
                elif yl>.62 or yh<.38: ae=True
            if not ok or nl<2 or nh<2 or ne<2 or gec<3 or min(ust,alt)/L<.17 or olu/L>=.05: continue
            if ih[nh-1]-ih[0]<.3*L or ih[nh-1]<.45*L: continue
            if abs((sxy-sx*sy/L)/(sxx-sx*sx/L))>.5: continue
            # deviation: iceri ilk kapanisi bekle
            dl=l[q]; dq=q; dis=0; t=-1; son=q+int(.12*L)+3; lim=q+max(30,int(.3*L)) if choch else son
            sev=0.; mc=1e300
            for x in range(q,min(n,lim)):
                if l[x]<dl: dl=l[x]; dq=x
                mc=min(mc,c[x])
                if h[x]>=RL+.8*H or (RL-dl)/H>.4: break
                if c[x]>RL+.02*H:
                    if not choch: t=x; break
                    p=dq-1
                    while p>b and not ph[p]: p-=1
                    if p+k<=x and x>dq and c[x]>h[p]: t=x; sev=h[p]; break
                elif c[x]<RL:
                    dis+=1
                    if dis>int(.12*L)+2: break
            if t<0 or (RL-dl)/H>.4: continue
            fa=0.; fu=0.
            if fvg:
                en=1e300; var=False
                for x in range(q-1,max(1,q-300),-1):          # x: boslugun ucuncu mumu; en = sonraki en dusuk (deviation oncesi)
                    alt_=h[x-2] if x>=2 else 1e300; ust_=min(l[x],en)
                    if ust_-alt_>=.25*(ctr[q]-ctr[b])/L and alt_<RL and dl<=ust_ and mc>=alt_: var=True; fa=alt_; fu=ust_; break
                    en=min(en,l[x])
                if not var: continue
            mx=-1e300; nc=0; nt=0; h1=1e300; h2=-1e300      # alinmamis tepeler
            for x in range(t,b-1,-1):
                if x<q and ph[x] and (h[x]-RL)/H>=.8:
                    nt+=1
                    if mx<h[x]: nc+=1; h1=min(h1,h[x]); h2=max(h2,h[x])
                mx=max(mx,h[x])
            if nc<2: continue
            e=c[t]
            if (e-RL)/H>.5 or (h1-e)/(e-dl)<1.5: continue
            sk=min(nc,4)*1.2-(nt-nc)*.35+min(nl,4)*.7+min(nh,4)*.7+min(ne,5)*.3+min(ust,alt)/L*4+min(L/100,1)-max(0,.08-(RL-dl)/H)*10
            out.append((float(t),dl,h1,h2,(RL+RH)/2,RL,RH,sk,float(b),float(q),fa,fu,sev))
    return out

@njit(cache=True)
def sonuc(o,h,l,c,t,stop,hed):
    """(cikis mumu, cikis fiyati, durum) durum: 1 hedef, -1 stop, 0 hala acik"""
    n=len(c)
    for x in range(t+1,n):
        if l[x]<=stop: return x,min(o[x],stop),-1
        if h[x]>=hed: return x,max(o[x],hed),1
    return n-1,c[-1],0

VARY={'temel':(0,0),'fvg':(1,0),'choch':(0,1),'ikisi':(1,1)}
def isle(a):
    s,tf,d=a; d=d.dropna().reset_index(drop=True); R=[]
    if len(d)<200: return R
    gm={"15m":96,"30m":48,"1h":24,"4h":6}[tf]; dk=86400000//gm
    for yon,g in (("LONG",1),("SHORT",-1)):
        o,c=g*d.o.values,g*d.c.values; h,l=(d.h.values,d.l.values) if g==1 else (-d.l.values,-d.h.values)
        pc=np.r_[c[0],c[:-1]]; tr=np.maximum(h-l,np.maximum(abs(h-pc),abs(l-pc)))
        for ad,bay in VARY.items():
            K=pd.DataFrame(kurulum(h,l,c,d.qv.values,tr,gm,5e5,*bay),columns=["i","stop","h1","h2","EQ","RL","RH","skor","b","q","fa","fu","sev"])
            if not len(K): continue
            K=K.sort_values(["i","skor"],ascending=[True,False]).drop_duplicates("i"); bos={"h2":-1,"h1":-1,"EQ":-1}
            for z in K.itertuples():
                i=int(z.i); e=c[i]; risk=e-z.stop
                for hd in ("h2","h1","EQ"):
                    if i<=bos[hd]: continue         # ayni coin+zaman dilimi+yonde acik islem varken yeni islem yok
                    T=getattr(z,hd)
                    if T<=e: continue
                    x,p,du=sonuc(o,h,l,c,i,z.stop,T); bos[hd]=x
                    R.append(dict(kural=ad,s=s,tf=tf,yon=yon,hedef=hd,t=int(d.t[i])+dk,cik=int(d.t[x])+dk,giris=g*e,stop=g*z.stop,tp=g*T,cikis=g*p,durum=du,
                        rr=(T-e)/risk,risk=risk/abs(e)*100,R0=(p-e)/risk,skor=z.skor,RL=g*z.RL,RH=g*z.RH,fa=g*z.fa,fu=g*z.fu,sev=g*z.sev,bas=int(d.t[int(z.b)]),dev=int(d.t[int(z.q)])))
    return R
def buyut(g,dk):
    k=g.t//(dk*60000)*(dk*60000); r=g.groupby(k).agg(t0=("t","size"),o=("o","first"),h=("h","max"),l=("l","min"),c=("c","last"),qv=("qv","sum")).reset_index()
    return r[r.t0==r.t0.max()].drop(columns="t0")
if __name__=="__main__":
    J=[]
    a=pd.read_parquet(sys.argv[1]).sort_values(["s","t"]); b=pd.read_parquet(sys.argv[2]).sort_values(["s","t"])
    for s,g in a.groupby("s"):
        if s not in HARIC: J+=[(s,"15m",g),(s,"30m",buyut(g,30))]
    for s,g in b.groupby("s"):
        if s not in HARIC: J+=[(s,"1h",g),(s,"4h",buyut(g,240))]
    isle(J[0])   # derleme onbellegi
    with ProcessPoolExecutor() as ex: r=pd.DataFrame([z for x in ex.map(isle,J,chunksize=8) for z in x])
    r.to_parquet(sys.argv[3]); print("coin",len({j[0] for j in J}),"kayit",len(r)); print(r[r.hedef=="h2"].groupby(["kural","tf"]).size().unstack())
