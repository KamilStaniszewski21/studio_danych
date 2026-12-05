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

import profil
from bledy import BladDanych
from sesja import SesjaDanych

WIERSZE_PODGLADU = 200


class Aplikacja:
    def __init__(self, okno: tk.Tk) -> None:
        self.okno = okno
        self.okno.title("Studio jakości i wizualizacji danych")
        self.okno.geometry("1150x760")
        self.sesja: SesjaDanych | None = None
        self.status = tk.StringVar(value="Wczytaj plik CSV, aby rozpocząć.")

        self._zbuduj_pasek()
        self.zakladki = ttk.Notebook(okno)
        self.zakladki.pack(fill="both", expand=True, padx=8)
        self._zbuduj_zakladke_dane()
        self._zbuduj_zakladke_profil()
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
