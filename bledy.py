"""Wspólny błąd programu.

Każdy przewidziany problem (zły plik, zła kolumna, złe parametry)
zgłaszamy jako BladDanych. GUI łapie go w jednym miejscu
i pokazuje jego treść użytkownikowi.
"""


class BladDanych(Exception):
    """Przewidziany błąd z komunikatem dla użytkownika."""
