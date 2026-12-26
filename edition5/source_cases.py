"""Run in a separate process to isolate the edition 4 model namespace."""
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[1] / "collection" / "dialect4"
sys.path.insert(0, str(root))
from conformance import corpus, verify
from model import Contract, read_json

if __name__ == "__main__":
    for entry in read_json(root / "collection-index.json")["documents"]:
        source = Contract(read_json(root / entry["source"]))
        text = corpus(source)
        verify(source, text)
        sys.stdout.buffer.write(text.encode("utf-8"))
