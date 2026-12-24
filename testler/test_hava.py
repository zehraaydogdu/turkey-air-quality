"""Çalıştırmak için:  python -m pytest"""
import csv

from hava.kur import haritaya_yerlestir, veritabani_kur
from hava.topla import VERI, gunluge_cevir, illeri_oku, kaydet, ortalama


def satir(tarih, plaka, pm25):
    return {"tarih": tarih, "plaka": str(plaka), "pm25": str(pm25), "pm10": "20"}


def kucuk_db(tmp_path, satirlar):
    (tmp_path / "gunluk").mkdir()
    (tmp_path / "iller.csv").write_text((VERI / "iller.csv").read_text(encoding="utf-8"), encoding="utf-8")
    kaydet(satirlar, tmp_path / "gunluk")
    return veritabani_kur(":memory:", tmp_path)


def test_81_il_var():
    iller = illeri_oku()
    assert [int(i["plaka"]) for i in iller] == list(range(1, 82))
    assert all(35.8 < float(i["enlem"]) < 42.2 and 25.6 < float(i["boylam"]) < 44.9 for i in iller)


def test_ortalama_bozuk_olcumu_atar():
    assert ortalama([10] * 20 + [None, -5, 99999]) == 10
    assert ortalama([10] * 17 + [None] * 7) is None  # 18 saatten az


def test_bugun_alinmaz():
    saatlik = {"time": [f"2026-01-0{g}T{s:02d}:00" for g in (1, 2) for s in range(24)], "pm2_5": [8] * 48, "pm10": [9] * 48}
    assert [s["tarih"] for s in gunluge_cevir(saatlik, 23, "2026-01-02")] == ["2026-01-01"]


def test_ayni_gun_iki_kez_yazilmaz(tmp_path):
    kaydet([satir("2026-01-31", 23, 10), satir("2026-02-01", 23, 11)], tmp_path)
    kaydet([satir("2026-01-31", 23, 12)], tmp_path)
    ocak = list(csv.DictReader(open(tmp_path / "2026-01.csv", encoding="utf-8")))
    assert [s["pm25"] for s in ocak] == ["12"] and (tmp_path / "2026-02.csv").exists()


def test_seri_ve_karne(tmp_path):
    # 3 gün aştı, 1 gün temiz, 2 gün aştı -> en uzun seri 3
    degerler = [20, 30, 16, 15, 40, 50]
    db = kucuk_db(tmp_path, [satir(f"2026-01-0{i + 1}", 23, d) for i, d in enumerate(degerler)])
    assert db.execute("SELECT asilan_gun, toplam_gun, en_uzun_seri FROM v_karne").fetchone() == (5, 6, 3)


def test_siralama(tmp_path):
    db = kucuk_db(tmp_path, [satir("2026-01-01", 23, 9), satir("2026-01-01", 6, 30), satir("2026-01-01", 34, 12)])
    assert [r[0] for r in db.execute("SELECT plaka FROM v_siralama ORDER BY sira")] == [6, 34, 23]


def test_haritada_iller_ust_uste_binmez():
    yer = list(haritaya_yerlestir([(int(i["plaka"]), float(i["enlem"]), float(i["boylam"])) for i in illeri_oku()]).values())
    en_yakin = min(((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 for i, a in enumerate(yer) for b in yer[:i])
    assert en_yakin > 26
