"""Tests für das Cockpit: Zuordnung der Service-Segmente."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.cockpit.umschlag import ordne_umschlag_zu, vergleiche  # noqa: E402


def segment(nr, bez, status_bdew_0026="D", codes_0007=("14", "500", "502"), bezuege_0026=()):
    return {
        "nr": nr, "bez": bez, "kennung": bez, "name": f"{bez}-Segment", "status_std": "M", "maxwdh_std": 1,
        "status_bdew": "M", "maxwdh_bdew": 1, "ebene": 0,
        "elemente": [
            {"art": "gruppe", "bez": "S002", "stelle": [2], "status_std": "M", "status_bdew": "M", "komponenten": [
                {"art": "element", "bez": "0007", "stelle": [2, 2], "status_std": "C", "status_bdew": "R",
                 "format_std": "an..4", "format_bdew": "an..4", "codes": [{"code": c} for c in codes_0007]}]},
            {"art": "element", "bez": "0026", "stelle": [7], "status_std": "C", "status_bdew": status_bdew_0026,
             "format_std": "an..14", "format_bdew": "an..14", "codes": [], "bezuege_bemerkung": list(bezuege_0026)},
        ],
    }


SERVICE = {
    "dokument": {"datei": "Allgemeine_Festlegungen_6_1d_20260401.pdf", "version": "6.1d", "stand": "01.04.2026"},
    "segmente": [segment("1", "UNA"), segment("2", "UNB"), segment("1141", "UNZ")],
}


class TestUmschlag(unittest.TestCase):
    def test_ohne_eigene_servicesegmente(self):
        mig = {"segmente": [segment("00003", "UNH"), segment("00491", "UNT")]}
        u = ordne_umschlag_zu(mig, SERVICE)["umschlag"]
        self.assertEqual([(e["bez"], e["herkunft"], e["segment"]["nr"]) for e in u["vor"]],
                         [("UNA", "allgemeine_festlegungen", "1"), ("UNB", "allgemeine_festlegungen", "2")])
        self.assertEqual([(e["bez"], e["segment"]["nr"]) for e in u["nach"]], [("UNZ", "1141")])
        self.assertEqual((u["fehlt"], u["abweichungen"]), ([], []))
        self.assertEqual(u["quelle"]["version"], "6.1d")

    def test_mig_hat_vorrang_und_abweichung_wird_gemeldet(self):
        mig = {"segmente": [segment("00002", "UNB", status_bdew_0026="R"), segment("00003", "UNH"),
                            segment("00040", "UNZ")]}
        u = ordne_umschlag_zu(mig, SERVICE)["umschlag"]
        self.assertEqual([(e["bez"], e["herkunft"]) for e in u["vor"] + u["nach"]],
                         [("UNA", "allgemeine_festlegungen"), ("UNB", "mig"), ("UNZ", "mig")])
        self.assertEqual(u["vor"][1]["segment"]["nr"], "00002")
        self.assertEqual(u["abweichungen"], [{"text": "UNB 0026 [7]: status_bdew MIG='R', AF='D'", "begruendung": None}])

    def test_begruendete_abweichung(self):
        grund = "DE0026: Dieses Datenelement … In der Nachricht MSCONS ist eine Angabe erforderlich."
        service = {"dokument": {}, "segmente": [segment("2", "UNB", bezuege_0026=[grund])]}
        mscons = {"dokument": {"format": "MSCONS"}, "segmente": [segment("00002", "UNB", status_bdew_0026="R")]}
        u = ordne_umschlag_zu(mscons, service)["umschlag"]
        self.assertEqual(u["abweichungen"], [{"text": "UNB 0026 [7]: status_bdew MIG='R', AF='D'", "begruendung": grund}])
        utilmd = {"dokument": {"format": "UTILMD"}, "segmente": [segment("00002", "UNB", status_bdew_0026="R")]}
        u = ordne_umschlag_zu(utilmd, service)["umschlag"]
        self.assertIsNone(u["abweichungen"][0]["begruendung"])

    def test_codes_und_fehlende_segmente(self):
        self.assertEqual(vergleiche(segment("00002", "UNB", codes_0007=("500",)), segment("2", "UNB")),
                         [{"text": "UNB 0007 [2, 2]: Codes MIG=['500'], AF=['14', '500', '502']", "begruendung": None}])
        u = ordne_umschlag_zu({"segmente": []}, {"segmente": [segment("2", "UNB")]})["umschlag"]
        self.assertEqual(u["fehlt"], ["UNA", "UNZ"])

    def test_kopie_statt_verweis(self):
        mig = {"segmente": []}
        u = ordne_umschlag_zu(mig, SERVICE)["umschlag"]
        u["vor"][0]["segment"]["name"] = "geändert"
        self.assertEqual(SERVICE["segmente"][0]["name"], "UNA-Segment")


class TestJsonOrdner(unittest.TestCase):
    """Ausgabeordner mit JSON älterer Fassungen aus früheren Läufen."""

    def test_nur_aktuellste_fassung(self):
        import contextlib
        import io
        import json
        import tempfile

        from bdew_reader.cockpit.__main__ import _lies_json

        namen = ["ORDERS_AHB_1_1b_20260401.pdf", "ORDERS_AHB_1_1b_Fehlerkorrektur_20261119.pdf", "Eigenes_AHB.pdf"]
        with tempfile.TemporaryDirectory() as ordner:
            for n in namen:
                Path(ordner, Path(n).stem + ".json").write_text(
                    json.dumps({"schema": "bdew-reader/ahb/1", "dokument": {"datei": n}}), encoding="utf-8")
            Path(ordner, "bericht.json").write_text('{"schema": "bdew-reader/abgleich-ahb-ebd/1"}', encoding="utf-8")
            aus = io.StringIO()
            with contextlib.redirect_stdout(aus):
                gelesen = _lies_json(ordner, "bdew-reader/ahb/")
        self.assertEqual(sorted(d["dokument"]["datei"] for _, d in gelesen), sorted(namen[1:]))
        self.assertIn("übergangen: ORDERS_AHB_1_1b_20260401.pdf", aus.getvalue())

    def test_codelisten(self):
        from bdew_reader.cockpit.fassungen import nur_aktuellste

        alt, neu = "Codeliste-Konfigurationen_1_4_20260401.pdf", "Codeliste-Konfigurationen_1_4_Fehlerkorrektur_20261119.pdf"
        gewaehlt, uebergangen = nur_aktuellste([alt, neu])
        self.assertEqual(gewaehlt, {neu})
        self.assertEqual([n for n, _ in uebergangen], [alt])


if __name__ == "__main__":
    unittest.main()


class TestVerknuepfung(unittest.TestCase):
    MIG = {"schema": "bdew-reader/mig/1", "dokument": {"datei": "X_MIG.pdf", "format": "UTILMD", "version": "S2.2"},
           "segmente": [
               {"nr": "00001", "bez": "UNH", "gruppe": "", "status_bdew": "M", "pfad": [], "elemente": [
                   {"art": "element", "bez": "0062", "status_bdew": "M", "codes": []},
                   {"art": "gruppe", "bez": "S009", "status_bdew": "M", "komponenten": [
                       {"art": "element", "bez": "0065", "status_bdew": "M", "codes": [{"code": "UTILMD"}]}]}]},
               {"nr": "00010", "bez": "NAD", "gruppe": "SG2", "status_bdew": "D", "pfad": ["SG2"], "elemente": [
                   {"art": "element", "bez": "3207", "status_bdew": "R", "codes": []},
                   {"art": "element", "bez": "3124", "status_bdew": "N", "codes": []}]},
               {"nr": "00011", "bez": "RFF", "gruppe": "SG2", "status_bdew": "R", "pfad": ["SG2"], "elemente": []}]}

    @staticmethod
    def zeile(art, seite=5, **k):
        d = {"seite": seite, "art": art, **k}
        if "status" in k:
            from bdew_reader.ahb.ausdruck import parse_zelle
            d["status"] = parse_zelle(k["status"])
        return d

    def ahb(self, zeilen, stand="S2.2"):
        return {"dokument": {"datei": "X_AHB.pdf", "format": "UTILMD", "version": "2.2", "stand_mig": stand},
                "anwendungsfaelle": [{"pruefi": "55001", "name": "Test", "seiten": [5], "zeilen": zeilen}],
                "verweise_allgemeine_festlegungen": [{"nr": "UB1", "seiten": [5]}],
                "bedingungen": [{"nr": 931, "text": "Format: ZZZ = +00"}]}

    def test_zuordnung(self):
        from bdew_reader.cockpit.verknuepfung import ordne_mig_zu
        self.assertEqual(ordne_mig_zu(self.ahb([]), [self.MIG])[1], "Stand MIG")
        self.assertIsNone(ordne_mig_zu(self.ahb([], stand="S2.1"), [self.MIG])[0])
        self.assertEqual(ordne_mig_zu(self.ahb([], stand=""), [self.MIG])[1],
                         "einziges MIG des Formats (Stand MIG fehlt im AHB)")

    def test_pruefungen(self):
        from bdew_reader.cockpit.verknuepfung import verknuepfe
        z = self.zeile
        r = verknuepfe(self.ahb([
            z("segment", segment="UNH", nr="00001", status="Muss"),
            z("datenelement", segment="UNH", nr="00001", de="0065", code="UTILMD", status="X"),
            z("datenelement", segment="UNH", nr="00001", de="0065", code="ORDERS", status="X"),
            z("segmentgruppe", gruppe="SG2", status="Soll [1]"),
            z("segment", gruppe="SG2", segment="NAD", nr="00010", status="Soll [1]"),
            z("datenelement", gruppe="SG2", segment="NAD", nr="00010", de="3207", status="M [2]"),
            z("datenelement", gruppe="SG2", segment="NAD", nr="00010", de="3124", status="X"),
            z("datenelement", gruppe="SG2", segment="NAD", nr="00010", de="9999", status="X"),
            z("segment", gruppe="SG2", segment="RFF", nr="00011", status="Kann"),
            z("segment", gruppe="SG9", segment="LOC", nr="00099", status="Muss"),
        ]), self.MIG)
        arten = sorted(b["art"] for b in r["befunde"])
        self.assertEqual(arten, ["code_fehlt_im_mig", "de_fehlt_im_mig", "nr_fehlt_im_mig", "status_n_genutzt",
                                 "status_unpassend", "status_unpassend"])
        self.assertFalse(r["in_ordnung"])
        self.assertEqual(r["zaehlung"]["segmente"], 4)
        self.assertEqual(r["mig_segmente_ohne_anwendungsfall"], [])

    def test_ub(self):
        from bdew_reader.cockpit.verknuepfung import pruefe_ub
        ub = {"ub_bedingungen": [{"nr": "UB1", "bedingungen": [{"nr": 931, "text": "Format: ZZZ = +00"}]}]}
        self.assertTrue(pruefe_ub(self.ahb([]), ub)["in_ordnung"])
        a = self.ahb([])
        a["verweise_allgemeine_festlegungen"].append({"nr": "UB4", "seiten": [6]})
        a["bedingungen"] = [{"nr": 931, "text": "Format: ZZZ = +01"}]
        r = pruefe_ub(a, ub)
        self.assertEqual(r["befunde"], ["[UB4] verwendet, aber in den Allgemeinen Festlegungen nicht definiert"])
        self.assertEqual(len(r["formattexte_anders"]), 1)


class TestFassungen(unittest.TestCase):
    def test_aktuellste_je_dokument(self):
        from bdew_reader.cockpit.fassungen import waehle_aktuellste
        namen = ["E:/q/UTILMD_AHB_Strom_2_2_20260401.pdf", "E:/q/UTILMD_AHB_Strom_2_2_Fehlerkorrektur_20261119.pdf",
                 "E:/q/UTILTS_MIG_1_1e_20241001.pdf", "E:/q/UTILTS_MIG_1.1e_Fehlerkorrektur_20241213.pdf",
                 "E:/q/INSRPT_AHB_1_1g_20211001.pdf", "E:/q/INSRPT_AHB_1_1g_außerordentliche_20251211.pdf",
                 "E:/q/INVOIC_MIG_2.8e_20250401.pdf", "E:/q/CONTRL_2_0b_20211001.pdf",
                 "E:/q/UTILMD_AHB_Gas_1_2_20260401.pdf"]
        gewaehlt, uebergangen = waehle_aktuellste(namen)
        self.assertEqual([n.split("/")[-1] for n in gewaehlt], [
            "UTILMD_AHB_Strom_2_2_Fehlerkorrektur_20261119.pdf", "UTILTS_MIG_1.1e_Fehlerkorrektur_20241213.pdf",
            "INSRPT_AHB_1_1g_außerordentliche_20251211.pdf", "INVOIC_MIG_2.8e_20250401.pdf",
            "UTILMD_AHB_Gas_1_2_20260401.pdf"])
        self.assertEqual(len(uebergangen), 4)
        self.assertIn("nicht als MIG/AHB-Fassung erkannt", dict(uebergangen)["E:/q/CONTRL_2_0b_20211001.pdf"])

    def test_mig_zuordnung_aktuellste(self):
        from bdew_reader.cockpit.verknuepfung import ordne_mig_zu
        alt = {"dokument": {"datei": "UTILMD_MIG_Strom_S2_2_20260401.pdf", "format": "UTILMD", "version": "S2.2"}}
        neu = {"dokument": {"datei": "UTILMD_MIG_Strom_S2_2_Fehlerkorrektur_20261119.pdf", "format": "UTILMD",
                            "version": "S2.2"}}
        ahb = {"dokument": {"format": "UTILMD", "stand_mig": "S2.2"}}
        mig, art = ordne_mig_zu(ahb, [neu, alt])
        self.assertIs(mig, neu)
        self.assertEqual(art, "Stand MIG, aktuellste von 2 Fassungen")
