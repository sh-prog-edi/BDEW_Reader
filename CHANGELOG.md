# Änderungen

## 0.1.0 – 21.12.2026

- Grundgerüst: ein Repository mit den Paketen `kern`, `mig`, `ahb`, `ebd`, `codelisten`, `cockpit`.
- Kern: Text-Bereinigung (NFKC, Leerraum, Trennstriche), Seitenmodell mit Koordinaten, Schrift und Farbe je Wort; weißer Text wird verworfen; Fußzeile (Version, Stand, Seite x von n) wird erkannt; Fundstelle.
- Cockpit: Kommando `bdew-reader seiten <pdf>` zeigt Seitenzahl, Fußzeilen und Lücken.
- Tests: Grenzprüfung (Leser importieren nur den Kern), Text-Bereinigung, Fußzeile, Zeilenbildung.
- Dokumentation: Architektur, Aufbau der MIG- und AHB-PDFs.
- Lizenz MIT.
