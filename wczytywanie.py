"""Wczytywanie pliku CSV.

Separator (przecinek, średnik, tabulator) jest wykrywany automatycznie.
Kodowanie: najpierw UTF-8, a gdy się nie uda - Windows-1250 (polski Excel).
"""

import csv
from pathlib import Path

import pandas as pd

from bledy import BladDanych

KODOWANIA = ("utf-8-sig", "cp1250")


def wczytaj_csv(sciezka: str | Path) -> pd.DataFrame:
    """Wczytuje CSV i zwraca DataFrame albo zgłasza BladDanych."""
    sciezka = Path(sciezka)
    if not sciezka.is_file():
        raise BladDanych("Plik nie istnieje. Wybierz plik ponownie.")
    if sciezka.suffix.lower() != ".csv":
        raise BladDanych("Wybierz plik z rozszerzeniem .csv.")
    if sciezka.stat().st_size == 0:
        raise BladDanych("Plik jest pusty.")

    for kodowanie in KODOWANIA:
        try:
            # sep=None: pandas sam rozpoznaje separator.
            dane = pd.read_csv(sciezka, sep=None, engine="python", encoding=kodowanie)
            break
        except UnicodeDecodeError:
            continue
        except pd.errors.EmptyDataError:
            raise BladDanych("Plik nie zawiera danych.")
        except (pd.errors.ParserError, csv.Error) as e:
            raise BladDanych(
                "Plik ma wadliwy wiersz albo nie da się rozpoznać separatora.\n"
                f"Szczegóły: {e}\nPopraw plik i spróbuj ponownie."
            )
    else:
        raise BladDanych("Nie udało się odczytać kodowania pliku. Zapisz go jako UTF-8.")

    if dane.empty:
        raise BladDanych("Plik ma nagłówek, ale nie zawiera rekordów.")
    return popraw_liczby_z_przecinkiem(dane)


def popraw_liczby_z_przecinkiem(dane: pd.DataFrame) -> pd.DataFrame:
    """Zamienia kolumny tekstowe typu '293,3' na liczby (polski zapis dziesiętny)."""
    dane = dane.copy()
    for kolumna in dane.columns:
        if pd.api.types.is_numeric_dtype(dane[kolumna]):
            continue
        tekst = dane[kolumna].dropna().astype(str).str.strip()
        if tekst.empty or not tekst.str.contains(",").any():
            continue
        liczby = pd.to_numeric(tekst.str.replace(",", ".", regex=False), errors="coerce")
        if liczby.notna().all():  # zamieniamy tylko, gdy każda wartość jest liczbą
            dane[kolumna] = pd.to_numeric(
                dane[kolumna].astype(str).str.replace(",", ".", regex=False), errors="coerce")
    return dane
