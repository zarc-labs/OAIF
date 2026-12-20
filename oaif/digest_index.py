"""Canonical digest index over the normative OAIF 3.0.0 specification artifacts.

This module answers one narrow question: which exact bytes does the reference
tool's normative definition consist of, and can that be re-checked offline.

Spec basis, in the words that bind it:
- ``specification/core.md:89`` pins a mandatory extension to "a versioned
  immutable specification artifact (URI, version, SHA-256 of exact artifact
  bytes)", and ``specification/core.md:18`` calls the same things "immutable
  specification artifact pins". ``schemas/interface.schema.json``
  ``$defs.artifactRef`` already fixes that shape as ``uri``/``version``/
  ``sha256``; ``artifact_pins()`` here emits exactly it, so an index entry can
  be used where the schema demands an artifact reference without inventing a
  second vocabulary.
- ``specification/core.md:59`` decides which digest is authoritative: an
  artifact pin "hashes the exact referenced artifact bytes, not an OAIF
  canonical JSON document". So each entry's ``sha256`` is over raw file bytes.
  The canonical-JSON digest of ``specification/core.md:26`` is still useful for
  a JSON document, so it is recorded separately as ``canonical_sha256`` and is
  ``NOT_CANONICAL`` for a document that is not an OAIF JSON object.
- ``specification/core.md:20``: "IDs are stable; a name or version is not proof
  of identity without a trusted registry/manifest." This index is that manifest
  for the artifacts themselves.
- ``specification/architecture.md:30``: "A generated view is bound to the source
  digest and version and cannot modify that source silently." ``verify()`` is
  the check that a bound view still matches its source.
- ``specification/interoperability.md:46`` puts "source digest" in the exchange
  set; ``specification/future-interoperability.md:47`` requires approval to
  "Trace approval to immutable artifacts."

Limits, stated rather than implied (``specification/assurance.md:17``: "A hash
binds bytes, not identity"; "A self-attestation or unchecked reference is not
independently verified evidence"): this index is produced by this same
repository's tool. It proves that bytes did not change between two reads. It is
not an approval, a certificate, a rights review, a trust anchor or evidence that
the content is correct, and it records no revision or timestamp because none is
supplied here.

Relationship to the existing qualification fields (``oaif/qualification.py``):
``qualification.template()`` sets ``catalog_sha256`` to the canonical-JSON
digest of ``bindings/catalog.json``, and ``report["artifacts"]`` holds
caller-supplied evidence as ``{"sha256", "size"}`` records produced by
``qualification.file_identity()``. This index does not compete with that: it is
the superset that contains the same catalog digest (``catalog_sha256()``) and
emits byte-compatible entries (``qualification_artifacts()``) so an index entry
can be declared as a qualification artifact identity verbatim.

Relationship to the freeze inventory (``oaif/baseline.py``, ``OAIF2-052``): that
module is the whole-repository drift gate over ``governance/baseline-3.0.0.json``
and stays the authority for which bytes are frozen. This index covers only the
normative specification artifacts and adds the two things a freeze record does
not express: the schema-defined ``artifactRef`` pin (``uri`` + ``version`` +
byte digest) that ``required_extensions`` and external types require, and the
canonical-JSON digest per artifact. ``baseline_agreement()`` ties the two together
so they cannot silently disagree; it does not replace ``baseline.verify()``. Both
modules measure bytes through the one shared implementation
``baseline.file_identity()``, so an index entry and a freeze row for the same path
are the same measurement rather than two approximations of it.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Mapping, Sequence

from . import __version__
from .baseline import MANIFEST as BASELINE_MANIFEST, file_identity
from .contract import (MAX_BYTES, InvalidContract, canonical, check_tree, digest, fail, load,
                       repo_root)

FORMAT = f"oaif.digest-index/{__version__}"
SPECIFICATION_VERSION = __version__
NOT_CANONICAL = "NOT_CANONICAL"
NOT_RECORDED = "NOT_RECORDED"
NOT_ASSESSED = "NOT_ASSESSED"
ARTIFACT_URI_PREFIX = "oaif:artifact/"
CANONICAL_SUFFIXES = (".json", ".yaml", ".yml")
MEDIA_TYPES = {".md": "text/markdown", ".json": "application/json",
               ".yaml": "application/yaml", ".yml": "application/yaml"}

# Deliberately enumerated, never globbed: a new normative artifact must be added
# here on purpose, and tests/test_digest_index.py fails if this declaration and
# the repository tree diverge in either direction. schemas/README.md,
# examples/** and governance/** are excluded because the specification says the
# examples are "synthetic authoring test inputs"
# (specification/engineering-guide.md:40) and a README is guidance about a
# schema, not the schema.
ARTIFACT_SET: tuple[str, ...] = (
    "bindings/catalog.json",
    "schemas/architecture-deployment.schema.json",
    "schemas/baseline.schema.json",
    "schemas/binding-catalog.schema.json",
    "schemas/binding.schema.json",
    "schemas/composition.schema.json",
    "schemas/consumer-requirement.schema.json",
    "schemas/interface.schema.json",
    "schemas/model-plan.schema.json",
    "schemas/native-plan.schema.json",
    "schemas/profiles.json",
    "schemas/profiles.schema.json",
    "schemas/provider-offer.schema.json",
    "schemas/qualification.schema.json",
    "schemas/review-payload.schema.json",
    "schemas/value.schema.json",
    "schemas/wire-plan.schema.json",
    "specification/architecture.md",
    "specification/assurance.md",
    "specification/core.md",
    "specification/engineering-guide.md",
    "specification/future-interoperability.md",
    "specification/interoperability.md",
    "specification/profiles.md",
    "specification/references.md",
    "specification/extensions.md",
    "specification/requirements.md",
    "specification/review-values.md",
    "specification/semantics.md",
)

CATALOG_ARTIFACT = "bindings/catalog.json"


def tree_root(root: Path | str | None = None) -> Path:
    """The caller's tree, or the one repository root this tool is allowed to read.

    ``None`` is the default every command uses, and it is answered by ``contract.repo_root``:
    the resolver that names the data directories when they are absent instead of reading a path
    nobody chose. A root handed in by a caller is taken as given, because comparing a record
    against a copy under review is the whole point of those calls.
    """
    return repo_root() if root is None else Path(root)


def artifact_file(rel_path: str, root: Path | str | None = None) -> Path:
    """One artifact's path under ``root``, from a validated repository-relative POSIX path.

    The shape rules are the ones ``read_artifact`` declared, moved to where the join happens:
    an absolute path, a Windows separator or an unnormalized segment would read a file outside
    the tree the index attests, so it is refused rather than joined and hashed.
    """
    where = f"digest-index: {rel_path}"
    if not rel_path or os.path.isabs(rel_path) or "\\" in rel_path:
        fail(where, "artifact must be a repository-relative POSIX path")
    parts = rel_path.split("/")
    if any(part in ("", ".", "..") for part in parts):
        fail(where, "artifact path must be normalized and inside the repository")
    return tree_root(root).joinpath(*parts)


def discover(root: Path | str | None = None) -> tuple[str, ...]:
    """Every repository-relative POSIX path that the mandated set covers."""
    base = tree_root(root)
    found = [os.path.relpath(path, base).replace(os.sep, "/")
             for directory, pattern in ((base / "specification", "*.md"), (base / "schemas", "*.json"))
             for path in directory.glob(pattern)]
    if (base / CATALOG_ARTIFACT).is_file():
        found.append(CATALOG_ARTIFACT)
    return tuple(sorted(found))


def artifact_uri(rel_path: str) -> str:
    # A declared identifier, not a locator: specification/core.md:59 states
    # "artifact.uri is an identifier, not permission to retrieve it". No revision
    # component is embedded because no revision is recorded for this build.
    return ARTIFACT_URI_PREFIX + rel_path


def read_artifact(rel_path: str, root: Path | str | None = None) -> dict[str, int | str]:
    """Exact-byte identity for one declared repository-relative artifact.

    The path is built by ``artifact_file``, so the shape rules and the join are one statement
    rather than a check here and a join below it.
    The measurement itself is ``baseline.file_identity``: the one byte-identity
    implementation shared with the freeze inventory, so an index entry and a
    freeze row for the same path are produced by the same code and cannot drift
    apart in method. Only the policy declared here is added: the normalized
    repository-relative path shape and ``contract.MAX_BYTES``, the repository's
    own document ceiling, so an index cannot out-size the loader that reads the
    artifact it names. Symlink refusal still relies on ``lstat`` classification,
    which is not equivalent on every platform; that is a stated limit, not a
    claim of support.
    """
    where = f"digest-index: {rel_path}"
    return file_identity(artifact_file(rel_path, root), MAX_BYTES, where)


def canonical_artifact_digest(rel_path: str, root: Path | str | None = None) -> str:
    """OAIF canonical-JSON digest of a structured artifact (specification/core.md:26).

    Reuses the reference loader and the reference canonical/digest helpers, so a
    canonical digest here is the same value ``contract.digest``/``inspect``
    reports for that document. Non-structured artifacts return the explicit
    ``NOT_CANONICAL`` literal instead of an implied digest.
    """
    suffix = Path(rel_path).suffix.lower()
    if suffix not in CANONICAL_SUFFIXES:
        return NOT_CANONICAL
    return digest(load(artifact_file(rel_path, root)))


def artifact_entry(rel_path: str, root: Path | str | None = None) -> dict[str, Any]:
    suffix = Path(rel_path).suffix.lower()
    media_type = MEDIA_TYPES.get(suffix)
    if media_type is None:
        fail("digest-index", f"unsupported artifact media for {rel_path}")
    identity = read_artifact(rel_path, root)
    return {
        "uri": artifact_uri(rel_path),
        "version": SPECIFICATION_VERSION,
        "sha256": identity["sha256"],
        "size": identity["size"],
        "media_type": media_type,
        "canonical_sha256": canonical_artifact_digest(rel_path, root),
    }


def build(artifacts: Sequence[str] = ARTIFACT_SET,
          root: Path | str | None = None) -> dict[str, Any]:
    """Deterministic canonical digest index of the declared artifact set."""
    declared = list(artifacts)
    if len(set(declared)) != len(declared):
        fail("digest-index", "duplicate artifact declaration")
    record: dict[str, Any] = {
        "format": FORMAT,
        "specification_version": SPECIFICATION_VERSION,
        "identity_rule": "sha256 of exact artifact bytes",
        "canonical_rule": "oaif canonical json sha256; " + NOT_CANONICAL + " when not an oaif json object",
        "artifact_count": len(declared),
        "artifacts": {rel: artifact_entry(rel, root) for rel in sorted(declared)},
        "revision": NOT_RECORDED,
        "producer": "oaif.reference-tool",
        "approval": NOT_ASSESSED,
        "independent_review": NOT_ASSESSED,
        "rights_review": NOT_ASSESSED,
    }
    check_tree(record)
    record["index_sha256"] = digest(record)
    return record


def index_sha256(record: Mapping[str, Any]) -> str:
    """Recompute the index digest of a record, excluding its own digest field."""
    check_tree(dict(record))
    body = {k: v for k, v in record.items() if k != "index_sha256"}
    return digest(body)


def artifact_pins(record: Mapping[str, Any]) -> dict[str, dict[str, str]]:
    """Project entries to ``schemas/interface.schema.json`` ``$defs.artifactRef``."""
    return {rel: {"uri": entry["uri"], "version": entry["version"], "sha256": entry["sha256"]}
            for rel, entry in record["artifacts"].items()}


def catalog_sha256(record: Mapping[str, Any]) -> str:
    """The value ``qualification`` must carry in ``catalog_sha256`` for this index."""
    entry = record["artifacts"].get(CATALOG_ARTIFACT)
    if entry is None or entry["canonical_sha256"] == NOT_CANONICAL:
        fail("digest-index", "index has no canonical digest for the binding catalog")
    return entry["canonical_sha256"]


def baseline_agreement(record: Mapping[str, Any],
                       root: Path | str | None = None) -> dict[str, Any]:
    """Cross-check this index against the repository freeze inventory.

    ``oaif/baseline.py`` (``OAIF2-052``, "Freeze exact candidate artifacts, detect
    file drift and preserve release blocks") already hashes every tracked file in
    ``governance/baseline-3.0.0.json``. This index is not a second authority over
    those bytes: it is the specification-artifact view that adds what the freeze
    record cannot carry — the ``{uri, version, sha256}`` pin shape of
    ``schemas/interface.schema.json`` ``$defs.artifactRef`` and the canonical-JSON
    digest of ``specification/core.md:26``. Any path the two share must agree on
    the exact-byte digest and size, so this function reports staleness on either
    side instead of letting two records drift apart unnoticed.

    Statuses: ``AGREE`` (every indexed artifact is frozen and identical),
    ``STALE_FREEZE`` (the freeze record predates an indexed artifact),
    ``DIVERGENT`` (same path, different bytes claimed) and ``NOT_COMPARABLE``
    (no shared path). None of these is an approval.
    """
    manifest = load(artifact_file(BASELINE_MANIFEST, root))
    frozen = {entry["path"]: entry for entry in manifest["files"]}
    indexed = set(record["artifacts"])
    compared = sorted(indexed & set(frozen))
    diverged = sorted(path for path in compared
                      if record["artifacts"][path]["sha256"] != frozen[path]["sha256"]
                      or record["artifacts"][path]["size"] != frozen[path]["size"])
    absent = sorted(indexed - set(frozen))
    status = ("NOT_COMPARABLE" if not compared else
              "DIVERGENT" if diverged else
              "STALE_FREEZE" if absent else "AGREE")
    return {"status": status, "compared": len(compared), "diverged_paths": diverged,
            "unfrozen_paths": absent, "approval": NOT_ASSESSED}


def artifact_id(rel_path: str) -> str:
    """Qualification-report-safe artifact ID for a repository path.

    ``schemas/qualification.schema.json`` keys ``artifacts`` with
    ``^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$``, which forbids ``/``, so the path is
    flattened. Anything outside that character class fails closed instead of
    being silently mangled into a colliding ID.
    """
    candidate = rel_path.replace("/", "-").replace(".", "-")
    if not _is_artifact_id(candidate):
        fail("digest-index", f"artifact path has no report-safe ID: {rel_path}")
    return candidate


def _is_artifact_id(value: str) -> bool:
    allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-")
    return (bool(value) and len(value) <= 64 and value[0].isascii() and value[0].isalnum()
            and set(value) <= allowed)


def qualification_artifacts(record: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    """``report["artifacts"]``-compatible identities: exactly ``sha256`` and ``size``.

    This is the fill path for the pre-existing qualification field: each value is
    the same ``{"sha256", "size"}`` shape that ``qualification.file_identity``
    verifies a supplied file against, and ``specification/requirements.md:55``
    (OAIF2-047) requires "explicit artifact identity" without inferring approval.
    """
    artifacts = record["artifacts"]
    if len(artifacts) > 64:
        fail("digest-index", "artifact set exceeds the qualification report maximum of 64")
    projected: dict[str, dict[str, Any]] = {}
    for rel, entry in artifacts.items():
        key = artifact_id(rel)
        if key in projected:
            fail("digest-index", f"artifact ID collision for {rel}")
        projected[key] = {"sha256": entry["sha256"], "size": entry["size"]}
    return projected


def verify(record: Mapping[str, Any], root: Path | str | None = None,
           declared: Sequence[str] = ARTIFACT_SET) -> dict[str, Any]:
    """Recompute every digest from disk and report differences; never raises on a mismatch."""
    problems: list[str] = []
    if record.get("format") != FORMAT:
        problems.append("format")
    if record.get("specification_version") != SPECIFICATION_VERSION:
        problems.append("specification_version")
    artifacts = record.get("artifacts")
    if not isinstance(artifacts, dict):
        fail("digest-index", "index has no artifacts map")
    changed: list[str] = []
    unreadable: list[str] = []
    for rel in sorted(artifacts, key=str):
        expected = artifacts[rel]
        # The record is caller-supplied bytes, and a projected field read off a scalar entry is an
        # AttributeError, not the refusal this command documents. Shape is checked before use.
        if not isinstance(rel, str) or not isinstance(expected, dict):
            fail("digest-index", f"index entry {rel!r} is not a named object")
        try:
            actual = artifact_entry(rel, root)
        except InvalidContract:
            unreadable.append(rel)
            continue
        if any(expected.get(field) != actual[field]
               for field in ("uri", "version", "sha256", "size", "media_type", "canonical_sha256")):
            changed.append(rel)
    listed = sorted(artifacts)
    declared_sorted = sorted(declared)
    if record.get("artifact_count") != len(artifacts):
        problems.append("artifact_count")
    if listed != declared_sorted:
        problems.append("declared_set")
    # An artifact on disk that this index never recorded is drift, not information:
    # a normative file added without re-indexing must not certify as a clean tree.
    unindexed = [p for p in discover(root) if p not in artifacts]
    if unindexed:
        problems.append("unindexed_artifact")
    recorded = record.get("index_sha256", "")
    recomputed = index_sha256(record)
    if recorded != recomputed:
        problems.append("index_sha256")
    return {
        "status": "MATCH" if not (changed or unreadable or problems) else "MISMATCH",
        "checked": len(artifacts),
        "changed_artifact_paths": changed,
        "unreadable_artifact_paths": unreadable,
        "record_problems": problems,
        "recomputed_index_sha256": recomputed,
        "recorded_index_sha256": recorded,
        "unindexed_paths": [p for p in discover(root) if p not in artifacts],
        "approval": NOT_ASSESSED,
        "content_review": NOT_ASSESSED,
    }


def canonical_bytes(record: Mapping[str, Any]) -> bytes:
    """The declared normalized file representation of an index (specification/core.md:26).

    One final LF is the file delimiter and is excluded from the digest, which is
    exactly what ``specification/core.md:26`` requires.
    """
    return canonical(dict(record)) + b"\n"


def write(record: Mapping[str, Any], target: str | Path) -> int:
    path = Path(target)
    data = canonical_bytes(record)
    path.write_bytes(data)
    return len(data)


def summary(record: Mapping[str, Any]) -> dict[str, Any]:
    """Counts and coverage only; no digest is restated so the summary cannot drift."""
    artifacts = record["artifacts"]
    by_group: dict[str, int] = {}
    for rel in artifacts:
        group = rel.split("/")[0]
        by_group[group] = by_group.get(group, 0) + 1
    return {"format": FORMAT, "artifact_count": len(artifacts),
            "groups": {k: by_group[k] for k in sorted(by_group)},
            "non_canonical_paths": sorted(k for k, v in artifacts.items()
                                          if v["canonical_sha256"] == NOT_CANONICAL),
            "revision": record.get("revision", NOT_RECORDED),
            "approval": NOT_ASSESSED, "content_review": NOT_ASSESSED}
