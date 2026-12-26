"""Compare exact property value sets between revisions of one module."""
import json
from pathlib import Path
import sys

from quantities import kind
from model import decode, number, require, validate


def domain(bundle, prop):
    key, name = prop["type"].split("/")
    spec = bundle["modules"][key]["types"][name]
    return (kind(spec), spec["unit"]), *(number(spec[k]) for k in ("min", "max", "step"))


def subset(left, right):
    unit, low, high, step = left
    other, lower, upper, stride = right
    return (unit == other and lower <= low <= high <= upper
            and (low - lower) % stride == 0
            and (low == high or step % stride == 0))


def compare(old, new, before, after):
    validate(old)
    validate(new)
    require(before.split("@")[0] == after.split("@")[0], "E_IDENTITY")
    require(before in old["modules"] and after in new["modules"], "E_MODULE")
    a = old["modules"][before]["properties"]
    b = new["modules"][after]["properties"]
    result = {}
    for key in sorted(a.keys() | b.keys()):
        if key not in a or key not in b:
            result[key] = {"change": "added" if key in b else "removed"}
            continue
        x, y = domain(old, a[key]), domain(new, b[key])
        read = subset(y, x)
        write = subset(x, y)
        change = ("unit-unassessed" if x[0] != y[0] else
                  "equal" if read and write else "narrowed" if read else
                  "widened" if write else "incomparable")
        result[key] = {
            "change": change,
            "new_values_fit_old_reader": read,
            "old_writes_fit_new_provider": (
                None if a[key]["access"] == "read"
                else write and b[key]["access"] == "read-write"),
            "access_changed": a[key]["access"] != b[key]["access"],
            "default_changed": a[key]["default"] != b[key]["default"],
            "reference_changed": a[key]["type"] != b[key]["type"],
        }
    return result


def changes(left, right, path=""):
    """Return all changed JSON pointers, including presence and type differences."""
    if type(left) is type(right) is dict:
        for key in sorted(left.keys() | right.keys()):
            pointer = path + "/" + key.replace("~", "~0").replace("/", "~1")
            if key not in left or key not in right:
                yield {"path": pointer, "change": "added" if key in right else "removed"}
            else:
                yield from changes(left[key], right[key], pointer)
    elif type(left) is not type(right) or left != right:
        yield {"path": path, "change": "modified"}


def assessment(old, new, before, after):
    properties = compare(old, new, before, after)

    def dependencies(doc, key):
        pending, result = [key], {}
        while pending:
            current = pending.pop()
            if current not in result:
                result[current] = doc["modules"][current]
                pending.extend(result[current]["imports"])
        return result

    left, right = dependencies(old, before), dependencies(new, after)
    collisions = sorted(k for k in left.keys() & right.keys() if left[k] != right[k])
    delta = list(changes(left[before], right[after]))
    imports = list(changes({k: v for k, v in left.items() if k != before},
                           {k: v for k, v in right.items() if k != after}))
    verdict = ("REVISION_REUSED" if collisions else
               "REVIEW_REQUIRED" if delta or imports or before != after else "IDENTICAL")
    return dict(before=before, after=after, verdict=verdict,
                changed_at_same_revision=collisions, member_changes=delta,
                dependency_changes=imports, property_domains=properties)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit("usage: evolution.py OLD NEW BEFORE_ID AFTER_ID")
    try:
        docs = [decode(Path(p).read_text(encoding="utf-8")) for p in sys.argv[1:3]]
        print(json.dumps(assessment(*docs, *sys.argv[3:]), indent=2))
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
