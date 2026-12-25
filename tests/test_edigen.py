"""Tests für die Ausgabe an den EdifactGenerator."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.cockpit.edigen import ahb_dokument, datenelemente, ebd_datei, Export, mig_datei, ordne_stellen_zu, quellenangabe  # noqa: E402


def de(bez, stelle, name, codes=(), anwendung="", fmt="an..3"):
    return {"art": "element", "bez": bez, "name": name, "status_std": "M", "status_bdew": "M", "stelle": stelle,
            "format_std": fmt, "format_bdew": fmt, "anwendung": anwendung,
            "codes": [{"code": c, "name": c} for c in codes]}


def gruppe(bez, stelle, *komponenten):
    return {"art": "gruppe", "bez": bez, "name": bez, "status_std": "C", "status_bdew": "R", "stelle": [stelle],
            "komponenten": list(komponenten)}


STS = {"nr": "00033", "zaehler": "0250", "bez": "STS", "name": "Transaktionsgrund", "status_std": "C", "status_bdew": "R",
       "maxwdh_std": 99, "maxwdh_bdew": 1, "ebene": 2, "pfad": ["SG4"], "beispiel": {"segmente": ["STS+7++E01+ZW4+E03'"]},
       "elemente": [gruppe("C601", 1, de("9015", [1, 1], "Statuskategorie, Code", ["7"])),
                    gruppe("C555", 2, de("4405", [2, 1], "Status, Code")),
                    gruppe("C556", 3, de("9013", [3, 1], "Statusanlass, Code", ["E01", "E03"], "Transaktionsgrund")),
                    gruppe("C556", 4, de("9013", [4, 1], "Statusanlass, Code", ["ZW4", "ZAP"],
                                         "Transaktionsgrundergänzung Dieses Datenelement definiert weitere Details.")),
                    gruppe("C556", 5, de("9013", [5, 1], "Statusanlass, Code", ["E01", "E03"], "Hier wird der Grund genannt."))]}
MIG = {"dokument": {"datei": "UTILMD_MIG_Strom_S2_2_Fehlerkorrektur_20261119.pdf", "format": "UTILMD", "version": "S2.2",
                    "stand": "19.11.2026"},
       "struktur": [{"art": "gruppe", "bez": "SG4", "inhalt": "Vorgang", "status_bdew": "R", "maxwdh_bdew": 99999, "kinder": []}],
       "segmente": [STS]}


def zeile(art, d="", code="", text="X", **mehr):
    z = {"seite": 9, "art": art, "gruppe": "SG4", "segment": "STS", "nr": "00033", **mehr}
    if d:
        z["de"] = d
    if code:
        z |= {"code": code, "beschreibung": f"Name {code}"}
    z["status"] = {"text": text, "teile": [{"status": "X"}]}
    return z


ZEILEN = [zeile("datenelement", "9015", "7"), zeile("datenelement", "9013", "E01"), zeile("code", "9013", "E03"),
          zeile("datenelement", "9013", "ZW4"), zeile("datenelement", "9013", "E01"), zeile("code", "9013", "E03")]


class TestStellen(unittest.TestCase):
    def test_wiederholtes_datenelement(self):
        d = ordne_stellen_zu(ZEILEN, datenelemente(STS))
        self.assertEqual([x["stelle"] for x in d], [[0, 0], [2, 0], [2, 0], [3, 0], [4, 0], [4, 0]])

    def test_ohne_trennung_entscheidet_der_code(self):
        # alle Codes hintereinander als „code“ gelesen: ZW4 und das zweite E01 beginnen neue Vorkommen
        zeilen = [ZEILEN[1]] + [zeile("code", "9013", c) for c in ("E03", "ZW4", "E01")]
        self.assertEqual([x["stelle"][0] for x in ordne_stellen_zu(zeilen, datenelemente(STS))], [2, 2, 3, 4])

    def test_unbekannt(self):
        self.assertEqual(ordne_stellen_zu([zeile("datenelement", "9999")], datenelemente(STS)), [None])

    def test_namen(self):
        self.assertEqual([x["name"] for x in datenelemente(STS)],
                         ["Statuskategorie, Code", "Status, Code", "Transaktionsgrund", "Transaktionsgrundergänzung",
                          "Statusanlass, Code"])


class TestDateien(unittest.TestCase):
    def test_mig(self):
        d = mig_datei(MIG)
        s = d["segmente"][0]
        self.assertEqual((d["version"], d["quelle"]), ("S2.2", "UTILMD MIG Strom S2.2 Fehlerkorrektur Stand 19.11.2026"))
        self.assertEqual((s["tag"], s["nummer"], s["maxWdh"], s["gruppen"]), ("STS", "00033", "1", ["SG4"]))
        self.assertEqual(s["elemente"][2]["komponenten"][0]["codes"], [["E01", "E01"], ["E03", "E03"]])
        self.assertEqual(d["gruppen"], {"SG4": {"name": "Vorgang", "status": "R", "maxWdh": "99999"}})

    def test_umschlag(self):
        def seg(bez, nr):
            return {**STS, "bez": bez, "nr": nr, "name": f"{bez} AF", "elemente": [de("0020", [1], "Referenz", anwendung="HHMM")]}

        service = {"dokument": {}, "segmente": [{k: v for k, v in seg(b, n).items() if k != "pfad"}
                                                for b, n in (("UNA", "1"), ("UNB", "2"), ("UNZ", "1141"))]}
        d = mig_datei(MIG, service)
        self.assertEqual([(s["tag"], s["nummer"], s["gruppen"]) for s in d["segmente"]],
                         [("UNA", "00001", []), ("UNB", "00002", []), ("STS", "00033", ["SG4"]), ("UNZ", "01141", [])])
        self.assertEqual(d["segmente"][1]["elemente"][0]["name"], "Referenz")
        # führt das MIG UNB selbst (MSCONS), gilt das MIG
        eigen = {**MIG, "segmente": [{**seg("UNB", "00002"), "name": "UNB MIG"}, STS]}
        self.assertEqual([s["name"] for s in mig_datei(eigen, service)["segmente"]],
                         ["UNA AF", "UNB MIG", "Transaktionsgrund", "UNZ AF"])

    def test_name_ohne_aufgezaehlte_codes(self):
        d = {**de("7111", [1], "Merkmalswert, Code", anwendung="Pumpspeicher, Batteriespeicher Speicherart"),
             "codes": [{"code": "ZF8", "name": "Pumpspeicher"}, {"code": "ZF9", "name": "Batteriespeicher"}]}
        self.assertEqual(datenelemente({"elemente": [d]})[0]["name"], "Speicherart")

    def test_quelle(self):
        self.assertEqual(quellenangabe({"datei": "INSRPT_AHB_1_1g_außerordentliche_20251211.pdf", "format": "INSRPT",
                                        "version": "1.1g", "stand": "11.12.2025"}, "AHB"),
                         "INSRPT AHB 1.1g außerordentliche Veröffentlichung Stand 11.12.2025")

    def test_segmentzeile_fehlt(self):
        befunde = []
        fall = {"zeilen": [{"seite": 9, "art": "segmentgruppe", "gruppe": "SG4"}, *ZEILEN[:3]]}
        Export()._zeilen(fall, MIG, {}, befunde)
        self.assertEqual(befunde, [{"art": "segmentzeile_fehlt", "nr": "00033", "segment": "STS"}])

    def test_ahb_ohne_pruefis(self):
        fall = {"name": "Fehlermeldung", "seiten": [26], "zeilen": [
            {"seite": 26, "art": "segmentgruppe", "gruppe": "SG2"}, zeile("segment", text="Muss [8]")]}
        d = ahb_dokument({"dokument": {"datei": "APERAK_AHB_1_1_20261001.pdf", "format": "APERAK", "version": "1.1", "stand": "01.04.2026"},
                          "anwendungsfaelle": [fall], "bedingungen": [{"nr": 8, "text": "Wenn …"}],
                          "fehlercode_hinweise": [{"code": "26", "text": "…", "seiten": [20]}]})
        self.assertEqual((d["schema"], d["meta"]["quelle"], d["bedingungen"]),
                         ("bdew-reader/edigen-ahb/1", "APERAK AHB 1.1 Stand 01.04.2026", {"8": "Wenn …"}))
        self.assertEqual([z["status"] for z in d["anwendungsfaelle"][0]["zeilen"]], ["", "Muss [8]"])
        self.assertEqual(d["fehlercode_hinweise"][0]["code"], "26")

    def test_ebd(self):
        liste = {"code": "G_0011", "name": "Antwort", "eintraege": [{"Code": "E17", "Name": "Frist", "seite": 7}]}
        d = ebd_datei({"dokument": {"version": "4.3"}, "ebd": [{"code": "E_0003", "name": "Prüfen", "abschnitt": "AD", "seiten": [5, 6],
            "schritte": [{"nr": "1", "frage": "Fristgerecht?", "ergebnisse": [], "seiten": [5]}]}],
            "codelisten": [{**liste, "abschnitt": "A"}, {**liste, "abschnitt": "B"}]})
        self.assertNotIn("text", d["codelisten"]["G_0011"])
        verweis = {"code": "G_0088", "name": "Stornierung", "abschnitt": "", "text": ["Es ist die Codeliste G_0079 zu nutzen."]}
        d2 = ebd_datei({"dokument": {}, "ebd": [], "codelisten": [verweis, verweis]})
        self.assertEqual(d2["codelisten"]["G_0088"]["text"], ["Es ist die Codeliste G_0079 zu nutzen."])
        self.assertEqual(d["ebd"]["E_0003"], {"name": "Prüfen", "abschnitt": "AD", "rolle": "", "seite": 5, "text": [],
                                              "schritte": [{"nr": "1", "frage": "Fristgerecht?", "ergebnisse": []}]})
        self.assertEqual(d["codelisten"], {"G_0011": {"name": "Antwort", "abschnitte": ["A", "B"],
                                                      "eintraege": [{"Code": "E17", "Name": "Frist"}]}})

    def test_pruefi(self):
        ahb = {"dokument": {"datei": "X_AHB.pdf", "format": "UTILMD", "version": "2.2", "stand": "19.11.2026"},
               "bedingungen": [{"nr": 10, "text": "Wenn EBD E_0622 …"}, {"nr": 67, "text": "Codes aus Codeliste"}],
               "pakete": [{"nr": "1P", "voraussetzung": "", "bedingungen": [], "text": "Hinweis"},
                          {"nr": "2P", "voraussetzung": "[67]", "bedingungen": [67], "text": "[67] Codes"}]}
        seg = {"seite": 9, "art": "segment", "gruppe": "SG4", "segment": "STS", "nr": "00033",
               "status": {"text": "Muss [10] [UB1]", "teile": [{"status": "Muss", "ausdruck": {"folge": [{"bedingung": 10}, {"ub": 1}]}}]}}
        letzte = {**ZEILEN[3], "status": {"text": "X [2P0..1]", "teile": [{"status": "X", "ausdruck": {"paket": 2}}]}}
        fall = {"pruefi": "55001", "name": "Anmeldung", "kommunikation": "LF an NB", "zeilen": [
            {"seite": 9, "art": "abschnitt", "abschnitt": "Transaktionsgrund"},
            {"seite": 9, "art": "segmentgruppe", "gruppe": "SG4", "status": {"text": "Muss", "teile": []}}, seg, *ZEILEN[:3], letzte]}
        name = {"kapitel": "6.1", "titel": "Produkte"}
        verweise = {"codelisten": [{"datei": "K.pdf"}],
                    "bezeichnungen": {"K.pdf": {"A": {"text": "Bilanzkreis", **name}, "B": {"text": "fremd", **name}}}, "ahb": [{"datei": "X_AHB.pdf", "bedingungen": [{
            "nr": 67, "bedeutung": "erlaubte_codes", "pruefidentifikatoren": ["55001", "55002"], "bezuege": [{
                "codeliste": "K.pdf", "kapitel": [{"nummer": "6.1"}], "filter": [], "codes": ["A", "B"], "offen": [],
                "codes_je_pruefi": {"55001": ["A"], "55002": ["B"]}, "codes_ohne_pruefi": ["C"],
                "einschraenkungen": [{"pruefidentifikator": "55001", "codes": ["A"], "art": "hinweis", "text": "nur NB"},
                                     {"pruefidentifikator": "55002", "codes": ["B"], "art": "hinweis", "text": "–"}]}]}]}]}
        ebd = {"dokument": {"datei": "EBD.pdf"}, "codelisten": [], "ebd": [
            {"code": "E_0622", "name": "Anmeldung prüfen und E_0623_Beginn prüfen", "schritte": [{"ergebnisse": [
                {"code": "A07", "hinweis": "Frist"}, {"code": None, "hinweis": ""}, {"code": "A07", "hinweis": "Frist"}]}]}]}
        pid = {"dokument": {"datei": "PID.pdf"}, "prozessschritte": [
            {"pruefi": "55001", "ebd": ["E_0623"], "codelisten": ["S_0088"], "aktion": "Anmeldung"}]}
        ub = {"dokument": {"datei": "AF.pdf"}, "ub_bedingungen": [{"nr": "UB1", "darstellung": "[931] ∧ [932]"}]}
        d = Export(ub, verweise, ebd, pid).pruefi_datei(ahb, MIG, fall)

        self.assertEqual(d["meta"]["quelle"], "UTILMD AHB 2.2 Stand 19.11.2026")
        self.assertEqual(d["pakete"], {"1P": "--", "2P": "[67]"})
        self.assertEqual(d["paket_texte"], {"1P": "Hinweis", "2P": "[67] Codes"})
        z = d["lines"]
        self.assertEqual([(x["index"], x["segment_code"], x["data_element"], x["value_pool_entry"]) for x in z], [
            (1, None, None, None), (2, "STS", None, None), (3, "STS", "9015", None), (4, "STS", "9015", "7"),
            (5, "STS", "9013", None), (6, "STS", "9013", "E01"), (7, "STS", "9013", "E03"),
            (8, "STS", "9013", None), (9, "STS", "9013", "ZW4")])
        self.assertEqual(z[1]["conditions"], "[10] Wenn EBD E_0622 …\n[UB1] [931] ∧ [932]")
        self.assertEqual((z[4]["name"], z[4]["stelle"], z[4]["section_name"]), ("Transaktionsgrund", [2, 0], "Transaktionsgrund"))
        self.assertFalse([x for x in z if "_z" in x])
        self.assertEqual(d["codebezeichnungen"], {"A": {"text": "Bilanzkreis", **name, "codeliste": "K.pdf"}})
        e = d["erlaubte_codes"][0]
        self.assertEqual((e["zeilen"], e["codes"]), ([8, 9], ["A", "C"]))         # über Paket [2P]
        self.assertEqual(e["einschraenkungen"], [{"codes": ["A"], "art": "hinweis", "text": "nur NB"}])
        a = {x["schluessel"]: x for x in d["antwortcodes"]}
        self.assertEqual(a["E_0622"]["codes"], [{"code": "A07", "text": "Frist"}])
        self.assertEqual((a["E_0622"]["herkunft"], a["E_0623"]["herkunft"]), (["ahb"], ["pid"]))
        self.assertIsNotNone(a["E_0623"]["name"])                                 # gemeinsame Überschrift
        self.assertEqual(d["befunde"], [{"art": "schluessel_nicht_im_ebd_dokument", "schluessel": "S_0088"}])


if __name__ == "__main__":
    unittest.main()
