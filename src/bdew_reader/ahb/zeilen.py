"""Zeilen der Anwendungsübersicht (Tabelle je Anwendungsfall-Gruppe).

Eine physische Zeile beginnt eine neue logische Zeile, wenn sie in der Spalte
„EDIFACT Struktur“ etwas enthält (Abschnitt, Segmentgruppe, Segment + Nr,
Segment + Datenelement) oder in der Spalte „Beschreibung“ einen Code (fett, an
der Spaltenkante). Alle anderen Zeilen setzen die laufende Zeile fort: Text der
Beschreibung, umbrochene Ausdrücke in den Prüfi-Spalten, umbrochene Codes.

Jede Zeile trägt ihren Kontext (Segmentgruppe, Segment, Nr, Datenelement), damit
sie für sich allein steht; die Nr ist der Schlüssel zum MIG.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from bdew_reader.kern import Seite, Wort

from .katalog import (
    SPALTE_TOLERANZ, UMBRUCH, Tabellenkopf, _ist_ueberschrift, _koerper, _umbruch_ohne_strich, umbruchkante, verbinde_zeile,
)

_SG = re.compile(r"^SG\d+$")
_SEGMENT = re.compile(r"^[A-Z]{3}$")
_NR = re.compile(r"^\d{5}$")
_DE = re.compile(r"^(?:\d{4}|[CS]\d{3})$")

CODE_TOLERANZ = 4.0           # Code steht linksbündig an der Kante „Beschreibung“
CODE_UMBRUCH_BREITE = 20.0    # ein Code, der so breit ist, kann in die nächste Zeile umbrechen


UEBERHANG_ABSTAND = 8.0
_STATUSWORT = re.compile(r"^(?:Muss|Soll|Kann|X|M|S|K)$")
_STATUSZEICHEN = re.compile(r"^(?:Muss|Soll|Kann|X|M|S|K)$|^[\[(∧∨⊻)\]]")


def _ist_statuszeichen(text: str) -> bool:
    return _STATUSZEICHEN.match(text) is not None


# Zwei Zellen, die sich berühren, verschmilzt der Kern zu einem Wort („[2015]Soll“,
# UTILMD Strom S. 376) → nach „]“ trennen, wenn ein Status oder eine Klammer folgt
_VERKLEBT = re.compile(r"^(.*\])((?:Muss|Soll|Kann|X|M|S|K)|[\[(].*)$")


def _trenne_verklebte(z: list[Wort]) -> list[Wort]:
    ergebnis: list[Wort] = []
    for w in z:
        m = _VERKLEBT.match(w.text)
        while m:
            links, rechts = m.group(1), w.text[len(m.group(1)):]
            grenze = w.x0 + (w.x1 - w.x0) * len(links) / len(w.text)
            ergebnis.append(Wort(text=links, x0=w.x0, x1=grenze, oben=w.oben, unten=w.unten,
                                 schrift=w.schrift, groesse=w.groesse, farbe=w.farbe))
            w = Wort(text=rechts, x0=grenze, x1=w.x1, oben=w.oben, unten=w.unten,
                     schrift=w.schrift, groesse=w.groesse, farbe=w.farbe)
            m = _VERKLEBT.match(w.text)
        ergebnis.append(w)
    return ergebnis


ZEILEN_TOLERANZ = 2.0


def _fuege_zeilen(zs: list[list[Wort]]) -> list[list[Wort]]:
    """Führt eine Zeile mit der vorigen zusammen, wenn ihre Oberkante nahe an
    irgendeinem Wort der vorigen Zeile liegt (die Zeilenbildung richtet sich nach
    dem ersten Wort; eine kleinere Bedingungszeile daneben verschiebt den Bezug)."""
    ergebnis: list[list[Wort]] = []
    for z in zs:
        if ergebnis and any(abs(z[0].oben - w.oben) <= ZEILEN_TOLERANZ for w in ergebnis[-1]):
            ergebnis[-1] = sorted(ergebnis[-1] + z, key=lambda w: w.x0)
        else:
            ergebnis.append(z)
    return ergebnis


ZELLEN_ABSTAND = 6.0    # größerer waagerechter Abstand trennt Zellen
STATUS_ABSTAND = 40.0   # Statusausdruck beginnt frühestens so weit rechts der Kante „Beschreibung“


UEBERBREITE = 1.15      # eine Zelle darf etwas über ihre Spalte hinausragen


def _gruppen(woerter: list[Wort]) -> list[list[Wort]]:
    """Dicht stehende Wörter einer Zeile; ein neuer Status (X, Muss …) beginnt eine neue Gruppe."""
    gruppen: list[list[Wort]] = []
    for w in woerter:
        if (gruppen and w.x0 - gruppen[-1][-1].x1 < ZELLEN_ABSTAND
                and not _STATUSWORT.match(w.text)):
            gruppen[-1].append(w)
        else:
            gruppen.append([w])
    return gruppen


def _teile_gruppe(gruppe: list[Wort], spaltenbreite: float, grenzen: list[float]) -> list[list[Wort]]:
    """Gruppe breiter als eine Spalte = dicht stehende Zellen benachbarter Spalten: an der
    Lücke teilen, die einer Spaltengrenze am nächsten liegt (die Lücke zwischen den Zellen
    ist teils kleiner als die innerhalb einer Zelle, UTILMD Gas S. 55)."""
    if len(gruppe) < 2 or gruppe[-1].x1 - gruppe[0].x0 <= spaltenbreite * UEBERBREITE or not grenzen:
        return [gruppe]

    def abstand(i: int) -> float:
        mitte = (gruppe[i].x1 + gruppe[i + 1].x0) / 2
        return min(abs(mitte - g) for g in grenzen)

    k = min(range(len(gruppe) - 1), key=abstand) + 1
    return (_teile_gruppe(gruppe[:k], spaltenbreite, grenzen)
            + _teile_gruppe(gruppe[k:], spaltenbreite, grenzen))


def _spalte_fuer(spalten: list, mitte: float, grenzen: list[float] | None = None):
    """Spalte zur Mitte einer Gruppe; ``grenzen`` = Grenzen zwischen benachbarten Spalten."""
    if grenzen:
        for s, g in zip(spalten, grenzen):
            if mitte < g:
                return s
        return spalten[-1]
    for s in spalten:
        if s.links <= mitte < s.rechts:
            return s
    return min(spalten, key=lambda s: abs((s.links + s.rechts) / 2 - mitte))


def _ist_fett(w: Wort) -> bool:
    return "Bold" in w.schrift or "bold" in w.schrift


@dataclass
class Zeile:
    seite: int
    art: str                      # abschnitt | segmentgruppe | segment | datenelement | code
    abschnitt: str = ""
    gruppe: str = ""
    segment: str = ""
    nr: str = ""
    de: str = ""
    code: str = ""
    beschreibung: str = ""
    status: dict[str, str] = field(default_factory=dict)   # Spalte → Text
    befunde: list[tuple[str, str]] = field(default_factory=list)   # (Spalte, Befund) zur Lage im PDF
    _code_x1: float = 0.0
    _besch_x1: float = 0.0
    _status_x1: dict[str, float] = field(default_factory=dict)
    _spannen: dict[str, list[float]] = field(default_factory=dict)   # Spalte → [x0, x1] der Zelle

    def als_dict(self) -> dict:
        d = {"seite": self.seite, "art": self.art}
        for k in ("abschnitt", "gruppe", "segment", "nr", "de", "code", "beschreibung"):
            v = getattr(self, k)
            if v:
                d[k] = v
        return d


@dataclass
class Tabelle:
    spalten: list                 # Spalte-Objekte des Kopfes
    zeilen: list[Zeile] = field(default_factory=list)
    seiten: list[int] = field(default_factory=list)

    @property
    def schluessel(self) -> tuple[str, ...]:
        return tuple(s.schluessel for s in self.spalten)


class Zeilenleser:
    """Liest die Zeilen aller Tabellen eines AHB in Lesereihenfolge (seitenübergreifend)."""

    def __init__(self) -> None:
        self.tabellen: list[Tabelle] = []
        self._zeile: Zeile | None = None
        self._offen = False           # laufende Zeile kann fortgesetzt werden
        self._verwaist: dict[str, list[Wort]] = {}    # Status einer Segmentzeile, die erst auf der nächsten Seite steht
        self._kontext = {"gruppe": "", "segment": "", "nr": "", "de": ""}

    # -- Steuerung ---------------------------------------------------------
    def _abschliessen(self) -> None:
        if self._zeile is not None and self._verwaist:
            self._status_anhaengen(self._verwaist)
        self._verwaist = {}
        if self._zeile is not None:
            self.tabellen[-1].zeilen.append(self._zeile)
        self._zeile = None
        self._offen = False

    def tabelle_endet(self) -> None:
        self._abschliessen()

    def lies(self, seite: Seite, kopf: Tabellenkopf) -> None:
        if not kopf.spalten:
            return
        neu = not kopf.fortsetzung or not self.tabellen
        if neu and (not self.tabellen or self.tabellen[-1].schluessel != tuple(s.schluessel for s in kopf.spalten)
                    or not self._offen_tabelle):
            self._abschliessen()
            self.tabellen.append(Tabelle(spalten=kopf.spalten))
            self._kontext = {"gruppe": "", "segment": "", "nr": "", "de": ""}
        self._offen_tabelle = True
        tab = self.tabellen[-1]
        if seite.nummer not in tab.seiten:
            tab.seiten.append(seite.nummer)
        for z in _fuege_zeilen(_koerper(seite, kopf)):
            if _ist_ueberschrift(z):
                self._abschliessen()
                self._offen_tabelle = False
                continue
            self._lies_zeile(seite.nummer, z, kopf)

    _offen_tabelle = False

    # -- eine physische Zeile ---------------------------------------------
    def _lies_zeile(self, seitennr: int, z: list[Wort], kopf: Tabellenkopf) -> None:
        erste_spalte = kopf.spalten[0].links
        grenze_bed = kopf.bedingung_x - SPALTE_TOLERANZ
        struktur, besch = [], []
        status: dict[str, list[Wort]] = {}
        statuswoerter: list[Wort] = []
        statusmodus = False
        vorher: Wort | None = None
        for w in _trenne_verklebte(z):
            mitte = (w.x0 + w.x1) / 2
            if w.x0 >= grenze_bed:
                continue                                  # Spalte „Bedingung“: Katalog
            if vorher is not None and w.text == vorher.text and abs(w.x0 - vorher.x0) < 0.5:
                continue                                  # doppelt gedrucktes Zeichen
            # Beschreibung, die in die erste Prüfi-Spalte ragt („Service & Consult“)
            ueberhang = (besch and besch[-1] is vorher and not _ist_statuszeichen(w.text)
                         and w.x0 - vorher.x1 < UEBERHANG_ABSTAND)
            # Statusausdruck, der breiter als seine Spalte ist und schon im Bereich der
            # Beschreibung beginnt (ORDERS S. 71: einzige Spalte 314–418, „Muss“ bei 298)
            if (not statusmodus and _ist_statuszeichen(w.text) and w.x0 >= kopf.beschreibung_x + STATUS_ABSTAND
                    and (not besch or besch[-1] is not vorher or w.x0 - vorher.x1 >= ZELLEN_ABSTAND)):
                statusmodus = True
            vorher = w
            if ueberhang and not statusmodus:
                besch.append(w)
            elif statusmodus or mitte >= erste_spalte:
                statuswoerter.append(w)
            elif w.x0 < kopf.beschreibung_x - SPALTE_TOLERANZ:
                struktur.append(w)
            else:
                besch.append(w)

        texte = [w.text for w in struktur]
        # Einzige Prüfi-Spalte, Ausdruck breiter als die Spalte: Er beginnt schon an der Kante der
        # „Beschreibung“ (ORDERS 1.1a S. 41: „SG29 | Muss ([130] ⊻ …“ bei 188 pt, Spalte ab 314) und
        # läuft in der nächsten Zeile dort weiter. Segmentgruppen haben keine Beschreibung.
        if besch and len(kopf.spalten) == 1:
            beginnt = (len(texte) == 1 and _SG.match(texte[0]) and len(besch) > 1
                       and _STATUSWORT.match(besch[0].text) and besch[1].text[:1] in "[(")
            weiter = (not texte and self._offen and self._zeile is not None and self._zeile.art == "segmentgruppe"
                      and self._zeile.status and not self._zeile.beschreibung
                      and all(_ist_statuszeichen(w.text) and not _STATUSWORT.match(w.text) for w in besch))
            if beginnt or weiter:
                statuswoerter = besch + statuswoerter
                besch = []

        strukturell = bool(texte) and all(_SG.match(t) or _SEGMENT.match(t) or _NR.match(t) or _DE.match(t)
                                          for t in texte)
        # „ÜT der Lieferanmeldung des | LFN“: ein Rest aus drei Großbuchstaben sieht aus wie ein
        # Segment; eine Segmentzeile hat aber immer Nr und Status
        if (strukturell and len(texte) == 1 and _SEGMENT.match(texte[0]) and not besch and not statuswoerter
                and self._zeile is not None and self._zeile.art == "abschnitt" and self._offen):
            strukturell = False
        # „Soll [9]“ fett an der Kante (ORDERS 1.1a S. 24) ist ein Status, kein Code
        status_an_kante = (len(kopf.spalten) == 1 and len(besch) > 1 and _STATUSWORT.match(besch[0].text)
                           and besch[1].text[:1] in "[(")
        code_start = (bool(besch) and _ist_fett(besch[0]) and not status_an_kante
                      and besch[0].x0 <= kopf.beschreibung_x + CODE_TOLERANZ)

        # Wörter einer Zelle stehen dicht beieinander; die Spalten sind nicht immer gleich
        # breit, daher wird jede Gruppe als Ganzes über ihre Mitte zugeordnet. In
        # Fortsetzungszeilen liegen die Grenzen zwischen den schon bekannten Zellen der
        # Tabellenzeile (Zellen sind teils gegen die rechnerischen Spalten verschoben).
        fortsetzung = not (texte or code_start) and self._zeile is not None and self._offen
        spannen = self._zeile._spannen if fortsetzung else {}
        breite = min(s.rechts - s.links for s in kopf.spalten)
        grenzen = []
        for a, b in zip(kopf.spalten, kopf.spalten[1:]):
            sa, sb = spannen.get(a.schluessel), spannen.get(b.schluessel)
            grenzen.append((sa[1] + sb[0]) / 2 if sa and sb and sa[1] < sb[0] else a.rechts)
        for gruppe in _gruppen(statuswoerter):
            for teil in _teile_gruppe(gruppe, breite, grenzen):
                s = _spalte_fuer(kopf.spalten, (teil[0].x0 + teil[-1].x1) / 2, grenzen)
                status.setdefault(s.schluessel, []).extend(teil)

        # Abschnitt: Text in der Spalte „EDIFACT Struktur“, der keine Kennung ist
        if texte and not strukturell:
            text = " ".join(w.text for w in struktur + besch)
            if (self._zeile is not None and self._zeile.art == "abschnitt" and self._offen
                    and not status and not self._zeile.status):
                z0 = self._zeile
                if _umbruch_ohne_strich(z0.abschnitt, z0._besch_x1, kopf.beschreibung_x - SPALTE_TOLERANZ, text):
                    z0.abschnitt += UMBRUCH + text
                else:
                    z0.abschnitt = verbinde_zeile(z0.abschnitt, text)
                z0._besch_x1 = umbruchkante(struktur + besch)
                return
            self._abschliessen()
            self._zeile = Zeile(seite=seitennr, art="abschnitt", abschnitt=text,
                                _besch_x1=umbruchkante(struktur + besch))
            self._offen = True
            self._status_anhaengen(status)
            return

        # umbrochener Code („ORDER|S“): fett an der Kante, ohne eigenen Status, Code reicht bis zum
        # Rand; daneben kann der Ausdruck weiterlaufen (IFTSTA 2.0h S. 42: „E_028|6“, „S [155] ∧ | [26]“)
        eigener_status = any(_STATUSWORT.match(ws[0].text) for ws in status.values())
        if (code_start and not strukturell and not eigener_status and self._zeile is not None and self._offen
                and self._zeile.code and self._zeile._code_x1 >= kopf.beschreibung_x + CODE_UMBRUCH_BREITE):
            self._zeile.code += besch[0].text
            self._zeile._code_x1 = besch[0].x1
            rest = besch[1:]
            if rest:
                self._besch_anhaengen(rest, erste_spalte)
            self._status_anhaengen(status)
            return

        if strukturell or code_start:
            zeile = Zeile(seite=seitennr, art="code")
            if strukturell:
                self._struktur(zeile, texte)
            zeile.gruppe, zeile.segment = self._kontext["gruppe"], self._kontext["segment"]
            zeile.nr, zeile.de = self._kontext["nr"], self._kontext["de"]
            if code_start:
                zeile.code = besch[0].text
                zeile._code_x1 = besch[0].x1
                besch = besch[1:]
            verwaist, self._verwaist = self._verwaist, {}
            if verwaist and zeile.art == "segment" and not status:
                status = verwaist
            elif verwaist:
                self._status_anhaengen(verwaist)      # gehört doch zur vorigen Zeile
            self._abschliessen()
            self._zeile = zeile
            self._offen = True
            if besch:
                self._besch_anhaengen(besch, erste_spalte)
            self._status_anhaengen(status)
            return

        # Fortsetzung
        if self._zeile is None or not self._offen:
            return
        # Segmentzeile am Seitenende getrennt: Ihr „Muss“ steht noch auf dieser Seite unter dem Status
        # der Segmentgruppe, „SG27 MOA 00041“ erst auf der nächsten (INVOIC 1.0a S. 18/19)
        # Dasselbe ohne eigenen Status der Gruppe („SG52“ | „Soll [13]“, S. 23/24)
        if (self._zeile.art == "segmentgruppe" and status and not besch and not self._verwaist
                and all(_STATUSWORT.match(ws[0].text) and (len(ws) == 1 or not self._zeile.status)
                        for ws in status.values())):
            self._verwaist = status
            return
        if self._verwaist and status and not besch:
            for s, ws in status.items():
                self._verwaist.setdefault(s, []).extend(ws)
            return
        # Satzfehler im PDF: weiterer Status einer Segment(gruppen)zeile steht in der Spalte
        # „Beschreibung“ (INVOIC S. 27/28: „Soll [19] ∧ [1]“ bei 178 pt). Eindeutig nur bei
        # einer einzigen Prüfi-Spalte; dann als Status lesen und als Befund melden.
        if (besch and self._zeile.art in ("segment", "segmentgruppe") and len(kopf.spalten) == 1
                and _STATUSWORT.match(besch[0].text) and len(besch) > 1 and besch[1].text[:1] in "[("):
            s = kopf.spalten[0].schluessel
            self._status_anhaengen({s: besch})
            self._zeile.befunde.append((s, "Status steht in der Spalte „Beschreibung“ (Satzfehler im PDF)"))
            besch = []
        if besch:
            self._besch_anhaengen(besch, erste_spalte)
        self._status_anhaengen(status)

    def _struktur(self, zeile: Zeile, texte: list[str]) -> None:
        sg = next((t for t in texte if _SG.match(t)), "")
        seg = next((t for t in texte if _SEGMENT.match(t)), "")
        nr = next((t for t in texte if _NR.match(t)), "")
        de = next((t for t in texte if _DE.match(t)), "")
        k = self._kontext
        if seg and nr:
            zeile.art = "segment"
            k.update(gruppe=sg, segment=seg, nr=nr, de="")
        elif seg:
            zeile.art = "datenelement" if de else "segment"
            if seg != k["segment"] or sg != k["gruppe"]:
                k["nr"] = ""                           # Nr nur aus der Segmentzeile desselben Segments
            k.update(gruppe=sg, segment=seg, de=de)
        else:
            zeile.art = "segmentgruppe"
            k.update(gruppe=sg, segment="", nr="", de="")

    def _besch_anhaengen(self, ws: list[Wort], rand: float) -> None:
        z = self._zeile
        teil = " ".join(w.text for w in ws)
        if _umbruch_ohne_strich(z.beschreibung, z._besch_x1, rand - SPALTE_TOLERANZ, teil):
            z.beschreibung += UMBRUCH + teil
        else:
            z.beschreibung = verbinde_zeile(z.beschreibung, teil)
        z._besch_x1 = umbruchkante(ws)

    def _status_anhaengen(self, status: dict[str, list[Wort]]) -> None:
        z = self._zeile
        for k, ws in status.items():
            teil = " ".join(w.text for w in ws)
            z.status[k] = f"{z.status[k]} {teil}" if z.status.get(k) else teil
            z._status_x1[k] = ws[-1].x1
            sp = z._spannen.setdefault(k, [ws[0].x0, ws[-1].x1])
            sp[0], sp[1] = min(sp[0], ws[0].x0), max(sp[1], ws[-1].x1)
