# Coin izleme listesi

Binance spot USDT coinlerinden, elle bakılacak kısa bir liste çıkarır. Ücretsizdir, API anahtarı istemez.
**Al sinyali değildir.**

## Kurulum ve kullanım
```
pip install -r requirements.txt
python liste.py            # bir kez
python liste.py --dongu    # her 15 dakikada yeniler
```
`tradingview_listesi.txt` dosyası TradingView'de izleme listesi olarak içe aktarılabilir.

## Liste
Yalnızca fiyatı henüz yatay coinler (24s <%5, 4s <%2,5, 1s <%1,5 değişim). Sıralama: 14 günlük oynaklık + 14 günün en büyük 4 saatlik sıçraması. İlk 20 gösterilir.

## Ölçüm (son 40 gün, izleyen 24 saat)
| | +%20 | +%10 | -%10 gördü | ort. sonuç |
|---|---|---|---|---|
| İlk 10 | %4,8 | %13,8 | %8,8 | -%0,46 |
| İlk 20 | %4,0 | %12,0 | %8,6 | -%0,46 |
| Tüm yatay coinler | %1,4 | %5,0 | %5,8 | -%0,55 |

Yükseliş öncesi hacim: olayların yalnızca %7,6'sında son 1 saat hacmi normalin 3 katıydı (yatay kalanlarda %2,4). Hacim çoğunlukla yükselişle aynı mumda geliyor (medyan 27 kat).

Sınırlar: komisyon ve kayma dahil değil; bugün listede olmayan (kaldırılmış) coinler veride yok; tek bir 40 günlük dönem.

## Ölçümü tekrarlamak
`python veri_indir.py veri` → `python analiz.py veri` → `python kural_olc.py veri`

Yükseliş öncesi: `python oncesi.py veri` → `python yatay_kural.py veri`, `python oruntu.py veri` (örüntü tanıma modeli)
(`simule.py`: makine öğrenmesi denemesi, `liste_testi.py`: puan seçimi)

# İlk mum alarmı (Telegram)
```
python alarm.py --kur         # bir kez: Telegram'da @BotFather'dan alınan token ile
python alarm.py               # açık kaldığı sürece her 15 dk mum kapanışında tarar
python alarm.py --gecmis 48   # son 48 saatte hangi alarmlar gelirdi?
```
Kural: coin 24 saattir yatay, önceki 1 saatte %0,5-3 yükselmiş, son 15 dk mumu +%3-8 ve hacmi 7 günlük ortalamanın en az 10 katı.
`alarmlar.csv` dosyasındaki `kesisim_var_mi` sütununa evet/hayır yazılırsa kesişimin katkısı sonradan ölçülebilir.
`ayar.json` bot token'ını içerir, paylaşmayın.

| 105 günde 536 alarm, izleyen 24 saat | |
|---|---|
| +%10 gördü | %28,7 |
| +%20 gördü | %11,6 (%95 aralık: 8,9-14,6) |
| +%50 gördü | %2,6 |
| -%5 gördü | %58,8 |
| +%10 hedef / -%5 stop, işlem başına ortalama | -%0,17 (%95 aralık: -0,8 ile +0,5), komisyon hariç |

Önce ufak yükseliş şartı iki dönem karşılaştırılarak seçildi; ileriye dönük sonuç daha zayıf olabilir. Tekrarlamak için: `python ilk_mum.py veri`

# 1 dakikalık hacim ölçümleri
`python indir_1dk.py dk1.npz 30` → `python hacim_1dk.py dk1.npz` ve `python hareket_1dk.py dk1.npz har.parquet` → `python hareket_kural.py har.parquet`

Soru: 2 dk hacmi normalin 10+ katı olduktan sonraki 30 dk'da iki yönden birine %10+ hareket. Kural ilk 20 günde seçildi, son 10 günde sınandı:
hacim ≥10x, 5 dk bandı ≥%7, son 60 dk'daki değişim ≥%8 (iki yönden biri) → son 10 günde 60 alarmın %48'i (29) hareket etti (%95 aralık: 34-62), günde 6 alarm. Yalnız hacim şartıyla oran %1.
Yön belirlemez. Aynı anda 40+ coinde hacim patlayan piyasa geneli anlar hariçtir.

# Hacim botu (sadece coin adı gönderir)
```
python hacim_bot.py --kur    # bir kez
python hacim_bot.py
```
Kural (hareket yeni başlarken): 2 dk hacmi ≥100x, 10 dk öncesine kadar sakin, son 10 dk'da %3-8 gitmiş.
30 günde (`python hacim_bot_test.py dk1.npz`): 173 alarm, günde 6. Alarmdan SONRA 30 dk içinde bir yöne %10+: %16 (aralık 11-22; son 10 günde %13), %5+: %51.
Hareketin başladığı yönde %10+: %16, ters yönde: %1.
Eski kural `--gec` ile: günde ~19 alarm, %10+: %41, ama coin zaten 60 dk'da %8+ oynamış olur.
Araştırma: `erken_1dk.py` (fiyat hiç oynamamışken), `baslangic_1dk.py` (ilk kıpırdama).
Kayıt: `hacim_alarmlari.csv`

## Stop testi (`python stop_testi.py dk1.npz 0.2`)
173 alarm, hareketin başladığı yönde giriş, %0,2 maliyet. Hiçbir stop/çıkış net kâr göstermedi; %3 stop + %10 hedef + 60 dk: işlem başına +%0,06 (aralık -0,7 / +0,7). Giriş 1 dk gecikirse -%0,32, 3 dk gecikirse -%0,55.
%10'a giden 33 alarmda önceki en büyük geri çekilme: medyan %1,3; %90'ında %3,8'in altında.
