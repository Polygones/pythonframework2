#!/usr/bin/env python3
"""
terminal_toolkit.py – Framework narzędzi konsolowych (Python 3.13, tylko stdlib)

Zawiera:
  ✦ Menu strzałkowe (ArrowMenu)
  ✦ Okna dialogowe ASCII (msgbox, yesno, inputbox)
  ✦ Paski postępu (ProgressBar, VisualProgressBar)
  ✦ Generator tabel (Table, print_table)
  ✦ Kolory ANSI (Color, cprint)
  ✦ Menedżer konfiguracji JSON (Config)
  ✦ Kolorowy logger (get_logger)

Wszystkie komponenty są niezależne od siebie, można używać pojedynczo.
"""

import sys
import os
import time
import math
import json
import shutil
import logging
from pathlib import Path
from typing import Optional, Union, Dict, List, Any, Tuple

# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  1. Cross‑platform klawisze (używane przez ArrowMenu i Dialog)            ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

try:
    import msvcrt

    def _getch() -> str:
        ch = msvcrt.getch()
        if ch in (b'\xe0', b'\x00'):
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

    _original_attrs = None

    def _getch() -> str:
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch == '\x1b':
                ch += sys.stdin.read(2)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
        return ch

    def _set_raw():
        global _original_attrs
        fd = sys.stdin.fileno()
        _original_attrs = termios.tcgetattr(fd)
        tty.setraw(fd)

    def _restore_raw():
        global _original_attrs
        if _original_attrs is not None:
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, _original_attrs)


# Znormalizowane klawisze
KEY_ENTER = '\r'
KEY_ESC = '\x1b'
KEY_TAB = '\t'
KEY_UP = 'up'
KEY_DOWN = 'down'
KEY_LEFT = 'left'
KEY_RIGHT = 'right'
KEY_BACKSPACE = 'backspace'


def _parse_key(key: str) -> str:
    """Zamienia surowy odczyt na nazwę klawisza."""
    if key in (KEY_ENTER, '\n'):
        return KEY_ENTER
    if key == KEY_ESC:
        return KEY_ESC
    if key == KEY_TAB:
        return KEY_TAB
    if key in ('\x7f', '\x08'):
        return KEY_BACKSPACE
    # Strzałki Unix
    if key == '\x1b[A':
        return KEY_UP
    if key == '\x1b[B':
        return KEY_DOWN
    if key == '\x1b[C':
        return KEY_RIGHT
    if key == '\x1b[D':
        return KEY_LEFT
    # Strzałki Windows
    if key.startswith('\x00'):
        arrow_map = {'H': KEY_UP, 'P': KEY_DOWN, 'K': KEY_LEFT, 'M': KEY_RIGHT}
        return arrow_map.get(key[1], key)
    return key  # zwykły znak


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  2. Kolory ANSI                                                          ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

class Color:
    """Stałe i metody do kolorów ANSI."""
    RESET = "\033[0m"

    BOLD = "\033[1m"
    DIM = "\033[2m"
    ITALIC = "\033[3m"
    UNDERLINE = "\033[4m"
    BLINK = "\033[5m"
    REVERSE = "\033[7m"
    HIDDEN = "\033[8m"
    STRIKETHROUGH = "\033[9m"

    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"

    BRIGHT_BLACK = "\033[90m"
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"
    BRIGHT_WHITE = "\033[97m"

    BG_BLACK = "\033[40m"
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"
    BG_MAGENTA = "\033[45m"
    BG_CYAN = "\033[46m"
    BG_WHITE = "\033[47m"

    BG_BRIGHT_BLACK = "\033[100m"
    BG_BRIGHT_RED = "\033[101m"
    BG_BRIGHT_GREEN = "\033[102m"
    BG_BRIGHT_YELLOW = "\033[103m"
    BG_BRIGHT_BLUE = "\033[104m"
    BG_BRIGHT_MAGENTA = "\033[105m"
    BG_BRIGHT_CYAN = "\033[106m"
    BG_BRIGHT_WHITE = "\033[107m"

    @staticmethod
    def fg(color: Union[str, int, Tuple[int,int,int]]) -> str:
        if isinstance(color, str):
            mapping = {
                'black': Color.BLACK,
                'red': Color.RED,
                'green': Color.GREEN,
                'yellow': Color.YELLOW,
                'blue': Color.BLUE,
                'magenta': Color.MAGENTA,
                'cyan': Color.CYAN,
                'white': Color.WHITE,
                'bright_black': Color.BRIGHT_BLACK,
                'bright_red': Color.BRIGHT_RED,
                'bright_green': Color.BRIGHT_GREEN,
                'bright_yellow': Color.BRIGHT_YELLOW,
                'bright_blue': Color.BRIGHT_BLUE,
                'bright_magenta': Color.BRIGHT_MAGENTA,
                'bright_cyan': Color.BRIGHT_CYAN,
                'bright_white': Color.BRIGHT_WHITE,
            }
            return mapping.get(color, '')
        elif isinstance(color, int):
            if not (0 <= color <= 255):
                raise ValueError("Kolor 256: 0-255")
            return f"\033[38;5;{color}m"
        elif isinstance(color, tuple) and len(color) == 3:
            r, g, b = color
            return f"\033[38;2;{r};{g};{b}m"
        else:
            raise TypeError("Nieprawidłowy typ koloru")

    @staticmethod
    def bg(color: Union[str, int, Tuple[int,int,int]]) -> str:
        if isinstance(color, str):
            mapping = {
                'black': Color.BG_BLACK,
                'red': Color.BG_RED,
                'green': Color.BG_GREEN,
                'yellow': Color.BG_YELLOW,
                'blue': Color.BG_BLUE,
                'magenta': Color.BG_MAGENTA,
                'cyan': Color.BG_CYAN,
                'white': Color.BG_WHITE,
                'bright_black': Color.BG_BRIGHT_BLACK,
                'bright_red': Color.BG_BRIGHT_RED,
                'bright_green': Color.BG_BRIGHT_GREEN,
                'bright_yellow': Color.BG_BRIGHT_YELLOW,
                'bright_blue': Color.BG_BRIGHT_BLUE,
                'bright_magenta': Color.BG_BRIGHT_MAGENTA,
                'bright_cyan': Color.BG_BRIGHT_CYAN,
                'bright_white': Color.BG_BRIGHT_WHITE,
            }
            return mapping.get(color, '')
        elif isinstance(color, int):
            if not (0 <= color <= 255):
                raise ValueError("Kolor 256: 0-255")
            return f"\033[48;5;{color}m"
        elif isinstance(color, tuple) and len(color) == 3:
            r, g, b = color
            return f"\033[48;2;{r};{g};{b}m"
        else:
            raise TypeError("Nieprawidłowy typ koloru tła")

    @staticmethod
    def style(*styles: str) -> str:
        mapping = {
            'bold': Color.BOLD,
            'dim': Color.DIM,
            'italic': Color.ITALIC,
            'underline': Color.UNDERLINE,
            'blink': Color.BLINK,
            'reverse': Color.REVERSE,
            'hidden': Color.HIDDEN,
            'strikethrough': Color.STRIKETHROUGH,
        }
        return ''.join(mapping.get(s, '') for s in styles)

    @staticmethod
    def colorize(text: str, fg=None, bg=None, styles=None) -> str:
        prefix = ""
        if styles:
            if isinstance(styles, str):
                styles = [styles]
            prefix += Color.style(*styles)
        if fg:
            prefix += Color.fg(fg)
        if bg:
            prefix += Color.bg(bg)
        if not prefix:
            return text
        return f"{prefix}{text}{Color.RESET}"


def cprint(*args, sep=' ', end='\n', fg=None, bg=None, styles=None,
           file=sys.stdout, flush=False):
    text = sep.join(str(a) for a in args)
    print(Color.colorize(text, fg=fg, bg=bg, styles=styles),
          end=end, file=file, flush=flush)


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  3. Paski postępu                                                         ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

class ProgressBar:
    """Pełny pasek postępu (procent, ETA, prędkość)."""

    def __init__(self, total: Optional[int] = None, desc: str = "",
                 bar_length: Optional[int] = None, unit: str = "it",
                 file=sys.stderr, leave: bool = True,
                 ncols: Optional[int] = None, mininterval: float = 0.1):
        self.total = total
        self.desc = desc
        self.unit = unit
        self.file = file
        self.leave = leave
        self.mininterval = mininterval
        if ncols is not None:
            self.ncols = ncols
        else:
            try:
                self.ncols = shutil.get_terminal_size().columns
            except Exception:
                self.ncols = 80
        if bar_length is not None:
            self.bar_len = bar_length
        else:
            reserved = 35 + len(desc) + len(unit)
            self.bar_len = max(10, self.ncols - reserved)

        self.n = 0
        self.start_time = time.time()
        self.last_print_time = self.start_time
        self.last_print_n = 0
        self.finished = False

    def _format_time(self, seconds: float) -> str:
        if seconds < 0: return "--:--"
        m, s = divmod(int(seconds), 60)
        h, m = divmod(m, 60)
        if h > 0: return f"{h}:{m:02d}:{s:02d}"
        return f"{m:02d}:{s:02d}"

    def _format_speed(self, it_per_sec: float) -> str:
        if it_per_sec >= 1: return f"{it_per_sec:.1f}it/s"
        elif it_per_sec > 0: return f"{1.0/it_per_sec:.1f}s/it"
        else: return "?it/s"

    def update(self, n: Optional[int] = None) -> None:
        if self.finished: return
        self.n = n if n is not None else self.n + 1
        now = time.time()
        elapsed = now - self.start_time
        if now - self.last_print_time < self.mininterval and self.n < (self.total or float('inf')):
            return
        self.last_print_time = now
        if self.total and self.total > 0:
            frac = min(self.n / self.total, 1.0)
            percent = frac * 100
            speed = self.n / elapsed if elapsed > 0 else 0
            eta = (self.total - self.n) / speed if speed > 0 else 0
            eta_str = self._format_time(eta)
        else:
            frac = 0.0; percent = -1; eta_str = "--:--"
            speed = self.n / elapsed if elapsed > 0 else 0
        filled_len = int(self.bar_len * frac) if self.total else 0
        bar = "█" * filled_len + "░" * (self.bar_len - filled_len)
        dt = now - getattr(self, 'last_print_n_time', now)
        if dt > 0 and self.n > self.last_print_n:
            recent_speed = (self.n - self.last_print_n) / dt
        else:
            recent_speed = speed
        self.last_print_n_time = now
        self.last_print_n = self.n
        speed_str = self._format_speed(recent_speed)
        if self.total and self.total > 0:
            line = f"\r{self.desc} |{bar}| {percent:5.1f}% {self.n}/{self.total} [{self._format_time(elapsed)}<{eta_str}, {speed_str}]"
        else:
            line = f"\r{self.desc} |{bar}| {self.n} {self.unit} [{self._format_time(elapsed)}, {speed_str}]"
        if len(line) > self.ncols:
            line = line[:self.ncols - 1] + "…"
        else:
            line = line.ljust(self.ncols - 1)
        self.file.write(line + "\r")
        self.file.flush()

    def finish(self) -> None:
        if not self.finished:
            self.finished = True
            if self.leave:
                self.file.write("\n")
            else:
                self.file.write("\r" + " " * self.ncols + "\r")
            self.file.flush()

    def __enter__(self): return self
    def __exit__(self, *args): self.finish(); return False


class VisualProgressBar:
    """Pasek postępu tylko wizualny (bez ETA)."""

    def __init__(self, total: int = 100, desc: str = "",
                 width: Optional[int] = None, bar_char: str = "█",
                 empty_char: str = "░", show_percent: bool = True,
                 leave: bool = True, file=sys.stderr):
        self.total = total
        self.desc = desc
        self.bar_char = bar_char
        self.empty_char = empty_char
        self.show_percent = show_percent
        self.leave = leave
        self.file = file
        self.n = 0
        if width is not None:
            self.width = width
        else:
            try:
                self.width = shutil.get_terminal_size().columns
            except Exception:
                self.width = 80
        reserved = len(desc) + 5
        if show_percent:
            reserved += 5
        self.bar_length = max(5, self.width - reserved)

    def update(self, n: Optional[int] = None) -> None:
        self.n = n if n is not None else self.n + 1
        frac = min(self.n / self.total, 1.0)
        filled = int(self.bar_length * frac)
        bar = self.bar_char * filled + self.empty_char * (self.bar_length - filled)
        if self.show_percent:
            percent = f"{frac*100:3.0f}%"
            line = f"\r{self.desc} |{bar}| {percent}"
        else:
            line = f"\r{self.desc} |{bar}|"
        line = line.ljust(self.width)[:self.width]
        self.file.write(line)
        self.file.flush()

    def finish(self) -> None:
        if self.leave:
            self.file.write("\n")
        else:
            self.file.write("\r" + " " * self.width + "\r")
        self.file.flush()

    def __enter__(self): return self
    def __exit__(self, *args): self.finish(); return False


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  4. Generator tabel                                                       ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

class Table:
    BORDERS = {
        "ascii": {
            "top_left": "+", "top_mid": "+", "top_right": "+",
            "mid_left": "+", "mid_mid": "+", "mid_right": "+",
            "bottom_left": "+", "bottom_mid": "+", "bottom_right": "+",
            "left": "|", "mid": "|", "right": "|",
            "horizontal": "-", "vertical": "|", "cross": "+",
        },
        "single": {
            "top_left": "┌", "top_mid": "┬", "top_right": "┐",
            "mid_left": "├", "mid_mid": "┼", "mid_right": "┤",
            "bottom_left": "└", "bottom_mid": "┴", "bottom_right": "┘",
            "left": "│", "mid": "│", "right": "│",
            "horizontal": "─", "vertical": "│", "cross": "┼",
        },
        "double": {
            "top_left": "╔", "top_mid": "╦", "top_right": "╗",
            "mid_left": "╠", "mid_mid": "╬", "mid_right": "╣",
            "bottom_left": "╚", "bottom_mid": "╩", "bottom_right": "╝",
            "left": "║", "mid": "║", "right": "║",
            "horizontal": "═", "vertical": "║", "cross": "╬",
        },
    }

    def __init__(self, headers: List[str], rows: Optional[List[Union[List, Dict]]] = None,
                 style: str = "ascii", padding: int = 1, alignment: Union[str, List[str]] = "left"):
        self.headers = headers
        self.rows: List[List[str]] = []
        self.style_name = style
        self.padding = padding
        if isinstance(alignment, str):
            self.alignments = [alignment] * len(headers)
        else:
            self.alignments = alignment
        if rows:
            for row in rows:
                self.add_row(row)

    def _normalize_row(self, row: Union[List, Dict]) -> List[str]:
        if isinstance(row, dict):
            return [str(row.get(h, "")) for h in self.headers]
        return [str(cell) for cell in row]

    def add_row(self, row: Union[List, Dict]) -> "Table":
        self.rows.append(self._normalize_row(row))
        return self

    def sort(self, by: Union[int, str], reverse: bool = False) -> "Table":
        if isinstance(by, str):
            col_idx = self.headers.index(by)
        else:
            col_idx = by
        self.rows.sort(key=lambda r: r[col_idx], reverse=reverse)
        return self

    def _get_column_widths(self) -> List[int]:
        widths = [len(h) for h in self.headers]
        for row in self.rows:
            for i, cell in enumerate(row):
                widths[i] = max(widths[i], len(cell))
        return [w + 2 * self.padding for w in widths]

    def _format_cell(self, text: str, width: int, align: str) -> str:
        if align == "left":
            return f"{' ' * self.padding}{text}{' ' * (width - len(text) - self.padding)}"
        elif align == "right":
            return f"{' ' * (width - len(text) - self.padding)}{text}{' ' * self.padding}"
        else:  # center
            total_pad = width - len(text)
            left = total_pad // 2
            right = total_pad - left
            return f"{' ' * left}{text}{' ' * right}"

    def render(self) -> str:
        if not self.headers:
            return ""
        widths = self._get_column_widths()
        border = self.BORDERS.get(self.style_name, self.BORDERS["ascii"]) if self.style_name != "none" else None
        lines = []

        if border:
            top_parts = [border["horizontal"] * w for w in widths]
            lines.append(border["top_left"] + border["top_mid"].join(top_parts) + border["top_right"])

        header_cells = [self._format_cell(h, widths[i], self.alignments[i]) for i, h in enumerate(self.headers)]
        if border:
            lines.append(border["left"] + border["mid"].join(header_cells) + border["right"])
        else:
            lines.append(" ".join(header_cells))

        if border and self.rows:
            mid_parts = [border["horizontal"] * w for w in widths]
            lines.append(border["mid_left"] + border["mid_mid"].join(mid_parts) + border["mid_right"])

        for row in self.rows:
            row_cells = [self._format_cell(cell, widths[i], self.alignments[i]) for i, cell in enumerate(row)]
            if border:
                lines.append(border["left"] + border["mid"].join(row_cells) + border["right"])
            else:
                lines.append(" ".join(row_cells))

        if border:
            bottom_parts = [border["horizontal"] * w for w in widths]
            lines.append(border["bottom_left"] + border["bottom_mid"].join(bottom_parts) + border["bottom_right"])

        return "\n".join(lines)

    def print(self, file=sys.stdout, flush=False) -> None:
        print(self.render(), file=file, flush=flush)

    def __str__(self) -> str:
        return self.render()


def print_table(headers, rows, style="ascii", alignment="left", padding=1,
                sort_by=None, sort_reverse=False, file=sys.stdout):
    tbl = Table(headers, rows, style=style, alignment=alignment, padding=padding)
    if sort_by is not None:
        tbl.sort(by=sort_by, reverse=sort_reverse)
    tbl.print(file=file)


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  5. Menu strzałkowe                                                       ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

class ArrowMenu:
    """Menu wyboru obsługiwane strzałkami."""

    def __init__(self, options: List[str], title: str = "",
                 prompt: str = "Użyj strzałek, Enter – wybierz, Esc – wyjdź",
                 default_index: int = 0, file=sys.stdout):
        if not options:
            raise ValueError("Lista opcji nie może być pusta")
        self.options = options
        self.title = title
        self.prompt = prompt
        self.selected = default_index % len(options)
        self.file = file
        self._lines_printed = 0

    def _move_up(self, n): self.file.write(f"\033[{n}A")
    def _clear_to_bottom(self): self.file.write("\033[J")
    def _hide_cursor(self): self.file.write("\033[?25l")
    def _show_cursor(self): self.file.write("\033[?25h"); self.file.flush()

    def _draw(self):
        lines = []
        if self.title:
            lines.append(self.title)
        for i, opt in enumerate(self.options):
            prefix = "  " if i != self.selected else "❯ "
            line = f"{prefix}{opt}"
            if i == self.selected:
                line = f"\033[7m{line}\033[0m"
            lines.append(line)
        if self.prompt:
            lines.append("")
            lines.append(self.prompt)
        output = "\n".join(lines)
        self.file.write(output)
        self._lines_printed = len(lines)
        self.file.flush()

    def run(self) -> Optional[int]:
        try:
            _set_raw()
            self._hide_cursor()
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
                elif action in (KEY_ESC, 'q'):
                    return None
                else:
                    continue
                self._move_up(self._lines_printed)
                self._clear_to_bottom()
                self._draw()
        finally:
            self._show_cursor()
            _restore_raw()
            if sys.stdin.isatty():
                self.file.write("\n")


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  6. Okna dialogowe ASCII                                                  ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

class Dialog:
    def __init__(self, border_style: str = "ascii"):
        self.border = Table.BORDERS.get(border_style, Table.BORDERS["ascii"])

    def _make_frame(self, width: int, height: int, title: str = "") -> List[str]:
        b = self.border
        lines = []
        if title:
            title_str = f" {title} "
            available = width - 2
            if len(title_str) <= available:
                left = (available - len(title_str)) // 2
                right = available - len(title_str) - left
                top = b['top_left'] + b['horizontal']*left + title_str + b['horizontal']*right + b['top_right']
            else:
                top = b['top_left'] + title_str[:available] + b['top_right']
        else:
            top = b['top_left'] + b['horizontal']*(width-2) + b['top_right']
        lines.append(top)
        for _ in range(height):
            lines.append(b['left'] + ' '*(width-2) + b['right'])
        lines.append(b['bottom_left'] + b['horizontal']*(width-2) + b['bottom_right'])
        return lines

    def _center(self, w, h):
        try:
            term = shutil.get_terminal_size()
        except Exception:
            return 0, 0
        col = (term.columns - w) // 2
        row = (term.lines - h) // 2 - 1
        return max(0, row), max(0, col)

    def msgbox(self, message: str, title: str = "", ok_text: str = "OK") -> bool:
        msg_lines = message.split('\n')
        btn = f"[ {ok_text} ]"
        inner_width = max(max(len(l) for l in msg_lines), len(btn)) + 4
        width = inner_width + 2
        height = len(msg_lines) + 1
        row0, col0 = self._center(width, height+2)
        sys.stdout.write("\033[?25l"); sys.stdout.flush()
        try:
            frame = self._make_frame(width, height, title)
            for i, line in enumerate(msg_lines):
                pad = (inner_width - len(line)) // 2
                frame[i+1] = (self.border['left'] + ' ' + ' '*pad + line +
                              ' '*(inner_width - len(line) - pad) + ' ' + self.border['right'])
            btn_pad = (inner_width - len(btn)) // 2
            btn_line = (self.border['left'] + ' ' + ' '*btn_pad +
                        f"\033[7m{btn}\033[0m" +
                        ' '*(inner_width - len(btn) - btn_pad) + ' ' + self.border['right'])
            frame[-2] = btn_line
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write('\n'.join(frame))
            sys.stdout.flush()
            while True:
                key = _parse_key(_getch())
                if key == KEY_ENTER:
                    return True
                elif key == KEY_ESC:
                    return False
        finally:
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write('\n'.join(' '*width for _ in range(height+2)))
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write("\033[?25h"); sys.stdout.flush()

    def yesno(self, question: str, title: str = "",
              yes_text: str = "Tak", no_text: str = "Nie") -> Optional[bool]:
        lines_q = question.split('\n')
        btn_yes = f"[ {yes_text} ]"
        btn_no = f"[ {no_text} ]"
        btn_width = len(btn_yes) + len(btn_no) + 2
        inner_width = max(max(len(l) for l in lines_q), btn_width) + 4
        width = inner_width + 2
        height = len(lines_q) + 1
        row0, col0 = self._center(width, height+2)
        sys.stdout.write("\033[?25l"); sys.stdout.flush()
        selected = 0
        try:
            frame = self._make_frame(width, height, title)
            for i, line in enumerate(lines_q):
                pad = (inner_width - len(line)) // 2
                frame[i+1] = (self.border['left'] + ' ' + ' '*pad + line +
                              ' '*(inner_width - len(line) - pad) + ' ' + self.border['right'])
            btn_line_idx = len(lines_q) + 1

            def _draw_buttons(sel):
                if sel == 0:
                    b1, b2 = f"\033[7m{btn_yes}\033[0m", btn_no
                else:
                    b1, b2 = btn_yes, f"\033[7m{btn_no}\033[0m"
                row_str = f"{b1}  {b2}"
                pad = (inner_width - len(row_str)) // 2
                return (self.border['left'] + ' ' + ' '*pad + row_str +
                        ' '*(inner_width - len(row_str) - pad) + ' ' + self.border['right'])

            frame[btn_line_idx] = _draw_buttons(selected)
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write('\n'.join(frame))
            sys.stdout.flush()
            while True:
                key = _parse_key(_getch())
                if key == KEY_ENTER:
                    return selected == 0
                elif key == KEY_ESC:
                    return None
                elif key in (KEY_LEFT, KEY_TAB):
                    selected = (selected - 1) % 2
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
            sys.stdout.write('\n'.join(' '*width for _ in range(height+2)))
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write("\033[?25h"); sys.stdout.flush()

    def inputbox(self, prompt: str, title: str = "",
                 default: str = "", password: bool = False) -> Optional[str]:
        lines_p = prompt.split('\n') if prompt else []
        input_width = max(len(default), 20) + 4
        inner_width = max(input_width, max((len(l) for l in lines_p), default=0)) + 4
        width = inner_width + 2
        height = len(lines_p) + 1
        row0, col0 = self._center(width, height+2)
        sys.stdout.write("\033[?25l"); sys.stdout.flush()
        try:
            frame = self._make_frame(width, height, title)
            for i, line in enumerate(lines_p):
                pad = (inner_width - len(line)) // 2
                frame[i+1] = (self.border['left'] + ' ' + ' '*pad + line +
                              ' '*(inner_width - len(line) - pad) + ' ' + self.border['right'])
            field_line_idx = len(lines_p) + 1
            frame[field_line_idx] = (self.border['left'] + ' ' +
                                     ' ' * inner_width + ' ' + self.border['right'])
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write('\n'.join(frame))
            sys.stdout.flush()
            input_start = col0 + 2
            max_len = width - 4
            text = list(default)
            cursor = len(text)

            def _redraw():
                display = ''.join(text)
                if password:
                    display = '*' * len(display)
                if len(display) > max_len:
                    display = display[:max_len]
                sys.stdout.write(f"\033[{row0 + field_line_idx};{col0}H")
                line = (self.border['left'] + ' ' + display.ljust(max_len) + ' ' + self.border['right'])
                sys.stdout.write(line)
                sys.stdout.write(f"\033[{row0 + field_line_idx};{input_start + min(cursor, max_len)}H")
                sys.stdout.flush()

            _redraw()
            while True:
                key = _parse_key(_getch())
                if key == KEY_ENTER:
                    return ''.join(text)
                elif key == KEY_ESC:
                    return None
                elif key == KEY_BACKSPACE:
                    if cursor > 0:
                        del text[cursor-1]
                        cursor -= 1
                        _redraw()
                elif key == KEY_LEFT:
                    cursor = max(0, cursor-1)
                    _redraw()
                elif key == KEY_RIGHT:
                    cursor = min(len(text), cursor+1)
                    _redraw()
                elif len(key) == 1 and key.isprintable():
                    if len(text) < max_len:
                        text.insert(cursor, key)
                        cursor += 1
                        _redraw()
        finally:
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write('\n'.join(' '*width for _ in range(height+2)))
            sys.stdout.write(f"\033[{row0};{col0}H")
            sys.stdout.write("\033[?25h"); sys.stdout.flush()


# Wygodne aliasy
_default_dialog = Dialog()

def msgbox(msg, title="", ok_text="OK"): return _default_dialog.msgbox(msg, title, ok_text)
def yesno(q, title="", yes_text="Tak", no_text="Nie"): return _default_dialog.yesno(q, title, yes_text, no_text)
def inputbox(prompt, title="", default="", password=False): return _default_dialog.inputbox(prompt, title, default, password)


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  7. Menedżer konfiguracji JSON                                            ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

class Config:
    def __init__(self, filepath: str, auto_save: bool = False):
        self.filepath = Path(filepath)
        self.auto_save = auto_save
        self._data: Dict[str, Any] = {}
        self._dirty = False
        self.load()

    def _parse_path(self, key: str) -> list:
        return key.split('.') if key else []

    def _navigate(self, key: str, create_missing: bool = False) -> Tuple[Dict, str]:
        parts = self._parse_path(key)
        if not parts:
            raise ValueError("Pusty klucz")
        d = self._data
        for part in parts[:-1]:
            if part not in d or not isinstance(d[part], dict):
                if create_missing:
                    d[part] = {}
                else:
                    raise KeyError(f"Klucz '{key}' nie istnieje (brak '{part}')")
            d = d[part]
        return d, parts[-1]

    def get(self, key: str, default: Any = None) -> Any:
        try:
            parent, last = self._navigate(key, False)
            return parent.get(last, default)
        except (KeyError, ValueError):
            return default

    def set(self, key: str, value: Any) -> None:
        parent, last = self._navigate(key, True)
        parent[last] = value
        self._dirty = True
        if self.auto_save:
            self.save()

    def delete(self, key: str) -> bool:
        try:
            parent, last = self._navigate(key, False)
            if last in parent:
                del parent[last]
                self._dirty = True
                if self.auto_save:
                    self.save()
                return True
            return False
        except (KeyError, ValueError):
            return False

    def has(self, key: str) -> bool:
        return self.get(key, default=object()) is not object()

    def keys(self, prefix: str = "") -> List[str]:
        if not prefix:
            return list(self._data.keys())
        try:
            parent, last = self._navigate(prefix, False)
            if isinstance(parent.get(last), dict):
                return list(parent[last].keys())
            return []
        except (KeyError, ValueError):
            return []

    def as_dict(self) -> Dict:
        import copy
        return copy.deepcopy(self._data)

    def update(self, mapping: Dict[str, Any]) -> None:
        for k, v in mapping.items():
            self.set(k, v)

    def load(self, filepath: Optional[str] = None) -> None:
        if filepath:
            self.filepath = Path(filepath)
        if self.filepath.exists():
            with open(self.filepath, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                self._data = json.loads(content) if content else {}
        else:
            self._data = {}
        self._dirty = False

    def save(self, filepath: Optional[str] = None) -> None:
        target = Path(filepath) if filepath else self.filepath
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, 'w', encoding='utf-8') as f:
            json.dump(self._data, f, indent=4, ensure_ascii=False)
        self._dirty = False

    def __enter__(self): return self
    def __exit__(self, *args):
        if self._dirty and not self.auto_save:
            self.save()
        return False

    def __str__(self) -> str:
        return json.dumps(self._data, indent=4, ensure_ascii=False)


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  8. Kolorowy logger                                                       ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

class ColoredFormatter(logging.Formatter):
    COLORS = {
        "DEBUG": "\033[32m",
        "INFO": "\033[34m",
        "WARNING": "\033[33m",
        "ERROR": "\033[31m",
        "CRITICAL": "\033[35m",
    }
    RESET = "\033[0m"

    def __init__(self, fmt=None, datefmt=None, use_colors=True):
        super().__init__(fmt, datefmt)
        self.use_colors = use_colors and sys.stdout.isatty()

    def format(self, record):
        orig_msg = record.msg
        orig_level = record.levelname
        if self.use_colors and record.levelname in self.COLORS:
            c = self.COLORS[record.levelname]
            record.levelname = f"{c}{record.levelname}{self.RESET}"
            if isinstance(record.msg, str):
                record.msg = f"{c}{record.msg}{self.RESET}"
        formatted = super().format(record)
        record.msg = orig_msg
        record.levelname = orig_level
        return formatted


def get_logger(name: str, level=logging.INFO,
               fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
               datefmt="%H:%M:%S", stream=sys.stderr) -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(stream)
        handler.setLevel(logging.DEBUG)
        handler.setFormatter(ColoredFormatter(fmt=fmt, datefmt=datefmt, use_colors=True))
        logger.addHandler(handler)
        logger.setLevel(level)
    else:
        logger.setLevel(level)
    logger.propagate = False
    return logger


# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  9. Demonstracja (uruchom jako `python terminal_toolkit.py`)              ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

if __name__ == "__main__":
    # Przykład użycia poszczególnych elementów
    print("=== DEMONSTRACJA FRAMEWORKA terminal_toolkit ===\n")

    # Kolory
    cprint("Kolorowy tekst", fg="cyan", styles="bold")
    print(Color.BG_YELLOW + " Tło " + Color.RESET)

    # Logger
    log = get_logger("demo")
    log.info("Logger działa!")

    # Pasek postępu
    print("\nPasek postępu (krótki):")
    with ProgressBar(total=50, desc="Test") as pb:
        for i in range(50):
            time.sleep(0.01)
            pb.update(i+1)

    # Tabela
    print("\nTabela:")
    print_table(["Imię", "Wiek"], [["Anna", "29"], ["Jan", "35"]], style="single")

    # Menu strzałkowe
    print("\nMenu strzałkowe (wybierz opcję):")
    menu = ArrowMenu(["Opcja A", "Opcja B", "Wyjście"], title="== Test Menu ==")
    choice = menu.run()
    if choice is not None:
        print(f"Wybrano indeks: {choice}")
    else:
        print("Anulowano")

    # Dialogi
    msgbox("To jest okno informacyjne.", title="Test msgbox")
    if yesno("Czy podoba Ci się framework?", title="Pytanie"):
        print("Dziękuję! :)")
    else:
        print("Szkoda :(")

    name = inputbox("Jak masz na imię?", title="Wprowadzanie", default="Jan")
    if name:
        msgbox(f"Witaj, {name}!", title="Powitanie")
    else:
        msgbox("Nie podano imienia", title="Info")

    # Config
    cfg = Config("_test_config.json")
    cfg.set("app.version", "2.0")
    cfg.set("user.name", name or "Anonim")
    cfg.save()
    print("\nZapisano konfigurację:\n", cfg)