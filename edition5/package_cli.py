"""Build a deterministic source zipapp and check it outside the checkout."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
SOURCES = ("author", "composition", "evolution", "model", "native", "observations", "streams", "quantities", "grammar")


def build(dest):
    with ZipFile(dest, "x") as archive:
        for name in SOURCES:
            path = name + ".py"
            archive.writestr(ZipInfo(path), (ROOT / path).read_bytes())
        archive.writestr(ZipInfo("__main__.py"), "from author import main\nmain()\n")
    return hashlib.sha256(dest.read_bytes()).hexdigest()


def smoke(dest):
    with tempfile.TemporaryDirectory() as work:
        sandbox = Path(work)
        if build(sandbox / "second.pyz") != hashlib.sha256(dest.read_bytes()).hexdigest():
            raise ValueError("zipapp differs on rebuild")

        def run(action, *args, success=True):
            cmd = [sys.executable, "-I", "-S", str(dest), action, *map(str, args)]
            result = subprocess.run(cmd, capture_output=True, cwd=work, text=True)
            if result.returncode != (0 if success else 1):
                raise ValueError(f"{action} failed: {result.stderr}")
            return result.stdout

        contract = ROOT / "exchange.json"
        key = "org.example.exchange@1.0.0"
        from grammar import grammar
        if json.loads(run("schema")) != grammar():
            raise ValueError("packaged schema drift")
        run("validate", contract)
        prefix = "org.example.units@1.0.0/"
        converted = run("convert", contract, "--source-type", prefix + "temperature",
                        "--target-type", prefix + "absolute", "--decimal", "22.1")
        if json.loads(converted) != "295.25":
            raise ValueError("unit conversion drift")
        if json.loads(run("normalize", contract)) != json.loads(contract.read_text()):
            raise ValueError("normalization drift")
        if key not in json.loads(run("inspect", contract)) or key not in run("card", contract):
            raise ValueError("missing module")
        run("compose", contract, "--view", ROOT / "view.json")
        run("generate", contract, "--output", sandbox / "generated")
        run("compare", contract, "--module", key, "--against", contract, "--next-module", key)
        trace = run("replay", ROOT / "stream.json", "--module", "org.example.telemetry@1.0.0",
                    "--traces", ROOT / "stream-trace.json")
        if json.loads(trace)["speed"]["delivered"] != 2:
            raise ValueError("replay mismatch")
        with open("source-cases.jsonl", encoding="utf-8") as cases:
            first = json.loads(next(cases))
            second = json.loads(next(cases))
        for case in (first, second):
            value = sandbox / "value.json"
            value.write_text(json.dumps(case["value"]), encoding="utf-8")
            run("value", Path("migrated.json").resolve(), "--member", case["interaction"],
                "--module", case["contract"] + "@" + case["revision"], "--input", value,
                success=case["expected"] == "accept")


if __name__ == "__main__":
    path = Path("oaif5.pyz").resolve()
    sha = build(path)
    smoke(path)
    Path("oaif5.sha256").write_text(sha + "  oaif5.pyz\n", encoding="ascii")
    print("Verified isolated Python zipapp", sha)
