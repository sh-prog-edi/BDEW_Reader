"""Seitenmodell: Wörter mit Koordinaten, Schrift und Farbe.

Alle Leser arbeiten auf diesem Modell und nie direkt auf pdfplumber.
Koordinaten in pt, Ursprung oben links (wie pdfplumber).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Iterator

from .text import ist_weiss, normalisiere


@dataclass(frozen=True)
class Wort:
    text: str
    x0: float
    x1: float
    oben: float
    unten: float
    schrift: str = ""
    groesse: float = 0.0
    farbe: tuple = ()
    # Einzelzeichen (Text, x0, x1, Oberkante, Schriftgröße) – nur aus dem PDF gelesen, für Trennungen an Spaltenkanten
    zeichen: tuple = field(default=(), compare=False, repr=False)
    gedreht: bool = False           # um 90° gedreht (senkrechter Text in schmalen Kopfzellen)

    @property
    def fett(self) -> bool:
        return "bold" in self.schrift.lower()

    @property
    def kursiv(self) -> bool:
        s = self.schrift.lower()
        return "italic" in s or "oblique" in s

    @property
    def mitte_x(self) -> float:
        return (self.x0 + self.x1) / 2


@dataclass
class Fusszeile:
    version: str = ""
    stand: str = ""
    seite: int | None = None
    seiten_gesamt: int | None = None


@dataclass(frozen=True)
class Flaeche:
    """Gefülltes Rechteck (Zellhintergrund einer Tabelle, Logo-Fläche …)."""
    x0: float
    oben: float
    x1: float
    unten: float
    farbe: tuple = ()


@dataclass(frozen=True)
class Linie:
    """Waagerechte oder senkrechte Linie (Zellrahmen)."""
    x0: float
    oben: float
    x1: float
    unten: float


@dataclass
class Seite:
    nummer: int                     # 1-basiert, Reihenfolge im PDF
    breite: float
    hoehe: float
    woerter: list[Wort] = field(default_factory=list)
    flaechen: list[Flaeche] = field(default_factory=list)
    linien: list[Linie] = field(default_factory=list)

    @property
    def quer(self) -> bool:
        return self.breite > self.hoehe

    def bereich(self, oben: float = 0.0, unten: float | None = None,
                links: float = 0.0, rechts: float | None = None) -> list[Wort]:
        """Wörter, die vollständig im angegebenen Rechteck liegen."""
        unten = self.hoehe if unten is None else unten
        rechts = self.breite if rechts is None else rechts
        return [w for w in self.woerter
                if w.oben >= oben and w.unten <= unten and w.x0 >= links and w.x1 <= rechts]


def schriftname(roh: str) -> str:
    """Entfernt das Teilmengen-Präfix: ``ABCDEF+Calibri-Bold`` → ``Calibri-Bold``."""
    return roh.split("+", 1)[-1] if roh else ""


def zeilen(woerter: Iterable[Wort], toleranz: float = 2.0) -> list[list[Wort]]:
    """Fasst Wörter mit nahezu gleicher Oberkante zu Zeilen zusammen.

    Ergebnis: Zeilen von oben nach unten, Wörter je Zeile von links nach rechts.
    """
    sortiert = sorted(woerter, key=lambda w: (w.oben, w.x0))
    ergebnis: list[list[Wort]] = []
    for w in sortiert:
        if ergebnis and abs(w.oben - ergebnis[-1][0].oben) <= toleranz:
            ergebnis[-1].append(w)
        else:
            ergebnis.append([w])
    return [sorted(z, key=lambda w: w.x0) for z in ergebnis]


def zeilentext(zeile: Iterable[Wort]) -> str:
    return " ".join(w.text for w in zeile)


# Fußzeile
# MIG: "Version: S2.2 19.11.2026 Seite: 27 / 538"
# AHB: "19.11.2026 Seite 27 von 153" und "Version: 3.2" (zwei Zeilen, ca. 1 pt versetzt)
_FUSS_SEITE = re.compile(r"Seite:?\s*(\d+)\s*(?:/|von)\s*(\d+)")
_FUSS_VERSION = re.compile(r"Version:\s*(\S+)")
_FUSS_STAND = re.compile(r"\b(\d{2}\.\d{2}\.\d{4})\b")

FUSS_BEREICH = 60.0      # pt vom unteren Rand
FUSS_SCHRIFT_MAX = 7.5   # Fußzeile ist in 7 pt gesetzt


def lies_fusszeile(seite: Seite) -> Fusszeile:
    """Liest Version, Stand und Seitenzahl aus der Fußzeile."""
    kandidaten = [w for w in seite.woerter
                  if w.oben >= seite.hoehe - FUSS_BEREICH and 0 < w.groesse <= FUSS_SCHRIFT_MAX]
    text = zeilentext(sorted(kandidaten, key=lambda w: (round(w.oben / 3), w.x0)))
    fuss = Fusszeile()
    if m := _FUSS_SEITE.search(text):
        fuss.seite, fuss.seiten_gesamt = int(m.group(1)), int(m.group(2))
    if m := _FUSS_VERSION.search(text):
        fuss.version = m.group(1)
    if m := _FUSS_STAND.search(text):
        fuss.stand = m.group(1)
    return fuss


BERUEHRUNG = 0.5   # pt: Wörter mit kleinerem Abstand gehören zusammen (echtes Leerzeichen ca. 2 pt)


UEBERDECKT = 0.5   # pt


def ohne_ueberdeckte(woerter: list[Wort]) -> list[Wort]:
    """Entfernt Wörter, die von einem später gezeichneten Wort an derselben Stelle
    verdeckt werden (Titelblatt QUOTES/REQOTE-AHB: „1.4b“ unter „1.3c“ bei Stand MIG).
    Die Reihenfolge der Wörter entspricht der Zeichenreihenfolge im PDF."""
    ergebnis: list[Wort] = []
    for i, w in enumerate(woerter):
        verdeckt = any(abs(v.x0 - w.x0) < UEBERDECKT and abs(v.oben - w.oben) < UEBERDECKT
                       for v in woerter[i + 1:i + 40])
        if not verdeckt:
            ergebnis.append(w)
    return ergebnis


def verschmelze_beruehrende(woerter: list[Wort]) -> list[Wort]:
    """Fügt Wörter zusammen, die auf derselben Zeile direkt aneinanderstoßen.

    Manche Dokumente liefern „Nachrichten“, „-“, „Referenznummer“ als drei
    Wörter ohne Zwischenraum; gemeint ist „Nachrichten-Referenznummer“.
    Fett und normal werden nicht verschmolzen: ein fetter Code grenzt teils ohne
    Abstand an seinen Namen („QUOTES“ + „Angebot“, QUOTES-AHB).
    """
    ergebnis: list[Wort] = []
    for w in woerter:
        if ergebnis:
            v = ergebnis[-1]
            abstand = w.x0 - v.x1
            if (abs(w.oben - v.oben) < 1.0 and -1.0 < abstand < BERUEHRUNG
                    and ("Bold" in v.schrift) == ("Bold" in w.schrift)):
                ergebnis[-1] = verbinde_woerter(v, w)
                continue
        ergebnis.append(w)
    return ergebnis


# Lücken im Wort durch Zurichtung („Tausendertrennz|eichen“, 0,6 pt bei 12 pt Schrift):
# höchstens 0,06 Schriftgrößen; ein Leerzeichen ist mindestens 0,2 Schriftgrößen breit
WORTLUECKE = 0.08


def schliesse_wortluecken(woerter: list[Wort]) -> list[Wort]:
    """Fügt Teile eines Wortes zusammen, die im PDF einen winzigen Abstand haben. Sie folgen in der
    Zeichenreihenfolge nicht immer aufeinander, deshalb nach Lage: gleiche Zeile, gleiche Schrift,
    und der rechte Teil beginnt mit einem Kleinbuchstaben oder setzt eine Zahl fort („01.0|6.2025 0|0:00“).

    Nur für Dokumente, deren Tabellenzellen Abstand zum Rand halten (Codelisten, EBD). Im Kopf der
    AHB-Tabellen stoßen umbrochene Wörter benachbarter Spalten fast aneinander („Lokationsb|ündelstruk“)."""
    rechts_von: dict[int, Wort] = {}
    verbraucht: set[int] = set()
    for zeile in zeilen(woerter, 1.0):
        for v, w in zip(zeile, zeile[1:]):
            wort = v.text[-1:].isalpha() and w.text[:1].islower()
            zahl = v.text[-1:].isdigit() and w.text[:1].isdigit()
            if ((wort or zahl) and v.groesse and not v.gedreht and not w.gedreht
                    and abs(v.groesse - w.groesse) < 0.1 and v.fett == w.fett
                    and -1.0 < w.x0 - v.x1 < WORTLUECKE * v.groesse):
                rechts_von[id(v)] = w
                verbraucht.add(id(w))
    if not rechts_von:
        return woerter
    ergebnis = []
    for w in woerter:
        if id(w) in verbraucht:
            continue
        ganzes, teil = w, w
        while (teil := rechts_von.get(id(teil))) is not None:
            ganzes = verbinde_woerter(ganzes, teil)
        ergebnis.append(ganzes)
    return ergebnis


def verbinde_woerter(links: Wort, rechts: Wort) -> Wort:
    """Fügt zwei aneinanderstoßende Wörter zu einem zusammen (Zeichendaten inklusive)."""
    return Wort(text=links.text + rechts.text, x0=links.x0, x1=max(links.x1, rechts.x1), oben=links.oben,
                unten=max(links.unten, rechts.unten), schrift=links.schrift, groesse=links.groesse,
                farbe=links.farbe, zeichen=links.zeichen + rechts.zeichen)


def teile_an_kanten(w: Wort, kanten: Iterable[float], toleranz: float = 0.5) -> list[Wort]:
    """Trennt ein Wort an Spaltenkanten, wenn es über eine Kante hinweg zusammengefügt wurde
    (Zellen ohne Abstand: „Aktivierung“ + „BIKO“ in benachbarten Spalten, PID).
    Getrennt wird vor einem Zeichen, das an oder rechts einer Kante beginnt, deren
    Vorgängerzeichen links davon liegt. Ohne Zeichendaten bleibt das Wort unverändert."""
    if not w.zeichen:
        return [w]
    schnitte = [i for i in range(1, len(w.zeichen))
                if any(w.zeichen[i - 1][1] < k - toleranz <= w.zeichen[i][1] for k in kanten)]
    if not schnitte:
        return [w]
    teile, start = [], 0
    for ende in schnitte + [len(w.zeichen)]:
        z = w.zeichen[start:ende]
        text = normalisiere("".join(c[0] for c in z))
        if text:
            teile.append(Wort(text=text, x0=z[0][1], x1=z[-1][2], oben=w.oben, unten=w.unten, schrift=w.schrift,
                              groesse=w.groesse, farbe=w.farbe, zeichen=z))
        start = ende
    return teile


# Abstand Oberkante → Grundlinie im Verhältnis zur Schriftgröße (Calibri, Fließ- und Tabellentext)
OBERLAENGE = 0.688


def _gedrehte_woerter(zeichen: list[dict]) -> list[Wort]:
    """Wörter aus senkrecht gesetzten Zeichen: Spalten gleicher x-Lage, Leserichtung aus der
    Matrix (b > 0: von unten nach oben). Getrennt wird an Leerzeichen und Lücken."""
    spalten: dict[tuple, list[dict]] = {}
    for c in zeichen:
        spalten.setdefault((round(float(c["x0"])), float(c["matrix"][1]) > 0), []).append(c)
    woerter: list[Wort] = []
    for (_, aufwaerts), cs in spalten.items():
        cs.sort(key=lambda c: -float(c["top"]) if aufwaerts else float(c["top"]))
        gruppe: list[dict] = []

        def ausgeben() -> None:
            sichtbar = [c for c in gruppe if not ist_weiss(c.get("non_stroking_color"))]
            text = normalisiere("".join(c["text"] for c in sichtbar))
            if text:
                woerter.append(Wort(
                    text=text, x0=min(float(c["x0"]) for c in sichtbar), x1=max(float(c["x1"]) for c in sichtbar),
                    oben=min(float(c["top"]) for c in sichtbar), unten=max(float(c["bottom"]) for c in sichtbar),
                    # pdfplumber meldet als „size“ die Laufweite; die Schriftgröße ist hier die Breite
                    schrift=schriftname(sichtbar[0].get("fontname", "")),
                    groesse=max(float(c["x1"]) - float(c["x0"]) for c in sichtbar),
                    zeichen=tuple((c["text"], float(c["x0"]), float(c["x1"]), float(c["top"]),
                                   float(c["x1"]) - float(c["x0"])) for c in sichtbar),
                    gedreht=True))
            gruppe.clear()
        for c in cs:
            if c["text"].isspace():
                ausgeben()
                continue
            if gruppe:
                v = gruppe[-1]
                luecke = (float(v["top"]) - float(c["bottom"])) if aufwaerts else (float(c["top"]) - float(v["bottom"]))
                if luecke > 1.0:
                    ausgeben()
            gruppe.append(c)
        ausgeben()
    return woerter


def lies_seiten(pfad: str | Path, seiten: Iterable[int] | None = None) -> Iterator[Seite]:
    """Liest ein PDF seitenweise in das Seitenmodell.

    - Text wird bereinigt (NFKC, Leerraum).
    - Weißer (unsichtbarer) Text wird verworfen.
    - ``seiten``: optionale 1-basierte Seitenauswahl.
    """
    import pdfplumber  # erst hier, damit der Kern ohne PDF testbar bleibt

    auswahl = set(seiten) if seiten is not None else None
    with pdfplumber.open(str(pfad)) as pdf:
        for index, p in enumerate(pdf.pages, start=1):
            if auswahl is not None and index not in auswahl:
                continue
            # Um 90° gedrehte Zeichen (senkrechter Text, Matrix b = ±1) getrennt lesen
            gedreht = [c for c in p.chars if abs(float(c["matrix"][1])) > 0.5]
            quelle = p
            if gedreht:
                quelle = p.filter(lambda o: not (o.get("object_type") == "char" and abs(float(o["matrix"][1])) > 0.5))
            roh = quelle.extract_words(
                extra_attrs=["fontname", "size", "non_stroking_color"],
                keep_blank_chars=False,
                use_text_flow=False,
                return_chars=True,
            )
            # Mathe-Schriften (CambriaMath: ∧ ∨ ⊻) haben sehr große Ober-/Unterlängen;
            # pdfplumber setzt ihre Oberkante dadurch ca. 2 Schriftgrößen zu tief.
            # Lage daher aus der Grundlinie bestimmen.
            grundlinie = {(round(c["x0"], 1), round(c["top"], 1)): float(p.height) - float(c["matrix"][5])
                          for c in p.chars if "Math" in c.get("fontname", "")}
            woerter = []
            for r in roh:
                farbe = r.get("non_stroking_color")
                if ist_weiss(farbe):
                    continue
                text = normalisiere(r["text"])
                if not text:
                    continue
                oben, unten = float(r["top"]), float(r["bottom"])
                schluessel = (round(r["x0"], 1), round(r["top"], 1))
                if "Math" in r.get("fontname", "") and schluessel in grundlinie:
                    groesse = float(r.get("size") or 0.0)
                    oben = grundlinie[schluessel] - OBERLAENGE * groesse
                    unten = oben + groesse
                woerter.append(Wort(
                    text=text,
                    x0=float(r["x0"]), x1=float(r["x1"]),
                    oben=oben, unten=unten,
                    schrift=schriftname(r.get("fontname", "")),
                    groesse=float(r.get("size") or 0.0),
                    farbe=tuple(farbe) if isinstance(farbe, (list, tuple)) else ((farbe,) if farbe is not None else ()),
                    zeichen=tuple((c["text"], float(c["x0"]), float(c["x1"]), float(c["top"]), float(c.get("size") or 0.0))
                                  for c in r.get("chars", ())),
                ))
            woerter.extend(_gedrehte_woerter(gedreht))
            flaechen, linien = [], []
            for l in p.lines:
                x0, x1 = sorted((float(l["x0"]), float(l["x1"])))
                o, u = sorted((float(l["top"]), float(l["bottom"])))
                if abs(x1 - x0) < 1.5 or abs(u - o) < 1.5:
                    linien.append(Linie(x0=x0, oben=o, x1=x1, unten=u))
            for r in p.rects:
                if float(r["width"]) < 1.5 or float(r["height"]) < 1.5:
                    # sehr schmale Rechtecke sind Rahmenlinien
                    linien.append(Linie(x0=float(r["x0"]), oben=float(r["top"]), x1=float(r["x1"]),
                                        unten=float(r["bottom"])))
                    continue
                if not r.get("fill"):
                    continue
                farbe = r.get("non_stroking_color")
                flaechen.append(Flaeche(
                    x0=float(r["x0"]), oben=float(r["top"]), x1=float(r["x1"]), unten=float(r["bottom"]),
                    farbe=tuple(farbe) if isinstance(farbe, (list, tuple)) else ((farbe,) if farbe is not None else ()),
                ))
            p.flush_cache()
            yield Seite(nummer=index, breite=float(p.width), hoehe=float(p.height),
                        woerter=verschmelze_beruehrende(ohne_ueberdeckte(woerter)), flaechen=flaechen,
                        linien=linien)
