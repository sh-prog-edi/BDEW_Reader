# BDEW_Reader

Leser für die Formatdokumente des BDEW (edi@energy) im PDF-Format. Die Toolbox erzeugt aus manuell ausgewählten, gültigen PDF-Dokumenten maschinenlesbare JSON-Dateien, z. B. für den [EdifactGenerator](https://github.com/sh-prog-edi/EdifactGenerator).

Grundsatz: **Die PDF-Datei ist das allein gültige Dokument** (so steht es in jedem BDEW-Dokument). Darum lesen die Leser die PDF, nicht die informatorische Word-Lesefassung. Jeder ausgegebene Wert führt seine Fundstelle (Dokument, Fassung, Seite) mit.

> **Stand: Grundgerüst.** Der Kern (Seitenmodell, Text-Bereinigung) ist angelegt, die Leser folgen.

## Aufbau

Ein Repository, mehrere Pakete mit klaren Grenzen:

| Paket | Aufgabe | darf importieren |
|---|---|---|
| `bdew_reader.kern` | Seitenmodell, Text-Bereinigung, Fußzeile, Fundstelle, JSON-Schemas | nur Standardbibliothek und pdfplumber |
| `bdew_reader.mig` | BDEW_MIG_PDF_READER: Message Implementation Guide → JSON | `kern` |
| `bdew_reader.ahb` | BDEW_AHB_PDF_READER: Anwendungshandbuch → JSON | `kern` |
| `bdew_reader.ebd` | Entscheidungsbaum-Diagramme → JSON | `kern` |
| `bdew_reader.codelisten` | Codelisten → JSON | `kern` |
| `bdew_reader.cockpit` | Manifest, ruft die Leser auf, verknüpft (AHB ↔ MIG über die Nr, STS ↔ EBD, Codes ↔ Codelisten), prüft dokumentübergreifend, schreibt Berichte | alle |

**Die Leser kennen sich gegenseitig nicht.** Verknüpfung und Querprüfung geschehen nur im Cockpit. Ein Test (`tests/test_grenzen.py`) prüft diese Regel.

Einzelheiten: [docs/ARCHITEKTUR.md](docs/ARCHITEKTUR.md), Aufbau der PDF-Dokumente: [docs/PDF_AUFBAU.md](docs/PDF_AUFBAU.md).

## Voraussetzungen

- Python 3.11 oder neuer
- `pdfplumber`

```powershell
python -m pip install -e .
```

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Quellen

Die BDEW-Dokumente sind **nicht** Teil dieses Repositorys. Sie werden von bdew-mako.de bzw. edi-energy.de bezogen und lokal abgelegt. `.gitignore` schließt PDF-Dateien und den Ordner `quellen/` aus.

## Lizenz

MIT, siehe [LICENSE](LICENSE).
