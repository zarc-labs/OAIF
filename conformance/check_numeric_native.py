"""Compile and evaluate the native review example against common vectors."""
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    fixture = json.loads((ROOT / "test-vectors/draft-numeric-v1.json").read_text())
    if fixture["status"] != "REVIEW_ONLY" or not fixture["vectors"]:
        raise ValueError("invalid review fixture")
    with tempfile.TemporaryDirectory() as directory:
        binary = Path(directory) / "numeric"
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                        str(ROOT / "examples/native/numeric_review.c"), "-o", str(binary)],
                       check=True)
        for vector in fixture["vectors"]:
            result = subprocess.run([str(binary), vector["operation"],
                                     *map(str, vector["args"])],
                                    check=True, capture_output=True, text=True, timeout=5)
            destination = vector["value"] if vector["status"] == "OK" else 123456789
            expected = f"{vector['status']} {destination}\n"
            if result.stdout != expected:
                raise ValueError(f"{vector['id']}: native outcome differs")
    print(f"C11 numeric review vectors passed: {len(fixture['vectors'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
