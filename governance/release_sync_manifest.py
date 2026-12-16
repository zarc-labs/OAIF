"""Build and verify a non-normative cross-repository synchronized-release manifest.

Preparation layer only. This module assembles version identities, immutable
artifact identity references, dependency-manifest references and the
known-limitations record for a prospective synchronized release across OAIF,
ZARC and ZARC-Studio. It never builds, packages, signs, publishes or approves a
release, and it never performs or claims physical qualification.

Sibling checkouts are read-only references resolved from ``ZARC_ROOT`` and
``STUDIO_ROOT`` (defaults ``../../ZARC`` and ``../../ZARC-Studio`` relative to
the OAIF repository root). An absent or unreadable sibling is reported as
``SKIPPED`` with an explicit reason; nothing about it is inferred.

Output is canonical JSON (LF, two-space indent, sorted keys) so that a build and
a later verification of the same inputs are byte-identical.
"""
import argparse
import json
from functools import lru_cache
import os
from pathlib import Path
import re
import subprocess
import sys

from governance.build_review_bundle import git_blob, require, sha256
from governance.validate_inventory import HEX40, valid_digest, valid_path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "oaif.release-sync-manifest/1"
TOOL = "governance/release_sync_manifest.py"
TOOL_VERSION = "e08-release-sync-manifest/1"
STATUS = "MANIFEST_PREPARED_REVIEW_ONLY"

OAIF_REPOSITORY = "zarc-labs/OAIF"
OAIF = "oaif"
ZARC = "zarc"
STUDIO = "zarc-studio"

# Repository identities and the role each one plays in a synchronized release.
REPOSITORIES = {
    OAIF: {
        "repository": OAIF_REPOSITORY,
        "role": "vendor-neutral interface framework; contract source of record",
        "current_contract_authority": "zarc-labs/ZARC",
        "sibling": False,
    },
    ZARC: {
        "repository": "zarc-labs/ZARC",
        "role": "reference runtime and current contract authority",
        "current_contract_authority": "zarc-labs/ZARC",
        "sibling": True,
    },
    STUDIO: {
        "repository": "zarc-labs/ZARC-Studio",
        "role": "engineering platform (Studio) consumer",
        "current_contract_authority": "zarc-labs/ZARC",
        "sibling": True,
    },
}
REPOSITORY_ORDER = (OAIF, ZARC, STUDIO)

# Environment overrides and repository-relative defaults for sibling checkouts.
SIBLING_SOURCES = {
    ZARC: ("ZARC_ROOT", "../../ZARC"),
    STUDIO: ("STUDIO_ROOT", "../../ZARC-Studio"),
}

# Version-declaration probe order per repository. A declared version is an
# observation of a file, never an approval of a release version.
VERSION_PROBES = {
    ZARC: ("pyproject.toml", "package.json", "VERSION", "version.txt"),
    STUDIO: ("package.json", "pyproject.toml", "VERSION", "version.txt"),
}

# Dependency-manifest probes per repository, recorded as immutable references.
DEPENDENCY_PROBES = {
    OAIF: ("tests/requirements.txt",),
    ZARC: ("requirements.txt", "pyproject.toml"),
    STUDIO: ("package.json", "package-lock.json"),
}

OAIF_POLICY = "governance/project-policy-decision.json"

# The artifact classes a synchronized release must name. Nothing is built here,
# so each class is an observed local input, a pending prerequisite, or not built.
ARTIFACT_CLASSES = (
    {
        "artifact": "SOURCE_RELEASE",
        "producer": "OAIF release author (owner act)",
        "state": "NOT_BUILT",
        "prerequisite": "owner release authorization after applicable gates",
        "limitation": "No source archive is produced, tagged or published by this track.",
    },
    {
        "artifact": "SDK_PACKAGE",
        "producer": "OAIF SDK packaging owner (owner act)",
        "state": "PENDING_PREREQUISITE",
        "prerequisite": "merged D-contract approvals and an admitted normative contract inventory",
        "limitation": "Only the experimental review candidate exists; no production SDK package is qualified.",
    },
    {
        "artifact": "NATIVE_BINARY",
        "producer": "OAIF native binding owner (owner act)",
        "state": "PENDING_PREREQUISITE",
        "prerequisite": "approved supported platform inventory and independent conformance",
        "limitation": "Renode, QEMU and emulators are not installed here; no binary is built or qualified.",
    },
    {
        "artifact": "STUDIO_INSTALLER",
        "producer": "ZARC-Studio release owner (owner act)",
        "state": "PENDING_PREREQUISITE",
        "prerequisite": "merged C consumer increment and an approved Studio installer pipeline",
        "limitation": "No installer is produced by this track; sibling checkouts are read-only.",
    },
    {
        "artifact": "DOCUMENTATION",
        "producer": "OAIF documentation owner",
        "state": "OBSERVED_LOCAL_INPUT",
        "prerequisite": None,
        "limitation": "Observed identities are review inputs at the named revision, not a published documentation set.",
    },
    {
        "artifact": "DEPENDENCY_MANIFEST",
        "producer": "OAIF maintainers",
        "state": "OBSERVED_LOCAL_INPUT",
        "prerequisite": None,
        "limitation": "CI pins CPython 3.12 hash-pinned dependencies; the host interpreter may differ.",
    },
    {
        "artifact": "SBOM",
        "producer": "Programme D track D09 publication infrastructure",
        "state": "PENDING_PREREQUISITE",
        "prerequisite": "D09 governance/sbom_generator.py merged",
        "limitation": "Owned by D09; this track records a reference only and never fabricates an SBOM.",
    },
    {
        "artifact": "PROVENANCE_AND_SIGNATURE",
        "producer": "Programme D track D09 publication infrastructure",
        "state": "PENDING_PREREQUISITE",
        "prerequisite": "D09 governance/provenance_recorder.py merged and a signing decision recorded",
        "limitation": "Source authentication is NOT VERIFIED by this track.",
    },
    {
        "artifact": "TEST_RESULTS",
        "producer": "OAIF CI and independent reviewers",
        "state": "NOT_BUILT",
        "prerequisite": "independent full-tree audit and fresh-checkout verification",
        "limitation": "No independent conformance run is performed or claimed here.",
    },
    {
        "artifact": "COMPATIBILITY_MATRIX",
        "producer": "Programme E track E08 (governance/compatibility_matrix.py)",
        "state": "PENDING_PREREQUISITE",
        "prerequisite": "merged B/C consumer increments and an approved semantic-and-compatibility review",
        "limitation": "The matrix tool reports review-only compatibility candidates, never approved compatibility.",
    },
    {
        "artifact": "KNOWN_LIMITATIONS",
        "producer": "Programme E track E08 (this manifest)",
        "state": "OBSERVED_LOCAL_INPUT",
        "prerequisite": None,
        "limitation": "The recorded limitations are a partial list, not an exhaustive audit.",
    },
    {
        "artifact": "RELEASE_NOTES",
        "producer": "OAIF release author (owner act)",
        "state": "NOT_BUILT",
        "prerequisite": "owner release authorization with physical qualification stated as outstanding",
        "limitation": "No release notes are drafted or approved here.",
    },
)
ARTIFACT_NAMES = tuple(row["artifact"] for row in ARTIFACT_CLASSES)
ARTIFACT_STATES = {"OBSERVED_LOCAL_INPUT", "PENDING_PREREQUISITE", "NOT_BUILT"}

IMMUTABLE_IDENTITY_SCHEME = {
    "algorithm": "sha256",
    "reference_form": "sha256:<64 lowercase hex digest of the exact artifact bytes>",
    "secondary_reference": "git blob identity (sha1 of the blob object) for source-tree traceability",
    "mutability": "IMMUTABLE_ONCE_PUBLISHED",
    "replacement_rule": ("A corrected artifact receives a new version identity; a published "
                         "identity is never reused or overwritten."),
    "signing": "NOT_PERFORMED",
}

# Owner-gated boundary that this manifest always states.
RELEASE_APPROVAL = {
    "state": "NOT_AUTHORIZED",
    "authority": "owner act",
    "performed_by_track": False,
    "physical_qualification": "OUTSTANDING",
    "required_statement": "Any release approval must state that physical qualification is outstanding.",
    "normative_admission": False,
}

PREREQUISITES = (
    "D09 publication infrastructure merged (governance/publication_checklist.py, "
    "governance/sbom_generator.py, governance/provenance_recorder.py, "
    "governance/release_manifest.py)",
    "Merged D-contract approvals recorded in a reviewed admission transition",
    "Merged B consumer increments in zarc-labs/ZARC (PRs #1347-#1356, fixes #1343/#1344)",
    "Merged C consumer increments in zarc-labs/ZARC-Studio (PRs #632-#646)",
    "Per-artifact rights, namespace and trademark clearance",
    "Owner release-authorization decision stating physical qualification outstanding",
)

BASE_LIMITATIONS = (
    "This manifest prepares and verifies the manifest layer only; no release is built, "
    "packaged, signed, published or approved.",
    "Physical qualification is OUTSTANDING and cannot be inferred from any check here.",
    "Source authentication is NOT VERIFIED; no signer identity is established.",
    "Draft contract identities are review inputs, not normative admission or approved compatibility.",
    "The current contract authority remains zarc-labs/ZARC; OAIF draft material does not supersede it.",
    "SBOM, provenance and signature artifacts are owned by Programme D track D09 and are not fabricated here.",
    "Sibling repository observations are read-only and limited to the resolved Git revision and probed files.",
    "CI pins CPython 3.12 hash-pinned dependencies; a host interpreter other than 3.12 does not qualify a release.",
)


def _git(repository, *arguments):
    """Run a read-only Git query with stderr captured so refusals stay quiet."""
    result = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(repository), *arguments],
        check=False, capture_output=True)
    if result.returncode != 0:
        raise subprocess.CalledProcessError(result.returncode, list(arguments))
    return result.stdout


def _git_batch(repository, blob_ids):
    """Fetch several blob objects in one Git process."""
    request = ("\n".join(blob_ids) + "\n").encode("ascii")
    result = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(repository), "cat-file", "--batch"],
        input=request, capture_output=True, check=False)
    if result.returncode != 0:
        raise subprocess.CalledProcessError(result.returncode, ["cat-file", "--batch"])
    return result.stdout


def _parse_batch(stdout):
    """Split `cat-file --batch` output into {blob id: bytes or None}."""
    result = {}
    position = 0
    while position < len(stdout):
        end = stdout.find(b"\n", position)
        if end == -1:
            break
        fields = stdout[position:end].decode("ascii", errors="replace").split()
        position = end + 1
        if len(fields) == 2 and fields[1] == "missing":
            result[fields[0]] = None
            continue
        if len(fields) != 3:
            raise ValueError("unexpected cat-file batch header")
        size = int(fields[2])
        result[fields[0]] = stdout[position:position + size]
        position += size + 1
    return result


class CommittedSource:
    """Read committed regular files from one repository with batched Git access.

    The tree listing and every blob fetch are cached, so a manifest build costs a
    handful of Git processes instead of one per file. Blob identity is verified
    against the computed Git blob digest of the fetched bytes.
    """

    def __init__(self, repository, commit):
        require(valid_digest(commit, HEX40), "an exact 40-hex commit is required")
        self.repository = Path(repository)
        self.commit = commit
        require(_git(self.repository, "cat-file", "-t", commit).strip() == b"commit",
                "revision must identify a commit")
        self._modes = {}
        for entry in _git(self.repository, "ls-tree", "-r", "-z", commit).split(b"\0"):
            if not entry:
                continue
            metadata, separator, path = entry.partition(b"\t")
            fields = metadata.split()
            if separator and len(fields) == 3 and fields[1] == b"blob":
                self._modes[path.decode("utf-8", errors="surrogateescape")] = (
                    fields[0].decode("ascii"), fields[2].decode("ascii"))
        self._raw = {}
        self._missing = set()
        self._contents = {}

    def preload(self, paths):
        pending = sorted({self._modes[path][1] for path in paths
                          if path in self._modes and self._modes[path][0] == "100644"
                          and self._modes[path][1] not in self._raw
                          and self._modes[path][1] not in self._missing})
        if not pending:
            return
        fetched = _parse_batch(_git_batch(self.repository, pending))
        for blob in pending:
            raw = fetched.get(blob)
            if raw is None:
                self._missing.add(blob)
            elif git_blob(raw) != blob:
                raise ValueError(f"blob identity mismatch: {blob}")
            else:
                self._raw[blob] = raw

    def read(self, path):
        """Return (raw bytes, None) or (None, reason); never an uncommitted copy."""
        if path in self._contents:
            return self._contents[path]
        entry = self._modes.get(path)
        if entry is None or entry[0] != "100644":
            result = (None, f"expected regular committed file: {path}")
        else:
            blob = entry[1]
            if blob not in self._raw and blob not in self._missing:
                fetched = _parse_batch(_git_batch(self.repository, [blob]))
                raw = fetched.get(blob)
                if raw is None:
                    self._missing.add(blob)
                elif git_blob(raw) != blob:
                    raise ValueError(f"blob identity mismatch: {blob}")
                else:
                    self._raw[blob] = raw
            raw = self._raw.get(blob)
            result = (raw, None) if raw is not None else (
                None, f"blob object unreadable: {path}")
        self._contents[path] = result
        return result


@lru_cache(maxsize=8)
def committed_source(repository, commit):
    """Cached per (repository, commit) so repeated reads share one tree listing."""
    return CommittedSource(repository, commit)


def read_committed(repository, commit, path):
    """Public single-file read with the same (raw, error) contract."""
    return committed_source(repository, commit).read(path)


def canonical_bytes(record):
    """Deterministic serialization: sorted keys, two-space indent, single trailing LF."""
    return (json.dumps(record, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def load_record(raw):
    record = json.loads(raw.decode("utf-8"))
    require(isinstance(record, dict), "expected a JSON manifest object")
    require(record.get("schema") == SCHEMA,
            f"unexpected manifest schema: {record.get('schema')!r}")
    return record


def sibling_reference(repository, environment=None):
    """Resolve the configured sibling root reference without touching the disk."""
    env_var, default = SIBLING_SOURCES[repository]
    environment = os.environ if environment is None else environment
    configured = environment.get(env_var)
    if isinstance(configured, str) and configured.strip():
        return env_var, configured.strip()
    return env_var, default


def sibling_source(repository, environment=None):
    """Name where the sibling root reference came from, for audit honesty."""
    env_var, _ = SIBLING_SOURCES[repository]
    environment = os.environ if environment is None else environment
    configured = environment.get(env_var)
    if isinstance(configured, str) and configured.strip():
        return env_var
    return "default-relative-path"


def repository_root(repository, observation, environment=None):
    """Filesystem root for a repository, resolved against the OAIF repository root."""
    if not REPOSITORIES[repository]["sibling"]:
        return ROOT
    _, reference = sibling_reference(repository, environment)
    path = Path(reference)
    return path if path.is_absolute() else ROOT / path


def observe_repository(repository, commit=None, environment=None):
    """Record the observable state of one repository, or SKIP with an explicit reason."""
    meta = REPOSITORIES[repository]
    if not meta["sibling"]:
        require(valid_digest(commit, HEX40), "an exact 40-hex OAIF commit is required")
        try:
            kind = _git(ROOT, "cat-file", "-t", commit).strip().decode("ascii")
            tree = _git(ROOT, "rev-parse", "--verify", f"{commit}^{{tree}}").strip().decode("ascii")
        except subprocess.CalledProcessError as error:
            raise ValueError(f"OAIF revision is not a readable commit: {error}") from error
        require(kind == "commit", "OAIF revision must identify a commit")
        return {
            "repository": meta["repository"],
            "role": meta["role"],
            "state": "OBSERVED",
            "reason": None,
            "commit": commit,
            "tree": tree,
            "root_reference": ".",
            "root_source": "this worktree",
            "identity_basis": "COMMITTED_GIT_OBJECTS_AT_EXACT_REVISION",
            "current_contract_authority": meta["current_contract_authority"],
        }
    env_var, reference = sibling_reference(repository, environment)
    root = repository_root(repository, None, environment)
    if not root.is_dir():
        return {
            "repository": meta["repository"],
            "role": meta["role"],
            "state": "SKIPPED",
            "reason": (f"sibling checkout absent at {reference!r}; set {env_var} to an existing "
                       "read-only checkout to observe it"),
            "commit": None,
            "tree": None,
            "root_reference": reference,
            "root_source": sibling_source(repository, environment),
            "identity_basis": None,
            "current_contract_authority": meta["current_contract_authority"],
        }
    try:
        head = _git(root, "rev-parse", "--verify", "HEAD").strip().decode("ascii")
        tree = _git(root, "rev-parse", "--verify", "HEAD^{tree}").strip().decode("ascii")
    except (subprocess.CalledProcessError, OSError, UnicodeDecodeError) as error:
        return {
            "repository": meta["repository"],
            "role": meta["role"],
            "state": "SKIPPED",
            "reason": f"sibling checkout at {reference!r} is not a readable Git work tree: {error}",
            "commit": None,
            "tree": None,
            "root_reference": reference,
            "root_source": sibling_source(repository, environment),
            "identity_basis": None,
            "current_contract_authority": meta["current_contract_authority"],
        }
    return {
        "repository": meta["repository"],
        "role": meta["role"],
        "state": "OBSERVED",
        "reason": None,
        "commit": head,
        "tree": tree,
        "root_reference": reference,
        "root_source": sibling_source(repository, environment),
        "identity_basis": "COMMITTED_GIT_OBJECTS_AT_SIBLING_HEAD",
        "current_contract_authority": meta["current_contract_authority"],
    }


def _read_committed(root, commit, path):
    """Read one committed file, returning (raw, error) instead of raising."""
    try:
        return read_committed(root, commit, path)
    except (OSError, ValueError, TypeError, subprocess.CalledProcessError) as error:
        return None, str(error)


def _toml_version(raw):
    match = re.search(r'^version\s*=\s*"([^"]+)"',
                      raw.decode("utf-8", errors="replace"), re.MULTILINE)
    return match.group(1) if match else None


def observe_version(repository, observation, environment=None):
    """Probe a declared version, or report NOT_OBSERVED / SKIPPED with a reason."""
    meta = REPOSITORIES[repository]
    if observation["state"] != "OBSERVED":
        return {
            "repository": meta["repository"],
            "state": "SKIPPED",
            "reason": observation["reason"],
            "declared_version": None,
            "source": None,
            "sha256": None,
        }
    root = repository_root(repository, observation, environment)
    commit = observation["commit"]
    if repository == OAIF:
        raw, error = _read_committed(root, commit, OAIF_POLICY)
        if raw is None:
            return {
                "repository": meta["repository"],
                "state": "NOT_OBSERVED",
                "reason": f"project policy decision unreadable: {error}",
                "declared_version": None,
                "source": OAIF_POLICY,
                "sha256": None,
            }
        policy = json.loads(raw.decode("utf-8"))
        return {
            "repository": meta["repository"],
            "state": "OBSERVED_TARGET_NOT_APPROVED",
            "reason": None,
            "declared_version": policy["policy"]["target_product_version"],
            "versioning": policy["policy"]["versioning"],
            "source": OAIF_POLICY,
            "sha256": sha256(raw),
            "interpretation": ("PROJECT DIRECTION TARGET ONLY; version approval and release "
                               "authorization are owner acts"),
        }
    for path in VERSION_PROBES[repository]:
        raw, error = _read_committed(root, commit, path)
        if raw is None:
            continue
        version = None
        if path.endswith(".toml"):
            version = _toml_version(raw)
        elif path.endswith(".json"):
            try:
                version = json.loads(raw.decode("utf-8")).get("version")
            except (ValueError, AttributeError):
                version = None
        else:
            version = raw.decode("utf-8", errors="replace").strip() or None
        if isinstance(version, str) and version.strip():
            return {
                "repository": meta["repository"],
                "state": "OBSERVED",
                "reason": None,
                "declared_version": version.strip(),
                "source": path,
                "sha256": sha256(raw),
                "interpretation": ("FILE OBSERVATION ONLY; version approval is an owner act and "
                                   "a sibling declaration does not authorize an OAIF release"),
            }
    return {
        "repository": meta["repository"],
        "state": "NOT_OBSERVED",
        "reason": "no version declaration found at the probed paths",
        "declared_version": None,
        "source": None,
        "sha256": None,
    }


def observe_dependencies(repository, observation, environment=None):
    """Record dependency-manifest references as immutable identities."""
    meta = REPOSITORIES[repository]
    if observation["state"] != "OBSERVED":
        return {
            "repository": meta["repository"],
            "state": "SKIPPED",
            "reason": observation["reason"],
            "manifests": [],
        }
    root = repository_root(repository, observation, environment)
    manifests = []
    for path in DEPENDENCY_PROBES[repository]:
        raw, error = _read_committed(root, observation["commit"], path)
        if raw is None:
            manifests.append({
                "path": path,
                "state": "NOT_PRESENT",
                "reason": error,
                "sha256": None,
                "git_blob": None,
                "bytes": None,
            })
            continue
        manifests.append({
            "path": path,
            "state": "OBSERVED",
            "reason": None,
            "sha256": sha256(raw),
            "git_blob": git_blob(raw),
            "bytes": len(raw),
        })
    observed = [row for row in manifests if row["state"] == "OBSERVED"]
    return {
        "repository": meta["repository"],
        "state": "OBSERVED" if observed else "NOT_OBSERVED",
        "reason": None if observed else "no dependency manifest found at the probed paths",
        "manifests": manifests,
        "note": ("Reference identity only; dependency review and redistribution rights are "
                 "not performed here."),
    }


def preload_contract_paths(root, commit, registry):
    """Batch-fetch registry artifact blobs so identity reads cost few Git processes."""
    paths = sorted({entry[key] for entry in registry["entries"]
                    for key in ("specification", "schema", "vectors", "idl")
                    if isinstance(entry.get(key), str) and valid_path(entry[key])})
    try:
        committed_source(root, commit).preload(paths)
    except (OSError, ValueError, subprocess.CalledProcessError):
        pass  # individual reads report their own reason


def contract_identities(root, commit):
    """Immutable identities of the registered draft contract artifacts."""
    raw, error = _read_committed(root, commit, "registry/draft-interfaces.json")
    require(raw is not None, f"registry/draft-interfaces.json unreadable: {error}")
    registry = json.loads(raw.decode("utf-8"))
    require(registry.get("schema") == "oaif.draft-interface-registry/1"
            and registry.get("normative_admission") is False,
            "unexpected draft interface registry state")
    preload_contract_paths(root, commit, registry)
    identities = []
    for entry in registry["entries"]:
        identifier = entry["id"]
        require(isinstance(identifier, str) and identifier, "registry entry lacks an id")
        for key in ("specification", "schema", "vectors", "idl"):
            path = entry.get(key)
            if not isinstance(path, str) or not valid_path(path):
                continue
            content, problem = _read_committed(root, commit, path)
            if content is None:
                identities.append({
                    "contract": identifier,
                    "role": key.upper(),
                    "path": path,
                    "state": "NOT_PRESENT",
                    "reason": problem,
                    "sha256": None,
                    "git_blob": None,
                    "bytes": None,
                    "version_identity": f"{identifier}@absent",
                })
                continue
            blob = git_blob(content)
            identities.append({
                "contract": identifier,
                "role": key.upper(),
                "path": path,
                "state": "OBSERVED",
                "reason": None,
                "sha256": sha256(content),
                "git_blob": blob,
                "bytes": len(content),
                "version_identity": f"{identifier}@{blob}",
            })
    return sorted(identities, key=lambda row: (row["contract"], row["role"], row["path"]))


def candidate_identity(root, commit):
    """Immutable identity of the existing experimental review candidate."""
    rows = []
    names = ("manifest.json", "delivery.json")
    try:
        committed_source(root, commit).preload([f"candidates/0.1.0-candidate.1/{name}"
                                                for name in names])
    except (OSError, ValueError, subprocess.CalledProcessError):
        pass  # individual reads report their own reason
    for name in names:
        path = f"candidates/0.1.0-candidate.1/{name}"
        raw, error = _read_committed(root, commit, path)
        if raw is None:
            rows.append({"path": path, "state": "NOT_PRESENT", "reason": error,
                         "sha256": None, "git_blob": None, "bytes": None})
            continue
        rows.append({"path": path, "state": "OBSERVED", "reason": None,
                     "sha256": sha256(raw), "git_blob": git_blob(raw),
                     "bytes": len(raw)})
    return {
        "state": "EXPERIMENTAL_REVIEW_ONLY",
        "normative_admission": False,
        "production_qualification": False,
        "files": rows,
        "limitation": "The candidate is a synthetic review input, not a release artifact.",
    }


def build_manifest(commit, environment=None):
    """Assemble the manifest record from exact, observable inputs."""
    observations = {name: observe_repository(name, commit, environment)
                    for name in REPOSITORY_ORDER}
    versions = {name: observe_version(name, observations[name], environment)
                for name in REPOSITORY_ORDER}
    dependencies = {name: observe_dependencies(name, observations[name], environment)
                    for name in REPOSITORY_ORDER}
    contracts = contract_identities(ROOT, commit)
    candidate = candidate_identity(ROOT, commit)
    limitations = list(BASE_LIMITATIONS)
    for name in (ZARC, STUDIO):
        if observations[name]["state"] != "OBSERVED":
            limitations.append(f"{REPOSITORIES[name]['repository']} was not observed: "
                               f"{observations[name]['reason']}")
    observed_dependency_rows = sum(
        1 for name in REPOSITORY_ORDER
        for row in dependencies[name]["manifests"] if row["state"] == "OBSERVED")
    return {
        "schema": SCHEMA,
        "tool": TOOL,
        "tool_version": TOOL_VERSION,
        "status": STATUS,
        "scope": "REVIEW_ONLY_MANIFEST_PREPARATION",
        "normative_admission": False,
        "production_publication_authorized": False,
        "release_performed": False,
        "release_approval": dict(RELEASE_APPROVAL),
        "source_revisions": {name: observations[name] for name in REPOSITORY_ORDER},
        "version_identities": {name: versions[name] for name in REPOSITORY_ORDER},
        "synchronized_release_group": {
            "name": "oaif-zarc-studio-synchronized-release",
            "state": "NOT_FORMED",
            "rule": ("A synchronized release names exactly one immutable identity per repository "
                     "artifact and one shared version identity set; no repository is released "
                     "from an unreviewed, unapproved or unobserved identity."),
            "reason": ("No release authorization, admitted normative contract inventory or merged "
                       "consumer increment exists, so no group identity can be formed."),
        },
        "artifact_classes": [dict(row) for row in ARTIFACT_CLASSES],
        "immutable_identity_scheme": dict(IMMUTABLE_IDENTITY_SCHEME),
        "observed_identities": {
            "registered_draft_contracts": contracts,
            "review_candidate": candidate,
        },
        "dependency_manifests": {name: dependencies[name] for name in REPOSITORY_ORDER},
        "known_limitations": limitations,
        "prerequisites": list(PREREQUISITES),
        "summary": {
            "repositories_observed": sum(1 for row in observations.values()
                                         if row["state"] == "OBSERVED"),
            "repositories_skipped": sum(1 for row in observations.values()
                                        if row["state"] == "SKIPPED"),
            "artifact_classes": len(ARTIFACT_CLASSES),
            "artifact_classes_observed": sum(1 for row in ARTIFACT_CLASSES
                                             if row["state"] == "OBSERVED_LOCAL_INPUT"),
            "artifact_classes_pending": sum(1 for row in ARTIFACT_CLASSES
                                            if row["state"] == "PENDING_PREREQUISITE"),
            "artifact_classes_not_built": sum(1 for row in ARTIFACT_CLASSES
                                              if row["state"] == "NOT_BUILT"),
            "contract_identity_rows": len(contracts),
            "observed_dependency_manifests": observed_dependency_rows,
            "known_limitations": len(limitations),
            "normative_admitted": 0,
            "releases_approved": 0,
        },
        "limitations_note": ("This summary counts manifest rows; it is not a qualification result."),
    }


def structural_refusals(record):
    """Check the boundaries a track-built manifest must always state."""
    errors = []
    if record.get("schema") != SCHEMA:
        errors.append(f"schema must be {SCHEMA}")
    for key in ("normative_admission", "production_publication_authorized", "release_performed"):
        if record.get(key) is not False:
            errors.append(f"{key} must be false in a review-only manifest")
    approval = record.get("release_approval")
    if not isinstance(approval, dict):
        errors.append("release_approval must be an object")
    else:
        if approval.get("state") != "NOT_AUTHORIZED":
            errors.append("release_approval.state must be NOT_AUTHORIZED for a track-built manifest")
        if approval.get("physical_qualification") != "OUTSTANDING":
            errors.append("release approval must state physical qualification OUTSTANDING")
        if approval.get("performed_by_track") is not False:
            errors.append("release_approval.performed_by_track must be false")
    names = [row.get("artifact") for row in record.get("artifact_classes", [])]
    if len(names) != len(set(names)):
        errors.append("duplicate artifact class rows")
    for row in record.get("artifact_classes", []):
        if row.get("artifact") not in ARTIFACT_NAMES:
            errors.append(f"unknown artifact class: {row.get('artifact')!r}")
        if row.get("state") not in ARTIFACT_STATES:
            errors.append(f"invalid artifact state for {row.get('artifact')!r}: {row.get('state')!r}")
    return errors


def verify_manifest(raw, commit, environment=None):
    """Re-derive the manifest and compare canonical bytes; report drift precisely."""
    require(valid_digest(commit, HEX40), "an exact 40-hex OAIF commit is required")
    actual = load_record(raw)
    errors = structural_refusals(actual)
    expected = build_manifest(commit, environment)
    if canonical_bytes(actual) != canonical_bytes(expected):
        expected_fields, actual_fields = set(expected), set(actual)
        if expected_fields != actual_fields:
            errors.append("top-level field set differs from a freshly derived manifest")
        for key in sorted(expected_fields & actual_fields):
            if canonical_bytes(expected[key]) != canonical_bytes(actual.get(key)):
                errors.append(f"section differs: {key}")
    return {
        "schema": "oaif.release-sync-verification/1",
        "source_commit": commit,
        "manifest_sha256": sha256(raw),
        "expected_sha256": sha256(canonical_bytes(expected)),
        "integrity": "PASS" if not errors else "FAIL",
        "errors": errors,
        "status": expected["status"],
        "normative_admission": False,
        "production_publication_authorized": False,
        "physical_qualification": "OUTSTANDING",
        "source_authentication": "NOT VERIFIED",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    subparsers = parser.add_subparsers(dest="command", required=True)
    build = subparsers.add_parser("build", help="write a canonical release-sync manifest")
    build.add_argument("--commit", required=True, help="exact 40-hex OAIF commit")
    build.add_argument("--output", type=Path, help="write here instead of stdout")
    verify = subparsers.add_parser("verify", help="re-derive and compare a manifest")
    verify.add_argument("--commit", required=True, help="exact 40-hex OAIF commit")
    verify.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args(argv)
    if not valid_digest(args.commit, HEX40):
        parser.exit(1, "Release-sync manifest refused: an exact 40-hex commit is required\n")
    try:
        if args.command == "build":
            raw = canonical_bytes(build_manifest(args.commit))
            if args.output is not None:
                args.output.write_bytes(raw)
            else:
                sys.stdout.buffer.write(raw)
            return 0
        result = verify_manifest(args.manifest.read_bytes(), args.commit)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0 if result["integrity"] == "PASS" else 1
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Release-sync manifest refused: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
