// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/**
 * stateful-service service and communication conformance gate, Node driver.
 *
 * Replays the stateful-service review vectors and track test vectors through the Node
 * metamodel implementations, then exchanges the shared interop scenario with
 * the separately implemented Python participant over local stdio subprocess
 * fixtures: phase 1 talks to the Python participant host directly; phase 2
 * relays through the Node participant host to the Python participant peer.
 * No network services and no external infrastructure. Review-only.
 */
import {readFileSync} from "node:fs";
import {spawn} from "node:child_process";
import {verify as verifyDiscovery} from "../metamodel/service_discovery_model.mjs";
import {verify as verifyPubsub} from "../metamodel/publication_subscription_model.mjs";
import {verify as verifyAvailability} from "../metamodel/availability_dependency_model.mjs";
import {verify as verifyGoverned} from "../metamodel/governed_communication_model.mjs";

const ROOT = new URL("..", import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const read = rel => JSON.parse(readFileSync(new URL("../" + rel, import.meta.url), "utf8"));

const REVIEW_VECTORS = [
  ["service-discovery", "metamodel/service-discovery-review-01/vectors.json", verifyDiscovery],
  ["publication-subscription", "metamodel/publication-subscription-review-01/vectors.json", verifyPubsub],
  ["availability-dependency", "metamodel/availability-dependency-review-01/vectors.json", verifyAvailability],
  ["governed-communication", "metamodel/governed-communication-review-01/vectors.json", verifyGoverned]
];
const TRACK_VECTORS = [
  ["d05-discovery-refusals-v1", "test-vectors/d05-discovery-refusals-v1.json", verifyDiscovery],
  ["d05-dependency-unavailability-v1", "test-vectors/d05-dependency-unavailability-v1.json", verifyAvailability],
  ["d05-service-lifecycle-v1", "test-vectors/d05-service-lifecycle-v1.json", verifyGoverned]
];

function subset(expected, actual) {
  if (expected !== null && typeof expected === "object" && !Array.isArray(expected)) {
    if (actual === null || typeof actual !== "object" || Array.isArray(actual)) return false;
    return Object.entries(expected).every(([k, v]) => k in actual && subset(v, actual[k]));
  }
  return JSON.stringify(expected) === JSON.stringify(actual);
}

function runCase(command, args, caseSpec) {
  return new Promise((resolve, reject) => {
    const child = spawn(command, args, {cwd: ROOT, stdio: ["pipe", "pipe", "inherit"]});
    let buffer = "";
    let frames = 0;
    child.stdout.setEncoding("utf8");
    child.stdout.on("data", chunk => {
      buffer += chunk;
      let index;
      while ((index = buffer.indexOf("\n")) >= 0) {
        const line = buffer.slice(0, index).trim();
        buffer = buffer.slice(index + 1);
        if (!line) continue;
        const frame = caseSpec.frames[frames];
        if (frame === undefined) { reject(Error(caseSpec.id + ": unexpected extra response")); return; }
        let response;
        try { response = JSON.parse(line); } catch { reject(Error(caseSpec.id + ": invalid frame")); return; }
        if (response.id !== frames) { reject(Error(caseSpec.id + ": id mismatch")); return; }
        const expect = frame.expect;
        if ("error" in expect) {
          if (response.error !== expect.error) { reject(Error(`${caseSpec.id}: frame ${frames} expected error ${expect.error}, got ${JSON.stringify(response)}`)); return; }
        } else if (!subset(expect.result, response.result)) {
          reject(Error(`${caseSpec.id}: frame ${frames} expected ${JSON.stringify(expect.result)}, got ${JSON.stringify(response.result ?? response.error)}`)); return;
        }
        frames += 1;
        if (frames === caseSpec.frames.length) {
          child.stdin.end();
          child.on("exit", code => code === 0 ? resolve({id: caseSpec.id, frames}) : reject(Error(caseSpec.id + ": participant exit " + code)));
        } else {
          const next = caseSpec.frames[frames];
          child.stdin.write(JSON.stringify({id: frames, method: next.method, params: next.params}) + "\n");
        }
      }
    });
    child.on("error", reject);
    child.stdin.write(JSON.stringify({id: 0, method: caseSpec.frames[0].method, params: caseSpec.frames[0].params}) + "\n");
  });
}

async function interop() {
  const scenario = read("test-vectors/d05-interop-scenario-v1.json");
  if (scenario.status !== "REVIEW_ONLY" || scenario.contract !== "draft.oaif.d05-interop-scenario/1") throw Error("scenario scope");
  const python = ROOT + "conformance/stateful-service-interop/participant_python.py";
  const node = ROOT + "conformance/stateful-service-interop/participant_node.mjs";
  const pythonCommand = process.env.PYTHON || "python3";
  const phases = [
    {name: "direct-python-host", command: pythonCommand, args: [python]},
    {name: "relay-node-host-to-python-peer", command: process.execPath, args: [node, "--peer", python]}
  ];
  const results = [];
  for (const phase of phases) {
    for (const caseSpec of scenario.cases) results.push(await runCase(phase.command, phase.args, caseSpec));
  }
  return {phases: phases.map(p => p.name), cases: scenario.cases.length * phases.length,
          frames: results.reduce((sum, r) => sum + r.frames, 0), results};
}

async function main() {
  const vectorsOnly = process.argv.includes("--vectors");
  const report = {schema: "oaif.d05-conformance/1", status: "REVIEW_ONLY", normative_admission: false,
                  "product_execution": "NOT RUN", "independent_qualification": "NOT RUN",
                  vectors: {review: {}, track: {}}};
  for (const [name, path, verify] of REVIEW_VECTORS) {
    const fixture = read(path);
    if (fixture.status !== "REVIEW_ONLY") throw Error(name + ": scope");
    report.vectors.review[name] = verify(fixture);
  }
  for (const [name, path, verify] of TRACK_VECTORS) {
    const fixture = read(path);
    if (fixture.status !== "REVIEW_ONLY" || typeof fixture.contract !== "string"
        || !fixture.contract.startsWith("draft.oaif.d05-")) throw Error(name + ": scope");
    report.vectors.track[name] = verify(fixture);
  }
  if (!vectorsOnly) report.interop = await interop();
  report.status = "PASS";
  console.log(JSON.stringify(report, null, 2));
  return 0;
}

main().then(code => process.exit(code)).catch(error => { console.error(String(error && error.message || error)); process.exit(1); });