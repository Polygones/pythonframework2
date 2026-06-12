#!/usr/bin/env python3
"""
Okna/dialogi ASCII (Python 3.13, tylko stdlib)

Funkcje:
  msgbox(tekst, title)   – okno informacyjne (Enter – OK, Esc – zamknij)
  yesno(pytanie, title)  – okno Tak/Nie (strzałki/Tab – zmiana, Enter – wybierz, Esc – anuluj)
  inputbox(prompt, title) – pole tekstowe (Enter – zatwierdź, Esc – anuluj, obsługa Backspace)

Domyślna ramka: ASCII (+-|). Można zmienić border_style na 'single' lub 'double' (Unicode).
"""

import sys
import os
import shutil
from typing import Optional, Dict, List

# ═══════════════════════════════════════════════════════════════════════════════
# Obsługa terminala (cross‑platform raw input)
# ═══════════════════════════════════════════════════════════════════════════════
try:
    import msvcrt  # Windows

    def _getch() -> str:
        ch = msvcrt.getch()
        if ch in (b'\xe0', b'\x00'):          # klawisze funkcyjne
            ch2 = msvcrt.getch()
            return '\x00' + ch2.decode('cp1252', errors='replace')
        if ch == b'\r':
            return '\r'
        return ch.decode('cp1252', errors='replace')

    def _set_raw(): pass
    def _restore_raw(): pass

except ImportError:
    import tty
    import termios

    _saved_attrs = None

    def _getch() -> str:
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch == '\x1b':          # sekwencje ESC (strzałki itp.)
                ch += sys.stdin.read(2)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
        return ch

    def _set_raw():
        global _saved_attrs
        fd = sys.stdin.fileno()
        _saved_attrs = termios.tcgetattr(fd)
        tty.setraw(fd)

    def _restore_raw():
        global _saved_attrs
        if _saved_attrs is not None:
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, _saved_attrs)

# ═══════════════════════════════════════════════════════════════════════════════
# Kody klawiszy (znormalizowane)
# ═══════════════════════════════════════════════════════════════════════════════
KEY_ENTER = '\r'
KEY_ESC = '\x1b'
KEY_TAB = '\t'
KEY_BACKSPACE1 = '\x7f'   # Unix
KEY_BACKSPACE2 = '\x08'   # Windows / Ctrl+H
KEY_UP = 'up'
KEY_DOWN = 'down'
KEY_LEFT = 'left'
KEY_RIGHT = 'right'

def _parse_key(key: str) -> str:
    """Zamienia surowy ciąg znaków na znormalizowany klawisz."""
    if key in (KEY_ENTER, '\n'):
        return KEY_ENTER
    if key == KEY_ESC:
        return KEY_ESC
    if key == KEY_TAB:
        return KEY_TAB
    if key in (KEY_BACKSPACE1, KEY_BACKSPACE2):
        return 'backspace'
    # Unix strzałki
    if key == '\x1b[A':
        return KEY_UP
    if key == '\x1b[B':
        return KEY_DOWN
    if key == '\x1b[C':
        return KEY_RIGHT
    if key == '\x1b[D':
        return KEY_LEFT
    # Windows strzałki (dwubajtowe)
    if key.startswith('\x00'):
        arrow_map = {'H': KEY_UP, 'P': KEY_DOWN, 'K': KEY_LEFT, 'M': KEY_RIGHT}
        return arrow_map.get(key[1], key)
    return key  # zwykły znak (np. litera)

# ═══════════════════════════════════════════════════════════════════════════════
# Ramki (ASCII / Unicode)
# ═══════════════════════════════════════════════════════════════════════════════
BORDERS = {
    'ascii': {
        'top_left': '+', 'top_mid': '+', 'top_right': '+',
        'mid_left': '+', 'mid_mid': '+', 'mid_right': '+',
        'bottom_left': '+', 'bottom_mid': '+', 'bottom_right': '+',
        'left': '|', 'right': '|', 'horizontal': '-', 'vertical': '|',
    },
    'single': {
        'top_left': '┌', 'top_mid': '┬', 'top_right': '┐',
        'mid_left': '├', 'mid_mid': '┼', 'mid_right': '┤',
        'bottom_left': '└', 'bottom_mid': '┴', 'bottom_right': '┘',
        'left': '│', 'right': '│', 'horizontal': '─', 'vertical': '│',
    },
    'double': {
        'top_left': '╔', 'top_mid': '╦', 'top_right': '╗',
        'mid_left': '╠', 'mid_mid': '╬', 'mid_right': '╣',
        'bottom_left': '╚', 'bottom_mid': '╩', 'bottom_right': '╝',
        'left': '║', 'right': '║', 'horizontal': '═', 'vertical': '║',
    },
}

# ═══════════════════════════════════════════════════════════════════════════════
# Klasa dialogów
# ═══════════════════════════════════════════════════════════════════════════════
class Dialog:
    """Okna dialogowe w terminalu z ramkami ASCII."""

    def __init__(self, border_style: str = 'ascii'):
        self.border = BORDERS.get(border_style, BORDERS['ascii'])

    # ── Rysowanie ramki ───────────────────────────────────────────────────────
    def _make_frame(self, width: int, height: int, title: str = "") -> List[str]:
        """Tworzy listę linii ramki (bez zawartości). height = liczba linii wewnątrz."""
        b = self.border
        total_height = height + 2  # + góra/dół
        lines = []

        # Górna krawędź z opcjonalnym tytułem
        if title:
            title_str = f" {title} "
            # Umieść tytuł w środku górnej krawędzi (max szerokość)
            available = width - 2  # bez lewego i prawego rogu
            if len(title_str) <= available:
                left_dashes = (available - len(title_str)) // 2
                right_dashes = available - len(title_str) - left_dashes
                top = (b['top_left'] + b['horizontal'] * left_dashes +
                       title_str + b['horizontal'] * right_dashes + b['top_right'])
            else:
                # Tytuł za długi – obetnij
                top = b['top_left'] + title_str[:available] + b['top_right']
        else:
            top = b['top_left'] + b['horizontal'] * (width - 2) + b['top_right']

        lines.append(top)

        # Linie wewnętrzne (zostaną wypełnione później)
        for _ in range(height):
            lines.append(b['left'] + ' ' * (width - 2) + b['right'])

        # Dolna krawędź
        bottom = b['bottom_left'] + b['horizontal'] * (width - 2) + b['bottom_right']
        lines.append(bottom)

        return lines

    # ── Wyśrodkowanie na ekranie ──────────────────────────────────────────────
    def _center(self, dialog_width: int, dialog_height: int):
        """Zwraca współrzędne (row, col) lewego górnego rogu dialogu."""
        term = shutil.get_terminal_size()
        col = (term.columns - dialog_width) // 2
        row = (term.lines - dialog_height) // 2 - 1
        if row < 0:
            row = 0
        return row, col

    # ── Klawisz z pętli wewnątrz dialogu ─────────────────────────────────────
    def _wait_key(self):
        """Czeka na naciśnięcie klawisza i zwraca znormalizowany."""
        while True:
            key = _getch()
            return _parse_key(key)

    # ── MsgBox ───────────────────────────────────────────────────────────────
    def msgbox(self, message: str, title: str = "", ok_text: str = "OK") -> bool:
        """
        Wyświetla okno informacyjne z przyciskiem OK.
        Zwraca True po Enter, False po Esc.
        """
        msg_lines = message.split('\n')
        btn = f"[ {ok_text} ]"
        # Szerokość: max długość linii + 4 (padding 2 z każdej strony) ale też szerokość przycisku
        content_width = max(len(l) for l in msg_lines)
        btn_width = len(btn)
        inner_width = max(content_width, btn_width) + 4  # 2 spacje z lewej, 2 z prawej
        width = inner_width + 2  # + lewa/prawa krawędź
        height = len(msg_lines) + 1  # wiersze wiadomości + odstęp + przycisk

        row0, col0 = self._center(width, height + 2)  # +2 ramki

        # Ukryj kursor
        sys.stdout.write("\033[?25l")
        sys.stdout.flush()

        try:
            # Narysuj dialog
            frame = self._make_frame(width, height, title)
            # Wypełnij wiadomościami
            for i, line in enumerate(msg_lines):
                # Wyśrodkuj wiadomość w polu
                pad_left = max(0, (inner_width - len(line)) // 2)
                pad_right = inner_width - len(line) - pad_left
                frame[i+1] = (self.border['left'] + ' ' + ' ' * pad_left +
                              line + ' ' * pad_right + ' ' + self.border['right'])

            # Przycisk – wyśrodkowany w ostatnim wierszu
            btn_left_pad = max(0, (inner_width - btn_width) // 2)
            btn_right_pad = inner_width - btn_width - btn_left_pad
            btn_line = (self.border['left'] + ' ' + ' ' * btn_left_pad +
                        f"\033[7m{btn}\033[0m" + ' ' * btn_right_pad + ' ' + self.border['right'])
            frame[-2] = btn_line  # przedostatnia linia (ostatnia to dolna ramka)

            # Narysuj
            sys.stdout.write(f"\033[{row0};{col0}H")  # ustaw kursor
            sys.stdout.write('\n'.join(frame))
            sys.stdout.flush()

            # Czekaj na klawisz
            while True:
                key = self._wait_key()
                if key == KEY_ENTER:
                    return True
                elif key == KEY_ESC:
                    return False
        finally:
            # Wyczyść obszar dialogu (opcjonalnie – tutaj tylko wracamy do normalnego trybu)
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write('\n'.join(' ' * width for _ in range(height+2)))
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write("\033[?25h")  # pokaż kursor
            sys.stdout.flush()

    # ── YesNo ─────────────────────────────────────────────────────────────────
    def yesno(self, question: str, title: str = "",
              yes_text: str = "Tak", no_text: str = "Nie") -> Optional[bool]:
        """
        Okno Tak/Nie z dwoma przyciskami.
        Strzałki lewo/prawo lub Tab – zmiana zaznaczenia, Enter – wybór, Esc – anuluj.
        Zwraca True/False lub None (Esc).
        """
        lines_q = question.split('\n')
        btn_yes = f"[ {yes_text} ]"
        btn_no = f"[ {no_text} ]"
        btn_width = len(btn_yes) + len(btn_no) + 2  # odstęp między przyciskami
        content_width = max(len(l) for l in lines_q)
        inner_width = max(content_width, btn_width) + 4
        width = inner_width + 2
        height = len(lines_q) + 1  # wiadomość + linia przycisków

        row0, col0 = self._center(width, height + 2)

        sys.stdout.write("\033[?25l"); sys.stdout.flush()

        selected = 0  # 0 -> Tak, 1 -> Nie
        try:
            frame = self._make_frame(width, height, title)
            # Wypełnij wiadomości
            for i, line in enumerate(lines_q):
                pad_left = max(0, (inner_width - len(line)) // 2)
                pad_right = inner_width - len(line) - pad_left
                frame[i+1] = (self.border['left'] + ' ' + ' ' * pad_left +
                              line + ' ' * pad_right + ' ' + self.border['right'])

            # Pozycja linii przycisków w ramce (indeks)
            btn_line_idx = len(lines_q) + 1

            def _draw_buttons(sel):
                """Zwraca wiersz z przyciskami, z podświetleniem wybranego."""
                # Wyśrodkuj oba przyciski
                if sel == 0:
                    b1 = f"\033[7m{btn_yes}\033[0m"
                    b2 = btn_no
                else:
                    b1 = btn_yes
                    b2 = f"\033[7m{btn_no}\033[0m"
                buttons_row = f"{b1}  {b2}"
                # Wyśrodkuj w polu
                pad_left = max(0, (inner_width - len(buttons_row)) // 2)
                pad_right = inner_width - len(buttons_row) - pad_left
                return (self.border['left'] + ' ' + ' ' * pad_left +
                        buttons_row + ' ' * pad_right + ' ' + self.border['right'])

            frame[btn_line_idx] = _draw_buttons(selected)

            # Narysuj
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write('\n'.join(frame))
            sys.stdout.flush()

            # Interakcja
            while True:
                key = self._wait_key()
                if key == KEY_ENTER:
                    return selected == 0   # True jeśli wybrano Tak
                elif key == KEY_ESC:
                    return None
                elif key in (KEY_LEFT, KEY_TAB):
                    selected = (selected - 1) % 2
                    # Przerysuj linię przycisków
                    sys.stdout.write(f"\033[{row0 + btn_line_idx};{col0}H")
                    sys.stdout.write(_draw_buttons(selected))
                    sys.stdout.flush()
                elif key == KEY_RIGHT:
                    selected = (selected + 1) % 2
                    sys.stdout.write(f"\033[{row0 + btn_line_idx};{col0}H")
                    sys.stdout.write(_draw_buttons(selected))
                    sys.stdout.flush()
        finally:
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write('\n'.join(' ' * width for _ in range(height+2)))
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write("\033[?25h")
            sys.stdout.flush()

    # ── InputBox ─────────────────────────────────────────────────────────────
    def inputbox(self, prompt: str, title: str = "",
                 default: str = "", password: bool = False) -> Optional[str]:
        """
        Pole tekstowe. Zwraca wprowadzony tekst lub None (Esc).
        Enter – zatwierdzenie, Backspace – kasowanie znaku, Esc – anuluj.
        """
        # Wymiary
        prompt_lines = prompt.split('\n') if prompt else []
        input_width = max(len(default), 20) + 4  # minimalna szerokość pola
        inner_width = max(input_width, max((len(l) for l in prompt_lines), default=0)) + 4
        width = inner_width + 2
        # Wysokość: linie promptu + linia z polem + pusta linia
        height = len(prompt_lines) + 1

        row0, col0 = self._center(width, height + 2)

        sys.stdout.write("\033[?25l"); sys.stdout.flush()

        try:
            frame = self._make_frame(width, height, title)
            # Wypełnij prompt
            for i, line in enumerate(prompt_lines):
                pad_left = max(0, (inner_width - len(line)) // 2)
                pad_right = inner_width - len(line) - pad_left
                frame[i+1] = (self.border['left'] + ' ' + ' ' * pad_left +
                              line + ' ' * pad_right + ' ' + self.border['right'])

            # Pole inputu – linia zaraz po ostatniej linii promptu
            field_line_idx = len(prompt_lines) + 1
            # Rysujemy pustą ramkę na początek
            frame[field_line_idx] = (self.border['left'] + ' ' +
                                     ' ' * (inner_width) +  # bez paddingu? Nie, damy padding 1
                                     ' ' + self.border['right'])

            # Narysuj dialog
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write('\n'.join(frame))
            sys.stdout.flush()

            # Ustaw kursor w polu tekstowym
            input_start_col = col0 + 2  # za lewą krawędzią + spacja
            input_end_col = col0 + width - 2
            max_input_len = input_end_col - input_start_col
            text = list(default)  # bufor znaków
            cursor_pos = len(text)  # pozycja kursora w tekście (indeks)

            def _redraw_field():
                """Odświeża linię pola tekstowego."""
                display = ''.join(text)
                if password:
                    display = '*' * len(text)
                # Obetnij do max szerokości (zostaw miejsce na kursor)
                if len(display) > max_input_len:
                    display = display[:max_input_len]
                # Narysuj linię
                sys.stdout.write(f"\033[{row0 + field_line_idx};{col0}H")
                line = (self.border['left'] + ' ' + display.ljust(max_input_len) + ' ' + self.border['right'])
                sys.stdout.write(line)
                # Ustaw kursor w odpowiednim miejscu
                cursor_x = input_start_col + min(cursor_pos, max_input_len)
                sys.stdout.write(f"\033[{row0 + field_line_idx};{cursor_x}H")
                sys.stdout.flush()

            _redraw_field()

            # Pętla edycji
            while True:
                key = self._wait_key()
                if key == KEY_ENTER:
                    return ''.join(text)
                elif key == KEY_ESC:
                    return None
                elif key == 'backspace':
                    if cursor_pos > 0:
                        del text[cursor_pos - 1]
                        cursor_pos -= 1
                        _redraw_field()
                elif len(key) == 1 and key.isprintable():  # zwykły znak
                    if len(text) < max_input_len:
                        text.insert(cursor_pos, key)
                        cursor_pos += 1
                        _redraw_field()
                elif key == KEY_LEFT:
                    cursor_pos = max(0, cursor_pos - 1)
                    _redraw_field()
                elif key == KEY_RIGHT:
                    cursor_pos = min(len(text), cursor_pos + 1)
                    _redraw_field()
                # Inne klawisze ignorujemy
        finally:
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write('\n'.join(' ' * width for _ in range(height+2)))
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write("\033[?25h")
            sys.stdout.flush()


# ═══════════════════════════════════════════════════════════════════════════════
# Wygodne funkcje
# ═══════════════════════════════════════════════════════════════════════════════
_dialog = Dialog()  # domyślna instancja z ramką ASCII

def msgbox(message: str, title: str = "", ok_text: str = "OK") -> bool:
    return _dialog.msgbox(message, title, ok_text)

def yesno(question: str, title: str = "",
          yes_text: str = "Tak", no_text: str = "Nie") -> Optional[bool]:
    return _dialog.yesno(question, title, yes_text, no_text)

def inputbox(prompt: str, title: str = "",
             default: str = "", password: bool = False) -> Optional[str]:
    return _dialog.inputbox(prompt, title, default, password)


# ═══════════════════════════════════════════════════════════════════════════════
# Przykład użycia
# ═══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    # 1. Message box
    msgbox("Witaj w narzędziu dialogowym!\nNaciśnij Enter lub Esc.", title="Powitanie")

    # 2. Yes/No
    if yesno("Czy lubisz Pythona 3.13?", title="Ankieta"):
        msgbox("Świetnie! Ja też.", title="Odpowiedź")
    else:
        msgbox("Może dasz mu szansę?", title="Odpowiedź")

    # 3. Input box
    imie = inputbox("Jak masz na imię?", title="Dane osobowe", default="Jan")
    if imie is not None:
        msgbox(f"Miło Cię poznać, {imie}!", title="Powitanie")
    else:
        msgbox("Anulowano wprowadzanie.", title="Info")