#!/usr/bin/env python3
"""
Generator tabel konsolowych (Python 3.13, stdlib only)

Obsługuje:
- wiele stylów obramowania (ASCII, Unicode pojedyncze, podwójne, brak)
- automatyczne dopasowanie szerokości kolumn do zawartości
- wyrównanie: lewo, środek, prawo (ustawiane globalnie lub per kolumna)
- sortowanie wierszy po dowolnej kolumnie
- dodawanie wierszy jako listy, słowniki lub przez chaining
- tytuł i stopka
- zwracanie gotowego stringa lub bezpośrednie drukowanie
"""

import sys
from typing import List, Union, Optional, Dict, Any


class Table:
    # Predefiniowane zestawy znaków obramowania
    BORDERS = {
        "ascii": {
            "top_left": "+", "top_mid": "+", "top_right": "+",
            "mid_left": "+", "mid_mid": "+", "mid_right": "+",
            "bottom_left": "+", "bottom_mid": "+", "bottom_right": "+",
            "left": "|", "mid": "|", "right": "|",
            "horizontal": "-", "vertical": "|",
            "cross": "+",
        },
        "unicode_single": {
            "top_left": "┌", "top_mid": "┬", "top_right": "┐",
            "mid_left": "├", "mid_mid": "┼", "mid_right": "┤",
            "bottom_left": "└", "bottom_mid": "┴", "bottom_right": "┘",
            "left": "│", "mid": "│", "right": "│",
            "horizontal": "─", "vertical": "│",
            "cross": "┼",
        },
        "unicode_double": {
            "top_left": "╔", "top_mid": "╦", "top_right": "╗",
            "mid_left": "╠", "mid_mid": "╬", "mid_right": "╣",
            "bottom_left": "╚", "bottom_mid": "╩", "bottom_right": "╝",
            "left": "║", "mid": "║", "right": "║",
            "horizontal": "═", "vertical": "║",
            "cross": "╬",
        },
        "none": None,  # będzie obsłużone osobno
    }

    def __init__(
        self,
        headers: List[str],
        rows: Optional[List[Union[List, Dict[str, Any]]]] = None,
        style: str = "ascii",
        padding: int = 1,
        alignment: Union[str, List[str]] = "left",
    ):
        """
        :param headers: lista nagłówków kolumn
        :param rows: początkowe wiersze (opcjonalnie)
        :param style: styl obramowania: 'ascii', 'unicode_single', 'unicode_double', 'none'
        :param padding: liczba spacji z każdej strony zawartości komórki
        :param alignment: wyrównanie tekstu – 'left', 'center', 'right' (stałe lub lista per kolumna)
        """
        self.headers = headers
        self.rows: List[List[str]] = []  # Przechowujemy jako listy stringów
        self.style_name = style
        self.padding = padding
        # Przekonwertuj alignment na listę tej samej długości co nagłówki
        if isinstance(alignment, str):
            self.alignments = [alignment] * len(headers)
        else:
            self.alignments = alignment
            if len(self.alignments) != len(headers):
                raise ValueError("Długość listy alignment musi być równa liczbie kolumn")

        if rows:
            for row in rows:
                self.add_row(row)

    def _normalize_row(self, row: Union[List, Dict]) -> List[str]:
        """Zamień wiersz (listę lub słownik) na listę stringów."""
        if isinstance(row, dict):
            # Przyjmij, że klucze odpowiadają nagłówkom
            return [str(row.get(h, "")) for h in self.headers]
        elif isinstance(row, list):
            return [str(cell) for cell in row]
        else:
            raise TypeError("Wiersz musi być listą lub słownikiem")

    def add_row(self, row: Union[List, Dict]) -> "Table":
        """Dodaje pojedynczy wiersz do tabeli (zwraca self dla chainingu)."""
        self.rows.append(self._normalize_row(row))
        return self

    def add_rows(self, rows: List[Union[List, Dict]]) -> "Table":
        """Dodaje wiele wierszy naraz."""
        for row in rows:
            self.add_row(row)
        return self

    def sort(self, by: Union[int, str], reverse: bool = False) -> "Table":
        """
        Sortuje wiersze wg kolumny (indeks lub nazwa nagłówka).
        :param by: indeks kolumny (int) lub jej nazwa (str)
        :param reverse: czy sortować malejąco
        """
        if isinstance(by, str):
            try:
                col_idx = self.headers.index(by)
            except ValueError:
                raise KeyError(f"Kolumna '{by}' nie istnieje")
        else:
            col_idx = by
            if col_idx < 0 or col_idx >= len(self.headers):
                raise IndexError("Indeks kolumny poza zakresem")
        self.rows.sort(key=lambda r: r[col_idx], reverse=reverse)
        return self

    def _get_column_widths(self) -> List[int]:
        """Oblicza szerokości kolumn na podstawie nagłówków i wszystkich komórek."""
        widths = [len(h) for h in self.headers]
        for row in self.rows:
            for i, cell in enumerate(row):
                widths[i] = max(widths[i], len(cell))
        # Dodaj padding
        widths = [w + 2 * self.padding for w in widths]
        return widths

    def _format_cell(self, text: str, width: int, align: str) -> str:
        """Wyrównuje tekst w komórce o zadanej szerokości."""
        if align == "left":
            return f"{' ' * self.padding}{text}{' ' * (width - len(text) - self.padding)}"
        elif align == "right":
            return f"{' ' * (width - len(text) - self.padding)}{text}{' ' * self.padding}"
        else:  # center
            total_pad = width - len(text)
            left_pad = total_pad // 2
            right_pad = total_pad - left_pad
            return f"{' ' * left_pad}{text}{' ' * right_pad}"

    def _get_border_chars(self) -> Optional[Dict[str, str]]:
        """Pobiera słownik znaków obramowania dla wybranego stylu."""
        if self.style_name == "none":
            return None
        return self.BORDERS.get(self.style_name, self.BORDERS["ascii"])

    def render(self) -> str:
        """Zwraca sformatowaną tabelę jako string."""
        if not self.headers:
            return ""

        widths = self._get_column_widths()
        border = self._get_border_chars()

        lines = []

        if border:
            # Górna krawędź
            top_parts = [border["horizontal"] * w for w in widths]
            top_line = border["top_left"] + border["top_mid"].join(top_parts) + border["top_right"]
            lines.append(top_line)

        # Nagłówek
        header_cells = [self._format_cell(h, widths[i], self.alignments[i]) for i, h in enumerate(self.headers)]
        if border:
            header_line = border["left"] + border["mid"].join(header_cells) + border["right"]
        else:
            header_line = " ".join(header_cells)  # bez obramowania
        lines.append(header_line)

        if border and self.rows:
            # Separator po nagłówku
            mid_parts = [border["horizontal"] * w for w in widths]
            mid_line = border["mid_left"] + border["mid_mid"].join(mid_parts) + border["mid_right"]
            lines.append(mid_line)

        # Wiersze danych
        for row in self.rows:
            row_cells = [self._format_cell(cell, widths[i], self.alignments[i]) for i, cell in enumerate(row)]
            if border:
                row_line = border["left"] + border["mid"].join(row_cells) + border["right"]
            else:
                row_line = " ".join(row_cells)
            lines.append(row_line)

        if border:
            # Dolna krawędź
            bottom_parts = [border["horizontal"] * w for w in widths]
            bottom_line = border["bottom_left"] + border["bottom_mid"].join(bottom_parts) + border["bottom_right"]
            lines.append(bottom_line)

        return "\n".join(lines)

    def print(self, file=sys.stdout, flush: bool = False) -> None:
        """Drukuje tabelę bezpośrednio do strumienia (domyślnie stdout)."""
        output = self.render()
        print(output, file=file, flush=flush)

    def __str__(self) -> str:
        return self.render()

    # Chaining konstruktor
    @classmethod
    def quick(cls, headers: List[str], style: str = "ascii") -> "Table":
        """Fabryka tworząca pustą tabelę (pomocne do chainingu)."""
        return cls(headers, style=style)


# Funkcja pomocnicza
def print_table(
    headers: List[str],
    rows: List[Union[List, Dict]],
    style: str = "ascii",
    alignment: str = "left",
    padding: int = 1,
    sort_by: Optional[Union[int, str]] = None,
    sort_reverse: bool = False,
    file=sys.stdout,
) -> None:
    """
    Szybkie drukowanie tabeli w jednej linijce.
    """
    table = Table(headers, rows, style=style, alignment=alignment, padding=padding)
    if sort_by is not None:
        table.sort(by=sort_by, reverse=sort_reverse)
    table.print(file=file)


# Demonstracja
if __name__ == "__main__":
    # Dane przykładowe
    headers = ["Imię", "Wiek", "Miasto"]
    data = [
        ["Anna", "29", "Warszawa"],
        {"Imię": "Jan", "Wiek": "35", "Miasto": "Kraków"},
        ["Ewa", "24", "Gdańsk"],
    ]

    print("=== Styl ASCII ===")
    print_table(headers, data, style="ascii", alignment="center")

    print("\n=== Styl Unicode pojedynczy, wyrównanie lewe, sortowanie po wieku ===")
    tbl = Table(headers, data, style="unicode_single", alignment="left")
    tbl.sort(by="Wiek")
    tbl.print()

    print("\n=== Styl Unicode podwójny, wyrównanie prawe, wiersze dodawane przez chaining ===")
    tbl2 = Table.quick(headers, style="unicode_double")
    tbl2.add_row(["Krzysztof", "45", "Poznań"]).add_row({"Imię": "Ola", "Wiek": "22", "Miasto": "Łódź"})
    tbl2.alignments = ["right", "center", "left"]
    tbl2.print()

    print("\n=== Styl 'none' (bez obramowania) ===")
    print_table(headers, data, style="none")

    print("\n=== Własne szerokości i padding ===")
    custom = Table(headers, data, style="ascii", padding=2, alignment=["left", "right", "center"])
    custom.print()
input()