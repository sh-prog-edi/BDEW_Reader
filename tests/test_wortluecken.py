"""Tests für Lücken im Wort und Umbrüche in Tabellenzellen."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.kern import Seite, Wort  # noqa: E402
from bdew_reader.kern.seite import schliesse_wortluecken  # noqa: E402
from bdew_reader.kern.umbruch import Wortschatz, berichtige_trennung, verbinde_zeile  # noqa: E402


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


    def test_luecke_in_der_zahl(self):
        self.assertEqual(self.texte(wort("01.0", 10, 30), wort("6.2025", 30.4, 60), wort("0", 64, 69), wort("0:00", 69.3, 90)),
                         ["01.06.2025", "00:00"])


class TestTrennung(unittest.TestCase):
    WOERTER = {"Artikel-ID", "MaBiS-ZP", "Ad-hoc-Steuerkanal", "Gruppenartikel", "INVOIC", "hoc-Steuerkanal", "Adhoc"}

    def test_berichtigt(self):
        for alt, neu in (("die Ar-tikel-ID, wenn", "die Artikel-ID, wenn"), ("(Ma-BiS-ZP)?", "(MaBiS-ZP)?"),
                         ("Grup-penartikel-ID", "Gruppenartikel-ID"), ("in der IN-VOIC", "in der INVOIC")):
            self.assertEqual(berichtige_trennung(alt, self.WOERTER), neu)

    def test_bleibt(self):
        for text in ("Artikel-ID", "Ad-hoc-Steuerkanal", "Ein- und Auszug", "Kopf-Ebene", "gibt es - nicht"):
            self.assertEqual(berichtige_trennung(text, self.WOERTER), text)


class TestWortschatz(unittest.TestCase):
    def setUp(self):
        self.schatz = Wortschatz([Seite(nummer=1, breite=600, hoehe=800, woerter=[
            wort("Ebene", 10, 40), wort("der", 43, 55), wort("Mess", 10, 30, oben=20), wort("werte", 33, 60, oben=20),
            wort("Messwerte", 10, 60, oben=40)])])

    def test_umbruch_in_der_zelle(self):
        self.assertEqual(verbinde_zeile("Ebe", "ne", self.schatz), "Ebene")
        self.assertEqual(verbinde_zeile("Ebe", "ne"), "Ebe ne")                       # ohne Wortschatz keine Entscheidung
        self.assertEqual(verbinde_zeile("Mess", "werte", self.schatz), "Mess werte")   # beide stehen auch für sich

    def test_bindestrich_nach_nicht(self):
        self.assertEqual(verbinde_zeile("wird nicht-", "tranchiert abgebildet"), "wird nicht-tranchiert abgebildet")
        self.assertEqual(verbinde_zeile("Marktlokation (nicht-", "tranchiert)"), "Marktlokation (nicht-tranchiert)")
        self.assertEqual(verbinde_zeile("vernicht-", "tet"), "vernichttet")            # nur als eigenes Wort
        schatz = Wortschatz()
        schatz.alle = {"Nichtverfügbarkeit"}
        self.assertEqual(verbinde_zeile("Nicht-", "verfügbarkeit", schatz), "Nichtverfügbarkeit")
        self.assertEqual(verbinde_zeile("Zei", "le", self.schatz), "Zei le")


if __name__ == "__main__":
    unittest.main()
