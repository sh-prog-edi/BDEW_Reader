"""Tests für Zellraster, Codelisten-Leser und Fassungswahl der Codelisten (nachgebaute Seiten)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.cockpit.fassungen import waehle_aktuellste_dokumente  # noqa: E402
from bdew_reader.codelisten.leser import _trenne_verweise, pruefziffer  # noqa: E402
from bdew_reader.kern.tabelle import (  # noqa: E402
    datenzeilen as _datenzeilen, ist_marke as _ist_marke, marken_verbinden as _marken_verbinden,
    spaltennamen as _spaltennamen, text_mit_verweisen as _text_mit_verweisen, zerlege as _zerlege,
)
from bdew_reader.kern import Seite, Wort  # noqa: E402
from bdew_reader.kern.raster import raster_der_seite  # noqa: E402
from bdew_reader.kern.seite import Flaeche, Linie, _gedrehte_woerter  # noqa: E402

GRAU = (0.847, 0.875, 0.894)
WEISS = (1.0,)


def wort(text, x0, oben, groesse=9.0, fett=False, hoch=""):
    """Wort mit Einzelzeichen; ``hoch`` wird als Hochzahl (2/3 Größe) angehängt."""
    breite = groesse * 0.5
    zeichen = [(c, x0 + i * breite, x0 + (i + 1) * breite, oben, groesse) for i, c in enumerate(text)]
    x = x0 + len(text) * breite
    for c in hoch:
        zeichen.append((c, x, x + 3.0, oben - 0.3, groesse * 2 / 3))
        x += 3.0
    return Wort(text=text + hoch, x0=x0, x1=x, oben=oben, unten=oben + groesse,
                schrift="Calibri-Bold" if fett else "Calibri", groesse=groesse, zeichen=tuple(zeichen))


def zelle(x0, oben, x1, unten, farbe):
    return Flaeche(x0=x0, oben=oben, x1=x1, unten=unten, farbe=farbe)


class TestRaster(unittest.TestCase):
    def seite(self):
        # Kopf: „Code“ | „Marktrolle“ über „NB“ | „LF“; zwei Datenzeilen, Zellen als Flächen
        flaechen = [
            zelle(70, 100, 150, 130, GRAU), zelle(150, 100, 250, 115, GRAU),
            zelle(150, 115, 200, 130, GRAU), zelle(200, 115, 250, 130, GRAU),
            zelle(74, 104, 146, 112, GRAU),             # Textbereich innen: keine eigene Zelle
            zelle(70, 130, 150, 145, WEISS), zelle(150, 130, 200, 145, WEISS), zelle(200, 130, 250, 145, WEISS),
            zelle(70, 145, 150, 160, WEISS), zelle(150, 145, 200, 160, WEISS), zelle(200, 145, 250, 160, WEISS),
        ]
        woerter = [wort("Code", 74, 104, fett=True, hoch="1"), wort("Marktrolle", 154, 104, fett=True),
                   wort("NB", 154, 118, fett=True), wort("LF", 204, 118, fett=True),
                   wort("V01", 74, 133), wort("X", 154, 133), wort("--", 204, 133),
                   wort("V02", 74, 148), wort("--", 154, 148), wort("X", 204, 148)]
        return Seite(nummer=7, breite=842, hoehe=595, woerter=woerter, flaechen=flaechen)

    def test_raster(self):
        r = raster_der_seite(self.seite())
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0].kanten, [70, 150, 200, 250])
        self.assertEqual(sum(z.kopf for z in r[0].zellen), 4)

    def test_spalten_und_zeilen(self):
        s = self.seite()
        r = raster_der_seite(s)[0]
        spalten, kanten, kv, unten = _spaltennamen(r, s.woerter)
        self.assertEqual(spalten, ["Code", "Marktrolle / NB", "Marktrolle / LF"])
        self.assertEqual(kv, {"Code": ["1"]})
        zeilen = _datenzeilen(r, spalten, kanten, unten, s.woerter, 7)
        self.assertEqual([list(z["werte"].values()) for z in zeilen], [["V01", "X", "--"], ["V02", "--", "X"]])

    def test_datenzeilen_ohne_senkrechte_rahmen(self):
        # Datenzeilen nur mit waagerechten Linien: Spalten aus dem Kopf
        flaechen = [zelle(70, 100, 150, 115, GRAU), zelle(150, 100, 250, 115, GRAU)]
        linien = [Linie(70, 130, 250, 130.5), Linie(70, 145, 250, 145.5),
                  Linie(70, 115, 70.5, 145), Linie(249.5, 115, 250, 145)]
        woerter = [wort("Code", 74, 104, fett=True), wort("Name", 154, 104, fett=True),
                   wort("A1", 74, 118), wort("Erster", 154, 118), wort("B2", 74, 133), wort("Zweiter", 154, 133)]
        s = Seite(nummer=12, breite=842, hoehe=595, woerter=woerter, flaechen=flaechen, linien=linien)
        r = raster_der_seite(s)[0]
        spalten, kanten, _, unten = _spaltennamen(r, woerter)
        zeilen = _datenzeilen(r, spalten, kanten, unten, woerter, 12)
        self.assertEqual([z["werte"] for z in zeilen],
                         [{"Code": "A1", "Name": "Erster"}, {"Code": "B2", "Name": "Zweiter"}])

    def test_verbundene_zelle_gilt_fuer_jede_zeile(self):
        # „Masse“ über zwei Zeilen verbunden (OBIS-Kennzahlen)
        flaechen = [zelle(70, 100, 150, 115, GRAU), zelle(150, 100, 250, 115, GRAU),
                    zelle(70, 115, 150, 145, WEISS), zelle(150, 115, 250, 130, WEISS), zelle(150, 130, 250, 145, WEISS)]
        woerter = [wort("Wert", 74, 104, fett=True), wort("Art", 154, 104, fett=True),
                   wort("Masse", 74, 118), wort("ungestört", 154, 118), wort("gestört", 154, 133)]
        s = Seite(nummer=32, breite=842, hoehe=595, woerter=woerter, flaechen=flaechen)
        r = raster_der_seite(s)[0]
        spalten, kanten, _, unten = _spaltennamen(r, woerter)
        zeilen = _datenzeilen(r, spalten, kanten, unten, woerter, 32)
        self.assertEqual([z["werte"] for z in zeilen],
                         [{"Wert": "Masse", "Art": "ungestört"}, {"Wert": "Masse", "Art": "gestört"}])


class TestHochzahlen(unittest.TestCase):
    def test_zerlege(self):
        t = _zerlege(wort("4.7.2", 300, 100, hoch="20"), 9.0)
        self.assertEqual((t.text, t.hoch), ("4.7.2", ["20"]))

    def test_kleine_zeile_ist_keine_hochzahl(self):
        # ganze Zeile in 8 pt unter 10-pt-Kopf: „(energetisch DE6063 = 47)“
        woerter = [wort("Mengenangabe", 100, 100, groesse=10), wort("DE6063", 100, 112, groesse=8)]
        text, vw = _text_mit_verweisen(woerter)
        self.assertEqual((text, vw), ("Mengenangabe DE6063", []))

    def test_marke_in_eigener_zeile(self):
        marke = [wort("8", 69, 489, groesse=8)]
        text = [wort("Die", 76, 492), wort("Artikel-ID", 92, 492)]
        verbunden = _marken_verbinden([marke, text])
        self.assertEqual(len(verbunden), 1)
        self.assertTrue(_ist_marke(verbunden[0], 9.0))

    def test_verweise_ohne_trennung(self):
        e = {"fussnoten": [{"nr": "28"}, {"nr": "29"}],
             "tabellen": [{"kapitel": "6.2", "kopf_fussnoten": {},
                           "zeilen": [{"seite": 60, "fussnoten": {"Code": ["2829"]}}]}]}
        befunde = _trenne_verweise(e)
        self.assertEqual(e["tabellen"][0]["zeilen"][0]["fussnoten"]["Code"], ["28", "29"])
        self.assertEqual(befunde[0]["gedruckt"], ["2829"])


class TestGedreht(unittest.TestCase):
    def test_von_unten_nach_oben(self):
        # „GPKE“ senkrecht, von unten nach oben gelesen (Matrix b = 1)
        zeichen = [{"text": c, "x0": 437.3, "x1": 447.3, "top": oben, "bottom": oben + 5, "matrix": (0, 1, -1, 0, 0, 0),
                    "fontname": "Calibri", "size": 5.0, "non_stroking_color": (0,)}
                   for c, oben in (("E", 220), ("K", 225), ("P", 230), ("G", 236))]
        w = _gedrehte_woerter(zeichen)
        self.assertEqual([x.text for x in w], ["GPKE"])
        self.assertTrue(w[0].gedreht)
        self.assertEqual(w[0].groesse, 10.0)


class TestPruefziffer(unittest.TestCase):
    def test_codes(self):
        for code in ("9991000000044", "9991000000490", "9991000000078", "9991000002082"):
            self.assertEqual(pruefziffer(code[:-1]), int(code[-1]), code)


class TestFassungen(unittest.TestCase):
    def test_codelisten(self):
        g, u = waehle_aktuellste_dokumente([
            "Codeliste-Konfigurationen_1_4_20260401.pdf",
            "Codeliste-Konfigurationen_1_4_Fehlerkorrektur_20261119.pdf",
            "Codeliste-Konfigurationen_1_4_info_Fehlerkorrektur_20261119.pdf",
            "Codeliste europaeischer Laendercodes_1_0_20170401.pdf",
            "Codeliste_europäischer_Ländercode_1.0_Fehlerkorrektur_20230330.pdf",
            "Codeliste-Lokationsbuendelstrukturen_1_0_20230331.pdf",
            "Codeliste-Lokationsbündelstrukturen_1_0_Fehlerkorrektur_20241213.pdf",
        ])
        self.assertEqual(g, ["Codeliste-Konfigurationen_1_4_Fehlerkorrektur_20261119.pdf",
                             "Codeliste_europäischer_Ländercode_1.0_Fehlerkorrektur_20230330.pdf",
                             "Codeliste-Lokationsbündelstrukturen_1_0_Fehlerkorrektur_20241213.pdf"])
        self.assertEqual(len(u), 4)


if __name__ == "__main__":
    unittest.main()
