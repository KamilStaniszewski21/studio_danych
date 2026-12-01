"""Sesja pracy z danymi.

Przechowuje osobno dane surowe (raw - nigdy się nie zmieniają)
i aktualne (current - po czyszczeniu) oraz dziennik zmian (log).
Każda operacja zapisuje: czas, nazwę, parametry, liczbę rekordów przed i po
oraz liczbę rekordów, których dotyczyła.
"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import pandas as pd

import czyszczenie
from bledy import BladDanych
from wczytywanie import wczytaj_csv


@dataclass
class WpisLogu:
    czas: str
    operacja: str
    parametry: str
    rekordy_przed: int
    rekordy_po: int
    rekordy_dotkniete: int


@dataclass
class SesjaDanych:
    raw: pd.DataFrame
    nazwa_pliku: str = ""
    current: pd.DataFrame = field(init=False)
    log: list[WpisLogu] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.current = self.raw.copy(deep=True)

    @classmethod
    def z_pliku(cls, sciezka: str | Path) -> "SesjaDanych":
        return cls(wczytaj_csv(sciezka), nazwa_pliku=Path(sciezka).name)

    # ---------- dziennik ----------

    def _zapisz(self, operacja: str, parametry: str,
                nowe_dane: pd.DataFrame, dotkniete: int) -> int:
        """Dopisuje wpis do dziennika i ustawia nowe dane jako aktualne."""
        self.log.append(WpisLogu(
            czas=datetime.now().strftime("%H:%M:%S"),
            operacja=operacja,
            parametry=parametry,
            rekordy_przed=len(self.current),
            rekordy_po=len(nowe_dane),
            rekordy_dotkniete=dotkniete,
        ))
        self.current = nowe_dane
        return dotkniete

    def raport_zmian(self) -> pd.DataFrame:
        kolumny = ["czas", "operacja", "parametry", "rekordy_przed", "rekordy_po", "rekordy_dotkniete"]
        return pd.DataFrame([vars(w) for w in self.log], columns=kolumny)

    # ---------- operacje ----------

    def usun_duplikaty(self) -> int:
        nowe, ile = czyszczenie.usun_duplikaty(self.current)
        return self._zapisz("Usunięcie pełnych duplikatów", "wszystkie kolumny", nowe, ile)

    def obsluz_braki(self, kolumna: str, strategia: str) -> int:
        nowe, ile = czyszczenie.obsluz_braki(self.current, kolumna, strategia)
        return self._zapisz("Braki", f"kolumna={kolumna}, strategia={strategia}", nowe, ile)

    def sprawdz_zakres(self, kolumna: str, minimum: float, maksimum: float) -> int:
        """Tylko wykrywa - danych nie zmienia."""
        ile = int(czyszczenie.maska_poza_zakresem(self.current, kolumna, minimum, maksimum).sum())
        return self._zapisz("Reguła zakresu - sprawdzenie (bez zmian)",
                            f"kolumna={kolumna}, zakres=[{minimum}, {maksimum}]", self.current, ile)

    def obsluz_zakres(self, kolumna: str, minimum: float, maksimum: float, akcja: str) -> int:
        nowe, ile = czyszczenie.obsluz_poza_zakresem(self.current, kolumna, minimum, maksimum, akcja)
        return self._zapisz("Reguła zakresu",
                            f"kolumna={kolumna}, zakres=[{minimum}, {maksimum}], akcja={akcja}",
                            nowe, ile)

    def sprawdz_outliery(self, kolumna: str, wspolczynnik: float = 1.5) -> tuple[int, float, float]:
        """Tylko wykrywa - danych nie zmienia. Zwraca (liczba, dolna granica, górna granica)."""
        dolna, gorna = czyszczenie.granice_iqr(self.current, kolumna, wspolczynnik)
        ile = int(czyszczenie.maska_outlierow(self.current, kolumna, wspolczynnik).sum())
        self._zapisz("Outliery IQR - sprawdzenie (bez zmian)",
                     f"kolumna={kolumna}, k={wspolczynnik}, granice=[{dolna:.3f}, {gorna:.3f}]",
                     self.current, ile)
        return ile, dolna, gorna

    def obsluz_outliery(self, kolumna: str, akcja: str, wspolczynnik: float = 1.5) -> int:
        nowe, ile = czyszczenie.obsluz_outliery(self.current, kolumna, akcja, wspolczynnik)
        return self._zapisz("Outliery IQR", f"kolumna={kolumna}, k={wspolczynnik}, akcja={akcja}",
                            nowe, ile)

    def reset(self) -> None:
        """Wraca do danych surowych bez ponownego wczytywania pliku."""
        self._zapisz("Reset do danych surowych", "-", self.raw.copy(deep=True), 0)

    # ---------- zapis ----------

    def zapisz_csv(self, sciezka: str | Path) -> None:
        _zapisz_plik(lambda: self.current.to_csv(sciezka, index=False, encoding="utf-8"))

    def zapisz_raport(self, sciezka: str | Path) -> None:
        _zapisz_plik(lambda: self.raport_zmian().to_csv(sciezka, index=False, encoding="utf-8"))


def _zapisz_plik(zapis) -> None:
    try:
        zapis()
    except OSError as e:
        raise BladDanych(f"Nie udało się zapisać pliku: {e}\nWybierz inny folder lub zamknij plik w innym programie.")
