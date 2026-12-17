"""Compile and evaluate the native review example against common vectors."""
import json
import random
from conformance.numeric import scale
from conformance.binary32 import convert
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    fixture = json.loads((ROOT / "test-vectors/draft-numeric-v1.json").read_text(encoding="utf-8"))
    if fixture["status"] != "REVIEW_ONLY" or not fixture["vectors"]:
        raise ValueError("invalid review fixture")
    binary32 = json.loads((ROOT / "test-vectors/draft-binary32-v1.json").read_text(encoding="utf-8"))
    if binary32["status"] != "REVIEW_ONLY" or not binary32["vectors"]:
        raise ValueError("invalid binary32 review fixture")
    with tempfile.TemporaryDirectory() as directory:
        binary = Path(directory) / "numeric"
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                        "-I", str(ROOT / "api"), str(ROOT / "examples/native/numeric_review.c"),
                        str(ROOT / "bindings/c/review_numeric.c"), "-o", str(binary)],
                       check=True)
        obj = Path(directory) / "binding.o"
        cpp = Path(directory) / "cpp"
        subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                        "-I", str(ROOT / "api"), "-c", str(ROOT / "bindings/c/review_numeric.c"),
                        "-o", str(obj)], check=True)
        subprocess.run(["c++", "-std=c++11", "-Wall", "-Wextra", "-Werror", "-pedantic",
                        "-I", str(ROOT / "api"), str(ROOT / "tests/native/review_numeric_api.cpp"),
                        str(obj), "-o", str(cpp)], check=True)
        subprocess.run([str(cpp)], check=True, timeout=5)
        for vector in fixture["vectors"]:
            result = subprocess.run([str(binary), vector["operation"],
                                     *map(str, vector["args"])],
                                    check=True, capture_output=True, text=True, timeout=5)
            destination = vector["value"] if vector["status"] == "OK" else 123456789
            expected = f"{vector['status']} {destination}\n"
            if result.stdout != expected:
                raise ValueError(f"{vector['id']}: native outcome differs")
        for vector in binary32["vectors"]:
            result = subprocess.run([str(binary), "binary32", str(vector["bits"])],
                                    check=True, capture_output=True, text=True, timeout=5)
            destination = vector["value"] if vector["status"] == "OK" else 123456789
            expected = f"{vector['status']} {destination}\n"
            if result.stdout != expected:
                raise ValueError(f"{vector['id']}: native binary32 outcome differs")
        rng = random.Random(20261215)
        for _ in range(128):
            a,b,d = (rng.randint(-(2**31),2**31-1),rng.randint(-(2**31),2**31-1),rng.randint(1,2**31-1))
            status,value = scale(a,b,d)
            result = subprocess.run([str(binary),"scale",str(a),str(b),str(d)],
                                    check=True,capture_output=True,text=True,timeout=5)
            if result.stdout != f"{status} {value if status=='OK' else 123456789}\n":
                raise ValueError("native differential scaling disagreement")
            bits = rng.getrandbits(32)
            status,value = convert(bits)
            result = subprocess.run([str(binary),"binary32",str(bits)],
                                    check=True,capture_output=True,text=True,timeout=5)
            if result.stdout != f"{status} {value if status=='OK' else 123456789}\n":
                raise ValueError("native differential binary32 disagreement")
    print("C11 deterministic differential checks passed: 256")
    print(f"C11 binary32 review vectors passed: {len(binary32['vectors'])}")
    print(f"C11 numeric review vectors passed: {len(fixture['vectors'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
