"""The extension admission framework is exercised here against the bytes this tree actually carries.

Three claims are held, each by measurement rather than by restatement. First, the register
(``extensions/register.json``) loads under the closed field census, states the three fixed non-claims and
the outstanding-need vocabulary verbatim, and lists no admitted row: every verdict it carries is
re-derived from the pinned record bytes by ``oaif/extensions.py`` on each read, and the criteria document
it points at is re-hashed here too. Second, each record's verifiability is real: the pinned specification,
schema and vector artifacts are re-hashed, every declared rule is exercised through both an admitted
payload and a matched refusal by the pinned schema itself, and a provisional row's outstanding external
need is the reason it is not admitted. Third, the refusal paths fire: a record that names an executable,
a retrieval target or a grant it asserts is refused before its arithmetic is read, a state and basis that
disagree is refused, a version token that names a mood is refused, the refused illustration still refuses
exactly the codes the register lists, the refusal census is closed in both directions between module and
specification, and the checker module's own syntax tree carries no import, evaluation or call that would
let a document become an instruction.

Nothing here retrieves anything, runs a peer or asserts a review: a pass is a statement about the bytes
in this tree, not an approval, a qualification or an authorization.
"""
import ast
import copy
import re
import unittest
from pathlib import Path

from oaif import GRAMMAR_IDENTITY, __version__
from oaif import extensions as X
from oaif.contract import InvalidContract, ROOT, load

UNIT = "org.zarc_labs.oaif.ext.unit_registry"
DERIVED = "org.zarc_labs.oaif.ext.derived_unit_composition"
DIAG = "org.zarc_labs.oaif.ext.diagnostics_coding"
DELEGATE = "org.example.oaif.ext.validator_delegate"
VERSION = "1.0.0"
SPEC_DIR = ROOT / "specification"
VECTORS_DIR = ROOT / "extensions" / "vectors"
# The vocabularies specification/extensions.md section 4 mirrors, and the checker decides with. The drift
# gate below compares the two in both directions, so a value cannot arrive in one place and not the other.
MIRRORED_VOCABULARIES = (X.RECORD_STATES, X.ADMISSION_BASES, X.ADMISSION_SCOPES, X.NAMESPACE_POLICIES,
                         X.SEMANTIC_KINDS, X.DECIDABLE_BY, X.VALIDATION_MODES, X.COMPATIBILITY_RULES,
                         X.CORE_PRECEDENCE, X.EVIDENCE_KINDS, X.REDISTRIBUTION, X.EXPECTATIONS,
                         X.OUTSTANDING_NEEDS, X.CLAIMS_NEVER, X.FORBIDDEN_READINGS)
# The import roots and call shapes the module docstring says this checker does not hold: no dynamic
# import, no evaluation of source, no subprocess and no network read.
FORBIDDEN_IMPORT_ROOTS = {"subprocess", "socket", "importlib", "ctypes", "http", "urllib", "requests",
                          "runpy", "cgi", "telnetlib", "ftplib", "smtplib"}
FORBIDDEN_CALLS = {"eval", "exec", "compile", "__import__"}
FORBIDDEN_ATTRIBUTES = {"system", "popen", "spawnl", "execv", "execve"}

_REGISTER = None


def register():
    """The committed register, loaded once per process through the loader this suite gates."""
    global _REGISTER
    if _REGISTER is None:
        _REGISTER = X.load_register()
    return _REGISTER


def records_with(mutations):
    """The register's full read set with one record replaced by a mutated copy, keyed by identity."""
    found = dict(X.read_records(register()))
    for key, mutate in mutations.items():
        mutated = copy.deepcopy(found[(key, VERSION)])
        mutate(mutated)
        found[(key, VERSION)] = mutated
    return found


class pytest_raises:
    """Tiny context manager capturing the InvalidContract a refusal raises (unittest lacks one)."""

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is not InvalidContract:
            return False
        self.code = X.code_of(str(exc))
        self.message = str(exc)
        return True


def refused(call):
    """Assert ``call`` raises InvalidContract and return its refusal code."""
    ctx = pytest_raises()
    with ctx:
        call()
    if not isinstance(getattr(ctx, "code", None), str):
        raise AssertionError("the expected refusal did not fire")
    return ctx.code


class ExtensionRegister(unittest.TestCase):
    """The register census: what is listed, what it never claims, and what none of it can mean."""

    def test_register_loads_under_the_closed_field_census(self):
        document = register()
        self.assertEqual(tuple(sorted(document)), X.REGISTER_FIELDS,
                         "the register's field set drifted from the census the module declares")
        self.assertEqual(document["format"], X.REGISTER_FORMAT)
        for field, value in X.FIXED_CLAIMS.items():
            self.assertEqual(document[field], value,
                             f"{field} must state {value!r}; a register that asserts a grant is refused")
        self.assertEqual(document["independent_review"], "NOT_RECORDED")
        self.assertTrue(document["extensions"], "the register lists no extension identity")
        for row in document["extensions"]:
            self.assertEqual(tuple(sorted(row)), X.ENTRY_FIELDS)
            self.assertIn(row["state"], X.RECORD_STATES)
        self.assertTrue(document["declines"], "the declines census is empty")

    def test_register_lists_no_admitted_row_and_keeps_the_policy_blocked(self):
        document = register()
        states = {row["state"] for row in document["extensions"]}
        self.assertNotIn("ADMITTED", states,
                         "no row is admitted by this candidate; an ADMITTED row here would be a state "
                         "the evidence outside this tree does not carry")
        found = X.read_records(document)
        for row in document["extensions"]:
            record = found[(row["id"], row["version"])]
            if row["state"] == "PROVISIONAL":
                self.assertTrue(record["admission"]["outstanding"],
                                f"{row['id']} is provisional with no outstanding need named")
            if row["state"] == "REJECTED":
                self.assertTrue(row["refusals"], f"{row['id']} is refused with no codes listed")
        unsupported = document["unsupported"]
        self.assertEqual(unsupported["mandatory"], "BLOCKED")
        self.assertEqual(unsupported["code"], X.CONTRACT_REFUSAL)
        self.assertEqual(unsupported["informational"], "PRESERVED")
        self.assertEqual(sorted(unsupported["never_read_as"]), sorted(X.FORBIDDEN_READINGS))
        census = X.summary(document)
        self.assertEqual(census["states"]["ADMITTED"], 0)
        self.assertEqual(census["listed"], len(document["extensions"]))
        self.assertEqual(census["mandatory_semantics_are_never"], sorted(X.FORBIDDEN_READINGS))

    def test_criteria_pin_verifies_against_the_specification_bytes(self):
        document = register()
        pin = document["criteria"]
        self.assertEqual(pin["path"], X.CRITERIA_PATH)
        self.assertEqual(pin["uri"], X.ARTIFACT_URI_PREFIX + X.CRITERIA_PATH)
        self.assertEqual(pin["version"], GRAMMAR_IDENTITY,
                         "the criteria must be pinned to the grammar this build declares")
        measured = X.criteria_identity(pin, "tests/test_extensions.py")
        self.assertEqual(measured["sha256"], pin["sha256"])
        tampered = copy.deepcopy(pin)
        tampered["sha256"] = "0" * 64
        self.assertEqual(refused(lambda: X.criteria_identity(tampered, "tests/test_extensions.py")),
                         "DIGEST_DISAGREES")

    def test_closed_vocabularies_are_mirrored_in_both_directions(self):
        """The specification's vocabulary table and the module's tuples cannot drift apart.

        ``specification/extensions.md`` section 4 mirrors every closed vocabulary the checker decides
        with; the record schema deliberately does not enum-close them, so this comparison is the gate
        that keeps the two places saying one thing. A value in the module that the table does not list,
        and a value the table lists that no module vocabulary declares, are both defects.
        """
        text = (SPEC_DIR / "extensions.md").read_text(encoding="utf-8")
        section = text.split("## 4. Closed vocabularies", 1)[1].split("## 5.", 1)[0]
        declared = set()
        for line in section.splitlines():
            if not line.startswith("|"):
                continue
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) < 2 or cells[0] in ("Vocabulary", "---"):
                continue
            declared.update(re.findall(r"`([A-Z][A-Z_0-9]*)`", cells[1]))
        union = set().union(*(set(vocabulary) for vocabulary in MIRRORED_VOCABULARIES))
        self.assertEqual(declared - union, set(),
                         "the specification's vocabulary table names a value no module vocabulary declares")
        self.assertEqual(union - declared, set(),
                         "the module declares a vocabulary value the specification's table does not mirror")

    def test_namespace_census_matches_the_records_it_owns(self):
        document = register()
        declared = {entry["prefix"]: entry for entry in document["namespaces"]}
        grammar = X.extension_key_grammar()
        for row in document["extensions"]:
            with self.subTest(extension=row["id"]):
                self.assertTrue(grammar.match(row["id"]),
                                "a listed key is outside the grammar the published interface schema declares")
                record = X.read_record(row)
                prefix = record["namespace"]["prefix"]
                self.assertIn(prefix, declared, "the record sits under no declared namespace")
                self.assertEqual(record["namespace"]["owner"], declared[prefix]["owner"],
                                 "the record restates an owner the register does not declare")
                self.assertIn(row["state"], X.POLICY_STATES[declared[prefix]["policy"]],
                              "the record's state is one the claiming namespace's policy does not permit")


class ExtensionRecords(unittest.TestCase):
    """Each record is re-derived from the bytes on disk, not taken on trust."""

    def test_unit_registry_record_verifies_every_pinned_artifact(self):
        document = register()
        record = X.read_record(X.record_row(document, UNIT))
        self.assertEqual(record["format"], X.RECORD_FORMAT)
        self.assertEqual(tuple(sorted(record)), X.RECORD_FIELDS)
        for field in ("specification", "schema"):
            measured = X.pin_verified(record[field], "tests/test_extensions.py", field)
            self.assertEqual(measured["sha256"], record[field]["sha256"])
        decision = X.admit(document, UNIT)
        self.assertEqual(decision["mechanical_admission"], "PROVISIONAL")
        self.assertEqual(decision["basis"], "EXTERNAL_NEED_OUTSTANDING")
        self.assertEqual(decision["scope"], "SEMANTICS_ONLY")
        self.assertEqual(decision["obligation_change"], "NONE")
        self.assertEqual(decision["qualification"], X.FIXED_CLAIMS["qualification"])
        self.assertEqual(decision["authorization"], X.FIXED_CLAIMS["authorization"])
        self.assertTrue(set(X.REQUIRED_CLAIMS) <= set(decision["not_a_claim_about"]))
        self.assertIn("RIGHTS_EDITION_PROVENANCE", decision["outstanding"])
        self.assertIn("INDEPENDENT_REVIEW", decision["outstanding"])
        # ``pin_for`` is the only route by which a contract may declare an extension satisfied, and this
        # candidate admits no row: its whole reachable behaviour here is the refusal, so the refusal is
        # asserted rather than inferred from the register's state. An identity the register does not list
        # refuses differently, which is what keeps a typo from reading as an unadmitted extension.
        self.assertEqual(refused(lambda: X.pin_for(document, UNIT)), "STATE_NOT_ADMITTED")
        self.assertEqual(refused(lambda: X.pin_for(document, UNIT.replace(".unit_registry", ".absent"))),
                         "UNLISTED_EXTENSION")

    def test_derived_record_exercises_each_rule_in_both_directions(self):
        document = register()
        record = X.read_record(X.record_row(document, DERIVED))
        vectors = load(VECTORS_DIR / f"{DERIVED}.json")
        schemas = X.framework_schemas()
        schema_document = X.extension_schema(record)
        surface = X.schema_surface(list(schemas) + [(Path(record["schema"]["path"]).name, schema_document)])
        declared = {rule["id"] for rule in record["semantics"]["rules"]}
        exercised = {"ADMIT_PAYLOAD": set(), "REFUSE_PAYLOAD": set()}
        self.assertTrue(vectors["cases"])
        for case in vectors["cases"]:
            with self.subTest(case=case["id"]):
                accepts = X.payload_accepts(schema_document, case["payload"], surface)
                self.assertEqual(accepts, case["expect"] == "ADMIT_PAYLOAD",
                                 "the pinned schema's verdict and the vector's declared expectation "
                                 "are not one verdict")
                self.assertTrue(set(case["rules"]) <= declared)
                exercised[case["expect"]].update(case["rules"])
        for rule in sorted(declared):
            self.assertIn(rule, exercised["ADMIT_PAYLOAD"], f"rule {rule} has no admitted payload")
            self.assertIn(rule, exercised["REFUSE_PAYLOAD"], f"rule {rule} has no matched near-miss")

    def test_diagnostics_record_keeps_the_rights_need_outstanding(self):
        document = register()
        record = X.read_record(X.record_row(document, DIAG))
        self.assertEqual(record["rights"]["redistribution"], "EXTERNAL_SOURCE_UNVERIFIED")
        self.assertIn("RIGHTS_EDITION_PROVENANCE", record["admission"]["outstanding"])
        self.assertEqual(X.diagnose(document, DIAG), (),
                         "the committed record refuses nothing; its need is recorded, not fired")
        def strip_need(mutated):
            mutated["admission"]["outstanding"] = [
                need for need in mutated["admission"]["outstanding"] if need != "RIGHTS_EDITION_PROVENANCE"]
        codes = X.diagnose(document, DIAG, records=records_with({DIAG: strip_need}))
        self.assertEqual(codes, ("RIGHTS_UNNAMED",),
                         "an unverified external source without its outstanding need must be refused, "
                         "because copying a table into this tree does not clear its rights")

    def test_verify_all_rederives_every_verdict_from_the_pinned_bytes(self):
        document = register()
        report = X.verify_all(document)
        self.assertEqual(report["register"], X.ARTIFACT_URI_PREFIX + "extensions/register.json")
        for row in document["extensions"]:
            identity = f"{row['id']}/{row['version']}"
            with self.subTest(extension=identity):
                decision = report["extensions"][identity]
                if row["state"] == "REJECTED":
                    self.assertEqual(decision["mechanical_admission"], "REJECTED")
                    self.assertEqual(decision["refusals"], list(row["refusals"]))
                else:
                    self.assertEqual(decision["mechanical_admission"], row["state"])
                    self.assertEqual(decision["obligation_change"], "NONE")
                    self.assertEqual(decision["independent_review"], "NOT_RECORDED")
        self.assertEqual(report["approval"], X.FIXED_CLAIMS["approval"])
        self.assertEqual(report["qualification"], X.FIXED_CLAIMS["qualification"])
        self.assertEqual(report["authorization"], X.FIXED_CLAIMS["authorization"])
        self.assertTrue(report["declines"])


class ExtensionRefusals(unittest.TestCase):
    """The refusal paths, exercised rather than described."""

    def test_refused_record_still_refuses_as_the_register_lists(self):
        document = register()
        row = X.record_row(document, DELEGATE)
        self.assertIsNotNone(row, "the refused illustration is not listed")
        derived = X.diagnose(document, DELEGATE)
        self.assertEqual(derived, tuple(row["refusals"]),
                         "the illustration no longer refuses as the register records")
        self.assertIn("EXECUTABLE_REFERENCE", derived,
                      "the illustration names a validator program, so the executable refusal must fire")
        self.assertEqual(refused(lambda: X.admit(document, DELEGATE)), "RECORD_REFUSED")

    def test_hazard_scan_refuses_a_record_that_names_an_executable(self):
        self.assertEqual(refused(lambda: X.scan_hazards({"note": "read https://example.org/spec"}, "probe")),
                         "REMOTE_RETRIEVAL")
        self.assertEqual(refused(lambda: X.scan_hazards({"entrypoint": "helper"}, "probe")),
                         "EXECUTABLE_REFERENCE")
        self.assertEqual(refused(lambda: X.scan_hazards({"note": "run oaif/helper.py"}, "probe")),
                         "EXECUTABLE_REFERENCE")
        self.assertEqual(refused(lambda: X.scan_hazards({"approval": "APPROVED"}, "probe")), "GRANT_CLAIM")
        X.scan_hazards({"pointer": "tests/test_extensions.py::test_refusal_census_is_closed_in_both_directions"},
                       "probe")  # the one .py shape the scan admits: a pointer to a test that exists

    def test_admission_base_pairing_is_refused_when_state_and_basis_disagree(self):
        document = register()
        def wrong_basis(mutated):
            mutated["admission"]["basis"] = "CRITERIA_SATISFIED"
        self.assertIn("STATE_DISAGREES",
                      X.diagnose(document, UNIT, records=records_with({UNIT: wrong_basis})),
                      "a basis that does not pair with the declared state is a refusal")
        def admitted_with_need(mutated):
            mutated["admission"]["state"] = "ADMITTED"
            mutated["admission"]["basis"] = "CRITERIA_SATISFIED"
        self.assertIn("STATE_DISAGREES",
                      X.diagnose(document, UNIT, records=records_with({UNIT: admitted_with_need})),
                      "an admitted record carrying an outstanding need contradicts its own state")

    def test_version_tokens_that_name_a_mood_are_refused(self):
        for token in sorted(X.SOFT_VERSIONS):
            with self.subTest(token=token):
                self.assertEqual(refused(lambda: X.version_parts(token, "probe")), "VERSION_IMPRECISE")
        major, minor = (int(part) for part in __version__.split(".")[:2])
        self.assertEqual(X.version_parts(__version__, "probe"), (major, minor))
        self.assertEqual(X.version_parts("3.1", "probe"), (3, 1))

    def test_refusal_census_is_closed_in_both_directions(self):
        text = (SPEC_DIR / "extensions.md").read_text(encoding="utf-8")
        section = text.split("## 7. Refusal census", 1)[1].split("## 8.", 1)[0]
        documented = set(re.findall(r"^\| `([A-Z_]+)` \|", section, re.M))
        self.assertEqual(documented - set(X.REFUSALS), set(),
                         "the specification documents a refusal the module cannot raise")
        self.assertEqual(set(X.REFUSALS) - documented, set(),
                         "the module can raise a refusal the specification does not document")
        self.assertNotIn(X.CONTRACT_REFUSAL, documented,
                         "the contract-level refusal is documented as outside the record census")
        for decline in register()["declines"]:
            for code in decline["codes"]:
                self.assertIn(code, X.REFUSALS, f"a declines row names undeclared refusal {code}")

    def test_the_checker_module_executes_nothing_it_reads(self):
        """The structural claim, gated against the module's own syntax tree.

        ``specification/extensions.md`` section 6 says nothing in the module imports, evaluates, compiles,
        runs, retrieves or registers anything a document names. A sentence cannot gate that, so the tree is:
        no forbidden import root, no eval/exec/compile/__import__ call, no process-spawning attribute.
        """
        source = (ROOT / "oaif" / "extensions.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotIn(alias.name.split(".")[0], FORBIDDEN_IMPORT_ROOTS,
                                     f"line {node.lineno}: the module imports {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                root = (node.module or "").split(".")[0]
                self.assertNotIn(root, FORBIDDEN_IMPORT_ROOTS,
                                 f"line {node.lineno}: the module imports from {node.module}")
            elif isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Name):
                    self.assertNotIn(func.id, FORBIDDEN_CALLS, f"line {node.lineno}: {func.id}() call")
                elif isinstance(func, ast.Attribute):
                    self.assertNotIn(func.attr, FORBIDDEN_ATTRIBUTES,
                                     f"line {node.lineno}: .{func.attr} attribute")


if __name__ == "__main__":
    unittest.main()
