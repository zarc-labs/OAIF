# SPDX-License-Identifier: Apache-2.0
"""Gate the governance authority index (finding OAIF-I04).

Overlapping governance registers all stayed in the tree after Wave 1 -- the
disposition ledger, the dated review registers, the inventory, the census and
the release-scope review answer different questions, and nothing but prose said
which one wins. ``governance/authority-index.json`` makes that arbitration
machine-readable. This module is what makes the index a gate rather than a
comment:

1. every tracked ``governance/*.json`` register is declared exactly once, so a
   new register cannot arrive undeclared and two files cannot both claim to be
   the ledger for one question by omission;
2. the declared precedence is acyclic, so no pair of registers can each win over
   the other;
3. a declared consumer really names the register in code, so the index cannot
   point at a consumer that stopped reading it;
4. a register declared self-validating carries a revision field that resolves,
   and the release-scope anchors reproduce against their own ``reference_commit``.

The index consolidates by declaring precedence; it merges, rewrites and deletes
nothing, and this test asserts the non-destructive half of that claim: a register
disappearing from the tree reddens here.
"""
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "governance/authority-index.json"
HEX40 = re.compile(r"^[0-9a-f]{40}$")
CLASSES = {"META_INDEX", "CURRENT_LEDGER", "POINT_IN_TIME_CENSUS", "DATED_REVIEW_RECORD",
           "ADMISSION_REGISTER", "RELEASE_SCOPE_RECORD", "INTEGRATION_RECORD", "PIN_MANIFEST",
           "DECISION_RECORD", "POLICY_RECORD", "LIVE_STATE_RECORD", "REVIEW_VECTORS",
           "SOURCE_AUDIT", "AUDIT_EVIDENCE"}
CURRENCY = {"MAINTAINED_CURRENT", "SELF_VALIDATING_AT_RECORDED_REVISION", "POINT_IN_TIME_CENSUS",
            "POINT_IN_TIME_NO_REVISION_FIELD", "REVARIABLE_BY_REREAD"}
CONSUMER_KINDS = {"test", "generator", "gate"}


def strict_object(pairs):
    """Refuse a repeated key, so a register cannot be double-listed in one object."""
    seen = set()
    for key, _ in pairs:
        if key in seen:
            raise ValueError("duplicate JSON key: " + key)
        seen.add(key)
    return dict(pairs)


def git(*args):
    return subprocess.run(["git", "--no-replace-objects", "-C", str(ROOT)] + list(args),
                          capture_output=True, text=True).stdout.strip()


def listed(*paths):
    """Tracked plus newly-added paths, so the gate runs before as well as after commit."""
    out = git("ls-files", "-co", "--exclude-standard", *paths)
    return [p for p in out.splitlines() if p]


def tracked_registers():
    return sorted(p for p in listed("governance") if p.endswith(".json"))


def load_index():
    return json.loads(INDEX.read_bytes(), object_pairs_hook=strict_object)


def cycle_in(edges):
    """Return the first cycle found in a {node: [node]} adjacency map, else None."""
    state = {}
    stack = []

    def visit(node):
        state[node] = "open"
        stack.append(node)
        for nxt in sorted(edges.get(node, [])):
            if state.get(nxt) == "open":
                return stack[stack.index(nxt):] + [nxt]
            if state.get(nxt) is None:
                found = visit(nxt)
                if found:
                    return found
        stack.pop()
        state[node] = "closed"
        return None

    for start in sorted(edges):
        if state.get(start) is None:
            found = visit(start)
            if found:
                return found
    return None


class AuthorityIndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = load_index()
        cls.registers = cls.doc["registers"]
        cls.by_path = {entry["path"]: entry for entry in cls.registers}

    def test_index_declares_its_own_limits(self):
        self.assertEqual(self.doc["schema"], "oaif.governance-authority-index/1")
        self.assertEqual(self.doc["status"], "PRECEDENCE_INDEX_ONLY_NO_CONTENT_CHANGE")
        # Positive control: the index must not itself become an authority claim.
        self.assertFalse(self.doc["normative_admission"])
        self.assertFalse(self.doc["production_qualified"])
        self.assertEqual(self.doc["current_contract_authority"], "zarc-labs/ZARC")
        self.assertIn("decision-records", self.doc["publication_authorization_held_by"])

    def test_every_governance_register_is_declared_exactly_once(self):
        tracked = tracked_registers()
        self.assertGreater(len(tracked), 30, "the register sweep must see the governance tree")
        declared = [entry["path"] for entry in self.registers]
        duplicates = sorted({p for p in declared if declared.count(p) > 1})
        self.assertEqual(duplicates, [], "register declared more than once: " + ", ".join(duplicates))
        self.assertEqual(sorted(declared), tracked,
                         "undeclared register(s): %s ; declared-but-absent: %s"
                         % (sorted(set(tracked) - set(declared)), sorted(set(declared) - set(tracked))))

    def test_the_overlapping_registers_are_all_still_present(self):
        # OAIF-I04 is a precedence index, not a merge: these must survive intact.
        for path in ("governance/local-tree-disposition.json",
                     "governance/2026-12-16-exact-main-review-register.json",
                     "governance/interface-inventory.json",
                     "governance/current-source-census.json",
                     "governance/semantic-release-scope-review.json"):
            self.assertIn(path, tracked_registers(), path + " was expected to remain tracked")
        entries = json.loads(
            (ROOT / "governance/local-tree-disposition.json").read_bytes(),
            object_pairs_hook=strict_object)["entries"]
        # The consolidation must not have dropped any disposition row. The row count is
        # owned by tests/test_full_tree_audit_evidence.py, which asserts it equals the
        # tracked-file set, so this gate only forbids shrinkage below the count recorded
        # when the index was authored (governance/full-tree-audit-evidence-2026-12-17.json).
        self.assertGreaterEqual(
            len(entries), 610,
            "the disposition ledger lost rows; OAIF-I04 adds a precedence index, it does "
            "not merge or truncate any register")
        self.assertEqual(len(entries), len({e["path"] for e in entries}),
                         "the disposition ledger gained a duplicate path")

    def test_precedence_is_acyclic_and_symmetric(self):
        edges = {}
        for entry in self.registers:
            for edge in entry["precedence_over"]:
                self.assertIn(edge["path"], self.by_path, "precedence to an undeclared register")
                self.assertIn(edge["domain"], self.doc["domains"], "unknown precedence domain")
                edges.setdefault(entry["path"], []).append(edge["path"])
                # The mirrored declaration must exist on the subordinate side.
                self.assertIn({"path": entry["path"], "domain": edge["domain"]},
                              self.by_path[edge["path"]]["subordinate_to"],
                              "%s is missing its subordinate_to entry for %s"
                              % (edge["path"], entry["path"]))
            for edge in entry["subordinate_to"]:
                self.assertIn(edge["path"], self.by_path, "subordination to an undeclared register")
                self.assertIn({"path": entry["path"], "domain": edge["domain"]},
                              self.by_path[edge["path"]]["precedence_over"],
                              "%s is missing its precedence_over entry for %s"
                              % (edge["path"], entry["path"]))
        cycle = cycle_in(edges)
        self.assertIsNone(cycle, "cyclic precedence: " + " -> ".join(cycle or []))

    def test_single_winner_domains_have_exactly_one_authority(self):
        for domain in self.doc["single_winner_domains"]:
            winners = sorted(e["path"] for e in self.registers if domain in e["authoritative_for"])
            self.assertEqual(len(winners), 1,
                             "domain %s has %d authorities: %s" % (domain, len(winners), winners))
        # Nothing in governance/*.json may authorize a release act.
        self.assertEqual([e["path"] for e in self.registers
                          if "publication_authorization" in e["authoritative_for"]], [])

    def test_declared_consumer_references_the_register_in_code(self):
        tracked = set(listed())
        with_consumer = 0
        for entry in self.registers:
            consumer = entry["consumer"]
            if consumer is None:
                self.assertTrue(entry.get("consumer_note"),
                                entry["path"] + " has no consumer and no recorded reason")
                continue
            with_consumer += 1
            self.assertIn(consumer, tracked, entry["path"] + " consumer is not a tracked path")
            self.assertIn(entry["consumer_kind"], CONSUMER_KINDS, entry["path"])
            text = (ROOT / consumer).read_text(encoding="utf-8", errors="replace")
            stem = Path(entry["path"]).name
            self.assertIn(stem, text,
                          "%s declares %s as its consumer, but that file never names it"
                          % (entry["path"], consumer))
        # Positive control: a sweep that found no consumer at all is broken, not clean.
        self.assertGreater(with_consumer, len(self.registers) // 2,
                           "fewer than half the registers have a verified consumer")

    def test_self_validating_registers_carry_a_resolvable_revision(self):
        checked = 0
        for entry in self.registers:
            if not entry["self_validating_at_recorded_revision"]:
                self.assertNotEqual(entry["currency"], "SELF_VALIDATING_AT_RECORDED_REVISION",
                                    entry["path"] + " currency disagrees with its self-validation flag")
                # A live register may still name the revision it was measured at. If it does,
                # that field has to exist in the file, or the declaration is fiction.
                if entry["revision_field"]:
                    document = json.loads((ROOT / entry["path"]).read_bytes(),
                                          object_pairs_hook=strict_object)
                    self.assertIn(entry["revision_field"], document,
                                  "%s declares revision_field %s which the register does not carry"
                                  % (entry["path"], entry["revision_field"]))
                continue
            checked += 1
            field = entry["revision_field"]
            self.assertIsNotNone(field, entry["path"] + " claims self-validation without a field")
            document = json.loads((ROOT / entry["path"]).read_bytes(), object_pairs_hook=strict_object)
            self.assertIn(field, document, "%s has no top-level %s" % (entry["path"], field))
            revision = document[field]
            self.assertTrue(HEX40.match(revision or ""), "%s.%s is not a 40-hex revision"
                            % (entry["path"], field))
            repo = entry["revision_repository"]
            if repo == "zarc-labs/OAIF":
                self.assertEqual(git("cat-file", "-t", revision), "commit",
                                 "%s.%s does not resolve to a commit in this repository"
                                 % (entry["path"], field))
            else:
                # A register bound to a sibling-product revision cannot resolve in this
                # repository. The index must then say which repository it came from and
                # the register must actually carry that product's path shapes.
                self.assertTrue(entry.get("revision_repository_note"),
                                entry["path"] + " binds an external revision without a note")
                text = (ROOT / entry["path"]).read_text(encoding="utf-8", errors="replace")
                self.assertIn("interfaces/", text, entry["path"] + " no longer looks like "
                              + repo + " material, so its external binding needs re-reading")
                self.assertNotIn("oaif_revision", text,
                                 entry["path"] + " also claims an OAIF revision binding")
            self.assertEqual(entry["currency"], "SELF_VALIDATING_AT_RECORDED_REVISION", entry["path"])
        self.assertGreaterEqual(checked, 10, "too few registers are declared self-validating")

    def test_release_scope_anchors_reproduce_at_their_own_reference_commit(self):
        entry = self.by_path["governance/semantic-release-scope-review.json"]
        rule = entry["anchor_revalidation"]
        document = json.loads((ROOT / entry["path"]).read_bytes(), object_pairs_hook=strict_object)
        reference = document[rule["bound_to"]]
        self.assertEqual(git("cat-file", "-t", reference), "commit")
        for path, blob in sorted(document[rule["field"]].items()):
            self.assertEqual(git("rev-parse", "%s:%s" % (reference, path)), blob,
                             "anchor for %s does not reproduce at reference_commit" % path)

    def test_every_entry_answers_a_declared_domain(self):
        for entry in self.registers:
            for key in ("answers", "record_class", "currency", "authoritative_for",
                        "not_authoritative_for"):
                self.assertIn(key, entry, entry["path"])
            self.assertTrue(entry["answers"].strip(), entry["path"])
            self.assertIn(entry["record_class"], CLASSES, entry["path"])
            self.assertIn(entry["currency"], CURRENCY, entry["path"])
            self.assertTrue(entry["authoritative_for"], entry["path"] + " declares no authority")
            for domain in entry["authoritative_for"] + entry["not_authoritative_for"]:
                self.assertIn(domain, self.doc["domains"], "%s: unknown domain %s"
                              % (entry["path"], domain))
            overlap = set(entry["authoritative_for"]) & set(entry["not_authoritative_for"])
            self.assertEqual(overlap, set(), entry["path"] + " is both for and not for "
                             + ", ".join(sorted(overlap)))

    def test_index_is_not_a_publication_or_admission_instrument(self):
        FORBIDDEN_KEYS = {"approved_by", "approver", "approved", "reviewed_by", "reviewer",
                          "review_date", "sign_off", "signoff", "signed_off_by", "lgtm",
                          "certified_by", "publication_authorized", "rights_cleared",
                          "production_ready"}

        def keys(node):
            if isinstance(node, dict):
                for key, value in node.items():
                    yield key
                    yield from keys(value)
            elif isinstance(node, list):
                for value in node:
                    yield from keys(value)

        found = {k for k in keys(self.doc) if k.lower() in FORBIDDEN_KEYS}
        self.assertEqual(found, set(),
                         "the authority index must record no approval, reviewer or cleared flag")
        # Every gate-state flag the index does carry must be a negative one.
        self.assertIs(self.doc["normative_admission"], False)
        self.assertIs(self.doc["production_qualified"], False)
        for entry in self.registers:
            path = ROOT / entry["path"]
            document = json.loads(path.read_bytes(), object_pairs_hook=strict_object)
            for key in ("normative_admission", "production_publication_authorized",
                        "publication_authorized"):
                if isinstance(document, dict) and key in document:
                    self.assertIs(document[key], False,
                                  "%s declares %s true; no register may be read as authorizing"
                                  % (entry["path"], key))


if __name__ == "__main__":
    unittest.main()
