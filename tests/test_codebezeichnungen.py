import unittest

from bdew_reader.cockpit.ahb_codelisten import _codespalten, verknuepfe_ahb_codelisten
from bdew_reader.cockpit.codebezeichnungen import bezeichnungen


def liste(kapitel, *tabellen):
    return {"dokument": {"datei": "L.pdf", "titel": "Codeliste der Konfigurationen"},
            "kapitel": [{"nummer": n, "titel": t, "seite": 1, "text": []} for n, t in kapitel],
            "tabellen": [{"kapitel": k, "titel": dict(kapitel)[k], "spalten": spalten,
                          "zeilen": [{"werte": dict(zip(spalten, z)), "seite": 1} for z in zeilen]}
                         for k, spalten, *zeilen in tabellen]}


def texte(l):
    return {c: b["text"] for c, b in bezeichnungen(l, _codespalten).items()}


class TestBezeichnungen(unittest.TestCase):
    def test_bezeichnung_und_uebergeordnetes_kapitel(self):
        l = liste([("2.1", "Messprodukte der Marktlokation"), ("2.1.1", "mit Zählzeit"), ("5", "Mindestumfang")],
                  ("5", ["Marktlokation / Messprodukt-Code"], ("9991 00000 004 4",)),
                  ("2.1.1", ["Messprodukt-Code", "Bezeichnung"], ("9991 00000 004 4", "Wirkarbeit  jährlich"), ("", "Rest")))
        self.assertEqual(bezeichnungen(l, _codespalten), {"9991000000044": {
            "text": "Wirkarbeit jährlich", "kapitel": "2.1.1", "titel": "Messprodukte der Marktlokation mit Zählzeit"}})

    def test_artikelnummer_und_artikel_id(self):
        l = liste([("2", "Artikelnummern"), ("3", "Sonstige Leistungen14 für Strom")],
                  ("2", ["Artikel", "Artikelnummer", "BDEW-Artikelnummer"], ("Leistung", "5", "9990001 00005 3")),
                  ("3", ["ID", "Bezeichnung", "Einheit"], ("1-01-1", "Höchstspannung", "--"), ("1-01-1-001", "Preis", "€/kWh")))
        self.assertEqual(texte(l), {"9990001000053": "Leistung", "1-01-1": "Höchstspannung", "1-01-1-001": "Preis [€/kWh]"})
        self.assertEqual(bezeichnungen(l, _codespalten)["1-01-1"]["titel"], "Sonstige Leistungen für Strom")

    def test_obis(self):
        l = liste([("3.1", "a"), ("3.2", "b")],
                  ("3.1", ["Messgröße", "Werteart", "OBIS-Kennzahl / Bezug (+)", "OBIS-Kennzahl / Blind..."],
                   ("Wirkleistung", "Maximum", "1-b:1.6.0", "--"), ("Blindleistung", "Maximum", "--", "1-b:3.6.0")),
                  ("3.2", ["Anwendung", "Hinweise", "OBIS-Kennzahl"],
                   ("Vorjahr", "Bezug total", "1-1:1.6.0"), ("Bilanzierung", "--", "1-1:1.29.0"),
                   ("Allokationsliste", "OBIS-ähnliche Kennzahl", "7-b:9.98.0"), ("zweite Fundstelle", "", "1-b:1.6.0")))
        self.assertEqual(texte(l), {
            "1-b:1.6.0": "Wirkleistung, Maximum, Bezug (+)", "1-b:3.6.0": "Blindleistung, Maximum",
            "1-1:1.6.0": "Bezug total", "1-1:1.29.0": "Bilanzierung", "7-b:9.98.0": "Allokationsliste"})

    def test_nur_verwendete_codes(self):
        l = liste([("3", "Messprodukte Gas"), ("7", "Produkte")],
                  ("3", ["Messprodukt-Code", "Bezeichnung"], ("9991 00000 035 9", "Gas")),
                  ("7", ["Produkt-Code", "Bezeichnung"], ("9991 00000 230 5", "Einbau iMS")))
        ahb = {"dokument": {"datei": "A.pdf"}, "bedingungen": [
            {"nr": 1, "text": "Es sind nur die Produkt-Codes erlaubt, die in der Codeliste der Konfigurationen im Kapitel 7 \"Produkte\" vorhanden sind."}],
            "pakete": [], "anwendungsfaelle": [], "verweise": {}}
        d = verknuepfe_ahb_codelisten([ahb], [l])
        self.assertEqual({k: list(v) for k, v in d["bezeichnungen"].items()}, {"L.pdf": ["9991000002305"]})


if __name__ == "__main__":
    unittest.main()
