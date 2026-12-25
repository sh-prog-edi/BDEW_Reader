"""Tests für den Kern, ohne BDEW-Dokumente (diese liegen nicht im Repository)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.kern import (  # noqa: E402
    Fundstelle, Seite, Wort, ist_grau, ist_weiss, lies_fusszeile, normalisiere, verbinde, zeilen, zeilentext,
)
from bdew_reader.kern.seite import schriftname  # noqa: E402
from bdew_reader.kern.umbruch import schliesse_bindestrich, verbinde_zeile  # noqa: E402


def w(text, x0, oben, schrift="Calibri", groesse=10.0, breite=None):
    breite = breite if breite is not None else 5.0 * len(text)
    return Wort(text=text, x0=x0, x1=x0 + breite, oben=oben, unten=oben + groesse,
                schrift=schrift, groesse=groesse)



class TestText(unittest.TestCase):
    def test_luecke_hinter_bindestrich(self):
        woerter = {"MP-ID", "Ein-", "und", "Auszug", "Use-", "Case"}
        self.assertEqual(schliesse_bindestrich("(MP- ID bei Empfänger)", woerter), "(MP-ID bei Empfänger)")
        self.assertEqual(schliesse_bindestrich("Ein- und Auszug, Use- Case", woerter), "Ein- und Auszug, Use- Case")

    def test_brueche(self):
        self.assertEqual(normalisiere("¼ h-Werte, 1/4 h"), "¼ h-Werte, 1/4 h")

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

    def test_verbinde(self):
        self.assertEqual(verbinde("Dokumenten-/", "Nachrichtenname"), "Dokumenten-/Nachrichtenname")
        self.assertEqual(verbinde("Nachrichten-", "Kopfsegment"), "Nachrichten-Kopfsegment")
        self.assertEqual(verbinde("Verfahren -", "Exit"), "Verfahren - Exit")
        self.assertEqual(verbinde("bzw. -", "absender"), "bzw. -absender")
        self.assertEqual(verbinde("Liefer- oder", "Messstelle"), "Liefer- oder Messstelle")
        self.assertEqual(verbinde("]50.", "000 kWh/a"), "]50.000 kWh/a")
        self.assertEqual(verbinde("Ende.", "Neuer Satz"), "Ende. Neuer Satz")
        self.assertEqual(verbinde("", "a"), "a")
        self.assertEqual(verbinde("a", "b", "\n"), "a\nb")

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

    def test_beruehrende_woerter(self):
        from bdew_reader.kern.seite import verschmelze_beruehrende
        ws = [Wort("Nachrichten", 92.8, 137.3, 100, 110), Wort("-", 137.3, 140.0, 100, 110),
              Wort("Referenznummer", 140.0, 204.0, 100, 110), Wort("M", 211.9, 219.6, 100, 110)]
        self.assertEqual([w.text for w in verschmelze_beruehrende(ws)], ["Nachrichten-Referenznummer", "M"])
        getrennt = [Wort("Beginn", 371, 394, 158, 168), Wort("der", 396, 407, 158, 168)]
        self.assertEqual(len(verschmelze_beruehrende(getrennt)), 2)

    def test_fett_und_normal_nicht_verschmelzen(self):
        from bdew_reader.kern.seite import verschmelze_beruehrende
        ws = [Wort("QUOTES", 181, 211.8, 189, 198, schrift="Calibri-Bold"), Wort("Angebot", 212, 244, 189, 198)]
        self.assertEqual([w.text for w in verschmelze_beruehrende(ws)], ["QUOTES", "Angebot"])

    def test_ueberdeckte_woerter(self):
        # Titelblatt QUOTES-AHB: „1.4b“ wird von „1.3c“ an derselben Stelle verdeckt
        from bdew_reader.kern.seite import ohne_ueberdeckte
        ws = [Wort("Stand", 70, 100, 539.5, 551.5), Wort("1.4b", 254, 275, 539.5, 551.5),
              Wort("1.3c", 254, 274, 539.5, 551.5)]
        self.assertEqual([w.text for w in ohne_ueberdeckte(ws)], ["Stand", "1.3c"])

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


class TestDoppelpunktAmZeilenende(unittest.TestCase):
    def test_uhrzeit_und_edifact(self):
        self.assertEqual(verbinde_zeile("Wenn DTM+155 ≥ 1.1.2026 0:", "00 gesetzlicher"), "Wenn DTM+155 ≥ 1.1.2026 0:00 gesetzlicher")
        self.assertEqual(verbinde_zeile("Wenn STS+Z15+Z13+A99:", "E_0286 in dieser"), "Wenn STS+Z15+Z13+A99:E_0286 in dieser")

    def test_gewoehnlicher_doppelpunkt(self):
        self.assertEqual(verbinde_zeile("[903] Format:", "Möglicher Wert: 1"), "[903] Format: Möglicher Wert: 1")
        self.assertEqual(verbinde_zeile("Möglicher Wert:", "1"), "Möglicher Wert: 1")
        self.assertEqual(verbinde_zeile("im DE3155:", "15 Zeichen"), "im DE3155: 15 Zeichen")


if __name__ == "__main__":
    unittest.main()
