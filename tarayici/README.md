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
