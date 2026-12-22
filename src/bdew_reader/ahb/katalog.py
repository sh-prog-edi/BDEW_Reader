"""Bedingungs- und Paketkatalog eines AHB.

Die Spalte „Bedingung“ der Anwendungsübersichten druckt zu jeder Zeile die
Texte der dort verwendeten Bedingungen ab – in jeder Tabelle erneut. Der
Katalog sammelt sie je Nummer, mit allen Fundstellen und – falls die Texte
derselben Nummer voneinander abweichen – allen Varianten.

Die „Übersicht der Pakete“ liefert den Paketkatalog (Paket, Paketvoraussetzung,
Bedingungen); ihre Bedingungstexte fließen ebenfalls in den Bedingungskatalog.

Aufbau siehe docs/PDF_AUFBAU.md, Kap. 3.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

from bdew_reader.kern import Seite, Wort, normalisiere, verbinde, zeilen

_NR_START = re.compile(r"^\[(\d+)\]$")
_PAKET_START = re.compile(r"^\[(\d+)P\]$")
_VERWEIS = re.compile(r"\[(\d+)\]")
_PAKET_VERWEIS = re.compile(r"\[(\d+)P(\d+)?\.\.(\d+)?\]|\[(\d+)P\]")
# Übergreifende Bedingungen (Allgemeine Festlegungen), z. B. [UB1]
_UB_VERWEIS = re.compile(r"\[UB(\d+)\]")

FUSS_BEREICH = 60.0          # Fußzeile: in diesem Bereich und in kleiner Schrift
FUSS_SCHRIFT_MAX = 7.5
SPALTE_TOLERANZ = 3.0        # Wort gehört zur Spalte, wenn es höchstens so weit links der Kante beginnt
ANFANG_TOLERANZ = 4.0        # „[n]“ beginnt einen Eintrag nur direkt an der Spaltenkante
KOPF_ZEILEN_MAX = 25         # Tabellenkopf mit langen Anwendungsfall-Namen: bis zu 13 Zeilen beobachtet


def art_der_bedingung(nr: int) -> str:
    """Art nach Nummernkreis (Allgemeine Festlegungen, Kap. 6.4)."""
    if 1 <= nr <= 499:
        return "voraussetzung"
    if 500 <= nr <= 899:
        return "hinweis"
    if 900 <= nr <= 999:
        return "format"
    if 2000 <= nr <= 2499:
        return "wiederholbarkeit"
    return "sonstige"


@dataclass
class Variante:
    text: str
    seiten: list[int] = field(default_factory=list)
    orte: list[str] = field(default_factory=list)      # "tabelle" | "paketuebersicht"

    def als_dict(self) -> dict:
        return {"text": self.text, "seiten": self.seiten, "orte": sorted(set(self.orte))}


@dataclass
class Bedingung:
    nr: int
    varianten: list[Variante] = field(default_factory=list)

    @property
    def text(self) -> str:
        """Häufigste Fassung (bei Gleichstand die zuerst gefundene)."""
        return max(self.varianten, key=lambda v: len(v.seiten)).text if self.varianten else ""

    def fuege_hinzu(self, text: str, seite: int, ort: str) -> None:
        schluessel = _vergleichstext(text)
        for v in self.varianten:
            if _vergleichstext(v.text) == schluessel:
                if seite not in v.seiten:
                    v.seiten.append(seite)
                v.orte.append(ort)
                return
        self.varianten.append(Variante(text=text, seiten=[seite], orte=[ort]))

    def als_dict(self) -> dict:
        seiten = sorted({s for v in self.varianten for s in v.seiten})
        return {
            "nr": self.nr,
            "art": art_der_bedingung(self.nr),
            "text": self.text,
            "seiten": seiten,
            "varianten": [v.als_dict() for v in self.varianten] if len(self.varianten) > 1 else [],
        }


def _vergleichstext(text: str) -> str:
    """Für den Vergleich zweier Fassungen: Leerraum und Silbentrennung ignorieren."""
    return re.sub(r"[\s\-‐]", "", normalisiere(text))


@dataclass
class Paket:
    nr: int
    voraussetzung: str = ""
    bedingungen: list[int] = field(default_factory=list)
    hinweis: str = ""                 # Text ohne Bedingungsnummer (z. B. beim Standardpaket [1P])
    seite: int = 0

    def als_dict(self) -> dict:
        return {"nr": f"{self.nr}P", "voraussetzung": self.voraussetzung,
                "bedingungen": self.bedingungen, "hinweis": self.hinweis, "seite": self.seite}


@dataclass
class Tabellenkopf:
    oben: float                   # Oberkante der Kopfzeile
    koerper_ab: float             # erste Zeile des Tabelleninhalts
    bedingung_x: float            # linke Kante der Spalte „Bedingung“
    pruefi_x: float               # ab hier werden Verweise gesucht (Spalte „Beschreibung“)
    pruefis: list[str] = field(default_factory=list)
    bedingung_erschlossen: bool = False   # Überschrift „Bedingung“ fehlt im Dokument
    bis: float = math.inf                  # Ende des Tabellenbereichs auf der Seite
    fortsetzung: bool = False              # Kopf der Vorseite übernommen (kein eigener Kopf)


def _ist_fusszeile(seite: Seite, zeile: list[Wort]) -> bool:
    return zeile[0].oben >= seite.hoehe - FUSS_BEREICH and all(w.groesse <= FUSS_SCHRIFT_MAX for w in zeile)


def finde_tabellenkopf(seite: Seite) -> Tabellenkopf | None:
    """Kopf einer Anwendungsübersicht: „EDIFACT Struktur | Beschreibung | … | Bedingung“.

    In einzelnen Tabellen fehlt die Überschrift „Bedingung“, obwohl die Spalte
    gefüllt ist; ihre Kante wird dann aus dem Inhalt erschlossen
    (``bedingung_erschlossen``). Ohne Inhalt liegt sie am rechten Seitenrand.
    """
    zs = zeilen(seite.woerter)
    for i, z in enumerate(zs):
        texte = [w.text for w in z]
        if texte[:2] != ["EDIFACT", "Struktur"]:
            continue
        beschreibung = next((w for w in z if w.text == "Beschreibung"), None)
        # Verweise in den Prüfi-Spalten: Ausdrücke beginnen teils weit links der
        # Prüfi-Nummer; ausgewertet wird daher alles ab der Spalte „Beschreibung“
        # (eckige Klammern kommen dort praktisch nicht vor).
        pruefi_x = beschreibung.x0 if beschreibung is not None else z[0].x0
        koerper_ab = z[0].unten
        pruefis: list[str] = []
        pruefi_rechts = z[-1].x1
        for z2 in zs[i + 1:i + KOPF_ZEILEN_MAX]:
            t2 = [w.text for w in z2]
            if t2 and t2[0] == "Prüfidentifikator":
                nummern = [w for w in z2[1:] if re.fullmatch(r"\d{5}", w.text)]
                pruefis = [w.text for w in nummern]
                if nummern:
                    pruefi_rechts = nummern[-1].x1
                koerper_ab = z2[0].unten
                break
        else:
            # ohne Prüfi-Zeile (APERAK) bzw. leere Zeile (CONTRL): Kopf endet vor der ersten
            # Zeile, die in der Spalte „EDIFACT Struktur“ beginnt
            grenze = beschreibung.x0 if beschreibung else z[0].x0 + 50
            for z2 in zs[i + 1:i + 10]:
                if z2[0].x0 < grenze - 5:
                    break
                koerper_ab = z2[0].unten
        if "Bedingung" in texte:
            return Tabellenkopf(oben=z[0].oben, koerper_ab=koerper_ab, bedingung_x=z[texte.index("Bedingung")].x0,
                                pruefi_x=pruefi_x, pruefis=pruefis)
        rumpf = [w for z2 in zs if z2[0].oben > koerper_ab and not _ist_fusszeile(seite, z2) for w in z2]
        kante = _erschliesse_spalte(rumpf, pruefi_rechts)
        return Tabellenkopf(oben=z[0].oben, koerper_ab=koerper_ab,
                            bedingung_x=kante if kante is not None else seite.breite,
                            pruefi_x=pruefi_x, pruefis=pruefis, bedingung_erschlossen=kante is not None)
    return None


def _erschliesse_spalte(woerter: list[Wort], rechts_von: float) -> float | None:
    """Linke Kante der Spalte „Bedingung“ ohne Überschrift: häufigste linke Wortkante
    rechts der letzten Prüfi-Nummer (Text dort ist linksbündig, in den Prüfi-Spalten
    zentriert). Mindestens drei Wörter müssen an der Kante stehen."""
    kanten: dict[int, list[float]] = {}
    for w in woerter:
        if w.x0 > rechts_von + 5:
            kanten.setdefault(round(w.x0), []).append(w.x0)
    if not kanten:
        return None
    haeufigste = max(kanten, key=lambda k: (len(kanten[k]), -k))
    if len(kanten[haeufigste]) < 3:
        return None
    return min(x for k, xs in kanten.items() if abs(k - haeufigste) <= 1 for x in xs)


# Tabellentext ist 8–9 pt groß, Kapitelüberschriften und Fließtext 12 pt
UEBERSCHRIFT_MIN = 11.0


def _ist_ueberschrift(zeile: list[Wort]) -> bool:
    return max(w.groesse for w in zeile) >= UEBERSCHRIFT_MIN


def _koerper(seite: Seite, kopf: Tabellenkopf) -> list[list[Wort]]:
    return [z for z in zeilen(seite.woerter)
            if kopf.koerper_ab < z[0].oben < kopf.bis and not _ist_fusszeile(seite, z)]


# Kopfzeile jeder Seite („MSCONS Anwendungshandbuch“): klein, ganz oben
KOPFZEILE_BEREICH = 70.0


def fortsetzung(seite: Seite, vorher: Tabellenkopf, eigener: Tabellenkopf | None) -> Tabellenkopf | None:
    """Tabelle der Vorseite, die ohne wiederholten Kopf weiterläuft.

    Bereich: unter der Seitenkopfzeile bis zur ersten Kapitelüberschrift bzw. bis
    zum eigenen Tabellenkopf der Seite. Beginnt der Bereich mit einer Überschrift,
    endet die Tabelle mit der Vorseite (kein Ergebnis).
    """
    ende = eigener.oben if eigener is not None else math.inf
    oben = 0.0
    erste = None
    for z in zeilen(seite.woerter):
        if z[0].oben >= ende or _ist_fusszeile(seite, z):
            continue
        if z[0].oben < KOPFZEILE_BEREICH and all(w.groesse <= FUSS_SCHRIFT_MAX for w in z):
            oben = max(oben, z[0].unten)
            continue
        if erste is None:
            if _ist_ueberschrift(z):
                return None
            erste = z
        elif _ist_ueberschrift(z):
            ende = min(ende, z[0].oben)
            break
    if erste is None:
        return None
    return Tabellenkopf(oben=oben, koerper_ab=oben, bedingung_x=vorher.bedingung_x, pruefi_x=vorher.pruefi_x,
                        pruefis=[], bedingung_erschlossen=False, bis=ende, fortsetzung=True)


# Vor einer Nummer in der Zeile: Verweis im Text, kein neuer Eintrag
_VERWEISWOERTER = {"gemäß", "siehe", "vgl.", "Bedingung", "Bedingungen", "nach"}
# Nach einem Operator setzt sich ein Ausdruck im Text fort („[266] ∧ [479] …“)
_OPERATOREN = {"∧", "∨", "⊻", "(", "und", "oder"}
_KEIN_NEUER_EINTRAG = _VERWEISWOERTER | _OPERATOREN

# Silbentrennung am Zeilenende („vor-“ + „handen“); Ergänzungsstrich („Ein- und Auszug“)
# und Bindestrich-Ketten („Ad-“ + „hoc-Steuerkanal“) bleiben
_TRENNUNG = re.compile(r"[a-zäöüß]-$")
_ERGAENZUNG = {"und", "oder", "bzw.", "sowie", "bis"}


def verbinde_zeile(vorher: str, danach: str) -> str:
    """Verbindet Zeilen einer Zelle; hebt die Silbentrennung zwischen Kleinbuchstaben auf."""
    erstes = danach.split(" ", 1)[0] if danach else ""
    # Folgewort mit eigenem Bindestrich: Kette wie „Ad-hoc-Steuerkanal“, Strich bleibt
    if _TRENNUNG.search(vorher) and erstes[:1].islower() and erstes not in _ERGAENZUNG and "-" not in erstes:
        return vorher[:-1] + danach
    if vorher.endswith("-") and erstes in _ERGAENZUNG:
        return vorher + " " + danach
    return verbinde(vorher, danach)


def lies_bedingungsspalte(seite: Seite, kopf: Tabellenkopf) -> tuple[str, list[tuple[int, str]]]:
    """Einträge der Spalte „Bedingung“ auf einer Tabellenseite.

    Ein Eintrag beginnt mit „[n]“ an der Spaltenkante oder mitten in der Zeile
    („… anzugeben ist [541] Hinweis: …“), außer ein Verweiswort steht davor.
    Ergebnis: (Übertrag, [(nr, text), …]) – Übertrag ist Text vor dem ersten
    Eintrag, der zum letzten Eintrag der Vorseite gehört (Zelle über Seitenumbruch).
    Eine Kapitelüberschrift (≥ 11 pt) schließt die offene Zelle.
    """
    uebertrag = ""
    eintraege: list[list] = []
    geschlossen = False          # nach einer Überschrift gehört Folgetext zu keiner Zelle
    letztes = ""                 # letztes Wort der Spalte (auch aus der Vorzeile)
    for z in _koerper(seite, kopf):
        if _ist_ueberschrift(z):
            geschlossen = True
            continue
        spalte = [w for w in z if w.x0 >= kopf.bedingung_x - SPALTE_TOLERANZ]
        stueck: list[str] = []

        def abschliessen() -> None:
            nonlocal uebertrag
            if not stueck:
                return
            text = " ".join(stueck)
            if geschlossen:
                pass
            elif eintraege:
                eintraege[-1][1] = verbinde_zeile(eintraege[-1][1], text)
            else:
                uebertrag = verbinde_zeile(uebertrag, text)
            stueck.clear()

        for i, w in enumerate(spalte):
            m = _NR_START.match(w.text)
            beginnt = m and letztes not in _KEIN_NEUER_EINTRAG and (
                i > 0 or w.x0 <= kopf.bedingung_x + ANFANG_TOLERANZ
            )
            letztes = w.text
            if beginnt:
                abschliessen()
                geschlossen = False
                eintraege.append([int(m.group(1)), ""])
            else:
                stueck.append(w.text)
        abschliessen()
    return uebertrag, [(nr, t) for nr, t in eintraege]


def verweise_in_pruefispalten(seite: Seite, kopf: Tabellenkopf) -> tuple[set[int], set[int], set[int]]:
    """Bedingungs-, Paket- und UB-Nummern, die in den Prüfi-Spalten verwendet werden."""
    bedingungen: set[int] = set()
    pakete: set[int] = set()
    ub: set[int] = set()
    for z in _koerper(seite, kopf):
        text = " ".join(w.text for w in z if kopf.pruefi_x <= w.x0 < kopf.bedingung_x - SPALTE_TOLERANZ)
        for m in _PAKET_VERWEIS.finditer(text):
            pakete.add(int(m.group(1) or m.group(4)))
        ub.update(int(n) for n in _UB_VERWEIS.findall(text))
        ohne_pakete = _PAKET_VERWEIS.sub(" ", text)
        bedingungen.update(int(n) for n in _VERWEIS.findall(ohne_pakete))
    return bedingungen, pakete, ub


# --- Übersicht der Pakete -------------------------------------------------

@dataclass
class Paketkopf:
    koerper_ab: float
    paket_x: float
    voraussetzung_x: float
    bedingungen_x: float


def finde_paketkopf(seite: Seite) -> Paketkopf | None:
    for z in zeilen(seite.woerter):
        texte = [w.text for w in z]
        if texte[:1] == ["Paket"] and "Bedingungen" in texte and any(t.startswith("Paketvoraussetzung") for t in texte):
            return Paketkopf(
                koerper_ab=z[0].unten,
                paket_x=z[0].x0,
                voraussetzung_x=next(w.x0 for w in z if w.text.startswith("Paketvoraussetzung")),
                bedingungen_x=z[texte.index("Bedingungen")].x0,
            )
    return None


def lies_paketseiten(seiten: list[tuple[Seite, Paketkopf]]) -> tuple[list[Paket], list[tuple[int, str, int]]]:
    """Liest die Übersicht der Pakete (auch über mehrere Seiten).

    Die Übersicht endet an der nächsten Kapitelüberschrift (≥ 11 pt), auch mitten
    auf der Seite.
    Ergebnis: (Pakete, Bedingungstexte [(nr, text, seite), …] der Spalte „Bedingungen“).
    """
    pakete: list[Paket] = []
    texte: list[list] = []
    for seite, kopf in seiten:
        for z in zeilen(seite.woerter):
            if z[0].oben <= kopf.koerper_ab or _ist_fusszeile(seite, z):
                continue
            if _ist_ueberschrift(z):
                return pakete, [(nr, t, s) for nr, t, s in texte]
            paket = [w for w in z if w.x0 < kopf.voraussetzung_x - SPALTE_TOLERANZ]
            voraus = [w for w in z if kopf.voraussetzung_x - SPALTE_TOLERANZ <= w.x0 < kopf.bedingungen_x - SPALTE_TOLERANZ]
            bed = [w for w in z if w.x0 >= kopf.bedingungen_x - SPALTE_TOLERANZ]
            if paket:
                m = _PAKET_START.match(paket[0].text)
                if m:
                    pakete.append(Paket(nr=int(m.group(1)), seite=seite.nummer))
            if not pakete:
                continue
            p = pakete[-1]
            if voraus:
                v = " ".join(w.text for w in voraus)
                if v != "--":
                    p.voraussetzung = verbinde(p.voraussetzung, v)
            if bed:
                m = _NR_START.match(bed[0].text)
                if m and bed[0].x0 <= kopf.bedingungen_x + ANFANG_TOLERANZ:
                    nr = int(m.group(1))
                    texte.append([nr, " ".join(w.text for w in bed[1:]), seite.nummer])
                    if nr not in p.bedingungen:
                        p.bedingungen.append(nr)
                elif texte and texte[-1][0] in p.bedingungen:
                    texte[-1][1] = verbinde_zeile(texte[-1][1], " ".join(w.text for w in bed))
                else:
                    p.hinweis = verbinde_zeile(p.hinweis, " ".join(w.text for w in bed))
    return pakete, [(nr, t, s) for nr, t, s in texte]
