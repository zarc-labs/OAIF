# OAIF — Open Automotive Interface Framework

**Frozen clean-sheet design candidate · Review only**

Candidate release version: [VERSION](VERSION).

[Controlled baseline and remaining qualification](governance/design-freeze.md).

> **As easy to understand as a datasheet, as easy to edit as a configuration file,
> as precise as an engineering standard, and as portable as an open interface.**

**Simple by default. Powerful when needed. Extensible by design. Independent forever.**

OAIF is an automotive-first, open semantic interface framework for intelligent cyber-physical systems. A customer, OEM, supplier, architect, developer, test engineer or AI tool should be able to work with the same contract without needing the same engineering tools or runtime.

**Specify · Validate · Bind · Freeze · Evolve**

Each verb maps to a command or record that exists in this tree: `validate` and `normalize` (semantic authoring checks), `binding-catalog`, `wire-plan`, `model-plan` and `native-plan` (binding review records), `baseline-verify` (the freeze manifest), and `compare`, `offer`, `requirement` and `match` (evolution review). The tool deliberately does not advertise discovery or connection: the candidate defines binding review records, not a discovery wire protocol or automatic runtime deployment tool (see [Interoperability](specification/interoperability.md)). Its own output states the same boundary: `card` prints `Review only. Runtime qualification not assessed.`, and `binding-catalog` reports `qualification: NOT_ASSESSED_BY_REFERENCE_TOOL` with `completion: BLOCKED`.

```json
{
  "format": "oaif/4.0.0",
  "identity": "org.example.cabin_temperature",
  "revision": "1.0.0",
  "purpose": "Reports the current cabin temperature.",
  "types": {
    "Temperature": {
      "form": "number",
      "representation": "rational",
      "bounds": [
        "-40",
        "85"
      ],
      "unit": "Cel"
    }
  },
  "interactions": {
    "temperature": {
      "interaction": "observation",
      "availability": "required",
      "purpose": "Current cabin temperature.",
      "value": "Temperature"
    }
  }
}
```

Save this declaration as `cabin-temperature.json` and validate it with the independent normative checker:

```sh
python collection/dialect4/cli.py validate cabin-temperature.json
python -m oaif validate cabin-temperature.json
```

The normative record grammar and its canonical schema identity are defined in [the 4.0 authoring schema](collection/dialect4/schema.json). `schemas/interface.schema.json` remains the compatibility grammar at its previously published identity; it declares the distinct `oaif/3.0.0` token. The normative schema has its own new identity, so neither the legacy schema URI nor its bytes are silently reassigned. The root `python -m oaif validate` routes the normative format to the 4.0 checker and prints canonical JSON. Compatibility examples retain their own format and inspection output. A failed normative check never retries with the compatibility grammar.

The normative authoring dialect uses JSON. The root validator also accepts the controlled YAML subset through its bounded input reader. Both representations must pass the same normative model. The goal is a single semantic model;
optional standards-based bindings; no mandatory runtime, middleware, OS, programming language, cloud, AI, or commercial tool. Specialized requirements are additive profiles, not new languages. Existing or future data formats can be pinned explicitly; unfamiliar mandatory semantics never pass silently. Compose independent contracts rather than creating one monolithic interface.

## Start here

| Read | Purpose |
| --- | --- |
| [Vision and architecture](specification/architecture.md) | Scope, stakeholders, project boundaries, profiles and adaptation |
| [Core contract](specification/core.md) | Authoring grammar, identity, types, interaction semantics and normalization |
| [Review values](specification/review-values.md) | Portable, exact semantic test-value representation |
| [Profiles](specification/profiles.md) | Required facets and specialized behavior |
| [Interoperability](specification/interoperability.md) | Binding, discovery, compatibility, third-party standards and limitations |
| [Global binding program](bindings/README.md) | 120 technology targets, 73 executable reference slices, qualification and completion gate |
| [Existing and future technology coverage](specification/future-interoperability.md) | Crosswalk, extensibility, composition and qualification boundaries |
| [Assurance](specification/assurance.md) | Timing, safety, zero trust, AI, privacy, lifecycle, evidence |
| [Engineering guide](specification/engineering-guide.md) | Customer/supplier workflows, CLI, examples, acceptance and UX |
| [Requirements and trace](specification/requirements.md) | Scope and verification obligations |
| [Standards research](specification/references.md) | Existing approaches, applicability and licensing boundaries |
| [Governance](governance/README.md) | Approval, release, ownership and adoption gates |
| [Contract-only scope](governance/contract-only-scope.md) | What the portable lane is, the repository disposition table, and the standalone `python collection/dialect4/check_contracts.py` check |
| [Terminology](specification/interoperability.md#terminology) | The corpus's terms of art, defined as this repository uses them |

## Use locally

Python 3.12 for authoring. No OAIF runtime dependency is imposed on a consumer. The Python
tool is an authoring/reference checker, not a production runtime.

```sh
python -m venv .venv
# activate the environment using your platform's shell
python -m pip install -r requirements.txt
python -m oaif validate examples/temperature.yaml
python -m oaif normalize examples/temperature.yaml
python -m oaif card examples/temperature.yaml
python -m oaif value examples/temperature.yaml examples/values/temperature.json
python -m oaif compare examples/temperature.yaml examples/temperature.yaml
python -m oaif inspect examples/external_observation.yaml
python -m oaif composition examples/compositions/mixed_system.json examples/embedded_speed.yaml examples/ai_perception.yaml examples/fleet_events.yaml examples/external_observation.yaml
python -m oaif binding-catalog
python -m oaif baseline-verify
python -m oaif wire-plan examples/bindings/observation.yaml count protobuf_u32
python -m oaif binding-catalog --remaining
python -m oaif qualification-template CAN-FD > qualification.json
python -m oaif payload-pack examples/temperature.yaml examples/values/temperature.json > payload.json
python -m oaif payload-unpack examples/temperature.yaml payload.json
```

The commands above are a working sample, not the inventory. The complete list of `python -m oaif`
subcommands, with what each one proves and what it refuses, is maintained in the
[engineering guide](specification/engineering-guide.md), and `tests/test_cli_surface.py` fails when that
list and the argument parser disagree, so a command cannot be added without documenting it.

The full test suite needs more than `requirements.txt`: it fails rather than skips when a
prerequisite is missing. The one exception is the native header legs: the four CI-exported header
roots (`OAIF_ORT_INCLUDE`, `OAIF_ORT_LIB`, `OAIF_ARROW_INCLUDE`, `OAIF_FMI_INCLUDE`) are inputs
the consolidated CI job downloads, verifies and exports, so off-CI those legs skip with a recorded
reason naming the missing variable and the workflow step that produces it, rather than failing as
if a slice were broken. The skip is visible in the suite output and counted as a skip, never a
silent pass; in CI the variables are exported and the legs run.
The suite also runs against the repository as committed: the freeze inventory in
`governance/baseline-4.0.0.json` is compared with the tracked file list and with the bytes on disk, so
a dirty working tree, or a source export without Git history, fails those checks deliberately rather
than accidentally. Regenerating that inventory after an intended change is described in
[CONTRIBUTING.md](CONTRIBUTING.md). The expanded verification suite additionally requires Node.js 22 or
later (the `tests/peers/observation.mjs` peer uses the global `WebSocket`), a C compiler, the
HDF5 serial development library, an Open MPI runtime and the test-only native SDKs described
in the [binding program](bindings/README.md). Install them the way the consolidated CI job
does — that workflow is the reference procedure, and a wheelhouse can be used offline for the
Python part:

```sh
python -m pip install -r requirements-verification.txt   # pinned versions, no hashes
# Debian/Ubuntu native prerequisites (distribution-default versions)
sudo apt-get install -y --no-install-recommends build-essential libhdf5-dev openmpi-bin libopenmpi-dev
# Fetch and verify the same pinned upstream headers the CI job downloads -- the
# "Acquire pinned ONNX Runtime SDK test inputs" and "Acquire pinned Arrow C and FMI 3 test
# headers" steps of .github/workflows/verify.yml -- then source the export lines it prints
# (OAIF_ORT_INCLUDE, OAIF_ORT_LIB, OAIF_ARROW_INCLUDE, OAIF_FMI_INCLUDE). The cache directory
# defaults to the system temp directory; --root DIR picks another. Without these exports the
# native header legs skip with the reason above; with them they execute.
python tools/native_headers.py
python -m unittest discover -s tests -v
```

See [examples](examples/README.md) and [machine-readable schemas](schemas/README.md). JSON Schema checks document structure; the separate semantic checker checks references, bounds, profile completeness and selected cross-field invariants. The review-value checker verifies sample values against candidate types; this does **not** prove runtime payload, protocol, hardware, real-time, security or system conformance. See [verification boundary](governance/verification.md) for what the consolidated CI job does and does not establish.

## Ecosystem

```text
Customer / OEM / supplier / architect / engineer / AI
                      |
      ZARC-Studio or any authoring tool
                      |
         OAIF semantic contract & evidence
          /           |             \
      ZARC       independent       simulators /
   implementation implementations    cloud / tools
```

OAIF describes public contracts; ZARC is a candidate reference runtime and engineering implementation; ZARC-Studio is a candidate visual engineering and simulation environment. Existing product contract authority is not transferred by this candidate.

## Status and scope

The binding catalog derives 73 executable reference slices across 120 technology targets, split
15 wire, 8 restricted model and 50 native API/ABI. They are deliberately narrow and are tested as
reference slices, not complete native protocol conformance, and 0 entries are fully qualified: all
120 targets remain in the qualification backlog. See the [global catalog](bindings/catalog.json)
and the derived current snapshot in the [verification boundary](governance/verification.md).

This is a proposed OAIF baseline for the candidate release recorded in `VERSION`, developed as a fresh design. It does not provide historical API support, migration shims or old release artifacts. Past tags remain intact until the mandatory release and Automotive SPICE assessment gates pass and historical refs and release assets have been backed up. The owner intends one stable release tag, with no history rewrite or silent product pin change. Publication, external licensing clearance, independent review, interoperability qualification, product acceptance, safety certification and production readiness are **not established**. Two governance decisions have been recorded: normative admission of the candidate's specification set, by owner decision on 2026-12-24 at `governance/adr/normative-admission-2026-12-24.md`, which admits text and not a release; and release authorization, by owner decision on 2026-12-26 at `governance/owner-decisions-2026-12-26.md`, which reverses the no-tag clause of the owner's decision of 2026-12-23, authorises a `v4.0.0` tag that has not been created, and supplies no review, rights clearance, qualification or consumer-cutover authority. See [release gates](governance/release-gates.json).

Eligible original new material is proposed under Apache-2.0; see [LICENSE](LICENSE). External material is referenced, not incorporated by implication.
