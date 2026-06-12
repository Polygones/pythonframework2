#!/usr/bin/env python3
"""
System kolorów ANSI (Python 3.13, tylko stdlib)

Użycie:
    from ansi_colors import Color, cprint, print_colored

    # Szybkie drukowanie
    cprint("Sukces!", fg="green", style="bold")

    # Ręczne składanie
    msg = f"{Color.fg('red')}Błąd!{Color.reset}"
    print(msg)

    # Kolory True Color
    print_colored("RGB", fg=(255,128,0), bg=(0,0,128))

    # Dostępne stałe:
    Color.RED, Color.BG_BLUE, Color.BOLD, Color.RESET itp.
"""

import sys
from typing import Union, Tuple, Optional, List


class Color:
    """Klasa z metodami statycznymi i stałymi do kolorów/ANSI."""

    # --- Stałe podstawowe (kody ANSI) ---
    RESET = "\033[0m"

    # Style
    BOLD = "\033[1m"
    DIM = "\033[2m"
    ITALIC = "\033[3m"
    UNDERLINE = "\033[4m"
    BLINK = "\033[5m"
    REVERSE = "\033[7m"
    HIDDEN = "\033[8m"
    STRIKETHROUGH = "\033[9m"

    # Kolory tekstu (foreground) – standardowe
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"

    # Jasne kolory tekstu
    BRIGHT_BLACK = "\033[90m"
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_BLUE = "\033[94m"
    BRIGHT_MAGENTA = "\033[95m"
    BRIGHT_CYAN = "\033[96m"
    BRIGHT_WHITE = "\033[97m"

    # Kolory tła (background)
    BG_BLACK = "\033[40m"
    BG_RED = "\033[41m"
    BG_GREEN = "\033[42m"
    BG_YELLOW = "\033[43m"
    BG_BLUE = "\033[44m"
    BG_MAGENTA = "\033[45m"
    BG_CYAN = "\033[46m"
    BG_WHITE = "\033[47m"

    # Jasne tła
    BG_BRIGHT_BLACK = "\033[100m"
    BG_BRIGHT_RED = "\033[101m"
    BG_BRIGHT_GREEN = "\033[102m"
    BG_BRIGHT_YELLOW = "\033[103m"
    BG_BRIGHT_BLUE = "\033[104m"
    BG_BRIGHT_MAGENTA = "\033[105m"
    BG_BRIGHT_CYAN = "\033[106m"
    BG_BRIGHT_WHITE = "\033[107m"

    # --- Mapy nazw na kody (dla wygody) ---
    _FG_COLORS = {
        "black": BLACK,
        "red": RED,
        "green": GREEN,
        "yellow": YELLOW,
        "blue": BLUE,
        "magenta": MAGENTA,
        "cyan": CYAN,
        "white": WHITE,
        "bright_black": BRIGHT_BLACK,
        "bright_red": BRIGHT_RED,
        "bright_green": BRIGHT_GREEN,
        "bright_yellow": BRIGHT_YELLOW,
        "bright_blue": BRIGHT_BLUE,
        "bright_magenta": BRIGHT_MAGENTA,
        "bright_cyan": BRIGHT_CYAN,
        "bright_white": BRIGHT_WHITE,
    }

    _BG_COLORS = {
        "black": BG_BLACK,
        "red": BG_RED,
        "green": BG_GREEN,
        "yellow": BG_YELLOW,
        "blue": BG_BLUE,
        "magenta": BG_MAGENTA,
        "cyan": BG_CYAN,
        "white": BG_WHITE,
        "bright_black": BG_BRIGHT_BLACK,
        "bright_red": BG_BRIGHT_RED,
        "bright_green": BG_BRIGHT_GREEN,
        "bright_yellow": BG_BRIGHT_YELLOW,
        "bright_blue": BG_BRIGHT_BLUE,
        "bright_magenta": BG_BRIGHT_MAGENTA,
        "bright_cyan": BG_BRIGHT_CYAN,
        "bright_white": BG_BRIGHT_WHITE,
    }

    _STYLES = {
        "bold": BOLD,
        "dim": DIM,
        "italic": ITALIC,
        "underline": UNDERLINE,
        "blink": BLINK,
        "reverse": REVERSE,
        "hidden": HIDDEN,
        "strikethrough": STRIKETHROUGH,
    }

    # --- Metody dynamicznego generowania kodów ---

    @staticmethod
    def fg(
        color: Union[
            str,                # nazwa, np. "red"
            int,                # 0-255 (paleta 256)
            Tuple[int, int, int] # (R,G,B) – True Color
        ]
    ) -> str:
        """
        Zwraca kod ANSI do ustawienia koloru tekstu.
        color: str (nazwa), int (0-255), lub krotka RGB (r,g,b w 0-255)
        """
        if isinstance(color, str):
            return Color._FG_COLORS.get(color, "")
        elif isinstance(color, int):
            if not (0 <= color <= 255):
                raise ValueError("Kolor 256 musi być 0-255")
            return f"\033[38;5;{color}m"
        elif isinstance(color, tuple) and len(color) == 3:
            r, g, b = color
            if not all(0 <= c <= 255 for c in color):
                raise ValueError("RGB musi być 0-255")
            return f"\033[38;2;{r};{g};{b}m"
        else:
            raise TypeError("Nieprawidłowy typ koloru")

    @staticmethod
    def bg(
        color: Union[str, int, Tuple[int, int, int]]
    ) -> str:
        """Zwraca kod ANSI tła (analogicznie do fg)."""
        if isinstance(color, str):
            return Color._BG_COLORS.get(color, "")
        elif isinstance(color, int):
            if not (0 <= color <= 255):
                raise ValueError("Kolor 256 musi być 0-255")
            return f"\033[48;5;{color}m"
        elif isinstance(color, tuple) and len(color) == 3:
            r, g, b = color
            if not all(0 <= c <= 255 for c in color):
                raise ValueError("RGB musi być 0-255")
            return f"\033[48;2;{r};{g};{b}m"
        else:
            raise TypeError("Nieprawidłowy typ koloru tła")

    @staticmethod
    def style(*styles: str) -> str:
        """Łączy kilka stylów w jeden ciąg ANSI (np. style('bold','underline'))."""
        return "".join(Color._STYLES.get(s, "") for s in styles)

    @staticmethod
    def colorize(
        text: str,
        fg: Optional[Union[str, int, Tuple[int, int, int]]] = None,
        bg: Optional[Union[str, int, Tuple[int, int, int]]] = None,
        styles: Optional[Union[str, List[str]]] = None,
    ) -> str:
        """Opakowuje tekst w odpowiednie kody ANSI (z resetem na końcu)."""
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


# --- Funkcje pomocnicze do szybkiego drukowania ---

def print_colored(
    *args,
    sep: str = " ",
    end: str = "\n",
    fg: Optional[Union[str, int, Tuple[int, int, int]]] = None,
    bg: Optional[Union[str, int, Tuple[int, int, int]]] = None,
    styles: Optional[Union[str, List[str]]] = None,
    file=sys.stdout,
    flush: bool = False,
) -> None:
    """
    Drukuje tekst pokolorowany – parametry identyczne jak print() plus kolory.
    Wszystkie pozycyjne argumenty są łączone za pomocą 'sep', a na końcu reset.
    """
    text = sep.join(str(a) for a in args)
    colored_text = Color.colorize(text, fg=fg, bg=bg, styles=styles)
    print(colored_text, end=end, file=file, flush=flush)


# Alias krótszy
cprint = print_colored


# --- Demonstracja ---
if __name__ == "__main__":
    print("=== System kolorów ANSI (Python 3.13) ===\n")

    # Podstawowe kolory
    print("Kolory podstawowe:")
    for name in ["red", "green", "yellow", "blue", "magenta", "cyan", "white"]:
        cprint(f"  {name:10}", fg=name)

    # Jasne
    print("\nJasne kolory:")
    for name in ["bright_red", "bright_green", "bright_yellow", "bright_blue", "bright_magenta", "bright_cyan"]:
        cprint(f"  {name:15}", fg=name)

    # Style
    print("\nStyle:")
    print(Color.BOLD + "Pogrubienie" + Color.RESET)
    print(Color.ITALIC + "Kursywa" + Color.RESET)
    print(Color.UNDERLINE + "Podkreślenie" + Color.RESET)
    print(Color.STRIKETHROUGH + "Przekreślenie" + Color.RESET)

    # Kolory z tłem
    print("\nTekst + tło:")
    cprint("  Czarny na żółtym  ", fg="black", bg="yellow")
    cprint("  Biały na niebieskim", fg="white", bg="blue")

    # Paleta 256 (pierwsze 16 kolorów)
    print("\nPierwsze 16 kolorów palety 256:")
    for i in range(16):
        print(Color.colorize(f" {i:3} ", fg=0, bg=i), end="")
    print("\n")

    # True Color (RGB)
    print("True Color (RGB):")
    for r in [255, 0, 0]:
        for g in [0, 255, 0]:
            for b in [0, 0, 255]:
                cprint("  ■ ", fg=(0,0,0), bg=(r, g, b), end="")
    print("\n")

    # Wiele stylów naraz
    cprint("Pogrubiony i podkreślony", fg="cyan", styles=["bold", "underline"])
    print("\nGotowe!")

input()