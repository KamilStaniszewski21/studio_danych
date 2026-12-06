"""Test GUI: wczytanie pliku, odświeżenie list kolumn i obsługa błędów.

Okienka z komunikatami są podmienione, żeby test nie czekał na kliknięcie.
Gdy komputer nie ma ekranu (np. serwer), test jest pomijany.
"""

import os
import sys
import tkinter as tk
import unittest
from tkinter import messagebox

FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, FOLDER)

import gui

DANE = os.path.join(FOLDER, "dane_testowe")


class TestGUI(unittest.TestCase):
    def setUp(self):
        try:
            self.okno = tk.Tk()
        except tk.TclError:
            self.skipTest("Brak ekranu - test GUI pominięty.")
        self.okno.withdraw()
        self.app = gui.Aplikacja(self.okno)
        self.komunikaty = []
        self._oryginal = messagebox.showerror
        messagebox.showerror = lambda tytul, tresc: self.komunikaty.append(tresc)

    def tearDown(self):
        messagebox.showerror = self._oryginal
        self.okno.destroy()

    def test_wczytanie_odswieza_listy(self):
        self.app.wczytaj(os.path.join(DANE, "przecinek.csv"))
        self.assertEqual(self.app.braki_kolumna["values"], ("miasto", "ludnosc", "powierzchnia"))
        self.assertEqual(self.app.zakres_kolumna["values"], ("ludnosc", "powierzchnia"))

        self.app.wczytaj(os.path.join(DANE, "braki_i_duplikaty.csv"))  # nowy zbiór
        self.assertIn("pensja", self.app.braki_kolumna["values"])

    def test_bledny_plik_nie_zamyka_aplikacji(self):
        self.app.wczytaj(os.path.join(DANE, "przecinek.csv"))
        self.app._wykonaj(lambda: self.app.wczytaj(os.path.join(DANE, "zly_wiersz.csv")))
        self.assertEqual(len(self.komunikaty), 1)
        self.assertEqual(self.app.sesja.nazwa_pliku, "przecinek.csv")  # poprzednie dane zostały

    def test_zly_wykres_jest_blokowany(self):
        self.app.wczytaj(os.path.join(DANE, "przecinek.csv"))
        self.app.rodzaj_wykresu.set("Wykres słupkowy")
        self.app._odswiez_listy_wykresu()
        self.app.wykres_x.set("")
        self.app._wykonaj(self.app.rysuj)
        self.assertIn("Nie wybrano kolumny", self.komunikaty[0])
        self.assertIsNone(self.app.figura)


if __name__ == "__main__":
    unittest.main()
