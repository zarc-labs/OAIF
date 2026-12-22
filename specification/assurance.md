# Assurance, Trust, Time and AI

OAIF is not an assurance certificate. Use the applicable engineering standards and safety/security lifecycle for each implementation. No interface declaration or passing authoring check establishes functional safety, regulatory compliance, security certification or product acceptance.

## Evidence model

| Stage | Required evidence before the corresponding claim |
| --- | --- |
| Draft | source identity, scope and limitations |
| Structurally checked | exact schema, tool version, positive/negative result |
| Semantically checked | exact model digest, rule results, unsupported cases |
| Mapped | target standard/version, mapping assumptions and losses, independent review |
| Implemented | source/binary identity, platform/configuration, test vectors and observed outcomes |
| Qualified | applicable behavioral, timing, resource, safety and security campaigns; independent assessment, trace and retention disposition |
| Released | exact immutable revision, authorized decision, rights review, provenance, scope and rollback |

Evidence must identify producer, consumer, platform, compiler/build, transport, configuration, contract and binding hashes, test version, environment, measured results, failures, not-run checks, timestamps, approver, trace and retention disposition. A declared contract or binding digest is evidence only once the bytes it names are enumerated as artifacts, supplied and re-derived in the same assessment; an unverifiable pin is reported as unresolved. Declaring a mandated identity not applicable exempts it only when an independent human authorised that exemption in cited, verified bytes; otherwise it is counted unrecorded. A self-attestation or unchecked reference is not independently verified evidence. A hash binds bytes, not identity. Separate signer trust, independent review and release authorization. No automatic PASS from skipped tests.

## Safety and real time

For safety-relevant physical effects identify operational design domain/limits, assumptions, hazard analysis, authority, failure detection, defined degraded behavior, recovery and independent acceptance evidence. Safety constraints must remain enforceable without AI or external network access; remote or adaptive components may assist only inside approved boundaries. A failure response is application-specific; a generic stop is not universally safe. Separate safety-critical execution paths from unqualified dynamic discovery and background analytics. Assess mixed criticality, isolation, overload, resource contention, clock accuracy/uncertainty and deadline misses on the real deployment. Define sampling and end-to-end timing origins, bounded queue/buffer sizes, worst-case analysis and test conditions. QoS settings are requested behavior, not proof.

For automotive safety, consider ISO 26262 and ISO 21448; applicability depends on system/function. For AI-based safety-related functionality consider ISO/PAS 8800 and relevant AI assurance processes. For robotics choose applicable domain-specific robot safety standards and assess human interaction. Read the actual edition and scope before making a conformity claim.

### Safety work products this repository does not provide

OAIF is a specification artifact. It claims no safety process, and the boundary above is otherwise
inferable only by reading the whole document. This register makes it explicit: the standard safety
work products an assessor would expect from a safety-relevant development, their recorded status in
this tree, and where a consumer must supply them. The status column reuses only tokens the
repository already defines (`oaif/qualification.py`, `oaif/status.py`, `governance/release-gates.json`),
so the boundary is machine-readable rather than prose-inferred. `NOT_APPLICABLE` here is a statement
about repository scope — the work product belongs to an implementation's lifecycle, which this
repository does not have — not an exemption granted to any consumer; nothing in this register is an
approval, and no row below may be read as a qualified status.

| Standard safety work product | Status in this repository | Where it must come from |
| --- | --- | --- |
| Safety plan (ISO 26262-2/-3 development phases) | NOT_APPLICABLE — no development lifecycle exists here to plan | The implementing organization's own lifecycle |
| Item definition and operational design domain | NOT_APPLICABLE — contract facets (safety, timing, adaptation, delivery) can declare ODD-adjacent limits, but an item definition is not this repository's artifact | The integrator, per function and deployment |
| Hazard analysis and risk assessment (HARA, ISO 26262-3) | NOT_APPLICABLE at repository scope; no hazard analysis of any OAIF content exists | The consumer, before any safety-relevant physical effect (the mandate in this section already binds implementers) |
| Functional safety concept (FSC) | NOT_APPLICABLE | The consumer's safety architecture |
| Technical safety concept | NOT_APPLICABLE | The consumer's safety architecture |
| Dependent failure analysis | NOT_APPLICABLE | The consumer's hardware/software design |
| Safety case | NOT_APPLICABLE — nothing in this tree substantiates one, and no document here may be cited as safety-case evidence | The consumer and its assessor |
| Safety validation report | NOT_RUN — no safety validation has been executed against any OAIF content | The consumer, on the real deployment |
| Functional safety assessment / audit and confirmation measures | NOT_RUN — no independent safety assessment exists, and this repository never claims independent verification | An independent assessor, outside this repository |
| Safety manual | NOT_APPLICABLE | The consumer's release documentation |
| Change-impact and review process for safety-relevant changes | NOT_APPLICABLE — no process artifact binds a requirement ID to a reviewed diff; the OAIF2-nnn trace in `specification/requirements.md` is evidence trace, not a safety review process | The consumer's change control |
| Per-target `trust_and_safety` qualification campaign | NOT_RUN — the offline intake enumerates every campaign that did not run, and the catalog records `fully_qualified: 0` | Independent approval per catalog target (`bindings/README.md`) |

## Security and privacy

No implicit trust based on physical locality, vendor, network or device ownership. A runtime establishes authenticated identity, enforces least privilege per operation/resource and applies relevant integrity, confidentiality, logging and revocation policy. Delegation cannot widen permissions. Discovery and metadata disclosure are access-controlled. Treat imported contracts, model inputs/outputs, AI suggestions and external tool metadata as untrusted. Validate and authorize before effects; policy decisions are made by an independently enforced trusted boundary, not by an AI or self-declared annotation. A controlled offline policy can authorize a bounded local service without a remote dependency when explicitly approved. Refuse or use an approved safe fallback when trust conditions fail. Do not publish secrets, private vehicle identities, personal location or proprietary interfaces.

Consider ISO/SAE 21434 and applicable software-update/security requirements for automotive systems; NIST SP 800-207 for resource-oriented zero trust. This document states design principles, not an assurance claim.

## AI and adaptive workloads

AI is optional. Define artifact/model version and digest, typed inputs/outputs, data provenance, intended use and limits, validity/uncertainty, resource and timing budgets, monitoring, fallback and model changes. Output quality and drift depend on operational context, not merely type checking. AI-assisted authoring may propose changes but deterministic validation, review and authorization determine what is accepted. AI-generated mappings cannot bypass loss detection or grant permission.

When an adaptive provider changes within its preapproved choices, check semantic compatibility, required privileges, available resources, safety/timing envelope and state ownership. Require audited selection, interruption/fallback behavior and evidence for the selected mode. Never infer that a fallback is safe just because it is available. If connectivity, compute or trust is unavailable, the contract must describe permissible degraded behavior. A profile enables specification, not automatic adaptation.

NIST AI RMF is a useful governance framework, not substitute certification. No uncontrolled self-modification, automatic authority escalation or unreviewed deployment is part of OAIF.

## Performance and verification campaign plan

Measure code/data/RAM footprint and worst-case/percentile timing (distinguish them), CPU and accelerator load, buffer lifetimes/copies, throughput, queue growth, boundary and invalid values, clock uncertainty, partition/reconnect behavior, interrupted actions, unsupported mappings, version mismatch, profile conflicts, policy rejection and graceful degradation. Include bare-metal or RTOS target, vehicle-HPC target, disconnected IoT, simulated robot and accelerator-backed analytics. Use reproducible synthetic inputs; physical qualification and independent implementations are separate work. Evidence must distinguish planned, measured, failed, and not run.

## What the reference intake enforces, and what it does not

The table above is a mandate on evidence, not a claim that this repository's checker judges all
of it. `oaif qualification-assess` enforces what `schemas/qualification.schema.json` can
represent: it refuses a recorded identity that contradicts itself, counts a not-applicable
identity as unrecorded unless an independent human authorised the exemption in cited verified
bytes, reports a contract or binding pin as unresolved until the bytes behind it are supplied and
re-derived, refuses a binding hash that disagrees with the artifact it cites, refuses a trace that
cites an obligation this specification does not define or an artifact it cannot verify, refuses a
retention horizon preceding the evidence it retains, refuses a record asserted before its own
evidence was collected, and enumerates every campaign that did not run.

The byte identity behind a pin is taken from the object the caller named, not from whatever its name
means by the time the read finishes. POSIX gets that from `O_NOFOLLOW` beside `O_NONBLOCK`. Windows
has neither flag, so the intake opens with `FILE_FLAG_OPEN_REPARSE_POINT`, requires the handle to be
a disk file, requires it to report neither the reparse nor the directory attribute, and requires the
file index it reports to be the index the name was classified with a moment earlier; a junction, a
directory, a character device, a pipe or a link planted after classification is refused before a byte
is requested. Size and modification time are read from the open handle on both halves, before and
after the read, so bytes that disagree with their own description are refused rather than recorded. A
platform with no route to any of this is refused outright instead of falling back to an ordinary read.

It does not judge the rest, and says so instead of implying it. The exact immutable revision, the
authorized decision, the rights review, the provenance of each toolchain and the rollback path in
the Released row belong to the releasing authority's record in `governance/release-gates.json` and
`governance/baseline-4.0.0.json`, which this repository keeps BLOCKED; the intake records `scope`
and refuses a stale catalog, and nothing more. Retention is stated as a rule rather than gated: an
evidence record is append-only history pinned by digest, a superseded finding is corrected by a
dated addition beside the original instead of a rewrite, and this repository asserts no retention
expiry and enforces none. An unrecorded retention or trace disposition is reported as
`NOT_RECORDED` in the assessment output and is never inferred from a record that otherwise looks
complete.

Re-deriving a pin proves that bytes and digest agree. It proves nothing about the contract's
fitness, the binding's behavior, or the honesty of whoever produced the artifact, and no output of
this tool is an approval, certification, independent review or release authorization.
