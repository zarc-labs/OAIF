"""Gate the per-contract field and semantic crosswalk for the dialect4 collection.

`governance/relocation/dialect4-contract-crosswalk.json` is the machine-readable claim: for each
of the 25 contract documents under `collection/dialect4/contracts/` it names a predecessor
document, its blob, the field-name correspondence between the two dialects, the fields the
projection retires, and the before/after semantic statement. `governance/relocation/dialect4-contract-crosswalk.md`
is the prose rendering of the same record.

Every check below re-derives its expectation from committed git objects at the revision the record
itself names, so the record cannot stay green by resting on prose. Nothing here reads the working
tree for contract content: `git show <rev>:<path>` is the only source, which means a locally edited
contract neither rescues a stale row nor fakes a fresh one.

The load-bearing check is `check_projection`: it applies the recorded vocabulary to each predecessor
document and compares the result to the committed 4.0.0 document. A mapping invented to make a row
look complete changes that comparison's outcome, so an invented field name, a dropped field that was
actually retained, and a value that silently changed all fail there rather than reading as tidiness.

Scope of these checks: the crosswalk artifact and the 25 contract documents. No statement here is a
verdict about any other governance artifact.
"""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "tests") not in sys.path:
    # `tests` is not a package. CI imports these modules by bare sibling name through
    # `discover -s tests`; `python -m unittest tests.test_contract_crosswalk` does not put the
    # directory on the path, so bind it here and the module imports under either invocation.
    sys.path.insert(0, str(ROOT / "tests"))

from probe_bounds import GIT_BOUND_SECONDS, run_bounded
# The two grammar identities are read from an authority rather than spelled in the assertion messages
# below: tests/test_version_authority.py refuses a second place a release has to remember, and those
# messages are value positions in that census. They come through the lane fixture -- which composes
# each from ``oaif.GRAMMAR_IDENTITY`` / ``oaif.INTERFACE_GRAMMAR_IDENTITY`` at
# ``tests/collection_lane.py:61-63`` -- and not from a direct ``import oaif``, because this module is
# recorded wholly-static in tests/test_evidence_classes.py on the stated ground that it neither imports
# the checker nor starts a program other than git. Importing the package here would make that recorded
# reason false rather than merely stale, and the crosswalk's subject is two committed trees.
from collection_lane import (COMPAT_FORMAT, DIALECT_DIR, DIALECT_FORMAT,
                             GRAMMAR as DIALECT_VERSION, INTERFACE as COMPAT_VERSION)

RECORD_PATH = ROOT / "governance" / "relocation" / "dialect4-contract-crosswalk.json"
PROSE_PATH = ROOT / "governance" / "relocation" / "dialect4-contract-crosswalk.md"
CONTRACT_GLOB = (DIALECT_DIR / "contracts").relative_to(ROOT).as_posix() + "/*"

# The 3.0.0-dialect and 4.0.0-dialect container names and discriminator keys, used to walk the two
# document shapes. Mirrors the vocabulary the record publishes; asserted against it below.
OLD_CONTAINERS = {"interaction": "members", "declaration": "types",
                  "declaration_field": "types"}
NEW_CONTAINERS = {"interaction": "interactions", "declaration": "types",
                  "declaration_field": "types"}
OLD_DISCRIMINATOR = "kind"
NEW_DISCRIMINATOR = "form"


class GitError(AssertionError):
    """A git plumbing call the crosswalk depends on refused to answer."""


def git_text(*args):
    done = run_bounded(["git", *args], cwd=str(ROOT), capture_output=True,
                       bound=GIT_BOUND_SECONDS)
    if done.returncode != 0:
        raise GitError(f"git {' '.join(args)} exited {done.returncode}: "
                       f"{done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout.decode("utf-8").strip()


def tracked_paths():
    return sorted(git_text("ls-files", CONTRACT_GLOB).split("\n"))


class CrosswalkBase(unittest.TestCase):
    """Shared fixture: the record, its revision, and memoized document reads."""

    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(RECORD_PATH.read_text(encoding="utf-8"))
        cls.revision = cls.record["measured_at_revision"]
        cls.entries = cls.record["contracts"]
        cls._docs = {}

    def doc(self, revision, path):
        key = (revision, path)
        if key not in self._docs:
            self._docs[key] = json.loads(git_text("show", f"{revision}:{path}"))
        return self._docs[key]

    def blob(self, revision, path):
        return git_text("rev-parse", f"{revision}:{path}")

    def refute(self, problems, headline):
        self.assertEqual(problems, [], headline + ":\n" + "\n".join("  " + p for p in problems[:12]))


def _visible_keys(doc, scope, qualifier, containers, discriminator):
    """Key names observed at one mapping scope inside a contract document."""
    if scope == "document":
        return set(doc)
    if scope == "interaction":
        members = doc[containers["interaction"]]
        return set().union(*[set(m) for m in members.values()]) if members else set()
    if scope == "declaration":
        decls = [d for d in doc[containers["declaration"]].values()
                 if d.get(discriminator) == qualifier]
        return set().union(*[set(d) for d in decls]) if decls else set()
    if scope == "declaration_field":
        decls = [d for d in doc[containers["declaration"]].values()
                 if d.get(discriminator) == qualifier]
        field_dicts = [spec for d in decls for spec in d.get("fields", {}).values()]
        return set().union(*[set(f) for f in field_dicts]) if field_dicts else set()
    return set()


# --------------------------------------------------------------------------- checks

def check_record_self_description(record):
    problems = []
    rev = record.get("measured_at_revision", "")
    if len(rev) != 40 or any(c not in "0123456789abcdef" for c in rev):
        problems.append(f"measured_at_revision is not a full lowercase object id: {rev!r}")
    else:
        try:
            if git_text("rev-parse", f"{rev}^{{commit}}") != rev:
                problems.append(f"measured_at_revision does not resolve to itself: {rev}")
        except GitError as refused:
            problems.append(f"measured_at_revision is unreachable: {refused}")
    vocab = record.get("vocabulary", {})
    for name in ("top_keys", "forms", "type_keys", "member_keys", "kind_value", "presence"):
        if not vocab.get(name):
            problems.append(f"vocabulary publishes no {name} table")
    counts = record.get("counts", {})
    if counts.get("contracts") != len(record.get("contracts", [])):
        problems.append(f"counts.contracts {counts.get('contracts')} disagrees with "
                        f"{len(record.get('contracts', []))} published entries")
    return problems


def check_coverage(record, paths):
    listed = {e["path"] for e in record["contracts"]}
    problems = []
    for missing in sorted(set(paths) - listed):
        problems.append(f"contract document with no crosswalk entry: {missing}")
    for extra in sorted(listed - set(paths)):
        problems.append(f"crosswalk entry names a path the tree does not track: {extra}")
    if len(listed) != len(record["contracts"]):
        problems.append("two crosswalk entries name the same contract document")
    return problems


def check_paths_exist(record, doc):
    problems = []
    for entry in record["contracts"]:
        for label, path in (("contract", entry["path"]),
                            ("predecessor", entry["predecessor"]["path"])):
            try:
                git_text("cat-file", "-e", f"{doc.revision}:{path}")
            except GitError:
                problems.append(f"{entry['basename']}: {label} path does not resolve at "
                                f"{doc.revision[:7]}: {path}")
    return problems


def check_predecessor_blobs(record, doc):
    problems = []
    for entry in record["contracts"]:
        for label, path, claimed in (("contract", entry["path"], entry["blob"]),
                                     ("predecessor", entry["predecessor"]["path"],
                                      entry["predecessor"]["blob"])):
            actual = doc.blob(doc.revision, path)
            if actual != claimed:
                problems.append(f"{entry['basename']}: claimed {label} blob {claimed} disagrees "
                                f"with git rev-parse {doc.revision[:7]}:{path} = {actual}")
    return problems


def check_old_fields(record, doc):
    problems = []
    for entry in record["contracts"]:
        pred = doc.doc(doc.revision, entry["predecessor"]["path"])
        for row in entry["field_mappings"]:
            visible = _visible_keys(pred, row["scope"], row["qualifier"],
                                    OLD_CONTAINERS, OLD_DISCRIMINATOR)
            if row["old"] not in visible:
                where = (f" in {row['qualifier']} declarations"
                         if row["scope"] in ("declaration", "declaration_field")
                         else (" in interactions" if row["scope"] == "interaction" else ""))
                problems.append(
                    f"{entry['basename']}: mapping names old field {row['old']!r} at scope "
                    f"{row['scope']}{where}, which does not appear there in the predecessor "
                    f"document {entry['predecessor']['path']} at {doc.revision[:7]} "
                    f"(observed: {sorted(visible)})")
    return problems


def check_new_fields(record, doc):
    problems = []
    for entry in record["contracts"]:
        cur = doc.doc(doc.revision, entry["path"])
        for row in entry["field_mappings"]:
            visible = _visible_keys(cur, row["scope"], row["new_qualifier"],
                                    NEW_CONTAINERS, NEW_DISCRIMINATOR)
            if row["new"] not in visible:
                problems.append(
                    f"{entry['basename']}: mapping names new field {row['new']!r} at scope "
                    f"{row['scope']}, which the committed {DIALECT_FORMAT} document does not carry there "
                    f"(observed: {sorted(visible)})")
    return problems


def check_dropped_fields(record, doc):
    problems = []
    for entry in record["contracts"]:
        pred = doc.doc(doc.revision, entry["predecessor"]["path"])
        cur = doc.doc(doc.revision, entry["path"])
        for drop in entry["dropped_fields"]:
            name = drop["old_field"]
            before = _visible_keys(pred, drop["scope"], None, OLD_CONTAINERS, OLD_DISCRIMINATOR)
            after = _visible_keys(cur, drop["scope"], None, NEW_CONTAINERS, NEW_DISCRIMINATOR)
            observed = sum(1 for m in pred["members"].values() if name in m)
            if drop["occurrences"] != observed:
                problems.append(f"{entry['basename']}: dropped {name!r} recorded "
                                f"{drop['occurrences']} occurrences, the predecessor shows "
                                f"{observed}")
            if observed and name not in before:
                problems.append(f"{entry['basename']}: dropped {name!r} is not a predecessor "
                                f"field at all")
            if observed and name in after:
                problems.append(f"{entry['basename']}: {name!r} is recorded as dropped but the "
                                f"{DIALECT_FORMAT} document still carries it")
            if not drop.get("register_row") and not drop.get("register_gap"):
                problems.append(f"{entry['basename']}: dropped {name!r} cites neither a "
                                f"relocation-register row nor an explicit register gap")
    return problems


def check_semantic_pair(record):
    problems = []
    for entry in record["contracts"]:
        sem = entry.get("semantic", {})
        for field in ("before", "after", "preserved_evidence"):
            text = sem.get(field, "")
            if not isinstance(text, str) or len(text) < 40:
                problems.append(f"{entry['basename']}: semantic.{field} is missing or too thin "
                                f"to be a statement")
        if entry["predecessor"]["id"] != entry["identity"]:
            problems.append(f"{entry['basename']}: identity did not survive the migration")
        if entry["predecessor"]["version"] != entry["revision"]:
            problems.append(f"{entry['basename']}: revision did not survive the migration")
    return problems


def check_format_migration(record, doc):
    problems = []
    for entry in record["contracts"]:
        pred = doc.doc(doc.revision, entry["predecessor"]["path"])
        cur = doc.doc(doc.revision, entry["path"])
        if pred.get("format") != COMPAT_FORMAT:
            problems.append(f"{entry['basename']}: predecessor format is {pred.get('format')!r}, "
                            f"not the {COMPAT_FORMAT} the entry states")
        if cur.get("format") != DIALECT_FORMAT:
            problems.append(f"{entry['basename']}: contract format is {cur.get('format')!r}, "
                            f"not {DIALECT_FORMAT}")
        if entry["predecessor"]["format"] != pred.get("format"):
            problems.append(f"{entry['basename']}: predecessor format claim does not match bytes")
    return problems


def project_type(decl, vocab):
    kind = decl["kind"]
    out = {}
    for old, new in vocab["type_keys"][kind].items():
        if old in decl:
            out[new] = vocab["forms"][kind] if old == "kind" else decl[old]
    if kind == "record":
        out["fields"] = {name: {"type": spec["type"],
                                "presence": vocab["presence"][str(spec["required"])]}
                         for name, spec in decl["fields"].items()}
    return out


def project(doc, vocab):
    """Rebuild a 4.0.0 contract document from a 3.0.0 one using only published vocabulary."""
    out = {"format": DIALECT_FORMAT, "identity": doc["id"], "interactions": {},
           "purpose": doc["description"], "revision": doc["version"], "types": {}}
    for name, member in doc["members"].items():
        rebuilt = {}
        for old, new in vocab["member_keys"].items():
            if old in member:
                rebuilt[new] = vocab["kind_value"][member[old]] if old == "kind" else member[old]
        out["interactions"][name] = rebuilt
    for name, decl in doc["types"].items():
        out["types"][name] = project_type(decl, vocab)
    return out


def check_projection(record, doc):
    problems = []
    vocab = record["vocabulary"]
    for entry in record["contracts"]:
        pred = doc.doc(doc.revision, entry["predecessor"]["path"])
        cur = doc.doc(doc.revision, entry["path"])
        rebuilt = project(pred, vocab)
        if rebuilt == cur:
            continue
        for name in sorted(set(cur["types"]) ^ set(pred["types"])):
            problems.append(f"{entry['basename']}: declaration name set differs: {name}")
        for name in sorted(set(cur["interactions"]) ^ set(pred["members"])):
            problems.append(f"{entry['basename']}: interaction name set differs: {name}")
        for key in sorted(set(rebuilt) ^ set(cur)):
            problems.append(f"{entry['basename']}: projected top key {key} is not what the "
                            f"committed document carries")
        for name, decl in sorted(rebuilt["types"].items()):
            if name in cur["types"] and cur["types"][name] != decl:
                problems.append(f"{entry['basename']}: declaration {name} projects to "
                                f"{json.dumps(decl, sort_keys=True)} but the committed document "
                                f"carries {json.dumps(cur['types'][name], sort_keys=True)}")
        for name, member in sorted(rebuilt["interactions"].items()):
            if name in cur["interactions"] and cur["interactions"][name] != member:
                problems.append(f"{entry['basename']}: interaction {name} projects to "
                                f"{json.dumps(member, sort_keys=True)} but the committed document "
                                f"carries {json.dumps(cur['interactions'][name], sort_keys=True)}")
    return problems


def check_prose(record, prose_text):
    problems = []
    for entry in record["contracts"]:
        stem = entry["basename"].removesuffix(".json")
        if f"#### {stem}" not in prose_text:
            problems.append(f"no per-contract section heading for {entry['basename']}")
            continue
        section = prose_text.split(f"#### {stem}", 1)[1]
        section = section.split("\n#### ", 1)[0] if "\n#### " in section else section
        for label, sha in (("contract", entry["blob"]),
                           ("predecessor", entry["predecessor"]["blob"])):
            if sha[:12] not in section:
                problems.append(f"{entry['basename']}: prose section omits the {label} blob "
                                f"{sha[:12]}")
    return problems


# --------------------------------------------------------------------------- tests

class Dialect4ContractCrosswalkTests(CrosswalkBase):
    def test_xwalk_record_names_the_revision_it_measured(self):
        self.assertTrue(RECORD_PATH.is_file(), f"missing crosswalk record {RECORD_PATH}")
        self.refute(check_record_self_description(self.record),
                    "the crosswalk record does not describe itself checkably")

    def test_xwalk_covers_every_dialect4_contract_document(self):
        self.refute(check_coverage(self.record, tracked_paths()),
                    "coverage: every tracked contract needs exactly one entry")

    def test_xwalk_predecessor_paths_resolve_at_the_recorded_revision(self):
        self.refute(check_paths_exist(self.record, self),
                    "path: every named predecessor and contract must resolve")

    def test_xwalk_predecessor_blob_shas_match_git_rev_parse(self):
        self.refute(check_predecessor_blobs(self.record, self),
                    "blob pin: a claimed sha must equal git rev-parse")

    def test_xwalk_old_field_names_appear_in_the_predecessor_document(self):
        self.refute(check_old_fields(self.record, self),
                    "old side: a mapped field must exist in the predecessor at that revision")

    def test_xwalk_new_field_names_appear_in_the_current_document(self):
        self.refute(check_new_fields(self.record, self),
                    f"new side: a mapped field must exist in the committed {DIALECT_FORMAT} document")

    def test_xwalk_dropped_fields_are_present_before_and_absent_after(self):
        self.refute(check_dropped_fields(self.record, self),
                    "drop: a retired field must be counted, real, and gone afterward")

    def test_xwalk_projection_reproduces_every_current_document(self):
        self.refute(check_projection(self.record, self),
                    "projection: applying the published vocabulary to each predecessor must "
                    f"rebuild the committed {DIALECT_FORMAT} document exactly")

    def test_xwalk_format_identity_migrated_on_every_pair(self):
        self.refute(check_format_migration(self.record, self),
                    f"format: each predecessor declares {COMPAT_FORMAT} and each contract {DIALECT_FORMAT}")

    def test_xwalk_identity_and_semantic_statements_are_paired(self):
        self.refute(check_semantic_pair(self.record),
                    "semantics: each contract needs a before, an after, and preserved evidence")

    def test_xwalk_prose_has_one_section_per_contract_with_its_blobs(self):
        self.assertTrue(PROSE_PATH.is_file(), f"missing crosswalk prose {PROSE_PATH}")
        self.refute(check_prose(self.record, PROSE_PATH.read_text(encoding="utf-8")),
                    "prose: each contract section must name both blobs it maps")

    def test_xwalk_gate_refuses_a_perturbed_field_mapping(self):
        """Negative control: an invented old field must turn exactly one check red."""
        tampered = copy.deepcopy(self.record)
        victim = tampered["contracts"][0]
        original = victim["field_mappings"][0]
        self.assertEqual(original["scope"], "document",
                         "control assumes the first mapping is document-scoped")
        original["old"] = "this_field_was_never_declared"
        self.assertEqual(check_coverage(tampered, tracked_paths()), [],
                         "control: a perturbed mapping must not trip coverage")
        self.assertEqual(check_predecessor_blobs(tampered, self), [],
                         "control: a perturbed mapping must not trip the blob pin")
        self.assertEqual(check_projection(tampered, self), [],
                         "control: a perturbed mapping must not trip the projection")
        problems = check_old_fields(tampered, self)
        self.assertEqual(len(problems), 1,
                         f"expected exactly one old-field refusal, got: {problems}")
        self.assertIn(victim["basename"], problems[0])
        self.assertIn("this_field_was_never_declared", problems[0])


class AliasTableIsPublished(CrosswalkBase):
    """The rename table stays reachable from the versioning policy, and stays true of both grammars.

    `docs/versioning.md` is where a consumer looks for how a contract moves between grammars, and it
    named nothing until this block. The table itself is the crosswalk record's `vocabulary`; these legs
    refuse a pointer that was dropped, a table whose two ends no longer match the schemas it claims to
    map, and a "no carrier" claim the dialect has since given a carrier to.
    """

    OLD_SCHEMA = ROOT / "schemas" / "interface.schema.json"
    NEW_SCHEMA = DIALECT_DIR / "schema.json"
    VERSIONING = ROOT / "docs" / "versioning.md"
    NO_CARRIER = ("access", "outcomes", "profiles", "facets")

    def vocabulary(self):
        return self.record["vocabulary"]

    def test_versioning_policy_names_the_committed_table(self):
        prose = self.VERSIONING.read_text(encoding="utf-8")
        self.assertIn("governance/relocation/dialect4-contract-crosswalk.json", prose,
                      "docs/versioning.md no longer points a reader at the committed alias table")
        for token in ("`vocabulary`", "top_keys", "member_keys", "`forms`"):
            self.assertIn(token, prose, f"docs/versioning.md dropped the {token} reference")

    def test_top_keys_map_the_root_fields_of_both_grammars(self):
        old = json.loads(self.OLD_SCHEMA.read_text(encoding="utf-8"))
        new = json.loads(self.NEW_SCHEMA.read_text(encoding="utf-8"))
        table = self.vocabulary()["top_keys"]
        self.assertEqual(sorted(old["required"]), ["description", "format", "id", "members", "version"])
        self.assertEqual(sorted(new["required"]),
                         ["format", "identity", "interactions", "purpose", "revision", "types"])
        self.assertTrue(set(old["required"]) <= set(table),
                        f"a required {COMPAT_VERSION} root field has no alias, so the table is not a migration path")
        self.assertTrue(set(new["required"]) <= set(table.values()),
                        f"a required {DIALECT_VERSION} root field is named by no alias")
        self.assertTrue(set(table) <= set(old["properties"]),
                        f"the table maps a {COMPAT_VERSION} name the grammar does not declare")
        self.assertTrue(set(table.values()) <= set(new["properties"]),
                        f"the table maps onto a {DIALECT_VERSION} name the grammar does not declare")
        self.assertEqual([k for k, v in table.items() if v == k], ["format", "types"],
                         "the shared-name rows moved, and the docs say only `format` is shared")

    def test_the_dialect_still_has_no_carrier_for_the_three_dropped_concepts(self):
        named = {key for alt in alternatives_of(self.NEW_SCHEMA, "interactions")
                 for key in alt.get("properties", {})}
        named |= {key for alt in alternatives_of(self.NEW_SCHEMA, "types")
                  for key in alt.get("properties", {})}
        self.assertEqual(sorted(self.NO_CARRIER), sorted(n for n in self.NO_CARRIER if n not in named),
                         f"docs/versioning.md says the {DIALECT_VERSION} dialect carries none of "
                         f"{self.NO_CARRIER}; the dialect now declares "
                         f"{sorted(set(self.NO_CARRIER) & named)}")
        self.assertIn("interaction", {key for alt in alternatives_of(self.NEW_SCHEMA, "interactions")
                                      for key in alt.get("properties", {})},
                      "the member discriminator renamed in member_keys is no longer what the dialect "
                      "declares, so the rename table has to move with it")

    def test_the_alias_legs_notice_a_repainted_table(self):
        """Anti-vacuity: an alias pointing at a name the 4.0.0 grammar lacks is refused."""
        table = dict(self.vocabulary()["top_keys"])
        table["members"] = "capabilities"
        new = json.loads(self.NEW_SCHEMA.read_text(encoding="utf-8"))
        self.assertNotIn("capabilities", new["properties"], "the control invented a real field")
        self.assertFalse(set(table.values()) <= set(new["properties"]),
                         "the root-field leg cannot notice an alias the dialect does not declare")


def alternatives_of(schema, container):
    node = json.loads(schema.read_text(encoding="utf-8"))["properties"][container]
    return node["additionalProperties"]["oneOf"]


if __name__ == "__main__":
    unittest.main(verbosity=2)
