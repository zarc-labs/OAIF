"""Immutable review service configuration, transitions and outcome history."""
from dataclasses import dataclass, replace
from conformance.observation import identifier
from conformance.stateful import service_registry, transition, TRANSITIONS, uint


@dataclass(frozen=True)
class Registry:
    configuration: str
    descriptors: tuple
    states: tuple
    completed: int | None = None
    events: tuple = ()


def create(configuration, descriptors):
    if not identifier(configuration) or not isinstance(descriptors, list) or not descriptors:
        raise ValueError("invalid configuration")
    dependencies = {}
    rows = []
    for row in descriptors:
        if (not isinstance(row, dict) or set(row) != {"id", "dependencies", "deadline_ms"}
                or not identifier(row["id"]) or row["id"] in dependencies
                or not isinstance(row["dependencies"], list)
                or not uint(row["deadline_ms"]) or row["deadline_ms"] == 0):
            raise ValueError("invalid descriptor")
        dependencies[row["id"]] = row["dependencies"]
        rows.append((row["id"], tuple(row["dependencies"]), row["deadline_ms"]))
    states = service_registry(dependencies)
    return Registry(configuration, tuple(sorted(rows)), tuple(sorted(states.items())))


def request(registry, configuration, service, target, start, completion, preconditions):
    if not isinstance(registry, Registry):
        raise ValueError("expected registry")
    if (not identifier(configuration) or not identifier(service)
            or not isinstance(target, str) or not uint(start) or not uint(completion)
            or type(preconditions) is not bool or completion < start
            or (registry.completed is not None and completion < registry.completed)):
        return registry, "INVALID"
    if configuration != registry.configuration:
        return registry, "INCOMPATIBLE"
    states = dict(registry.states)
    descriptors = {s: (list(d), deadline) for s, d, deadline in registry.descriptors}
    if service not in states:
        return registry, "UNKNOWN_SERVICE"
    if not preconditions:
        return registry, "PRECONDITION"
    if completion - start > descriptors[service][1]:
        return registry, "DEADLINE"
    if target not in TRANSITIONS[states[service]] and not (states[service] == "STARTING" and target == "STOPPED"):
        return registry, "TRANSITION"
    if target == "READY" and any(states[d] != "READY" for d in descriptors[service][0]):
        return registry, "DEPENDENCY"
    deps = {s: d for s, (d, _) in descriptors.items()}
    if states[service] == "STARTING" and target == "STOPPED":
        after = dict(states, **{service: "STOPPED"})
    else:
        after, outcome = transition(deps, states, service, target, True,
                                    completion-start, descriptors[service][1])
        if outcome != "OK":
            return registry, "TRANSITION"
    changes = tuple((s, states[s], after[s]) for s in sorted(states) if states[s] != after[s])
    return replace(registry, states=tuple(sorted(after.items())), completed=completion,
                   events=registry.events + ((service, start, completion, changes),)), "OK"
