"""BDEW_MIG_PDF_READER: Message Implementation Guide (PDF) → JSON.

Darf nur ``bdew_reader.kern`` importieren.
"""

from .leser import SCHEMA, SCHEMA_SERVICE, lies_mig, lies_servicesegmente

__all__ = ["SCHEMA", "SCHEMA_SERVICE", "lies_mig", "lies_servicesegmente"]
