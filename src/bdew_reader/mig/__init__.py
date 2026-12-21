"""BDEW_MIG_PDF_READER: Message Implementation Guide (PDF) → JSON.

Darf nur ``bdew_reader.kern`` importieren.
"""

from .leser import SCHEMA, lies_mig

__all__ = ["SCHEMA", "lies_mig"]
