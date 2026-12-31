# OAIF specification distribution

This directory defines the **frozen specification distribution** for OAIF: what a complete OAIF
specification archive must contain, and what this repository actually has at each revision. It is a
declaration and an audit. It is not a build output, not a published artifact, and not an approval.

## Contents

| file | purpose |
| --- | --- |
| [genesis-distribution.json](genesis-distribution.json) | Machine-readable manifest of the required distribution items, each mapped to concrete repository paths with `tracked_at_base`, a byte digest, and whether that path is inside the published `OAIF-6.0.1.zip`. `format: "oaif.distribution-manifest/1"`, `status: "DECLARATION_ONLY_NOT_A_PUBLISHED_ARTIFACT"`. |
| [audit-2026-12-30.md](audit-2026-12-30.md) | Empirical audit of the published releases `v6.0.0`, `v6.0.1`, `v4.0.0`: asset listings, digest verification, per-bundle file inventory, and a claim-by-claim check of what each release body advertises versus what its own ZIP contains. |
| [genesis-evaluation-scope.json](genesis-evaluation-scope.json) | Explicit allowlist for a reproducible local evaluation archive, distinct from the existing 34-path publication archive; not a clearance or release decision. |
| this file | Scope, production route, verification procedure, and the boundary rules for anyone consuming or producing a distribution. |

## Why a manifest and not an archive

OAIF is interface-only. The tool that builds a specification archive lives in the pinned external verifier
(`zarc-labs/OAIF-verification` at the revision named in
[../edition6/release.json](../edition6/release.json) `dependencies.verifier`, script
`verifier/edition6/distribute.py`), and it is run by
[../.github/workflows/edition6.yml](../.github/workflows/edition6.yml). Producing an archive from this
repository would either duplicate that generator (a second, ungoverned producer) or claim an artifact that
no CI run bound to a revision produced. So this lane declares the **required contents and the measured
gaps**, and leaves production to the existing generator.

The current generator's scope is narrower than the distribution this manifest describes. Measured:
`edition6/release.json` declares 7 `distribution` paths plus 27 `artifacts`, and the published bundle is
those 34 files. The manifest's 13 required items additionally need `schemas/`, `conformance/`,
`specification/`, `governance/`, `bindings/`, `grammar/`, `extensions/`, `candidates/`, `examples/` (19 of 20) and `docs/`, plus root `SUPPORT.md` and `SECURITY.md` — 143 tracked paths that no published bundle
carries. Closing that gap is a change to `edition6/release.json` and to the generator, both outside this
lane's ownership. It is recorded in
[../docs/known-limitations.md](../docs/known-limitations.md) §7 and flagged for the coordinator.

## Consuming a distribution

1. Pick a **revision**, not a branch. Record `git rev-parse` of the tag or commit, or the release
   `targetCommitish`.
2. If you used a GitHub Release asset, verify twice: `sha256sum -c OAIF-6.0.1.zip.sha256` for the
   transport, then `sha256sum -c SHA256SUMS` from inside the extracted directory for the file set. Both
   checks pass for `v6.0.1` and `v6.0.0` as measured on 2026-12-30.
3. Read the manifest item you need and confirm its `tracked_at_base` / `in_published_v601_bundle` fields
   before assuming the bytes are in your bundle. Absence in a published bundle is a coverage gap, not a
   licence to substitute a similar-looking file.
4. Note the governance state carried by the archive itself: `edition6/release.json` inside both published
   bundles reads `publication: blocked` with `independentReview`, `rights` and `owner` all `pending`.
   Availability of an artifact is not a decision about it. See issue #513.

## Boundary rules

- No item in this manifest may be marked satisfied by a placeholder. If a required artifact does not exist,
  the honest state is `present_in_repository: false`, which is what the manifest records for the four
  documents this lane wrote at BASE+1 (they are tracked at the branch head, not at BASE, and appear in no
  published release).
- A distribution declares a **format identity**, not a compatibility promise. Format identity is
  `oaif/6.0.0` here; the release version is `6.0.1`. See
  [../docs/compatibility-matrix.md](../docs/compatibility-matrix.md).
- Licensing coverage is `LICENSE` (Apache-2.0) plus [../NOTICE](../NOTICE) plus
  [../edition6/provenance.json](../edition6/provenance.json). No REUSE or SPDX completeness statement is
  made, because the tree records unverified external transcriptions. See
  [../docs/known-limitations.md](../docs/known-limitations.md) §6.

## Reproduce the local Genesis evaluation archive

The source checkout can provide more evaluation context than the historical 34-file bundle without
changing that bundle's *closed* scope. The additional allowlist
[`genesis-evaluation-scope.json`](genesis-evaluation-scope.json) is a local engineering review aid.
It includes edition 6's full designated artifact set, supporting guides, selected governance context,
and the separate earlier-edition canonicalisation corpus. It excludes the entire extensions tree and
`CODE_OF_CONDUCT.md` because those contain or describe materials with unverified third-party rights
or incomplete attribution. It is not a general rights determination: publication and all three decisions
remain pending, and an external or public distribution of this additional archive requires an actual
rights and owner decision. Do not copy external dependencies or expand the allowlist automatically.

From an authorized OAIF source checkout containing the candidate commit, use Git and Python 3
(standard library only). Choose the commit explicitly, not a moving branch. This recipe produces a
deterministic uncompressed ZIP from the exact commit object, refusing missing, duplicate, unsafe or
non-regular paths. It checks every archived byte against its source Git blob and writes SHA-256
transport integrity metadata. It modifies neither the source checkout nor any GitHub release.

```bash
revision=$(git rev-parse --verify 'HEAD^{commit}')
python3 - "$revision" <<'PY'
import hashlib, io, json, re, subprocess, sys, zipfile
from pathlib import Path, PurePosixPath

def git(*args):
    return subprocess.check_output(["git", *args])

rev = sys.argv[1]
if not re.fullmatch(r"[0-9a-f]{40}", rev) or git("rev-parse", "--verify", rev+"^{commit}").decode().strip() != rev:
    raise SystemExit("use a full commit object ID")
scope = json.loads(git("show", rev+":distribution/genesis-evaluation-scope.json"))
if scope["status"] != "LOCAL_EVALUATION_ONLY_NOT_AUTHORIZED_FOR_PUBLICATION":
    raise SystemExit("unexpected disposition")
paths = scope["includedPaths"]
tree = {}
for rec in git("ls-tree", "-r", "-z", rev).split(b"\0"):
    if rec:
        meta, name = rec.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        tree[name.decode()] = (mode, kind, oid)
for p in paths:
    if (str(PurePosixPath(p)) != p or PurePosixPath(p).is_absolute()
            or ".." in PurePosixPath(p).parts or "\\" in p or p.startswith("-")
            or p.startswith("extensions/") or p == "CODE_OF_CONDUCT.md"
            or tree.get(p, (None, None))[0:2] != ("100644", "blob")):
        raise SystemExit("refused archive path: " + p)
if paths != sorted(set(paths)):
    raise SystemExit("scope must be sorted and unique")
release = json.loads(git("show", rev+":edition6/release.json"))
if not (set(release["artifacts"]) | set(release["distribution"])) <= set(paths):
    raise SystemExit("scope omits an edition 6 release path")
prefix = "OAIF-genesis-candidate/"
archive = git("archive", "--format=zip", "-0", "--prefix=" + prefix, rev, "--", *paths)
with zipfile.ZipFile(io.BytesIO(archive)) as z:
    names = [entry.filename for entry in z.infolist() if not entry.is_dir()]
    if sorted(names) != sorted(prefix + p for p in paths):
        raise SystemExit("archive inventory mismatch")
    for p in paths:
        if z.read(prefix + p) != git("show", rev + ":" + p):
            raise SystemExit("archive byte mismatch: " + p)
name = f"OAIF-genesis-local-evaluation-{rev}.zip"
out = Path(name)
checksum = Path(name + ".sha256")
if out.exists() or checksum.exists():
    raise SystemExit("refusing to overwrite an existing output")
digest = hashlib.sha256(archive).hexdigest()
out.write_bytes(archive)
checksum.write_text(f"{digest}  {name}\n", encoding="ascii")
print(f"{name}: {len(paths)} exact tracked files; SHA256 {digest}")
PY
```

Running the recipe twice from the same commit with the same Git archive implementation should produce
the same SHA-256 (move the first output aside before repeating). The archive identifies the exact
source revision in its filename. It does not contain verification evidence generated outside that
commit; resolve the pinned verifier and exact candidate CI run separately. Some historical guide
cross-references intentionally point outside the allowlist and require the source checkout at that
revision. For the published, independently scoped `OAIF-6.0.1.zip`, continue to use its original
checksum and packaged inventory; this supplementary archive neither replaces it nor is an official
release asset.
