"""Freeze-record integrity recomputed from committed git objects, not from a checkout.

``governance/baseline-4.0.0.json`` is the repository's own freeze record: one row
per tracked file except the record itself, each row a ``(path, byte size,
SHA-256)`` triple. ``tests/test_baseline.py`` already checks that record against
the checked-out bytes through ``oaif.baseline.verify``; the checks here are the
ones a checked-out tree cannot make. Every expected value is recomputed from
commit objects with ``git ls-tree`` and ``git cat-file``, so a stale, partially
written or deliberately dirtied working tree can neither rescue a wrong row nor
fake a right one, and the record is compared with the revision that carries it.

Limits, stated rather than implied: a digest binds bytes and authenticates nobody
(``specification/assurance.md``: "A hash binds bytes, not identity"), so nothing
here is an approval, an independent review, a certification or a release
decision. ``source_revision``, ``last_settled_verdict_run``,
``last_settled_verdict_tests`` and ``last_settled_verdict_revision`` describe an
earlier settled run by design and are expected to lag the tree they pin: the
record excludes itself, so it is written after the last run that can settle it.
The derived ``verdict_at_source_revision`` and ``verdict_revision_relation``
state that lag instead of leaving it to be inferred, and the checks here
recompute the cited run's place in the pinned lineage from commit objects. That
lag is documented in ``governance/verification.md`` and is neither asserted away
nor treated as drift here. The suite has no skips, so where an assertion needs commit
history a shallow CI clone does not have, both branches of that condition assert
something concrete about the checkout instead of passing silently.
"""
import hashlib
import json
import re
import tempfile
import unittest
from pathlib import Path, PurePosixPath
from unittest import mock

import oaif
from oaif import baseline, digest_index
from oaif.baseline import COUNTS, MANIFEST, VERDICT_RELATIONS, file_identity
from oaif.contract import MAX_BYTES, ROOT, InvalidContract, load, read_local_schema
from oaif.digest_index import ARTIFACT_SET, read_artifact
# Both spellings are tried: discovery puts tests/ on the path, `python -m unittest tests.<mod>`
# puts only the repository root there. The git probes below are bounded (OAIF-QA-020).
try:
    from probe_bounds import GIT_BOUND_SECONDS, check_output_bounded, run_bounded
except ImportError:
    from tests.probe_bounds import GIT_BOUND_SECONDS, check_output_bounded, run_bounded

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
ROW_FIELDS = {"path", "sha256", "size"}
FORBIDDEN_PARTS = {"", ".", "..", ".git"}
VERIFICATION_LEDGER = ROOT / "governance" / "verification.md"
RUN_LINK = re.compile(r"actions/runs/(\d+)")
HEX40_CELL = re.compile(r"`([0-9a-f]{40})`")
BRANCH_CELL = re.compile(r"`(pre-main|main)`")


def ledger_rows():
    """One entry per hosted-run ledger row in ``governance/verification.md``.

    A ledger row is a markdown table line whose first cell links one Actions run. Only that
    first-cell link defines a row: evidence cells may name a neighbouring run, and those
    cross-references are checked against the rows they name rather than counted as rows.
    """
    text = VERIFICATION_LEDGER.read_text(encoding="utf-8")
    return [line for line in text.splitlines()
            if line.startswith("| [") and RUN_LINK.search(line)]


def git(*args):
    """Run git plumbing in this repository and return stdout bytes."""
    return check_output_bounded(["git", *args], cwd=ROOT, capture_output=True,
                                bound=GIT_BOUND_SECONDS)


def git_rc(*args):
    """Run git plumbing and return only its exit status."""
    return run_bounded(["git", *args], cwd=ROOT, capture_output=True,
                       bound=GIT_BOUND_SECONDS).returncode


def tracked_paths():
    """The index inventory, which is exactly what the freeze walk enumerates."""
    return {p for p in git("ls-files", "-z").decode("utf-8", "surrogateescape").split("\0") if p}


def committed_entries(revision="HEAD"):
    """Path -> (object type, object id) for every blob in a commit's own tree."""
    found = {}
    for record in git("ls-tree", "-r", "-z", revision).split(b"\0"):
        if not record:
            continue
        meta, name = record.split(b"\t", 1)
        mode, kind, oid = meta.decode("utf-8", "surrogateescape").split()
        found[name.decode("utf-8", "surrogateescape")] = (kind, oid)
    return found


def object_digests(lookups):
    """SHA-256 and byte count of each named git object, from one batched read.

    A non-blob or absent object yields ``None`` instead of a digest, so a
    gitlink or a dropped path reports as drift rather than as a match.
    """
    names = sorted(lookups)
    payload = "".join(lookups[n] + "\n" for n in names).encode("utf-8")
    # The payload is fed through the bounded runner: a bare communicate(payload, timeout=...)
    # would leave a stalled cat-file unreaped, which is the stall OAIF-QA-020 is about.
    done = run_bounded(["git", "cat-file", "--batch"], cwd=ROOT, input=payload,
                       capture_output=True, bound=GIT_BOUND_SECONDS)
    out, err = done.stdout, done.stderr
    if done.returncode != 0:
        raise AssertionError(f"git cat-file --batch failed: {err.decode()[:200]}")
    cursor = 0
    results = {}
    for name in names:
        end = out.find(b"\n", cursor)
        if end < 0:
            raise AssertionError(f"git cat-file --batch truncated for {name}")
        fields = out[cursor:end].decode("utf-8", "replace").split(" ")
        cursor = end + 1
        body = None
        if len(fields) > 2 and fields[2].isdigit():
            size = int(fields[2])
            body = out[cursor:cursor + size]
            cursor += size + 1
        results[name] = None if (body is None or len(fields) < 2 or fields[1] != "blob") \
            else (hashlib.sha256(body).hexdigest(), len(body))
    return results


class FreezeIntegrity(unittest.TestCase):
    def setUp(self):
        self.record = load(ROOT / MANIFEST)
        self.rows = self.record["files"]
        self.by_path = {row["path"]: row for row in self.rows}

    def test_fi_row_count_is_tracked_count_minus_the_record_it_carries(self):
        tracked = tracked_paths()
        self.assertTrue(tracked, "git ls-files reported no tracked paths")
        self.assertEqual(len(self.rows), len(tracked) - 1,
                         "the inventory holds one row per tracked file less itself")
        self.assertEqual(len(self.by_path), len(self.rows), "a frozen path is listed twice")

    def test_fi_inventory_excludes_only_itself(self):
        self.assertNotIn(MANIFEST, self.by_path)
        self.assertEqual(set(self.by_path), tracked_paths() - {MANIFEST})
        # and the commit that carries the record holds exactly those blobs plus the record
        self.assertEqual(set(committed_entries()), set(self.by_path) | {MANIFEST})

    def test_fi_rows_are_sorted_and_every_row_is_a_checked_triple(self):
        paths = [row["path"] for row in self.rows]
        self.assertEqual(paths, sorted(paths), "frozen paths are not in sorted order")
        for row in self.rows:
            with self.subTest(artifact=row["path"]):
                self.assertEqual(set(row), ROW_FIELDS)
                self.assertRegex(row["sha256"], HEX64)
                self.assertIs(type(row["size"]), int)
                self.assertGreaterEqual(row["size"], 0)
                path = PurePosixPath(row["path"])
                self.assertFalse(path.is_absolute())
                self.assertFalse(set(path.parts) & FORBIDDEN_PARTS)
                self.assertNotIn("\\", row["path"])
                self.assertNotIn(row["path"], ("", "."))

    def test_fi_every_frozen_path_exists_in_the_committed_tree(self):
        entries = committed_entries()
        self.assertEqual(sorted(p for p in self.by_path if p not in entries), [],
                         "a frozen path is absent from the commit's tree")
        self.assertEqual(sorted(p for p in self.by_path
                                if p in entries and entries[p][0] != "blob"), [],
                         "a frozen path is not a git blob")
        for rel in sorted(self.by_path):
            with self.subTest(artifact=rel):
                self.assertTrue((ROOT / PurePosixPath(rel)).is_file(),
                                "a frozen path is not a regular file in the tree")

    def test_fi_recorded_digests_and_sizes_are_the_committed_blobs(self):
        entries = committed_entries()
        computed = object_digests({p: entries[p][1] for p in self.by_path})
        drift = sorted(p for p, value in computed.items() if value !=
                       (self.by_path[p]["sha256"], self.by_path[p]["size"]))
        self.assertEqual(drift, [],
                         "rows disagree with the blob bytes at the commit that carries them")
        self.assertEqual(sorted(v for v in computed.values() if v is None), [],
                         "a frozen path resolved to no blob")

    def test_fi_pinned_revision_and_rows_agree_when_history_is_present(self):
        revision = self.record["source_revision"]
        self.assertRegex(revision, HEX40)
        if git_rc("cat-file", "-e", revision + "^{commit}") == 0:
            self.assertEqual(git_rc("merge-base", "--is-ancestor", revision, "HEAD"), 0,
                             "the pinned revision is not an ancestor of the tree carrying it")
            changed = {p for p in git("diff", "--name-only", "--no-renames", "-z",
                                       revision, "HEAD")
                       .decode("utf-8", "surrogateescape").split("\0") if p}
            untouched = {p: revision + ":" + p for p in self.by_path if p not in changed}
            self.assertTrue(untouched, "every frozen path differs from the pinned revision")
            drift = sorted(p for p, value in object_digests(untouched).items() if value !=
                           (self.by_path[p]["sha256"], self.by_path[p]["size"]))
            self.assertEqual(drift, [],
                             "a row was rewritten for a path unchanged since the pinned revision")
        else:
            # The consolidated CI clone is shallow, so the pinned commit is absent
            # from it. That is recorded here instead of passing the check silently.
            self.assertEqual(git("rev-parse", "--is-shallow-repository").decode().strip(),
                             "true", "the pinned revision is absent from a clone that is not shallow")

    def test_fi_evidence_fields_are_measured_values_not_placeholders(self):
        schema = read_local_schema("baseline.schema.json")
        # The retired spellings must not survive in the authority that admits a record: the old
        # names read as a verdict about the pinned revision, which no run at that revision gave.
        for retired in ("prior_ci_run", "prior_ci_tests"):
            self.assertNotIn(retired, schema["properties"], f"{retired} is still a schema field")
            self.assertNotIn(retired, schema["required"], f"{retired} is still required")
        current = ("last_settled_verdict_run", "last_settled_verdict_tests")
        for name in current:
            self.assertEqual(schema["properties"][name]["type"], "integer", name)
            self.assertGreaterEqual(schema["properties"][name]["minimum"], 1, name)
        # the cited run's revision is bound to the same 40-hex identity as the pinned revision
        self.assertEqual(schema["properties"]["last_settled_verdict_revision"]["pattern"],
                         schema["properties"]["source_revision"]["pattern"])
        self.assertEqual(schema["properties"]["verdict_at_source_revision"]["type"], "boolean")
        self.assertEqual(sorted(schema["properties"]["verdict_revision_relation"]["enum"]),
                         sorted(VERDICT_RELATIONS),
                         "the relation field is not the closed derived set")
        self.assertRegex(self.record["source_revision"], HEX40)
        # whichever spelling this record carries, its cited facts are measurements, not tokens
        cited = [n for n in current + ("prior_ci_run", "prior_ci_tests") if n in self.record]
        present_current = [n for n in current if n in self.record]
        present_retired = [n for n in ("prior_ci_run", "prior_ci_tests") if n in self.record]
        self.assertEqual(bool(present_current), len(present_current) == 2,
                         "the record carries one half of the current cited-run pair")
        self.assertEqual(bool(present_retired), len(present_retired) == 2,
                         "the record carries one half of the retired cited-run pair")
        self.assertFalse(present_current and present_retired,
                         "the record carries both the retired and the current spelling")
        self.assertTrue(cited, "the freeze record cites no settled verdict at all")
        for name in cited:
            value = self.record[name]
            with self.subTest(field=name):
                self.assertIs(type(value), int, f"{name} is not a plain integer")
                self.assertGreater(value, 0, f"{name} is not a positive measurement")
        self.assertNotIn("NOT_", json.dumps([self.record[n] for n in cited] +
                                           [self.record["source_revision"]]))

    def test_fi_ledger_rows_carry_one_run_one_revision_and_one_trigger(self):
        # The hosted-run ledger is prose, but it is the prose a reader cites as evidence. One row
        # must name exactly one run, one checked-out revision and one trigger, so a merged row can
        # never read as one run attesting two branches.
        rows = ledger_rows()
        self.assertGreater(len(rows), 1, "the verification ledger has no rows to read")
        seen = {}
        for raw in rows:
            cells = [c.strip() for c in raw.strip().strip("|").split("|")]
            with self.subTest(row=cells[0]):
                self.assertEqual(len(cells), 4, "a ledger row is not run, revision, trigger, evidence")
                runs = RUN_LINK.findall(cells[0])
                self.assertEqual(len(runs), 1, "a ledger row links more than one hosted run")
                revisions = HEX40_CELL.findall(cells[1])
                self.assertEqual(len(revisions), 1, "a ledger row does not name one 40-hex revision")
                branches = set(BRANCH_CELL.findall(cells[2]))
                self.assertLessEqual(len(branches), 1,
                                     f"one run ID is attributed to several branches: {sorted(branches)}")
                run_id = int(runs[0])
                self.assertNotIn(run_id, seen, "a run ID is recorded in two ledger rows")
                seen[run_id] = revisions[0]

    def test_fi_cited_verdict_is_one_ledger_row_in_the_pinned_lineage(self):
        # The manifest's cited run must be a row in the ledger, and that row's own recorded
        # revision must be the revision the manifest cites. Neither reading is a restatement of
        # the other: the ledger is prose, the manifest is data.
        rows = ledger_rows()
        by_run = {}
        for raw in rows:
            cells = [c.strip() for c in raw.strip().strip("|").split("|")]
            by_run[int(RUN_LINK.search(cells[0]).group(1))] = (
                HEX40_CELL.search(cells[1]).group(1), cells[2])
        cited = self.record.get("last_settled_verdict_run", self.record.get("prior_ci_run"))
        self.assertIsNotNone(cited, "the freeze record cites no settled verdict")
        matches = [run for run in by_run if run == cited]
        self.assertEqual(len(matches), 1, f"the cited run {cited} is not exactly one ledger row")
        ledger_revision, trigger = by_run[matches[0]]
        pinned = self.record["source_revision"]
        if "last_settled_verdict_revision" in self.record:
            self.assertEqual(ledger_revision, self.record["last_settled_verdict_revision"],
                             "the record cites a revision its own ledger row did not record")
            self.assertIs(self.record["verdict_at_source_revision"],
                          ledger_revision == pinned,
                          "the derived equality does not follow from the two recorded revisions")
        else:
            # Interim only, until the orchestrator re-pins: this record predates the rename and
            # publishes no cited revision, so the pairing it can support is stated here plainly.
            self.assertIn("prior_ci_run", self.record, "a record without the current keys is not retired")
            self.assertNotIn("verdict_at_source_revision", self.record)
        if git_rc("cat-file", "-e", ledger_revision + "^{commit}") == 0 \
                and git_rc("cat-file", "-e", pinned + "^{commit}") == 0:
            attests = ledger_revision == pinned or \
                git_rc("merge-base", "--is-ancestor", ledger_revision, pinned) == 0
            self.assertTrue(attests,
                            "the cited run settled outside the lineage the record pins, so it "
                            "attests nothing about it")
        else:
            self.assertEqual(git("rev-parse", "--is-shallow-repository").decode().strip(), "true",
                             "a cited revision absent from a clone that is not shallow")

    def test_fi_freeze_record_identity_is_the_declared_dialect(self):
        schema = read_local_schema("baseline.schema.json")
        self.assertEqual(self.record["format"], schema["properties"]["format"]["const"])
        self.assertEqual(self.record["status"], schema["properties"]["status"]["const"])
        kind, version = self.record["format"].rsplit("/", 1)
        self.assertEqual(kind, "oaif.baseline")
        # the authority is the package version, never a literal restated here
        self.assertEqual(version, oaif.__version__)
        self.assertEqual(set(COUNTS), set(schema["properties"]["counts"]["required"]))
        self.assertEqual(set(self.record["counts"]), set(COUNTS))
        # both modules read the freeze record through the one declared path identity
        self.assertEqual(digest_index.BASELINE_MANIFEST, baseline.MANIFEST)
        self.assertIs(baseline.file_identity, file_identity)

    def test_fi_record_bytes_are_the_writers_own_serialisation(self):
        raw = (ROOT / PurePosixPath(MANIFEST)).read_bytes()
        self.assertEqual(raw, (json.dumps(self.record, indent=2) + "\n").encode("utf-8"),
                         "the committed record is not what the writer emits")
        self.assertNotIn(b"\r", raw)
        self.assertTrue(raw.endswith(b"\n"))
        self.assertFalse(raw.endswith(b"\n\n"))

    def test_fi_byte_identity_has_one_implementation(self):
        """The freeze walk and the digest index share one byte-digest source."""
        index_source = (ROOT / "oaif" / "digest_index.py").read_text(encoding="utf-8")
        freeze_source = (ROOT / "oaif" / "baseline.py").read_text(encoding="utf-8")
        self.assertNotIn("hashlib", index_source,
                         "the digest index still carries a second byte-digest implementation")
        self.assertIn("file_identity", index_source,
                      "the digest index does not delegate its byte identity")
        self.assertEqual(freeze_source.count("hashlib."), 1,
                         "the freeze module digests bytes in more than one place")

        def delegate(path, limit=None, where="baseline"):
            return {"sha256": "delegated", "size": 0}

        with mock.patch.object(digest_index, "file_identity") as probe:
            # patch.object yields the mock only when no replacement is passed; passing
            # delegate as ``new`` would bind the plain function and hide call_args.
            probe.side_effect = delegate
            self.assertEqual(read_artifact(ARTIFACT_SET[0]), {"sha256": "delegated", "size": 0})
            for rel in sorted(ARTIFACT_SET):
                with self.subTest(artifact=rel):
                    read_artifact(rel)
                    called = probe.call_args.args
                    self.assertEqual(Path(called[0]), Path(ROOT).joinpath(*rel.split("/")))
                    self.assertEqual(called[1], MAX_BYTES)
                    self.assertEqual(called[2], f"digest-index: {rel}")

        entries = committed_entries()
        computed = object_digests({p: entries[p][1] for p in self.by_path})
        for rel in sorted(self.by_path):
            with self.subTest(artifact=rel):
                identity = file_identity(ROOT / PurePosixPath(rel), None, "baseline")
                self.assertEqual((identity["sha256"], identity["size"]), computed[rel],
                                 "the shipped byte identity disagrees with the git blob")
                self.assertEqual(identity["sha256"], self.by_path[rel]["sha256"])
        for rel in sorted(ARTIFACT_SET):
            with self.subTest(artifact=rel):
                self.assertEqual(read_artifact(rel), file_identity(
                    Path(ROOT).joinpath(*rel.split("/")), MAX_BYTES, "probe"))

    def test_fi_byte_identity_refuses_a_non_regular_file_and_an_over_limit_read(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plain = root / "plain.txt"
            plain.write_bytes(b"three")
            self.assertEqual(file_identity(plain, None, "probe"),
                             {"sha256": hashlib.sha256(b"three").hexdigest(), "size": 5})
            with self.assertRaises(InvalidContract):
                file_identity(root / "absent.txt", None, "probe")
            # a directory is not a regular file on any platform, so this refusal is portable
            with self.assertRaises(InvalidContract):
                file_identity(root, None, "probe")
            oversized = root / "big.bin"
            oversized.write_bytes(b"0123456789")
            with self.assertRaises(InvalidContract):
                file_identity(oversized, 4, "probe")
            self.assertEqual(file_identity(oversized, 10, "probe")["size"], 10)
            link = root / "link.txt"
            try:
                link.symlink_to(plain)
            except (OSError, NotImplementedError):
                # Where a link cannot be created the refusal cannot be exercised; that
                # platform limit is stated in the module docstring, not claimed as a pass.
                self.assertFalse(link.is_symlink())
            else:
                with self.assertRaises(InvalidContract):
                    file_identity(link, None, "probe")

    def test_fi_cited_verdict_records_a_green_conclusion_in_its_ledger_row(self):
        # Finding RC-098: the assertions above hold for a run that settled `failure`, because the
        # manifest's field is named for what last *settled* rather than for what succeeded, and the
        # ledger is the only place this repository records a hosted conclusion. A red citation backs
        # the record's present-tense gate sentence with a verdict that attests nothing.
        # Kept inside the method: `governance/relocation/destination-decision.md:128` cites this
        # file by line number, and a module-level constant above would move every line it names.
        conclusion = re.compile(r"conclusion `([a-z_]+)`")
        outcomes = {}
        for raw in ledger_rows():
            cells = [c.strip() for c in raw.strip().strip("|").split("|")]
            run_id = int(RUN_LINK.search(cells[0]).group(1))
            token = conclusion.search(cells[3])
            self.assertIsNotNone(token, f"ledger row {run_id} records no hosted conclusion")
            self.assertNotIn(run_id, outcomes, "a run ID is recorded in two ledger rows")
            outcomes[run_id] = token.group(1)
        self.assertTrue(outcomes, "no ledger row was read, so this check is vacuous")
        self.assertIn("failure", set(outcomes.values()),
                      "the reader would accept a row that records no red verdict at all")
        cited = self.record.get("last_settled_verdict_run", self.record.get("prior_ci_run"))
        self.assertIsNotNone(cited, "the freeze record cites no settled verdict")
        self.assertIn(cited, outcomes, f"the cited run {cited} has no ledger row")
        self.assertEqual(outcomes[cited], "success",
                         f"the freeze record cites a verdict whose row records {outcomes[cited]}")


if __name__ == "__main__":
    unittest.main()
