"""Tests für die Verknüpfung AHB ↔ Codelisten."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bdew_reader.cockpit.ahb_codelisten import verknuepfe_ahb_codelisten, zerlege_bedingung  # noqa: E402

NB, LF = "Produkt gegenüber MSB bestellbar / NB", "Produkt gegenüber MSB bestellbar / LF"


def tabelle(kapitel, spalten, *zeilen):
    return {"kapitel": kapitel, "titel": "", "spalten": spalten,
            "zeilen": [{"werte": dict(zip(spalten, z)), "seite": 1} for z in zeilen]}


def kap(nummer, titel, *text):
    return {"nummer": nummer, "titel": titel, "seite": 1, "text": list(text)}


KONF = {
    "dokument": {"datei": "Konfigurationen.pdf", "titel": "Codeliste der Konfigurationen"},
    "kapitel": [kap("3", "Codeliste der Standard-Messprodukte Gas"), kap("4.5", "Backend", "Derzeit keine."),
                kap("7", "Produkte zur Bestellung einer Änderung an einer Lokation"), kap("8", "Änderungshistorie")],
    "tabellen": [
        tabelle("3", ["Messprodukt-Code", "Bezeichnung"], ("9991 00000 035 9", "Gas")),
        tabelle("7", ["Produkt-Code", "Bezeichnung", "Ebene", NB, LF],
                ("9991 00000 230 5", "Einbau iMS", "Messlokation", "X", "X"),
                ("9991 00000 236 3", "Einbau einer Steuerbox", "Steuerbare Ressource", "X", "--")),
        tabelle("8", ["Änd-ID", "Code"], ("1", "alt"))],
}
ZWECK = {
    "dokument": {"datei": "Verwendungszwecke.pdf", "titel": "Codeliste der Verwendungszwecke"},
    "kapitel": [kap("2", "Codeliste der Verwendungszwecke")],
    "tabellen": [tabelle("2", ["Code", "Lokation / MALO", "Lokation / NELO", "Erläuterungen", "Verwendbar / NB"],
                         ("V01", "X", "--", "", "X"), ("V12", "--", "X", "", "X"), ("V13", "--", "X", "", "--"))],
}
ARTIKEL = {
    "dokument": {"datei": "Artikelnummern.pdf", "titel": "Codeliste der Artikelnummern und Artikel-ID"},
    "kapitel": [kap("2", "Codeliste der Artikelnummern"), kap("3", "Codeliste der Gruppenartikel-ID und Artikel-ID")],
    "tabellen": [tabelle("2", ["Artikel", "BDEW-Artikelnummer", "konform zu / MaBiS"], ("Leistung", "9990001 00005 3", "X")),
                 tabelle("3", ["ID", "INVOIC / Codeverwendung"], ("1-01-1-001", "X"), ("1-08-6-001", "SOR")),
                 tabelle("3", ["Kundengruppe", "Code"], ("Haushalt", "01"))],
}


def loese(text, *listen):
    ahb = {"dokument": {"datei": "X_AHB.pdf"}, "bedingungen": [{"nr": 1, "text": text}],
           "pakete": [{"nr": "2P", "bedingungen": [1]}],
           "anwendungsfaelle": [{"pruefi": "17132", "zeilen": [{"status": {"teile": [{"paket": 2}]}}]}]}
    r = verknuepfe_ahb_codelisten([ahb], list(listen or (KONF, ZWECK, ARTIKEL)))
    return r, r["ahb"][0]["bedingungen"][0]


class TestZerlegung(unittest.TestCase):
    def test_kapitel_vor_und_nach_der_liste(self):
        # UTILMD Strom [314]: zwei Codelisten, Kapitel einmal danach, einmal davor
        b = zerlege_bedingung("OBIS-Kennzahlen gem. Codeliste der OBIS-Kennzahlen und Medien Kapitel 3 anzugeben. Der "
                              "Mindestumfang ergibt sich aus dem Kap. 5.1 des Dokumentes \"Codeliste der Konfigurationen\"")
        self.assertEqual([(x["name"], [k["nummer"] for k in x["kapitel"]]) for x in b],
                         [("Codeliste der OBIS-Kennzahlen und Medien", ["3"]), ("Codeliste der Konfigurationen", ["5.1"])])

    def test_liste_im_kapiteltitel(self):
        b = zerlege_bedingung("im Kapitel 2 „Codeliste der Artikelnummer“ in der Codeliste der Artikelnummern und Artikel-ID")
        self.assertEqual([x["name"] for x in b], ["Codeliste der Artikelnummern und Artikel-ID"])

    def test_ohne_codeliste(self):
        self.assertEqual(zerlege_bedingung("Wenn SG4 STS+E01 vorhanden"), [])


class TestVerknuepfung(unittest.TestCase):
    def test_spalte_mit_wert(self):
        r, b = loese('Es sind nur die Produkt-Codes erlaubt, die in der Codeliste der Konfigurationen im Kapitel 7 '
                     '"Produkte zur Bestellung einer Änderung an einer Lokation" die in der Spalte "Ebene" mit dem '
                     'Wert "Messlokation" vorhanden sind.')
        self.assertEqual(b["bedeutung"], "erlaubte_codes")
        self.assertEqual(b["bezuege"][0]["codes"], ["9991000002305"])
        self.assertEqual(b["bezuege"][0]["offen"], [])
        self.assertEqual(b["pruefidentifikatoren"], ["17132"])          # über das Paket [2P]
        self.assertTrue(r["in_ordnung"])

    def test_spaltengruppe(self):
        _, b = loese('Es sind weiterhin nur die Produkt-Codes erlaubt, die in der Codeliste der Konfigurationen im '
                     'Kapitel 7 die in der Spalte "Produkt gegenüber MSB bestellbar" mit einem "X" in der Spalte "LF" '
                     'gekennzeichnet ist.')
        self.assertEqual(b["bezuege"][0]["codes"], ["9991000002305"])
        self.assertEqual(b["bezuege"][0]["offen"], ["weitere_bedingung"])

    def test_sowohl_als_auch(self):
        _, b = loese("Zulässig sind ausschließlich Codes aus der Spalte „Code“ der Codeliste der Verwendungszwecke "
                     "(Kapitel 2), sofern in derselben Zeile sowohl in der Spalte „Lokation/NeLo“ als auch in der "
                     "Spalte „Verwendbar/NB“ jeweils ein „X“ gesetzt ist und die Aussagen der Spalte „Erläuterung“ passen")
        self.assertEqual(b["bezuege"][0]["codes"], ["V12"])
        self.assertEqual(b["bezuege"][0]["offen"], ["erlaeuterung"])

    def test_liste_heisst_wie_ein_kapitel(self):
        _, b = loese("Erlaubte Codes aus der Codeliste der Gruppenartikel- und Artikel-ID sind in der Spalte "
                     "INVOIC/Codeverwendung mit X gekennzeichnet")
        self.assertEqual([k["nummer"] for k in b["bezuege"][0]["kapitel"]], ["3"])
        self.assertEqual(b["bezuege"][0]["codes"], ["1-01-1-001"])

    def test_name_mit_umbruch(self):
        # UTILMD Strom 01.04.2026 [381]: Leerzeichen im Wort
        r, _ = loese("Codes aus der Codeliste der Verwendungszweck e (Kapitel 2)")
        self.assertTrue(r["in_ordnung"])

    def test_spalte_ein_x_haben_ohne_kapitel(self):
        _, b = loese("Es sind nur Werte aus der EDI@Energy Codeliste der Artikelnummern und Artikel-ID erlaubt, die in "
                     "der Spalte MaBiS ein X haben")
        self.assertEqual(b["bezuege"][0]["codes"], ["9990001000053"])

    def test_bausteine_sind_keine_codes(self):
        _, b = loese("Es sind nur Werte aus der Codeliste der Artikelnummern und Artikel-ID erlaubt")
        self.assertEqual(b["bezuege"][0]["codes"], ["9990001000053", "1-01-1-001", "1-08-6-001"])

    def test_kapitel_ohne_tabelle(self):
        r, b = loese("Es sind nur die Messprodukte erlaubt, die in der Codeliste der Konfigurationen im Kapitel 4.5 enthalten sind")
        self.assertEqual(b["bezuege"][0]["codes"], [])
        self.assertEqual([h["art"] for h in r["hinweise"]], ["kapitel_ohne_tabelle"])
        self.assertTrue(r["in_ordnung"])

    def test_befunde(self):
        for text, art in (
                ("Code aus der Codeliste der Wetterstationen", "codeliste_unbekannt"),
                ("Code aus der Codeliste der Konfigurationen im Kapitel 9", "kapitel_fehlt"),
                ('Code aus der Codeliste der Konfigurationen im Kapitel 7 in der Spalte "Farbe" mit dem Wert "rot"', "spalte_fehlt"),
                ('Code aus der Codeliste der Konfigurationen im Kapitel 7 in der Spalte "Ebene" mit dem Wert "Tranche"', "wert_fehlt")):
            with self.subTest(art=art):
                r, _ = loese(text)
                self.assertEqual([x["art"] for x in r["befunde"]], [art])
                self.assertFalse(r["in_ordnung"])

    def test_kapitelname_als_spalte(self):
        # UTILMD Strom 2.1 [292]: im Kapitel 6.1 „Anmeldung …“ in der Spalte „Anmeldung …“
        r, b = loese('Es sind nur die Produkt-Codes erlaubt, die in der Codeliste der Konfigurationen im Kapitel 3 '
                     '"Standard-Messprodukte Gas" in der Spalte "Standard-Messprodukte Gas" gekennzeichnet sind')
        self.assertTrue(r["in_ordnung"])
        self.assertEqual([h["art"] for h in r["hinweise"] if h["art"].startswith("spalte")], ["spalte_ist_kapitel"])
        self.assertNotIn("spalte", b["bezuege"][0]["offen"])

    def test_nicht_ausgewertete_spalte_bleibt_offen(self):
        _, b = loese('Wenn ein Produkt aus der Codeliste der Konfigurationen im Kapitel 7 aus der Spalte "Bezeichnung" genannt ist')
        self.assertEqual(b["bezuege"][0]["offen"], ["spalte_nicht_ausgewertet"])


if __name__ == "__main__":
    unittest.main()
