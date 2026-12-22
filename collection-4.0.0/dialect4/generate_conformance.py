"""Materialize the independent OAIF 4.0.0 study conformance corpus."""
import argparse
from pathlib import Path

from conformance import corpus, verify
from model import Contract, read_json

HERE = Path(__file__).resolve().parent
TARGET = HERE / "conformance-corpus.jsonl"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    contract = Contract(read_json(HERE / "study-contract.json"))
    content = corpus(contract)
    count = verify(contract, content)
    if args.check:
        if not TARGET.is_file() or TARGET.read_bytes() != content.encode("utf-8"):
            raise SystemExit("conformance corpus drift")
    else:
        TARGET.write_bytes(content.encode("utf-8"))
    print(f"{count} portable conformance cases; {'verified' if args.check else 'generated'}")


if __name__ == "__main__":
    main()
