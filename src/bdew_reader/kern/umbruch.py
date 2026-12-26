"""Zeilen einer Zelle verbinden: Silbentrennung, Umbruch ohne Trennstrich.

Gemeinsam für alle Leser mit schmalen Tabellenspalten (AHB, PID-Übersicht …).
"""

from __future__ import annotations

import re

from .seite import Seite, zeilen
from .text import verbinde

# Silbentrennung am Zeilenende („vor-“ + „handen“); Ergänzungsstrich („Ein- und Auszug“)
# und Bindestrich-Ketten („Ad-“ + „hoc-Steuerkanal“) bleiben
_TRENNUNG = re.compile(r"[a-zäöüß]-$")
_SCHLUSSZEICHEN = {'"', "“", ")", '")', "“)", ".", ","}
_BUCHSTABEN = "abcdefghijklmnopqrstuvwxyzäöüß"
_ERGAENZUNG = {"und", "oder", "bzw.", "sowie", "bis"}


# In schmalen Spalten brechen lange Wörter ohne Trennstrich um („normierte|r“,
# „Nachrichtenbeschreibun|g“, „CCYYMMDDHHMMZ|ZZ“). Erkennung: das letzte Wort reicht bis
# an den Spaltenrand, ist lang, und die Folgezeile setzt es in derselben Schreibung fort.
UMBRUCH_RAND = 12.0
# Vorläufige Marke für eine solche Stelle; aufgelöst wird am Ende mit dem
# Wortschatz des ganzen Dokuments (``loese_umbrueche``)
UMBRUCH = "\u200b"
_KURZE_WOERTER = {"zu", "in", "an", "um", "ab", "ob", "im", "am", "da", "so", "ja"}
# Funktionswörter: nie der Rest eines umbrochenen Wortes („Vertragsverhältnis| mehr“)
_EIGENE_WOERTER = {"der", "die", "das", "den", "dem", "des", "und", "oder", "mit", "für", "von", "vom", "zur", "zum",
                   "bei", "nach", "auf", "aus", "ist", "sind", "wird", "werden", "nicht", "mehr", "kein", "eine", "einer",
                   "eines", "bzw"}
UMBRUCH_WORTLAENGE = 8
# Wörter derselben Zelle stehen höchstens so weit auseinander; größere Lücken trennen Spalten
WORTABSTAND = 8.0


def umbruchkante(woerter: list) -> float:
    """Rechte Kante der Zeile, wenn ihr letztes Wort mitten im Wort umbrechen kann, sonst 0.

    Nur ein Wort, das breiter ist als die Spalte, bricht mittendrin um; es beginnt dann die Zeile
    und steht allein darin („Vertragsverhältnis“ hinter „(kein“ rutscht dagegen ganz weiter)."""
    return woerter[-1].x1 if len(woerter) == 1 else 0.0


def _umbruch_ohne_strich(vorher: str, letztes_x1: float, rand: float, danach: str) -> bool:
    if not vorher or not danach:
        return False
    letztes = vorher.rsplit(" ", 1)[-1]
    if letztes_x1 < rand - UMBRUCH_RAND or len(letztes) < UMBRUCH_WORTLAENGE:
        return False
    # Pfade umbrechen auch vor dem Schrägstrich („/maloId/…Negative|/“, PID-Übersicht)
    if letztes.startswith("/") and danach[:1] == "/":
        return True
    if letztes[-1].islower():
        return danach[:1].islower()
    return letztes[-1].isupper() and danach.split(" ", 1)[0].isupper()


def _wortkern(text: str) -> str:
    return text.strip(".,;:()[]„“\"'/")


def _letzter_teil(wort: str) -> str:
    """Letzter Teil einer Zusammensetzung: „Dokumenten-/Nachrichtenausstell“ → „Nachrichtenausstell“."""
    return re.split(r"[-/(+]", wort)[-1]


def _wort_ueber_der_stelle(links: str, rechts: str, wortschatz: set[str]) -> bool:
    """Reicht ein bekanntes Wort über die Umbruchstelle? „…änderungsdat|um“ → „Datum“,
    „Nominierungsersatzverfa|hren“ → „Verfahren“."""
    for n in range(2, len(links)):
        wort = links[-n:] + rechts
        if len(wort) < 5 or not wort.isalpha():
            continue
        # auch in anderer Beugung: „in|stallierter“ → „installierte“
        formen = {wort, wort[:-1]} if len(wort) >= 9 else {wort}
        if {f(w) for w in formen for f in (str.lower, str.capitalize)} & wortschatz:
            return True
    return False


def loese_umbrueche(text: str, wortschatz: set[str], mitten: set[str] | None = None,
                    vollstaendig: set[str] | frozenset[str] = frozenset()) -> str:
    """Löst Marken für Umbrüche ohne Trennstrich auf.

    Zusammengezogen wird, wenn
    - das ganze Wort (oder sein letzter Teil hinter „-“ und „/“) sonst im Dokument vorkommt,
    - ein bekanntes Wort über die Umbruchstelle reicht („…verfa|hren“),
    - das Bruchstück nur 1–2 Buchstaben hat und kein kurzes Wort ist, oder
    - das Bruchstück nirgends mitten in einer Zeile steht, also nur als Rest eines umbrochenen
      Wortes vorkommt („rmeldung“), und das Wort davor nicht für sich steht (``vollstaendig``:
      Wörter, auf die in derselben Zeile ein weiteres folgt; „Vertragsverhältnis| mehr“).
    Sonst steht ein Leerzeichen („Nachrichtenaussteller| bzw.“)."""
    if UMBRUCH not in text:
        return text
    teile = text.split(UMBRUCH)
    ergebnis = teile[0]
    for teil in teile[1:]:
        links = ergebnis.rsplit(" ", 1)[-1]
        rechts = teil.split(" ", 1)[0]
        kern_links = _wortkern(links)
        kern_rechts = _wortkern(re.split(r"[-/):]", rechts)[0])
        ganze = {_wortkern(links + rechts), _letzter_teil(kern_links) + kern_rechts}
        teil_links = _letzter_teil(kern_links)
        steht_allein = kern_links in vollstaendig or (len(teil_links) > 3 and teil_links in vollstaendig)
        nur_rest = mitten is not None and kern_rechts not in mitten
        # Fugen-s hinter einem vollständigen Wort: „Netznutzungsabrechnung|sdaten“
        fuge = nur_rest and kern_rechts[:1] == "s" and kern_rechts[1:].capitalize() in wortschatz
        if (ganze & wortschatz or _wort_ueber_der_stelle(kern_links, kern_rechts, wortschatz)
                or (len(kern_rechts) <= 2 and kern_rechts not in _KURZE_WOERTER) or fuge
                or (nur_rest and not steht_allein and kern_rechts not in _EIGENE_WOERTER)):
            ergebnis += teil
        else:
            ergebnis += " " + teil
    return ergebnis


def wortschatz_der_seite(seite: Seite) -> tuple[set[str], set[str], set[str]]:
    """(alle Wörter, Wörter mitten in einer Zeile, Wörter mit einem Folgewort) der Seite.

    Benachbarte Spalten zählen nicht: Dort ist der Abstand größer als zwischen zwei Wörtern."""
    alle, mitten, vollstaendig = set(), set(), set()
    for z in zeilen(seite.woerter):
        for i, w in enumerate(z):
            k = _wortkern(w.text)
            alle.add(k)
            if i > 0 and w.x0 - z[i - 1].x1 < WORTABSTAND:
                mitten.add(k)
                vollstaendig.add(_wortkern(z[i - 1].text))
    return alle, mitten, vollstaendig


_STRICH = re.compile(r"(?<=[A-Za-zÄÖÜäöüß])-(?: (?=[a-zäöüß]))?(?=[A-Za-zÄÖÜäöüß])")


def berichtige_trennung(text: str, woerter: set[str]) -> str:
    """Nimmt einen Trennstrich vom Zeilenende heraus, der in einem Wort mit eigenem Bindestrich stehen
    geblieben ist: „Ar-tikel-ID“ → „Artikel-ID“, „Ma-BiS-ZP“ → „MaBiS-ZP“ (``verbinde_zeile`` lässt ihn dort
    stehen, weil auch „Ad-|hoc-Steuerkanal“ so umbricht).

    ``woerter`` sind die Wörter des Dokuments, wie sie in einer Zeile stehen. Geändert wird nur, wenn das Wort
    mit dem Strich dort nicht vorkommt, das Wort ohne ihn aber schon – ganz oder bis zum nächsten Bindestrich."""
    for m in reversed(list(_STRICH.finditer(text))):
        links = re.search(r"[^\s/(]*$", text[:m.start()])[0]
        rechts = re.match(r"[^\s/)]*", text[m.end():])[0]
        mit, ohne = _wortkern(links + "-" + rechts), _wortkern(links + rechts)
        teil = _letzter_teil(_wortkern(links)) + _wortkern(rechts.split("-", 1)[0])
        if mit not in woerter and (ohne in woerter or teil in woerter):
            text = text[:m.start()] + text[m.end():]
    return text


_LUECKE_NACH_STRICH = re.compile(r"([A-Za-zÄÖÜäöüß]+-) ([A-ZÄÖÜ][A-Za-zÄÖÜäöüß]*)")


def schliesse_bindestrich(text: str, woerter: set[str]) -> str:
    """Nimmt ein Leerzeichen hinter dem Bindestrich heraus, das das Dokument an anderen Stellen nicht setzt:
    „MP- ID“ → „MP-ID“. „Ein- und Auszug“ bleibt, ebenso Wörter, die nur mit Leerzeichen vorkommen."""
    return _LUECKE_NACH_STRICH.sub(lambda m: m[1] + m[2] if m[1] + m[2] in woerter else m[0], text)


class Wortschatz:
    """Wörter eines ganzen Dokuments, für Umbrüche ohne Trennstrich in Tabellenzellen, deren
    Rand nicht bekannt ist („Überführungszeitreih|en“, „Ebe|ne“)."""

    def __init__(self, seiten: list[Seite] | None = None) -> None:
        self.alle: set[str] = set()
        self.mitten: set[str] = set()
        self.vollstaendig: set[str] = set()
        for seite in seiten or []:
            alle, mitten, volle = wortschatz_der_seite(seite)
            self.alle |= alle
            self.mitten |= mitten
            self.vollstaendig |= volle

    def gehoert_zusammen(self, vorher: str, danach: str) -> bool:
        """Letztes Wort und erstes Wort der Folgezeile sind Teile eines Wortes: Nur das ganze
        Wort kommt sonst vor, keiner der Teile steht für sich."""
        links, rechts = vorher.rsplit(" ", 1)[-1], danach.split(" ", 1)[0]
        kern_links, kern_rechts = _letzter_teil(_wortkern(links)), _wortkern(rechts)
        return (len(kern_links) >= 3 and links[-1:].isalpha() and rechts[:1].islower()
                and kern_links + kern_rechts in self.alle and kern_links not in self.vollstaendig
                and kern_rechts not in self.mitten and kern_rechts not in _EIGENE_WOERTER)


def verbinde_zeile(vorher: str, danach: str, wortschatz: Wortschatz | None = None) -> str:
    """Verbindet Zeilen einer Zelle; hebt die Silbentrennung zwischen Kleinbuchstaben auf."""
    if wortschatz is not None and wortschatz.gehoert_zusammen(vorher, danach):
        return vorher + danach
    erstes = danach.split(" ", 1)[0] if danach else ""
    # Folgewort mit eigenem Bindestrich im Wort: Kette wie „Ad-|hoc-Steuerkanal“,
    # „Lieferanten-ausfall-arbeits-|summen-zeitreihe“, Strich bleibt
    kette = re.search(r"-[A-Za-zÄÖÜäöüß0-9]", erstes) is not None
    # Bindestrich gehört zum Wort: englisch „Self-|billed invoice“, „nicht-|tranchiert“ (EBD 4.3 schreibt es in
    # einer Zeile). Steht das Wort im Dokument ohne Strich, war es eine Silbentrennung.
    anfang = _wortkern(vorher.rsplit(" ", 1)[-1])
    if anfang.lower() in ("self-", "nicht-"):
        kette = kette or wortschatz is None or anfang[:-1] + _wortkern(erstes) not in wortschatz.alle
    if _TRENNUNG.search(vorher) and erstes[:1].islower() and erstes not in _ERGAENZUNG and not kette:
        return vorher[:-1] + danach
    if vorher.endswith("-") and erstes in _ERGAENZUNG:
        return vorher + " " + danach
    # „Ausführungsdatum|/-zeit“, „Gebühren-|/Abgabebetrag“ (nicht bei „GPKE / Ankündigung“)
    if vorher and len(erstes) > 1 and erstes[0] == "/" and vorher[-1] in "-" + _BUCHSTABEN:
        return vorher + danach
    # Satzzeichen allein auf der Folgezeile: „…Verbrauchseinrichtungen|"“
    if vorher and danach in _SCHLUSSZEICHEN:
        return vorher + danach
    # „Syntaxfehler|-meldung“ (nicht bei einem Aufzählungsstrich „- Marktlokationen“)
    if vorher and danach.startswith("-") and danach[1:2].isalpha() and vorher[-1].isalpha():
        return vorher + danach
    # Uhrzeit „1.1.2026 0:|00“ und EDIFACT-Angabe „STS+Z15+Z13+A99:|E_0286“ nach dem Doppelpunkt getrennt
    letztes = vorher.rsplit(" ", 1)[-1]
    if re.fullmatch(r"\d{1,2}:", letztes) and re.match(r"\d\d(?!\d)", danach) or re.fullmatch(r"[A-Z]{3}\+\S*:", letztes):
        return vorher + danach
    return verbinde(vorher, danach)
