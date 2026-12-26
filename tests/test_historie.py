"""Änderungshistorie: Tabellenkopf, Seitenwechsel, Einträge ohne Änd-ID, Satzzeichen in anderer Schriftgröße."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from bdew_reader.historie.leser import Historienleser, ist_historie, verbinde_satzzeichen  # noqa: E402
from bdew_reader.kern import Seite, Wort  # noqa: E402
from bdew_reader.kern.seite import Flaeche  # noqa: E402

SPALTEN = (70, 110, 200, 300, 400, 500, 600)
KOPF = ("Änd-ID", "Ort", "Bisher", "Neu", "Grund der Anpassung", "Status")
GRAU, WEISS = (0.85, 0.85, 0.85), (1.0,)


def wort(text, x0, oben, groesse=9.0, x1=None):
    breite = ((x1 - x0) if x1 else 4.5 * len(text)) / len(text)
    zeichen = tuple((c, x0 + i * breite, x0 + (i + 1) * breite, oben, groesse) for i, c in enumerate(text))
    return Wort(text=text, x0=x0, x1=x0 + breite * len(text), oben=oben, unten=oben + groesse, schrift="Arial",
                groesse=groesse, farbe=(0.0,), zeichen=zeichen)


def zeile(oben, texte, farbe=WEISS):
    flaechen = [Flaeche(x0=a, oben=oben, x1=b, unten=oben + 20, farbe=farbe) for a, b in zip(SPALTEN, SPALTEN[1:])]
    woerter = []
    for x, text in zip(SPALTEN, texte):
        for w in text.split():
            woerter.append(wort(w, x + 3, oben + 5))
            x = woerter[-1].x1
    return flaechen, woerter


def seite(nummer, *zeilen, kopf=True):
    flaechen, woerter = [], []
    for i, texte in enumerate(((KOPF,) if kopf else ()) + zeilen):
        f, w = zeile(100 + 20 * i, texte, GRAU if texte is KOPF else WEISS)
        flaechen += f
        woerter += w
    return Seite(nummer=nummer, breite=842, hoehe=595, woerter=woerter, flaechen=flaechen)


class TestTabelle(unittest.TestCase):
    def lies(self, *seiten):
        leser = Historienleser()
        for s in seiten:
            leser.nimm(s)
        return leser

    def test_eintraege(self):
        leser = self.lies(seite(5, ("27360", "Kapitel 6.3", "alt", "neu", "Anpassung", "Fehler (19.11.2026)"),
                                ("Ä001", "Kapitel 1", "a", "b", "c", "Genehmigt")))
        self.assertEqual(leser.eintraege[0], {"id": "27360", "ort": "Kapitel 6.3", "bisher": "alt", "neu": "neu",
                                              "grund": "Anpassung", "status": "Fehler (19.11.2026)", "seite": 5})
        self.assertEqual(leser.eintraege[1]["id"], "Ä001")
        self.assertEqual((leser.befunde, leser.hinweise), ([], []))

    def test_seitenwechsel(self):
        # zweite Seite einmal mit, einmal ohne Tabellenkopf
        for kopf in (True, False):
            leser = self.lies(seite(5, ("27360", "Kapitel 6.3", "alt", "neu", "Weil", "Genehmigt")),
                              seite(6, ("", "", "alt2", "", "darum", ""), ("27361", "x", "", "y", "z", "Genehmigt"), kopf=kopf))
            self.assertEqual([e["id"] for e in leser.eintraege], ["27360", "27361"])
            self.assertEqual((leser.eintraege[0]["bisher"], leser.eintraege[0]["grund"]), ("alt alt2", "Weil darum"))
            self.assertEqual(leser.eintraege[1]["seite"], 6)

    def test_eintrag_ohne_id_geht_nicht_verloren(self):
        leser = self.lies(seite(168, ("", "Segment", "alt", "neu", "Grund", "Genehmigt")))
        self.assertEqual([(e["id"], e["neu"]) for e in leser.eintraege], [("", "neu")])
        self.assertEqual(leser.hinweise, ["S. 168: Eintrag ohne Änd-ID"])

    def test_unvollstaendiger_kopf(self):
        s = seite(7, ("27360", "Ort", "a", "b", "c", "Genehmigt"))
        s.woerter = [w for w in s.woerter if w.text != "Status"]
        self.assertIn("Tabellenkopf unvollständig", self.lies(s).befunde[0])

    def test_grundversorgung_ist_kein_kopf(self):
        leser = self.lies(seite(5, ("27360", "Grund- / Ersatz", "a", "b", "c", "Genehmigt")))
        self.assertEqual(leser.eintraege[0]["ort"], "Grund- / Ersatz")


class TestText(unittest.TestCase):
    def test_punkt_in_anderer_groesse(self):
        # ORDRSP AHB 1.1b S. 73: „4“ und „8“ in 9 pt, der Punkt dazwischen in 12 pt
        w = [wort("Kapitel", 112, 392.8, x1=137.2), wort("4", 139.2, 392.8, x1=143.8),
             wort(".", 143.8, 390.55, 12.0, x1=146.8), wort("8", 146.8, 392.8, x1=151.3)]
        self.assertEqual([x.text for x in verbinde_satzzeichen(w)], ["Kapitel", "4.8"])
        self.assertEqual([x.text for x in verbinde_satzzeichen(w[:3])], ["Kapitel", "4", "."])

    def test_startseite(self):
        self.assertTrue(ist_historie("Änd-\nID Ort Änderungen Grund der\nAnpassung Status"))
        self.assertTrue(ist_historie("Änd\ufffeID Ort Grund der Anpassung Status"))      # Trennstrich als Steuerzeichen
        self.assertTrue(ist_historie("Lfd. Nr. Ort Grund der Anpassung Status"))
        self.assertFalse(ist_historie("6 Änderungshistorie ........ 49"))


if __name__ == "__main__":
    unittest.main()
