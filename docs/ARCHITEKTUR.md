# Architektur

Stand: 21.12.2026

## Ziel

Aus manuell ausgewählten, gültigen BDEW-Formatdokumenten (PDF) maschinenlesbare JSON-Dateien erzeugen. Abnehmer ist zuerst der EdifactGenerator; die Leser sollen aber auch einzeln nutzbar sein.

## Grundentscheidungen

| Thema | Entscheidung |
|---|---|
| Quelle | Die PDF-Datei (allein gültiges Dokument), nur gültige Fassungen. Bei mehreren Fassungen gilt die jüngste Fehlerkorrektur bzw. außerordentliche Veröffentlichung. |
| Aufbau | Ein Repository mit getrennten Paketen (`kern`, `mig`, `ahb`, `ebd`, `codelisten`, `cockpit`). |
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
          └─► codelisten ──► codelisten/<Liste>.json
                               │
                               ▼
                          cockpit (Manifest, Verknüpfung, Prüfbericht)
```

## Manifest (geplant)

Das Cockpit liest ein Manifest, das festlegt, welche Dokumente und Fassungen zusammengehören (z. B. AHB UTILMD Strom 2.2 mit „Stand MIG“ S2.2), mit Prüfsumme je Datei. Die Auswahl trifft der Anwender.

## Reihenfolge

1. Kern + MIG-Leser, geprüft an allen gültigen MIG. **Erledigt (0.2.0).**
2. AHB-Leser; Verknüpfung mit dem MIG über die Nr im Cockpit.
3. Codelisten und EBD, danach Allgemeine Festlegungen.
4. Dokumentübergreifende Prüfungen; Umstellung des EdifactGenerators auf das JSON-Format.

## Anregungen

- migmose (Hochfrequenz, MIT): Zeilenmodell der Nachrichtenstruktur, Verschachtelung über die Ebene, Fassungswahl.
- kohlrahbi (Hochfrequenz, GPL-3): nur Ideen (Änderungshistorie über das Inhaltsverzeichnis finden, Folgezeilen zusammenführen), kein Code.
