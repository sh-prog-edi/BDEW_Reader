"""Leser für BDEW-Codelisten (PDF) → JSON. Darf nur ``bdew_reader.kern`` importieren."""

from .leser import SCHEMA, lies_codeliste, pruefziffer

__all__ = ["SCHEMA", "lies_codeliste", "pruefziffer"]
