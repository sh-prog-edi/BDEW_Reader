"""Prüft die Paketgrenzen: Leser importieren nur den Kern, nie einander.

Regeln:
- kern: kein Import aus bdew_reader.<leser> oder bdew_reader.cockpit
- mig, ahb, ebd, codelisten, pid, historie: nur bdew_reader.kern (und das eigene Paket)
- cockpit: darf alles
"""

import ast
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "bdew_reader"
LESER = ("mig", "ahb", "ebd", "codelisten", "pid", "historie")
ALLE = ("kern", *LESER, "cockpit")


def _importe(datei: Path, paket: str) -> set[str]:
    """Liefert die bdew_reader-Unterpakete, die eine Datei importiert."""
    baum = ast.parse(datei.read_text(encoding="utf-8"), filename=str(datei))
    gefunden: set[str] = set()
    for knoten in ast.walk(baum):
        namen: list[str] = []
        if isinstance(knoten, ast.Import):
            namen = [a.name for a in knoten.names]
        elif isinstance(knoten, ast.ImportFrom):
            if knoten.level and knoten.level > 0:
                # relativer Import: Ebene 1 = eigenes Paket, Ebene 2 = bdew_reader
                if knoten.level == 1:
                    continue
                ziel = (knoten.module or "").split(".")[0]
                if ziel:
                    namen = [f"bdew_reader.{ziel}"]
                else:
                    namen = [f"bdew_reader.{a.name}" for a in knoten.names]
            else:
                namen = [knoten.module or ""]
        for name in namen:
            teile = name.split(".")
            if teile[0] == "bdew_reader" and len(teile) > 1 and teile[1] in ALLE:
                if teile[1] != paket:
                    gefunden.add(teile[1])
    return gefunden


class TestGrenzen(unittest.TestCase):
    def test_pakete_vorhanden(self):
        for paket in ALLE:
            self.assertTrue((SRC / paket / "__init__.py").exists(), paket)

    def test_kern_kennt_keine_leser(self):
        for datei in (SRC / "kern").rglob("*.py"):
            with self.subTest(datei=datei.name):
                self.assertEqual(_importe(datei, "kern"), set())

    def test_leser_importieren_nur_kern(self):
        for paket in LESER:
            for datei in (SRC / paket).rglob("*.py"):
                with self.subTest(paket=paket, datei=datei.name):
                    self.assertLessEqual(_importe(datei, paket), {"kern"})


if __name__ == "__main__":
    unittest.main()
