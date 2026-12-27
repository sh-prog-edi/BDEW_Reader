"""Tests für den Leser der PID-Übersicht (nachgebaute Seiten) und den Abgleich PID ↔ AHB."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.cockpit.pid_ahb import pruefe_pid_gegen_ahb  # noqa: E402
from bdew_reader.kern import Seite, Wort, teile_an_kanten  # noqa: E402
from bdew_reader.kern.seite import Linie  # noqa: E402
from bdew_reader.kern.seite import verschmelze_beruehrende  # noqa: E402
from bdew_reader.kern.umbruch import _umbruch_ohne_strich  # noqa: E402
from bdew_reader.pid.leser import (  # noqa: E402
    TABELLE_1, TABELLE_3, TABELLE_4, _ebenen, _ez, _kanten, _kopfanker, _lies_tabellenseite, _prozessschritt,
    _verbinde_beruehrende,
)

BREITE = 5.0   # pt je Zeichen in den nachgebauten Wörtern


def wort(text, x0, oben, groesse=7.2, oberkanten=None):
    zeichen = tuple((c, x0 + i * BREITE, x0 + (i + 1) * BREITE, (oberkanten or {}).get(i, oben))
                    for i, c in enumerate(text))
    return Wort(text=text, x0=x0, x1=x0 + BREITE * len(text), oben=oben, unten=oben + groesse,
                schrift="Calibri", groesse=groesse, zeichen=zeichen)


def zeile(oben, *teile):
    return [wort(t, x, oben) for t, x in teile]


def seite(*zeilen_, titel="Anwendungsübersicht der Prüfidentifikatoren Objekteigenschaften"):
    woerter = [wort(w, 20 + 60 * i, 20) for i, w in enumerate(titel.split())]
    return Seite(nummer=81, breite=595, hoehe=842, woerter=woerter + [w for z in zeilen_ for w in z])


class TestSpaltenJeVersion(unittest.TestCase):
    """Tabelle 1: Kanten aus den senkrechten Linien; Version 3.3 führt zwei Spalten weniger."""

    def seite_mit(self, linien):
        s = seite(zeile(60, ("Lfd.", 16), ("AHB", 48)), zeile(110, ("764", 16), ("UTILMD", 48)),
                  titel="Anwendungsübersicht der Prüfidentifikatoren Prüfidentifikator zu Prozessschritt")
        s.linien = [Linie(x0=x, x1=x, oben=50, unten=120) for x in linien]
        return s

    def kanten(self, linien):
        s = self.seite_mit(linien)
        return _kanten(s, TABELLE_1, *_kopfanker(s, TABELLE_1))

    def test_alle_spalten(self):
        k = self.kanten([14 + 45 * i for i in range(24)])
        self.assertEqual([f for f, _ in k], [f for f, _ in TABELLE_1.spalten])

    def test_ohne_ebd_spalte(self):
        k = self.kanten([14 + 45 * i for i in range(22)])
        felder = [f for f, _ in k]
        self.assertEqual(len(felder), 21)
        self.assertNotIn("code", felder)
        self.assertNotIn("stelle_zuordnungspruefung", felder)
        self.assertEqual(felder[-1], "fussnote")

    def test_doppelte_linien_zaehlen_einmal(self):
        xs = [14 + 45 * i for i in range(22)]
        self.assertEqual(self.kanten(xs + [x + 0.6 for x in xs]), self.kanten(xs))

    def test_ohne_linien_feste_kanten(self):
        self.assertEqual(self.kanten([])[1], ("ahb", 16 + 27))


class TestKopf(unittest.TestCase):
    def test_erste_zeile_bleibt_erhalten(self):
        # Kopfzeilen und erste Datenzeile liegen eng beieinander (Abstand < 45 pt)
        s = seite(zeile(80, ("Objekteigenschaftsbezeichnung", 24), ("Identifikator", 135)),
                  zeile(90, ("OE-01", 24), ("Marktlokations-ID", 135)),
                  zeile(100, ("OE-02", 24), ("Messlokations-ID", 135)))
        x, unten = _kopfanker(s, TABELLE_3)
        self.assertEqual(x, 24)
        self.assertLess(unten, 90)
        roh = []
        _lies_tabellenseite(s, TABELLE_3, roh, [], set(), set())
        self.assertEqual([z.zellen["kennung"] for z in roh], [["OE-01"], ["OE-02"]])

    def test_legende_beendet_tabelle(self):
        s = seite(zeile(80, ("Erweiterte", 24)),
                  zeile(90, ("EZ-10", 24), ("[12]", 69)),
                  zeile(110, ("Legende:", 24)),
                  zeile(120, ("->Zuordnung", 61), ("mit", 102)),
                  titel="Anwendungsübersicht der Prüfidentifikatoren Erweiterte Zuordnungslogik")
        roh, legende = [], []
        _lies_tabellenseite(s, TABELLE_4, roh, legende, set(), set())
        self.assertEqual(len(roh), 1)
        self.assertEqual(roh[0].zellen["kennung"], ["EZ-10"])
        self.assertEqual(legende, ["->Zuordnung mit"])


class TestSpaltenkanten(unittest.TestCase):
    def test_wort_ueber_kante_wird_getrennt(self):
        # „Aktivierung“ (Spalte Aktion) stößt ohne Abstand an „BIKO“ (Spalte Von)
        w = wort("AktivierungBIKO", 600, 100)
        teile = teile_an_kanten(w, [655.0])
        self.assertEqual([t.text for t in teile], ["Aktivierung", "BIKO"])
        self.assertEqual(teile[1].x0, 655.0)

    def test_ohne_kante_unveraendert(self):
        w = wort("Information", 600, 100)
        self.assertEqual(teile_an_kanten(w, [700.0]), [w])

    def test_ohne_zeichendaten_unveraendert(self):
        w = Wort(text="AktivierungBIKO", x0=600, x1=675, oben=100, unten=107)
        self.assertEqual(teile_an_kanten(w, [655.0]), [w])

    def test_tabellenseite_trennt_an_kanten(self):
        x = 16
        von = x + dict(TABELLE_1.spalten)["von"]
        s = seite(zeile(100, ("Lfd.", x)),
                  zeile(110, ("4", x)) + [wort("Weiterleitung", von - 85, 110), wort("derBIKO", von - 15, 110)],
                  titel="Anwendungsübersicht der Prüfidentifikatoren Prüfidentifikator zu Prozessschritt")
        roh = []
        _lies_tabellenseite(s, TABELLE_1, roh, [], set(), set())
        self.assertEqual(roh[0].zellen["aktion"], ["Weiterleitung der"])
        self.assertEqual(roh[0].zellen["von"], ["BIKO"])


class TestVerschmelzen(unittest.TestCase):
    def test_teilschrift_in_anderer_reihenfolge(self):
        # pdfplumber trennt bei wechselnder Teilschrift; der rechte Teil kommt zuerst
        rechts = wort("hrungszeitreihe", 583.1, 278.8)
        links = Wort(text="Überfü", x0=562.5, x1=583.0, oben=278.8, unten=286.0, schrift="Calibri")
        self.assertEqual([w.text for w in _verbinde_beruehrende([rechts, links])], ["Überführungszeitreihe"])

    def test_kern_verschmilzt_nur_direkte_nachbarn(self):
        # zwei Prüfi-Spaltenköpfe „Abhängigkeit“ stoßen aneinander (UTILMD Gas S. 141), dazwischen andere Wörter
        a = wort("Abhängigkeit", 285.0, 325.3)
        b = wort("Abhängigkeit", a.x1 + 0.2, 325.3)
        anders = wort("en", 304.4, 336.4)
        self.assertEqual(len(verschmelze_beruehrende([a, anders, b])), 3)


class TestUeberdruck(unittest.TestCase):
    def test_zwei_ebenen(self):
        # „G_0068“ und „--“ an derselben Stelle, Grundlinien leicht versetzt
        zeichen = (("G", 1122.5, 1127.0, 769.9), ("-", 1122.5, 1124.6, 770.4), ("-", 1124.6, 1126.7, 770.4),
                   ("_", 1127.0, 1130.6, 769.9), ("0", 1130.6, 1134.2, 769.9), ("0", 1134.2, 1137.8, 769.9),
                   ("6", 1137.8, 1141.4, 769.9), ("8", 1141.4, 1145.0, 769.9))
        w = Wort(text="G--_0068", x0=1122.5, x1=1145.0, oben=769.9, unten=777, zeichen=zeichen)
        self.assertEqual(_ebenen(w), ["G_0068", "--"])

    def test_normales_wort(self):
        self.assertEqual(_ebenen(wort("E_3002", 1122.5, 750.9)), ["E_3002"])


class TestUmbruch(unittest.TestCase):
    def test_pfad_vor_schraegstrich(self):
        self.assertTrue(_umbruch_ohne_strich("/maloId/dataForMarketLocationNegative", 247, 250, "/"))
        self.assertFalse(_umbruch_ohne_strich("Ablehnung", 247, 250, "/"))


class TestWerte(unittest.TestCase):
    def test_prozessschritt(self):
        d = _prozessschritt({"lfd_nr": "37150", "pruefi": "--", "sparte_strom": "X", "sparte_gas": "",
                             "code": "E_3019 G_0008"})
        self.assertEqual(d["lfd_nr"], 37150)
        self.assertEqual(d["pruefi"], "")
        self.assertTrue(d["sparte_strom"])
        self.assertFalse(d["sparte_gas"])
        self.assertEqual(d["ebd"], ["E_3019"])
        self.assertEqual(d["codelisten"], ["G_0008"])
        d = _prozessschritt({"lfd_nr": "12130", "pruefi": "33002", "code": "E_0801 GS_002"})
        self.assertEqual((d["ebd"], d["codelisten"]), (["E_0801"], ["GS_002"]))

    def test_erweiterte_zuordnung(self):
        d = _ez({"kennung": "EZ-10", "logik": ["[12] -> [ZO-T15] -->**", "⊻"],
                 "voraussetzungen": "[11] wenn RFF+Z41 vorhanden [12] wenn RFF+Z41 nicht vorhanden"})
        self.assertEqual([v["nr"] for v in d["voraussetzungen"]], [11, 12])
        self.assertEqual(d["voraussetzungen"][1]["text"], "wenn RFF+Z41 nicht vorhanden")


class TestAbgleichAhb(unittest.TestCase):
    PID = {"dokument": {"datei": "PID_4_0.pdf"}, "pruefidentifikatoren": [
        {"pruefi": "13002", "ahb": ["MSCONS AHB"], "beschreibung": ["Zählerstand (Gas)"]},
        {"pruefi": "55001", "ahb": ["UTILMD AHB Strom"], "beschreibung": ["Anmeldung"]},
        {"pruefi": "29001", "ahb": ["SSQNOT zur Übermittlung von Mehr-/Mindermengen"], "beschreibung": ["x"]}]}

    def ahb(self, datei, *pruefis):
        return {"schema": "bdew-reader/ahb/2", "dokument": {"datei": datei},
                "anwendungsfaelle": [{"pruefi": p, "name": "n"} for p in pruefis] + [{"name": "ohne Prüfi"}]}

    def test_abgleich(self):
        e = pruefe_pid_gegen_ahb(self.PID, [self.ahb("MSCONS_AHB_3_1.pdf", "13002", "13099"),
                                            self.ahb("INVOIC_AHB_1_0.pdf", "55001")])
        self.assertEqual([x["pruefi"] for x in e["format_ohne_ahb"]], ["29001"])
        self.assertEqual(e["nur_pid"], [])
        self.assertEqual([x["pruefi"] for x in e["nur_ahb"]], ["13099"])
        self.assertEqual(e["ahb_abweichend"], [{"pruefi": "55001", "pid": ["UTILMD"], "ahb": ["INVOIC"]}])
        self.assertFalse(e["in_ordnung"])

    def test_pruefi_fehlt_im_ahb_des_formats(self):
        e = pruefe_pid_gegen_ahb(self.PID, [self.ahb("MSCONS_AHB_3_1.pdf", "13099")])
        self.assertEqual([x["pruefi"] for x in e["nur_pid"]], ["13002"])

    def test_ahb_ohne_gelesene_anwendungsfaelle(self):
        e = pruefe_pid_gegen_ahb(self.PID, [self.ahb("MSCONS_AHB_3_1.pdf")])
        self.assertEqual([x["pruefi"] for x in e["nur_pid"]], ["13002"])

    def test_nur_pid_ist_in_ordnung(self):
        e = pruefe_pid_gegen_ahb(self.PID, [self.ahb("MSCONS_AHB_3_1.pdf", "13002")])
        self.assertTrue(e["in_ordnung"])


class TestSchema(unittest.TestCase):
    def test_schema_lesbar(self):
        pfad = Path(__file__).resolve().parents[1] / "src/bdew_reader/kern/schemas/pid.schema.json"
        schema = json.loads(pfad.read_text(encoding="utf-8"))
        self.assertEqual(schema["$id"], "bdew-reader/pid/1")


if __name__ == "__main__":
    unittest.main()
