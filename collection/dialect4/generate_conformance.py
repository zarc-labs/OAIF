"""Materialize the independent OAIF 4.0.0 conformance corpora."""
import argparse
from pathlib import Path

from conformance import corpus, verify
from model import Contract, read_json

HERE = Path(__file__).resolve().parent
TARGETS = {
    "study-contract.json": "conformance-corpus.jsonl",
    "engineering-contract.json": "engineering-conformance-corpus.jsonl",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    total = 0
    for source, target in TARGETS.items():
        contract = Contract(read_json(HERE / source))
        content = corpus(contract)
        count = verify(contract, content)
        total += count
        path = HERE / target
        if args.check:
            if not path.is_file() or path.read_bytes() != content.encode("utf-8"):
                raise SystemExit(f"conformance corpus drift: {target}")
        else:
            path.write_bytes(content.encode("utf-8"))
        print(f"{count} portable conformance cases for {source}; "
              f"{'verified' if args.check else 'generated'}")
    print(f"{total} cases across {len(TARGETS)} declarations")


if __name__ == "__main__":
    main()