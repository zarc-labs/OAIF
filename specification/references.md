# Research and standards register — candidate evaluation sources

These public entry points support the design rationale. No full-text licensed standard is reproduced and no conformance or legal clearance is asserted. Edition and license must be pinned in each admitted binding: a binding record whose `technology_version` names a concrete release (a version-bearing token) must carry a `rights` entry pinning the edition, an SPDX-shaped licence expression, where that licence was read and whether the claim is a declared expression or an unverified assertion, and the reference checker validates that expression's form mechanically. A record naming only a placeholder technology version may leave `rights` undeclared; the checker then reports `rights_pinned: NOT_PINNED` beside `licence_clearance: NOT_ASSESSED`. Neither field, and no value of either, is a rights clearance, a legal determination or permission to copy, and public visibility is not permission to copy.

The right to describe conformance is separate from the licence above and is not granted by it. The name OAIF, this specification and its schema identifiers carry no certification mark, and Apache-2.0 grants copyright and patent rights in the material, not permission to represent a product as conformant. Until a conformance program exists with published rules, an implementation MAY state only what it can evidence — which identifiers of the [core semantic contract](core.md) section 7 register it meets, against which artifact digest, and which it does not — and MUST NOT state or imply that it is certified, approved, registered or unqualifiedly "OAIF-conformant". No body has been designated to receive such a claim and no tool in this repository evaluates one. The gate register records independent review and rights clearance as `NOT_RUN` and `NOT_RECORDED`; `release_authorization` reads `GRANTED` there only since the owner decision of 2026-12-26 at `governance/owner-decisions-2026-12-26.md`, which authorises a tag that does not exist and supplies no evidence of review, clearance or conformance. A conformance claim asserts nothing against those values and changes none of them. A mark policy is an owner decision needing a named authority, a defined process, an appeal path and a rights review, and none of those exists here, so this paragraph limits what may be said today rather than establishing a program.

| Reference | Edition | Role |
| --- | --- | --- |
| [YAML 1.2.2](https://yaml.org/spec/1.2.2/) | 1.2.2 (url) | Human-readable format; OAIF constrains the feature set |
| [RFC 8259](https://www.rfc-editor.org/rfc/rfc8259) | RFC 8259 (url) | JSON syntax and numeric interoperability; an RFC number names one immutable text |
| [JSON Schema 2020-12](https://json-schema.org/draft/2020-12) | 2020-12 (url) | Structural validation; separate semantic checker |
| [RFC 8785](https://www.rfc-editor.org/rfc/rfc8785) | RFC 8785 (url) | Canonicalization comparison; not asserted as adopted |
| [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119), [RFC 8174](https://www.rfc-editor.org/rfc/rfc8174) | RFC 2119, RFC 8174 (url) | Requirement vocabulary |
| [IFEX](https://covesa.github.io/ifex/specification/) | NOT_VERIFIED | Technology-neutral exchange and composable models |
| [COVESA VSS](https://covesa.github.io/vehicle_signal_specification/) | NOT_VERIFIED | Vehicle signal taxonomy |
| [COVESA uServices](https://github.com/COVESA/uservices) | NOT_VERIFIED | Vehicle service descriptions |
| [AUTOSAR](https://www.autosar.org/standards/) | NOT_VERIFIED | Classic and Adaptive interoperability, E/E integration; a rolling portal, so an admitted binding must pin a release rather than this entry point |
| [Eclipse Automotive API Framework](https://projects.eclipse.org/projects/automotive.autoapiframework) | NOT_VERIFIED | Lean application model and generation workflow |
| [Eclipse S-CORE](https://eclipse.dev/score/) | NOT_VERIFIED | Modular candidate integration ecosystem |
| [Eclipse uProtocol](https://uprotocol.org/) | NOT_VERIFIED | Transport-independent communication |
| [OMG IDL](https://www.omg.org/spec/IDL/) / ISO/IEC 19516 | ISO/IEC 19516:2020, IDL 4.2 (catalogue 2026-12-20) | Language-neutral type/IDL mapping; the ISO adoption of OMG IDL is numbered 19516, edition 2020, and carries the 4.2 syntax |
| [OMG DDS](https://www.omg.org/spec/DDS/) | NOT_VERIFIED | Data-centric QoS and offered/requested matching |
| [OMG DDS-XTypes](https://www.omg.org/spec/DDS-XTypes/) | NOT_VERIFIED | Type evolution, assignability and representation-specific mapping |
| [Protobuf language guide](https://protobuf.dev/programming-guides/proto3/) | proto3 (url) | Field numbering, presence and schema evolution |
| [ROS 2 actions](https://design.ros2.org/articles/actions.html) | NOT_VERIFIED | Long-running request, feedback and cancellation |
| [OPC UA Companion Specifications](https://opcfoundation.org/about/opc-technologies/opc-ua/ua-companion-specifications/) | NOT_VERIFIED | Reusable semantic information models; each companion specification is its own edition |
| [ASAM](https://www.asam.net/standards/) | NOT_VERIFIED | Diagnostics, engineering, measurement and simulation; a standards portal, not one document |
| [OpenAPI](https://spec.openapis.org/oas/) / [AsyncAPI](https://www.asyncapi.com/docs/) | NOT_VERIFIED | HTTP and event interface export |
| [Protobuf](https://protobuf.dev/) / [Buf](https://buf.build/docs/breaking/) | NOT_VERIFIED | Schema and change checking |
| [Smithy](https://smithy.io/2.0/spec/index.html) / [TypeSpec](https://typespec.io/docs/) | 2.0 (url) | Semantic validation and emitter architecture; the edition named is Smithy's |
| [W3C WoT Thing Description](https://www.w3.org/TR/wot-thing-description11/) | NOT_VERIFIED | Small interaction vocabulary and self-description |
| [JASPAR Yoriito](https://yoriito.dev/) | NOT_VERIFIED | Japanese vehicle API compatibility evaluation |
| [Android Automotive](https://source.android.com/docs/automotive) | NOT_VERIFIED | VHAL, AIDL and vehicle services mapping |
| [SOAFEE](https://www.soafee.io/) | NOT_VERIFIED | Cloud-native automotive deployment principles |
| [ONNX IR](https://onnx.ai/onnx/repo-docs/IR.html) | NOT_VERIFIED | Tensor shape/type and model contract semantics |
| [SYCL](https://registry.khronos.org/SYCL/) | NOT_VERIFIED | Heterogeneous compute |
| [Arrow](https://arrow.apache.org/docs/format/Columnar.html) / [DLPack](https://dmlc.github.io/dlpack/latest/) | NOT_VERIFIED | In-memory columnar and tensor interchange |
| [CloudEvents](https://cloudevents.io/) | NOT_VERIFIED | Event context metadata |
| [WIT component model](https://component-model.bytecodealliance.org/) | NOT_VERIFIED | Portable typed component interfaces |
| [FMI 3](https://fmi-standard.org/docs/3.0/) | 3.0 (url) | Simulation and scheduled execution |
| [MCP](https://modelcontextprotocol.io/) | NOT_VERIFIED | Typed agent tooling, hints not security |
| [NIST SP 800-207](https://csrc.nist.gov/pubs/sp/800/207/final) | 800-207 (url) | Zero trust principles |
| [NIST AI RMF](https://www.nist.gov/itl/ai-risk-management-framework) | NOT_VERIFIED | AI risk management |
| [OMG ReqIF](https://www.omg.org/reqif/) | NOT_VERIFIED | Cross-organization requirements exchange |
| [Backstage catalog](https://backstage.io/docs/features/software-catalog/) / [Pact](https://docs.pact.io/) | NOT_VERIFIED | Discovery and provider/consumer verification workflow |
| [ISO 9241-210](https://www.iso.org/standard/77520.html) | ISO 9241-210:2019 (catalogue 2026-12-20) | Human-centered design; part 210 of the 9241 series, edition 2019 |
| ISO/IEC/IEEE 42010 | ISO/IEC/IEEE 42010:2022, 2nd ed. (catalogue 2026-12-20) | Architecture description: stakeholders, concerns, viewpoints, views and correspondences, as used by [the architecture description](architecture.md) 'Viewpoints and correspondences'. No entry-point URL is cited because none was fetched; the edition is read from the ISO/IEC JTC 1 catalogue listing |
| ISO 26262 | NOT_VERIFIED | Road vehicles functional safety. A multi-part series cited here as a series: no part, edition or clause is asserted, because the licensed text is not in this repository |
| ISO 21448 | NOT_VERIFIED | Road vehicles, safety of the intended functionality. Title read from a public listing on 2026-12-20; part and edition not verified |
| ISO/SAE 21434 | NOT_VERIFIED | Road vehicles, cybersecurity engineering. Cited without a part or edition; not verified |
| ISO 24089 | NOT_VERIFIED | Road vehicles, software update engineering. Not verified |
| ISO/PAS 8800 | NOT_VERIFIED | Road vehicles, safety and artificial intelligence. A publicly available specification, not an International Standard; title read from a public listing on 2026-12-20, edition not verified |

**How the edition field is earned, stated rather than assumed.** Two provenances are accepted and no
third is. `(url)` means the edition is readable from an entry point the row cites, and
`tests/test_architecture_inventory.py::test_every_reference_entry_carries_a_supported_edition`
checks that mechanically by requiring every version-bearing token of the edition to appear in one
of the entry points the row cites.
`(catalogue YYYY-MM-DD)` means the edition was read from a public standards catalogue on the named
date; the date is part of the claim, so a reader knows how old the verification is. Everywhere
else the cell reads `NOT_VERIFIED`, which is a finding and not a placeholder: a rolling portal such
as AUTOSAR or ASAM names no edition at all, and inventing one would be worse than admitting the gap.

No licensed standard's text was read in producing this register, and no clause-level citation
appears in it. That is a stated limit, not an oversight: `tests/test_architecture_inventory.py`
refuses a clause citation in this file precisely because a clause cannot be checked from here.
Two defects were reported against this file by the 2026-12-20 reviews — an ASPICE entry cited as
"version 3.1" without its part, and a 6.4.4/6.4.5 range attributed to the wrong part of ISO 26262.
Neither string is present: no revision of this file in this repository's history contains "ASPICE",
and "6.4.4" appears nowhere in the tree. They are recorded here as unfounded rather than corrected,
because correcting a citation that is absent would invent one. No ASPICE entry has been added, for
the same reason: its title, part and edition could not be verified from this host.

None of the entry-point URLs above was fetched while producing this revision, because this host
could not reach them, so no claim is made here that any of them resolves. Reachability is a
separate question from accuracy, and neither is asserted by the presence of a link.

European, American, Japanese, Chinese, Korean, Indian and other regional catalogs, suppliers and regulatory ecosystems are in future mapping evaluation scope. Do not infer access to nonpublic OEM interfaces. External standards provide complementary layers, not a mandate to incorporate dozens of dependencies.

The binding register adds publisher entry points for the specific global and regional evaluation targets; see [global binding catalog](../bindings/catalog.json). The executable slice references are pinned by the candidate profile specification, not qualified native-stack or vendor versions.
