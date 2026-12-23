"""One declared profile vocabulary, the schema blocks derived from it, and the drift gate.

The profile vocabulary is three disjoint things and this module keeps them apart:

* the *contract* profiles a review selects, declared once in schemas/profiles.json and read from
  there by oaif/contract.py, whose names and obligation columns appear nowhere else as a list;
* the *slice* profiles an interchange binds, declared by the registry of the layer that runs them:
  oaif/wire.PROFILES and oaif/models.PROFILES, plus the native group of
  oaif/profile_registry.py, which is the same table the quarantined tools/native.py re-exports;
* the register rows that pair a slice with a technology, whose union of those three groups is the
  invariant oaif/catalog.py checks on every read of bindings/catalog.json.

Authority stays where the work is done. A slice profile that no layer implements must not appear in
a plan schema, so the three layer registries remain the source for their groups: moving their names
into the contract registry would recreate the second declaration this module exists to remove, and
adding a native slice would again mean editing two files in lockstep.

Changed 2026-12-23 under owner decision G-3: this module may no longer reach a hardware-facing module
at load time, so the native group is read from ``oaif/catalog.py``, which re-exports the registry leaf
``oaif/profile_registry.NATIVE_PROFILES`` rather than a copy of it. The identity is asserted by
``tests/test_layer_contract.py``; the authority is unchanged because that table was always authored in
the registry leaf, and the quarantined lane's ``PROFILES`` was only ever a re-export of it.

What is generated is the *restatement* of those vocabularies inside the JSON Schemas: the profile
enums, the ``maxItems`` bounds that pair with them, and the ``required`` key lists that pair with
the width maps oaif/wire.py reads. Each block names its target file, its JSON Pointer and the
declaration its value comes from. Nothing else in a schema file is touched, and a target whose
committed bytes are not already the generator's own canonical form is refused rather than
reformatted, so regenerating changes the declared blocks and no whitespace, key order or
description anywhere else.

The ordering contract, stated because byte stability depends on it: every emitted list comes from
a declaration order Python guarantees - a dict literal's insertion order, or a document's own key
order - never from a set. oaif/models.py declines to rest on insertion order for the bytes of an
exported projection for the same reason, and here the artifact is checked in, so the rule is
stricter: hash randomisation and interpreter version must not reach a committed schema. ``verify``
is consequently reproducible under any PYTHONHASHSEED, which tests/test_profile_vocabulary.py
proves in subprocesses instead of asserting it in prose.

Closed-world meaning is unchanged. specification/profiles.md declares a fixed candidate profile set,
every schema still refuses a name outside it, and a contract still cannot select a profile the
registry does not carry. Extensibility here is a maintenance property and not a semantic one: a
profile author edits one declaration, regenerates, and a gate proves nothing diverged.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable

from . import models, wire
from .catalog import ALL_PROFILES, NATIVE_PROFILES
from .contract import (PROFILE_REGISTRY, PROFILE_REGISTRY_FILE, InvalidContract, ROOT, check_tree,
                       fail, invalidate_schema_registry, read_local_schema)

SCHEMA_DIR = "schemas"
INTERFACE_SCHEMA = "interface.schema.json"
CONSUMER_SCHEMA = "consumer-requirement.schema.json"
CATALOG_SCHEMA = "binding-catalog.schema.json"
MODEL_SCHEMA = "model-plan.schema.json"
NATIVE_SCHEMA = "native-plan.schema.json"
WIRE_SCHEMA = "wire-plan.schema.json"


class Block:
    """One schema location whose value this module owns: a file, a pointer, and a declaration."""

    __slots__ = ("name", "pointer", "value")

    def __init__(self, name: str, pointer: str,
                 value: Callable[[dict, Path], object]) -> None:
        self.name = name
        self.pointer = pointer
        self.value = value

    @property
    def id(self) -> str:
        return f"{SCHEMA_DIR}/{self.name}#{self.pointer}"


def contract_vocabulary(registry: dict) -> list:
    """The contract profile names, in registry declaration order."""
    return list(registry)


def slice_vocabulary() -> list:
    """Every executable slice profile, in the order oaif/catalog.py composes its three groups."""
    return list(ALL_PROFILES)


def map_keys(name: str, path: str, root: Path) -> list:
    """The property keys of a map a committed schema declares, in that document's own order."""
    node: Any = read_stable(name, root)
    for part in path.split("/"):
        if not isinstance(node, dict) or part not in node:
            fail("vocabulary", f"schemas/{name} declares no {part} at {path}")
        node = node[part]
    if not isinstance(node, dict) or not node.get("properties"):
        fail("vocabulary", f"schemas/{name} declares no {path} keys to derive a required list from")
    return list(node["properties"])


DERIVED_BLOCKS: tuple[Block, ...] = (
    # The contract set: an interface selects profiles, and a consumer requirement names the
    # profiles its security posture needs. The schema enum and the paired maxItems are both
    # projections of the registry key list, so a new profile moves them together or the gate is red.
    Block(INTERFACE_SCHEMA, "/properties/profiles/items/enum",
          lambda registry, root: contract_vocabulary(registry)),
    Block(INTERFACE_SCHEMA, "/properties/profiles/maxItems",
          lambda registry, root: len(contract_vocabulary(registry))),
    # The consumer half names profiles through a $ref to the artifact-name definition rather than an
    # inline enum, so only the paired count is a restatement here. A requirement naming a profile
    # the registry does not carry is refused against the registry by oaif/interop.py.
    Block(CONSUMER_SCHEMA, "/properties/security/properties/profiles/maxItems",
          lambda registry, root: len(contract_vocabulary(registry))),
    # The register carries one slice profile per row, and a planned row carries none: the same
    # list, once nullable and once not, both projected from oaif/catalog.py's group union.
    Block(CATALOG_SCHEMA, "/properties/entries/items/properties/profile/enum",
          lambda registry, root: [None, *slice_vocabulary()]),
    Block(CATALOG_SCHEMA, "/properties/entries/items/allOf/0/then/properties/profile/enum",
          lambda registry, root: slice_vocabulary()),
    Block(MODEL_SCHEMA, "/properties/profile/enum", lambda registry, root: list(models.PROFILES)),
    Block(NATIVE_SCHEMA, "/properties/profile/enum", lambda registry, root: list(NATIVE_PROFILES)),
    Block(WIRE_SCHEMA, "/properties/profile/enum", lambda registry, root: list(wire.PROFILES)),
    # A width map's ``required`` list restates the keys the same document declares. The widths and
    # bases themselves are authored in the schema and read by oaif/wire.py, which refuses a profile
    # carrying no width basis or two of them, so deriving the list from its own sibling keeps the
    # pair honest without inventing or dropping a bound.
    Block(WIRE_SCHEMA, "/$defs/slice_bounds/properties/fixed_width_octets/required",
          lambda registry, root: map_keys(WIRE_SCHEMA, "$defs/slice_bounds/properties/"
                                         "fixed_width_octets", root)),
    Block(WIRE_SCHEMA, "/$defs/slice_bounds/properties/max_width_octets/required",
          lambda registry, root: map_keys(WIRE_SCHEMA, "$defs/slice_bounds/properties/"
                                         "max_width_octets", root)),
    Block(WIRE_SCHEMA, "/$defs/slice_bounds/properties/octet_bounded_profiles/required",
          lambda registry, root: map_keys(WIRE_SCHEMA, "$defs/slice_bounds/properties/"
                                         "octet_bounded_profiles", root)),
)

# Pointers under which a profile name is not a restatement of the profile vocabulary, and so is not
# a generator target. Every prefix is asserted to still address committed content by
# tests/test_profile_vocabulary.py, so an exemption cannot outlive the homograph that caused it.
HOMOGRAPH_EXEMPTIONS: dict[str, str] = {
    f"{SCHEMA_DIR}/{PROFILE_REGISTRY_FILE}#/profiles":
        "the declaration itself: the row keys, the facets a row requires, the state mode a row "
        "pins and the profiles a row conflicts with",
    f"{SCHEMA_DIR}/{INTERFACE_SCHEMA}#/$defs/facets/properties/state/oneOf":
        "the state facet's own mode vocabulary, cross-checked against the state-mode profiles the "
        "registry declares",
    f"{SCHEMA_DIR}/{INTERFACE_SCHEMA}#/$defs/facets/properties/timing/properties/clock/"
    "properties/kind/enum":
        "a clock kind describing a simulated clock, not a profile",
    f"{SCHEMA_DIR}/{INTERFACE_SCHEMA}#/$defs/facets/properties/distribution/properties/scope/enum":
        "a distribution scope naming a cloud deployment, not a profile",
}


def escape_token(token: str) -> str:
    return token.replace("~", "~0").replace("/", "~1")


def split_pointer(pointer: str) -> list[str]:
    if not pointer.startswith("/"):
        fail("vocabulary", f"{pointer!r} is not an absolute JSON Pointer")
    return [part.replace("~1", "/").replace("~0", "~") for part in pointer[1:].split("/")]


def locate(document: Any, pointer: str, where: str) -> tuple[dict, str]:
    """The (object, key) pair a pointer addresses, refusing a path the file does not declare.

    A missing intermediate means the schema changed shape, which is a structural edit a reviewer
    should see as such: silently creating the path would let regeneration add a block no schema
    change asked for, and the check-mode gate would then be green over a document nobody authored.
    """
    node = document
    parts = split_pointer(pointer)
    for part in parts[:-1]:
        if isinstance(node, list):
            if not part.isdigit() or int(part) >= len(node):
                fail("vocabulary", f"{where} navigates a list with {part!r}")
            node = node[int(part)]
        elif isinstance(node, dict) and part in node:
            node = node[part]
        else:
            fail("vocabulary", f"{where} addresses {pointer}, which the committed schema does not "
                              "declare; a generated block is regenerated, not introduced")
        if isinstance(node, str):
            fail("vocabulary", f"{where} addresses {pointer} through a scalar value")
    if not isinstance(node, dict) or not isinstance(parts[-1], str):
        fail("vocabulary", f"{where} does not address an object member")
    return node, parts[-1]


def canonical_bytes(document: Any) -> bytes:
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def read_stable(name: str, root: Path = ROOT) -> dict:
    """A schema file in exactly the form this module writes, or a refusal.

    Every committed schema in this tree is already two-space-indented LF-terminated JSON with one
    trailing newline, so a whole-file round trip is byte-identical for every byte this module does
    not own. A file that stops being in that form is refused instead of silently reformatted: a
    generator that also rewrote layout would turn a one-line vocabulary change into a whole-file
    diff no reviewer can check line by line.
    """
    path = Path(root) / SCHEMA_DIR / name
    try:
        raw = path.read_bytes()
    except OSError as exc:
        fail("vocabulary", f"schemas/{name} is unreadable ({exc.strerror}); the generator rewrites "
                          "the repository's own schemas, so run it from a full checkout")
    try:
        document = json.loads(raw.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        fail("vocabulary", f"schemas/{name} does not parse as JSON: {str(exc)[:160]}")
    if raw != canonical_bytes(document):
        fail("vocabulary", f"schemas/{name} is not in the generator's canonical JSON form, so "
                          "regenerating its profile blocks would also reformat the file")
    return document


def derived_blocks(registry: dict | None = None, root: Path = ROOT) -> dict[str, list]:
    """Every generated value, grouped by target file, computed from the declarations alone."""
    rows = PROFILE_REGISTRY if registry is None else registry
    if not isinstance(rows, dict) or not rows:
        fail("vocabulary", "the profile vocabulary declares no contract profile")
    check_tree(rows)
    for name, entry in rows.items():
        if not isinstance(entry, dict) or not entry.get("required_facets"):
            fail("vocabulary", f"profile {name!r} declares no required facet")
    out: dict[str, list] = {}
    for block in DERIVED_BLOCKS:
        out.setdefault(block.name, []).append((block.pointer, block.value(rows, root)))
    return out


def rendered(name: str, values: list, root: Path = ROOT) -> bytes:
    """The exact bytes schemas/name would carry with its derived blocks applied."""
    document = read_stable(name, root)
    for pointer, value in values:
        container, key = locate(document, pointer, f"{SCHEMA_DIR}/{name}{pointer}")
        if key not in container:
            fail("vocabulary", f"{SCHEMA_DIR}/{name}{pointer} is absent; the generator owns a block "
                              "the schema no longer declares")
        container[key] = value
    return canonical_bytes(document)


def render(root: Path = ROOT, registry: dict | None = None) -> dict[str, bytes]:
    """file -> generated bytes, for every file a derived block writes."""
    blocks = derived_blocks(registry, root)
    return {name: rendered(name, values, root) for name, values in sorted(blocks.items())}


def drift(root: Path = ROOT, registry: dict | None = None) -> list[str]:
    """Files whose committed bytes are not what the declarations generate."""
    changed = []
    for name, blob in render(root, registry).items():
        if (Path(root) / SCHEMA_DIR / name).read_bytes() != blob:
            changed.append(f"{SCHEMA_DIR}/{name}")
    return changed


def stray_profile_literals(registry: dict | None = None, root: Path = ROOT) -> list[str]:
    """Profile-name literals in schemas/ that no generated block owns and no exemption explains.

    This is the whole-tree half of the gate. ``drift`` proves the locations this module writes agree
    with the declarations; this proves the schema tree states no profile name anywhere else, which
    is the failure mode a hand-maintained enum always carried: a vocabulary in a schema that no
    regeneration will ever correct, discovered only when the two lists disagree in production.
    """
    rows = PROFILE_REGISTRY if registry is None else registry
    names = set(rows) | set(ALL_PROFILES)
    owned = {f"{SCHEMA_DIR}/{block.name}#{block.pointer}" for block in DERIVED_BLOCKS}
    found: list[str] = []

    def walk(node: Any, trail: str, name: str) -> None:
        if isinstance(node, dict):
            for key, child in node.items():
                here = f"{trail}/{escape_token(key)}"
                if isinstance(child, str) and child in names:
                    found.append(f"{SCHEMA_DIR}/{name}#{here}")
                walk(child, here, name)
        elif isinstance(node, list):
            for index, child in enumerate(node):
                here = f"{trail}/{index}"
                if isinstance(child, str) and child in names:
                    found.append(f"{SCHEMA_DIR}/{name}#{here}")
                walk(child, here, name)

    for path in sorted((Path(root) / SCHEMA_DIR).glob("*.json")):
        walk(json.loads(path.read_text(encoding="utf-8")), "", path.name)

    def covered(location: str) -> bool:
        # A generated list owns every item inside it, and an exemption owns its whole subtree.
        return any(location == owner or location.startswith(owner + "/")
                   for owner in (*owned, *HOMOGRAPH_EXEMPTIONS))

    return sorted(location for location in found if not covered(location))


def count_report() -> dict[str, int]:
    """The vocabulary sizes the generated blocks carry, measured from the declarations."""
    return {"contract_profiles": len(PROFILE_REGISTRY),
            "wire_slices": len(wire.PROFILES),
            "model_slices": len(models.PROFILES),
            "native_slices": len(NATIVE_PROFILES),
            "slice_profiles": len(ALL_PROFILES),
            "generated_blocks": len(DERIVED_BLOCKS),
            "generated_files": len({block.name for block in DERIVED_BLOCKS})}


def verify(root: Path = ROOT) -> dict[str, Any]:
    """The check-mode report: in sync, or every file regeneration would change."""
    changed = drift(root)
    strays = stray_profile_literals(root=root)
    return {"status": "IN_SYNC" if not changed and not strays else "DRIFT",
            "drift": changed,
            "underived_literals": strays,
            "blocks": sorted(block.id for block in DERIVED_BLOCKS),
            "homograph_exemptions": sorted(HOMOGRAPH_EXEMPTIONS),
            **count_report()}


def write(root: Path = ROOT) -> dict[str, Any]:
    """Regenerate the derived blocks in place, then re-check the written tree.

    A registry is a reading of files, not a watcher of them, so rewriting a schema here leaves any
    cached reading of the old bytes behind. The re-check below must not be that stale reading, so
    every root's registry is released when anything was written: the cache keys on the process's
    own repository root, which is not necessarily ``root``, so naming one root could release an
    entry nobody is about to read. Nothing is dropped when the tree was already in sync.
    """
    blocks = render(root)
    written = []
    for name, blob in blocks.items():
        path = Path(root) / SCHEMA_DIR / name
        if path.read_bytes() != blob:
            path.write_bytes(blob)
            written.append(f"{SCHEMA_DIR}/{name}")
    dropped = invalidate_schema_registry() if written else 0
    report = verify(root)
    return {**report, "written": written, "registry_entries_dropped": dropped,
            "status": "WRITTEN" if report["status"] == "IN_SYNC" else "DRIFT_REMAINS"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m oaif.vocabulary",
        description="Report drift in the schema blocks derived from the declared profile "
                    "vocabularies, or regenerate them with --write. This asserts no approval "
                    "of anything.")
    parser.add_argument("--write", action="store_true",
                        help="regenerate the derived blocks in place, then re-check the tree")
    args = parser.parse_args(argv)
    try:
        report = write() if args.write else verify()
    except InvalidContract as exc:
        print(f"OAIF vocabulary gate refused: {exc}", file=sys.stderr)
        return 2
    sys.stdout.buffer.write(canonical_bytes(report))
    return 0 if report["status"] in ("IN_SYNC", "WRITTEN") else 2


if __name__ == "__main__":
    raise SystemExit(main())
