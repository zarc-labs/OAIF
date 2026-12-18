# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""stateful-service service and communication conformance gate, Python companion.

Replays the stateful-service review vectors and track test vectors through the Python
metamodel implementations, then exchanges the shared interop scenario with the
separately implemented Node ESM participant over local stdio subprocess
fixtures: phase 1 talks to the Node participant host directly; phase 2 relays
through the Python participant host to the Node participant peer. No network
services and no external infrastructure. Review-only.
"""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from metamodel.service_discovery_model import verify as verify_discovery
from metamodel.publication_subscription_model import verify as verify_pubsub
from metamodel.availability_dependency_model import verify as verify_availability
from metamodel.governed_communication_model import verify as verify_governed

REVIEW_VECTORS = [
    ("service-discovery", "metamodel/service-discovery-review-01/vectors.json", verify_discovery),
    ("publication-subscription", "metamodel/publication-subscription-review-01/vectors.json", verify_pubsub),
    ("availability-dependency", "metamodel/availability-dependency-review-01/vectors.json", verify_availability),
    ("governed-communication", "metamodel/governed-communication-review-01/vectors.json", verify_governed),
]
TRACK_VECTORS = [
    ("d05-discovery-refusals-v1", "test-vectors/d05-discovery-refusals-v1.json", verify_discovery),
    ("d05-dependency-unavailability-v1", "test-vectors/d05-dependency-unavailability-v1.json", verify_availability),
    ("d05-service-lifecycle-v1", "test-vectors/d05-service-lifecycle-v1.json", verify_governed),
]

PYTHON_PARTICIPANT = ROOT / "conformance/stateful-service-interop/participant_python.py"
NODE_PARTICIPANT = ROOT / "conformance/stateful-service-interop/participant_node.mjs"


def read(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def subset(expected, actual):
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return False
        return all(key in actual and subset(value, actual[key]) for key, value in expected.items())
    if isinstance(expected, list):
        return actual == expected
    return expected == actual


def run_case(command, case, env=None):
    with subprocess.Popen(command, cwd=ROOT, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True, env=env) as child:
        frames = 0
        try:
            for index, frame in enumerate(case["frames"]):
                child.stdin.write(json.dumps({"id": index, "method": frame["method"],
                                              "params": frame["params"]}) + "\n")
                child.stdin.flush()
                line = child.stdout.readline()
                if not line:
                    raise ValueError(f"{case['id']}: participant ended early at frame {index}")
                response = json.loads(line)
                if response.get("id") != index:
                    raise ValueError(f"{case['id']}: id mismatch at frame {index}")
                expect = frame["expect"]
                if "error" in expect:
                    if response.get("error") != expect["error"]:
                        raise ValueError(f"{case['id']}: frame {index} expected error "
                                         f"{expect['error']}, got {json.dumps(response)}")
                elif not subset(expect["result"], response.get("result")):
                    raise ValueError(f"{case['id']}: frame {index} expected "
                                     f"{json.dumps(expect['result'])}, got {json.dumps(response)}")
                frames += 1
        finally:
            child.stdin.close()
            child.wait(timeout=15)
        return {"id": case["id"], "frames": frames}


def interop():
    scenario = read("test-vectors/d05-interop-scenario-v1.json")
    if scenario["status"] != "REVIEW_ONLY" or scenario["contract"] != "draft.oaif.d05-interop-scenario/1":
        raise ValueError("scenario scope")
    phases = [
        ("direct-node-host", ["node", str(NODE_PARTICIPANT)]),
        ("relay-python-host-to-node-peer", [sys.executable, str(PYTHON_PARTICIPANT), "--peer", str(NODE_PARTICIPANT)]),
    ]
    results = []
    for name, command in phases:
        for case in scenario["cases"]:
            results.append(run_case(command, case))
    return {"phases": [name for name, _ in phases], "cases": len(scenario["cases"]) * len(phases),
            "frames": sum(item["frames"] for item in results), "results": results}


def main():
    vectors_only = "--vectors" in sys.argv
    report = {"schema": "oaif.d05-conformance/1", "status": "REVIEW_ONLY",
              "normative_admission": False, "product_execution": "NOT RUN",
              "independent_qualification": "NOT RUN",
              "vectors": {"review": {}, "track": {}}}
    for name, path, verify in REVIEW_VECTORS:
        fixture = read(path)
        if fixture["status"] != "REVIEW_ONLY":
            raise ValueError(name + ": scope")
        report["vectors"]["review"][name] = verify(fixture)
    for name, path, verify in TRACK_VECTORS:
        fixture = read(path)
        if fixture["status"] != "REVIEW_ONLY" or not fixture["contract"].startswith("draft.oaif.d05-"):
            raise ValueError(name + ": scope")
        report["vectors"]["track"][name] = verify(fixture)
    if not vectors_only:
        report["interop"] = interop()
    report["status"] = "PASS"
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())