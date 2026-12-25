"""1 DK HACIM BOTU: hareket YENI baslarken coinin ADINI Telegram'a atar (yon belirtmez).
  python hacim_bot.py --kur     Telegram'i bir kez ayarla
  python hacim_bot.py           calistir (acik kaldigi surece her dakika tarar)
  python hacim_bot.py --gec     eski kural: 60 dk'da zaten %8+ oynamis coinler
Kural: 2 dk hacmi normalin >=100 kati; 10 dk oncesine kadar sakin (60 dk bandi <=%4, 24s degisim <=%10); son 10 dk'da %3-8 gitmis. Ayni coin 60 dk'da bir."""
import sys, time, json, csv, pathlib, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
import veri_indir
from veri_indir import al, semboller
from indir_1dk import HARIC

M = 60000; D = 1440; N = D+80; ARA = 60
KAT, BANT, SAAT, GENEL = 10, 7, 8, 40        # GENEL: ayni dakikada bu kadar coinde hacim patlamissa piyasa geneli, alarm yok
ERKEN_KAT, GIT_ALT, GIT_UST, SAKIN60, SAKIN24 = 100, 3, 8, 4, 10; ERKEN = "--gec" not in sys.argv
KAYIT = pathlib.Path(__file__).parent/"hacim_alarmlari.csv"

def kosul(h, l, c, v, erken=None):
    """dakika x coin matrisleri -> o dakikanin kapanisinda alarm sartlari saglaniyor mu (soguma haric)"""
    erken = ERKEN if erken is None else erken; n, m = c.shape; v0 = np.nan_to_num(v).astype(np.float64); C = lambda x: np.vstack([np.zeros((1,m)), np.cumsum(x, 0)])
    def top(cs, k, g=0): x = np.full((n,m), np.nan); x[k+g-1:] = cs[k:n-g+1]-cs[:n-k-g+1]; return x
    cv, cn = C(v0), C((~np.isnan(c)).astype(float)); ref = top(cv, D, 5)/D; iki = top(cv, 2)
    with np.errstate(invalid="ignore", divide="ignore"):
        T = (iki/2/(ref+1) >= KAT) & (ref*D >= 3e5) & (top(cn, D, 5) > .9*D) & ~np.isnan(c) & (iki >= 5000)
        P = lambda x: pd.DataFrame(x).rolling(5, min_periods=1); bant = (P(h).max().values/P(l).min().values-1)*100
        cf = pd.DataFrame(c).ffill(limit=30).values; d60 = np.full((n,m), np.nan); d60[60:] = (cf[60:]/cf[:-60]-1)*100
        T = T & (T.sum(1, keepdims=True) < GENEL)
        if erken:
            def kay(x, k): y = np.full((n,m), np.nan); y[k:] = x[:-k]; return y
            R = lambda x: pd.DataFrame(x).rolling(60, min_periods=1); once = kay(cf, 10); git = abs(cf/once-1)*100
            b60 = (kay(R(h).max().values, 10)/kay(R(l).min().values, 10)-1)*100; d24 = abs(once/kay(cf, D+10)-1)*100
            return T & (iki/2/(ref+1) >= ERKEN_KAT) & (git >= GIT_ALT) & (git <= GIT_UST) & (b60 <= SAKIN60) & (d24 <= SAKIN24)
        return T & (bant >= BANT) & (abs(d60) >= SAAT)

class Veri:
    def __init__(s): s.yukle()
    def yukle(s):
        s.ss = [x for x in semboller() if x not in HARIC]; s.A = np.full((4, N, len(s.ss)), np.nan); s.son = int(time.time()*1000)//M*M   # son: haric
        s.dolu = [s.son-N*M]*len(s.ss); s.yuklendi = time.time(); return s.cek()
    def cek(s):
        """eksik dakikalari tamamlar; okunamayan coin sonraki dakikada tekrar denenir"""
        ilk = s.son-N*M
        def f(j):
            b = max(s.dolu[j], ilk)
            try:
                while b < s.son:
                    k = al("klines", symbol=s.ss[j], interval="1m", startTime=b, endTime=s.son-1, limit=1000)
                    for r in k: s.A[:, (r[0]-ilk)//M, j] = float(r[2]), float(r[3]), float(r[4]), float(r[7])
                    if len(k) < 1000: break
                    b = k[-1][0]+M
                s.dolu[j] = s.son
            except Exception: return 1
        with ThreadPoolExecutor(24) as ex: return sum(x or 0 for x in ex.map(f, range(len(s.ss))))
    def ilerle(s):
        y = int(time.time()*1000)//M*M; k = (y-s.son)//M
        if k >= N-10 or time.time()-s.yuklendi > 86400: return s.yukle(), 1    # uzun kesinti ya da gunluk yenileme (yeni coinler)
        if k > 0: s.A = np.concatenate([s.A[:, k:], np.full((4, k, len(s.ss)), np.nan)], 1); s.son = y
        return s.cek(), min(k, 3)       # kesinti sonrasi sadece son 3 dk'ya bakilir, bayat alarm atilmaz

def calis(gonder, dakika=None):
    veri_indir_hiz(); print("Son 24 saat yukleniyor (~30 sn)..."); d = Veri(); son = {}; print(f"{len(d.ss)} coin izleniyor. Durdurmak icin Ctrl+C.", flush=True); bit = time.time()+dakika*60 if dakika else None
    while not bit or time.time() < bit:
        time.sleep(60-time.time()%60+1)
        try:
            hata, k = d.ilerle(); T = kosul(*d.A); yeni = []
            for i in range(N-k, N):
                t = d.son-(N-i)*M
                for j in np.flatnonzero(T[i]):
                    s = d.ss[j]
                    if t-son.get(s, 0) >= ARA*M: son[s] = t; yeni.append((t, s, d.A[2, i, j]))
            if yeni:
                gonder("\n".join(s[:-4] for _, s, _ in yeni)); var = KAYIT.exists()
                with KAYIT.open("a", newline="", encoding="utf-8") as f:
                    w = csv.writer(f)
                    if not var: w.writerow(["zaman_ms", "saat", "coin", "fiyat"])
                    for t, s, c in yeni: w.writerow([t+M, dt.datetime.fromtimestamp((t+M)/1000).strftime("%d.%m.%Y %H:%M"), s, c])
            print(f"{dt.datetime.now():%H:%M:%S} tarandi; alarm: {', '.join(s[:-4] for _, s, _ in yeni) or '-'}" + (f"; okunamayan {hata}" if hata else ""), flush=True)
        except Exception as e: print("Hata, sonraki dakikada tekrar:", type(e).__name__, flush=True)

def veri_indir_hiz(): veri_indir.BEKLE = 0.0125      # ~80 istek/sn; dakikada ~1000 agirlik (sinir 6000)

if __name__ == "__main__":
    from alarm import tg, kur, AYAR
    if "--kur" in sys.argv: kur()
    else:
        a = json.loads(AYAR.read_text()) if AYAR.exists() else None
        if not a: print("Telegram ayarli degil (python hacim_bot.py --kur). Alarmlar sadece ekrana yazilacak.")
        calis(lambda m: tg(a["token"], "sendMessage", chat_id=a["chat"], text=m) if a else None)
