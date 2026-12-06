"""Testy wykresów i eksportu plików."""

import os
import sys
import tempfile
import unittest

import pandas as pd

FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, FOLDER)

import wykresy
from bledy import BladDanych
from sesja import SesjaDanych
from wczytywanie import wczytaj_csv

DANE = pd.DataFrame({
    "a": [1.0, 2.0, 3.0, 4.0, 50.0],
    "b": [2.0, 4.0, 5.0, 8.0, 9.0],
    "stala": [7, 7, 7, 7, 7],
    "kategoria": ["x", "x", "y", "z", "z"],
})


class TestWykresow(unittest.TestCase):
    def test_cztery_typy_maja_tytul_i_opisy_osi(self):
        przypadki = [
            ("Histogram", "a", ""),
            ("Wykres punktowy", "a", "b"),
            ("Wykres pudełkowy", "a", ""),
            ("Wykres słupkowy", "kategoria", ""),
        ]
        for rodzaj, x, y in przypadki:
            with self.subTest(rodzaj=rodzaj):
                os_wykresu = wykresy.zbuduj_wykres(rodzaj, DANE, x, y).axes[0]
                self.assertTrue(os_wykresu.get_title())
                self.assertTrue(os_wykresu.get_xlabel())

    def test_korelacja(self):
        figura = wykresy.macierz_korelacji(DANE)
        self.assertIn("przyczynowości", figura.axes[0].get_title())

    def test_zle_kolumny_sa_blokowane(self):
        with self.assertRaises(BladDanych):
            wykresy.histogram(DANE, "stala")        # kolumna stała
        with self.assertRaises(BladDanych):
            wykresy.histogram(DANE, "kategoria")    # kolumna nieliczbowa
        with self.assertRaises(BladDanych):
            wykresy.histogram(DANE, "")             # brak wyboru
        with self.assertRaises(BladDanych):
            wykresy.wykres_punktowy(DANE, "a", "a")  # ta sama kolumna na obu osiach


class TestEksportu(unittest.TestCase):
    def test_wykres_png_pdf_svg(self):
        naglowki = {".png": b"\x89PNG", ".pdf": b"%PDF", ".svg": b"<?xml"}
        figura = wykresy.histogram(DANE, "a")
        with tempfile.TemporaryDirectory() as tmp:
            for rozszerzenie, poczatek in naglowki.items():
                sciezka = os.path.join(tmp, "wykres" + rozszerzenie)
                wykresy.zapisz_wykres(figura, sciezka)
                with open(sciezka, "rb") as plik:
                    self.assertTrue(plik.read().startswith(poczatek))
            with self.assertRaises(BladDanych):
                wykresy.zapisz_wykres(figura, os.path.join(tmp, "wykres.jpg"))

    def test_cleaned_csv_mozna_wczytac_ponownie(self):
        sesja = SesjaDanych(DANE)
        sesja.obsluz_outliery("a", "oznacz")
        with tempfile.TemporaryDirectory() as tmp:
            sciezka = os.path.join(tmp, "cleaned.csv")
            sesja.zapisz_csv(sciezka)
            sesja.zapisz_raport(os.path.join(tmp, "raport.csv"))
            ponownie = wczytaj_csv(sciezka)
            raport = wczytaj_csv(os.path.join(tmp, "raport.csv"))
        self.assertEqual(ponownie.shape, sesja.current.shape)
        self.assertEqual(len(raport), 1)

    def test_blad_zapisu(self):
        with self.assertRaises(BladDanych):
            SesjaDanych(DANE).zapisz_csv("/nie/ma/takiego/folderu/cleaned.csv")


if __name__ == "__main__":
    unittest.main()
