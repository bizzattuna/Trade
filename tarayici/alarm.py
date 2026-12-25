"""ILK MUM ALARMI: yatay coin + ufak yukselis + hacimli ilk 15 dk mumu -> Telegram.
  python alarm.py --kur         Telegram'i bir kez ayarla
  python alarm.py               calistir (acik kaldigi surece her 15 dk mum kapanisinda tarar)
  python alarm.py --gecmis 24   son 24 saatte hangi alarmlar gelirdi?
Al sinyali DEGILDIR; kesisime bakman icin haber verir. Olcumler README.md'de."""
import sys, time, json, csv, pathlib, datetime as dt
from concurrent.futures import ThreadPoolExecutor
import requests, pandas as pd
from veri_indir import semboller, mumlar
from ilk_mum import ozellik, yatay

ADIM = 15*60000; GUN = 86400000; BURASI = pathlib.Path(__file__).parent
AYAR = BURASI/"ayar.json"; KAYIT = BURASI/"alarmlar.csv"; TG = "https://api.telegram.org"
MUM_ALT, MUM_UST, HACIM_KATI, ONCE_ALT = 3, 8, 10, 0.5   # kural

def kural(f): return yatay(f) & f.mum.between(MUM_ALT, MUM_UST) & (f.hk >= HACIM_KATI) & (f.on1s >= ONCE_ALT)
def saat(ms): return dt.datetime.fromtimestamp(ms/1000).strftime("%d.%m %H:%M")
def simdi(): return int(time.time()*1000)//ADIM*ADIM

def tg(token, yontem, **p):   # hata mesajina token sizdirmamak icin istisna metni yazilmaz
    try:
        r = requests.post(f"{TG}/bot{token}/{yontem}", json=p, timeout=20); j = r.json()
    except (requests.RequestException, ValueError) as e: print("Telegram'a ulasilamadi:", type(e).__name__); return None
    if not j.get("ok"): print("Telegram hatasi:", j.get("description")); return None
    return j["result"]

def kur():
    import re, webbrowser
    while True:
        m = re.search(r"\d{6,}:[A-Za-z0-9_-]{35}", input("Yeni token'i BIR KEZ yapistir, Enter'a bas: "))   # ust uste yapismissa ilkini alir
        if not m: print("Bu bir token degil. BotFather'daki token'i kopyalayip tekrar dene."); continue
        token = m.group(); ben = tg(token, "getMe")
        if ben: break
        print("Telegram bu token'i kabul etmedi. BotFather'dan en son aldigin token'i dene.")
    link = f"https://t.me/{ben['username']}"; tg(token, "deleteWebhook")
    print(f"\nBotun bulundu: {ben['first_name']} (@{ben['username']})\nSimdi su linki ac, BASLAT'a bas ve merhaba yaz:\n  {link}\nBekliyorum, bu pencerede bir sey yapmana gerek yok...", flush=True)
    webbrowser.open(link); bit = time.time()+600
    while time.time() < bit:
        c = [x["chat"]["id"] for u in tg(token, "getUpdates") or [] for x in u.values() if isinstance(x, dict) and x.get("chat", {}).get("type") == "private"]
        if c:
            AYAR.write_text(json.dumps({"token": token, "chat": c[-1]}))
            if tg(token, "sendMessage", chat_id=c[-1], text="Kurulum tamam, alarmlar buraya gelecek."): print("Tamam! Artik botu calistirabilirsin."); return
        time.sleep(2)
    sys.exit("10 dakikada mesaj gelmedi. Komutu tekrar calistir.")

def metin(z):
    return (f"🔔 {z.s}  ilk hacimli mum\nFiyat {z.c:.8g}  ({saat(z.t+ADIM)} kapanışı)\nMum: +%{z.mum:.1f}, hacim normalin {z.hk:.0f} katı\n"
            f"Önceki 1 saat: %{z.on1s:+.1f}, önceki 24 saat: %{z.on24:+.1f}\nGünlük normal hacim: {z.gunluk:,.0f} $\n"
            f"Al sinyali değil, kesişime bak: https://www.tradingview.com/chart/?symbol=BINANCE:{z.s}")

def bildir(z, ayar):
    m = metin(z); print("\n"+m, flush=True)
    yeni = not KAYIT.exists()
    with KAYIT.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if yeni: w.writerow(["zaman_ms","saat","coin","fiyat","mum%","hacim_kati","onceki_1s%","kesisim_var_mi"])
        w.writerow([int(z.t+ADIM), saat(z.t+ADIM), z.s, z.c, round(z.mum,2), round(z.hk,1), round(z.on1s,2), ""])
    if ayar: tg(ayar["token"], "sendMessage", chat_id=ayar["chat"], text=m)

def guncelle(D, ss, son, gun=16):
    """D'yi 'son'a kadar tamamlar; okunamayanlari dondurur (sonraki turda bosluk kapanir)."""
    def f(s):
        e = D.get(s); bas = son-gun*GUN if e is None or not len(e) else int(e.t.iloc[-1])+ADIM
        if bas >= son: return
        try: y = mumlar(s, "15m", bas, son)
        except Exception: return s
        D[s] = y if e is None or not len(e) else pd.concat([e, y], ignore_index=True).tail(gun*96).reset_index(drop=True)
    with ThreadPoolExecutor(16) as ex: return [s for s in ex.map(f, ss) if s]

def bul(D, bas, son):
    """[bas, son) araliginda acilan mumlardaki alarmlar; coin basina 24 saatte bir."""
    out = []
    for g in D.values():
        if len(g) < 700: continue
        f = ozellik(g); pt = 0
        for _, z in f[kural(f)].iterrows():
            if z.t - pt >= GUN:
                pt = z.t
                if bas <= z.t < son: out.append(z)
    return sorted(out, key=lambda z: z.t)

def calis():
    ayar = json.loads(AYAR.read_text()) if AYAR.exists() else None
    if not ayar: print("Telegram ayarli degil (python alarm.py --kur). Alarmlar sadece ekrana ve alarmlar.csv'ye yazilacak.")
    print("Gecmis yukleniyor (~30 sn)..."); D = {}; son = simdi(); ss = semboller(); guncelle(D, ss, son); bakilan = son
    print(f"{len(D)} coin izleniyor. Durdurmak icin Ctrl+C.", flush=True)
    while True:
        time.sleep(max(0, (simdi()+ADIM)/1000 - time.time()) + 2)
        try:
            son = simdi()
            if son % GUN < ADIM: ss = semboller()   # gunde bir yeni listelenenler
            hata = guncelle(D, ss, son); al = bul(D, bakilan, son); bakilan = son
            for z in al: bildir(z, ayar)
            print(f"{saat(son)} tarandi, {len(al)} alarm" + (f", okunamayan: {len(hata)}" if hata else ""), flush=True)
        except Exception as e: print("Hata, sonraki mumda tekrar denenecek:", type(e).__name__, flush=True)

if __name__ == "__main__":
    if "--kur" in sys.argv: kur()
    elif "--gecmis" in sys.argv:
        s = int(sys.argv[sys.argv.index("--gecmis")+1]); son = simdi(); D = {}; h = guncelle(D, semboller(), son, 16)
        if h: print("okunamayan:", h)
        for z in bul(D, son-s*3600000, son):
            w = D[z.s]; w = w[w.t > z.t]; print(f"{saat(z.t+ADIM)} {z.s:14s} mum +%{z.mum:.1f} hacim {z.hk:.0f}x -> sonra en yuksek %{(w.h.max()/z.c-1)*100:+.1f}, en dusuk %{(w.l.min()/z.c-1)*100:+.1f}")
    else: calis()
