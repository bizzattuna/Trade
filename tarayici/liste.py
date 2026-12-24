"""Binance spot USDT coinlerinden izleme listesi cikarir.
Kullanim: python liste.py            (bir kez)
          python liste.py --dongu    (her 15 dk mum kapanisinda yeniler)
Sadece fiyati HENUZ YATAY coinler listelenir (24s <%5, 4s <%2.5, 1s <%1.5, 24s bant <%12).
Cikti: ekranda liste + tradingview_listesi.txt (TradingView izleme listesine aktarilabilir)
Al sinyali DEGILDIR; sadece bakilacak coinleri daraltir. Olcumler README.md'de."""
import sys, time, pathlib, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from veri_indir import semboller, mumlar
from oncesi import isle

ADIM = 15*60000; ILK = 20

def tara():
    son = int(time.time()*1000)//ADIM*ADIM; bas = son - 16*86400000   # son: acik mum haric
    hatali = []
    def f(s):
        try: g = mumlar(s, "15m", bas, son)
        except Exception: hatali.append(s); return
        if len(g) < 1500 or g.t.iloc[-1] != son-ADIM: return   # yeni listelenen / verisi eksik
        return isle(g, canli=True)
    with ThreadPoolExecutor(16) as ex: d = pd.DataFrame([z for z in ex.map(f, semboller()) if z is not None])
    if hatali: print("UYARI, okunamayan coinler:", *hatali)
    for k in d.columns.drop("s"): d[k] = d[k].astype(float)
    d = d.dropna(subset=["oynak", "patlama", "v1"])
    d["puan"] = (d.oynak.rank(pct=True) + d.patlama.rank(pct=True))*50
    return d.sort_values("puan", ascending=False), son

def bir_kez():
    d, son = tara(); q = d.head(ILK)
    print(f"\n### {dt.datetime.fromtimestamp(son/1000):%d.%m.%Y %H:%M} mum kapanisi: {len(d)} yatay coin icinden ilk {ILK}")
    print(pd.DataFrame({"coin":q.s, "fiyat":q.c.map("{:.8g}".format), "puan":q.puan.round(0), "1s_hacim_kati":q.v1.round(1), "24s_hacim_kati":q.v24.round(1),
        "3g%":q.d72.round(1), "14g_max_4s_sicrama%":q.patlama.round(0), "gunluk_hacim$":(10**q.lhacim).map("{:,.0f}".format)}).to_string(index=False))
    pathlib.Path("tradingview_listesi.txt").write_text(",".join("BINANCE:"+c for c in q.s))

if __name__ == "__main__":
    bir_kez()
    while "--dongu" in sys.argv:
        time.sleep(ADIM/1000 - time.time() % (ADIM/1000) + 5)
        try: bir_kez()
        except Exception as e: print("Hata, sonraki turda tekrar denenecek:", e)
