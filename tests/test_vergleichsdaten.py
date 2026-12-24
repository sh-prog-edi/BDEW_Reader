"""MIG und Codelisten für den Versionsvergleich; Zeilen mit eigenen Spaltenrahmen."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from bdew_reader.cockpit.vergleichsdaten import codelisten_datei, mig_dokument  # noqa: E402
from bdew_reader.codelisten.leser import fusszeile_ab  # noqa: E402
from bdew_reader.kern.raster import Zelle  # noqa: E402
from bdew_reader.kern.tabelle import kanten_der_zeile  # noqa: E402


def segment(bez, nr, pfad=(), **mehr):
    return {"bez": bez, "nr": nr, "name": f"Name {nr}", "status_std": "C", "status_bdew": "R", "maxwdh_bdew": 1,
            "pfad": list(pfad), "seiten": [7, 8], "elemente": [], **mehr}


MIG = {"dokument": {"format": "ORDERS", "datei": "ORDERS_MIG_1_4b.pdf", "version": "1.4b", "stand": "01.04.2026"},
       "struktur": [
           {"art": "segment", "bez": "BGM", "nr": "00002"},
           {"art": "gruppe", "bez": "SG1", "inhalt": "Referenz", "status_std": "C", "status_bdew": "D", "maxwdh_bdew": 9,
            "kinder": [{"art": "segment", "bez": "RFF", "nr": "00003"}, {"art": "segment", "bez": "DTM", "nr": "00004"}]}],
       "segmente": [
           segment("BGM", "00002"),
           segment("RFF", "00003", ["SG1"], bemerkung="Hinweis", beispiel={"segmente": ["RFF+Z13:17001'"], "text": "Text"},
                   elemente=[{"art": "gruppe", "bez": "C506", "stelle": "1", "name": "Referenz", "status_std": "M", "status_bdew": "M",
                              "komponenten": [{"art": "de", "bez": "1153", "stelle": "1.1", "name": "Qualifier", "status_std": "M",
                                               "status_bdew": "M", "format_std": "an..3", "format_bdew": "an..3",
                                               "codes": [{"code": "Z13", "name": "Prüfidentifikator", "beschreibung": None}]}]}]),
           segment("DTM", "00004", ["SG1"])]}


def liste(datei="K_1_4.pdf", **mehr):
    return {"dokument": {"titel": "EDI@Energy Codeliste der Konfigurationen", "datei": datei, "version": "1.4", "stand": "01.04.2026"},
            "fussnoten": [{"nr": "3", "text": "nur bis 2027"}],
            "kapitel": [{"nummer": "1", "titel": "Einleitung", "seite": 3, "text": "Text"},
                        {"nummer": "9", "titel": "Änderungshistorie", "seite": 9, "text": ""}],
            "tabellen": [{"kapitel": "2", "titel": "Produkte", "spalten": ["Code", "Name"], "kopf_fussnoten": {"Name": ["4"]},
                          "zeilen": [{"werte": {"Code": "A"}, "seite": 4, "fussnoten": {"Code": ["3"]}},
                                     {"werte": {"Code": "B", "Name": "b"}, "seite": 5}]},
                         {"kapitel": "9", "titel": "Änderungshistorie", "spalten": [], "zeilen": []}], **mehr}


class TestMigDokument(unittest.TestCase):
    def test_segmente(self):
        d = mig_dokument(MIG)
        self.assertEqual(d["quelle"], "ORDERS MIG 1.4b Stand 01.04.2026")
        self.assertEqual(d["quelle_umschlag"], "")
        bgm, rff, dtm = d["segmente"]
        self.assertEqual((bgm["gruppe"], bgm["gruppenkopf"], bgm["quelle"], bgm["seite"]), ("", None, "mig", 7))
        # Der Gruppenkopf steht nur beim ersten Segment der Gruppe
        self.assertEqual(rff["gruppenkopf"], {"name": "Referenz", "status_std": "C", "status": "D", "max_wdh": 9})
        self.assertIsNone(dtm["gruppenkopf"])
        self.assertEqual((rff["bemerkung"], rff["beispiel"]), ("Hinweis", ["RFF+Z13:17001'", "Text"]))

    def test_elemente(self):
        c506, = mig_dokument(MIG)["segmente"][1]["elemente"]
        self.assertNotIn("codes", c506)
        self.assertEqual(c506["komponenten"], [{
            "id": "1153", "stelle": "1.1", "name": "Qualifier", "status_std": "M", "status": "M", "format_std": "an..3",
            "format": "an..3", "anwendung": "", "codes": [["Z13", "Prüfidentifikator", ""]]}])


class TestCodelisten(unittest.TestCase):
    def test_tabellen_und_fussnoten(self):
        d = codelisten_datei([liste()])["codelisten"]["Codeliste der Konfigurationen"]
        self.assertEqual([k["titel"] for k in d["kapitel"]], ["Einleitung"])       # ohne Änderungshistorie
        t, = d["tabellen"]
        self.assertEqual(t["fussnoten"], {"Name": ["Fußnote 4"]})                    # Text im Dokument nicht gefunden
        self.assertEqual(t["zeilen"], [{"werte": ["A", ""], "seite": 4, "fussnoten": {"Code": ["nur bis 2027"]}},
                                       {"werte": ["B", "b"], "seite": 5}])

    def test_zwei_fassungen(self):
        with self.assertRaisesRegex(ValueError, "zwei Fassungen"):
            codelisten_datei([liste(), liste("K_1_3c.pdf")])


class TestKantenDerZeile(unittest.TestCase):
    KOPF = [50, 150, 325, 500]

    def reihe(self, *kanten):
        return [Zelle(a, 100, b, 120, False) for a, b in zip(kanten, kanten[1:])]

    def test_verschobene_rahmen(self):
        self.assertEqual(kanten_der_zeile(self.reihe(50, 150, 388, 500), self.KOPF), [50, 150, 388, 500])

    def test_kopf_gilt(self):
        for kanten in ((50, 150, 326, 500), (50, 150, 500), (90, 150, 388, 500)):   # gleich, verbunden, andere Tabelle
            self.assertEqual(kanten_der_zeile(self.reihe(*kanten), self.KOPF), self.KOPF)


class TestFusszeile(unittest.TestCase):
    def wort(self, text, x0, oben):
        return SimpleNamespace(text=text, x0=x0, oben=oben)

    def test_adresse_mit_seitenzahl(self):
        fuss = [self.wort("BDEW", 60, 811.3), self.wort("Seite:", 496, 811.7), self.wort("3", 525, 811.7)]
        self.assertAlmostEqual(fusszeile_ab([self.wort("November", 310, 790.4), *fuss], 842), 809.7)

    def test_seite_im_text(self):
        for woerter in ([self.wort("Seite", 60, 780), self.wort("des", 90, 780)],          # keine Zahl
                        [self.wort("Seite", 60, 400), self.wort("3", 90, 400)]):            # nicht am Seitenende
            self.assertEqual(fusszeile_ab(woerter, 842), 842)


if __name__ == "__main__":
    unittest.main()
