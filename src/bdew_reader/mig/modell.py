"""Datenmodell des MIG-Lesers."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class StrukturEintrag:
    """Eine Zeile der Nachrichtenstruktur (Gruppe oder Segment)."""
    art: str                      # "gruppe" | "segment"
    zaehler: str
    bez: str                      # "SG4" bzw. "UNH"
    status_std: str
    status_bdew: str
    maxwdh_std: int
    maxwdh_bdew: int
    ebene: int
    inhalt: str
    seite: int
    nr: str | None = None         # nur bei Segmenten
    kinder: list["StrukturEintrag"] = field(default_factory=list)

    def als_dict(self) -> dict:
        d = {
            "art": self.art, "zaehler": self.zaehler, "bez": self.bez,
            "status_std": self.status_std, "status_bdew": self.status_bdew,
            "maxwdh_std": self.maxwdh_std, "maxwdh_bdew": self.maxwdh_bdew,
            "ebene": self.ebene, "inhalt": self.inhalt, "seite": self.seite,
        }
        if self.art == "segment":
            d["nr"] = self.nr
        else:
            d["kinder"] = [k.als_dict() for k in self.kinder]
        return d


@dataclass
class Code:
    code: str
    name: str = ""
    beschreibung: str = ""
    seite: int = 0

    def als_dict(self) -> dict:
        return {"code": self.code, "name": self.name, "beschreibung": self.beschreibung, "seite": self.seite}


@dataclass
class Element:
    """Datenelementgruppe (C002, S009 …) oder Datenelement (1001 …)."""
    art: str                      # "gruppe" | "element"
    bez: str
    name: str = ""
    status_std: str = ""
    format_std: str = ""
    status_bdew: str = ""
    format_bdew: str = ""
    stelle: list[int] = field(default_factory=list)
    anwendung: str = ""
    codes: list[Code] = field(default_factory=list)
    komponenten: list["Element"] = field(default_factory=list)
    bezuege_bemerkung: list[str] = field(default_factory=list)
    seite: int = 0

    def als_dict(self) -> dict:
        d = {
            "art": self.art, "bez": self.bez, "name": self.name,
            "status_std": self.status_std, "status_bdew": self.status_bdew,
            "stelle": self.stelle, "seite": self.seite,
            "bezuege_bemerkung": self.bezuege_bemerkung,
        }
        if self.art == "element":
            d["format_std"] = self.format_std
            d["format_bdew"] = self.format_bdew
            d["anwendung"] = self.anwendung
            d["codes"] = [c.als_dict() for c in self.codes]
        else:
            if self.anwendung:
                d["anwendung"] = self.anwendung
            d["komponenten"] = [k.als_dict() for k in self.komponenten]
        return d


@dataclass
class Segment:
    """Ein Block des Segmentlayouts."""
    nr: str
    zaehler: str
    bez: str
    name: str
    status_std: str
    maxwdh_std: int
    status_bdew: str
    maxwdh_bdew: int
    ebene: int
    gruppe: str | None = None     # Gruppenkennung laut Gruppenzeile, z. B. "SG4"
    gruppe_zaehler: str | None = None
    elemente: list[Element] = field(default_factory=list)
    bemerkung: str = ""
    beispiel_segmente: list[str] = field(default_factory=list)
    beispiel_text: str = ""
    seite_von: int = 0
    seite_bis: int = 0
    kennung: str = ""             # z. B. "NAD+MS", "RFF+AGO"; ohne eindeutigen Qualifier nur "BGM"

    def als_dict(self) -> dict:
        return {
            "nr": self.nr, "zaehler": self.zaehler, "bez": self.bez, "kennung": self.kennung, "name": self.name,
            "status_std": self.status_std, "maxwdh_std": self.maxwdh_std,
            "status_bdew": self.status_bdew, "maxwdh_bdew": self.maxwdh_bdew,
            "ebene": self.ebene, "gruppe": self.gruppe, "gruppe_zaehler": self.gruppe_zaehler,
            "elemente": [e.als_dict() for e in self.elemente],
            "bemerkung": self.bemerkung,
            "beispiel": {"segmente": self.beispiel_segmente, "text": self.beispiel_text},
            "seiten": [self.seite_von, self.seite_bis],
        }
