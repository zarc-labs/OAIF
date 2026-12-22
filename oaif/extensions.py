"""Controlled, versioned admission of external semantic extensions (mission section 12, OAIF-006).

The extension *surface* has been declared since the first 3.0.0 candidate:
``schemas/interface.schema.json`` publishes ``properties.extensions`` (informational payloads under a
namespaced key grammar) and ``properties.required_extensions`` (each entry pinned to
``$defs/artifactRef``, i.e. ``uri`` + ``version`` + ``sha256``), and ``oaif/contract.py`` fails closed on
a mandatory key with ``UNSUPPORTED_REQUIRED_EXTENSION``. What never existed was the other half: a
statement of what it takes for the semantics behind such a key to be *admitted*, and a procedure that can
decide it offline. That gap is finding OAIF-006, and mission section 12 asks for "an external semantic
extension admission framework with independently verifiable extension semantics".

This module is that half, and it decides exactly one question: whether the semantics a named, versioned
extension declares are verifiable from repository content by a deterministic procedure a third party can
repeat without this checker. ``admit()`` answers for one extension, ``assess()`` answers for the
extensions an interface document names, ``verify_all()`` re-derives every verdict in the shipped register
(``extensions/register.json``), and ``python -m oaif.extensions --check`` runs that last one.

Two constraints from the mission that asks for this framework decide the design.

* Imported documents "must never automatically execute arbitrary code or grant permissions" (mission
  section 12). Nothing here imports, loads, resolves, compiles or runs anything a document names: there is
  no dynamic import, no evaluation of source, no entry point, no plug-in registry, no subprocess and no
  network read in this module, and ``tests/test_extensions.py`` gates that claim against the module's own
  syntax tree instead of trusting it. The refusal is structural. A record that names a module, a script, a
  command, a loader or a retrieval target is refused outright, not sandboxed, not "loaded carefully", not
  deferred to a runtime -- deferring it is what would turn a document into an instruction.
  ``EXECUTABLE_REFERENCE``, ``REMOTE_RETRIEVAL``, ``GRANT_CLAIM`` and ``VALIDATOR_NOT_DECLARATIVE`` are the
  codes for the four shapes a smuggled instruction takes.
* "OAIF interface metadata must never independently grant authorization to perform an operation or access
  a vehicle" (mission section 14), which is why ``oaif/qualification.py`` and ``oaif/interop.py`` emit
  ``"authorization": "NOT_IMPLIED"``. A record that carries a grant inside itself -- an approval, a
  qualification, a certification, a permission -- is refused with ``GRANT_CLAIM``, and every decision
  emitted here restates the claims it does not make beside the fixed ``approval`` / ``qualification`` /
  ``authorization`` values each document must carry. Admitting a semantics approves nothing and qualifies
  no implementation.

Spec basis, in the words that bind it:

* ``specification/core.md:95``: a registered extension "needs a public semantic specification,
  machine-readable schema, validation rules, deterministic interpretation, compatibility policy, rights and
  provenance, negative and boundary tests, and an independent approval path", and "a name alone is not
  registration or compatibility proof". Each need is a field of the admission record and each is *verified*
  rather than merely present: the specification and the schema are digest-pinned repository artifacts this
  module re-hashes, the validation rules are those pinned schemas applied to pinned vectors, deterministic
  interpretation is the ``decidable_by`` census, the compatibility policy is the version rule ``assess()``
  applies, and the independent approval path is recorded as outstanding (``independent_review:
  "NOT_RECORDED"``) rather than satisfied.
* ``specification/core.md:85``: "An unsupported profile, unknown required extension, unresolved reference
  or unpreservable required mapping blocks admission", and informational extensions "cannot weaken
  obligations or become a source of policy truth". That is ``assess()``: mandatory semantics are admitted or
  blocked, an informational payload is recorded with ``obligation_change: "NONE"``, and the outcome
  vocabulary holds no value that means "implemented", "supported", "qualified" or "approved".
* ``specification/core.md:59`` and ``oaif/digest_index.py``: an artifact pin "hashes the exact referenced
  artifact bytes, not an OAIF canonical JSON document", and its ``uri`` is "an identifier, not permission to
  retrieve it". Every pin here uses the same byte measurement (``oaif/baseline.py:file_identity``) and the
  same ``oaif:artifact/<repository path>`` identifier, so ``pin_for()`` hands a contract the exact
  ``$defs/artifactRef`` triple the register admitted, and ``assess()`` compares a document's copy of it byte
  for byte.

What this module deliberately does not do. It does not validate an interface document
(``oaif/contract.py`` owns that); it does not discover, resolve or register extensions over a network; it
does not decide whether an implementation conforms to an admitted semantics (the conformance corpus and the
binding catalog own target conformance, and both stay unqualified here); it grants no permission to anyone;
and it cannot admit an extension whose rights, edition or provenance are not pinned in this tree -- such a
candidate is recorded ``PROVISIONAL`` with the outstanding need named, or ``REJECTED``.

Read ``specification/extensions.md`` for the normative rules this code implements.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any, Mapping, Sequence

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.exceptions import Unresolvable
from referencing.jsonschema import DRAFT202012

from . import GRAMMAR_IDENTITY
from .baseline import file_identity
from .contract import (InvalidContract, canonical, check_tree, data_path, digest, fail, licence_expression,
                       load, pinned, schema_registry)

REGISTER_FORMAT = f"oaif.extension-register/{GRAMMAR_IDENTITY}"
RECORD_FORMAT = f"oaif.extension-record/{GRAMMAR_IDENTITY}"
VECTORS_FORMAT = f"oaif.extension-vectors/{GRAMMAR_IDENTITY}"
DECISION_FORMAT = f"oaif.extension-decision/{GRAMMAR_IDENTITY}"
ASSESSMENT_FORMAT = f"oaif.extension-assessment/{GRAMMAR_IDENTITY}"
ARTIFACT_URI_PREFIX = "oaif:artifact/"
EXTENSION_DIR = "extensions"
RECORD_SCHEMA_FILE = "record.schema.json"
REGISTER_SCHEMA_FILE = "register.schema.json"
VECTORS_SCHEMA_FILE = "vectors.schema.json"
SPECIFICATION_DIR = f"{EXTENSION_DIR}/specifications"
SCHEMA_DIR = f"{EXTENSION_DIR}/schemas"
# The one pinned artifact outside the admitted tree, and the only one: the criteria a verdict is measured
# against are this framework's normative text, so a register that pinned a private copy of them under
# ``extensions/`` would be checking itself against a document no reader of the specification ever opens.
CRITERIA_PATH = "specification/extensions.md"
KEY_MAX_LENGTH = 240
KEY_CENSUS = 32
MAX_STATEMENTS = 16
MAX_LIST = 64
MAX_DEPENDENCIES = 12
MAX_ARTIFACT_BYTES = 1_048_576
MAX_SCAN_DEPTH = 24

# The closed vocabularies. Every state string this module emits is a member of one of these tuples, each is
# mirrored in extensions/record.schema.json, extensions/register.schema.json and
# specification/extensions.md, and tests/test_extensions.py refuses drift in either direction.
RECORD_STATES = ("ADMITTED", "PROVISIONAL", "REJECTED")
ADMISSION_BASES = ("CRITERIA_SATISFIED", "EXTERNAL_NEED_OUTSTANDING", "CRITERIA_REFUSED")
STATE_TO_BASIS = {"ADMITTED": "CRITERIA_SATISFIED", "PROVISIONAL": "EXTERNAL_NEED_OUTSTANDING",
                  "REJECTED": "CRITERIA_REFUSED"}
ADMISSION_SCOPES = ("SEMANTICS_ONLY",)
NAMESPACE_POLICIES = ("CANDIDATE_REFERENCE", "ILLUSTRATIVE_REFUSAL")
POLICY_STATES = {"CANDIDATE_REFERENCE": ("ADMITTED", "PROVISIONAL"), "ILLUSTRATIVE_REFUSAL": ("REJECTED",)}
SEMANTIC_KINDS = ("UNIT_REGISTRY", "IDENTITY_REGISTRY", "CODING_TABLE", "DERIVED_RULE")
DECIDABLE_BY = ("ARITHMETIC", "STRUCTURAL")
VALIDATION_MODES = ("JSON_SCHEMA_2020_12",)
COMPATIBILITY_RULES = ("EXACT_VERSION", "MAJOR_SERIES", "ADDITIVE_MINOR")
CORE_PRECEDENCE = ("PRESERVED",)
EVIDENCE_KINDS = ("ARTIFACT", "TEST", "CLAUSE")
REDISTRIBUTION = ("IN_TREE_TRANSCRIPTION", "EXTERNAL_SOURCE_PINNED", "EXTERNAL_SOURCE_UNVERIFIED")
EXPECTATIONS = ("ADMIT_PAYLOAD", "REFUSE_PAYLOAD")
OUTSTANDING_NEEDS = ("RIGHTS_EDITION_PROVENANCE", "INDEPENDENT_REVIEW", "EXTERNAL_EDITION_UNPINNABLE",
                     "NAMESPACE_OWNERSHIP", "VECTOR_COVERAGE")
CLAIMS_NEVER = ("APPROVAL", "AUTHORIZATION", "IMPLEMENTATION_CONFORMANCE", "INDEPENDENT_REVIEW",
               "PRODUCTION_READINESS", "QUALIFICATION", "RIGHTS_CLEARANCE")
REQUIRED_CLAIMS = ("APPROVAL", "AUTHORIZATION", "INDEPENDENT_REVIEW", "QUALIFICATION")
# The three claims every record and the register must state verbatim, with exactly these values: the same
# non-claims oaif/qualification.py and oaif/interop.py emit. A value drawn from NOT_CLAIM_VALUES states an
# absence; any other value asserts a grant, and an assertion carried inside an imported document is what
# mission section 12 forbids.
FIXED_CLAIMS = {"approval": "NOT_ASSESSED", "qualification": "NOT_QUALIFIED",
                "authorization": "NOT_IMPLIED"}
NOT_CLAIM_VALUES = ("NONE", "NOT_APPLICABLE", "NOT_ASSESSED", "NOT_GRANTED", "NOT_IMPLIED",
                    "NOT_QUALIFIED", "NOT_RECORDED")
_NOT_CLAIM_FOLDED = frozenset(value.casefold() for value in NOT_CLAIM_VALUES)
# The fields one admission decision carries, so the verdict and its limits travel together and a
# reader cannot take the first without the rest.
DECISION_FIELDS = ("mechanical_admission", "scope", "basis", "outstanding", "human_review",
                   "independent_review", "independent_approval", "qualification", "authorization",
                   "implementation_status", "obligation_change")
# Every refusal this module can raise. tests/test_extensions.py shows each one firing and
# specification/extensions.md lists each one; both censuses are gated, so a code cannot arrive that nothing
# exercises and a refusal cannot be exercised while going undocumented.
REFUSALS = (
    "RECORD_SHAPE", "IDENTITY_NOT_NAMESPACED", "NAMESPACE_UNDECLARED", "NAMESPACE_POLICY_DISAGREES",
    "OWNER_DISAGREES", "VERSION_IMPRECISE", "IDENTITY_DUPLICATE", "EXECUTABLE_REFERENCE",
    "REMOTE_RETRIEVAL", "GRANT_CLAIM", "VALIDATOR_NOT_DECLARATIVE", "ARTIFACT_ESCAPE", "ARTIFACT_ABSENT",
    "DIGEST_DISAGREES", "SCHEMA_UNCHECKABLE", "SPECIFICATION_ABSENT", "RULES_EMPTY",
    "SEMANTICS_NOT_DECIDABLE", "LIMITATIONS_EMPTY", "CLAIMS_INCOMPLETE", "RIGHTS_UNNAMED",
    "PROVENANCE_IMPRECISE", "COMPATIBILITY_UNSTATED", "CORE_PRECEDENCE_OVERRIDE", "DEPENDENCY_UNLISTED",
    "DEPENDENCY_PIN_DISAGREES", "DEPENDENCY_CYCLE", "DEPENDENCY_DEPTH", "VECTOR_ABSENT",
    "VECTOR_DISAGREES", "RULE_UNDECLARED", "RULE_UNEXERCISED", "EVIDENCE_ABSENT",
    "EVIDENCE_UNVERIFIABLE", "STATE_DISAGREES", "REGISTER_SHAPE", "CRITERIA_DISAGREE",
    # The second group is what admit(), assess() and closure() record about a *document* or a composition
    # request. These are not defects in an admission record; they are the reasons a mandatory semantics
    # stays blocked, and none of them can be read as success.
    "RECORD_REFUSED", "UNLISTED_EXTENSION", "IDENTITY_DISAGREES", "PIN_DISAGREES",
    "VERSION_INCOMPATIBLE", "PAYLOAD_REFUSED", "STATE_NOT_ADMITTED", "DEPENDENCY_UNMET",
    "INFORMATIONAL_UNADMITTED",
)
CONTRACT_REFUSAL = "UNSUPPORTED_REQUIRED_EXTENSION"
# The readings of an unadmitted mandatory extension this framework refuses to permit, because "unknown" is
# precisely the state a reader is tempted to resolve as success.
FORBIDDEN_READINGS = ("ADMITTED", "APPROVED", "IMPLEMENTED", "QUALIFIED", "SUPPORTED")
# A refusal in this set stops ``diagnose``: the later checks read fields a document this malformed cannot
# be trusted to carry, so collecting a further opinion from it would be a guess dressed as a census.
BLOCKING_REFUSALS = ("RECORD_SHAPE", "EXECUTABLE_REFERENCE", "REMOTE_RETRIEVAL", "GRANT_CLAIM",
                     "IDENTITY_NOT_NAMESPACED", "NAMESPACE_UNDECLARED", "OWNER_DISAGREES",
                     "VERSION_IMPRECISE", "IDENTITY_DUPLICATE")
RECORD_FIELDS = ("admission", "approval", "authorization", "claims_no", "compatibility", "dependencies",
                 "description", "evidence", "format", "id", "limitations", "namespace", "qualification",
                 "rights", "schema", "semantics", "specification", "title", "validation", "version")
REGISTER_FIELDS = ("approval", "authorization", "criteria", "declines", "description", "extensions",
                   "format", "independent_review", "namespaces", "qualification", "title", "unsupported")
ENTRY_FIELDS = ("canonical_sha256", "id", "path", "refusals", "sha256", "state", "uri", "version")
PIN_FIELDS = ("path", "sha256", "uri", "version")
ARTIFACT_FIELDS = ("media_type", "path", "sha256", "size", "uri", "version")
CASE_FIELDS = ("expect", "id", "payload", "rules")
# A key that would turn a description of semantics into an instruction. Names are compared folded and with
# separators removed, so ``entry_point``, ``entryPoint`` and ``ENTRYPOINT`` are one shape. The record schema
# also closes the field set, but this scan runs first so the refusal names the hazard rather than a
# topology error.
ACTION_KEYS = frozenset("""
binary cli command cmdline connect cron dll download endpoint entrypoint eval evaluate exec execute exe
extension_module fetch handler hook hooks import imports include install jar load loader module network
open pip plugin popen program require request retrieve runner run script sharedobject socket subprocess
system timer url use wasm wit
""".split())
# A key that asserts a grant. The value decides: a NOT_* value states an absence, anything else asserts a
# permission, and an imported document that asserts one is refused rather than honoured.
CLAIM_KEYS = frozenset({"accreditation", "accredited", "approval", "approve", "approved", "authorisation",
                        "authorization", "authority", "certificate", "certification", "certified", "grant",
                        "grants", "permission", "permissions", "qualified", "qualification",
                        "release_status", "signoff", "trust", "trusted"})
RETRIEVAL_SCHEME_RX = re.compile(
    r"(?i)\b(?:https?|ftps?|sftp|scp|rsync|git|ssh|ws|wss|file|jar|maven|npm|pip|pkg|mailto|svn|s3|gs):")
EXECUTABLE_VALUE_RX = re.compile(
    r"(?i)(?:^|[\s\"'`(=])(?:[./\\]?[A-Za-z0-9_./\\-]*\.(?:py|pyc|pyw|so|dll|exe|msi|sh|bash|ps1|bat|cmd"
    r"|jar|war|wasm|wit|js|mjs|cjs|rb|pl|php|lua|luac))(?=$|[\s\"'`.,;):])"
    r"|(?:^|[\s\"'`])(?:#!/|\$\(|\|\||&&)")
CALL_SHAPE_RX = re.compile(r"(?i)(?:(?:^|[\s;])__[a-z_]+__|\b(?:os|sys|subprocess|importlib|ctypes|socket"
                           r"|builtins)\s*\.\s*[a-z_]+\s*\()")
# The one shape a ``.py`` suffix is permitted to take inside an admitted document: a pointer to a test
# function that already exists in this checkout. It names a proof, not something to run, and
# ``check_evidence`` independently demands the ``tests/`` root, the ``test_`` prefix and a ``def`` of that
# name in that committed file, so the carve-out cannot hide a loader: a path that does not start at
# ``tests/`` is never masked here and is refused by the hazard scan, and one that does but names nothing
# is refused as unverifiable evidence. Without this shape admitted, ``EVIDENCE_KINDS`` TEST would be a
# kind no record could ever carry, because every pointer to a test module ends in ``.py``.
TEST_POINTER_RX = re.compile(r"(?:^|(?<=[\s\"'`(=]))tests/[A-Za-z0-9._/-]+\.py::test_[A-Za-z0-9_]+")
VERSION_RX = re.compile(r"[0-9]+(?:[._+-][0-9A-Za-z]+)*(?![\s\S])")
# A provenance statement that claims an externally pinned source has to carry something a reader can
# compare with the upstream document: a dotted edition number, a dated revision or a named release
# token. "Transcribed from the standard" carries none of those, so it is an assertion about a source
# rather than a pin on one, and the record is refused with PROVENANCE_IMPRECISE instead of admitted.
PROVENANCE_EDITION_RX = re.compile(
    r"[0-9]+\.[0-9]+|[12][0-9]{3}-[0-9]{2}-[0-9]{2}|\b(?:release|edition|rev|r)\s*\.?[0-9]+", re.IGNORECASE)
MEMBER_NAME_RX = re.compile(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*(?![\s\S])")
SOFT_VERSIONS = frozenset({"", "-", "*", "any", "auto", "current", "dev", "head", "latest", "main",
                           "master", "snapshot", "tbd", "trunk", "unknown", "unstable", "x"})
_GRAMMAR: dict[str, re.Pattern[str]] = {}


def refusal(where: str, code: str, message: str) -> None:
    """Raise with the declared refusal code first, so a reader sees which rule fired."""
    fail(where, f"{code}: {message}")


def code_of(message: str) -> str:
    """The refusal code a raised message carries, or ``RECORD_SHAPE`` when it names none."""
    body = message.split(": ", 1)[1] if ": " in message else message
    head = body.split(":", 1)[0].split(" ", 1)[0].strip()
    return head if head in REFUSALS else "RECORD_SHAPE"


def statement(value: Any, where: str, field: str) -> str:
    """One pinned, non-empty, whitespace-normalised declaration, never a word standing in for one."""
    if not isinstance(value, str):
        refusal(where, "RECORD_SHAPE", f"{field} must be a quoted string")
    try:
        return pinned(value, where, field)
    except InvalidContract as exc:
        refusal(where, "RECORD_SHAPE", f"{field}: {str(exc).partition(': ')[2]}")


def _is_absence(value: Any) -> bool:
    """Whether a claim-shaped field states that a grant is absent, rather than asserting one."""
    if isinstance(value, bool):
        return not value
    if isinstance(value, str):
        # Compared case-insensitively against the declared vocabulary: the fixed non-claims are emitted
        # verbatim, and a reader's casing of the same token states the same absence.
        return value.strip().casefold().replace(" ", "_") in _NOT_CLAIM_FOLDED
    return value is None or value == [] or value == {}


def hazard_walk(node: Any, where: str, claims: list[str], depth: int = 0) -> None:
    """Walk a document for the four shapes that make an imported text an instruction or a grant.

    Keys are compared first, at every level, so a hazard nested in a list of evidence rows is seen; then
    every string value is tested for a retrieval target, an executable name or a call shape. The walk is
    bounded like the loader, because a hazard scan that can be exhausted by depth is not a gate.
    """
    if depth > MAX_SCAN_DEPTH:
        refusal(where, "RECORD_SHAPE", f"nesting exceeds {MAX_SCAN_DEPTH} levels")
    if isinstance(node, Mapping):
        for key, value in node.items():
            place = f"{where}.{key}"
            normalised = re.sub(r"[^a-z0-9]", "", str(key).casefold())
            if normalised in ACTION_KEYS:
                refusal(where, "EXECUTABLE_REFERENCE",
                        f"{place} declares {key!r}, which is something this checker would be told to load, "
                        "open, fetch or run; an admission record describes semantics and names no action, "
                        "and it is refused rather than sandboxed")
            if normalised in CLAIM_KEYS and not _is_absence(value):
                claims.append(place)
            hazard_walk(value, place, claims, depth + 1)
    elif isinstance(node, (list, tuple)):
        for index, item in enumerate(node):
            hazard_walk(item, f"{where}[{index}]", claims, depth + 1)
    elif isinstance(node, str):
        if RETRIEVAL_SCHEME_RX.search(node):
            refusal(where, "REMOTE_RETRIEVAL",
                    f"{where} carries a retrieval target ({node[:80]!r}); this checker fetches nothing, so "
                    "an extension whose specification has to be downloaded, installed or looked up at "
                    "runtime has no bytes here whose semantics anyone could verify")
        # The test-pointer shape is masked out before the executable scan, and only that shape: see
        # TEST_POINTER_RX. A pointer to a test that exists is a citation of a proof, and check_evidence
        # demands the file, the prefix and the def; anything else that ends in a source suffix is still
        # seen by the scan below and refused here.
        scanned = TEST_POINTER_RX.sub(" ", node)
        if EXECUTABLE_VALUE_RX.search(scanned) or CALL_SHAPE_RX.search(scanned):
            refusal(where, "EXECUTABLE_REFERENCE",
                    f"{where} names an executable or a call ({node[:80]!r}); a pinned validator is a "
                    "machine-readable schema and never code the record points at")


def scan_hazards(document: Any, where: str) -> None:
    """Refuse a document that names something to run, a target to fetch, or a grant it asserts.

    An admitted extension is a *description* of semantics, and a description that carries an action is not
    that description any more. Nothing is executed, resolved or fetched on the way to this refusal, and
    this module holds no code path that reaches a document's contents as an action.
    """
    claims: list[str] = []
    hazard_walk(document, where, claims)
    if claims:
        refusal(where, "GRANT_CLAIM",
                "these fields assert a grant instead of stating its absence: " + ", ".join(claims) +
                "; a record carrying its own approval, qualification, certification or authorization is "
                "refused, not trusted. Use one of: " + ", ".join(NOT_CLAIM_VALUES))


def extension_key_grammar() -> re.Pattern[str]:
    """The extension-key grammar, read from the schema that publishes it.

    ``schemas/interface.schema.json`` is the surface a contract is validated against, so the identity a
    record must carry is that document's grammar and not a second opinion here. If the published pattern,
    its bound, or the agreement between the informational and mandatory key surfaces moves, admission stops
    with a refusal that says so instead of drifting behind the schema.
    """
    if "rx" in _GRAMMAR:
        return _GRAMMAR["rx"]
    where = "schemas/interface.schema.json"
    schema = load(data_path("schemas", "interface.schema.json"))
    try:
        names = schema["properties"]["extensions"]["propertyNames"]
        mandatory = schema["properties"]["required_extensions"]["propertyNames"]
        census = schema["properties"]["extensions"]["maxProperties"]
    except (KeyError, TypeError):
        refusal(where, "IDENTITY_NOT_NAMESPACED",
                "the extension key surface this framework admits into is no longer declared")
    pattern = names.get("pattern")
    if not isinstance(pattern, str) or pattern != mandatory.get("pattern"):
        refusal(where, "IDENTITY_NOT_NAMESPACED",
                "the informational and mandatory extension keys are declared with two different grammars, "
                "so no single identity could be admitted against both")
    if names.get("maxLength") != KEY_MAX_LENGTH:
        refusal(where, "IDENTITY_NOT_NAMESPACED",
                f"the published key length bound is no longer {KEY_MAX_LENGTH}, so the identity budget "
                "this module was written against has moved")
    if census != KEY_CENSUS:
        refusal(where, "IDENTITY_NOT_NAMESPACED",
                f"the published per-document extension census is no longer {KEY_CENSUS}")
    try:
        compiled = re.compile(pattern)
    except re.error as exc:
        refusal(where, "IDENTITY_NOT_NAMESPACED", f"the published grammar does not compile: {exc}")
    _GRAMMAR["rx"] = compiled
    return compiled


def extension_artifact(rel_path: str) -> Path:
    """One path inside the admitted tree, shape-checked before it is joined and never outside it.

    An absolute part, a Windows separator, a NUL, an escaping segment or a first segment that is not
    ``extensions`` is refused instead of read. A pin that could name ``../`` or an absolute path would not
    be a pin on admitted content, and the whole claim of this framework is that a verdict reaches only
    bytes it can point at in this tree.
    """
    where = f"extensions pin {rel_path!r}"
    if not isinstance(rel_path, str) or not rel_path:
        refusal(where, "ARTIFACT_ESCAPE", "a pin carries no path")
    if rel_path.startswith("/") or "\\" in rel_path or "\x00" in rel_path:
        refusal(where, "ARTIFACT_ESCAPE", f"{rel_path!r} is not a repository-relative POSIX path")
    parts = PurePosixPath(rel_path).parts
    if not parts or any(part in ("", ".", "..") for part in parts):
        refusal(where, "ARTIFACT_ESCAPE", f"{rel_path!r} contains an escaping or an empty segment")
    if parts[0] != EXTENSION_DIR:
        refusal(where, "ARTIFACT_ESCAPE",
                f"{rel_path} leaves {EXTENSION_DIR}/; a pinned artifact lives inside the admitted tree, "
                "and a record that can point elsewhere can point at anything in the repository")
    return data_path(*parts)


def artifact_identity(rel_path: str, where: str) -> dict[str, int | str]:
    """Exact bytes of one pinned artifact, measured through the shared byte-identity reader."""
    target = extension_artifact(rel_path)
    if not target.is_file():
        refusal(where, "ARTIFACT_ABSENT",
                f"{rel_path} is pinned but absent, so the semantics this record declares have no bytes "
                "anyone could verify against")
    return file_identity(target, MAX_ARTIFACT_BYTES, f"extensions: {rel_path}")


def read_extension_schema(name: str) -> dict:
    """One schema of this framework, from ``extensions/schemas/``, meta-validated before it is applied."""
    if not isinstance(name, str) or "/" in name or "\\" in name or name in ("", ".", ".."):
        refusal(f"extensions/schemas/{name!r}", "ARTIFACT_ESCAPE", "not a schema file name")
    document = load(data_path(EXTENSION_DIR, "schemas", name))
    try:
        Draft202012Validator.check_schema(document)
    except Exception as exc:  # a broken meta-schema reaches us through Exception
        refusal(f"extensions/schemas/{name}", "SCHEMA_UNCHECKABLE",
                f"the framework schema is not a valid Draft 2020-12 schema: {str(exc)[:200]}")
    document["_file"] = name
    return document


def schema_surface(extra: Sequence[tuple[str, Mapping[str, Any]]]) -> Registry:
    """The committed schema set plus these extension schemas, with nothing retrieved from anywhere.

    An extension schema may reference the candidate surface -- ``unit-registry.schema.json`` reuses the
    published lexical unit code rather than widening it -- and may not claim an identity the published set
    owns or sits under, because two files answering one identifier would make an admitted pin mean two
    things. What is returned is the committed registry extended in memory; no reference leaves the tree.
    """
    registry = schema_registry()
    pairs = []
    for item in extra:
        # A schema read from the tree arrives as a document carrying the name it was read under; a caller that
        # holds an in-memory document passes the pair. Both are the same resource to a registry.
        name, document = (item.get("_file"), item) if isinstance(item, Mapping) else item
        if document is None:
            refusal(f"extensions/schemas/{name}", "SCHEMA_UNCHECKABLE",
                    "a schema reached the surface under no file name")
        identity = document.get("$id")
        if not isinstance(identity, str) or not identity:
            refusal(f"extensions/schemas/{name}", "SCHEMA_UNCHECKABLE",
                    "the schema declares no $id, so no pin can name it")
        if identity in registry or identity.startswith("https://zarc-labs.github.io/OAIF/schemas/"):
            refusal(f"extensions/schemas/{name}", "SCHEMA_UNCHECKABLE",
                    f"{identity} is an identity the committed schema surface owns or claims; an extension "
                    "schema is published under an identifier of its own")
        body = {key: value for key, value in document.items() if key != "_file"}
        pairs.append((identity, Resource.from_contents(body, default_specification=DRAFT202012)))
    return registry.with_resources(pairs)


def validate_shape(document: Any, schema: Mapping[str, Any], registry: Registry, where: str,
                   code: str = "RECORD_SHAPE") -> None:
    """Apply one pinned JSON Schema offline, and refuse with that shape's own code."""
    validator = Draft202012Validator({key: value for key, value in schema.items() if key != "_file"},
                                     registry=registry)
    try:
        errors = sorted(validator.iter_errors(document),
                        key=lambda e: (tuple(str(p) for p in e.absolute_path), e.message))
    except Unresolvable as exc:
        refusal(where, "SCHEMA_UNCHECKABLE",
                f"a schema reference cannot be satisfied from this checkout ({exc}); this checker retrieves "
                "nothing, so the schema set has to be complete beside this package")
    if errors:
        err = max(errors, key=lambda e: (len(tuple(e.absolute_path)), -len(e.message)))
        loc = ".".join(str(p) for p in err.absolute_path) or "$"
        refusal(where, code, f"{loc}: {err.message[:300]}")


def payload_accepts(schema: Mapping[str, Any], payload: Any, registry: Registry) -> bool:
    """Whether one pinned schema accepts one payload, as the pinned schema says and nothing else decides."""
    try:
        return Draft202012Validator({key: value for key, value in schema.items() if key != "_file"},
                                    registry=registry).is_valid(payload)
    except Unresolvable as exc:
        refusal("extension schema", "SCHEMA_UNCHECKABLE",
                f"the pinned extension schema references something this checkout cannot resolve ({exc}); "
                "nothing is retrieved to satisfy it")
        return False


def version_parts(value: Any, where: str, what: str = "version") -> tuple[int, int]:
    """The (major, minor) pair of a concrete dotted version, or a refusal naming what is wrong."""
    if not isinstance(value, str):
        refusal(where, "VERSION_IMPRECISE", f"{what} must be a quoted version string")
    text = value.strip()
    if text.casefold() in SOFT_VERSIONS or not VERSION_RX.fullmatch(text):
        refusal(where, "VERSION_IMPRECISE",
                f"{what} {value!r} is not a concrete dotted version; a token naming a set or a mood (any, "
                "latest, 1.x, a range, a branch) pins nothing, and an immutable reference has to outlive "
                "the sentence that wrote it")
    numbers = re.findall(r"[0-9]+", text)
    return int(numbers[0]), int(numbers[1]) if len(numbers) > 1 else 0


def pin_shape(pin: Any, where: str, what: str) -> dict:
    """The closed artifact-pin shape: ``uri`` + ``version`` + ``sha256`` + in-tree ``path``."""
    if not isinstance(pin, Mapping):
        refusal(where, "RECORD_SHAPE", f"{what} is not an artifact pin object")
    missing = [field for field in PIN_FIELDS if field not in pin]
    extra = sorted(set(pin) - set(ARTIFACT_FIELDS))
    if missing:
        refusal(where, "RECORD_SHAPE", f"{what} pin is missing {', '.join(missing)}")
    if extra:
        refusal(where, "RECORD_SHAPE", f"{what} pin carries undeclared {', '.join(extra)}")
    recorded = pin["sha256"]
    if not (isinstance(recorded, str) and re.fullmatch(r"[0-9a-f]{64}", recorded)):
        refusal(where, "RECORD_SHAPE", f"{what} sha256 is not 64 lowercase hex digits")
    version_parts(pin["version"], where, f"{what} version")
    return dict(pin)


def pin_verified(pin: Any, where: str, what: str) -> dict[str, int | str]:
    """Re-hash one pinned artifact and compare it with the recorded identifier and digest.

    A pin whose bytes disagree is not a stale note: it names a different artifact than the one the register
    says it admitted, so the verdict has to be re-derived from the bytes that are actually here.
    """
    declared = pin_shape(pin, where, what)
    measured = artifact_identity(declared["path"], where)
    identity = ARTIFACT_URI_PREFIX + declared["path"]
    if declared["uri"] != identity:
        refusal(where, "DIGEST_DISAGREES",
                f"{what} uri {declared['uri']!r} is not the identifier of the pinned bytes ({identity}); "
                "an artifact identifier names repository content or it names nothing")
    if declared["sha256"] != measured["sha256"]:
        refusal(where, "DIGEST_DISAGREES",
                f"{what} sha256 {declared['sha256'][:16]}... does not match the bytes of "
                f"{declared['path']} ({measured['sha256'][:16]}...); the pin and the artifact are two "
                "different things and only one of them was admitted")
    if "size" in declared and declared["size"] != measured["size"]:
        refusal(where, "DIGEST_DISAGREES", f"{what} size disagrees with {declared['path']}")
    return measured


def criteria_identity(pin: Any, where: str) -> dict[str, int | str]:
    """Re-hash the pinned criteria document, which is the one pin that does not live under ``extensions/``.

    Every rule ``pin_verified`` holds an artifact to binds here unchanged: the closed pin shape, a
    repository-relative POSIX path with no escaping or empty segment, an existing regular file measured
    through the shared byte-identity reader under the same size ceiling, and a declared ``uri``,
    ``sha256`` and optional ``size`` that agree with those bytes. What differs is only the first segment,
    because the criteria are the specification and not the content it decides: a path that leaves
    ``CRITERIA_PATH`` is refused with ``CRITERIA_DISAGREE`` rather than read, so the register cannot point
    its own rulebook at a copy of itself.
    """
    declared = pin_shape(pin, where, "criteria")
    rel_path = declared["path"]
    if rel_path != CRITERIA_PATH:
        refusal(where, "CRITERIA_DISAGREE",
                f"the criteria pin names {rel_path!r}; the rules these verdicts are measured against are "
                f"{CRITERIA_PATH}, and a register that verifies against another document decides nothing")
    parts = PurePosixPath(rel_path).parts
    if rel_path.startswith("/") or "\\" in rel_path or "\x00" in rel_path \
            or any(part in ("", ".", "..") for part in parts):
        refusal(where, "ARTIFACT_ESCAPE", f"{rel_path!r} is not a repository-relative POSIX path")
    target = data_path(*parts)
    if not target.is_file():
        refusal(where, "ARTIFACT_ABSENT",
                f"{rel_path} is pinned but absent, so the admission criteria every verdict rests on have no "
                "bytes anyone could read")
    measured = file_identity(target, MAX_ARTIFACT_BYTES, f"extensions: {rel_path}")
    identity = ARTIFACT_URI_PREFIX + rel_path
    if declared["uri"] != identity:
        refusal(where, "DIGEST_DISAGREES",
                f"criteria uri {declared['uri']!r} is not the identifier of the pinned bytes ({identity})")
    if declared["sha256"] != measured["sha256"]:
        refusal(where, "DIGEST_DISAGREES",
                f"criteria sha256 {declared['sha256'][:16]}... does not match the bytes of {rel_path} "
                f"({measured['sha256'][:16]}...); the register verifies against words that are no longer there")
    if "size" in declared and declared["size"] != measured["size"]:
        refusal(where, "DIGEST_DISAGREES", f"criteria size disagrees with {rel_path}")
    return measured


def version_admissible(rule: str, admitted_version: str, declared: str, where: str) -> None:
    """Apply one extension's own compatibility rule to a version a document names."""
    base = version_parts(admitted_version, where, "admitted version")
    want = version_parts(declared, where, "declared version")
    if rule == "EXACT_VERSION":
        allowed = declared == admitted_version
    elif rule == "MAJOR_SERIES":
        allowed = want[0] == base[0]
    else:
        allowed = want[0] == base[0] and want[1] >= base[1]
    if not allowed:
        refusal(where, "VERSION_INCOMPATIBLE",
                f"version {declared} is not admissible under this extension's declared compatibility rule "
                f"{rule} (admitted {admitted_version}); the rule is the extension's own declaration and the "
                "checker does not improve on it")


def register_path() -> Path:
    """The admission register: ``extensions/register.json``.

    The directory is spelled as a resolver-argument literal here as well as living in ``EXTENSION_DIR``,
    because the packaging census counts the literal arguments shipped code hands the resolver: a data
    directory reached only through a constant name is invisible to it, and ``oaif/contract.DATA_DIRS`` is
    gated against that census.
    """
    return data_path("extensions", "register.json")


def load_register(path: Path | None = None) -> dict:
    """The admission register: read, hazard-scanned, structurally checked and self-consistent."""
    document = load(path or register_path())
    where = "extensions/register.json"
    if document.get("format") != REGISTER_FORMAT:
        refusal(where, "REGISTER_SHAPE",
                f"format {document.get('format')!r} is not the register identity this build emits "
                f"({REGISTER_FORMAT})")
    schemas = framework_schemas()
    register_schema = read_extension_schema(REGISTER_SCHEMA_FILE)
    validate_shape(document, register_schema,
                   schema_surface([(REGISTER_SCHEMA_FILE, register_schema),
                                   (RECORD_SCHEMA_FILE, schemas[0])]),
                   where, "REGISTER_SHAPE")
    scan_hazards(document, where)
    if tuple(sorted(document)) != REGISTER_FIELDS:
        refusal(where, "REGISTER_SHAPE",
                "the register's field set is not the census this module declares: "
                + ", ".join(REGISTER_FIELDS))
    for field, value in FIXED_CLAIMS.items():
        if document[field] != value:
            refusal(where, "GRANT_CLAIM",
                    f"{field} must state {value!r}; this register admits semantics and grants nothing")
    if document["independent_review"] != "NOT_RECORDED":
        refusal(where, "GRANT_CLAIM",
                "independent_review must be NOT_RECORDED: no review from outside this repository is "
                "recorded here, and a mechanical admission must not be readable as one")
    identities = [(row["id"], row["version"]) for row in document["extensions"]]
    if len(identities) != len(set(identities)):
        refusal(where, "IDENTITY_DUPLICATE",
                "one extension identity is listed twice, so a document naming it would resolve to "
                "whichever record this file happened to read last")
    prefixes = [entry["prefix"] for entry in document["namespaces"]]
    if len(prefixes) != len(set(prefixes)):
        refusal(where, "REGISTER_SHAPE", "one namespace prefix is declared twice")
    for entry in document["namespaces"]:
        prefix = entry["prefix"]
        if entry["policy"] not in NAMESPACE_POLICIES:
            refusal(where, "REGISTER_SHAPE",
                    f"namespace {prefix} declares a policy outside: " + ", ".join(NAMESPACE_POLICIES))
        statement(entry["owner"], where, f"namespace {prefix} owner")
        for other in prefixes:
            if other != prefix and (other.startswith(prefix + ".") or prefix.startswith(other + ".")):
                refusal(where, "REGISTER_SHAPE",
                        f"namespaces {prefix} and {other} overlap, so one key would sit under two owners "
                        "with two admission policies and the answer would depend on read order")
    for decline in document["declines"]:
        for code in decline["codes"]:
            if code not in REFUSALS:
                refusal(where, "REGISTER_SHAPE", f"the declines census names undeclared refusal {code}")
        statement(decline["reason"], where, f"declines {decline['id']} reason")
    unsupported = document["unsupported"]
    if unsupported["mandatory"] != "BLOCKED" or unsupported["code"] != CONTRACT_REFUSAL:
        refusal(where, "REGISTER_SHAPE",
                "the unsupported-extension policy must keep mandatory semantics blocked with "
                f"{CONTRACT_REFUSAL}; unknown mandatory semantics are never treated as implemented")
    if sorted(unsupported["never_read_as"]) != sorted(FORBIDDEN_READINGS):
        refusal(where, "REGISTER_SHAPE",
                "the unsupported-extension policy must name every reading it forbids: "
                + ", ".join(sorted(FORBIDDEN_READINGS)))
    if unsupported["informational"] != "PRESERVED":
        refusal(where, "REGISTER_SHAPE",
                "an unadmitted informational payload is preserved as data; anything else here would make it "
                "a source of policy truth (specification/core.md:85)")
    return document


def record_row(register: Mapping[str, Any], key: str, version: str | None = None) -> dict | None:
    """The register row for one extension identity, newest first when no version is named."""
    rows = [row for row in register["extensions"]
            if row["id"] == key and (version is None or row["version"] == version)]
    if not rows:
        return None
    return sorted(rows, key=lambda row: version_parts(row["version"], "register"))[-1]


def record_for(records: Mapping[tuple[str, str], Mapping[str, Any]], row: Mapping[str, Any],
               where: str) -> Mapping[str, Any]:
    """One record from a read set, or a refusal naming the identity whose bytes were never supplied."""
    document = records.get((row["id"], row["version"]))
    if document is None:
        refusal(where, "ARTIFACT_ABSENT",
                f"{row['path']} is not in the register's read set, so the bytes this verdict rests on are "
                "absent and nothing about this extension can be re-derived")
    return document


def read_record(row: Mapping[str, Any]) -> dict:
    """Read one register-listed record, verify its pin, and cross-check what the register claims."""
    where = f"extensions entry {row['id']}@{row['version']}"
    pin_verified({field: row[field] for field in PIN_FIELDS}, where, "record")
    document = load(extension_artifact(row["path"]))
    if document.get("id") != row["id"] or document.get("version") != row["version"]:
        refusal(where, "STATE_DISAGREES",
                "the register lists a record whose own identity declaration disagrees with the entry")
    if document.get("admission", {}).get("state") != row["state"]:
        refusal(where, "STATE_DISAGREES",
                f"the register says {row['state']} while the record says "
                f"{document.get('admission', {}).get('state')}")
    if list(row["refusals"]) != list(document.get("admission", {}).get("refusals", [])):
        refusal(where, "STATE_DISAGREES",
                "the register lists refusals the record does not declare for itself (or the reverse), so the "
                "two places one verdict is written down no longer say the same thing")
    if digest(document) != row["canonical_sha256"]:
        refusal(where, "DIGEST_DISAGREES",
                f"{row['path']} no longer canonicalises to the recorded digest, so the semantics this "
                "register pins are not the semantics the file now holds")
    return document


def read_records(register: Mapping[str, Any]) -> dict[tuple[str, str], dict]:
    """Every record the register lists, read once, hazard-scanned, keyed by identity."""
    found: dict[tuple[str, str], dict] = {}
    for row in register["extensions"]:
        document = read_record(row)
        # A REJECTED row is refused content, and its refusal may well be the hazard itself: scanning it here
        # would raise before diagnose() could collect the code the register declares, turning the
        # illustration into a crash instead of a verdict. diagnose() runs the same scan and records it.
        if row["state"] != "REJECTED":
            scan_hazards(document, f"extension {row['id']}@{row['version']}")
        found[(row["id"], row["version"])] = document
    if len(found) != len(register["extensions"]):
        refusal("extensions/register.json", "IDENTITY_DUPLICATE", "two register entries resolve to one")
    return found


def framework_schemas() -> tuple[dict, dict]:
    """The record and vector shape schemas, read from the tree on every call rather than cached."""
    return (read_extension_schema(RECORD_SCHEMA_FILE), read_extension_schema(VECTORS_SCHEMA_FILE))


def extension_schema(record: Mapping[str, Any]) -> dict:
    """The record's own pinned machine-readable schema, read from the admitted tree."""
    document = read_extension_schema(Path(record["schema"]["path"]).name)
    if ARTIFACT_URI_PREFIX + record["schema"]["path"] != document.get("$id"):
        refusal(f"extension {record['id']}", "SCHEMA_UNCHECKABLE",
                f"{record['schema']['path']} is not published under the pinned identifier")
    return document


def check_format(record: Mapping[str, Any], register: Mapping[str, Any],
                 records: Mapping[tuple[str, str], Mapping[str, Any]], where: str,
                 schemas: Sequence[dict], registry: Registry) -> None:
    if record["format"] != RECORD_FORMAT:
        refusal(where, "RECORD_SHAPE",
                f"format {record['format']!r} is not the record identity this build emits "
                f"({RECORD_FORMAT})")
    if tuple(sorted(record)) != RECORD_FIELDS:
        refusal(where, "RECORD_SHAPE",
                "the record's field set is not the census this module declares: " + ", ".join(RECORD_FIELDS))


def check_identity(record: Mapping[str, Any], register: Mapping[str, Any],
                   records: Mapping[tuple[str, str], Mapping[str, Any]], where: str,
                   schemas: Sequence[dict], registry: Registry) -> None:
    """Versioned, namespaced identity: the key, the namespace under it, its owner, its version, its state.

    A name alone is not registration (``specification/core.md:95``). The key has to satisfy the published
    grammar, fall under exactly one namespace the register declares, agree with that declaration's owner and
    policy, carry a version the checker can decide compatibility against, and keep its declared state,
    basis, outstanding needs and refusals in one consistent set.
    """
    key = record["id"]
    if len(key) > KEY_MAX_LENGTH or not extension_key_grammar().match(key):
        refusal(where, "IDENTITY_NOT_NAMESPACED",
                f"{key!r} is not a valid extension key under the grammar schemas/"
                "interface.schema.json declares for extensions and required_extensions")
    matches = [entry for entry in register["namespaces"]
               if key == entry["prefix"] or key.startswith(entry["prefix"] + ".")]
    if not matches:
        refusal(where, "NAMESPACE_UNDECLARED",
                f"no namespace in the register claims {key}, so its owner and its admission policy are "
                "undeclared; a name alone is not registration")
    best = max(matches, key=lambda entry: len(entry["prefix"]))
    if record["namespace"]["prefix"] != best["prefix"]:
        refusal(where, "OWNER_DISAGREES",
                f"the record declares namespace {record['namespace']['prefix']!r} while this key falls "
                f"under {best['prefix']}")
    if record["namespace"]["owner"] != best["owner"]:
        refusal(where, "OWNER_DISAGREES",
                "the record restates an owner the register does not declare for this namespace; an owner is "
                "declared once, in the namespace census")
    version_parts(record["version"], where, "extension version")
    admission = record["admission"]
    state = admission["state"]
    if state not in POLICY_STATES[best["policy"]]:
        refusal(where, "NAMESPACE_POLICY_DISAGREES",
                f"namespace {best['prefix']} is admitted under policy {best['policy']}, which permits only: "
                + ", ".join(POLICY_STATES[best["policy"]]))
    if admission["basis"] != STATE_TO_BASIS[state]:
        refusal(where, "STATE_DISAGREES",
                f"basis {admission['basis']!r} does not pair with state {state}")
    if admission["scope"] not in ADMISSION_SCOPES:
        refusal(where, "STATE_DISAGREES",
                f"admission scope {admission['scope']!r} is not SEMANTICS_ONLY: this framework admits the "
                "semantics of an extension and nothing wider")
    for need in admission["outstanding"]:
        if need not in OUTSTANDING_NEEDS:
            refusal(where, "STATE_DISAGREES", f"outstanding names undeclared need {need}")
    for code in admission["refusals"]:
        if code not in REFUSALS:
            refusal(where, "STATE_DISAGREES", f"refusals names undeclared code {code}")
    if state == "ADMITTED" and (admission["outstanding"] or admission["refusals"]):
        refusal(where, "STATE_DISAGREES",
                "an ADMITTED record may not carry an outstanding need or a refusal; either the need is "
                "recorded and the state is PROVISIONAL, or the criteria are refused")
    if state == "PROVISIONAL" and not admission["outstanding"]:
        refusal(where, "STATE_DISAGREES",
                "a PROVISIONAL record must name the external need that keeps it from admission, because the "
                "honest outcome of an unmet requirement outside this tree is that requirement")
    if state == "REJECTED" and not admission["refusals"]:
        refusal(where, "STATE_DISAGREES",
                "a REJECTED record must carry the refusal codes that fire against it, so a reader can "
                "re-derive the rejection instead of taking it on trust")


def check_claims(record: Mapping[str, Any], register: Mapping[str, Any],
                 records: Mapping[tuple[str, str], Mapping[str, Any]], where: str,
                 schemas: Sequence[dict], registry: Registry) -> None:
    """The non-claims, which are not decoration: an admission that claims a grant is a refused record."""
    for field, value in FIXED_CLAIMS.items():
        if record[field] != value:
            refusal(where, "GRANT_CLAIM", f"{field} must state {value!r}")
    claims = record["claims_no"]
    if len(claims) > MAX_LIST:
        refusal(where, "RECORD_SHAPE", f"claims_no exceeds {MAX_LIST} entries")
    for claim in claims:
        if claim not in CLAIMS_NEVER:
            refusal(where, "CLAIMS_INCOMPLETE", f"claims_no names undeclared claim {claim}")
    if not set(REQUIRED_CLAIMS) <= set(claims):
        refusal(where, "CLAIMS_INCOMPLETE",
                "an admission must disclaim at least " + ", ".join(REQUIRED_CLAIMS) + "; admitting a "
                "semantics says it is checkable, not that anything is approved, qualified, authorized or "
                "independently reviewed")
    if record["admission"]["independent_review"] != "NOT_RECORDED":
        refusal(where, "GRANT_CLAIM",
                "independent_review must be NOT_RECORDED; this repository records no external review of an "
                "extension, and admission must not be read as one")


def check_artifacts(record: Mapping[str, Any], register: Mapping[str, Any],
                    records: Mapping[tuple[str, str], Mapping[str, Any]], where: str,
                    schemas: Sequence[dict], registry: Registry) -> None:
    """Verify the two artifacts verifiability rests on: the semantic specification and the schema.

    Both have to be plain files in the admitted tree hashing to the recorded digest, and the schema has to
    be a usable Draft 2020-12 schema that actually accepts the record's own demonstration payload. Someone
    holding these bytes, the pinned framework schemas and no network can repeat the decision, which is all
    that "independently verifiable" claims here.
    """
    for field in ("specification", "schema"):
        pin_verified(record[field], where, field)
    specification = record["specification"]["path"]
    if not specification.startswith(SPECIFICATION_DIR + "/"):
        refusal(where, "SPECIFICATION_ABSENT",
                f"{specification} is not a semantic specification inside the admitted tree; the public "
                "semantic specification core.md:95 asks for is a document, not a name")
    if not record["schema"]["path"].startswith(SCHEMA_DIR + "/"):
        refusal(where, "SCHEMA_UNCHECKABLE",
                f"{record['schema']['path']} is not a machine-readable schema inside the admitted tree")
    schema_document = extension_schema(record)
    try:
        Draft202012Validator.check_schema(schema_document)
    except Exception as exc:
        refusal(where, "SCHEMA_UNCHECKABLE",
                f"the pinned extension schema is not a valid Draft 2020-12 schema: {str(exc)[:200]}")
    if schema_document.get("$id") != record["schema"]["uri"]:
        refusal(where, "SCHEMA_UNCHECKABLE",
                f"{record['schema']['path']} declares $id {schema_document.get('$id')!r}, which is not the "
                f"pinned identifier {record['schema']['uri']!r}; the bytes and the name have to be one thing")
    validate_shape(record["validation"]["probe"], schema_document,
                   schema_surface(list(schemas) + [(Path(record["schema"]["path"]).name, schema_document)]),
                   f"{where} validation.probe", "SCHEMA_UNCHECKABLE")


def check_semantics(record: Mapping[str, Any], register: Mapping[str, Any],
                    records: Mapping[tuple[str, str], Mapping[str, Any]], where: str,
                    schemas: Sequence[dict], registry: Registry) -> None:
    """Deterministic interpretation: what is declared, and how a stranger decides it without this checker.

    A rule whose decision procedure is interpretation, a runtime, a host tool, a statistic or a person is not
    independently verifiable from repository content, so the admitted kinds are ``ARITHMETIC`` and
    ``STRUCTURAL`` and nothing else. The execution constraint bites a second time here: the validation
    interface has exactly one admitted mode, a declarative schema, and a mode that names code is refused
    instead of run.
    """
    semantics = record["semantics"]
    if semantics["kind"] not in SEMANTIC_KINDS:
        refusal(where, "SEMANTICS_NOT_DECIDABLE",
                f"semantic kind {semantics['kind']!r} is outside: " + ", ".join(SEMANTIC_KINDS))
    statement(semantics["law"], where, "semantics law")
    rules = semantics["rules"]
    if not rules:
        refusal(where, "RULES_EMPTY",
                "the record declares no rule, so there is nothing for a reader to check and nothing for a "
                "vector to exercise")
    if len(rules) > MAX_STATEMENTS:
        refusal(where, "RULES_EMPTY", f"a record declares more than {MAX_STATEMENTS} rules")
    for rule in rules:
        if rule["decidable_by"] not in DECIDABLE_BY:
            refusal(where, "SEMANTICS_NOT_DECIDABLE",
                    f"rule {rule['id']} is decided by {rule['decidable_by']}; only "
                    + ", ".join(DECIDABLE_BY) + " rules are independently verifiable here, because a rule "
                    "needing interpretation, a runtime, a host tool or a person cannot be re-checked offline "
                    "by someone who does not share this repository's judgement")
        statement(rule["statement"], where, f"rule {rule['id']} statement")
    ids = [rule["id"] for rule in rules]
    if len(ids) != len(set(ids)):
        refusal(where, "RULES_EMPTY", "two rules share one id, so a vector cannot say which one it tests")
    if record["validation"]["mode"] not in VALIDATION_MODES:
        refusal(where, "VALIDATOR_NOT_DECLARATIVE",
                f"validation mode {record['validation']['mode']!r} is not a declarative interface; the "
                "admitted modes are: " + ", ".join(VALIDATION_MODES) + ". A mode that runs code, calls a host "
                "tool or loads an adapter is refused outright, because an extension document that can name a "
                "validator can name anything")
    if not record["limitations"]:
        refusal(where, "LIMITATIONS_EMPTY",
                "a record that states no limitation is claiming a completeness it has not shown")
    if len(record["limitations"]) > MAX_STATEMENTS:
        refusal(where, "LIMITATIONS_EMPTY", f"limitations exceed {MAX_STATEMENTS} entries")
    for limitation in record["limitations"]:
        statement(limitation, where, "limitation")


def check_rights(record: Mapping[str, Any], register: Mapping[str, Any],
                 records: Mapping[tuple[str, str], Mapping[str, Any]], where: str,
                 schemas: Sequence[dict], registry: Registry) -> None:
    """Rights and provenance, recorded as they stand, including where they do not stand."""
    rights = record["rights"]
    try:
        licence_expression(rights["licence"], where)
    except InvalidContract as exc:
        refusal(where, "RIGHTS_UNNAMED", str(exc).partition(": ")[2])
    if rights["redistribution"] not in REDISTRIBUTION:
        refusal(where, "RIGHTS_UNNAMED",
                f"redistribution {rights['redistribution']!r} is outside: " + ", ".join(REDISTRIBUTION))
    statement(rights["provenance"], where, "provenance")
    if rights["redistribution"] == "EXTERNAL_SOURCE_PINNED" \
            and not PROVENANCE_EDITION_RX.search(rights["provenance"]):
        refusal(where, "PROVENANCE_IMPRECISE",
                "a record that claims an externally pinned source has to say which edition it is pinned "
                f"from, in a form a reader can compare with the upstream document; {rights['provenance'][:80]!r} "
                "names a source and no edition, so the pin points at nothing anyone can locate")
    if rights["redistribution"] == "EXTERNAL_SOURCE_UNVERIFIED" \
            and "RIGHTS_EDITION_PROVENANCE" not in record["admission"]["outstanding"]:
        refusal(where, "RIGHTS_UNNAMED",
                "an unverified external source has to be recorded as an outstanding need rather than "
                "admitted; copying a table into this tree does not clear its rights")


def check_compatibility(record: Mapping[str, Any], register: Mapping[str, Any],
                        records: Mapping[tuple[str, str], Mapping[str, Any]], where: str,
                        schemas: Sequence[dict], registry: Registry) -> None:
    """The extension's own compatibility policy, and the one thing no policy is permitted to say.

    Mission section 12 asks for extension compatibility rules; ``specification/core.md:85`` decides precedence,
    so a rule that overrides, relaxes or widens what the core and the profile oblige is refused whatever its
    version arithmetic says. An extension adds semantics or it is not admitted.
    """
    compatibility = record["compatibility"]
    rule = compatibility["rule"]
    if not isinstance(rule, str) or rule.casefold() in SOFT_VERSIONS:
        refusal(where, "COMPATIBILITY_UNSTATED", "no compatibility rule is declared")
    if rule not in COMPATIBILITY_RULES:
        refusal(where, "COMPATIBILITY_UNSTATED",
                f"compatibility rule {rule!r} is outside: " + ", ".join(COMPATIBILITY_RULES))
    if compatibility["core_precedence"] not in CORE_PRECEDENCE:
        refusal(where, "CORE_PRECEDENCE_OVERRIDE",
                f"core_precedence {compatibility['core_precedence']!r} asserts that this extension changes "
                "what the core and the profile oblige; an extension may add semantics and never relax, "
                "widen or replace them")
    added = compatibility["adds_fields"]
    if len(added) > MAX_LIST:
        refusal(where, "COMPATIBILITY_UNSTATED", f"adds_fields exceeds {MAX_LIST} entries")
    if added != sorted(set(added)):
        refusal(where, "COMPATIBILITY_UNSTATED",
                "adds_fields must be a sorted set of the member names this extension introduces")
    for name in added:
        if not MEMBER_NAME_RX.fullmatch(name):
            refusal(where, "COMPATIBILITY_UNSTATED",
                    f"adds_fields names {name!r}, which is not a member name this surface carries")
    statement(compatibility["upgrade"], where, "compatibility upgrade note")
    if len(compatibility["breaking"]) > MAX_LIST:
        refusal(where, "COMPATIBILITY_UNSTATED", f"breaking exceeds {MAX_LIST} entries")
    for breakage in compatibility["breaking"]:
        version_parts(breakage["version"], where, "breaking version")
        statement(breakage["effect"], where, f"breaking {breakage['version']} effect")


def check_dependencies(record: Mapping[str, Any], register: Mapping[str, Any],
                       records: Mapping[tuple[str, str], Mapping[str, Any]], where: str,
                       schemas: Sequence[dict], registry: Registry) -> None:
    """Dependency declarations, resolved against the register and walked for a cycle.

    A dependency is a claim that another extension's admitted bytes carry part of this one's verifiability,
    so it has to name a listed, admitted, byte-identical record. A cycle is refused rather than resolved: a
    graph with no base has nothing to verify from.
    """
    dependencies = record["dependencies"]
    if len(dependencies) > MAX_DEPENDENCIES:
        refusal(where, "DEPENDENCY_DEPTH", f"more than {MAX_DEPENDENCIES} declared dependencies")
    rows = {(row["id"], row["version"]): row for row in register["extensions"]}
    for dependency in dependencies:
        identity = (dependency["id"], dependency["version"])
        row = rows.get(identity)
        if row is None:
            refusal(where, "DEPENDENCY_UNLISTED",
                    f"{identity[0]}@{identity[1]} is depended on but not listed in the register, so this "
                    "extension depends on semantics nobody admitted")
        if dependency["sha256"] != row["sha256"]:
            refusal(where, "DEPENDENCY_PIN_DISAGREES",
                    f"the dependency pin for {identity[0]}@{identity[1]} disagrees with the register's pin, "
                    "so two different artifacts are being called one dependency")
        if row["state"] != "ADMITTED":
            refusal(where, "DEPENDENCY_UNLISTED",
                    f"{identity[0]}@{identity[1]} is {row['state']}, so it cannot carry part of another "
                    "extension's verifiability")
        if identity == (record["id"], record["version"]):
            refusal(where, "DEPENDENCY_CYCLE", "this record depends on itself")
    walk_dependencies(record, records, where)


def walk_dependencies(record: Mapping[str, Any], records: Mapping[tuple[str, str], Mapping[str, Any]],
                      where: str) -> None:
    """Walk the declared dependency graph from one record, refusing a cycle or a runaway chain."""
    trail: list[tuple[str, str]] = []

    def visit(identity: tuple[str, str]) -> None:
        if identity in trail:
            refusal(where, "DEPENDENCY_CYCLE",
                    "extension dependencies form a cycle through "
                    + " -> ".join(f"{key}@{version}" for key, version in trail + [identity])
                    + "; a cyclic graph has no admitted base to verify from")
        if len(trail) >= MAX_DEPENDENCIES:
            refusal(where, "DEPENDENCY_DEPTH",
                    f"extension dependencies exceed {MAX_DEPENDENCIES} levels below {where}")
        trail.append(identity)
        nested = records.get(identity)
        if nested is not None:
            for dependency in nested["dependencies"]:
                visit((dependency["id"], dependency["version"]))
        trail.pop()

    visit((record["id"], record["version"]))


def check_vectors(record: Mapping[str, Any], register: Mapping[str, Any],
                  records: Mapping[tuple[str, str], Mapping[str, Any]], where: str,
                  schemas: Sequence[dict], registry: Registry) -> None:
    """Re-run the pinned conformance vectors, and refuse if any declared expectation disagrees.

    This is the deterministic validation interface of mission section 12 and the negative-and-boundary test
    need of ``specification/core.md:95``: the extension's own pinned schema is applied to pinned payloads, so
    a record cannot claim a rule its vectors do not exercise in both directions, and a vector cannot claim a
    refusal the pinned schema no longer produces. Every rule needs an admitted case and a near-miss, because
    a rule that only ever succeeds proves nothing.
    """
    vectors = record["validation"]["vectors"]
    pin_verified(vectors, where, "vectors")
    document = load(extension_artifact(vectors["path"]))
    if document.get("format") != VECTORS_FORMAT:
        refusal(where, "VECTOR_DISAGREES",
                f"{vectors['path']} declares format {document.get('format')!r}, not {VECTORS_FORMAT}")
    validate_shape(document, schemas[1], registry, where, "VECTOR_ABSENT")
    if document["extension"] != record["id"] or document["version"] != record["version"]:
        refusal(where, "VECTOR_DISAGREES",
                f"{vectors['path']} is filed for {document['extension']}@{document['version']}, not for this "
                f"record ({record['id']}@{record['version']})")
    cases = document["cases"]
    if not cases:
        refusal(where, "VECTOR_ABSENT", "the pinned vector set declares no case")
    # The vector set is admitted content, so its own declarations are hazard-scanned. What a case carries as
    # ``payload`` is deliberately left to the pinned schema: a payload is data an extension interprets, and
    # the schema that was admitted for it -- not a keyword list in this checker -- is the authority there.
    scan_hazards({key: value for key, value in document.items() if key != "cases"}
                 | {"cases": [{field: case[field] for field in CASE_FIELDS if field != "payload"}
                              for case in cases]}, where)
    for case in cases:
        if case["expect"] not in EXPECTATIONS:
            refusal(where, "VECTOR_DISAGREES",
                    f"vector case {case['id']} expects {case['expect']!r}, which is outside: "
                    + ", ".join(EXPECTATIONS))
    schema_document = extension_schema(record)
    surface = schema_surface(list(schemas) + [(Path(record["schema"]["path"]).name, schema_document)])
    declared = {rule["id"] for rule in record["semantics"]["rules"]}
    exercised: dict[str, set[str]] = {expect: set() for expect in EXPECTATIONS}
    for case in cases:
        if not set(case["rules"]) <= declared:
            refusal(where, "RULE_UNDECLARED",
                    f"vector case {case['id']} names rules this record does not declare: "
                    + ", ".join(sorted(set(case["rules"]) - declared)))
        accepts = payload_accepts(schema_document, case["payload"], surface)
        wants = case["expect"] == "ADMIT_PAYLOAD"
        if accepts != wants:
            refusal(where, "VECTOR_DISAGREES",
                    f"vector case {case['id']} expects {case['expect']} but the pinned schema "
                    f"{'accepts' if accepts else 'refuses'} that payload; the declared expectation and the "
                    "deterministic result are not one verdict, so either the illustration is stale or the "
                    "schema changed underneath it")
        exercised[case["expect"]].update(case["rules"])
    for rule in sorted(declared):
        if rule not in exercised["ADMIT_PAYLOAD"] or rule not in exercised["REFUSE_PAYLOAD"]:
            refusal(where, "RULE_UNEXERCISED",
                    f"rule {rule} is not exercised in both directions; every declared rule needs a payload "
                    "it admits and a matched near-miss it refuses")


def check_evidence(record: Mapping[str, Any], register: Mapping[str, Any],
                   records: Mapping[tuple[str, str], Mapping[str, Any]], where: str,
                   schemas: Sequence[dict], registry: Registry) -> None:
    """Resolve every evidence pointer against this tree, so a claim points at something that exists.

    An ``ARTIFACT`` pointer re-hashes bytes, a ``TEST`` pointer finds the function definition in the
    committed test tree, and a ``CLAUSE`` pointer finds the quoted text at the quoted line of the committed
    document. Evidence that resolves to nothing is a claim with no ground under it, which is the failure mode
    finding OAIF-006 is about.
    """
    if not record["evidence"]:
        refusal(where, "EVIDENCE_ABSENT", "the record cites no evidence for its verdict")
    if len(record["evidence"]) > MAX_LIST:
        refusal(where, "EVIDENCE_ABSENT", f"more than {MAX_LIST} evidence rows")
    for item in record["evidence"]:
        kind = item["kind"]
        if kind not in EVIDENCE_KINDS:
            refusal(where, "EVIDENCE_UNVERIFIABLE",
                    f"evidence kind {kind!r} is outside: " + ", ".join(EVIDENCE_KINDS))
        if kind == "ARTIFACT":
            for field in ("path", "sha256", "uri", "version"):
                if field not in item:
                    refusal(where, "EVIDENCE_UNVERIFIABLE",
                            f"an ARTIFACT evidence row names no {field}, so it pins nothing")
            pin_verified({field: item[field] for field in item if field in ARTIFACT_FIELDS},
                         where, "evidence artifact")
            continue
        if "pointer" not in item:
            refusal(where, "EVIDENCE_UNVERIFIABLE", f"a {kind} evidence row names no pointer")
        pointer = item["pointer"]
        if "\\" in pointer or "\x00" in pointer or ".." in pointer.split("/"):
            refusal(where, "EVIDENCE_UNVERIFIABLE",
                    f"{pointer!r} is not a repository-relative path into this checkout; an evidence pointer "
                    "that can leave the tree points at nothing anyone else can read")
        if kind == "TEST":
            file_part, _, name = pointer.partition("::")
            if not file_part.startswith("tests/") or not name.startswith("test_"):
                refusal(where, "EVIDENCE_UNVERIFIABLE",
                        f"{pointer!r} is not a tests/<module>.py::test_<name> pointer")
            source = data_path(*PurePosixPath(file_part).parts)
            if not source.is_file():
                refusal(where, "EVIDENCE_UNVERIFIABLE", f"{file_part} is absent from this checkout")
            if not re.search(rf"(?m)^\s*def\s+{re.escape(name)}\s*\(",
                             source.read_text(encoding="utf-8")):
                refusal(where, "EVIDENCE_UNVERIFIABLE",
                        f"{pointer} names no function defined in this checkout, so the evidence this record "
                        "cites does not exist")
            continue
        if "quote" not in item:
            refusal(where, "EVIDENCE_UNVERIFIABLE",
                    f"a CLAUSE evidence row for {pointer} carries no quoted text, so nothing binds the "
                    "verdict to the words it relies on")
        target, _, digits = pointer.rpartition(":")
        if not digits.isdigit() or not target.startswith((EXTENSION_DIR + "/", "specification/",
                                                          "governance/", "conformance/", "schemas/")):
            refusal(where, "EVIDENCE_UNVERIFIABLE",
                    f"{item['pointer']!r} is not a committed <path>:<line> pointer into the tree this "
                    "checker reads")
        source = data_path(*PurePosixPath(target).parts)
        if not source.is_file():
            refusal(where, "EVIDENCE_UNVERIFIABLE", f"{target} is absent from this checkout")
        lines = source.read_text(encoding="utf-8").splitlines()
        if int(digits) > len(lines):
            refusal(where, "EVIDENCE_UNVERIFIABLE",
                    f"{item['pointer']} names line {digits} of a {len(lines)}-line file")
        if item["quote"] not in "\n".join(lines):
            refusal(where, "EVIDENCE_UNVERIFIABLE",
                    f"the text quoted from {item['pointer']} is not in that file, so the clause this record "
                    "relies on has left the specification")


CHECKS = (check_format, check_identity, check_claims, check_artifacts, check_semantics, check_rights,
          check_compatibility, check_dependencies, check_vectors, check_evidence)


def run_checks(record: Mapping[str, Any], register: Mapping[str, Any],
               records: Mapping[tuple[str, str], Mapping[str, Any]], where: str) -> None:
    """Apply the whole declared check sequence to one record, in the order the rules bind.

    Hazards, then shape, then this sequence: identity, claims, artifacts, semantics, rights, compatibility,
    dependencies, vectors, evidence. The order is not cosmetic -- a record that names a loader is refused for
    naming a loader, before any of the arithmetic that a malformed document could make a fiction of.
    """
    scan_hazards(record, where)
    schemas = framework_schemas()
    registry = schema_surface(list(schemas))
    for check in CHECKS:
        check(record, register, records, where, schemas, registry)


def decision_view(row: Mapping[str, Any], record: Mapping[str, Any]) -> dict[str, Any]:
    """What was decided, and the list of things that decision is not, emitted in the same breath."""
    return {"extension": row["id"], "version": row["version"],
            "mechanical_admission": row["state"], "scope": "SEMANTICS_ONLY",
            "basis": record["admission"]["basis"], "outstanding": record["admission"]["outstanding"],
            "human_review": "NOT_ASSESSED", "independent_review": "NOT_RECORDED",
            "independent_approval": "NOT_RECORDED", "qualification": FIXED_CLAIMS["qualification"],
            "authorization": FIXED_CLAIMS["authorization"], "implementation_status": "NOT_ASSESSED",
            "obligation_change": "NONE",
            "specification": {field: record["specification"][field] for field in PIN_FIELDS[:-1]},
            "schema": {field: record["schema"][field] for field in PIN_FIELDS[:-1]},
            "not_a_claim_about": list(record["claims_no"])}


def admit(register: Mapping[str, Any], key: str, version: str | None = None,
          records: Mapping[tuple[str, str], Mapping[str, Any]] | None = None) -> dict[str, Any]:
    """Admit one extension's semantics, or refuse with the first declared rule that fires.

    A rejected record is refused here even though the register lists it: the illustration in
    ``extensions/records/`` exists to show a refusal firing, not to be admitted. Nothing this function can
    return reads as approval, qualification, authorization or an implementation statement, and
    ``specification/extensions.md`` makes asserting one of those inside a record a refusal condition, so a
    record that claimed one would never reach this point.
    """
    row = record_row(register, key, version)
    if row is None:
        refusal(key, "UNLISTED_EXTENSION",
                "no register entry carries this extension identity, so nothing has been admitted for it and "
                "its mandatory semantics stay blocked")
    where = f"extension {row['id']}@{row['version']}"
    if row["state"] == "REJECTED":
        refusal(where, "RECORD_REFUSED",
                f"this record is refused on the grounds the register declares: {', '.join(row['refusals'])}")
    found = records if records is not None else read_records(register)
    record = record_for(found, row, where)
    run_checks(record, register, found, where)
    return {"format": DECISION_FORMAT, **decision_view(row, record)}


def diagnose(register: Mapping[str, Any], key: str, version: str | None = None,
             records: Mapping[tuple[str, str], Mapping[str, Any]] | None = None) -> tuple[str, ...]:
    """Every declared refusal that fires against one record, stopping at the first blocking one.

    The rejected illustration in ``extensions/records/`` carries its own list and ``verify_all()`` re-derives
    it through this function, so an example that stopped refusing turns the suite red instead of quietly
    becoming a document that demonstrates nothing.
    """
    row = record_row(register, key, version)
    if row is None:
        refusal(key, "UNLISTED_EXTENSION", "nothing is listed for this identity")
    where = f"extension {row['id']}@{row['version']}"
    found = records if records is not None else read_records(register)
    record = record_for(found, row, where)
    schemas = framework_schemas()
    try:
        scan_hazards(record, where)
        validate_shape(record, schemas[0], schema_surface(list(schemas)), where)
    except InvalidContract as exc:
        return (code_of(str(exc)),)
    codes: list[str] = []
    for check in CHECKS:
        try:
            check(record, register, found, where, schemas, schema_surface(list(schemas)))
        except InvalidContract as exc:
            code = code_of(str(exc))
            codes.append(code)
            if code in BLOCKING_REFUSALS:
                break
    return tuple(dict.fromkeys(codes))


def pin_for(register: Mapping[str, Any], key: str, version: str | None = None) -> dict[str, str]:
    """The ``$defs/artifactRef`` triple a contract declares for one admitted extension.

    A contract does not copy a pin out of prose; it takes it from here, and ``assess()`` compares the
    document's copy against the register's byte for byte. Emitting the triple the published schema already
    defines is deliberate: the extension surface needs no second identity shape.
    """
    row = record_row(register, key, version)
    if row is None:
        refusal(key, "UNLISTED_EXTENSION", "no register entry carries this extension identity")
    if row["state"] != "ADMITTED":
        refusal(key, "STATE_NOT_ADMITTED",
                f"{row['id']}@{row['version']} is {row['state']}, so it cannot be declared as a satisfied "
                "obligation")
    record = read_record(row)
    return {field: record["specification"][field] for field in ("uri", "version", "sha256")}


def _unmet_dependencies(record: Mapping[str, Any], register: Mapping[str, Any]) -> list[str]:
    unmet = []
    for dependency in record["dependencies"]:
        row = record_row(register, dependency["id"], dependency["version"])
        if row is None or row["state"] != "ADMITTED":
            unmet.append(f"{dependency['id']}@{dependency['version']}")
    return unmet


def assess(document: Mapping[str, Any], register: Mapping[str, Any] | None = None,
           records: Mapping[tuple[str, str], Mapping[str, Any]] | None = None) -> dict[str, Any]:
    """Decide what one interface document's extension declarations mean, and never more than that.

    Mandatory semantics are admitted or blocked; an unadmitted informational payload is preserved as data and
    changes no obligation. No value this function can emit reads as "implemented", "supported", "qualified" or
    "approved", because it reads a document and not a product: mission section 12 refuses "unknown mandatory
    semantics ... treated as successfully implemented or qualified", and mission section 14 refuses
    authorization from interface metadata. ``oaif/contract.py:validate`` stays the authority that refuses the
    document itself; this is the admission half of that same failure-closed rule.
    """
    registry = register if register is not None else load_register()
    found = records if records is not None else read_records(registry)
    required = document.get("required_extensions") or {}
    informational = document.get("extensions") or {}
    if len(required) > KEY_CENSUS or len(informational) > KEY_CENSUS:
        refusal("assessment", "RECORD_SHAPE",
                f"an interface document declares more than the {KEY_CENSUS} extension keys the published "
                "schema permits")
    outcome: dict[str, Any] = {
        "format": ASSESSMENT_FORMAT, "document": document.get("id"), "mandatory": {}, "informational": {},
        "mandatory_declaration": "NONE" if not required else "DECLARED",
        "blocked": [], "reasons": [], "admitted_semantics": [], "obligation_change": "NONE",
        "unknown_mandatory_semantics": "NONE", "approval": FIXED_CLAIMS["approval"],
        "qualification": FIXED_CLAIMS["qualification"], "authorization": FIXED_CLAIMS["authorization"],
        "implementation_status": "NOT_ASSESSED", "independent_review": "NOT_RECORDED",
    }
    for key in sorted(required):
        decl = required[key]
        rows = sorted((row for row in registry["extensions"] if row["id"] == key),
                      key=lambda row: version_parts(row["version"], "register"))
        if not rows:
            outcome["mandatory"][key] = "BLOCKED"
            outcome["blocked"].append(key)
            outcome["reasons"].append({"extension": key, "code": "UNLISTED_EXTENSION",
                                       "detail": "no register entry carries this identity, so its mandatory "
                                                 "semantics are unknown to this checker"})
            continue
        declared_pin = decl["specification"]
        pinned_bytes = str(declared_pin.get("sha256"))
        row = next((candidate for candidate in reversed(rows)
                    if (found.get((candidate["id"], candidate["version"])) or {}).get(
                        "specification", {}).get("sha256") == pinned_bytes), rows[-1])
        record = found.get((row["id"], row["version"]))
        if record is None:
            outcome["mandatory"][key] = "BLOCKED"
            outcome["blocked"].append(key)
            outcome["reasons"].append({"extension": key, "code": "ARTIFACT_ABSENT",
                                       "detail": f"{row['path']} was not supplied with this register, so the "
                                                 "admitted bytes this verdict rests on are not present"})
            continue
        outcome["mandatory"][key] = row["state"]
        reason = None
        if row["state"] == "REJECTED":
            reason = {"code": "RECORD_REFUSED",
                      "detail": "this extension's record is refused on the declared grounds: "
                                + ", ".join(row["refusals"])}
        elif row["state"] != "ADMITTED":
            reason = {"code": "STATE_NOT_ADMITTED",
                      "detail": f"{key}@{row['version']} is {row['state']} with an outstanding need "
                                f"({', '.join(record['admission']['outstanding'])}); only an ADMITTED "
                                "semantics can carry a mandatory role"}
        elif declared_pin.get("uri") != record["specification"]["uri"]:
            reason = {"code": "IDENTITY_DISAGREES",
                      "detail": f"the document declares {declared_pin.get('uri')!r} where the admitted "
                                f"record says {record['specification']['uri']!r}"}
        elif declared_pin.get("sha256") != record["specification"]["sha256"]:
            reason = {"code": "PIN_DISAGREES",
                      "detail": f"the document pins {str(declared_pin.get('sha256'))[:16]}... where the "
                                f"admitted record pins {record['specification']['sha256'][:16]}...; a "
                                "different artifact is in scope than the one that was admitted"}
        else:
            try:
                version_admissible(record["compatibility"]["rule"], record["specification"]["version"],
                                   str(declared_pin.get("version")), f"required_extensions.{key}")
            except InvalidContract as exc:
                reason = {"code": code_of(str(exc)), "detail": str(exc).partition(": ")[2]}
            if reason is None:
                unmet = _unmet_dependencies(record, registry)
                if unmet:
                    reason = {"code": "DEPENDENCY_UNMET",
                              "detail": "this extension's verifiability rests on " + ", ".join(unmet)
                                        + ", which is not admitted"}
                elif key in informational:
                    accepted, detail = validate_payload(record, informational[key])
                    if not accepted:
                        reason = {"code": "PAYLOAD_REFUSED", "detail": detail}
        if reason is not None:
            outcome["blocked"].append(key)
            outcome["reasons"].append({"extension": key, **reason})
            continue
        outcome["admitted_semantics"].append({"extension": key, "version": row["version"],
                                             "scope": "SEMANTICS_ONLY",
                                             "qualification": FIXED_CLAIMS["qualification"]})
    for key in sorted(set(informational) - set(required)):
        row = record_row(registry, key)
        state = "ADMITTED" if row and row["state"] == "ADMITTED" else "INFORMATIONAL_UNADMITTED"
        outcome["informational"][key] = state
        if state == "INFORMATIONAL_UNADMITTED":
            outcome["reasons"].append({"extension": key, "code": "INFORMATIONAL_UNADMITTED",
                                       "detail": "the payload is preserved as data, satisfies nothing and "
                                                 "changes no obligation (specification/core.md:85)"})
    outcome["unknown_mandatory_semantics"] = "BLOCKED" if outcome["blocked"] else "NONE"
    return outcome


def validate_payload(record: Mapping[str, Any], payload: Any) -> tuple[bool, str]:
    """Apply one admitted extension's pinned schema to one payload. Schema validation, nothing else."""
    if record["admission"]["state"] != "ADMITTED":
        return False, (f"STATE_NOT_ADMITTED: {record['id']}@{record['version']} is "
                       f"{record['admission']['state']}")
    schemas = framework_schemas()
    schema_document = extension_schema(record)
    registry = schema_surface(list(schemas) + [(Path(record["schema"]["path"]).name, schema_document)])
    try:
        validate_shape(payload, schema_document, registry, f"extension {record['id']} payload",
                       "PAYLOAD_REFUSED")
    except InvalidContract as exc:
        return False, str(exc)
    return True, ""


def closure(register: Mapping[str, Any], keys: Sequence[str]) -> dict[str, Any]:
    """The transitive dependency closure of the extensions a composition's members name.

    Mission section 12 asks for dependency declarations and for deterministic profile composition. The
    composition graph itself stays in ``oaif/composition.py`` and is untouched here; this is the extension
    half, and it refuses a request that reaches two versions of one extension identity instead of silently
    keeping whichever one the walk met first.
    """
    rows = {(row["id"], row["version"]): row for row in register["extensions"]}
    found = read_records(register)
    requested: list[tuple[str, str]] = []
    for key in keys:
        row = record_row(register, key)
        if row is None or row["state"] != "ADMITTED":
            refusal(key, "UNLISTED_EXTENSION", "no admitted register entry carries this extension identity")
        requested.append((row["id"], row["version"]))
    resolved: dict[tuple[str, str], list[tuple[str, str]]] = {}

    def visit(identity: tuple[str, str], trail: tuple[tuple[str, str], ...]) -> None:
        if identity in trail:
            refusal(identity[0], "DEPENDENCY_CYCLE",
                    f"extension dependencies cycle at {identity[0]}@{identity[1]}")
        if identity in resolved:
            return
        row = rows.get(identity)
        if row is None:
            refusal(identity[0], "DEPENDENCY_UNMET",
                    f"{identity[0]}@{identity[1]} is listed nowhere, so nothing pins its bytes")
        if row["state"] != "ADMITTED":
            refusal(identity[0], "DEPENDENCY_UNMET",
                    f"{identity[0]}@{identity[1]} is {row['state']}, so it cannot support a composition's "
                    "mandatory semantics")
        record = found[identity]
        for dependency in record["dependencies"]:
            visit((dependency["id"], dependency["version"]), trail + (identity,))
        resolved[identity] = [(item["id"], item["version"]) for item in record["dependencies"]]

    for identity in requested:
        visit(identity, ())
    versions: dict[str, list[str]] = {}
    for key, version in resolved:
        versions.setdefault(key, []).append(version)
    return {"format": ASSESSMENT_FORMAT, "requested": sorted(keys),
            "closure": [{"extension": key, "version": version,
                         "depends_on": [f"{dep[0]}@{dep[1]}" for dep in resolved[(key, version)]],
                         "scope": "SEMANTICS_ONLY"} for key, version in sorted(resolved)],
            "version_conflicts": [f"{key}: " + ", ".join(sorted(seen)) for key, seen in sorted(versions.items())
                                  if len(seen) > 1],
            "qualification": FIXED_CLAIMS["qualification"], "authorization": FIXED_CLAIMS["authorization"],
            "implementation_status": "NOT_ASSESSED"}


def summary(register: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """The register census: what is listed, what is declined, and what none of it can ever mean."""
    document = register if register is not None else load_register()
    states = {state: 0 for state in RECORD_STATES}
    for row in document["extensions"]:
        states[row["state"]] += 1
    return {"format": ASSESSMENT_FORMAT, "listed": len(document["extensions"]), "states": states,
            "namespaces": [entry["prefix"] for entry in document["namespaces"]],
            "declines": [row["id"] for row in document["declines"]],
            "mandatory_semantics_are_never": sorted(document["unsupported"]["never_read_as"]),
            "contract_refusal": document["unsupported"]["code"],
            "approval": FIXED_CLAIMS["approval"], "qualification": FIXED_CLAIMS["qualification"],
            "authorization": FIXED_CLAIMS["authorization"], "independent_review": "NOT_RECORDED"}


def verify_all(register: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Re-derive every verdict in the shipped register from the bytes in this tree.

    Admitted and provisional records go through the whole check sequence; a refused record goes through
    ``diagnose`` and must still refuse exactly as the register says it does. The criteria document -- this
    framework's normative text -- is re-hashed too, because a specification that moved without the register
    being re-derived would leave every verdict below resting on words that are no longer there.
    """
    document = register if register is not None else load_register()
    found = read_records(document)
    decisions: dict[str, Any] = {}
    for row in document["extensions"]:
        identity = f"{row['id']}/{row['version']}"
        where = f"extension {row['id']}@{row['version']}"
        if row["state"] == "REJECTED":
            derived = diagnose(document, row["id"], row["version"], found)
            if derived != tuple(row["refusals"]):
                refusal(where, "STATE_DISAGREES",
                        "the refusal illustration no longer refuses as the register records: declared "
                        + ", ".join(row["refusals"]) + "; derived " + ", ".join(derived))
            decisions[identity] = {"mechanical_admission": "REJECTED", "refusals": list(derived)}
            continue
        decision = admit(document, row["id"], row["version"], found)
        if decision["mechanical_admission"] != row["state"]:
            refusal(where, "STATE_DISAGREES", "the admitted state is not what the register lists")
        decisions[identity] = {field: decision[field] for field in DECISION_FIELDS}
    criteria = document["criteria"]
    criteria_identity(criteria, "extensions/register.json")
    if criteria["version"] != GRAMMAR_IDENTITY:
        refusal("extensions/register.json", "CRITERIA_DISAGREE",
                "the criteria document is pinned to a candidate version this build does not declare")
    return {"format": DECISION_FORMAT, "register": ARTIFACT_URI_PREFIX + EXTENSION_DIR + "/register.json",
            "extensions": decisions, "declines": document["declines"],
            "criteria": {field: criteria[field] for field in ("uri", "version", "sha256")},
            "namespaces": document["namespaces"], "unsupported": document["unsupported"],
            "approval": FIXED_CLAIMS["approval"], "qualification": FIXED_CLAIMS["qualification"],
            "authorization": FIXED_CLAIMS["authorization"], "independent_review": "NOT_RECORDED"}


def canonical_view(view: Mapping[str, Any]) -> bytes:
    """The canonical bytes of one emitted view, through the shared canonicaliser."""
    check_tree(dict(view))
    return canonical(dict(view))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m oaif.extensions",
        description="Re-derive the extension admission register offline, or assess one interface document's "
                    "extension declarations. A refusal is the result, not a warning.")
    parser.add_argument("--check", action="store_true",
                        help="re-derive every verdict in extensions/register.json (the default)")
    parser.add_argument("--summary", action="store_true", help="print the register census")
    parser.add_argument("--assess", metavar="INTERFACE",
                        help="assess the extension declarations of one interface document")
    parser.add_argument("--admit", metavar="EXTENSION",
                        help="admit one extension identity, as <key> or <key>/<version>")
    parser.add_argument("--json", action="store_true", help="emit canonical JSON instead of indented")
    args = parser.parse_args(list(argv) if argv is not None else sys.argv[1:])
    try:
        register = load_register()
        blocked = False
        if args.assess:
            view = assess(load(args.assess), register)
            blocked = bool(view["blocked"])
        elif args.admit:
            key, _, version = args.admit.rpartition("/")
            view = admit(register, key or args.admit, version or None)
        elif args.summary:
            view = summary(register)
        else:
            view = verify_all(register)
    except InvalidContract as exc:
        print(f"oaif.extensions: REFUSED: {exc}", file=sys.stderr)
        return 2
    print(canonical_view(view).decode("utf-8") if args.json
          else json.dumps(view, indent=2, sort_keys=True))
    if blocked:
        print("oaif.extensions: mandatory semantics are BLOCKED; a refusal is the result", file=sys.stderr)
        return 2
    print("oaif.extensions: every verdict above is a mechanical admission of extension SEMANTICS; nothing "
          "here is an approval, a qualification, an authorization or a statement about an implementation",
          file=sys.stderr)
    return 0


if __name__ == "__main__":  # pragma: no cover - the module entry point is exercised by the suite
    raise SystemExit(main())
