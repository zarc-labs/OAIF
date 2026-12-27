"""Offline OAIF 5.0.0 contract authoring and validation support.

This package is not a runtime, SDK, transport adapter or qualification harness. The release version
and contract grammar identity are deliberately separate: the package release is 5.0.0 while the
published schema and wire profile grammar remains 4.0.0.
"""

__version__ = "5.0.0"
GRAMMAR_IDENTITY = "4.0.0"
GRAMMAR_MAJOR = GRAMMAR_IDENTITY.split(".")[0]
INTERFACE_GRAMMAR_IDENTITY = "3.0.0"
