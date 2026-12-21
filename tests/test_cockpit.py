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


if __name__ == "__main__":
    unittest.main()
