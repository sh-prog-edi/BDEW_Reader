"""Titelblatt der BDEW-Dokumente aus der Word-Vorlage (Codelisten, EBD …)."""

from __future__ import annotations

import re

from .seite import Seite, zeilen
from .umbruch import verbinde_zeile

_MONATE = {"januar": 1, "februar": 2, "märz": 3, "april": 4, "mai": 5, "juni": 6, "juli": 7, "august": 8,
           "september": 9, "oktober": 10, "november": 11, "dezember": 12}


def datum(text: str) -> str:
    """„19.11.2026“ bleibt; „22. Mai 2015“ → „22.05.2015“; sonst der Text."""
    text = text.strip()
    if m := re.match(r"(\d{1,2})\.\s*([A-Za-zäöü]+)\s+(\d{4})$", text):
        monat = _MONATE.get(m.group(2).lower())
        if monat:
            return f"{int(m.group(1)):02d}.{monat:02d}.{m.group(3)}"
    return text


def titelblatt(seite: Seite) -> dict:
    """Titel (größte Schrift), Version, „Stand:“, Publikations- bzw. Herausgabedatum."""
    d = {"titel": "", "version": "", "stand": "", "publikationsdatum": ""}
    for z in zeilen(seite.woerter):
        zeile = " ".join(w.text for w in z)
        if m := re.match(r"Version:\s*(\S+)", zeile):
            d["version"] = m.group(1)
        elif m := re.match(r"(?:Ursprüngliches\s+)?(?:Publikations|Herausgabe)datum:\s*(.+)$", zeile):
            d["publikationsdatum"] = datum(m.group(1))
        elif m := re.match(r"Stand:\s*(.+)$", zeile):
            d["stand"] = datum(m.group(1))
    groesste = max((w.groesse for w in seite.woerter if any(c.isalpha() for c in w.text)), default=0)
    titel = ""
    for z in zeilen(seite.woerter):
        if max(w.groesse for w in z) >= groesste - 0.5:
            zeile = " ".join(w.text for w in z)
            titel = verbinde_zeile(titel, zeile) if titel else zeile
    d["titel"] = titel
    if not d["stand"]:
        d["stand"] = d["publikationsdatum"]
    return d
