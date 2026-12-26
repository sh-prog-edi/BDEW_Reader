# Architektur

Stand: 21.12.2026

## Ziel

Aus manuell ausgewählten, gültigen BDEW-Formatdokumenten (PDF) maschinenlesbare JSON-Dateien erzeugen. Abnehmer ist zuerst der EdifactGenerator; die Leser sollen aber auch einzeln nutzbar sein.

## Grundentscheidungen

| Thema | Entscheidung |
|---|---|
| Quelle | Die PDF-Datei (allein gültiges Dokument), nur gültige Fassungen. Bei mehreren Fassungen gilt die jüngste Fehlerkorrektur bzw. außerordentliche Veröffentlichung. |
| Aufbau | Ein Repository mit getrennten Paketen (`kern`, `mig`, `ahb`, `ebd`, `codelisten`, `pid`, `historie`, `cockpit`). |
| Grenzen | Leser importieren nur `kern`, nie einander. Verknüpfung und Querprüfung nur im `cockpit`. Automatisch geprüft durch `tests/test_grenzen.py`. |
| Ausgabe | JSON mit versioniertem JSON-Schema. Schemas liegen im `kern`. |
| Rückverfolgbarkeit | Jeder Wert trägt eine Fundstelle: Dokument, Fassung, Stand, Seite. |
| Lizenz | MIT |

## Datenfluss

```
PDF ──► kern.seite (Wörter mit Koordinaten, Schrift, Farbe; bereinigt)
          │
          ├─► mig        ──► mig/<Format>.json
          ├─► ahb        ──► ahb/<Format>.json
          ├─► ebd        ──► ebd.json
          ├─► codelisten ──► codelisten/<Liste>.json
          ├─► pid        ──► pid.json
          └─► historie   ──► je Dokument die Änderungshistorie
                               │
                               ▼
                          cockpit (Manifest, Verknüpfung, Prüfbericht)
```

## Umschlag (UNA, UNB, UNZ)

Die Service-Segmente stehen in den Allgemeinen Festlegungen; MSCONS führt UNB und UNZ zusätzlich im eigenen MIG. Das Cockpit ordnet sie jeder Nachricht zu (`umschlag`):

- Führt das MIG ein Service-Segment selbst, gilt das MIG (spezielleres Dokument).
- Sonst wird das Segment aus den Allgemeinen Festlegungen übernommen.
- Abweichungen werden gemeldet, nicht stillschweigend aufgelöst. Nennt die Bemerkung der Allgemeinen Festlegungen zum Datenelement die Nachricht, gilt die Abweichung als begründet (Beispiel: UNB DE0026 – „In der Nachricht MSCONS ist eine Angabe erforderlich.“; MSCONS-MIG R, AF D).
- Die Nr wird nicht erfunden; Segmente aus den Allgemeinen Festlegungen behalten deren Nr.

## Manifest

Das Kommando `formatstand` liest ein Manifest, das festlegt, welche Dokumente und Fassungen zu einem Formatstand gehören, auf Wunsch mit Prüfsumme je Datei. Die Auswahl trifft der Anwender bzw. der EdifactGenerator (Formatwache). Aufbau: README und `cockpit/formatstand.py`.

## Reihenfolge

1. Kern + MIG-Leser, geprüft an allen gültigen MIG. **Erledigt (0.2.0).**
2. AHB-Leser: Bedingungs- und Paketkatalog (0.5.0), Anwendungsfälle mit Ausdrucksbäumen und Verweisinventar (0.6.0); Verknüpfung mit dem MIG über die Nr und mit `[UBn]` der Allgemeinen Festlegungen im Cockpit (0.7.0); mit EBD und Codelisten folgt.
3. PID-Übersicht mit Abgleich der Prüfis gegen die AHB (0.8.0).
4. Codelisten (0.9.0) mit Zellraster im Kern.
5. EBD und Codelisten der Antwortcodes (0.10.0) mit allgemeinem Tabellenleser im Kern; Abgleich mit den Verweisen der AHB. Verknüpfung der AHB-Verweise mit den Codelisten im Cockpit (0.11.0). Danach Allgemeine Festlegungen.
6. Ausgabe je Prüfidentifikator für den EdifactGenerator (0.13.0, Kommando `edigen`).
7. Dokumentübergreifende Prüfungen; Umstellung des EdifactGenerators auf das JSON-Format.

## Anregungen

- migmose (Hochfrequenz, MIT): Zeilenmodell der Nachrichtenstruktur, Verschachtelung über die Ebene, Fassungswahl.
- kohlrahbi (Hochfrequenz, GPL-3): nur Ideen (Änderungshistorie über das Inhaltsverzeichnis finden, Folgezeilen zusammenführen), kein Code.
