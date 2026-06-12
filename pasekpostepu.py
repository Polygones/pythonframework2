#!/usr/bin/env python3
"""
Pasek postępu TYLKO WYGLĄDOWY
- brak ETA, prędkości, liczników
- czyści linię po zakończeniu (opcjonalnie)
- automatyczna szerokość terminala lub stała
Python 3.13, tylko stdlib
"""

import sys
import shutil
from typing import Optional


class VisualProgressBar:
    def __init__(
        self,
        total: int = 100,
        desc: str = "",
        width: Optional[int] = None,       # całkowita szerokość widgetu
        bar_char: str = "█",
        empty_char: str = "░",
        show_percent: bool = True,
        leave: bool = True,                # czy zostawić pełny pasek na końcu
        file=sys.stderr,
    ):
        self.total = total
        self.desc = desc
        self.bar_char = bar_char
        self.empty_char = empty_char
        self.show_percent = show_percent
        self.leave = leave
        self.file = file
        self.n = 0

        # szerokość terminala (gdy brak podanej, dopasuj automatycznie)
        if width is not None:
            self.width = width
        else:
            try:
                self.width = shutil.get_terminal_size().columns
            except (AttributeError, ValueError, OSError):
                self.width = 80

        # Długość samego paska (bez opisu i procenta)
        reserved = len(desc) + 5  # margines na spacje i ewentualne | i %
        if show_percent:
            reserved += 5  # " 100%" to 5 znaków
        self.bar_length = max(5, self.width - reserved)

    def update(self, n: Optional[int] = None) -> None:
        """Zaktualizuj pasek do wartości n (lub zwiększ o 1)."""
        if n is not None:
            self.n = n
        else:
            self.n += 1

        frac = min(self.n / self.total, 1.0)
        filled = int(self.bar_length * frac)
        bar = self.bar_char * filled + self.empty_char * (self.bar_length - filled)

        if self.show_percent:
            percent = f"{frac*100:3.0f}%"
            line = f"\r{self.desc} |{bar}| {percent}"
        else:
            line = f"\r{self.desc} |{bar}|"

        # dopełnij spacjami, by nadpisać ewentualne pozostałości z poprzedniej linii
        line = line.ljust(self.width)[:self.width]
        self.file.write(line)
        self.file.flush()

    def finish(self) -> None:
        """Zakończ pasek i przejdź do nowej linii (lub wyczyść)."""
        if self.leave:
            self.file.write("\n")
        else:
            self.file.write("\r" + " " * self.width + "\r")
        self.file.flush()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.finish()


# Przykład użycia
if __name__ == "__main__":
    import time

    print("Prosty pasek wizualny (tylko wygląd):")
    with VisualProgressBar(total=80, desc="Ładowanie", show_percent=True) as pb:
        for i in range(80):
            time.sleep(0.02)   # symulacja pracy
            pb.update(i + 1)

    # Bez procentów, czystszy wygląd
    print("\nBez procentów:")
    with VisualProgressBar(total=50, desc="Pobieranie", show_percent=False) as pb:
        for i in range(50):
            time.sleep(0.03)
            pb.update()