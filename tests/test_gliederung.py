"""Tests für Überschriften und Inhaltsverzeichnis (kern.gliederung)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.kern import Wort  # noqa: E402
from bdew_reader.kern.gliederung import Inhaltsverzeichnis, mit_fortsetzung, ueberschrift  # noqa: E402


def zeile(text, x0=69.5, oben=100.0, fett=True):
    woerter, x = [], x0
    for t in text.split():
        woerter.append(Wort(text=t, x0=x, x1=x + 5 * len(t), oben=oben, unten=oben + 12,
                            schrift="Calibri-Bold" if fett else "Calibri", groesse=12, zeichen=()))
        x += 5 * len(t) + 4
    return woerter


class TestUeberschrift(unittest.TestCase):
    def test_querformat(self):
        # Konfigurationen S. 60: Rand 85,1 statt 69,5 pt
        self.assertEqual(ueberschrift(zeile("7 Produkte zur Bestellung", x0=85.1)), ("7", "Produkte zur Bestellung"))

    def test_nummer_am_titel(self):
        self.assertEqual(ueberschrift(zeile("4.10Summenmessung mit Erzeugung")),
                         ("4.10", "Summenmessung mit Erzeugung"))

    def test_keine_ueberschrift(self):
        self.assertIsNone(ueberschrift(zeile("7 Produkte", fett=False)))
        self.assertIsNone(ueberschrift(zeile("7 Produkte", x0=113)))
        self.assertIsNone(ueberschrift(zeile("7 Produkte .......... 60")))

    def test_zwei_zeilen(self):
        erste = zeile("3.2 Informationen zusätzlich zu Ka-", oben=107)
        zweite = zeile("pitel 3.1", x0=erste[1].x0, oben=121)
        z = mit_fortsetzung([erste, zweite])
        self.assertEqual(len(z), 1)
        self.assertEqual(ueberschrift(z[0]), ("3.2", "Informationen zusätzlich zu Kapitel 3.1"))


class TestInhaltsverzeichnis(unittest.TestCase):
    def test_eintraege_und_pruefung(self):
        i = Inhaltsverzeichnis()
        self.assertFalse(i.nimm(zeile("Vorwort ohne Verzeichnis")))
        self.assertTrue(i.nimm(zeile("1 Einleitung ........ 5", oben=100) + zeile("2 Codelisten der", oben=120)
                               + zeile("Konfigurationen .. 17", oben=134) + zeile("7 Produkte ....... 60", oben=150)))
        self.assertFalse(i.nimm(zeile("1 Einleitung")))
        self.assertFalse(i.nimm(zeile("Formular ........ 5")))      # nach dem Verzeichnis kommt keines mehr
        self.assertEqual([(e["nummer"], e["titel"], e["seite"]) for e in i.eintraege],
                         [("1", "Einleitung", 5), ("2", "Codelisten der Konfigurationen", 17), ("7", "Produkte", 60)])
        p = i.pruefe({"1": 5, "2": 16})
        self.assertEqual([k["nummer"] for k in p["kapitel_fehlt"]], ["7"])
        self.assertEqual(p["kapitel_seite_abweichend"], [{"nummer": "2", "inhalt": 17, "gefunden": 16}])


if __name__ == "__main__":
    unittest.main()
