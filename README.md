Projekt 2 z przedmiotu Programowanie V. Aplikacja w Pythonie (Tkinter) do wczytania pliku CSV,
sprawdzenia jakości danych, ich wyczyszczenia, narysowania wykresów i zapisania wyników.

**Autor:** Kamil Staniszewski

## Wymagania

- Python 3.10 lub nowszy (z Tkinterem)
- biblioteki z `requirements.txt`: pandas, matplotlib, seaborn

## Instalacja i uruchomienie

```
python -m venv .venv
.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (Linux / macOS)
pip install -r requirements.txt
python main.py
```

Czyszczenie bez GUI (zapisuje `cleaned.csv`, raport zmian i wykresy):
```
python pipeline.py dane_testowe/housing_test.csv wyniki
```

Testy:
```
python -m unittest discover tests -v
```

## Funkcje

- **Wczytywanie:** CSV z przecinkiem lub średnikiem, kodowanie UTF-8 lub Windows-1250,
  podgląd danych, komunikat przy wadliwym lub pustym pliku.
- **Profil:** liczba rekordów i kolumn, typy, statystyki opisowe, braki (liczba i %),
  pełne duplikaty, liczba unikalnych wartości.
- **Czyszczenie:**
  - duplikaty – usuwane są tylko pełne duplikaty,
  - braki – usunięcie wierszy albo uzupełnienie medianą, średnią lub modą,
  - reguła zakresu – podajesz min i max; „Sprawdź” tylko pokazuje liczbę rekordów,
    „Zastosuj” usuwa je albo zamienia na brak,
  - outliery – metoda IQR (poza Q1 − k·IQR i Q3 + k·IQR, domyślnie k = 1.5);
    można je oznaczyć, przyciąć do granicy albo usunąć.
- **Dziennik zmian:** każda operacja zapisuje czas, parametry, liczbę rekordów przed i po
  oraz liczbę rekordów, których dotyczyła. Raport można zapisać do CSV.
- **Reset:** powrót do danych surowych bez ponownego wczytywania pliku.
- **Wykresy:** histogram, punktowy, pudełkowy, słupkowy i macierz korelacji – z danych
  surowych albo aktualnych. Niepasująca kolumna (tekstowa, stała) jest blokowana komunikatem.
- **Eksport:** oczyszczony CSV, wykres do PNG, PDF lub SVG.

## Outliery

Wartość odstająca nie zawsze jest błędem. Dlatego program najpierw tylko je wykrywa,
a decyzję podejmuje użytkownik. W `pipeline.py` outliery w `total_rooms` są **oznaczane**
(kolumna `total_rooms_outlier`), a nie usuwane – duże budynki mogą być prawdziwe.
Wartości niemożliwe (np. ujemny wiek budynku) obsługuje reguła zakresu.

## Struktura

```
main.py            start programu
gui.py             okno programu
sesja.py           dane surowe i aktualne, dziennik zmian, reset
wczytywanie.py     wczytywanie CSV
profil.py          profil danych
czyszczenie.py     duplikaty, braki, zakres, outliery
wykresy.py         wykresy i ich zapis
bledy.py           wspólny błąd BladDanych
pipeline.py        czyszczenie bez GUI
tests/             testy automatyczne
dane_testowe/      pliki do testów
wyniki/            cleaned.csv, raport zmian, przykładowe wykresy
```

## Dane testowe

| Plik | Oczekiwany wynik |
|------|------------------|
| `przecinek.csv`, `srednik.csv` | 3 rekordy, 3 kolumny, liczby poprawnie wczytane |
| `braki_i_duplikaty.csv` | 1 pełny duplikat, braki w kolumnach liczbowych i tekstowych |
| `housing_test.csv` | 12 duplikatów, braki, 7 wartości spoza zakresu, 6 outlierów |
| `stala_kolumna.csv` | histogram kolumny `stawka_vat` zablokowany komunikatem |
| `zly_wiersz.csv`, `pusty.csv`, `tylko_naglowek.csv` | komunikat o błędzie, program działa dalej |

`housing_test.csv` to zbiór syntetyczny z kolumnami jak w California Housing.

## Znane ograniczenia

- Wykres słupkowy działa dla kolumn z maksymalnie 30 różnymi wartościami.
- Podgląd danych pokazuje pierwsze 200 wierszy.
- Korelacja to współczynnik Pearsona – pokazuje współwystępowanie, a nie przyczynę.

## Źródła i narzędzia AI

- pandas: https://pandas.pydata.org/docs/
- Matplotlib – osadzanie w Tkinter: https://matplotlib.org/stable/gallery/user_interfaces/embedding_in_tk_sgskip.html
- Seaborn: https://seaborn.pydata.org/tutorial.html

-Używałem modeli cloude głownie do generowania plikó testowych, pomocy w debugowaniu błędów i tworzeniu GUI 