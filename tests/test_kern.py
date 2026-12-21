"""Tests für den Kern, ohne BDEW-Dokumente (diese liegen nicht im Repository)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.kern import (  # noqa: E402
    Fundstelle, Seite, Wort, ist_grau, ist_weiss, lies_fusszeile, normalisiere, zeilen, zeilentext,
)
from bdew_reader.kern.seite import schriftname  # noqa: E402


def w(text, x0, oben, schrift="Calibri", groesse=10.0, breite=None):
    breite = breite if breite is not None else 5.0 * len(text)
    return Wort(text=text, x0=x0, x1=x0 + breite, oben=oben, unten=oben + groesse,
                schrift=schrift, groesse=groesse)


class TestText(unittest.TestCase):
    def test_ligaturen(self):
        self.assertEqual(normalisiere("Veröﬀentlichung"), "Veröffentlichung")
        self.assertEqual(normalisiere("ﬁnal ﬂach"), "final flach")

    def test_leerraum_und_unsichtbares(self):
        self.assertEqual(normalisiere("  a\u00a0\u00a0b\n c\u00ad\u200b "), "a b c")
        self.assertEqual(normalisiere(""), "")

    def test_weiss(self):
        self.assertTrue(ist_weiss((1.0,)))
        self.assertTrue(ist_weiss((1, 1, 1)))
        self.assertTrue(ist_weiss((0, 0, 0, 0)))
        self.assertTrue(ist_weiss(1))
        self.assertFalse(ist_weiss((0.0,)))
        self.assertFalse(ist_weiss((0.761, 0.0, 0.0)))
        self.assertFalse(ist_weiss(None))
        self.assertFalse(ist_weiss((0, 0, 0, 1)))

    def test_grau(self):
        self.assertTrue(ist_grau((0.502,)))
        self.assertFalse(ist_grau((0.0,)))
        self.assertFalse(ist_grau((0.71, 0.753, 0.788)))


class TestSeite(unittest.TestCase):
    def test_schriftname(self):
        self.assertEqual(schriftname("ABCDEF+Calibri-Bold"), "Calibri-Bold")
        self.assertEqual(schriftname("Calibri"), "Calibri")

    def test_schriftmerkmale(self):
        self.assertTrue(w("Z14", 340, 100, "Calibri-Bold").fett)
        self.assertTrue(w("Hinweis", 318, 100, "Calibri-Italic").kursiv)
        self.assertFalse(w("Text", 318, 100).fett)

    def test_zeilen(self):
        woerter = [w("b", 100, 50.5), w("a", 60, 50.0), w("c", 60, 70.0)]
        z = zeilen(woerter)
        self.assertEqual([zeilentext(x) for x in z], ["a b", "c"])

    def test_quer(self):
        self.assertTrue(Seite(1, 842, 595).quer)
        self.assertFalse(Seite(1, 595, 842).quer)

    def test_fusszeile_mig(self):
        s = Seite(27, 595, 842, [
            w("Bez", 60, 783, groesse=7.0),  # Legende, kein Fuß-Treffer
            w("Version:", 60, 821, groesse=7.0), w("S2.2", 95, 821, groesse=7.0),
            w("19.11.2026", 280, 821, groesse=7.0),
            w("Seite:", 480, 821, groesse=7.0), w("27", 505, 821, groesse=7.0),
            w("/", 515, 821, groesse=7.0), w("538", 520, 821, groesse=7.0),
        ])
        f = lies_fusszeile(s)
        self.assertEqual((f.version, f.stand, f.seite, f.seiten_gesamt), ("S2.2", "19.11.2026", 27, 538))

    def test_fusszeile_ahb(self):
        s = Seite(24, 595, 842, [
            w("19.11.2026", 280, 815, groesse=7.0),
            w("Seite", 480, 815, groesse=7.0), w("24", 500, 815, groesse=7.0),
            w("von", 510, 815, groesse=7.0), w("153", 525, 815, groesse=7.0),
            w("Version:", 60, 817, groesse=7.0), w("3.2", 95, 817, groesse=7.0),
        ])
        f = lies_fusszeile(s)
        self.assertEqual((f.version, f.stand, f.seite, f.seiten_gesamt), ("3.2", "19.11.2026", 24, 153))

    def test_fusszeile_fehlt(self):
        f = lies_fusszeile(Seite(1, 595, 842, [w("Inhalt", 60, 400)]))
        self.assertIsNone(f.seite)


class TestFundstelle(unittest.TestCase):
    def test_dict_und_text(self):
        f = Fundstelle("UTILMD_MIG_Strom_S2_2_Fehlerkorrektur_20261119.pdf", "S2.2", "19.11.2026", 62)
        self.assertEqual(f.als_dict()["seite"], 62)
        self.assertIn("S. 62", str(f))


if __name__ == "__main__":
    unittest.main()
