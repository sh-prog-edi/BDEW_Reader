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
            zeile(425, ("DE1004:", 58), ("Etikett", 95), ("beginnt", 130)),
            zeile(436, ("neuen", 58), ("Absatz.", 90)),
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
        self.assertEqual(bgm.bemerkung, "Erste Zeile weiter.\nNeuer Absatz.\nDE1004: Etikett beginnt neuen Absatz.")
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


class TestVersatzUndServicesegmente(unittest.TestCase):
    """Tabelle um 13 pt versetzt wie in den Allgemeinen Festlegungen; Nr nicht fünfstellig."""

    def setUp(self):
        s = seite(
            50,
            zeile(120, ("Zähler", 81, F), ("Nr", 114, F), ("Bez", 156, F), ("St", 205, F), ("MaxWdh", 224, F),
                  ("St", 279, F), ("MaxWdh", 298, F), ("Ebene", 347, F), ("Name", 407, F)),
            zeile(143, ("UNB", 149, F)),
            zeile(148, ("0000", 86), ("2", 123), ("M", 205), ("1", 239), ("M", 280), ("1", 312), ("0", 357),
                  ("Nutzdaten-Kopfsegment", 384, F)),
            zeile(181, ("Bez", 73), ("Name", 106), ("St", 225), ("Format", 236), ("St", 279), ("Format", 290),
                  ("Anwendung", 331), ("/", 377), ("Bemerkung", 382)),
            zeile(206, ("UNB", 73)),
            zeile(219, ("S001", 73), ("Syntax-Bezeichner", 106), ("M", 225), ("M", 279)),
            zeile(231, ("0001", 77), ("Syntax-Kennung", 106), ("M", 225), ("a4", 236), ("M", 279), ("a4", 290),
                  ("UNOC", 331, K), ("=", 355, K), ("UN/ECE", 362, K)),
            zeile(242, ("UNOC", 345, F, 368), ("UN/ECE-Zeichensatz", 373, F), ("C", 451, F)),
            zeile(322, ("0007", 77), ("Teilnehmerbezeichnung,", 106), ("C", 225), ("an..4", 236), ("R", 280),
                  ("an..4", 290), ("14", 359, F, 368), ("GS1", 373, F)),
            zeile(333, ("Qualifier", 106), ("500", 354, F, 368), ("DE,", 373, F), ("BDEW", 388, F)),
            zeile(400, ("Bemerkung:", 71, F)),
            zeile(411, ("DE0001:", 71), ("Der", 104), ("Zeichensatz", 120), ("ist", 170), ("UNOC.", 185)),
            zeile(430, ("Beispiel:", 71, F)),
            zeile(440, ("UNB+UNOC:3+4012345678901:14'", 71, C)),
        )
        self.segmente, self.warnungen = lies_layout([s])

    def test_versatz(self):
        self.assertEqual(self.warnungen, [])
        (unb,) = self.segmente
        self.assertEqual((unb.nr, unb.bez, unb.name), ("2", "UNB", "Nutzdaten-Kopfsegment"))
        s001 = unb.elemente[0]
        self.assertEqual([k.bez for k in s001.komponenten], ["0001", "0007"])
        de0001, de0007 = s001.komponenten
        self.assertEqual((de0001.format_std, de0001.format_bdew, de0001.anwendung), ("a4", "a4", "UNOC = UN/ECE"))
        self.assertEqual([c.code for c in de0001.codes], ["UNOC"])
        self.assertEqual([c.code for c in de0007.codes], ["14", "500"])
        self.assertEqual(unb.beispiel_segmente, ["UNB+UNOC:3+4012345678901:14'"])


class TestAnreicherung(unittest.TestCase):
    def _segment(self, bez, qualifier_codes, bemerkung=""):
        from bdew_reader.mig.modell import Code, Element, Segment
        q = Element(art="element", bez="3035", stelle=[1], codes=[Code(c) for c in qualifier_codes])
        g = Element(art="gruppe", bez="C082", stelle=[2],
                    komponenten=[Element(art="element", bez="3039", stelle=[2, 1])])
        return Segment(nr="00008", zaehler="0090", bez=bez, name="", status_std="M", maxwdh_std=1,
                       status_bdew="M", maxwdh_bdew=1, ebene=1, elemente=[q, g], bemerkung=bemerkung)

    def test_kennung(self):
        from bdew_reader.mig.anreicherung import reichere_an
        ms, mr, bgm = self._segment("NAD", ["MS"]), self._segment("NAD", ["MR"]), self._segment("BGM", ["E01"])
        mehrere = self._segment("LOC", ["Z16", "Z17"])
        mehrere2 = self._segment("LOC", ["Z18"])
        reichere_an([ms, mr, bgm, mehrere, mehrere2])
        self.assertEqual([ms.kennung, mr.kennung, bgm.kennung, mehrere.kennung, mehrere2.kennung],
                         ["NAD+MS", "NAD+MR", "BGM", "LOC", "LOC+Z18"])

    def test_bezuege(self):
        from bdew_reader.mig.anreicherung import reichere_an
        s = self._segment("NAD", ["MS"], "Hier wird der Absender angegeben.\n"
                                         "DE3039: Zur Identifikation der Partner wird die MP-ID angegeben.\n"
                                         "In C082 steht die Kennung.")
        reichere_an([s])
        de3039 = s.elemente[1].komponenten[0]
        self.assertEqual(de3039.bezuege_bemerkung, ["DE3039: Zur Identifikation der Partner wird die MP-ID angegeben."])
        self.assertEqual(s.elemente[1].bezuege_bemerkung, ["In C082 steht die Kennung."])
        self.assertEqual(s.elemente[0].bezuege_bemerkung, [])

    def test_rueckbezug_und_ordnungszahl(self):
        from bdew_reader.mig.anreicherung import reichere_an
        from bdew_reader.mig.modell import Element, Segment
        g = Element(art="gruppe", bez="C108", stelle=[4], komponenten=[
            Element(art="element", bez="4440", stelle=[4, 1]), Element(art="element", bez="4440", stelle=[4, 2])])
        r = Element(art="element", bez="1154", stelle=[1])
        s = Segment(nr="00016", zaehler="0100", bez="FTX", name="", status_std="M", maxwdh_std=1,
                    status_bdew="M", maxwdh_bdew=1, ebene=2, elemente=[r, g],
                    bemerkung="Einleitung.\nUTILMD: Inhalt aus SG4 IDE.\nDiese Information wird in DE1154 übermittelt.\n"
                              "Erstes DE4440: Segmentname.\nZweites DE4440: Segment.\n"
                              "Zeitangaben stehen im zweiten DE4440.")
        reichere_an([s])
        self.assertEqual(r.bezuege_bemerkung,
                         ["UTILMD: Inhalt aus SG4 IDE.\nDiese Information wird in DE1154 übermittelt."])
        erstes, zweites = g.komponenten
        self.assertEqual(erstes.bezuege_bemerkung, ["Erstes DE4440: Segmentname."])
        self.assertEqual(zweites.bezuege_bemerkung, ["Zweites DE4440: Segment.", "Zeitangaben stehen im zweiten DE4440."])
