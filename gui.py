"""Okno programu (Tkinter/ttk).

GUI tylko zbiera wybory użytkownika i pokazuje wyniki.
Pracę na danych wykonuje obiekt SesjaDanych (sesja.py),
a wykresy tworzy moduł wykresy.py. Stan programu trzymamy
w obiekcie Aplikacja - bez zmiennych globalnych.
"""

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

import profil
import wykresy
from bledy import BladDanych
from czyszczenie import AKCJE_OUTLIEROW, AKCJE_ZAKRESU, STRATEGIE_BRAKOW
from sesja import SesjaDanych

WIERSZE_PODGLADU = 200


class Aplikacja:
    def __init__(self, okno: tk.Tk) -> None:
        self.okno = okno
        self.okno.title("Studio jakości i wizualizacji danych")
        self.okno.geometry("1150x760")
        self.sesja: SesjaDanych | None = None
        self.figura: Figure | None = None
        self.plotno: FigureCanvasTkAgg | None = None
        self.status = tk.StringVar(value="Wczytaj plik CSV, aby rozpocząć.")

        self._zbuduj_pasek()
        self.zakladki = ttk.Notebook(okno)
        self.zakladki.pack(fill="both", expand=True, padx=8)
        self._zbuduj_zakladke_dane()
        self._zbuduj_zakladke_profil()
        self._zbuduj_zakladke_czyszczenie()
        self._zbuduj_zakladke_wykresy()
        ttk.Label(okno, textvariable=self.status, anchor="w").pack(fill="x", padx=10, pady=6)

    # ---------- pomocnicze ----------

    def _wykonaj(self, akcja) -> None:
        """Uruchamia akcję; błąd pokazuje w okienku zamiast zamykać program."""
        try:
            akcja()
        except BladDanych as e:
            messagebox.showerror("Błąd", str(e))
        except Exception as e:  # nieprzewidziany błąd - program działa dalej
            messagebox.showerror("Nieoczekiwany błąd", f"{type(e).__name__}: {e}")

    @staticmethod
    def _liczba(tekst: str, nazwa: str) -> float:
        """Zamienia tekst z pola na liczbę (akceptuje też przecinek)."""
        try:
            return float(tekst.strip().replace(",", "."))
        except ValueError:
            raise BladDanych(f"Pole „{nazwa}” musi być liczbą, np. 1.5")

    @staticmethod
    def _ustaw_liste(lista: ttk.Combobox, wartosci: list[str]) -> None:
        """Podmienia wartości listy; jeśli wybrana kolumna zniknęła - czyści wybór."""
        lista["values"] = wartosci
        if lista.get() not in wartosci:
            lista.set("")

    def _sesja(self) -> SesjaDanych:
        if self.sesja is None:
            raise BladDanych("Najpierw wczytaj plik CSV.")
        return self.sesja

    # ---------- pasek górny ----------

    def _zbuduj_pasek(self) -> None:
        pasek = ttk.Frame(self.okno, padding=8)
        pasek.pack(fill="x")
        ttk.Button(pasek, text="Wczytaj CSV",
                   command=lambda: self._wykonaj(self.wczytaj)).pack(side="left")
        ttk.Button(pasek, text="Reset do danych surowych",
                   command=lambda: self._wykonaj(self.resetuj)).pack(side="left", padx=6)
        ttk.Button(pasek, text="Zapisz oczyszczony CSV",
                   command=lambda: self._wykonaj(self.zapisz_csv)).pack(side="left")
        self.etykieta_pliku = ttk.Label(pasek, text="Brak pliku")
        self.etykieta_pliku.pack(side="right")

    def wczytaj(self, sciezka: str | None = None) -> None:
        if sciezka is None:
            sciezka = filedialog.askopenfilename(
                title="Wybierz plik CSV", filetypes=[("Pliki CSV", "*.csv"), ("Wszystkie pliki", "*.*")])
            if not sciezka:
                return  # użytkownik kliknął Anuluj
        # Gdy wczytanie się nie uda, poprzednia sesja zostaje bez zmian.
        self.sesja = SesjaDanych.z_pliku(sciezka)
        self.etykieta_pliku.config(text=f"Plik: {self.sesja.nazwa_pliku}")
        dane = self.sesja.raw
        self.status.set(f"Wczytano {len(dane)} rekordów i {dane.shape[1]} kolumn.")
        self.odswiez()

    def resetuj(self) -> None:
        self._sesja().reset()
        self.status.set("Przywrócono dane surowe.")
        self.odswiez()

    def zapisz_csv(self) -> None:
        sesja = self._sesja()
        sciezka = filedialog.asksaveasfilename(
            title="Zapisz oczyszczone dane", defaultextension=".csv",
            initialfile="cleaned.csv", filetypes=[("Pliki CSV", "*.csv")])
        if sciezka:
            sesja.zapisz_csv(sciezka)
            self.status.set(f"Zapisano: {sciezka}")

    def odswiez(self) -> None:
        """Po każdej zmianie danych odświeża wszystkie widoki i listy kolumn."""
        self._odswiez_podglad()
        self._odswiez_profil()
        self._odswiez_czyszczenie()
        self._odswiez_listy_wykresu()

    # ---------- zakładka: Dane ----------

    def _zbuduj_zakladke_dane(self) -> None:
        ramka = ttk.Frame(self.zakladki, padding=6)
        self.zakladki.add(ramka, text="Dane")
        self.info_podglad = ttk.Label(ramka, text="Brak danych.")
        self.info_podglad.pack(anchor="w", pady=(0, 4))

        self.tabela = ttk.Treeview(ramka, show="headings")
        pion = ttk.Scrollbar(ramka, orient="vertical", command=self.tabela.yview)
        poziom = ttk.Scrollbar(ramka, orient="horizontal", command=self.tabela.xview)
        self.tabela.configure(yscrollcommand=pion.set, xscrollcommand=poziom.set)
        pion.pack(side="right", fill="y")
        poziom.pack(side="bottom", fill="x")
        self.tabela.pack(fill="both", expand=True)

    def _odswiez_podglad(self) -> None:
        dane = self._sesja().current
        kolumny = [str(k) for k in dane.columns]
        self.tabela.delete(*self.tabela.get_children())
        self.tabela["columns"] = kolumny
        for kolumna in kolumny:
            self.tabela.heading(kolumna, text=kolumna)
            self.tabela.column(kolumna, width=110, anchor="center")
        for wiersz in dane.head(WIERSZE_PODGLADU).itertuples(index=False):
            self.tabela.insert("", "end", values=["<brak>" if pd.isna(v) else v for v in wiersz])
        widoczne = min(len(dane), WIERSZE_PODGLADU)
        self.info_podglad.config(
            text=f"Aktualne dane: {len(dane)} rekordów × {dane.shape[1]} kolumn "
                 f"(podgląd pierwszych {widoczne} wierszy)")

    # ---------- zakładka: Profil ----------

    def _zbuduj_zakladke_profil(self) -> None:
        ramka = ttk.Frame(self.zakladki, padding=6)
        self.zakladki.add(ramka, text="Profil")
        self.tekst_profilu = ScrolledText(ramka, font=("Courier New", 10), wrap="none")
        self.tekst_profilu.pack(fill="both", expand=True)
        self.tekst_profilu.insert("1.0", "Wczytaj plik, aby zobaczyć profil danych.")
        self.tekst_profilu.config(state="disabled")

    def _odswiez_profil(self) -> None:
        tekst = profil.profil_tekst(self._sesja().current)
        self.tekst_profilu.config(state="normal")
        self.tekst_profilu.delete("1.0", "end")
        self.tekst_profilu.insert("1.0", tekst)
        self.tekst_profilu.config(state="disabled")

    # ---------- zakładka: Czyszczenie ----------

    def _zbuduj_zakladke_czyszczenie(self) -> None:
        ramka = ttk.Frame(self.zakladki, padding=6)
        self.zakladki.add(ramka, text="Czyszczenie")
        lewa = ttk.Frame(ramka)
        lewa.pack(side="left", fill="y", padx=(0, 10))
        prawa = ttk.Frame(ramka)
        prawa.pack(side="left", fill="both", expand=True)

        # Duplikaty
        dup = ttk.LabelFrame(lewa, text="Duplikaty", padding=8)
        dup.pack(fill="x", pady=4)
        ttk.Button(dup, text="Usuń pełne duplikaty",
                   command=lambda: self._wykonaj(self.usun_duplikaty)).pack(anchor="w")

        # Braki
        braki = ttk.LabelFrame(lewa, text="Braki danych", padding=8)
        braki.pack(fill="x", pady=4)
        ttk.Label(braki, text="Kolumna:").grid(row=0, column=0, sticky="w")
        self.braki_kolumna = ttk.Combobox(braki, state="readonly", width=24)
        self.braki_kolumna.grid(row=0, column=1, pady=2)
        ttk.Label(braki, text="Strategia:").grid(row=1, column=0, sticky="w")
        self.braki_strategia = ttk.Combobox(braki, state="readonly", width=24, values=STRATEGIE_BRAKOW)
        self.braki_strategia.set(STRATEGIE_BRAKOW[0])
        self.braki_strategia.grid(row=1, column=1, pady=2)
        ttk.Button(braki, text="Zastosuj", command=lambda: self._wykonaj(self.obsluz_braki)).grid(
            row=2, column=1, sticky="e", pady=(4, 0))

        # Reguła zakresu
        zakres = ttk.LabelFrame(lewa, text="Reguła zakresu (wartości błędne)", padding=8)
        zakres.pack(fill="x", pady=4)
        ttk.Label(zakres, text="Kolumna:").grid(row=0, column=0, sticky="w")
        self.zakres_kolumna = ttk.Combobox(zakres, state="readonly", width=24)
        self.zakres_kolumna.grid(row=0, column=1, columnspan=2, pady=2)
        ttk.Label(zakres, text="Min / max:").grid(row=1, column=0, sticky="w")
        self.zakres_min = ttk.Entry(zakres, width=11)
        self.zakres_min.grid(row=1, column=1, sticky="w", pady=2)
        self.zakres_max = ttk.Entry(zakres, width=11)
        self.zakres_max.grid(row=1, column=2, sticky="e", pady=2)
        ttk.Label(zakres, text="Akcja:").grid(row=2, column=0, sticky="w")
        self.zakres_akcja = ttk.Combobox(zakres, state="readonly", width=24, values=AKCJE_ZAKRESU)
        self.zakres_akcja.set(AKCJE_ZAKRESU[0])
        self.zakres_akcja.grid(row=2, column=1, columnspan=2, pady=2)
        ttk.Button(zakres, text="Sprawdź", command=lambda: self._wykonaj(self.sprawdz_zakres)).grid(
            row=3, column=1, sticky="w", pady=(4, 0))
        ttk.Button(zakres, text="Zastosuj", command=lambda: self._wykonaj(self.obsluz_zakres)).grid(
            row=3, column=2, sticky="e", pady=(4, 0))

        # Outliery
        out = ttk.LabelFrame(lewa, text="Wartości odstające (IQR)", padding=8)
        out.pack(fill="x", pady=4)
        ttk.Label(out, text="Kolumna:").grid(row=0, column=0, sticky="w")
        self.out_kolumna = ttk.Combobox(out, state="readonly", width=24)
        self.out_kolumna.grid(row=0, column=1, columnspan=2, pady=2)
        ttk.Label(out, text="Współczynnik k:").grid(row=1, column=0, sticky="w")
        self.out_k = ttk.Entry(out, width=11)
        self.out_k.insert(0, "1.5")
        self.out_k.grid(row=1, column=1, sticky="w", pady=2)
        ttk.Label(out, text="Akcja:").grid(row=2, column=0, sticky="w")
        self.out_akcja = ttk.Combobox(out, state="readonly", width=24, values=AKCJE_OUTLIEROW)
        self.out_akcja.set(AKCJE_OUTLIEROW[0])
        self.out_akcja.grid(row=2, column=1, columnspan=2, pady=2)
        ttk.Button(out, text="Sprawdź", command=lambda: self._wykonaj(self.sprawdz_outliery)).grid(
            row=3, column=1, sticky="w", pady=(4, 0))
        ttk.Button(out, text="Zastosuj", command=lambda: self._wykonaj(self.obsluz_outliery)).grid(
            row=3, column=2, sticky="e", pady=(4, 0))

        # Dziennik zmian
        ttk.Label(prawa, text="Dziennik zmian (raport before/after)").pack(anchor="w")
        kolumny = ("czas", "operacja", "parametry", "rekordy_przed", "rekordy_po", "rekordy_dotkniete")
        szerokosci = (65, 230, 260, 90, 75, 110)
        self.tabela_logu = ttk.Treeview(prawa, columns=kolumny, show="headings")
        for kolumna, szerokosc in zip(kolumny, szerokosci):
            self.tabela_logu.heading(kolumna, text=kolumna)
            self.tabela_logu.column(kolumna, width=szerokosc, anchor="w")
        poziom = ttk.Scrollbar(prawa, orient="horizontal", command=self.tabela_logu.xview)
        self.tabela_logu.configure(xscrollcommand=poziom.set)
        self.tabela_logu.pack(fill="both", expand=True, pady=(4, 0))
        poziom.pack(fill="x", pady=(0, 4))
        ttk.Button(prawa, text="Zapisz raport zmian (CSV)",
                   command=lambda: self._wykonaj(self.zapisz_raport)).pack(anchor="e")

    def _odswiez_czyszczenie(self) -> None:
        dane = self._sesja().current
        wszystkie = profil.kolumny_wszystkie(dane)
        liczbowe = profil.kolumny_liczbowe(dane)
        self._ustaw_liste(self.braki_kolumna, wszystkie)
        self._ustaw_liste(self.zakres_kolumna, liczbowe)
        self._ustaw_liste(self.out_kolumna, liczbowe)
        self.tabela_logu.delete(*self.tabela_logu.get_children())
        for wpis in self._sesja().raport_zmian().itertuples(index=False):
            self.tabela_logu.insert("", "end", values=list(wpis))

    def _po_operacji(self, opis: str) -> None:
        self.status.set(opis)
        self.odswiez()

    def usun_duplikaty(self) -> None:
        ile = self._sesja().usun_duplikaty()
        self._po_operacji(f"Usunięto pełne duplikaty: {ile}.")

    def obsluz_braki(self) -> None:
        kolumna = self.braki_kolumna.get()
        ile = self._sesja().obsluz_braki(kolumna, self.braki_strategia.get())
        self._po_operacji(f"Braki w „{kolumna}”: obsłużono {ile} rekordów ({self.braki_strategia.get()}).")

    def _parametry_zakresu(self) -> tuple[str, float, float]:
        return (self.zakres_kolumna.get(),
                self._liczba(self.zakres_min.get(), "min"),
                self._liczba(self.zakres_max.get(), "max"))

    def sprawdz_zakres(self) -> None:
        kolumna, minimum, maksimum = self._parametry_zakresu()
        ile = self._sesja().sprawdz_zakres(kolumna, minimum, maksimum)
        self._po_operacji(f"Poza zakresem [{minimum}, {maksimum}] w „{kolumna}”: {ile} rekordów. "
                          "Dane nie zostały zmienione.")

    def obsluz_zakres(self) -> None:
        kolumna, minimum, maksimum = self._parametry_zakresu()
        ile = self._sesja().obsluz_zakres(kolumna, minimum, maksimum, self.zakres_akcja.get())
        self._po_operacji(f"Reguła zakresu w „{kolumna}”: zmieniono {ile} rekordów.")

    def sprawdz_outliery(self) -> None:
        kolumna = self.out_kolumna.get()
        k = self._liczba(self.out_k.get(), "współczynnik k")
        ile, dolna, gorna = self._sesja().sprawdz_outliery(kolumna, k)
        self._po_operacji(f"Outliery w „{kolumna}”: {ile} rekordów poza [{dolna:.2f}, {gorna:.2f}]. "
                          "Dane nie zostały zmienione.")

    def obsluz_outliery(self) -> None:
        kolumna = self.out_kolumna.get()
        k = self._liczba(self.out_k.get(), "współczynnik k")
        ile = self._sesja().obsluz_outliery(kolumna, self.out_akcja.get(), k)
        self._po_operacji(f"Outliery w „{kolumna}” ({self.out_akcja.get()}): {ile} rekordów.")

    def zapisz_raport(self) -> None:
        sesja = self._sesja()
        sciezka = filedialog.asksaveasfilename(
            title="Zapisz raport zmian", defaultextension=".csv",
            initialfile="raport_zmian.csv", filetypes=[("Pliki CSV", "*.csv")])
        if sciezka:
            sesja.zapisz_raport(sciezka)
            self.status.set(f"Zapisano raport: {sciezka}")

    # ---------- zakładka: Wykresy ----------

    def _zbuduj_zakladke_wykresy(self) -> None:
        ramka = ttk.Frame(self.zakladki, padding=6)
        self.zakladki.add(ramka, text="Wykresy")
        sterowanie = ttk.Frame(ramka)
        sterowanie.pack(fill="x")

        ttk.Label(sterowanie, text="Wykres:").grid(row=0, column=0, sticky="w")
        self.rodzaj_wykresu = ttk.Combobox(sterowanie, state="readonly", width=18,
                                           values=list(wykresy.RODZAJE_WYKRESOW))
        self.rodzaj_wykresu.set("Histogram")
        self.rodzaj_wykresu.grid(row=0, column=1, padx=(4, 14))
        self.rodzaj_wykresu.bind("<<ComboboxSelected>>", lambda _: self._wykonaj(self._odswiez_listy_wykresu))

        ttk.Label(sterowanie, text="Kolumna X:").grid(row=0, column=2, sticky="w")
        self.wykres_x = ttk.Combobox(sterowanie, state="readonly", width=20)
        self.wykres_x.grid(row=0, column=3, padx=(4, 14))
        ttk.Label(sterowanie, text="Kolumna Y:").grid(row=0, column=4, sticky="w")
        self.wykres_y = ttk.Combobox(sterowanie, state="disabled", width=20)
        self.wykres_y.grid(row=0, column=5, padx=(4, 14))

        ttk.Label(sterowanie, text="Dane:").grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.zrodlo_wykresu = ttk.Combobox(sterowanie, state="readonly", width=18,
                                           values=("aktualne", "surowe"))
        self.zrodlo_wykresu.set("aktualne")
        self.zrodlo_wykresu.grid(row=1, column=1, padx=(4, 14), pady=(6, 0))
        ttk.Button(sterowanie, text="Rysuj", command=lambda: self._wykonaj(self.rysuj)).grid(
            row=1, column=2, sticky="w", pady=(6, 0))
        ttk.Button(sterowanie, text="Zapisz wykres (PNG/PDF/SVG)",
                   command=lambda: self._wykonaj(self.zapisz_wykres)).grid(
            row=1, column=3, sticky="w", pady=(6, 0))

        # Opis pakujemy przed wykresem (na dół), żeby wykres go nie zasłonił.
        self.opis_wykresu = ttk.Label(ramka, text="", wraplength=1050, justify="left")
        self.opis_wykresu.pack(side="bottom", fill="x")
        self.ramka_wykresu = ttk.Frame(ramka)
        self.ramka_wykresu.pack(fill="both", expand=True, pady=6)

    def _odswiez_listy_wykresu(self) -> None:
        """Lista kolumn zależy od rodzaju wykresu: liczbowe albo wszystkie."""
        if self.sesja is None:
            return
        dane = self.sesja.current
        rodzaj = self.rodzaj_wykresu.get()
        if rodzaj == "Wykres słupkowy":
            kolumny = profil.kolumny_wszystkie(dane)
        else:
            kolumny = profil.kolumny_liczbowe(dane)
        self.wykres_x.config(state="disabled" if rodzaj == "Macierz korelacji" else "readonly")
        self._ustaw_liste(self.wykres_x, kolumny)
        self.wykres_y.config(state="readonly" if rodzaj == "Wykres punktowy" else "disabled")
        self._ustaw_liste(self.wykres_y, profil.kolumny_liczbowe(dane))

    def rysuj(self) -> None:
        sesja = self._sesja()
        dane = sesja.raw if self.zrodlo_wykresu.get() == "surowe" else sesja.current
        figura = wykresy.zbuduj_wykres(self.rodzaj_wykresu.get(), dane,
                                       self.wykres_x.get(), self.wykres_y.get())
        # Usuwamy poprzedni wykres z okna, zanim wstawimy nowy.
        if self.plotno is not None:
            self.plotno.get_tk_widget().destroy()
        self.figura = figura
        self.plotno = FigureCanvasTkAgg(figura, master=self.ramka_wykresu)
        self.plotno.draw()
        self.plotno.get_tk_widget().pack(fill="both", expand=True)

        if self.rodzaj_wykresu.get() == "Macierz korelacji":
            self.opis_wykresu.config(text=wykresy.najsilniejsze_korelacje(dane))
        else:
            self.opis_wykresu.config(text="")
        self.status.set(f"Narysowano: {self.rodzaj_wykresu.get()} (dane {self.zrodlo_wykresu.get()}).")

    def zapisz_wykres(self) -> None:
        if self.figura is None:
            raise BladDanych("Najpierw narysuj wykres.")
        sciezka = filedialog.asksaveasfilename(
            title="Zapisz wykres", defaultextension=".png", initialfile="wykres.png",
            filetypes=[("PNG", "*.png"), ("PDF", "*.pdf"), ("SVG", "*.svg")])
        if sciezka:
            wykresy.zapisz_wykres(self.figura, sciezka)
            self.status.set(f"Zapisano wykres: {sciezka}")
