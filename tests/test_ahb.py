"""Tests für den AHB-Katalog mit nachgebauten Seiten (Koordinaten wie in den gültigen AHB)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.ahb.katalog import (  # noqa: E402
    Bedingung, art_der_bedingung, fortsetzung, verbinde_zeile, finde_paketkopf, finde_tabellenkopf, lies_bedingungsspalte,
    lies_paketseiten, verweise_in_pruefispalten,
)
from bdew_reader.kern import Seite, Wort  # noqa: E402


def zeile(oben, *teile, groesse=9.0):
    woerter = []
    for t in teile:
        text, x0 = t[0], t[1]
        woerter.append(Wort(text=text, x0=x0, x1=x0 + 5.0 * len(text), oben=oben, unten=oben + groesse,
                            schrift="Calibri", groesse=groesse))
    return woerter


def seite(nummer, *zeilen_):
    return Seite(nummer=nummer, breite=595, hoehe=842, woerter=[w for z in zeilen_ for w in z])


KOPF = [
    zeile(98, ("EDIFACT", 61), ("Struktur", 93), ("Beschreibung", 168), ("Zählerstand", 317), ("Bedingung", 409)),
    zeile(108, ("Prüfidentifikator", 168), ("13017", 342)),
]
FUSS = zeile(817, ("Version:", 70), ("3.2", 95), ("Seite", 454), ("24", 470), ("von", 479), ("153", 491), groesse=7.0)


class TestTabelle(unittest.TestCase):
    def setUp(self):
        self.s24 = seite(
            24, *KOPF,
            zeile(122, ("Nutzdaten-Kopfsegment", 60)),
            zeile(315, ("UNB", 86), ("0020", 112), ("Datenaustauschreferenz", 168), ("X", 341), ("[918]", 348),
                  ("[918]", 409), ("Format:", 428), ("Zeichen", 456)),
            zeile(325, ("aus", 409), ("UNOC.", 431)),
            zeile(545, ("SG10", 60), ("STS", 86), ("Soll", 323), ("[127]", 337), ("∧", 359), ("[541]", 366),
                  ("[127]", 409), ("wenn", 428), ("ein", 450)),
            zeile(555, ("Korrekturgrund", 409), ("anzugeben", 470), ("ist", 520), ("[541]", 530), ("Hinweis:", 556)),
            zeile(565, ("Ein", 409), ("Korrekturgrund", 425)),
            zeile(570, ("Bedingungen", 409), ("[266]", 459), ("∧", 480)),
            zeile(580, ("[479]", 409), ("an", 430), ("der", 441)),
            zeile(600, ("5.3", 71), ("Übermittlung", 93), ("der", 409), groesse=12.0),
            zeile(620, ("Fließtext", 409), ("ohne", 450), ("Zelle", 480)),
            zeile(742, ("SG1", 60), ("Soll", 327), ("[1]", 342), ("∧", 354), ("[9P0..1]", 290),
                  ("[1]", 409), ("Sofern", 420), ("per", 443)),
            zeile(751, ("[538]", 409), ("Hinweis:", 428), ("Die", 458)),
            zeile(781, ("ursprünglich", 409), ("angefragt", 504)),
            zeile(791, ("X", 340), ("[UB1]", 347)),
            FUSS,
        )
        self.s25 = seite(
            25, *KOPF,
            zeile(129, ("wurden.", 409)),
            zeile(138, ("[529]", 409), ("Hinweis:", 428), ("gemäß", 470), ("[12]", 500), ("zu", 520)),
            FUSS,
        )

    def test_kopf(self):
        k = finde_tabellenkopf(self.s24)
        self.assertEqual((k.bedingung_x, k.pruefis, k.koerper_ab), (409, ["13017"], 117.0))

    def test_kopf_ohne_bedingungsspalte(self):
        s = seite(117,
                  zeile(460, ("EDIFACT", 49), ("Struktur", 82), ("Beschreibung", 156), ("Änderung", 290)),
                  zeile(514, ("Prüfidentifikator", 156), ("44175", 307), ("44176", 369)),
                  zeile(539, ("UNH", 72), ("00003", 128), ("Muss", 306), ("[2]", 330)))
        k = finde_tabellenkopf(s)
        self.assertEqual((k.pruefis, k.bedingung_x, k.bedingung_erschlossen), (["44175", "44176"], 595, False))
        self.assertEqual(lies_bedingungsspalte(s, k), ("", []))
        self.assertEqual(verweise_in_pruefispalten(s, k)[0], {2})

    def test_spalte_ohne_ueberschrift(self):
        # Spalte gefüllt, Überschrift fehlt (UTILMD Gas S. 119): Kante aus dem Inhalt
        s = seite(119,
                  zeile(74, ("EDIFACT", 49), ("Struktur", 82), ("Beschreibung", 156), ("Änderung", 290)),
                  zeile(128, ("Prüfidentifikator", 156), ("44175", 307), ("44176", 369)),
                  zeile(267, ("SG5", 49), ("Muss", 295), ("[590]", 317), ("Muss", 360), ("[590]", 382),
                        ("[590]", 414), ("Hinweis:", 435), ("Es", 468)),
                  zeile(278, ("Marktlokation,", 414), ("welche", 470)),
                  zeile(289, ("zugeordnet", 414.2), ("sind.", 458)))
        k = finde_tabellenkopf(s)
        self.assertEqual((k.bedingung_x, k.bedingung_erschlossen), (414, True))
        self.assertEqual(lies_bedingungsspalte(s, k), ("", [(590, "Hinweis: Es Marktlokation, welche zugeordnet sind.")]))
        self.assertEqual(verweise_in_pruefispalten(s, k)[0], {590})

    def test_eintraege_und_uebertrag(self):
        k24 = finde_tabellenkopf(self.s24)
        uebertrag, e24 = lies_bedingungsspalte(self.s24, k24)
        self.assertEqual(uebertrag, "")
        self.assertEqual(e24, [
            (918, "Format: Zeichen aus UNOC."),
            (127, "wenn ein Korrekturgrund anzugeben ist"),
            (541, "Hinweis: Ein Korrekturgrund Bedingungen [266] ∧ [479] an der"),
            (1, "Sofern per"),
            (538, "Hinweis: Die ursprünglich angefragt"),
        ])
        uebertrag, e25 = lies_bedingungsspalte(self.s25, finde_tabellenkopf(self.s25))
        self.assertEqual(uebertrag, "wurden.")
        self.assertEqual(e25, [(529, "Hinweis: gemäß [12] zu")])      # „gemäß [12]“ ist ein Verweis

    def test_eingerueckte_nummer(self):
        """UTILMD Gas 1.1 S. 105: „[2061]“ steht 7 pt rechts der Kante, beginnt aber einen Eintrag."""
        s = seite(105, *KOPF, zeile(140, ("[651]", 411), ("Hinweis:", 440)), zeile(150, ("selbst", 409)),
                  zeile(160, ("[2061]", 416), ("Segment", 450), ("bzw.", 490)), zeile(170, ("Gruppe", 409)),
                  zeile(180, ("[12]", 416), ("vorhanden", 440)))
        self.assertEqual(lies_bedingungsspalte(s, finde_tabellenkopf(s))[1],
                         [(651, "Hinweis: selbst"), (2061, "Segment bzw. Gruppe [12] vorhanden")])

    def test_verweise(self):
        bed, pak, ub = verweise_in_pruefispalten(self.s24, finde_tabellenkopf(self.s24))
        self.assertEqual(bed, {918, 127, 541, 1})
        self.assertEqual(pak, {9})
        self.assertEqual(ub, {1})


class TestFortsetzung(unittest.TestCase):
    """Tabelle läuft ohne wiederholten Kopf auf der nächsten Seite weiter (APERAK S. 28)."""

    def setUp(self):
        self.vorher = finde_tabellenkopf(seite(27, *KOPF))

    def test_ganze_seite(self):
        s = seite(28,
                  zeile(44, ("APERAK", 57), ("Anwendungshandbuch", 81), groesse=7.0),
                  zeile(87, ("SG4", 60), ("ERC", 86), ("X", 314), ("[500]", 321), ("[500]", 409), ("Hinweis:", 430)),
                  zeile(98, ("Folgeprozesse.", 409)),
                  FUSS)
        k = fortsetzung(s, self.vorher, None)
        self.assertTrue(k.fortsetzung)
        self.assertEqual(lies_bedingungsspalte(s, k), ("", [(500, "Hinweis: Folgeprozesse.")]))
        self.assertEqual(verweise_in_pruefispalten(s, k)[0], {500})

    def test_bis_zur_ueberschrift_und_zum_eigenen_kopf(self):
        s = seite(44,
                  zeile(39, ("MSCONS", 57), groesse=7.0),
                  zeile(74, ("wurden.", 409)),
                  zeile(84, ("[84]", 409), ("Wenn", 430)),
                  zeile(150, ("4.2", 57), ("Anwendungsfall", 80), groesse=12.0),
                  zeile(170, ("Text", 57), ("[9]", 409), groesse=12.0),
                  zeile(300, ("EDIFACT", 61), ("Struktur", 93), ("Beschreibung", 168), ("Bedingung", 409)),
                  zeile(310, ("Prüfidentifikator", 168), ("13018", 342)),
                  FUSS)
        eigener = finde_tabellenkopf(s)
        k = fortsetzung(s, self.vorher, eigener)
        self.assertEqual(k.bis, 150)
        self.assertEqual(lies_bedingungsspalte(s, k), ("wurden.", [(84, "Wenn")]))

    def test_seite_beginnt_mit_ueberschrift(self):
        s = seite(30, zeile(44, ("APERAK", 57), groesse=7.0),
                  zeile(80, ("5", 57), ("Änderungshistorie", 70), groesse=12.0), FUSS)
        self.assertIsNone(fortsetzung(s, self.vorher, None))


class TestKatalog(unittest.TestCase):
    def test_varianten(self):
        b = Bedingung(nr=538)
        b.fuege_hinzu("Hinweis: anzugeben, wenn angefragt wurden.", 24, "tabelle")
        b.fuege_hinzu("Hinweis: anzu- geben, wenn  angefragt wurden.", 52, "tabelle")   # Trennung/Leerraum gleich
        b.fuege_hinzu("Hinweis: anzugeben, wenn angefragt wurden.", 70, "paketuebersicht")
        b.fuege_hinzu("Hinweis: anders.", 111, "tabelle")
        d = b.als_dict()
        self.assertEqual(d["seiten"], [24, 52, 70, 111])
        self.assertEqual(d["text"], "Hinweis: anzugeben, wenn angefragt wurden.")
        self.assertEqual([v["seiten"] for v in d["varianten"]], [[24, 52, 70], [111]])
        self.assertEqual(d["varianten"][0]["orte"], ["paketuebersicht", "tabelle"])
        einfach = Bedingung(nr=1)
        einfach.fuege_hinzu("Text", 3, "tabelle")
        self.assertEqual(einfach.als_dict()["varianten"], [])

    def test_silbentrennung(self):
        self.assertEqual(verbinde_zeile("nicht vor-", "handen ist"), "nicht vorhanden ist")
        self.assertEqual(verbinde_zeile("Ein-", "und Auszug"), "Ein- und Auszug")
        self.assertEqual(verbinde_zeile("Produkt Ad-", "hoc-Steuerkanal)"), "Produkt Ad-hoc-Steuerkanal)")
        self.assertEqual(verbinde_zeile("ausfall-arbeits-", "summen-zeitreihe"), "ausfall-arbeits-summen-zeitreihe")
        self.assertEqual(verbinde_zeile("gibt es nur bei", "- Marktlokationen"), "gibt es nur bei - Marktlokationen")
        self.assertEqual(verbinde_zeile("Syntaxfehler", "-meldung"), "Syntaxfehler-meldung")
        self.assertEqual(verbinde_zeile("NAD+MR (Markt-", "Lokation)"), "NAD+MR (Markt-Lokation)")

    def test_art(self):
        self.assertEqual([art_der_bedingung(n) for n in (1, 499, 500, 899, 931, 2061, 1500)],
                         ["voraussetzung", "voraussetzung", "hinweis", "hinweis", "format",
                          "wiederholbarkeit", "sonstige"])


class TestPakete(unittest.TestCase):
    def test_paketuebersicht(self):
        s8 = seite(
            8,
            zeile(98, ("Paket", 75), ("Paketvoraussetzung(en)", 114), ("Bedingungen", 233)),
            zeile(118, ("[1P]", 75), ("--", 114), ("Hinweis:", 233), ("Standardpaket", 266)),
            zeile(158, ("[2P]", 75), ("[301]", 114), ("⊻", 135), ("[315]", 143), ("[301]", 233), ("Wenn", 254),
                  ("BGM+E03", 278)),
            zeile(170, ("vorhanden", 233)),
            zeile(182, ("[315]", 233), ("Wenn", 254), ("BGM+Z88", 278)),
            zeile(790, ("[3P]", 75), ("[315]", 114), ("∧", 135)),
            FUSS,
        )
        s10 = seite(
            10,
            zeile(98, ("Paket", 75), ("Paketvoraussetzung(en)", 114), ("Bedingungen", 233)),
            zeile(118, ("[4P]", 75), ("[7]", 114), ("[7]", 233), ("Wenn", 250)),
            zeile(181, ("3", 71), ("Ausprägungen", 93), groesse=12.0),
            zeile(209, ("Für", 71), ("die", 90), ("Verwendung", 108), ("Bedingungen", 240), groesse=12.0),
            zeile(225, ("Vorgehensweise", 120), ("empfohlen", 240), groesse=12.0),
            FUSS,
        )
        s9 = seite(
            9,
            zeile(98, ("Paket", 75), ("Paketvoraussetzung(en)", 114), ("Bedingungen", 233)),
            zeile(118, ("[2014]", 114), ("[2014]", 233), ("Mindestens", 259), ("einmal", 300)),
            FUSS,
        )
        pakete, texte = lies_paketseiten([(s8, finde_paketkopf(s8)), (s9, finde_paketkopf(s9))])
        self.assertEqual([p.als_dict()["nr"] for p in pakete], ["1P", "2P", "3P"])
        p1, p2, p3 = pakete
        self.assertEqual((p1.voraussetzung, p1.bedingungen, p1.hinweis), ("", [], "Hinweis: Standardpaket"))
        self.assertEqual((p2.voraussetzung, p2.bedingungen), ("[301] ⊻ [315]", [301, 315]))
        self.assertEqual((p3.voraussetzung, p3.bedingungen), ("[315] ∧ [2014]", [2014]))
        self.assertEqual([p.text for p in pakete], ["Hinweis: Standardpaket", "[301] Wenn BGM+E03 vorhanden\n[315] Wenn BGM+Z88",
                                                    "[2014] Mindestens einmal"])
        self.assertEqual(texte, [(301, "Wenn BGM+E03 vorhanden", 8), (315, "Wenn BGM+Z88", 8),
                                 (2014, "Mindestens einmal", 9)])
        # Übersicht endet an der Kapitelüberschrift, Fließtext danach wird nicht gelesen
        pakete, texte = lies_paketseiten([(s10, finde_paketkopf(s10))])
        self.assertEqual((pakete[0].voraussetzung, texte), ("[7]", [(7, "Wenn", 10)]))


if __name__ == "__main__":
    unittest.main()
