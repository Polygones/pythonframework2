#!/usr/bin/env python3
"""
Kolorowy logger (Python 3.13, stdlib only)

Używa modułu `logging`, dodając kolory ANSI dla poziomów.
Obsługuje:
  - kolorowanie poziomów (zielony DEBUG, niebieski INFO, żółty WARNING, itd.)
  - znacznik czasowy, nazwa loggera
  - automatyczne wyłączanie kolorów, gdy wyjście nie jest terminalem
  - prostą konfigurację przez get_logger(name)

Przykład:
    logger = get_logger("myapp")
    logger.debug("Szczegółowe informacje")
    logger.info("Aplikacja wystartowała")
    logger.warning("Mało miejsca na dysku")
    logger.error("Nie udało się zapisać pliku")
    logger.critical("Awaria systemu!")
"""

import sys
import logging
from typing import Optional, Union


class ColoredFormatter(logging.Formatter):
    """Formatter dodający kolory ANSI do poziomów logowania."""

    # Kolory ANSI dla poszczególnych poziomów
    COLORS = {
        "DEBUG": "\033[32m",      # zielony
        "INFO": "\033[34m",       # niebieski
        "WARNING": "\033[33m",    # żółty
        "ERROR": "\033[31m",      # czerwony
        "CRITICAL": "\033[35m",   # magenta (lub \033[1;31m dla jasnego czerwonego)
    }
    RESET = "\033[0m"

    # Możemy też osobno pokolorować nazwę poziomu w wiadomości
    # Domyślnie: kolorujemy całą linię? Zazwyczaj lepiej pokolorować tylko poziom
    # i może wiadomość. Wybrałem kolorowanie całego komunikatu, ale z zachowaniem resetu.
    def __init__(self, fmt: Optional[str] = None, datefmt: Optional[str] = None,
                 use_colors: bool = True, style: str = "%"):
        super().__init__(fmt, datefmt, style)
        self.use_colors = use_colors and sys.stdout.isatty()

    def format(self, record: logging.LogRecord) -> str:
        # Zapamiętaj oryginalne wartości, żeby je przywrócić
        original_msg = record.msg
        original_levelname = record.levelname
        original_exc_text = record.exc_text

        if self.use_colors:
            color = self.COLORS.get(record.levelname, "")
            if color:
                # Kolorujemy całą wiadomość? Można by tylko levelname.
                # Zdecydowałem się pokolorować levelname i msg oddzielnie, aby reszta
                # formatowania (czas, logger) pozostała bez koloru.
                record.levelname = f"{color}{record.levelname}{self.RESET}"
                # Kolorujemy też msg, ale nie chcemy kolorować śladu stosu – on zostanie bez koloru.
                if isinstance(record.msg, str):
                    record.msg = f"{color}{record.msg}{self.RESET}"
                # Jeśli msg jest czymś innym, zostawiamy bez zmian
        # Teraz wywołaj standardowe formatowanie
        formatted = super().format(record)

        # Przywróć oryginalne wartości, bo record może być użyty ponownie
        record.msg = original_msg
        record.levelname = original_levelname
        record.exc_text = original_exc_text

        return formatted


def get_logger(
    name: str,
    level: Union[int, str] = logging.INFO,
    fmt: str = "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt: str = "%H:%M:%S",
    stream=sys.stderr,
) -> logging.Logger:
    """
    Tworzy i konfiguruje kolorowy logger.

    :param name: nazwa loggera (np. 'myapp', 'module.sub')
    :param level: poziom logowania (np. logging.DEBUG, 'INFO')
    :param fmt: format wiadomości (domyślnie z timestampem)
    :param datefmt: format daty/czasu
    :param stream: strumień wyjściowy (domyślnie stderr)
    :return: skonfigurowany Logger
    """
    logger = logging.getLogger(name)

    # Jeśli logger już ma handler'y, nie dodawaj ponownie (ważne przy wielokrotnym wywołaniu)
    if not logger.handlers:
        handler = logging.StreamHandler(stream)
        handler.setLevel(logging.DEBUG)  # Handler przepuszcza wszystko, logger filtruje

        formatter = ColoredFormatter(fmt=fmt, datefmt=datefmt, use_colors=True)
        handler.setFormatter(formatter)

        logger.addHandler(handler)
        logger.setLevel(level)
    else:
        # Jeśli już istnieje, możemy ustawić poziom, ale nie zmieniamy handlerów
        logger.setLevel(level)

    # Zapobiegaj propagacji do root loggera (żeby nie dublować komunikatów)
    logger.propagate = False

    return logger


# Przykład użycia
if __name__ == "__main__":
    logger = get_logger("demo", level=logging.DEBUG)

    logger.debug("To jest wiadomość debug (zielona)")
    logger.info("Informacja o uruchomieniu (niebieska)")
    logger.warning("Ostrzeżenie: mało pamięci (żółta)")
    logger.error("Błąd krytyczny! (czerwona)")
    logger.critical("Awaria systemu! (magenta)")

    # Test z wyjątkiem
    try:
        1 / 0
    except ZeroDivisionError:
        logger.exception("Wyjątek przechwycony")  # pokaże traceback w kolorze ERROR

    # Można też tworzyć loggery zagnieżdżone (kropki)
    sub = get_logger("demo.submodule")
    sub.info("Komunikat z submodułu")
input()