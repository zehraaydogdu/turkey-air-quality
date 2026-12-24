"""2. adım: CSV'lerden SQLite veritabanını kurar, sonuçları web sayfasına yazar."""
import csv
import json
import math
import sqlite3
from pathlib import Path

KLASOR = Path(__file__).parents[1]
SAYFADAKI_GUN = 120  # sayfa hafif kalsın; veritabanında hepsi durur


def veritabani_kur(yer, veri=KLASOR / "veri"):
    db = sqlite3.connect(yer)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript((Path(__file__).parent / "sorgular.sql").read_text(encoding="utf-8"))
    with open(veri / "iller.csv", encoding="utf-8") as f:
        db.executemany("INSERT INTO iller VALUES (:plaka, :il, :enlem, :boylam)", csv.DictReader(f))
    for dosya in sorted((veri / "gunluk").glob("*.csv")):
        with open(dosya, encoding="utf-8") as f:
            db.executemany("INSERT INTO olcumler VALUES (:tarih, :plaka, :pm25, :pm10)", csv.DictReader(f))
    db.commit()
    return db


def haritaya_yerlestir(iller, en_yakin=28):
    """Enlem ve boylamı ekran konumuna çevirir, üst üste binen illeri biraz ayırır."""
    olcek = 50
    yer = {p: [30 + (boylam - 26.2) * olcek, 25 + (42.1 - enlem) * olcek / math.cos(math.radians(39))]
           for p, enlem, boylam in iller}
    for _ in range(200):
        for a in yer:
            for b in yer:
                if a >= b:
                    continue
                dx, dy = yer[b][0] - yer[a][0], yer[b][1] - yer[a][1]
                uzaklik = math.hypot(dx, dy)
                if 0 < uzaklik < en_yakin:
                    it = (en_yakin - uzaklik) / uzaklik / 2
                    yer[a][0] -= dx * it; yer[a][1] -= dy * it
                    yer[b][0] += dx * it; yer[b][1] += dy * it
    return {p: (round(x, 1), round(y, 1)) for p, (x, y) in yer.items()}


def sayfa_verisi(db):
    gunler = [g for (g,) in db.execute("SELECT DISTINCT tarih FROM olcumler ORDER BY tarih DESC LIMIT ?", (SAYFADAKI_GUN,))][::-1]
    yer = haritaya_yerlestir(db.execute("SELECT plaka, enlem, boylam FROM iller").fetchall())
    iller = []
    for plaka, il, ort, asilan, toplam, seri in db.execute("SELECT * FROM v_karne ORDER BY plaka"):
        olcum = dict(db.execute("SELECT tarih, pm25 FROM olcumler WHERE plaka = ?", (plaka,)))
        iller.append({"plaka": plaka, "il": il, "x": yer[plaka][0], "y": yer[plaka][1], "ortalama": ort,
                      "asilan": asilan, "toplam": toplam, "seri": seri, "pm25": [olcum.get(g) for g in gunler]})
    return {"gunler": gunler, "iller": iller}


def kur():
    """Veritabanını baştan kurar, sayfayı yeniler. Ölçüm ve gün sayısını döndürür."""
    dosya = KLASOR / "hava.db"
    dosya.unlink(missing_ok=True)
    db = veritabani_kur(dosya)
    veri = sayfa_verisi(db)
    (KLASOR / "docs" / "veri.js").write_text("const VERI = " + json.dumps(veri, ensure_ascii=False) + ";\n", encoding="utf-8")
    olcum = db.execute("SELECT COUNT(*) FROM olcumler").fetchone()[0]
    db.close()
    return olcum, len(veri["gunler"])
