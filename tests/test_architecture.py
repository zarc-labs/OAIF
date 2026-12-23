"""Gate for mission section 8: every SDV architecture is describable and none is silently assumed.

Section 8 asks OAIF to describe *combinations* of 29 architecture classes and to stop assuming that
one runtime model covers every component. A list of names in a document would satisfy the reading and
none of the intent, so this gate tests the parts that could otherwise be faked. The 29 bullets are
restated here from the mission, so a class dropped from the table fails against the mission rather
than against the table's own count. The substrate hosting relation is checked as a relation, so a
container nested inside a bare-metal ECU is refused instead of accepted with a shrug. The obligation
stages read a pinned contract rather than the deployment's description of it, and a stage that was
handed nothing reports ``NOT_SUPPLIED`` instead of passing. Every result is held to the honesty line:
a review that accepts a deployment still reports deployment conformance and runtime behaviour as
unassessed and approval as not granted, because nothing here ran a vehicle, a hypervisor or a cloud.
"""
import copy
import unittest
from unittest import mock

from oaif import architecture
from oaif.architecture import (ARCHITECTURE_CLASSES, BOUNDARIES, COVERAGE_BASES, COVERAGE_STATES,
                               DEPLOYMENT_FORMAT, HOSTABLE, MAX_COMPONENTS, MISSION_CLASSES,
                               REVIEW_STAGES, SUBSTRATES, add_component, check_class_surface,
                               class_persistence, coverage, digest, empty_deployment, known_class,
                               placeable_classes, review)
from oaif.catalog import NOT_ASSESSED_BY_REFERENCE_TOOL
from oaif.contract import InvalidContract, ROOT, data_path, load, read_local_schema

# The 29 bullets of mission section 8, in the order the mission states them, each mapped to the class
# id that has to exist to answer it. Written from the mission text and not from the table, so the
# table cannot satisfy this by declaring whatever it happens to have.
MISSION_ITEMS = (
    ("Distributed ECUs", "distributed_ecu"),
    ("Domain controllers", "domain_controller"),
    ("Zonal controllers", "zonal_controller"),
    ("Central vehicle computers", "central_vehicle_computer"),
    ("Automotive HPC", "automotive_hpc"),
    ("Mixed-criticality systems", "mixed_criticality"),
    ("Bare-metal systems", "bare_metal"),
    ("RTOS systems", "rtos"),
    ("POSIX systems", "posix"),
    ("Microkernel systems", "microkernel"),
    ("Containers", "container"),
    ("Virtual machines", "virtual_machine"),
    ("Hypervisors", "hypervisor"),
    ("Hardware/software co-design", "hardware_software_codesign"),
    ("Connected vehicles", "connected_vehicle"),
    ("Cloud-connected vehicles", "cloud_connected_vehicle"),
    ("Disconnected vehicles", "disconnected_vehicle"),
    ("Legacy and modern networks", "legacy_and_modern_networks"),
    ("Software-defined commercial vehicles", "software_defined_commercial_vehicle"),
    ("Agricultural vehicles", "agricultural_vehicle"),
    ("Off-highway vehicles", "off_highway_vehicle"),
    ("Electric vehicles", "electric_vehicle"),
    ("Hybrid vehicles", "hybrid_vehicle"),
    ("Autonomous systems", "autonomous_system"),
    ("Robotics", "robotics"),
    ("Humanoid systems", "humanoid_system"),
    ("Edge computing", "edge_computing"),
    ("IoT", "iot"),
    ("Digital twins", "digital_twin"),
)

# A zone controller that carries a real-time ECU does so on a partition, which is the claim the
# substrate check exists to make a deployment state explicitly instead of inheriting from a diagram.
ZONE = {"name": "zone", "architecture": "zonal_controller", "substrate": "hypervisor_partition"}
ECU = {"name": "ecu", "architecture": "distributed_ecu", "substrate": "rtos", "inside": "zone"}


def deployment(*specs, owner="gate"):
    document = empty_deployment(owner)
    for spec in specs:
        add_component(document, **spec)
    return document


def refused(document, contracts=None):
    """The refusal message a deployment earns, asserted to happen rather than hoped for."""
    try:
        review(document, contracts)
    except InvalidContract as exc:
        return str(exc)
    raise AssertionError(f"the review accepted a deployment it should refuse: {document}")


class ArchitectureClasses(unittest.TestCase):
    def test_every_mission_bullet_has_a_class(self):
        """Each section 8 bullet names a class, and no class answers to no bullet."""
        self.assertEqual(len(MISSION_ITEMS), 29)
        declared = {name for (_, name) in MISSION_ITEMS}
        self.assertEqual(declared, set(MISSION_CLASSES),
                         "the class table and the mission bullets have drifted apart")
        for phrase, name in MISSION_ITEMS:
            with self.subTest(bullet=phrase):
                row = known_class(name, "the mission bullet")
                self.assertTrue(row["label"].strip())
                self.assertTrue(row["assumption"].strip(),
                                f"{name} is admitted with no stated assumption, so a reader cannot "
                                f"see what the placement presupposes")
                self.assertTrue(row["substrate"], f"{name} declares no substrate to place a component on")
        self.assertNotIn("supporting", {ARCHITECTURE_CLASSES[k]["group"] for k in MISSION_CLASSES},
                         "a class outside the mission list leaked into the mission surface")

    def test_class_surface_is_coherent(self):
        """A coherent table is one an author can actually build against, so the build is asserted.

        ``check_class_surface`` says the table can constrain anything, and the sibling method below is
        what proves it can also refuse. That is still a statement about a table. The consequence the
        coverage rows rest on is that every class the table admits can be placed, through the same
        authoring helpers a real deployment uses, on every substrate the class itself declares -- so
        the placement census is read back and counted against the published table, not trusted because
        the check returned.
        """
        check_class_surface()
        census = placeable_classes()
        self.assertEqual(census["classes"], len(MISSION_CLASSES),
                         "a mission class the table admits cannot be placed as a root component")
        declared = sum(len(ARCHITECTURE_CLASSES[name]["substrate"]) for name in MISSION_CLASSES)
        self.assertEqual(census["placements"], declared,
                         f"the census placed {census['placements']} placements against the "
                         f"{declared} class/substrate pairs the published table declares")

    def test_class_surface_refuses_an_unhostable_placement(self):
        """Positive control: the surface check reads the hosting relation, not the table's length."""
        with mock.patch.dict(ARCHITECTURE_CLASSES["bare_metal"], {"hosts": ("automotive_hpc", "posix")}):
            with self.assertRaises(InvalidContract) as caught:
                check_class_surface()
        self.assertIn("no substrate", str(caught.exception))
        with mock.patch.dict(ARCHITECTURE_CLASSES["container"], {"hosts": ("container",)}):
            with self.assertRaises(InvalidContract) as second:
                check_class_surface()
        self.assertIn("itself", str(second.exception),
                      "a class naming itself should read as a self-host, not as a placement cycle")
        with mock.patch.dict(ARCHITECTURE_CLASSES["posix"], {"hosts": ("container",)}):
            with self.assertRaises(InvalidContract) as third:
                check_class_surface()
        self.assertIn("no top", str(third.exception),
                      "a mutual placement claim should read as a table with no top, not as a host set")
        # A loop of three classes passes every pairwise test and still leaves nesting without a bottom,
        # so the graph is walked as a whole: automotive_hpc -> legacy -> ECU -> automotive_hpc.
        with mock.patch.dict(ARCHITECTURE_CLASSES["automotive_hpc"],
                             {"hosts": ("legacy_and_modern_networks",)}):
            with self.assertRaises(InvalidContract) as fourth:
                check_class_surface()
        self.assertIn("chain", str(fourth.exception))

    def test_hosting_relation_is_a_closed_and_total_map(self):
        self.assertEqual(set(HOSTABLE), set(SUBSTRATES))
        for host, guests in HOSTABLE.items():
            with self.subTest(host=host):
                self.assertTrue(guests, f"{host} claims it can host nothing, so it cannot appear as a host")
                self.assertIn(host, guests, f"{host} cannot host its own kind of component")
                self.assertTrue(guests <= set(SUBSTRATES), f"{host} names a guest outside the closed set")
                self.assertIn("unspecified", guests)
        self.assertEqual(HOSTABLE["unspecified"], set(SUBSTRATES),
                         "an unlabelled host must not silently forbid a placement the reviewer cannot read")
        self.assertEqual(HOSTABLE["bare_metal"], {"bare_metal", "unspecified"},
                         "nothing is nested under bare metal, so a placement there is a claim of partitioning")

    def test_ownership_boundaries_are_closed_and_drive_persistence(self):
        self.assertEqual(set(BOUNDARIES), {v["boundary"] for v in ARCHITECTURE_CLASSES.values()})
        self.assertFalse(class_persistence("charging_interface"),
                         "an off-board interface has no operator persistence to read state back from")
        self.assertTrue(class_persistence("zonal_controller"))
        self.assertEqual({k for k, v in ARCHITECTURE_CLASSES.items() if not class_persistence(k)},
                         {k for k, v in ARCHITECTURE_CLASSES.items() if v["boundary"] == "external"},
                         "persistence no longer follows the boundary it is derived from")

    def test_coverage_rows_state_a_limit_and_no_inflated_claim(self):
        summary = coverage()
        self.assertEqual(summary["classes"], 29)
        self.assertEqual(summary["approval"], "NOT_GRANTED")
        self.assertEqual(summary["by_state"]["EXERCISED"], 0,
                         "no device has been cited, so no class may be reported as exercised")
        self.assertEqual(sum(summary["by_group"].values()), 29)
        self.assertEqual(summary["placeable"]["classes"], 29,
                         "a coverage row exists for a class no component can be placed as")
        rows = {row["architecture"]: row for row in load(ARCHIVE_PATH)["classes"]}
        for name, row in rows.items():
            with self.subTest(classification=name):
                self.assertIn(row["state"], COVERAGE_STATES)
                self.assertIn(row["basis"], COVERAGE_BASES)
                self.assertTrue(row["claim_limit"].strip())
                self.assertEqual(row["interfaces_exercised"], 0,
                                 f"{name} reports exercised interfaces the ledger records nowhere")

    def test_coverage_refuses_a_claim_its_evidence_cannot_support(self):
        """Positive control: an ``EXERCISED`` row without a device citation is refused, not counted."""
        document = load(ARCHIVE_PATH)
        inflated = copy.deepcopy(document)
        inflated["classes"][0]["state"] = "EXERCISED"
        with mock.patch.object(architecture, "load", return_value=inflated):
            with self.assertRaises(InvalidContract) as caught:
                coverage()
        self.assertIn("no device citation", str(caught.exception))
        silent = copy.deepcopy(document)
        silent["classes"][1]["claim_limit"] = ""
        with mock.patch.object(architecture, "load", return_value=silent):
            with self.assertRaises(InvalidContract) as second:
                coverage()
        self.assertIn("no limit", str(second.exception))
        dropped = copy.deepcopy(document)
        dropped["classes"] = dropped["classes"][:20]
        with mock.patch.object(architecture, "load", return_value=dropped):
            with self.assertRaises(InvalidContract) as third:
                coverage()
        self.assertIn("does not match the class table", str(third.exception))

    def test_deployment_surface_and_schema_agree(self):
        """The module's ceilings are the schema's, so a limit cannot be raised in one place alone."""
        schema = read_local_schema("architecture-deployment.schema.json")
        self.assertEqual(schema["properties"]["components"]["maxItems"], MAX_COMPONENTS)
        self.assertEqual(sorted(schema["$defs"]["component"]["properties"]["substrate"]["enum"]),
                         sorted(SUBSTRATES))
        self.assertEqual(schema["properties"]["format"]["const"], DEPLOYMENT_FORMAT)


class ArchitectureReview(unittest.TestCase):
    def test_a_heterogeneous_nesting_is_described_and_assumption_is_reported(self):
        outcome = review(deployment(ZONE, ECU))
        self.assertEqual(sorted(outcome["stages"]), sorted(REVIEW_STAGES))
        self.assertEqual(outcome["stages"]["timing"], "NOT_SUPPLIED",
                         "no contract was supplied, so the timing stage may not read as checked")
        self.assertEqual(set(outcome["components"]), {"zone", "ecu"})
        self.assertEqual(outcome["components"]["ecu"]["inside"], "zone")
        self.assertTrue(outcome["components"]["zone"]["assumption"].strip())
        self.assertEqual(outcome["deployment_conformance"], NOT_ASSESSED_BY_REFERENCE_TOOL)
        self.assertEqual(outcome["runtime_behaviour"], NOT_ASSESSED_BY_REFERENCE_TOOL)
        self.assertEqual(outcome["approval"], "NOT_GRANTED")

    def test_every_class_can_be_placed_as_a_root(self):
        """Heterogeneity means any class is describable alone, not only inside a favoured parent."""
        for name in MISSION_CLASSES:
            with self.subTest(classification=name):
                for substrate in ARCHITECTURE_CLASSES[name]["substrate"]:
                    outcome = review(deployment({"name": "only", "architecture": name,
                                                 "substrate": substrate}))
                    self.assertEqual(outcome["components"]["only"]["substrate"], substrate)

    def test_a_component_off_its_class_substrates_is_refused(self):
        message = refused(deployment({"name": "x", "architecture": "bare_metal", "substrate": "container"}))
        self.assertIn("does not place itself on", message)

    def test_an_unknown_class_is_refused_at_authoring_and_at_review(self):
        with self.assertRaises(InvalidContract):
            add_component(empty_deployment(), name="x", architecture="flux_capacitor", substrate="posix")
        document = deployment(ZONE)
        document["components"][0]["architecture"] = "flux_capacitor"
        self.assertIn("flux_capacitor", refused(document))

    def test_unnested_components_are_not_reported_as_containment(self):
        outcome = review(deployment(ZONE, dict(ECU, inside=None)))
        self.assertEqual(outcome["external_reach"], [])
        self.assertIsNone(outcome["components"]["ecu"]["inside"])

    def test_a_placement_the_host_class_does_not_admit_is_refused(self):
        message = refused(deployment({"name": "board", "architecture": "bare_metal", "substrate": "bare_metal"},
                                     {"name": "pod", "architecture": "container", "substrate": "container",
                                      "inside": "board"}))
        self.assertIn("no admission", message)

    def test_a_substrate_that_cannot_be_hosted_is_refused_even_when_the_class_admits_it(self):
        """The point of the substrate check: a class admission is not a physics claim.

        ``mixed_criticality`` admits a bare-metal component, and a mixed-criticality machine on POSIX
        has no partition for one, so the placement must fail on the substrate rather than ride the
        class's word. The same pair placed on a hypervisor partition is accepted.
        """
        guest = {"name": "legacy", "architecture": "bare_metal", "substrate": "bare_metal",
                 "inside": "rig"}
        for substrate, expect_pass in (("posix", False), ("rtos", False), ("hypervisor_partition", True)):
            with self.subTest(host_substrate=substrate):
                document = deployment({"name": "rig", "architecture": "mixed_criticality",
                                       "substrate": substrate}, guest)
                if expect_pass:
                    self.assertEqual(review(document)["components"]["legacy"]["inside"], "rig")
                else:
                    self.assertIn("cannot be hosted by", refused(document))

    def test_nesting_cycles_and_self_nesting_are_refused(self):
        self.assertIn("inside itself", refused(deployment(
            {"name": "a", "architecture": "posix", "substrate": "posix", "inside": "a"})))
        # The class table is a strict order, so a deployment cannot build a placement loop out of
        # admitted pairs. The walk that refuses one is what keeps the ancestor traversal finite, so it
        # is exercised on the nesting a document can carry even if no class pair can.
        with self.assertRaises(InvalidContract) as caught:
            architecture._refuse_cycles([("a", "b"), ("b", "a")])
        self.assertIn("cycle", str(caught.exception))
        self.assertTrue(architecture._refuse_cycles([("a", "b"), ("b", "c")]) is None)

    def test_duplicate_component_names_are_refused(self):
        # Authoring refuses the second one, and a document that arrives already duplicated is refused
        # too: a seam could not otherwise say which component it joined.
        with self.assertRaises(InvalidContract) as authored:
            deployment(ZONE, dict(ZONE, architecture="posix"))
        self.assertIn("already declares", str(authored.exception))
        smuggled = deployment(ZONE)
        smuggled["components"].append(dict(ZONE, architecture="posix"))
        self.assertIn("share a name", refused(smuggled))

    def test_an_empty_deployment_is_refused_by_the_schema(self):
        self.assertTrue(review(deployment(ZONE)))
        with self.assertRaises(InvalidContract):
            review(empty_deployment())

    def test_external_reach_is_reported_rather_than_refused(self):
        """Reaching off-board is how a connected vehicle works; hiding it is what is refused."""
        outcome = review(deployment({"name": "car", "architecture": "electric_vehicle", "substrate": "posix"},
                                    {"name": "charger", "architecture": "charging_interface",
                                     "substrate": "external_service", "inside": "car"}))
        self.assertEqual(outcome["external_reach"], ["charger"])
        self.assertEqual(outcome["external_paths"][0]["reaches_through"], ["car"])
        self.assertEqual(outcome["stages"]["boundary"], "CHECKED")

    def test_a_disconnected_vehicle_that_still_depends_offboard_is_refused(self):
        message = refused(deployment({"name": "tractor", "architecture": "disconnected_vehicle",
                                      "substrate": "rtos"},
                                     {"name": "sync", "architecture": "cloud_connected_vehicle",
                                      "substrate": "external_service"}))
        self.assertIn("disconnected vehicle", message)
        # Positive control: the same deployment without the external class is a description, not a lie.
        self.assertTrue(review(deployment({"name": "tractor", "architecture": "disconnected_vehicle",
                                          "substrate": "rtos"})))

    def test_pinning_a_contract_the_review_cannot_read_is_refused(self):
        document = deployment(dict(ZONE, contract="0" * 64))
        self.assertIn("was not given", refused(document))
        self.assertEqual(review(document, {"0" * 64: {"facets": {}}})["stages"]["timing"], "CHECKED")


class ShippedDeployment(unittest.TestCase):
    """The committed example is the section 8 acceptance case, so it is read and not described.

    A table that passes its own unit cases while nothing in the repository uses it is the failure mode
    the mission names: the example below is what an engineer would actually write, and the two refused
    variants prove the review is the thing accepting it rather than a checker that permits everything.
    """

    DEPLOYMENT = ROOT / "examples" / "architectures" / "zonal_vehicle.yaml"
    CONTRACTS = (ROOT / "examples" / "embedded_speed.yaml", ROOT / "examples" / "simulator.yaml")

    def setUp(self):
        self.pool = {}
        for path in self.CONTRACTS:
            document = load(path)
            self.pool[digest(document)] = document

    def reviewed(self):
        return review(load(self.DEPLOYMENT), self.pool)

    def test_the_example_reviews_across_six_substrates_and_three_owners(self):
        outcome = self.reviewed()
        self.assertEqual({item["substrate"] for item in outcome["components"].values()},
                         {"hypervisor_partition", "rtos", "bare_metal", "virtual_machine", "posix",
                          "container", "external_service"})
        self.assertEqual({item["boundary"] for item in outcome["components"].values()},
                         {"in_vehicle", "operator", "external"})
        self.assertEqual({item["group"] for item in outcome["components"].values()},
                         {"topology", "substrate", "edge", "deployment_context", "market_segment",
                          "supporting"})
        self.assertEqual(outcome["external_reach"], ["charger", "cloud_link", "roadside_unit"])
        self.assertEqual({tuple(item["reaches_through"]) for item in outcome["external_paths"]},
                         {("vehicle",), (), ("edge",)})
        for stage in REVIEW_STAGES:
            self.assertEqual(outcome["stages"][stage], "CHECKED",
                             f"{stage} was not actually read for the shipped deployment")
        self.assertEqual(outcome["approval"], "NOT_GRANTED")

    def test_the_twin_reservation_carries_the_obligation_it_names(self):
        """Without the stated reservation the soft obligation exceeds the twin class ceiling."""
        document = load(self.DEPLOYMENT)
        for component in document["components"]:
            if component["name"] == "twin":
                component.pop("reservation")
        with self.assertRaises(InvalidContract) as caught:
            review(document, self.pool)
        self.assertIn("stricter than the best_effort ceiling", str(caught.exception))

    def test_the_real_time_ecu_needs_the_partition_the_example_declares(self):
        """Move the same ECU onto the zone's plain POSIX side and the placement stops being possible.

        This is the sentence the mission asks for: the deployment is not assumed to run one runtime
        model, and the checker is what notices when a description quietly pretends otherwise.
        """
        document = load(self.DEPLOYMENT)
        for component in document["components"]:
            if component["name"] == "zone_front":
                component["substrate"] = "posix"
        with self.assertRaises(InvalidContract) as caught:
            review(document, self.pool)
        self.assertIn("cannot be hosted by", str(caught.exception))
        self.assertIn("brake_ecu", str(caught.exception))


class ArchitectureObligations(unittest.TestCase):
    def setUp(self):
        self.contract = {"facets": {"timing": {"class": "hard"}, "state": {"mode": "stateless"}}}
        self.pin = digest(self.contract)

    def pinned(self, **component):
        base = {"name": "ecu", "architecture": "distributed_ecu", "substrate": "rtos"}
        base.update(component)
        return deployment(dict(base, contract=self.pin))

    def test_a_stricter_obligation_than_the_ceiling_needs_a_reservation(self):
        self.assertEqual(review(self.pinned(), {self.pin: self.contract})["stages"]["timing"], "CHECKED")
        stricter = {"facets": {"timing": {"class": "hard"}}}
        pin = digest(stricter)
        document = deployment({"name": "twins", "architecture": "digital_twin", "substrate": "posix",
                               "contract": pin})
        message = refused(document, {pin: stricter})
        self.assertIn("stricter than the best_effort ceiling", message)
        self.assertTrue(review(deployment({"name": "twins", "architecture": "digital_twin",
                                           "substrate": "posix", "contract": pin,
                                           "reservation": "A parked-service mode with the wheels chocked."}),
                               {pin: stricter})["stages"]["timing"])

    def test_a_stateful_obligation_needs_a_class_that_persists(self):
        stateful = {"facets": {"timing": {"class": "best_effort"}, "state": {"mode": "stateful"}}}
        pin = digest(stateful)
        document = deployment({"name": "edge", "architecture": "edge_computing", "substrate": "posix"},
                              {"name": "device", "architecture": "iot", "substrate": "external_service",
                               "inside": "edge", "contract": pin})
        self.assertIn("outside the operator", refused(document, {pin: stateful}))
        # The same promise on the operator's own side is a design decision, not a contradiction.
        self.assertEqual(review(deployment({"name": "mirror", "architecture": "digital_twin",
                                            "substrate": "container", "contract": pin}),
                                {pin: stateful})["stages"]["state"], "CHECKED")

    def test_member_facets_are_read_in_both_dialects(self):
        inline = {"members": {"speed": {"facets": {"timing": {"class": "hard"}}}},
                  "facets": {"timing": {"class": "best_effort"}}}
        pin = digest(inline)
        refused(deployment({"name": "twins", "architecture": "digital_twin", "substrate": "posix",
                            "contract": pin}), {pin: inline})
        referenced = {"contracts": {"motion": "sha-motion"},
                      "members": {"speed": {"facets": {"timing": "motion"}}},
                      "facets": {}}
        ref_pin = digest(referenced)
        strict = {"facets": {"timing": {"class": "hard"}}}
        pool = {ref_pin: referenced, "sha-motion": strict}
        document = deployment({"name": "twins", "architecture": "digital_twin", "substrate": "posix",
                               "contract": ref_pin})
        self.assertIn("stricter than the best_effort ceiling", refused(document, pool))
        # Unresolved references are a refusal, not an absence of obligation.
        self.assertIn("this review was not given",
                      refused(document, {ref_pin: referenced}))
        self.assertIn("no such alias", refused(
            deployment({"name": "twins", "architecture": "digital_twin", "substrate": "posix",
                        "contract": ref_pin}),
            {ref_pin: dict(referenced, contracts={})}))

    def test_a_vocabulary_the_schema_does_not_declare_is_refused(self):
        for facets, phrase in (({"timing": {"class": "urgent"}}, "timing class 'urgent'"),
                               ({"state": {"mode": "sometimes"}}, "state mode 'sometimes'")):
            with self.subTest(facets=sorted(facets)):
                pin = digest({"facets": facets})
                self.assertIn(phrase, refused(deployment(dict(ZONE, contract=pin)), {pin: {"facets": facets}}))

    def test_a_facet_that_is_neither_a_facet_nor_a_reference_is_refused(self):
        document_contract = {"members": {"speed": {"facets": {"timing": 7}}}, "facets": {}}
        pin = digest(document_contract)
        self.assertIn("neither a facet nor a reference",
                      refused(deployment(dict(ZONE, contract=pin)), {pin: document_contract}))


ARCHIVE_PATH = data_path("governance", "architecture-coverage.json")


if __name__ == "__main__":
    unittest.main()
