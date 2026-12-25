"""Botun birebir ayni kurali gecmiste: python hacim_bot_test.py dk1.npz"""
import sys,numpy as np,pandas as pd
from hacim_bot import kosul,ARA,N,M
z=np.load(sys.argv[1]); o,h,l,c,v,_=z["A"]; ss=z["ss"]; n,m=c.shape; T=kosul(h,l,c,v); R=[]
for j in range(m):
    s=-10**9
    for i in np.flatnonzero(T[:,j]):
        if i-s>=ARA:
            s=i
            if i<n-61 and o[i+1,j]==o[i+1,j]:
                e=o[i+1,j]; f=lambda k:((np.nanmax(h[i+1:i+1+k,j])/e-1)*100,(np.nanmin(l[i+1:i+1+k,j])/e-1)*100); (a,b),(a5,b5),(a6,b6)=f(30),f(15),f(60); g=np.sign(c[i,j]-c[i-10,j]); H=(h[i+1:i+31,j]/e-1)*100; L=(l[i+1:i+31,j]/e-1)*100; H,L=(H,L) if g>0 else (-L,-H); p=np.argmax(H>=5) if (H>=5).any() else 99; q=np.argmax(L<=-3) if (L<=-3).any() else 99; son_=g*(c[i+30,j]/e-1)*100; R.append((i,ss[j],a,b,a5,b5,a6,b6,g,H.max(),L.min(),5 if p<q else (-3 if q<99 else son_),abs(c[i,j]/c[i-10,j]-1)*100))
r=pd.DataFrame(R,columns="i s u d u15 d15 u60 d60 g lehte aleyhte sonuc git".split()); y=lambda q,a,b,k:((q[a]>=k)|(q[b]<=-k)).mean()*100; rng=np.random.default_rng(0)
for ad,q,g in(("30 gun",r,29),("ilk 20",r[r.i<28800],19),("son 10",r[r.i>=28800],10)):
    yy=((q.u>=10)|(q.d<=-10)).groupby(q.i//720).agg(["sum","count"]).values; b=[(lambda w:w[:,0].sum()/w[:,1].sum()*100)(yy[rng.integers(0,len(yy),len(yy))]) for _ in range(500)]
    print(f"{ad}: {len(q)} alarm, {len(q)/g:.1f}/gun, {q.s.nunique()} coin | >=%10: 15dk {y(q,'u15','d15',10):.0f}% 30dk {y(q,'u','d',10):.0f}% [{np.percentile(b,2.5):.0f}-{np.percentile(b,97.5):.0f}] 60dk {y(q,'u60','d60',10):.0f}% | >=%5 30dk {y(q,'u','d',5):.0f}% | yukari {(q.u>=10).mean()*100:.0f}% asagi {(q.d<=-10).mean()*100:.0f}%")
r=r.dropna(); print(f"basladigi yone: %5+ {(r.lehte>=5).mean()*100:.0f}% %10+ {(r.lehte>=10).mean()*100:.0f}% | ters yone %5+ {(r.aleyhte<=-5).mean()*100:.0f}% %10+ {(r.aleyhte<=-10).mean()*100:.0f}% | yonunde +5/-3 ort {r.sonuc.mean():+.2f} | alarm aninda gidilen medyan %{r.git.median():.1f}")
print("gunluk alarm sayisi min/med/max",r.groupby(r.i//1440).size().reindex(range(1,30),fill_value=0).describe()[["min","50%","max"]].tolist())
# botun gordugu kisa pencere ayni sonucu veriyor mu
al=np.argwhere(T); al=al[(al[:,0]>=N)][:: max(1,len(al)//40)]; print("kisa pencere ayni:",sum(bool(kosul(*[x[i-N+1:i+1].astype(float) for x in(h,l,c,v)])[-1,j]) for i,j in al),"/",len(al))
