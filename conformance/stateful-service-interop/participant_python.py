# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""stateful-service local interoperability participant, Python implementation.

Speaks oaif.d05-interop/1: one JSON frame per line on stdin, one JSON response
per line on stdout. Local fixture only — no sockets, no network services, no
external infrastructure. With --peer <path> the participant acts as a pure
relay: every frame is forwarded to the peer participant subprocess and the peer
response is passed through unchanged.

Separately implemented from conformance/stateful-service-interop/participant_node.mjs; the
two implementations must agree on the shared scenario in
test-vectors/d05-interop-scenario-v1.json. Review-only synthetic semantics;
no transport, wire protocol, delivery assurance or authority claim.
"""
import json
import re
import subprocess
import sys

PROTOCOL = "oaif.d05-interop/1"
PARTICIPANT = "python"
CAPACITY = 8
# Version domain (OAIF-CL-VDM-001/002/004, idl/version-domain-v1.json): an
# unsigned 0..MAX_COMPONENT revision-triple component, at most five digits, no
# leading zero. The identical bound is enforced by participant_node.mjs.
MAX_COMPONENT = 65535
MAX_COMPONENT_DIGITS = 5
TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9._-]{0,63}")
# Literal grammar, kept as source text so it is grep-visible and comparable
# against idl/version-domain-v1.json by tests/test_versioning_model.py.
VERSION = re.compile(r"(0|[1-9][0-9]{0,4})(\.(0|[1-9][0-9]{0,4})){2}")


def token(value):
    return type(value) is str and TOKEN.fullmatch(value) is not None


def version(value):
    return type(value) is str and VERSION.fullmatch(value) is not None and all(
        int(part) <= MAX_COMPONENT for part in value.split("."))


def uint(value):
    return type(value) is int and 0 <= value <= (1 << 53) - 1


class Host:
    def __init__(self):
        self.registry = {}
        self.lifecycle = {}
        self.topics = {}
        self.subscribers = {}
        self.processed = []

    # ------------------------------------------------------------- registry
    def register(self, params):
        if (not isinstance(params, dict)
                or not token(params.get("service"))
                or not token(params.get("contract"))
                or not version(params.get("revision"))
                or type(params.get("available")) is not bool
                or not isinstance(params.get("dependencies"), list)
                or not all(token(d) for d in params["dependencies"])):
            return "INVALID_DESCRIPTOR"
        if params["service"] in self.registry:
            return "DUPLICATE_SERVICE"
        self.registry[params["service"]] = {
            "contract": params["contract"], "revision": params["revision"],
            "available": params["available"], "dependencies": list(params["dependencies"])}
        self.lifecycle[params["service"]] = "CREATED"
        return {"status": "REGISTERED"}

    def discover(self, params):
        if (not isinstance(params, dict) or not token(params.get("service"))
                or not token(params.get("contract")) or not version(params.get("revision"))):
            return "INVALID_REQUEST"
        row = self.registry.get(params["service"])
        if row is None:
            return "UNKNOWN_SERVICE"
        if (row["contract"], row["revision"]) != (params["contract"], params["revision"]):
            return "UNSUPPORTED_REVISION"
        return {"status": "AVAILABLE" if row["available"] else "UNAVAILABLE"}

    # ------------------------------------------------------------- lifecycle
    def start(self, params):
        return self._transition(params, "CREATED", "RUNNING", "RUNNING")

    def stop(self, params):
        return self._transition(params, "RUNNING", "STOPPED", "STOPPED")

    def _transition(self, params, expected_from, target, status):
        if not isinstance(params, dict) or not token(params.get("service")):
            return "INVALID_REQUEST"
        if params["service"] not in self.registry:
            return "UNKNOWN_SERVICE"
        if self.lifecycle[params["service"]] != expected_from:
            return "LIFECYCLE_VIOLATION"
        self.lifecycle[params["service"]] = target
        return {"status": status}

    # ---------------------------------------------------------------- invoke
    def _dependency_problem(self, name, visiting):
        row = self.registry.get(name)
        if row is None:
            return "DEPENDENCY_UNAVAILABLE"
        if name in visiting:
            return "CYCLIC_DEPENDENCY"
        if not row["available"]:
            return "DEPENDENCY_UNAVAILABLE"
        for dep in row["dependencies"]:
            problem = self._dependency_problem(dep, (*visiting, name))
            if problem is not None:
                return problem
        return None

    def invoke(self, params):
        if (not isinstance(params, dict) or not token(params.get("service"))
                or not token(params.get("request_id"))
                or not uint(params.get("time")) or not uint(params.get("deadline"))):
            return "INVALID_REQUEST"
        service = params["service"]
        row = self.registry.get(service)
        if row is None:
            return "UNKNOWN_SERVICE"
        if self.lifecycle[service] != "RUNNING":
            return "LIFECYCLE_VIOLATION"
        if params["request_id"] in self.processed:
            return "DUPLICATE_REQUEST"
        if params["time"] > params["deadline"]:
            return "DEADLINE_EXCEEDED"
        if not row["available"]:
            return "UNAVAILABLE"
        for dep in row["dependencies"]:
            problem = self._dependency_problem(dep, (service,))
            if problem is not None:
                return problem
        self.processed.append(params["request_id"])
        return {"status": "COMPLETED",
                "response": {"service": service, "request_id": params["request_id"]}}

    # ---------------------------------------------------------- pub/sub fixture
    def _pending_for(self, subscriber):
        sub = self.subscribers[subscriber]
        if sub["state"] != "ACTIVE":
            return 0
        return sum(len(self.topics[topic]["entries"]) - position
                   for topic, position in sub["topics"].items())

    def subscribe(self, params):
        if (not isinstance(params, dict) or not token(params.get("topic"))
                or not token(params.get("subscriber"))):
            return "INVALID_REQUEST"
        topic, subscriber = params["topic"], params["subscriber"]
        sub = self.subscribers.get(subscriber)
        if sub is not None:
            if sub["state"] == "CLOSED":
                return "LIFECYCLE_VIOLATION"
            if topic in sub["topics"]:
                return "DUPLICATE_SUBSCRIPTION"
        log = self.topics.get(topic)
        if log is None:
            log = self.topics[topic] = {"last": None, "entries": [], "subscribers": []}
        if sub is None:
            self.subscribers[subscriber] = {"topics": {}, "state": "ACTIVE"}
            sub = self.subscribers[subscriber]
        sub["topics"][topic] = len(log["entries"])
        log["subscribers"].append(subscriber)
        return {"status": "SUBSCRIBED"}

    def publish(self, params):
        if (not isinstance(params, dict) or not token(params.get("topic"))
                or not uint(params.get("sequence"))
                or not (uint(params.get("value")) or token(params.get("value")))):
            return "INVALID_REQUEST"
        topic, sequence = params["topic"], params["sequence"]
        log = self.topics.get(topic)
        if log is not None and log["last"] is not None and sequence <= log["last"]:
            return "DUPLICATE_PUBLICATION"
        delivered = sum(1 for name in (log["subscribers"] if log else [])
                        if self.subscribers[name]["state"] == "ACTIVE")
        pending = sum(self._pending_for(name) for name in self.subscribers)
        if pending + delivered > CAPACITY:
            return "FULL"
        if log is None:
            log = self.topics[topic] = {"last": None, "entries": [], "subscribers": []}
        log["entries"].append({"sequence": sequence, "value": params["value"]})
        log["last"] = sequence
        return {"status": "PUBLISHED"}

    def poll(self, params):
        if not isinstance(params, dict) or not token(params.get("subscriber")):
            return "INVALID_REQUEST"
        subscriber = params["subscriber"]
        sub = self.subscribers.get(subscriber)
        if sub is None:
            return "UNKNOWN_SUBSCRIBER"
        if sub["state"] == "CLOSED":
            return "SUBSCRIBER_CLOSED"
        messages = []
        for topic, position in sub["topics"].items():
            log = self.topics[topic]
            messages.extend({"topic": topic, "sequence": entry["sequence"], "value": entry["value"]}
                            for entry in log["entries"][position:])
            sub["topics"][topic] = len(log["entries"])
        return {"status": "OK", "messages": messages}

    def close(self, params):
        if not isinstance(params, dict) or not token(params.get("subscriber")):
            return "INVALID_REQUEST"
        subscriber = params["subscriber"]
        sub = self.subscribers.get(subscriber)
        if sub is None:
            return "UNKNOWN_SUBSCRIBER"
        if sub["state"] == "CLOSED":
            return "LIFECYCLE_VIOLATION"
        discarded = self._pending_for(subscriber)
        sub["state"] = "CLOSED"
        return {"status": "CLOSED", "discarded": discarded}

    # -------------------------------------------------------------- dispatch
    METHODS = {"describe": None, "register": "register", "discover": "discover",
               "start": "start", "stop": "stop", "invoke": "invoke",
               "subscribe": "subscribe", "publish": "publish",
               "poll": "poll", "close": "close"}

    def dispatch(self, method, params):
        if method == "describe":
            return {"participant": PARTICIPANT, "protocol": PROTOCOL}
        if method not in self.METHODS:
            return "UNKNOWN_METHOD"
        return getattr(self, self.METHODS[method])(params)


def host_loop():
    host = Host()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            frame = json.loads(line)
            response = {"id": frame.get("id")}
            result = host.dispatch(frame.get("method"), frame.get("params", {}))
            if isinstance(result, dict):
                response["result"] = result
            else:
                response["error"] = result
        except (ValueError, TypeError, AttributeError):
            response = {"id": None, "error": "INVALID_FRAME"}
        sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
        sys.stdout.flush()


def relay_loop(peer):
    peer_path = str(peer)
    if peer_path.endswith(".py"):
        command = [sys.executable, peer_path]
    elif peer_path.endswith((".mjs", ".js")):
        command = ["node", peer_path]
    else:
        raise SystemExit("unsupported peer participant: " + peer_path)
    peer_process = subprocess.Popen(command,
                                    stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                    text=True)
    try:
        for line in sys.stdin:
            if not line.strip():
                continue
            peer_process.stdin.write(line if line.endswith("\n") else line + "\n")
            peer_process.stdin.flush()
            response = peer_process.stdout.readline()
            if not response:
                break
            sys.stdout.write(response)
            sys.stdout.flush()
    finally:
        peer_process.stdin.close()
        peer_process.wait(timeout=15)


def main():
    peer = None
    arguments = sys.argv[1:]
    if len(arguments) == 2 and arguments[0] == "--peer":
        peer = arguments[1]
    elif arguments:
        raise SystemExit("usage: participant_python.py [--peer <path>]")
    if peer is not None:
        relay_loop(peer)
    else:
        host_loop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())