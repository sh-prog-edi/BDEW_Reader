"""Fundstelle: woher ein ausgegebener Wert stammt."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Fundstelle:
    """Dokument, Fassung und Seite eines Werts.

    ``dokument``: Dateiname des PDF, z. B. ``UTILMD_MIG_Strom_S2_2_Fehlerkorrektur_20261119.pdf``
    ``version``: Version laut Fußzeile, z. B. ``S2.2``
    ``stand``: Datum laut Fußzeile, z. B. ``19.11.2026``
    ``seite``: Seitenzahl (1-basiert, wie im Dokument gedruckt)
    """

    dokument: str
    version: str
    stand: str
    seite: int

    def als_dict(self) -> dict:
        return asdict(self)

    def __str__(self) -> str:
        return f"{self.dokument}, Version {self.version}, Stand {self.stand}, S. {self.seite}"
