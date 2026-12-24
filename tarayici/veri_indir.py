"""Binance spot USDT paritelerinin gecmis mumlarini indirir (ucretsiz, anahtarsiz).
Kullanim: python veri_indir.py CIKTI_KLASORU [gun=120] [aralik=15m]"""
import sys, time, threading, pathlib
from concurrent.futures import ThreadPoolExecutor
import requests, pandas as pd

API = "https://data-api.binance.vision/api/v3"
STABIL = {"USDC","FDUSD","TUSD","USDP","DAI","EUR","AEUR","EURI","USD1","XUSD","BFUSD","USDE","RLUSD","U","USDS","PYUSD","GBP","TRY","BRL"}
DK = {"1m":1, "5m":5, "15m":15, "1h":60}
BEKLE = 0.025   # istekler arasi sn
yerel = threading.local(); kilit = threading.Lock(); sonraki = [0.0]

def al(yol, **p):
    if not hasattr(yerel, "s"): yerel.s = requests.Session()
    for deneme in range(6):
        with kilit:  # en fazla ~40 istek/sn (dakikada ~4800 agirlik, sinir 6000)
            bekle = max(0, sonraki[0] - time.time()); sonraki[0] = max(time.time(), sonraki[0]) + BEKLE
        time.sleep(bekle)
        try: r = yerel.s.get(f"{API}/{yol}", params=p, timeout=30)
        except requests.RequestException: time.sleep(2**deneme); continue
        if r.status_code in (418, 429): time.sleep(int(r.headers.get("Retry-After", 30))); continue
        r.raise_for_status(); return r.json()
    raise RuntimeError(f"{yol} {p} alinamadi")

def semboller():
    return sorted(x["symbol"] for x in al("exchangeInfo", permissions="SPOT")["symbols"]
                  if x["quoteAsset"] == "USDT" and x["status"] == "TRADING" and x["baseAsset"] not in STABIL)

def mumlar(s, aralik, bas, son):
    out = []
    while bas < son:
        k = al("klines", symbol=s, interval=aralik, startTime=bas, endTime=son-1, limit=1000)
        out += k
        if len(k) < 1000: break
        bas = k[-1][0] + 1
    d = pd.DataFrame([[r[0]]+[float(r[i]) for i in (1,2,3,4,7,8,10)] for r in out],
                     columns=["t","o","h","l","c","qv","n","tbq"])
    d["s"] = s
    return d

if __name__ == "__main__":
    kl = pathlib.Path(sys.argv[1]); gun = int(sys.argv[2]) if len(sys.argv)>2 else 120
    ar = sys.argv[3] if len(sys.argv)>3 else "15m"; kl.mkdir(parents=True, exist_ok=True)
    adim = DK[ar]*60000; son = int(time.time()*1000)//adim*adim; bas = son - gun*86400000
    ss = semboller(); hata = []
    def f(s):
        try: return mumlar(s, ar, bas, son)
        except Exception as e: hata.append((s, str(e)))
    with ThreadPoolExecutor(16) as ex: p = [x for x in ex.map(f, ss) if x is not None and len(x)]
    d = pd.concat(p); d.to_parquet(kl/f"mum_{ar}.parquet")
    print(len(ss), "coin,", len(d), "mum, hata:", len(hata), hata[:3])
