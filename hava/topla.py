"""1. adım: 81 ilin hava verisini çeker, günlük ortalamaya çevirir, CSV'ye yazar."""
import csv
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

VERI = Path(__file__).parents[1] / "veri"
ADRES = "https://air-quality-api.open-meteo.com/v1/air-quality"
EN_AZ_SAAT = 18  # bir günün ortalaması için 24 saatin en az 18'i dolu olmalı
SUTUNLAR = ["tarih", "plaka", "pm25", "pm10"]


def illeri_oku():
    with open(VERI / "iller.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def cek(iller, gun):
    """Tek istekte birden çok ilin saatlik verisini ister. Hata olursa 3 kez dener."""
    istek = {
        "latitude": ",".join(i["enlem"] for i in iller),
        "longitude": ",".join(i["boylam"] for i in iller),
        "hourly": "pm2_5,pm10", "past_days": gun, "forecast_days": 1, "timezone": "Europe/Istanbul",
    }
    for deneme in range(3):
        try:
            cevap = requests.get(ADRES, params=istek, timeout=60)
            cevap.raise_for_status()
            return cevap.json()
        except requests.RequestException:
            if deneme == 2:
                raise
            time.sleep(10 * (deneme + 1))


def ortalama(degerler):
    """Boş ve anlamsız ölçümleri atar. Yeterli saat yoksa sonuç üretmez."""
    gecerli = [d for d in degerler if d is not None and 0 <= d < 2000]
    return round(sum(gecerli) / len(gecerli), 1) if len(gecerli) >= EN_AZ_SAAT else None


def gunluge_cevir(saatlik, plaka, bugun):
    """Saatlik ölçümleri günlere ayırır. Bugün daha bitmediği için alınmaz."""
    gunler = defaultdict(lambda: ([], []))
    for saat, pm25, pm10 in zip(saatlik["time"], saatlik["pm2_5"], saatlik["pm10"]):
        gunler[saat[:10]][0].append(pm25)
        gunler[saat[:10]][1].append(pm10)
    satirlar = []
    for tarih, (pm25, pm10) in gunler.items():
        o25, o10 = ortalama(pm25), ortalama(pm10)
        if tarih < bugun and o25 is not None and o10 is not None:
            satirlar.append({"tarih": tarih, "plaka": str(plaka), "pm25": str(o25), "pm10": str(o10)})
    return satirlar


def kaydet(satirlar, klasor):
    """Her ay ayrı dosya. Aynı gün ve il tekrar gelirse üstüne yazar, çift kayıt olmaz."""
    aylar = defaultdict(list)
    for s in satirlar:
        aylar[s["tarih"][:7]].append(s)
    for ay, yeni in aylar.items():
        dosya, hepsi = klasor / f"{ay}.csv", {}
        if dosya.exists():
            with open(dosya, encoding="utf-8") as f:
                hepsi = {(s["tarih"], int(s["plaka"])): s for s in csv.DictReader(f)}
        hepsi.update({(s["tarih"], int(s["plaka"])): s for s in yeni})
        with open(dosya, "w", encoding="utf-8", newline="") as f:
            yaz = csv.DictWriter(f, SUTUNLAR, lineterminator="\n")
            yaz.writeheader()
            yaz.writerows(hepsi[k] for k in sorted(hepsi))


def topla(gun):
    """Son `gun` günü çeker ve yazar. Yazılan satır sayısını ve son günü döndürür."""
    bugun = datetime.now(timezone(timedelta(hours=3))).strftime("%Y-%m-%d")
    iller, satirlar = illeri_oku(), []
    for i in range(0, len(iller), 27):
        grup = iller[i : i + 27]
        for il, cevap in zip(grup, cek(grup, gun), strict=True):
            satirlar += gunluge_cevir(cevap["hourly"], il["plaka"], bugun)
        time.sleep(2)  # ücretsiz servisi yormayalım
    (VERI / "gunluk").mkdir(parents=True, exist_ok=True)
    kaydet(satirlar, VERI / "gunluk")
    return len(satirlar), max(s["tarih"] for s in satirlar)
