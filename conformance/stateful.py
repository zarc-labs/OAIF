"""Review-only portable state models. No clock I/O or vehicle effects."""
from dataclasses import dataclass, replace
from conformance.observation import admit, identifier

MAX = 2**53 - 1


def uint(value, maximum=MAX):
    return type(value) is int and 0 <= value <= maximum


@dataclass(frozen=True)
class Clock:
    domain: str
    epoch: str
    local_anchor: int
    reference_anchor: int
    base_uncertainty: int
    source_uncertainty: int
    drift_ppm: int
    accuracy_limit: int
    holdover_ms: int
    last_local: int
    source_lost: bool = False
    lost: bool = False


def anchor(domain, epoch, local, reference, base, source, drift, accuracy, holdover):
    if (not identifier(domain) or not identifier(epoch)
            or not all(uint(v) for v in (local, reference, base, source, accuracy, holdover))
            or not uint(drift, 1_000_000) or base < source
            or accuracy == 0 or holdover == 0):
        raise ValueError("invalid anchor")
    return Clock(domain, epoch, local, reference, base, source, drift, accuracy,
                 holdover, local)


def project(clock, local, source_lost=False):
    if not uint(local) or type(source_lost) is not bool:
        return clock, ("INVALID", None, None)
    if clock.lost or local < clock.last_local:
        return replace(clock, lost=True), ("LOST", None, None)
    elapsed = local - clock.local_anchor
    uncertainty = clock.base_uncertainty + (elapsed * clock.drift_ppm + 999) // 1000
    reference = clock.reference_anchor + elapsed
    degraded = clock.source_lost or source_lost or uncertainty > clock.accuracy_limit
    next_clock = replace(clock, last_local=local, source_lost=clock.source_lost or source_lost)
    if reference > MAX or uncertainty > MAX or (degraded and elapsed > clock.holdover_ms):
        return replace(next_clock, lost=True), ("LOST", None, None)
    return next_clock, ("HOLDOVER" if degraded else "SYNCHRONIZED", reference, uncertainty)


@dataclass(frozen=True)
class Sequence:
    producer: str
    epoch: str
    domain: str
    sequence: int | None = None
    timestamp: int | None = None


def begin_sequence(producer, epoch, domain):
    if not all(identifier(v) for v in (producer, epoch, domain)):
        raise ValueError("invalid sequence identity")
    return Sequence(producer, epoch, domain)


def observe(state, record):
    if not admit(record):
        return state, "INVALID"
    if (record["producer"], record["epoch"], record["clock_domain"]) != (
            state.producer, state.epoch, state.domain):
        return state, "INCOMPATIBLE"
    seq, time = record["sequence"], record["timestamp_ms"]
    if state.sequence is not None and (seq <= state.sequence or time < state.timestamp):
        return state, "OUT_OF_ORDER"
    return replace(state, sequence=int(seq), timestamp=int(time)), "OK"


TRANSITIONS = {
    "STOPPED": {"STARTING"},
    "STARTING": {"READY", "FAILED"},
    "READY": {"DEGRADED", "STOPPED", "FAILED"},
    "DEGRADED": {"READY", "STOPPED", "FAILED"},
    "FAILED": {"STOPPED"},
}


def service_registry(dependencies):
    if not isinstance(dependencies, dict) or not dependencies:
        raise ValueError("invalid registry")
    for service, deps in dependencies.items():
        if (not identifier(service) or not isinstance(deps, list)
                or not all(identifier(d) and d in dependencies and d != service for d in deps)
                or len(set(deps)) != len(deps)):
            raise ValueError("invalid dependency")
    resolved = set()
    while len(resolved) < len(dependencies):
        ready = {s for s, d in dependencies.items() if s not in resolved and set(d) <= resolved}
        if not ready:
            raise ValueError("dependency cycle")
        resolved |= ready
    return {s: "STOPPED" for s in dependencies}


def transition(dependencies, states, service, target, preconditions, elapsed, deadline):
    initial = service_registry(dependencies)
    if (set(states) != set(initial) or any(v not in TRANSITIONS for v in states.values())
            or service not in states or target not in TRANSITIONS[states[service]]
            or preconditions is not True or not uint(elapsed) or not uint(deadline)
            or deadline == 0 or elapsed > deadline):
        return states, "REFUSED"
    if target == "READY" and any(states[d] != "READY" for d in dependencies[service]):
        return states, "REFUSED"
    result = dict(states)
    result[service] = target
    while True:
        invalid = [s for s, d in dependencies.items()
                   if result[s] == "READY" and any(result[x] != "READY" for x in d)]
        if not invalid:
            return result, "OK"
        for s in invalid:
            result[s] = "DEGRADED"


def negotiate(left, right):
    def valid(endpoint):
        if not isinstance(endpoint, dict) or set(endpoint) != {"contract", "revisions", "offered", "required"}:
            return False
        revisions = endpoint["revisions"]
        return (isinstance(endpoint["contract"], str) and bool(endpoint["contract"])
                and isinstance(revisions, list) and bool(revisions)
                and all(isinstance(r, list) and len(r) == 2 and
                        all(uint(x, 65535) for x in r) for r in revisions)
                and len({tuple(r) for r in revisions}) == len(revisions)
                and all(isinstance(endpoint[k], list) and all(identifier(x) for x in endpoint[k])
                        and len(set(endpoint[k])) == len(endpoint[k]) for k in ("offered", "required"))
                and set(endpoint["required"]) <= set(endpoint["offered"]))
    if not valid(left) or not valid(right):
        return "INVALID", None
    common = set(map(tuple, left["revisions"])) & set(map(tuple, right["revisions"]))
    features = set(left["offered"]) & set(right["offered"])
    if (left["contract"] != right["contract"] or not common
            or not (set(left["required"]) | set(right["required"])) <= features):
        return "INCOMPATIBLE", None
    return "OK", {"revision": list(max(common)), "features": sorted(features)}
