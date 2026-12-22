"""BDEW_AHB_PDF_READER: Anwendungshandbuch (PDF) → JSON.

Darf nur ``bdew_reader.kern`` importieren.
"""

from .leser import SCHEMA, lies_ahb

__all__ = ["SCHEMA", "lies_ahb"]
