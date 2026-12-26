# OAIF 5.0.0 working charter

Status is NO-GO. Reference commit b3ca6031bb3332088b571b04a903b5566852548c remains the 4.0 candidate.
No existing URI, published contract, consumer pin or release authorization changes.

* R requires reviewed dispositions for all inherited obligations, a single semantic
  authority, derived tools, traceable behavior and migration cases, independently
  replayed qualification for every supported binding, rights clearance and release approval.
* E contains the quantity module experiment here. No production dependency is permitted.
* X covers external assessments and prospective technologies. No binding gains support
  by appearing in an inventory. Exclusions require a recorded decision before freeze.

Run `python edition5/inventory.py` to enumerate the checked-out sources. Each successor
is pending review. CI attaches the queue to the tested revision. Topic counts use
matching observation and _event names only. Review unmatched members before freeze.

## Experimental interchange

Run `python edition5/model.py < edition5/temperature.json` in a POSIX shell.
The example shows every required field. Objects are closed and keys unique.
Module identifiers use at least two dot-separated lowercase ASCII names and
an exact three-component numeric revision after @. Names start with a letter
and contain up to 63 letters, digits or underscores. Imports are sorted, unique,
direct and acyclic. A property refers to a local or directly imported quantity
by full module key and slash-separated name. Units are literal symbols with
no implicit conversion. Bounds are inclusive and the lattice starts at min.
Both max and default must lie on that lattice. Exact decimals use strings,
up to 64 digits per part, without exponent, redundant zeros or negative zero.
Canonical output sorts ASCII keys, omits insignificant whitespace and preserves
array order. Access describes the contract and grants no operational authority.

## Directional value comparison

Run `python edition5/evolution.py OLD NEW BEFORE_ID AFTER_ID` with two bundle
paths and their fully versioned module keys. Matching property names within
the same module namespace are compared. A new provider's output set must fit
the old reader. Existing writers need continued write access and acceptance
of the entire prior input set. Different units block both assurances.
Reference, default and access changes require separate review. This tool
does not determine behavioral compatibility or authorize revision reuse.

## Observable interactions

The optional interactions map extends only the experimental grammar. Each
name identifies a single-instance trace, with a fresh initial state and clock
origin zero. Event names select one edge. The current state and emitting
role must agree with that edge. The payload must satisfy its closed record,
enumeration, bounded array, quantity, uint32, flag or name declaration.
The next state is exactly the declared destination. Progress edges stay
nonterminal. Success, failure, cancellation and timeout terminate the trace.
No implicit retry, persistence, delivery guarantee or actuation is inferred.

Use bounded@1 and lifecycle@1 with exactly one clock profile. monotonic@1
uses elapsed milliseconds and virtual@1 uses simulation milliseconds.
Timestamps never decrease. An edge deadline includes equality and is measured
from the preceding event or origin. Only timeout edges accept a larger delta.
Every edge must be reachable on a complete path within the event limit.
A replay validates observed values and order, without measuring runtime latency.

From the repository root run

    python edition5/author.py card edition5/exchange.json
    python edition5/author.py replay edition5/exchange.json --module org.example.exchange@1.0.0 --traces edition5/traces.json

The eight examples exercise cabin quality, a conversion report, telemetry,
asset identity, a virtual clock, component features, a 2 by 2 tensor and
supplier diagnostic records. They demonstrate payload and lifecycle checks
only. A report value is range checked, without asserting conversion correctness.
These examples are authored alongside the checker and supply no independent
qualification. Existing edition 4 contract bytes and release claims are unchanged.
