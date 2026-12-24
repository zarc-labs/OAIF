"""Gate the research registers against the sources they claim to cover.

The research directory publishes de-facto registers: every row of
``coverage-obligations.csv`` names requirement IDs, and every component of
``third-party-inventory.cdx.json`` names a pinned third-party dependency. Before these gates
both columns resolved to nothing in the tree and no test read either file, so they could drift
silently while still looking like traceability or like a dependency inventory. This suite makes
both links mechanical: a cited ID must exist, a declared pin must be listed and a listed
component must be declared, and the counts each directory's own README publishes must match.

It asserts resolvability and coverage only. It does not claim any obligation row is satisfied,
mapped correctly in substance, approved or verified; it does not clear a single dependency for
use; and it requires the inventory to say out loud which upstreams named no license terms. The
READMEs keep those disclosures present.
"""
import csv
import json
import re
import unittest

from oaif.contract import ROOT

RESEARCH = ROOT / "research" / "global-sdv-coverage-2026-12-18"
CSV_PATH = RESEARCH / "coverage-obligations.csv"
README_PATH = RESEARCH / "README.md"
REQUIREMENTS_PATH = ROOT / "specification" / "requirements.md"

# The sentinel the register uses for a row the current requirement set has no
# counterpart for. Unmapped is a stated outcome, not a gap hidden behind a blank.
UNMAPPED = "UNMAPPED"
COLUMN = "related_candidate_requirements"
ID_FIELD = re.compile(r"^OAIF2-\d{3}$")

# The third-party inventory (OAIF-QA-036, inventory half). Its authoritative source is the
# pair of requirement files, so coverage is checkable from committed bytes alone: no network,
# no PyPI snapshot, no installed distribution.
INVENTORY = (ROOT / "research" / "third-party-inventory-2026-12-20"
             / "third-party-inventory.cdx.json")
INVENTORY_README = INVENTORY.parent / "README.md"
PIN_FILES = ("requirements.txt", "requirements-verification.txt")
PIN_LINE = re.compile(r"\A([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s;#]+)\Z")
# Every row of the inventory must carry this. A pass here means no rights disposition was
# recorded; it can never mean one was cleared.
NO_RIGHTS = "NOT_RECORDED"
NO_RIGHTS_KEY = "oaif:inventory:rights-status"
TERMS_DESIGNATED = "DESIGNATION-RECORDED"
# Which CycloneDX scope each install path earns, and the file that earns it.
SCOPES = {"requirements.txt": "required", "requirements-verification.txt": "excluded"}
# The file the published CLI installs from. Its rows are gated harder than the test-time set.
SHIPPED_PIN_FILE = "requirements.txt"
# The three spellings this tree and CycloneDX use for "no identifier was recorded".
UNRECORDED_IDENTIFIERS = ("NOASSERTION", NO_RIGHTS, "")


def _rows():
    with CSV_PATH.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _register_ids():
    """Every requirement ID the current register actually defines."""
    text = REQUIREMENTS_PATH.read_text(encoding="utf-8")
    return set(re.findall(r"\bOAIF2-\d{3}\b", text))


def _normalized(name: str) -> str:
    """PEP 503 normalisation, which is the key the index and the inventory both use."""
    return re.sub("[-_.]+", "-", name).lower()


def _declared_pins():
    """Every install path's pin set, plus the non-pin lines that had to be skipped.

    The second half is the point of returning it: ``requirements-verification.txt`` carries an
    ``-r requirements.txt`` include, and an include line counted as a dependency overstates
    coverage by one. A skipped line that is neither a comment nor an option is a pin this
    parser failed to see, so the caller must be able to say what every skipped line was.
    """
    declared: dict[str, dict[tuple[str, str], int]] = {}
    options: dict[str, list[str]] = {}
    for rel in PIN_FILES:
        path = ROOT / rel
        pins: dict[tuple[str, str], int] = {}
        skipped: list[str] = []
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            text = line.strip()
            if not text or text.startswith("#"):
                continue
            match = PIN_LINE.match(text)
            if match is None:
                skipped.append(text)
                continue
            key = (_normalized(match.group(1)), match.group(2))
            if key in pins:
                skipped.append(f"duplicate pin {text} at line {number}")
                continue
            pins[key] = number
        declared[rel] = pins
        options[rel] = skipped
    return declared, options


def _properties(component: dict) -> dict[str, str]:
    return {item["name"]: item["value"] for item in component.get("properties", [])}


def _designation(component: dict) -> str | None:
    """The license identifier one inventory row names, or ``None`` when it names none.

    CycloneDX writes an unknown either as the ``NOASSERTION`` expression or as a licence name, and
    this repository's own rows use ``NOT_RECORDED`` for the same state; all three read as no
    identifier, so a row cannot pass the shipped-CLI gate by spelling its gap differently.
    """
    for entry in component.get("licenses") or []:
        value = entry.get("expression") or (entry.get("license") or {}).get("name")
        if value and value not in UNRECORDED_IDENTIFIERS:
            return value
    return None


def _readme_figures():
    """The counts and unresolved names this directory's README publishes."""
    text = " ".join(INVENTORY_README.read_text(encoding="utf-8").split())
    claim = re.search(
        r"The inventory carries \*\*(\d+)\*\* components \(\*\*(\d+)\*\* from `requirements\.txt`, "
        r"\*\*(\d+)\*\* from `requirements-verification\.txt`\); \*\*(\d+)\*\* name an upstream "
        r"license designation, \*\*(\d+)\*\* do not \(([A-Za-z0-9.,\s*`-]+)\)\.", text)
    if claim is None:
        return None
    names = tuple(sorted(re.findall(r"`([A-Za-z0-9._-]+)`", claim.group(6))))
    return [int(claim.group(i)) for i in range(1, 6)], names


class ResearchCoverageRegister(unittest.TestCase):
    def test_obligation_row_count_matches_the_readme_claim(self):
        """The README publishes exact counts for this file; the file must agree."""
        rows = _rows()
        readme = README_PATH.read_text(encoding="utf-8")
        claim = re.search(
            r"contains (\d+) review proposals \((\d+) NEW, (\d+) EXTEND, (\d+) MAP, "
            r"(\d+) RECONCILE; (\d+) P0\)", readme)
        self.assertIsNotNone(claim, "the README no longer states the row counts this gate checks")
        total, new, extend, map_, reconcile, p0 = (int(g) for g in claim.groups())
        self.assertEqual(len(rows), total, "row count moved away from the README's claim")
        dispositions = {}
        for row in rows:
            dispositions[row["proposed_disposition"]] = \
                dispositions.get(row["proposed_disposition"], 0) + 1
        self.assertEqual(dispositions.get("NEW", 0), new)
        self.assertEqual(dispositions.get("EXTEND", 0), extend)
        self.assertEqual(dispositions.get("MAP", 0), map_)
        self.assertEqual(dispositions.get("RECONCILE", 0), reconcile)
        self.assertEqual(sum(dispositions.values()), total,
                         "a row carries a disposition the README does not enumerate")
        self.assertEqual(sum(1 for r in rows if r["priority"] == "P0"), p0)
        stated = re.search(r"the explicit `UNMAPPED` sentinel where the current register carries "
                           r"no counterpart row \((\d+) of \d+\)", readme)
        self.assertIsNotNone(stated, "the README stopped stating how many rows are unmapped")
        self.assertEqual(sum(1 for r in rows if r[COLUMN].strip() == UNMAPPED), int(stated.group(1)))

    def test_every_requirement_link_resolves_or_is_unmapped(self):
        """No row may cite an identifier the source set does not define, in either register.

        The same rule governs the two registers this directory publishes. A clause row may name
        only an ID `specification/requirements.md` defines. A dependency component may name only a
        pin the requirement files declare -- and every pin must be named, so an omission surfaces
        as a failure rather than as a shorter document. Where the source says nothing, the row must
        carry the sentinel rather than a blank or an inference.
        """
        ids = _register_ids()
        self.assertGreater(len(ids), 60, "the requirement register did not load as expected")
        unmapped = 0
        for row in _rows():
            with self.subTest(row=row["id"]):
                value = row[COLUMN].strip()
                self.assertTrue(value, "an empty link reads as traceability without naming anything")
                for token in value.split(";"):
                    token = token.strip()
                    if token == UNMAPPED:
                        continue
                    self.assertRegex(token, ID_FIELD)
                    self.assertIn(token, ids,
                                  f"{row['id']} cites {token}, which requirements.md does not define")
                    self.assertNotIn("OAIF-REQ-", token)
            if row[COLUMN].strip() == UNMAPPED:
                unmapped += 1
        self.assertGreater(unmapped, 0,
                           "every row mapped: an absent counterpart is now being hidden")

        # ---- the third-party inventory: exact coverage of the declared pin set ----
        declared, skipped = _declared_pins()
        for rel in PIN_FILES:
            self.assertEqual([line for line in skipped[rel] if not line.startswith("-r ")], [],
                             f"{rel} holds a non-comment line that is neither a name==version pin "
                             "nor an include option; the pin census cannot be trusted")
        pins = {key: rel for rel, rows in declared.items() for key in rows}

        self.assertTrue(INVENTORY.is_file(), f"the committed inventory is missing: {INVENTORY}")
        bom = json.loads(INVENTORY.read_text(encoding="utf-8"))
        self.assertEqual(bom.get("bomFormat"), "CycloneDX")
        self.assertEqual(bom.get("version"), 1)
        # An empty dependency graph would assert "these dependencies have no dependencies",
        # which this repository never measured. Absence is the honest encoding.
        self.assertNotIn("dependencies", bom,
                         "a dependency graph key appeared in a document that resolves nothing")
        components = bom["components"]
        self.assertTrue(components, "an empty component list would pass coverage vacuously")

        listed: dict[tuple[str, str], dict] = {}
        for component in components:
            props = _properties(component)
            key = (props.get("oaif:pin:normalized-name"), component.get("version"))
            self.assertNotIn(key, listed, f"{key[0]}=={key[1]} is listed twice")
            listed[key] = component
        # Both directions of the set difference, named rather than counted: a pin that quietly
        # dropped out of the inventory is the failure mode this whole record exists to prevent.
        self.assertEqual(sorted(f"{n}=={v}" for n, v in set(pins) - set(listed)), [],
                         "declared pins missing from the inventory")
        self.assertEqual(sorted(f"{n}=={v}" for n, v in set(listed) - set(pins)), [],
                         "inventory components that no requirement file declares")
        self.assertEqual(len(components), len(pins), "the component count moved off the pin count")

        meta = _properties({"properties": bom["metadata"]["properties"]})
        self.assertEqual(meta["oaif:inventory:component-count"], str(len(components)))
        for rel in PIN_FILES:
            self.assertEqual(meta[f"oaif:pin:{rel}"], str(len(declared[rel])),
                             f"the inventory miscounts the pins {rel} declares")
            self.assertEqual(sum(1 for c in listed.values()
                                 if _properties(c)["oaif:pin:source"] == rel),
                             len(declared[rel]))
        # One snapshot record per component, plus the unversioned latest aliases that are not
        # dependencies. The arithmetic is checkable from the document itself.
        fingerprinted = int(meta["oaif:snapshot:fingerprinted-records"])
        self.assertEqual(fingerprinted, len(components),
                         "a component was inventoried with no snapshot record behind it")
        self.assertEqual(int(meta["oaif:snapshot:record-count"]),
                         fingerprinted + int(meta["oaif:snapshot:alias-records"]),
                         "the snapshot census does not account for every record file")

        unresolved = []
        for key, component in sorted(listed.items()):
            name, version = key
            with self.subTest(component=name):
                props = _properties(component)
                # Every row is scoped, and scoped to the file that actually declares it.
                source = props["oaif:pin:source"]
                self.assertIn(source, PIN_FILES, f"{name} claims an unknown pin file {source!r}")
                self.assertEqual(component["scope"], SCOPES[source],
                                 f"{name} in {source} carries a scope its install path does not earn")
                line = int(props["oaif:pin:line"])
                text = (ROOT / source).read_text(encoding="utf-8").splitlines()[line - 1].strip()
                self.assertEqual(text, f"{component['name']}=={version}",
                                 f"{name} cites {source}:{line}, which no longer says that")
                self.assertEqual(props["oaif:pin:normalized-name"], name)
                self.assertEqual(component["purl"], f"pkg:pypi/{name}@{version}")
                # No row may state, imply or forward a rights determination.
                self.assertEqual(props[NO_RIGHTS_KEY], NO_RIGHTS,
                                 f"{name} carries a rights disposition, which is the owner's to record")
                # The license entry is the recorded value or nothing; never a paraphrase.
                raw = props["oaif:pypi:license-raw"]
                self.assertEqual(len(component["licenses"]), 1, f"{name} lists several license choices")
                entry = component["licenses"][0]
                if raw == NO_RIGHTS:
                    self.assertEqual(entry, {"license": {"name": NO_RIGHTS}},
                                     f"{name} claims license terms while recording none")
                    self.assertNotEqual(props["oaif:pypi:license-terms-status"], TERMS_DESIGNATED)
                    unresolved.append(name)
                else:
                    self.assertEqual(props["oaif:pypi:license-terms-status"], TERMS_DESIGNATED)
                    if "expression" in entry:
                        self.assertEqual(entry["expression"], raw,
                                         f"{name}: the expression is not the recorded designation")
                        self.assertEqual(props["oaif:pypi:license-signal"], "license-expression")
                    else:
                        license_ = entry["license"]
                        self.assertEqual(license_["name"], raw,
                                         f"{name}: the license name is not the recorded designation")
                        self.assertEqual(license_.get("acknowledgement"), "declared",
                                         f"{name}: a copied designation lost its declared marker")
        # The gap is stated, counted and named -- in the document and in the README, both ways round.
        self.assertTrue(unresolved,
                        "every dependency now reports license terms: an unquoted gap has been closed "
                        "by assertion rather than by evidence")
        designated = len(components) - len(unresolved)
        figures = _readme_figures()
        self.assertIsNotNone(
            figures, "the README stopped publishing the component, per-file and license figures "
                     "this gate checks, or stopped naming the unresolved dependencies")
        counts, names = figures
        self.assertEqual(counts, [len(components), len(declared[PIN_FILES[0]]),
                                  len(declared[PIN_FILES[1]]), designated, len(unresolved)],
                         "the README's published inventory figures moved away from the document")
        self.assertEqual(names, tuple(unresolved),
                         "the README no longer names the dependencies with no quotable license terms")
        self.assertEqual(
            sum(int(part.split("=")[1]) for part in
                meta["oaif:inventory:license-signal-census"].split("; ")), len(components),
            "the license signal census does not account for every component")
        self.assertIn("not a rights clearance", INVENTORY_README.read_text(encoding="utf-8"))
        self.assertEqual(meta[NO_RIGHTS_KEY], NO_RIGHTS)
        self.assertEqual(_properties(bom["metadata"]["component"])[NO_RIGHTS_KEY], NO_RIGHTS)

    def test_readme_pre_declares_figures_are_not_current_tree_counts(self):
        """The disclosure that this record measures an older baseline must not be deleted.

        Its status literal is asserted as two halves because the record changed on 2026-12-20 without
        changing what it is: the dispositions are recorded, and they are still not normative. A test
        that pinned only the old phrase would have had to be edited to keep passing, which is how a
        disclosure disappears.
        """
        readme = README_PATH.read_text(encoding="utf-8")
        self.assertIn("they are not counts of the tree that now carries this file", readme)
        self.assertIn("Status: NON-NORMATIVE / REVIEW ONLY for normativity", readme)
        self.assertIn("DISPOSITIONED for engineering follow-up", readme)
        self.assertIn("admits no requirement", readme,
                      "the README no longer says a recorded disposition is not a normative admission")
        self.assertIn("re-derived by topical correspondence", readme,
                      "the README no longer says how the cited IDs were linked")

    def test_shipped_cli_rows_carry_a_license_identifier(self):
        """Finding X2-020: what the shipped CLI installs must name a license, and a gate must hold it.

        The inventory records a designation for every ``requirements.txt`` pin, but nothing
        mechanically refused losing one: the coverage walk above tolerates a row reading
        ``NOT_RECORDED`` because a test-time dependency may honestly have no quotable terms. A
        dependency the published CLI installs has that excuse and this one does not, so the shipped
        set is gated apart from the test-time set here, from committed bytes only.
        """
        bom = json.loads(INVENTORY.read_text(encoding="utf-8"))
        cli_pins = _declared_pins()[0][SHIPPED_PIN_FILE]
        self.assertEqual(len(cli_pins), 6,
                         f"{SHIPPED_PIN_FILE} declares {len(cli_pins)} pins, not the six rows the "
                         "CLI installs; the gate below would be checking something else")
        by_name = {_properties(c)["oaif:pin:normalized-name"]: c for c in bom["components"]}

        def missing(component):
            """Why this row fails the shipped-set gate, or ``None`` when it names a designation."""
            if component is None:
                return "declared by the shipped CLI and absent from the inventory"
            if _properties(component)["oaif:pin:source"] != SHIPPED_PIN_FILE:
                return "scoped to a pin file the shipped CLI does not read"
            if _designation(component) is None:
                return "carries no license identifier"
            return None

        for (name, version), line in sorted(cli_pins.items(), key=lambda item: item[0][0]):
            with self.subTest(component=f"{name}=={version}"):
                self.assertIsNone(missing(by_name.get(name)),
                                  f"{SHIPPED_PIN_FILE}:{line} {name}=={version} "
                                  f"{missing(by_name.get(name))}")
        # The refusal is shown refusing. Each shape below is what a drifted row looks like, and a
        # gate that accepted them would report this repository's install set as cleared by silence.
        for label, component in (
            ("NOASSERTION", {"name": "example", "version": "1", "scope": "required",
                             "licenses": [{"license": {"name": "NOASSERTION"}}],
                             "properties": [{"name": "oaif:pin:source", "value": SHIPPED_PIN_FILE}]}),
            ("NOT_RECORDED", {"name": "example", "version": "1", "scope": "required",
                              "licenses": [{"license": {"name": NO_RIGHTS}}],
                              "properties": [{"name": "oaif:pin:source", "value": SHIPPED_PIN_FILE}]}),
            ("absent", None),
            ("wrong file", {"name": "example", "version": "1", "scope": "excluded",
                           "licenses": [{"expression": "MIT"}],
                           "properties": [{"name": "oaif:pin:source",
                                           "value": PIN_FILES[1]}]}),
        ):
            with self.subTest(refusal=label):
                self.assertIsNotNone(missing(component),
                                     f"a shipped row that {label} passed the gate")


if __name__ == "__main__":
    unittest.main()
