"""Segmentlayout des MIG lesen.

Aufbau je Segment (siehe docs/PDF_AUFBAU.md, Kap. 2.5):
    [Gruppenzeile]  Zähler SGn St MaxWdh St MaxWdh Ebene Name
    Segmentkopf     Zähler Nr [Bez] St MaxWdh St MaxWdh Ebene Name   (Bez steht oft ca. 5 pt höher)
    Elementtabelle  Bez | Name | St | Format | St | Format | Anwendung/Bemerkung
    Bemerkung:      Fließtext
    Beispiel:       Courier New
Die Spalten der Elementtabelle liegen in allen gültigen MIG an denselben Stellen.
In den Allgemeinen Festlegungen (Service-Segmente UNA/UNB/UNZ) ist die Tabelle um
ca. 13 pt nach rechts versetzt; der Versatz wird je Tabellenkopf bestimmt.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from bdew_reader.kern import Seite, Wort, verbinde, zeilen, zeilentext

from .modell import Code, Element, Segment

# Spaltengrenzen der Elementtabelle (pt), gemessen an allen 18 gültigen MIG.
# Bezug: Spalte „Bez“ des Tabellenkopfs bei 60 pt; abweichende Lage → Versatz.
BEZ_REFERENZ = 60.0
SP_NAME = 90.0
SP_ST_STD = 209.0
SP_FORMAT_STD = 221.0
SP_ST_BDEW = 262.0
SP_FORMAT_BDEW = 276.0
SP_ANWENDUNG = 315.0
NAME_RAND = 8.0             # Name reicht bis an den Spaltenrand → Silbentrennung möglich
KOMPONENTE_AB = 62.5        # Bez ab hier eingerückt: Datenelement innerhalb einer Gruppe
CODE_KANTE = (349.0, 358.0)  # rechte Kante der Codes
CODE_TEXT_AB = 358.0         # Codename/-beschreibung beginnen hier

_ZAEHLER = re.compile(r"^\d{4}$")
_NR = re.compile(r"^\d{1,5}$")       # MIG fünfstellig; Allgemeine Festlegungen: „1“, „2“, „1141“
_GRUPPE = re.compile(r"^SG\d+$")
_SEGTAG = re.compile(r"^[A-Z]{3}$")
_DEG = re.compile(r"^[CS]\d{3}$")
_DE = re.compile(r"^(?:\d{4}|UNA\d)$")
_STATUS = re.compile(r"^[MCRODN]$")
_ZAHL = re.compile(r"^\d+$")
_EDIFACT_BSP = re.compile(r"^(?:[A-Z]{3}\+|UNA:)")
# Zeile beginnt mit einem Etikett für ein Datenelement / eine Gruppe → neuer Absatz in der Bemerkung
_ETIKETT = re.compile(r"^(?:(?:Erstes|Zweites|Drittes|Viertes|Fünftes)\s+)?(?:DE\s?\d{4}|[CS]\d{3})\s*:")

KOPF_ENDE = 100.0           # Seitenkopf (Dokumentname, „Segmentlayout“)
KOPF_LINKS = 100.0          # Zähler in Gruppenzeile/Segmentkopf beginnt links davon (MIG 66, AF 86)
ABSATZ_ABSTAND = 14.0       # Zeilenabstand im Fließtext ca. 11 pt, Absatz ca. 22 pt


def ist_layoutseite(seite: Seite) -> bool:
    return any(w.text == "Segmentlayout" and w.fett and w.oben < KOPF_ENDE for w in seite.woerter)


def ist_aenderungshistorie(seite: Seite) -> bool:
    return any(w.text == "Änderungshistorie" and w.fett and w.oben < KOPF_ENDE for w in seite.woerter)


@dataclass
class _Zustand:
    segment: Segment | None = None
    modus: str = ""                  # "", "tabelle", "bemerkung", "beispiel"
    element: Element | None = None   # zuletzt begonnenes Datenelement bzw. Gruppe
    gruppe: Element | None = None    # offene Datenelementgruppe
    code: Code | None = None
    code_beschreibung_begonnen: bool = False
    code_zeile_davor: bool = False   # vorige Zeile begann einen Code (für umbrochene Codes)
    gruppe_kennung: str | None = None
    gruppe_zaehler: str | None = None
    bez_vorgemerkt: str | None = None
    zuletzt_kopf: str = ""           # "gruppe" | "segment": für mehrzeilige Namen
    pos_element: int = 0
    pos_komponente: int = 0
    letzte_oben: float = 0.0         # Oberkante der letzten Textzeile (Absatzerkennung)
    name_rechts: float = 0.0         # rechte Kante des letzten Namensworts (Silbentrennung ohne Bindestrich)
    versatz: float = 0.0             # Lage der Tabelle gegenüber BEZ_REFERENZ


def lies_layout(seiten: list[Seite]) -> tuple[list[Segment], list[str]]:
    segmente: list[Segment] = []
    warnungen: list[str] = []
    z = _Zustand()

    for seite in seiten:
        for zeile in zeilen(seite.woerter):
            if zeile[0].oben < KOPF_ENDE:
                continue
            if zeile[0].oben >= seite.hoehe - 60 and all(w.groesse <= 7.5 for w in zeile):
                continue                        # Fußzeile
            texte = [w.text for w in zeile]
            text = " ".join(texte)

            # Kopfzeilen der Tabellen
            if texte in (["Standard", "BDEW"],):
                continue
            if texte[:3] == ["Zähler", "Nr", "Bez"]:
                continue
            if texte[:4] == ["Bez", "Name", "St", "Format"]:
                z.modus = "tabelle"
                z.versatz = zeile[0].x0 - BEZ_REFERENZ
                continue

            # Bezeichner des Segmentkopfs (steht einzeln, etwas höher)
            if len(zeile) == 1 and _SEGTAG.match(texte[0]) and zeile[0].fett and 110 < zeile[0].x0 < 180:
                z.bez_vorgemerkt = texte[0]
                continue

            # Gruppenzeile
            if len(texte) >= 7 and _ZAEHLER.match(texte[0]) and _GRUPPE.match(texte[1]) and zeile[0].x0 < KOPF_LINKS:
                z.gruppe_zaehler, z.gruppe_kennung = texte[0], texte[1]
                z.modus = ""
                z.zuletzt_kopf = "gruppe"
                continue

            # Segmentkopf
            neu = _segmentkopf(zeile, z.bez_vorgemerkt)
            if neu is not None:
                neu.gruppe, neu.gruppe_zaehler = z.gruppe_kennung, z.gruppe_zaehler
                neu.seite_von = neu.seite_bis = seite.nummer
                segmente.append(neu)
                # Die Gruppenzeile gilt nur für das unmittelbar folgende Segment.
                z = _Zustand(segment=neu, zuletzt_kopf="segment", versatz=z.versatz)
                continue

            # Mehrzeiliger Name in Gruppenzeile oder Segmentkopf (fett, Spalte Name)
            if z.modus == "" and all(w.fett for w in zeile) and zeile[0].x0 > 340:
                if z.zuletzt_kopf == "segment" and z.segment is not None:
                    z.segment.name = _anhaengen(z.segment.name, text)
                continue

            if z.segment is None:
                continue
            z.segment.seite_bis = seite.nummer

            # Bemerkung / Beispiel
            if texte[0] == "Bemerkung:" and zeile[0].x0 < 70 + z.versatz:
                if z.modus == "bemerkung" and len(texte) == 1:
                    continue                    # doppeltes „Bemerkung:“
                z.modus = "bemerkung"
                z.letzte_oben = zeile[0].oben
                rest = " ".join(texte[1:])
                if rest:
                    z.segment.bemerkung = _anhaengen(z.segment.bemerkung, rest, "\n")
                continue
            if texte[0] == "Beispiel:" and zeile[0].x0 < 70 + z.versatz:
                z.modus = "beispiel"
                rest = [w for w in zeile[1:]]
                if rest:
                    _beispielzeile(z.segment, rest)
                continue

            if z.modus == "bemerkung":
                abstand = zeile[0].oben - z.letzte_oben
                neuer_absatz = (abstand > ABSATZ_ABSTAND or abstand < 0      # < 0: neue Seite
                                or bool(_ETIKETT.match(text)))               # „DE0026: …“, „S004: …“
                z.segment.bemerkung = _anhaengen(z.segment.bemerkung, text, "\n" if neuer_absatz else " ")
                z.letzte_oben = zeile[0].oben
                continue
            if z.modus == "beispiel":
                _beispielzeile(z.segment, zeile)
                continue
            if z.modus == "tabelle":
                fehler = _tabellenzeile(z, zeile, seite.nummer)
                if fehler:
                    warnungen.append(f"S. {seite.nummer}, Nr {z.segment.nr}: {fehler}: {text}")
                continue
            warnungen.append(f"S. {seite.nummer}, Nr {z.segment.nr}: Zeile ohne Zuordnung: {text}")
    return segmente, warnungen


def _anhaengen(alt: str, neu: str, trenner: str = " ") -> str:
    return verbinde(alt, neu, trenner)


def _segmentkopf(zeile: list[Wort], bez_vorgemerkt: str | None) -> Segment | None:
    t = [w.text for w in zeile]
    if len(t) < 7 or not (_ZAEHLER.match(t[0]) and _NR.match(t[1]) and zeile[0].x0 < KOPF_LINKS):
        return None
    i = 2
    bez = bez_vorgemerkt
    if _SEGTAG.match(t[i]) and zeile[i].fett:
        bez = t[i]
        i += 1
    if len(t) < i + 5:
        return None
    st_std, mw_std, st_bdew, mw_bdew, ebene = t[i:i + 5]
    if not (_STATUS.match(st_std) and _ZAHL.match(mw_std) and _STATUS.match(st_bdew)
            and _ZAHL.match(mw_bdew) and _ZAHL.match(ebene)):
        return None
    if bez is None:
        return None
    return Segment(
        nr=t[1], zaehler=t[0], bez=bez, name=" ".join(t[i + 5:]),
        status_std=st_std, maxwdh_std=int(mw_std),
        status_bdew=st_bdew, maxwdh_bdew=int(mw_bdew), ebene=int(ebene),
    )


def _beispielzeile(segment: Segment, zeile: list[Wort]) -> None:
    """Beispielsegmente beginnen mit der Segmentkennung und enden mit ``'``.
    Lange Segmente laufen über mehrere Zeilen; alles andere ist Erläuterung."""
    text = " ".join(w.text for w in zeile).strip()
    offen = segment.beispiel_segmente and not segment.beispiel_segmente[-1].endswith("'")
    if _EDIFACT_BSP.match(text) and not offen:
        segment.beispiel_segmente.append(text)
    elif offen and not segment.beispiel_text:
        segment.beispiel_segmente[-1] = f"{segment.beispiel_segmente[-1]} {text}"
    else:
        segment.beispiel_text = _anhaengen(segment.beispiel_text, text)


def _ist_codekante(w: Wort, v: float) -> bool:
    return CODE_KANTE[0] + v <= w.x1 <= CODE_KANTE[1] + v


def _spalten(zeile: list[Wort], v: float = 0.0) -> dict[str, list[Wort]]:
    s: dict[str, list[Wort]] = {"bez": [], "name": [], "st_std": [], "fmt_std": [],
                                "st_bdew": [], "fmt_bdew": [], "anw": []}
    for w in zeile:
        if w.x0 < SP_NAME + v:
            s["bez"].append(w)
        elif w.x0 < SP_ST_STD + v:
            s["name"].append(w)
        elif w.x0 < SP_FORMAT_STD + v:
            s["st_std"].append(w)
        elif w.x0 < SP_ST_BDEW + v:
            s["fmt_std"].append(w)
        elif w.x0 < SP_FORMAT_BDEW + v:
            s["st_bdew"].append(w)
        elif w.x0 < SP_ANWENDUNG + v and not (w.fett and _ist_codekante(w, v)):
            s["fmt_bdew"].append(w)
        else:
            s["anw"].append(w)
    return s


def _txt(woerter: list[Wort]) -> str:
    return " ".join(w.text for w in woerter)


def _tabellenzeile(z: _Zustand, zeile: list[Wort], seite: int) -> str | None:
    v = z.versatz
    s = _spalten(zeile, v)
    seg = z.segment

    if s["bez"]:
        bez_wort = s["bez"][0]
        bez = bez_wort.text
        if _SEGTAG.match(bez) and not s["name"] and bez == seg.bez:
            return None                                  # erste Zeile: Segmentkennung
        if _DEG.match(bez):
            z.pos_element += 1
            z.pos_komponente = 0
            el = Element(art="gruppe", bez=bez, name=_txt(s["name"]),
                         status_std=_txt(s["st_std"]), status_bdew=_txt(s["st_bdew"]),
                         stelle=[z.pos_element], seite=seite)
            seg.elemente.append(el)
            z.gruppe, z.element, z.code = el, el, None
        elif _DE.match(bez):
            el = Element(art="element", bez=bez, name=_txt(s["name"]),
                         status_std=_txt(s["st_std"]), format_std=_txt(s["fmt_std"]),
                         status_bdew=_txt(s["st_bdew"]), format_bdew=_txt(s["fmt_bdew"]),
                         seite=seite)
            if bez_wort.x0 >= KOMPONENTE_AB + v and z.gruppe is not None:
                z.pos_komponente += 1
                el.stelle = [z.pos_element, z.pos_komponente]
                z.gruppe.komponenten.append(el)
            else:
                z.pos_element += 1
                z.pos_komponente = 0
                el.stelle = [z.pos_element]
                seg.elemente.append(el)
                z.gruppe = None
            z.element, z.code = el, None
        else:
            return "unbekannte Bezeichnung"
        z.name_rechts = s["name"][-1].x1 if s["name"] else 0.0
    else:
        # Folgezeile: Name läuft weiter
        if s["name"] and z.element is not None:
            folge = _txt(s["name"])
            if z.name_rechts > SP_ST_STD + v - NAME_RAND and folge[:1].islower():
                z.element.name += folge          # Wort ohne Bindestrich getrennt: „…kennu“ / „ng“
            else:
                z.element.name = _anhaengen(z.element.name, folge)
            z.name_rechts = s["name"][-1].x1
        if (s["st_std"] or s["fmt_std"] or s["st_bdew"] or s["fmt_bdew"]) and z.element is not None:
            return "Status/Format in Folgezeile"

    if s["anw"]:
        if z.element is None:
            return "Anwendung ohne Element"
        _anwendung(z, s["anw"], seite)
    return None


def _anwendung(z: _Zustand, woerter: list[Wort], seite: int) -> None:
    v = z.versatz
    erstes = woerter[0]
    ist_code = (erstes.fett and _ist_codekante(erstes, v)
                and (len(woerter) == 1 or woerter[1].x0 >= CODE_TEXT_AB + v - 3))
    if ist_code and z.code is not None and z.code.code.endswith("-") and z.code_zeile_davor:
        # langer Code, über zwei Zeilen umbrochen: „GABi-“ / „RLMNEV“
        z.code.code += erstes.text
        rest = woerter[1:]
        if rest:
            if all(w.fett for w in rest) and not z.code_beschreibung_begonnen:
                z.code.name = _anhaengen(z.code.name, _txt(rest))
            else:
                z.code_beschreibung_begonnen = True
                z.code.beschreibung = _anhaengen(z.code.beschreibung, _txt(rest))
        z.code_zeile_davor = False
        return
    if ist_code:
        code = Code(code=erstes.text, name=_txt(woerter[1:]), seite=seite)
        z.element.codes.append(code)
        z.code = code
        z.code_beschreibung_begonnen = False
        z.code_zeile_davor = True
        return
    z.code_zeile_davor = False
    if z.code is not None and erstes.x0 >= CODE_TEXT_AB + v - 3:
        fett = all(w.fett for w in woerter)
        if fett and not z.code_beschreibung_begonnen:
            z.code.name = _anhaengen(z.code.name, _txt(woerter))
        else:
            z.code_beschreibung_begonnen = True
            z.code.beschreibung = _anhaengen(z.code.beschreibung, _txt(woerter))
        return
    # Hinweis zum Element (kursiv oder normal ab Spalte Anwendung)
    z.code = None
    z.element.anwendung = _anhaengen(z.element.anwendung, _txt(woerter))
