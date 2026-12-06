"""Testy wczytywania, czyszczenia i sesji na małych, ręcznie przygotowanych danych.

Uruchom w folderze projektu:  python -m unittest discover tests -v
"""

import os
import sys
import tempfile
import unittest

import pandas as pd

FOLDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, FOLDER)

import czyszczenie
from bledy import BladDanych
from sesja import SesjaDanych
from wczytywanie import wczytaj_csv

DANE = os.path.join(FOLDER, "dane_testowe")


class TestWczytywania(unittest.TestCase):
    def test_przecinek_i_srednik(self):
        for plik in ("przecinek.csv", "srednik.csv"):
            with self.subTest(plik=plik):
                dane = wczytaj_csv(os.path.join(DANE, plik))
                self.assertEqual(dane.shape, (3, 3))
                self.assertAlmostEqual(dane["powierzchnia"].iloc[0], 293.3)
                self.assertEqual(dane["miasto"].iloc[0], "Łódź")

    def test_bledne_pliki(self):
        for plik in ("zly_wiersz.csv", "pusty.csv", "tylko_naglowek.csv", "nie_ma_takiego.csv"):
            with self.subTest(plik=plik):
                with self.assertRaises(BladDanych):
                    wczytaj_csv(os.path.join(DANE, plik))

    def test_kodowanie_windows_1250(self):
        with tempfile.TemporaryDirectory() as tmp:
            sciezka = os.path.join(tmp, "excel.csv")
            with open(sciezka, "w", encoding="cp1250") as plik:
                plik.write("miasto;wartosc\nŁódź;1\nŻory;2\n")
            dane = wczytaj_csv(sciezka)
        self.assertEqual(dane["miasto"].tolist(), ["Łódź", "Żory"])


class TestCzyszczenia(unittest.TestCase):
    def setUp(self):
        self.dane = pd.DataFrame({
            "liczba": [1.0, 1.0, None, 4.0, 5.0],
            "tekst": ["a", "a", "b", None, "b"],
        })

    def test_duplikaty_tylko_pelne(self):
        dane = pd.DataFrame({"a": [1, 1, 1], "b": ["x", "x", "y"]})  # para (1,x) + inny rekord
        nowe, ile = czyszczenie.usun_duplikaty(dane)
        self.assertEqual(ile, 1)
        self.assertEqual(len(nowe), 2)

    def test_strategie_brakow(self):
        nowe, ile = czyszczenie.obsluz_braki(self.dane, "liczba", "usuń wiersze")
        self.assertEqual((ile, len(nowe)), (1, 4))
        nowe, ile = czyszczenie.obsluz_braki(self.dane, "liczba", "mediana")
        self.assertEqual((ile, nowe["liczba"].iloc[2]), (1, 2.5))
        nowe, ile = czyszczenie.obsluz_braki(self.dane, "tekst", "moda")
        self.assertEqual(nowe["tekst"].iloc[3], "a")
        with self.assertRaises(BladDanych):
            czyszczenie.obsluz_braki(self.dane, "tekst", "średnia")

    def test_dane_wejsciowe_bez_zmian(self):
        czyszczenie.obsluz_braki(self.dane, "liczba", "mediana")
        czyszczenie.obsluz_outliery(self.dane, "liczba", "usuń wiersze")
        self.assertEqual(int(self.dane["liczba"].isna().sum()), 1)
        self.assertEqual(len(self.dane), 5)

    def test_regula_zakresu(self):
        dane = pd.DataFrame({"wiek": [20, -5, 30, 200, None], "inne": [1, 2, 3, 4, 5]})
        maska = czyszczenie.maska_poza_zakresem(dane, "wiek", 0, 120)
        self.assertEqual(maska.tolist(), [False, True, False, True, False])
        nowe, ile = czyszczenie.obsluz_poza_zakresem(dane, "wiek", 0, 120, "zamień na brak")
        self.assertEqual(ile, 2)
        self.assertTrue(nowe["inne"].equals(dane["inne"]))  # inne kolumny bez zmian
        with self.assertRaises(BladDanych):
            czyszczenie.maska_poza_zakresem(dane, "wiek", 100, 0)

    def test_outliery_iqr(self):
        dane = pd.DataFrame({"v": [10, 11, 12, 13, 12, 11, 100]})
        self.assertEqual(czyszczenie.granice_iqr(dane, "v"), (8.75, 14.75))
        oznaczone, ile = czyszczenie.obsluz_outliery(dane, "v", "oznacz")
        self.assertEqual((ile, oznaczone["v_outlier"].sum()), (1, 1))
        przyciete, _ = czyszczenie.obsluz_outliery(dane, "v", "przytnij")
        self.assertEqual(przyciete["v"].max(), 14.75)
        stala = pd.DataFrame({"s": [5, 5, 5, 5]})
        self.assertFalse(czyszczenie.maska_outlierow(stala, "s").any())


class TestSesji(unittest.TestCase):
    def test_log_reset_i_dane_surowe(self):
        sesja = SesjaDanych(pd.DataFrame({"v": [1.0, 1.0, None, 50.0]}))
        sesja.usun_duplikaty()
        sesja.obsluz_braki("v", "mediana")           # brak -> mediana(1, 50) = 25.5
        wykryte = sesja.sprawdz_zakres("v", 0, 10)  # poza zakresem: 25.5 i 50
        self.assertEqual(wykryte, 2)
        self.assertEqual(sesja.current["v"].max(), 50.0)  # sprawdzenie niczego nie zmienia

        raport = sesja.raport_zmian()
        self.assertEqual(raport["rekordy_przed"].tolist(), [4, 3, 3])
        self.assertEqual(raport["rekordy_po"].tolist(), [3, 3, 3])
        self.assertEqual(len(sesja.raw), 4)  # dane surowe nietknięte

        sesja.reset()
        self.assertTrue(sesja.current.equals(sesja.raw))


if __name__ == "__main__":
    unittest.main()
