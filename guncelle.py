"""Tek komutla her şey: veriyi topla, veritabanını kur, sayfayı yenile.

python guncelle.py            son 3 günü alır (GitHub Actions her sabah bunu çalıştırır)
python guncelle.py --gun 90   ilk kurulumda geçmişi doldurur
"""
import argparse

from hava.kur import kur
from hava.topla import topla

if __name__ == "__main__":
    secenek = argparse.ArgumentParser()
    secenek.add_argument("--gun", type=int, default=3, help="kaç gün geriye gidilsin (en fazla 92)")
    satir, son_gun = topla(secenek.parse_args().gun)
    print(f"{satir} satır yazıldı, son gün {son_gun}")
    olcum, gun = kur()
    print(f"veritabanında {olcum} ölçüm var, sayfada {gun} gün gösteriliyor")
