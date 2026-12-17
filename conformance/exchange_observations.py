# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Exchange parsed observation review records with the JavaScript example."""
import json
from pathlib import Path
import subprocess
from conformance.observation import admit

ROOT = Path(__file__).resolve().parents[1]


def main():
    vectors = json.loads((ROOT / "test-vectors/draft-observation-v1.json").read_text(encoding="utf-8"))["vectors"]
    records = [vector["record"] for vector in vectors]
    request = json.dumps(records, allow_nan=False)
    result = subprocess.run(["node", str(ROOT / "conformance/exchange_observations.mjs")],
                            input=request, capture_output=True, text=True, check=True, timeout=15)
    received = json.loads(result.stdout)
    expected = [{"admitted": vector["expected"],
                 "record": record if vector["expected"] else None}
                for record, vector in zip(records, vectors)]
    if received != expected or any(admit(record) != vector["expected"]
                                   for record, vector in zip(records, vectors)):
        raise ValueError("review exchange differs from shared expectations")
    print(f"Cross-language observation exchange passed: {len(records)} records")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
