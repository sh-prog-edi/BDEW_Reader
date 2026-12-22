"""Prüfidentifikatoren in den Codelisten: welcher Code ist in welchem Anwendungsfall erlaubt?

Drei Formen kommen vor:

- Buchstabenspalten mit Legende im Kapiteltext (Artikelnummern Kap. 2): Spalte „H / konform zu / WiM“,
  Legende „H: Prüfidentifikator 15002 (…), 31009 (MSB-Rechnung)“, „X“ in der Zelle.
- Spalten mit den Prüfidentifikatoren in der Zelle (Konfigurationen Kap. 6): „Bestellbar über
  Anwendungsfälle (Prüfidentifikator)“ und „Nutzbar in den Anwendungsfällen der Ablehnung“.
- Dasselbe mit Zusatz (OBIS-Kennzahlen): „13009 und wenn BGM (Beginn der Nachricht), DE1001 mit dem
  Code 7 (Prozessdatenbericht) vorhanden ist“, „13018 13027 In 13025 nur für Zeiträume … anwendbar.“

Eine Zeile ohne Prüfidentifikator in einer solchen Tabelle ist in keinem Anwendungsfall erlaubt.
"""

from __future__ import annotations

import re

_PRUEFI = re.compile(r"(?<![\d.])\d{5}(?![\d.])")
_LEGENDE = re.compile(r"\b([A-Z]):\s*(Prüfidentifikator.*?)(?=\s[A-Z]:\s*Prüfidentifikator|$)")
_BUCHSTABEN = re.compile(r"^[A-Z](?:,\s*[A-Z])*$")
_OBIS = re.compile(r"\d+-\w+:\w+[.:]\w+\.\w+")


def zerlege_zelle(text: str) -> list[tuple[str, str]]:
    """[(Prüfidentifikator, Zusatz)] – der Text nach einer Nummer schränkt diese ein; ein „In“ davor
    gehört zur folgenden („13027 In 13025 nur für …“)."""
    treffer = list(_PRUEFI.finditer(text))
    ergebnis = []
    for i, m in enumerate(treffer):
        ende = treffer[i + 1].start() if i + 1 < len(treffer) else len(text)
        zusatz = re.sub(r"\bIn\s*$", "", text[m.end():ende]).strip(" ,;")
        ergebnis.append((m.group(), zusatz))
    return ergebnis


def legende(texte: list[str]) -> dict[str, list[str]]:
    """{"H": ["15002", "31009"], …} aus dem Kapiteltext."""
    return {m.group(1): _PRUEFI.findall(m.group(2)) for t in texte for m in _LEGENDE.finditer(t)}


class PruefiSpalten:
    """Die Spalten einer Tabelle, die Zeilen und Prüfidentifikatoren verbinden (``vorhanden``)."""

    def __init__(self, tabelle: dict, kapiteltext: list[str], fussnoten: dict[str, str]) -> None:
        self._fussnoten = fussnoten
        self._direkt = [s for s in tabelle["spalten"] if "Prüfidentifikator" in s
                        and any(_PRUEFI.search(z["werte"].get(s, "")) for z in tabelle["zeilen"])]
        zeichen = legende(kapiteltext)
        self._buchstaben: list[tuple[str, list[str]]] = []
        for s in tabelle["spalten"]:
            kopf = s.split(" / ")[0].strip()
            if _BUCHSTABEN.match(kopf) and all(b in zeichen for b in re.split(r",\s*", kopf)):
                self._buchstaben.append((s, [p for b in re.split(r",\s*", kopf) for p in zeichen[b]]))
        self._hinweise = next((s for s in tabelle["spalten"] if s.startswith("Prüfidentifikator:")), None)
        self._auslaufend = "auslaufend" if self._buchstaben and "auslaufend" in tabelle["spalten"] else None
        self.vorhanden = bool(self._direkt or self._buchstaben)

    def zeile(self, z: dict) -> tuple[list[str], list[dict]]:
        """(Prüfidentifikatoren der Zeile, Einschränkungen [{"pruefidentifikatoren", "art", "text"}])."""
        pruefis: list[str] = []
        einschraenkungen: list[dict] = []

        def nimm(neu: list[str]) -> None:
            pruefis.extend(p for p in neu if p not in pruefis)

        def schraenke_ein(betroffen: list[str], art: str, text: str) -> None:
            einschraenkungen.append({"pruefidentifikatoren": list(betroffen), "art": art, "text": text})

        for s in self._direkt:
            for p, zusatz in zerlege_zelle(z["werte"].get(s, "")):
                nimm([p])
                if zusatz:
                    schraenke_ein([p], "zusatz", zusatz)
        def noten(spalte: str, gilt_fuer: list[str]) -> list[str]:
            """Fußnoten der Zelle; „Nur GPKE: …“ nur, wenn eine der Spalten GPKE betrifft."""
            texte = [self._fussnoten.get(nr, f"Fußnote {nr}") for nr in z.get("fussnoten", {}).get(spalte, [])]
            return [x for x in texte if not (m := re.match(r"Nur (\w+):", x)) or any(m.group(1) in g for g in gilt_fuer)]

        markiert = [(s, p) for s, p in self._buchstaben if z["werte"].get(s, "").strip() == "X"]
        for s, p in markiert:
            nimm(p)
            for text in noten(s, [s]):
                schraenke_ein(p, "fussnote", text)
            # mehrere Spalten je Buchstabe („B … GPKE“, „B … GeLi Gas“): nur die angekreuzten gelten
            alle = [s2 for s2, p2 in self._buchstaben if p2 == p]
            ja = [s2 for s2, p2 in markiert if p2 == p]
            if len(ja) < len(alle) and s == ja[0]:
                schraenke_ein(p, "spalte", "nur " + ", ".join(" ".join(x.split(" / ")[1:]) for x in ja))
        if self._auslaufend and z["werte"].get(self._auslaufend, "").strip() == "X":
            hat_noten = bool(z.get("fussnoten", {}).get(self._auslaufend))
            for p in dict.fromkeys(p for _, liste in markiert for p in liste):
                texte = noten(self._auslaufend, [s for s, liste in markiert if p in liste])
                if texte or not hat_noten:              # „auslaufend“ mit „Nur GPKE“ gilt nicht für WiM
                    schraenke_ein([p], "auslaufend", " – ".join(["auslaufend"] + texte))
        if pruefis and self._hinweise and (text := z["werte"].get(self._hinweise, "").strip()):
            schraenke_ein(pruefis, "hinweis", text)
        return pruefis, einschraenkungen


def codes_der_zeile(z: dict, codespalte: str | None) -> list[str]:
    """Codes einer Zeile: OBIS-Kennzahlen aus allen Spalten „OBIS-Kennzahl …“, sonst die Codespalte."""
    obis = [k for s, v in z["werte"].items() if s.startswith("OBIS-Kennzahl") for k in _OBIS.findall(v)]
    if obis:
        return list(dict.fromkeys(obis))
    code = z["werte"].get(codespalte or "", "")
    if not re.search(r"\w", code):
        return []
    return [code.replace(" ", "") if re.fullmatch(r"[\d ]+", code) else code]
