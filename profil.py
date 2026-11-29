"""Profil danych: rozmiar, typy, statystyki, braki, duplikaty, unikalność.

Funkcje tylko czytają DataFrame - niczego w nim nie zmieniają.
"""

import pandas as pd


def kolumny_liczbowe(dane: pd.DataFrame) -> list[str]:
    return [k for k in dane.columns if pd.api.types.is_numeric_dtype(dane[k])]


def kolumny_wszystkie(dane: pd.DataFrame) -> list[str]:
    return [str(k) for k in dane.columns]


def podsumowanie(dane: pd.DataFrame) -> dict:
    """Najważniejsze liczby o całym zbiorze."""
    return {
        "rekordy": len(dane),
        "kolumny": dane.shape[1],
        "pełne duplikaty": int(dane.duplicated().sum()),
        "braki razem": int(dane.isna().sum().sum()),
    }


def profil_kolumn(dane: pd.DataFrame) -> pd.DataFrame:
    """Dla każdej kolumny: typ, liczba i procent braków, liczba unikalnych wartości."""
    return pd.DataFrame({
        "typ": dane.dtypes.astype(str),
        "braki": dane.isna().sum(),
        "braki_%": dane.isna().mean().mul(100).round(2),
        "unikalne": dane.nunique(dropna=True),
    })


def statystyki(dane: pd.DataFrame) -> pd.DataFrame:
    """Statystyki opisowe kolumn liczbowych (średnia, odchylenie, kwartyle...)."""
    liczbowe = dane[kolumny_liczbowe(dane)]
    if liczbowe.empty:
        return pd.DataFrame()
    return liczbowe.describe().T.round(3)


def profil_tekst(dane: pd.DataFrame) -> str:
    """Cały profil jako tekst - do pokazania w GUI i zapisania w raporcie."""
    czesci = ["PODSUMOWANIE"]
    for nazwa, wartosc in podsumowanie(dane).items():
        czesci.append(f"  {nazwa}: {wartosc}")
    czesci += ["", "KOLUMNY", profil_kolumn(dane).to_string()]
    tabela = statystyki(dane)
    if not tabela.empty:
        czesci += ["", "STATYSTYKI OPISOWE", tabela.to_string()]
    return "\n".join(czesci)
