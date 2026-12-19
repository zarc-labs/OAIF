"""Semantic cross-checks the candidate reference checker owes the architecture document.

Every case here is a fail-then-pass pair on a repository example: the refusal names the
obligation that was missing, and the pass proves the rule is a boundary rather than a
rejection of the shape. Nothing in this file asserts runtime behaviour, approval, or
conformance; a passing check means the declaration is self-consistent, not that any
implementation satisfies it.
"""
import copy
import unittest

from oaif.contract import (ROOT, InvalidContract, canonical, compare, digest, inspect,
                           load, validate, validate_binding)

EX = ROOT / "examples"


def fixture(name="temperature"):
    return load(EX / (name + ".yaml"))


def binding():
    return load(EX / "temperature.binding.json")


SOFT = {"class": "soft", "clock": {"id": "local_mono", "kind": "monotonic"},
        "period_ns": "10000000", "jitter_ns": "1000000", "deadline_ns": "5000000",
        "freshness_ns": "20000000", "on_miss": "discard"}

SAFETY = {"context": "Synthetic bench only", "assumptions": ["No connection to physical actuators"],
          "failure_response": "Mark unavailable, no physical action",
          "evidence_ref": "planned:independent-assurance-not-run"}

FIRM = dict(SOFT, **{"class": "firm"})

ALL_OBLIGATIONS = {"state_transfer": "reinitialize", "interruption": "cancel",
                   "isolation": "partition", "revalidation": "on_change"}

# The value each obligation takes when the contract says it deliberately does not apply.
UNSPECIFIED = {"state_transfer": "none", "interruption": "none", "isolation": "none",
               "revalidation": "never"}


def critical_adaptation():
    """adaptive_provider raised onto a critical path, without the discovery confound."""
    d = fixture("adaptive_provider")
    d["profiles"].append("realtime")
    d["facets"]["timing"] = copy.deepcopy(SOFT)
    d["facets"]["resource"] = copy.deepcopy(fixture("embedded_speed")["facets"]["resource"])
    d["facets"]["distribution"]["discovery"] = "startup"
    return d


def physical_write():
    """stateful_config with a genuinely physical effect and the facets that effect requires."""
    d = fixture("stateful_config")
    d["facets"]["timing"] = copy.deepcopy(FIRM)
    d["facets"]["safety"] = copy.deepcopy(SAFETY)
    d["members"]["set_mode"]["effect"] = "physical"
    return d


class AdaptationObligations(unittest.TestCase):
    """architecture.md:44 - state transfer, interruption, isolation, fallback, revalidation."""

    def refuse(self, d, phrase):
        with self.assertRaisesRegex(InvalidContract, phrase):
            validate(d)

    def test_cs_adaptation_static_cannot_carry_obligations(self):
        for field in sorted(ALL_OBLIGATIONS):
            d = fixture("adaptive_provider")
            d["facets"]["adaptation"].update(mode="static", allowed_changes=[],
                                             **{field: UNSPECIFIED[field]})
            with self.subTest(field=field):
                self.refuse(d, "static adaptation permits no change")
        d = fixture("adaptive_provider")
        d["facets"]["adaptation"].update(mode="static", allowed_changes=[])
        self.assertEqual(len(digest(validate(d))), 64)

    def test_cs_critical_adaptation_names_missing_obligations(self):
        d = critical_adaptation()
        with self.assertRaisesRegex(InvalidContract, "must specify:.*interruption") as got:
            validate(d)
        for field in sorted(ALL_OBLIGATIONS):
            self.assertIn(field, str(got.exception))
        for declared in sorted(ALL_OBLIGATIONS):
            partial = critical_adaptation()
            partial["facets"]["adaptation"][declared] = ALL_OBLIGATIONS[declared]
            with self.subTest(declared=declared):
                self.refuse(partial, "must specify:")
        d = critical_adaptation()
        d["facets"]["adaptation"].update(ALL_OBLIGATIONS)
        self.assertEqual(len(digest(validate(d))), 64)

    def test_cs_adaptation_state_transfer_pairing(self):
        for mode in ("carry_forward", "reconcile"):
            d = fixture("adaptive_provider")
            d["facets"]["adaptation"]["state_transfer"] = mode
            with self.subTest(mode=mode):
                self.refuse(d, "requires a stateful contract")
            stateful = fixture("adaptive_provider")
            stateful["facets"]["adaptation"]["state_transfer"] = mode
            stateful["profiles"].append("stateful")
            stateful["facets"]["state"] = {"mode": "stateful", "states": ["ready", "moved"],
                                           "initial": "ready", "system_events": ["reset"],
                                           "transitions": [{"from": "ready", "trigger": "value", "to": "moved"},
                                                           {"from": "moved", "trigger": "reset", "to": "ready"}],
                                           "persistence": "durable", "recovery": "reconcile"}
            with self.subTest(mode=mode, paired="interruption"):
                self.refuse(stateful, "requires an interruption policy")
            stateful["facets"]["adaptation"]["interruption"] = "pause_resume"
            self.assertEqual(len(digest(validate(stateful))), 64)

    def test_cs_adaptation_placeholder_fallback_refused(self):
        for word in ("TBD", "unspecified", "pending", "n/a"):
            d = fixture("adaptive_provider")
            d["facets"]["adaptation"]["fallback"] = word
            with self.subTest(word=word):
                self.refuse(d, "adaptation fallback must name a concrete declaration")
        d = fixture("adaptive_provider")
        d["facets"]["adaptation"]["evidence_ref"] = "unknown"
        self.refuse(d, "adaptation evidence reference must name a concrete declaration")
        self.assertEqual(len(digest(validate(fixture("adaptive_provider")))), 64)

    def test_cs_adaptation_isolation_for_physical_effect(self):
        d = physical_write()
        d["facets"]["adaptation"] = {"mode": "approved_only", "allowed_changes": ["provider"],
                                     "fallback": "Hold the last approved provider", "evidence_ref": "synthetic:review",
                                     "revalidation": "on_change", "state_transfer": "reinitialize",
                                     "interruption": "cancel", "isolation": "none"}
        self.refuse(d, "physical effect requires declared isolation")
        d["facets"]["adaptation"]["isolation"] = "process"
        self.assertEqual(len(digest(validate(d))), 64)


class CriticalPathIndependence(unittest.TestCase):
    """architecture.md:44 - critical paths must not depend on AI or unrestricted reconfiguration."""

    def refuse(self, d, phrase):
        with self.assertRaisesRegex(InvalidContract, phrase):
            validate(d)

    def test_cs_ai_facet_placeholder_fallback_refused(self):
        for word in ("TBD", "none", "planned", "to be determined"):
            d = fixture("ai_perception")
            d["facets"]["ai"]["fallback"] = word
            with self.subTest(word=word):
                self.refuse(d, "AI fallback must name a concrete declaration")
        d = fixture("ai_perception")
        d["facets"]["ai"]["intended_use"] = "unspecified"
        self.refuse(d, "AI intended use must name a concrete declaration")
        self.assertEqual(len(digest(validate(fixture("ai_perception")))), 64)

    def test_cs_ai_facet_refused_on_hard_realtime_path(self):
        def on_hard(clock_class):
            d = fixture("ai_perception")
            d["profiles"].append("realtime")
            d["facets"]["timing"] = dict(copy.deepcopy(SOFT), **{"class": clock_class})
            d["facets"]["safety"] = copy.deepcopy(SAFETY)
            return d
        self.refuse(on_hard("hard"), "hard real-time critical path must not depend on AI inference")
        self.assertEqual(len(digest(validate(on_hard("soft")))), 64)
        incomplete = fixture("ai_perception")
        incomplete["profiles"].append("realtime")
        incomplete["facets"]["timing"] = dict(copy.deepcopy(SOFT), **{"class": "soft"})
        self.refuse(incomplete, "requires a safety facet")

    def test_cs_agent_unrestricted_authority_refused(self):
        for profile in ("realtime", "safety"):
            d = fixture("robot_observation")
            d["facets"]["agent"] = {"exposed_members": ["pose"], "approval": "always",
                                    "policy_ref": "synthetic:catalog-policy"}
            if profile == "safety":
                d["profiles"].append("safety")
                d["facets"]["safety"] = copy.deepcopy(SAFETY)
            with self.subTest(profile=profile):
                self.refuse(d, "unrestricted agent authority is forbidden")
            d["facets"]["agent"]["approval"] = "explicit_for_effects"
            self.assertEqual(len(digest(validate(d))), 64)

    def test_cs_agent_policy_reference_for_effectful_member(self):
        for word in ("TBD", "unknown", "placeholder"):
            d = fixture("stateful_config")
            d["facets"]["agent"] = {"exposed_members": ["set_mode"], "approval": "explicit_for_effects",
                                    "policy_ref": word}
            with self.subTest(word=word):
                self.refuse(d, "agent authorization policy reference must name a concrete declaration")
        d = fixture("stateful_config")
        d["facets"]["agent"] = {"exposed_members": ["set_mode"], "approval": "explicit_for_effects",
                                "policy_ref": "synthetic:catalog-policy"}
        self.assertEqual(len(digest(validate(d))), 64)


class StateTrustAndEffects(unittest.TestCase):
    """OAIF2-014, OAIF2-015 and OAIF2-016 depth beyond facet presence."""

    def refuse(self, d, phrase):
        with self.assertRaisesRegex(InvalidContract, phrase):
            validate(d)

    def test_cs_unreachable_state_refused(self):
        d = fixture("simulator")
        d["facets"]["state"]["transitions"] = [t for t in d["facets"]["state"]["transitions"]
                                               if t["to"] != "done"]
        self.refuse(d, "unreachable from the initial state: done")
        self.assertEqual(len(digest(validate(fixture("simulator")))), 64)

    def test_cs_volatile_state_cannot_restore(self):
        for name in ("simulator", "stateful_config"):
            d = fixture(name)
            d["facets"]["state"]["recovery"] = "restore"
            with self.subTest(example=name):
                self.refuse(d, "restore recovery requires durable persistence")
            d["facets"]["state"]["persistence"] = "durable"
            self.assertEqual(len(digest(validate(d))), 64)
            reconciled = fixture(name)
            reconciled["facets"]["state"].update(recovery="reconcile", persistence="volatile")
            with self.subTest(example=name, recovery="reconcile"):
                self.refuse(reconciled, "reconcile recovery requires durable persistence")

    def test_cs_effectful_member_requires_audit_trail(self):
        d = fixture("stateful_config")
        d["facets"]["trust"]["audit"] = False
        self.refuse(d, "effectful member requires an audit trail")
        d = fixture("stateful_config")
        d["facets"]["trust"]["policy_ref"] = "unspecified"
        self.refuse(d, "trust policy reference must name a concrete declaration")
        self.assertEqual(len(digest(validate(fixture("stateful_config")))), 64)
        # A read-only contract declares no side effect, so the audit obligation does not attach.
        self.assertEqual(len(digest(validate(fixture("temperature")))), 64)

    def test_cs_physical_effect_requires_concrete_bounds(self):
        self.assertEqual(len(digest(validate(physical_write()))), 64)
        d = physical_write(); d["facets"]["trust"]["identity"] = "local"
        self.refuse(d, "physical effect requires mutual or federated trust identity")
        d = physical_write(); d["facets"]["safety"]["failure_response"] = "n/a"
        self.refuse(d, "physical-effect failure response must name a concrete declaration")
        d = physical_write(); d["facets"]["timing"]["class"] = "soft"
        self.refuse(d, "physical effect requires firm or hard timing class")


class DiscoveryAndPartition(unittest.TestCase):
    """OAIF2-017 - discovery and partition behaviour beyond the hard real-time case."""

    def refuse(self, d, phrase):
        with self.assertRaisesRegex(InvalidContract, phrase):
            validate(d)

    def test_cs_firm_realtime_dynamic_discovery_refused(self):
        d = fixture("embedded_speed")
        d["facets"]["timing"]["class"] = "firm"
        d["facets"]["distribution"] = {"scope": "vehicle", "connectivity": "intermittent",
                                       "discovery": "dynamic", "partition": "local_fallback"}
        self.refuse(d, "dynamic discovery forbidden on a hard or firm real-time contract")
        d["facets"]["distribution"]["discovery"] = "startup"
        self.assertEqual(len(digest(validate(d))), 64)
        # The same discovery mode on a safety-classified contract with no deadline class.
        soft = fixture("fleet_events")
        soft["profiles"].append("safety")
        soft["facets"]["safety"] = copy.deepcopy(SAFETY)
        soft["facets"]["timing"] = copy.deepcopy(SOFT)
        soft["facets"]["distribution"]["discovery"] = "dynamic"
        self.refuse(soft, "dynamic discovery is not permitted on a safety, real-time or physically effectful contract")
        soft["facets"]["distribution"]["discovery"] = "startup"
        self.assertEqual(len(digest(validate(soft))), 64)

    def test_cs_dynamic_discovery_needs_trust_facet(self):
        d = fixture("external_observation")
        d.setdefault("facets", {})["distribution"] = {"scope": "edge", "connectivity": "intermittent",
                                                      "discovery": "dynamic", "partition": "local_fallback"}
        d["facets"]["delivery"] = copy.deepcopy(fixture("iot_offline")["facets"]["delivery"])
        self.refuse(d, "dynamic discovery requires an explicit trust facet")
        d["facets"]["trust"] = copy.deepcopy(fixture("adaptive_provider")["facets"]["trust"])
        self.assertEqual(len(digest(validate(d))), 64)

    def test_cs_partition_and_store_forward_rules(self):
        base = {"scope": "edge", "connectivity": "intermittent", "discovery": "static",
                "partition": "store_forward"}
        d = fixture("external_observation")
        d.setdefault("facets", {})["distribution"] = dict(base)
        self.refuse(d, "store-and-forward requires an explicit delivery facet")
        d["facets"]["delivery"] = copy.deepcopy(fixture("iot_offline")["facets"]["delivery"])
        self.assertEqual(len(digest(validate(d))), 64)
        for connectivity in ("intermittent", "offline"):
            rejected = copy.deepcopy(d)
            rejected["facets"]["distribution"].update(partition="reject", connectivity=connectivity)
            with self.subTest(connectivity=connectivity):
                self.refuse(rejected, "must declare local fallback or store-forward, not reject")
            repaired = copy.deepcopy(rejected)
            repaired["facets"]["distribution"]["partition"] = "local_fallback"
            self.assertEqual(len(digest(validate(repaired))), 64)


class RightsPinning(unittest.TestCase):
    """references.md:3 - edition and license must be pinned in each admitted binding."""

    RIGHT = {"edition": "4.2.1", "licence": "Apache-2.0",
             "source_ref": "https://example.invalid/license-index", "basis": "declared_expression"}

    def refuse(self, b, phrase, doc=None):
        with self.assertRaisesRegex(InvalidContract, phrase):
            validate_binding(doc or fixture(), b)

    def test_cs_binding_release_version_requires_rights(self):
        self.assertEqual(validate_binding(fixture(), binding())["rights_pinned"], "NOT_PINNED")
        d = copy.deepcopy(binding()); d["technology_version"] = "4.2.1"
        self.refuse(d, "edition and licence must be pinned")
        d["rights"] = copy.deepcopy(self.RIGHT)
        self.assertEqual(validate_binding(fixture(), d)["rights_pinned"], "PINNED")
        self.assertEqual(validate_binding(fixture(), d)["licence_clearance"], "NOT_ASSESSED")

    def test_cs_binding_licence_expression_closed_form(self):
        for good in ("MIT", "Apache-2.0 AND MIT", "(MIT OR Apache-2.0) AND CC-BY-4.0",
                     "GPL-2.0-or-later WITH Classpath-exception-2.0", "MIT+"):
            d = copy.deepcopy(binding()); d["technology_version"] = "4.2.1"
            d["rights"] = dict(self.RIGHT, licence=good)
            with self.subTest(good=good):
                self.assertEqual(validate_binding(fixture(), d)["rights_pinned"], "PINNED")
        for bad in ("NOASSERTION", "MIT and Apache-2.0", "MIT AND", "MIT OR", "(MIT", "MIT)",
                    "mit@2.0", "TBD", "AND MIT", "MIT Apache-2.0", "MIT WITH", "a" * 300):
            d = copy.deepcopy(binding()); d["technology_version"] = "4.2.1"
            d["rights"] = dict(self.RIGHT, licence=bad)
            with self.subTest(bad=bad[:24]):
                self.refuse(d, "licence")

    def test_cs_binding_rights_placeholders_refused(self):
        for word in ("planned", "proposed", "unspecified", "unknown"):
            d = copy.deepcopy(binding()); d["technology_version"] = "4.2.1"
            d["rights"] = dict(self.RIGHT, edition=word)
            with self.subTest(field="edition", word=word):
                self.refuse(d, "pinned edition must name a concrete declaration")
        for word in ("n/a", "todo", "placeholder"):
            d = copy.deepcopy(binding()); d["technology_version"] = "4.2.1"
            d["rights"] = dict(self.RIGHT, source_ref=word)
            with self.subTest(field="source_ref", word=word):
                self.refuse(d, "licence source reference must name a concrete declaration")
        unverified = copy.deepcopy(binding()); unverified["technology_version"] = "4.2.1"
        unverified["rights"] = dict(self.RIGHT, edition="long-term-support", basis="unverified_assertion")
        self.refuse(unverified, "must still name an edition")
        unverified["rights"]["edition"] = "4.2"
        self.assertEqual(validate_binding(fixture(), unverified)["rights_pinned"], "PINNED")
        widened = copy.deepcopy(binding()); widened["rights"] = dict(self.RIGHT, basis="cleared")
        self.refuse(widened, "basis")


class ExtensionFailClosed(unittest.TestCase):
    """OAIF2-033 - an unknown mandatory semantic extension refuses at every entry point."""

    KEY = "org.example.future_semantics"

    def mandatory(self):
        d = fixture()
        d["extensions"] = {self.KEY: {"new_kind": "synthetic"}}
        d["required_extensions"] = {self.KEY: {"specification": {"uri": "urn:example:future",
                                                                "version": "1", "sha256": "a" * 64},
                                              "scope": "New semantics for temperature interaction"}}
        return d

    def test_cs_mandatory_extension_fails_closed_everywhere(self):
        doc = self.mandatory()
        for call in (lambda: validate(copy.deepcopy(doc)),
                     lambda: compare(copy.deepcopy(doc), copy.deepcopy(doc)),
                     lambda: compare(copy.deepcopy(doc), fixture()),
                     lambda: validate_binding(doc, binding())):
            with self.assertRaisesRegex(InvalidContract, "UNSUPPORTED_REQUIRED_EXTENSION"):
                call()
        self.assertEqual(inspect(doc)["status"], "UNSUPPORTED_REQUIRED_EXTENSION")
        self.assertEqual(inspect(doc)["unadmitted_required_extensions"], [self.KEY])
        # Informational extension data is preserved, not silently dropped or normalised away.
        informational = fixture()
        informational["extensions"] = {self.KEY: {"new_kind": "synthetic"}}
        self.assertEqual(validate(informational)["extensions"], informational["extensions"])
        self.assertNotEqual(digest(informational), digest(fixture()))
        self.assertEqual(canonical(validate(informational)), canonical(informational))
        self.assertEqual(inspect(informational)["status"], "VALID_CANDIDATE")
        # A mandatory extension with no extension payload is a declaration error, not an
        # admission question.
        dangling = self.mandatory(); del dangling["extensions"][self.KEY]
        with self.assertRaisesRegex(InvalidContract, "mandatory extension must have corresponding"):
            validate(dangling)


if __name__ == "__main__":
    unittest.main()
