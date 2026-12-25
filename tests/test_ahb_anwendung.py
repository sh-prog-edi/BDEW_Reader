"""Tests für Anwendungsfälle, Statusausdrücke und Verweise des AHB (nachgebaute Seiten)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.ahb.anwendungsfaelle import baue_anwendungsfaelle  # noqa: E402
from bdew_reader.ahb.ausdruck import parse_zelle  # noqa: E402
from bdew_reader.ahb.katalog import (  # noqa: E402
    UMBRUCH, finde_tabellenkoepfe, finde_tabellenkopf, loese_umbrueche,
)
from bdew_reader.ahb.fliesstext import Fliesstext  # noqa: E402
from bdew_reader.ahb.verweise import Verweissammlung, finde_verweise  # noqa: E402
from bdew_reader.ahb.zeilen import Zeilenleser  # noqa: E402
from bdew_reader.kern import Seite, Wort  # noqa: E402
from bdew_reader.kern.text import trenne_zeichen  # noqa: E402
from bdew_reader.kern.umbruch import (  # noqa: E402
    _umbruch_ohne_strich, umbruchkante, verbinde_zeile, wortschatz_der_seite,
)


def zeile(oben, *teile, groesse=9.0):
    """Teile: (text, x0) oder (text, x0, "B") für fett."""
    woerter = []
    for t in teile:
        text, x0 = t[0], t[1]
        schrift = "Calibri-Bold" if len(t) > 2 and t[2] == "B" else "Calibri"
        woerter.append(Wort(text=text, x0=x0, x1=x0 + 5.0 * len(text), oben=oben, unten=oben + groesse,
                            schrift=schrift, groesse=groesse))
    return woerter


def seite(nummer, *zeilen_):
    return Seite(nummer=nummer, breite=595, hoehe=842, woerter=[w for z in zeilen_ for w in z])


KOPF = [
    zeile(98, ("EDIFACT", 61), ("Struktur", 93), ("Beschreibung", 168), ("Anwendung", 299), ("Antwort", 364),
          ("Bedingung", 424)),
    zeile(108, ("Kommunikation", 168), ("von", 232), ("NB", 300), ("an", 312), ("LF", 324),
          ("LF", 366), ("an", 378), ("NB", 390)),
    zeile(118, ("Prüfidentifikator", 168), ("11001", 305), ("11002", 370)),
]

SEITE = seite(
    26, *KOPF,
    zeile(133, ("Nachrichten-Kopfsegment", 60)),
    zeile(144, ("UNH", 83, "B"), ("00001", 139), ("Muss", 310), ("Muss", 375)),
    zeile(155, ("UNH", 86), ("0062", 112, "B"), ("Nachrichten-", 168), ("X", 315), ("X", 380)),
    zeile(166, ("Referenznummer", 168)),
    zeile(177, ("UNH", 86), ("0065", 112, "B"), ("ORDER", 168, "B"), ("Bestellung", 200), ("X", 315)),
    zeile(188, ("S", 168, "B")),
    zeile(199, ("Referenzangaben", 60)),
    zeile(210, ("SG2", 60), ("Soll", 300), ("[16]", 323), ("Muss", 368), ("[1]", 390), ("[16]", 424), ("Wenn", 445)),
    zeile(221, ("∧", 305), ("[2]", 315)),
    zeile(232, ("SG2", 60), ("RFF", 86), ("00004", 139), ("Muss", 310), ("Muss", 375)),
    zeile(243, ("SG2", 60), ("RFF", 86), ("1153", 112, "B"), ("ACE", 168, "B"), ("Nummer", 200), ("des", 235),
          ("X", 315), ("X", 380)),
    zeile(254, ("ACW", 168, "B"), ("Referenz", 200), ("X", 380)),
    zeile(265, ("SG2", 60), ("RFF", 86), ("1154", 112, "B"), ("DE,", 168), ("Service", 245), ("&", 283),
          ("Consult", 290), ("X", 330), ("X", 380)),
    zeile(300, ("5.3", 57), ("Kapitel", 80), groesse=12.0),
    zeile(320, ("Fließtext", 168), ("X", 315)),
)


class TestKopf(unittest.TestCase):
    def test_spalten_mit_pruefi(self):
        k = finde_tabellenkopf(SEITE)
        s1, s2 = k.spalten
        self.assertEqual((s1.schluessel, s1.name, s1.kommunikation), ("11001", "Anwendung", "NB an LF"))
        self.assertEqual((s2.schluessel, s2.name, s2.kommunikation), ("11002", "Antwort", "LF an NB"))
        self.assertEqual((round(s1.links), round(s1.rechts), round(s2.rechts)), (285, 350, 415))

    def test_spalten_ohne_pruefi(self):
        # CONTRL: Prüfi-Zeile leer, Spalten aus den Namen (Abstand nur 2–4 pt)
        s = seite(24,
                  zeile(114, ("EDIFACT", 73), ("Struktur", 106), ("Beschreibung", 180), ("Empfangs-", 290),
                        ("Syntaxfehler", 345), ("Syntaxfehler", 410), ("Bedingung", 480)),
                  zeile(125, ("bestätigung", 286), ("-meldung", 350), ("-meldung", 415)),
                  zeile(169, ("Prüfidentifikator", 179)),
                  zeile(182, ("Nachrichten-Kopfsegment", 73)))
        k = finde_tabellenkopf(s)
        self.assertEqual([loese_umbrueche(sp.schluessel, set(), set()) for sp in k.spalten],
                         ["Empfangsbestätigung", "Syntaxfehler-meldung", "Syntaxfehler-meldung"])
        self.assertEqual(k.koerper_ab, 178.0)

    def test_zwei_koepfe_auf_einer_seite(self):
        zweiter = [zeile(o + 400, *[(w.text, w.x0) for w in z]) for o, z in zip((98, 108, 118), KOPF)]
        s = seite(43, *KOPF, zeile(133, ("Text", 60)), *zweiter)
        k1, k2 = finde_tabellenkoepfe(s)
        self.assertEqual((k1.bis, k2.oben), (498, 498))


def satz(oben, text, x0=87.5):
    """Zeile Fließtext, 12 pt."""
    woerter = []
    for t in text.split():
        woerter.append((t, x0))
        x0 += 5.0 * len(t) + 3
    return zeile(oben, *woerter, groesse=12.0)


class TestFehlercodeHinweise(unittest.TestCase):
    def test_absatz_ueber_den_seitenwechsel_und_wiederholung(self):
        kopf, fuss = zeile(44, ("CONTRL", 69), groesse=7.0), zeile(800, ("Seite", 69), groesse=7.0)
        f = Fliesstext()
        f.nimm(seite(20, kopf, satz(107, "Übertragungsdatei zu prozessieren."), satz(129, "› Keine Meldung mit dem Fehler-", 69.5),
                     satz(145, "code 26 (= Duplikat gefunden) versenden."), satz(167, "› Auf eine CONTRL ist keine CONTRL zu senden.", 69.5), fuss))
        f.nimm(seite(22, satz(740, "› Keine Meldung mit dem Fehlercode", 69.5), fuss))
        f.nimm(seite(23, kopf, satz(75, "26 (= Duplikat gefunden) versenden.")))
        self.assertEqual(f.fehlercode_hinweise(), [
            {"code": "26", "text": "Keine Meldung mit dem Fehlercode 26 (= Duplikat gefunden) versenden.", "seiten": [20, 22]}])

    def test_mehrere_codes_und_andere_zahlen(self):
        f = Fliesstext()
        f.nimm(seite(15, satz(100, "Dabei werden die Fehlercodes Z24, Z25 und Z26 genutzt."), satz(130, "Ein genauer Fehlercode ist zu verwenden."),
                     satz(160, "Der Fehlercode 2.4 ist keiner.")))
        f.unterbrich()
        f.nimm(seite(17, satz(100, "Fehlercode Z33 gilt.")))
        self.assertEqual([(h["code"], h["seiten"]) for h in f.fehlercode_hinweise()],
                         [("Z24", [15]), ("Z25", [15]), ("Z26", [15]), ("Z33", [17])])


class TestZeilen(unittest.TestCase):
    def setUp(self):
        zl = Zeilenleser()
        zl.lies(SEITE, finde_tabellenkopf(SEITE))
        zl.tabelle_endet()
        self.tab = zl.tabellen[0]
        self.z = self.tab.zeilen

    def test_zeilenarten_und_kontext(self):
        self.assertEqual([z.art for z in self.z],
                         ["abschnitt", "segment", "datenelement", "datenelement", "abschnitt", "segmentgruppe",
                          "segment", "datenelement", "code", "datenelement"])
        acw = self.z[8]
        self.assertEqual((acw.gruppe, acw.segment, acw.nr, acw.de, acw.code), ("SG2", "RFF", "00004", "1153", "ACW"))

    def test_umbrueche(self):
        self.assertEqual(self.z[2].beschreibung, "Nachrichten-Referenznummer")
        self.assertEqual((self.z[3].code, self.z[3].beschreibung), ("ORDERS", "Bestellung"))   # „ORDER|S“
        self.assertEqual(self.z[5].status, {"11001": "Soll [16] ∧ [2]", "11002": "Muss [1]"})

    def test_ueberhang_in_pruefispalte(self):
        self.assertEqual(self.z[9].beschreibung, "DE, Service & Consult")
        self.assertEqual(self.z[9].status, {"11001": "X", "11002": "X"})

    def test_ueberschrift_beendet_tabelle(self):
        self.assertNotIn("Fließtext", [z.beschreibung for z in self.z])

    def test_anwendungsfaelle(self):
        faelle, befunde = baue_anwendungsfaelle([self.tab])
        f1, f2 = faelle
        self.assertEqual((f1["pruefi"], f1["name"], f1["kommunikation"], f1["seiten"]),
                         ("11001", "Anwendung", "NB an LF", [26]))
        self.assertNotIn("ACW", [z.get("code") for z in f1["zeilen"]])       # nur Spalte 11002
        self.assertNotIn("ORDERS", [z.get("code") for z in f2["zeilen"]])    # nur Spalte 11001
        sg2 = next(z for z in f1["zeilen"] if z["art"] == "segmentgruppe")
        self.assertEqual(sg2["status"]["teile"],
                         [{"status": "Soll", "ausdruck": {"und": [{"bedingung": 16}, {"bedingung": 2}]}}])
        self.assertEqual(befunde, [])


class TestAbschnittRest(unittest.TestCase):
    def test_drei_grossbuchstaben_in_zweiter_zeile(self):
        # UTILMD Strom S. 160: „ÜT der Lieferanmeldung des | LFN“ – kein Segment
        s = seite(160, *KOPF,
                  zeile(133, ("Lieferanmeldung", 60), ("des", 140)),
                  zeile(144, ("LFN", 60)),
                  zeile(155, ("DTM", 86, "B"), ("00027", 139), ("Muss", 310), ("Muss", 375)))
        zl = Zeilenleser()
        zl.lies(s, finde_tabellenkopf(s))
        zl.tabelle_endet()
        self.assertEqual([(z.art, z.abschnitt or z.segment) for z in zl.tabellen[0].zeilen],
                         [("abschnitt", "Lieferanmeldung des LFN"), ("segment", "DTM")])


class TestStatusInBeschreibung(unittest.TestCase):
    def test_satzfehler(self):
        # INVOIC S. 27: zweiter Status in der Spalte „Beschreibung“, Tabelle mit einer Prüfi-Spalte
        s = seite(27,
                  zeile(98, ("EDIFACT", 73), ("Struktur", 106), ("Beschreibung", 180), ("Stornorechnung", 340),
                        ("Bedingung", 421)),
                  zeile(118, ("Prüfidentifikator", 180), ("31004", 355)),
                  zeile(130, ("Abschnitt", 73)),
                  zeile(140, ("DTM", 99), ("00007", 151), ("Muss", 345), ("[18]", 370)),
                  zeile(151, ("Soll", 178), ("[19]", 193), ("∧", 210), ("[1]", 217)))
        zl = Zeilenleser()
        zl.lies(s, finde_tabellenkopf(s))
        zl.tabelle_endet()
        faelle, befunde = baue_anwendungsfaelle(zl.tabellen)
        seg = faelle[0]["zeilen"][1]
        self.assertEqual(seg["status"]["text"], "Muss [18] Soll [19] ∧ [1]")
        self.assertEqual(len(seg["status"]["teile"]), 2)
        self.assertNotIn("beschreibung", seg)
        self.assertEqual(befunde[0]["befund"], "Status steht in der Spalte „Beschreibung“ (Satzfehler im PDF)")


class TestBreiterAusdruck(unittest.TestCase):
    """Eine Prüfi-Spalte: der Ausdruck der Segmentgruppe ragt in die Spalte „Beschreibung“."""

    def lies(self, *zeilen_):
        s = seite(41,
                  zeile(98, ("EDIFACT", 73), ("Struktur", 106), ("Beschreibung", 180), ("Bestellung", 340),
                        ("Bedingung", 421)),
                  zeile(118, ("Prüfidentifikator", 180), ("17130", 355)), zeile(130, ("Abschnitt", 73)), *zeilen_)
        zl = Zeilenleser()
        zl.lies(s, finde_tabellenkopf(s))
        zl.tabelle_endet()
        return baue_anwendungsfaelle(zl.tabellen)[0][0]["zeilen"][1]

    def test_segmentgruppe(self):
        z = self.lies(zeile(140, ("SG29", 73), ("Muss", 188), ("[133]", 210), ("∧", 236), ("[135]", 245), ("∧", 272),
                            ("[137]", 331), ("∧", 355)),
                      zeile(151, ("[2050]", 178)))
        self.assertEqual(z["status"]["text"], "Muss [133] ∧ [135] ∧ [137] ∧ [2050]")
        self.assertNotIn("beschreibung", z)
        self.assertNotIn("befunde", z["status"])

    def test_zweiter_status_fett_an_der_kante(self):
        # ORDERS 1.1a S. 24: „Muss [13]“ | „Soll [9]“, fett bei 178 pt – kein Code „Soll“
        z = self.lies(zeile(140, ("SG2", 73), ("Muss", 348, "B"), ("[13]", 370, "B")),
                      zeile(151, ("Soll", 178, "B"), ("[9]", 193, "B")))
        self.assertEqual(z["status"]["text"], "Muss [13] Soll [9]")

    def test_beschreibung_beginnt_wie_ein_status(self):
        # QUOTES 15001: „Z05 Kann nicht angeboten werden“
        z = self.lies(zeile(140, ("IMD", 99), ("7081", 118), ("Z05", 180, "B"), ("Kann", 210), ("nicht", 232), ("X", 355)))
        self.assertEqual((z["beschreibung"], z["status"]["text"]), ("Kann nicht", "X"))


class TestSegmentzeileAmSeitenende(unittest.TestCase):
    """INVOIC 1.0a S. 18/19: „Muss“ der Segmentzeile auf der alten Seite, „SG27 MOA 00041“ auf der neuen."""

    KOPF = (zeile(98, ("EDIFACT", 73), ("Struktur", 106), ("Beschreibung", 180), ("Rechnung", 340), ("Bedingung", 421)),
            zeile(118, ("Prüfidentifikator", 180), ("31001", 355)))

    def lies(self, zweite):
        zl = Zeilenleser()
        for s in (seite(18, *self.KOPF, zeile(130, ("Nettobetrag", 73)), zeile(140, ("SG27", 73), ("Muss", 355)),
                        zeile(151, ("Muss", 355))), seite(19, *self.KOPF, *zweite)):
            zl.lies(s, finde_tabellenkopf(s))
        zl.tabelle_endet()
        return [(z["art"], z["status"]["text"]) for t in [baue_anwendungsfaelle(zl.tabellen)[0]] for f in t
                for z in f["zeilen"] if "status" in z]

    def test_status_wandert_zur_segmentzeile(self):
        self.assertEqual(self.lies([zeile(130, ("SG27", 73), ("MOA", 96), ("00041", 144)),
                                    zeile(141, ("SG27", 73), ("MOA", 96), ("5025", 118), ("203", 180, "B"), ("X", 355))]),
                         [("segmentgruppe", "Muss"), ("segment", "Muss"), ("datenelement", "X")])

    def test_segmentzeile_mit_eigenem_status(self):
        self.assertEqual(self.lies([zeile(130, ("SG27", 73), ("MOA", 96), ("00041", 144), ("Soll", 355))]),
                         [("segmentgruppe", "Muss Muss"), ("segment", "Soll")])

    def test_gruppe_ohne_eigenen_status(self):
        """S. 23/24: „SG52“ ohne Status, darunter „Soll [13]“, auf der neuen Seite „SG52 MOA 00059“."""
        alt = (zeile(140, ("SG52", 73)), zeile(151, ("Soll", 345), ("[13]", 365)))
        zl = Zeilenleser()
        for s in (seite(23, *self.KOPF, *alt), seite(24, *self.KOPF, zeile(130, ("SG52", 73), ("MOA", 96), ("00059", 144)))):
            zl.lies(s, finde_tabellenkopf(s))
        zl.tabelle_endet()
        zeilen = [z for f in baue_anwendungsfaelle(zl.tabellen)[0] for z in f["zeilen"]]
        self.assertEqual([(z["art"], (z.get("status") or {}).get("text")) for z in zeilen],
                         [("segmentgruppe", None), ("segment", "Soll [13]")])


class TestAusdruck(unittest.TestCase):
    def teile(self, text):
        return parse_zelle(text)["teile"]

    def test_einfach(self):
        self.assertEqual(self.teile("Muss"), [{"status": "Muss"}])
        self.assertEqual(self.teile("K"), [{"status": "K"}])
        self.assertEqual(self.teile("S [22]"), [{"status": "S", "ausdruck": {"bedingung": 22}}])

    def test_operatoren_und_klammern(self):
        self.assertEqual(self.teile("Muss [2061] ∧ ([479] ⊻ [480])")[0]["ausdruck"],
                         {"und": [{"bedingung": 2061}, {"xoder": [{"bedingung": 479}, {"bedingung": 480}]}]})
        self.assertEqual(self.teile("X [1] ∧ ([2] ∧ [3])")[0]["ausdruck"],
                         {"und": [{"bedingung": 1}, {"bedingung": 2}, {"bedingung": 3}]})

    def test_schreibfehler_mus(self):
        z = parse_zelle("Mus")
        self.assertEqual(z["teile"], [{"status": "Muss"}])
        self.assertEqual(z["befunde"], ["„Mus“ als Muss gelesen"])

    def test_folge_ohne_operator(self):
        # Formatbedingung + Voraussetzung ohne Operator (AF 6.4.6)
        self.assertEqual(self.teile("X ([931] ∧ [932] [490]) ⊻ [933]")[0]["ausdruck"],
                         {"xoder": [{"folge": [{"und": [{"bedingung": 931}, {"bedingung": 932}]}, {"bedingung": 490}]},
                                    {"bedingung": 933}]})

    def test_pakete_und_ub(self):
        self.assertEqual(self.teile("X [2P1..2] ⊻ [3P0..2]")[0]["ausdruck"],
                         {"xoder": [{"paket": 2, "min": 1, "max": 2}, {"paket": 3, "min": 0, "max": 2}]})
        self.assertEqual(self.teile("X [UB1] ∧ [12]")[0]["ausdruck"], {"und": [{"ub": 1}, {"bedingung": 12}]})
        self.assertEqual(self.teile("Soll [9P0 ..1]")[0]["ausdruck"], {"paket": 9, "min": 0, "max": 1})
        self.assertEqual(self.teile("X [2P0..n]")[0]["ausdruck"], {"paket": 2, "min": 0, "max": "n"})

    def test_mehrere_status(self):
        self.assertEqual(self.teile("Muss [2] Soll [3]"),
                         [{"status": "Muss", "ausdruck": {"bedingung": 2}}, {"status": "Soll", "ausdruck": {"bedingung": 3}}])

    def test_hinweis_ohne_klammer_lesart_a(self):
        # ORDERS S. 16: [522] ∧ ([2] ∧ [18]) ⊻ [19] → Hinweis gilt für den ganzen Ausdruck
        r = parse_zelle("X ([951] [522] ∧ ([2] ∧ [18]) ⊻ [19])")
        self.assertEqual(r["teile"][0]["ausdruck"], {"folge": [{"bedingung": 951}, {"und": [
            {"bedingung": 522}, {"xoder": [{"und": [{"bedingung": 2}, {"bedingung": 18}]}, {"bedingung": 19}]}]}]})
        self.assertEqual(r["befunde"], ["Hinweis [522] ohne Klammer – Lesart A: gilt für den ganzen Ausdruck"])
        # MSCONS S. 54: Hinweise am Ende, als Ausdruck nur aus Hinweisen
        r = parse_zelle("X ([151] ⊻ [152] ∧ (([523] ∨ [525])))")
        self.assertEqual(r["teile"][0]["ausdruck"], {"und": [
            {"xoder": [{"bedingung": 151}, {"bedingung": 152}]}, {"oder": [{"bedingung": 523}, {"bedingung": 525}]}]})
        # Voraussetzungen ungeklammert gemischt bleiben gemischt
        r = parse_zelle("X [1] ∧ [2] ⊻ [3]")
        self.assertIn("gemischt", r["teile"][0]["ausdruck"])

    def test_befunde(self):
        r = parse_zelle("X [1] ∧ [2] ∨ [3]")
        self.assertIn("gemischt", r["teile"][0]["ausdruck"])
        self.assertTrue(r["befunde"][0].startswith("unterschiedliche Operatoren"))
        r = parse_zelle("X ([64] V [70])")
        self.assertEqual(r["teile"][0]["ausdruck"], {"oder": [{"bedingung": 64}, {"bedingung": 70}]})
        self.assertEqual(r["befunde"], ["„V“ als ∨ gelesen"])
        r = parse_zelle("x")
        self.assertEqual((r["teile"], r["befunde"]), ([{"status": "X"}], ["„x“ als X gelesen"]))
        r = parse_zelle("X [1] ∧")
        self.assertNotIn("ausdruck", r["teile"][0])
        self.assertTrue(r["befunde"][0].startswith("nicht lesbar"))


class TestZellenGrenze(unittest.TestCase):
    def test_zellen_ohne_luecke(self):
        # UTILMD Gas S. 55: Zellen zweier Spalten berühren sich fast (0,6 pt), innerhalb der Zellen 2 pt
        s = seite(55,
                  zeile(74, ("EDIFACT", 49), ("Struktur", 82), ("Beschreibung", 156), ("Bedingung", 431)),
                  zeile(106, ("Prüfidentifikator", 155), ("44001", 298), ("44002", 346), ("44003", 394)),
                  zeile(120, ("Abschnitt", 49)),
                  zeile(130, ("SG9", 49), ("QTY", 74), ("00030", 128), ("Muss", 300), ("Muss", 345)),
                  zeile(144, ("SG9", 49), ("QTY", 74), ("6060", 100), ("Menge", 157), ("X", 292), ("[902]", 298),
                        ("∧", 322), ("X", 340), ("[902]", 347), ("∧", 371)))
        woerter = [("[930]", 284.8, 304.0), ("∧", 306.1, 311.4), ("[938]", 313.4, 332.6),
                   ("[930]", 333.2, 352.4), ("∧", 354.4, 359.7), ("[938]", 361.8, 381.0)]
        s.woerter += [Wort(text=t, x0=a, x1=b, oben=155, unten=164, schrift="Calibri", groesse=9.0)
                      for t, a, b in woerter]
        zl = Zeilenleser()
        zl.lies(s, finde_tabellenkopf(s))
        zl.tabelle_endet()
        menge = zl.tabellen[0].zeilen[-1]
        self.assertEqual(menge.status, {"44001": "X [902] ∧ [930] ∧ [938]", "44002": "X [902] ∧ [930] ∧ [938]"})


class TestFortsetzungZellen(unittest.TestCase):
    def test_grenzen_aus_erster_zeile(self):
        # INVOIC S. 19: Zellen gegen die rechnerischen Spalten verschoben, Folgezeile fast lückenlos
        s = seite(19,
                  zeile(74, ("EDIFACT", 73), ("Struktur", 106), ("Beschreibung", 180), ("Bedingung", 462)),
                  zeile(106, ("Prüfidentifikator", 180), ("31001", 281), ("31002", 326), ("31003", 371), ("31009", 416)),
                  zeile(120, ("Abschnitt", 73)))
        def w(t, a, b, o):
            return Wort(text=t, x0=a, x1=b, oben=o, unten=o + 9, schrift="Calibri", groesse=9.0)
        s.woerter += [w("SG26", 73, 92, 320), w("QTY", 95.5, 110.5, 320), w("6060", 118, 136, 320)]
        for x in (327.3, 372.9, 417.7):
            s.woerter += [w("X", x, x + 5.4, 320), w("[908]", x + 7.6, x + 25.4, 320), w("[85]", x + 27.6, x + 41, 320)]
            s.woerter += [w("⊻", x + 0.4, x + 5.1, 332), w("[914]", x + 7.3, x + 25.2, 332), w("[86]", x + 27.4, x + 40.7, 332)]
        zl = Zeilenleser()
        zl.lies(s, finde_tabellenkopf(s))
        zl.tabelle_endet()
        menge = zl.tabellen[0].zeilen[-1]
        self.assertEqual(menge.status, {k: "X [908] [85] ⊻ [914] [86]" for k in ("31002", "31003", "31009")})


class TestUmbruch(unittest.TestCase):
    def test_aufloesen(self):
        wortschatz = {"Nachrichtenbeschreibung"}
        mitten = {"bzw", "Nachrichtenaussteller"}          # Wortkerne ohne Satzzeichen
        self.assertEqual(loese_umbrueche(f"BDEW-Nachrichtenbeschreibun{UMBRUCH}g", wortschatz, mitten),
                         "BDEW-Nachrichtenbeschreibung")
        self.assertEqual(loese_umbrueche(f"Anwendungssystemfehle{UMBRUCH}rmeldung", wortschatz, mitten),
                         "Anwendungssystemfehlermeldung")                 # Rest kommt nie mitten vor
        self.assertEqual(loese_umbrueche(f"Nachrichtenaussteller{UMBRUCH}bzw. -absender", wortschatz, mitten),
                         "Nachrichtenaussteller bzw. -absender")

    def test_aufloesen_teilwort_und_eigenstaendige_woerter(self):
        def loese(text, schatz=(), mitten=(), volle=()):
            return loese_umbrueche(text.replace("|", UMBRUCH), set(schatz), set(mitten), set(volle))

        self.assertEqual(loese("Dokumenten-/Nachrichtenausstell|er bzw.", ["Nachrichtenaussteller"], ["er"]),
                         "Dokumenten-/Nachrichtenaussteller bzw.")                  # letzter Teil bekannt
        self.assertEqual(loese("CCYYMMDDHHMMZ|ZZ"), "CCYYMMDDHHMMZZZ")
        self.assertEqual(loese("Konstruktionsänderungsdat|um", ["Datum"]), "Konstruktionsänderungsdatum")
        self.assertEqual(loese("Referenzenträger/in|stallierter", volle=["in"]), "Referenzenträger/installierter")
        self.assertEqual(loese("Vertragsverhältnis|mehr vorhanden"), "Vertragsverhältnis mehr vorhanden")
        self.assertEqual(loese("elektrisch|angetriebene", volle=["elektrisch"]), "elektrisch angetriebene")
        self.assertEqual(loese("Netznutzungsabrechnung|sdaten", ["Daten"], volle=["Netznutzungsabrechnung"]),
                         "Netznutzungsabrechnungsdaten")

    def test_erkennen(self):
        lang = Wort(text="Netzbetreiberkontonumm", x0=100, x1=190, oben=0, unten=8)
        davor = Wort(text="(kein", x0=70, x1=95, oben=0, unten=8)
        self.assertEqual(umbruchkante([lang]), 190)
        self.assertEqual(umbruchkante([davor, lang]), 0)          # nicht allein: rutscht ganz in die nächste Zeile
        self.assertTrue(_umbruch_ohne_strich(lang.text, 190, 200, "er"))
        self.assertTrue(_umbruch_ohne_strich("CCYYMMDDHHMMZ", 190, 200, "ZZ"))
        self.assertFalse(_umbruch_ohne_strich(lang.text, 190, 200, "Er"))
        self.assertFalse(_umbruch_ohne_strich(lang.text, 170, 200, "er"))
        self.assertFalse(_umbruch_ohne_strich("LF/MSB/NB/", 190, 200, "BKV"))

    def test_verbinde_zeile(self):
        self.assertEqual(verbinde_zeile("Ausführungsdatum", "/-zeit"), "Ausführungsdatum/-zeit")
        self.assertEqual(verbinde_zeile("GPKE", "/ Ankündigung"), "GPKE / Ankündigung")
        self.assertEqual(verbinde_zeile('"Lastprofile für Verbrauchseinrichtungen', '"'),
                         '"Lastprofile für Verbrauchseinrichtungen"')
        self.assertEqual(verbinde_zeile('(engl.: "Self-', 'billed invoice")'), '(engl.: "Self-billed invoice")')

    def test_doppeltes_trema(self):
        self.assertEqual(trenne_zeichen("dem Ü\u0308 bertragungsweg"), "dem Übertragungsweg")

    def test_wortschatz_trennt_spalten(self):
        seite = Seite(nummer=1, breite=600, hoehe=800, woerter=[
            Wort(text="ORDERS", x0=100, x1=130, oben=0, unten=8), Wort(text="er", x0=170, x1=180, oben=0, unten=8),
            Wort(text="bzw.", x0=182, x1=195, oben=0, unten=8)])
        alle, mitten, volle = wortschatz_der_seite(seite)
        self.assertEqual((alle, mitten, volle), ({"ORDERS", "er", "bzw"}, {"bzw"}, {"er"}))


class TestVerweise(unittest.TestCase):
    def test_formen(self):
        self.assertEqual(finde_verweise("Wenn in diesem AJT DE1082 = E_0406"), [{"art": "ebd", "kennung": "E_0406"}])
        self.assertEqual(finde_verweise("Codeliste Gas Nr. G_0049"),
                         [{"art": "codeliste_nr", "kennung": "G_0049", "sparte": "Gas"}])
        self.assertEqual(finde_verweise("Code aus GS_002 bzw. E_0621_Prüfen"),
                         [{"art": "ebd", "kennung": "E_0621"},
                          {"art": "codeliste_nr", "kennung": "GS_002", "sparte": "Gas und Strom"}])
        self.assertEqual(finde_verweise('gemäß Codeliste der Konfigurationen im Kapitel 4 "Produkte"'),
                         [{"art": "codeliste", "name": "Codeliste der Konfigurationen", "kapitel": "4"}])
        self.assertEqual(finde_verweise("Codeliste der OBIS-Kennzahlen und Medien Kap.3 anzugeben"),
                         [{"art": "codeliste", "name": "Codeliste der OBIS-Kennzahlen und Medien", "kapitel": "3"}])
        self.assertEqual(finde_verweise("in der Codeliste der Artikelnummern und Artikel-ID ein X hat"),
                         [{"art": "codeliste", "name": "Codeliste der Artikelnummern und Artikel-ID"}])
        self.assertEqual(finde_verweise("(Codeliste der OBIS-Kennzahlen und Medien) vorhanden"),
                         [{"art": "codeliste", "name": "Codeliste der OBIS-Kennzahlen und Medien"}])

    def test_sammlung(self):
        v = Verweissammlung()
        v.aus_text("Codeliste der Konfigurationen Kapitel 2", {"ort": "bedingung", "bedingung": 5})
        v.aus_text("Codeliste der Konfigurationen im Kapitel 4", {"ort": "bedingung", "bedingung": 6})
        v.aus_text("E_0406 EBD Nr. E_0406", {"ort": "zeile", "seite": 3, "nr": "00012", "de": "1082"})
        d = v.als_dict()
        self.assertEqual(d["codeliste"][0]["kapitel"], ["2", "4"])
        self.assertEqual(d["codeliste"][0]["anzahl"], 2)
        self.assertEqual(d["ebd"], [{"kennung": "E_0406", "fundstellen": [
            {"ort": "zeile", "seite": 3, "nr": "00012", "de": "1082"}], "anzahl": 1}])


class TestUB(unittest.TestCase):
    def test_tabelle_ueber_zwei_seiten(self):
        from unittest import mock
        from bdew_reader.ahb import ub

        def z(oben, *teile, groesse=12.0):
            return zeile(oben, *teile, groesse=groesse)
        kopf = [z(77, ("Bezeichnung", 92), ("Darstellung", 224), ("Bedingungen", 374), ("Einfache", 551),
                  ("Übersetzung", 593)),
                z(93, ("ordnete", 92), ("Bedingung", 135)),
                z(107, ("Diese", 224), ("Beschreibung", 252), ("Diese", 551), groesse=11.0),
                z(123, ("der", 224), ("Geschäftsvorfälle", 242), ("verbindlich.", 322), groesse=11.0)]
        s40 = Seite(nummer=40, breite=842, hoehe=595, woerter=[w for l in kopf + [
            z(173, ("Bedingung", 92), ("[UB1]", 147), ("([931]", 224), ("∧", 253), ("[932]", 262), ("[490])", 288),
              ("⊻", 317), ("([931]", 326), ("∧", 355), ("[490]", 374), ("wenn", 400), ("Wenn", 551), ("es", 580)),
            z(189, ("prozessuale", 92), ("[933]", 224), ("[491])", 250), ("der", 374), ("Stelle", 391), ("punkt", 551)),
            [Wort(text="5", x0=85, x1=90, oben=517, unten=525, schrift="Calibri", groesse=8.0)]   # Fußnotenziffer
            + z(517, ("Die", 92), ("Beschreibung", 111), ("ist", 265)),
        ] for w in l])
        s41 = Seite(nummer=41, breite=842, hoehe=595, woerter=[w for l in kopf[:2] + [
            z(147, ("[491]", 374), ("wenn", 400)),
            z(186, ("[931]", 374), ("Format:", 400), ("ZZZ", 437), ("=", 455), ("+00", 463), groesse=11.0),
            z(210, ("[932]", 374), ("Format:", 400), groesse=11.0),
            z(234, ("[933]", 374), ("Format:", 400), groesse=11.0)] for w in l])
        with mock.patch.object(ub, "lies_seiten", return_value=[s40, s41]):
            r = ub.lies_ub_bedingungen("af.pdf")
        e = r["ub_bedingungen"][0]
        self.assertEqual((e["nr"], e["bezeichnung"], e["seiten"]), ("UB1", "prozessuale", [40, 41]))
        self.assertEqual(e["darstellung"], "([931] ∧ [932] [490]) ⊻ ([931] ∧ [933] [491])")
        self.assertEqual([b["nr"] for b in e["bedingungen"]], [490, 491, 931, 932, 933])
        self.assertEqual(e["bedingungen"][0]["text"], "wenn der Stelle")
        self.assertIn("xoder", e["ausdruck"])
        self.assertTrue(r["pruefung"]["in_ordnung"])


if __name__ == "__main__":
    unittest.main()
