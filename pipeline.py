"""Czyszczenie danych bez GUI (lab. 6).

Uruchom:  python pipeline.py dane_testowe/housing_test.csv wyniki
Zapisuje: cleaned.csv, raport_zmian.csv, profil_przed_po.txt i przykładowe wykresy.
Ustawienia czyszczenia są w słowniku USTAWIENIA poniżej.
"""

import sys
from pathlib import Path

import profil
import wykresy
from bledy import BladDanych
from sesja import SesjaDanych

USTAWIENIA = {
    # kolumna: strategia braków
    "braki": {"total_bedrooms": "mediana", "ocean_proximity": "moda"},
    # kolumna: (minimum, maksimum, akcja)
    "zakresy": {
        "housing_median_age": (1, 100, "zamień na brak"),
        "median_income": (0, 20, "usuń wiersze"),
    },
    # kolumna: akcja dla outlierów IQR
    "outliery": {"total_rooms": "oznacz"},
}


def wyczysc(sesja: SesjaDanych) -> None:
    """Wykonuje kroki czyszczenia w stałej kolejności - wynik jest powtarzalny."""
    sesja.usun_duplikaty()
    for kolumna, (minimum, maksimum, akcja) in USTAWIENIA["zakresy"].items():
        if kolumna in sesja.current.columns:
            sesja.sprawdz_zakres(kolumna, minimum, maksimum)
            sesja.obsluz_zakres(kolumna, minimum, maksimum, akcja)
    # braki po regułach zakresu, bo "zamień na brak" tworzy nowe braki
    for kolumna, strategia in USTAWIENIA["braki"].items():
        if kolumna in sesja.current.columns:
            sesja.obsluz_braki(kolumna, strategia)
    if "housing_median_age" in sesja.current.columns:
        sesja.obsluz_braki("housing_median_age", "mediana")
    for kolumna, akcja in USTAWIENIA["outliery"].items():
        if kolumna in sesja.current.columns:
            sesja.sprawdz_outliery(kolumna)
            sesja.obsluz_outliery(kolumna, akcja)


def main(plik: str, folder: str) -> None:
    wyniki = Path(folder)
    wyniki.mkdir(parents=True, exist_ok=True)
    sesja = SesjaDanych.z_pliku(plik)

    przed = profil.profil_tekst(sesja.current)
    wyczysc(sesja)
    po = profil.profil_tekst(sesja.current)

    sesja.zapisz_csv(wyniki / "cleaned.csv")
    sesja.zapisz_raport(wyniki / "raport_zmian.csv")
    (wyniki / "profil_przed_po.txt").write_text(
        f"=== PRZED ===\n{przed}\n\n=== PO ===\n{po}\n", encoding="utf-8")

    liczbowe = profil.kolumny_liczbowe(sesja.current)
    if liczbowe:
        # dla zbioru housing bierzemy ciekawsze kolumny, dla innych - pierwszą liczbową
        kol_hist = "median_house_value" if "median_house_value" in liczbowe else liczbowe[0]
        kol_box = "total_rooms" if "total_rooms" in liczbowe else liczbowe[0]
        wykresy.zapisz_wykres(wykresy.histogram(sesja.current, kol_hist), wyniki / "histogram.png")
        wykresy.zapisz_wykres(wykresy.wykres_pudelkowy(sesja.raw, kol_box), wyniki / "pudelkowy_przed.pdf")
    if len(liczbowe) >= 2:
        wykresy.zapisz_wykres(wykresy.macierz_korelacji(sesja.current), wyniki / "korelacja.svg")

    print(sesja.raport_zmian().to_string(index=False))
    print(f"\nZapisano wyniki w folderze: {wyniki}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Użycie: python pipeline.py plik.csv [folder_wynikow]")
        sys.exit(1)
    try:
        main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "wyniki")
    except BladDanych as e:
        print(f"Błąd: {e}")
        sys.exit(1)
