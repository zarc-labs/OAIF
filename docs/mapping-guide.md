# Technology mapping guide

How to read the mapping material in this repository, what each artifact in it asserts, and what none of them
assert. The target list below is derived from `bindings/catalog.json` rather than from a remembered count, and
the commands to re-derive it are at the end.

## First, the distinction the whole guide rests on

This repository contains **declarations** and **generated representations**. It contains no production
realization of any mapping.

| | Present | Absent |
| --- | --- | --- |
| A declarative record that a target can represent a contract | `bindings/catalog.json` (120 entries), `schemas/binding.schema.json`, examples/bindings/ | — |
| Machine-generated type definitions in 13 syntaxes | External demonstration export from `oaif/sdk.py` | a tracked or published SDK |
| A narrow executable exercise on this host | 73 entries in state `EXECUTABLE_SLICE` | — |
| An implementation of the target technology | — | none; `oaif/wire.py` builds bytes with no socket |
| A native integration, transport or driver | — | none; every CAN probe connects `interface="virtual"` |
| Evidence from a second, independent implementation | — | none; `DEVICE_EXERCISED` appears 0 times in the catalog |

`governance/contract-only-scope.md:11` draws the line in the disposition table itself: OAIF's responsibility is
"Declarative mapping and portable example vectors", the external party's is "Native integration and
platform-specific transport". `governance/contract-only-scope.md:23` retains bindings/ as a "Declarative
mapping inventory" and directs the reader to "retain without implying implementation qualification".

So a mapping record here is a claim about **authorship**: someone wrote down how a target would represent this
meaning, and this host exercised a narrow slice of it. It is not a claim that the target has been made to work.

## The two mapping surfaces

They are different objects with different evidence expectations, and readers conflate them.

**bindings/ — the target-facing mapping register.** 120 technology targets, declarative only, grouped by
`layer` and classified by `exercise_kind`. Read `bindings/README.md` for the program and
`bindings/catalog.json` for the rows.

**Language-facing representation demonstrations.** Generate 13 external trees with
`python -m oaif.sdk build --out PATH`, where PATH is a fresh directory outside this checkout.
Read the exported manifests, never the emitted source as authored content.

### The 13 representation targets

Derived from the `slug` and `language` fields of the demonstration manifests:

| Slug | Language | Mapping rows | `EXACT` | `LOSSY` | Refusals |
| --- | --- | --- | --- | --- | --- |
| `C` | C | 13 | 10 | 3 | 0 |
| `C_PLUS` | C++ | 13 | 10 | 3 | 0 |
| `C_SHARP` | C# | 13 | 9 | 4 | 0 |
| `GO` | Go | 13 | 9 | 4 | 0 |
| `JAVA` | Java | 13 | 8 | 5 | 0 |
| `JAVASCRIPT` | JavaScript | 13 | 5 | 8 | 0 |
| `KOTLIN` | Kotlin | 13 | 9 | 4 | 0 |
| `PYTHON` | Python | 13 | 9 | 4 | 0 |
| `RUST` | Rust | 13 | 10 | 3 | 0 |
| `SWIFT` | Swift | 13 | 9 | 4 | 0 |
| `TYPESCRIPT` | TypeScript | 13 | 7 | 6 | 0 |
| `WEBASSEMBLY` | WebAssembly | 4 | 1 | 3 | 9 |
| `WIT_WASI` | WIT/WASI | 13 | 9 | 4 | 0 |

160 mapping rows in total: 105 `EXACT`, 55 `LOSSY`, with 55 separate loss disclosures. WebAssembly is the
narrow case — four mappings and nine refusals where every other target carries thirteen. All 13 declare
`declared_constructs: 13` and all 13 name `examples/structured_data.yaml` / `org.example.structured_data` as
their contract (`oaif/sdk.py:54`), which is why breadth here measures syntaxes, not contracts: 0 of the 13
manifests reference the interface collection.

## Reading a binding catalog entry

Each of the 120 entries carries the same eleven-plus fields. Their meanings, and the traps:

| Field | Meaning | Trap |
| --- | --- | --- |
| `state` | `EXECUTABLE_SLICE` (73) or `PLANNED_NOT_TESTED` (47) | A slice label "is not a test result or full protocol conformance" (`bindings/README.md`) |
| `exercise_kind` | `WIRE` (15), `MODEL` (8), `NATIVE` (50), or absent (47) | Absent means no exercise exists, not that no exercise was needed |
| `evidence_basis` | `HOST_BINDING_ONLY` (70), `NO_SLICE_RECORDED` (47), `ABSENCE_REFUTED` (3) | `HOST_BINDING_ONLY` is self-referential by name — this repository's own code |
| `qualification_state` | `NOT_ASSESSED_BY_REFERENCE_TOOL` for **all 120** | The reference tool is not an assessor of its own mappings |
| `profile` / `scope` | the one narrow thing implemented | Every wire profile carries "exactly one read-only uint32 property or event" |
| `qualification` | the prose stating what would have to happen | A written plan is not progress against it |
| `regions` | research scope | `catalog.json`'s own `scope` field: "Regions are research scope, not market or regulatory claims" |

`oaif/catalog.py:22` fixes the four permitted `evidence_basis` values, and `DEVICE_EXERCISED` — the fifth
possible claim, defined there and the sole member of `DEVICE_BASES` at `:26` — is used by no row.

### The distribution

Layer totals, measured from the same file (entries / slices / planned, and the `exercise_kind` split):

| Layer | Entries | Slices | Planned | WIRE | MODEL | NATIVE | none |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `automotive_model` | 27 | 2 | 25 | 0 | 1 | 1 | 25 |
| `data` | 13 | 13 | 0 | 6 | 2 | 5 | 0 |
| `vehicle_network` | 11 | 9 | 2 | 1 | 1 | 7 | 2 |
| `ai_hpc` | 8 | 5 | 3 | 0 | 0 | 5 | 3 |
| `industrial` | 6 | 6 | 0 | 1 | 0 | 5 | 0 |
| `vehicle_data` | 6 | 2 | 4 | 0 | 1 | 1 | 4 |
| `application` | 5 | 5 | 0 | 3 | 0 | 2 | 0 |
| `component` | 5 | 2 | 3 | 0 | 1 | 1 | 3 |
| `diagnostic` | 5 | 3 | 2 | 0 | 0 | 3 | 2 |
| `distributed` | 5 | 5 | 0 | 2 | 0 | 3 | 0 |
| `iot` | 5 | 3 | 2 | 0 | 1 | 2 | 2 |
| `v2x` | 5 | 2 | 3 | 0 | 0 | 2 | 3 |
| `charging` | 4 | 1 | 3 | 0 | 0 | 1 | 3 |
| `event` | 4 | 4 | 0 | 2 | 1 | 1 | 0 |
| `measurement` | 3 | 3 | 0 | 0 | 0 | 3 | 0 |
| `simulation` | 3 | 3 | 0 | 0 | 0 | 3 | 0 |
| `agent` | 2 | 2 | 0 | 0 | 0 | 2 | 0 |
| `engineering` | 1 | 1 | 0 | 0 | 0 | 1 | 0 |
| `robotics` | 1 | 1 | 0 | 0 | 0 | 1 | 0 |
| `timing` | 1 | 1 | 0 | 0 | 0 | 1 | 0 |
| **Total** | **120** | **73** | **47** | **15** | **8** | **50** | **47** |

The shape is the finding: coverage concentrates where a format is a document a Python host can read (`data`, 13
of 13 sliced) and thins where it is a device, a bus or a vendor stack (`automotive_model`, 2 of 27). The catalog
declares itself "open-ended, not exhaustive".

## Reading a generated representation

Each exported `<TARGET>/manifest.json` has the same structure, and four fields do the honesty work.

**`contract`** — the format token, source path, id and SHA-256 of what was projected. One illustrative example,
not the collection.

**`mappings[]`** — one row per declared construct, each with `construct`, `declared_by`, `target`,
`disposition` and `disclosed_loss`. `EXACT` means the target expresses the construct's meaning without narrowing
it. `LOSSY` means it does not, and the `disclosed_loss` text says how. The C tree is a worked example of what
"the target exists but is not the same promise" looks like:

- `map` → a counted array of key/value pairs: "the declared key byte bound and the item ceiling are checks, not
  type properties."
- `rational` → `oaif_rational {int64_t numerator; int64_t denominator;}`: "the declared pair is carried exactly,
  but a numerator or denominator outside int64 range is refused rather than widened."
- `sequence` → a counted array: "max_items is a bound the emitted check applies; the type itself is an unbounded
  pointer."

**`losses[]`** — the same narrowing written out separately, one entry per lossy mapping, so a reader scoring only
`EXACT` counts cannot miss what was given up.

**`not_expressed[]`** — four limbs every tree names: `profiles`, `facets`, `extensions`, `description`. These are
not omissions to file bugs against. The stated reasons are structural: a profile "is a declaration about
deployment, not about a value type, so no target-language declaration holds it", and facet fields "rule timing,
delivery, resource and trust obligations over a declaration. No language type expresses them, so the SDK states
the declared bounds it can carry and leaves the rest to the checker."

**`toolchain`** — `status: "GENERATED_NOT_COMPILED"` and `measured_on_this_host: false` in all 13, with the
generator's rule recorded beside them: "the generator states no build fact: a build claim needs the toolchain to
have run".

**`round_trip`** — the carrier (`canonical oaif/3.0.0 review value bytes` in all 13 committed manifests,
because `oaif/sdk.py:49` builds the string from `INTERFACE_GRAMMAR_IDENTITY` and `oaif/__init__.py:54`
sets that constant to `3.0.0`), its octet count and SHA-256, and
`examples/values/structured.json` as the source. This is the strongest claim any tree makes, and note what it is
a claim about: one 209-byte payload of canonical review-value bytes, on this host, in the generator's own terms.
It is evidence about the `oaif/3.0.0` interface grammar, not about `oaif/4.0.0`; a green
`.github/workflows/verify-sdk-compile.yml` run therefore does not show 4.0.0 conformance, and the wording of
that workflow's header is recorded as an open correction rather than as a second authority here.

## Equivalence: what may and may not be said

**Where a target cannot express the original semantics, equivalence is not claimed.** The mechanism is the
`disposition` field plus `disclosed_loss` plus `not_expressed[]`: a narrowing is recorded as a narrowing, and a
construct the target has no home for is listed as not expressed rather than silently approximated. The catalog's
wire-slice table adds the same refusal per target — `protobuf_u32` is marked "not a protoc or generated SDK
check", `can_payload_u32_le` "no DBC importer, actual frame, network ID, bus or timing".

Three further refusals are already recorded in the normative text and a mapping guide must not quietly restore
what they deny:

1. **A projection is not a toolchain qualification.** For the eight restricted model targets, the published
   native schema and compiler tools are not run, and `governance/verification.md:1186-1187` -- the pointer,
   re-derived on 2026-12-23 as `:1004-1005`, then `:1085-1086`, then `:1087-1088`, then `:1091-1092`, then `:1093-1094` after the two green verdicts of the surface fold were ledgered above it, and again on 2026-12-24 as `:1104-1105` when the citation fold put two more verdict rows above it, then a third time the same day as `:1106-1107` when the fold ledgering that citation's own two red verdicts put two more above it, and a fourth time as `:1108-1109` when the fold ledgering that repair's two green verdicts put two more above it, while this pointer held `:1108-1109` from `e0b4fb5` and did not follow the marker through its readings `1115` at `b0ca836`, `1122` at `cb71ff0` and `03167fa` and `1124` from `93fd556`; its next value `:1123-1124` was taken at `dac6a51`, which is where the pointer stopped lagging, its next `:1135-1136` at `56aeb9b` when the two red verdict rows of that fold went in, its next `:1137-1138` at `834543d` when the two red verdict rows of that fold went in, then `:1139-1140` at the fold that ledgered the green pair at `c122cbe`, which put two rows above the clause, then `:1141-1142` at the fold ledgering the green pair at `61ced54`, which put two more, and its `:1143-1144` at the fold ledgering the green pair at `e5e5eeb`, which put two more, then `:1180-1181` at the fold ledgering the green pair at `9cc97965`, which put eight more above the clause than that revision reads: `git show 9cc97965:governance/verification.md | grep -n -m1 'unmet for all eight'` returns 1173 there, six of the eight arrived with the record-truth fold's prose at `4ea4688d` and two are that fold's verdict rows -- then `:1182-1183` at the fold ledgering the green pair at `4fb9b6b0`, which put two more rows above the clause, and its current value `:1186-1187` at the fold that landed the strict ledger reader on 2026-12-25, which put four prose lines above it (`grep -n -m1 'unmet for all eight'` returns 1187 in the tree this fold carries, where the same command returned 1183 at `f001e02` and 1181 at `bb3a8afe`) -- 17 values in all, enumerated as the token `governance/verification.md:N-M` on this very line across the transitions of `git rev-list --first-parent 91e36ce..HEAD`, read as the first path-prefixed token of this bullet per revision: 15 over the committed tree at `f001e02` and 16 with this fold's value added, measured on 2026-12-25 by that same walk over that same range. And a dated correction to the enumeration, because the instrument does not return one value this line names: `:1141-1142` stands in the chain prose, but no revision in the walked range carries it as the bullet's token -- the whole-file `-m1` form of the walk and the bullet-anchored form agree on fifteen -- so the chain as written names seventeen steps where the measurement yields sixteen, which is the drift this line already concedes about its own count, now attributed to a specific value rather than left unexplained. A dated correction belongs here rather than a smoothed number -- the fold above this one stated that instrument as reading "13 at the fold above this one and 14 here", and the same walk over its own tip returns 13 including `:1143-1144`, so its 14 counted one value this instrument does not and nothing in this lineage can say which; the count is kept because the drift it measures is real, not because the arithmetic has been reproduced across folds, which supersedes the wording this line carried until 2026-12-24: it listed `:1114-1115`, `:1121-1122` and `:1133-1134` as readings of the pointer, and measured across that range those are the marker's own lines at those revisions, values this pointer never held on `main` -- `git show HEAD:governance/verification.md | grep -n -m1 'unmet for all eight'` returned `1138` in the tree two folds back, `1142` in the tree the fold above that one carried, and `1144` in the tree that fold carries -- `grep -n -m1 'unmet for all eight'` returns 1181 in the tree this fold carries -- not the `1124` that `03167fa` reads, nor the `1134` that `85f69e3` holds, nor the `1136` that `7c46b9b` holds, nor the `1140` that `61ced54` holds, with `-m1` because this register now quotes the marker a second time in its own pointer section, which is why the chain is kept as a chain rather than as a number -- records the acceptance
   clause as "unmet for all eight, and they stay restricted", because `oaif/models.py` checking its own
   projection is exactly why the register asks for an external one.
2. **Soundness plus completeness-within-declared-caps is not language equality.** The engineering-identifier
   increment states its result that way, "with the narrowing disclosed rather than claimed as language equality",
   and leaves the agreed upper bounds for the unbounded source formats as `OPEN` owner decisions rather than
   inventing them (`collection/README.md:94`).
3. **A declared representation profile is not compatibility with the standard it resembles.**
   `specification/core.md:26` on the canonical JSON rules: "This is a declared OAIF representation profile, not a
   claim of RFC 8785 compatibility." The same discipline applies to every mapping row above.

`governance/contract-only-scope.md:28` and `governance/verification.md` add the standing reason no mapping claim
in this tree can close on its own: the checker is authored by the same project it exercises, and 475 of the 476
register rows are `NOT_RUN` for qualification.

## Commands that re-derive this page

```sh
python - <<'PY'
import json, collections
d = json.load(open('bindings/catalog.json', encoding='utf-8'))
e = d['entries']
print('entries', len(e))
print('state', collections.Counter(x['state'] for x in e))
print('kind', collections.Counter(x.get('exercise_kind') for x in e))
print('basis', collections.Counter(x['evidence_basis'] for x in e))
print('qstate', collections.Counter(x['qualification_state'] for x in e))
PY
# Set OAIF_SDK_OUT to your fresh external export directory first.
python - <<'PY'
import json, glob, os, collections
tot = collections.Counter(); n = 0
for p in sorted(glob.glob(os.path.join(os.environ['OAIF_SDK_OUT'], '*/manifest.json'))):
    d = json.load(open(p, encoding='utf-8')); n += 1
    for m in d['mappings']: tot[m['disposition']] += 1
    print(d['slug'], d['language'], len(d['mappings']),
          d['toolchain']['status'], d['contract']['source'], len(d['not_expressed']))
print('trees', n, 'dispositions', dict(tot))
PY
grep -n "SOURCE_CONTRACT" oaif/sdk.py
grep -c "collection-4.0.0" bindings/README.md
```

Measured at commit `b2e702d79866ad94709fb7c55e52c2c57d22b25c`. `sdk/**` is generated: if a manifest disagrees
with this page, re-run the generator before editing either.

## Related

- [`../bindings/README.md`](../bindings/README.md) — the binding program and its per-profile scope table.
- [`examples-guide.md`](examples-guide.md) — which fixtures are normative and which are illustrative.
- [`known-limitations.md`](known-limitations.md) — §4 and §5 for the qualification and generation gaps.
- [`non-goals.md`](non-goals.md) — why no realization exists here, and who owns one.
- [`glossary.md`](glossary.md) — *technology mapping*, *realization*, *slice*, *peer*.
