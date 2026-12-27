# Änderungen

## 0.26.0 – 27.12.2026

- **Cockpit, `formatstand`:** Findet der Leser in einem Dokument nichts (leere Seiten, unbekannter Aufbau), gilt es als nicht lesbar: Exit 2, der Zielordner bleibt unverändert. Bisher war das nur ein Befund, und die Dateien der zugehörigen Prüfidentifikatoren wurden gelöscht.
- **Cockpit, `formatstand`:** Prüfidentifikatoren, die die Anwendungsübersicht für ein übergebenes AHB nennt, dort aber fehlen, sind ein Befund. Der Abgleich zählt dafür auch ein AHB, aus dem kein Anwendungsfall gelesen wurde.
- **Cockpit, `formatstand`:** Jedes Dokument liest ein eigener Prozess mit Zeit- und Speichergrenze (`--zeitlimit`, `--speicher`). Hängt der Leser oder stürzt er ab, ist nur dieses Dokument nicht lesbar, und der Bericht nennt den Grund.
- **GitHub:** Die Tests laufen bei jedem Pull Request und auf `main`.
- **Voraussetzung:** Python 3.12 statt 3.11; der Code nutzt die neuere Schreibweise schon seit Längerem.

## 0.25.0 – 26.12.2026

- **Cockpit, `formatstand`:** gibt die Anwendungsübersicht der Prüfidentifikatoren vollständig aus: `FV2610/anwendungsuebersicht.json` (Schema `bdew-reader/pid/1`) mit Prozessschritten, Tupeln, Objekteigenschaften und erweiterter Zuordnungslogik. Verglichen mit der XLSX der Versionen 3.3 und 4.0: alle 1.371 und 1.351 Zeilen in gleicher Reihenfolge.
- **Kern:** Der Bindestrich in „nicht-tranchiert“ bleibt am Zeilenende stehen (Anwendungsübersicht 4.0 S. 33, vorher „nichttranchiert“), ebenso in „nicht-unterbrechbare“ (UTILMD AHB Strom 2.1 S. 310). Steht das Wort im Dokument ohne Strich, gilt weiter die Silbentrennung.

## 0.24.0 – 26.12.2026

- **Änderungshistorie (neu, Paket `historie`):** liest die Tabelle am Ende jedes Dokuments – Änd-ID, Ort, Bisher, Neu, Grund, Status, Seite. Einträge über einen Seitenwechsel werden zusammengeführt. Geprüft an 78 Dokumenten der Formatstände 202604 und 202610 (AHB, MIG, EBD, Codelisten, Allgemeine Festlegungen, Anwendungsübersicht) mit 813 Einträgen.
- **Cockpit:** Kommando `historie` für einzelne Dokumente; `formatstand` schreibt die Einträge aller Dokumente nach `FV2610/aenderungen.json`. Eine nicht lesbare Änderungshistorie ist ein Befund und hält die übrige Ausgabe nicht auf. Der Bericht nennt bei einem nicht lesbaren Dokument jetzt den Grund.
- **Abhängigkeit:** `pypdfium2` steht jetzt ausdrücklich in `pyproject.toml`; `pdfplumber` bringt es ohnehin mit.

## 0.23.0 – 25.12.2026

- **Cockpit, `edigen` und `formatstand`:** APERAK und CONTRL werden ausgegeben: `FV2610/Servicenachrichten/APERAK/ahb_dokument.json` mit den Anwendungsfällen, ihren Zeilen, allen Bedingungen und den Hinweisen zu Fehlercodes. Beide AHB haben keine Prüfidentifikatoren und fehlten bisher.
- **AHB:** `fehlercode_hinweise` – Absätze des Fließtexts, die einen Fehlercode nennen (CONTRL AHB 1.0 S. 20: Code 26 beim erneuten Einspielen).
- **AHB:** Namen der Anwendungsfälle ohne Trennstrich vom Zeilenende, wenn das Dokument das Wort sonst zusammenschreibt: „Syntaxfehlermeldung in der Nachricht“ (CONTRL), „Antwort auf Stammdatenänderung“ (55076), „Bilanzierungsgebiets-clearingliste“ (55195, 55196).
- **MIG:** Leerzeichen hinter dem Bindestrich entfällt in Namen und Erläuterungen der Codes, wenn das Dokument das Wort sonst ohne schreibt („MP- ID“ → „MP-ID“, CONTRL MIG 2.0b S. 7; das Leerzeichen steht so im PDF).

## 0.22.0 – 25.12.2026

- **EBD:** Trennstriche vom Zeilenende in Wörtern mit eigenem Bindestrich werden herausgenommen, wenn das Dokument das Wort sonst ohne ihn schreibt („Ar-tikel-ID“ → „Artikel-ID“, „Ma-BiS-ZP“ → „MaBiS-ZP“; rund 90 Stellen je Fassung). „Ad-hoc-Steuerkanal“ und Ähnliches bleibt.
- **EBD, Codelisten:** Zahlen mit winziger Lücke im PDF werden zusammengefügt („01.0 6.2025“ → „01.06.2025“).
- **Kern:** „¼“, „½“ und „¾“ bleiben ein Zeichen statt „1⁄4“.
- **Cockpit, `edigen` und `formatstand`:** `text` je Codeliste des EBD-Dokuments, wenn das Kapitel einen hat („Hinweis: Die Prüfungen …“, „Es ist die Codeliste G_0079 zu nutzen.“).

## 0.21.0 – 25.12.2026

- **AHB, Paketkatalog:** `text` je Paket mit dem Wortlaut der „Übersicht der Pakete“. Der Bedingungskatalog führt je Nummer eine Fassung; Übersicht und Anwendungstabelle eines AHB schreiben dieselbe Bedingung nicht immer gleich (z. B. MSCONS AHB 3.1g, [492]).
- **Cockpit, `edigen` und `formatstand`:** `paket_texte` je Prüfidentifikator. Bestehende Felder sind unverändert.

## 0.20.0 – 25.12.2026

- **Cockpit, `edigen` und `formatstand`: neue Ablage** nach Formatstand, Gruppierung und Nachricht (`cockpit/ablage.py`), z. B. `FV2610/Stammdaten/UTILMD/Strom/ahb/55001.json`, daneben `mig.json` und `mig_dokument.json`; Codelisten und EBD unter `FV2610/Codelisten/`. Der Inhalt der Dateien ist unverändert. **Nicht abwärtskompatibel:** Der EdifactGenerator braucht den Stand vom 25.12.2026.

## 0.19.0 – 24.12.2026

- **Cockpit, neues Kommando `formatstand`:** liest alle Dokumente eines oder mehrerer Formatstände in einem Aufruf und schreibt die Dateien für den EdifactGenerator – dasselbe Ergebnis wie bisher acht einzelne Kommandos. Welche Fassungen zusammengehören, steht in einem Manifest (JSON), auf Wunsch mit Prüfsumme je Datei.
  - Ein Dokument, das in mehreren Formatständen gilt, wird nur einmal gelesen; mehrere Dokumente gleichzeitig (`--jobs`).
  - `--bericht` schreibt die Befunde je Dokument, dazu die Abgleiche AHB ↔ Anwendungsübersicht und AHB ↔ EBD-Dokument.
  - Ist ein PDF nicht lesbar, bleibt der Zielordner unverändert (Exit 2).

## 0.18.0 – 24.12.2026

- **Cockpit, `edigen`:** schreibt zusätzlich, Grundlage des Versionsvergleichs im EdifactGenerator:
  - `mig_dokument/<FV>/<FORMAT>.json`: das MIG, wie es im Dokument steht – Segmente mit Gruppe, Status, Wiederholbarkeit, Bemerkung und Beispiel, Datenelementgruppen, Datenelemente und Codes mit Erläuterung, dazu UNA, UNB und UNZ aus den Allgemeinen Festlegungen; auch für APERAK und CONTRL.
  - `codelisten/<FV>.json` mit der neuen Option `--codelisten`: Tabellen mit den Texten ihrer Fußnoten und Kapiteltexte. Zwei Fassungen derselben Codeliste werden abgewiesen.
- **Fehler behoben (Codelisten-Leser):** Zeile mit eigenen, gegen den Kopf verschobenen Spaltenrahmen; der Text war auf die falschen Spalten verteilt (Konfigurationen 1.3c S. 47, 9991 00000 240 4).
- **Fehler behoben (Codelisten-Leser):** Fußzeile mit der Verbandsadresse stand in den Kapiteltexten (Standardlastprofile TU München 1.1 von 2015).

## 0.17.0 – 24.12.2026

- **Cockpit, `edigen`:** schreibt mit `--ebd` zusätzlich `ebd/<FV>.json`: Prüfschritte mit Ergebnissen und Codelisten des EBD-Dokuments, Grundlage des Versionsvergleichs im EdifactGenerator.
- **Cockpit, `edigen`:** neue Prüfung `segmentzeile_fehlt` – Datenelemente ohne ihre Segmentzeile ergeben PRÜFEN.
- **Fehler behoben (AHB-Leser):**
  - Status am Seitenende unter einer Segmentgruppe ohne eigenen Status gehörte fälschlich zur Gruppe, die Segmentzeile fehlte (INVOIC 1.0a S. 23/24, 31002: SG52 MOA 00059 „Soll [13]“).
  - Eingerückte Bedingungsnummer wurde als Text der vorigen Bedingung gelesen (UTILMD Gas 1.1 S. 105: [651] enthielt den Text von [2061]).

## 0.16.0 – 24.12.2026

Gelesen sind jetzt auch die Dokumente des Formatstands 202604 (18 AHB, 18 MIG, 4 Codelisten, EBD 4.2, Anwendungsübersicht 3.3).

- **PID-Leser: Version 3.3.** Die Spalten der Tabelle „Prüfidentifikator zu Prozessschritt“ kommen aus den senkrechten Linien statt aus festen Abständen. Version 3.3 (Formatstand 202604) ist schmaler geteilt und führt „Stelle der Zuordnungsprüfung“ und „EBD-Code / Codeliste“ noch nicht; solche Felder nennt `spalten_fehlend`. Ausgabe zu Version 4.0 sonst unverändert.
- **Cockpit, `edigen`:** Optionen `--pid-vorlage` und `--ebd-vorlage`. Nennt die Anwendungsübersicht kein EBD je Prozessschritt (3.3), wird es aus einer Fassung mit dieser Spalte (4.0) übernommen – nur bei gleichem Schritt (Prüfidentifikator, Sequenzdiagramm, Schritt, von, an, Sparte) und nur, wenn das EBD in beiden EBD-Dokumenten dieselbe prüfende Rolle und denselben Namen oder Abschnitt hat. `ebd_aus` nennt die Herkunft.
- **Fehler behoben (AHB-Leser),** gefunden an den Dokumenten 202604:
  - Status einer Segmentgruppe am Seitenende, deren Segment auf der Folgeseite steht: das Segment fehlte, die Gruppe trug „Muss Muss“ (INVOIC 1.0a, SG27 MOA).
  - Zweiter Status am Spaltenrand („Soll [9]“) wurde als Code gelesen (ORDERS 1.1a, 17104).
  - Breite Ausdrücke, die schon in der Spalte „Beschreibung“ beginnen (ORDERS 1.1a, S. 41–43, 121, 132), und umbrochene Codes mit folgendem Status (IFTSTA 2.0h, E_0286).
  - `stand` kommt von der Titelseite, nicht mehr aus der Fußzeile (IFTSTA 2.0h: 23.06.2025 statt 01.04.2025).
  - „Mus“ wird als „Muss“ gelesen und als Befund gemeldet (REQOTE 1.1, S. 30).
- **Kern:** kein Leerzeichen mehr nach dem Umbruch in Uhrzeiten („0:|00“) und EDIFACT-Ausdrücken („STS+Z15+Z13+A99:|E_0286“).
- **Cockpit, `verweise`:** Nennt eine Bedingung den Kapiteltitel statt der Spalte (UTILMD Strom 2.1 [292]), gilt das ganze Kapitel; Hinweis `spalte_ist_kapitel`.

## 0.15.1 – 24.12.2026

- **Fehler behoben (PID-Leser):** Die für beide Sparten geltende Codeliste GS_002 fehlte unter `codelisten` (REMADV 33002, Mehr-/Mindermengenabrechnung zwischen NB und LF); in der Spalte `code` stand sie bereits.

## 0.15.0 – 23.12.2026

- **Cockpit, `verweise`:** `bezeichnungen` nennt je Codeliste zu jedem erlaubten Code Klartext, Kapitel und Kapiteltitel („9990001000053“ → „Leistung“). Bei OBIS-Kennzahlen ergibt sich der Text aus Hinweis bzw. Messgröße, Werteart und Spaltenkopf.
- **Cockpit, `edigen`:** neues Feld `codebezeichnungen` mit dem Klartext zu den Codes unter `erlaubte_codes`.

## 0.14.1 – 23.12.2026

- **Fehler behoben (Codelisten- und EBD-Leser):** Wörter mit winziger Lücke im PDF standen mit Leerzeichen („Tausendertrennz eichen“, „Prognoseme nge“, „Position sebene“). Bis 0,08 Schriftgrößen Abstand gehört der rechte Teil jetzt zum selben Wort.
- **Codelisten-Leser:** Umbrüche mitten im Wort in Tabellenzellen über den Wortschatz des Dokuments aufgelöst („Überführungszeitreih|en“).
- **Geänderter Schlüssel:** In den Lokationsbündelstrukturen heißt die Spalte jetzt `Ebene` statt `Ebe ne`.

## 0.14.0 – 23.12.2026

- **Fehler behoben (AHB-Leser):** Lange Wörter, die in schmalen Spalten ohne Trennstrich umbrechen, standen an 470 Stellen mit Leerzeichen („Nachrichtenausstell er“, „CCYYMMDDHHMMZ ZZ“, „Netznutzungsabrechnun g“) oder waren mit dem Folgewort verschmolzen („Vertragsverhältnismehr“, „elektrischangetriebene“).
  - Neue Regel: Nur ein Wort, das allein in seiner Zeile steht, kann mitten im Wort umbrechen.
  - Die Entscheidung berücksichtigt Teilwörter, Wörter in Großbuchstaben, eigenständige Wörter und Funktionswörter; Nachbarspalten zählen nicht mehr als Umgebung.
  - Gilt jetzt auch für die Spalte „Bedingung“ und die Paketübersicht („Transaktions grund“, „Lokationsbündelstru ktur“).
- Kern: „Ausführungsdatum|/-zeit“, schließendes Anführungszeichen auf der Folgezeile, „Self-|billed“ und doppelt gesetztes Trema („Ü̈ bertragungsweg“) richtig verbunden.
- **Cockpit, `edigen`:** Option `--service` nimmt UNA, UNB und UNZ aus den Allgemeinen Festlegungen in den Segmentaufbau jedes Formats auf; führt ein MIG das Segment selbst (MSCONS), gilt das MIG. Ohne die Option erscheint ein Hinweis.
- `edigen`: Namen der Datenelemente ohne vorangestellte Aufzählung der Codes („Speicherart“) und ohne Normangaben („ISO 3166-1 = Alpha-2-Code“).

## 0.13.0 – 22.12.2026

- **Cockpit:** Kommando `edigen <ahb-json> <mig-json> --formatstand FV2610 [--ub …] [--verweise …] [--ebd …] [--pid …]` schreibt je Prüfidentifikator eine JSON im Aufbau der Zwischendaten des EdifactGenerators (`<FV>/<Prüfi>.json`) und je Format den Segmentaufbau (`mig/<FV>/<FORMAT>.json`).
  - Jede Zeile führt die Stelle des Datenelements im Segment (über die Nr aus dem MIG), Format, Seite und die Bedingungstexte.
  - Zusätzlich: `quellen`, `erlaubte_codes`, `antwortcodes` (EBD und Codelisten aus AHB und PID-Übersicht), `prozessschritte`, `befunde`. Schema `bdew-reader/edigen/1`.
- **Fehler behoben (EBD-Leser, seit 0.10.0):** Bei E_0622 (S. 72–80) fehlten alle 38 Prüfschritte, bei E_0443 und E_3004 lagen sie unter `weitere_tabellen`. Ursache war die Kopfzeile „Prüfende Rolle“ (schmaler als die Tabelle bzw. mit zweiter Zelle). Jetzt 243 EBD mit Tabelle und 2364 Prüfschritte.
- EBD-Leser: neue Gegenprobe `code_nicht_gelesen` – jeder Antwortcode aus den Tabellen des PDF muss im Ergebnis stehen; ein Verlust ergibt PRÜFEN.
- **Fehler behoben (AHB-Leser):** Abschnittsnamen, deren zweite Zeile nur aus drei Großbuchstaben besteht, wurden abgeschnitten („ÜT der Lieferanmeldung des LFN“; 13002, 55010, 55620, 55626).
- AHB-Leser: Verweise `GS_nnn` (Codelisten für Gas und Strom) und Kennungen mit folgendem Unterstrich („E_0621_…“) erkannt.

## 0.12.0 – 22.12.2026

- **Cockpit, `verweise`:** Bedingungen mit „entsprechendem Prüfidentifikator“ werden je Anwendungsfall aufgelöst (INVOIC [40] und [67], MSCONS [501], QUOTES [31], UTILMD Strom [292]).
  - `codes_je_pruefi`: Codes je Prüfidentifikator, der die Bedingung verwendet; `codes_ohne_pruefi`: zusätzlich in allen Fällen („… oder Artikel-ID aus der Codeliste“).
  - `einschraenkungen`: Zusatz hinter dem Prüfidentifikator, Fußnote der Zelle, nur ein Teil der Spalten (GPKE/GeLi Gas), auslaufend, Hinweis.
  - `codes` enthält bei diesen Bedingungen nur noch die Codes der verwendeten Prüfidentifikatoren statt der ganzen Codeliste.
  - Hinweis `pruefi_ohne_code`, wenn ein AHB einen Prüfidentifikator verwendet, zu dem die Codeliste nichts nennt.
- **Codelisten-Leser:** eine fett beginnende Legende unter den Fußnoten (Artikelnummern S. 10, „X: für die Nutzung …“) zählt zum Kapiteltext und nicht mehr zur letzten Fußnote.

## 0.11.1 – 22.12.2026

- **Cockpit:** `verweise`, `ebd --ahb` und `pid --ahb` verwenden aus den JSON-Ordnern je Dokument nur noch die aktuellste Fassung, wie bisher schon `verknuepfe`. JSON älterer Fassungen aus früheren Läufen werden mit „übergangen“ gemeldet und verfälschen das Ergebnis nicht mehr.
- `verweise`: Codelisten-Namen mit Leerzeichen im Wort („Verwendungszweck e“) werden erkannt.

## 0.11.0 – 22.12.2026

- **Cockpit:** Kommando `verweise <ahb-json-ordner> <codelisten-json-ordner>` (Bericht `bdew-reader/verknuepfung-ahb-codelisten/1`): löst die Verweise der AHB-Bedingungen auf Codelisten auf.
  - Je Bedingung: Codeliste, Kapitel, Spalten, Filter, betroffene Codes und die Prüfidentifikatoren, die die Bedingung verwenden (auch über Pakete).
  - Was die Bedingung darüber hinaus verlangt, steht unter `offen`; die Codes sind dann nur die Obermenge.
  - Befunde: Codeliste, Kapitel, Spalte oder Wert nicht vorhanden. Hinweise: Kapiteltitel weicht ab, Kapitel ohne Tabelle.
- **Fehler behoben (Codelisten-Leser, seit 0.9.0):** Überschriften auf Querformatseiten (Rand 85 statt 69 pt) und mit angeklebter Nummer („4.10Summenmessung“) wurden übersehen; die Tabellen hingen am vorherigen Kapitel. Betroffen: Konfigurationen Kap. 7, OBIS 4.4 und 4.5, Lokationsbündelstrukturen Kap. 3 und 4.10–4.15. Tabellenzeilen und Codes waren richtig, nur `kapitel` und `titel` falsch.
- Codelisten- und EBD-Leser: zweizeilige Kapiteltitel vollständig, ohne Silbentrennung; das Inhaltsverzeichnis zählt nicht mehr zum Rumpf (EBD: zwei falsche Kapitel entfallen).
- Neue Prüfung in beiden Lesern: Kapitel gegen das Inhaltsverzeichnis (`kapitel_fehlt`, `kapitel_seite_abweichend`); ein fehlendes Kapitel ergibt PRÜFEN.
- Kern: neu `kern.gliederung` (Überschriften, Inhaltsverzeichnis).

## 0.10.0 – 22.12.2026

- **EBD-Leser** (`bdew_reader.ebd`, Schema `bdew-reader/ebd/1`): „Entscheidungsbaum-Diagramme und Codelisten“.
  - Je EBD: Code, Nummer, Name, Kapitel, Abschnitt (AD/SD), Seiten, Text, „Basiert auf“, Prüfende Rolle, Kommentar aus AD/SD.
  - Prüfschritte mit Nr., Frage, Hinweis und Ergebnissen (ja/nein/ohne Bedingung, Folgeschritt oder „Ende“, Antwortcode, Hinweis, Verweise auf andere EBD); Zwischentitel; Markierung der Nr. (Kopf-/Positions-/Summenebene).
  - Mehrere Ergebnisse in einer Zelle, gleiche Nummer mit eigenen Prüfschritten („7*“), Prüfschritte über den Seitenwechsel.
  - Codelisten (`G_`, `S_`, `GS_`) mit Einträgen, dem übergeordneten EBD zugeordnet; weitere Tabellen getrennt.
  - `pruefung`: EBD/Codelisten ohne Tabelle, doppelte EBD, mehrfach vorkommende Codelisten (gleich/unterschiedlich), Sprünge ohne Ziel, Rücksprünge, Ende ohne Code, Verweise auf unbekannte EBD.
- **Cockpit:** Kommando `ebd <pdf> [--ahb <ahb-json-ordner>]`; mit `--ahb` Prüfung, ob alle EBD und Codelisten, auf die die AHB verweisen, im Dokument stehen (Bericht `bdew-reader/abgleich-ahb-ebd/1`).
- Kern:
  - Neu `kern.tabelle` (allgemeiner Tabellenleser, bisher im Codelisten-Leser) und `kern.titelblatt`.
  - Kopf ist nur, was farbig über der ersten weißen Zelle liegt; farbige Datenzellen bleiben Daten (Zeilenfarbe in `farbe`).
  - Farbige Zeilen über die ganze Breite werden Zwischentitel statt Teil des Spaltennamens.
  - Kopflose Folgeseite mit gleicher Spaltenzahl nutzt ihre eigenen Spaltenkanten; Fortsetzung nur im selben Kapitel.
  - Optional Lage der Textzeilen je Zelle; Rückruf für eigene Zeilen auf Folgeseiten.
  - MIG-, AHB- und PID-Ausgabe unverändert. Codelisten: geprüfte Dokumente unverändert; in den älteren SLP-Listen wird die Änderungshistorie nicht mehr an die vorherige Tabelle gehängt.

## 0.9.0 – 22.12.2026

- **Codelisten-Leser** (`bdew_reader.codelisten`, Schema `bdew-reader/codeliste/1`): Konfigurationen, Verwendungszwecke, Artikelnummern und Artikel-ID, OBIS-Kennzahlen und Medien, Ländercodes, Lokationsbündelstrukturen, Temperaturanbieter, Zeitreihentypen.
  - Titelblatt (Titel, Version, Stand, Publikationsdatum), Kapitel mit Fließtext, Tabellen mit Spaltennamen aus mehrzeiligen, verbundenen Köpfen, Zeilen als Werte je Spalte, Fußnoten mit Text und Verweisen je Zelle, Codes der ersten Spalte.
  - Tabellen über mehrere Seiten (wiederholter Kopf), Zeilen über den Seitenwechsel, über mehrere Zeilen verbundene Zellen, Unterzellen, Datenzeilen ohne senkrechte Rahmen, senkrechter Text im Kopf.
  - `pruefung`: Fußnoten ohne Text, unbenutzt, doppelt; Hochzahlen ohne Trennzeichen; Codes in mehreren Tabellen; Prüfziffer der 13-stelligen Codes (Hinweis).
- **Cockpit:** Kommando `codeliste <pdf>…` mit Auswahl der aktuellsten Fassung je Dokument (Name ohne Datum und Zusätze, Umlaute vereinheitlicht).
- Kern:
  - `kern.raster`: Tabellen aus Zellflächen und Rahmenlinien (Gitter, verbundene Zellen, Kopfzellen an der Farbe).
  - Seiten tragen gefüllte Flächen und Linien; Einzelzeichen mit Schriftgröße.
  - Senkrecht gesetzter Text wird als eigene Wörter gelesen (bisher Buchstabensalat).
  - MIG-, AHB- und PID-Ausgabe unverändert.

## 0.8.0 – 22.12.2026

- **PID-Leser** (`bdew_reader.pid`, Schema `bdew-reader/pid/1`): Anwendungsübersicht der Prüfidentifikatoren.
  - Tabelle 1 „Prüfidentifikator zu Prozessschritt“ mit allen 23 Spalten je Lfd. Nr.; Sparten als Wahrheitswert; „--“ als leer; EBD-Code und Codelisten aus der Spalte Code getrennt.
  - Tupel-Übersicht, Objekteigenschaften, Erweiterte Zuordnungslogik (Voraussetzungen als Liste) und deren Legende.
  - Verdichtung je Prüfidentifikator (AHB, Beschreibung, Sparten, Übertragungswege, Lfd. Nr.).
  - `pruefung`: doppelte Lfd. Nr., Prüfi nicht fünfstellig, verwendete Tupel/Objekteigenschaften/Erweiterte Zuordnungen ohne Eintrag (Befund im Dokument), überdruckte Zellen.
- **Cockpit:** Kommando `pid <pdf> [--ahb <ahb-json-ordner>]`; mit `--ahb` Abgleich der Prüfis PID ↔ AHB in beiden Richtungen und des Formats (Bericht `bdew-reader/abgleich-pid-ahb/1`). Prüfis eines Formats ohne übergebenes AHB stehen getrennt unter `format_ohne_ahb` (SSQNOT: Format des DVGW auf Basis ORDRSP).
- Kern:
  - Wörter tragen ihre Einzelzeichen; `teile_an_kanten()` trennt Wörter, die über eine Spaltenkante hinweg zusammengefügt wurden.
  - `verbinde_woerter()` für aneinanderstoßende Wörter (mit Zeichendaten).
- PID-Leser: Innerhalb einer Zelle werden aneinanderstoßende Wörter auch dann zusammengefügt, wenn sie in der Zeichenreihenfolge auseinanderliegen (wechselnde Teilschrift im Wort, „Überfü“ + „hrungszeitreihe“). Im Kern bleibt es bei direkten Nachbarn: dort würden sonst aneinanderstoßende Spaltenköpfe verschmelzen (UTILMD Gas S. 141, zweimal „Abhängigkeit|en“).
  - Umbruch ohne Trennstrich: Hilfsfunktionen nach `kern/umbruch.py` verlegt (bisher AHB-Leser); Pfade brechen auch vor „/“ um.
  - MIG-Ausgabe aller 18 MIG und AHB-Ausgabe aller 18 AHB unverändert.
- Geprüft: PID 4.0 – 1.351 Prozessschritte, 483 Prüfis, 69 Tupel, 11 Objekteigenschaften, 10 Erweiterte Zuordnungen; alle 481 Prüfis der 18 AHB stehen in der PID-Übersicht.

## 0.7.1 – 22.12.2026

- Cockpit: **je Dokument nur die aktuellste Fassung.** Die BDEW-Pakete enthalten neben der zum Umstellungstermin gültigen Fassung Fehlerkorrekturen bzw. außerordentliche Fassungen. `mig` und `ahb` wählen aus den übergebenen PDF je Format, Dokumentart, Sparte und Version die Fassung mit dem jüngsten Datum im Dateinamen und melden die übergangenen (`--alle-fassungen` schaltet das ab). `verknuepfe` verfährt mit den JSON ebenso und nimmt bei mehreren MIG derselben Version das aktuellste.

## 0.7.0 – 22.12.2026

- **Cockpit: Verknüpfung AHB ↔ MIG** (`verknuepfe <ahb-json-ordner> <mig-json-ordner> [--ub <ub-json>]`, Bericht `bdew-reader/verknuepfung-ahb-mig/1`).
  - Zuordnung über Format und „Stand MIG“ = Version des MIG (UTILMD mit Sparte); fehlt „Stand MIG“, das einzige MIG des Formats.
  - Je Zeile: Gruppe, Nr, Segment, DE und Code existieren im MIG; Status nach AF 6.2: BDEW-Status N nicht nutzbar, Segment M/R → Muss, Datenelement M/R → Operand X.
  - MIG-Segmente ohne Anwendungsfall.
  - Mit `--ub`: jede verwendete [UBn] ist definiert, Formatbedingungen gleichlautend.
- **Übergreifende Bedingungen** [UB1]–[UB3] aus den Allgemeinen Festlegungen (Kap. 3.8): `lies_ub_bedingungen()`, Kommando `ub`, Schema `bdew-reader/ub/1` – Bezeichnung, Darstellung als Text und Baum, definierte Bedingungen, Einfache Übersetzung.
- Kern: Von zwei Wörtern an exakt derselben Stelle gilt das zuletzt gezeichnete (überdruckter „Stand MIG“ in QUOTES/REQOTE: „1.3c“ über „1.4b“). MIG-Ausgabe aller 18 MIG unverändert.
- Geprüft: alle 18 gültigen AHB mit ihren MIG – jede Nr, jedes Datenelement und jeder Code des AHB steht im MIG.

## 0.6.1 – 22.12.2026

- Statusausdrücke: Ein **Hinweis** (500–899), der mit ∧ ohne Klammer neben ⊻/∨ steht, gilt für den ganzen übrigen Ausdruck (**Lesart A**, Festlegung 22.12.2026) → eindeutiger Baum `{"und": [Hinweis, Rest]}` statt `gemischt`; die Stelle wird als Hinweis gemeldet. Betrifft ORDERS S. 16, MSCONS S. 54 und S. 79. Der Knoten `gemischt` bleibt für ungeklammert gemischte Voraussetzungen (in den gültigen AHB keine).

## 0.6.0 – 22.12.2026

- **AHB-Leser: Anwendungsfälle** (Schema `bdew-reader/ahb/2`).
  - Je Prüfi (APERAK, CONTRL: je Anwendungsfall-Name) Name, „Kommunikation von“, Seiten und alle Zeilen mit Eintrag in dieser Spalte: Abschnitt, Segmentgruppe, Segment, Datenelement, Code. Jede Zeile trägt ihren Kontext (Gruppe, Segment, **Nr** als Schlüssel zum MIG, DE).
  - **Statusausdrücke als Baum** nach den Allgemeinen Festlegungen 6.4.6/6.9: AHB-Status Muss/Soll/Kann, Operanden X/M/S/K, mehrere Status je Zelle, Operatoren ∧ ∨ ⊻ ohne Rangfolge (gemischte Ketten ohne Klammern → Befund), Folge ohne Operator (Formatbedingung + Voraussetzung) als Knoten `folge`, Pakete `[nPx..y]`, `[UBn]`.
  - **Verweise** wörtlich mit Fundstelle: EBD (`E_nnnn`), Codelisten mit Nummer (`G_nnnn`, `S_nnnn`), benannte Codelisten mit Kapitel – als Inventar für die nächsten Leser; verknüpft wird im Cockpit.
  - Leseregeln: Spalten je Prüfi aus der Prüfi-Zeile bzw. den Namen; Zellen als Wortgruppen (ungleich breite Spalten, Ausdrücke über die Spaltengrenze); mehrere Tabellen je Seite; umbrochene Codes; doppelt gedruckte Zeichen; Umbruch ohne Trennstrich über den Wortschatz des Dokuments.
  - `pruefung`: Anwendungsfälle, Zeilen je Art, Prüfis ohne Spalte, Bedingungen/Pakete in Ausdrücken ohne Katalogeintrag, Befunde der Statusausdrücke.
- Kern: Lage der Operatoren in **CambriaMath** aus der Grundlinie (sonst rutschen ∧ ∨ ⊻ in die nächste Zeile); fett und normal werden nicht mehr verschmolzen („QUOTES“ + „Angebot“). MIG-Ausgabe aller 18 MIG unverändert.
- Geprüft an allen 18 gültigen AHB.

## 0.5.0 – 22.12.2026

- **AHB-Leser, erster Schritt: Kataloge** (`lies_ahb()`, Schema `bdew-reader/ahb/1`, Cockpit-Kommando `ahb`).
  - **Bedingungskatalog** je AHB aus der Spalte „Bedingung“: Nummer, Art nach Nummernkreis (1–499 Voraussetzung, 500–899 Hinweis, 900–999 Format, 2000–2499 Wiederholbarkeit), häufigste Fassung, alle Fundseiten, abweichende Fassungen als `varianten` (Ort: Tabelle oder Paketübersicht).
  - **Paketkatalog** aus der „Übersicht der Pakete“: Voraussetzung als Ausdruck, beteiligte Bedingungen, Hinweis.
  - Verwendete Bedingungen, Pakete und `[UBn]` aus den Prüfi-Spalten; `[UBn]` als `verweise_allgemeine_festlegungen` (Definition in den AF, Verknüpfung später im Cockpit).
  - Prüfidentifikatoren je AHB.
  - Leseregeln: Tabellenkopf bis 13 Zeilen; Spalte „Bedingung“ ohne Überschrift (Kante aus dem Inhalt); Fortsetzungsseiten ohne wiederholten Kopf; Zellen über den Seitenumbruch; Kapitelüberschriften schließen Zellen und beenden die Paketübersicht; Verweise im Text (Verweiswörter, Operatoren) beginnen keinen Eintrag; Silbentrennung am Zeilenende.
  - `pruefung`: Zählungen je Art, verwendet ohne Text, Text ohne Verwendung, Varianten, Pakete ohne Eintrag/ohne Verwendung/doppelt, Seiten ohne Spaltenüberschrift, Fortsetzungsseiten.
- Geprüft an allen 18 gültigen AHB: alle in Ordnung, keine Varianten; Prüfis u. a. UTILMD Strom 189, UTILMD Gas 89.
- Die Ausdrücke der Anwendungsfälle (Zeilen je Prüfi) folgen im nächsten Schritt.

## 0.4.1 – 21.12.2026

- Umschlag: Abweichungen MIG/AF als Objekte `{text, begruendung}`. Nennt die AF-Bemerkung zum abweichenden Datenelement die Nachricht selbst, wird der Absatz als Begründung mitgegeben (MSCONS UNB DE0026: „In der Nachricht MSCONS ist eine Angabe erforderlich.“ → BDEW-Status R im MSCONS-MIG, sonst D laut AF).
- Bemerkung: Eine Zeile, die mit einem Etikett beginnt („DE0026: …“, „S004: …“, „Erstes DE4440: …“), beginnt einen neuen Absatz. Dadurch genauere Bezüge je Datenelement; Text der Bemerkungen unverändert.

## 0.4.0 – 21.12.2026

- Cockpit: **Umschlag je Nachricht** – `mig … --af <Allgemeine Festlegungen>` ordnet jeder Nachricht UNA, UNB (vor) und UNZ (nach) zu (`umschlag` in der MIG-JSON).
  - Vorrang: Führt das MIG ein Service-Segment selbst (MSCONS: UNB, UNZ), gilt das MIG; sonst die Allgemeinen Festlegungen.
  - Abweichungen zwischen MIG und Allgemeinen Festlegungen werden gemeldet (z. B. MSCONS 2.5 UNB DE0026: BDEW-Status R im MIG, D in den AF 6.1d).
  - Die Nr wird nicht erfunden: Segmente aus den AF behalten deren Nr.
- Schema `mig.schema.json`: Schlüssel `umschlag`.

## 0.3.0 – 21.12.2026

- MIG-Leser:
  - **Spaltengrenzen je Tabelle** aus dem Tabellenkopf (Versatz zur Spalte „Bez“), statt fester Werte.
  - **Service-Segmente** UNA, UNB, UNZ aus den Allgemeinen Festlegungen: `lies_servicesegmente()`, Cockpit-Kommando `service`; Nr dort nicht fünfstellig, Datenelemente UNA1…UNA6.
  - **Segmentkennung** `kennung` je Segment, z. B. `NAD+MS` / `NAD+MR`, `RFF+AGO`, `DTM+137` – aus dem Qualifier an erster Stelle, wenn das Segment im Dokument mehrfach vorkommt.
  - **Bezüge aus der Bemerkung** `bezuege_bemerkung` je Datenelement/-gruppe: Absätze, die das Element nennen („DE3039: …“, „In DE1154 …“, „C517: …“); Absatz mit Rückbezug („Diese Information …“) samt vorigem Absatz; Ordnungszahlen („Erstes DE4440“, „im zweiten DE4440“) wählen das Vorkommen.
- Schemas: `mig.schema.json` ergänzt, neu `servicesegmente.schema.json`.
- Alle 18 gültigen MIG: Ausgabe bis auf die neuen Felder unverändert gegenüber 0.2.0.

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
