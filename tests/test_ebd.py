"""Tests für den EBD-Leser (Prüfschritte, Ergebnisse) und den Abgleich AHB ↔ EBD."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.cockpit.ebd_ahb import pruefe_ahb_gegen_ebd  # noqa: E402
from bdew_reader.ebd.leser import (  # noqa: E402
    _abschnitt, _eigene_zeile, _ergebnis, _kopf_rolle, _schritte, _teile_zeile, _SCHLUESSEL,
)
from bdew_reader.kern import Seite, Wort  # noqa: E402
from bdew_reader.kern.gliederung import ueberschrift  # noqa: E402
from bdew_reader.kern.raster import raster_der_seite  # noqa: E402
from bdew_reader.kern.seite import Flaeche  # noqa: E402
from bdew_reader.kern.tabelle import Tabelle, datenzeilen, echte_kopfzellen, spaltennamen  # noqa: E402

SPALTEN = ["Nr.", "Prüfschritt", "Prüfergebnis", "Code", "Hinweis"]
GRAU = (0.847, 0.875, 0.894)


def zeile(nr, frage, erg, code="", hinweis="", seite=46, gruppe=None, lage=None, **mehr):
    z = {"werte": dict(zip(SPALTEN, (nr, frage, erg, code, hinweis))), "seite": seite, **mehr}
    if gruppe is not None:
        z["_gruppen"] = [gruppe, gruppe, None, None, None]
    if lage is not None:
        z["_lage"] = lage
    return z


def wort(text, x0, oben, fett=False):
    return Wort(text=text, x0=x0, x1=x0 + 5 * len(text), oben=oben, unten=oben + 9,
                schrift="Calibri-Bold" if fett else "Calibri", groesse=9,
                zeichen=tuple((c, x0 + 5 * i, x0 + 5 * (i + 1), oben, 9.0) for i, c in enumerate(text)))


class TestErgebnis(unittest.TestCase):
    def test_sprung(self):
        e = _ergebnis("ja → 20", "", "")
        self.assertEqual((e["ergebnis"], e["folge"], e["code"]), ("ja", "20", None))

    def test_code(self):
        e = _ergebnis("nein", "A01", "Cluster: Ablehnung Fristüberschreitung")
        self.assertEqual((e["ergebnis"], e["folge"], e["code"]), ("nein", None, "A01"))

    def test_ohne_bedingung_und_ende(self):
        self.assertEqual(_ergebnis("→ 110", "", "Aufnahme")["folge"], "110")
        self.assertEqual(_ergebnis("ja → Ende", "", "")["folge"], "Ende")
        self.assertEqual(_ergebnis("--", "A02", "Datenstatus")["code"], "A02")

    def test_verweis_auf_ebd(self):
        e = _ergebnis("nein", "", "EBD E_0621_Prüfen, ob Anfrage zur Beendigung der Zuordnung erforderlich")
        self.assertEqual(e["ebd_verweise"], ["E_0621"])

    def test_unlesbar(self):
        self.assertIsNone(_ergebnis("vielleicht", "", ""))


class TestSchritte(unittest.TestCase):
    def tabelle(self, zeilen):
        return Tabelle(kontext="E_0614@6.2.1", titel="", spalten=SPALTEN, seiten=[46], zeilen=zeilen)

    def test_gruppiert_nach_nr(self):
        t = self.tabelle([zeile("10", "Frage?", "ja → 20", gruppe=1), zeile("10", "Frage?", "nein → 500", gruppe=1),
                          zeile("20", "Zweite?", "ja", "A01", "Cluster", gruppe=2)])
        s, b = _schritte([t])
        self.assertEqual([x["nr"] for x in s], ["10", "20"])
        self.assertEqual([e["folge"] for e in s[0]["ergebnisse"]], ["20", "500"])
        self.assertEqual(b, [])

    def test_gleiche_nr_eigene_frage(self):
        # „7*“: mehrere Prüfschritte mit derselben Nummer, je eigene Zelle im Prüfschritt (E_0047)
        t = self.tabelle([zeile("7*", "Bilanzierungsgebiet?", "nein", "A07", gruppe=1),
                          zeile("7*", "Bilanzkreis?", "nein", "A07", gruppe=2)])
        s, _ = _schritte([t])
        self.assertEqual(len(s), 2)
        self.assertEqual(s[0]["nummer"], "7")

    def test_fortsetzung_und_zwischentitel(self):
        t = self.tabelle([zeile("3", "Frage?", "nein", "A03", "Cluster: Ablehnung"),
                          zeile("", "", "", "", "Version nicht zugelassen", seite=47),
                          {"werte": dict.fromkeys(SPALTEN, ""), "zwischentitel": "Je Marktlokation …", "seite": 47},
                          zeile("4", "Vierte?", "ja → 5", seite=47)])
        s, _ = _schritte([t])
        self.assertEqual(s[0]["ergebnisse"][0]["hinweis"], "Cluster: Ablehnung Version nicht zugelassen")
        self.assertEqual(s[1]["zwischentitel"], "Je Marktlokation …")

    def test_teile_zeile(self):
        # zwei Ergebnisse in einer Zelle ohne Rahmen dazwischen
        lage = {"Prüfergebnis": [[35, 100, "ja → 150"], [35, 120, "nein"]],
                "Code": [[35, 120, "A01"]], "Hinweis": [[35, 120, "Cluster: Ablehnung"]]}
        z = zeile("140", "Frage?", "ja → 150 nein", "A01", "Cluster: Ablehnung", lage=lage)
        teile = _teile_zeile(z, SPALTEN)
        self.assertEqual([t["werte"]["Prüfergebnis"] for t in teile], ["ja → 150", "nein"])
        self.assertEqual([t["werte"]["Code"] for t in teile], ["", "A01"])

    def test_eigene_zeile_auf_folgeseite(self):
        self.assertTrue(_eigene_zeile({}, zeile("", "", "nein → 80")))
        self.assertFalse(_eigene_zeile({}, zeile("", "", "", "", "Fortsetzung des Hinweises")))


class TestUeberschriften(unittest.TestCase):
    def test_ebd_und_abschnitt(self):
        z = [wort("6.2.1", 69, 103, True), wort("E_0614_Kündigung", 113, 103, True), wort("prüfen", 251, 103, True)]
        nummer, titel = ueberschrift(z)
        self.assertEqual(nummer, "6.2.1")
        self.assertEqual(_SCHLUESSEL.match(titel).group("code"), "E_0614")
        self.assertEqual(_abschnitt([wort("AD:", 113, 75, True), wort("Kündigung", 134, 75, True)]), "AD: Kündigung")
        self.assertIsNone(_abschnitt([wort("Prüfende", 113, 75, True), wort("Rolle:", 160, 75, True)]))


class TestKopfUndMarkierung(unittest.TestCase):
    def test_farbige_daten_sind_kein_kopf(self):
        # Nr. grün markiert (Positionsebene, EBD E_0406) unter dem grauen Kopf
        flaechen = [Flaeche(70, 100, 105, 115, GRAU), Flaeche(105, 100, 410, 115, GRAU),
                    Flaeche(70, 115, 105, 140, (0.0, 1.0, 0.0)), Flaeche(105, 115, 410, 140, (1.0,))]
        woerter = [wort("Nr.", 74, 103, True), wort("Prüfschritt", 109, 103, True),
                   wort("100", 74, 120), wort("Frage?", 109, 120)]
        s = Seite(nummer=115, breite=842, hoehe=595, woerter=woerter, flaechen=flaechen)
        r = raster_der_seite(s)[0]
        self.assertEqual(len(echte_kopfzellen(r)), 2)
        spalten, kanten, _, unten = spaltennamen(r, woerter)
        z = datenzeilen(r, spalten, kanten, unten, woerter, 115)
        self.assertEqual(z[0]["werte"], {"Nr.": "100", "Prüfschritt": "Frage?"})
        self.assertEqual(z[0]["farbe"], [0.0, 1.0, 0.0])


class TestKopfNebenRolle(unittest.TestCase):
    """Kopfzeile „Prüfende Rolle“ mit einer zweiten Zelle daneben bzw. schmaler als die Tabelle."""

    def lies(self, zweite, rechts):
        # E_0622 S. 72: erste Kopfzeile endet 5 pt vor der Tabelle; E_0443 S. 314: „entspricht NB der Sparte Strom“
        flaechen = [Flaeche(70, 100, 240, 115, GRAU), Flaeche(240, 100, rechts, 115, GRAU),
                    Flaeche(70, 115, 105, 130, GRAU), Flaeche(105, 115, 240, 130, GRAU), Flaeche(240, 115, 410, 130, GRAU),
                    Flaeche(70, 130, 105, 160, (1.0,)), Flaeche(105, 130, 240, 160, (1.0,)), Flaeche(240, 130, 410, 160, (1.0,))]
        if rechts < 410:
            flaechen.append(Flaeche(rechts, 100, 410, 115, (1.0,)))
        woerter = [wort("Prüfende", 74, 103, True), wort("Rolle:", 118, 103, True), wort("NB", 150, 103, True),
                   wort("Nr.", 74, 118, True), wort("Prüfschritt", 109, 118, True), wort("Prüfergebnis", 244, 118, True),
                   wort("10", 74, 135), wort("Frage?", 109, 135), wort("ja", 244, 135)]
        woerter += [wort(w, 244 + 60 * i, 103, True) for i, w in enumerate(zweite.split())]
        s = Seite(nummer=72, breite=842, hoehe=595, woerter=woerter, flaechen=flaechen)
        meta, r = _kopf_rolle(raster_der_seite(s)[0], woerter)
        return meta, spaltennamen(r, woerter)[0]

    def test_schmale_kopfzeile(self):
        meta, spalten = self.lies("", 405)
        self.assertEqual(meta["pruefende_rolle"], "NB")
        self.assertEqual(spalten, ["Nr.", "Prüfschritt", "Prüfergebnis"])

    def test_zweite_zelle(self):
        meta, spalten = self.lies("entspricht Strom", 410)
        self.assertEqual(meta["pruefende_rolle"], "NB, entspricht Strom")
        self.assertEqual(spalten, ["Nr.", "Prüfschritt", "Prüfergebnis"])


class TestAbgleichAhb(unittest.TestCase):
    def test_abgleich(self):
        ebd = {"ebd": [{"code": "E_0004"}], "codelisten": [{"code": "S_0054"}]}
        ahb = {"dokument": {"datei": "UTILMD_AHB_Strom.pdf"},
               "verweise": {"ebd": [{"kennung": "E_0004"}, {"kennung": "E_9999"}],
                            "codeliste_nr": [{"kennung": "S_0054"}]}}
        r = pruefe_ahb_gegen_ebd(ebd, [ahb])
        self.assertEqual(r["ebd_fehlt"], [{"ebd": "E_9999", "ahb": ["UTILMD_AHB_Strom.pdf"]}])
        self.assertEqual(r["codeliste_fehlt"], [])
        self.assertFalse(r["in_ordnung"])


if __name__ == "__main__":
    unittest.main()
