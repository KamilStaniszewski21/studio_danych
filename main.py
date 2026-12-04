"""Punkt startowy programu. Uruchom: python main.py"""

import tkinter as tk

from gui import Aplikacja


def main() -> None:
    okno = tk.Tk()
    Aplikacja(okno)
    okno.mainloop()


if __name__ == "__main__":
    main()
