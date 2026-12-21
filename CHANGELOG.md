# Änderungen

## 0.2.0 – 21.12.2026

- **MIG-Leser** (`bdew_reader.mig`, BDEW_MIG_PDF_READER):
  - Nachrichtenstruktur als Baum (Gruppen, Segmente, Status und MaxWdh Standard/BDEW, Ebene, Inhalt).
  - Segmentlayout: Segmentkopf, Datenelementgruppen und Datenelemente mit Stelle [Element, Komponente], Status und Format (Standard/BDEW), Hinweise, Codes (fett, rechtsbündig) mit Name und Beschreibung, Bemerkung (mit Absätzen), Beispielsegmente (auch mehrzeilig) und Erläuterung, Seitenangaben.
  - Sonderfälle: mehrzeilige Namen, über zwei Zeilen umbrochene Codes („GABi-“ / „RLMNEV“), Silbentrennung ohne Bindestrich in der Namensspalte, doppeltes „Bemerkung:“.
  - Selbstprüfung: Struktur und Layout müssen übereinstimmen (Nr, Zähler, Bez, Status, MaxWdh, Ebene, Gruppe).
  - Geprüft an allen 18 gültigen MIG: Struktur = Layout ohne Abweichung und ohne Warnung.
- JSON-Schema `kern/schemas/mig.schema.json`.
- Cockpit: Kommando `mig <pdf> --ausgabe <ordner>`.
- Kern: `verbinde()` für Zeilenumbrüche (Bindestrich, Schrägstrich, Zahlen), aneinanderstoßende Wörter werden zusammengeführt.
- Seitenprüfung: Titelblatt ohne Fußzeile gilt nicht als Fehler.

## 0.1.0 – 21.12.2026

- Grundgerüst: ein Repository mit den Paketen `kern`, `mig`, `ahb`, `ebd`, `codelisten`, `cockpit`.
- Kern: Text-Bereinigung (NFKC, Leerraum, Trennstriche), Seitenmodell mit Koordinaten, Schrift und Farbe je Wort; weißer Text wird verworfen; Fußzeile (Version, Stand, Seite x von n) wird erkannt; Fundstelle.
- Cockpit: Kommando `bdew-reader seiten <pdf>` zeigt Seitenzahl, Fußzeilen und Lücken.
- Tests: Grenzprüfung (Leser importieren nur den Kern), Text-Bereinigung, Fußzeile, Zeilenbildung.
- Dokumentation: Architektur, Aufbau der MIG- und AHB-PDFs.
- Lizenz MIT.
