"""Build the committed third-party dependency inventory (OAIF-QA-036, inventory half).

Input is a directory of Python Package Index JSON API records -- one file per pinned
distribution, named ``<distribution>-<version>.json`` as saved from
``https://pypi.org/pypi/<name>/<version>/json``. Output is a CycloneDX 1.6 BOM in JSON
listing exactly the distributions the two requirement files pin.

The build is a pure function of two inputs: the snapshot directory and the date its records
were fetched. It opens no network connection and echoes no host path, so the same snapshot
reproduces the same bytes on any host. The snapshot is deliberately NOT committed, and neither
is the free text it carries: three records hold entire license bodies in ``info.license`` --
scipy's alone runs to 45,519 characters -- and governance/README.md tells this repository to
cite and pin rather than copy third-party text, so a field longer than a designation is
fingerprinted by character count and digest and left out of the document. Every record's bytes
are still fingerprinted, per component and as a set, so the committed inventory names the
evidence it was read from without reproducing it.

What the output establishes: scope, version and the upstream's own license designation. What it
does not establish, and is written so it cannot: a rights determination, an approval, a
qualification result or release evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import uuid
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
if str(REPO) not in sys.path:
    # The tool reads the candidate version from its single authority, so it has to be able to
    # import the package from wherever it happens to be invoked.
    sys.path.insert(0, str(REPO))

# The two install paths this repository declares, in the order a reader meets them.
PIN_FILES = ("requirements.txt", "requirements-verification.txt")
OUT_NAME = "third-party-inventory.cdx.json"
RIGHTS_KEY = "oaif:inventory:rights-status"
TERMS_KEY = "oaif:pypi:license-terms-status"
RAWS_KEY = "oaif:pypi:license-raw"
FIELD_KEY = "oaif:pypi:license-field"
SIGNAL_KEY = "oaif:pypi:license-signal"
TERMS_DESIGNATED, TERMS_UNQUOTED = "DESIGNATION-RECORDED", "PRESENT-NOT-QUOTED"
# The single sentinel this tool writes when it knows nothing to record. requirements-
# verification.txt already uses NOT_RECORDED for exactly this state, so the inventory borrows
# the repository's own word rather than inventing one -- and the same word covers both the
# rights question and the license-name question, because this lane answers neither.
TERMS_NONE = "NOT_RECORDED"

PIN_RX = re.compile(r"\A([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s;#]+)\Z")
SPEC_VERSION = "1.6"
DESIGNATION_LIMIT = 160
LICENSE_CLASSIFIER = re.compile(r"\ALicense\s*::")


class BuildError(RuntimeError):
    """The snapshot and the declared pin set do not agree, so no inventory is written."""


def pypi_name(name: str) -> str:
    """PEP 503 normalisation: the key PyPI itself uses, and therefore the purl's name."""
    return re.sub("[-_.]+", "-", name).lower()


def clean(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def collapse(value: Any, limit: int = DESIGNATION_LIMIT) -> str:
    """One-line a free-text field verbatim. Whitespace runs are folded, no word changes."""
    return " ".join(clean(value).split())[:limit]


def read_pins(repo: Path) -> list[dict[str, Any]]:
    """Every ``name==version`` pin in both requirement files, with its declaring line."""
    pins: list[dict[str, Any]] = []
    for rel in PIN_FILES:
        path = repo / rel
        if not path.is_file():
            raise BuildError(f"declared pin file is missing: {rel}")
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            text = line.strip()
            if not text or text.startswith("#") or text.startswith("-"):
                # Blank, comment, or an option such as `-r requirements.txt`. An include is
                # not a dependency: counting one as one is how a pin census silently drifts.
                continue
            match = PIN_RX.match(text)
            if not match:
                raise BuildError(f"{rel}:{number}: not a name==version pin: {text!r}")
            name, version = match.groups()
            key = (pypi_name(name), version)
            if any(p["key"] == key for p in pins):
                raise BuildError(f"{rel}:{number}: pin {key[0]}=={key[1]} is declared twice")
            pins.append({"key": key, "name": name, "version": version,
                         "file": rel, "line": number})
    return pins


def filename_version(path: Path) -> str | None:
    """The version a snapshot file name declares, or None for an unversioned alias record."""
    stem = path.name[: -len(".json")]
    return None if "-" not in stem else stem.rsplit("-", 1)[1]


def read_cache(cache: Path) -> dict[str, dict[str, Any]]:
    """Load the snapshot records, keyed by normalised distribution name.

    An unversioned file -- the ``<name>.json`` latest alias the API also serves -- is accepted
    only when it agrees with the versioned record already in the directory. Anything else is a
    discrepancy that would otherwise pass into an inventory unnoticed.
    """
    records: dict[str, dict[str, Any]] = {}
    for path in sorted(cache.glob("*.json")):
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise BuildError(f"{path.name}: not readable JSON: {error}") from error
        info = document.get("info") if isinstance(document, dict) else None
        if not isinstance(info, dict) or not clean(info.get("name")) or not clean(info.get("version")):
            raise BuildError(f"{path.name}: no info.name/info.version; not a PyPI API record")
        key = pypi_name(info["name"])
        entry = {"path": path, "document": document, "info": info,
                 "name": clean(info["name"]), "version": clean(info["version"]),
                 "file_version": filename_version(path)}
        if entry["file_version"] is None:
            known = records.get(key)
            if known is None:
                raise BuildError(f"{path.name}: an unversioned record with no versioned partner")
            if known["version"] != entry["version"]:
                raise BuildError(f"{path.name}: latest alias reports {entry['version']} but "
                                 f"{known['path'].name} reports {known['version']}")
            continue
        if key in records:
            raise BuildError(f"{path.name}: two versioned records for {key}")
        filed = pypi_name(path.name[: -len(".json")].rsplit("-", 1)[0])
        if filed != key:
            raise BuildError(f"{path.name}: filed under {filed!r} but info.name is "
                             f"{pypi_name(info['name'])!r}")
        records[key] = entry
    return records


def designate(value: Any) -> tuple[str, str, int, str]:
    """Classify one metadata field as a designation, a document, or absent.

    ``info.license`` is free text and upstreams use it inconsistently: some write ``MIT``,
    others write the entire license. A short value is copied verbatim. A long one is not
    copied at all -- it is fingerprinted with its length and digest -- because pasting
    third-party license bodies into this repository is what governance/README.md rules out,
    and truncating one mid-sentence would misquote it.
    """
    full = " ".join(clean(value).split())
    if not full:
        return "absent", "", 0, ""
    if len(full) > DESIGNATION_LIMIT:
        return "document", full, len(full), hashlib.sha256(full.encode("utf-8")).hexdigest()
    return "designation", full, len(full), hashlib.sha256(full.encode("utf-8")).hexdigest()


def license_view(info: dict[str, Any]) -> dict[str, Any]:
    """Turn one record's license metadata into BOM fields without interpreting it.

    Four signals exist in the metadata and they are not interchangeable: a machine-readable
    ``license_expression``, a free-text ``license`` string, the file names in
    ``license_files`` and the ``License ::`` classifiers. Only the first two can become a
    license entry, and only as a verbatim designation. A file name or a classifier is
    recorded as itself; no code path here maps a name onto an SPDX identifier, composes an
    expression out of classifiers, or otherwise decides what a dependency's terms are.
    """
    files = sorted({collapse(f, 120) for f in (info.get("license_files") or []) if collapse(f, 120)})
    classifiers = sorted(c for c in (info.get("classifiers") or []) if LICENSE_CLASSIFIER.match(c))
    expression = designate(info.get("license_expression"))
    declared = designate(info.get("license"))
    if expression[0] != "absent":
        field, (shape, full, chars, sha) = "license_expression", expression
    elif declared[0] != "absent":
        field, (shape, full, chars, sha) = "license", declared
    else:
        field, (shape, full, chars, sha) = "none", ("absent", "", 0, "")
    kebab = field.replace("_", "-")
    if shape == "designation":
        signal = kebab
    elif shape == "document":
        signal = f"{kebab}-not-a-designation"
    else:
        # Nothing quotable. Shipping a LICENSE file or carrying a classifier is evidence that
        # terms exist somewhere; it is not a statement of what they are.
        signal = "license-files-or-classifiers-only" if (files or classifiers) else "none"
    terms = {"designation": TERMS_DESIGNATED, "document": TERMS_UNQUOTED}.get(shape, TERMS_NONE)
    return {"signal": signal, "field": field, "shape": shape, "full": full,
            "chars": chars, "sha256": sha, "files": files, "classifiers": classifiers,
            "terms": terms,
            # What the license entry carries: the copied designation, or the sentinel.
            "raw": full if shape == "designation" else TERMS_NONE}


def prop(name: str, value: str) -> dict[str, str]:
    return {"name": name, "value": value}


def properties_of(component: dict[str, Any]) -> dict[str, str]:
    return {p["name"]: p["value"] for p in component["properties"]}


def build_component(pin: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
    info = record["info"]
    view = license_view(info)
    name, version = pin["key"]
    purl = f"pkg:pypi/{name}@{version}"
    if view["shape"] == "designation" and view["field"] == "license_expression":
        # The upstream's own SPDX expression, copied. This is the only shape in which a
        # machine-readable expression reaches the inventory.
        licenses: list[dict[str, Any]] = [{"expression": view["raw"]}]
    else:
        # A free-text designation, a field this tool refused to quote, or no field at all.
        # All three go in `name`, the field the spec reserves for a string that is not an
        # SPDX identifier; `acknowledgement: declared` is claimed only for a copied one, and
        # never for the sentinel, which asserts nothing about any license at all.
        name_only: dict[str, Any] = {"name": view["raw"]}
        if view["shape"] == "designation":
            name_only["acknowledgement"] = "declared"
        licenses = [{"license": name_only}]
    raw_bytes = record["path"].read_bytes()
    summary = collapse(info.get("summary"))
    return {
        "type": "library",
        "name": pin["name"],
        "version": pin["version"],
        "bom-ref": purl,
        "purl": purl,
        # CycloneDX `scope` describes runtime reachability, not legality: 'excluded' is the
        # verification file's own claim that these rows are not reachable when authoring an
        # OAIF artifact. governance/README.md is explicit that reachability is not rights
        # clearance, which is what the sentinel on every row below records.
        "scope": "required" if pin["file"] == PIN_FILES[0] else "excluded",
        **({"description": summary} if summary else {}),
        "licenses": licenses,
        **({"externalReferences": refs} if (refs := references(info)) else {}),
        "properties": [
            prop(RIGHTS_KEY, TERMS_NONE),
            prop(TERMS_KEY, view["terms"]),
            prop(SIGNAL_KEY, view["signal"]),
            prop(RAWS_KEY, view["raw"]),
            prop(FIELD_KEY, view["field"]),
            prop("oaif:pypi:license-field-chars", str(view["chars"])),
            prop("oaif:pypi:license-field-sha256", view["sha256"] or "NONE-RECORDED"),
            prop("oaif:pypi:license-files", "; ".join(view["files"]) or "NONE-RECORDED"),
            prop("oaif:pypi:license-classifiers",
                 "; ".join(view["classifiers"]) or "NONE-RECORDED"),
            prop("oaif:pin:source", pin["file"]),
            prop("oaif:pin:line", str(pin["line"])),
            prop("oaif:pin:normalized-name", name),
            prop("oaif:pypi:requires-dist-count", str(len(info.get("requires_dist") or []))),
            prop("oaif:pypi:archive-count", str(len(record["document"].get("urls") or []))),
            prop("oaif:pypi:yanked", "true" if clean(info.get("yanked")) else "false"),
            prop("oaif:pypi:vulnerability-count",
                 str(len(record["document"].get("vulnerabilities") or []))),
            prop("oaif:pypi:last-serial", str(record["document"].get("last_serial"))),
            prop("oaif:snapshot:record-name", record["path"].name),
            prop("oaif:snapshot:record-bytes", str(len(raw_bytes))),
            prop("oaif:snapshot:record-sha256", hashlib.sha256(raw_bytes).hexdigest()),
        ],
    }


def references(info: dict[str, Any]) -> list[dict[str, str]]:
    """Only the index's own URLs: a package reference, not an upstream endorsement.

    The purl is not repeated here -- CycloneDX carries it in its own field, and the 1.6 schema
    has no `purl` external-reference type, so an attempt to list one is a validation error.
    """
    out = []
    for key, kind in (("package_url", "website"), ("release_url", "distribution")):
        url = clean(info.get(key))
        if url.startswith("https://pypi.org/"):
            out.append({"type": kind, "url": url})
    return out


def records_digest(records: dict[str, dict[str, Any]]) -> str:
    """One digest over the whole snapshot, so the tree names the evidence it read."""
    pairs = sorted((r["path"].name, hashlib.sha256(r["path"].read_bytes()).hexdigest())
                   for r in records.values())
    return hashlib.sha256(json.dumps(pairs, separators=(",", ":")).encode("utf-8")).hexdigest()


def serial_number(components: list[dict[str, Any]]) -> str:
    """Content-addressed BOM serial: deterministic, so a faithful rebuild does not churn it."""
    seed = json.dumps([c["bom-ref"] for c in components], separators=(",", ":"))
    return f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, 'urn:oaif:third-party-inventory:' + seed)}"


def build(cache: Path, snapshot_date: str, repo: Path = REPO) -> dict[str, Any]:
    pins = read_pins(repo)
    records = read_cache(cache)
    pinned = {p["key"][0]: p for p in pins}
    unmet = sorted(pinned[n]["file"] + ":" + n for n in pinned if n not in records)
    if unmet:
        raise BuildError("declared pins with no snapshot record: " + ", ".join(unmet))
    unmatched = sorted(records[n]["path"].name for n in records if n not in pinned)
    if unmatched:
        raise BuildError("snapshot records that match no declared pin: " + ", ".join(unmatched))
    for name, pin in pinned.items():
        record = records[name]
        if record["version"] != pin["version"]:
            raise BuildError(f"{pin['file']}:{pin['line']}: {pin['name']} is pinned to "
                             f"{pin['version']} but the snapshot reports {record['version']}")
        if record["file_version"] != record["version"]:
            raise BuildError(f"{record['path'].name}: file name and info.version disagree")
    components = [build_component(pin, records[pin["key"][0]])
                  for pin in sorted(pins, key=lambda p: (p["key"][0], p["key"][1]))]
    terms = sum(1 for c in components if properties_of(c)[TERMS_KEY] == TERMS_DESIGNATED)
    signals: dict[str, int] = {}
    statuses: dict[str, int] = {}
    for component in components:
        seen = properties_of(component)
        signals[seen[SIGNAL_KEY]] = signals.get(seen[SIGNAL_KEY], 0) + 1
        statuses[seen[TERMS_KEY]] = statuses.get(seen[TERMS_KEY], 0) + 1
    per_file = {rel: sum(1 for p in pins if p["file"] == rel) for rel in PIN_FILES}
    import oaif  # the single declared version authority, read rather than restated
    return {
        "bomFormat": "CycloneDX",
        "specVersion": SPEC_VERSION,
        "serialNumber": serial_number(components),
        "version": 1,
        "metadata": {
            "timestamp": f"{snapshot_date}T00:00:00Z",
            "tools": [{"vendor": "zarc-labs", "name": "build_third_party_inventory.py",
                       "version": oaif.__version__}],
            "component": {"type": "application", "name": "OAIF", "version": oaif.__version__,
                          "bom-ref": f"pkg:github/zarc-labs/oaif@{oaif.__version__}",
                          "properties": [prop(RIGHTS_KEY, TERMS_NONE)]},
            "properties": [
                prop("oaif:inventory:purpose",
                     "third-party dependency and license-declaration inventory (OAIF-QA-036)"),
                prop("oaif:inventory:non-claims",
                     "not a rights clearance, not an approval, not release evidence"),
                prop(RIGHTS_KEY, TERMS_NONE),
                prop("oaif:inventory:coverage",
                     "exactly the name==version pins of " + " and ".join(PIN_FILES)),
                prop("oaif:inventory:component-count", str(len(components))),
                prop("oaif:pin:requirements.txt", str(per_file[PIN_FILES[0]])),
                prop("oaif:pin:requirements-verification.txt", str(per_file[PIN_FILES[1]])),
                prop("oaif:inventory:license-terms-designated", str(terms)),
                prop("oaif:inventory:license-terms-not-designated", str(len(components) - terms)),
                prop("oaif:inventory:license-terms-census",
                     "; ".join(f"{k}={v}" for k, v in sorted(statuses.items()))),
                prop("oaif:inventory:license-signal-census",
                     "; ".join(f"{k}={v}" for k, v in sorted(signals.items()))),
                prop("oaif:inventory:graph",
                     "none: requirements declare direct pins only and this inventory resolves "
                     "nothing, so no dependency graph key is emitted at all"),
                prop("oaif:snapshot:source",
                     "Python Package Index JSON API, one record per pinned distribution"),
                prop("oaif:snapshot:fetched", snapshot_date),
                prop("oaif:snapshot:record-count", str(len(list(cache.glob("*.json"))))),
                prop("oaif:snapshot:fingerprinted-records", str(len(records))),
                prop("oaif:snapshot:alias-records",
                     str(len(list(cache.glob("*.json"))) - len(records))),
                prop("oaif:snapshot:records-sha256", records_digest(records)),
            ],
        },
        "components": components,
    }


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", type=Path, required=True,
                    help="directory of PyPI JSON API records named <name>-<version>.json")
    ap.add_argument("--snapshot-date", required=True, metavar="YYYY-MM-DD",
                    help="the date the snapshot records were fetched")
    ap.add_argument("--out", type=Path, default=HERE / OUT_NAME)
    args = ap.parse_args(argv)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.snapshot_date):
        ap.error("--snapshot-date must be YYYY-MM-DD")
    if not args.cache.is_dir():
        print(f"no snapshot directory at {args.cache}", file=sys.stderr)
        return 2
    try:
        bom = build(args.cache, args.snapshot_date)
    except BuildError as error:
        print(f"refusing to write an inventory: {error}", file=sys.stderr)
        return 2
    text = json.dumps(bom, indent=2, ensure_ascii=False) + "\n"
    args.out.write_bytes(text.encode("utf-8"))
    figures = {p["name"]: p["value"] for p in bom["metadata"]["properties"]}
    print(f"wrote {args.out}: {len(text.encode('utf-8'))} bytes, "
          f"{figures['oaif:inventory:component-count']} components, "
          f"{figures['oaif:inventory:license-terms-designated']} terms designated, "
          f"{figures['oaif:inventory:license-terms-not-designated']} not designated, "
          f"rights {figures[RIGHTS_KEY]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
