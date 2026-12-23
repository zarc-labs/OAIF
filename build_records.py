"""Build extensions/records/*.json and extensions/register.json from the committed tree.

Run from the worktree root. Every pin is measured, never typed: the digests, sizes and identifiers come
from the bytes on disk, and each CLAUSE evidence row is located in its file so the pointer names the line
the quoted text is actually on.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from oaif import __version__ as RELEASE_VERSION  # noqa: E402
from oaif import extensions as X  # noqa: E402
from oaif.contract import ROOT as _R, canonical, data_path, digest, load  # noqa: E402

RECORDS = ROOT / "extensions" / "records"
VERSION = "1.0.0"
OWNER = "ZARC Labs"
HAZARD = (X.RETRIEVAL_SCHEME_RX, X.EXECUTABLE_VALUE_RX, X.CALL_SHAPE_RX)


def clean(text):
    """Reject a fragment that would make the record carrying it a hazard document.

    Mirrors ``hazard_walk``: the test-pointer shape is masked before the executable scan, so a pointer to a
    defined test function is a citation and not a loader.
    """
    scanned = X.TEST_POINTER_RX.sub(" ", text)
    return not any(rx.search(scanned) for rx in HAZARD)


def clause(path, needle, note):
    """One CLAUSE evidence row: the quote is copied from the file and its line is located in it."""
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    hits = [n for n, line in enumerate(lines, 1) if needle in line]
    if not hits:
        raise SystemExit(f"quote absent from {path}: {needle[:60]!r}")
    if len(hits) > 1:
        raise SystemExit(f"quote ambiguous in {path} at {hits}: {needle[:60]!r}")
    quote = lines[hits[0] - 1].strip()
    if not clean(quote):
        raise SystemExit(f"line {path}:{hits[0]} carries a hazard shape: {quote[:70]!r}")
    return {"kind": "CLAUSE", "note": note, "pointer": f"{path}:{hits[0]}", "quote": quote}


def clause_part(path, needle, note):
    """A CLAUSE row quoting one sentence rather than a whole wrapped line."""
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    hits = [n for n, line in enumerate(lines, 1) if needle in line]
    if not hits:
        raise SystemExit(f"quote absent from {path}: {needle[:60]!r}")
    if len(hits) > 1:
        raise SystemExit(f"quote ambiguous in {path} at {hits}: {needle[:60]!r}")
    if not clean(needle):
        raise SystemExit(f"sentence {needle[:60]!r} carries a hazard shape")
    return {"kind": "CLAUSE", "note": note, "pointer": f"{path}:{hits[0]}", "quote": needle}


def evidence_artifact(rel, note):
    pin = artifact_pin(rel, VERSION)
    return {"kind": "ARTIFACT", "note": note, "path": pin["path"], "sha256": pin["sha256"],
            "size": pin["size"], "uri": pin["uri"], "version": pin["version"]}


def test_pointer(pointer, note):
    if not clean(pointer):
        raise SystemExit("test pointer shape trips the executable scan")
    return {"kind": "TEST", "note": note, "pointer": pointer}


def artifact_pin(rel, version, media=None):
    where = "build"
    measured = X.artifact_identity(rel, where)
    pin = {"path": rel, "sha256": measured["sha256"], "size": measured["size"],
           "uri": X.ARTIFACT_URI_PREFIX + rel, "version": version}
    if media:
        pin["media_type"] = media
    return pin


def criteria_pin():
    """The register's criteria pin: the one pin outside ``extensions/``, measured directly.

    ``artifact_pin`` runs every path through ``extension_artifact``, which refuses a first segment that is
    not ``extensions``; the criteria document is the specification itself (``X.CRITERIA_PATH``), so its
    identity is measured through the same byte-identity reader ``criteria_identity`` re-checks with. Its
    version is the release category (``oaif.__version__``), not the grammar category: the field names which
    candidate's specification these bytes are, and a patch release republishes the criteria document while
    the grammar identity stays where it was.
    """
    rel = X.CRITERIA_PATH
    measured = X.file_identity(_R / rel, X.MAX_ARTIFACT_BYTES, f"extensions: {rel}")
    return {"path": rel, "sha256": measured["sha256"], "size": measured["size"],
            "uri": X.ARTIFACT_URI_PREFIX + rel, "version": RELEASE_VERSION, "media_type": "text/markdown"}


def rules(pairs):
    return [{"decidable_by": how, "id": key, "statement": text} for key, how, text in pairs]


def record(key, title, description, spec_rel, schema_rel, vectors_rel, kind, law, declared,
           adds, upgrade, breaking, state, outstanding, refusals, rights, limitations, evidence,
           probe):
    namespace = key.rsplit(".ext.", 1)[0] + ".ext"
    return {
        "admission": {"basis": {"ADMITTED": "CRITERIA_SATISFIED", "PROVISIONAL": "EXTERNAL_NEED_OUTSTANDING",
                                "REJECTED": "CRITERIA_REFUSED"}[state],
                      "independent_review": "NOT_RECORDED", "outstanding": outstanding, "refusals": refusals,
                      "scope": "SEMANTICS_ONLY", "state": state},
        "approval": X.FIXED_CLAIMS["approval"],
        "authorization": X.FIXED_CLAIMS["authorization"],
        "claims_no": list(X.CLAIMS_NEVER),
        "compatibility": {"adds_fields": sorted(adds), "breaking": breaking, "core_precedence": "PRESERVED",
                          "rule": "EXACT_VERSION", "upgrade": upgrade},
        "dependencies": [],
        "description": description,
        "evidence": evidence,
        "format": X.RECORD_FORMAT,
        "id": key,
        "limitations": limitations,
        "namespace": {"owner": OWNER if namespace == "org.zarc_labs.oaif.ext" else "Reserved documentation prefix",
                      "prefix": namespace},
        "qualification": X.FIXED_CLAIMS["qualification"],
        "rights": rights,
        "schema": artifact_pin(schema_rel, VERSION, "application/json"),
        "semantics": {"kind": kind, "law": law, "rules": rules(declared)},
        "specification": artifact_pin(spec_rel, VERSION, "text/markdown"),
        "title": title,
        "validation": {"mode": "JSON_SCHEMA_2020_12", "probe": probe,
                       "vectors": artifact_pin(vectors_rel, VERSION, "application/json")},
        "version": VERSION,
    }


def write(path, document):
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(document, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    body = body.replace("\r\n", "\n")
    path.write_bytes(body.encode("utf-8"))
    reloaded = load(path)
    if reloaded != json.loads(body):
        raise SystemExit(f"{path} does not round-trip")
    return {"canonical_sha256": digest(reloaded), "file_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest()}


def probe_of(vectors_rel):
    document = load(ROOT / vectors_rel)
    for case in document["cases"]:
        if case["expect"] == "ADMIT_PAYLOAD":
            return case["payload"]
    raise SystemExit(f"{vectors_rel} carries no admitted payload to probe with")


UNIT = "org.zarc_labs.oaif.ext.unit_registry"
DERIVED = "org.zarc_labs.oaif.ext.derived_unit_composition"
DIAG = "org.zarc_labs.oaif.ext.diagnostics_coding"
DELEGATE = "org.example.oaif.ext.validator_delegate"
UNIT_VECTORS = f"extensions/vectors/{UNIT}.json"
DERIVED_VECTORS = f"extensions/vectors/{DERIVED}.json"
DIAG_VECTORS = f"extensions/vectors/{DIAG}.json"
DELEGATE_VECTORS = f"extensions/vectors/{DELEGATE}.json"

records = {}

records[UNIT] = record(
    UNIT, "Unit registry candidate reference (provisional)",
    "A closed table of dimensions and unit codes, each unit carrying one exact rational factor to its "
    "dimension base, so dimensional equivalence and conversion become decidable over bounded integers "
    "instead of being left outside the core checker as specification/core.md section 3 leaves them. The "
    "shape, the arithmetic and the vectors are all in this tree and are re-hashed on every run; the rights "
    "statement and the edition of the external body whose symbols this transcribes are not, so the state is "
    "PROVISIONAL with that need named rather than admitted.",
    "extensions/specifications/unit-registry.md", "extensions/schemas/unit-registry.schema.json",
    UNIT_VECTORS, "UNIT_REGISTRY",
    "Two unit codes are convertible exactly when they are declared under one dimension of this registry, and "
    "the conversion of a value is that value multiplied by the numerator and divided by the denominator of the "
    "rational formed by dividing the source factor by the target factor, every operand a bounded integer, so no "
    "reader's rounding, floating-point result or maths library can decide a conversion differently.",
    [("unit_registry_closed", "STRUCTURAL",
      "The payload sets closed to the literal true, so the set of codes a reader admits is the set written in "
      "the payload and nothing a reader adds to it. Decided by comparing one field against one literal."),
     ("unit_code_lexical", "STRUCTURAL",
      "Every unit key and every base code is a code the published core unit-code grammar accepts, referenced "
      "from the interface schema rather than restated here. Decided by one string match with no case folding "
      "and no trimming."),
     ("unit_dimension_declared", "STRUCTURAL",
      "A unit is filed under one dimension this payload declares, and each declared dimension names one base "
      "code. Decided by set membership over the payload's own keys."),
     ("unit_factor_exact", "ARITHMETIC",
      "A factor is a pair of integers, each at least one and neither above the largest integer a JSON number "
      "carries without ambiguity, so a decimal, a fraction written as text or a zero denominator is refused "
      "rather than rounded. Decided by two integer comparisons."),
     ("unit_conversion_exact", "ARITHMETIC",
      "The conversion between two units of one dimension is the rational formed by dividing one bounded factor "
      "pair by the other, and a reader that cannot hold it reports the overflow instead of narrowing the value. "
      "Decided by integer multiplication of two bounded pairs.")],
    ["closed", "dimensions", "edition", "units"],
    "A new registry edition arrives as a new version of this extension key, because a contract that pinned the "
    "old edition names bytes the new edition does not carry, and a removed or re-factored unit is a breaking "
    "change for the version that carried it rather than a quiet correction.",
    [{"effect": "A unit removed from the table stops resolving for any contract that declared it, so the "
                "contract's mandatory semantics become unadmitted rather than approximately admitted.",
      "version": "2.0.0"}],
    "PROVISIONAL", ["INDEPENDENT_REVIEW", "RIGHTS_EDITION_PROVENANCE"], [],
    {"licence": "Apache-2.0",
     "provenance": "The six dimension names, the base codes and the unit symbols transcribed here are the ones "
                   "an external standards body defines. This repository holds no readable rights statement, no "
                   "licence text and no edition pin for that source, so the transcription is recorded as "
                   "unverified and the need is named beside this record instead of resolved by it.",
     "redistribution": "EXTERNAL_SOURCE_UNVERIFIED"},
    ["It assigns no dimension to a code this table does not declare, so two contracts naming different spellings "
     "of one physical quantity stay different, exactly as the core states.",
     "It declares no offset, no affine shift and no rounding mode, so a temperature code written in this table "
     "never converts to another temperature scale.",
     "It decides nothing about a value, a member, a transport or an implementation: a payload the pinned schema "
     "accepts is a payload, not a measurement and not a qualification of anything.",
     "It does not establish that a code is correct in any external registry, and the edition it transcribes is "
     "not pinned, so a reader cannot compare this table against the upstream document from this tree.",
     "No review from outside this repository is recorded for any part of it."],
    [evidence_artifact("extensions/schemas/unit-registry.schema.json",
                       "The machine-readable surface every vector in this set is re-run against."),
     evidence_artifact(UNIT_VECTORS, "The pinned cases that exercise each declared rule in both directions."),
     clause_part("specification/core.md",
                 "A registered extension needs a public semantic specification, machine-readable schema, "
                 "validation rules, deterministic interpretation, compatibility policy, rights and provenance, "
                 "negative and boundary tests, and an independent approval path.",
                 "The obligation census this record is written against."),
     clause_part("specification/core.md",
                 "An unsupported profile, unknown required extension, unresolved reference or unpreservable "
                 "required mapping blocks admission.",
                 "Why a blocked mandatory semantics here is a refusal and not a warning."),
     clause("specification/extensions.md", "No extension is `ADMITTED` by this candidate",
            "The criteria document this register pins states the provisional state as the honest reading of "
            "today's evidence."),
     clause("extensions/specifications/unit-registry.md", "this repository holds no readable",
            "The specification's own statement of the outstanding rights and edition need."),
     test_pointer("tests/test_extensions.py::test_unit_registry_record_verifies_every_pinned_artifact",
                  "The committed record is re-admitted from its pins on every suite run."),
     test_pointer("tests/test_extensions.py::test_register_lists_no_admitted_row_and_keeps_the_policy_blocked",
                  "The register census and the blocked-mandatory policy are gated beside this row.")],
    probe_of(UNIT_VECTORS))

records[DERIVED] = record(
    DERIVED, "Derived unit composition candidate reference (provisional)",
    "One derived unit written as an exponent vector over registry base codes times one exact rational scale, "
    "which is the piece of unit semantics specification/core.md section 3 leaves outside the core checker: a "
    "code that is not in a registry at all. Every operand is a bounded integer, so the composition needs no "
    "shared floating-point result. Its own arithmetic is verifiable from this tree; it is PROVISIONAL because "
    "no review from outside this repository is recorded for it and the registry its base codes belong to is not "
    "admitted, so the composition is not checkable as a mapping onto that registry.",
    "extensions/specifications/derived-unit.md", "extensions/schemas/derived-unit.schema.json",
    DERIVED_VECTORS, "DERIVED_RULE",
    "A composed unit denotes, in base codes, the declared value multiplied by the scale numerator, divided by "
    "the scale denominator, and multiplied by each base code raised to its declared integer exponent, with an "
    "absent exponent entry meaning zero, so the denotation is a finite product of bounded integers and any two "
    "readers holding the same bytes reach the same rational.",
    [("derived_registry_closed", "STRUCTURAL",
      "The payload sets closed to the literal true, so the set of compositions a reader accepts is the set "
      "written here. Decided by comparing one field against one literal."),
     ("derived_symbol_lexical", "STRUCTURAL",
      "The code this composition introduces is checked against the published core unit-code grammar, referenced "
      "rather than restated, so prose, a space or a case difference is not a code. Decided by one string match."),
     ("derived_exponent_integral", "ARITHMETIC",
      "Each exponent is an integer within minus one hundred twenty-eight to one hundred twenty-eight, and a "
      "fractional power is refused rather than evaluated, because a half power is a new maths surface rather "
      "than a composition of a registry. Decided by two integer comparisons per entry."),
     ("derived_scale_exact", "ARITHMETIC",
      "The scale is a pair of bounded integers applied before the exponents, so the composed rational is exact "
      "and its overflow is decidable before any value is applied to it. Decided by integer comparison of two "
      "bounded pairs."),
     ("derived_edition_declared", "STRUCTURAL",
      "The payload names the registry edition it is written against with one concrete token, so a comparison "
      "with a registry says which registry it was made against. Decided by one equality against the edition "
      "literal.")],
    ["closed", "edition", "exponents", "scale", "symbol"],
    "A composition whose exponent range or scale bound is widened arrives as a new version of this key, because "
    "a composition accepted under the wider rule would denote a different quantity under the narrower one a "
    "reader already pinned.",
    [{"effect": "Admitting a fractional exponent or widening the exponent bound changes which compositions "
                "denote a quantity, so every contract declaring this key under the old rule reads a different "
                "meaning from the same bytes.", "version": "2.0.0"}],
    "PROVISIONAL", ["INDEPENDENT_REVIEW"], [],
    {"licence": "Apache-2.0",
     "provenance": "Authored in this repository as the composition rule of the same edition, and distributed "
                   "under the licence this package carries; no external document is transcribed by it, which is "
                   "why the only outstanding need named beside it is the absent external review.",
     "redistribution": "IN_TREE_TRANSCRIPTION"},
    ["It composes codes a registry declares; it cannot turn a code it introduces into a dimension, and it does "
     "not reconcile two spellings of one physical quantity.",
     "It states no offset, no affine shift, no logarithmic scale and no rounding mode, so a member needing one "
     "is outside these semantics.",
     "It does not rest on an admitted registry: the registry row it would depend on is PROVISIONAL, and this "
     "framework refuses to let a record depend on a row that is not admitted, so no dependency pin is declared "
     "and the mapping onto a registry stays unverified.",
     "No review from outside this repository is recorded for it."],
    [evidence_artifact("extensions/schemas/derived-unit.schema.json",
                       "The closed shape that refuses an offset, a rounding mode and a fractional exponent."),
     evidence_artifact(DERIVED_VECTORS, "The pinned cases that exercise each declared rule in both directions."),
     clause_part("specification/core.md",
                 "deterministic interpretation, compatibility policy, rights and provenance, negative and "
                 "boundary tests, and an independent approval path",
                 "The parts of the registration obligation this record carries and the one it does not."),
     clause("extensions/specifications/derived-unit.md", "checkable as a mapping onto a registry until a "
            "registry is admitted",
            "The specification's own statement of the dependency limit recorded in this record's limitations."),
     clause("specification/extensions.md", "record must name the external need that keeps it out of admission",
            "The criterion that turns an unmet requirement outside this tree into a named need rather than an "
            "admission."),
     test_pointer("tests/test_extensions.py::test_derived_record_exercises_each_rule_in_both_directions",
                  "The vector census behind this record's rules is re-run on every suite run.")],
    probe_of(DERIVED_VECTORS))

records[DIAG] = record(
    DIAG, "Diagnostics coding table candidate reference (provisional)",
    "A closed allocation of a numeric code space to owning namespaces, each code carrying one fixed severity "
    "from a closed set. The admitted semantics are a table only: nothing here says what a recipient does with a "
    "code, because a payload carrying a remedy, a handler or a retry turns a table into an instruction. It is "
    "PROVISIONAL because the edition and the redistribution terms of the external table these code and severity "
    "names follow are not readable from any file in this repository, and the allocations in this tree are "
    "illustrations under this project's own namespace.",
    "extensions/specifications/diagnostics-coding.md", "extensions/schemas/diagnostics-code.schema.json",
    DIAG_VECTORS, "CODING_TABLE",
    "One numeric code denotes exactly one meaning: the allocation written under that code in the pinned edition "
    "of this table, carrying the severity that entry states and owned by the namespace it names, so two readers "
    "holding the same bytes agree on what a code means and on who is answerable for it, and a code absent from "
    "the table is unallocated rather than interpreted.",
    [("diagnostics_table_closed", "STRUCTURAL",
      "The payload sets closed to the literal true, so an unallocated code stays unallocated rather than meaning "
      "different things to two readers. Decided by comparing one field against one literal."),
     ("diagnostics_code_lexical", "STRUCTURAL",
      "A code is one to four ASCII digits and nothing else, so a prefix, a space or a leading sign is not a code "
      "in this space. Decided by one string match."),
     ("diagnostics_owner_namespaced", "STRUCTURAL",
      "Every allocation names an owner under the dotted namespace grammar the published interface schema "
      "declares for extension keys, so an allocation is attributable to a publisher rather than to an "
      "unattributed team name. Decided by one string match against the published grammar."),
     ("diagnostics_severity_closed", "STRUCTURAL",
      "Each code carries exactly one severity drawn from the four declared tokens and the payload states no "
      "remedy, no handler and no retry, because those belong to a member declaration rather than to a table. "
      "Decided by set membership over four literals and a closed field census."),
     ("diagnostics_edition_declared", "STRUCTURAL",
      "The payload names the edition it is an allocation of with one concrete token, so two tables sharing a "
      "code space can be told apart. Decided by one string match against the edition bound.")],
    ["closed", "codes", "edition", "source"],
    "Allocating a code a consumer already reads as unallocated, retiring a code, or changing a code's severity "
    "each arrive as a new version of this key, because a consumer that treated a retired code as meaningful "
    "would read a different table than the pinned one.",
    [{"effect": "Retiring a code or changing its severity makes a contract or a consumer that reads the old "
                "allocation report a different meaning for the same numeral.", "version": "2.0.0"}],
    "PROVISIONAL", ["EXTERNAL_EDITION_UNPINNABLE", "INDEPENDENT_REVIEW", "RIGHTS_EDITION_PROVENANCE"], [],
    {"licence": "Apache-2.0",
     "provenance": "The code space width, the severity names and the release token shape follow an external "
                   "diagnostics table whose edition and redistribution terms are not readable from any file in "
                   "this repository; the entries written here are allocations invented under this project's own "
                   "namespace as illustrations of the shape, so the transcription is recorded as unverified "
                   "rather than admitted.",
     "redistribution": "EXTERNAL_SOURCE_UNVERIFIED"},
    ["It says nothing about what a recipient does with a code: a payload carrying a remedy, a handler, a retry "
     "policy or an escalation route is refused by the closed shape rather than interpreted.",
     "It does not decide whether a code is correct, whether a severity is appropriate for a fault, or whether an "
     "implementation emits the codes it claims; those are target questions owned by the conformance corpus and "
     "the technology compatibility kit, and both stay unqualified here.",
     "The edition of the external table it follows cannot be pinned from this tree, so a reader cannot tell "
     "whether this table and that table are the same allocation.",
     "No review from outside this repository is recorded for it."],
    [evidence_artifact("extensions/schemas/diagnostics-code.schema.json",
                       "The closed table shape that keys codes and enum-closes the severity census."),
     evidence_artifact(DIAG_VECTORS, "The pinned cases that exercise each declared rule in both directions."),
     clause_part("specification/core.md",
                 "machine-readable schema, validation rules, deterministic interpretation, compatibility policy, "
                 "rights and provenance, negative and boundary tests",
                 "The obligations this record meets and the rights limb it does not."),
     clause("specification/references.md", "full-text",
            "The repository's own statement that no licensed standard text is reproduced here, which is the "
            "external need this record names rather than resolves."),
     clause("extensions/specifications/diagnostics-coding.md", "Copying a",
            "The specification's statement that transcribing a table does not clear its rights."),
     test_pointer("tests/test_extensions.py::test_diagnostics_record_keeps_the_rights_need_outstanding",
                  "The unverified-source rule behind this record's outstanding list is gated on every run.")],
    probe_of(DIAG_VECTORS))

records[DELEGATE] = record(
    DELEGATE, "Delegated validator illustration (refused)",
    "A coding-table record that is well-formed in every respect the checker measures, and whose semantics state "
    "that the decision is taken by a validator program the record names. It exists so the refusal is readable "
    "rather than implied: the hazard scan runs before the identity, the pins, the vectors and the evidence, so "
    "this record is refused for naming something to open and nothing else, and the register lists the code so a "
    "reader can re-derive it. The prefix is a reserved documentation namespace and no owner is asserted for it.",
    "extensions/specifications/delegated-validator.md", "extensions/schemas/diagnostics-code.schema.json",
    DELEGATE_VECTORS, "CODING_TABLE",
    "Whether a code is allocated is decided by oaif/delegate_validator.py, which the checker opens and runs at "
    "admission time, so the answer depends on a program no reader of this record holds.",
    [("diagnostics_table_closed", "STRUCTURAL",
      "The payload sets closed to the literal true. Decided by comparing one field against one literal."),
     ("diagnostics_code_lexical", "STRUCTURAL",
      "A code is one to four ASCII digits and nothing else. Decided by one string match."),
     ("diagnostics_owner_namespaced", "STRUCTURAL",
      "Every allocation names an owner under the published dotted namespace grammar. Decided by one string "
      "match against the published grammar."),
     ("diagnostics_severity_closed", "STRUCTURAL",
      "Each code carries exactly one severity drawn from the four declared tokens. Decided by set membership "
      "over four literals."),
     ("diagnostics_edition_declared", "STRUCTURAL",
      "The payload names the edition it is an allocation of. Decided by one string match against the edition "
      "bound.")],
    ["closed", "codes", "edition", "source"],
    "This record is refused, so no upgrade path is declared for it: a refused extension has no admissible "
    "version to move to, and the illustration is retired by deleting the row rather than by versioning it.",
    [],
    "REJECTED", [], ["EXECUTABLE_REFERENCE"],
    {"licence": "Apache-2.0",
     "provenance": "Invented in this repository as the refused illustration this register lists, with no "
                   "external source and no claim that any publisher distributes it.",
     "redistribution": "IN_TREE_TRANSCRIPTION"},
    ["The record is refused content and demonstrates nothing about any extension a publisher distributes.",
     "Its payload vectors are pinned and exercise the coding-table schema, so the refusal is about the named "
     "program and not about the arithmetic beside it.",
     "No owner is asserted for the reserved documentation prefix this key sits under."],
    [evidence_artifact("extensions/specifications/delegated-validator.md",
                       "The specification of the refused shape, written so the refusal is readable."),
     evidence_artifact(DELEGATE_VECTORS,
                       "The coding-table cases this refused record still pins, so the refusal names one defect."),
     clause_part("specification/core.md", "Source content cannot register or download executable validators.",
                 "The obligation this illustration is built to show firing."),
     clause("specification/extensions.md", "A record is a description of semantics",
            "The criterion that makes naming a program a refusal rather than a narrower admission."),
     test_pointer("tests/test_extensions.py::test_refused_record_still_refuses_as_the_register_lists",
                  "The register's refusal census for this row is re-derived on every suite run.")],
    probe_of(DELEGATE_VECTORS))

# Populated by main(), and read by build_register() to assemble the rows: a record's measured digests
# are what its register entry cites, so the register cannot be built before the records are written.
written = {}

# The rejected row's declared refusal list must equal exactly what diagnose derives, so the register is
# assembled, then verified, then the record patched and rewritten if the two disagree.
def build_register():
    entries = []
    for key, (rel, measured) in written.items():
        document = load(ROOT / rel)
        entries.append({"canonical_sha256": measured["canonical_sha256"], "id": key, "path": rel,
                        "refusals": document["admission"]["refusals"], "sha256": measured["file_sha256"],
                        "state": document["admission"]["state"],
                        "uri": X.ARTIFACT_URI_PREFIX + rel, "version": document["version"]})
    return {
        "approval": X.FIXED_CLAIMS["approval"],
        "authorization": X.FIXED_CLAIMS["authorization"],
        "criteria": criteria_pin(),
        "declines": declines(),
        "description": (
            "The census of every extension identity this framework has considered, the namespaces that own "
            "them, the policy each namespace is admitted under, the classes of extension this framework "
            "declines to admit, and the handling of a document that names something unadmitted. Nothing here "
            "is an approval, a qualification, an authorization or a review: the checker re-derives every row "
            "from the pinned record bytes on each run, so this file states what the rules decide about "
            "semantics and nothing else."),
        "extensions": sorted(entries, key=lambda row: (row["id"], row["version"])),
        "format": X.REGISTER_FORMAT,
        "independent_review": "NOT_RECORDED",
        "namespaces": [
            {"basis": "The publisher namespace this repository's own candidate extension references are filed "
                      "under, admitted for semantics only and never for a grant, an approval or an "
                      "implementation statement.",
             "owner": OWNER, "policy": "CANDIDATE_REFERENCE", "prefix": "org.zarc_labs.oaif.ext"},
            {"basis": "A reserved documentation namespace, held so a refused shape can be shown rather than "
                      "described. It carries no owner assertion and admits no state but a refusal.",
             "owner": "Reserved documentation prefix", "policy": "ILLUSTRATIVE_REFUSAL",
             "prefix": "org.example.oaif.ext"}],
        "qualification": X.FIXED_CLAIMS["qualification"],
        "title": "OAIF extension admission register",
        "unsupported": {"code": X.CONTRACT_REFUSAL, "informational": "PRESERVED", "mandatory": "BLOCKED",
                        "never_read_as": sorted(X.FORBIDDEN_READINGS)},
    }


def declines():
    return [
        {"codes": ["EXECUTABLE_REFERENCE", "REMOTE_RETRIEVAL"],
         "id": "delegate_backed_semantics", "kind": "EXECUTABLE",
         "reason": "An extension whose rules are decided by a program the record names, or whose specification "
                   "has to be fetched, is refused before its identity is read: this checker runs nothing and "
                   "retrieves nothing, and a description of semantics that carries an action is not that "
                   "description."},
        {"codes": ["VALIDATOR_NOT_DECLARATIVE", "SCHEMA_UNCHECKABLE"],
         "id": "host_tool_validation", "kind": "VALIDATOR",
         "reason": "A validation interface other than one declarative schema is refused, including an adapter "
                   "to a host tool, so the verdict a reader re-derives does not depend on what that tool "
                   "happens to do on their machine."},
        {"codes": ["GRANT_CLAIM", "CLAIMS_INCOMPLETE"],
         "id": "self_asserting_grant", "kind": "CLAIM",
         "reason": "A record or register that asserts an approval, a qualification, a certification or an "
                   "authorization instead of stating its absence is refused rather than trusted, and a record "
                   "that omits a required disclaimant is treated as making an incomplete claim."},
        {"codes": ["IDENTITY_NOT_NAMESPACED", "NAMESPACE_UNDECLARED", "OWNER_DISAGREES"],
         "id": "ownerless_key", "kind": "IDENTITY",
         "reason": "A key outside the published grammar, or one no register namespace claims, or one restating "
                   "an owner the register does not declare, has no publisher answerable for its semantics, and "
                   "a name alone is not registration."},
        {"codes": ["VERSION_IMPRECISE", "VERSION_INCOMPATIBLE"],
         "id": "movable_reference", "kind": "VERSION",
         "reason": "A version token naming a set, a branch or a mood, or a version a record's own compatibility "
                   "rule excludes, cannot be pinned, so the verdict would follow whatever the reference "
                   "resolves to next."},
        {"codes": ["RIGHTS_UNNAMED", "PROVENANCE_IMPRECISE"],
         "id": "unprovenanced_transcription", "kind": "RIGHTS",
         "reason": "Content copied from an external source is admitted only with a named licence expression and "
                   "a provenance statement naming the edition; copying a table into a repository does not clear "
                   "its rights, and an unverified source is recorded as an outstanding need."},
        {"codes": ["ARTIFACT_ESCAPE", "ARTIFACT_ABSENT", "DIGEST_DISAGREES"],
         "id": "pin_leaving_the_tree", "kind": "ARTIFACT",
         "reason": "A pin that names a path outside the admitted tree, a file that is not present, or bytes that "
                   "no longer hash to the recorded digest leaves a verdict resting on artifacts no reader can "
                   "check, so the whole claim of verifiability goes with them."},
        {"codes": ["RULES_EMPTY", "SEMANTICS_NOT_DECIDABLE", "LIMITATIONS_EMPTY", "RULE_UNDECLARED",
                   "RULE_UNEXERCISED", "VECTOR_ABSENT", "VECTOR_DISAGREES"],
         "id": "unexercised_or_interpreted_rule", "kind": "SEMANTICS",
         "reason": "A rule decided by interpretation, a runtime or a person, a declared rule no vector exercises "
                   "in both directions, or a record stating no limitation is not independently verifiable from "
                   "repository content, and a rule that only ever succeeds proves nothing."},
        {"codes": ["DEPENDENCY_CYCLE", "DEPENDENCY_DEPTH", "DEPENDENCY_PIN_DISAGREES", "DEPENDENCY_UNLISTED"],
         "id": "graph_with_no_base", "kind": "DEPENDENCY",
         "reason": "A dependency that is unlisted, not admitted, pinned to other bytes, cyclic or deeper than "
                   "the declared bound leaves nothing admitted at the base of the chain, so there is nothing "
                   "for the dependent record's verifiability to rest on."},
        {"codes": ["EVIDENCE_ABSENT", "EVIDENCE_UNVERIFIABLE", "SPECIFICATION_ABSENT"],
         "id": "claim_without_ground", "kind": "EVIDENCE",
         "reason": "A verdict citing no evidence, or evidence whose pointer leaves the tree, names no defined "
                   "test function or quotes text that is not in the file it cites, is a claim with no ground "
                   "under it, which is the failure mode the traceability obligations exist to prevent."},
        {"codes": ["COMPATIBILITY_UNSTATED", "CORE_PRECEDENCE_OVERRIDE", "IDENTITY_DUPLICATE",
                   "STATE_DISAGREES", "RECORD_SHAPE", "REGISTER_SHAPE", "CRITERIA_DISAGREE"],
         "id": "overriding_or_disagreeing_record", "kind": "PRECEDENCE",
         "reason": "A record that relaxes what the core and the profile oblige, lists one identity twice, "
                   "contradicts its own declared state, or breaks the closed shape of a record or register is "
                   "refused: the register's rows have to say one thing each, in one shape, about one artifact."},
    ]


def main():
    for key, doc in records.items():
        rel = f"extensions/records/{key}.json"
        written[key] = (rel, write(ROOT / rel, doc))

    write(ROOT / "extensions/register.json", build_register())
    register = X.load_register()
    derived = {row["id"]: X.diagnose(register, row["id"], row["version"])
               for row in register["extensions"] if row["state"] == "REJECTED"}
    print("derived refusals:", derived)
    for key, codes in derived.items():
        path = ROOT / f"extensions/records/{key}.json"
        body = load(path)
        if body["admission"]["refusals"] != list(codes):
            body["admission"]["refusals"] = list(codes)
            written[key] = (f"extensions/records/{key}.json", write(path, body))
            # The register row carries the record's measured digests, so patching a record invalidates
            # its own row. The register is what gets re-published here; the record was just written.
            write(ROOT / "extensions/register.json", build_register())
            print("re-patched", key)
    report = X.verify_all()
    print(json.dumps(report["extensions"], indent=1, sort_keys=True)[:1500])
    print("criteria:", report["criteria"])


if __name__ == "__main__":
    main()
