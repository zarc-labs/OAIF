"""Freeze integrity and full tracked inventory; no approval is inferred.

The manifest names its cited hosted run ``last_settled_verdict_*`` because that is all it can be:
the record excludes itself, so it is written after the last run that settled and no CI result exists
at the revision it freezes. ``verdict_at_source_revision`` and ``verdict_revision_relation`` are
derived by the writer from the two recorded revisions, so the relationship is stated and checked
instead of being inferred from a field name.
"""
import copy
import inspect
import json
import pathlib
import re
import tempfile
import unittest
from unittest import mock
from jsonschema import Draft202012Validator
from oaif import baseline
from oaif.baseline import (COUNTS, MANIFEST, RELATION_ANCESTOR, RELATION_DIVERGENT, RELATION_EQUAL,
                           RELATION_UNDETERMINED, VERDICT_RELATIONS, VERIFICATION_LEDGER, build,
                           ledger_verdict_rows, recheck_verdict_relation, refuse_unledged_verdict,
                           unattested_residue, verify, verdict_relation, write)
from oaif.contract import DATA_DIRS, ROOT, InvalidContract, load, read_local_schema, structural
# Both spellings are tried: discovery puts tests/ on the path, `python -m unittest tests.<mod>`
# puts only the repository root there. The git probes below are bounded (OAIF-QA-020).
try:
    from probe_bounds import GIT_BOUND_SECONDS, check_output_bounded, run_bounded
except ImportError:
    from tests.probe_bounds import GIT_BOUND_SECONDS, check_output_bounded, run_bounded


def resolver_root(directory):
    """A root the resource resolver accepts, for a write whose target must not touch this tree.

    ``write`` resolves its target through the same resolver every reader uses, which reads
    ``oaif.contract.ROOT``; patching ``oaif.baseline.ROOT`` no longer moves it. A stub on that
    dead name would leave the manifest landing in the real checkout while the assertion checked
    an unrelated temporary directory.
    """
    root = pathlib.Path(directory)
    for name in DATA_DIRS:
        (root / name).mkdir()
    return root
VERDICT_RUN = 50479745799
VERDICT_TESTS = 426
VERDICT_REVISION = "eb13d1b58255692efd59f9bc05216fd3713722ec"
RETIRED_KEYS = ("prior_ci_run", "prior_ci_tests")


# The freeze record declares its own identity once, as the ``format`` const of
# schemas/baseline.schema.json, which tests/test_version_authority.py binds to the package version.
# Constructed records read it back rather than carrying a copy that a release would leave stale.
BASELINE_FORMAT = read_local_schema("baseline.schema.json")["properties"]["format"]["const"]


def git_sha(*args):
    """One commit identifier this checkout can name, for a revision-pairing assertion."""
    return check_output_bounded(["git", *args], cwd=ROOT,
                                bound=GIT_BOUND_SECONDS).decode().strip()


def git_status_text(*args):
    """Exit status and stdout of a read-only git call, for a shallow-clone honest branch."""
    done = run_bounded(["git", *args], cwd=ROOT, capture_output=True, bound=GIT_BOUND_SECONDS)
    return done.returncode, done.stdout.decode().strip()


class BaselineChecks(unittest.TestCase):
    def test_exact_frozen_inventory(self):
        Draft202012Validator.check_schema(read_local_schema("baseline.schema.json"))
        report = load(ROOT / MANIFEST)
        outcome = verify(report)
        self.assertEqual(outcome["status"], "FROZEN_REVIEW_CANDIDATE")
        self.assertEqual(outcome["release_eligibility"], "BLOCKED")
        self.assertIn(outcome["verdict_revision_relation"], VERDICT_RELATIONS)
        self.assertIs(type(outcome["verdict_relation_rechecked"]), bool)
        tracked = check_output_bounded(["git", "ls-files", "-z"], cwd=ROOT,
                                       bound=GIT_BOUND_SECONDS).decode().split("\0")
        self.assertEqual(set(tracked) - {"", MANIFEST}, {e["path"] for e in report["files"]})

    def test_reject_modified_baseline_record(self):
        report = load(ROOT / MANIFEST)
        for field, value in (("sha256", "0"*64), ("path", "../outside"), ("size", 0)):
            changed = copy.deepcopy(report)
            changed["files"][0][field] = value
            with self.assertRaises(InvalidContract):
                verify(changed)
        # Byte equality is per row, so a record that drops a tracked file or names one the
        # repository does not track has nothing left to disagree about. The CLI must still refuse it:
        # the inventory itself is compared with the tracked census, as sorted rows. These cases run
        # against a record built from this tree, not the committed one, so the refusal below is
        # caused by the mutation and not by the freeze record lagging the working revision.
        settled = build(report["last_settled_verdict_run"], report["last_settled_verdict_tests"],
                        report["last_settled_verdict_revision"])
        self.assertEqual(verify(settled)["status"], "FROZEN_REVIEW_CANDIDATE",
                         "the positive control does not verify, so the cases below prove nothing")
        for label, mutate in (
            ("omitted", lambda files: files.pop(40)),
            ("invented", lambda files: files.insert(
                next(i for i, e in enumerate(files) if e["path"] > "specification/zz-untracked.md"),
                {"path": "specification/zz-untracked.md", "sha256": "0" * 64, "size": 1})),
        ):
            candidate = copy.deepcopy(settled)
            mutate(candidate["files"])
            paths = [entry["path"] for entry in candidate["files"]]
            self.assertEqual(paths, sorted(paths), label)
            with self.subTest(inventory=label):
                with self.assertRaisesRegex(InvalidContract,
                                            "freeze inventory is not the tracked inventory"):
                    verify(candidate)

    def test_fbw_pointer_move_without_its_ledger_row_is_refused(self):
        """The step that lands a cited verdict also requires the row that states what it measured.

        36dcbb215 moved ``last_settled_verdict_run`` and wrote no ledger row; three suite failures
        came from that one omission. These cases exercise the refusal directly, on a record read
        from this tree, so no frozen digest has to move for the gate to be measured.
        """
        report = load(ROOT / MANIFEST)
        rows = ledger_verdict_rows()
        self.assertGreater(len(rows), 1, f"{VERIFICATION_LEDGER} parsed to no ledger rows")
        self.assertEqual(len([1 for run, _ in rows if run == report["last_settled_verdict_run"]]), 1,
                         "the shipped record's own cited row is not exactly one, so the cases "
                         "below could refuse for the wrong reason")
        with mock.patch("oaif.baseline.ledger_verdict_rows", return_value=rows):
            refuse_unledged_verdict(report)
        for label, mutate in (
            ("no row for the cited run", lambda r: r.update(last_settled_verdict_run=99999999999)),
            ("row records another revision",
             lambda r: r.update(last_settled_verdict_revision="f" * 40)),
        ):
            candidate = copy.deepcopy(report)
            mutate(candidate)
            with self.subTest(case=label):
                with self.assertRaises(InvalidContract):
                    refuse_unledged_verdict(candidate)

    def test_fbw_ignored_residue_is_named_not_passed_over(self):
        """Finding O2-016: caches and a retired tree sat in a working tree reported as clean.

        The census runs over a temporary tree with its own tracked set, so the named condition is
        measured rather than inferred, and the real checkout is only read to prove the verdict
        carries the field.
        """
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            cache = root / "oaif" / "__pycache__"
            cache.mkdir(parents=True)
            for index in range(14):
                (cache / f"module{index}.cpython-314.pyc").write_bytes(b"x")
            (root / "oaif" / "__init__.py").write_text("", encoding="utf-8")
            (root / "collection").mkdir()
            (root / "collection" / "README.md").write_text("tracked\n", encoding="utf-8")
            (root / "collection-4.0.0").mkdir()
            (root / "collection-4.0.0" / "lane.py").write_text("# retired\n", encoding="utf-8")
            with mock.patch("oaif.baseline.tracked_paths",
                            return_value=("collection/README.md", "oaif/__init__.py")):
                census = unattested_residue(root)
        self.assertEqual(census["compiled_count"], 15, census)
        self.assertEqual(len(census["compiled_sample"]), census["sample_bound"],
                         "the residue sample is unbounded or empty, so it reports nothing usable")
        self.assertEqual(census["untracked_top_level_trees"], ["collection-4.0.0"],
                         "a tree with no tracked path under it is not named as unattested")
        verify_source = inspect.getsource(verify)
        self.assertIn("unattested_residue()", verify_source,
                      "the verdict stopped carrying the residue census it now claims to name")

    def test_builder_reproduces_the_recorded_inventory(self):
        report = load(ROOT / MANIFEST)
        built = build(report["last_settled_verdict_run"], report["last_settled_verdict_tests"],
                      report["last_settled_verdict_revision"])
        self.assertEqual(built["files"], report["files"])
        self.assertEqual(built["counts"], report["counts"])
        self.assertEqual(built["format"], report["format"])
        self.assertEqual(built["status"], report["status"])

    def test_builder_is_deterministic(self):
        report = load(ROOT / MANIFEST)
        first = build(report["last_settled_verdict_run"], report["last_settled_verdict_tests"],
                      report["last_settled_verdict_revision"])
        second = build(report["last_settled_verdict_run"], report["last_settled_verdict_tests"],
                       report["last_settled_verdict_revision"])
        self.assertEqual(first, second)
        paths = [entry["path"] for entry in first["files"]]
        self.assertEqual(paths, sorted(set(paths)))

    def test_manifest_bytes_are_lf_only(self):
        raw = (ROOT / MANIFEST).read_bytes()
        self.assertNotIn(b"\r", raw)
        self.assertTrue(raw.endswith(b"\n"))

    def test_tracked_index_bytes_agree_with_the_declared_eol_policy(self):
        """Finding RC-097: the attribute file declares LF for everything; the index is what freezes.

        The assertion above holds one generated artifact. This holds every tracked path, because the
        bytes the index carries are the bytes the freeze record digests, and forty of them disagreed
        with the declared policy at the revision the 4.0.0 review closed on -- a renormalization would
        then move forty recorded digests for a change no reader can see.
        """
        attrs = (ROOT / ".gitattributes").read_text(encoding="utf-8")
        self.assertIn("eol=lf", attrs,
                      "the attribute file no longer declares the policy this check holds it to")
        out = check_output_bounded(["git", "ls-files", "--eol", "-z"], cwd=str(ROOT),
                                   bound=GIT_BOUND_SECONDS)
        entries = [chunk.decode("utf-8", "replace") for chunk in out.split(b"\0") if chunk]
        self.assertGreater(len(entries), 100,
                           f"the eol census saw {len(entries)} paths, so it proves nothing")
        ungoverned = [e.split("\t")[-1] for e in entries if "eol=lf" not in e]
        self.assertEqual(ungoverned, [],
                         f"tracked paths the census below would skip: {ungoverned[:5]}")
        offenders = [e.split("\t")[-1] for e in entries if "i/crlf" in e]
        self.assertEqual(offenders, [],
                         f"tracked blobs the index holds as CRLF: {offenders[:5]}")
        probe = ["i/lf    w/lf    attr/text=auto eol=lf \tclean.py",
                 "i/crlf    w/crlf    attr/text=auto eol=lf \tdrifted.json"]
        self.assertEqual([e.split("\t")[-1] for e in probe if "i/crlf" in e], ["drifted.json"],
                         "the reader no longer recognises a CRLF entry, so the check above is vacuous")

    def test_editorconfig_crlf_claim_matches_the_measured_census(self):
        """Finding O2-029: a line-ending exception is a measurement, so it must be re-measured.

        The block that stood at ``.editorconfig:162-181`` declared 40 tracked blobs carrying CRLF
        under ``collection/`` and set ``end_of_line = unset`` for those paths. That was true at the
        revision it measured; ``db6c0cb`` renormalised the 40 blobs on 2026-12-23 and the declaration
        outlived its subject, which is the failure mode every prose census has. The replacement block
        carries its figure on a ``measured-crlf-blobs`` marker line, and this test holds that marker
        against the same census the assertion above reads, so a stale exception fails the leg instead
        of quietly becoming a lie a reader has to disbelieve.
        """
        text = (ROOT / ".editorconfig").read_text(encoding="utf-8")
        claimed = re.findall(r"^# measured-crlf-blobs = (\d+)$", text, re.MULTILINE)
        self.assertEqual(len(claimed), 1,
                         f"the eol note must carry exactly one census marker, found {claimed}")
        # Only live assignment lines are read: the note itself quotes the carve-out it removed.
        live = [ln.strip() for ln in text.splitlines() if not ln.lstrip().startswith("#")]
        self.assertIn("end_of_line = lf", live,
                      "the global line-ending policy the marker is measured against is gone")
        out = check_output_bounded(["git", "ls-files", "--eol", "-z"], cwd=str(ROOT),
                                   bound=GIT_BOUND_SECONDS)
        entries = [chunk.decode("utf-8", "replace") for chunk in out.split(b"\0") if chunk]
        self.assertGreater(len(entries), 100,
                           f"the eol census saw {len(entries)} paths, so it proves nothing")
        offenders = [e.split("\t")[-1] for e in entries if "i/crlf" in e or "w/crlf" in e]
        self.assertEqual(int(claimed[0]), len(offenders),
                         f".editorconfig claims {claimed[0]} CRLF blobs while the index holds "
                         f"{len(offenders)}: {offenders[:5]}")
        # With no subject, the carve-out must not survive on its own: it would re-authorise the
        # exact drift the block above refuses.
        if not offenders:
            self.assertNotIn("end_of_line = crlf", live,
                             "a CRLF carve-out returned while the census is zero")
            self.assertNotIn("end_of_line = unset", live,
                             "an end_of_line carve-out returned while the census is zero")

    def test_builder_refuses_bytes_a_checkout_would_not_reproduce(self):
        """A freeze pin binds the object git holds, not the bytes one editor happened to write.

        The walk digests the working copy, and the attribute file declares ``eol=lf``, so the two
        readings describe the same content only while the bytes on disk equal the staged object.
        Nothing else in the build establishes that: staging files a CRLF working copy as LF, after
        which the two shapes read as equal to each other, and the uncommitted-bytes refusal leans on
        the index stat cache. Measured at run 51770569839, where one governance document was pinned
        at 20,401 bytes -- its CRLF working copy -- against the 20,166 bytes the stored object and
        every CI checkout carry, and the freeze step refused the tree it was meant to attest.
        """
        report = load(ROOT / MANIFEST)
        pinned = [entry for entry in report["files"] if entry["path"] != MANIFEST]
        self.assertGreater(len(pinned), 100,
                           f"the shipped census names {len(pinned)} paths, too few to attest a freeze")
        fed: list[str] = []
        real = baseline._git

        def spying(*args, stdin=None):
            if args[0] == "hash-object":
                fed.extend(p for p in (stdin or b"").decode("utf-8").split("\n") if p)
            return real(*args, stdin=stdin)

        with mock.patch("oaif.baseline._git", side_effect=spying):
            baseline._refuse_host_rewritten_bytes(pinned)
        self.assertEqual(fed, [entry["path"] for entry in pinned],
                         "the guard compared a set of paths other than the one the manifest pins")

        a, b = "a" * 40, "b" * 40
        listing = f"100644 {a} 0\tsrc/one.md\x00100644 {b} 0\tsrc/two.md\x00".encode("utf-8")
        pairs = [{"path": "src/one.md"}, {"path": "src/two.md"}]

        def lying(hashes):
            def run(*args, stdin=None):
                if args[0] == "ls-files":
                    return listing
                if args[0] == "hash-object":
                    return hashes
                return real(*args, stdin=stdin)
            return run

        # Control: the honest census passes, so the refusals below are about the divergence.
        with mock.patch("oaif.baseline._git", side_effect=lying(f"{a}\n{b}\n".encode())):
            baseline._refuse_host_rewritten_bytes(pairs)
        with mock.patch("oaif.baseline._git", side_effect=lying(f"{a}\n{'c' * 40}\n".encode())):
            with self.assertRaises(InvalidContract) as caught:
                baseline._refuse_host_rewritten_bytes(pairs)
            self.assertIn("src/two.md", str(caught.exception),
                          "the refusal does not name the path a checkout would not reproduce")
        # An incomplete byte census is a measurement failure, never a silence that reads as a pass.
        with mock.patch("oaif.baseline._git", side_effect=lying(f"{a}\n".encode())):
            with self.assertRaises(InvalidContract):
                baseline._refuse_host_rewritten_bytes(pairs)
        # A pinned path the index does not carry cannot be attested from disk alone either.
        with mock.patch("oaif.baseline._git", side_effect=lying(f"{a}\n".encode())):
            with self.assertRaises(InvalidContract):
                baseline._refuse_host_rewritten_bytes([{"path": "src/one.md"},
                                                       {"path": "src/ghost.md"}])
        self.assertIn("_refuse_host_rewritten_bytes(files)", inspect.getsource(build),
                      "the builder stopped checking the bytes it is about to pin")

    def test_builder_refuses_unmeasured_ci_facts(self):
        for prior_run, prior_tests in ((0, 83), (None, 83), (50424937942, 0),
                                       (50424937942, None), (True, 83), (50424937942, True)):
            with self.assertRaises(InvalidContract):
                build(prior_run, prior_tests, VERDICT_REVISION)
        for revision in (None, "", "eb13d1b5", VERDICT_REVISION.upper(), VERDICT_REVISION + "0",
                         50479745799, True):
            with self.subTest(verdict_revision=revision):
                with self.assertRaises(InvalidContract):
                    build(50424937942, 83, revision)

    def test_fbw_ci_facts_are_refused_before_any_git_call(self):
        # The measured facts are checked first, so a refusal cannot touch the tree.
        with mock.patch("oaif.baseline._git", return_value=b"") as probe:
            for pair in ((0, 220), (-1, 220), (None, 220), ("50462631142", 220),
                         (1.5, 220), (True, 220), (50462631142, 0), (50462631142, -3),
                         (50462631142, None), (50462631142, "220"), (50462631142, 22.0),
                         (50462631142, True)):
                with self.subTest(last_settled_verdict_run=pair[0],
                                  last_settled_verdict_tests=pair[1]):
                    with self.assertRaises(InvalidContract):
                        build(pair[0], pair[1], VERDICT_REVISION)
            for revision in ("", "not-a-sha", VERDICT_REVISION.upper(), None, 50479745799):
                with self.subTest(last_settled_verdict_revision=revision):
                    with self.assertRaises(InvalidContract):
                        build(50462631142, 220, revision)
            probe.assert_not_called()

    def test_fbw_dirty_tracked_tree_is_refused_before_the_walk(self):
        calls = []

        def spy(*args):
            calls.append(args)
            return b" M oaif/baseline.py\n"

        with mock.patch("oaif.baseline._git", side_effect=spy):
            with self.assertRaises(InvalidContract):
                build(50462631142, 220, VERDICT_REVISION)
        self.assertEqual(calls, [("status", "--porcelain", "--untracked-files=no")],
                         "a dirty tree must be refused before the inventory is walked")

    def test_fbw_short_revision_survives_the_builder_and_fails_the_record(self):
        # Measured: build() performs no source-revision shape validation; the 40-hex rule is
        # enforced by the schema that verify() applies inside write(). The cited verdict revision
        # is a measured fact and is shape-checked in the builder itself.
        report = load(ROOT / MANIFEST)
        settled = build(report["last_settled_verdict_run"], report["last_settled_verdict_tests"],
                        report["last_settled_verdict_revision"])
        for label, revision in (("short", report["source_revision"][:8]),
                                ("uppercase", report["source_revision"].upper()),
                                ("empty", ""), ("padded", report["source_revision"] + "0")):
            candidate = copy.deepcopy(settled)
            candidate["source_revision"] = revision
            self.assertEqual(build(report["last_settled_verdict_run"],
                                   report["last_settled_verdict_tests"],
                                   report["last_settled_verdict_revision"],
                                   revision)["source_revision"], revision, label)
            with self.subTest(revision=label):
                with self.assertRaises(InvalidContract):
                    verify(candidate)

    def test_fbw_verify_runs_before_any_bytes_are_written(self):
        # write() echoes the revision it pinned and the relation it derived, so the stub must
        # look like a real build() result.
        manifest = {"format": BASELINE_FORMAT,
                    "source_revision": "a" * 40,
                    "last_settled_verdict_run": 1, "last_settled_verdict_tests": 1,
                    "last_settled_verdict_revision": "b" * 40,
                    "verdict_at_source_revision": False,
                    "verdict_revision_relation": RELATION_ANCESTOR,
                    "files": [{"path": "a", "sha256": "0" * 64, "size": 1}]}
        with tempfile.TemporaryDirectory() as directory:
            root = resolver_root(directory)
            target = root / "candidate.json"
            seen = []

            def record(report):
                seen.append((report, target.exists()))
                return {"status": "FROZEN_REVIEW_CANDIDATE"}

            with mock.patch("oaif.contract.ROOT", root), \
                 mock.patch("oaif.baseline.build", return_value=manifest) as built, \
                 mock.patch("oaif.baseline.verify", side_effect=record):
                outcome = write(1, 1, "b" * 40, "a" * 40, "candidate.json")
            self.assertEqual(built.call_args.args, (1, 1, "b" * 40, "a" * 40),
                             "the cited verdict revision and the pinned revision are not separate inputs")
            self.assertEqual([existed for _, existed in seen], [False],
                             "the record was not verified before the bytes landed")
            self.assertEqual(seen[0][0], manifest)
            self.assertTrue(target.is_file())
            self.assertFalse((ROOT / "candidate.json").exists(),
                             "the record target resolved against a root other than the one under test")
            self.assertEqual(target.read_bytes(),
                             (json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
            self.assertEqual(outcome["files_pinned"], len(manifest["files"]))
            self.assertEqual(outcome["last_settled_verdict_revision"], "b" * 40,
                             "the writer echoes something other than the revision it was given")
            self.assertEqual(outcome["verdict_revision_relation"], RELATION_ANCESTOR,
                             "the writer did not report the relation the build derived")

    def test_fbw_refusal_leaves_an_existing_record_untouched(self):
        original = (ROOT / MANIFEST).read_bytes()[:256]
        with tempfile.TemporaryDirectory() as directory:
            root = resolver_root(directory)
            target = root / "candidate.json"
            target.write_bytes(original)
            with mock.patch("oaif.contract.ROOT", root), \
                 mock.patch("oaif.baseline.build", return_value={"files": []}), \
                 mock.patch("oaif.baseline.verify", side_effect=InvalidContract("refused")):
                with self.assertRaises(InvalidContract):
                    write(1, 1, "b" * 40, "a" * 40, "candidate.json")
            self.assertEqual(target.read_bytes(), original,
                             "a refused write truncated the record it replaces")

    def test_fbw_out_target_outside_the_repository_is_refused(self):
        # The freeze record is a repository artifact; a caller-supplied target must not
        # be able to land it elsewhere, and no platform path syntax may bypass that.
        manifest = {"format": BASELINE_FORMAT, "source_revision": "a" * 40, "files": []}
        with tempfile.TemporaryDirectory() as directory:
            root = resolver_root(directory)
            for declared in ("../outside.json", "/tmp/outside.json", "sub/../../escape.json",
                             "sub\\..\\escape.json"):
                with self.subTest(target=declared), \
                     mock.patch("oaif.contract.ROOT", root), \
                     mock.patch("oaif.baseline.build", return_value=manifest), \
                     mock.patch("oaif.baseline.verify", return_value={}):
                    with self.assertRaises(InvalidContract):
                        write(1, 1, "b" * 40, "a" * 40, declared)
            self.assertEqual([item.name for item in root.iterdir() if not item.is_dir()], [],
                             "a refused target still received manifest bytes")
            for name in ("outside.json", "escape.json"):
                self.assertFalse((ROOT / name).exists(),
                                 f"a refused target landed in the checkout instead: {name}")


class VerdictAttestsOnlyItsOwnLineage(unittest.TestCase):
    """A cited settled run is evidence for the lineage it settled on, and the record must say which.

    The manifest excludes itself, so the run it cites necessarily settled at an earlier commit.
    These checks keep that statement derived from the two recorded revisions rather than from a
    field name, and refuse a record that cites a run sitting outside the pinned lineage.
    """

    def record(self, verdict, source, relation, flag, **overrides):
        """A record shape carrying the supplied revisions, for a refusal or a derivation."""
        manifest = {"format": BASELINE_FORMAT, "status": "FROZEN_REVIEW_CANDIDATE",
                    "source_revision": source, "last_settled_verdict_run": VERDICT_RUN,
                    "last_settled_verdict_tests": VERDICT_TESTS,
                    "last_settled_verdict_revision": verdict,
                    "verdict_at_source_revision": flag, "verdict_revision_relation": relation,
                    "counts": {key: 0 for key in COUNTS},
                    "files": [{"path": "README.md", "sha256": "0" * 64, "size": 1}]}
        manifest.update(overrides)
        return manifest

    def test_fbw_relation_follows_the_recorded_pair_and_its_direction(self):
        self.assertEqual(len(set(VERDICT_RELATIONS)), 4, VERDICT_RELATIONS)
        self.assertEqual(sorted(read_local_schema("baseline.schema.json")
                                ["properties"]["verdict_revision_relation"]["enum"]),
                         sorted(VERDICT_RELATIONS),
                         "the derived set and the admitted set are not the same set")
        head = git_sha("rev-parse", "HEAD")
        self.assertEqual(verdict_relation(head, head), RELATION_EQUAL,
                         "the pinned revision read against itself is equality, and that needs no git")
        for unreadable in ("", "a" * 39, "A" * 40, head[:7], None, VERDICT_RUN, True):
            with self.subTest(last_settled_verdict_revision=unreadable):
                self.assertEqual(verdict_relation(unreadable, head), RELATION_UNDETERMINED,
                                 "an unreadable revision may not yield a conclusion")
        self.assertEqual(verdict_relation("a" * 40, head), RELATION_UNDETERMINED,
                         "a commit this checkout cannot name must not be read as related")
        code, shallow = git_status_text("rev-parse", "--is-shallow-repository")
        self.assertEqual((code, shallow in ("true", "false")), (0, True))
        parent = git_sha("rev-parse", "HEAD^")
        if verdict_relation(parent, head) is RELATION_UNDETERMINED:
            # A shallow CI clone cannot read the parent object; the reading above is the
            # honest report, and nothing here concludes the two revisions are unrelated.
            self.assertEqual(shallow, "true",
                             "an ancestor pair was unreadable in a clone that is not shallow")
        else:
            self.assertEqual(verdict_relation(parent, head), RELATION_ANCESTOR,
                             "the parent commit does not read as an ancestor of its own child")
            self.assertEqual(verdict_relation(head, parent), RELATION_DIVERGENT,
                             "a child does not sit in its own parent's past: direction is read, "
                             "not assumed")

    def test_fbw_derived_fields_follow_the_inputs_and_carry_no_retired_spelling(self):
        def stub(*args):
            # The census refuses an empty inventory, so the stub answers ls-files with the one
            # path the walk excludes anyway. An empty reply here would fire that guard rather than
            # reach the derived fields this case measures.
            return (MANIFEST + "\0").encode("utf-8") if args[0] == "ls-files" else b""

        with mock.patch("oaif.baseline._git", side_effect=stub), \
             mock.patch("oaif.baseline._git_rc", return_value=0):
            behind = build(VERDICT_RUN, VERDICT_TESTS, "b" * 40, "a" * 40)
            settled = build(VERDICT_RUN, VERDICT_TESTS, "a" * 40, "a" * 40)
        for name in RETIRED_KEYS:
            self.assertNotIn(name, behind, "the writer still emits a retired key")
        self.assertEqual(behind["last_settled_verdict_revision"], "b" * 40)
        self.assertEqual(behind["source_revision"], "a" * 40)
        self.assertIs(behind["verdict_at_source_revision"], False,
                      "the derived equality must follow the two revisions it was given")
        self.assertEqual(behind["verdict_revision_relation"], RELATION_ANCESTOR)
        self.assertIs(settled["verdict_at_source_revision"], True)
        self.assertEqual(settled["verdict_revision_relation"], RELATION_EQUAL,
                         "the same revision on both sides cannot read as anything but equal")

    def test_fbw_record_that_overstates_what_the_cited_run_attests_is_refused(self):
        # Each case states one overreach and nothing more, so the refusal names the overreach.
        overreach = (
            ("b" * 40, "a" * 40, RELATION_ANCESTOR, True, "claims the run settled at the frozen revision"),
            ("a" * 40, "a" * 40, RELATION_EQUAL, False, "denies an equality the record itself shows"),
            ("a" * 40, "a" * 40, "QUALIFIED_BY_PRIOR_RUN", True, "relation outside the closed set"),
            ("a" * 40, "a" * 40, RELATION_EQUAL, "true", "relation stated as a token, not a reading"),
        )
        for verdict, source, relation, flag, why in overreach:
            with self.subTest(claim=why):
                with self.assertRaises(InvalidContract):
                    recheck_verdict_relation(self.record(verdict, source, relation, flag))
        # a divergent citation is refused from the recorded value alone, with no history to consult
        with mock.patch("oaif.baseline.verdict_relation", return_value=RELATION_UNDETERMINED):
            with self.assertRaises(InvalidContract):
                recheck_verdict_relation(self.record("b" * 40, "a" * 40, RELATION_DIVERGENT, False))
            # and an absent history degrades to a report, not to a conclusion or a pass-by-silence
            degraded = recheck_verdict_relation(
                self.record("b" * 40, "a" * 40, RELATION_ANCESTOR, False))
            self.assertEqual(degraded, {"relation": RELATION_UNDETERMINED,
                                        "history_present": False})
        with mock.patch("oaif.baseline.verdict_relation", return_value=RELATION_ANCESTOR):
            with self.assertRaises(InvalidContract):
                recheck_verdict_relation(self.record("a" * 40, "a" * 40, RELATION_EQUAL, True))

    def test_fbw_builder_refuses_a_cited_run_outside_the_pinned_lineage(self):
        def git_rc(*args):
            return 0 if args[0] == "cat-file" else 1

        with mock.patch("oaif.baseline._git_rc", side_effect=git_rc), \
             mock.patch("oaif.baseline._git", return_value=b""), \
             mock.patch("oaif.baseline.tracked_paths") as walked:
            with self.assertRaises(InvalidContract):
                build(VERDICT_RUN, VERDICT_TESTS, "b" * 40, "a" * 40)
        walked.assert_not_called()

    def test_fbw_retired_prior_ci_spelling_is_not_a_valid_record(self):
        good = self.record("a" * 40, "a" * 40, RELATION_EQUAL, True)
        structural(good, "baseline.schema.json")
        renamed = copy.deepcopy(good)
        for retired, current in zip(RETIRED_KEYS, ("last_settled_verdict_run",
                                                   "last_settled_verdict_tests")):
            renamed[retired] = renamed.pop(current)
        with self.assertRaises(InvalidContract):
            structural(renamed, "baseline.schema.json")
        both = copy.deepcopy(good)
        both["prior_ci_run"] = both["last_settled_verdict_run"]
        with self.assertRaises(InvalidContract):
            structural(both, "baseline.schema.json")
        for dropped in ("last_settled_verdict_revision", "verdict_at_source_revision",
                        "verdict_revision_relation", "last_settled_verdict_tests"):
            partial = copy.deepcopy(good)
            del partial[dropped]
            with self.subTest(absent=dropped):
                with self.assertRaises(InvalidContract):
                    structural(partial, "baseline.schema.json")

    def test_fbw_shipped_record_cannot_be_valid_while_it_names_a_retired_key(self):
        # Interim state, stated rather than hidden: the freeze record is re-pinned by the
        # orchestrator as the final commit of the programme, so the record on disk still uses the
        # retired spelling and is refused by the renamed authority. Once it is re-pinned, the
        # same case asserts the current spelling is present instead.
        shipped = load(ROOT / MANIFEST)
        if set(shipped) & set(RETIRED_KEYS):
            with self.assertRaises(InvalidContract):
                structural(shipped, "baseline.schema.json")
        else:
            for name in ("last_settled_verdict_run", "last_settled_verdict_tests",
                         "last_settled_verdict_revision", "verdict_at_source_revision",
                         "verdict_revision_relation"):
                self.assertIn(name, shipped, f"the re-pinned record does not publish {name}")
            self.assertEqual(recheck_verdict_relation(shipped)["relation"],
                             shipped["verdict_revision_relation"],
                             "the record's cited relation is not what this checkout derives")


if __name__ == "__main__":
    unittest.main()
