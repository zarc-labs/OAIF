# Identity tokens

OAIF identity tokens are versioned namespace values used by schemas and
machine-readable contract records. A token identifies the grammar or record
kind; it does not identify a runtime, vendor, transport, or implementation.

The authoritative token declarations are in `oaif/__init__.py` and the schemas
under `schemas/`. A change to a normative token requires a versioned schema and
updated conformance vectors.
