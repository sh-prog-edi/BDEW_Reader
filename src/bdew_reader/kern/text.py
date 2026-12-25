"""Text-Bereinigung für alle Leser.

Die BDEW-Dokumente sind aus Word erzeugt. Beim Auslesen fallen an:
Ligaturen (ﬀ, ﬁ …), geschützte Leerzeichen, weiche Trennstriche und
unsichtbarer weißer Text. Diese Funktionen behandeln das einheitlich.
"""

from __future__ import annotations

import re
import unicodedata

_LEERRAUM = re.compile(r"\s+")

# Zeichen, die NFKC nicht oder nicht passend behandelt
_ERSATZ = {
    "\u00ad": "",   # weicher Trennstrich
    "\u200b": "",   # Leerzeichen ohne Breite
    "\ufeff": "",   # Byte-Order-Mark
    "1\u20444": "¼", "1\u20442": "½", "3\u20444": "¾",   # NFKC zerlegt „¼ h-Werte“ in „1⁄4 h-Werte“
}


def normalisiere(text: str) -> str:
    """Bereinigt einen Text: NFKC (löst Ligaturen auf), entfernt unsichtbare
    Zeichen und fasst Leerraum zu einfachen Leerzeichen zusammen."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    for alt, neu in _ERSATZ.items():
        text = text.replace(alt, neu)
    return _LEERRAUM.sub(" ", text).strip()


def ist_weiss(farbe) -> bool:
    """True, wenn eine pdfplumber-Füllfarbe Weiß ist.

    Formen: Grau ``(1.0,)``, RGB ``(1.0, 1.0, 1.0)``, CMYK ``(0, 0, 0, 0)``.
    Weißer Text ist unsichtbar und wird verworfen (Beispiel: Reste einer
    Konsultationsfassung auf dem Titelblatt).
    """
    if farbe is None:
        return False
    if isinstance(farbe, (int, float)):
        farbe = (farbe,)
    try:
        werte = tuple(float(w) for w in farbe)
    except (TypeError, ValueError):
        return False
    if len(werte) in (1, 3):
        return all(w >= 0.99 for w in werte)
    if len(werte) == 4:
        return all(w <= 0.01 for w in werte)
    return False


def ist_grau(farbe, wert: float = 0.502, toleranz: float = 0.01) -> bool:
    """True für einfarbiges Grau mit dem angegebenen Wert (Legende im MIG)."""
    if farbe is None:
        return False
    if isinstance(farbe, (int, float)):
        farbe = (farbe,)
    try:
        werte = tuple(float(w) for w in farbe)
    except (TypeError, ValueError):
        return False
    if len(werte) == 1:
        return abs(werte[0] - wert) <= toleranz
    if len(werte) == 3:
        return all(abs(w - wert) <= toleranz for w in werte)
    return False


_DOPPELTES_TREMA = re.compile(r"([äöüÄÖÜ])\u0308 ?")


def trenne_zeichen(text: str) -> str:
    """Entfernt ein zweites, einzeln gesetztes Trema samt Lücke („Ü̈ bertragungsweg“)."""
    return _DOPPELTES_TREMA.sub(r"\1", text)


_ENDE_TRENNUNG = re.compile(r"\S[-/]$")
_ENDE_ZAHL = re.compile(r"\d[.,]$")


def verbinde(alt: str, neu: str, trenner: str = " ") -> str:
    """Hängt die Folgezeile ``neu`` an ``alt`` an.

    Endet ``alt`` mit einem an ein Wort gebundenen Bindestrich oder Schrägstrich
    (Zeilenumbruch in „Dokumenten-/Nachrichtenname“, „Nachrichten-Kopfsegment“),
    wird ohne Leerzeichen angefügt. Ein frei stehender Bindestrich („Verfahren -
    Exit“) bleibt mit Leerzeichen, außer die Fortsetzung beginnt klein
    („bzw. -absender“).
    """
    if not alt:
        return neu
    if not neu:
        return alt
    if trenner == " ":
        if _ENDE_TRENNUNG.search(alt):
            return alt + neu
        if alt.endswith(" -") and neu[:1].islower():
            return alt + neu
        if _ENDE_ZAHL.search(alt) and neu[:1].isdigit():   # „]50.“ / „000 kWh/a“
            return alt + neu
    return f"{alt}{trenner}{neu}"
