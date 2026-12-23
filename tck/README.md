# The Technology Compatibility Kit

One case per conformance activity in `governance/missions/oaif-3.0.0-global-sdv-mission.md`
section 18, with the fixtures each case needs. `oaif/tck.py` executes them; nothing outside this
repository does. Every figure below was measured on 2026-12-23 at `5a19804c0a21ad330c5efc946483e2e3e772bb08`
and carries the command that reproduces it.

## What is here

| Path | Population | Command |
| --- | --- | --- |
| `kit.json` | the kit manifest: `format` `oaif.tck.kit/4.0.0`, `id` `org.oaif.tck`, 20 activities, 20 cases, 7 ladder rungs | `python -c "import json;d=json.load(open('tck/kit.json',encoding='utf-8'));print(len(d['activities']),len(d['cases']),len(d['ladder']))"` |
| `cases/` | 20 case definitions, one per activity | `ls tck/cases \| wc -l` |
| `fixtures/` | 20 case-scoped directories, each holding exactly a `pass/` and a `refusal/` pair, carrying 48 fixture files between them — two in 13 cases, three in 6, four in 1 | `find tck/fixtures -type f \| wc -l`; `python -c "import pathlib,collections;print(collections.Counter(len([f for f in d.rglob('*') if f.is_file()]) for d in pathlib.Path('tck/fixtures').iterdir() if d.is_dir()))"` |
| whole tree | 69 tracked files | `git ls-files tck \| wc -l` |

## Which base each path uses, and why it reads oddly

`kit.json` carries two path bases in one document, and mixing them is the fastest way to conclude
that the kit is broken.

- **`cases[].path` is relative to `tck/`.** From the repository root all 20 look missing and all 20
  resolve under `tck/`:
  `python -c "import json,os;d=json.load(open('tck/kit.json',encoding='utf-8'));print(sum(1 for c in d['cases'] if not os.path.isfile(c['path'])),sum(1 for c in d['cases'] if os.path.isfile(os.path.join('tck',c['path'])))"`
  → `20 20`. `oaif/tck.py` joins them to the kit's own directory, so the runner is right and a
  hand-written `open(c['path'])` from the root is wrong.
- **`activity_source` is relative to the repository root.** It reads
  `governance/missions/oaif-3.0.0-global-sdv-mission.md section 18`, which exists at that base.

A reader who needs one base should resolve case paths against `tck/` and everything else against
the root; this file exists so the two bases are stated rather than inferred.

## Running it

```
python -m oaif.tck verify                       # kit digest, case count and fixture pairing
python -m oaif.tck run                          # execute every case (the default subcommand)
python -m oaif.tck case TCK-BOUNDARY_CONDITIONS # execute one case by its TCK-<slug> id
```

`verify` answers `status CONSISTENT`, `cases_found 20`, `activities_declared 20`, `problems []` and
the kit digest `08073292e167ec84cc86b269017cda56e5d2b15c382ed3e6e81390a684946a53`; that same digest is
the `kit` field in the other two outputs, so a report names the manifest bytes it ran against.
`run` answers `cases 20` with `outcomes` holding a single key. Each `cases[].sha256` reproduces
against the file it names: `python -c "import hashlib,json;d=json.load(open('tck/kit.json',encoding='utf-8'));print([c['id'] for c in d['cases'] if hashlib.sha256(open('tck/'+c['path'],'rb').read()).hexdigest()!=c['sha256']])"`
→ `[]`.

## What a green run does not mean

The kit asserts the reference implementation's behaviour against fixtures authored in this
repository. `run` reports `activities_closed_at_reference 9`,
`activities_deferring_external_evidence 11`, `external_rungs_unreachable_from_here 4` and
`approval NOT_ASSESSED`, and its own `why_external_rungs_stay_unreachable` field says rungs four to
seven name a second implementation, a native target, hardware or an approver outside this repository,
which `oaif/register.py` refuses to claim from a fixture authored here. Reaching those rungs is the
`independent_implementations` gate in `governance/release-gates.json`, recorded `NOT_RUN`. Nothing in
this directory establishes interoperability, hardware qualification or approval.
