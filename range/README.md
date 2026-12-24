# Range + deviation + alınmamış likidite: geriye dönük test
```
pip install -r ../tarayici/requirements.txt numba
python ../tarayici/veri_indir.py veri 120 15m
python ../tarayici/veri_indir.py veri 365 1h
python backtest.py veri/mum_15m.parquet veri/mum_1h.parquet sonuc.parquet
python rapor.py sonuc.parquet 0.2     # 0.2 = gidiş-dönüş komisyon + kayma, %
```
Kural: giriş range içine ilk kapanışta, stop deviation ucunda, hedef en uzak alınmamış likidite. 15/30 dk için 120 gün, 1/4 saat için 365 gün.

Sonuç (24.12.2026): 21.889 işlem, kazanma %17,2; aynı stop/hedefle rastgele girişte beklenen %17,7. İşlem başına komisyonsuz -0,04R, %0,2 maliyetle -0,23R.

Sınırlar: bugün listeden kalkmış coinler yok; short için spot fiyat kullanıldı, fonlama ücreti dahil değil; range tanımı kod kuralıdır, gözle seçim değildir.

## Ek kurallar: doldurulmamış imbalance (FVG) + CHoCH
`backtest.py` dört kuralı birlikte üretir (`temel`, `fvg`, `choch`, `ikisi`), özet: `python karsilastir.py sonuc.parquet 0.2`.
İkisi birlikte, hedef en uzak likidite: 378 işlem, kazanma %23,0 (rastgele %27,7), maliyetle işlem başına -0,29R.
`rapor.py` kuralları ayırmaz; tek kurala süzülmüş dosyayla çalıştırılmalıdır.
