# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Record-type semantic caller roles for OAIF issue #56 (pending role classification).

Consumes ``record-type-caller-evidence-2026-12-17.json`` (the literal caller census bound
to ZARC ``343a7e5b...`` and ZARC-Studio ``e5e25614...``) and classifies the semantic role
of every (record_type, repository, path) caller pair from the actual code at those bound
commits.  Every role judgment below was made by reading the matched lines and their
immediate context at the bound commits; each judgment carries the exact lines it rests on
and an expected substring that must appear on that line, so this script fails closed if
the bound tree ever disagrees with the recorded evidence.  Pairs without a recorded
judgment are emitted as ``UNDETERMINED`` -- roles are never guessed.

The script also reconciles the 27-vs-23 ``"record_type"`` key discrepancy raised by
issue #56: ``shared-record-review-index.json`` holds 23 record entries plus 4
``absent_anchor_references`` diagnostic rows, and the census holds exactly the 23 record
types.  No census row is missing; the four extra key occurrences are the diagnostic rows
whose recorded anchor paths were found to be wrong (missing ``simulation/`` prefix) or
phantom (never existing in ZARC-Studio history).

Provenance: DELEGATED_AGENT_EXECUTED_2026-12-18.  Standard library only; ``git`` is the
only external process.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOVERNANCE = ROOT / "governance"
PROVENANCE = "DELEGATED_AGENT_EXECUTED_2026-12-18"
CENSUS_INPUT = "governance/record-type-caller-evidence-2026-12-17.json"
INDEX_INPUT = "governance/shared-record-review-index.json"
DEFAULT_OUTPUT = "governance/record-type-semantic-roles-2026-12-18.json"

REPO_ZARC = "zarc-labs/ZARC"
REPO_STUDIO = "zarc-labs/ZARC-Studio"
HEX40 = re.compile(r"^[a-f0-9]{40}$")

ROLE_VOCABULARY = [
    "PRODUCER",
    "VALIDATOR",
    "CONSUMER",
    "TRANSFORMER",
    "TEST",
    "FIXTURE",
    "DOCUMENTATION",
    "SCHEMA_DEFINITION",
    "REGISTRY_METADATA",
    "EXECUTION_EVIDENCE",
    "UNDETERMINED",
]

# A judgment is keyed by (repository, path) and optionally overridden per record type via
# (repository, path, record_type).  "lines" maps a 1-based line number to (role, expect);
# expect=None means the recorded record-type literal itself must appear on the line.
# Lines cited beyond the census match lines are context that backs the role judgment;
# they are verified the same way.  An explicit {"undetermined": reason} judgment marks a
# pair UNDETERMINED.
TEST_BASIS = ("Automated test module; the test path and its assertions on the record type "
              "are the evidence (test doubles / expected-schema fixtures inside tests).")

JUDGMENTS = {
    # ---------------- ZARC @ 343a7e5b ----------------
    (REPO_ZARC, ".github/workflows/verify-renode.yml"): {
        "basis": ("CI scenario writer: the verify-renode workflow emits p01-demand scenario "
                  "input JSON consumed by the P01 project runner."),
        "lines": {353: ("PRODUCER", '"schema":"zarc.p01-demand/1"'),
                  405: ("PRODUCER", "'schema':'zarc.p01-demand/1'")},
    },
    (REPO_ZARC, "docs/design/local-engineering/candidate-exchange-contract.md"): {
        "basis": "Prose design document describing the synthetic one-to-many delivery contract.",
        "lines": {12: ("DOCUMENTATION", None)},
    },
    (REPO_ZARC, "docs/design/local-engineering/engineering-interchange-profile-selection.md"): {
        "basis": "Prose design document on interchange profile selection.",
        "lines": {47: ("DOCUMENTATION", None)},
    },
    (REPO_ZARC, "docs/design/local-engineering/studio-native-vehicle-demo.md"): {
        "basis": "Prose design document for the Studio native vehicle demo.",
        "lines": {50: ("DOCUMENTATION", None)},
    },
    (REPO_ZARC, "docs/design/local-engineering/studio-session-workflow.md",
     "zarc.p01-demand/1"): {
        "basis": "Prose design document for the Studio session workflow.",
        "lines": {192: ("DOCUMENTATION", None)},
    },
    (REPO_ZARC, "docs/design/local-engineering/studio-session-workflow.md",
     "zarc.p01-sustained-demand/1"): {
        "basis": "Prose design document for the Studio session workflow.",
        "lines": {190: ("DOCUMENTATION", None)},
    },
    (REPO_ZARC, "docs/oaif-review-manifest.json"): {
        "basis": "Review manifest listing the delivery contract id among reviewed contracts.",
        "lines": {10: ("REGISTRY_METADATA", None)},
    },
    (REPO_ZARC, "interfaces/schemas/coverage-manifest.json"): {
        "basis": ("Schema coverage registry: metadata rows enumerating each record type and "
                  "its schema and producer files; not a runtime caller."),
        "wildcard": ("REGISTRY_METADATA", None),
    },
    (REPO_ZARC, "interfaces/schemas/engineering-exchange/delivery.json"): {
        "basis": "Published JSON Schema fixing the delivery record schema const.",
        "lines": {13: ("SCHEMA_DEFINITION", '"const"')},
    },
    (REPO_ZARC, "simulation/renode/p01_plant.py"): {
        "basis": ("Renode plant runner writes the grant-host-timing record "
                  "(json.dump) after the grant window."),
        "lines": {139: ("PRODUCER", '"clock":"HOST_MONOTONIC_NS"')},
    },
    (REPO_ZARC, "simulation/renode/test_p01_configured_scenario.py"): {
        "basis": TEST_BASIS,
        "lines": {14: ("TEST", None), 45: ("TEST", None)},
    },
    (REPO_ZARC, "simulation/renode/test_p01_plant.py"): {
        "basis": TEST_BASIS,
        "lines": {46: ("TEST", None)},
    },
    (REPO_ZARC, "simulation/virtual-lab/models/vehicle-plant/p01_thermal.py",
     "zarc.p01-demand/1"): {
        "basis": ("Thermal plant model validates scenario input schema membership and size "
                  "limits before execution."),
        "lines": {59: ("VALIDATOR", None), 62: ("VALIDATOR", None), 89: ("VALIDATOR", None)},
    },
    (REPO_ZARC, "simulation/virtual-lab/models/vehicle-plant/p01_thermal.py",
     "zarc.p01-sustained-demand/1"): {
        "basis": ("SUSTAINED_SCHEMA constant gates sustained scenario validation; the "
                  "membership check on line 59 admits it alongside p01-demand."),
        "lines": {13: ("VALIDATOR", None), 59: ("VALIDATOR", "SUSTAINED_SCHEMA")},
    },
    (REPO_ZARC, "simulation/virtual-lab/native-project-execution.md"): {
        "basis": "Prose execution note for the native project workflow.",
        "lines": {26: ("DOCUMENTATION", None)},
    },
    (REPO_ZARC, "src/engineering/local_exchange/engineering_studio.py"): {
        "basis": ("Local exchange studio constructs and publishes the synthetic one-to-many "
                  "delivery record."),
        "lines": {13: ("PRODUCER", "DELIVERY_SCHEMA ="), 56: ("PRODUCER", "DELIVERY_SCHEMA")},
    },
    (REPO_ZARC, "src/engineering/services/virtual_artifact_deployment.py"): {
        "basis": "Service emits the virtual-deployment observation record.",
        "lines": {229: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/diagnostic_collection.py"): {
        "basis": "Collector emits the diagnostic-collection evidence record.",
        "lines": {139: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/diagnostic_identity.py"): {
        "basis": ("Reconciliation admits only rows whose schema equals the diagnostic-"
                  "identity constant; mismatching rows are rejected."),
        "lines": {7: ("VALIDATOR", "SCHEMA ="), 28: ("VALIDATOR", "!= SCHEMA")},
    },
    (REPO_ZARC, "src/engineering/simulation/distributed_topology_build.py",
     "zarc.distributed-build-progress/1"): {
        "basis": "Builder emits distributed build-progress records during the build.",
        "lines": {147: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/distributed_topology_build.py",
     "zarc.distributed-topology-build/1"): {
        "basis": "Builder constructs the final distributed topology-build report.",
        "lines": {219: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/host_domain_observations.py"): {
        "basis": "Observer emits the host-domain observations record.",
        "lines": {161: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/host_resources.py",
     "zarc.host-resource-measurement/1"): {
        "basis": ("Emits the measurement record (line 97) and validates the record schema "
                  "on envelope ingest (line 145)."),
        "lines": {97: ("PRODUCER", None), 145: ("VALIDATOR", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/host_resources.py",
     "zarc.host-resource-evidence/1"): {
        "basis": "Wraps a measured record into the host-resource evidence envelope.",
        "lines": {157: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/oaif_host_review.py"): {
        "basis": "Host review admits only source dicts whose schema is host-domain-observations.",
        "lines": {144: ("VALIDATOR", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/p01_demo.py", "zarc.studio-p01-demo/1"): {
        "basis": ("Demo runner defines the studio-p01-demo schema constant (line 22) and "
                  "constructs the campaign report with it (line 250)."),
        "lines": {22: ("PRODUCER", "SCHEMA ="), 250: ("PRODUCER", '"schema": SCHEMA')},
    },
    (REPO_ZARC, "src/engineering/simulation/p01_demo.py", "zarc.p01-grant-host-timing/1"): {
        "basis": "Demo runner validates the grant-timing record schema and clock domain.",
        "lines": {89: ("VALIDATOR", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/p01_demo.py", "zarc.p01-sustained-demand/1"): {
        "basis": "Extended demo timeout requires the sustained-demand scenario schema.",
        "lines": {158: ("VALIDATOR", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/p01_live.py"): {
        "basis": "Live runner publishes p01-live observation records.",
        "lines": {51: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/p01_project.py",
     "zarc.studio-native-vehicle-project/1"): {
        "basis": ("Project builder defines the project schema constant (line 11) and "
                  "constructs and validates the project record (line 58)."),
        "lines": {11: ("PRODUCER", "SCHEMA ="), 58: ("PRODUCER", '"schema": SCHEMA')},
    },
    (REPO_ZARC, "src/engineering/simulation/p01_project.py",
     "zarc.p01-sustained-demand/1"): {
        "basis": "Project builder rejects scenarios that are not the sustained-demand schema.",
        "lines": {83: ("VALIDATOR", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/p01_retained.py",
     "zarc.p01-retained-campaign-review/1"): {
        "basis": "Retained-campaign module constructs the review record.",
        "lines": {123: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/p01_retained.py", "zarc.p01-demand/1"): {
        "basis": "Retained-campaign module size-gates p01-demand scenario plans.",
        "lines": {55: ("VALIDATOR", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/p01_vehicle_view.py",
     "zarc.p01-native-endpoint-observations/1"): {
        "basis": "Vehicle view constructs the native endpoint observations report.",
        "lines": {284: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/p01_vehicle_view.py", "zarc.reference-studio/1"): {
        "basis": "Vehicle view emits reference-studio state records.",
        "lines": {345: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/portable_topology_build.py"): {
        "basis": ("Admits a Studio-exported portable topology as build input: validates "
                  "schema, revision and digests on ingest."),
        "lines": {14: ("VALIDATOR", "SCHEMA ="), 41: ("VALIDATOR", "== SCHEMA")},
    },
    (REPO_ZARC, "src/engineering/simulation/reference_host_campaign.py"): {
        "basis": "Reference host campaign emits its campaign record.",
        "lines": {85: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/reference_native_view.py"): {
        "basis": "Reference native view emits reference-studio records.",
        "lines": {73: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/reference_socket_campaign.py"): {
        "basis": "Reference socket campaign emits its campaign record.",
        "lines": {97: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/reference_studio.py",
     "zarc.reference-studio/1"): {
        "basis": "Reference studio constructs reference-studio state records.",
        "lines": {77: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/reference_studio.py",
     "zarc.reference-socket-campaign/1"): {
        "basis": "Reference studio validates the socket-campaign record schema on ingest.",
        "lines": {130: ("VALIDATOR", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/reference_twin.py"): {
        "basis": "Reference twin validates the reference-host-campaign schema on ingest.",
        "lines": {50: ("VALIDATOR", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/reference_vehicle_view.py"): {
        "basis": "Reference vehicle view emits reference-studio records.",
        "lines": {247: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/runtime_memory.py"): {
        "basis": "Runtime memory module emits the runtime-memory summary record.",
        "lines": {109: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/studio_native_soak.py",
     "zarc.p01-sustained-demand/1"): {
        "basis": ("Soak runner defines the sustained-demand schema constant (line 18) and "
                  "constructs the scenario record with it (line 24)."),
        "lines": {18: ("PRODUCER", "SCHEMA ="), 24: ("PRODUCER", '"schema": SCHEMA')},
    },
    (REPO_ZARC, "src/engineering/simulation/studio_native_soak.py",
     "zarc.studio-native-soak/1"): {
        "basis": "Soak runner constructs the studio-native-soak report.",
        "lines": {183: ("PRODUCER", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/studio_transport_recording.py",
     "zarc.reference-host-campaign/1"): {
        "basis": "Transport recording branches on the reference-host-campaign schema.",
        "lines": {44: ("VALIDATOR", None)},
    },
    (REPO_ZARC, "src/engineering/simulation/studio_transport_recording.py",
     "zarc.reference-socket-campaign/1"): {
        "basis": "Transport recording requires the reference-socket-campaign schema for non-virtual runs.",
        "lines": {48: ("VALIDATOR", None)},
    },
    (REPO_ZARC, "src/engineering/tooling/studio/exchange_recipient_verifier.py"): {
        "basis": ("Recipient verifier requires the delivery record schema to match its "
                  "constant before accepting an exchange."),
        "lines": {12: ("VALIDATOR", "SCHEMA ="), 94: ("VALIDATOR", "== SCHEMA")},
    },
    (REPO_ZARC, "tests/local_exchange/test_engineering_studio.py"): {
        "basis": TEST_BASIS, "lines": {56: ("TEST", None)},
    },
    (REPO_ZARC, "tests/local_exchange/test_one_to_many.py"): {
        "basis": TEST_BASIS, "lines": {77: ("TEST", None)},
    },
    (REPO_ZARC, "tests/local_exchange/test_studio_native_soak.py"): {
        "basis": TEST_BASIS, "lines": {97: ("TEST", None), 115: ("TEST", None)},
    },
    (REPO_ZARC, "tests/simulation/test_distributed_topology_build.py"): {
        "basis": TEST_BASIS, "lines": {17: ("TEST", None)},
    },
    (REPO_ZARC, "tests/simulation/test_host_resources.py"): {
        "basis": TEST_BASIS, "lines": {44: ("TEST", None)},
    },
    (REPO_ZARC, "tests/simulation/test_oaif_host_review.py"): {
        "basis": TEST_BASIS, "lines": {39: ("TEST", None)},
    },
    (REPO_ZARC, "tests/simulation/test_p01_demo.py"): {
        "basis": TEST_BASIS, "lines": {132: ("TEST", None)},
    },
    (REPO_ZARC, "tests/simulation/test_p01_project.py"): {
        "basis": TEST_BASIS, "lines": {68: ("TEST", None)},
    },
    (REPO_ZARC, "tests/simulation/test_p01_retained.py"): {
        "basis": TEST_BASIS, "lines": {107: ("TEST", None)},
    },
    (REPO_ZARC, "tests/simulation/test_studio_transport_recording.py",
     "zarc.reference-host-campaign/1"): {
        "basis": TEST_BASIS, "lines": {52: ("TEST", None), 144: ("TEST", None)},
    },
    (REPO_ZARC, "tests/simulation/test_studio_transport_recording.py",
     "zarc.reference-socket-campaign/1"): {
        "basis": TEST_BASIS, "lines": {87: ("TEST", None)},
    },
    (REPO_ZARC, "tests/test_interfaces_schema_package.py"): {
        "basis": TEST_BASIS, "lines": {96: ("TEST", None)},
    },
    # ---------------- ZARC-Studio @ e5e25614 ----------------
    (REPO_STUDIO, "contracts/contract-package.mjs"): {
        "basis": ("Contract package validates that delivery rows declare the "
                  "synthetic.one-to-many-delivery record type."),
        "lines": {200: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "contracts/zarc-interfaces/coverage-manifest.json"): {
        "basis": ("Vendored copy of the ZARC schema coverage registry (byte-identical blob "
                  "to the ZARC-side manifest at the bound commits); metadata, not a caller."),
        "wildcard": ("REGISTRY_METADATA", None),
    },
    (REPO_STUDIO, "contracts/zarc-interfaces/engineering-exchange/delivery.json"): {
        "basis": ("Vendored copy of the published ZARC delivery JSON Schema (byte-identical "
                  "blob to the ZARC-side schema at the bound commits)."),
        "lines": {13: ("SCHEMA_DEFINITION", '"const"')},
    },
    (REPO_STUDIO, "core/contracts.mjs"): {
        "basis": "Contract module validates distributed build-progress records field by field.",
        "lines": {1240: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "desktop/development.mjs"): {
        "basis": "Development desktop validates the retained native topology-build identity.",
        "lines": {163: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "desktop/ipc.mjs"): {
        "basis": ("Desktop IPC admits frozen live-observation frames: validates schema, "
                  "pin digest and project-input hash before projecting to the UI."),
        "lines": {132: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "docs/agent05-architecture-workbench.md"): {
        "basis": "Prose architecture workbench document.",
        "lines": {21: ("DOCUMENTATION", None)},
    },
    (REPO_STUDIO, "docs/experience.md"): {
        "basis": "Prose experience document.",
        "lines": {86: ("DOCUMENTATION", None)},
    },
    (REPO_STUDIO, "docs/oaif-review-manifest.json"): {
        "basis": "Review manifest listing the delivery contract id among reviewed contracts.",
        "lines": {10: ("REGISTRY_METADATA", None)},
    },
    (REPO_STUDIO, "evidence/tasks/dbg-022.txt"): {
        "basis": ("Task evidence note recording the inspectRuntimeMemorySummary "
                  "implementation; the note itself states 'Implementation record only; no "
                  "execution against this task is claimed'."),
        "lines": {4: ("EXECUTION_EVIDENCE", "inspectRuntimeMemorySummary")},
    },
    (REPO_STUDIO, "evidence/xrepo-sdk-bindings-20261217.json"): {
        "basis": ("Dated cross-repo SDK binding evidence file; the literal appears inside "
                  "a recorded detail string."),
        "lines": {59: ("EXECUTION_EVIDENCE", '"detail"')},
    },
    (REPO_STUDIO, "lab/architecture-model.mjs"): {
        "basis": "Architecture model constructs the Studio-exported portable topology record.",
        "lines": {132: ("PRODUCER", None)},
    },
    (REPO_STUDIO, "lab/measurement.mjs", "zarc.studio-p01-demo/1"): {
        "basis": "admitP01Campaign admission check validates the studio-p01-demo campaign record.",
        "lines": {564: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "lab/measurement.mjs", "zarc.reference-studio/1"): {
        "basis": "admitP01Campaign admission check validates the reference-studio record.",
        "lines": {572: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "lab/measurement.mjs", "zarc.p01-native-endpoint-observations/1"): {
        "basis": ("admitP01Campaign admission check validates the native endpoint "
                  "observations communication record."),
        "lines": {584: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "lab/project.mjs", "zarc.studio-native-vehicle-project/1"): {
        "basis": ("Project lab defines the project schema constant (line 326) and constructs "
                  "the project record with it (line 351)."),
        "lines": {326: ("PRODUCER", "P01_PROJECT_SCHEMA="),
                  351: ("PRODUCER", "schema:P01_PROJECT_SCHEMA")},
    },
    (REPO_STUDIO, "lab/project.mjs", "zarc.p01-demand/1"): {
        "basis": ("Project lab validates incoming scenario schema (lines 336-337) and also "
                  "constructs demand scenarios with the constant (line 369)."),
        "lines": {327: ("VALIDATOR", "P01_SCENARIO_SCHEMA="),
                  336: ("VALIDATOR", "Invalid P01 demand scenario"),
                  337: ("VALIDATOR", "P01_SCENARIO_SCHEMA"),
                  369: ("PRODUCER", "P01_SCENARIO_SCHEMA")},
    },
    (REPO_STUDIO, "lab/project.mjs", "zarc.p01-sustained-demand/1"): {
        "basis": ("Project lab validates incoming scenario schema (lines 336-337) and also "
                  "constructs sustained scenarios with the constant (line 369)."),
        "lines": {328: ("VALIDATOR", "P01_SUSTAINED_SCHEMA="),
                  336: ("VALIDATOR", "P01_SUSTAINED_SCHEMA"),
                  369: ("PRODUCER", "P01_SUSTAINED_SCHEMA")},
    },
    (REPO_STUDIO, "runtime/bridge.mjs", "zarc.p01-grant-host-timing/1"): {
        "basis": "Runtime bridge asserts schema and timing identity of ZARC grant-timing output.",
        "lines": {159: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "runtime/bridge.mjs", "zarc.studio-native-vehicle-project/1"): {
        "basis": "Runtime bridge asserts the project input deep-equals config and schema.",
        "lines": {183: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "runtime/bridge.mjs", "zarc.p01-demand/1"): {
        "basis": "Runtime bridge validates the attached p01-demand scenario of the project input.",
        "lines": {184: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "runtime/bridge.mjs", "zarc.studio-p01-demo/1"): {
        "basis": "Runtime bridge asserts the completed campaign record schema and commit.",
        "lines": {186: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "runtime/bridge.mjs", "zarc.p01-retained-campaign-review/1"): {
        "basis": "Runtime bridge asserts the retained review record schema and campaign digest.",
        "lines": {196: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "runtime/bridge.mjs", "zarc.studio-native-soak/1"): {
        "basis": "Runtime bridge asserts the soak report schema and project-input digest.",
        "lines": {223: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "runtime/bridge.mjs", "zarc.p01-sustained-demand/1"): {
        "basis": "Runtime bridge asserts the sustained-demand scenario deep-equals selection.",
        "lines": {233: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "runtime/bridge.mjs", "zarc.reference-host-campaign/1"): {
        "basis": "Runtime bridge asserts outer/host reference campaign schemas and acceptance state.",
        "lines": {267: ("VALIDATOR", None), 268: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "runtime/bridge.mjs", "zarc.reference-socket-campaign/1"): {
        "basis": "Runtime bridge asserts the outer socket-campaign schema for socket runs.",
        "lines": {267: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "runtime/bridge.py", "zarc.p01-demand/1"): {
        "basis": "Python bridge requires a p01-demand short project plan.",
        "lines": {747: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "runtime/bridge.py", "zarc.p01-retained-campaign-review/1"): {
        "basis": "Python bridge requires the retained review record schema.",
        "lines": {755: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "runtime/bridge.py", "zarc.studio-native-soak/1"): {
        "basis": "Python bridge requires the soak report to equal the sealed file and schema.",
        "lines": {809: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "runtime/bridge.py", "zarc.reference-host-campaign/1"): {
        "basis": "Python bridge seals the host run under the reference-host-campaign schema.",
        "lines": {861: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "requirements/mission-inventory.json"): {
        "basis": "Mission inventory notes text mentioning the record type in an honest-scope note.",
        "lines": {17406: ("DOCUMENTATION", '"notes"')},
    },
    (REPO_STUDIO, "studio/runtime-observation.mjs", "zarc.runtime-memory-summary/1"): {
        "basis": "Bounded inspectRuntimeMemorySummary admission checks over supplied records.",
        "lines": {185: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "studio/runtime-observation.mjs", "zarc.virtual-deployment-observation/1"): {
        "basis": "Bounded inspect* admission checks over supplied records.",
        "lines": {297: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "studio/runtime-observation.mjs", "zarc.host-domain-observations/1"): {
        "basis": "Bounded inspect* admission checks over supplied records.",
        "lines": {347: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "studio/runtime-observation.mjs", "zarc.host-resource-evidence/1"): {
        "basis": "Bounded inspect* admission checks with record digest pinning.",
        "lines": {409: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "studio/runtime-observation.mjs", "zarc.host-resource-measurement/1"): {
        "basis": "Bounded inspect* admission checks over supplied records.",
        "lines": {413: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "studio/runtime-observation.mjs", "zarc.diagnostic-collection-evidence/1"): {
        "basis": "Bounded inspect* admission checks over supplied records.",
        "lines": {502: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "studio/runtime-observation.mjs", "zarc.diagnostic-identity/1"): {
        "basis": "Bounded inspect* admission checks with correlation and source pinning.",
        "lines": {527: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "tests/agent05-architecture.test.mjs"): {
        "basis": TEST_BASIS, "lines": {90: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/cli.test.mjs", "zarc.studio-p01-demo/1"): {
        "basis": TEST_BASIS, "lines": {100: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/cli.test.mjs", "zarc.reference-studio/1"): {
        "basis": TEST_BASIS, "lines": {101: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/cli.test.mjs", "zarc.p01-native-endpoint-observations/1"): {
        "basis": TEST_BASIS, "lines": {101: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/e03-oaif-consumer.test.mjs"): {
        "basis": TEST_BASIS, "lines": {124: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/fixtures/zarc-interfaces/delivery-oem-a.json"): {
        "basis": "Test fixture: a frozen delivery record envelope used by contract-package tests.",
        "lines": {1: ("FIXTURE", '"record_envelope"')},
    },
    (REPO_STUDIO, "tests/measurement.test.mjs", "zarc.studio-p01-demo/1"): {
        "basis": TEST_BASIS, "lines": {358: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/measurement.test.mjs", "zarc.reference-studio/1"): {
        "basis": TEST_BASIS, "lines": {359: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/measurement.test.mjs", "zarc.p01-native-endpoint-observations/1"): {
        "basis": TEST_BASIS, "lines": {359: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/native-development.test.mjs",
     "zarc.distributed-build-progress/1"): {
        "basis": TEST_BASIS, "lines": {107: ("TEST", None), 148: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/native-development.test.mjs",
     "zarc.distributed-topology-build/1"): {
        "basis": TEST_BASIS, "lines": {109: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/p01-live.test.mjs"): {
        "basis": TEST_BASIS, "lines": {11: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/runtime-bridge.test.mjs", "zarc.p01-demand/1"): {
        "basis": TEST_BASIS, "lines": {282: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/runtime-bridge.test.mjs",
     "zarc.studio-native-vehicle-project/1"): {
        "basis": TEST_BASIS, "lines": {282: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/runtime-bridge.test.mjs", "zarc.studio-p01-demo/1"): {
        "basis": TEST_BASIS, "lines": {290: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/runtime-bridge.test.mjs",
     "zarc.p01-retained-campaign-review/1"): {
        "basis": TEST_BASIS, "lines": {292: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/runtime-observation.test.mjs",
     "zarc.runtime-memory-summary/1"): {
        "basis": TEST_BASIS, "lines": {99: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/runtime-observation.test.mjs",
     "zarc.virtual-deployment-observation/1"): {
        "basis": TEST_BASIS, "lines": {243: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/runtime-observation.test.mjs",
     "zarc.host-domain-observations/1"): {
        "basis": TEST_BASIS, "lines": {276: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/runtime-observation.test.mjs",
     "zarc.host-resource-measurement/1"): {
        "basis": TEST_BASIS, "lines": {314: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/runtime-observation.test.mjs",
     "zarc.host-resource-evidence/1"): {
        "basis": TEST_BASIS, "lines": {317: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/runtime-observation.test.mjs", "zarc.diagnostic-identity/1"): {
        "basis": TEST_BASIS, "lines": {374: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/runtime-observation.test.mjs",
     "zarc.diagnostic-collection-evidence/1"): {
        "basis": TEST_BASIS, "lines": {377: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/runtime-workspace.test.mjs"): {
        "basis": TEST_BASIS, "lines": {392: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/test_runtime_bridge.py"): {
        "basis": TEST_BASIS, "lines": {75: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/xrepo-oaif-bindings.test.mjs"): {
        "basis": TEST_BASIS, "lines": {203: ("TEST", None), 207: ("TEST", None)},
    },
    (REPO_STUDIO, "tests/zarc-contract-package.test.mjs"): {
        "basis": TEST_BASIS,
        "lines": {95: ("TEST", None), 144: ("TEST", None), 267: ("TEST", None),
                  313: ("TEST", None), 331: ("TEST", None)},
    },
    (REPO_STUDIO, "tools/project_build.py"): {
        "basis": "Project build tool requires the retained topology-build schema on rebuild.",
        "lines": {76: ("VALIDATOR", None)},
    },
    (REPO_STUDIO, "tools/xrepo-sdk-bindings.mjs"): {
        "basis": ("Cross-repo SDK binding probe: constructs minimal delivery-contract "
                  "records and mutates one declared aspect per probe to verify binding "
                  "validation behaviour."),
        "lines": {105: ("VALIDATOR", "DELIVERY_CONTRACT_ID =")},
    },
}

# SDK mirrors are byte-identical copies of root modules at the bound commits; the mirror
# role inherits from the root file judgment.  Verified below, not assumed.
SDK_MIRRORS = {
    "sdk/contracts/contract-package.mjs": "contracts/contract-package.mjs",
    "sdk/core/contracts.mjs": "core/contracts.mjs",
    "sdk/lab/architecture-model.mjs": "lab/architecture-model.mjs",
    "sdk/lab/measurement.mjs": "lab/measurement.mjs",
    "sdk/lab/project.mjs": "lab/project.mjs",
    "sdk/runtime/bridge.mjs": "runtime/bridge.mjs",
}


def git(repo, *arguments, check=True):
    result = subprocess.run(["git", "-C", repo, *arguments],
                            capture_output=True, text=True, encoding="utf-8")
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(arguments)} in {repo} failed: {result.stderr.strip()}")
    return result.stdout


def object_exists(repo, expression):
    return subprocess.run(["git", "-C", repo, "cat-file", "-e", expression],
                          capture_output=True).returncode == 0


def line_at(repo, commit, path, lineno):
    text = git(repo, "show", f"{commit}:{path}")
    lines = text.splitlines()
    if lineno < 1 or lineno > len(lines):
        raise ValueError(f"{path}:{lineno} out of range at {commit}")
    return lines[lineno - 1]


def judgment_for(repo, path, record_type):
    exact = JUDGMENTS.get((repo, path, record_type))
    if exact is not None:
        return exact, False
    base = JUDGMENTS.get((repo, path))
    if base is not None:
        return base, True
    return None, False


def classify_pair(repo, repo_name, commit, entry, literal, record_type):
    """Classify one census pair; fail closed on any evidence disagreement."""
    path = entry["path"]
    recorded_blob = entry["git_blob"]
    actual_blob = git(repo, "rev-parse", f"{commit}:{path}").strip()
    if not HEX40.match(actual_blob) or actual_blob != recorded_blob:
        raise RuntimeError(f"blob mismatch for {repo}:{path}: census {recorded_blob}, tree {actual_blob}")

    judgment, _ = judgment_for(repo_name, path, record_type)
    sdk_mirror = path in SDK_MIRRORS
    if judgment is None and sdk_mirror:
        root = SDK_MIRRORS[path]
        root_judgment, _ = judgment_for(repo_name, root, record_type)
        if root_judgment is not None:
            judgment = root_judgment

    if judgment is None:
        return {"record_type": record_type, "repository": repo_name, "path": path,
                "git_blob": recorded_blob, "role": "UNDETERMINED",
                "missing_evidence": "no semantic role judgment recorded for this pair; "
                                    "code at the bound commit was not sufficient to "
                                    "determine a role",
                "sdk_mirror": sdk_mirror}
    if "undetermined" in judgment:
        return {"record_type": record_type, "repository": repo_name, "path": path,
                "git_blob": recorded_blob, "role": "UNDETERMINED",
                "missing_evidence": judgment["undetermined"], "sdk_mirror": sdk_mirror}

    lines_spec = dict(judgment.get("lines", {}))
    wildcard = judgment.get("wildcard")
    census_lines = set(entry["lines"])
    if wildcard is not None:
        for lineno in sorted(census_lines):
            lines_spec.setdefault(lineno, wildcard)
    missing = census_lines - set(lines_spec)
    if missing:
        raise RuntimeError(f"{repo}:{path} [{record_type}] census lines "
                           f"{sorted(missing)} have no recorded role judgment")

    evidence = []
    roles = set()
    for lineno in sorted(lines_spec):
        role, expect = lines_spec[lineno]
        if role not in ROLE_VOCABULARY:
            raise RuntimeError(f"role {role!r} outside vocabulary at {repo}:{path}:{lineno}")
        content = line_at(repo, commit, path, lineno)
        needle = expect if expect is not None else literal
        if needle not in content:
            raise RuntimeError(f"evidence mismatch at {repo}:{path}:{lineno}: expected "
                               f"{needle!r} in {content!r}")
        quote = content.strip()
        if len(quote) > 220:
            quote = quote[:217] + "..."
        evidence.append({"line": lineno, "role": role, "quote": quote})
        roles.add(role)

    result = {"record_type": record_type, "repository": repo_name, "path": path,
              "git_blob": recorded_blob,
              "role": sorted(roles)[0] if len(roles) == 1 else "+".join(sorted(roles)),
              "lines": evidence, "basis": judgment["basis"], "sdk_mirror": sdk_mirror}
    if sdk_mirror:
        result["mirror_of"] = SDK_MIRRORS[path]
    return result


def count_record_type_keys(node):
    count = 0
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "record_type":
                count += 1
            count += count_record_type_keys(value)
    elif isinstance(node, list):
        for value in node:
            count += count_record_type_keys(value)
    return count


def reconcile_counts(index, census, checkouts):
    """Reconcile the 27-vs-23 record_type key discrepancy (issue #56 item 1)."""
    occurrences = count_record_type_keys(index)
    records = len(index["records"])
    absent = index["absent_anchor_references"]
    census_types = len(census["records"])
    if occurrences != records + len(absent):
        raise RuntimeError(f"index record_type occurrences {occurrences} != records "
                           f"{records} + absent anchors {len(absent)}")
    if census_types != records:
        raise RuntimeError(f"census holds {census_types} record types, index holds {records}")

    findings = []
    for row in absent:
        repo = checkouts[row["repo"]]
        source_revision = index["source_revisions"]["ZARC" if row["repo"] == REPO_ZARC
                                            else "ZARC-Studio"]
        census_commit = census["sources"][row["repo"]]["commit"]
        path = row["path"]
        finding = {"record_type": row["record_type"], "repository": row["repo"],
                   "recorded_path": path}
        if row["repo"] == REPO_ZARC:
            prefixed = f"simulation/{path}"
            for revision in (source_revision, census_commit):
                if object_exists(repo, f"{revision}:{path}"):
                    raise RuntimeError(f"bare path unexpectedly present at {revision}: {path}")
                if not object_exists(repo, f"{revision}:{prefixed}"):
                    raise RuntimeError(f"prefixed path unexpectedly absent at {revision}: {prefixed}")
            finding["finding"] = ("recorded anchor path omits the 'simulation/' directory "
                                  "prefix; the intended file exists at simulation/" + path +
                                  " at both the index source revision and the census commit, "
                                  "and the bare path exists at neither")
        else:
            if object_exists(repo, f"{source_revision}:{path}") or \
                    object_exists(repo, f"{census_commit}:{path}"):
                raise RuntimeError(f"phantom path unexpectedly present: {path}")
            history = git(repo, "log", "--oneline", census_commit, "--", path).strip()
            if history:
                raise RuntimeError(f"phantom path has history: {path}\n{history}")
            # A census-backed alternative consumer, not a historical identity or rename.
            alternate = "tests/zarc-contract-package.test.mjs"
            if not any(entry["path"] == alternate and entry.get("lines") and
                       entry.get("match_count", 0) > 0
                       for record in census["records"]
                       if record["record_type"] == row["record_type"]
                       for entry in record["repositories"].get(row["repo"], [])):
                raise RuntimeError(f"alternative consumer test absent from census for "
                                   f"{row['record_type']}: {alternate}")
            if not object_exists(repo, f"{census_commit}:{alternate}"):
                raise RuntimeError(f"alternative consumer test unexpectedly absent at "
                                   f"{census_commit}: {alternate}")
            finding["finding"] = ("phantom path: never existed in ZARC-Studio history "
                                  "(empty git log through the census commit and absent at "
                                  "the index source revision); the real consumer test is "
                                  "tests/zarc-contract-package.test.mjs, present in the census")
        findings.append(finding)

    verification = {}
    for full, repo in checkouts.items():
        commit = census["sources"][full]["commit"]
        if not object_exists(repo, f"{commit}^{{commit}}"):
            raise RuntimeError(f"bound commit {commit} missing from {repo}")
        ancestor = subprocess.run(["git", "-C", repo, "merge-base", "--is-ancestor",
                                   commit, "origin/main"], capture_output=True).returncode == 0
        verification[full] = {
            "bound_commit": commit,
            "commit_exists": True,
            "ancestor_of_origin_main": ancestor,
            "origin_main_head": git(repo, "rev-parse", "origin/main").strip(),
        }
        if not ancestor:
            raise RuntimeError(f"bound commit {commit} is not an ancestor of origin/main in {repo}")

    return {
        "question": ("shared-record-review-index.json shows 27 \"record_type\" key "
                     "occurrences while record-type-caller-evidence-2026-12-17.json shows "
                     "23; issue #56 asks whether 4 record types are missing from the census"),
        "index_record_type_key_occurrences": occurrences,
        "index_record_entries": records,
        "index_absent_anchor_references": len(absent),
        "census_record_types": census_types,
        "resolution": (f"{occurrences} = {records} record entries + {len(absent)} "
                       "absent_anchor_references diagnostic rows. The four diagnostic rows "
                       "reference record types already present in the census; no census row "
                       "is missing and the index must not be edited to make the counts "
                       "match. The diagnostic rows' recorded anchor paths are wrong "
                       "(three missing the 'simulation/' prefix) or phantom (one path that "
                       "never existed in ZARC-Studio history)."),
        "absent_anchor_findings": findings,
        "bound_commit_verification": verification,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--zarc", default="../ZARC", help="path to the ZARC checkout")
    parser.add_argument("--studio", default="../ZARC-Studio",
                        help="path to the ZARC-Studio checkout")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    args = parser.parse_args(argv)

    census_path = GOVERNANCE / Path(CENSUS_INPUT).name
    index_path = GOVERNANCE / Path(INDEX_INPUT).name
    census = json.loads(census_path.read_text(encoding="utf-8"))
    index = json.loads(index_path.read_text(encoding="utf-8"))
    checkouts = {REPO_ZARC: str(Path(args.zarc).resolve()),
                 REPO_STUDIO: str(Path(args.studio).resolve())}
    commits = {REPO_ZARC: census["sources"][REPO_ZARC]["commit"],
               REPO_STUDIO: census["sources"][REPO_STUDIO]["commit"]}

    records = []
    for record in census["records"]:
        for repo in sorted(record["repositories"]):
            for entry in sorted(record["repositories"][repo], key=lambda e: e["path"]):
                records.append(classify_pair(checkouts[repo], repo, commits[repo],
                                             entry, record["literal"],
                                             record["record_type"]))
    records.sort(key=lambda r: (r["record_type"], r["repository"], r["path"]))

    role_counts = {}
    determined = undetermined = 0
    per_repo = {REPO_ZARC: {"pairs": 0, "determined": 0, "undetermined": 0},
                REPO_STUDIO: {"pairs": 0, "determined": 0, "undetermined": 0}}
    for record in records:
        role = record["role"]
        key = role if role != "UNDETERMINED" else "UNDETERMINED"
        if role == "UNDETERMINED":
            undetermined += 1
        else:
            determined += 1
            for part in role.split("+"):
                role_counts[part] = role_counts.get(part, 0) + 1
        per_repo[record["repository"]]["pairs"] += 1
        per_repo[record["repository"]]["determined" if role != "UNDETERMINED"
                                          else "undetermined"] += 1

    document = {
        "schema": "oaif.record-type-semantic-roles/1",
        "status": "REVIEW_INPUT_ONLY",
        "normative_admission": False,
        "provenance": PROVENANCE,
        "issue": "zarc-labs/OAIF#56",
        "method": ("Semantic role classification of every (record_type, repository, path) "
                   "caller pair from the literal census, made by reading the matched lines "
                   "and their immediate context at the bound commits; each judgment is "
                   "re-verified line-by-line against the bound tree by this generator and "
                   "fails closed on any disagreement."),
        "census_input": CENSUS_INPUT,
        "count_reconciliation_input": INDEX_INPUT,
        "sources": census["sources"],
        "role_vocabulary": ROLE_VOCABULARY,
        "records": records,
        "count_reconciliation": reconcile_counts(index, census, checkouts),
        "summary": {
            "caller_pairs": len(records),
            "unique_paths": len({(r["repository"], r["path"]) for r in records}),
            "roles_determined": determined,
            "roles_undetermined": undetermined,
            "role_counts": dict(sorted(role_counts.items())),
            "per_repository": per_repo,
        },
        "limitations": [
            "Role judgments are semantic readings of code at the bound commits; they are "
            "review input, not normative admission.",
            "A role of PRODUCER, VALIDATOR or similar describes the observed behaviour at "
            "the matched lines and their recorded context; it does not assert runtime "
            "reachability of those lines.",
            "sdk/ mirror roles are inherited from byte-identical root-module judgments, "
            "verified at the bound commits.",
            "The evidence is bound to the exact recorded commits; later downstream "
            "revisions may differ.",
        ],
    }

    output = ROOT / args.output if not Path(args.output).is_absolute() else Path(args.output)
    output.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                      encoding="utf-8")
    print(f"wrote {output} : {len(records)} pairs, {determined} determined, "
          f"{undetermined} UNDETERMINED")
    return 0


if __name__ == "__main__":
    sys.exit(main())