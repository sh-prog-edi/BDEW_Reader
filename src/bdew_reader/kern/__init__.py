"""Gemeinsamer Kern aller Leser: Seitenmodell, Text-Bereinigung, Fundstelle.

Der Kern kennt keinen Leser. Die Leser (mig, ahb, ebd, codelisten) importieren
nur den Kern, nie einander.
"""

from .fundstelle import Fundstelle
from .seite import Fusszeile, Seite, Wort, lies_fusszeile, lies_seiten, teile_an_kanten, zeilen, zeilentext
from .text import ist_grau, ist_weiss, normalisiere, verbinde

__all__ = [
    "Fundstelle", "Fusszeile", "Seite", "Wort",
    "lies_fusszeile", "lies_seiten", "teile_an_kanten", "zeilen", "zeilentext",
    "ist_grau", "ist_weiss", "normalisiere", "verbinde",
]
