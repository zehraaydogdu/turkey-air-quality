# 81 ilin havası

[![Günlük hava verisi](https://github.com/zehraaydogdu/turkey-air-quality/actions/workflows/gunluk.yml/badge.svg)](https://github.com/zehraaydogdu/turkey-air-quality/actions/workflows/gunluk.yml)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)

Türkiye'nin 81 ilindeki ince toz (PM2.5) verisini her sabah toplayıp haritada gösteren veri hattı.

**[Canlı haritayı aç →](https://zehraaydogdu.github.io/turkey-air-quality/)**

[![81 ilin plaka kodlarıyla gösterildiği hava kalitesi haritası](gorseller/ekran.png)](https://zehraaydogdu.github.io/turkey-air-quality/)

Her daire bir il, içindeki sayı plaka kodu. Maviler Dünya Sağlık Örgütü'nün günlük sınırının (15 µg/m³) altında, kırmızılar üstünde. Bir ile tıklayınca son ayların grafiği açılıyor, "Oynat" deyince günler sırayla akıyor.

## Problem

Hava verisi saat saat ve il il dağınık geliyor. Ham haliyle "hangi il sınırı kaç gün aştı?" sorusuna cevap vermiyor.

## Çözüm

GitHub Actions her sabah 08.00'de şu dört adımı kendisi çalıştırıyor:

```mermaid
flowchart LR
    A[Open-Meteo<br>saatlik veri] --> B[Topla<br>hava/topla.py]
    B --> C[Sakla<br>veri/gunluk/*.csv]
    C --> D[Sorgula<br>hava/sorgular.sql]
    D --> E[Yayınla<br>docs/]
```

1. **Topla:** 81 ilin saatlik verisi istenir, bozuk ölçümler atılır, günlük ortalama alınır.
2. **Sakla:** Her ay ayrı dosyaya yazılır. Aynı gün iki kez gelirse eskisinin üstüne yazılır, çift kayıt olmaz.
3. **Sorgula:** Dosyalardan SQLite veritabanı kurulur, sıralama ve özetler SQL ile hesaplanır.
4. **Yayınla:** Sonuçlar web sayfasına aktarılır.

Bir gün çalışmazsa sorun olmaz: her seferinde son 3 günü aldığı için kaçan gün ertesi sefer tamamlanır.

## İlk 91 günde ne çıktı?

24 Eylül – 23 Aralık 2026 arasında:

- Ortalaması en yüksek il **Karabük** (29,6). 91 günün 70'inde sınırı aştı.
- En uzun kesintisiz kirli dönem **Düzce**'de: 1–23 Aralık, 23 gün.
- Ortalaması en düşük iller **Muğla** ve **Gümüşhane** (5,9).
- **İstanbul** 52, **Ankara** 57, **Elazığ** 33 gün sınırın üstünde kaldı.

## Klasör yapısı

```
turkey-air-quality/
├── guncelle.py            tek komutla bütün adımlar
├── hava/
│   ├── topla.py           veriyi çeker ve temizler
│   ├── kur.py             veritabanını ve sayfayı hazırlar
│   └── sorgular.sql       tablolar ve görünümler (view)
├── veri/
│   ├── iller.csv          plaka, il adı, konum
│   └── gunluk/            her ay için bir dosya
├── docs/                  web sayfası
├── testler/
└── .github/workflows/     her sabah çalışan görev
```

## Çalıştırmak için

```bash
git clone https://github.com/zehraaydogdu/turkey-air-quality.git
cd turkey-air-quality
pip install -r requirements.txt
python guncelle.py
```

Sonra `docs/index.html` dosyasını tarayıcıda aç. Testler için: `python -m pytest`

## En ilginç sorgu

"Bir il art arda en çok kaç gün sınırı aştı?" sorusunun cevabı:

```sql
SELECT plaka, il, tarih,
       DATE(tarih, '-' || ROW_NUMBER() OVER (PARTITION BY plaka ORDER BY tarih) || ' days') AS grup
FROM v_gunluk
WHERE asti
```

Art arda gelen günlerde tarih de sıra numarası da birer artar. İkisinin farkı bu yüzden aynı kalır ve o günler aynı gruba düşer. Geriye grupları saymak kalıyor.

## Bilinmesi gereken

Değerler Copernicus CAMS hava modelinin **tahminidir**, istasyon ölçümü değildir. Her il için tek noktaya bakar, mahalleler arasındaki farkı göstermez.

Veri: [Open-Meteo](https://open-meteo.com/) ve Copernicus CAMS, CC BY 4.0. Kod: [MIT](LICENSE).
