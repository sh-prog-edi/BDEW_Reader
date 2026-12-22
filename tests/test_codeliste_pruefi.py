"""Tests: Prüfidentifikatoren in den Codelisten und Codes je Anwendungsfall."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.cockpit.ahb_codelisten import verknuepfe_ahb_codelisten  # noqa: E402
from bdew_reader.cockpit.codeliste_pruefi import codes_der_zeile, legende, zerlege_zelle  # noqa: E402

LEGENDE = ("B: Prüfidentifikator 31002 (NN-Rechnung) H: Prüfidentifikator 15002 (Angebot zur Abrechnung des "
           "Messstellenbetriebs), 31009 (MSB-Rechnung) J: Prüfidentifikatoren 15001, 17001 (Geräteübernahme)")


def tabelle(kapitel, spalten, *zeilen):
    return {"kapitel": kapitel, "titel": "", "spalten": spalten, "zeilen": [
        {"werte": dict(zip(spalten, z)), "seite": 1, "fussnoten": f} for z, f in zeilen]}


ARTIKEL = {
    "dokument": {"datei": "Artikelnummern.pdf", "titel": "Codeliste der Artikelnummern und Artikel-ID"},
    "kapitel": [{"nummer": "2", "titel": "Codeliste der Artikelnummern", "text": [LEGENDE]},
                {"nummer": "3", "titel": "Codeliste der Gruppenartikel-ID und Artikel-ID", "text": []}],
    "fussnoten": [{"nr": "6", "text": "Nur GPKE: bis 31.12.2022"}, {"nr": "7", "text": "Nur WiM: bis 31.12.2023"}],
    "tabellen": [
        tabelle("2", ["BDEW-Artikelnummer", "Prüfidentifikator: / Hinweise", "B / konform zu / GPKE",
                      "B / konform zu / GeLi Gas", "konform zu / MaBiS", "H / konform zu / WiM", "J / Geräteübern.", "auslaufend"],
                (("9990001 00005 3", "", "X", "X", "", "", "", "X"), {"auslaufend": ["6"]}),
                (("9990001 00007 9", "Wirkleistung", "X", "", "", "", "", ""), {}),
                (("9990001 00063 1", "", "", "", "X", "", "", ""), {}),
                (("9990001 00081 3", "", "", "", "", "X", "", ""), {"H / konform zu / WiM": ["7"]}),
                (("9990001 00065 7", "", "X", "X", "", "", "X", "X"), {"auslaufend": ["6"]})),
        tabelle("3", ["ID", "INVOIC / Codeverwendung"], (("1-01-1-001", "X"), {}))],
}
OBIS = {
    "dokument": {"datei": "OBIS.pdf", "titel": "Codeliste der OBIS-Kennzahlen und Medien"},
    "kapitel": [{"nummer": "3", "titel": "OBIS", "text": []}], "fussnoten": [],
    "tabellen": [tabelle("3", ["Werteart", "OBIS-Kennzahl / Bezug (+)", "OBIS-Kennzahl / Lieferung (-)",
                               "Nutzungseinschränkung in der MSCONS Prüfidentifikator"],
                         (("Maximum", "1-b:1.6.0", "--", "13017 13016"), {}),
                         (("Vorschub", "1-b:1.6.0 1-b:3.9.0", "", "13016 und wenn BGM … vorhanden ist."), {}))],
}


def loese(text, pruefis, liste):
    ahb = {"dokument": {"datei": "X_AHB.pdf"}, "bedingungen": [{"nr": 1, "text": text}], "anwendungsfaelle": [
        {"pruefi": p, "zeilen": [{"status": {"teile": [{"ausdruck": {"bedingung": 1}}]}}]} for p in pruefis]}
    r = verknuepfe_ahb_codelisten([ahb], [liste])
    return r, r["ahb"][0]["bedingungen"][0]["bezuege"][0]


class TestZellen(unittest.TestCase):
    def test_liste_und_zusatz(self):
        self.assertEqual(zerlege_zelle("55001, 55077,55600"), [("55001", ""), ("55077", ""), ("55600", "")])
        self.assertEqual(zerlege_zelle("13018 13027 In 13025 nur für Zeiträume bis einschließlich 01.01.2024"),
                         [("13018", ""), ("13027", ""), ("13025", "nur für Zeiträume bis einschließlich 01.01.2024")])
        self.assertEqual(zerlege_zelle("13009 und wenn BGM, DE1001 mit dem Code 7 vorhanden ist"),
                         [("13009", "und wenn BGM, DE1001 mit dem Code 7 vorhanden ist")])
        self.assertEqual(zerlege_zelle("--"), [])

    def test_legende(self):
        self.assertEqual(legende([LEGENDE]), {"B": ["31002"], "H": ["15002", "31009"], "J": ["15001", "17001"]})

    def test_obis_codes(self):
        z = {"werte": {"OBIS-Kennzahl / Bezug (+)": "1-b:1.8.e, 1-b:1.8.63", "OBIS-Kennzahl / Lieferung (-)": "--"}}
        self.assertEqual(codes_der_zeile(z, None), ["1-b:1.8.e", "1-b:1.8.63"])


class TestJePruefi(unittest.TestCase):
    def test_buchstabenspalten(self):
        r, b = loese("Es sind nur die Artikelnummern erlaubt, die in der Codeliste der Artikelnummern des BDEW mit dem "
                     "entsprechenden Prüfidentifikator versehen sind.", ["15001", "15002", "31002"], ARTIKEL)
        self.assertEqual(b["codes_je_pruefi"], {
            "15001": ["9990001000657"], "15002": ["9990001000813"],
            "31002": ["9990001000053", "9990001000079", "9990001000657"]})
        self.assertNotIn("9990001000631", b["codes"])            # MaBiS: Spalte ohne Buchstaben
        self.assertEqual(b["offen"], [])
        e = [(x["pruefidentifikator"], x["art"], x["codes"][0], x["text"]) for x in b["einschraenkungen"]]
        self.assertIn(("31002", "spalte", "9990001000079", "nur konform zu GPKE"), e)
        self.assertIn(("15002", "fussnote", "9990001000813", "Nur WiM: bis 31.12.2023"), e)
        self.assertIn(("31002", "auslaufend", "9990001000657", "auslaufend – Nur GPKE: bis 31.12.2022"), e)
        self.assertFalse([x for x in e if x[0] == "15001"])      # „Nur GPKE“ betrifft die Geräteübernahme nicht
        self.assertTrue(r["in_ordnung"])

    def test_oder_artikel_id(self):
        _, b = loese("Es sind nur die Artikelnummern erlaubt, die in der Codeliste der Artikelnummern und Artikel-ID mit dem "
                     "entsprechenden Prüfidentifikator versehen sind oder Artikel-ID aus der Codeliste der Artikelnummern "
                     "und Artikel-ID.", ["31009"], ARTIKEL)
        self.assertEqual(b["codes_ohne_pruefi"], ["1-01-1-001"])
        self.assertEqual(b["codes"], ["9990001000813", "1-01-1-001"])

    def test_obis_mit_zusatz(self):
        _, b = loese("Hinweis: Es sind nur die Werte erlaubt, die in der EDI@Energy Codeliste der OBIS-Kennzahlen und Medien "
                     "mit dem entsprechenden Prüfidentifikator versehen sind.", ["13016", "13017"], OBIS)
        self.assertEqual(b["codes_je_pruefi"], {"13016": ["1-b:1.6.0", "1-b:3.9.0"], "13017": ["1-b:1.6.0"]})
        self.assertEqual(b["offen"], ["obis_platzhalter"])
        # 1-b:1.6.0 ist für 13016 in einer anderen Zeile ohne Zusatz erlaubt
        self.assertEqual([x["codes"] for x in b["einschraenkungen"]], [["1-b:3.9.0"]])

    def test_pruefi_ohne_code(self):
        r, b = loese("Es sind nur Werte erlaubt, die in der Codeliste der OBIS-Kennzahlen und Medien mit dem "
                     "entsprechenden Prüfidentifikator versehen sind.", ["13099"], OBIS)
        self.assertEqual(b["codes_je_pruefi"], {"13099": []})
        self.assertEqual([h["art"] for h in r["hinweise"]], ["pruefi_ohne_code"])


if __name__ == "__main__":
    unittest.main()
