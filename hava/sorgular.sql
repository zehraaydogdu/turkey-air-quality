-- Tablolar ve görünümler (view). hava/kur.py bu dosyayı SQLite'ta çalıştırır.

CREATE TABLE iller (
    plaka  INTEGER PRIMARY KEY,
    il     TEXT NOT NULL UNIQUE,
    enlem  REAL NOT NULL,
    boylam REAL NOT NULL
);

CREATE TABLE olcumler (
    tarih TEXT    NOT NULL,
    plaka INTEGER NOT NULL REFERENCES iller (plaka),
    pm25  REAL    NOT NULL CHECK (pm25 >= 0),
    pm10  REAL    NOT NULL CHECK (pm10 >= 0),
    PRIMARY KEY (tarih, plaka)
);

-- Dünya Sağlık Örgütü'nün PM2.5 için günlük sınırı: 15 µg/m³
CREATE VIEW v_gunluk AS
SELECT o.tarih, o.plaka, i.il, o.pm25, o.pm10, o.pm25 > 15 AS asti
FROM olcumler o
JOIN iller i ON i.plaka = o.plaka;

-- Her günün sıralaması: 1 = o gün havası en kirli il
CREATE VIEW v_siralama AS
SELECT tarih, plaka, il, pm25,
       RANK() OVER (PARTITION BY tarih ORDER BY pm25 DESC) AS sira
FROM v_gunluk;

-- Son 7 günün ortalaması: tek günlük iniş çıkışları yumuşatır
CREATE VIEW v_yedi_gun AS
SELECT tarih, plaka, il, pm25,
       ROUND(AVG(pm25) OVER (PARTITION BY plaka ORDER BY tarih
                             ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 1) AS ort7
FROM v_gunluk;

-- Art arda kaç gün sınır aşıldı?
-- Tarihten sıra numarasını çıkarınca, art arda gelen günler aynı "grup" değerini alır.
CREATE VIEW v_seriler AS
WITH asanlar AS (
    SELECT plaka, il, tarih,
           DATE(tarih, '-' || ROW_NUMBER() OVER (PARTITION BY plaka ORDER BY tarih) || ' days') AS grup
    FROM v_gunluk
    WHERE asti
)
SELECT plaka, il, MIN(tarih) AS baslangic, MAX(tarih) AS bitis, COUNT(*) AS gun
FROM asanlar
GROUP BY plaka, il, grup;

-- İl karnesi: web sayfasındaki özet buradan gelir
CREATE VIEW v_karne AS
SELECT g.plaka, g.il,
       ROUND(AVG(g.pm25), 1) AS ortalama,
       SUM(g.asti)           AS asilan_gun,
       COUNT(*)              AS toplam_gun,
       COALESCE((SELECT MAX(gun) FROM v_seriler s WHERE s.plaka = g.plaka), 0) AS en_uzun_seri
FROM v_gunluk g
GROUP BY g.plaka, g.il;
