"""Binance spot USDT coinlerinden izleme listesi cikarir.
Kullanim: python liste.py            (bir kez)
          python liste.py --dongu    (her 15 dk mum kapanisinda yeniler)
Cikti: ekranda iki liste + tradingview_listesi.txt (TradingView izleme listesine aktarilabilir)
Al sinyali DEGILDIR; sadece bakilacak coinleri daraltir. Olcumler README.md'de."""
import sys, time, pathlib, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from veri_indir import semboller, mumlar
from ozellikler import hesapla

ADIM = 15*60000; ILK = 50; EN_AZ_HACIM = 1e5

def tara():
    son = int(time.time()*1000)//ADIM*ADIM; bas = son - 15*86400000   # son: acik mum haric
    hatali = []
    def f(s):
        try: g = mumlar(s, "15m", bas, son)
        except Exception as e: hatali.append(s); return
        if len(g) < 900 or g.t.iloc[-1] != son-ADIM: return   # yeni listelenen / verisi eksik
        z = hesapla(g).iloc[-1]; z["coin"] = s; z["fiyat"] = g.c.iloc[-1]; return z
    with ThreadPoolExecutor(16) as ex: d = pd.DataFrame([z for z in ex.map(f, semboller()) if z is not None])
    if hatali: print("UYARI, okunamayan coinler:", *hatali)
    d = d[d.gunluk_hacim.astype(float) > EN_AZ_HACIM].dropna().copy()
    for k in d.columns.drop("coin"): d[k] = d[k].astype(float)
    d["puan"] = (d.oynak24.rank(pct=True) + d.gecmis_patlama.rank(pct=True))*50
    d = d.sort_values("puan", ascending=False)
    hazir = d.head(ILK); hazir = hazir[(hazir.deg24s < 5) & (hazir.deg1s < 2)]
    kipir = d[d.deg1s.between(2, 10) & (d.deg24s < 15) & (d.islem_kat >= 5)].sort_values("islem_kat", ascending=False)
    return d, hazir, kipir, son

def yaz(d):
    sut = {"coin":"coin","fiyat":"fiyat","puan":"puan","deg1s":"1s%","deg24s":"24s%","islem_kat":"islem_kati","gecmis_patlama":"14g_max_sicrama%","gunluk_hacim":"gunluk_hacim$"}
    q = d[list(sut)].rename(columns=sut).copy()
    q["gunluk_hacim$"] = q["gunluk_hacim$"].map("{:,.0f}".format); q["fiyat"] = q["fiyat"].map("{:.8g}".format)
    print(q.round(1).to_string(index=False) if len(q) else "(su an yok)")

def bir_kez():
    d, hazir, kipir, son = tara()
    print(f"\n### {dt.datetime.fromtimestamp(son/1000):%d.%m.%Y %H:%M} mum kapanisi, {len(d)} coin tarandi")
    print(f"\n1) SIMDI KIPIRDAYANLAR ({len(kipir)})"); yaz(kipir)
    print(f"\n2) SAKIN AMA OYNAK ({len(hazir)})"); yaz(hazir)
    tum = list(dict.fromkeys([*kipir.coin, *hazir.coin]))
    pathlib.Path("tradingview_listesi.txt").write_text(",".join("BINANCE:"+c for c in tum))

if __name__ == "__main__":
    bir_kez()
    while "--dongu" in sys.argv:
        time.sleep(ADIM/1000 - time.time() % (ADIM/1000) + 5)
        try: bir_kez()
        except Exception as e: print("Hata, sonraki turda tekrar denenecek:", e)
