"""Kommando formatstand: Manifest, unlesbare Dokumente, Übernahme in den Zielordner."""

import contextlib
import hashlib
import io
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from bdew_reader.cockpit import ablage, formatstand  # noqa: E402
from bdew_reader.cockpit.__main__ import main  # noqa: E402


def leeres_pdf() -> bytes:
    """Gültige PDF mit einer leeren Seite."""
    teile = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Count 1/Kids[3 0 R]>>",
             b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Resources<<>>/Contents 4 0 R>>", b"<</Length 0>>stream\n\nendstream"]
    pdf, stellen = b"%PDF-1.7\n", []
    for n, teil in enumerate(teile, 1):
        stellen.append(len(pdf))
        pdf += b"%d 0 obj\n%s\nendobj\n" % (n, teil)
    tabelle = b"".join(b"%010d 00000 n \n" % s for s in stellen)
    return pdf + b"xref\n0 5\n0000000000 65535 f \n" + tabelle + b"trailer<</Size 5/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % len(pdf)


def rumpf(verbindung, speicher, art, pdf, ordner):
    """Leseprozess für die Tests: „haengt“ und „stirbt“ statt zu lesen."""
    if art == "haengt":
        time.sleep(60)
    if art == "stirbt":
        os._exit(7)
    verbindung.send((0, f"{art} gelesen\n"))


class MitOrdner(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ordner = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def manifest(self, **staende):
        datei = self.ordner / "manifest.json"
        datei.write_text(json.dumps({"schema": formatstand.SCHEMA, "formatstaende": staende}), encoding="utf-8")
        return datei

    def dokument(self, art, datei, **mehr):
        (self.ordner / datei).write_bytes(b"kein PDF " + datei.encode())
        return {"art": art, "datei": datei, **mehr}

    def stand(self):
        return [self.dokument("ahb", "a.pdf", name="ORDERS_AHB_1_1b_20260401.pdf"), self.dokument("mig", "m.pdf"),
                self.dokument("af", "af.pdf")]


class TestManifest(MitOrdner):
    def test_lesen(self):
        m = formatstand.lies_manifest(self.manifest(FV2604={"dokumente": self.stand(), "ebd_je_schritt_aus": "FV2610"},
                                                    FV2610={"dokumente": self.stand()}))
        self.assertEqual([d["name"] for d in m["FV2604"]["dokumente"]], ["ORDERS_AHB_1_1b_20260401.pdf", "m.pdf", "af.pdf"])
        self.assertEqual(m["FV2604"]["ebd_je_schritt_aus"], "FV2610")
        self.assertTrue(m["FV2610"]["dokumente"][0]["datei"].is_file())        # relativ zum Manifest

    def fehler(self, **staende):
        with self.assertRaises(formatstand.ManifestFehler) as e:
            formatstand.lies_manifest(self.manifest(**staende))
        return str(e.exception)

    def test_fehler_werden_gesammelt(self):
        text = self.fehler(FV2610={"dokumente": [
            self.dokument("ahb", "a.pdf"), self.dokument("af", "af1.pdf"), self.dokument("af", "af2.pdf"),
            self.dokument("xlsx", "x.pdf"), self.dokument("ebd", "e.xlsx"), {"art": "pid", "datei": "fehlt.pdf"}],
            "ebd_je_schritt_aus": "FV2704"})
        for teil in ("2 Dokumente der Art af", "unbekannte Art 'xlsx'", "'e.xlsx': PDF", "fehlt.pdf fehlt",
                     "kein Dokument der Art mig", "unbekannten Formatstand 'FV2704'"):
            self.assertIn(teil, text)

    def test_namen(self):
        stand = self.stand()
        self.assertIn("doppelt", self.fehler(FV2610={"dokumente": [*stand, {**stand[1]}]}))
        stand[1]["name"] = "../m.pdf"
        self.assertIn("einfachem Dateinamen", self.fehler(FV2610={"dokumente": stand}))
        self.assertIn("Ordnername", self.fehler(**{"../FV": {"dokumente": self.stand()}}))

    def test_schema(self):
        datei = self.ordner / "m.json"
        datei.write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(formatstand.ManifestFehler, "Schema"):
            formatstand.lies_manifest(datei)


class TestLauf(MitOrdner):
    def lauf(self, datei):
        aus = io.StringIO()
        with contextlib.redirect_stdout(aus):
            code = main(["formatstand", str(datei), "--ausgabe", str(self.ordner / "aus"), "--arbeit", str(self.ordner / "arbeit"),
                         "--jobs", "1", "--bericht", str(self.ordner / "bericht.json")])
        return code, aus.getvalue()

    def test_unlesbares_pdf(self):
        code, text = self.lauf(self.manifest(FV2604={"dokumente": self.stand()}, FV2610={"dokumente": self.stand()}))
        self.assertEqual(code, 2)
        self.assertIn("nicht lesbar: ORDERS_AHB_1_1b_20260401.pdf, af.pdf, m.pdf; Ausgabe unverändert", text)
        self.assertEqual(text.count("ORDERS_AHB_1_1b_20260401.pdf: nicht lesbar"), 1)      # in beiden Ständen, einmal gelesen
        self.assertFalse((self.ordner / "aus").exists())
        bericht = json.loads((self.ordner / "bericht.json").read_text(encoding="utf-8"))
        self.assertEqual({d["ergebnis"] for d in bericht["dokumente"]}, {"nicht lesbar"})
        self.assertIn("m.pdf: nicht lesbar (", bericht["dokumente"][1]["befunde"][0])        # mit Grund

    def test_pruefsumme(self):
        stand = self.stand()
        stand[1]["sha256"] = hashlib.sha256(b"anderer Inhalt").hexdigest()
        code, text = self.lauf(self.manifest(FV2610={"dokumente": stand}))
        self.assertEqual(code, 2)
        self.assertIn("m.pdf: Prüfsumme weicht vom Manifest ab", text)


    def test_leere_pdf_sind_nicht_lesbar(self):
        dokumente = []
        for art, name in (("ahb", "ORDERS_AHB_1_1b_20260401.pdf"), ("mig", "ORDERS_MIG_1_4c_20260401.pdf"), ("af", "AF.pdf"),
                          ("codeliste", "CL.pdf"), ("ebd", "EBD.pdf"), ("pid", "PID.pdf")):
            (self.ordner / name).write_bytes(leeres_pdf() + b"\n%" + art.encode())
            dokumente.append({"art": art, "datei": name})
        alt = self.ordner / "aus/FV2610/Bestellvorgang/ORDERS/ahb/17001.json"
        alt.parent.mkdir(parents=True)
        alt.write_text('{"meta": {"layout": "pdf"}}', encoding="utf-8")
        code, text = self.lauf(self.manifest(FV2610={"dokumente": dokumente}))
        self.assertEqual(code, 2)
        bericht = json.loads((self.ordner / "bericht.json").read_text(encoding="utf-8"))
        self.assertEqual({d["name"]: d["ergebnis"] for d in bericht["dokumente"]}, dict.fromkeys((d["datei"] for d in dokumente), "nicht lesbar"))
        self.assertIn("ORDERS_AHB_1_1b_20260401.pdf: nicht lesbar (keine Anwendungsfälle gefunden)", text)
        self.assertTrue(alt.is_file())                                         # bisheriger Stand bleibt


class TestGrenzen(unittest.TestCase):
    def test_haengender_und_abgebrochener_prozess(self):
        fertig = []
        beginn = time.monotonic()
        formatstand.lies_parallel([(a, a + ".pdf", "") for a in ("haengt", "ahb", "stirbt", "mig")], 2, zeitlimit=3 / 60, speicher=0,
                                  fertig=lambda *x: fertig.append(x), rumpf=rumpf)
        self.assertLess(time.monotonic() - beginn, 30)
        self.assertEqual([(nr, code) for nr, code, _ in fertig], [(0, 2), (1, 0), (2, 2), (3, 0)])       # Reihenfolge der Aufträge
        self.assertIn("haengt.pdf: nicht lesbar (nach 0.05 Minuten abgebrochen)", fertig[0][2])
        self.assertIn("stirbt.pdf: nicht lesbar (Leseprozess abgebrochen, Exit 7)", fertig[2][2])


class TestAblage(unittest.TestCase):
    def test_pfade(self):
        for ort, soll in ((ablage.pruefi("FV2610", "UTILMD_STROM", "55001"), "FV2610/Stammdaten/UTILMD/Strom/ahb/55001.json"),
                          (ablage.mig("FV2610", "UTILMD_GAS"), "FV2610/Stammdaten/UTILMD/Gas/mig.json"),
                          (ablage.ahb_dokument("FV2610", "CONTRL"), "FV2610/Servicenachrichten/CONTRL/ahb_dokument.json"),
                          (ablage.mig_dokument("FV2604", "COMDIS"), "FV2604/Rechnungsstellung/COMDIS/mig_dokument.json"),
                          (ablage.mig("FV2610", "NEUNEU"), "FV2610/Weitere/NEUNEU/mig.json"),
                          (ablage.codelisten("FV2610"), "FV2610/Codelisten/codelisten.json"),
                          (ablage.ebd("FV2610"), "FV2610/Codelisten/EBD/ebd.json"),
                          (ablage.aenderungen("FV2610"), "FV2610/aenderungen.json"),
                          (ablage.anwendungsuebersicht("FV2610"), "FV2610/anwendungsuebersicht.json")):
            self.assertEqual(ort.as_posix(), soll)


class TestAenderungen(MitOrdner):
    def test_alle_dokumente(self):
        ordner = self.ordner / "gelesen"
        (ordner / formatstand.HISTORIE).mkdir(parents=True)
        (ordner / formatstand.HISTORIE / "a_Historie.json").write_text(json.dumps({"eintraege": [{"id": "27360"}]}), encoding="utf-8")
        a, m = ("ahb", "a.pdf", "1" * 64), ("mig", "m.pdf", "2" * 64)
        erg = formatstand.aenderungen([{"art": k[0], "name": k[1], "schluessel": k} for k in (a, m)],
                                      {a: {"ordner": ordner}, m: {"ordner": self.ordner / "leer"}})
        self.assertEqual(erg["schema"], "bdew-reader/edigen-aenderungen/1")
        self.assertEqual([(d["name"], d["sha256"], d["eintraege"]) for d in erg["dokumente"]],
                         [("a.pdf", "1" * 64, [{"id": "27360"}]), ("m.pdf", "2" * 64, [])])


class TestUebernahme(MitOrdner):
    def schreibe(self, pfad, layout=None):
        p = self.ordner / pfad
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"meta": {"layout": layout}, "aus": pfad}), encoding="utf-8")

    def test_alte_dateien(self):
        for name, layout in (("35001", "pdf"), ("35002", "pdf"), ("99999", "tabs")):
            self.schreibe(f"ziel/FV2610/Bestellvorgang/REQOTE/ahb/{name}.json", layout)
        self.schreibe("ziel/FV2604/Bestellvorgang/REQOTE/ahb/11111.json", "pdf")
        self.schreibe("ziel/FV2610/Weitere/ALT/mig.json")
        self.schreibe("neu/FV2610/Bestellvorgang/REQOTE/ahb/35001.json", "pdf")
        self.schreibe("neu/FV2610/Bestellvorgang/REQOTE/mig.json")
        formatstand.uebernimm(self.ordner / "neu", self.ordner / "ziel", "FV2610")
        da = sorted(p.relative_to(self.ordner / "ziel").as_posix() for p in (self.ordner / "ziel").rglob("*.json"))
        # 35002 gibt es nicht mehr; 99999 stammt nicht aus den PDF und bleibt
        self.assertEqual(da, [
            "FV2604/Bestellvorgang/REQOTE/ahb/11111.json", "FV2610/Bestellvorgang/REQOTE/ahb/35001.json",
            "FV2610/Bestellvorgang/REQOTE/ahb/99999.json", "FV2610/Bestellvorgang/REQOTE/mig.json"])
        self.assertIn("neu/", (self.ordner / "ziel/FV2610/Bestellvorgang/REQOTE/ahb/35001.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
