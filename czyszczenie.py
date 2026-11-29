"""Operacje czyszczenia danych.

Każda funkcja dostaje DataFrame i zwraca (nowe_dane, liczba_zmienionych_rekordów).
Dane wejściowe nigdy nie są zmieniane - pracujemy na kopii.
"""

import pandas as pd

from bledy import BladDanych

STRATEGIE_BRAKOW = ("usuń wiersze", "mediana", "średnia", "moda")


def _sprawdz_kolumne(dane: pd.DataFrame, kolumna: str) -> None:
    if not kolumna:
        raise BladDanych("Nie wybrano kolumny. Wybierz kolumnę z listy.")
    if kolumna not in dane.columns:
        raise BladDanych(f"Kolumna „{kolumna}” nie istnieje w danych.")


def _sprawdz_liczbowa(dane: pd.DataFrame, kolumna: str) -> None:
    _sprawdz_kolumne(dane, kolumna)
    if not pd.api.types.is_numeric_dtype(dane[kolumna]):
        raise BladDanych(f"Kolumna „{kolumna}” nie jest liczbowa. Wybierz kolumnę z liczbami.")


# ---------------- Duplikaty ----------------

def usun_duplikaty(dane: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Usuwa tylko pełne duplikaty (identyczne we wszystkich kolumnach)."""
    nowe = dane.drop_duplicates().copy()
    return nowe, len(dane) - len(nowe)


# ---------------- Braki ----------------

def obsluz_braki(dane: pd.DataFrame, kolumna: str, strategia: str) -> tuple[pd.DataFrame, int]:
    """Usuwa wiersze z brakiem w kolumnie albo uzupełnia braki (mediana, średnia, moda)."""
    _sprawdz_kolumne(dane, kolumna)
    if strategia not in STRATEGIE_BRAKOW:
        raise BladDanych("Wybierz strategię uzupełniania braków.")

    nowe = dane.copy()
    brakujace = int(nowe[kolumna].isna().sum())
    if brakujace == 0:
        return nowe, 0

    if strategia == "usuń wiersze":
        nowe = nowe.dropna(subset=[kolumna])
        return nowe, brakujace

    if strategia in ("mediana", "średnia"):
        _sprawdz_liczbowa(dane, kolumna)
        wartosc = nowe[kolumna].median() if strategia == "mediana" else nowe[kolumna].mean()
    else:  # moda - działa też dla tekstu
        mody = nowe[kolumna].mode(dropna=True)
        if mody.empty:
            raise BladDanych(f"Kolumna „{kolumna}” nie ma żadnych wartości do wyliczenia mody.")
        wartosc = mody.iloc[0]

    nowe[kolumna] = nowe[kolumna].fillna(wartosc)
    return nowe, brakujace
