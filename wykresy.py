"""Wykresy. Każda funkcja zwraca obiekt Figure.

Ten sam Figure można osadzić w oknie Tkinter (FigureCanvasTkAgg)
i zapisać do pliku PNG, PDF lub SVG.
Przed rysowaniem sprawdzamy, czy kolumna pasuje do typu wykresu.
"""

from pathlib import Path

import pandas as pd
from matplotlib.figure import Figure

from bledy import BladDanych

MAKS_KATEGORII = 30


def _liczby(dane: pd.DataFrame, kolumna: str) -> pd.Series:
    """Zwraca wartości liczbowe kolumny albo zgłasza błąd, gdy wykres nie ma sensu."""
    if not kolumna:
        raise BladDanych("Nie wybrano kolumny. Wybierz kolumnę z listy.")
    if kolumna not in dane.columns:
        raise BladDanych(f"Kolumna „{kolumna}” nie istnieje w danych.")
    if not pd.api.types.is_numeric_dtype(dane[kolumna]) or pd.api.types.is_bool_dtype(dane[kolumna]):
        raise BladDanych(f"Kolumna „{kolumna}” nie jest liczbowa – ten wykres wymaga liczb.")
    wartosci = dane[kolumna].dropna()
    if wartosci.empty:
        raise BladDanych(f"Kolumna „{kolumna}” nie zawiera danych liczbowych.")
    if wartosci.nunique() < 2:
        raise BladDanych(f"Kolumna „{kolumna}” jest stała (jedna wartość) – wykres nic nie pokaże.")
    return wartosci


def _nowa_figura() -> tuple[Figure, object]:
    fig = Figure(figsize=(7, 4.2), dpi=100)
    return fig, fig.add_subplot()


def histogram(dane: pd.DataFrame, kolumna: str) -> Figure:
    wartosci = _liczby(dane, kolumna)
    fig, ax = _nowa_figura()
    ax.hist(wartosci, bins="auto", color="#4C72B0", edgecolor="white")
    ax.set(title=f"Rozkład: {kolumna}", xlabel=kolumna, ylabel="Liczba rekordów")
    fig.tight_layout()
    return fig


def wykres_punktowy(dane: pd.DataFrame, kolumna_x: str, kolumna_y: str) -> Figure:
    _liczby(dane, kolumna_x)
    _liczby(dane, kolumna_y)
    if kolumna_x == kolumna_y:
        raise BladDanych("Wybierz dwie różne kolumny dla osi X i Y.")
    para = dane[[kolumna_x, kolumna_y]].dropna()
    fig, ax = _nowa_figura()
    ax.scatter(para[kolumna_x], para[kolumna_y], s=12, alpha=0.5, color="#4C72B0")
    r = para[kolumna_x].corr(para[kolumna_y])
    ax.set(title=f"{kolumna_y} względem {kolumna_x} (r = {r:.2f})",
           xlabel=kolumna_x, ylabel=kolumna_y)
    fig.tight_layout()
    return fig


def wykres_pudelkowy(dane: pd.DataFrame, kolumna: str) -> Figure:
    wartosci = _liczby(dane, kolumna)
    fig, ax = _nowa_figura()
    ax.boxplot(wartosci, vert=False, whis=1.5)
    ax.set(title=f"Wykres pudełkowy: {kolumna} (wąsy = 1.5·IQR)", xlabel=kolumna, yticks=[])
    fig.tight_layout()
    return fig


def wykres_slupkowy(dane: pd.DataFrame, kolumna: str) -> Figure:
    """Liczebność każdej kategorii (dla kolumn tekstowych lub z małą liczbą wartości)."""
    if not kolumna:
        raise BladDanych("Nie wybrano kolumny. Wybierz kolumnę z listy.")
    if kolumna not in dane.columns:
        raise BladDanych(f"Kolumna „{kolumna}” nie istnieje w danych.")
    liczebnosc = dane[kolumna].dropna().astype(str).value_counts()
    if liczebnosc.empty:
        raise BladDanych(f"Kolumna „{kolumna}” nie zawiera danych.")
    if len(liczebnosc) > MAKS_KATEGORII:
        raise BladDanych(f"Kolumna „{kolumna}” ma {len(liczebnosc)} różnych wartości – za dużo "
                         f"na wykres słupkowy (maks. {MAKS_KATEGORII}). Wybierz kolumnę kategorii.")
    fig, ax = _nowa_figura()
    ax.bar(liczebnosc.index, liczebnosc.values, color="#4C72B0")
    ax.set(title=f"Liczebność kategorii: {kolumna}", xlabel=kolumna, ylabel="Liczba rekordów")
    ax.tick_params(axis="x", labelrotation=30)
    fig.tight_layout()
    return fig
