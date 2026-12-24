"""1 dk mumlari dakika x coin matrisleri olarak indirir. Kullanim: python indir_1dk.py CIKTI.npz [gun=30]"""
import sys,time,numpy as np
from concurrent.futures import ThreadPoolExecutor
from veri_indir import al,semboller
HISSE="AAPL AMD ANT AVGO AXTI BABA BMNR BNC COIN CRCL CRWV DRAM EWY GOOGL INTC KORU LITE MINIMAX MSTR MU NBIS NVDA QQQ SKDD SKHY SNDK SNXX SOXL SOXS SPCX TQQQ TSLA TSM USAR GPRO CYPH".split()
HARIC={x+"BUSDT" for x in HISSE}|{"PAXGUSDT","XAUTUSDT"}
if __name__=="__main__":
    gun=int(sys.argv[2]) if len(sys.argv)>2 else 30; M=60000; son=int(time.time()*1000)//M*M; n=gun*1440; bas=son-n*M
    ss=[s for s in semboller() if s not in HARIC]; A=np.full((6,n,len(ss)),np.nan,np.float32)   # o,h,l,c,qv,tbq
    def f(a):
        j,b=a; k=al("klines",symbol=ss[j],interval="1m",startTime=bas+b*M,endTime=bas+min(b+1000,n)*M-1,limit=1000)
        if k:
            i=np.array([(r[0]-bas)//M for r in k]); A[:,i,j]=np.array([[float(r[x]) for x in (1,2,3,4,7,10)] for r in k],np.float32).T
    t0=time.time(); hata=0
    with ThreadPoolExecutor(24) as ex:
        for g in [ex.submit(f,(j,b)) for b in range(0,n,1000) for j in range(len(ss))]:
            try: g.result()
            except Exception as e: hata+=1
    np.savez(sys.argv[1],A=A,ss=np.array(ss),bas=bas); print(len(ss),"coin",n,"dk hata",hata,"bos %",round(np.isnan(A[3]).mean()*100,1),round(time.time()-t0),"sn")
