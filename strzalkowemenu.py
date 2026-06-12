#!/usr/bin/env python3
"""
Menu wyboru ze strzałkami (Arrow Menu)
Python 3.13 – tylko biblioteka standardowa.
Obsługa:
  - strzałki góra/dół → zmiana zaznaczenia
  - Enter → wybór
  - Esc / q → wyjście bez wyboru
  - podświetlenie aktywnej opcji (ANSI reverse video)
  - ukrywanie kursora podczas działania
  - dostosowuje się do terminala Unix i Windows
"""

import sys
import os

# ----------------------------------------------------------------------
# Cross-platform pobieranie pojedynczego znaku (bez echo)
# ----------------------------------------------------------------------
try:
    import msvcrt  # Windows
    def _getch() -> str:
        """Czyta jeden znak na Windows (zwraca string)."""
        ch = msvcrt.getch()
        # Obsługa klawiszy specjalnych – poprzedzone \xe0 lub \x00
        if ch in (b'\xe0', b'\x00'):
            ch2 = msvcrt.getch()
            return '\x00' + ch2.decode('cp1252')  # zwracamy dwubajtowy ciąg
        return ch.decode('cp1252', errors='replace')

    def _set_raw():
        pass  # Windows nie potrzebuje zmiany trybu
    def _restore_raw():
        pass

except ImportError:
    import tty
    import termios

    _original_settings = None

    def _getch() -> str:
        """Czyta jeden znak na Unix (raw mode)."""
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch == '\x1b':  # sekwencja escape (np. strzałki)
                # odczytaj pozostałe dwa znaki (może być więcej, ale dla strzałek wystarczą)
                ch += sys.stdin.read(2)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
        return ch

    def _set_raw():
        global _original_settings
        fd = sys.stdin.fileno()
        _original_settings = termios.tcgetattr(fd)
        tty.setraw(fd)

    def _restore_raw():
        if _original_settings is not None:
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, _original_settings)


# ----------------------------------------------------------------------
# Definicje klawiszy (wewnętrzne kody)
# ----------------------------------------------------------------------
KEY_UP = 'up'
KEY_DOWN = 'down'
KEY_ENTER = '\r'      # Enter
KEY_ESC = '\x1b'
KEY_Q = 'q'

# Mapowanie na windows (kody z msvcrt)
_WIN_ARROW_MAP = {
    '\x00H': KEY_UP,
    '\x00P': KEY_DOWN,
}
_WIN_ENTER = '\r'   # msvcrt zwraca '\r' po Enter
_WIN_ESC = '\x1b'
_WIN_Q = 'q'

def _parse_key(key: str) -> str:
    """Zamienia wczytany string na znormalizowany klawisz."""
    if key == _WIN_ENTER or key == '\n':
        return KEY_ENTER
    if key == _WIN_ESC:
        return KEY_ESC
    if key == _WIN_Q:
        return KEY_Q
    # Unix strzałki: \x1b[A, \x1b[B
    if key.startswith('\x1b['):
        arrow_code = key[2]
        if arrow_code == 'A':
            return KEY_UP
        if arrow_code == 'B':
            return KEY_DOWN
    # Windows strzałki: dwubajtowe sekwencje
    if key.startswith('\x00'):
        return _WIN_ARROW_MAP.get(key, key)
    return key  # inny znak – nieobsługiwany


# ----------------------------------------------------------------------
# Główna klasa menu
# ----------------------------------------------------------------------
class ArrowMenu:
    """
    Menu wyboru w konsoli obsługiwane strzałkami.

    Parametry:
        options      – lista opcji (stringów)
        title        – opcjonalny tytuł wyświetlany nad menu
        prompt       – podpowiedź pod menu
        default_index – początkowo zaznaczona opcja (domyślnie 0)
        file         – strumień wyjściowy (domyślnie sys.stdout)

    Użycie:
        menu = ArrowMenu(["Opcja A", "Opcja B", "Opcja C"], title="Wybierz:")
        wybor = menu.run()
        if wybor is not None:
            print(f"Wybrano: {wybor}")
        else:
            print("Anulowano")
    """

    def __init__(
        self,
        options: list[str],
        title: str = "",
        prompt: str = "Użyj strzałek, Enter – wybierz, Esc – wyjdź",
        default_index: int = 0,
        file=sys.stdout,
    ):
        if not options:
            raise ValueError("Lista opcji nie może być pusta")
        self.options = options
        self.title = title
        self.prompt = prompt
        self.selected = default_index % len(options)
        self.file = file
        self._lines_printed = 0

    def _move_cursor_up(self, n: int) -> None:
        """Przesuwa kursor o n linii w górę."""
        if n > 0:
            self.file.write(f"\033[{n}A")

    def _clear_to_bottom(self) -> None:
        """Czyści od kursora do końca ekranu."""
        self.file.write("\033[J")

    def _hide_cursor(self) -> None:
        self.file.write("\033[?25l")

    def _show_cursor(self) -> None:
        self.file.write("\033[?25h")
        self.file.flush()

    def _draw(self) -> None:
        """Rysuje całe menu. Zakłada, że kursor jest w odpowiednim miejscu."""
        lines = []
        if self.title:
            lines.append(self.title)
        for i, opt in enumerate(self.options):
            prefix = "  " if i != self.selected else "❯ "  # wskaźnik dla aktywnej
            line = f"{prefix}{opt}"
            if i == self.selected:
                # Podświetlenie całej linii – reverse video
                line = f"\033[7m{line}\033[0m"
            lines.append(line)
        if self.prompt:
            lines.append("")  # pusta linia
            lines.append(self.prompt)

        output = "\n".join(lines)
        self.file.write(output)
        self._lines_printed = len(lines)
        # Nie dodajemy \n na końcu, żeby nie przesuwać kursora poza obszar
        self.file.flush()

    def run(self) -> int | None:
        """
        Uruchamia interaktywne menu. Zwraca indeks wybranej opcji lub None
        (gdy użytkownik naciśnie Esc / q).
        """
        try:
            _set_raw()
            self._hide_cursor()

            # Rysujemy menu po raz pierwszy
            self._draw()

            while True:
                key = _getch()
                action = _parse_key(key)

                if action == KEY_UP:
                    self.selected = (self.selected - 1) % len(self.options)
                elif action == KEY_DOWN:
                    self.selected = (self.selected + 1) % len(self.options)
                elif action == KEY_ENTER:
                    return self.selected
                elif action == KEY_ESC or action == KEY_Q:
                    return None
                else:
                    # Nieznany klawisz – nic nie rób
                    continue

                # Po zmianie zaznaczenia odśwież menu
                # Przesuwamy kursor o tyle linii, ile wcześniej wydrukowaliśmy
                self._move_cursor_up(self._lines_printed)
                self._clear_to_bottom()
                self._draw()

        finally:
            # Przywróć normalne ustawienia terminala
            self._show_cursor()
            _restore_raw()
            # Opcjonalnie: jeśli użytkownik przerwał, dopisz znak nowej linii
            if sys.stdin.isatty():
                self.file.write("\n")


# ----------------------------------------------------------------------
# Przykład użycia
# ----------------------------------------------------------------------
if __name__ == "__main__":
    opcje = ["Utwórz nowy plik", "Otwórz istniejący", "Zapisz", "Zakończ"]
    menu = ArrowMenu(opcje, title="=== MENU GŁÓWNE ===", prompt="→ Wybierz opcję")

    wybor = menu.run()
    if wybor is not None:
        print(f"Wybrano opcję nr {wybor}: {opcje[wybor]}")
    else:
        print("Wyjście bez wyboru.")