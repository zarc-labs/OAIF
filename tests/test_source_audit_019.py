# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Structural integrity of source audit slice 019, not semantic qualification."""
import json
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SourceAudit019Tests(unittest.TestCase):
    def test_scope_and_links(self):
        m = json.loads((ROOT / "governance/source-audit-019.json").read_text())
        q = json.loads((ROOT / "requirements/draft-increment-01/candidates.json").read_text())
        self.assertIs(m["normative_admission"], False)
        ids = {r["id"] for r in q["records"]}
        sources = {r["repository"]: r["commit"] for r in m["source_revisions"]}
        self.assertEqual(len(sources), 3)
        seen = set()
        for row in m["entries"]:
            key = row["repository"], row["path"]
            self.assertNotIn(key, seen)
            seen.add(key)
            self.assertEqual(row["commit"], sources[row["repository"]])
            self.assertRegex(row["git_blob"], r"^[0-9a-f]{40}$")
            self.assertIn(row["coverage"], ("FULL_CONTENT", "SELECTED_SECTIONS"))
            self.assertTrue(row["observation"].strip())
        self.assertEqual(len(seen), 21)
        for f in m["findings"]:
            self.assertLessEqual(set(f["requirements"]), ids)
            self.assertEqual(f["status"], "OPEN_REVIEW_REQUIRED")
            self.assertTrue(f["next"].strip())

    def test_local_pins(self):
        m = json.loads((ROOT / "governance/source-audit-019.json").read_text())
        for row in m["entries"]:
            if row["repository"] == "zarc-labs/OAIF":
                if (row["path"] == "api/oaif/review_numeric.h"
                        and row["git_blob"] == "689bdf4b93f593085d274f9c495aec76291329a5"):
                    # The bindings/SDK repair wave (OAIF-B01/B04/B07) added
                    # comments only: the ownership, destination-preservation,
                    # purity/threading, rounding and ABI-disclaimer contract of the
                    # header, plus a note per declaration. What the audit observed
                    # is re-checked below rather than assumed: still exactly three
                    # oaif_review_* declarations and three status-code macros,
                    # source-level only, and no new declaration. Reproduce the
                    # audited blob at the audit commit, then require the exact
                    # reviewed successor; any other drift still fails.
                    audited = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        row["commit"] + ":" + row["path"],
                    ]).decode().strip()
                    self.assertEqual(audited, row["git_blob"])
                    blob = subprocess.check_output(
                        ["git", "-C", str(ROOT), "rev-parse", ":" + row["path"]]
                    ).decode().strip()
                    self.assertEqual(blob, "3648e512f6cdc25499f0f98cb1baf44562f367b5")
                    text = (ROOT / "api/oaif/review_numeric.h").read_text(encoding="ascii")
                    self.assertEqual(len(re.findall(
                        r"^int32_t oaif_review_", text, re.MULTILINE)), 3)
                    self.assertEqual(len(re.findall(
                        r"^#define OAIF_REVIEW_(?:OK|INVALID|OVERFLOW)",
                        text, re.MULTILINE)), 3)
                    continue
                if (row["path"] == "conformance/check_numeric_native.py"
                        and row["git_blob"] == "27237059e21b46d86d73160a2ab9ae112acbc625"):
                    # The portability fix wave added explicit UTF-8 fixture
                    # reads after this audit was frozen, and the bindings/SDK
                    # repair wave (OAIF-B06) then replaced the hardcoded `cc` and
                    # `c++` invocations with PATH resolution over the same
                    # cc/gcc/clang and c++/g++/clang++ candidates
                    # tests/test_counter_sdk_review.py already uses, so the module
                    # runs on a host without `cc`. Neither wave changes what the
                    # audit observed: shared vector execution, the C++ check and
                    # the 256 deterministic differential cases remain, and no
                    # outcome rule was altered. Reproduce the audited blob at the
                    # audit commit, then require the exact reviewed successor; any
                    # other drift still fails.
                    audited = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        row["commit"] + ":" + row["path"],
                    ]).decode().strip()
                    self.assertEqual(audited, row["git_blob"])
                    blob = subprocess.check_output(
                        ["git", "-C", str(ROOT), "rev-parse", ":" + row["path"]]
                    ).decode().strip()
                    self.assertEqual(blob, "d7977d30ed4d4d355aa389796cbeb45883cfd2bf")
                    continue
                if (row["path"] == "tests/test_observation_profile.py"
                        and row["git_blob"] == "fc109d818f9120827d7537bfe099a59b028667ad"):
                    # The 2026-12-18 verification-bundle disposition work added one
                    # marker comment line above the cited executing case, in the form
                    # "Verification-bundle disposition binding: executing case for
                    # OAIF-REQ-CNNN (see conformance/verification_disposition.py)". The
                    # audited observation - Python/schema parity and no mutation - is
                    # the same code the audit read. Reproduce the audited blob at the
                    # audit commit, then require the exact reviewed successor; any other
                    # drift still fails.
                    audited = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        row["commit"] + ":" + row["path"],
                    ]).decode().strip()
                    self.assertEqual(audited, row["git_blob"])
                    blob = subprocess.check_output(
                        ["git", "-C", str(ROOT), "rev-parse", ":" + row["path"]]
                    ).decode().strip()
                    self.assertEqual(blob, "beb0cacf5e5f1d276acd557fb1908db64e71a62a")
                    continue
                if (row["path"] == "specifications/draft-common-vocabulary.md"
                        and row["git_blob"] == "d2f28d04cec903f2a7480d01fc19f70b1a843bd0"):
                    # The RFC 2119/817 keywords wave (owner-directed) added
                    # the normative-keywords section, the sole-normative-
                    # language policy and the uniform specification header
                    # block to the vocabulary draft after this audit was
                    # frozen. The 2026-12-18 standards-citation wave (finding
                    # OAIF-S13) then inserted one additive section, "Rights
                    # notice for the RFC-derived text above", which carries the
                    # IETF Trust / BCP 78 attribution for the reproduced keyword
                    # definitions and routes the unresolved redistribution
                    # question to governance/rfc-keyword-rights-review.json and
                    # LICENSING.md. No keyword definition, policy statement or
                    # admission caveat was reworded, and the notice states
                    # expressly that recording it is not a rights clearance.
                    # Reproduce the audited blob at the audit commit, then
                    # require the exact reviewed successor; any other drift
                    # still fails.
                    audited = subprocess.check_output([
                        "git", "-C", str(ROOT), "rev-parse",
                        row["commit"] + ":" + row["path"],
                    ]).decode().strip()
                    self.assertEqual(audited, row["git_blob"])
                    blob = subprocess.check_output(
                        ["git", "-C", str(ROOT), "rev-parse", ":" + row["path"]]
                    ).decode().strip()
                    self.assertEqual(blob, "8af880087f1c80db0a31f004fe6f15c999c959fe")
                    continue
                blob = subprocess.check_output(
                    ["git", "-C", str(ROOT), "rev-parse", ":" + row["path"]]
                ).decode().strip()
                self.assertEqual(blob, row["git_blob"])
