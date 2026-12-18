# SPDX-License-Identifier: Apache-2.0
"""Gate the specification corrigendum register (OAIF-C09).

``governance/specification-corrigenda.json`` records that a byte-frozen
specification line is defective and names the non-frozen surfaces that carry the
corrected expectation, without editing the frozen file. That claim has four ways to
rot, and each one reddens here:

* the frozen bytes drift, so the corrigendum quotes text that no longer exists;
* a successor surface drifts, so the corrigendum points at a stale revision;
* the defect description is wrong, so the "correction" makes the tree less accurate;
* the corrected expectation was copied from the file that asserts it, so the
  register is self-confirming.

The last two are why the arithmetic here is re-derived from the 1959 international
mile definition using exact rational arithmetic, and never read out of
``test-vectors/d03-unit-conversion-v2.json``: the gate has to be able to disagree
with the vectors. The defect half is checked the same way -- the factor literal is
parsed out of the frozen line and shown to reproduce the -v1 expectations, so
"the frozen text specifies the inverted operation" is demonstrated rather than
narrated.

Nothing here asserts independent review, normative admission or implementation
conformance. Every claim is review evidence about this repository's own text.
"""
import json
import re
import struct
import subprocess
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = "governance/specification-corrigenda.json"
WAVE_BASE = "137acf3e48909e7358d67c39a6dcac450829040c"
# The international mile is exactly 1609.344 m, hence exactly 1.609344 km. Two readings of
# that literal are distinguishable in binary64, and the gate carries both so the register
# cannot quietly switch between them: B64_DIVISOR is the value the frozen line names (a
# binary64 operand), EXACT_DIVISOR is the arithmetic fact itself.
B64_DIVISOR_BITS = "3ff9bfdf7e8038a0"
B64_DIVISOR = Fraction(struct.unpack(">d", bytes.fromhex(B64_DIVISOR_BITS))[0])
EXACT_DIVISOR = Fraction(1609344, 10 ** 6)
HEX40 = re.compile(r"^[0-9a-f]{40}$")
ADMISSION_KEYS = ("normative_admission", "compliance_claimed", "publication_authorized")


def git(*args):
    return subprocess.run(["git", "--no-replace-objects", "-C", str(ROOT)] + list(args),
                          capture_output=True, text=True)


def blob_at(ref, rel):
    """Blob id of ``rel`` at ``ref``, or None when the path does not exist at that revision."""
    out = git("rev-parse", "--verify", "--quiet", "%s:%s" % (ref, rel))
    value = out.stdout.strip()
    return value if out.returncode == 0 and HEX40.match(value) else None


def text_at_head(rel):
    out = git("cat-file", "-e", "HEAD:%s" % rel)
    if out.returncode != 0:
        return None
    return git("show", "HEAD:%s" % rel).stdout.replace("\r\n", "\n")


def load(rel):
    return json.loads((ROOT / rel).read_bytes().decode("utf-8"))


def bits(value):
    return struct.pack(">d", value).hex()


def value(hex_bits):
    return struct.unpack(">d", bytes.fromhex(hex_bits))[0]


def round_to_binary64(q):
    """Round an exact Fraction to binary64, ties to even, without using float division.

    Independent of the evaluator under test on purpose: it locates the binade, scales the
    significand into its 53-bit field and resolves the tie by parity, so a wrong expected
    value cannot be reproduced by repeating the same rounding the vector already made.
    """
    if q == 0:
        return bits(0.0)
    sign = 0x8000000000000000 if q < 0 else 0
    q = abs(q)
    e = q.numerator.bit_length() - q.denominator.bit_length()
    while Fraction(2) ** e > q:
        e -= 1
    while Fraction(2) ** (e + 1) <= q:
        e += 1
    scaled = q / Fraction(2) ** (e - 52)          # in [2**52, 2**53)
    n = scaled.numerator // scaled.denominator
    remainder = scaled - n
    if remainder > Fraction(1, 2) or (remainder == Fraction(1, 2) and n % 2 == 1):
        n += 1
    if n == 2 ** 53:
        n //= 2
        e += 1
    magnitude = bits(float(Fraction(n) * Fraction(2) ** (e - 52)))
    assert Fraction(value(magnitude)) == Fraction(n) * Fraction(2) ** (e - 52)
    if not sign:
        return magnitude
    return bits(-value(magnitude))


def divided(numerator, denominator):
    return round_to_binary64(Fraction(numerator) / Fraction(denominator))


class SpecificationCorrigendaTests(unittest.TestCase):
    def setUp(self):
        self.doc = load(REGISTER)
        self.entries = self.doc["corrigenda"]

    def test_the_register_makes_no_admission_or_compliance_claim(self):
        self.assertEqual(self.doc["schema"], "oaif.specification-corrigenda/1")
        self.assertEqual(self.doc["status"], "REVIEW_ONLY_NO_FROZEN_SURFACE_CHANGED")
        for key in ADMISSION_KEYS:
            self.assertIs(self.doc[key], False, "%s must stay false in a corrigendum register" % key)
        self.assertTrue(self.doc["defect_refs"], "a corrigendum must name the finding it answers")
        self.assertTrue(self.doc["purpose"] and self.doc["rule"])
        self.assertTrue(self.doc["limitations"], "an unqualified register is an over-claim")
        for entry in self.entries:
            for key in ADMISSION_KEYS:
                self.assertNotIn(key, entry, "an entry must not claim %s" % key)
        # Positive control: an emptied register would satisfy every assertion above.
        self.assertGreaterEqual(len(self.entries), 1)

    def test_the_frozen_surface_bytes_never_changed(self):
        for entry in self.entries:
            surface = entry["surface"]
            rel = surface["path"]
            self.assertTrue(HEX40.match(surface["git_blob"]), rel + ": recorded blob is not 40 hex")
            at_base = blob_at(WAVE_BASE, rel)
            at_head = blob_at("HEAD", rel)
            self.assertEqual(at_base, surface["git_blob"],
                             "%s: the register cites a blob the wave base does not carry" % rel)
            self.assertEqual(at_head, surface["git_blob"],
                             "%s: the frozen surface changed after the corrigendum was written, so this "
                             "register is stale and an owner re-pin has happened without it" % rel)
            self.assertEqual(at_base, at_head,
                             "%s: this wave modified a byte-frozen surface, which is what a corrigendum "
                             "exists to avoid" % rel)

    def test_the_pin_row_the_corrigendum_relies_on_exists(self):
        scope = load("governance/semantic-release-scope-review.json")
        rows = {row["path"]: row for row in scope["artifacts"]}
        self.assertGreater(len(rows), 20, "the scope review exposes too few rows to mean anything")
        for entry in self.entries:
            surface = entry["surface"]
            self.assertEqual(surface["frozen_by"], "governance/semantic-release-scope-review.json")
            self.assertIn(surface["path"], rows,
                          "%s is not a digest-pinned artifact, so it needs no corrigendum" % surface["path"])
            self.assertEqual(rows[surface["path"]]["git_blob"], surface["git_blob"],
                             "%s: the register and the pin disagree about the frozen bytes" % surface["path"])
            # The pin predates the codename cutover, so its reference commit carries this blob
            # under the pre-cutover name. If that ever stops being true, the continuity claim in
            # limitations is false and the pin row describes different bytes than this register.
            ref = surface["pin_reference_commit"]
            self.assertTrue(HEX40.match(ref), "%s: pin_reference_commit is not 40 hex" % surface["path"])
            self.assertEqual(blob_at(ref, surface["path"]), None,
                             "%s unexpectedly exists at the pre-cutover reference commit, so the recorded "
                             "pre_cutover_path is no longer the name to resolve there" % surface["path"])
            self.assertEqual(blob_at(ref, surface["pre_cutover_path"]), surface["git_blob"],
                             "%s: the blob at %s differs from the frozen blob" % (surface["pre_cutover_path"], ref))

    def test_the_quoted_line_sits_at_the_recorded_position(self):
        for entry in self.entries:
            surface = entry["surface"]
            body = text_at_head(surface["path"])
            self.assertIsNotNone(body, surface["path"] + " is missing at HEAD")
            lines = body.split("\n")
            self.assertGreater(len(lines), surface["line"])
            self.assertEqual(lines[surface["line"] - 1], surface["quoted"],
                             "%s:%d does not read as the corrigendum quotes it"
                             % (surface["path"], surface["line"]))

    def test_the_defect_is_demonstrated_from_the_frozen_text(self):
        """Executing the frozen formula reproduces -v1, so the inversion claim is measured."""
        for entry in self.entries:
            surface = entry["surface"]
            match = re.search(r"x \* ([0-9.]+)", surface["quoted"])
            self.assertIsNotNone(match,
                                 "the frozen line no longer carries a multiply-by-literal form, so the "
                                 "defect this corrigendum records has been repaired in place")
            factor = float(match.group(1))
            self.assertEqual(bits(factor), "3ff9bfdf7e8038a0", "the frozen factor drifted")
            self.assertGreater(factor, 1.0,
                               "a factor below one converts km to mi, so the inversion claim would be wrong")
            superseded = load(entry["defective_vector_family"])
            self.assertEqual(blob_at("HEAD", entry["defective_vector_family"]),
                             entry["defective_vector_family_blob"],
                             "%s: the frozen -v1 family bytes changed, so the record of the defect moved"
                             % entry["defective_vector_family"])
            self.assertEqual(superseded["description"].count("x * 1.609344"), 1,
                             "the -v1 description no longer states the multiplied form")
            superseded_by_id = {v["id"]: v for v in superseded["vectors"]}
            current = load(entry["successors"][0]["path"])
            compared = 0
            diverged = 0
            for vector in current["vectors"]:
                if vector["op"] != "km_to_miles" or vector["id"] not in superseded_by_id:
                    continue
                x = value(bits(float.fromhex(vector["args"][0])))
                frozen = bits(x * factor)
                old = superseded_by_id[vector["id"]]["expected"]["python"]["value"]
                self.assertEqual(frozen, old,
                                 "%s: the frozen formula does not reproduce the -v1 expectation, so -v1 was "
                                 "not generated from the text this corrigendum calls defective" % vector["id"])
                compared += 1
                if old != vector["expected"]["python"]["value"]:
                    diverged += 1
            self.assertGreaterEqual(compared, 5,
                                    "too few shared vectors to demonstrate the inversion (%d)" % compared)
            self.assertGreaterEqual(diverged, 5,
                                    "-v1 and -v2 agree on every shared non-zero input, so the successor did "
                                    "not actually correct the family")

    def test_the_corrected_expectation_is_derived_not_copied(self):
        """Re-derive each km_to_miles expectation from the mile definition, then compare."""
        for entry in self.entries:
            self.assertEqual(entry["divisor_reading"]["binary64_of_the_literal"], B64_DIVISOR_BITS)
            numerator, denominator = entry["divisor_reading"]["exact_decimal_rational"].split("/")
            self.assertEqual(Fraction(int(numerator), int(denominator)), EXACT_DIVISOR,
                             "the register's exact decimal divisor is not one mile in kilometres")
            current = load(entry["successors"][0]["path"])
            checked = 0
            for vector in current["vectors"]:
                if vector["op"] != "km_to_miles":
                    continue
                x = value(bits(float.fromhex(vector["args"][0])))
                derived = divided(Fraction(x), B64_DIVISOR)
                for evaluator, expectation in sorted(vector["expected"].items()):
                    self.assertEqual(expectation["status"], "OK", "%s/%s" % (vector["id"], evaluator))
                    self.assertEqual(derived, expectation["value"],
                                     "%s: the -v2 %s expectation is %s but exact division of the same "
                                     "operand gives %s" % (vector["id"], evaluator, expectation["value"], derived))
                checked += 1
            self.assertGreaterEqual(checked, 8,
                                    "only %d km_to_miles vectors were derivable, so this gate proves nothing"
                                    % checked)
            # The derivation must be able to disagree with the frozen text, or it is decorative.
            self.assertEqual(divided(Fraction(1), B64_DIVISOR), "3fe3e245d6aabf84")
            self.assertNotEqual(divided(Fraction(1), B64_DIVISOR), bits(1.0 * float(B64_DIVISOR)))

    def test_the_divisor_reading_is_pinned_by_a_measured_vector(self):
        """binary64(1.609344) and the exact decimal are different divisors; the family says which."""
        self.assertNotEqual(B64_DIVISOR, EXACT_DIVISOR,
                            "the two readings of the literal collapsed, so the divisor_reading block is moot")
        for entry in self.entries:
            reading = entry["divisor_reading"]
            current = load(entry["successors"][0]["path"])
            by_id = {v["id"]: v for v in current["vectors"] if v["op"] == "km_to_miles"}
            discriminating = []
            for vid, vector in sorted(by_id.items()):
                x = Fraction(value(bits(float.fromhex(vector["args"][0]))))
                b64 = divided(x, B64_DIVISOR)
                exact = divided(x, EXACT_DIVISOR)
                self.assertEqual(b64, vector["expected"]["python"]["value"],
                                 "%s: the committed value is not the binary64-divisor result" % vid)
                if b64 != exact:
                    discriminating.append((vid, b64, exact))
            self.assertEqual(len(discriminating), 1,
                             "the -v2 family now separates the divisor readings on %d inputs, so the recorded "
                             "single-vector claim needs updating" % len(discriminating))
            vid, b64, exact = discriminating[0]
            recorded = reading["discriminating_vector"]
            self.assertEqual(vid, recorded["id"])
            self.assertEqual(b64, recorded["divide_by_binary64_literal"])
            self.assertEqual(exact, recorded["divide_by_exact_decimal"])
            self.assertEqual(recorded["committed_expectation"],
                             by_id[vid]["expected"]["python"]["value"])
            self.assertEqual(recorded["input"], by_id[vid]["args"][0],
                             "the discriminating input no longer carries the recorded operand")
            self.assertIn(vid, reading["family_coverage"],
                          "family_coverage does not name the vector that actually discriminates")

    def test_the_reciprocal_hazard_claim_is_measured_not_asserted(self):
        for entry in self.entries:
            evidence = entry["reciprocal_hazard_evidence"]
            x = value(evidence["input_binary64"])
            self.assertEqual(x, 7.0, "the recorded hazard example is no longer seven kilometres")
            divide = divided(Fraction(x), B64_DIVISOR)
            reciprocal = "3fe3e245d6aabf84"
            self.assertEqual(reciprocal, bits(1.0 / float(B64_DIVISOR)),
                             "binary64(1/1.609344) changed, so the register's reciprocal identity is stale")
            multiply_reciprocal = bits(x * value(reciprocal))
            self.assertEqual(divide, evidence["divide_then_round_once"],
                             "the register's divide result is not what exact division yields")
            self.assertEqual(multiply_reciprocal, evidence["multiply_by_binary64_reciprocal"],
                             "the register's multiply-by-reciprocal result is not reproducible")
            self.assertNotEqual(divide, multiply_reciprocal,
                                "the two policies no longer differ, so the stated reason for specifying a "
                                "divisor needs re-examining")
            self.assertEqual(int(multiply_reciprocal, 16) - int(divide, 16), evidence["ulp_difference"])
            # The recorded scan: 7 is the smallest integer >= 1 that discriminates, and 385 of
            # 1..2000 do. Both numbers live in the register, so they must be re-measured here.
            discriminating = [n for n in range(1, 2001)
                              if divided(Fraction(n), B64_DIVISOR) != bits(n * value(reciprocal))]
            self.assertEqual(discriminating[0], 7, "the recorded smallest discriminating integer moved")
            self.assertEqual(len(discriminating), 385, "the recorded scan count moved; update the register")
            self.assertIn("385 of the integers 1..2000", evidence["scan"])
            # The register also records the same scan under the other divisor reading, because that
            # is the way this family would drift if the divisor were re-specified.
            alternative = [n for n in range(1, 2001)
                           if divided(Fraction(n), EXACT_DIVISOR) != bits(n * value(reciprocal))]
            self.assertEqual(alternative[0], 9, "the recorded alternative-reading first hit moved")
            self.assertEqual(len(alternative), 470, "the recorded alternative-reading count moved")
            self.assertIn("470 with nine kilometres first", evidence["scan"])
            # And, as family_coverage says, the -v2 family does NOT discriminate the two policies.
            current = load(entry["successors"][0]["path"])
            vectors = [v for v in current["vectors"] if v["op"] == "km_to_miles"]
            self.assertGreaterEqual(len(vectors), 8)
            self.assertTrue(all(divided(Fraction(value(bits(float.fromhex(v["args"][0])))), B64_DIVISOR)
                                == bits(value(bits(float.fromhex(v["args"][0]))) * value(reciprocal))
                                for v in vectors),
                            "the -v2 family now discriminates the two policies, so family_coverage is stale")

    def test_the_successors_are_identified_and_current(self):
        for entry in self.entries:
            successors = entry["successors"]
            self.assertGreaterEqual(len(successors), 2,
                                    "a corrigendum naming one successor is a pointer, not a corrected surface")
            for successor in successors:
                self.assertTrue(HEX40.match(successor["git_blob"]), successor["path"] + ": bad blob id")
                self.assertTrue(successor["role"], successor["path"] + ": unnamed role")
                self.assertEqual(blob_at("HEAD", successor["path"]), successor["git_blob"],
                                 "%s: the successor named by the corrigendum is no longer the committed "
                                 "revision, so the corrected expectation moved without this register"
                                 % successor["path"])
            vectors = load(successors[0]["path"])
            self.assertEqual(vectors["status"], "REVIEW_ONLY")
            self.assertEqual(vectors["revision"], "2.0.0")
            self.assertEqual(vectors["supersedes"], entry["defective_vector_family"],
                             "the successor does not declare superseding the family the corrigendum cites")
            self.assertIn("1.609344", vectors["description"])
            self.assertIn("x / 1.609344", vectors["description"],
                          "the successor description no longer states the divisor")
            # The executors must resolve the successor, or the corrected expectation never runs.
            for name, rel in (("python selector", successors[1]["path"]), ("node checker", successors[2]["path"])):
                body = text_at_head(rel)
                self.assertIsNotNone(body, rel + " is missing at HEAD")
                self.assertIn(successors[0]["path"], body,
                              "the %s does not name the -v2 family, so the corrected expectation is dead text"
                              % name)

    def test_the_register_is_indexed_for_precedence(self):
        index = load("governance/authority-index.json")
        rows = [row for row in index["registers"] if row["path"] == REGISTER]
        self.assertEqual(len(rows), 1,
                         "%s must be enumerated by the authority index exactly once, so its precedence "
                         "against the registers it cites is declared" % REGISTER)
        row = rows[0]
        self.assertIn("specification_defect", " ".join(row["authoritative_for"]))
        self.assertEqual(index["schema"], "oaif.governance-authority-index/1")

    def test_the_corrigendum_is_visible_where_readers_look(self):
        """A record nobody can find is not a record.

        The frozen specification is deliberately absent from this list: pointing a reader at
        the corrigendum from inside the pinned file would require editing the pinned file.
        """
        for rel in ("CHANGELOG.md", "GOVERNANCE.md",
                    "docs/track-reports/numeric-semantics-track-report.md",
                    "governance/external-standard-edition-census.json",
                    "governance/authority-index.json"):
            body = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("specification-corrigenda.json", body,
                          "%s does not point at the corrigendum register" % rel)
        self.assertIn("CORR-2026-12-18-001", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
        self.assertEqual(blob_at("HEAD", "specifications/draft-numeric-semantics.md"),
                         "08244c4d1866445f89f4fd1c69901be3ee915502",
                         "visibility was bought by editing the frozen surface")


if __name__ == "__main__":
    unittest.main()
