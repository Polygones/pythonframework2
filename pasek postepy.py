#!/usr/bin/env python3
"""
Narzędzie: Pasek postępu (progress bar)
Wersja: Python 3.13 (tylko stdlib)
Autor: asystent
Opis: Elastyczny pasek postępu do pętli, obsługujący:
      - automatyczne dostosowanie do szerokości terminala
      - procenty, ETA, liczbę iteracji na sekundę (it/s)
      - czas, który upłynął
      - własną wiadomość/prefix
      - możliwość ręcznej aktualizacji (update) i zakończenia (finish)
"""

import sys
import time
import shutil
import math
from typing import Optional, Union


class ProgressBar:
    """
    Klasa reprezentująca pasek postępu wypisywany na stderr (domyślnie).
    Nie wymaga instalowania żadnych zewnętrznych bibliotek.

    Użycie:
        pb = ProgressBar(total=100, desc="Przetwarzanie")
        for i in range(100):
            # symulacja pracy
            time.sleep(0.02)
            pb.update(i + 1)
        pb.finish()   # opcjonalne, aby dodać nową linię

    Parametry:
        total       : liczba wszystkich iteracji (int lub None dla nieznanej)
        desc        : opis wyświetlany przed paskiem (str)
        width       : szerokość paska w znakach (int, domyślnie auto)
        bar_length  : długość samego paska postępu w znakach (int, domyślnie auto)
        unit        : jednostka po liczbie (np. "it", "plików")
        colour      : ignorowane (brak kolorów – czysty terminal)
        file        : strumień wyjściowy (domyślnie sys.stderr)
        leave       : czy zostawić ślad po ukończeniu (True/False, domyślnie True)
        ncols       : liczba kolumn terminala (domyślnie auto z shutil)
        mininterval : minimalny odstęp czasu między odrysowaniami (float, domyślnie 0.1s)
    """

    def __init__(
        self,
        total: Optional[int] = None,
        desc: str = "",
        width: Optional[int] = None,
        bar_length: Optional[int] = None,
        unit: str = "it",
        file=sys.stderr,
        leave: bool = True,
        ncols: Optional[int] = None,
        mininterval: float = 0.1,
    ):
        self.total = total
        self.desc = desc
        self.unit = unit
        self.file = file
        self.leave = leave
        self.mininterval = mininterval

        # Szerokość terminala
        if ncols is not None:
            self.ncols = ncols
        else:
            try:
                self.ncols = shutil.get_terminal_size().columns
            except (AttributeError, ValueError, OSError):
                self.ncols = 80  # fallback

        # Długość paska
        if bar_length is not None:
            self.bar_len = bar_length
        else:
            # Automatyczna długość: cała szerokość minus metadane (ok. 35 znaków)
            reserved = 35 + len(desc) + len(unit)
            self.bar_len = max(10, self.ncols - reserved)
            if width is not None:
                # width oznacza całą szerokość widgetu (nadpisuje bar_len?)
                self.bar_len = max(10, width - reserved)

        # Wewnętrzny stan
        self.n = 0
        self.start_time = time.time()
        self.last_print_time = self.start_time
        self.last_print_n = 0
        self.finished = False

    def _format_time(self, seconds: float) -> str:
        """Zwraca czytelny format czasu (np. 1:23:45)."""
        if seconds < 0:
            return "--:--"
        seconds = int(seconds)
        m, s = divmod(seconds, 60)
        h, m = divmod(m, 60)
        if h > 0:
            return f"{h}:{m:02d}:{s:02d}"
        else:
            return f"{m:02d}:{s:02d}"

    def _format_speed(self, it_per_sec: float) -> str:
        """Ładne wyświetlanie prędkości."""
        if it_per_sec >= 1:
            return f"{it_per_sec:.1f}it/s"
        elif it_per_sec > 0:
            sec_per_it = 1.0 / it_per_sec
            return f"{sec_per_it:.1f}s/it"
        else:
            return "?it/s"

    def update(self, n: Optional[int] = None) -> None:
        """
        Aktualizuje pasek postępu do wartości n (lub zwiększa o 1).
        Wywołuj w pętli.
        """
        if self.finished:
            return

        if n is not None:
            self.n = n
        else:
            self.n += 1

        now = time.time()
        elapsed = now - self.start_time

        # Ograniczenie częstotliwości odświeżania (mininterval)
        if now - self.last_print_time < self.mininterval and self.n < (self.total or float('inf')):
            return

        self.last_print_time = now
        # Obliczenia procentów i ETA tylko gdy znamy total
        if self.total and self.total > 0:
            frac = min(self.n / self.total, 1.0)
            percent = frac * 100
            # ETA na podstawie średniej prędkości od początku
            if self.n > 0:
                speed = self.n / elapsed if elapsed > 0 else 0
                eta = (self.total - self.n) / speed if speed > 0 else 0
            else:
                eta = 0
            eta_str = self._format_time(eta)
        else:
            frac = 0.0
            percent = -1
            eta_str = "--:--"
            speed = self.n / elapsed if elapsed > 0 else 0

        # Rysowanie paska
        filled_len = int(self.bar_len * frac) if self.total else 0
        bar = "█" * filled_len + "░" * (self.bar_len - filled_len)

        # Prędkość (it/s) na podstawie ostatniego interwału, by była bardziej responsywna
        dt = now - self.last_print_n_time if hasattr(self, 'last_print_n_time') else 0
        if dt > 0 and self.n > self.last_print_n:
            recent_speed = (self.n - self.last_print_n) / dt
        else:
            # fallback: średnia od początku
            recent_speed = self.n / elapsed if elapsed > 0 else 0

        self.last_print_n_time = now
        self.last_print_n = self.n
        speed_str = self._format_speed(recent_speed)

        # Kompozycja linii
        if self.total and self.total > 0:
            line = f"\r{self.desc} |{bar}| {percent:5.1f}% {self.n}/{self.total} [{self._format_time(elapsed)}<{eta_str}, {speed_str}]"
        else:
            line = f"\r{self.desc} |{bar}| {self.n} {self.unit} [{self._format_time(elapsed)}, {speed_str}]"

        # Przycinanie do szerokości terminala (unikaj zawijania)
        if len(line) > self.ncols:
            line = line[:self.ncols - 1] + "…"
        else:
            line = line.ljust(self.ncols - 1)

        # Wypisz i opróżnij bufor
        self.file.write(line + "\r")
        self.file.flush()

    def finish(self) -> None:
        """Kończy pasek postępu – przechodzi do nowej linii (jeśli leave)."""
        if not self.finished:
            self.finished = True
            if self.leave:
                self.file.write("\n")
                self.file.flush()
            else:
                # Czyścimy linię
                self.file.write("\r" + " " * self.ncols + "\r")
                self.file.flush()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.finish()
        return False


# Przykład użycia
if __name__ == "__main__":
    import random

    print("Demonstracja paska postępu (Python 3.13, tylko stdlib):")
    total_files = 150
    with ProgressBar(total=total_files, desc="Kopiowanie plików", unit="plików") as pb:
        for i in range(total_files):
            # Symulacja pracy o różnym czasie
            time.sleep(random.uniform(0.01, 0.05))
            pb.update(i + 1)

    # Przykład bez znanej liczby
    print("\nNieznana liczba iteracji:")
    pb2 = ProgressBar(total=None, desc="Skanowanie", unit="obiektów")
    for i in range(50):
        time.sleep(0.04)
        pb2.update(i + 1)
    pb2.finish()