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

## Structural and semantic checks

Run `python oaif5.pyz schema` to print the Draft 2020-12 structural schema.
The same schema ships as oaif5.schema.json in the current package. It checks
closed object shapes, primitive spellings, profiles and payload structure.
Run `python oaif5.pyz validate edition5/exchange.json` for the semantic check.
It resolves dependencies, checks quantity domains, checks lifecycle paths
and enforces constraints that a structural schema cannot establish.
A structural pass alone does not establish conformance. The experimental
format identifier remains distinct from any future approved edition.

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

## Offline composition

    python edition5/author.py compose edition5/exchange.json --view edition5/view.json > exchange.lock
    python edition5/author.py compose edition5/exchange.json --view edition5/view.json --lock exchange.lock

Instance aliases are local to the view. Ports reference a fully versioned module
and a member. Every required port must have one explicit connection to another
instance offering exactly that member. Fan-out is allowed. A property cannot
satisfy an interaction. Different revisions require an explicit migration review.
The lock records resolved connections and SHA-256 digests of canonical instance
declarations and all referenced modules, including transitive imports.
Link order has no meaning. The lock detects drift against a trusted copy.
It provides no publisher authentication or runtime assurance.

The successor artifact includes a targets object keyed by inherited catalog ID.
Historical results remain nested under historical_evidence. Missing decisions
are null or unassessed. An empty supported subset grants no edition 5 support.

## JavaScript reference adapter

values.mjs accepts decoded values against payload declarations from a
previously validated bundle. It preserves canonical quantity strings and
checks the lattice using scaled BigInt arithmetic. Run node edition5/check_values.mjs
to replay the payload cases. The scope is restricted to decoded JSON values.
JSON number token spelling and duplicate object keys cannot be recovered
after ordinary JSON.parse. Validate raw input with the source checker first.
Lifecycle, clocks and transport behavior are outside this adapter. Both
implementations are project-authored and require independent assessment.

## Experimental binding evidence

Run python edition5/export_api.py edition5/exchange.json api-output to derive
[OpenAPI 3.1.1](https://spec.openapis.org/oas/v3.1.1.html) property reads,
[AsyncAPI 3.0.0](https://www.asyncapi.com/docs/reference/specification/v3.0.0)
provider messages and a per-member limitation report. Hosted checks parse
both documents. The exports describe data, without scheduling or deployment.

proto_values.py builds transient proto2 descriptors for validated payloads.
It checks both directions within one schema using the Python protobuf runtime.
Sorted field positions are temporary and can change between revisions.
Repeated field absence decodes as an empty list. Decimal values and enum
symbols use strings. Replay applies the original constraints before and after
conversion. Never persist these field numbers as a stable wire contract.
No external peer, independent review or product qualification is claimed.

## Fixed-point SDK generation

    python edition5/author.py generate edition5/exchange.json --output generated

Use a fresh output directory. The generator writes a shared C11/C++17 header,
a no_std Rust 2021 library, TypeScript ES2020 functions and test drivers.
Look up a fully qualified type in vectors.json to find its symbol, unit and
scale. For the example Celsius type, 21.3 degrees is the integer 213 at scale
10. Call the generated predicate with that scaled integer. Callers must check
decimal conversion and unit identity before invoking the predicate.

The declared min, max and step determine a power-of-ten scale. Generation
fails if the scale, endpoint magnitude, step or span exceeds 2^63 minus one.
Range checks precede subtraction. No binary floating point is involved.
The hosted artifact records source digest, boundary cases and compiler versions.
Evidence covers generated quantity membership only. Transport, aggregate
serialization, lifecycle enforcement and target hardware remain unqualified.

## Migration review

Run python edition5/migration.py to trace source observation and notification
pairs to successor IDs. The report retains availability, purpose, payload
dependencies and conversion gaps. Missing pairs or mismatched payloads stop
generation. Equal declaration bodies are review candidates only. Their local
references can resolve differently. No inherited topic is promoted automatically.

## Executable collection migration and bindings

    python edition5/convert.py > migrated.json
    python edition5/author.py card migrated.json
    python edition5/source_cases.py > source-cases.jsonl
    python edition5/wire.py migrated.json source-cases.jsonl

The last command needs the four Python packages pinned in the hosted workflow.
The converter takes zero arguments for the indexed collection or explicit
collection contract paths. Each source identity and revision becomes a module.
The observations@1 profile preserves distinct read and notification roles,
availability, purpose, source digest, coded symbols, optional fields, tagged
alternatives, sequence bounds, UTF-8 byte limits, octets and exact numeric
bounds with units. It makes no promise of ordered or guaranteed delivery.
Use author.py value with --module, --member and --input to check a value.
Only the seven forms exercised by the collection are admitted for conversion.
Unknown constraints stop conversion. Existing source files and consumers are unchanged.

The wire campaign tests a restricted canonical envelope containing module,
member and value. JSON, CBOR and MessagePack carry the data tree. Avro uses
a schemaless three-string record with canonical JSON inside the value field.
CloudEvents uses structured JSON with explicit event IDs and an SDK parse check.
Only the emitted encoding is accepted. These checks cover value preservation
and OAIF rejection decisions, without broker delivery or independent peer claims.
Hosted artifacts contain the converted bundle, original cases and counts by binding.

## Revision review

Use author.py inspect CONTRACT to list pinned modules and members.
Use author.py compare OLD --module OLD_ID --against NEW --next-module NEW_ID.
A changed declaration under the same revision exits with status 1. Structural
changes across revisions require review even when the value domains agree.
The comparison lists changed paths in the selected dependency closure.
Hosted replay checks the original UTF-8 declaration digest for each case.

The release-review artifact contains ten registers for the exact checkout.
File inventory alone carries no substantive review credit. The report
records open findings and missing assessments. Its NO-GO verdict applies
to final publication. Check other workflow outcomes separately.

## Offline authoring archive and streams

Extract the offline-cli artifact. From its root, with Python 3.12, run

    python oaif5.pyz replay edition5/stream.json --module org.example.telemetry@1.0.0 --traces edition5/stream-trace.json

The archive contains the eleven authoring commands and standard-library-only
helpers. The source conversion, protocol adapters and CI utilities stay outside
the archive. CI rebuilds it twice and runs commands from a temporary directory
with site packages and user search paths disabled.

A stream@1 trace has globally nondecreasing millisecond timestamps and an
event budget. Each instance opens once. Offers start at sequence zero and
advance by one. Only the consumer may consume the FIFO head. The provider
records all other events. A full queue permits blocked events and refuses
new offers. A consumption at the deadline succeeds. A later head requires
an expired event. Disconnect suspends the instance until recovery. Retain
preserves the queue and original deadlines. Discard counts queued entries
as lost. Both policies preserve sequence numbers. Close requires an empty
queue. Every instance must close. This checks recorded observations only.

The ownership report enumerates all historical profiles from schemas/profiles.json.
Partial links are review aids. No automatic equivalence or external assurance
is implied.

## Explicit quantity conversion

    python edition5/author.py convert edition5/exchange.json --source-type org.example.units@1.0.0/temperature --target-type org.example.units@1.0.0/absolute --decimal 22.1

The result is the canonical string 295.25. The experimental units@1 vocabulary
in quantities.py defines the default physical kind, rational scale and offset
for each supported symbol. Set kind to temperature_interval on both temperature
types for differences, which use zero offset. Quantities must match in kind.
Both source and destination must admit the exact value. No rounding, clipping,
implicit conversion during composition, or uncertainty propagation occurs.
