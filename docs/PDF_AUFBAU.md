# Aufbau der BDEW-Formatdokumente (PDF)

Nachschlagewerk für die Leser der BDEW-Reader-Toolbox: wo in den PDF-Dokumenten des BDEW welche Information steht und woran sie zu erkennen ist.

- Stand: 21.12.2026
- Grundlage: alle derzeit gültigen Fassungen (Download-Stand 01.12.2026)
- Messwerte in pt (1 pt = 1/72 Zoll), Ursprung oben links, gemessen mit pdfplumber
- Kapitel 4 ff. (Codelisten, EBD, Allgemeine Festlegungen, PID-Übersicht …) folgen

---

## Inhalt

1. Gemeinsame Merkmale aller Dokumente
2. Message Implementation Guide (MIG)
3. Anwendungshandbuch (AHB)
4. Codelisten – *folgt*
5. Entscheidungsbaum-Diagramme (EBD) – *folgt*
6. Weitere Dokumente – *folgt*

Anhang A: Messwerte MIG
Anhang B: Messwerte AHB

---

## 1. Gemeinsame Merkmale aller Dokumente

### 1.1 Herkunft und Gültigkeit
- Alle Dokumente sind aus Word erzeugt (Ersteller „Microsoft Word für Microsoft 365“), Seitengröße A4.
- Jedes Dokument sagt im Disclaimer: *„Die PDF-Datei ist das allein gültige Dokument.“* Die Word-Datei ist nur eine informatorische Lesefassung.
- Fassungen je Dokument:
  - Grundfassung (`…_JJJJMMTT.pdf`)
  - „Konsolidierte Lesefassung mit Fehlerkorrekturen – Stand: …“ (`…_Fehlerkorrektur_JJJJMMTT.pdf`)
  - „Außerordentliche Veröffentlichung – Stand: …“ (`…_außerordentliche_JJJJMMTT.pdf`)
- **Gültig ist die jüngste Fassung**: Fehlerkorrektur bzw. außerordentliche Veröffentlichung vor Grundfassung, bei mehreren das jüngste Datum.
- In Korrekturfassungen sind die Korrekturen im Hauptteil **eingearbeitet und nicht markiert**; nachvollziehbar sind sie nur über die Änderungshistorie.

### 1.2 Seitenbestandteile
- **Kopfzeile:** Dokumentname (z. B. „UTILMD- MIG Strom“, „MSCONS Anwendungshandbuch“).
- **Fußzeile:** Version, Stand, Seitenzahl mit Gesamtzahl → Vollständigkeit der Seiten prüfbar.
  - MIG: `Version: S2.2 | 19.11.2026 | Seite: 27 / 538`
  - AHB: `Version: 3.2 | 19.11.2026 | Seite 24 von 153`
  - Schriftgröße 7 pt, in den unteren 60 pt der Seite; im AHB stehen „Version“ und „Seite“ ca. 1–2 pt versetzt.
  - **Das Titelblatt (Seite 1) hat keine Fußzeile.** Alle übrigen Seiten der 36 gültigen MIG/AHB haben eine; Version und Stand sind je Dokument einheitlich, die Seitenzahl im Fuß entspricht der Reihenfolge im PDF (geprüft 21.12.2026).
- **Querformatseiten** (842 × 595) kommen vor: im MIG nur das Diagramm, im AHB auch breite Tabellen.

### 1.3 Text-Bereinigung (für alle Leser Pflicht)
- **Ligaturen** (ﬀ, ﬁ, ﬂ …) in 7 von 18 MIG und 9 von 18 AHB → Unicode-Normalisierung NFKC.
- **Weißer Text** (Farbe 1,0) kann unsichtbare Reste enthalten. Beispiel: INVOIC AHB 1.0b, Seite 1, „Konsultationsfassung Stand: 23.06.2025“ → weißen Text immer verwerfen.
- **Silbentrennung:** in Tabellen teils mit, teils ohne Bindestrich („Lokationsbündelstru|ktur“, „Nachrichtenbeschreibun|g“, „Austauschvereinbarungskennu|ng“). Ohne Bindestrich nur erkennbar, wenn die Zeile bis an den Spaltenrand reicht und die Folgezeile klein beginnt.
- **Aneinanderstoßende Wörter:** Manche Dokumente (z. B. COMDIS, CONTRL, INVOIC) liefern „Nachrichten“, „-“, „Referenznummer“ als getrennte Wörter ohne Zwischenraum → Wörter mit weniger als 0,5 pt Abstand zusammenführen (echtes Leerzeichen ca. 2 pt).
- **Grau** (0,502) ist im MIG nur die Legende am Seitenende.
- **Rot** (0,761/0/0) nur auf dem Titelblatt und in der Änderungshistorie; dunkelrot (0,753/0/0) in AHB-Überschriften.

### 1.4 Gliederung
- Titelblatt → Disclaimer → Inhaltsverzeichnis (mit Startseiten der Kapitel) → Hauptteil → **Änderungshistorie** am Ende.
- Änderungshistorie: Spalten **Änd-ID | Ort | Bisher | Neu | Grund der Anpassung | Status** (z. B. „Fehler (19.11.2026)“). Zeilen ohne Änd-ID gehören zur vorigen Zeile.
- Die Tabelle reicht bis zur letzten Seite. Beginn = erste Seite, deren Text „Grund der Anpassung“, „Status“ und „Änd-“ oder „Lfd.“ enthält; das Inhaltsverzeichnis nennt nur die Überschrift.
- „Bisher“ und „Neu“ stehen in einer zweiten Kopfzeile unter „Änderungen“. Auf manchen Folgeseiten fehlt der Kopf (UTILMD AHB Gas 1.1 S. 313) → Spalten der Vorseite gelten weiter.
- Abweichungen: Codeliste der Standardlastprofile zählt „Ä001“ unter „Lfd. Nr.“; PRICAT AHB 2.1 hat „Änd-ID ....“ im Kopf; UTILMD MIG Gas 1.1 S. 168 hat einen Eintrag ohne Änd-ID; UTILMD AHB Strom 2.1 führt die Änd-ID 25241 zweimal (S. 1011/1012); ORDRSP AHB 1.1b S. 73 setzt den Punkt in „4.8“ in 12 pt zwischen Ziffern in 9 pt.
- Ein Dokument kann mehrere Korrekturstände führen. Zur aktuellen Fassung gehören die Einträge, deren Status ihr Datum trägt.

### 1.5 Schriften
- Calibri (Text), Calibri-Bold, Calibri-Italic, Courier New (Beispiele im MIG), Arial (vereinzelt).
- Zusätzlich im AHB: CambriaMath (Operatoren ∧ ∨ ⊻), SymbolMT, Wingdings, Calibri-Light, Times New Roman.

---

## 2. Message Implementation Guide (MIG)

**Kernaussage:** Alle 18 gültigen MIG folgen derselben Vorlage, mit identischer Spaltenlage (±1 pt). Ein Leser ohne Sonderfälle je Format genügt.

### 2.1 Titelblatt (Seite 1)
- Format, Sparte (bei UTILMD), Basis (UN-Verzeichnis, z. B. `UN D.11A S3`), Version (z. B. `S2.2`), (ursprüngliches) Publikationsdatum, Autor.
- Bei Korrekturfassungen zusätzlich der Stand.

### 2.2 Inhaltsverzeichnis
- Vier Abschnitte mit Startseite: **Nachrichtenstruktur – Diagramm – Segmentlayout – Änderungshistorie**.

### 2.3 Nachrichtenstruktur (ab Seite 3)
- Tabelle mit den Spalten: **Zähler | Nr | Bez | Status Std | Status BDEW | MaxWdh Std | MaxWdh BDEW | Ebene | Inhalt**
- Beispiel Segmentzeile: `0010 00003 UNH M M 1 1 0 Nachrichten-Kopfsegment`
- Beispiel Gruppenzeile: `0320 SG5 C D 999999 999999 2 Marktlokation` (**ohne Nr**)
- Der BDEW teilt Gruppen und Segmente **nach Qualifier** auf: Ein Zähler hat mehrere Ausprägungen mit eigener Nr (UTILMD Strom: SG5 achtmal – Netzlokation, Marktlokation …; SG6 RFF sehr oft).
- Die Ebene ergibt die Verschachtelung (Baum).
- **Verlässliches Gerüst:** Die Zahl der Segmente stimmt in allen 18 MIG genau mit der Zahl der Segmentblöcke im Segmentlayout überein (Anhang A).
- **Nr** ist nur **innerhalb eines Dokuments** eindeutig:
  - 00003 UNH bei UTILMD, INVOIC, REMADV (UNA/UNB reserviert, nicht im PDF)
  - 00002 UNB bei MSCONS (UNB und UNZ stehen im PDF)
  - 00001 UNH bei allen übrigen

### 2.4 Diagramm
- Branching-Diagramm auf Querformatseiten, nur Grafik mit Textschnipseln.
- Enthält nichts über die Nachrichtenstruktur hinaus → **überspringen**.

### 2.5 Segmentlayout (Hauptteil)

Je Segment (je Nr) ein Block, oft über mehrere Seiten.

**a) Gruppenzeile**
- Steht auf **jeder Seite** vor dem Segment, zu dessen Gruppe es gehört (z. B. `0180 SG4 C 99999 D 1 1 Identifikation einer Liste`).
- Jede Seite trägt damit ihren Gruppenzusammenhang selbst.

**b) Segmentkopf**
- Spalten: Zähler | Nr | Bez | St | MaxWdh (Standard) | St | MaxWdh (BDEW) | Ebene | Name
- Spaltenanfänge: **61 | 101 | 144 | 193 | 211 | 266 | 285 | 334 | 395 pt**
- Bez fett.

**c) Elementtabelle**
- Kopf: Bez | Name | St | Format (Standard) | St | Format (BDEW) | Anwendung/Bemerkung
- Spaltenanfänge: **60 | 93 | 212 | 223 | 266 | 278 | 318 pt**
- Erste Zeile: das Segmentkennzeichen (z. B. `DTM`).
- **Datenelementgruppen** (C507, S009 …) bündig, **Datenelemente** (2005, 0065 …) eingerückt.
- Format z. B. `an..3`, `n..15`, `an1`; bei Gruppen leer.
- Status N mit Text „Nicht benutzt“ in der Spalte Anwendung; **bei BDEW-Status N steht kein BDEW-Format.**
- Mehrfach vorkommende Datenelemente (z. B. STS: 9013 in C556, CAV 7110) stehen in ihrer Reihenfolge → Stelle [Element, Komponente] direkt ableitbar.
- Namen sind teils mehrzeilig. Lange Namen laufen in die Statusspalte (MSCONS UNH: „Nachrichten-Referenznummer M an..14“) → **nur über Koordinaten lesen**, nicht über Textzeilen. `pdftotext -layout` verschiebt die Spalten je Seite um mehrere Zeichen.

**d) Codes in der Spalte Anwendung/Bemerkung**
- Code **fett** (Calibri-Bold), **rechtsbündig mit rechter Kante bei 354–355 pt**.
- Codename fett ab ca. 360 pt.
- Codebeschreibung in normaler Schrift, eingerückt darunter.
- Hinweistext zum Datenelement *kursiv* (Calibri-Italic) oder normal ab 318 pt (z. B. „Listennummer“, „Code des Prüfschritts“).
- Codes sind nicht an einem Textmuster erkennbar: `Z14`, `E01`, `E_0004`, `MSCONS`, `2.5`, `C`, `14`, `500`, `303` → **Erkennung über fett + rechtsbündig**.
- **Lange Codes brechen um:** „GABi-“ in einer Zeile, „RLMNEV“ rechtsbündig in der nächsten (UTILMD Gas, CCI) → Code, der mit „-“ endet, mit dem Code der Folgezeile verbinden.
- Hinweise in der Spalte Anwendung (z. B. „MP-ID“, „Listennummer“) sind oft die BDEW-Bezeichnung des Datenelements; die Spalte Name enthält den Standardnamen („Beteiligter, Identifikation“).

**e) Bemerkung**
- Fließtext nach „Bemerkung:“ unter der Tabelle.
- Kleinigkeit: in UTILMD Strom (IDE) steht „Bemerkung:“ doppelt.

**f) Beispiel**
- Nach „Beispiel:“ in **Courier New** (z. B. `DTM+137:199904081315?+00:303'`), dazu erklärender Text.
- Ein Beispielsegment beginnt mit der Segmentkennung und `+` und endet mit `'`; lange Segmente (z. B. FTX mit Freitext) laufen über mehrere Zeilen. Mehrere Beispielsegmente untereinander sind möglich.

**g) Seitenumbruch**
- Die Folgeseite wiederholt nur Gruppenzeile und Tabellenkopf, dann geht die Liste weiter (z. B. STS DE1131 mit den EBD-Codes über drei Seiten in UTILMD Strom).

**h) Legende**
- Am Seitenende in Grau: Bedeutung von Bez, Nr, MaxWdh, Zähler, St, M/C, R/O/D/N → verwerfen.

### 2.6 Änderungshistorie
- Siehe 1.4. Ort-Spalte nennt Gruppe/Segment/Datenelement in Worten (z. B. „SG8 Daten der Marktlokation – SG10 … – CAV … – DE7111 – Z52 iMS“).

### 2.7 Lesereihenfolge (Konzept)
1. Nachrichtenstruktur lesen → Baum aus Gruppen und Segmenten mit Nr.
2. Segmentlayout: jeden Block über seine Nr dem Baum zuordnen; Elementtabelle über die festen Spaltengrenzen und die Schriftart zerlegen.
3. Prüfen: jedes Segment der Struktur hat genau einen Block und umgekehrt; Seiten lückenlos.
4. Änderungshistorie getrennt lesen.

---

### 2.8 Service-Segmente in den Allgemeinen Festlegungen
- UNA, UNB, UNZ stehen nicht in den MIG (Ausnahme: MSCONS enthält UNB/UNZ), sondern in den **Allgemeinen Festlegungen** (6.1d: UNA S. 49, UNB S. 50–51, UNZ S. 52).
- Gleicher Aufbau wie das Segmentlayout, aber **um ca. 13 pt nach rechts versetzt** (Bez bei 73 statt 60 pt, Codes enden bei ca. 368 statt 355 pt); Folgeseite S. 51 ohne Kopf.
- Nr nicht fünfstellig: UNA „1“, UNB „2“, UNZ „1141“. Datenelemente des UNA heißen UNA1 … UNA6.

### 2.9 Bemerkungen mit Bezug auf Datenelemente
- Bemerkungen nennen Datenelemente als „DE3039: …“, „In DE1154 wird …“, „C517: …“ oder mit Ordnungszahl („Erstes DE4440“, „im zweiten DE4440“).
- Abschnitte zu einzelnen Datenelementen beginnen oft ohne Absatzabstand mit einem Etikett am Zeilenanfang („S004: …“, „DE0020: …“, „DE0026: …“; besonders in den Allgemeinen Festlegungen) → Etikett am Zeilenanfang = neuer Absatz.
- Bedingungen für einzelne Nachrichten stehen in der Bemerkung der Allgemeinen Festlegungen (UNB DE0026: Status D, „In der Nachricht MSCONS ist eine Angabe erforderlich.“; im MSCONS-MIG daher R).
- Ein Absatz kann sich auf den vorigen beziehen („Diese Information wird in DE1154 übermittelt.“ nach einer Liste je Nachrichtentyp).
- Ausprägungen eines Segments (z. B. NAD Absender/Empfänger) sind eigene Nr; der Qualifier an erster Stelle unterscheidet sie (NAD+MS, NAD+MR).

## 3. Anwendungshandbuch (AHB)

**Kernaussage:** Gleiche Grundidee in allen 18 gültigen AHB, aber die Lage auf der Seite wechselt – auch innerhalb eines Dokuments. Spaltengrenzen müssen **je Tabelle** bestimmt werden.

### 3.1 Titelblatt
- Format, ggf. Sparte, Version, **„Stand MIG“** (z. B. `S2.2`) → Zuordnung zum MIG, (ursprüngliches) Publikationsdatum, Autor.
- „Stand MIG“ steht teils mit Format („COMDIS 1.0g“) oder fehlt (MSCONS 3.2 FK).
- **Überdruckter Text:** QUOTES 1.1a FK und REQOTE 1.2 FK enthalten bei „Stand MIG“ zwei Werte an exakt derselben Stelle; zuerst „1.4b“, darüber „1.3c“. Sichtbar ist nur der zuletzt gezeichnete („1.3c“) → von zwei Wörtern an derselben Stelle gilt das spätere.

### 3.2 Gliederung
- Inhaltsverzeichnis mit Kapitelnummern (unterschiedlich je Format).
- Kapitel „**Übersicht der Pakete in der <FORMAT>**“: Tabelle **Paket | Paketvoraussetzung(en) | Bedingungen**.
- Fachkapitel mit Fließtext und Hilfstabellen (z. B. Sparte | Kommunikation von | Art der Werte | Identifikationsangabe | Anmerkung).
- Je Anwendungsfall-Gruppe eine **Anwendungsübersicht** (Tabelle, Abschnitt 3.3).
- Änderungshistorie am Ende.
- **Kein zentrales Bedingungsverzeichnis.**

### 3.3 Tabelle der Anwendungsübersicht

**a) Tabellenkopf (mehrzeilig)**
```
EDIFACT Struktur   Beschreibung   Kündigung   Bestätigung   Ablehnung   Bedingung
                                              Kündigung     Kündigung
                   Kommunikation von  LFN an LFA  LFA an LFN  LFA an LFN
                   Prüfidentifikator    55016      55017       55018
```
- Zeile 1 ff.: Namen der Anwendungsfälle, umbrochen.
- Optional: „Kommunikation von“.
- Zeile „**Prüfidentifikator**“ mit den fünfstelligen Prüfis.
- **1 bis 6 Prüfi-Spalten** je Tabelle; die Spaltenbreite hängt von der Anzahl ab.
- **Linker Tabellenrand wechselt:** „EDIFACT Struktur“ beginnt bei 49, 61, 73 oder 75 pt, auch innerhalb eines Dokuments (UTILMD Gas: 49 und 74).
- **Anker für die Spaltengrenzen:** die Lage der Prüfi-Zahlen in der Zeile „Prüfidentifikator“.
- **Ausnahmen:**
  - APERAK: keine Prüfi-Zeile (Spalten „Fehlermeldung“, „Anerkennungsmeldung“)
  - CONTRL: Zeile „Prüfidentifikator“ vorhanden, aber leer (3 Spalten)
  - → Spalten dort über die Anwendungsfall-Namen bestimmen.
  - Aussagen zu einzelnen Fehlercodes stehen zum Teil nur im Fließtext (CONTRL S. 20 und 22/23: Code 26). Fließtext 12 pt, Zeilenabstand 16 pt, Absätze durch eine größere Lücke oder „›“ getrennt.
- Der Kopf wiederholt sich **meist** auf jeder Folgeseite – aber nicht immer: 55 Fortsetzungsseiten ohne Kopf (UTILMD Strom 51, MSCONS 2, APERAK 1, PRICAT 1). Ebenso kann der Anfang einer Seite die Tabelle der Vorseite fortsetzen, bevor weiter unten ein neuer Kopf steht.
- Der Kopf ist bis zu **13 Zeilen** hoch (lange Anwendungsfall-Namen).
- In einzelnen Tabellen **fehlt die Überschrift „Bedingung“**, obwohl die Spalte gefüllt ist (UTILMD Strom 41 Seiten, UTILMD Gas 5 Seiten, z. B. Gas S. 117–119, Prüfi 44175/44176). Tabellen ganz ohne Bedingungen haben gar keine Spalte.

**b) Zeilenarten**

| Zeilenart | Beispiel | Erkennung |
|---|---|---|
| Abschnittszeile | `Nachrichtenkopfsegment`, `Marktlokation` | Text allein in Spalte EDIFACT Struktur/Beschreibung, ohne Segment |
| Gruppenzeile | `SG1 .. Soll [1] ∧ [538]` | Gruppenkennung, Status in Prüfi-Spalten |
| Segmentzeile | `SG5 LOC 00047 Muss` | Gruppe + Segment + **Nr** |
| Datenelementzeile | `SG5 LOC 3227` | Gruppe + Segment + DE-Nummer |
| Codezeile | `Z16 Marktlokation  X` | Code in der Spalte Beschreibung, X/Status je Prüfi |
| Freitextzeile | `MP-ID Absender  X` | Beschreibung ohne Code |

- Die **Nr** in Segmentzeilen ist der Schlüssel zum MIG (gleiche Nr im MIG der Version „Stand MIG“).
- Erkennung (Leser 0.6.0):
  - Spalte „EDIFACT Struktur“ enthält nur Kennungen (`SGn`, Segment, fünfstellige Nr, DE `nnnn`) → Segmentgruppe, Segment (+ Nr) bzw. Datenelement; sonstiger Text dort → **Abschnittszeile** (Name der Gruppe/des Segments).
  - **Code**: fett, linksbündig an der Kante „Beschreibung“; der Name folgt ca. 30 pt rechts. Steht der erste Code in der Zeile des Datenelements, gehört er zu diesem.
  - Alles andere setzt die laufende Zeile fort (umbrochene Beschreibung, umbrochene Ausdrücke).
  - Segment- und DE-Nummern sowie Codes sind **fett**, Segmentkennungen in Segmentzeilen fett.
- Zeilenarten im Verhältnis: je Segment genau eine Abschnittszeile davor (alle 18 AHB).

**c) Statusausdrücke**
- Beispiele: `Muss`, `Soll [1] ∧ [538]`, `Kann`, `X`, `X [918]`, `X ([67] ∧ ([529] ∨ [553]))`, `Muss [2061] ∧ ([479] ⊻ [480])`, `Soll [9P0..1]`, `S [155]`
- Operatoren ∧ ∨ ⊻ in Schrift CambriaMath.
- Pakete `[nPx..y]`, Wiederholbarkeiten `[2000]–[2499]`.
- **Umbruch über mehrere Zeilen** in der schmalen Prüfi-Spalte → Zeilen wieder zusammenfügen.
- **AHB-Status** (Segmentgruppe, Segment): Muss, Soll, Kann. **Operanden** (Datenelement, Code; AF 6.3): X sowie M, S, K = Muss, Soll, Kann, wenn die Nutzung vom Status des Segments abweicht (z. B. INVOIC „S [22]“, „M [23]“, CONTRL „S [1]“).
- Eine Zelle kann **mehrere Status** enthalten („Muss [2]“ / „Soll [3]“ untereinander, AF 6.2.2).
- **Keine Rangfolge** der Operatoren (AF 6.4.6): bei unterschiedlichen Operatoren geben Klammern die Gewichtung vor. Zwischen Formatbedingung und Voraussetzung steht **kein Operator** („[931] ∧ [932] [490]“).
- Die Operatoren sind in **CambriaMath** gesetzt; deren Schriftmetrik liefert eine um rund 2 Schriftgrößen zu tiefe Oberkante → Lage aus der **Grundlinie** bestimmen, sonst landen ∧ ∨ ⊻ in der nächsten Zeile.
- Einzelne Zeichen sind **doppelt gedruckt** (CONTRL S. 27: „∧ ∧“ an derselben Stelle).
- **Spaltenbreite**: Die Prüfi-Spalten sind nicht immer gleich breit; Ausdrücke ragen über die rechnerische Spaltengrenze (INSRPT S. 11) oder beginnen schon im Bereich der Beschreibung (ORDERS S. 71, einzige Spalte 314–418 pt, „Muss“ bei 298 pt). Zellen benachbarter Spalten stehen in engen Tabellen fast lückenlos (MSCONS S. 40). Zuordnung daher über **Wortgruppen**: dicht stehende Wörter (< 6 pt Abstand) bilden eine Zelle, ein neuer Status beginnt eine neue, eine Gruppe breiter als eine Spalte wird an der größten Lücke geteilt.
- Befunde in den gültigen AHB (im PDF so):
  - Buchstabe **„V“ statt ∨** (INVOIC S. 52; Festlegung: „V“ = ODER), kleines **„x“ statt X** (PARTIN S. 80, UTILMD Gas S. 222, UTILMD Strom S. 88; Festlegung: = X);
  - **Ausdruck ohne Status** (UTILTS S. 37/39: „[9P0..1]“, „[10P0..1]“ ohne X);
  - **Hinweis ohne Klammer** neben ⊻ (ORDERS S. 16 „[951] [522] ∧ ([2] ∧ [18]) ⊻ [19]“, MSCONS S. 54 „[151] ⊻ [152] ∧ (([523] ∨ [525]))“, MSCONS S. 79 „([35] ∧ [36]) ⊻ ([32] ∧ [42]) ∧ [510]“). Die Voraussetzungen sind vollständig geklammert; offen ist nur, wem der Hinweis gilt. **Festlegung (22.12.2026, Lesart A):** Der Hinweis gilt für den ganzen übrigen Ausdruck. Ungeklammert gemischte *Voraussetzungen* kommen in den gültigen AHB nicht vor;
  - **weiterer Status in der Spalte „Beschreibung“** statt in der Prüfi-Spalte (INVOIC S. 27/28: „Soll [19] ∧ [1]“ bei 178 pt; UTILMD Strom S. 869) – bei nur einer Prüfi-Spalte eindeutig, wird als Status gelesen und gemeldet;
  - Pakete mit offener Obergrenze „[2P0..n]“ (UTILMD Strom).

**d) Spalte Bedingung**
- Bedingungstexte stehen neben der Zeile, an der sie zuerst gebraucht werden: `[494] Das hier genannte Datum muss …`, `[931] Format: ZZZ = +00`.
- Mehrere Bedingungen untereinander, je mit Nummer.
- **Wiederholen sich** in jeder Tabelle, in der sie gebraucht werden → einsammeln, je Nummer entdoppeln, abweichende Texte melden.
- Ein Eintrag beginnt mit `[n]` an der Spaltenkante **oder mitten in der Zeile** („… anzugeben ist [541] Hinweis: …“).
- `[n]` ist dagegen ein **Verweis im Text**, wenn davor ein Verweiswort („gemäß“, „siehe“, „Bedingung(en)“ …) oder ein Operator steht – auch über den Zeilenwechsel: „… die Bedingungen [266] ∧“ / „[479] an der Segmentgruppe erfüllt ist“ (UTILMD Strom S. 299).
- Zellen laufen über den Seitenumbruch weiter (Fortsetzung oben auf der nächsten Seite, vor dem ersten `[n]`).
- Kapitelüberschriften (12 pt) stehen auch mitten auf Tabellenseiten; Tabellentext ist 8–9 pt.

**e) Umbrüche in schmalen Spalten**
- Codes und Namen brechen mitten im Wort um: „MSCON|S“, „Nachrichtenbeschreibun|g“, „Transaktionsgrundergän|zung“.
- Silbentrennung mit Strich am Zeilenende („vor-|handen“); daneben echte Bindestriche („Ad-|hoc-Steuerkanal“, „Markt-|Lokation“) und Ergänzungsstriche („Ein-| und Auszug“).
- Umbruch **ohne Trennstrich** („Anwendungssystemfehle|rmeldung“, „normierte|r“, „CCYYMMDDHHMMZ|ZZ“): nur möglich, wenn das Wort breiter ist als die Spalte, also **allein in seiner Zeile** steht und bis an den Rand reicht (höchstens 12 pt Abstand; vor breiten Buchstaben wie „m“ bleibt mehr frei). Ein Wort hinter einem anderen rutscht dagegen ganz in die nächste Zeile.
- Auch dann ist die Lage nicht eindeutig („Nachrichtenaussteller| bzw.“). Entscheidung über den Wortschatz des Dokuments: zusammenziehen, wenn das ganze Wort oder sein letzter Teil sonst vorkommt, ein bekanntes Wort über die Stelle reicht („…verfa|hren“), das Bruchstück nur 1–2 Buchstaben hat oder nirgends mitten in einer Zelle steht. Nicht zusammenziehen, wenn das erste Wort sonst für sich steht oder ein Funktionswort folgt („Vertragsverhältnis| mehr“).
- **Winzige Lücken im Wort** (Codelisten, EBD): „Tausendertrennz|eichen“ mit 0,6 pt Abstand bei 12 pt Schrift. Solche Lücken messen höchstens 0,06 Schriftgrößen, ein Leerzeichen mindestens 0,2. In AHB-Tabellenköpfen gilt das nicht: Dort stoßen umbrochene Wörter benachbarter Spalten ebenso eng aneinander („Lokationsb|ündelstruk“).
- **Codes brechen um** („ORDER|S“) und ein fetter Code grenzt teils ohne Abstand an seinen Namen („QUOTES“ + „Angebot“) → Fett und normal nicht verschmelzen.

**f) Übersicht der Pakete**
- Spalten Paket | Paketvoraussetzung(en) | Bedingungen; „--“ = keine Voraussetzung, Text ohne Nummer = Hinweis (Standardpaket `[1P]`).
- Endet teils mitten auf der Seite; danach folgt Fließtext (REMADV S. 5).
- Voraussetzungen können Operatoren und sonstige Zeichen enthalten (UTILTS `[9P]`: „X [50] ∧ [528]“).

**g) Mehrere Tabellen je Seite**
- Eine Seite kann zwei Anwendungsübersichten enthalten (PARTIN S. 43: Kapitelüberschrift und neuer Kopf mitten auf der Seite).

**h) Verweise auf andere Dokumente**
- **EBD**: `E_nnnn` als Code („EBD Nr. E_0406“, z. B. in AJT DE4465/DE1082) und in Bedingungen („AJT+A02+E_1008“).
- **Codelisten mit Nummer**: `G_nnnn` (Gas) und `S_nnnn` (Strom), als Code „Codeliste Gas Nr. G_0049“ und in Bedingungen.
- **Benannte Codelisten** in Bedingungen und Beschreibungen, teils mit Kapitel: Konfigurationen, Verwendungszwecke, OBIS-Kennzahlen und Medien, Artikelnummern und Artikel-ID, Gruppenartikel- und Artikel-ID, europäische Ländercodes, Standard-Messprodukte Gas. Schreibweisen schwanken („Codeliste der OBIS-Kennzahlen und Medien“ / „… für den deutschen Energiemarkt“).

**i) Übergreifende Bedingungen**
- `[UB1]`–`[UB3]` werden im AHB nur verwendet; definiert sind sie in den Allgemeinen Festlegungen („Übergreifende Bedingungen für Zeitpunktangaben“).

### 3.4 Besonderheiten einzelner Dokumente
- **INVOIC 1.0b:** weißer, unsichtbarer Text „Konsultationsfassung Stand: 23.06.2025“ auf Seite 1.
- **REMADV 1.0a:** Nr in graublauer Farbe (0,71/0,753/0,788).
- **MSCONS 3.2 FK:** rote und blaue Schrift auf Seite 91 gehört zu einer Grafik (Export/Import).
- **Querformatseiten** innerhalb der Tabellen: UTILMD Strom 121 von 949, INVOIC 25 von 83, UTILMD Gas 14 von 296 → Seitenausrichtung beim Lesen berücksichtigen (noch genauer zu untersuchen).

### 3.5 Befunde in den gültigen AHB (Stand 22.12.2026)
- Bedingungen mit Text, aber ohne Verwendung: REQOTE `[59]`.
- Pakete ohne Verwendung: REMADV `[2P]`, `[3P]`; UTILMD Strom `[8P]`.
- Wörtlich so im PDF: QUOTES `[521]` endet auf „kann..“, `[522]` „(Nachrichtendatum) im DE2380 ≥202703312200?+00.“ ohne schließende Klammer.
- Abweichende Fassungen derselben Nummer innerhalb eines AHB: keine (nach Korrektur der Leseregeln).

### 3.6 Lesereihenfolge (Konzept)
1. Tabellen über den Kopf „EDIFACT Struktur …“ finden; Seiten ohne Kopf direkt nach einer Tabellenseite als Fortsetzung lesen (bis zur ersten Kapitelüberschrift).
2. Spaltengrenzen **je Tabelle** aus der Lage der Prüfi-Zahlen (bzw. der Anwendungsfall-Namen) ableiten.
3. Physische Zeilen zu logischen Zeilen zusammenfügen; Anker ist die Spalte EDIFACT Struktur.
4. Statusausdrücke je Prüfi (Wortgruppen) und Bedingungstexte einsammeln; Bedingungen je Nummer entdoppeln; Ausdrücke als Baum.
5. Pakete aus dem Kapitel „Übersicht der Pakete“ lesen.
6. Jede Segmentzeile über die Nr dem MIG der Version „Stand MIG“ zuordnen (Prüfung: jede Nr existiert dort).

---

## 4. Codelisten

Gemessen an den gültigen Fassungen (Stand 22.12.2026): Konfigurationen 1.4 FK 19.11.2026 (61 S.), Verwendungszwecke 1.0 FK 29.06.2026, Artikelnummern und Artikel-ID 5.6 FK 19.11.2026 (69 S.), OBIS-Kennzahlen und Medien 2.5c, europäische Ländercodes 1.0 FK 30.03.2023; dazu Lokationsbündelstrukturen 1.0 FK, Temperaturanbieter 1.0i, Zeitreihentypen 1.1d (Lesefassung).

### 4.1 Titelblatt, Kopf, Fuß

- Titel in der größten Schrift (30 pt, teils zweizeilig mit Trennstrich), darunter „Version:“, „Publikationsdatum:“ bzw. „Ursprüngliches Publikationsdatum:“, bei Fehlerkorrekturen „Konsolidierte Lesefassung mit Fehlerkorrekturen“ und „Stand:“. Ältere Dokumente: „Herausgabedatum:“, „Stand: 22. Mai 2015“.
- Seitenkopf: Titel in 7 pt (oberste 60 pt); Fußzeile „Version: … Datum … Seite n von m“ in 7 pt.
- Seiten hoch und quer gemischt (Tabellen meist quer).

- **Überschriften**: fett, 12 pt, Beginn bei 69,5 pt; auf manchen Querformatseiten bei **85,1 pt** (Konfigurationen Kap. 7 S. 60, OBIS 4.4/4.5 S. 34, Lokationsbündelstrukturen Kap. 3 S. 16) → Grenze 90 pt. Nummer teils ohne Abstand am Titel („4.10Summenmessung“, Lokationsbündelstrukturen S. 36 ff.). Titel über zwei Zeilen mit Silbentrennung.
- **Inhaltsverzeichnis als Gegenprobe**: Jedes dort genannte Kapitel muss im Rumpf gefunden werden. Ein übersehenes Kapitel fällt sonst nicht auf – seine Tabellen hängen dann am vorherigen.

### 4.2 Tabellen

- **Word-Tabellen**, auf zwei Arten gezeichnet, oft gemischt: jede Zelle als gefülltes Rechteck (Kopf blaugrau 0,847/0,875/0,894, Daten weiß) mit einem kleineren Rechteck für den Textbereich (Innenabstand ca. 4 pt) – oder Zellrahmen als Linien (0,48 pt) bzw. schmale Rechtecke (0,8 pt) ohne Füllung.
- **Datenzeilen ohne senkrechte Rahmen** (Konfigurationen S. 12: nur nach der ersten Spalte) → Spaltenkanten kommen aus dem Kopf.
- **Unterzellen** in einer Spalte (Code | Text, untereinander; Konfigurationen Kap. 6) gehören zur Spalte; je Unterzelle lesen, dann verbinden.
- **Verbundene Zellen**: im Kopf über mehrere Spalten („Messprodukt gegenüber MSB von Marktrolle bestellbar“ über NB | LF | MSB → Spaltennamen mit „ / “); in den Daten über mehrere Zeilen („Masse [kg]“ für ungestört | gestört | gesamt, OBIS) → Wert gilt für jede Zeile.
- Kopf und Daten setzen nicht immer auf derselben Höhe an (Konfigurationen S. 7: Kopf links bis 267,8 pt, Daten rechts ab 263,6 pt) → Zeilenbänder unter 6 pt zählen zur nächsten Zeile.
- Text beginnt teils 1–2 pt links der Spaltenkante → 3 pt Toleranz.
- **Kopf auf Folgeseiten wiederholt**, teils ohne Unterzeile oder mit anders verbundenen Zellen → gleiche Spaltenzahl und überwiegend gleiche Namen = Fortsetzung.
- **Zeile über den Seitenwechsel**: auf der Folgeseite ohne Wert in der ersten Spalte. Rest der Zeile anhängen – außer die erste Spalte war auf der Vorseite über mehrere Zeilen verbunden („Masse [kg]“, OBIS S. 32/33): dann neue Zeile mit dem Wert der ersten Spalte.
- **Letzte Zeile ohne unteren Rahmen** (Artikelnummern S. 9): die senkrechten Rahmen reichen tiefer als die letzte waagerechte Linie und begrenzen die Tabelle.
- **Senkrechter Text** im Kopf (Artikelnummern Kap. 2: „GPKE“, „Kapazität“, „auslaufend“): Zeichen mit Matrix b = ±1, von unten nach oben; pdfplumber meldet als „size“ die Laufweite, die Schriftgröße ist die Breite.
- Hyperlinks unterstrichen (Linie im Zelltext) – keine Zeilengrenze.

### 4.3 Fußnoten

- Hochzahlen in Kopf und Zellen: ca. 2/3 der Schrift (6 zu 9 pt, 8 zu 10 pt), 0,2–3 pt höher. Am Code („9991 00000 008 6³ ⁴“), an Wörtern („Marktlokation²“), an Kapitelangaben („4.7.2²⁰“).
- Zwei Hochzahlen ohne Trennzeichen: „2829“ (Konfigurationen S. 60) = 28 und 29.
- Fußnotentext unten auf der Seite: Ziffer (8 pt) und Text (12 pt bzw. 9–10 pt); die Ziffer steht teils 1–3 pt höher und bildet eine eigene Zeile. Nummerierung fortlaufend über das Dokument.
- Eine Zeile ganz in kleinerer Schrift ist keine Hochzahl („(energetisch DE6063 = 47)“ im Kopf, 8 zu 10 pt).

### 4.4 Codes

- 13-stellige Codes „9991 00000 004 4“ (Konfigurationen, OBIS) bzw. „9992 …“ (Lokationsbündelstrukturen); die Leerzeichen dienen nur der Lesbarkeit (Fußnote 1).
- Prüfziffer: Modulo 10 mit Gewichten 2, 1, 2, … von rechts, Produkte ohne Quersumme – aus den Codes ermittelt (135 von 136 Codes der Konfigurationen), keine veröffentlichte Festlegung. Abweichung: **9991 00000 018 8** (Konfigurationen 2.3.1 und OBIS; gerechnet: 5).
- Artikelnummern 7+5+1-stellig („9990001 00005 3“), Artikel-ID „1-01-8-001“.

### 4.5 Befunde in den gültigen Codelisten

- Konfigurationen 1.4: Prüfziffer 9991 00000 018 8 (s. o.); „2829“ ohne Trennzeichen (S. 60); Messprodukt-Position-Codes in mehreren Tabellen 4.7.x (gewollt).
- OBIS 2.5c: im PDF fehlen Zeichen ohne Unicode-Zuordnung (Ligaturen): „Übermi lung“ (S. 27), „Aussp sung“ (S. 36) – im Textbestand des PDF nicht vorhanden, nur gezeichnet.
- Artikelnummern 5.6: Fußnote 14 wird nur im Fließtext verwendet.

### 4.6 Ältere Dokumente

- SLP-Codelisten Gas (2015): andere Vorlage, Tabellen ohne farbigen Kopf, mehrzeilige Zellen ohne Rahmen – gelesen, aber nicht geprüft. Die „Konsolidierte Lesefassung mit Fehlerkorrekturen“ (Stand 22.05.2015) hat einen anderen Titel als die Fassung vom 01.04.2015 und wird deshalb nicht als deren Nachfolger erkannt.

### 4.7 Verweise aus den AHB

Zehn der 18 gültigen AHB verweisen in 138 Bedingungen (142 Bezüge) auf eine Codeliste. Formen:

- Kapitel nach der Codeliste („Codeliste der Konfigurationen im Kapitel 4.1 „…““) oder davor („Kapitel 2.1 "…" der Codeliste der Konfigurationen“, „Kap. 5.1 des Dokumentes "Codeliste …"“); teils nur der Titel ohne Nummer (PRICAT [45], [46], [60]).
- Der Name meint manchmal ein Kapitel: „Codeliste der Gruppenartikel-ID und Artikel-ID“ = Artikelnummern Kap. 3, „Codeliste der Standard-Messprodukte Gas“ = Konfigurationen Kap. 3. Namen weichen leicht ab („Artikelnummer“, „OBIS Kennzahlen“, „… für den deutschen Energiemarkt“, „Codeliste OBIS“).
- Einschränkung über eine Spalte: „in der Spalte "Ebene" mit dem Wert "Messlokation"“, „in der Spalte MaBiS ein X haben“, „ein "X" in der Spalte "…"“, „sowohl in der Spalte … als auch in der Spalte … jeweils ein "X"“, Spaltengruppe und Unterspalte („"Produkt … bestellbar" mit einem "X" in der Spalte "NB"“), „mit einem Code befüllt“.
- Nicht aus der Codeliste allein entscheidbar: Bezug auf den Prüfidentifikator, auf ein anderes Segment („in derselben Zeile wie der Produkt-Code“), auf den Text der Spalte Erläuterung.
- **Prüfidentifikator in den Codelisten** – drei Formen: Buchstabenspalten mit Legende im Kapiteltext (Artikelnummern Kap. 2: „H: Prüfidentifikator 15002 (…), 31009 (…)“; je Buchstabe teils zwei Spalten GPKE/GeLi Gas; die Spalte MaBiS hat keinen Buchstaben); Prüfidentifikatoren in der Zelle (Konfigurationen Kap. 6: „Bestellbar …“ und „Nutzbar in den Anwendungsfällen der Ablehnung“); in der Zelle mit Zusatz (OBIS: „13009 und wenn BGM …“, „13018 13027 In 13025 nur für Zeiträume …“ – der Zusatz gehört zur unmittelbar davor stehenden Nummer). Alle Prüfidentifikatoren, die INVOIC [40]/[67], MSCONS [501], QUOTES [31] und UTILMD Strom [292] verwenden, kommen vor.
- OBIS 2.5c Kap. 3.2: „1-1:2:29.0“ (13003) mit Doppelpunkt statt Punkt – so gedruckt.
- OBIS-Kennzahlen enthalten Platzhalter (b = Kanal, e = Tarif), Artikel-ID teils Bildungsvorschriften („1-08-1-AGS-KG“, „Messprodukt-Code-01“).
- Befunde in den gültigen Fassungen: Kapitel 4.5 der Konfigurationen ist leer („Derzeit sind keine Messprodukte …“) – ORDERS [128], QUOTES [62], REQOTE [32] erlauben damit keinen Code; QUOTES [78] nennt Kapitel 4.6.2 „… aus SMWG“ statt „SMGW“.

## 5. Entscheidungsbaum-Diagramme (EBD)

Gemessen an „Entscheidungsbaum-Diagramme und Codelisten“ 4.3 FK 19.11.2026 (834 S., quer). Ein Dokument für alle Prozesse: 362 EBD, davon 243 mit Prüfschritt-Tabelle, 52 nur mit Text, 66 nur mit Codelisten; 2364 Prüfschritte; 123 Codelisten (99 verschiedene) mit 407 Einträgen.

### 5.1 Gliederung

- Kapitel nach Prozessen („6 GPKE“, „13 Abrechnung …“), fett, nummeriert, am linken Rand. Die Seiten des Inhaltsverzeichnisses zählen nicht zum Rumpf; alle 396 Einträge werden im Rumpf gefunden. Falsche Seitenzahl im Verzeichnis von 4.3: 6.8.2 (93 statt 92) und 14.4.1 (779 statt 777).
- EBD-Überschrift „6.2.1 E_0614_Kündigung prüfen“: Schlüssel `E_nnnn` (bei Codelisten `G_nnnn`, `S_nnnn`, `GS_nnnn`), meist mit „_“ vor dem Namen, teils mit Leerzeichen; lange Titel brechen in eine zweite Zeile um.
- Abschnitt zum Diagramm, fett, eingerückt (x0 ≈ 113 pt), ohne Nummer: „AD: Kündigung“, „SD: …“.
- Vor der Tabelle: Zellen „Prüfende Rolle: NB“ und teils „Kommentar aus AD: …“ (eigene kleine Tabellen über der EBD-Tabelle).
- „(Basiert auf EBD E_0401 …)“ in der Überschrift oder im Text: Varianten eines EBD.
- Codelisten stehen unter dem EBD, dessen Nummer sie als Präfix tragen (13.6.1 → 13.6.1.1 „G_0011_…“). Dieselbe Codeliste kommt unter mehreren EBD vor (G_0016 viermal) – in 4.3 inhaltlich gleich bis auf G_0083 (E_2014 mit „Unbekannte Marktlokation, Messlokation“, E_2016 nur „Unbekannte Messlokation“).
- Ohne Tabelle, Text und Codeliste: E_0452 (nur Überschrift, die Codeliste S_0109 folgt als 6.10.4). Zwei Schlüssel in einer Überschrift: „E_2007_… und E_2008_…“. G_0088: nur der Satz „Es ist die Codeliste G_0079 zu nutzen.“

### 5.2 Prüfschritt-Tabelle

- Spalten: Nr. | Prüfschritt | Prüfergebnis | Code | Hinweis. Kopf blaugrau wie in den Codelisten.
- Ein Prüfschritt hat meist zwei Zeilen (ja/nein), die Zellen Nr. und Prüfschritt sind über beide verbunden.
- Kopfzeile „Prüfende Rolle“: teils schmaler als die Tabelle (E_0622 S. 72: 5 pt) – der weiße Reststreifen ist keine Datenzelle; teils mit einer zweiten Zelle daneben („entspricht NB der Sparte Strom“, E_0443, E_3004).
- **Gegenprobe:** Jeder Antwortcode, der im PDF als einzelnes Wort in einer Tabelle des Eintrags steht, muss im Ergebnis stehen – sonst ist eine Tabelle nicht gelesen worden.
- Prüfergebnis: „ja → 20“, „nein“ (mit Code A01 … und Hinweis „Cluster: Ablehnung …“), „→ 110“ (ohne Bedingung), „ja → Ende“, „--“ mit Code.
- **Mehrere Ergebnisse in einer Zelle ohne Rahmen dazwischen** („ja → 150“ über „nein“): nach der Höhe der Textzeilen teilen; Code und Hinweis der gleichen Höhe zuordnen.
- **Gleiche Nummer, eigene Prüfschritte** („7*“ in E_0047 u. a.): eigene Zelle im Prüfschritt auf derselben Seite → eigener Schritt.
- **Seitenwechsel** mitten im Prüfschritt: auf der Folgeseite ohne Nr.; die Frage wird teils wiederholt (länger als auf der Vorseite) → ersetzt den Anfang. Steht auf der Folgeseite ein ja/nein, ist es ein eigenes Ergebnis; sonst setzt die Zeile den Hinweis fort.
- Kopflose Folgeseite mit anderer Spaltenaufteilung (E_0049): Kanten der eigenen Seite verwenden, wenn die Spaltenzahl stimmt.
- **Zwischentitel**: farbige Zeile über die ganze Breite („Je Marktlokation …“, E_0594) – gehört nicht zum Kopf.
- **Farbige Nr.** (E_0406/E_0407 Netznutzungsrechnung, Legende im Text): grau = Kopfebene, grün = Positionsebene, gelb = Summenebene. Farbige Datenzellen sind kein Kopf: Kopf ist nur, was farbig über der ersten weißen Zelle liegt.
- **Rücksprünge** (Folge kleiner als die eigene Nr.): 58, alle gewollt (Schleife je Position, Zeitraum oder Lokation).
- **Ende ohne Code**: 93 Ergebnisse ohne Folgeschritt, Code und Verweis – das Ergebnis ist eine Zustimmung ohne Antwortcode oder ein Hinweis („Aufnahme in …“).
- Verweise auf andere EBD im Hinweis („EBD E_0621_Prüfen, ob …“) – der Unterstrich folgt direkt auf die Nummer.
- Weitere Tabellen (Beispiele, Legenden) unter einem EBD: getrennt aufbewahren.

### 5.3 Codelisten-Tabellen

- Spalten: Code | Name/Beschreibung | Nutzung (je Codeliste leicht verschieden). Eine Zeile mit Nutzung ist ein eigener Eintrag, auch auf einer Folgeseite ohne Code-Spalte.

### 5.4 Abgleich

- Alle 239 EBD und 98 Codelisten, auf die die 18 gültigen AHB verweisen, sind im Dokument vorhanden.

## 6. Weitere Dokumente

### 6.1 Allgemeine Festlegungen – übergreifende Bedingungen (Kap. 3.8)

- Tabelle im **Querformat** über S. 40–45 (6.1d): Spalten **Bezeichnung** (92 pt) | **Darstellung** (224) | **Bedingungen** (374) | **Einfache Übersetzung** (551).
- Kopf auf jeder Seite wiederholt: „Bezeichnung für überge-|ordnete Bedingung“, darunter zwei Unterzeilen „Diese Beschreibung ist für die Befüllung und Prüfung (AHB-Prüfung) … verbindlich.“ / „Diese ist lediglich als unverbindliche Hilfe …“ (fehlen auf Folgeseiten teilweise).
- Eintrag beginnt mit „Bedingung [UBn]“ in der Spalte Bezeichnung; die Darstellung ist ein Ausdruck wie im AHB, die Spalte Bedingungen definiert die darin verwendeten Bedingungen ([490]–[493], [931]–[935]) mit Aufzählungen („›“).
- **Fußnote** je Seite: Ziffer in 8 pt ganz links, Text in 12 pt quer über die Spalten → beendet die Tabelle der Seite.
- Text in 11–12 pt; Fußzeile 7 pt.
- [UB1] Beginn/Ende eines Tages (Strom), [UB2] Gas-Tag 06:00 Uhr, [UB3] je nach Sparte des Empfängers ([492] Strom, [493] Gas).

### 6.2 Anwendungsübersicht der Prüfidentifikatoren (PID-Übersicht)

Gemessen an PID 4.0 Fehlerkorrektur, Stand 19.11.2026 (83 Seiten).

- **Seitenformate:** S. 1–7 Hochformat (Titel, Inhalt, Einleitung), S. 8–78 **A3 quer** (Tabelle 1), S. 79–82 Hochformat (Tabellen 2–4), S. 83 A4 quer (Änderungshistorie).
- **Seitentitel** in den obersten 40 pt: „Anwendungsübersicht der Prüfidentifikatoren“ + Tabellenname – daran wird die Tabelle der Seite erkannt.
- **Tabelle 1 „Prüfidentifikator zu Prozessschritt“** (S. 8–78): Kopf auf jeder Seite gleich, 23 Spalten. Kanten relativ zu „Lfd.“ (x 16): AHB 27, Beschreibung 110, Prüfi 234, Reaktion auf 266, Prozessbeschreibung 298, Kapitel 358, Sequenzdiagramm 407, Prozessschritt 507, Aktion 546, Von 637, An 713, Zuordnung Objekt 790, Zuordnung Geschäftsvorfall 848, Erweiterte Zuordnung 907, Objekteigenschaft 937, Stelle der Zuordnungsprüfung 967, Sparte Strom 996, Sparte Gas 1020, Übertragungsweg 1034, API-Kennung 1065, Code 1106, Fußnote 1144.
  - Text 7,2 pt, Rumpf 105–810 pt; Fußzeile 5,2 pt ab 814 pt.
  - Eine Zeile beginnt mit der Lfd. Nr. in der ersten Spalte; Folgezeilen haben dort nichts.
  - Leere Zelle = „--“. Sparten als „X“.
  - Spalte **Code** trägt EBD-Code und Codeliste zusammen („E_3002 G_0067“).
  - Bei API-Webdiensten steht statt des Prüfi „--“, die Beschreibung ist ein Pfad („/maloId/…“).
- **Tabelle 2 „Tupel-Übersicht“** (S. 79–80): Kennung (ZG-Tn, ZO-Tn, ZO-Fn), Segmentangabe und Bezeichnung zeilenweise, Tupel, Nachrichtentyp.
- **Tabelle 3 „Objekteigenschaften“** (S. 81): OE-nn, Identifikator, Beschreibung, Segment (zeilenweise).
- **Tabelle 4 „Erweiterte Zuordnungslogik“** (S. 82): EZ-nn, Logik zeilenweise mit Pfeilnotation, Voraussetzungen „[n] Text“. Darunter die **Legende** (->, -->, **), die die Tabelle beendet.
- **Kopfende:** Die erste Datenzeile liegt teils dicht unter dem Kopf; der Kopf endet daher vor der ersten Zeile, die mit einem Zeilenbeginn (Lfd. Nr. bzw. Kennung) an der Kante der ersten Spalte anfängt.

Leseregeln, die hier nötig wurden:

- **Zellen ohne Abstand:** Text zweier Nachbarspalten stößt aneinander und wird von pdfplumber zu einem Wort („Aktivierung“ + „BIKO“, „Messlokation)“ + „am“, „Negative“ + „--“). Die Wörter tragen ihre Einzelzeichen; der PID-Leser trennt sie an den Spaltenkanten.
- **Wechselnde Teilschrift im Wort:** „Überfü“ + „hrungszeitreihe“ (zwei Teilschriften derselben Calibri) – die Teile liegen in der Zeichenreihenfolge bis zu 13 Wörter auseinander. Der PID-Leser fügt aneinanderstoßende Wörter **innerhalb einer Zelle** zusammen; seitenweit wäre das falsch (UTILMD-AHB Gas S. 141: zwei Prüfi-Spaltenköpfe „Abhängigkeit“ stoßen aneinander).
- **Umbruch ohne Trennstrich** in schmalen Spalten („Kommunikationspr|ozesse“, „/steuerbe|fehl/konfi|guration/“, Pfad vor „/“): „mitten in der Zeile“ zählt je Zelle, nicht je Seitenzeile.

Befunde in PID 4.0 (Stand 19.11.2026):

- Tupel **ZG-T33** wird in Tabelle 1 verwendet (Lfd. Nr. 9290–9380, Prüfi 21037/21038), steht aber nicht in der Tupel-Übersicht.
- S. 68, Spalte Code: bei Lfd. Nr. 37110 und 37120 ist die zweite Zeile (Codeliste) abgeschnitten; „G_0068“ ist über das „--“ von Lfd. Nr. 37140 gedruckt. Der Leser gibt wieder, was gedruckt ist, und meldet die Stelle als `ueberdruckt`.
- Zwei Prüfis (70095, 70096, SSQNOT „zur Übermittlung von Mehr-/Mindermengen“) haben kein BDEW-AHB: SSQNOT ist ein Nachrichtenformat des DVGW auf Basis ORDRSP (Dokumente beim DVGW Service & Consult, Datenaustausch Gas). Alle 481 Prüfis der 18 AHB stehen in der PID-Übersicht.

### 6.3 Weitere

*folgt* (Gruppierungen …)

---

## Anhang A: Messwerte MIG (gültige Fassungen)

| Dokument | Seiten | Segmente (Struktur = Layout) | Gruppenzeilen | Nr-Start | Ligaturen |
|---|---|---|---|---|---|
| UTILMD Strom S2.2 FK 19.11.2026 | 538 | 491 | 258 | 00003 UNH | 0 |
| UTILMD Gas G1.2 FK 19.11.2026 | 165 | 145 | 70 | 00003 UNH | 0 |
| MSCONS 2.5 | 51 | 39 | 13 | 00002 UNB | 0 |
| APERAK 2.2 | 27 | 20 | 10 | 00001 UNH | 0 |
| CONTRL 2.0b außerord. 11.12.2025 | 17 | 6 | 2 | 00001 UNH | 67 |
| PARTIN 1.1 | 64 | 57 | 34 | 00001 UNH | 0 |
| UTILTS 1.1e FK 13.12.2024 | 75 | 67 | 26 | 00001 UNH | 0 |
| IFTSTA 2.1 | 144 | 133 | 51 | 00001 UNH | 0 |
| INSRPT 1.1a außerord. 26.07.2024 | 31 | 26 | 11 | 00001 UNH | 0 |
| ORDCHG 1.2 | 15 | 10 | 5 | 00001 UNH | 0 |
| ORDERS 1.4c | 144 | 127 | 68 | 00001 UNH | 7 |
| ORDRSP 1.4c | 42 | 32 | 12 | 00001 UNH | 8 |
| QUOTES 1.3c FK 19.11.2026 | 110 | 100 | 40 | 00001 UNH | 0 |
| REQOTE 1.3c | 60 | 52 | 26 | 00001 UNH | 187 |
| COMDIS 1.0g | 21 | 15 | 4 | 00001 UNH | 46 |
| INVOIC 2.8e | 74 | 61 | 30 | 00003 UNH | 210 |
| PRICAT 2.1 | 31 | 24 | 12 | 00001 UNH | 0 |
| REMADV 2.9e | 35 | 26 | 8 | 00003 UNH | 70 |

In allen 18: Spaltenlage gleich (±1 pt), rechte Code-Kante 354/355 pt, dieselben fünf Schriften.

## Anhang B: Messwerte AHB (gültige Fassungen)

| Dokument | Seiten | davon quer | Tabellenseiten | erkannte Prüfis | Prüfi-Spalten je Tabelle | Ligaturen |
|---|---|---|---|---|---|---|
| UTILMD Strom 2.2 FK 19.11.2026 | 949 | 121 | 823 | 189 | 1–6 | 72 |
| UTILMD Gas 1.2 FK 19.11.2026 | 296 | 14 | 270 | 89 | 1–6 | 0 |
| MSCONS 3.2 FK 19.11.2026 | 153 | 14 | 91 | 25 | 1–3 | 37 |
| ORDERS 1.1b FK 19.11.2026 | 133 | 5 | 118 | 44 | 1, 2, 3, 5 | 14 |
| PARTIN 1.1 | 88 | 10 | 75 | 14 | 1, 3 | 12 |
| INVOIC 1.0b | 83 | 25 | 48 | 11 | 1, 4 | 0 |
| IFTSTA 2.1 | 76 | 5 | 64 | 32 | 1, 2, 3, 5 | 0 |
| ORDRSP 1.1b | 74 | 3 | 65 | 39 | 1, 2, 4 | 0 |
| APERAK 1.1 | 55 | 7 | – | (keine Prüfi-Zeile) | 2 | 15 |
| UTILTS 1.1 | 48 | 9 | 26 | 8 | 2, 3 | 6 |
| QUOTES 1.1a FK 19.11.2026 | 42 | 2 | 35 | 5 | 1 | 0 |
| REQOTE 1.2 FK 29.06.2026 | 31 | 1 | 26 | 5 | 1 | 0 |
| CONTRL 1.0 außerord. 11.12.2025 | 30 | 1 | – | (Zeile leer) | 3 | 2 |
| PRICAT 2.1 | 27 | 7 | 13 | 3 | 1, 2 | 5 |
| REMADV 1.0a | 27 | 2 | 18 | 4 | 2 | 0 |
| INSRPT 1.1g außerord. 11.12.2025 | 24 | 3 | 16 | 8 | 2, 4 | 0 |
| COMDIS 1.0h | 12 | 2 | 5 | 2 | 2 | 0 |
| ORDCHG 1.1 | 10 | 1 | 4 | 3 | 1, 2 | 0 |

Zusammen rund 481 Prüfidentifikatoren (gezählt über die Zeile „Prüfidentifikator“; Abgleich mit der PID-Übersicht steht aus).
