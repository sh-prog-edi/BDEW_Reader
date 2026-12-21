"""Tests für den MIG-Leser mit nachgebauten Seiten.

Die BDEW-Dokumente liegen nicht im Repository. Die Seiten hier bilden den
Aufbau nach (Koordinaten wie in den gültigen MIG, siehe docs/PDF_AUFBAU.md).
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.kern import Seite, Wort  # noqa: E402
from bdew_reader.mig.layout import lies_layout  # noqa: E402
from bdew_reader.mig.struktur import baue_baum, lies_strukturzeilen, segmentpfade  # noqa: E402

N, F, K, C = "Calibri", "Calibri-Bold", "Calibri-Italic", "CourierNewPSMT"


def wort(text, x0, oben, schrift=N, x1=None, groesse=10.0):
    x1 = x1 if x1 is not None else x0 + 5.0 * len(text)
    return Wort(text=text, x0=x0, x1=x1, oben=oben, unten=oben + groesse, schrift=schrift, groesse=groesse)


def zeile(oben, *teile):
    """teile: (text, x0[, schrift[, x1]])"""
    return [wort(t[0], t[1], oben, *(t[2:] if len(t) > 2 else ())) for t in teile]


def seite(nummer, *zeilen_):
    woerter = [w for z in zeilen_ for w in z]
    return Seite(nummer=nummer, breite=595, hoehe=842, woerter=woerter)


STRUKTURKOPF = zeile(129, ("Zähler", 92, F), ("Nr", 128, F), ("Bez", 154, F), ("Sta", 183, F), ("BDEW", 202, F),
                     ("Sta", 247, F), ("BDEW", 281, F), ("Ebene", 317, F), ("Inhalt", 349, F))


def strukturzeile(oben, zaehler, nr, bez, st, sb, ms, mb, eb, *inhalt):
    teile = [(zaehler, 95)]
    if nr:
        teile.append((nr, 119))
    teile += [(bez, 152, F), (st, 188), (sb, 212, F), (ms, 250), (mb, 291, F), (eb, 325)]
    x = 348
    for w in inhalt:
        teile.append((w, x))
        x += 6 * len(w)
    return zeile(oben, *teile)


class TestStruktur(unittest.TestCase):
    def setUp(self):
        self.seite = seite(
            3, STRUKTURKOPF,
            strukturzeile(147, "0010", "00001", "UNH", "M", "M", "1", "1", "0", "Nachrichten-Kopfsegment"),
            strukturzeile(162, "0020", "00002", "BGM", "M", "M", "1", "1", "0", "Beginn"),
            strukturzeile(177, "0030", "00003", "DTM", "M", "M", "9", "1", "1", "Nachrichtendatum"),
            strukturzeile(192, "0070", None, "SG1", "C", "R", "9", "1", "1", "Referenz"),
            strukturzeile(207, "0080", "00004", "RFF", "M", "M", "1", "1", "1", "Referenz"),
            strukturzeile(222, "0090", "00005", "DTM", "C", "D", "1", "1", "2", "Referenzdatum"),
            strukturzeile(237, "0100", None, "SG2", "C", "R", "99", "1", "1", "MP-ID"),
            strukturzeile(252, "0110", "00006", "NAD", "M", "M", "1", "1", "1", "MP-ID", "Absender"),
            zeile(263, ("mit", 348), ("Fortsetzung", 370)),
            strukturzeile(278, "0120", None, "SG3", "C", "D", "5", "1", "2", "Kontakt"),
            strukturzeile(293, "0130", "00007", "CTA", "M", "M", "1", "1", "2", "Ansprechpartner"),
            strukturzeile(308, "0200", "00008", "UNT", "M", "M", "1", "1", "0", "Nachrichten-Endesegment"),
        )

    def test_zeilen(self):
        e, w = lies_strukturzeilen([self.seite])
        self.assertEqual(w, [])
        self.assertEqual(sum(1 for x in e if x.art == "segment"), 8)
        self.assertEqual(sum(1 for x in e if x.art == "gruppe"), 3)
        nad = next(x for x in e if x.nr == "00006")
        self.assertEqual(nad.inhalt, "MP-ID Absender mit Fortsetzung")
        sg2 = next(x for x in e if x.bez == "SG2")
        self.assertEqual((sg2.status_std, sg2.status_bdew, sg2.maxwdh_std, sg2.maxwdh_bdew, sg2.ebene),
                         ("C", "R", 99, 1, 1))

    def test_baum(self):
        e, _ = lies_strukturzeilen([self.seite])
        pfade = segmentpfade(baue_baum(e))
        self.assertEqual(pfade["00001"], [])
        self.assertEqual(pfade["00003"], [])            # DTM Ebene 1 ohne Gruppe
        self.assertEqual(pfade["00004"], ["SG1"])       # Startsegment
        self.assertEqual(pfade["00005"], ["SG1"])
        self.assertEqual(pfade["00006"], ["SG2"])
        self.assertEqual(pfade["00007"], ["SG2", "SG3"])
        self.assertEqual(pfade["00008"], [])


LAYOUTKOPF = [
    zeile(87, ("Segmentlayout", 62, F)),
    zeile(130, ("Zähler", 61, F), ("Nr", 101, F), ("Bez", 144, F), ("St", 193, F), ("MaxWdh", 211, F),
          ("St", 266, F), ("MaxWdh", 285, F), ("Ebene", 334, F), ("Name", 395, F)),
]
TABELLENKOPF = lambda oben: zeile(oben, ("Bez", 60), ("Name", 93), ("St", 212), ("Format", 223),  # noqa: E731
                                  ("St", 266), ("Format", 278), ("Anwendung", 318), ("/", 364), ("Bemerkung", 369))


def code(oben, c, *name, schrift=F):
    breite = 5.0 * len(c)
    teile = [(c, 355 - breite, F, 355)]
    x = 360
    for w in name:
        teile.append((w, x, schrift))
        x += 6 * len(w)
    return zeile(oben, *teile)


class TestLayout(unittest.TestCase):
    def setUp(self):
        s27 = seite(
            27, *LAYOUTKOPF,
            zeile(153, ("BGM", 135, F)),
            zeile(158, ("0020", 66), ("00004", 94), ("M", 193), ("1", 226), ("M", 267), ("1", 300), ("0", 344),
                  ("Beginn", 371, F), ("der", 396, F), ("Nachricht", 409, F)),
            TABELLENKOPF(191),
            zeile(204, ("BGM", 60)),
            zeile(218, ("C002", 60), ("Dokumenten-/", 93), ("C", 212), ("R", 268)),
            zeile(229, ("Nachrichtenname", 93)),
            zeile(241, ("1001", 64), ("Dokumentenname,", 93), ("Code", 165), ("C", 212), ("an..3", 223),
                  ("R", 268), ("an..3", 278), ("Hier", 318, K), ("wird", 335, K)),
            code(274, "E01", "Anmeldungen"),
            zeile(285, ("Dient", 360), ("der", 382), ("Mitteilung.", 396)),
            code(296, "E_0004", "EBD", "Nr.", "E_0004"),
            # Fußzeile
            zeile(821, ("Version:", 60, N, None, 7.0), ("S2.2", 95, N, None, 7.0), ("Seite:", 480, N, None, 7.0),
                  ("27", 505, N, None, 7.0), ("/", 515, N, None, 7.0), ("538", 520, N, None, 7.0)),
        )
        s28 = seite(
            28, *LAYOUTKOPF[:1],
            TABELLENKOPF(131),
            code(143, "Z14", "Stammdaten"),
            zeile(320, ("C106", 60), ("Dokumenten-/Nachrichten-", 93), ("C", 212), ("R", 268)),
            zeile(342, ("1004", 64), ("Dokumentennummer", 93), ("C", 212), ("an..70", 223), ("R", 268),
                  ("an..35", 278), ("EDI-Nachrichtennummer", 318, K)),
            zeile(353, ("vom", 318, K), ("Absender", 340, K)),
            zeile(370, ("Bemerkung:", 58, F)),
            zeile(381, ("Erste", 58), ("Zeile", 90)),
            zeile(392, ("weiter.", 58)),
            zeile(414, ("Neuer", 58), ("Absatz.", 90)),
            zeile(485, ("Beispiel:", 58, F)),
            zeile(494, ("BGM+E01+MKIDI5422'", 58, C)),
            zeile(512, ("Dieses", 58, C), ("Beispiel.", 92, C)),
            zeile(560, ("0180", 66), ("SG4", 142, F), ("C", 193), ("99999", 217), ("D", 267), ("1", 300),
                  ("1", 344), ("Identifikation", 372, F)),
            zeile(588, ("IDE", 140, F)),
            zeile(592, ("0190", 66), ("00010", 94), ("M", 193), ("1", 226), ("M", 267), ("1", 300), ("1", 344),
                  ("Identifikation", 371, F), ("einer", 418, F)),
            zeile(603, ("Liste", 371, F)),
            TABELLENKOPF(625),
            zeile(639, ("IDE", 60)),
            zeile(653, ("7495", 61), ("Objekt,", 93), ("Qualifier", 121), ("M", 212), ("an..3", 223), ("M", 266),
                  ("an..3", 278), ("Z01", 340, F, 355), ("Liste", 360, F)),
            zeile(665, ("C206", 60), ("Identifikationsnummer", 93), ("C", 212), ("R", 268)),
            zeile(676, ("7402", 64), ("Objekt,", 93), ("Identifikation", 121), ("M", 212), ("an..35", 223),
                  ("M", 266), ("an..35", 278), ("Listennummer", 318)),
        )
        self.segmente, self.warnungen = lies_layout([s27, s28])

    def test_ohne_warnungen(self):
        self.assertEqual(self.warnungen, [])
        self.assertEqual([s.nr for s in self.segmente], ["00004", "00010"])

    def test_segmentkopf(self):
        bgm, ide = self.segmente
        self.assertEqual((bgm.bez, bgm.name, bgm.status_std, bgm.maxwdh_std, bgm.status_bdew, bgm.ebene),
                         ("BGM", "Beginn der Nachricht", "M", 1, "M", 0))
        self.assertEqual((bgm.seite_von, bgm.seite_bis), (27, 28))
        self.assertIsNone(bgm.gruppe)
        self.assertEqual((ide.bez, ide.name, ide.gruppe, ide.gruppe_zaehler), ("IDE", "Identifikation einer Liste", "SG4", "0180"))

    def test_elemente_und_stellen(self):
        bgm = self.segmente[0]
        c002, c106 = bgm.elemente
        self.assertEqual((c002.art, c002.bez, c002.name, c002.stelle), ("gruppe", "C002", "Dokumenten-/Nachrichtenname", [1]))
        de1001 = c002.komponenten[0]
        self.assertEqual((de1001.bez, de1001.stelle, de1001.status_std, de1001.format_std,
                          de1001.status_bdew, de1001.format_bdew),
                         ("1001", [1, 1], "C", "an..3", "R", "an..3"))
        self.assertEqual(de1001.anwendung, "Hier wird")
        self.assertEqual(c106.komponenten[0].stelle, [2, 1])
        self.assertEqual(c106.komponenten[0].anwendung, "EDI-Nachrichtennummer vom Absender")

    def test_codes(self):
        codes = self.segmente[0].elemente[0].komponenten[0].codes
        self.assertEqual([c.code for c in codes], ["E01", "E_0004", "Z14"])
        self.assertEqual(codes[0].name, "Anmeldungen")
        self.assertEqual(codes[0].beschreibung, "Dient der Mitteilung.")
        self.assertEqual(codes[1].name, "EBD Nr. E_0004")
        self.assertEqual((codes[2].name, codes[2].seite), ("Stammdaten", 28))

    def test_bemerkung_und_beispiel(self):
        bgm = self.segmente[0]
        self.assertEqual(bgm.bemerkung, "Erste Zeile weiter.\nNeuer Absatz.")
        self.assertEqual(bgm.beispiel_segmente, ["BGM+E01+MKIDI5422'"])
        self.assertEqual(bgm.beispiel_text, "Dieses Beispiel.")

    def test_einzelnes_element_und_code_in_gruppe(self):
        ide = self.segmente[1]
        de7495, c206 = ide.elemente
        self.assertEqual((de7495.art, de7495.stelle), ("element", [1]))
        self.assertEqual([c.code for c in de7495.codes], ["Z01"])
        self.assertEqual(c206.komponenten[0].stelle, [2, 1])
        self.assertEqual(c206.komponenten[0].anwendung, "Listennummer")


class TestSonderfaelle(unittest.TestCase):
    """Umbrochene Codes und mehrzeilige Beispielsegmente."""

    def setUp(self):
        s = seite(
            75, *LAYOUTKOPF,
            zeile(153, ("CCI", 135, F)),
            zeile(158, ("0400", 66), ("00059", 94), ("C", 193), ("99", 226), ("R", 267), ("1", 300), ("2", 344),
                  ("Merkmal", 371, F)),
            TABELLENKOPF(191),
            zeile(204, ("CCI", 60)),
            zeile(330, ("0032", 61), ("Austauschvereinbarungskennu", 93, N, 205), ("C", 212), ("an..35", 223)),
            zeile(341, ("ng", 93)),
            zeile(345 + 10, ("7037", 61), ("Merkmal,", 93), ("Code", 130), ("M", 212), ("an..17", 223), ("M", 266),
                  ("an..17", 278)),
            zeile(368, ("GABi-", 334, F, 355), ("Nominierungsersatzverfahren", 360, F), ("-", 474, F), ("Exit", 479, F)),
            zeile(379, ("RLMNEV", 322, F, 355), ("Hinweis", 360, F)),
            zeile(390, ("Beschreibung.", 360)),
            zeile(401, ("GABi-", 334, F, 355), ("RLM-Kunde", 360, F)),
            zeile(412, ("RLMmT", 326, F, 355)),
            zeile(485, ("Beispiel:", 58, F)),
            zeile(494, ("FTX+AAO+++Die", 59, C), ("Marktlokation", 126, C), ("ist", 193, C)),
            zeile(503, ("bekannt'", 59, C)),
            zeile(512, ("CCI+++Z17:GABi-SLPana'", 58, C)),
            zeile(530, ("Erläuterung.", 58, C)),
        )
        self.segmente, self.warnungen = lies_layout([s])

    def test_umbrochene_codes(self):
        self.assertEqual(self.warnungen, [])
        self.assertEqual(self.segmente[0].elemente[0].name, "Austauschvereinbarungskennung")
        codes = self.segmente[0].elemente[1].codes
        self.assertEqual([c.code for c in codes], ["GABi-RLMNEV", "GABi-RLMmT"])
        self.assertEqual(codes[0].name, "Nominierungsersatzverfahren - Exit Hinweis")
        self.assertEqual(codes[0].beschreibung, "Beschreibung.")
        self.assertEqual(codes[1].name, "RLM-Kunde")

    def test_mehrzeiliges_beispiel(self):
        s = self.segmente[0]
        self.assertEqual([e.stelle for e in s.elemente], [[1], [2]])
        self.assertEqual(s.beispiel_segmente, ["FTX+AAO+++Die Marktlokation ist bekannt'", "CCI+++Z17:GABi-SLPana'"])
        self.assertEqual(s.beispiel_text, "Erläuterung.")


if __name__ == "__main__":
    unittest.main()
