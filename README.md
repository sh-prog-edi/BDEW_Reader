# BDEW_Reader

Leser für die Formatdokumente des BDEW (edi@energy) im PDF-Format. Die Toolbox erzeugt aus manuell ausgewählten, gültigen PDF-Dokumenten maschinenlesbare JSON-Dateien, z. B. für den [EdifactGenerator](https://github.com/sh-prog-edi/EdifactGenerator).

Grundsatz: **Die PDF-Datei ist das allein gültige Dokument** (so steht es in jedem BDEW-Dokument). Darum lesen die Leser die PDF, nicht die informatorische Word-Lesefassung. Jeder ausgegebene Wert führt seine Fundstelle (Dokument, Fassung, Seite) mit.

> **Stand 0.14.1:** Kern und **MIG-Leser** fertig (inkl. Service-Segmente UNA/UNB/UNZ aus den Allgemeinen Festlegungen), geprüft an allen 18 gültigen MIG. **AHB-Leser:** Bedingungs- und Paketkatalog, Anwendungsfälle je Prüfi mit Statusausdrücken als Baum, Verweise auf EBD und Codelisten; geprüft an allen 18 gültigen AHB. **PID-Leser:** Anwendungsübersicht der Prüfidentifikatoren (Prozessschritte, Tupel, Objekteigenschaften, Erweiterte Zuordnungslogik). **Cockpit:** Verknüpfung AHB ↔ MIG, übergreifende Bedingungen [UB1]–[UB3], Abgleich der Prüfis PID ↔ AHB. **Codelisten-Leser:** Konfigurationen, Verwendungszwecke, Artikelnummern, OBIS-Kennzahlen, Ländercodes u. a. – Tabellen, Fußnoten, Codes. **EBD-Leser:** Prüfschritte mit Ergebnissen, Antwortcodes und Folgeschritten, Codelisten der Antwortcodes; Abgleich mit den Verweisen der AHB. **Cockpit:** Verweise der AHB-Bedingungen auf Codelisten in die betroffenen Codes aufgelöst.

## Aufbau

Ein Repository, mehrere Pakete mit klaren Grenzen:

| Paket | Aufgabe | darf importieren |
|---|---|---|
| `bdew_reader.kern` | Seitenmodell, Text-Bereinigung, Fußzeile, Fundstelle, JSON-Schemas | nur Standardbibliothek und pdfplumber |
| `bdew_reader.mig` | BDEW_MIG_PDF_READER: Message Implementation Guide → JSON | `kern` |
| `bdew_reader.ahb` | BDEW_AHB_PDF_READER: Anwendungshandbuch → JSON | `kern` |
| `bdew_reader.ebd` | Entscheidungsbaum-Diagramme → JSON | `kern` |
| `bdew_reader.codelisten` | Codelisten → JSON | `kern` |
| `bdew_reader.pid` | Anwendungsübersicht der Prüfidentifikatoren → JSON | `kern` |
| `bdew_reader.cockpit` | Manifest, ruft die Leser auf, verknüpft (AHB ↔ MIG über die Nr, STS ↔ EBD, Codes ↔ Codelisten), prüft dokumentübergreifend, schreibt Berichte | alle |

**Die Leser kennen sich gegenseitig nicht.** Verknüpfung und Querprüfung geschehen nur im Cockpit. Ein Test (`tests/test_grenzen.py`) prüft diese Regel.

Einzelheiten: [docs/ARCHITEKTUR.md](docs/ARCHITEKTUR.md), Aufbau der PDF-Dokumente: [docs/PDF_AUFBAU.md](docs/PDF_AUFBAU.md).

## Voraussetzungen

- Python 3.12 oder neuer
- `pdfplumber`

```powershell
python -m pip install -e .
```

## Benutzung

Seiten und Fußzeilen eines PDF prüfen:

```powershell
python -m bdew_reader.cockpit seiten "UTILMD_MIG_Strom_S2_2_Fehlerkorrektur_20261119.pdf"
```

MIG lesen und als JSON schreiben (Ordner `ausgabe`, Schema: `src/bdew_reader/kern/schemas/mig.schema.json`):

```powershell
python -m bdew_reader.cockpit mig "UTILMD_MIG_Strom_S2_2_Fehlerkorrektur_20261119.pdf" --ausgabe ausgabe
```

Service-Segmente UNA, UNB, UNZ aus den Allgemeinen Festlegungen lesen:

```powershell
python -m bdew_reader.cockpit service "Allgemeine_Festlegungen_6_1d_20260401.pdf" --ausgabe ausgabe
```

MIG lesen und jeder Nachricht den Umschlag (UNA, UNB, UNZ) aus den Allgemeinen Festlegungen zuordnen:

```powershell
python -m bdew_reader.cockpit mig "APERAK_MIG_2_2_20260401.pdf" --af "Allgemeine_Festlegungen_6_1d_20260401.pdf" --ausgabe ausgabe
```

Führt ein MIG ein Service-Segment selbst (MSCONS: UNB, UNZ), hat das MIG Vorrang; Abweichungen zu den Allgemeinen Festlegungen werden gemeldet – mit Begründung, wenn die Bemerkung der Allgemeinen Festlegungen die Nachricht nennt.

Die MIG-JSON-Datei enthält:

- `dokument`: Datei, Format, Version, Stand, Seitenzahl
- `struktur`: Nachrichtenstruktur als Baum (Gruppen mit ihren Segmenten und Untergruppen)
- `segmente`: Segmentlayout je Nr – Kopf, Kennung (z. B. `NAD+MS`), Gruppenpfad, Datenelementgruppen und Datenelemente mit Stelle, Status und Format (Standard und BDEW), Hinweis, Bezügen aus der Bemerkung, Codes mit Name und Beschreibung, Bemerkung, Beispiel, Seiten
- `pruefung`: Selbstprüfung (Struktur = Layout, Anzahl Datenelemente und Codes, Warnungen)
- `umschlag` (nur mit `--af`): UNA, UNB (vor) und UNZ (nach) mit Herkunft (MIG oder Allgemeine Festlegungen), Quelle und Abweichungen

AHB lesen (Kataloge, Anwendungsfälle, Verweise):

```powershell
python -m bdew_reader.cockpit ahb "UTILMD_AHB_Strom_2_2_Fehlerkorrektur_20261119.pdf" --ausgabe ausgabe
```

Die AHB-JSON-Datei enthält:

- `dokument`: Datei, Format, Version, Stand, „Stand MIG“ laut Titelblatt, Seitenzahl
- `pruefidentifikatoren`: alle Prüfis des AHB
- `bedingungen`: Katalog je Nummer – Art (Voraussetzung, Hinweis, Format, Wiederholbarkeit), Text, Fundseiten, abweichende Fassungen
- `pakete`: Paketkatalog – Voraussetzung, Bedingungen, Hinweis, `text` (Spalte „Bedingungen“ im Wortlaut der Übersicht)
- `anwendungsfaelle`: je Prüfi Name, Kommunikation, Seiten und Zeilen (Abschnitt, Segmentgruppe, Segment, Datenelement, Code mit Nr, DE, Code, Beschreibung) mit Status als Text und Baum, z. B.
  `"Muss [2061] ∧ ([479] ⊻ [480])"` → `{"und": [{"bedingung": 2061}, {"xoder": [{"bedingung": 479}, {"bedingung": 480}]}]}`
- `verweise`: EBD (`E_nnnn`), Codelisten mit Nummer (`G_nnnn`, `S_nnnn`) und benannte Codelisten, jeweils mit Fundstellen
- `verweise_allgemeine_festlegungen`: verwendete übergreifende Bedingungen `[UBn]`
- `pruefung`: Selbstprüfung (jede verwendete Nummer hat einen Text, jeder Prüfi einen Anwendungsfall, Befunde im Dokument)

**Fassungen:** Die BDEW-Pakete enthalten zu einem Dokument oft mehrere Fassungen (zum Umstellungstermin gültig, danach Fehlerkorrektur bzw. außerordentliche Fassung). `mig`, `ahb` und `verknuepfe` verwenden je Dokument nur die aktuellste – erkannt am Dateinamen `<FORMAT>_<MIG|AHB>[_<Sparte>]_<Version>[_…]_<JJJJMMTT>.pdf`, maßgeblich ist das jüngste Datum. Übergangene Dateien werden gemeldet; `--alle-fassungen` liest alle.

Übergreifende Bedingungen [UB1]–[UB3] aus den Allgemeinen Festlegungen lesen:

```powershell
python -m bdew_reader.cockpit ub "Allgemeine_Festlegungen_6_1d_20260401.pdf" --ausgabe ausgabe\ub
```

AHB mit MIG verknüpfen (vorher `mig` und `ahb` in eigene Ordner schreiben):

```powershell
python -m bdew_reader.cockpit verknuepfe ausgabe\ahb ausgabe\mig --ub ausgabe\ub\Allgemeine_Festlegungen_6_1d_20260401_UB.json --ausgabe ausgabe\verknuepfung
```

Der Bericht je AHB enthält das zugeordnete MIG, die Zahl der geprüften Zeilen, Befunde (fehlende Nr, Datenelemente oder Codes im MIG; Status, der der Vererbung nach den Allgemeinen Festlegungen 6.2 widerspricht), MIG-Segmente ohne Anwendungsfall und die Prüfung der [UBn].

Codelisten lesen (je Dokument die aktuellste Fassung):

```powershell
python -m bdew_reader.cockpit codeliste quellen\codelisten\*.pdf --ausgabe ausgabe\codelisten
```

Die JSON enthält `dokument` (Titel, Version, Stand), `kapitel` mit Fließtext, `tabellen` (Spaltennamen, Zeilen mit Werten je Spalte und Fußnotenverweisen), `fussnoten`, `codes` (erste Spalte, Leerzeichen entfernt) und `pruefung`.

Verweise der AHB-Bedingungen auf die Codelisten auflösen (vorher `ahb` und `codeliste` in eigene Ordner schreiben):

```powershell
python -m bdew_reader.cockpit verweise ausgabe\ahb ausgabe\codelisten --ausgabe ausgabe\verweise
```

`AHB_Codelisten.json` enthält je AHB und Bedingung die Codeliste, Kapitel, Spalten, Filter und die betroffenen `codes`. `bedeutung` unterscheidet Einschränkungen (`erlaubte_codes`) von Voraussetzungen (`bezug`). Verlangt die Bedingung den „entsprechenden Prüfidentifikator“, stehen die Codes je Anwendungsfall unter `codes_je_pruefi`, Bedingungen dazu (Zeitraum, Sparte …) unter `einschraenkungen`. Steht etwas unter `offen`, wurde ein Teil der Bedingung nicht ausgewertet (z. B. anderes Segment, Erläuterungstext) – die Codes sind dann nur die Obermenge. `bezeichnungen` nennt den Klartext der Codes.

Alles je Prüfidentifikator für den EdifactGenerator zusammenführen:

```powershell
python -m bdew_reader.cockpit edigen ausgabe\ahb ausgabe\mig --ub ausgabe\ub\<AF>_UB.json --verweise ausgabe\verweise\AHB_Codelisten.json --ebd ausgabe\ebd\<EBD>.json --pid ausgabe\pid\<PID>.json --service ausgabe\<AF>_Servicesegmente.json --codelisten (Get-ChildItem ausgabe\codelisten\*.json).FullName --formatstand FV2610 --ausgabe ausgabe\edigen
```

Ergebnis unter `ausgabe\edigen`, gegliedert nach Formatstand, Gruppierung und Nachricht wie die Zwischendaten (`ahbdaten`) des EdifactGenerators. `mig` ist für die Formulare aufbereitet, `mig_dokument` gibt das Dokument vollständig wieder (Versionsvergleich). Bei `--codelisten` je Codeliste nur die im Formatstand gültige Fassung angeben. Die Optionen sind einzeln weglassbar; dann fehlen nur die zugehörigen Angaben. APERAK und CONTRL haben keine Prüfidentifikatoren; ihre Anwendungsfälle stehen zusammen in `ahb_dokument.json`.

```
FV2610\Stammdaten\UTILMD\Strom\ahb\55001.json
FV2610\Stammdaten\UTILMD\Strom\mig.json
FV2610\Stammdaten\UTILMD\Strom\mig_dokument.json
FV2610\Servicenachrichten\APERAK\ahb_dokument.json
FV2610\Codelisten\codelisten.json
FV2610\Codelisten\EBD\ebd.json
FV2610\anwendungsuebersicht.json        (nur formatstand)
FV2610\aenderungen.json                 (nur formatstand)
```

Die Anwendungsübersicht 3.3 (Formatstand 202604) nennt kein EBD je Prozessschritt. Mit `--pid-vorlage ausgabe\pid\<PID 4.0>.json` und `--ebd-vorlage ausgabe\ebd\<EBD 4.3>.json` wird es aus der Fassung mit dieser Spalte übernommen, sofern Schritt und EBD in beiden Fassungen dieselben sind; `ebd_aus` nennt dann die Herkunft.

Alles in einem Aufruf: `formatstand` liest sämtliche Dokumente laut Manifest und erledigt die Schritte oben selbst, auch für mehrere Formatstände.

```powershell
python -m bdew_reader.cockpit formatstand manifest.json --ausgabe ausgabe\edigen --bericht ausgabe\bericht.json
```

```json
{"schema": "bdew-reader/manifest/1",
 "formatstaende": {
   "FV2610": {"dokumente": [
     {"art": "ahb", "datei": "pdf/UTILMD_AHB_Strom_2_2_Fehlerkorrektur_20261119.pdf", "sha256": "…"},
     {"art": "mig", "datei": "pdf/12366.pdf", "name": "UTILMD_MIG_Strom_2_2_Fehlerkorrektur_20261119.pdf"},
     {"art": "af", "datei": "pdf/Allgemeine_Festlegungen_6_1d_20260401.pdf"}]},
   "FV2604": {"dokumente": [], "ebd_je_schritt_aus": "FV2610"}}}
```

`art`: `ahb`, `mig`, `codeliste` (beliebig viele), `af` (genau eines), `ebd` und `pid` (höchstens eines). Pfade gelten ab dem Ordner des Manifests. `name` (optional) ist der Dokumentname, unter dem gelesen wird – nötig, wenn der Dateiname Format, Sparte und Fassung nicht nennt. `sha256` (optional) wird vor dem Lesen geprüft. `ebd_je_schritt_aus` ersetzt `--pid-vorlage` und `--ebd-vorlage`. Exit 0: in Ordnung, 1: geschrieben, aber mit Befunden, 2: Fehler, Zielordner unverändert.

Jedes Dokument liest ein eigener Prozess mit Grenzen: `--zeitlimit` (Minuten, Standard 20) und `--speicher` (MB, Standard 3072, nur unter Linux). Überschreitet ein Dokument eine Grenze oder findet der Leser darin nichts (z. B. leere Seiten, unbekannter Aufbau), gilt es als nicht lesbar: Exit 2. Prüfidentifikatoren, die die Anwendungsübersicht für ein übergebenes AHB nennt, dort aber fehlen, sind ein Befund.

Änderungshistorie (Änd-IDs) lesen, für Dokumente jeder Art:

```powershell
python -m bdew_reader.cockpit historie "UTILMD_AHB_Strom_2_2_Fehlerkorrektur_20261119.pdf" --ausgabe ausgabe\historie
```

Die JSON enthält `eintraege` (Änd-ID, Ort, Bisher, Neu, Grund, Status, Seite) und `pruefung`. Welche Einträge zu einer Fehlerkorrektur gehören, sagt allein der Status (`Fehler (19.11.2026)`): Manche Dokumente führen auch ältere Korrekturen weiter. `formatstand` fasst alle Dokumente in `aenderungen.json` zusammen.

EBD lesen und gegen die Verweise der AHB prüfen (vorher `ahb` in einen eigenen Ordner schreiben):

```powershell
python -m bdew_reader.cockpit ebd "EBD_und_Codelisten_4_3_Fehlerkorrektur_20261119.pdf" --ahb ausgabe\ahb --ausgabe ausgabe\ebd
```

Die JSON enthält `ebd` (je EBD Kopfangaben, Text, `schritte` mit `ergebnisse`), `codelisten` (mit `eintraege` und dem übergeordneten EBD) und `pruefung`. Der Abgleich meldet EBD und Codelisten, auf die ein AHB verweist, die aber im Dokument fehlen.

PID-Übersicht lesen und mit den AHB abgleichen (vorher `ahb` in einen eigenen Ordner schreiben):

```powershell
python -m bdew_reader.cockpit pid "PID_4_0_Fehlerkorrektur_20261119.pdf" --ahb ausgabe\ahb --ausgabe ausgabe\pid
```

Die JSON enthält `prozessschritte` (Tabelle 1, eine Zeile je Lfd. Nr.), `tupel`, `objekteigenschaften`, `erweiterte_zuordnungslogik` mit Legende, `pruefidentifikatoren` (Verdichtung je Prüfi) und `pruefung`. Der Abgleich meldet Prüfis nur in der PID-Übersicht, nur im AHB und mit abweichendem Format; Prüfis eines Formats ohne übergebenes AHB (z. B. SSQNOT des DVGW) stehen getrennt als Hinweis.

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Quellen

Die BDEW-Dokumente sind **nicht** Teil dieses Repositorys. Sie werden von bdew-mako.de bzw. edi-energy.de bezogen und lokal abgelegt. `.gitignore` schließt PDF-Dateien und den Ordner `quellen/` aus.

## Lizenz

MIT, siehe [LICENSE](LICENSE).
