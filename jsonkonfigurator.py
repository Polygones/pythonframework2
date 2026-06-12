#!/usr/bin/env python3
"""
Menedżer konfiguracji JSON (Python 3.13, stdlib only)

Obsługuje:
- ładowanie / zapisywanie plików JSON
- dostęp do zagnieżdżonych wartości przez klucze z kropkami ("a.b.c")
- wartości domyślne, także dla całych sekcji
- automatyczne tworzenie brakujących plików i katalogów
- leniwe zapisywanie (opcjonalnie, po wyjściu z context managera)
- listowanie, usuwanie kluczy
- proste scalanie słowników (dict update)

Przykład:
    from config_manager import Config

    cfg = Config("app.json")
    cfg.set("database.host", "localhost")
    cfg.set("database.port", 5432)
    cfg.save()

    host = cfg.get("database.host", "127.0.0.1")
"""

import json
import os
from pathlib import Path
from typing import Any, Optional, Union, Dict, List


class Config:
    def __init__(self, filepath: str, auto_save: bool = False):
        """
        :param filepath: ścieżka do pliku JSON
        :param auto_save: czy zapisywać automatycznie przy każdej zmianie
        """
        self.filepath = Path(filepath)
        self.auto_save = auto_save
        self._data: Dict[str, Any] = {}
        self._dirty = False
        self.load()

    def _parse_path(self, key: str) -> list:
        """Rozbija klucz 'a.b.c' na listę ['a','b','c']."""
        if not key:
            return []
        return key.split(".")

    def _navigate(self, key: str, create_missing: bool = False) -> (Dict[str, Any], str):
        """
        Zwraca krotkę: (parent_dict, last_key) dla podanej ścieżki.
        Jeśli create_missing, tworzy brakujące słowniki.
        """
        parts = self._parse_path(key)
        if not parts:
            raise ValueError("Klucz nie może być pusty")

        d = self._data
        for part in parts[:-1]:
            if part not in d or not isinstance(d[part], dict):
                if create_missing:
                    d[part] = {}
                else:
                    raise KeyError(f"Klucz '{key}' nie istnieje (brakuje '{part}')")
            d = d[part]
        return d, parts[-1]

    def get(self, key: str, default: Any = None) -> Any:
        """
        Pobiera wartość spod klucza (np. 'database.host').
        Jeśli brak – zwraca default.
        """
        try:
            parent, last = self._navigate(key, create_missing=False)
            if last in parent:
                return parent[last]
            return default
        except (KeyError, ValueError):
            return default

    def set(self, key: str, value: Any) -> None:
        """Ustawia wartość. Klucze mogą zawierać kropki (tworzy pod-słowniki)."""
        parent, last = self._navigate(key, create_missing=True)
        if isinstance(value, dict):
            # Jeśli już istnieje słownik pod tym kluczem, scal zamiast zastępować?
            # Wybieram proste zastępowanie (opcjonalnie można dodać merge)
            parent[last] = value
        else:
            parent[last] = value
        self._dirty = True
        if self.auto_save:
            self.save()

    def delete(self, key: str) -> bool:
        """
        Usuwa klucz (i wartość). Zwraca True, jeśli istniał.
        """
        try:
            parent, last = self._navigate(key, create_missing=False)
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
        """Sprawdza, czy klucz istnieje."""
        return self.get(key, default=object()) is not object()

    def keys(self, prefix: str = "") -> List[str]:
        """
        Zwraca listę kluczy (ostatnich segmentów) w danej sekcji.
        Jeśli prefix pusty – zwraca wszystkie klucze na najwyższym poziomie.
        """
        if not prefix:
            return list(self._data.keys())
        try:
            parent, last = self._navigate(prefix, create_missing=False)
            if isinstance(parent.get(last), dict):
                return list(parent[last].keys())
            else:
                return []
        except (KeyError, ValueError):
            return []

    def as_dict(self) -> Dict[str, Any]:
        """Zwraca całą konfigurację jako głęboką kopię (bezpiecznie)."""
        import copy
        return copy.deepcopy(self._data)

    def update(self, mapping: Dict[str, Any]) -> None:
        """
        Aktualizuje wiele kluczy naraz z płaskiego słownika
        (klucze z kropkami). Np. {"a.b": 1, "x.y.z": "hello"}
        """
        for key, value in mapping.items():
            self.set(key, value)

    def load(self, filepath: Optional[str] = None) -> None:
        """Wczytuje dane z pliku JSON (jeśli nie istnieje – zaczyna od pustego)."""
        if filepath:
            self.filepath = Path(filepath)
        if self.filepath.exists():
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if content:  # pusty plik traktuj jako {}
                        self._data = json.loads(content)
                    else:
                        self._data = {}
            except json.JSONDecodeError as e:
                raise ValueError(f"Błąd parsowania JSON w {self.filepath}: {e}")
        else:
            self._data = {}
        self._dirty = False

    def save(self, filepath: Optional[str] = None) -> None:
        """Zapisuje konfigurację do pliku JSON (tworzy brakujące katalogi)."""
        target = Path(filepath) if filepath else self.filepath
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(target, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=4, ensure_ascii=False)
        self._dirty = False

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._dirty and not self.auto_save:
            self.save()
        return False

    def __str__(self) -> str:
        return json.dumps(self._data, indent=4, ensure_ascii=False)


# ── Przykład użycia ──────────────────────────────────────────
if __name__ == "__main__":
    # Tworzymy konfigurację (plik test_config.json)
    with Config("test_config.json") as cfg:
        # Ustawienia
        cfg.set("app.name", "MójProgram")
        cfg.set("app.version", "1.0.0")
        cfg.set("database.host", "localhost")
        cfg.set("database.port", 5432)
        cfg.set("database.credentials.user", "admin")
        cfg.set("database.credentials.password", "tajne")
        cfg.set("features", ["dark_mode", "export_pdf"])

        # Odczyt
        print("Host DB:", cfg.get("database.host"))
        print("Port DB:", cfg.get("database.port", 3306))  # default
        print("Nieistniejący klucz:", cfg.get("brak.klucza", "domyślna"))

        # Listowanie sekcji
        print("\nKlucze w 'database.credentials':", cfg.keys("database.credentials"))

        # Sprawdzanie
        print("Czy istnieje 'app.name'?", cfg.has("app.name"))
        print("Czy istnieje 'app.autor'?", cfg.has("app.autor"))

        # Usuwanie
        cfg.delete("features")
        print("\nPo usunięciu 'features', dane:", cfg)

        # Aktualizacja wielu naraz
        cfg.update({
            "app.debug": True,
            "app.log_level": "INFO",
            "database.pool_size": 10
        })

        # Zostanie automatycznie zapisane (context manager)

    print("\n✅ Plik 'test_config.json' został zapisany.")
    # Wczytaj jeszcze raz, aby pokazać trwałość
    cfg2 = Config("test_config.json")
    print("Wczytana zawartość:\n", cfg2)