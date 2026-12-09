# Raport testów – Studio jakości i wizualizacji danych

**Autor:** Kamil Staniszewski
**Data:** 09.12.2026
**Środowisko:** Python 3.12, pandas 3.1, matplotlib 3.11, seaborn 0.13

## 1. Testy automatyczne

Uruchomienie: `python -m unittest discover tests -v`
Wynik: **18 testów – OK**

| Plik | Co sprawdza |
|------|-------------|
| `test_logika.py` | wczytywanie (przecinek, średnik, Windows-1250, błędne pliki), pełne duplikaty, strategie braków, reguła zakresu, IQR, dane wejściowe bez zmian, dziennik zmian i reset |
| `test_wykresy_eksport.py` | 4 typy wykresów z tytułem i opisami osi, korelacja, blokada złych kolumn, zapis PNG/PDF/SVG, ponowne wczytanie `cleaned.csv`, błąd zapisu |
| `test_gui.py` | odświeżanie list kolumn po zmianie pliku, błędny plik nie zamyka aplikacji, blokada wykresu bez wybranej kolumny |

## 2. Testy ręczne (macierz z instrukcji)

| Przypadek | Dane | Oczekiwany rezultat | Wynik |
|-----------|------|---------------------|-------|
| CSV z przecinkiem i średnikiem | `przecinek.csv`, `srednik.csv` | 3 kolumny, liczby poprawnie wczytane | OK |
| Braki liczbowe i tekstowe | `housing_test.csv` | mediana: 24 rekordy, moda: 8 rekordów; liczby w raporcie zmian | OK |
| Duplikaty | `braki_i_duplikaty.csv`, `housing_test.csv` | usunięte tylko pełne duplikaty (1 i 12) | OK |
| Wartość poza zakresem | `housing_median_age` w [1, 100] | „Sprawdź” wykrywa 4 rekordy, dane bez zmian | OK |
| Stała / nienumeryczna kolumna | `stala_kolumna.csv` | wykres zablokowany komunikatem | OK |
| Błędny plik | `zly_wiersz.csv`, `pusty.csv` | komunikat, aplikacja działa dalej | OK |
| Eksport | `wyniki/` | `cleaned.csv` wczytuje się ponownie, PNG/PDF/SVG się otwierają | OK |

## 3. Wynik czyszczenia `housing_test.csv`

| | Przed | Po |
|---|---|---|
| Rekordy | 412 | 397 |
| Pełne duplikaty | 12 | 0 |
| Braki | 34 | 0 |

Wartości spoza zakresu: 4 (`housing_median_age`) i 3 (`median_income`). Outliery IQR w `total_rooms`: 6, tylko oznaczone.
Szczegóły: `wyniki/raport_zmian.csv`, `wyniki/profil_przed_po.txt`.

## 4. Biblioteki

- pandas – wczytywanie, profil i czyszczenie danych
- matplotlib – wykresy i osadzenie w oknie (FigureCanvasTkAgg)
- seaborn – macierz korelacji
- tkinter / ttk – interfejs (biblioteka standardowa)
- unittest – testy (biblioteka standardowa)

## 5. Źródła

- Dokumentacja pandas: https://pandas.pydata.org/docs/
- Matplotlib – Embed in Tk: https://matplotlib.org/stable/gallery/user_interfaces/embedding_in_tk_sgskip.html
- Seaborn tutorial: https://seaborn.pydata.org/tutorial.html

## 6. Narzędzia AI

Korzystałem z asystenta AI (Claude, Anthropic) do pomocy z planowaniem struktury projektu (jakie pliki i foldery) do tworzenia plików testowych oraz debugowania błędów.