"""What a native slice measured, kept apart from the value it returns.

A profile result carries the observation the contract asked for and nothing else:
``schemas/value.schema.json`` fixes the properties a result may hold, so the evidence that the
pinned library produced something cannot travel inside the document it describes. This module is
that other half. A slice records here the measurement it read back off the harness -- an octet
count, a dissected field, a digest the library computed -- against the artifact that produced it.
``_result`` in ``tools/native_ceremony.py`` refuses a value document whose profile has recorded
nothing, so a slice cannot answer with the number it was handed.

Three states are recorded, and they are not interchangeable:

``measured``  the harness answered, and at least one named value is not the input restated;
``blocked``   the artifact the slice needs is not present, with what is missing named;
nothing       the profile's slice has not run in this process, which a report lists as unevaluated.

A recorded observation is a reference-implementation measurement made on this host against the
artifact named beside it. It is not an independent verification, an interoperability result, a
hardware qualification or an approval, and it says nothing about any target device.
"""
from __future__ import annotations
from oaif.contract import fail

# The ledger: one row per profile whose slice has run in this process.
RECORDS = {}
MEASURED = "MEASURED"
BLOCKED = "BLOCKED"


def _scalar(name, value, profile):
    """A recorded measurement must be a value a report can print and a reader can re-check."""
    if isinstance(value, bool) or isinstance(value, (str, int)) and not isinstance(value, bytes):
        return value
    if isinstance(value, (tuple, list)) and all(isinstance(v, int) for v in value):
        return list(value)
    fail("native", "%s recorded the observation %s as %s, which a report cannot print or re-check"
        % (profile, name, type(value).__name__))


def measured(profile, artifact, value, **observations):
    """Record what the harness answered for this slice, and refuse a restatement of its input.

    ``artifact`` names the thing that produced the observation -- a compiled peer, a pinned
    library's own object, a document the slice wrote and read back -- because an observation with no
    named source is not evidence of anything. At least one recorded value must not be the number the
    slice was handed: a slice that carries an input through a library and answers with the same
    number measured nothing, whatever else it printed on the way.
    """
    if not profile or not isinstance(profile, str):
        fail("native", "an observation must name the profile it belongs to")
    if not artifact or not isinstance(artifact, str):
        fail("native", "%s recorded an observation with no artifact" % profile)
    if not observations:
        fail("native", "%s recorded an observation with no measured value" % profile)
    kept = {name: _scalar(name, got, profile) for name, got in sorted(observations.items())}
    given = str(value)
    if all(str(got) == given for got in kept.values()):
        fail("native", "%s measured nothing that is not the value it was given (%s): %s"
            % (profile, given, ", ".join(sorted(kept))))
    RECORDS[profile] = {"profile": profile, "artifact": artifact, "status": MEASURED,
                        "value": given, "observations": kept}
    return RECORDS[profile]


def blocked(profile, artifact, missing, detail=""):
    """Record that this slice's harness is not present, and name what is missing.

    Recording is not a verdict: the slice still raises its own refusal, in its own words, because
    the text the campaign already reports is the finding. What the ledger adds is that a blocked
    profile cannot be read as measured, and never becomes a skip.
    """
    if not artifact or not missing:
        fail("native", "%s reported a blocked harness without naming the artifact and what is missing"
            % profile)
    RECORDS[profile] = {"profile": profile, "artifact": artifact, "status": BLOCKED,
                        "missing": missing, "detail": detail}
    return RECORDS[profile]


def observation(profile, value):
    """The row behind this profile's result document, or a refusal that says which is missing.

    Called by ``_result`` as the last step before a value document is returned, so it decides
    nothing about the value: it refuses the three ways an honest report can fail here -- nothing
    recorded, the harness blocked, and every recorded value a restatement of the input.
    """
    row = RECORDS.get(profile)
    if row is None:
        fail("native", "%s returned a value document with no measured observation: the slice named "
            "no value it read back off an artifact" % profile)
    if row["status"] == BLOCKED:
        fail("native", "%s recorded no observation: %s is missing (%s)%s"
            % (profile, row["artifact"], row["missing"],
               "; " + row["detail"] if row["detail"] else ""))
    if row["value"] != str(value):
        fail("native", "%s recorded its observation against %s while returning %s"
            % (profile, row["value"], value))
    if row["status"] != MEASURED:
        fail("native", "%s recorded an observation whose status %s is neither measured nor blocked"
            % (profile, row["status"]))
    return row


def partitions(profiles, records=None):
    """The ledger's three states for the profiles a caller names, derived and never restated.

    ``measured`` and ``blocked`` carry the row as recorded; ``unevaluated`` is a profile whose slice
    has not run in this process, which is neither a pass nor a skip and is reported as itself.
    """
    held = RECORDS if records is None else records
    rows = {"measured": [], "blocked": [], "unevaluated": []}
    for profile in sorted(profiles):
        row = held.get(profile)
        if row is None:
            rows["unevaluated"].append({"profile": profile,
                                        "reason": "the slice has not run in this process"})
        elif row["status"] == BLOCKED:
            rows["blocked"].append(dict(row))
        else:
            rows["measured"].append({key: value for key, value in sorted(row.items())})
    return rows


def _clear():
    """Empty the ledger, so a report describes the runs a caller actually made."""
    RECORDS.clear()
    return len(RECORDS)
