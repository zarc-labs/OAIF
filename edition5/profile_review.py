"""Compute migration decisions from the complete inherited profile inventory."""
from inventory import read

PARTIAL = {
    "embedded": (["bounded@1"], "Target memory, allocation and WCET evidence missing"),
    "realtime": (["monotonic@1"], "Trace deadlines only. No target jitter evidence"),
    "stateful": (["lifecycle@1"], "No cross-process persistence guarantee"),
    "asynchronous": (["lifecycle@1", "stream@1"], "No broker delivery guarantee"),
    "streaming": (["stream@1"], "Bounded FIFO traces only. No peer transport evidence"),
    "simulation": (["virtual@1"], "No simulator or FMI co-simulation qualification"),
}
EXTERNAL = {"safety", "secure", "agent", "robotics"}


def dispositions():
    inherited = read("schemas/profiles.json")["profiles"]
    result = {}
    for key, spec in inherited.items():
        links, reason = PARTIAL.get(key, ([], "No equivalent admitted edition 5 profile"))
        external = key in EXTERNAL
        result[key] = dict(source=spec, candidate_features=links, automatic_translation=False,
                           status="PARTIAL" if links else "BLOCKED_EXTERNAL" if external
                           else "NOT_IMPLEMENTED",
                           blocker="Domain assessment and model required" if external else reason,
                           required_facets=spec["required_facets"], admitted=False)
    return result
