"""Wykresy. Każda funkcja zwraca obiekt Figure.

Ten sam Figure można osadzić w oknie Tkinter (FigureCanvasTkAgg)
i zapisać do pliku PNG, PDF lub SVG.
Przed rysowaniem sprawdzamy, czy kolumna pasuje do typu wykresu.
"""

from pathlib import Path

import pandas as pd
import seaborn as sns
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
    ax.boxplot(wartosci, whis=1.5)  # pionowy - działa w każdej wersji matplotlib
    ax.set(title=f"Wykres pudełkowy: {kolumna} (wąsy = 1.5·IQR)", ylabel=kolumna,
           xlabel="Punkty poza wąsami = wartości odstające", xticks=[])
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


def macierz_korelacji(dane: pd.DataFrame) -> Figure:
    """Mapa ciepła współczynników korelacji Pearsona między kolumnami liczbowymi."""
    liczbowe = dane.select_dtypes("number")
    liczbowe = liczbowe.loc[:, liczbowe.nunique() > 1]  # bez kolumn stałych
    if liczbowe.shape[1] < 2:
        raise BladDanych("Do macierzy korelacji potrzebne są co najmniej dwie kolumny liczbowe.")
    fig = Figure(figsize=(7, 4.6), dpi=100)
    ax = fig.add_subplot()
    sns.heatmap(liczbowe.corr(), annot=True, fmt=".2f", cmap="coolwarm",
                vmin=-1, vmax=1, ax=ax, annot_kws={"size": 7})
    ax.set_title("Korelacja Pearsona (korelacja nie oznacza przyczynowości)")
    fig.tight_layout()
    return fig


def najsilniejsze_korelacje(dane: pd.DataFrame, ile: int = 5) -> str:
    """Opis par kolumn o najsilniejszej korelacji - do pokazania pod wykresem."""
    liczbowe = dane.select_dtypes("number")
    liczbowe = liczbowe.loc[:, liczbowe.nunique() > 1]
    if liczbowe.shape[1] < 2:
        return ""
    macierz = liczbowe.corr()
    pary = []
    kolumny = list(macierz.columns)
    for i, a in enumerate(kolumny):
        for b in kolumny[i + 1:]:
            pary.append((abs(macierz.loc[a, b]), a, b, macierz.loc[a, b]))
    pary.sort(reverse=True)
    linie = [f"{a} – {b}: r = {r:.2f}" for _, a, b, r in pary[:ile]]
    return ("Najsilniejsze korelacje: " + "; ".join(linie) +
            ". Korelacja pokazuje współwystępowanie, a nie związek przyczynowy.")


# Nazwa w GUI -> (funkcja, ile kolumn potrzebuje)
RODZAJE_WYKRESOW = {
    "Histogram": (histogram, 1),
    "Wykres punktowy": (wykres_punktowy, 2),
    "Wykres pudełkowy": (wykres_pudelkowy, 1),
    "Wykres słupkowy": (wykres_slupkowy, 1),
    "Macierz korelacji": (macierz_korelacji, 0),
}


def zbuduj_wykres(rodzaj: str, dane: pd.DataFrame, kolumna_x: str = "", kolumna_y: str = "") -> Figure:
    """Wybiera funkcję wykresu po nazwie i przekazuje jej odpowiednie kolumny."""
    if rodzaj not in RODZAJE_WYKRESOW:
        raise BladDanych("Wybierz rodzaj wykresu.")
    funkcja, ile_kolumn = RODZAJE_WYKRESOW[rodzaj]
    if ile_kolumn == 0:
        return funkcja(dane)
    if ile_kolumn == 1:
        return funkcja(dane, kolumna_x)
    return funkcja(dane, kolumna_x, kolumna_y)


FORMATY_ZAPISU = (".png", ".pdf", ".svg")


def zapisz_wykres(fig: Figure, sciezka: str | Path) -> None:
    sciezka = Path(sciezka)
    if sciezka.suffix.lower() not in FORMATY_ZAPISU:
        raise BladDanych("Wykres można zapisać jako PNG, PDF lub SVG.")
    try:
        fig.savefig(sciezka, dpi=150)
    except OSError as e:
        raise BladDanych(f"Nie udało się zapisać wykresu: {e}\nWybierz inny folder.")
