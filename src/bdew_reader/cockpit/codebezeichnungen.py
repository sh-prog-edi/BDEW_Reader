"""Klartext zu den Codes der Codelisten: „9990001000053“ → „Leistung“.

Die Tabellen benennen ihre Codes verschieden: „Bezeichnung“ (Konfigurationen, Artikel-ID), „Artikel“
(Artikelnummern), „Verwendungszweck“, „Medium“. OBIS-Kennzahlen haben keine Bezeichnung; sie ergibt sich
aus „Hinweise“ bzw. aus Messgröße, Werteart und Spaltenkopf („Wirkleistung, Maximum, Bezug (+)“).

Steht ein Code in mehreren Tabellen, gilt die erste mit Bezeichnung.
"""

from __future__ import annotations

import re

from .codeliste_pruefi import codes_der_zeile

_NAME = ("Bezeichnung", "Beschreibung", "Verwendungszweck", "Medium", "Artikel", "Land")
#: Spalten, aus denen sich die Bedeutung einer OBIS-Kennzahl zusammensetzt
_OBIS_TEILE = ("Messgröße", "Werteart", "Betriebsstatus der Messung", "Status")
_LEER = {"", "--", "-"}


def _zelle(z: dict, spalte: str) -> str:
    wert = " ".join(z["werte"].get(spalte, "").split())
    return "" if wert in _LEER else wert


def _obis_text(z: dict, spalte: str) -> str:
    teile = [t for s in _OBIS_TEILE if (t := _zelle(z, s))]
    if teile:
        # „OBIS-Kennzahl / Einzelwerte / Zählerstand“ → „Einzelwerte, Zählerstand“; „Blind...“ sagt nichts Neues
        teile += [t for t in spalte.split(" / ")[1:] if not t.endswith("...")]
        return ", ".join(teile)
    hinweis = _zelle(z, "Hinweise")
    return hinweis if hinweis and "ähnliche Kennzahl" not in hinweis else _zelle(z, "Anwendung")


def _titel(liste: dict, tabelle: dict) -> str:
    """Kapiteltitel; Kapitel wie „mit Wahlmöglichkeit …“ sind erst mit dem übergeordneten verständlich."""
    titel, nummer = tabelle["titel"], tabelle["kapitel"]
    titel = re.sub(r"(?<=[a-zäöüß])\d{1,2}(?=\s|$)", "", titel)      # Fußnotenzeichen: „sonstiger Leistungen14 für …“
    if titel[:1].islower() and "." in nummer:
        oben = nummer.rsplit(".", 1)[0]
        titel = next((k["titel"] + " " + titel for k in liste["kapitel"] if k["nummer"] == oben), titel)
    return titel


def bezeichnungen(liste: dict, codespalten) -> dict[str, dict]:
    """{Code: {"text", "kapitel", "titel"}} einer Codeliste; ``codespalten(tabellen)`` nennt je Tabelle die
    Spalte mit dem Code."""
    ergebnis: dict[str, dict] = {}
    tabellen = liste["tabellen"]
    for t, cs in zip(tabellen, codespalten(tabellen)):
        name = next((s for s in _NAME if s in t["spalten"]), None)
        obis = [s for s in t["spalten"] if s.startswith("OBIS-Kennzahl")]
        for z in t["zeilen"]:
            if obis:
                paare = [(c, _obis_text(z, s)) for s in obis
                         for c in codes_der_zeile({"werte": {s: z["werte"].get(s, "")}}, None)]
            elif name and cs:
                einheit = _zelle(z, "Einheit")
                text = _zelle(z, name)
                paare = [(c, f"{text} [{einheit}]" if einheit and text else text) for c in codes_der_zeile(z, cs)]
            else:
                continue
            for code, text in paare:
                if text and code not in ergebnis:
                    ergebnis[code] = {"text": text, "kapitel": t["kapitel"], "titel": _titel(liste, t)}
    return ergebnis
