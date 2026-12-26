"""Trace inherited obligations to candidate tests without inheriting their verdicts."""
import re

# Explicit coverage links only. Numbers reference the inherited OAIF2 register.
COVERAGE = (
    ("structure", "grammar.py", "test_schema", "examples bad_contracts indexed_collection",
     [1, 6, 50, 68], "PRIMITIVE_AND_COMPOSITE_TYPES VALIDATION"),
    ("canonical", "model.py", "test_candidate", "roundtrip duplicate malformed",
     [3, 4], "SERIALIZATION DESERIALIZATION"),
    ("imports", "model.py", "test_candidate", "cycle missing_import",
     [5, 6, 76], ""),
    ("quantity", "quantities.py", "test_units", "temperature interval rational_scale mismatch",
     [8, 78], "UNITS_AND_RANGES EXACT_DECIMAL_AND_RATIONAL_VALUES"),
    ("values", "observations.py", "test_convert", "numbers optional",
     [7, 8, 31, 77], "SIGNED_AND_UNSIGNED_INTEGERS STRINGS_AND_BYTES RECORDS_AND_STRUCTURES"),
    ("collection", "convert.py", "test_convert", "collection unmapped_constraints",
     [34, 85], "IMPORT"),
    ("lifecycle", "model.py", "test_behavior", "trace_order error_and_timeout dead_end",
     [9, 10, 13, 14, 23], "ERRORS_AND_OUTCOMES LIFECYCLE_SEMANTICS TIMING_AND_QOS"),
    ("payload", "model.py", "test_behavior", "verticals shapes",
     [7, 9, 19, 21], "ARRAYS_AND_BOUNDED_SEQUENCES BOOLEAN ENUMERATIONS TENSORS_AND_MULTIDIMENSIONAL_DATA"),
    ("streams", "streams.py", "test_streams", "full instance_bound expired discard interleaved",
     [10, 12, 14, 83], "STREAMS"),
    ("profiles", "profile_review.py", "test_streams", "profile_review",
     [11, 33], ""),
    ("composition", "composition.py", "test_composition", "lock ambiguous wrong_role missing",
     [35, 51, 76, 97], ""),
    ("evolution", "evolution.py", "test_evolution", "directions interaction_and_import observation",
     [26, 84], "PROPERTIES VERSION_COMPATIBILITY"),
    ("mapping", "export_api.py", "test_api", "quantity provider_view refuse_invalid",
     [25, 42], "MAPPING EXPORT"),
    ("codegen", "native.py", "test_native", "exact overflow deterministic",
     [8, 98], "MODEL_OR_INTERFACE_GENERATION"),
    ("inventory", "inventory.py", "test_composition", "register",
     [36, 70], ""),
)


def matrix(register, log):
    links = {}
    for clause, artifact, suite, names, ids, caps in COVERAGE:
        refs = ["OAIF2-%03d" % i for i in ids] + ["CAP-" + s for s in caps.split()]
        for key in refs:
            for name in names.split():
                matched = [line for line in log if line.startswith("test_" + name + " (")
                           and "(" + suite + "." in line and line.endswith(" ... ok")]
                if len(matched) != 1:
                    raise ValueError(f"unverified test link {suite}.{name}")
                links.setdefault(key, []).append(dict(scope=clause,
                    artifact="edition5/" + artifact, result=matched[0]))
    rows = []
    seen = set()
    for row in register["rows"]:
        key = row["id"]
        if key in seen:
            raise ValueError("duplicate obligation " + key)
        seen.add(key)
        source = row["source"]
        if isinstance(source, str) and source.startswith("shared:"):
            match = re.fullmatch("shared:source/([0-9]+)", source)
            if not match:
                raise ValueError("unresolved source " + key)
            source = register["shared"]["source"][int(match[1])]
        evidence = links.get(key, [])
        rows.append(dict(id=key, kind=row["record_class"], title=row["title"],
            source=source, inherited_evidence=row["evidence"], inherited_clause=row["requirement_reference"],
            successor="5/" + row["record_class"] + "/" + key,
            candidate_evidence=evidence, approved_clause=None, independent=False,
            result="PARTIAL_REFERENCE_ONLY" if evidence else "NOT_ASSESSED", blocker="B-01"))
    if links.keys() - seen:
        raise ValueError("orphaned candidate test links " + str(sorted(links.keys() - seen)))
    return rows
