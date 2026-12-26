"""Compare exact property value sets between revisions of one module."""
import json
from pathlib import Path
import sys

from model import decode, number, require, validate


def domain(bundle, prop):
    key, name = prop["type"].split("/")
    spec = bundle["modules"][key]["types"][name]
    return spec["unit"], *(number(spec[k]) for k in ("min", "max", "step"))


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


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit("usage: evolution.py OLD NEW BEFORE_ID AFTER_ID")
    try:
        docs = [decode(Path(p).read_text(encoding="utf-8")) for p in sys.argv[1:3]]
        print(json.dumps(compare(*docs, *sys.argv[3:]), indent=2))
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
