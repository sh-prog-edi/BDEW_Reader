"""Tabellen aus dem Zellraster lesen: Spaltennamen aus dem Kopf, Zeilen, Hochzahlen, Fußnoten.

Gemeinsam für alle Leser mit Word-Tabellen (Codelisten, EBD …). Grundlage ist
``kern.raster``. Ablauf je Seite und Tabelle: ``fuege_raster_an`` – neue Tabelle oder
Fortsetzung der vorigen (wiederholter Kopf auf der Folgeseite, Zeile über den
Seitenwechsel).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .raster import Raster, Zelle, in_zelle
from .seite import Wort, zeilen
from .text import normalisiere
from .umbruch import Wortschatz, verbinde_zeile

HOCH = 0.85           # Zeichen bis 85 % der Zeilenschrift gelten als hochgestellt (8 pt zu 10 pt, 6 zu 9)
RAND = 3.0            # pt: Toleranz an der linken Spaltenkante


# --- Wörter mit Hochzahlen ------------------------------------------------------

@dataclass
class Teil:
    text: str
    hoch: list[str] = field(default_factory=list)    # Fußnotenverweise


def zerlege(w: Wort, grundgroesse: float) -> Teil:
    """Trennt Hochzahlen vom Wort: „Marktlokation2“ → „Marktlokation“, [2]."""
    if not w.zeichen or not grundgroesse:
        return Teil(w.text)
    normal, hoch, aktuell = [], [], []
    for c in w.zeichen:
        groesse = c[4] if len(c) > 4 else 0.0
        if groesse and groesse < HOCH * grundgroesse:
            aktuell.append(c[0])
        else:
            if aktuell:
                hoch.append("".join(aktuell))
                aktuell = []
            normal.append(c[0])
    if aktuell:
        hoch.append("".join(aktuell))
    hoch = [h.strip() for h in hoch if h.strip()]
    return Teil(normalisiere("".join(normal)), [x for h in hoch for x in re.findall(r"\d+", h)])


def grundgroesse(woerter: list[Wort]) -> float:
    groessen = [c[4] for w in woerter for c in w.zeichen if len(c) > 4 and c[4]]
    return max(groessen) if groessen else max((w.groesse for w in woerter), default=0.0)


def text_mit_verweisen(woerter: list[Wort], wortschatz: Wortschatz | None = None) -> tuple[str, list[str]]:
    """Text eines Bereichs (Zelle, Absatz) zeilenweise; Hochzahlen getrennt."""
    if not woerter:
        return "", []
    grund = grundgroesse(woerter)
    text, verweise = "", []
    gruppen = zeilen(woerter)
    if all(w.gedreht for w in woerter):
        # senkrechter Text: Zeilen stehen nebeneinander, von links nach rechts
        gruppen = [[w] for w in sorted(woerter, key=lambda w: (round(w.x0), w.oben))]
        spalten: list[list[Wort]] = []
        for w in sorted(woerter, key=lambda w: w.x0):
            if spalten and abs(spalten[-1][0].x0 - w.x0) < 2:
                spalten[-1].append(w)
            else:
                spalten.append([w])
        gruppen = [sorted(s, key=lambda w: -w.unten) for s in spalten]
    for z in gruppen:
        # Hochzahlen gegen die Schrift der eigenen Zeile prüfen: eine ganze Zeile in kleinerer
        # Schrift („(energetisch DE6063 = 47)“) ist keine Hochzahl; nur Ziffern allein in einer Zeile
        # (etwas höher gesetzt) werden gegen die Zelle geprüft
        zgrund = grundgroesse(z)
        if all(re.fullmatch(r"[\d,\s]+", w.text) for w in z):
            zgrund = grund
        teile = [zerlege(w, zgrund) for w in z]
        for t in teile:
            verweise.extend(t.hoch)
        zeile = " ".join(t.text for t in teile if t.text)
        if not zeile:
            continue
        text = verbinde_zeile(text, zeile, wortschatz) if text else zeile
    return text, list(dict.fromkeys(verweise))



# --- Tabellen -------------------------------------------------------------------

@dataclass
class Tabelle:
    kontext: str                     # Kapitel bzw. EBD, in dem die Tabelle steht
    titel: str
    spalten: list[str]
    seiten: list[int]
    zeilen: list[dict] = field(default_factory=list)
    kopf_fussnoten: dict[str, list[str]] = field(default_factory=dict)
    kanten: list[float] = field(default_factory=list)


def lagen(werte: list[float]) -> list[float]:
    ergebnis: list[float] = []
    for w in sorted(werte):
        if ergebnis and w - ergebnis[-1] < 1.5:
            continue
        ergebnis.append(w)
    return ergebnis


def spalte(x: float, kanten: list[float]) -> int:
    for i in range(len(kanten) - 1):
        if x < kanten[i + 1]:
            return i
    return len(kanten) - 2


MIN_ZEILE = 6.0       # pt: niedrigere Bänder (Versatz zwischen Kopf und Daten) zählen zur nächsten Zeile


def reihen(zellen: list[Zelle]) -> list[tuple[float, float]]:
    """Zeilenbänder der Datenzellen: die feinste Teilung aus Ober- und Unterkanten aller
    Datenzellen. Verbundene Zellen über mehrere Zeilen (z. B. „Wirkarbeit“ für Zählerstand,
    Vorschub, Lastgang) teilen die Zeile so nicht; ihr Text gilt für jede Zeile, die sie überdecken."""
    lagen_y = lagen([y for z in zellen for y in (z.oben, z.unten)])
    baender: list[list[float]] = []
    for o, u in zip(lagen_y, lagen_y[1:]):
        if baender and baender[-1][1] - baender[-1][0] < MIN_ZEILE:
            baender[-1][1] = u
        else:
            baender.append([o, u])
    if len(baender) > 1 and baender[-1][1] - baender[-1][0] < MIN_ZEILE:
        baender[-2][1] = baender.pop()[1]
    # nur Bänder, in denen eine Zelle liegt
    return [(o, u) for o, u in baender if any(z.oben <= (o + u) / 2 <= z.unten for z in zellen)]


RESTSTREIFEN = 8.0   # pt: schmalere weiße Zellen entstehen, wenn Kopf- und Datenzeilen verschieden breit sind


def ueberspannt(z: Zelle, r: Raster) -> bool:
    """Zelle über die ganze Tabellenbreite (Zwischentitel, Tabellentitel)."""
    return z.x1 - z.x0 >= 0.97 * (r.x1 - r.x0)


def echte_kopfzellen(r: Raster) -> list[Zelle]:
    """Kopfzellen, die Spalten benennen: farbig, nicht über die ganze Breite. Farbige Zeilen über
    die ganze Breite sind Tabellen- bzw. Zwischentitel („Die nachfolgenden Prüfungen erfolgen …“,
    EBD E_0594) – bei mehrspaltigen Tabellen."""
    # Kopf = farbige Zellen oberhalb der ersten weißen Zelle; farbige Zellen weiter unten sind
    # markierte Daten (EBD E_0406: Nr. grau/grün/gelb für Kopf-, Positions-, Summenebene)
    # (schmale weiße Reststreifen am Rand einer Kopfzeile sind keine Datenzellen)
    weiss_oben = min((z.oben for z in r.zellen if not z.kopf and z.x1 - z.x0 >= RESTSTREIFEN), default=None)
    kopf = [z for z in r.zellen if z.kopf and (weiss_oben is None or z.oben < weiss_oben - 1)]
    echte = [z for z in kopf if not ueberspannt(z, r)]
    return echte if echte else ([] if len(kopf) > 0 and all(ueberspannt(z, r) for z in kopf)
                                and _mehrspaltig(r) else kopf)


def _mehrspaltig(r: Raster) -> bool:
    return any(not ueberspannt(z, r) for z in r.zellen)


def spaltennamen(r: Raster, woerter: list[Wort], wortschatz: Wortschatz | None = None
                 ) -> tuple[list[str], list[float], dict[str, list[str]], float]:
    """Spalten der Tabelle und ihr Name aus den Kopfzellen darüber („Messprodukt gegenüber MSB
    von Marktrolle bestellbar / NB“). Die Spaltenkanten kommen allein aus dem Kopf: Datenzeilen
    haben oft keine senkrechten Rahmen (nur nach der ersten Spalte), andere teilen eine Spalte
    in Unterzellen (Code | Text), die zur Spalte gehören.
    """
    kopf = echte_kopfzellen(r)
    kanten = lagen([r.x0, r.x1] + [x for z in kopf for x in (z.x0, z.x1)])
    n = len(kanten) - 1
    namen: list[list[str]] = [[] for _ in range(n)]
    verweise: dict[int, list[str]] = {}
    for z in sorted(kopf, key=lambda z: z.oben):
        text, vw = text_mit_verweisen([w for w in woerter if in_zelle(w, z)], wortschatz)
        von, bis = spalte(z.x0 + 1, kanten), spalte(z.x1 - 1, kanten)
        for i in range(von, bis + 1):
            if text and (not namen[i] or namen[i][-1] != text):
                namen[i].append(text)
            if vw:
                verweise.setdefault(i, []).extend(vw)
    ergebnis = [" / ".join(x) if x else f"Spalte {i + 1}" for i, x in enumerate(namen)]
    gesehen: dict[str, int] = {}
    for i, name in enumerate(ergebnis):
        gesehen[name] = gesehen.get(name, 0) + 1
        if gesehen[name] > 1:
            ergebnis[i] = f"{name} ({gesehen[name]})"
    kv = {ergebnis[i]: list(dict.fromkeys(v)) for i, v in verweise.items()}
    unten = max((z.unten for z in kopf), default=r.oben)
    return ergebnis, kanten, kv, unten


def zeilen_mit_lage(woerter: list[Wort], seite: int) -> list[list]:
    """Textzeilen eines Bereichs mit Lage: [[Seite, Oberkante, Text], …] (Hochzahlen entfernt)."""
    if not woerter:
        return []
    grund = grundgroesse(woerter)
    ergebnis = []
    for z in zeilen(woerter):
        text = " ".join(t.text for t in (zerlege(w, grund) for w in z) if t.text)
        if text:
            ergebnis.append([seite, round(min(w.oben for w in z), 1), text])
    return ergebnis


def kanten_der_zeile(zellen_reihe: list[Zelle], kanten: list[float]) -> list[float]:
    """Spaltenkanten einer Datenzeile: die des Kopfes, außer die Zeile hat ebenso viele Spalten mit deutlich
    verschobenen Rahmen (Konfigurationen 1.3c S. 47: Spalte „Code der Produkteigenschaft“ endet in der Zeile
    9991 00000 240 4 bei 388 statt 325 pt)."""
    eigene = lagen([x for z in zellen_reihe for x in (z.x0, z.x1)])
    if (len(zellen_reihe) == len(kanten) - 1 and len(eigene) == len(kanten)
            and any(abs(a - b) > 20 for a, b in zip(eigene, kanten))
            and abs(eigene[0] - kanten[0]) < 5 and abs(eigene[-1] - kanten[-1]) < 5):
        return eigene
    return kanten


def datenzeilen(r: Raster, spalten: list[str], kanten: list[float], kopf_unten: float,
                woerter: list[Wort], seite: int, mit_lage: bool = False,
                wortschatz: Wortschatz | None = None) -> list[dict]:
    """Datenzeilen des Rasters. ``mit_lage``: je Zeile zusätzlich ``_lage`` = Textzeilen je Spalte
    mit Seite und Höhe (nur intern, für Leser, die Zellen weiter teilen; siehe EBD)."""
    echte = echte_kopfzellen(r)
    daten = [z for z in r.zellen if (z not in echte) and z.mitte_y > kopf_unten]
    ergebnis = []
    kopf_kanten = kanten
    baender = reihen(daten)
    for oben, unten in baender:
        verbunden_erste = False
        mitte = (oben + unten) / 2
        zellen_reihe = [z for z in daten if z.oben <= mitte <= z.unten]
        kanten = kanten_der_zeile(zellen_reihe, kopf_kanten)
        # Zwischentitel: eine Zelle über die ganze Breite, farbig oder mit Text über die Spaltenkanten
        if len(kanten) > 2 and len(zellen_reihe) == 1 and ueberspannt(zellen_reihe[0], r):
            zelle = zellen_reihe[0]
            ws = [w for w in woerter if in_zelle(w, zelle)]
            if ws and (zelle.kopf or any(w.x0 < k - 1 < w.x1 for w in ws for k in kanten[1:-1])):
                text, vw = text_mit_verweisen(ws, wortschatz)
                zeile = {"werte": {s: "" for s in spalten}, "zwischentitel": text, "seite": seite}
                if vw:
                    zeile["fussnoten"] = {"zwischentitel": vw}
                ergebnis.append(zeile)
                continue
        texte: dict[int, tuple[str, list[str]]] = {}
        lage: dict[int, list] = {}
        gruppen: list = [[seite, round(oben, 1)] for _ in range(len(kanten) - 1)]
        for i in range(len(kanten) - 1):
            links, rechts = kanten[i], kanten[i + 1]
            spalte_zellen = [z for z in zellen_reihe if z.x0 < rechts - RAND and z.x1 > links + RAND]
            # über mehrere Zeilen verbundene Zelle: ganzer Zellinhalt für jede Zeile
            hoch = [z for z in spalte_zellen
                    if sum(1 for o, u in baender if z.oben <= (o + u) / 2 <= z.unten) > 1]
            if hoch:
                z = hoch[0]
                o, u = z.oben, z.unten
                gruppen[i] = [seite, round(z.oben, 1)]
                if i == 0:
                    verbunden_erste = True
            else:
                o, u = oben, unten
            ws = [w for w in woerter if o <= (w.oben + w.unten) / 2 <= u and spalte(w.x0 + RAND, kanten) == i]
            if not ws:
                continue
            if mit_lage:
                lage[i] = zeilen_mit_lage(ws, seite)
            # Unterzellen innerhalb der Spalte (Code | Text, untereinander): je Unterzelle lesen
            unter = [z for z in zellen_reihe if z.x0 >= links - 1.5 and z.x1 <= rechts + 1.5]
            if not hoch and len(unter) >= 2:
                teile, vw = [], []
                for z in sorted(unter, key=lambda z: (round(z.oben), z.x0)):
                    tx, v = text_mit_verweisen([w for w in ws if in_zelle(w, z)], wortschatz)
                    if tx:
                        teile.append(tx)
                    vw.extend(v)
                texte[i] = (" ".join(teile), list(dict.fromkeys(vw)))
            else:
                texte[i] = text_mit_verweisen(ws, wortschatz)
        werte: dict[str, str] = {}
        verweise: dict[str, list[str]] = {}
        for i, (text, vw) in texte.items():
            werte[spalten[i]] = text
            if vw:
                verweise[spalten[i]] = vw
        if not any(werte.values()):
            continue
        zeile = {"werte": {s: werte.get(s, "") for s in spalten}, "seite": seite}
        if verbunden_erste:
            zeile["_verbunden"] = True        # erste Spalte über mehrere Zeilen verbunden (nur intern)
        erste = [z for z in zellen_reihe if z.x0 <= kanten[0] + RAND and z.kopf and z.farbe]
        if erste:
            zeile["farbe"] = list(erste[0].farbe)   # farbige Markierung der Zeile (erste Spalte)
        if mit_lage:
            zeile["_lage"] = {spalten[i]: v for i, v in lage.items()}
            zeile["_gruppen"] = gruppen        # je Spalte die Zelle (Seite, Oberkante): verbundene Zellen
        if verweise:
            zeile["fussnoten"] = verweise
        ergebnis.append(zeile)
    return ergebnis


def haenge_an(zeile: dict, rest: dict) -> None:
    for s, v in rest.get("_lage", {}).items():
        zeile.setdefault("_lage", {}).setdefault(s, []).extend(v)
    for s, v in rest["werte"].items():
        if v:
            zeile["werte"][s] = verbinde_zeile(zeile["werte"][s], v) if zeile["werte"][s] else v
    for s, vw in rest.get("fussnoten", {}).items():
        zeile.setdefault("fussnoten", {}).setdefault(s, []).extend(x for x in vw if x not in zeile["fussnoten"][s])
    zeile.setdefault("seiten_folge", []).append(rest["seite"])


def gleicher_kopf(a: list[str], b: list[str]) -> bool:
    """Wiederholter Kopf auf der Folgeseite: gleiche Spaltenzahl, überwiegend gleiche Namen
    (Unterzeilen und verbundene Kopfzellen weichen teils ab)."""
    if len(a) != len(b):
        return False
    gleich = sum(grundname(x) == grundname(y) for x, y in zip(a, b))
    return gleich * 2 > len(a)


def grundname(name: str) -> str:
    return re.sub(r" \(\d+\)$", "", name.split(" / ")[0])


# --- Seite ------------------------------------------------------------------------


def fuege_raster_an(tabellen: list[Tabelle], r: Raster, woerter: list[Wort], seite: int,
                    kontext: str, titel: str = "", mit_lage: bool = False,
                    neue_zeile=None, wortschatz: Wortschatz | None = None) -> Tabelle | None:
    """Liest ein Raster der Seite und hängt es an die vorige Tabelle an (Folgeseite mit
    wiederholtem oder ohne Kopf, gleicher Kontext) oder legt eine neue an.
    ``woerter``: die Wörter der Seite im Raster. ``neue_zeile(vorige, erste)``: entscheidet für
    die erste Zeile einer Folgeseite ohne Wert in der ersten Spalte, ob sie eine eigene Zeile ist
    (True) oder die vorige fortsetzt (False); ohne Angabe gilt die Regel unten. ``wortschatz``:
    Wörter des Dokuments, um Umbrüche mitten im Wort zu erkennen."""
    if echte_kopfzellen(r):
        spalten, kanten, kv, kopf_unten = spaltennamen(r, woerter, wortschatz)
        vorige = tabellen[-1] if tabellen else None
        if (vorige and vorige.kontext == kontext and seite - 1 in vorige.seiten
                and gleicher_kopf(vorige.spalten, spalten)):
            tab = vorige                 # Folgeseite mit wiederholtem Kopf
            spalten = tab.spalten
        else:
            tab = Tabelle(kontext=kontext, titel=titel, spalten=spalten, seiten=[], kopf_fussnoten=kv)
            tabellen.append(tab)
        tab.kanten = kanten
    elif tabellen and tabellen[-1].kontext == kontext:
        tab = tabellen[-1]               # Folgeseite ohne Kopf
        spalten, kanten, kopf_unten = tab.spalten, tab.kanten, r.oben
        if len(r.kanten) == len(kanten):
            kanten = r.kanten            # gleiche Spaltenzahl, aber eigene Lage (anderes Seitenformat)
    else:
        return None
    if seite not in tab.seiten:
        tab.seiten.append(seite)
    neue = datenzeilen(r, spalten, kanten, kopf_unten, woerter, seite, mit_lage, wortschatz)
    # Erste Zeile der Folgeseite ohne Wert in der ersten Spalte: entweder Rest einer über
    # den Seitenwechsel geteilten Zeile oder neue Zeile unter einer über mehrere Zeilen
    # verbundenen ersten Spalte („Masse [kg]“: ungestört, gestört | gesamt, OBIS S. 32/33)
    if (neue and tab.zeilen and tab.zeilen[-1]["seite"] < seite and not neue[0]["werte"][spalten[0]]
            and "zwischentitel" not in neue[0]):
        eigene = (neue_zeile(tab.zeilen[-1], neue[0]) if neue_zeile is not None
                  else tab.zeilen[-1].get("_verbunden"))
        if eigene:
            neue[0]["werte"][spalten[0]] = tab.zeilen[-1]["werte"][spalten[0]]
            vorige = tab.zeilen[-1]
            if "_gruppen" in vorige and "_gruppen" in neue[0]:
                # leere Zellen der neuen Zeile setzen die verbundenen Zellen der Vorseite fort
                for i, s in enumerate(spalten):
                    if not neue[0]["werte"].get(s):
                        neue[0]["_gruppen"][i] = vorige["_gruppen"][i]
        else:
            haenge_an(tab.zeilen[-1], neue.pop(0))
    tab.zeilen.extend(neue)
    return tab


def zeilen_bereinigen(tabellen: list[Tabelle]) -> None:
    """Interne Merkmale der Zeilen entfernen (vor der Ausgabe)."""
    for tb in tabellen:
        for z in tb.zeilen:
            z.pop("_verbunden", None)
            z.pop("_lage", None)
            z.pop("_gruppen", None)


# --- Fußnoten unten auf der Seite ---------------------------------------------------

def marken_verbinden(z_liste: list[list[Wort]]) -> list[list[Wort]]:
    """Eine Fußnotenziffer steht oft etwas höher als ihr Text und bildet eine eigene Zeile
    („8“ bei 489 pt, „Die Artikel-ID …“ bei 492 pt): mit der folgenden Zeile verbinden."""
    ergebnis: list[list[Wort]] = []
    i = 0
    while i < len(z_liste):
        z = z_liste[i]
        if (i + 1 < len(z_liste) and len(z) == 1 and z[0].text.isdigit()
                and z_liste[i + 1][0].oben - z[0].oben < 6 and z[0].x1 <= z_liste[i + 1][0].x0 + 1
                and z[0].groesse < 0.95 * grundgroesse(z_liste[i + 1])):
            ergebnis.append(z + z_liste[i + 1])
            i += 2
            continue
        ergebnis.append(z)
        i += 1
    return ergebnis


def ist_marke(z: list[Wort], grund: float) -> bool:
    """Zeile beginnt mit einer Fußnotenziffer: Ziffern in kleinerer Schrift, hochgestellt
    gegenüber dem folgenden Text (8 pt zu 9 pt, 1–3 pt höher) oder deutlich kleiner."""
    erstes = z[0]
    if not erstes.zeichen or not erstes.zeichen[0][0].isdigit():
        return False
    groesse = erstes.zeichen[0][4] if len(erstes.zeichen[0]) > 4 else erstes.groesse
    if groesse < HOCH * grund:
        return True
    naechstes = next((w for w in z[1:] if w.groesse > groesse), None)
    ziffern = re.match(r"\d+", erstes.text)
    return (naechstes is not None and groesse < 0.95 * naechstes.groesse
            and naechstes.oben - erstes.oben > 1.0 and ziffern is not None and ziffern.group() == erstes.text)


def fussnoten(z_liste: list[list[Wort]]) -> list[tuple[str, str]]:
    """Fußnoten unten auf der Seite: hochgestellte Ziffer am linken Rand, dann Text."""
    ergebnis: list[list] = []
    for z in z_liste:
        erstes = z[0]
        grund = grundgroesse(z)
        teil = zerlege(erstes, grund)
        if ist_marke(z, grund):
            teil = zerlege(erstes, max(grund, erstes.groesse / HOCH + 0.01))
            rest = " ".join([teil.text] + [w.text for w in z[1:]]).strip()
            ergebnis.append([teil.hoch[0], rest])
        elif ergebnis:
            ergebnis[-1][1] = verbinde_zeile(ergebnis[-1][1], " ".join(w.text for w in z))
    return [(n, t) for n, t in ergebnis]


