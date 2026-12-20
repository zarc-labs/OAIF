import copy
import hashlib
import os
import pathlib
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from jsonschema import Draft202012Validator
from oaif import qualification
from oaif.catalog import entries
from oaif.contract import InvalidContract, ROOT, read_local_schema
from oaif.qualification import (CAMPAIGNS, IDENTITY_FIELDS, NOT_RECORDED, UNCORROBORATED,
                                assess, template)

FIXED_STAMP = "2000-01-01T00:00:00Z"  # fixture instant; these tests claim no real observation


def link_onto(name, source, directory):
    """A second name for bytes the intake must refuse to read through, on either platform.

    The guarantee under test is that the artifact is read from the object the caller named, so the
    fixture has to be a link rather than the file. POSIX makes that a symlink to the artifact.
    Windows refuses an unprivileged file symlink (WinError 1314) but lets any user make a junction,
    which is the same class of name: a reparse point whose handle does not describe the artifact. The
    platform split is stated here instead of in a skipped test, because a skipped intake test is an
    intake that was never measured.
    """
    link = pathlib.Path(name)
    if os.name == "nt":
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(directory)],
                       capture_output=True, check=True)
    else:
        os.symlink(str(source), str(link))
    return link


def record(report):
    """Fill every mandated evidence slot with explicitly synthetic fixture values."""
    report.update(
        target_version="synthetic-edition",
        contract={"id": "org.example.fixture", "version": "1.0.0", "sha256": "1" * 64},
        implementation={"name": "fixture", "version": "1", "source_sha256": "2" * 64},
        environment="synthetic local test",
        producer={"state": "RECORDED", "name": "synthetic fixture producer", "kind": "TOOL", "self_attested": True},
        consumer={"state": "RECORDED", "name": "synthetic fixture consumer", "kind": "TOOL", "self_attested": True},
        platform={"state": "RECORDED", "name": "synthetic local platform", "version": "0"},
        compiler_build={"state": "RECORDED", "name": "synthetic build", "version": "0"},
        transport={"state": "RECORDED", "name": "synthetic loopback", "version": "0"},
        configuration={"state": "RECORDED", "name": "synthetic configuration", "version": "0"},
        test_version={"state": "RECORDED", "name": "synthetic test vectors", "version": "0"},
        binding_hashes={"state": "NONE_DECLARED", "entries": []},
        timestamps={"evidence_collected": FIXED_STAMP, "record_asserted": FIXED_STAMP},
        failures=[], not_run_checks=[],
        # example.invalid is reserved by RFC 2606, so this cannot name a real person.
        approver={"identity": "synthetic fixture reviewer <reviewer@example.invalid>",
                  "role": "synthetic fixture role", "basis": "INDEPENDENT_HUMAN",
                  "authorization": "NOT_GRANTED", "timestamp": FIXED_STAMP, "statement_artifact": "fixture"},
    )
    for name in CAMPAIGNS:
        report["campaigns"][name] = {
            "state": "PASS", "description": "fixture only", "artifacts": ["fixture"],
            "results": [{"metric": "fixture", "value": "0", "unit": "count", "observed_at": FIXED_STAMP}],
        }
    return report


class QualificationChecks(unittest.TestCase):
    def test_all_targets_get_blocked_template(self):
        Draft202012Validator.check_schema(read_local_schema("qualification.schema.json"))
        for entry in entries():
            with self.subTest(target=entry["id"]):
                result = assess(template(entry["id"]))
                self.assertEqual(result["status"], "BLOCKED")
                self.assertEqual(set(result["incomplete_campaigns"]), set(CAMPAIGNS))
                self.assertEqual(result["approval"], "NOT_ASSESSED")
        with self.assertRaises(InvalidContract):
            template("UNKNOWN")

    def test_template_reports_every_mandated_identification_unrecorded(self):
        report = template("CAN-FD")
        result = assess(report)
        self.assertEqual(result["not_run_campaigns"], sorted(CAMPAIGNS))
        self.assertEqual(set(result["missing_evidence_fields"]),
                         set(IDENTITY_FIELDS) | {"timestamps.evidence_collected",
                                                 "timestamps.record_asserted", "approver"})
        self.assertEqual(result["approver_basis"], "NOT_RECORDED")
        self.assertEqual(result["self_attested_identities"], [])
        # Nothing is invented: no campaign is measured and no stamp is fabricated.
        for campaign in report["campaigns"].values():
            self.assertEqual(campaign["results"], [])
            self.assertNotEqual(campaign["state"], "PASS")
        for value in report["timestamps"].values():
            self.assertEqual(value, NOT_RECORDED)
        for value in report["approver"].values():
            self.assertIn(value, (NOT_RECORDED, "NOT_GRANTED", None))

    def test_artifacts_verified_but_approval_never_inferred(self):
        report = record(template("CAN-FD"))
        content = b"synthetic test result; not real qualification"
        report["artifacts"]["fixture"] = {"size":len(content),"sha256":hashlib.sha256(content).hexdigest()}
        self.assertEqual(assess(report)["missing_artifact_ids"], ["fixture"])
        self.assertEqual(assess(report)["status"], "BLOCKED")
        with tempfile.TemporaryDirectory() as directory:
            p = pathlib.Path(directory)/"artifact.txt"
            p.write_bytes(content)
            outcome = assess(report, {"fixture":p})
            # record() pins the contract with a hex string no bytes produce, so verified
            # artifact bytes cannot make this record review-ready: the pin stays unresolved.
            # The corroborated path is proven by tests/test_assurance_evidence.py.
            self.assertEqual(outcome["status"], "BLOCKED")
            self.assertEqual(outcome["contract_pin_state"], UNCORROBORATED)
            self.assertEqual(outcome["release_eligibility"],"BLOCKED")
            self.assertEqual(outcome["approval"],"NOT_ASSESSED")
            self.assertEqual(outcome["approver_basis"], "INDEPENDENT_HUMAN")
            self.assertEqual(outcome["self_attested_identities"], ["consumer", "producer"])
            with self.assertRaises(InvalidContract):
                assess(report, {"unexpected":p})
            symlink = link_onto(p.with_name("link"), p, pathlib.Path(directory))
            with self.assertRaises(InvalidContract):
                assess(report, {"fixture":symlink})
            p.write_bytes(b"tampered test")
            with self.assertRaises(InvalidContract):
                assess(report, {"fixture":p})

    def test_exact_contract_pin_and_hash(self):
        base = template("CAN-FD")
        base["contract"] = {"id":"org.example.fixture","version":"1.0.0","sha256":"1"*64}
        self.assertEqual(assess(base)["status"], "BLOCKED")
        for field, invalid in (("id","example"),("version","1"),("sha256","1"*64+"\n")):
            changed = copy.deepcopy(base)
            changed["contract"][field] = invalid
            with self.assertRaises(InvalidContract):
                assess(changed)

    def test_reject_stale_catalog_and_unsubstantiated_assertions(self):
        base = template("CAN-FD")
        changed = copy.deepcopy(base)
        changed["catalog_sha256"] = "0"*64
        with self.assertRaises(InvalidContract):
            assess(changed)
        changed = copy.deepcopy(base)
        changed["campaigns"][CAMPAIGNS[0]]["state"] = "PASS"
        with self.assertRaises(InvalidContract):
            assess(changed)
        changed = copy.deepcopy(base)
        changed["campaigns"][CAMPAIGNS[0]]["description"] = NOT_RECORDED
        with self.assertRaises(InvalidContract):
            assess(changed)
        changed = copy.deepcopy(base)
        changed["artifacts"]["unused"] = {"sha256":"0"*64,"size":0}
        with self.assertRaises(InvalidContract):
            assess(changed)


class SecureIntake(unittest.TestCase):
    """Each guarantee the byte-identity intake claims, proved on the host that runs it.

    A recorded ``sha256`` is only as honest as the open behind it: an intake that follows a symlink,
    blocks on a device, or measures the name again after reading rather than the object it read turns
    a fabricated artifact into verified evidence (specification/assurance.md:17). These cases read
    real names off this filesystem instead of trusting either platform half, and the shared sequence
    is additionally driven with a stand-in object so the disagreement and bound refusals are reached
    with byte counts a real file would not supply. The Windows decision table is exercised as
    arithmetic over reported attributes, so a Linux host runs those branches too rather than treating
    them as untestable.
    """

    class Sequence:
        """An artifact whose re-descriptions and reads are exactly what the case handed it."""

        def __init__(self, states, chunks):
            self.states = list(states)
            self.chunks = list(chunks)
            self.reads = []
            self.closed = 0

        def state(self):
            return self.states.pop(0)

        def read(self, size):
            self.reads.append(size)
            return self.chunks.pop(0) if self.chunks else b""

        def close(self):
            self.closed += 1

    class Info:
        """The part of an ``lstat`` result the intake consults, without needing a real one."""

        def __init__(self, mode, ino=7, attributes=0, reparse_tag=0):
            self.st_mode = mode
            self.st_ino = ino
            self.st_file_attributes = attributes
            self.st_reparse_tag = reparse_tag

    def drive(self, states, chunks, ceiling=qualification.MAX_EVIDENCE_BYTES):
        """Run the shared sequence against a stand-in object, returning it for inspection."""
        artifact = SecureIntake.Sequence(states, chunks)
        with mock.patch.object(qualification, "artifact_backend", lambda: lambda path: artifact):
            with mock.patch.object(qualification, "MAX_EVIDENCE_BYTES", ceiling):
                return artifact, qualification.file_identity(pathlib.Path("named-by-the-caller"))

    def refused(self, states, chunks, ceiling=qualification.MAX_EVIDENCE_BYTES):
        artifact = SecureIntake.Sequence(states, chunks)
        with mock.patch.object(qualification, "artifact_backend", lambda: lambda path: artifact):
            with mock.patch.object(qualification, "MAX_EVIDENCE_BYTES", ceiling):
                with self.assertRaises(InvalidContract) as caught:
                    qualification.file_identity(pathlib.Path("named-by-the-caller"))
        return artifact, str(caught.exception)

    def test_intake_admits_only_the_named_regular_file(self):
        content = b"artifact bytes"
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            plain = root / "artifact.bin"
            plain.write_bytes(content)
            self.assertEqual(qualification.file_identity(plain),
                             {"sha256": hashlib.sha256(content).hexdigest(), "size": len(content)})
            hard = root / "second-name.bin"
            try:
                os.link(plain, hard)
            except OSError:
                pass  # a filesystem without hard links cannot supply this name; the claim is not made
            else:
                self.assertEqual(qualification.file_identity(hard)["sha256"],
                                 hashlib.sha256(content).hexdigest())

    def test_intake_refuses_a_directory_a_device_and_a_second_name(self):
        """The names an artifact cannot be, taken from the filesystem rather than from a mock."""
        content = b"artifact bytes"
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            plain = root / "artifact.bin"
            plain.write_bytes(content)
            link = link_onto(root / "link", plain, root)
            for label, target, reason in (("directory", root, "regular artifacts"),
                                          ("device", os.devnull, "regular artifacts"),
                                          ("reparse", link, "regular artifacts"),
                                          ("absent", root / "absent.bin", "not readable")):
                with self.subTest(name=label):
                    with self.assertRaises(InvalidContract) as caught:
                        qualification.file_identity(target)
                    self.assertIn(reason, str(caught.exception))
            self.assertEqual(qualification.file_identity(plain)["size"], len(content))

    def test_intake_refuses_bytes_that_disagree_with_the_opened_object(self):
        """The recheck compares the object, so a read that does not match its own description fails."""
        states = [{"size": 6, "write": 1}, {"size": 6, "write": 1}]
        artifact, outcome = self.drive(states, [b"abcdef"])
        self.assertEqual(outcome, {"sha256": hashlib.sha256(b"abcdef").hexdigest(), "size": 6})
        self.assertEqual(artifact.closed, 1, "the intake left the object open after reading it")
        for label, before, after, chunks in (
                ("grew during the read", {"size": 6, "write": 1}, {"size": 6, "write": 1},
                 [b"abcdefgh"]),
                ("shrank during the read", {"size": 6, "write": 1}, {"size": 6, "write": 1},
                 [b"abc"]),
                ("rewritten while read", {"size": 6, "write": 1}, {"size": 6, "write": 2},
                 [b"abcdef"])):
            with self.subTest(case=label):
                artifact, message = self.refused([before, after], chunks)
                self.assertIn("changed during reading", message)
                self.assertEqual(artifact.closed, 1)

    def test_intake_bounds_an_artifact_before_and_while_reading_it(self):
        """A declared ceiling refuses a name without reading it, and growth past it refuses mid-read."""
        artifact, message = self.refused([{"size": 40, "write": 1}, {"size": 40, "write": 1}],
                                         [b"x"], ceiling=8)
        self.assertIn("invalid artifact type or size", message)
        self.assertEqual(artifact.reads, [], "the size bound read the artifact instead of refusing it")
        artifact, message = self.refused([{"size": 8, "write": 1}, {"size": 8, "write": 1}],
                                         [b"xxxx", b"xxxx", b"xxxx"], ceiling=8)
        self.assertIn("exceeds size limit", message)
        with tempfile.TemporaryDirectory() as directory:
            plain = pathlib.Path(directory) / "artifact.bin"
            plain.write_bytes(b"123456789")
            with mock.patch.object(qualification, "MAX_EVIDENCE_BYTES", 8):
                with self.assertRaises(InvalidContract):
                    qualification.file_identity(plain)
            plain.write_bytes(b"12345678")
            with mock.patch.object(qualification, "MAX_EVIDENCE_BYTES", 8):
                self.assertEqual(qualification.file_identity(plain)["size"], 8)

    def test_windows_refusal_table_names_every_rejected_name(self):
        """Each attribute combination the Windows half must reject, decided without a handle."""
        regular = self.Info(stat.S_IFREG | 0o600)
        described = {"file_attributes": 0x20, "size": 6, "write": 1, "index": 7}
        self.assertIsNone(qualification.windows_refusal(regular, 1, described, 1234),
                          "positive control: a regular disk artifact is refused by the table")
        cases = (
            ("symlink", self.Info(stat.S_IFLNK | 0o777), 1, described, 1234),
            ("junction attributes", self.Info(stat.S_IFREG | 0o600, attributes=0x410), 1,
             described, 1234),
            ("reparse tag", self.Info(stat.S_IFREG | 0o600, reparse_tag=0xA0000003), 1,
             described, 1234),
            ("directory", self.Info(stat.S_IFDIR | 0o777), 1, described, 1234),
            ("character device", regular, 2, described, 1234),
            ("unknown type", regular, 0, described, 1234),
            ("no handle", regular, None, described, None),
            ("handle describes nothing", regular, 1, None, 1234),
            ("handle reports a reparse point", regular, 1,
             dict(described, file_attributes=0x400), 1234),
            ("handle reports a directory", regular, 1,
             dict(described, file_attributes=0x10), 1234),
            ("handle is a different object", regular, 1, dict(described, index=8), 1234),
        )
        for label, info, file_type, state, handle in cases:
            with self.subTest(name=label):
                refusal = qualification.windows_refusal(info, file_type, state, handle)
                self.assertIsNotNone(refusal, f"{label} is admitted as an artifact")
                self.assertIn(refusal, ("only non-symlink regular artifacts allowed",
                                        "invalid artifact type or size",
                                        "artifact name and handle describe different objects"))
        self.assertIsNone(qualification.windows_refusal(self.Info(stat.S_IFREG | 0o600, ino=0),
                                                        1, described, 1234),
                          "a filesystem reporting no file index must still admit the artifact")

    def test_backend_selection_is_this_platform_half_only(self):
        """Exactly one intake half runs here, and both halves keep the same three-part shape."""
        backend = qualification.artifact_backend()
        self.assertIn(backend, (qualification._WindowsArtifact, qualification._PosixArtifact))
        self.assertEqual(backend is qualification._WindowsArtifact, os.name == "nt")
        for half in (qualification._WindowsArtifact, qualification._PosixArtifact):
            with self.subTest(half=half.__name__):
                self.assertTrue(all(callable(getattr(half, verb, None))
                                    for verb in ("state", "read", "close")))
                self.assertTrue(issubclass(half, qualification._Artifact))
        # Positive control: the half selected here is the one that actually reads on this host.
        with tempfile.TemporaryDirectory() as directory:
            plain = pathlib.Path(directory) / "artifact.bin"
            plain.write_bytes(b"selected")
            artifact = backend(plain)
            try:
                self.assertEqual(artifact.state()["size"], 8)
                self.assertEqual(artifact.read(8), b"selected")
            finally:
                artifact.close()

    def test_as_secure_intake_refusal_names_capability_host_and_remedy(self):
        """OAIF-QA-006: the platform-precondition refusal must be actionable, not opaque.

        The guard in ``file_identity`` is the whole platform boundary of the evidence intake:
        a host whose ``open`` lacks no-follow semantics is turned away by a raise naming the
        missing flags, the detected host and where the boundary and its remedy are recorded.
        It stays fail-closed: the intake degrades to no weaker read and no warning. The guard
        is forced on hosts that do provide the flags by hiding them from ``os`` for the call,
        so one shape is pinned both on the recorded Linux runners and on a Windows host where
        the precondition is genuinely unmet.
        """
        flags = ("O_NONBLOCK", "O_NOFOLLOW")
        saved = {flag: getattr(os, flag) for flag in flags if hasattr(os, flag)}
        host_had_flags = len(saved) == len(flags)
        with tempfile.TemporaryDirectory() as directory:
            artifact = pathlib.Path(directory) / "artifact.txt"
            artifact.write_bytes(b"synthetic fixture bytes; never intake evidence")
            try:
                for flag in saved:
                    delattr(os, flag)
                self.assertFalse(all(hasattr(os, flag) for flag in flags),
                                 "hiding the flags from os must defeat the guard's precondition")
                with self.assertRaises(InvalidContract) as caught:
                    qualification.file_identity(artifact)
            finally:
                for flag, value in saved.items():
                    setattr(os, flag, value)
        self.assertEqual(all(hasattr(os, flag) for flag in flags), host_had_flags,
                         "the host's own flag availability must be restored untouched")
        message = str(caught.exception)
        self.assertTrue(message.startswith("qualification: "), message)
        for token in ("os.O_NONBLOCK", "os.O_NOFOLLOW", "no-follow", sys.platform,
                      "governance/design-freeze.md"):
            self.assertIn(token, message)

    def test_as_platform_matrix_agrees_with_this_host_measurement(self):
        """OAIF-QA-006: the documented boundary must be derived, not hand-asserted.

        ``governance/design-freeze.md`` carries the supported-platform matrix of the secure
        intake precondition. This test re-measures the running host's own row on every run, so
        a stale, asserted or not-measured cell on a host that can measure fails here. Rows for
        other hosts must cite a provenance this tree itself records (a dated local measurement,
        or a hosted run id present in ``governance/verification.md``) unless they read as not
        measured, and no row may imply intake assurance or platform support it does not record:
        a row whose precondition is unmet or unmeasured must say the assurance was not measured.
        """
        freeze = (ROOT / "governance" / "design-freeze.md").read_text(encoding="utf-8")
        ledger = (ROOT / "governance" / "verification.md").read_text(encoding="utf-8")
        row = re.compile(r"^\|\s*`(linux|win32|darwin)`\s*\|([^|]*)\|([^|]*)\|([^|]*)\|\s*$")
        rows = {}
        for line in freeze.splitlines():
            match = row.match(line)
            if match:
                self.assertNotIn(match.group(1), rows, f"duplicate matrix row for {match.group(1)}")
                rows[match.group(1)] = tuple(cell.strip().lower() for cell in match.groups()[1:])
        self.assertEqual(sorted(rows), ["darwin", "linux", "win32"],
                         "the matrix must carry exactly one row for each scoped host")
        self.assertIn(sys.platform, rows,
                      f"the matrix scopes no row for the running host {sys.platform!r}")
        flags = ("O_NONBLOCK", "O_NOFOLLOW")
        live = "present" if all(hasattr(os, flag) for flag in flags) else "absent"
        for host, (claim, method, assurance) in rows.items():
            with self.subTest(host=host):
                self.assertIn(claim, ("present", "absent", "not measured"))
                if host == sys.platform:
                    self.assertEqual(claim, live,
                                     f"the {host} row must state what this host measures")
                if claim != "present":
                    self.assertIn("not measured", method + " " + assurance,
                                  f"an unmet or unmeasured {host} row cannot imply intake assurance")
                if host != sys.platform and claim != "not measured":
                    provenance = (re.search(r"\d{4}-\d{2}-\d{2}", method) is not None
                                  or any(run in ledger for run in re.findall(r"\d{6,}", method)))
                    self.assertTrue(provenance,
                                    f"the {host} row asserts {claim} with no provenance this tree records")
                self.assertTrue("not supported" in assurance or "no platform-support claim" in assurance
                                or "not measured" in assurance,
                                f"the {host} row must withhold any platform-support claim")


if __name__ == "__main__":
    unittest.main()
