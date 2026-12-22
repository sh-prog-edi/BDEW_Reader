"""Verknüpfung AHB ↔ MIG über die Nr.

Arbeitet auf den JSON-Ausgaben der Leser (``bdew-reader/ahb/…``, ``bdew-reader/mig/…``).
Zuordnung: gleiches Format, Version des MIG = „Stand MIG“ des AHB (bei UTILMD mit
Sparte, z. B. „S2.2“). Fehlt „Stand MIG“ und gibt es genau ein MIG des Formats, wird
dieses genommen (Hinweis).

Prüfungen je Zeile eines Anwendungsfalls:

- Segmentgruppe: Gruppe existiert im MIG.
- Segment: Nr existiert im MIG, Segmentkennung und Gruppe stimmen.
- Datenelement / Code: DE existiert im Segment der Nr, Code steht beim DE im MIG.
- Status (Allgemeine Festlegungen 6.2, Vererbung MIG → AHB):
  - BDEW-Status N (nicht benutzt) → im AHB nicht verwendbar;
  - Segment mit BDEW-Status M oder R → AHB-Status Muss;
  - Datenelement mit BDEW-Status M oder R → Operand X (nicht M, S, K).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

SCHEMA = "bdew-reader/verknuepfung-ahb-mig/1"


# --- MIG-Index -------------------------------------------------------------

@dataclass
class MigSegment:
    nr: str
    bez: str
    gruppe: str
    status: str
    elemente: dict[str, list[dict]] = field(default_factory=dict)   # DE → Vorkommen


def _elemente(liste: list[dict]):
    for e in liste:
        yield e
        yield from _elemente(e.get("komponenten", []))


class MigIndex:
    def __init__(self, mig: dict) -> None:
        self.dokument = mig["dokument"]
        self.segmente: dict[str, MigSegment] = {}
        self.gruppen: set[str] = set()
        for s in mig["segmente"]:
            seg = MigSegment(nr=s["nr"], bez=s["bez"], gruppe=s.get("gruppe") or "", status=s["status_bdew"])
            for e in _elemente(s.get("elemente", [])):
                seg.elemente.setdefault(e["bez"], []).append(e)
            self.segmente[s["nr"]] = seg
            for g in s.get("pfad") or []:
                self.gruppen.add(g)
            if seg.gruppe:
                self.gruppen.add(seg.gruppe)


# --- Zuordnung AHB → MIG ---------------------------------------------------

def _stand(ahb: dict) -> str:
    """„Stand MIG“ ohne vorangestelltes Format („COMDIS 1.0g“ → „1.0g“)."""
    stand = ahb["dokument"].get("stand_mig", "").strip()
    fmt = ahb["dokument"].get("format", "")
    if stand.upper().startswith(fmt + " "):
        stand = stand[len(fmt) + 1:]
    return stand


def ordne_mig_zu(ahb: dict, migs: list[dict]) -> tuple[dict | None, str]:
    """(MIG, Art der Zuordnung) – Art: „Stand MIG“, „einziges MIG des Formats“ oder Fehlertext."""
    fmt = ahb["dokument"].get("format", "")
    kandidaten = [m for m in migs if m["dokument"].get("format") == fmt]
    stand = _stand(ahb)
    if stand:
        treffer = [m for m in kandidaten if m["dokument"].get("version") == stand]
        if len(treffer) == 1:
            return treffer[0], "Stand MIG"
        if len(treffer) > 1:
            # mehrere Fassungen derselben Version: die aktuellste (Datum am Ende des Dateinamens)
            treffer.sort(key=lambda m: re.findall(r"(\d{8})", m["dokument"].get("datei", ""))[-1:] or [""])
            return treffer[-1], f"Stand MIG, aktuellste von {len(treffer)} Fassungen"
        return None, f"kein MIG {fmt} {stand}"
    if len(kandidaten) == 1:
        return kandidaten[0], "einziges MIG des Formats (Stand MIG fehlt im AHB)"
    return None, f"Stand MIG fehlt, {len(kandidaten)} MIG {fmt}"


# --- Prüfung ---------------------------------------------------------------

_BEDINGUNG = re.compile(r"\[")


class _Befunde:
    def __init__(self) -> None:
        self._liste: dict[tuple, dict] = {}

    def melde(self, art: str, zeile: dict, fall: str, text: str, **mehr) -> None:
        schluessel = (art, zeile.get("nr", ""), zeile.get("de", ""), zeile.get("code", ""),
                      zeile.get("gruppe", ""), text)
        b = self._liste.get(schluessel)
        if b is None:
            b = self._liste[schluessel] = {
                "art": art, "nr": zeile.get("nr", ""), "segment": zeile.get("segment", ""),
                "gruppe": zeile.get("gruppe", ""), "de": zeile.get("de", ""), "code": zeile.get("code", ""),
                "text": text, "anwendungsfaelle": [], "seiten": [], **mehr}
        if fall not in b["anwendungsfaelle"]:
            b["anwendungsfaelle"].append(fall)
        if zeile["seite"] not in b["seiten"]:
            b["seiten"].append(zeile["seite"])

    def liste(self) -> list[dict]:
        return sorted(self._liste.values(), key=lambda b: (b["art"], b["nr"], b["de"], b["code"]))


def _status_werte(zeile: dict) -> list[tuple[str, bool]]:
    """[(Status/Operand, mit Bedingung)] einer Zeile."""
    st = zeile.get("status")
    if not st:
        return []
    return [(t.get("status", ""), "ausdruck" in t) for t in st.get("teile", [])]


def verknuepfe(ahb: dict, mig: dict) -> dict:
    idx = MigIndex(mig)
    befunde = _Befunde()
    zaehlung = {"segmentgruppen": 0, "segmente": 0, "datenelemente": 0, "codes": 0}
    genutzt: dict[str, set[str]] = {}            # Nr → genutzte DE

    for fall in ahb["anwendungsfaelle"]:
        name = fall.get("pruefi") or fall["name"]
        for z in fall["zeilen"]:
            art = z["art"]
            if art == "abschnitt":
                continue
            werte = _status_werte(z)
            if art == "segmentgruppe":
                if not werte:
                    continue
                zaehlung["segmentgruppen"] += 1
                if z.get("gruppe") and z["gruppe"] not in idx.gruppen:
                    befunde.melde("gruppe_fehlt_im_mig", z, name, f"Segmentgruppe {z['gruppe']} nicht im MIG")
                continue

            nr = z.get("nr", "")
            seg = idx.segmente.get(nr)
            if art == "segment":
                zaehlung["segmente"] += 1
            if seg is None:
                befunde.melde("nr_fehlt_im_mig", z, name, f"Nr {nr or '(leer)'} nicht im MIG")
                continue
            genutzt.setdefault(nr, set())

            if art == "segment":
                if z.get("segment") and z["segment"] != seg.bez:
                    befunde.melde("segment_anders", z, name,
                                  f"Segment {z['segment']} im AHB, {seg.bez} im MIG")
                if (z.get("gruppe") or "") != seg.gruppe:
                    befunde.melde("gruppe_anders", z, name,
                                  f"Gruppe {z.get('gruppe') or '–'} im AHB, {seg.gruppe or '–'} im MIG")
                if seg.status == "N" and werte:
                    befunde.melde("status_n_genutzt", z, name, "Segment im MIG nicht benutzt (N), im AHB verwendet")
                elif seg.status in ("M", "R"):
                    for wert, _ in werte:
                        if wert and wert != "Muss":
                            befunde.melde("status_unpassend", z, name,
                                          f"Segment BDEW-Status {seg.status} → Muss erwartet, AHB: {wert}",
                                          mig_status=seg.status)
                continue

            # Datenelement- und Codezeilen
            de = z.get("de", "")
            vorkommen = seg.elemente.get(de)
            if art == "datenelement":
                zaehlung["datenelemente"] += 1
            if z.get("code"):
                zaehlung["codes"] += 1
            if not vorkommen:
                befunde.melde("de_fehlt_im_mig", z, name, f"DE {de} nicht im Segment {seg.bez} (Nr {nr})")
                continue
            genutzt[nr].add(de)
            if z.get("code"):
                codes = {c["code"] for e in vorkommen for c in e.get("codes", [])}
                if z["code"] not in codes:
                    text = (f"Code {z['code']} nicht beim DE {de} im MIG" if codes
                            else f"Code {z['code']}: DE {de} hat im MIG keine Codeliste")
                    befunde.melde("code_fehlt_im_mig", z, name, text)
            stati = {e["status_bdew"] for e in vorkommen}
            if werte and stati == {"N"}:
                befunde.melde("status_n_genutzt", z, name, f"DE {de} im MIG nicht benutzt (N), im AHB verwendet")
            elif art == "datenelement" and not z.get("code") and stati and stati <= {"M", "R"}:
                # (trägt die Zeile schon einen Code, gilt der Operand dem Code)
                for wert, _ in werte:
                    if wert in ("M", "S", "K"):
                        befunde.melde("status_unpassend", z, name,
                                      f"DE {de} BDEW-Status {'/'.join(sorted(stati))} → Operand X erwartet, AHB: {wert}",
                                      mig_status="/".join(sorted(stati)))

    nicht_genutzt = sorted(nr for nr, s in idx.segmente.items() if nr not in genutzt and s.status != "N")
    liste = befunde.liste()
    arten: dict[str, int] = {}
    for b in liste:
        arten[b["art"]] = arten.get(b["art"], 0) + 1
    fehler = {"nr_fehlt_im_mig", "segment_anders", "de_fehlt_im_mig", "gruppe_fehlt_im_mig"}
    return {
        "schema": SCHEMA,
        "ahb": {k: ahb["dokument"].get(k, "") for k in ("datei", "format", "version", "stand_mig")},
        "mig": {k: mig["dokument"].get(k, "") for k in ("datei", "format", "version")},
        "zaehlung": zaehlung,
        "befunde_je_art": arten,
        "befunde": liste,
        "mig_segmente_ohne_anwendungsfall": nicht_genutzt,
        "in_ordnung": not any(b["art"] in fehler for b in liste),
    }


# --- Übergreifende Bedingungen ---------------------------------------------

def _norm(text: str) -> str:
    return re.sub(r"[\s\-]", "", text).lower()


def pruefe_ub(ahb: dict, ub: dict) -> dict:
    """Jede im AHB verwendete [UBn] ist definiert; Formatbedingungen (900–999), die das AHB
    selbst definiert, haben denselben Text wie in den Allgemeinen Festlegungen (ihre Nummer
    gilt über alle Nachrichtentypen, AF 6.4)."""
    definiert = {e["nr"]: e for e in ub["ub_bedingungen"]}
    befunde: list[str] = []
    verwendet = [v["nr"] for v in ahb.get("verweise_allgemeine_festlegungen", [])]
    for nr in verwendet:
        if nr not in definiert:
            befunde.append(f"[{nr}] verwendet, aber in den Allgemeinen Festlegungen nicht definiert")
    katalog = {b["nr"]: b["text"] for b in ahb.get("bedingungen", [])}
    texte = {b["nr"]: b["text"] for e in ub["ub_bedingungen"] for b in e["bedingungen"]}
    hinweise = []
    for nr, text in sorted(texte.items()):
        if 900 <= nr <= 999 and nr in katalog and _norm(katalog[nr]) != _norm(text):
            hinweise.append(f"[{nr}] AHB: „{katalog[nr]}“ – AF: „{text}“")
    return {"verwendet": verwendet, "befunde": befunde, "formattexte_anders": hinweise,
            "in_ordnung": not befunde}
