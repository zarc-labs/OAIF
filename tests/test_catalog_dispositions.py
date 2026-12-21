"""Disposition locks for the dated records under ``research/`` recorded 2026-12-21.

``research/dlt-exclusion-disposition-2026-12-21.md`` records DLT as a deliberate exclusion with no
catalogue row, and ``research/catalog-test-inventory-2026-12-21.md`` records the measured
test-coverage classification of every ``bindings/catalog.json`` row, including the FlexRay/FIBEX
row's name-only disposition (decision D-05). ``research/sovd-attribution-amendment-2026-12-21.md``
records the drafted SOVD attribution amendment — ISO 17978 and Eclipse OpenSOVD naming for the
``SOVD`` row, filed as issue #344 — as a draft beside the OTX/SOVD slice plan in
``research/otx-sovd-slice-plan-2026-12-21.md``, which this module does not lock: the plan admits
no slice, and the inventory lock below already trips if either diagnostic row moves state. These
locks hold the measurements the records rest on, so a future change cannot silently reverse a
recorded decision: landing an implementation or admitting a row must move the catalogue row, the
catalogue census and the dated record together. Every absence asserted here runs a positive
control in the same block, because an empty probe result is only a measurement when the same probe
is shown to find what exists. This module names the technologies it locks, so the tests-surface
scans below exclude it by name and say so.
"""

import json
import re
import unittest
from pathlib import Path

from oaif import models
from oaif.contract import ROOT

CATALOG = ROOT / "bindings" / "catalog.json"
DLT_RECORD = ROOT / "research" / "dlt-exclusion-disposition-2026-12-21.md"
INVENTORY_RECORD = ROOT / "research" / "catalog-test-inventory-2026-12-21.md"
AMENDMENT_RECORD = ROOT / "research" / "sovd-attribution-amendment-2026-12-21.md"
PROVENANCE = "DELEGATED_AGENT_DECISIONS_2026-12-21"
SELF = Path(__file__).name


def entries():
    return json.loads(CATALOG.read_text(encoding="utf-8"))["entries"]


def suite_texts():
    """Every collected test file except this lock module, which names what it locks."""
    return {p.name: p.read_text(encoding="utf-8", errors="replace")
            for p in sorted((ROOT / "tests").glob("test_*.py")) if p.name != SELF}


def name_tokens(name):
    """The loose-tier name vocabulary the inventory record states: >=4 chars, or 3-char acronyms."""
    out = set()
    for tok in re.split(r"[^A-Za-z0-9]+", name):
        if len(tok) >= 4 or (len(tok) == 3 and tok.isupper()):
            out.add(tok.lower())
    return out


def row_probes(entry, loose):
    """The probe vocabulary the inventory record defines for one row: strict, or loose tier."""
    probes = [entry["id"]]
    if entry.get("profile"):
        probes.append(entry["profile"])
    if loose:
        probes.extend(sorted(name_tokens(entry["name"])))
    return [re.compile(r"\b" + re.escape(p) + r"\b", re.I if loose else 0) for p in probes]


def referenced(entry, texts, loose):
    patterns = row_probes(entry, loose)
    return [name for name, text in texts.items()
            if any(pattern.search(text) for pattern in patterns)]


class FlexRayDispositionLock(unittest.TestCase):
    """The FLEXRAY row is name-only because OAIF carries no FlexRay implementation; keep that honest."""

    def test_flexray_row_and_measured_absence_agree(self):
        row = next(e for e in entries() if e["id"] == "FLEXRAY")
        self.assertEqual(row["state"], "PLANNED_NOT_TESTED",
                         "the FLEXRAY row moved state; the census, README and inventory record "
                         "must move with it")
        self.assertEqual(row["evidence_basis"], "NO_SLICE_RECORDED")
        self.assertIsNone(row["profile"])
        self.assertIsNone(row["exercise_kind"])
        # The measured absence, with the control in the same block: the boundary probe below finds
        # the word "can" in the oaif modules, so the empty FlexRay result is a measurement and not
        # a probe that reads nothing.
        token = re.compile(r"\b(?:flexray|fibex)\b", re.I)
        control = re.compile(r"\bcan\b", re.I)
        modules = sorted((ROOT / "oaif").glob("*.py"))
        hits = [p.name for p in modules
                if token.search(p.read_text(encoding="utf-8", errors="replace"))]
        controls = [p.name for p in modules
                    if control.search(p.read_text(encoding="utf-8", errors="replace"))]
        self.assertEqual(hits, [], "a FlexRay-shaped module landed; move the FLEXRAY row, the "
                                   "catalogue census and the inventory record with it")
        self.assertTrue(controls, "the control probe found nothing, so the absence above proves "
                                  "nothing about the probe")
        # The tests surface carries no FlexRay exercise either; this lock module is the only place
        # the token may appear, and it is excluded above by name.
        texts = suite_texts()
        self.assertEqual([n for n, t in texts.items() if token.search(t)], [],
                         "a test file mentions FlexRay; the inventory record's loose tier is stale")
        self.assertTrue(any("ifex_event_u32" in t for t in texts.values()),
                        "the control token vanished, so the scan above reads nothing")


class DltExclusionLock(unittest.TestCase):
    """DLT is a recorded deliberate exclusion: no catalogue row, no test surface, record committed."""

    def test_dlt_is_not_enabled_and_the_disposition_record_is_committed(self):
        token = re.compile(r"\b(?:dlt|dlf)\b", re.I)
        control = re.compile(r"\b(?:lin|flexray)\b", re.I)
        rows = entries()
        ids = [e["id"] for e in rows]
        self.assertTrue(any(control.search(i) for i in ids),
                        "the control rows vanished, so the catalogue scan below reads nothing")
        named = [e["id"] for e in rows if token.search(e["id"]) or token.search(e["name"])]
        self.assertEqual(named, [], "a DLT-shaped catalogue row landed; the exclusion decision "
                                    "D-01 must be re-opened by a dated addendum, not edited away")
        texts = suite_texts()
        self.assertEqual([n for n, t in texts.items() if token.search(t)], [],
                         "a test file mentions DLT; the disposition record is stale")
        self.assertTrue(any("json_u32" in t for t in texts.values()),
                        "the control token vanished, so the scan above reads nothing")
        self.assertTrue(DLT_RECORD.is_file(), "the DLT disposition record is missing")
        record = DLT_RECORD.read_text(encoding="utf-8")
        self.assertIn(PROVENANCE, record, "the disposition record lost its provenance header")
        self.assertIn("Named next action", record, "the disposition record lost its next action")


class InventoryClassificationLock(unittest.TestCase):
    """The inventory's central claim: strict-tier zero rows are exactly the planned backlog plus WIT-WASI."""

    def test_strict_tier_classification_still_holds(self):
        rows = entries()
        texts = suite_texts()
        zero = {e["id"] for e in rows if not referenced(e, texts, loose=False)}
        planned = {e["id"] for e in rows if e["state"] == "PLANNED_NOT_TESTED"}
        executable = {e["id"] for e in rows if e["state"] == "EXECUTABLE_SLICE"}
        self.assertEqual(zero, planned | {"WIT-WASI"},
                         "the strict-tier zero set moved; re-measure and re-derive "
                         "research/catalog-test-inventory-2026-12-21.md before editing this lock")
        self.assertEqual(zero & executable, {"WIT-WASI"},
                         "an executable slice lost its literal test reference")
        # WIT-WASI is exercised through the registry iteration, not a literal: the iteration line
        # is the coverage, and the sibling literal beside it is the control proving the scan reads
        # the file. The profile id is read from the catalogue row and never spelled in this module:
        # this file is part of the tree the completion register's exercise census walks, and a
        # profile id written here would become the exercise evidence that census looks for -- the
        # hazard tests/test_completion_register.py documents for itself and states here by rule.
        wit = next(e for e in rows if e["id"] == "WIT-WASI")
        self.assertIn(wit["profile"], models.PROFILES)
        bindings = texts["test_model_bindings.py"]
        self.assertIn("for profile,(kind,_) in models.PROFILES.items()", bindings)
        self.assertIn("ifex_event_u32", bindings)
        self.assertNotIn(wit["profile"], bindings)
        # The loose tier's never-mentioned rows stay planned targets and stay named in the record.
        loose_zero = {e["id"] for e in rows if not referenced(e, texts, loose=True)}
        inventory = INVENTORY_RECORD.read_text(encoding="utf-8")
        self.assertIn(PROVENANCE, inventory, "the inventory record lost its provenance header")
        self.assertTrue(loose_zero <= planned,
                        "a never-mentioned row is no longer a planned target; re-derive the "
                        "inventory record")
        for rid in sorted(loose_zero):
            self.assertIn(rid, inventory, f"{rid} dropped out of the inventory record's list")


class SovdAttributionLock(unittest.TestCase):
    """The SOVD attribution amendment is drafted, not landed: the frozen row keeps the measured
    absence until a superseding record lands it."""

    def test_sovd_attribution_is_drafted_not_landed(self):
        row = next(e for e in entries() if e["id"] == "SOVD")
        self.assertEqual(row["state"], "PLANNED_NOT_TESTED",
                         "the SOVD row moved state; the attribution amendment record, the slice "
                         "plan and the catalogue census must move with it")
        self.assertEqual(row["evidence_basis"], "NO_SLICE_RECORDED")
        self.assertIsNone(row["profile"])
        self.assertIsNone(row["exercise_kind"])
        # The measured attribution gap, with the control in the same block: the probe form finds
        # SOME/IP and ISO 15118 in the same file, so the empty 17978/OpenSOVD result is a
        # measurement and not a probe that reads nothing.
        catalog = CATALOG.read_text(encoding="utf-8")
        gap = re.compile(r"\b(?:17978|opensovd)\b", re.I)
        control = re.compile(r"\b(?:SOME/IP|15118)\b")
        self.assertEqual(gap.findall(catalog), [],
                         "the SOVD attribution landed in the catalogue; the drafted amendment "
                         "must be superseded by a landed record and this lock moved with it")
        self.assertTrue(control.search(catalog),
                        "the control probe found nothing, so the absence above proves nothing "
                        "about the probe")
        # The drafted record stays committed, carries its provenance and names what it amends.
        self.assertTrue(AMENDMENT_RECORD.is_file(),
                        "the SOVD attribution amendment record is missing")
        record = AMENDMENT_RECORD.read_text(encoding="utf-8")
        self.assertIn(PROVENANCE, record, "the amendment record lost its provenance header")
        self.assertIn("Named next action", record, "the amendment record lost its next action")
        self.assertIn("17978", record, "the amendment record no longer names ISO 17978")
        self.assertIn("OpenSOVD", record, "the amendment record no longer names Eclipse OpenSOVD")


if __name__ == "__main__":
    unittest.main()