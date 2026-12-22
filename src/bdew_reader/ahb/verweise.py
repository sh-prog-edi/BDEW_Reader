"""Verweise des AHB auf andere Dokumente (EBD, Codelisten).

Der AHB-Leser löst Verweise nicht auf, sondern hält sie wörtlich mit Fundstelle
fest; verknüpft wird im Cockpit, sobald die Kataloge der anderen Leser vorliegen.

Erkannte Formen:

- ``ebd``: Kennung ``E_nnnn`` („EBD Nr. E_0406“, „AJT DE1082 = E_0406“)
- ``codeliste_nr``: Kennungen ``G_nnnn`` (Gas), ``S_nnnn`` (Strom) und ``GS_nnn`` (beide)
  („Codeliste Gas Nr. G_0049“, „AJT+Z61+S_0109“)
- ``codeliste``: benannte Codelisten („Codeliste der Konfigurationen im
  Kapitel 4“), mit Kapitel, falls angegeben
"""

from __future__ import annotations

import re

_EBD = re.compile(r"\bE_\d{4}(?!\d)")
_CODELISTE_NR = re.compile(r"\b(GS|G|S)_\d{3,4}(?!\d)")
_SPARTE = {"G": "Gas", "S": "Strom", "GS": "Gas und Strom"}

# „Codeliste der <Name> [im|aus dem] [Kapitel|Kap.] <n>“; der Name endet vor einem
# Füll-/Verbwort oder Satzzeichen
_CODELISTE = re.compile(r"Codeliste\s+(der|des)\s+(.+)")
_NAME_ENDE = {
    "im", "in", "aus", "Kapitel", "Kap", "Kap.", "mit", "erlaubt", "vorhanden", "sind", "ist", "um",
    "sofern", "anzugeben", "erfüllen", "definiert", "enthält", "des", "dem", "der", "wird", "werden",
    "sein", "gemäß", "zu", "oder", "bzw.", "e=Tarif:", "nach", "ein", "eine", "einen", "einem",
}
_KAPITEL = re.compile(r"^(?:im\s+|aus\s+dem\s+|in\s+)?(?:Kapitel|Kap\.?)\s*(\d+(?:\.\d+)*)")
_SATZZEICHEN = ",;:()\"„“”'"


def _codeliste_name(rest: str) -> tuple[str, str]:
    """Name und Kapitel aus dem Text nach „Codeliste der“."""
    woerter = rest.split()
    name: list[str] = []
    for i, w in enumerate(woerter):
        kern = w.strip(_SATZZEICHEN)
        if i > 0 and (kern in _NAME_ENDE or w in _NAME_ENDE or re.match(r"Kap(?:itel|\.)", kern)):
            break
        if not kern:
            break
        name.append(kern.rstrip("."))
        if w != kern or w.endswith(".") or len(name) >= 8:
            break
    nach = " ".join(woerter[len(name):])
    m = _KAPITEL.match(nach)
    return " ".join(name), (m.group(1) if m else "")


def finde_verweise(text: str) -> list[dict]:
    """Alle Verweise in einem Text: [{"art", "kennung"|"name", "sparte"?, "kapitel"?}]."""
    gefunden: list[dict] = []
    for m in _EBD.finditer(text):
        gefunden.append({"art": "ebd", "kennung": m.group(0)})
    for m in _CODELISTE_NR.finditer(text):
        gefunden.append({"art": "codeliste_nr", "kennung": m.group(0), "sparte": _SPARTE[m.group(1)]})
    for m in re.finditer(r"Codeliste\s+(?:der|des)\s+", text):
        name, kapitel = _codeliste_name(text[m.end():])
        if name:
            v = {"art": "codeliste", "name": f"Codeliste {text[m.start():m.end()].split()[1]} {name}"}
            if kapitel:
                v["kapitel"] = kapitel
            gefunden.append(v)
    return gefunden


class Verweissammlung:
    """Sammelt Verweise mit Fundstellen und liefert das Inventar."""

    def __init__(self) -> None:
        self._eintraege: dict[tuple, dict] = {}

    def aus_text(self, text: str, fundstelle: dict) -> None:
        for v in finde_verweise(text):
            schluessel = (v["art"], v.get("kennung") or v.get("name"))
            e = self._eintraege.setdefault(schluessel, {k: v[k] for k in v if k != "kapitel"} | {
                "kapitel": [], "fundstellen": []})
            if v.get("kapitel") and v["kapitel"] not in e["kapitel"]:
                e["kapitel"].append(v["kapitel"])
            if fundstelle not in e["fundstellen"]:
                e["fundstellen"].append(fundstelle)

    def als_dict(self) -> dict:
        ergebnis: dict[str, list] = {"ebd": [], "codeliste_nr": [], "codeliste": []}
        for (art, _), e in sorted(self._eintraege.items(), key=lambda x: (x[0][0], x[0][1])):
            d = {k: v for k, v in e.items() if k != "art" and (k != "kapitel" or v)}
            d["anzahl"] = len(e["fundstellen"])
            ergebnis[art].append(d)
        return ergebnis
