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

## Listeler
1. **Şimdi kıpırdayanlar:** son 1 saatte %2-10 artmış, 24 saatte %15'ten az artmış, işlem sayısı normalin en az 5 katı.
2. **Sakin ama oynak:** oynaklık + son 14 günde yaptığı en büyük sıçrama puanında ilk 50; henüz yükselmemiş.

## Ölçüm (24.12.2026, son 40 gün; "sonra" = izleyen 4 saat)
| | +%20 | +%10 | -%5 gördü |
|---|---|---|---|
| Kıpırdayanlar (~115 uyarı/gün) | %1,9 | %6,0 | %12,8 |
| Sakin ama oynak (~35 coin) | %0,96 | %3,8 | %9,9 |
| Tüm coinler | %0,34 | | |

Sınırlar: komisyon ve kayma dahil değil; bugün listede olmayan (kaldırılmış) coinler veride yok; tek bir 40 günlük dönem.

## Ölçümü tekrarlamak
`python veri_indir.py veri` → `python analiz.py veri` → `python kural_olc.py veri`
(`simule.py`: makine öğrenmesi denemesi, `liste_testi.py`: puan seçimi)
