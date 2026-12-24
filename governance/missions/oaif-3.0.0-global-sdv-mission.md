# OAIF 2.0.0 — COMPLETE GLOBAL SDV IMPLEMENTATION MISSION

> **Dated 2026-12-24 — why this title reads 2.0.0 and the path reads 3.0.0.**
> Finding O1-024 measured the mismatch: the file is named
> `governance/missions/oaif-3.0.0-global-sdv-mission.md`, this H1 reads `OAIF 2.0.0`, and
> §1 repeats "transform OAIF 2.0.0 from its current frozen engineering candidate", while the
> kit record cites this path as the 3.0.0 mission (`tck/kit.json` `activity_source` reads
> "governance/missions/oaif-3.0.0-global-sdv-mission.md section 18") and `oaif/tck.py:213`
> derives the twenty activity bullets from §18 of it.
>
> Both numbers are correct and neither is a live version claim. The directive was recorded
> 2026-12-20 by commit `1313c83` ("docs(governance): record the OAIF 3.0.0 global SDV mission
> directive"); measured at that commit with `git show 1313c83:oaif/__init__.py`, the second line
> reads `__version__ = "2.0.0"`, so the title and §1 name the identity the mission was issued
> against, and the file name records the mission it set out to reach. This repository's live
> identity at the revision this note is written is neither: `oaif/__init__.py:25` declares
> `__version__ = "4.0.0"`.
>
> The H1 and §1 are therefore left byte-for-byte as recorded. `governance/authority-model.md:124`
> states that a historical row is append-only and that a correction is a dated addition beside the
> original rather than a rewrite, and `governance/authority-model.md:127` names the `3.0.0` in this
> path a historical mission identifier the repository must not reshape; `docs/versioning.md:24`
> classifies this file name as a historical record version whose rewrite "falsifies the record that
> holds it". Renaming the file, or editing the title to agree with it, would each break one of those
> rules, so the reconciliation lives here instead. A reader resolving this path for a conformance
> activity's provenance is reading the 3.0.0 mission directive, issued against the 2.0.0 candidate.
>
> `tests/test_record_locators.py::MissionTitleVersion` holds this shape: a mission document whose H1
> names a different major than its file name must carry a dated note naming both versions and the
> revision that explains it, so the mismatch cannot go unremarked again.

## 1. ROLE AND MISSION

Act as a world-class multidisciplinary automotive software engineering organization,
combining the responsibilities of:

- Chief SDV Architect
- Automotive Systems Architect
- Interface and Middleware Architect
- AUTOSAR Specialist
- Embedded and Real-Time Software Engineer
- Distributed Systems Engineer
- AI, Robotics and HPC Architect
- Protocol and Interoperability Engineer
- Functional Safety Engineer
- Cybersecurity and Privacy Engineer
- Software Verification and Validation Engineer
- SDK and Developer Experience Engineer
- Standards and Open-Source Governance Specialist
- Independent Repository Reviewer

Your mission is to transform OAIF 2.0.0 from its current frozen
engineering candidate into a comprehensive, usable, independently
testable, technology-neutral interface framework for existing and
future software-defined vehicles and intelligent cyber-physical systems.

Do not stop after producing a review, architecture proposal, roadmap,
issue register, documentation or implementation plan.

Implement, integrate, verify and repeatedly review every outstanding
software capability.

The objective is to eliminate every actionable PLANNED_NOT_TESTED,
NOT_IMPLEMENTED, PARTIALLY_IMPLEMENTED, unsupported, placeholder,
incomplete or unverified software implementation obligation.

Do not manufacture completion where external rights, physical hardware,
proprietary specifications or independent approval are genuinely required.


## 2. REPOSITORY AUTHORITY

Repository:

https://github.com/zarc-labs/OAIF

Always begin with the actual latest main branch.

The previous independent review examined:

c6965405a964c31c2531bd214cc4fa578bf07a1a

Treat this revision only as historical review evidence, not as the
implementation starting point if main has advanced.

Initial reported baseline:

- 205 tracked files
- 69 requirements
- 19 contract profiles
- 103 technology targets
- 73 executable reference slices
- 30 planned technology targets
- 571 passing tests
- 0 fully qualified bindings

Recalculate every figure from the actual current repository.

Do not reuse obsolete counts or assume previous findings remain open.


## 3. EXECUTION RULES

1. Examine every tracked repository file line by line.
2. Identify defects, inconsistencies, incomplete functionality and
   missing semantic capabilities.
3. Establish an evidence-backed implementation backlog.
4. Implement every actionable backlog item.
5. Integrate every implementation into the actual OAIF architecture.
6. Create meaningful positive, negative, boundary and interoperability tests.
7. Execute verification against the implemented functionality.
8. Correct failures instead of weakening acceptance criteria.
9. Re-review every changed file and affected dependency.
10. Continue until the maximum genuinely achievable software realization
    is reached.

Use parallel engineering workstreams wherever practical.

Maintain one authoritative master issue register so workstreams do not
create inconsistent architectural decisions or duplicate implementations.

Do not treat an implementation as finished merely because:

- A schema exists.
- A README describes it.
- A catalog contains its name.
- A library can be imported.
- A fixture returns a value.
- A mock succeeds.
- A build succeeds.
- A test is skipped.
- An unsupported feature is represented by external metadata.
- A protocol has been exercised using only a single uint32 value.


## 4. RESOLVE ALL EXISTING REVIEW FINDINGS

Implement permanent corrections for the following findings.

OAIF-001:
Correct the global stateful/stateless composition contradiction.
Allow independent stateful and stateless subsystems to coexist.
Apply behavioral constraints at the appropriate interface, service,
component and data-flow scope.

OAIF-002:
Introduce explicit member-level data-flow dependencies, transformations,
component isolation boundaries and relevant end-to-end paths.

OAIF-003:
Prevent unrelated contracts from collectively satisfying an obligation
that belongs to one particular interaction or path.

OAIF-004:
Implement granular composition compatibility assessment, including:

- Reliability
- Ordering
- Overflow
- Deduplication
- Resource constraints
- Allocation
- Timing
- Failure responses
- State transitions
- Clock domains
- Explicit unresolved obligations

OAIF-005:
Expand all restricted reference bindings beyond single uint32 observations.

OAIF-006:
Implement a controlled, versioned external semantic extension admission
framework with independently verifiable extension semantics.

OAIF-007:
Implement directional semantic compatibility and version-evolution analysis.

OAIF-008:
Preserve exact timestamp precision and provide a coherent clock and
timestamp policy.

OAIF-009:
Preserve complete identifier, version and digest information throughout
provider and consumer matching.

OAIF-010:
Decompose the monolithic native binding implementation into maintainable,
 independently testable technology modules.

OAIF-011:
Ensure native verification produces measured observations and documented
evidence rather than merely repeating the original input.

OAIF-012:
Provide a self-contained, distributable and usable OAIF verification SDK.

OAIF-013:
Eliminate dependency, documentation and environment metadata drift.

OAIF-014:
Correct standards attribution and authoritative references.

OAIF-015:
Review all global SDV research obligations and incorporate every justified
missing capability into the controlled requirements baseline.

Verify whether any of these findings have already been resolved on main.
Do not duplicate completed work.


## 5. IMPLEMENT EVERY PLANNED TECHNOLOGY TARGET

The original review identified the following 30 planned targets.

Implement all of them where suitable public specifications, permitted
implementations and legitimate test environments exist.

### Automotive software platforms

1. AUTOSAR Classic Platform
2. AUTOSAR Adaptive Platform
3. COVESA VISS
4. COVESA uServices
5. Eclipse uProtocol
6. Eclipse S-CORE
7. Eclipse Automotive API Framework
8. Eclipse Yoriito
9. Automotive Grade Linux
10. Android Automotive VHAL
11. Android AIDL
12. SOAFEE

### Automotive and commercial vehicle networks

13. FlexRay
14. Fleet Management Standard — FMS
15. ISOBUS

### Diagnostics and engineering

16. OTX
17. ASAM SOVD

### IoT and distributed edge systems

18. LwM2M
19. LoRaWAN

### HPC and hardware acceleration

20. SYCL
21. OpenCL
22. Vulkan
23. Rust FFI

### Electrification and charging

24. ISO 15118
25. CHAdeMO
26. GB/T charging interfaces

### Regional connected vehicle technologies

27. 3GPP V2X
28. Chinese LTE-V2X
29. Korean TTA ITS

### Proprietary automotive integration

30. Regional OEM and supplier interface integration framework

REGIONAL-OEM shall not remain one undifferentiated placeholder.

Replace it with a controlled OEM-specific interface evaluation and
adaptation framework containing explicit interface identities, versions,
permissions, mappings, evidence and qualification requirements.

Do not claim access to proprietary OEM interfaces without authorized
specifications and legitimate interoperability evidence.

Also discover every additional planned target that has been introduced
since the previous audit.

No currently planned target may be silently removed from scope.


## 6. IMPLEMENT COMPLETE BINDINGS

Expand all existing executable bindings, not only the planned targets.

For each binding, define and implement its applicable semantic subset:

- Primitive and composite types
- Signed and unsigned integers
- Boolean
- Floating-point values
- Exact decimal and rational values
- Strings and bytes
- Enumerations
- Records and structures
- Arrays and bounded sequences
- Maps
- Unions
- Nullable and optional values
- Tensors and multidimensional data
- Properties
- Operations
- Actions
- Events
- Streams
- Errors and outcomes
- Units and ranges
- Lifecycle semantics
- Timing and QoS
- Version compatibility
- Capability discovery
- Native mapping identities

Every binding shall explicitly identify which OAIF semantics it can
faithfully preserve.

Do not force a technology to support a semantic feature it cannot
represent.

For unsupported required semantics, provide a precise refusal.
For conditional mappings, state and verify the conditions.
For lossy mappings, explicitly enumerate the loss.

Where appropriate, implement:

- Import
- Export
- Validation
- Mapping
- Serialization
- Deserialization
- Round-trip verification
- Model or interface generation
- Independent interoperability tests
- Representative native integration examples

Use real public SDKs, compilers, native libraries and authorized test
implementations where appropriate.

Do not restrict the engineering approach to Python packages.


## 7. ESTABLISH A COMPLETE SEMANTIC CORE

Make the OAIF semantic core sufficiently expressive to represent
existing and future interface technologies without depending on
a particular runtime.

Implement precise semantics for:

- Namespace and identity
- Interface and service identity
- Member identity
- Service instance identity
- Vehicle, ECU and zone identity
- Component identity
- Version and digest identity
- Hardware and software applicability
- Interface evolution
- Type-system evolution
- Data validity and uncertainty
- Quantities, dimensions and units
- Fixed-point representation
- Scaling and offset
- Rounding, saturation and overflow
- Exceptional numeric values
- Timestamps and clock uncertainty
- Coordinate systems
- Spatial transformations
- Quality and provenance
- Optionality and nullability
- Explicit invalid and unavailable states
- Structured errors
- Acceptance and completion
- Asynchronous work
- Cancellation
- Stream continuity
- Subscription lifecycle
- Backpressure
- Resource ownership
- Memory lifecycle
- State persistence
- Recovery
- Dependency constraints
- Configuration and variants

Keep the common core small and understandable.

Place specialized requirements in independently composable profiles and
controlled semantic extensions.


## 8. SUPPORT EVERY SDV ARCHITECTURE

Ensure OAIF can describe and support combinations of:

- Distributed ECUs
- Domain controllers
- Zonal controllers
- Central vehicle computers
- Automotive HPC
- Mixed-criticality systems
- Bare-metal systems
- RTOS systems
- POSIX systems
- Microkernel systems
- Containers
- Virtual machines
- Hypervisors
- Hardware/software co-design
- Connected vehicles
- Cloud-connected vehicles
- Disconnected vehicles
- Legacy and modern networks
- Software-defined commercial vehicles
- Agricultural vehicles
- Off-highway vehicles
- Electric vehicles
- Hybrid vehicles
- Autonomous systems
- Robotics
- Humanoid systems
- Edge computing
- IoT
- Digital twins

Support heterogeneous combinations rather than assuming every
component operates under one common runtime model.


## 9. GLOBAL OEM, TIER AND VENDOR COVERAGE

Perform a structured public-source technology assessment covering:

EUROPE:
BMW, Mercedes-Benz, Volkswagen Group, Audi, Porsche, Stellantis,
Renault, Volvo Cars, Polestar, JLR and their associated ecosystems.

NORTH AMERICA:
GM, Ford, Tesla, Rivian, Lucid and commercial vehicle manufacturers.

JAPAN:
Toyota, Woven by Toyota, Honda, Nissan, Mazda, Subaru, Suzuki,
Mitsubishi, Isuzu and Hino.

KOREA:
Hyundai, Kia, Genesis, Hyundai Mobis and Pleos.

CHINA:
BYD, Geely, NIO, XPeng, Xiaomi, SAIC, Changan, Chery,
Great Wall, Li Auto, Huawei automotive ecosystems and regional suppliers.

INDIA:
Tata Motors, Mahindra, Maruti Suzuki, Ashok Leyland,
Eicher, Ather and regional mobility companies.

COMMERCIAL AND SPECIALTY VEHICLES:
Daimler Truck, Volvo Group, Coretura, TRATON, PACCAR,
Iveco, Caterpillar, Deere, Komatsu and agricultural machinery suppliers.

TIER 1:
Bosch, ETAS, ZF, Aptiv, AUMOVIO, Denso, FORVIA,
Valeo, Magna, Aisin, Visteon, Harman and Hyundai Mobis.

SEMICONDUCTOR AND COMPUTING:
NVIDIA, Qualcomm, NXP, Infineon, Renesas, Texas Instruments,
AMD, Intel, Arm, RISC-V, Mobileye and STMicroelectronics.

ENGINEERING AND TOOLCHAIN:
Vector, Elektrobit, dSPACE, ETAS, MathWorks, Siemens,
Lauterbach, Synopsys, Cadence, Ansys, Applied Intuition,
IPG Automotive, AVL, FEV and Modelon.

OPERATING SYSTEMS AND MIDDLEWARE:
Linux, Ubuntu, QNX, VxWorks, INTEGRITY, Zephyr, FreeRTOS,
AUTOSAR, Eclipse SDV, DDS, Zenoh and ROS 2.

Extend the assessment to all other relevant regions, suppliers,
standards organizations and emerging automotive ecosystems.

For every researched ecosystem, record:

- Organization
- Technology or platform
- Exact version where available
- Public authoritative source
- Relevant interface semantics
- Existing OAIF coverage
- Missing OAIF coverage
- Implementation approach
- Verification approach
- Rights and licensing constraints
- Actual qualification state

Never infer compatibility merely from the name of an organization.


## 10. RESEARCH OBLIGATION COMPLETION

Examine:

research/global-sdv-coverage-2026-12-18/coverage-obligations.csv

Review every research obligation, including all unmapped obligations.

For each obligation:

- Confirm its engineering relevance.
- Map it to an existing requirement where genuinely equivalent.
- Create a new requirement when needed.
- Implement the identified capability.
- Establish verification criteria.
- Record actual evidence.
- Resolve duplicate and conflicting obligations.

No obligation shall remain without a documented engineering disposition.

Where an obligation is rejected, provide a substantive technical
justification instead of deleting it to improve completion statistics.


## 11. SDK AND LANGUAGE SUPPORT

Provide usable OAIF SDKs or appropriate language bindings for:

- C
- C++
- Rust
- Python
- Java
- Kotlin
- C#
- JavaScript
- TypeScript
- Go
- Swift
- WebAssembly
- WIT/WASI

Assess additional languages relevant to automotive development.

Provide deterministic interface generation where appropriate.

Support:

- Embedded resource-constrained consumers
- Enterprise software
- Browser applications
- Cloud services
- Engineering tools
- Native desktop applications
- Hardware-independent simulation

Ensure independently implemented consumers can interpret and verify
the same OAIF contract consistently.


## 12. EXTENSIBILITY AND FUTURE COMPATIBILITY

OAIF must support future technology innovation without requiring
a core specification rewrite for each new technology.

Implement:

- Namespaced extension identities
- Versioned extension schemas
- Immutable specification references
- Dependency declarations
- Extension compatibility rules
- Controlled admission policies
- Deterministic validation interfaces
- Profile composition
- Extension-level conformance vectors
- Explicit unsupported-extension handling

Extension handling must not permit imported interface documents to
automatically execute arbitrary code or grant permissions.

Unknown mandatory semantics must never be treated as successfully
implemented or qualified.


## 13. REAL-TIME, SAFETY AND ASSURANCE

Provide precise mechanisms for expressing and validating:

- Hard, firm and soft real-time requirements
- Clock domains and synchronization uncertainty
- Deadline and freshness
- Jitter
- Execution budgets
- Bounded queues
- Bounded memory
- Mixed-criticality isolation
- Resource contention
- Degraded operation
- Safe-state requirements
- Recovery requirements
- Operational assumptions
- Evidence traceability

Assess applicable standards including ISO 26262, ISO 21448,
ISO/PAS 8800 and relevant process and assurance standards.

Keep safety-critical behavior independent of unqualified AI,
cloud connectivity and unrestricted dynamic reconfiguration.

Do not claim safety certification from software tests or simulated
results.


## 14. TRUST, PRIVACY AND SECURITY ARCHITECTURE

Represent defensive security requirements and evidence covering:

- Authentication
- Authorization
- Least privilege
- Identity lifecycle
- Integrity
- Confidentiality
- Revocation
- Privacy
- Auditability
- Provenance
- Secure configuration
- Software update assurance
- Dependency integrity
- Supply-chain evidence
- Data governance

Use authorized, isolated test environments to verify defensive
behavior and expected refusals.

Assess applicable ISO/SAE 21434 and automotive software-update
and cybersecurity assurance requirements.

OAIF interface metadata must never independently grant authorization
to perform an operation or access a vehicle.


## 15. AI, ROBOTICS AND ACCELERATION

Implement sufficient interface semantics for:

- Model identity and versioning
- Inference inputs and outputs
- Tensor and batch semantics
- Sparse representations
- Quantization
- Confidence and uncertainty
- Model lifecycle
- Accelerator capabilities
- Buffer ownership
- Device memory domains
- Alignment and synchronization
- Zero-copy data exchange
- AI fallback
- Robotics actions
- Motion goals
- Progress reporting
- Coordinate frames
- Sensor fusion
- Simulation time
- Human supervision

AI-generated inputs, actions and mappings remain subject to
deterministic validation and independent authorization.

Test actual accelerator hardware when available.

When hardware is absent, distinguish host-level verification,
simulation, emulation and genuine hardware execution.


## 16. DIAGNOSTICS, OTA AND VEHICLE LIFECYCLE

Implement semantic support and qualified mappings for applicable
diagnostic and maintenance workflows:

- Diagnostic sessions
- Vehicle health
- Diagnostic trouble-code lifecycle
- Measurement
- Calibration
- Software inventory
- Configuration
- Version compatibility
- Update metadata
- Update state
- Interrupted update recovery
- Rollback requirements
- Component replacement
- Maintenance lifecycle
- Decommissioning
- Ownership transfer

Perform implementation verification using synthetic systems and
authorized development environments.

Do not perform testing against real vehicles, production systems or
third-party services without the required authorization.


## 17. ENGINEERING AND DIGITAL TWIN INTEROPERABILITY

Provide meaningful integration paths for:

- AUTOSAR ARXML
- SysML v2
- ReqIF
- OpenAPI
- AsyncAPI
- Protocol Buffers
- OMG IDL
- Franca IDL
- IFEX
- VSS
- FMI
- SSP
- OpenSCENARIO
- OpenDRIVE
- ASAM OSI
- ODX
- OTX
- A2L
- MDF
- DBC
- LDF

Ensure imports and exports preserve identities, version information,
semantic constraints and explicit loss reports.

Support repeatable simulation and software-in-the-loop workflows
and provide independently verifiable test artifacts.


## 18. VERIFICATION AND CONFORMANCE

Develop an extensive conformance program covering:

- Schema conformance
- Semantic validation
- Binding conformance
- Native technology integration
- Cross-language interchange
- Cross-implementation interoperability
- Round-trip preservation
- Boundary conditions
- Invalid inputs
- Version evolution
- State transitions
- Time domains
- Resource constraints
- Interrupted interactions
- Recovery behavior
- Concurrency
- Precision preservation
- Deterministic results
- Defensive authorization behavior
- Performance measurement

Use property-based, differential and model-based testing where useful.

Establish an OAIF Technology Compatibility Kit that independent
implementers can execute without depending on OAIF's own internal
implementation as the sole oracle.

Maintain a strict distinction between:

1. Structurally validated
2. Semantically validated
3. Reference implementation executed
4. Independent implementation verified
5. Native target interoperability verified
6. Physical hardware qualified
7. Independently approved

Never promote evidence automatically from one level to another.


## 19. REPOSITORY AND CI QUALITY

Review and improve:

- Architecture modularity
- Source-code organization
- Dependency boundaries
- API consistency
- Error handling
- Static analysis
- Type checking
- Code formatting
- Test maintainability
- Documentation accuracy
- Reproducible builds
- Dependency pinning
- SBOM generation
- Packaging
- Cross-platform CI
- Release artifact verification
- Evidence retention
- Requirement traceability

Support suitable Linux, Windows and macOS authoring environments.

Provide appropriate cross-compilation and target verification for
automotive embedded and HPC environments.

Keep verification dependencies separate from ordinary consumer
dependencies.

Do not change tests merely to conceal a failing implementation.


## 20. MASTER COMPLETION REGISTER

Maintain one machine-readable authoritative register for every:

- Requirement
- Research obligation
- Interface capability
- Technology target
- Binding
- Language SDK
- Review finding
- Verification activity
- Qualification obligation

Required fields:

ID
Title
Source
Requirement reference
Implementation location
Technology target
Implementation status
Integration status
Verification status
Qualification status
Evidence
Known limitations
Remaining dependencies
Acceptance criteria
Next action

Use precise implementation states:

NOT_IMPLEMENTED
PARTIALLY_IMPLEMENTED
IMPLEMENTED
INTEGRATED
SOFTWARE_VERIFIED
INDEPENDENTLY_VERIFIED

Track qualification separately.

Where genuinely unavoidable, record a specific external blocker:

EXTERNAL_SPECIFICATION_REQUIRED
LICENSING_AUTHORIZATION_REQUIRED
PHYSICAL_HARDWARE_REQUIRED
INDEPENDENT_ASSESSMENT_REQUIRED
OEM_OR_SUPPLIER_ACCESS_REQUIRED

An external blocker is not a successful implementation.


## 21. ACCEPTANCE GATES

Before marking any capability complete, prove that:

- Its requirement is documented.
- Its semantics are precisely specified.
- Its implementation exists.
- Its integration is established.
- Its normal behavior is verified.
- Its boundary and refusal behavior is verified.
- Its limitations are explicit.
- Its evidence is reproducible.
- Its dependencies and rights are documented.
- Its scope is accurately represented in the catalog.
- Its documentation matches the implementation.

All applicable criteria must be satisfied.

Do not inflate completion percentages by counting placeholder
implementations, generated files or repeated test cases.


## 22. FINAL COMPLETION DASHBOARD

Produce the following evidence-backed dashboard:

| Domain |
| Total applicable obligations |
| Implemented |
| Integrated |
| Software verified |
| Independently verified |
| Hardware qualified |
| External blockers |
| Remaining |

Cover at least:

- Core semantics
- Schema system
- Composition
- Compatibility
- Extension framework
- Automotive platforms
- Automotive networks
- Diagnostics
- Commercial vehicles
- Charging
- IoT
- Distributed middleware
- Cloud integration
- AI
- Robotics
- HPC
- Accelerators
- Native ABI
- Programming languages
- Engineering tooling
- Simulation
- Safety assurance
- Trust and privacy
- SDK distribution
- Repository quality

Derive all counts automatically from the authoritative register.


## 23. FINAL DELIVERABLES

Deliver:

1. Complete integrated OAIF source code.
2. Corrected and expanded specifications.
3. Complete controlled requirements baseline.
4. Updated machine-readable schemas.
5. Comprehensive binding registry.
6. Implemented technology integrations.
7. Usable language SDKs.
8. Interface generation and validation tooling.
9. Semantic compatibility analysis tooling.
10. Controlled extension framework.
11. OAIF Technology Compatibility Kit.
12. Independent interoperability test vectors.
13. Representative SDV integration examples.
14. Global OEM and supplier compatibility matrix.
15. Requirements-to-implementation traceability.
16. Detailed verification results.
17. Dependency and licensing information.
18. Release and qualification assessment.
19. Master issue and completion register.
20. Exact remaining external qualification plan.


## 24. FINAL INDEPENDENT REVIEW

After implementation, perform another complete repository review.

Examine every tracked file line by line.

Check consistency between:

- Requirements
- Architecture
- Specifications
- Schemas
- Code
- Bindings
- SDKs
- Tests
- CI
- Evidence
- Documentation
- Governance
- Release artifacts

Resolve every newly identified actionable defect.

Repeat this cycle until no actionable software implementation or
integration gap remains.

Do not authorize production release, external qualification,
normative adoption or consumer migration solely on the basis
of passing repository CI.


## 25. FINAL EXECUTION DIRECTIVE

BEGIN IMPLEMENTATION IMMEDIATELY.

Do not return only a plan.

Do not limit the implementation to the previous 103 technology targets.

Implement all legitimate, applicable and actionable software obligations.

Preserve a lightweight and understandable semantic core while providing
specialized capabilities through modular profiles, bindings, extensions
and SDKs.

Use proven existing standards wherever appropriate.

Do not reinvent established technologies unnecessarily.

OAIF must remain:

- Technology-independent
- Vendor-independent
- Runtime-independent
- Operating-system-independent
- Programming-language-independent
- Hardware-independent at the semantic level
- Extensible
- Deterministic
- Understandable
- Verifiable
- Economical to integrate
- Suitable for existing and future heterogeneous SDV architectures

The goal is not the largest possible repository.

The goal is the most coherent, useful, interoperable and defensible
open automotive interface framework achievable.

Continue engineering until every remaining software obligation has
been implemented and verified, or has a precisely documented,
genuine external blocker with its required resolution procedure.