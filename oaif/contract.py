"""Bounded input, structural and selected semantic validation."""
from __future__ import annotations
import hashlib
import json
from fractions import Fraction
from pathlib import Path, PurePosixPath
import re
from typing import Any, NoReturn

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.exceptions import Unresolvable
from referencing.jsonschema import DRAFT202012
from yaml.events import (AliasEvent, DocumentStartEvent, MappingStartEvent,
                         MappingEndEvent, SequenceStartEvent, SequenceEndEvent)
from yaml.nodes import ScalarNode, MappingNode, SequenceNode

ROOT = Path(__file__).resolve().parents[1]
# Every top-level directory whose content a verdict reads: the schemas the documents are checked
# against, the specification the claims cite, the governance records the status copies, the
# conformance vectors the corpus counts, the binding catalog the summary walks, the research
# coverage register whose rows the completion register disposes one by one, the extension register
# and its pinned schemas and vectors that admission reads, the compatibility kit whose cases and
# fixtures the technology compatibility runner opens, and the test tree the completion register
# censuses for the evidence each row cites. Declared here because it is the resolver's own
# precondition, and tests/test_packaging.py asserts it equals the set the shipped code actually
# opens, so a new data directory cannot join one side only.
SUITE_DIR = "tests"
# Named apart from the rest of the tuple below because one of its members is not content a verdict
# reads about the candidate: it is the candidate's own test tree, and a source distribution is the
# artifact a reviewer opens to run it. The release-artifact gate in .github/workflows/verify.yml
# reads this name from here, and refuses when it is no longer one of DATA_DIRS, so the two cannot
# drift apart. The tuple stays literal on purpose: that gate reads it with ast.literal_eval, which
# resolves no names.
DATA_DIRS = ("bindings", "conformance", "examples", "extensions", "governance", "research",
             "schemas", "sdk", "specification", "tck", "tests")
MAX_BYTES = 1_048_576
MAX_DEPTH = 48
MAX_NODES = 50_000
SAFE_INT = (1 << 53) - 1
# One length bound for every exact lexical token this profile admits: a review value, a range
# endpoint, a unit code. schemas/interface.schema.json declares the same 80 through maxLength.
MAX_TOKEN = 80
INT_RX = re.compile(r"-?(?:0|[1-9][0-9]*)\Z")
DEC_RX = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?\Z")
RAT_RX = re.compile(r"(-?(?:0|[1-9][0-9]*))/([1-9][0-9]*)\Z")
# The published lexical vocabulary of an exact range endpoint, mirrored verbatim by
# schemas/interface.schema.json $defs/exactEndpoint: a canonical decimal integer (never "-0"),
# a decimal whose final fractional digit is significant (so no redundant trailing zero), or a
# rational with a non-zero numerator and a denominator greater than one. Whether such a rational
# is reduced is arithmetic, not lexical, so exact() additionally refuses an unreduced one.
RANGE_TOKEN_RX = re.compile(
    r"^(?:0|-?[1-9][0-9]*|-?(?:0|[1-9][0-9]*)\.[0-9]*[1-9]"
    r"|-?[1-9][0-9]*/(?:[2-9]|[1-9][0-9]+))(?![\s\S])")
# The published lexical vocabulary of a unit code, mirrored verbatim by
# schemas/interface.schema.json $defs/unit. core.md section 3 states the validator "checks lexical
# unit presence ... not UCUM dimensional equivalence" and leaves the UCUM "edition and code set ...
# not pinned here", so this bounds the token to the characters a unit code is written with, keeps it
# free of spaces, control and non-ASCII text, starts it on a term rather than an operator and ends it
# on a term, an annotation or a closing group rather than on a dangling operator. An underscore is
# admitted only inside a term, which is where a code set writes it (an annotation, a variant suffix);
# no admitted code set makes it a leading or trailing character. The hyphen is last in the interior
# class on purpose: written as `+-_` it reads as the ASCII span U+002B..U+005F, which silently
# admits ',', ':', ';', '<', '=', '>', '?', '@' and the backslash between two terms. Parenthesis and
# brace balance is context-free, not lexical, and is deliberately not claimed here.
UNIT_RX = re.compile(
    r"^[A-Za-z0-9%{(\[](?:[A-Za-z0-9%{}()\[\]/.^*_+-]*[A-Za-z0-9%}\])])?(?![\s\S])")
NUM_LIKE = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")
PRIMITIVES = {"bool", "unit", "decimal", "rational", "float16", "float32",
              "float64", "bfloat16", *[f"{p}{n}" for p in ("int", "uint") for n in (8,16,32,64)]}
NUMERIC = PRIMITIVES - {"bool", "unit"}
# Words that read like a declaration and bind nothing. A facet field that carries one of
# these is a placeholder, not a specification, so the checks that depend on it cannot be
# satisfied by it. Comparison is whitespace-normalised and case-insensitive.
SOFT_PINS = frozenset({"", "-", "--", "any", "automatic", "na", "n/a", "none", "not applicable",
                       "not applicable yet", "not determined", "not specified", "placeholder",
                       "planned", "pending", "proposed", "t.b.d.", "tbd", "to be decided",
                       "to be determined", "to do", "todo", "unknown", "unspecified"})
SPDX_TOKEN_RX = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+-]*\Z")
RELEASE_SHAPE_RX = re.compile(r"\d")
ADAPTATION_OBLIGATIONS = ("state_transfer", "interruption", "isolation", "revalidation")

class InvalidContract(ValueError):
    """Expected invalid source, structure or proposed semantics."""

def fail(where: str, message: str) -> NoReturn:
    """Refuse, always. Returning ``NoReturn`` rather than ``None`` is what lets a call site narrow:
    ``if bad(x): fail(...)`` leaves ``x`` out of the type afterwards, so the caller needs no
    suppression to read the value it has already proved present."""
    raise InvalidContract(f"{where}: {message}")

# What ``repo_root`` checks is a property of the tree, not of the call: the same root answers with
# the same directories every time it is asked. Measured at this tip, one ``register.build()`` routes
# 2,850 resolver calls through the function below and each one re-stats all 11 ``DATA_DIRS``, which
# is 31,350 ``is_dir`` probes and 47% of that command's wall time; ``baseline.verify`` takes 1,664 of
# them for the same reason. So the verdict is remembered, per root.
#
# Three rules hold that memory honest, and they are the three the schema registry below is held to.
# It is keyed on ``ROOT`` rather than kept in one slot, because a caller may point the checker at
# another tree: ``tests/test_packaging.py`` patches ``ROOT`` to a fixture root and expects the
# refusal to move with it, and ``tests/test_schema_resolution.py`` resolves two rewritten checkouts
# inside one process. It is droppable through ``invalidate_schema_registry``, the one stated end of
# every reading this module caches. And a refusal is never remembered, because absent data
# directories are a condition of the disk a later step can repair -- the test that patches ``ROOT``
# to a bare directory calls the resolver twice on that same bare directory and must be refused twice
# -- so only a root found complete is recorded. Bounded like the registry, so a process that walks
# candidate trees cannot grow the map without bound.
_RESOLVED_ROOTS: dict[str, Path] = {}
# The same ceiling as ``MAX_REGISTRY_ROOTS``, named apart because it bounds a different map: one
# entry per tree this process has resolved, and the live tree survives it by construction because it
# is the entry being touched.
MAX_RESOLVED_ROOTS = 8


def _forget_root(key: str) -> Path | None:
    """Release every remembered reading one root was cached under, and say whether a root was held."""
    _SCHEMA_BODIES.pop(key, None)
    _SCHEMA_VALIDATORS.pop(key, None)
    return _RESOLVED_ROOTS.pop(key, None)


def _remember_root(key: str, root: Path) -> Path:
    """Record that this root was found complete, keeping the roots resolved most recently."""
    for stale in list(_RESOLVED_ROOTS)[: max(0, len(_RESOLVED_ROOTS) - MAX_RESOLVED_ROOTS + 1)]:
        _forget_root(stale)
    _RESOLVED_ROOTS[key] = root
    return root


def repo_root() -> Path:
    """The one tree whose data this checker reads, or a refusal that names what is missing.

    ``ROOT`` is the directory that holds the ``oaif`` package, which is where every reader has
    always looked; routing a read through here returns the same path it returned before, so no
    digest, no published byte and no CLI message moves in a repository tree. What the resolver
    adds is the precondition stated once instead of inferred by whichever reader noticed first.
    A directory that holds the package but not the data is not a partial read waiting to happen:
    it is the repository absent, and this reference implementation is a checker over repository
    content, so it says which content and stops. There is no search for an alternate root and no
    fallback copy, so a resolved path cannot silently name the wrong tree.

    The precondition is checked on first sight of a root and then answered from ``_RESOLVED_ROOTS``,
    which is a reading of the directory listing rather than a watcher of it: a tree that gained or
    lost a data directory beneath a root this process already resolved stays invisible until that
    reading is released, exactly as a revised schema stays invisible until the same call releases
    its registry. ``invalidate_schema_registry`` is that call.
    """
    key = str(ROOT)
    remembered = _RESOLVED_ROOTS.get(key)
    if remembered is not None:
        return remembered
    absent = tuple(name for name in DATA_DIRS if not (ROOT / name).is_dir())
    if absent:
        fail("source", "the OAIF data directories are absent beside this package: "
                       + ", ".join(absent)
                       + " missing. The checker validates against the repository's own schemas, "
                       "specification, governance records, conformance vectors, binding catalog, "
                       "research coverage register and committed test tree, so run it from a full "
                       "repository tree")
    return _remember_root(key, ROOT)


def data_path(*parts: str) -> Path:
    """One repository-relative data location resolved under ``repo_root``.

    Each part must be a plain relative POSIX segment: an absolute part, a Windows separator or a
    ``..`` escapes the root this tool attests, so it is refused rather than joined and read.
    """
    for part in parts:
        probe = PurePosixPath(part) if isinstance(part, str) else None
        if (probe is None or not part or probe.is_absolute() or "\\" in part
                or any(seg == ".." for seg in probe.parts)):
            fail("source", f"{part!r} is not a repository-relative data path")
    return repo_root().joinpath(*parts)


def strict_int(token: str) -> int:
    if token == "-0" or len(token) > 17 or not INT_RX.fullmatch(token):
        fail("source", "noncanonical or oversized integer token")
    value = int(token)
    if abs(value) > SAFE_INT:
        fail("source", "integer token exceeds interoperable range; use a string for exact quantities")
    return value

def no_number(token: str) -> None:
    fail("source", f"non-integer or non-finite numeric token {token[:40]!r}; use a quoted exact value")

def unique_dict(pairs: list[tuple[str, Any]], where: str = "source") -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            fail(where, f"duplicate key {key!r}")
        result[key] = value
    return result

def scan_json_depth(text: str) -> None:
    level = 0
    quote = escape = False
    for ch in text:
        if quote:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                quote = False
        elif ch == '"':
            quote = True
        elif ch in "{[":
            level += 1
            if level > MAX_DEPTH:
                fail("source", "document nesting limit exceeded")
        elif ch in "}]":
            level -= 1

def parse_yaml(text: str) -> Any:
    level = docs = events = 0
    for event in yaml.parse(text, Loader=yaml.BaseLoader):
        events += 1
        if events > MAX_NODES * 2 + 10:
            fail("source", "document event limit exceeded")
        if isinstance(event, DocumentStartEvent):
            docs += 1
            if docs > 1 or event.version or event.tags:
                fail("source", "multiple documents and YAML directives are not supported")
        if isinstance(event, AliasEvent) or getattr(event, "anchor", None) is not None or getattr(event, "tag", None) is not None:
            fail("source", "anchors, aliases and explicit YAML tags are not supported")
        if isinstance(event, (MappingStartEvent, SequenceStartEvent)):
            level += 1
            if level > MAX_DEPTH:
                fail("source", "document nesting limit exceeded")
        elif isinstance(event, (MappingEndEvent, SequenceEndEvent)):
            level -= 1
    root = yaml.compose(text, Loader=yaml.BaseLoader)
    def convert(node: Any) -> Any:
        if isinstance(node, ScalarNode):
            value = node.value
            if node.style is not None:
                return value
            if value in ("true", "false", "null"):
                return {"true": True, "false": False, "null": None}[value]
            if not value:
                fail("source", "empty plain scalar; use null or quoted empty string")
            if INT_RX.fullmatch(value):
                return strict_int(value)
            if NUM_LIKE.fullmatch(value) or value.lower() in (".nan", ".inf", "+.inf", "-.inf"):
                no_number(value)
            return value
        if isinstance(node, SequenceNode):
            return [convert(x) for x in node.value]
        if isinstance(node, MappingNode):
            pairs = []
            for key, value in node.value:
                k = convert(key)
                if not isinstance(k, str):
                    fail("source", "mapping keys must be strings")
                pairs.append((k, convert(value)))
            return unique_dict(pairs)
        fail("source", "empty or unsupported document")
    return convert(root)

def check_tree(value: Any) -> None:
    pending = [(value, 1)]
    count = 0
    while pending:
        node, depth = pending.pop()
        count += 1
        # The parsers count a container's level from 0 and this walk counts the root node as
        # depth 1, so the tree ceiling sits one above MAX_DEPTH to refuse the same documents.
        if count > MAX_NODES or depth > MAX_DEPTH + 1:
            fail("source", "parsed node or depth limit exceeded")
        if isinstance(node, dict):
            for k, v in node.items():
                if not isinstance(k, str):
                    fail("source", "mapping keys must be strings")
                pending.append((k, depth+1))
                pending.append((v, depth+1))
        elif isinstance(node, list):
            pending.extend((v, depth+1) for v in node)
        elif isinstance(node, str):
            try:
                node.encode("utf-8", errors="strict")
            except UnicodeEncodeError:
                fail("source", "invalid Unicode surrogate")
        elif node is None or isinstance(node, bool):
            pass
        elif isinstance(node, int):
            if abs(node) > SAFE_INT:
                fail("source", "integer exceeds interoperable range")
        else:
            fail("source", "unsupported structural value")

def load(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    try:
        with p.open("rb") as f:
            data = f.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            fail("source", "file exceeds 1 MiB")
        text = data.decode("utf-8", errors="strict")
        if p.suffix.lower() == ".json":
            scan_json_depth(text)
            value = json.loads(text, object_pairs_hook=unique_dict,
                               parse_int=strict_int, parse_float=no_number,
                               parse_constant=no_number)
        elif p.suffix.lower() in (".yaml", ".yml"):
            value = parse_yaml(text)
        else:
            fail("source", "expected .json, .yaml or .yml")
    except (OSError, UnicodeError, yaml.YAMLError, json.JSONDecodeError, RecursionError) as exc:
        raise InvalidContract(f"source: {str(exc)[:500]}") from exc
    check_tree(value)
    if not isinstance(value, dict):
        fail("source", "top-level document must be an object")
    return value

def _schema_stamp(path: Path):
    """What the bytes under a schema name measure right now, or ``None`` when nothing is there.

    This is the freshness test for a remembered body, and it is deliberately a measurement rather
    than a watcher: a declared byte count and a modification time answer "is this still the reading
    I hold" for the cost of one ``stat``, where re-reading and re-parsing a 45 KB schema answers the
    same question for the cost of the read it was meant to avoid. ``None`` on an ``OSError`` leaves
    the answer to the read below, which produces the resolver's own absent-checkout refusal with its
    existing wording rather than a second refusal invented here.
    """
    try:
        info = path.stat()
    except OSError:
        return None
    return (info.st_size, info.st_mtime_ns)


# Parsed schema bodies, keyed on the root they were read from and then on the name, each paired with
# the measurement of the bytes it came from. ``structural`` builds a validator per document and the
# facet/kind/bound helpers in ``composition.py``, ``wire.py`` and ``outcome.py`` read the same
# committed schemas once per call, so one 45,543-byte schema was re-read and re-parsed on every
# validation of a build (measured 1,293 us per ``read_local_schema`` call at this tip).
#
# Two things make this a cache rather than a stale copy. The stamp is checked on every hit, so a
# revision written under a root this process already read is seen by the very next call with no
# invalidation -- which is what ``tests/test_schema_resolution.py`` requires of a bare read, while it
# requires the opposite of the registry. And the whole map for a root is released by
# ``invalidate_schema_registry``, so it can never outlive the reading it belongs to.
#
# What is cached is a shared object: ``schema_registry`` already hands the same ``Resource`` contents
# to every validation it serves, so a caller of this reader was never handed a private copy in any
# case where a registry was built. A caller that needs to rewrite a body takes a ``copy.deepcopy``
# of it, which is what every rewriting call site in this repository already does.
_SCHEMA_BODIES: dict[str, dict[str, tuple[tuple[int, int], dict]]] = {}
# The validators ``structural`` builds, keyed the same way as the registries they resolve against.
_SCHEMA_VALIDATORS: dict[str, dict[str, "Draft202012Validator"]] = {}


def _remember(root: str, table: dict, name: str, value) -> None:
    """Insert one derived reading under one root, keeping the roots touched most recently."""
    bucket = table.setdefault(root, {})
    bucket[name] = value
    for stale in list(table)[: max(0, len(table) - MAX_REGISTRY_ROOTS + 1)]:
        table.pop(stale, None)


def read_local_schema(name: str) -> dict:
    # Through the resolver, not a joined literal: this is the one reader every schema consumer
    # goes through, so it is where a name that escapes the tree has to be refused.
    root = str(repo_root())
    path = data_path("schemas", name)
    remembered = _SCHEMA_BODIES.get(root, {}).get(name)
    try:
        stamp = _schema_stamp(path)
        if remembered is not None and remembered[0] == stamp:
            return remembered[1]
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        # A missing schema means the checkout is partial, which is not the same finding as an
        # invalid document; say what is absent and why the checker cannot proceed without it.
        fail("source", f"{name} is absent from schemas/ ({exc.strerror}); the checker validates "
                       "against the repository's own schemas, so run it from a full checkout")
    document = json.loads(text)
    if stamp is not None:
        _remember(root, _SCHEMA_BODIES, name, (stamp, document))
    return document

# The committed schema set is one body of documents. Every file in schemas/ declares its published
# ``$id`` under a single identity base, so a schema may name a sibling by its bare file name and
# that reference addresses another member of the same set. Such a reference is resolved by the
# resolver the validator is built on ("referencing", pinned in requirements.txt beside jsonschema
# itself) over a registry holding the files of this checkout. Nothing is retrieved: no path here
# opens a connection for a schema, which is what keeps the offline foundation of
# specification/architecture.md true for a consumer that validates against this tree, and a sibling
# the checkout lacks is refused as the incomplete read it is, naming the file, instead of a document
# being silently validated against nothing. The registry is built once per tree because one
# authoring run validates many documents.
#
# That "once per tree" is a lifecycle, and a lifecycle needs a stated end. Three properties hold it:
# a registry is keyed on the root it was read from, so a second tree is never answered with the first
# tree's documents; an unchanged root read twice answers with the identical object, which is what makes
# a validation run deterministic rather than merely repeatable; and an entry can be dropped, because a
# registry is a reading of files, so a revision of those files beneath a root this process has already
# read stays invisible until that reading is discarded. The cache holds the roots touched most recently
# rather than every root a long-lived process ever names, so a tool that walks candidate trees cannot
# grow the map without bound. Eviction is least-recently-touched: the tree a caller is validating
# against now is the last one dropped, never the first one read.
SCHEMA_SUFFIX = ".schema.json"
_REGISTRIES: dict[str, Registry] = {}
# A module constant, not a literal, so the bound a test measures is the bound the code enforces. It is
# a ceiling on memory, not a correctness parameter: the live root survives it by construction, and every
# root it displaces is rebuilt from its own files on the next read.
MAX_REGISTRY_ROOTS = 8


def _registry_key(root: Path | str) -> str:
    """The cache key for a root, normalised to the form ``repo_root`` itself produces.

    A caller names a root as a ``Path`` or as a string, and both spellings have to select the entry
    ``schema_registry`` stored. Nothing is resolved against the working directory: an empty name has no
    entry of its own, and quietly reading it as the current directory would let a caller drop a registry
    it never named.
    """
    if isinstance(root, str) and not root:
        fail("source", "registry invalidation needs a root to name, or none for every root")
    return str(Path(root))


def invalidate_schema_registry(root: Path | str | None = None) -> int:
    """Drop cached schema registries -- one root's, or every root's -- and report how many went.

    This is the explicit end of the cache's lifecycle. A resource revision written under a root this
    process has already read is not visible to a cached registry: the registry is a reading of files,
    not a watcher of them, and the alternative is re-reading the schema set for every document a run
    validates. So the tool that changes reviewed resources says so here instead of leaving the caller
    to guess whether a stale reading is in play -- ``oaif/vocabulary.py --write`` is that tool, it
    rewrites derived blocks in place inside the root being checked. Idempotent by construction: a second
    call for a root nothing cached answers zero rather than a refusal. ``root=None`` releases every
    entry, which is how a long-lived process gives back trees it stopped reading.

    The count returned is the count of *registries* released, and nothing else. Three other readings
    of the same root go with it -- the resolved-precondition memo, the parsed bodies and the built
    validators -- because all of them are derived from the same files under the same root, and a
    primitive that released one while leaving the others would rebuild a registry that the next
    ``structural`` call overrode with a stale validator. They are dropped, not counted, because the
    number a caller reads is the number the documented lifecycle speaks about.
    """
    if root is None:
        dropped = len(_REGISTRIES)
        _REGISTRIES.clear()
        _SCHEMA_BODIES.clear()
        _SCHEMA_VALIDATORS.clear()
        _RESOLVED_ROOTS.clear()
        return dropped
    key = _registry_key(root)
    released = 1 if _REGISTRIES.pop(key, None) is not None else 0
    _forget_root(key)
    return released


def _retriever_for(base: str):
    """A retriever that answers a sibling of the set it was built for, and only from this tree.

    The identity base is read off the committed files rather than restated here, so a reference that
    merely shares a file name with one of them cannot be answered by a local document under a
    foreign identity. Nothing is fetched either way: an out-of-set identity and an absent sibling
    are both refusals naming the target, and an absent sibling keeps the incomplete-checkout wording
    of the one reader every schema read goes through.
    """
    def retrieve(uri: str):
        head, _, name = uri.rpartition("/")
        if head != base or not name.endswith(SCHEMA_SUFFIX):
            fail("schema", f"$ref {uri} is outside the schema set published at {base}; the checker "
                           "resolves that set from this checkout and retrieves nothing")
        return Resource.from_contents(read_local_schema(name), default_specification=DRAFT202012)
    return retrieve


def schema_registry() -> Registry:
    """Every committed schema, registered under the identity the file itself declares.

    A file's own ``$id`` is the key rather than a base restated here, so the identity scheme of the
    set stays declared in the one place it is published, and a schema that forgot it is refused
    instead of becoming addressable by a name nobody published. Two files claiming one identity, or
    a set split across bases, would make a sibling reference mean more than one thing, so both are
    refused here rather than resolved by whichever read won. The cache is keyed on the resolved root,
    so a caller that points the checker at a second tree resolves that tree's schemas; the roots it
    keeps are the ones touched most recently, and ``invalidate_schema_registry`` ends the lifecycle
    explicitly for a caller that revised a resource under a root it is still reading.
    """
    root = str(repo_root())
    cached = _REGISTRIES.get(root)
    if cached is not None:
        # Re-insert to move this root to the recently-touched end. Skipping it would evict whichever
        # root happens to sit first in insertion order, which is the tree an authoring run started on
        # rather than the one it stopped reading.
        del _REGISTRIES[root]
        _REGISTRIES[root] = cached
        return cached
    resources = {}
    for path in sorted(data_path("schemas").glob("*" + SCHEMA_SUFFIX)):
        resource = Resource.from_contents(read_local_schema(path.name),
                                          default_specification=DRAFT202012)
        identity = resource.id()
        if not isinstance(identity, str) or not identity:
            # An unaddressable file is not a member of the published set: a sibling reference could
            # never name it, so it would sit in the registry as a silent dead end.
            fail("schema", f"{path.name} declares no $id, so no sibling reference can address it")
        if identity in resources:
            fail("schema", f"{identity} is declared by more than one committed schema file")
        resources[identity] = resource
    bases = sorted({identity.rpartition("/")[0] for identity in resources})
    if len(bases) != 1:
        fail("schema", "the committed schemas are published under more than one identity base: "
                       + ", ".join(bases))
    registry = Registry(retrieve=_retriever_for(bases[0]))
    for identity, resource in resources.items():
        registry = registry.with_resource(identity, resource)
    # One removal path for the cache: the bound is enforced through the same primitive a caller uses
    # explicitly, so an entry can only ever leave the map the way it is documented to. How many to drop
    # is computed rather than spun for, so a broken invalidation fails a test instead of hanging a
    # validation run, and the insert below is what brings the map back to the bound.
    for stale in list(_REGISTRIES)[: max(0, len(_REGISTRIES) - MAX_REGISTRY_ROOTS + 1)]:
        invalidate_schema_registry(stale)
    _REGISTRIES[root] = registry
    return registry


def _refusal_for(exc: BaseException, schema: str) -> None:
    """Report a reference the set could not satisfy, keeping the reader's own refusal when there is one."""
    cause, depth = exc.__cause__, 0
    while cause is not None and depth < 8:
        if isinstance(cause, InvalidContract):
            raise cause from None
        cause, depth = cause.__cause__, depth + 1
    fail("schema", f"{schema} carries a schema reference this checkout cannot resolve ({exc}); the "
                   "schema set must be complete beside this package")


def _structural_validator(schema: str):
    """The validator for one committed schema under one root, built once per reading of that root.

    ``structural`` runs once per document and one authoring pass validates hundreds of them, so
    building the validator inline re-reads the schema, re-parses it and re-walks it for every
    document. Measured at this tip, one ``tck.run`` calls ``structural`` 64 times for 236 ms, and
    1,293 us of each call was the schema read alone.

    The validator is derived from two cached things -- the schema body and the registry this tree's
    sibling references resolve through -- so it is keyed on the same root and released by the same
    call as the registry. That pairing is the whole point: a validator rebuilt from fresh bytes but
    handed a registry holding old ones would validate one half of a schema set against a revision
    the other half has never seen, which is precisely the drift ``schema_registry`` exists to avoid.
    """
    root = str(repo_root())
    cached = _SCHEMA_VALIDATORS.get(root, {}).get(schema)
    if cached is not None:
        return cached
    validator = Draft202012Validator(read_local_schema(schema), registry=schema_registry())
    _remember(root, _SCHEMA_VALIDATORS, schema, validator)
    return validator


def structural(doc: dict, schema: str) -> None:
    validator = _structural_validator(schema)
    try:
        errors = sorted(validator.iter_errors(doc),
                        key=lambda e: (tuple(str(p) for p in e.absolute_path), e.message))
    except Unresolvable as exc:
        _refusal_for(exc, schema)
    if errors:
        err = errors[0]
        if err.context:
            # Prefer the deepest useful child diagnostic for a variant; the top-level
            # oneOf error can contain the entire object.
            candidates = list(err.context)
            err = max(candidates, key=lambda e: len(e.absolute_path))
        loc = ".".join(str(p) for p in err.absolute_path) or "$"
        fail(loc, err.message[:400])

# The contract-profile vocabulary has exactly one declaration: schemas/profiles.json. The
# interface schema repeats those names as an enum and oaif/vocabulary.py regenerates that
# repetition (with its matching maxItems bound) from this registry, so adding a profile is one
# registry edit plus a regeneration rather than a lockstep change in five places. The closed-world
# meaning is unchanged: specification/profiles.md declares a fixed candidate list, a contract
# naming a profile this registry does not carry is still refused, and nothing here opens the
# vocabulary to a name no release declares. The document is read and validated once, at import,
# which is the idiom oaif/wire.py already uses for the bounds its own schema declares.
PROFILE_REGISTRY_FILE = "profiles.json"

def load_profile_registry() -> dict:
    """Read the profile registry and refuse a document its schema or these rules reject.

    The shape half of the gate lives in schemas/profiles.schema.json. The cross-entry half cannot
    live there: JSON Schema has no way to compare one property name with the value of a property
    in another entry, so a conflict that names no profile, a conflict stated in one direction
    only, a state mode that mislabels its own profile and a required facet or member kind the
    interface schema no longer declares are all refused here.
    """
    document = read_local_schema(PROFILE_REGISTRY_FILE)
    check_tree(document)
    # A string literal on purpose: tests/test_artifact_classes.py discovers the applied schemas
    # from the literal at each structural() call site and cannot follow a module constant.
    structural(document, "profiles.schema.json")
    profiles = document["profiles"]
    facets = read_local_schema("interface.schema.json")["$defs"]["facets"]["properties"]
    kinds = {branch["properties"]["kind"]["const"]
             for branch in read_local_schema("interface.schema.json")["$defs"]["member"]["oneOf"]}
    for name, entry in profiles.items():
        outside = sorted(set(entry["required_facets"]) - set(facets))
        if outside:
            fail(PROFILE_REGISTRY_FILE, f"profile {name!r} requires facet(s) the interface schema "
                                        "does not declare: " + ", ".join(outside))
        required_kind = entry.get("requires_member_kind")
        if required_kind is not None and required_kind not in kinds:
            fail(PROFILE_REGISTRY_FILE, f"profile {name!r} requires a member kind the interface "
                                        f"schema does not declare: {required_kind!r}")
        state_mode = entry.get("state_mode")
        if state_mode is not None and state_mode != name:
            fail(PROFILE_REGISTRY_FILE, f"profile {name!r} declares state_mode {state_mode!r}; a "
                                        "state-mode profile names the mode it pins")
        for other in entry.get("conflicts_with", ()):
            if other not in profiles:
                fail(PROFILE_REGISTRY_FILE, f"profile {name!r} conflicts with {other!r}, which this "
                                            "registry does not declare")
            if name not in profiles[other].get("conflicts_with", ()):
                fail(PROFILE_REGISTRY_FILE, f"profile {name!r} conflicts with {other!r}, which does "
                                            "not declare the conflict back")
            if (state_mode is None) != (profiles[other].get("state_mode") is None):
                fail(PROFILE_REGISTRY_FILE, f"profiles {name!r} and {other!r} conflict but only one "
                                            "of them pins a state mode")
    return document

PROFILE_DOCUMENT = load_profile_registry()
# The registry rows, and the four obligation sets the validator derives from them. Each set is a
# reading of a declared column, never a second list of names: schemas/profiles.json states which
# profile requires which facets, pins a state mode, conflicts with a peer, requires a member kind
# and sits on a critical path, and every consumer below reads that statement out of the rows.
PROFILE_REGISTRY = PROFILE_DOCUMENT["profiles"]
PROFILE_DIALECT = PROFILE_DOCUMENT["format"]
CONTRACT_PROFILES = tuple(PROFILE_REGISTRY)
CRITICAL_PATH_PROFILES = frozenset(name for name, entry in PROFILE_REGISTRY.items()
                                   if entry["critical_path"])
STATE_PINNING_PROFILES = frozenset(name for name, entry in PROFILE_REGISTRY.items()
                                   if "state_mode" in entry)
PROFILE_STATE_MODES = {name: entry["state_mode"] for name, entry in PROFILE_REGISTRY.items()
                       if "state_mode" in entry}
PROFILE_CONFLICTS = {name: tuple(entry["conflicts_with"]) for name, entry in PROFILE_REGISTRY.items()
                     if "conflicts_with" in entry}
PROFILE_MEMBER_KINDS = {name: entry["requires_member_kind"] for name, entry in PROFILE_REGISTRY.items()
                        if "requires_member_kind" in entry}

def canonical(doc: dict) -> bytes:
    check_tree(doc)
    return json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")

def digest(doc: dict) -> str:
    return hashlib.sha256(canonical(doc)).hexdigest()

def exact(value: str, where: str) -> Fraction:
    # The bound belongs here, not in each caller: two call sites reach this function without
    # passing through a length guard of their own, and the published `$defs/exact` maxLength is
    # the same 80. Both regexes and the Fraction parse below are near-linear, so this is a
    # ceiling on the work an unvalidated record can request, not a fix for a blowup.
    if not isinstance(value, str):
        fail(where, "exact endpoint must be a quoted string")
    if len(value) > MAX_TOKEN:
        fail(where, f"exact endpoint exceeds {MAX_TOKEN} characters")
    if not RANGE_TOKEN_RX.fullmatch(value):
        fail(where, "expected canonical exact decimal or reduced rational string")
    m = RAT_RX.fullmatch(value)
    if m:
        f = Fraction(int(m[1]), int(m[2]))
        if f.denominator <= 1 or str(f) != value:
            fail(where, "rational must be reduced, with denominator greater than one")
        return f
    return Fraction(value)

def check_unit(value: str, where: str) -> str:
    """core.md section 3: a declared unit is a lexical code, not a description. Presence, the
    character vocabulary and the length bound are checked here; dimensional equivalence and any
    conversion remain outside this checker and need a mapping with a rounding proof."""
    if not isinstance(value, str):
        fail(where, "unit must be a lexical code string")
    if len(value) > MAX_TOKEN:
        fail(where, f"unit code exceeds {MAX_TOKEN} characters")
    if not UNIT_RX.fullmatch(value):
        fail(where, "unit code is not a lexical UCUM-shaped token: no spaces, no non-ASCII text"
                    " and no leading or trailing operator")
    return value

def check_range(rng: list[str], base: str, where: str) -> tuple[Fraction,Fraction]:
    if base not in NUMERIC:
        fail(where, "range requires numeric scalar")
    for v in rng:
        if not isinstance(v, str):
            fail(where, "range endpoints must be quoted exact strings")
        if len(v) > MAX_TOKEN:
            fail(where, f"range endpoint exceeds {MAX_TOKEN} characters")
    lo, hi = [exact(v, where) for v in rng]
    if lo > hi:
        fail(where, "range endpoints reversed")
    m = re.fullmatch(r"(u?)int(8|16|32|64)", base)
    if m:
        bits = int(m[2])
        lower, upper = (0, (1<<bits)-1) if m[1] else (-(1<<(bits-1)), (1<<(bits-1))-1)
        if any(v.denominator != 1 or v < lower or v > upper for v in (lo, hi)):
            fail(where, f"range not representable by {base}")
    return lo, hi

def references(t: dict) -> list[str]:
    k = t["kind"]
    if k == "scalar": return [t["base"]]
    if k == "record": return [x["type"] for x in t["fields"].values()]
    if k == "union": return list(t["variants"].values())
    if k in ("array", "sequence"): return [t["items"]]
    if k == "map": return [t["values"]]
    if k == "nullable": return [t["value"]]
    if k == "tensor": return [t["element"]]
    return []

def pinned(value: str, where: str, what: str) -> str:
    """Require a concrete declaration rather than a word that stands in for one."""
    text = " ".join(str(value).split())
    if text.lower() in SOFT_PINS:
        fail(where, f"{what} must name a concrete declaration; {text!r} pins nothing")
    return text

def licence_expression(value: str, where: str) -> str:
    """Mechanical SPDX-shaped licence expression validation only.

    This checks the shape of a pinned expression (identifiers, AND/OR, one WITH
    exception per term, balanced parentheses, length). It is not a legal determination,
    it does not test the identifier against any licence list and it records no clearance.
    """
    text = pinned(value, where, "licence expression")
    if text.upper() in {"NOASSERTION", "NONE"}:
        fail(where, "licence expression must name a licence; NOASSERTION and NONE pin no grant")
    tokens = text.replace("(", " ( ").replace(")", " ) ").split()
    if len(tokens) > 64:
        fail(where, "licence expression exceeds 64 tokens")
    pos = 0
    def term(depth: int) -> None:
        nonlocal pos
        if pos >= len(tokens):
            fail(where, "licence expression ends with a dangling operator")
        if tokens[pos] == "(":
            pos += 1
            expression(depth + 1)
            if pos >= len(tokens) or tokens[pos] != ")":
                fail(where, "licence expression parentheses are unbalanced")
            pos += 1
        else:
            head = tokens[pos]
            if head in ("AND", "OR", "WITH"):
                fail(where, f"licence operator {head} appears where an identifier is required")
            if not SPDX_TOKEN_RX.fullmatch(head):
                fail(where, f"licence token {head[:60]!r} is not a plain SPDX-style identifier")
            pos += 1
        if pos < len(tokens) and tokens[pos] == "WITH":
            pos += 1
            if pos >= len(tokens) or not SPDX_TOKEN_RX.fullmatch(tokens[pos]):
                fail(where, "licence exception after WITH must be a plain identifier")
            pos += 1
    def expression(depth: int) -> None:
        nonlocal pos
        if depth > 8:
            fail(where, "licence expression nesting exceeds 8 levels")
        term(depth)
        while pos < len(tokens) and tokens[pos] in ("AND", "OR"):
            pos += 1
            term(depth)
    expression(0)
    if pos != len(tokens):
        fail(where, "licence expression has unparsed trailing tokens")
    return text

def _declared_effect(member: dict) -> str:
    """The side effect a member declares. A read-only declaration leaves the field out, so
    the default is the declaration's meaning rather than a missing value."""
    return member.get("effect", "read_only")

def _check_required_facets(profiles: set, facets: dict) -> None:
    """A contract that selects a profile must declare the facets that profile reads. The
    required-facet columns are read from the registry row, never restated here, so a profile
    that gains a facet obligation moves this policy without moving a name."""
    registry = PROFILE_REGISTRY
    for p in sorted(profiles):
        missing = set(registry[p]["required_facets"]) - facets.keys()
        if missing:
            fail(f"profiles.{p}", "missing facet(s): "+", ".join(sorted(missing)))

def _check_profile_conflicts(profiles: set) -> None:
    """Two selected profiles that the registry declares incompatible cannot both hold. The pairs
    come from the registry row, so no profile name is written in this policy."""
    for p in sorted(profiles):
        for other in PROFILE_CONFLICTS.get(p, ()):
            if other in profiles:
                fail("profiles", f"{p} and {other} conflict")

def _check_profile_member_kinds(profiles: set, members: dict) -> None:
    """A profile that requires a member kind refuses a contract declaring none; the kind is the
    registry row's `requires_member_kind` column."""
    for p, expected in sorted(PROFILE_MEMBER_KINDS.items()):
        if p in profiles and not any(m["kind"] == expected for m in members.values()):
            fail("profiles."+p, f"requires a {expected} member")

def _check_embedded_allocation(profiles: set, facets: dict) -> None:
    """An embedded contract may not allocate dynamically: the resource facet has to bound what
    the runtime may take."""
    if "embedded" in profiles and facets["resource"]["allocation"] == "dynamic":
        fail("facets.resource.allocation", "embedded requires static or bounded allocation")

def _check_timing_and_distribution(t: dict | None, dist: dict | None, critical: bool, facets: dict) -> None:
    """architecture.md:44 - the deadline and discovery declarations have to agree with each other
    and with how critical the contract is. Dynamic discovery is refused on a hard or firm
    deadline and on a critical path, an intermittent or offline partition must fall back
    rather than reject, and store-and-forward needs the delivery facet it leans on."""
    if t:
        if "period_ns" in t and int(t["jitter_ns"]) > int(t["period_ns"]):
            fail("facets.timing.jitter_ns", "cannot exceed period")
        if critical and t["class"] == "best_effort":
            fail("facets.timing.class", "cannot be best effort for required realtime or physical/safety effect")
        if t["class"] in ("hard", "firm") and dist:
            if dist["discovery"] == "dynamic":
                fail("facets.distribution.discovery", "dynamic discovery forbidden on a hard or firm real-time contract")
            if dist["connectivity"] in ("intermittent","offline") and dist["partition"] != "local_fallback":
                fail("facets.distribution.partition", "hard real-time intermittent/offline connectivity requires local fallback")
    if dist:
        # architecture.md:44 - controlled dynamic discovery is the last of the three modes and
        # "discovery alone grants no permission", so a contract on a safety, real-time or
        # physically effectful critical path cannot rely on it for reaching a peer at all.
        if dist["discovery"] == "dynamic" and critical:
            fail("facets.distribution.discovery", "dynamic discovery is not permitted on a safety, real-time or physically effectful contract")
        if dist["discovery"] == "dynamic" and "trust" not in facets:
            fail("facets.distribution.discovery", "dynamic discovery requires an explicit trust facet")
        if dist["connectivity"] in ("intermittent","offline") and dist["partition"] == "reject":
            fail("facets.distribution.partition", "intermittent or offline connectivity must declare local fallback or store-forward, not reject")
        if dist["partition"] == "store_forward" and "delivery" not in facets:
            fail("facets.distribution.partition", "store-and-forward requires an explicit delivery facet")

def _check_trust_authority(profiles: set, facets: dict, effectful: bool, physical: bool, t: dict | None) -> None:
    """core.md:77 - the trust facet has to name the authority its declared effects act under.
    `secure` pins integrity and revocation, an effectful member pins an audit trail and a
    concrete policy reference, and a physical effect additionally refuses a local identity,
    an unpinned failure response and a soft timing class."""
    if "secure" in profiles:
        trust = facets["trust"]
        if not trust["integrity"] or trust["revocation"] != "required":
            fail("facets.trust", "secure profile requires integrity and revocation")
        pinned(trust["policy_ref"], "facets.trust.policy_ref", "secure-profile trust policy reference")
    if effectful and not facets["trust"]["integrity"]:
        fail("facets.trust.integrity", "effectful member requires integrity")
    if effectful:
        # core.md:77 - "All effectful members require explicit trust and integrity." A side
        # effect the caller cannot see is not an observable obligation, so the declared
        # authority must be attributable (audit) and pointed at (policy reference).
        if not facets["trust"]["audit"]:
            fail("facets.trust.audit", "effectful member requires an audit trail")
        pinned(facets["trust"]["policy_ref"], "facets.trust.policy_ref", "effectful-member trust policy reference")
    if physical:
        # core.md:77 - "A physical effect always requires explicit trust, safety and
        # non-best-effort timing facets." The facet presence is checked per member; this is
        # the depth: the named authority, failure response and timing bound must be concrete.
        if facets["trust"]["identity"] == "local":
            fail("facets.trust.identity", "physical effect requires mutual or federated trust identity, not local")
        pinned(facets["safety"]["failure_response"], "facets.safety.failure_response", "physical-effect failure response")
        if t and t["class"] == "soft":
            fail("facets.timing.class", "physical effect requires firm or hard timing class")

def _check_delivery_depth(facets: dict) -> None:
    """A delivery facet cannot promise more replay history than its queue can hold."""
    if "delivery" in facets and facets["delivery"]["history"] > facets["delivery"]["queue_depth"]:
        fail("facets.delivery.history", "cannot exceed queue_depth")

def _check_state_machine(state: dict | None, members: dict) -> None:
    """OAIF2-014 - a declared state machine has to be one a caller can actually be in. The initial
    state, the triggers, the shadowing, the ambiguity and the reachability are cross-checked
    against the members the contract declares, and a recovery mode is accepted only if the
    persistence mode can honour it."""
    if state and state["mode"] == "stateful":
        states = set(state["states"])
        if state["initial"] not in states:
            fail("facets.state.initial", "unknown initial state")
        triggers = set(members) | set(state["system_events"])
        if set(members) & set(state["system_events"]):
            fail("facets.state.system_events", "system event shadows a member")
        seen = set()
        for tr in state["transitions"]:
            key = tr["from"], tr["trigger"]
            if tr["from"] not in states or tr["to"] not in states or tr["trigger"] not in triggers:
                fail("facets.state.transitions", "unknown state or trigger")
            if tr["trigger"] in members and members[tr["trigger"]].get("availability") == "optional":
                fail("facets.state.transitions", "optional member cannot trigger a required state transition")
            if key in seen:
                fail("facets.state.transitions", "ambiguous transition")
            seen.add(key)
        # OAIF2-014: caller-visible state is only visible if the caller can reach it, and a
        # declared recovery mode is only meaningful if the persistence mode can honour it.
        forward: dict[str, set[str]] = {}
        for tr in state["transitions"]:
            forward.setdefault(tr["from"], set()).add(tr["to"])
        reachable, stack = {state["initial"]}, [state["initial"]]
        while stack:
            for nxt in forward.get(stack.pop(), ()):
                if nxt not in reachable:
                    reachable.add(nxt)
                    stack.append(nxt)
        if states - reachable:
            fail("facets.state.states", "state(s) unreachable from the initial state: "+", ".join(sorted(states-reachable)))
        if state["recovery"] in ("restore", "reconcile") and state["persistence"] != "durable":
            fail("facets.state.recovery", f"{state['recovery']} recovery requires durable persistence")

def _check_adaptation_policy(adapt: dict | None, state: dict | None, critical: bool, effectful: bool, physical: bool) -> None:
    """architecture.md:44 - live reconfiguration is bounded by what the contract declares it
    permits. A static facet carries no change and no obligations, an approved-only facet on a
    critical path names all five obligations, and state carry-over, isolation, revalidation
    and the fallback and evidence references are refused when the declaration cannot honour
    them."""
    if adapt:
        if (adapt["mode"] == "static") != (not adapt["allowed_changes"]):
            fail("facets.adaptation", "static must have no changes; approved_only requires a permitted change")
        carried = [k for k in ADAPTATION_OBLIGATIONS if k in adapt]
        # architecture.md:44 lists five runtime-adaptation obligations. `fallback` is already
        # mandatory; the other four are the optional fields above, and they are mandatory in
        # the only case where a change can actually reach a critical path: approved-only
        # reconfiguration of a safety, real-time or physically effectful contract.
        if adapt["mode"] == "static" and carried:
            fail("facets.adaptation", "static adaptation permits no change, so "+", ".join(carried)+" cannot be specified")
        if adapt["mode"] == "approved_only" and critical:
            missing = sorted(set(ADAPTATION_OBLIGATIONS) - set(adapt))
            if missing:
                fail("facets.adaptation", "adaptation on a safety, real-time or physically effectful contract must specify: "+", ".join(missing))
        if adapt.get("state_transfer") in ("carry_forward", "reconcile"):
            if not state or state["mode"] != "stateful":
                fail("facets.adaptation.state_transfer", "carrying state across an adaptation requires a stateful contract")
            if adapt.get("interruption") in (None, "none"):
                fail("facets.adaptation.interruption", "carrying state requires an interruption policy for in-flight work")
        if adapt.get("isolation") == "none" and physical:
            fail("facets.adaptation.isolation", "adapting a contract with a physical effect requires declared isolation")
        if adapt.get("revalidation") == "never" and effectful:
            fail("facets.adaptation.revalidation", "an adaptation that can change an effectful member must declare revalidation")
        if adapt["mode"] == "approved_only":
            pinned(adapt["fallback"], "facets.adaptation.fallback", "adaptation fallback")
            pinned(adapt["evidence_ref"], "facets.adaptation.evidence_ref", "adaptation evidence reference")

def _check_ai_independence(facets: dict, critical: bool, t: dict | None) -> None:
    """architecture.md:11 - AI is a participant, never a dependency. An AI facet names a concrete
    fallback and intended use, and a critical contract keeps its safety facet and stays off a
    hard real-time path."""
    ai = facets.get("ai")
    if ai:
        # architecture.md:44 - "Critical paths must not depend on AI ... to remain safe" and
        # architecture.md:11 - "AI is a participant, never a dependency." The model carries no
        # independent-path object, so independence is enforced as a bound: a critical contract
        # that declares an AI facet must name a concrete fallback and must not put inference on
        # the hard-deadline path.
        pinned(ai["fallback"], "facets.ai.fallback", "AI fallback")
        pinned(ai["intended_use"], "facets.ai.intended_use", "AI intended use")
        if critical:
            if "safety" not in facets:
                fail("facets.ai", "an AI facet on a real-time or physically effectful contract requires a safety facet")
            if t and t["class"] == "hard":
                fail("facets.ai", "a hard real-time critical path must not depend on AI inference")

def _check_agent_authority(facets: dict, members: dict, critical: bool) -> None:
    """architecture.md:48 - an agent may only be granted what the contract can show. Exposed
    members exist, a read-only approval exposes no effectful member, `always` is refused on a
    critical path, and exposing an effectful member pins an authorization policy."""
    agent = facets.get("agent")
    if agent:
        for name in agent["exposed_members"]:
            if name not in members:
                fail("facets.agent.exposed_members", f"unknown member {name}")
            if agent["approval"] == "read_only" and _declared_effect(members[name]) != "read_only":
                fail("facets.agent.approval", "read-only agent cannot expose effectful member")
        # architecture.md:44 forbids "unrestricted live reconfiguration" on a critical path and
        # architecture.md:48 lists "unrestricted physical actions by AI" as a non-goal; the
        # `always` approval is exactly that grant, so it is refused on a critical contract.
        if critical and agent["approval"] == "always":
            fail("facets.agent.approval", "unrestricted agent authority is forbidden on a safety, real-time or physically effectful contract")
        if any(_declared_effect(members[n]) != "read_only" for n in agent["exposed_members"] if n in members):
            pinned(agent["policy_ref"], "facets.agent.policy_ref", "agent authorization policy reference")

def _check_compute_buffers(facets: dict) -> None:
    """A compute declaration states how a buffer crosses devices: a borrowed or shared buffer
    names its synchronization and lifetime, and a copied buffer says so about its lifetime."""
    compute = facets.get("compute")
    if compute:
        if compute["transfer"] != "copied" and (compute["synchronization"] == "none" or compute["lifetime"] == "copied"):
            fail("facets.compute", "borrowed/shared buffer requires explicit synchronization and lifetime")
        if compute["transfer"] == "copied" and compute["lifetime"] != "copied":
            fail("facets.compute", "copied buffer requires copied lifetime")

def _check_robotics_frame(facets: dict) -> None:
    """A robotics contract resolves poses in a frame it declared."""
    robot = facets.get("robotics")
    if robot and robot["reference_frame"] not in robot["frames"]:
        fail("facets.robotics.reference_frame", "reference frame undeclared")

def _check_simulation_clock(facets: dict, t: dict | None) -> None:
    """A simulation contract's time mode and its timing clock say the same thing."""
    sim = facets.get("simulation")
    if sim:
        if not t or ((sim["time_mode"] == "virtual") != (t["clock"]["kind"] == "simulation")):
            fail("facets.simulation.time_mode", "simulation time mode and timing clock must agree")

def validate(doc: dict, *, allow_unadmitted: bool = False) -> dict:
    from .outcome import check_member  # local import: outcome depends on contract.fail
    check_tree(doc)
    structural(doc, "interface.schema.json")
    required = doc.get("required_extensions", {})
    if not set(required) <= doc.get("extensions", {}).keys():
        fail("required_extensions", "mandatory extension must have corresponding extension data")
    types = doc.get("types", {})
    members = doc["members"]
    facets = doc.get("facets", {})
    profiles = set(doc.get("profiles", []))
    if PRIMITIVES & set(types):
        fail("types", "primitive name reserved")
    heights: dict[str, int] = {}
    visiting: set[str] = set()
    def visit(t: str, where: str, depth: int = 0) -> int:
        if t in PRIMITIVES:
            return 0
        if t not in types:
            fail(where, f"unresolved type {t}")
        if t in visiting:
            fail(where, f"recursive type {t}")
        if depth > 64:
            fail(where, "type graph depth exceeds 64")
        if t in heights:
            if depth + heights[t] > 64:
                fail(where, "type graph depth exceeds 64")
            return heights[t]
        visiting.add(t)
        height = 1 + max((visit(child, f"types.{t}", depth+1) for child in references(types[t])), default=0)
        visiting.remove(t)
        if depth + height > 64:
            fail(where, "type graph depth exceeds 64")
        heights[t] = height
        return height
    for name, spec in types.items():
        visit(name, f"types.{name}")
        if spec["kind"] == "enum" and len(set(spec["values"].values())) != len(spec["values"]):
            fail(f"types.{name}", "duplicate enum code")
        if spec["kind"] == "scalar":
            if "unit" in spec:
                check_unit(spec["unit"], f"types.{name}.unit")
            if "range" in spec:
                check_range(spec["range"], spec["base"], f"types.{name}.range")
        if spec["kind"] == "tensor" and spec.get("layout") == "opaque":
            # OAIF-QA-002. specification/core.md section 3 says an opaque layout is binding-defined,
            # so "a declaration naming no binding is not an admitted opaque layout". Nothing in the
            # contract profile can name one: the tensor branch of $defs.namedType
            # (schemas/interface.schema.json:295-364) carries kind, element, shape and layout under
            # `additionalProperties: false`, and the interface document is closed the same way, so
            # every opaque layout in an admitted contract is unbound by construction. The obligation
            # is therefore enforced as the refusal core.md already names: the declaration itself is
            # invalid, not merely unevaluable by a value document. Admitting a scoped pin needs the
            # contract-side binding field another track owns, and nothing here pretends that field
            # exists. A review value document keeps its own separate pinning obligation, which
            # oaif/value.py still enforces for any contract that does reach a tensor traversal.
            fail(f"types.{name}.layout",
                 "opaque tensor layout requires an exact binding reference and this contract "
                 "declares none; the contract profile gives a tensor declaration no binding field, "
                 "so a binding-defined layout is refused pending that declaration rather than "
                 "admitted as an opaque layout that binds nothing")
    for n, m in members.items():
        where = f"members.{n}"
        for key in ("type", "input", "output", "feedback"):
            if key in m:
                visit(m[key], f"{where}.{key}")
        for e, t in m.get("errors", {}).items():
            visit(t, f"{where}.errors.{e}")
        if "type" in m and ("range" in m or "unit" in m):
            name = m["type"]
            ali = types.get(name, {})
            base = ali["base"] if ali.get("kind") == "scalar" else name
            if base not in NUMERIC:
                fail(where, "unit/range requires numeric scalar")
            if "unit" in m:
                check_unit(m["unit"], where + ".unit")
            if "unit" in m and "unit" in ali and m["unit"] != ali["unit"]:
                fail(where, "member unit conflicts with named type")
            if "range" in m:
                lo, hi = check_range(m["range"], base, where+".range")
                if "range" in ali:
                    a, b = check_range(ali["range"], base, where+".type_range")
                    if lo < a or hi > b:
                        fail(where, "member range widens named type range")
        if m["kind"] == "property":
            # No writable branch: schemas/interface.schema.json narrowed access to const "read"
            # on 2026-12-23, so a property declaring a non-read effect is the only writable-shaped
            # claim left to refuse. oaif/wire.py lost its matching guard in the same change: plan()
            # validates the contract before it inspects a member, so no non-read access reached it.
            if "effect" in m and _declared_effect(m) != "read_only":
                fail(where, "read-only property cannot declare write effect")
        if _declared_effect(m) != "read_only" and "trust" not in facets:
            fail(where, "effectful member requires explicit trust facet")
        if _declared_effect(m) == "physical" and ("safety" not in facets or "timing" not in facets):
            fail(where, "physical effect requires safety and timing facets")
        if (m["kind"] == "action" or m.get("execution") == "async") and "delivery" not in facets:
            fail(where, "asynchronous member requires delivery facet")
        check_member(m, where)
    _check_required_facets(profiles, facets)
    # Every rule below reads a declared column of the registry row instead of naming profiles:
    # a conflict, a pinned state mode, a required member kind and the critical-path qualifier are
    # properties of a profile, and schemas/profiles.json is where they are stated. The failure
    # locations and messages stay the published ones, so deriving them changes the source of the
    # names and not what a rejected contract is told.
    _check_profile_conflicts(profiles)
    for p in sorted(profiles & STATE_PINNING_PROFILES):
        if facets["state"]["mode"] != PROFILE_STATE_MODES[p]:
            fail("facets.state.mode", f"must be {PROFILE_STATE_MODES[p]}")
    _check_profile_member_kinds(profiles, members)
    f = facets
    physical = any(_declared_effect(m) == "physical" for m in members.values())
    effectful = any(_declared_effect(m) != "read_only" for m in members.values())
    # specification/architecture.md:44 - "Critical paths must not depend on AI, remote
    # discovery or unrestricted live reconfiguration to remain safe." The contract model
    # has no critical-path object, so the critical qualifier is derived from what a
    # declaration commits the runtime to: a profile the registry marks critical-path, or a
    # physical effect.
    critical = bool(profiles & CRITICAL_PATH_PROFILES) or physical
    _check_embedded_allocation(profiles, f)
    t = f.get("timing")
    dist = f.get("distribution")
    _check_timing_and_distribution(t, dist, critical, f)
    _check_trust_authority(profiles, f, effectful, physical, t)
    _check_delivery_depth(f)
    state = f.get("state")
    _check_state_machine(state, members)
    adapt = f.get("adaptation")
    _check_adaptation_policy(adapt, state, critical, effectful, physical)
    _check_ai_independence(f, critical, t)
    _check_agent_authority(f, members, critical)
    _check_compute_buffers(f)
    _check_robotics_frame(f)
    _check_simulation_clock(f, t)
    if required and not allow_unadmitted:
        fail("required_extensions", "UNSUPPORTED_REQUIRED_EXTENSION: "+", ".join(sorted(required)))
    return doc

def inspect(doc: dict) -> dict:
    validate(doc, allow_unadmitted=True)
    required = sorted(doc.get("required_extensions", {}))
    external = sorted(n for n, t in doc.get("types", {}).items() if t["kind"] == "external")
    return {"status": "UNSUPPORTED_REQUIRED_EXTENSION" if required else "VALID_CANDIDATE",
            "sha256": digest(doc), "profiles": doc.get("profiles", []),
            "unadmitted_required_extensions": required, "external_types": external,
            "external_semantics": "NOT_ASSESSED" if external else "NOT_DECLARED",
            "runtime_conformance": "NOT_ASSESSED"}

def validate_binding(doc: dict, binding: dict) -> dict:
    validate(doc)
    check_tree(binding)
    structural(binding, "binding.schema.json")
    if binding["contract"] != {"id":doc["id"],"version":doc["version"],"sha256":digest(doc)}:
        fail("binding.contract", "contract reference does not match exact source")
    # references.md:3 - "Edition and license must be pinned in each admitted binding." A record
    # whose technology_version is a placeholder ("proposal", "synthetic") describes nothing real
    # and stays a review artifact; one that names a concrete release (a version-shaped token)
    # asserts a specific external artifact, and that assertion carries the pinning obligation.
    rights = binding.get("rights")
    if rights:
        rights_state = "PINNED"
        pinned(rights["edition"], "binding.rights.edition", "pinned edition")
        pinned(rights["source_ref"], "binding.rights.source_ref", "licence source reference")
        licence_expression(rights["licence"], "binding.rights.licence")
        if rights["basis"] == "unverified_assertion" and RELEASE_SHAPE_RX.search(rights["edition"]) is None:
            fail("binding.rights.edition", "an unverified rights assertion must still name an edition")
    elif RELEASE_SHAPE_RX.search(binding["technology_version"]) is None:
        rights_state = "NOT_PINNED"
    else:
        fail("binding.rights", "binding names a concrete technology release, so edition and licence must be pinned")
    if set(binding["members"]) != set(doc["members"]):
        fail("binding.members", "must cover exactly all contract members")
    for n, entry in binding["members"].items():
        c = entry["classification"]
        where = f"binding.members.{n}"
        if c == "unsupported":
            if entry["target"] is not None:
                fail(where, "unsupported mapping must not advertise target")
        elif entry["target"] is None:
            fail(where, "mapping requires target")
        if c in ("exact","conditional") and not entry["evidence_refs"]:
            fail(where, "exact/conditional proposal needs evidence reference")
        if c == "conditional" and not entry["assumptions"]:
            fail(where, "conditional mapping needs assumptions")
        if c == "lossy" and not entry["losses"]:
            fail(where, "lossy mapping must enumerate loss")
        if c in ("exact","conditional") and entry["losses"]:
            fail(where, "mapping with loss cannot claim exact/conditional equivalence")

    blocked = sorted(n for n, e in binding["members"].items()
                     if e["classification"] in ("unsupported", "lossy")
                     and doc["members"][n].get("availability", "required") == "required")
    degraded = sorted(n for n, e in binding["members"].items()
                      if e["classification"] in ("unsupported", "lossy")
                      and doc["members"][n].get("availability") == "optional")
    return {"status": "VALID_REVIEW_RECORD",
            "disposition": "REQUIRED_MAPPING_BLOCKED" if blocked else "REVIEW_REQUIRED",
            "blocked_required_members": blocked, "degraded_optional_members": degraded,
            "rights_pinned": rights_state, "licence_clearance": "NOT_ASSESSED",
            "wire_equivalence": "NOT_ASSESSED"}

def compare(a: dict, b: dict) -> dict:
    validate(a)
    validate(b)
    if a["id"] != b["id"]:
        status = "DIFFERENT_ID"
    elif digest(a) == digest(b):
        status = "IDENTICAL"
    elif canonical({k:v for k,v in a.items() if k not in ("version","description")}) == canonical({k:v for k,v in b.items() if k not in ("version","description")}):
        status = "SAME_DECLARATION"
    else:
        status = "NOT_PROVEN"
    return {"status":status,"old_sha256":digest(a),"new_sha256":digest(b),"runtime_conformance":"NOT_ASSESSED"}
