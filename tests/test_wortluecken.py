"""Tests für Lücken im Wort und Umbrüche in Tabellenzellen."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.kern import Seite, Wort  # noqa: E402
from bdew_reader.kern.seite import schliesse_wortluecken  # noqa: E402
from bdew_reader.kern.umbruch import Wortschatz, verbinde_zeile  # noqa: E402


def wort(text, x0, x1, oben=0.0, groesse=12.0, schrift="Calibri"):
    return Wort(text=text, x0=x0, x1=x1, oben=oben, unten=oben + groesse, groesse=groesse, schrift=schrift)


class TestWortluecken(unittest.TestCase):
    def texte(self, *woerter):
        return [w.text for w in schliesse_wortluecken(list(woerter))]

    def test_luecke_im_wort(self):
        self.assertEqual(self.texte(wort("als", 600.3, 613.5), wort("Tausendertrennz", 616.2, 699.0),
                                    wort("eichen", 699.6, 731.9), wort("das", 734.7, 751.4)),
                         ["als", "Tausendertrennzeichen", "das"])

    def test_nicht_aufeinanderfolgend(self):
        ergebnis = schliesse_wortluecken([wort("Sum", 10, 30), wort("X", 10, 16, oben=40), wort("mene", 30.5, 50),
                                          wort("bene", 50.4, 70)])
        self.assertEqual([(w.text, w.x1) for w in ergebnis], [("Summenebene", 70), ("X", 16)])

    def test_bleibt_getrennt(self):
        self.assertEqual(self.texte(wort("Buchstabe", 150, 201.2), wort("n", 203.9, 210)), ["Buchstabe", "n"])
        self.assertEqual(self.texte(wort("Teil", 10, 30), wort("Eins", 30.5, 50)), ["Teil", "Eins"])
        self.assertEqual(self.texte(wort("Teil", 10, 30, schrift="Calibri-Bold"), wort("eins", 30.5, 50)), ["Teil", "eins"])
        self.assertEqual(self.texte(wort("Teil", 10, 30), wort("eins", 30.5, 50, groesse=8)), ["Teil", "eins"])


class TestWortschatz(unittest.TestCase):
    def setUp(self):
        self.schatz = Wortschatz([Seite(nummer=1, breite=600, hoehe=800, woerter=[
            wort("Ebene", 10, 40), wort("der", 43, 55), wort("Mess", 10, 30, oben=20), wort("werte", 33, 60, oben=20),
            wort("Messwerte", 10, 60, oben=40)])])

    def test_umbruch_in_der_zelle(self):
        self.assertEqual(verbinde_zeile("Ebe", "ne", self.schatz), "Ebene")
        self.assertEqual(verbinde_zeile("Ebe", "ne"), "Ebe ne")                       # ohne Wortschatz keine Entscheidung
        self.assertEqual(verbinde_zeile("Mess", "werte", self.schatz), "Mess werte")   # beide stehen auch für sich
        self.assertEqual(verbinde_zeile("Zei", "le", self.schatz), "Zei le")


if __name__ == "__main__":
    unittest.main()
