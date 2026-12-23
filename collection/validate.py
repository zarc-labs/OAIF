"""Offline OAIF 4.0 collection draft validator; no network or device access."""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--oaif-root", type=Path, default=HERE.parent)
args = parser.parse_args()
sys.path.insert(0, str(args.oaif_root.resolve()))
from oaif.contract import InvalidContract, load, validate
from oaif.value import validate_value

def require(condition, message):
    if not condition:
        raise ValueError(message)

def read_json(path):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, f"duplicate key: {path}: {key}")
            result[key] = value
        return result
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs)

def checked_path(relative, folder):
    path = HERE / relative
    require(path.resolve().parent == (HERE / folder).resolve(), f"bad path: {relative}")
    require(path.suffix == ".json" and not path.is_symlink(), f"bad file: {relative}")
    return path

def sample(contract, typ):
    if typ in ("uint32", "uint64"):
        return "1"
    if typ == "Id":
        return "synthetic:reference"
    if typ == "Label":
        return "synthetic"
    if typ == "Digest":
        return "00" * 32
    spec = contract["types"][typ]
    kind = spec["kind"]
    if kind == "scalar":
        return "1" if typ != "Fraction" else "1/2"
    if kind == "enum":
        return next(iter(spec["values"]))
    if kind == "sequence":
        return [sample(contract, spec["items"])]
    if kind == "record":
        return {key: sample(contract, field["type"]) for key, field in spec["fields"].items() if field["required"]}
    raise ValueError(f"unhandled sample type: {typ}")

def check_typed(contract, typ, value):
    """Collection-specific refinements beyond the existing dialect."""
    if typ in ("Id", "Label"):
        require(isinstance(value, str) and value.strip() == value and bool(value), f"{typ}: empty or padded")
    elif typ == "Digest":
        require(bool(re.fullmatch(r"[a-f0-9]{64}", value)), "digest must be 32 bytes")
    elif typ in contract["types"]:
        spec = contract["types"][typ]
        if spec["kind"] == "record":
            for key, v in value.items():
                check_typed(contract, spec["fields"][key]["type"], v)
            if "max_cell_temperature_c" in value and "min_cell_temperature_c" in value:
                from fractions import Fraction
                require(Fraction(value["min_cell_temperature_c"]) <= Fraction(value["max_cell_temperature_c"]), "temperature extrema inverted")
            if "heading_deg" in value:
                from fractions import Fraction
                require(0 <= Fraction(value["heading_deg"]) < 360, "heading outside [0,360)")
            if "covered_scenarios" in value and "target_scenarios" in value:
                require(int(value["covered_scenarios"]) <= int(value["target_scenarios"]), "covered exceeds target")
        elif spec["kind"] == "sequence":
            for v in value:
                check_typed(contract, spec["items"], v)
        elif spec["kind"] == "union":
            check_typed(contract, spec["variants"][value["tag"]], value["value"])

def check_observation(contract, member, payload):
    validate_value(contract, {"format": "oaif.value/3.0.0", "member": member, "value": payload})
    check_typed(contract, contract["members"][member]["type"], payload)

def refused(contract, member, payload):
    try:
        check_observation(contract, member, payload)
    except (InvalidContract, ValueError):
        return
    raise AssertionError(f"invalid value admitted: {contract['id']}::{member}")

def main():
    m = read_json(HERE / "manifest.json")
    expected = {f"{prefix}-N{i:02}" for prefix, count in (("OA",25),("ZA",25),("ST",40),("XR",15),("EM",18)) for i in range(1,count+1)}
    expected |= {f"VD-{i:02}" for i in range(1,37)}
    expected |= {f"FUT-WP-{prefix}-{i:02}" for prefix,count in (("OA",12),("ZA",14),("ST",14),("X",6)) for i in range(1,count+1)}
    require(len(m["feature_ids"]) == len(expected) and set(m["feature_ids"]) == expected, "manifest feature census mismatch")
    cross = read_json(HERE / m["standards_register"])
    families = cross["families"]
    inherited = read_json(args.oaif_root / "bindings/catalog.json")["entries"]
    require({e["id"] for e in cross["inherited_binding_targets"]} == {e["id"] for e in inherited} and len(cross["inherited_binding_targets"]) == len(inherited), "inherited target census mismatch")
    require(all(set(e["candidate_feature_ids"]) <= expected and e["candidate_feature_ids"] for e in cross["inherited_binding_targets"]), "unresolved inherited target mapping")
    contracts = {}
    for rel in m["contract_paths"]:
        require(rel not in contracts, f"duplicate contract path: {rel}")
        contract = load(checked_path(rel, "contracts"))
        validate(contract)
        require(contract["version"] == "4.0.0" and contract["format"] == "oaif/3.0.0", "wrong dialect/revision")
        contracts[rel] = contract
    require(len({c["id"] for c in contracts.values()}) == len(contracts), "duplicate contract identity")
    require(set(m["contract_paths"]) == {p.relative_to(HERE).as_posix() for p in (HERE/"contracts").glob("*.json")}, "unindexed contracts")
    require(set(m["trace_paths"]) == {p.relative_to(HERE).as_posix() for p in (HERE/"trace").glob("*.json")}, "unindexed trace files")
    seen, member_keys, urls, positives, negatives = set(), set(), set(), 0, 0
    for rel in m["trace_paths"]:
        for item in read_json(checked_path(rel, "trace"))["items"]:
            ident = item["id"]
            require(ident not in seen and item["url"] not in urls and item["scope"] and item["source_acceptance"], f"bad trace {ident}")
            require(item["disposition"] == "DRAFT_OBSERVATION_CONTRACT", f"unsupported disposition: {ident}")
            require(item["standards_families"] and set(item["standards_families"]) <= set(families), f"missing standards mapping {ident}")
            require(item["explanation"]["behavior_boundary"] and item["standard_mapping_status"] == "CANDIDATE_ONLY_NO_NORMATIVE_EQUIVALENCE", "bad explanation")
            seen.add(ident)
            urls.add(item["url"])
            contract = contracts[item["path"]]
            require(contract["id"] == item["contract_id"], f"bad identity {ident}")
            data_type = item["data_type"]
            fields = contract["types"][data_type]["fields"]
            require(set(fields) == set(item["field_semantics"]), f"field trace mismatch {ident}")
            require(all(v["required"] and item["field_semantics"][k]["type"] == v["type"] for k,v in fields.items()), f"field declaration mismatch {ident}")
            require(all(item["field_semantics"][k]["meaning"] and item["field_semantics"][k]["interpretation"] for k in fields), f"missing field explanation {ident}")
            member, event = item["member"], item["event"]
            require(contract["members"][member]["kind"] == "property" and contract["members"][member]["access"] == "read", "observation not read-only")
            require(contract["members"][event]["kind"] == "event" and contract["members"][member]["type"] == contract["members"][event]["type"], "event type mismatch")
            envelope = {"subject_id":"synthetic:subject", "source_id":"synthetic:source", "source_revision":"1.0.0", "clock_id":"synthetic:monotonic", "observed_at_ns":"1","semantic_profile_ref":"synthetic:profile","semantic_profile_digest":"00"*32,"observation_quality":"simulated"}
            data = sample(contract, data_type)
            available = {**envelope,"content":{"tag":"available","value":data}}
            unavailable = {**envelope,"content":{"tag":"unavailable","value":{"reason":"not_assessed"}}}
            for member_name in (member,event):
                key = item["path"], member_name
                require(key not in member_keys, f"duplicate member {key}")
                member_keys.add(key)
                for value in (available,unavailable):
                    check_observation(contract, member_name, value)
                    positives += 1
                variants = [
                    {**available,"unexpected":True},
                    {**available,"subject_id":""},
                    {**available,"semantic_profile_digest":"00"},
                    {**available,"observation_quality":"invented"},
                    {**envelope,"content":{"tag":"unavailable","value":{"reason":"invented"}}},
                    {**envelope,"content":{"tag":"available","value":{}}},
                    {**envelope,"content":{"tag":"future_unknown","value":{}}},
                ]
                for field, info in fields.items():
                    typ = info["type"]
                    if typ == "Digest" or typ == "Fraction" or typ == "State" or typ == "Id":
                        bad = {"Digest":"00","Fraction":"2","State":"invented","Id":""}[typ]
                        changed = copy.deepcopy(available)
                        changed["content"]["value"][field] = bad
                        variants.append(changed)
                for variant in variants:
                    refused(contract, member_name, variant)
                    negatives += 1
    require(seen == expected, "trace feature census mismatch")
    require(member_keys == {(p,n) for p,c in contracts.items() for n in c["members"]}, "untraced or missing members")
    print(f"{len(contracts)} contracts, {len(seen)} feature records, {len(member_keys)} members, {positives} positive and {negatives} negative cases passed; no runtime qualification.")

if __name__ == "__main__":
    main()
