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
