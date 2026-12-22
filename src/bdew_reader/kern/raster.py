"""Tabellen aus Zellrahmen und Zellhintergründen einer Seite (Zellraster).

Die BDEW-Dokumente aus Word zeichnen Tabellen auf zwei Arten, oft gemischt:
- jede Zelle als gefülltes Rechteck (Kopfzellen farbig, Datenzellen weiß), darin ein
  kleineres Rechteck für den Textbereich (Innenabstand ca. 4 pt);
- Zellrahmen als dünne Linien (0,48 pt), Datenzellen ohne Füllung.

Vorgehen wie bei einem Gitter:
1. Kanten sammeln: Linien und die Ränder der äußeren Füllflächen.
2. Zusammenhängende Kanten bilden eine Tabelle.
3. Alle x- und y-Lagen (auf 1 pt zusammengefasst) ergeben Elementarzellen; benachbarte
   Elementarzellen ohne trennende Kante werden zu einer Zelle verbunden (verbundene
   Zellen im Kopf, mehrzeilige Zellen).
4. Eine Zelle ist Kopf, wenn ihre Mitte in einer farbigen (nicht weißen) Fläche liegt.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .seite import Flaeche, Seite, Wort
from .text import ist_weiss

KANTE = 1.0        # pt: Lagen näher als das gelten als eine
BERUEHRT = 1.5     # pt: Kanten mit kleinerem Abstand hängen zusammen
MIN_ZELLE = 3.0    # pt: kleinere Flächen sind keine Zellen
LINIE = 1.5        # pt: Rahmen als Linie oder schmales Rechteck (0,48 pt bzw. 0,8 pt)
MIN_ELEMENTE = 2   # Tabellen mit weniger Zellen werden verworfen (Logo, Unterstreichung)


@dataclass
class Zelle:
    x0: float
    oben: float
    x1: float
    unten: float
    kopf: bool                     # farbig hinterlegt
    von: int = 0                   # erste überdeckte Spalte
    bis: int = 0                   # letzte überdeckte Spalte (einschließlich)
    farbe: tuple = ()              # Füllfarbe, wenn farbig hinterlegt

    @property
    def mitte_y(self) -> float:
        return (self.oben + self.unten) / 2


@dataclass
class Raster:
    x0: float
    oben: float
    x1: float
    unten: float
    kanten: list[float]            # Spaltenkanten von links nach rechts (n+1 für n Spalten)
    zellen: list[Zelle] = field(default_factory=list)

    @property
    def spalten(self) -> int:
        return len(self.kanten) - 1


@dataclass
class _Kante:
    waagerecht: bool
    lage: float                    # y bei waagerechten, x bei senkrechten Kanten
    von: float
    bis: float


def _innen(a: Flaeche, b: Flaeche) -> bool:
    """a liegt in b und ist kleiner (Textbereich einer Zelle)."""
    return (b.x0 <= a.x0 + 0.3 and b.x1 >= a.x1 - 0.3 and b.oben <= a.oben + 0.3 and b.unten >= a.unten - 0.3
            and (b.x1 - b.x0 > a.x1 - a.x0 + 1.0 or b.unten - b.oben > a.unten - a.oben + 1.0))


def _lagen(werte: list[float]) -> list[float]:
    ergebnis: list[float] = []
    for w in sorted(werte):
        if ergebnis and w - ergebnis[-1] < KANTE:
            continue
        ergebnis.append(w)
    return ergebnis


def _naechste(lagen: list[float], w: float) -> int:
    return min(range(len(lagen)), key=lambda i: abs(lagen[i] - w))


def _kanten_der_seite(seite: Seite) -> tuple[list[_Kante], list[Flaeche]]:
    flaechen = [f for f in seite.flaechen if f.x1 - f.x0 >= MIN_ZELLE and f.unten - f.oben >= MIN_ZELLE]
    aussen = [f for f in flaechen if not any(g is not f and _innen(f, g) for g in flaechen)]
    kanten: list[_Kante] = []
    for f in aussen:
        kanten += [_Kante(True, f.oben, f.x0, f.x1), _Kante(True, f.unten, f.x0, f.x1),
                   _Kante(False, f.x0, f.oben, f.unten), _Kante(False, f.x1, f.oben, f.unten)]
    for l in seite.linien:
        breite, hoehe = l.x1 - l.x0, l.unten - l.oben
        if hoehe <= LINIE and breite > hoehe:
            kanten.append(_Kante(True, (l.oben + l.unten) / 2, l.x0, l.x1))
        elif breite <= LINIE and hoehe > breite:
            kanten.append(_Kante(False, (l.x0 + l.x1) / 2, l.oben, l.unten))
    # Linien über die ganze Seitenbreite (Kopf-/Fußlinie) gehören zu keiner Tabelle
    kanten = [k for k in kanten if not (k.waagerecht and k.bis - k.von > seite.breite * 0.95)]
    return kanten, aussen


def _beruehren(a: _Kante, b: _Kante) -> bool:
    if a.waagerecht == b.waagerecht:
        return abs(a.lage - b.lage) < BERUEHRT and a.von <= b.bis + BERUEHRT and b.von <= a.bis + BERUEHRT
    w, s = (a, b) if a.waagerecht else (b, a)
    return (w.von - BERUEHRT <= s.lage <= w.bis + BERUEHRT
            and s.von - BERUEHRT <= w.lage <= s.bis + BERUEHRT)


def _gruppen(kanten: list[_Kante]) -> list[list[_Kante]]:
    eltern = list(range(len(kanten)))

    def wurzel(i: int) -> int:
        while eltern[i] != i:
            eltern[i] = eltern[eltern[i]]
            i = eltern[i]
        return i

    # nach Lage vorsortieren, damit die Paarprüfung klein bleibt
    for i, a in enumerate(kanten):
        for j in range(i + 1, len(kanten)):
            b = kanten[j]
            if _beruehren(a, b):
                eltern[wurzel(i)] = wurzel(j)
    gruppen: dict[int, list[_Kante]] = {}
    for i, k in enumerate(kanten):
        gruppen.setdefault(wurzel(i), []).append(k)
    return list(gruppen.values())


def _bedeckt(kanten: list[_Kante], waagerecht: bool, lage: float, a: float, b: float) -> bool:
    """Liegt auf ``lage`` eine Kante, die den Abschnitt a..b (überwiegend) bedeckt?"""
    mitte = (a + b) / 2
    for k in kanten:
        if k.waagerecht == waagerecht and abs(k.lage - lage) < KANTE and k.von - BERUEHRT <= mitte <= k.bis + BERUEHRT:
            return True
    return False


def raster_der_seite(seite: Seite, min_zellen: int = MIN_ELEMENTE) -> list[Raster]:
    """Alle Tabellen der Seite, von oben nach unten."""
    alle, flaechen = _kanten_der_seite(seite)
    farbig = [f for f in flaechen if not ist_weiss(f.farbe)]
    ergebnis = []
    for g in _gruppen(alle):
        xs = _lagen([k.lage for k in g if not k.waagerecht])
        # senkrechte Rahmen reichen teils über die letzte waagerechte Linie hinaus (letzte
        # Zeile ohne unteren Rahmen): deren Enden begrenzen die Tabelle ebenfalls
        ys = _lagen([k.lage for k in g if k.waagerecht]
                    + [k.von for k in g if not k.waagerecht] + [k.bis for k in g if not k.waagerecht])
        if len(xs) < 2 or len(ys) < 2:
            continue
        nx, ny = len(xs) - 1, len(ys) - 1
        # Elementarzellen verbinden, wo keine trennende Kante liegt
        eltern = {(i, j): (i, j) for i in range(nx) for j in range(ny)}

        def wurzel(p):
            while eltern[p] != p:
                eltern[p] = eltern[eltern[p]]
                p = eltern[p]
            return p
        for j in range(ny):
            for i in range(nx - 1):
                if not _bedeckt(g, False, xs[i + 1], ys[j], ys[j + 1]):
                    eltern[wurzel((i, j))] = wurzel((i + 1, j))
        for i in range(nx):
            for j in range(ny - 1):
                if not _bedeckt(g, True, ys[j + 1], xs[i], xs[i + 1]):
                    eltern[wurzel((i, j))] = wurzel((i, j + 1))
        teile: dict[tuple, list[tuple[int, int]]] = {}
        for p in eltern:
            teile.setdefault(wurzel(p), []).append(p)
        zellen = []
        for elemente in teile.values():
            i0, i1 = min(p[0] for p in elemente), max(p[0] for p in elemente)
            j0, j1 = min(p[1] for p in elemente), max(p[1] for p in elemente)
            if len(elemente) != (i1 - i0 + 1) * (j1 - j0 + 1):
                continue                    # kein Rechteck: Rand außerhalb der Tabelle
            z = Zelle(x0=xs[i0], oben=ys[j0], x1=xs[i1 + 1], unten=ys[j1 + 1], kopf=False, von=i0, bis=i1)
            if z.x1 - z.x0 < MIN_ZELLE or z.unten - z.oben < MIN_ZELLE:
                continue
            mx, my = (z.x0 + z.x1) / 2, z.mitte_y
            treffer = [f for f in farbig if f.x0 <= mx <= f.x1 and f.oben <= my <= f.unten]
            z.kopf = bool(treffer)
            if treffer:
                z.farbe = treffer[0].farbe
            zellen.append(z)
        if len(zellen) < min_zellen:
            continue
        zellen.sort(key=lambda z: (round(z.oben, 1), z.x0))
        ergebnis.append(Raster(x0=xs[0], oben=ys[0], x1=xs[-1], unten=ys[-1], kanten=xs, zellen=zellen))
    return sorted(ergebnis, key=lambda r: r.oben)


def in_zelle(w: Wort, z: Zelle | Raster) -> bool:
    """Wortmitte liegt in der Zelle."""
    mx, my = (w.x0 + w.x1) / 2, (w.oben + w.unten) / 2
    return z.x0 <= mx <= z.x1 and z.oben <= my <= z.unten
