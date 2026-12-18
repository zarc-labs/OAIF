// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
/**
 * stateful-service local interoperability participant, Node ESM implementation.
 *
 * Speaks oaif.d05-interop/1: one JSON frame per line on stdin, one JSON
 * response per line on stdout. Local fixture only — no sockets, no network
 * services, no external infrastructure. With --peer <path> the participant
 * acts as a pure relay: every frame is forwarded to the peer participant
 * subprocess and the peer response is passed through unchanged.
 *
 * Separately implemented from conformance/stateful-service-interop/participant_python.py;
 * the two implementations must agree on the shared scenario in
 * test-vectors/d05-interop-scenario-v1.json. Review-only synthetic semantics;
 * no transport, wire protocol, delivery assurance or authority claim.
 */
import {spawn} from "node:child_process";

const PROTOCOL = "oaif.d05-interop/1";
const PARTICIPANT = "node";
const CAPACITY = 8;
// Version domain (OAIF-CL-VDM-001/002/004, idl/version-domain-v1.json): an
// unsigned 0..MAX_COMPONENT revision-triple component, at most five digits, no
// leading zero. The identical bound is enforced by participant_python.py.
const MAX_COMPONENT = 65535;
const MAX_COMPONENT_DIGITS = 5;
const token = x => typeof x === "string" && /^[A-Za-z][A-Za-z0-9._-]{0,63}$/.test(x);
const version = x => typeof x === "string" && /^(0|[1-9][0-9]{0,4})(\.(0|[1-9][0-9]{0,4})){2}$/.test(x) && x.split(".").every(n => Number(n) <= MAX_COMPONENT);
const uint = x => Number.isSafeInteger(x) && x >= 0;

class Host {
  constructor() {
    this.registry = new Map();
    this.lifecycle = new Map();
    this.topics = new Map();
    this.subscribers = new Map();
    this.processed = [];
  }

  register(params) {
    if (!params || typeof params !== "object" || Array.isArray(params)
        || !token(params.service) || !token(params.contract) || !version(params.revision)
        || typeof params.available !== "boolean"
        || !Array.isArray(params.dependencies) || !params.dependencies.every(token)) return "INVALID_DESCRIPTOR";
    if (this.registry.has(params.service)) return "DUPLICATE_SERVICE";
    this.registry.set(params.service, {contract: params.contract, revision: params.revision,
      available: params.available, dependencies: [...params.dependencies]});
    this.lifecycle.set(params.service, "CREATED");
    return {status: "REGISTERED"};
  }

  discover(params) {
    if (!params || typeof params !== "object" || !token(params.service)
        || !token(params.contract) || !version(params.revision)) return "INVALID_REQUEST";
    const row = this.registry.get(params.service);
    if (row === undefined) return "UNKNOWN_SERVICE";
    if (row.contract !== params.contract || row.revision !== params.revision) return "UNSUPPORTED_REVISION";
    return {status: row.available ? "AVAILABLE" : "UNAVAILABLE"};
  }

  _transition(params, expectedFrom, target, status) {
    if (!params || typeof params !== "object" || !token(params.service)) return "INVALID_REQUEST";
    if (!this.registry.has(params.service)) return "UNKNOWN_SERVICE";
    if (this.lifecycle.get(params.service) !== expectedFrom) return "LIFECYCLE_VIOLATION";
    this.lifecycle.set(params.service, target);
    return {status};
  }

  start(params) { return this._transition(params, "CREATED", "RUNNING", "RUNNING"); }
  stop(params) { return this._transition(params, "RUNNING", "STOPPED", "STOPPED"); }

  _dependencyProblem(name, visiting) {
    const row = this.registry.get(name);
    if (row === undefined) return "DEPENDENCY_UNAVAILABLE";
    if (visiting.includes(name)) return "CYCLIC_DEPENDENCY";
    if (!row.available) return "DEPENDENCY_UNAVAILABLE";
    for (const dep of row.dependencies) {
      const problem = this._dependencyProblem(dep, [...visiting, name]);
      if (problem !== null) return problem;
    }
    return null;
  }

  invoke(params) {
    if (!params || typeof params !== "object" || !token(params.service) || !token(params.request_id)
        || !uint(params.time) || !uint(params.deadline)) return "INVALID_REQUEST";
    const row = this.registry.get(params.service);
    if (row === undefined) return "UNKNOWN_SERVICE";
    if (this.lifecycle.get(params.service) !== "RUNNING") return "LIFECYCLE_VIOLATION";
    if (this.processed.includes(params.request_id)) return "DUPLICATE_REQUEST";
    if (params.time > params.deadline) return "DEADLINE_EXCEEDED";
    if (!row.available) return "UNAVAILABLE";
    for (const dep of row.dependencies) {
      const problem = this._dependencyProblem(dep, [params.service]);
      if (problem !== null) return problem;
    }
    this.processed.push(params.request_id);
    return {status: "COMPLETED", response: {service: params.service, request_id: params.request_id}};
  }

  _pendingFor(subscriber) {
    const sub = this.subscribers.get(subscriber);
    if (sub.state !== "ACTIVE") return 0;
    let total = 0;
    for (const [topic, position] of Object.entries(sub.topics)) total += this.topics.get(topic).entries.length - position;
    return total;
  }

  subscribe(params) {
    if (!params || typeof params !== "object" || !token(params.topic) || !token(params.subscriber)) return "INVALID_REQUEST";
    const {topic, subscriber} = params;
    const sub = this.subscribers.get(subscriber);
    if (sub !== undefined) {
      if (sub.state === "CLOSED") return "LIFECYCLE_VIOLATION";
      if (topic in sub.topics) return "DUPLICATE_SUBSCRIPTION";
    }
    let log = this.topics.get(topic);
    if (!log) { log = {last: null, entries: [], subscribers: []}; this.topics.set(topic, log); }
    let entry = sub;
    if (entry === undefined) { entry = {topics: {}, state: "ACTIVE"}; this.subscribers.set(subscriber, entry); }
    entry.topics[topic] = log.entries.length;
    log.subscribers.push(subscriber);
    return {status: "SUBSCRIBED"};
  }

  publish(params) {
    if (!params || typeof params !== "object" || !token(params.topic) || !uint(params.sequence)
        || !(uint(params.value) || token(params.value))) return "INVALID_REQUEST";
    const {topic, sequence} = params;
    let log = this.topics.get(topic);
    if (log !== undefined && log.last !== null && sequence <= log.last) return "DUPLICATE_PUBLICATION";
    const delivered = (log !== undefined ? log.subscribers : []).filter(n => this.subscribers.get(n).state === "ACTIVE").length;
    let pending = 0;
    for (const name of this.subscribers.keys()) pending += this._pendingFor(name);
    if (pending + delivered > CAPACITY) return "FULL";
    if (!log) { log = {last: null, entries: [], subscribers: []}; this.topics.set(topic, log); }
    log.entries.push({sequence, value: params.value});
    log.last = sequence;
    return {status: "PUBLISHED"};
  }

  poll(params) {
    if (!params || typeof params !== "object" || !token(params.subscriber)) return "INVALID_REQUEST";
    const sub = this.subscribers.get(params.subscriber);
    if (sub === undefined) return "UNKNOWN_SUBSCRIBER";
    if (sub.state === "CLOSED") return "SUBSCRIBER_CLOSED";
    const messages = [];
    for (const [topic, position] of Object.entries(sub.topics)) {
      const log = this.topics.get(topic);
      for (const entry of log.entries.slice(position)) messages.push({topic, sequence: entry.sequence, value: entry.value});
      sub.topics[topic] = log.entries.length;
    }
    return {status: "OK", messages};
  }

  close(params) {
    if (!params || typeof params !== "object" || !token(params.subscriber)) return "INVALID_REQUEST";
    const sub = this.subscribers.get(params.subscriber);
    if (sub === undefined) return "UNKNOWN_SUBSCRIBER";
    if (sub.state === "CLOSED") return "LIFECYCLE_VIOLATION";
    const discarded = this._pendingFor(params.subscriber);
    sub.state = "CLOSED";
    return {status: "CLOSED", discarded};
  }

  dispatch(method, params) {
    if (method === "describe") return {participant: PARTICIPANT, protocol: PROTOCOL};
    const table = {register: "register", discover: "discover", start: "start", stop: "stop",
      invoke: "invoke", subscribe: "subscribe", publish: "publish", poll: "poll", close: "close"};
    if (!Object.hasOwn(table, method)) return "UNKNOWN_METHOD";
    return this[table[method]](params);
  }
}

function hostLoop() {
  const host = new Host();
  let buffer = "";
  process.stdin.setEncoding("utf8");
  process.stdin.on("data", chunk => {
    buffer += chunk;
    let index;
    while ((index = buffer.indexOf("\n")) >= 0) {
      const line = buffer.slice(0, index).trim();
      buffer = buffer.slice(index + 1);
      if (!line) continue;
      let response = {id: null, error: "INVALID_FRAME"};
      try {
        const frame = JSON.parse(line);
        const result = host.dispatch(frame.method, frame.params ?? {});
        response = typeof result === "string" ? {id: frame.id ?? null, error: result}
                                              : {id: frame.id ?? null, result};
      } catch { /* INVALID_FRAME */ }
      process.stdout.write(JSON.stringify(response) + "\n");
    }
  });
}

function relayLoop(peer) {
  const command = peer.endsWith(".py") ? (process.env.PYTHON || "python3") : process.execPath;
  const peerProcess = spawn(command, [peer], {stdio: ["pipe", "pipe", "inherit"]});
  let buffer = "";
  process.stdin.setEncoding("utf8");
  process.stdin.on("data", chunk => {
    buffer += chunk;
    let index;
    while ((index = buffer.indexOf("\n")) >= 0) {
      const line = buffer.slice(0, index);
      buffer = buffer.slice(index + 1);
      if (!line.trim()) continue;
      peerProcess.stdin.write(line.endsWith("\n") ? line : line + "\n");
      // The peer responds once per request; forward the first line received.
      const forward = data => { process.stdout.write(data); };
      peerProcess.stdout.once("data", forward);
    }
  });
  peerProcess.on("exit", () => process.exit(0));
  process.stdin.on("end", () => { peerProcess.stdin.end(); });
}

function main() {
  const args = process.argv.slice(2);
  if (args.length === 2 && args[0] === "--peer") { relayLoop(args[1]); return; }
  if (args.length) throw Error("usage: participant_node.mjs [--peer <path>]");
  hostLoop();
}

main();