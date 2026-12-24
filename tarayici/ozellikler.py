"""Her 15 dk mum kapanisinda, SADECE o ana kadarki veriyle hesaplanan ozellikler."""
import numpy as np, pandas as pd

ISIM = {
 "hacim_kat":"Son mum hacmi / 7 günlük medyan", "hacim1s_kat":"Son 1s hacmi / 7 günlük ort.",
 "hacim24_kat":"Son 24s hacmi / önceki 7 gün ort.", "alici1s":"Alıcı payı (1s)",
 "islem_kat":"İşlem sayısı / 7 gün medyan", "deg15":"15dk değişim %", "deg1s":"1s değişim %",
 "deg4s":"4s değişim %", "deg24s":"24s değişim %", "deg7g":"7g değişim %",
 "oynak24":"24s oynaklık (ort. mum boyu %)", "sikisma":"Son 6s bant / 7g ort. mum boyu",
 "zirve24":"24s zirveye uzaklık %", "gunluk_hacim":"Günlük hacim (7g ort, $)",
 "gecmis_patlama":"Son 14 günde en büyük 4s sıçrama %", "btc4s":"BTC 4s değişim %", "btc24s":"BTC 24s değişim %",
}
def hesapla(g):
    """g: tek coin, zamana gore sirali; sutunlar t,o,h,l,c,qv,n,tbq"""
    c,h,l,v = g.c,g.h,g.l,g.qv; G=96; H=7*G; f=pd.DataFrame(index=g.index)
    r=lambda s,n: s.rolling(n,min_periods=n)
    boy=(h-l)/c*100; v7=r(v,H).mean()
    f["hacim_kat"]=v/(r(v,H).median().shift(1)+1); f["hacim1s_kat"]=r(v,4).mean()/(v7.shift(4)+1)
    f["hacim24_kat"]=r(v,G).mean()/(v7.shift(G)+1); f["alici1s"]=r(g.tbq,4).sum()/(r(v,4).sum()+1e-9)
    f["islem_kat"]=g.n/(r(g.n,H).median().shift(1)+1)
    for a,n in (("deg15",1),("deg1s",4),("deg4s",16),("deg24s",G),("deg7g",H)): f[a]=(c/c.shift(n)-1)*100
    f["oynak24"]=r(boy,G).mean()
    f["sikisma"]=(r(h,24).max()/r(l,24).min()-1)*100/(r(boy,H).mean()+1e-9)
    f["zirve24"]=(c/r(h,G).max()-1)*100; f["gunluk_hacim"]=v7*G
    f["gecmis_patlama"]=((r(h,16).max()/c.shift(16)-1)*100).rolling(14*G,min_periods=H).max()
    return f
