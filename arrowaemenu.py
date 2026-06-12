# ╔══════════════════════════════════════════════════════════════════════════════╗
# ║  X. Dolny pasek skrótów (pod strzałki)                                   ║
# ╚══════════════════════════════════════════════════════════════════════════════╝

class BottomBar:
    """Stały pasek z klawiszami funkcyjnymi wyświetlany na dole terminala.

    Przykład:
        bar = BottomBar()
        bar.add("Enter", "Wybierz")
        bar.add("Esc", "Wyjdź")
        bar.add("F2", "Zapisz")
        bar.draw()
        # ... później
        bar.clear()
    """

    def __init__(self, reverse: bool = True, file=sys.stdout):
        """
        reverse: czy podświetlić klawisze (reverse video)
        """
        self.items: List[Tuple[str, str]] = []  # (klawisz, opis)
        self.reverse = reverse
        self.file = file

    def add(self, key: str, description: str) -> "BottomBar":
        """Dodaje klawisz i opis (np. 'F1', 'Pomoc')."""
        self.items.append((key, description))
        return self

    def _build_line(self, width: int) -> str:
        """Tworzy linię z rozmieszczonymi klawiszami."""
        # oddzielamy elementy spacjami
        segments = []
        for key, desc in self.items:
            if self.reverse:
                segments.append(f"\033[7m {key} \033[0m {desc}")
            else:
                segments.append(f"{key}: {desc}")
        line = " │ ".join(segments)  # separator pionowy
        if len(line) > width:
            line = line[:width-1] + "…"
        return line.center(width)

    def draw(self) -> None:
        """Rysuje pasek na ostatniej linii terminala."""
        try:
            cols = shutil.get_terminal_size().columns
        except Exception:
            cols = 80
        line = self._build_line(cols)
        # Przesuń kursor na ostatnią linię, zapisz pozycję
        self.file.write(f"\033[s")           # save cursor
        # Pasek na ostatniej linii – zakładamy, że terminal ma przynajmniej 1 linię
        # lepiej użyć przesunięcia: przejdź na dół ekranu
        self.file.write(f"\033[{999}H")      # kursor na ostatnią linię (sztuczka)
        self.file.write(f"\033[1A")          # w górę o 1 (bo 999 może być poza)
        # Rysuj linię z tłem (opcjonalnie) – tu użyjemy zwykłego reverse tylko na klawiszach
        self.file.write(f"\033[7m{line}\033[0m")
        self.file.write(f"\033[u")           # restore cursor
        self.file.flush()

    def clear(self) -> None:
        """Czyści pasek (przywraca pustą linię)."""
        try:
            cols = shutil.get_terminal_size().columns
        except Exception:
            cols = 80
        blank = ' ' * cols
        self.file.write(f"\033[s")
        self.file.write(f"\033[{999}H\033[1A")
        self.file.write(blank)
        self.file.write(f"\033[u")
        self.file.flush()