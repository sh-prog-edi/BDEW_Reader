"""Änderungshistorie eines BDEW-Dokuments lesen (Änd-ID, Ort, Bisher, Neu, Grund, Status).

Die Tabelle steht am Ende jedes Dokuments und reicht bis zur letzten Seite. Besonderheiten:

- Der Kopf fehlt auf manchen Folgeseiten (UTILMD Gas 1.1 S. 313); dort gelten die Spalten der Vorseite.
- Läuft ein Eintrag über den Seitenwechsel, beginnt die Folgeseite mit einer Zeile ohne Änd-ID.
- „Änderungen“ ist in „Bisher“ und „Neu“ geteilt; die Codeliste der Standardlastprofile nummeriert mit
  „Ä001“ unter „Lfd. Nr.“ statt mit einer Änd-ID.
- In MIG steht „Änderungshistorie“ als Überschrift auf jeder Seite der Tabelle.
"""

from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

from bdew_reader.kern import Seite, Wort, lies_seiten, teile_an_kanten
from bdew_reader.kern.raster import Raster, in_zelle, raster_der_seite
from bdew_reader.kern.tabelle import text_mit_verweisen
from bdew_reader.kern.umbruch import Wortschatz, verbinde_zeile

SCHEMA = "bdew-reader/historie/1"
FELDER = ("id", "ort", "bisher", "neu", "grund", "status")
_KOPF_ID = re.compile(r"(?:Änd-?\s*ID|Lfd\.\s*Nr\.)[\s.]*$")      # PRICAT AHB 2.1: „Änd-ID ....“
_KOPF = {"Ort": "ort", "Bisher": "bisher", "Neu": "neu", "Grund der Anpassung": "grund", "Status": "status"}
_ID = re.compile(r"\d{4,6}|Ä\d+")
KANTE = 6.0              # pt: Spaltenkanten der Folgeseiten weichen höchstens so weit ab
KOPFHOEHE = 30.0         # pt: „Bisher“ und „Neu“ stehen höchstens so weit unter „Änd-ID“


def ist_historie(text: str) -> bool:
    """Seite mit dem Tabellenkopf der Änderungshistorie (Text der Seite ohne Lageangaben).
    Einen Trennstrich am Zeilenende („Änd-|ID“) liefert pdfium als Steuerzeichen."""
    return ("Grund der Anpassung" in re.sub(r"\s+", " ", text) and "Status" in text
            and bool(re.search(r"Änd[^\w\s]|Lfd\.", text)))


def erste_seite(pfad: str | Path) -> tuple[int | None, int]:
    """(erste Seite der Änderungshistorie oder None, Seitenzahl). Nur der Text wird gelesen – das Seitenmodell
    aller 1.000 Seiten eines UTILMD-AHB dauerte Minuten."""
    import pypdfium2                                  # Abhängigkeit von pdfplumber

    pdf = pypdfium2.PdfDocument(str(pfad))
    try:
        for i in range(len(pdf)):
            if ist_historie(pdf[i].get_textpage().get_text_bounded()):
                return i + 1, len(pdf)
        return None, len(pdf)
    finally:
        pdf.close()


def verbinde_satzzeichen(woerter: list[Wort]) -> list[Wort]:
    """Punkt in anderer Schriftgröße mitten im Wort: „4“ „.“ „8“ → „4.8“ (ORDRSP AHB 1.1b S. 73)."""
    rest = list(woerter)
    for p in [w for w in woerter if w.text in {".", ",", ":"}]:
        def daneben(w: Wort, p: Wort = p) -> bool:
            return w is not p and w.oben < p.unten and w.unten > p.oben and w.text not in {".", ",", ":"}
        links = next((w for w in rest if daneben(w) and abs(w.x1 - p.x0) < 1), None)
        rechts = next((w for w in rest if daneben(w) and abs(w.x0 - p.x1) < 1), None)
        if links and rechts:
            # Punkt in Lage und Größe des Worts, sonst gälten die Ziffern daneben als Hochzahlen
            punkt = tuple((c[0], c[1], c[2], links.oben, links.groesse) for c in p.zeichen)
            rest[rest.index(links)] = replace(links, text=links.text + p.text + rechts.text, x1=rechts.x1,
                                              zeichen=links.zeichen + punkt + rechts.zeichen)
            rest.remove(p)
            rest.remove(rechts)
    return rest


class Historienleser:
    def __init__(self, wortschatz: Wortschatz | None = None) -> None:
        self.wortschatz = wortschatz
        self.eintraege: list[dict] = []
        self.befunde: list[str] = []
        self.hinweise: list[str] = []               # Eigenheiten des Dokuments, kein Lesefehler
        self.kanten: list[float] = []               # linke Kante je Spalte, dazu die rechte der letzten

    def _text(self, woerter: list[Wort]) -> str:
        return text_mit_verweisen(woerter, self.wortschatz)[0]

    def _kopf(self, r: Raster, woerter: list[Wort], seite: int) -> float | None:
        """Spalten aus dem Tabellenkopf; Unterkante des Kopfs oder None (Folgeseite ohne Kopf)."""
        texte = [(z, self._text([w for w in woerter if in_zelle(w, z)])) for z in r.zellen]
        erste = next((z for z, t in texte if _KOPF_ID.match(t)), None)
        if erste is None:
            return None
        lage = {_KOPF[t]: z for z, t in texte if t in _KOPF and erste.oben - 1 <= z.oben < erste.unten + KOPFHOEHE}
        if len(lage) == len(_KOPF):
            self.kanten = [erste.x0, *(lage[f].x0 for f in FELDER[1:]), lage["status"].x1]
        elif not self.kanten:
            self.befunde.append(f"S. {seite}: Tabellenkopf unvollständig, gefunden: {', '.join(sorted(lage)) or 'nichts'}")
        return max([erste.unten, *(z.unten for f, z in lage.items() if f in ("bisher", "neu"))])

    def nimm(self, seite: Seite) -> None:
        for r in raster_der_seite(seite):
            woerter = verbinde_satzzeichen([w for w in seite.woerter if in_zelle(w, r)])
            unten = self._kopf(r, woerter, seite.nummer)
            if not self.kanten:
                continue
            k = self.kanten
            zeilen = [z for z in r.zellen if abs(z.x0 - k[0]) < KANTE and abs(z.x1 - k[1]) < KANTE
                      and (unten is None or z.oben >= unten - 2)]
            woerter = [t for w in woerter for t in teile_an_kanten(w, k[1:-1])]
            for z in sorted(zeilen, key=lambda z: z.oben):
                in_zeile = [w for w in woerter if z.oben <= (w.oben + w.unten) / 2 <= z.unten]
                werte = [self._text([w for w in in_zeile if self._spalte(w) == i]) for i in range(len(FELDER))]
                self._zeile(werte, seite.nummer)

    def _spalte(self, w: Wort) -> int:
        return max((i for i in range(len(FELDER)) if w.x0 + 1 >= self.kanten[i] - 2), default=0)

    def _zeile(self, werte: list[str], seite: int) -> None:
        if not any(werte) or _KOPF_ID.match(werte[0]):
            return
        # Ohne Änd-ID: Fortsetzung nach dem Seitenwechsel; als erste Zeile der Tabelle ein Eintrag, dem das
        # Dokument keine Änd-ID gibt (UTILMD MIG Gas 1.1 S. 168)
        if werte[0] or not self.eintraege:
            self.eintraege.append({**dict(zip(FELDER, werte)), "seite": seite})
            if not werte[0]:
                self.hinweise.append(f"S. {seite}: Eintrag ohne Änd-ID")
            elif not _ID.fullmatch(werte[0]):
                self.befunde.append(f"S. {seite}: Änd-ID {werte[0]!r} ungewöhnlich")
            return
        e = self.eintraege[-1]
        for feld, text in zip(FELDER, werte):
            if text:
                e[feld] = verbinde_zeile(e[feld], text, self.wortschatz) if e[feld] else text


def lies_historie(pfad: str | Path) -> dict:
    """{"schema", "dokument", "eintraege": [{id, ort, bisher, neu, grund, status, seite}], "pruefung"}"""
    beginn, seiten = erste_seite(pfad)
    blaetter = list(lies_seiten(pfad, range(beginn, seiten + 1))) if beginn else []
    leser = Historienleser(Wortschatz(blaetter))
    for s in blaetter:
        leser.nimm(s)
    befunde = leser.befunde
    if beginn is None:
        befunde.append("keine Änderungshistorie gefunden")
    elif not leser.eintraege:
        befunde.append(f"S. {beginn}: Änderungshistorie ohne Einträge gelesen")
    befunde += [f"S. {e['seite']}: Änd-ID {e['id']} ohne Status" for e in leser.eintraege if not e["status"]]
    return {"schema": SCHEMA, "dokument": {"datei": Path(pfad).name, "seiten": seiten, "beginn": beginn},
            "eintraege": leser.eintraege, "pruefung": {"befunde": befunde, "hinweise": leser.hinweise, "in_ordnung": not befunde}}
