"""Seitenprüfung: Vollständigkeit und Fußzeilen eines PDF."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from bdew_reader.kern import lies_fusszeile, lies_seiten


@dataclass
class Seitenbericht:
    dokument: str
    seiten: int = 0
    quer: list[int] = field(default_factory=list)
    versionen: set[str] = field(default_factory=set)
    staende: set[str] = field(default_factory=set)
    gesamt_laut_fuss: set[int] = field(default_factory=set)
    ohne_fusszeile: list[int] = field(default_factory=list)
    abweichende_nummer: list[tuple[int, int]] = field(default_factory=list)

    @property
    def in_ordnung(self) -> bool:
        return (not self.ohne_fusszeile and not self.abweichende_nummer
                and self.gesamt_laut_fuss == {self.seiten}
                and len(self.versionen) == 1 and len(self.staende) == 1)

    def als_text(self) -> str:
        z = [
            f"Dokument:        {self.dokument}",
            f"Seiten:          {self.seiten} (davon quer: {len(self.quer)})",
            f"Version:         {', '.join(sorted(self.versionen)) or '-'}",
            f"Stand:           {', '.join(sorted(self.staende)) or '-'}",
            f"Gesamt lt. Fuß:  {', '.join(str(x) for x in sorted(self.gesamt_laut_fuss)) or '-'}",
        ]
        if self.ohne_fusszeile:
            z.append(f"Ohne Fußzeile:   {_kurz(self.ohne_fusszeile)}")
        if self.abweichende_nummer:
            z.append("Abweichende Seitennummer (PDF → Fuß): "
                     + ", ".join(f"{a}→{b}" for a, b in self.abweichende_nummer[:20]))
        z.append("Ergebnis:        " + ("in Ordnung" if self.in_ordnung else "PRÜFEN"))
        return "\n".join(z)


def _kurz(zahlen: list[int]) -> str:
    return ", ".join(str(x) for x in zahlen[:20]) + (" …" if len(zahlen) > 20 else "")


def pruefe_seiten(pfad: str | Path) -> Seitenbericht:
    pfad = Path(pfad)
    bericht = Seitenbericht(dokument=pfad.name)
    for seite in lies_seiten(pfad):
        bericht.seiten += 1
        if seite.quer:
            bericht.quer.append(seite.nummer)
        fuss = lies_fusszeile(seite)
        if fuss.seite is None:
            # Das Titelblatt (Seite 1) hat in allen BDEW-Dokumenten keine Fußzeile.
            if seite.nummer != 1:
                bericht.ohne_fusszeile.append(seite.nummer)
            continue
        if fuss.version:
            bericht.versionen.add(fuss.version)
        if fuss.stand:
            bericht.staende.add(fuss.stand)
        if fuss.seiten_gesamt:
            bericht.gesamt_laut_fuss.add(fuss.seiten_gesamt)
        if fuss.seite != seite.nummer:
            bericht.abweichende_nummer.append((seite.nummer, fuss.seite))
    return bericht
