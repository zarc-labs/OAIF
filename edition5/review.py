"""Collect revision-bound review evidence. Never grants release authority."""
import ast
import json
import os
from pathlib import Path
import subprocess

from inventory import read
from profile_review import dispositions

OUT = Path("release-review")


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def save(name, value):
    (OUT / (name + ".json")).write_text(json.dumps(value, sort_keys=True, indent=2) + "\n",
                                        encoding="utf-8")


def lane(path):
    if path.startswith("edition5/"):
        return "experimental", "A"
    if path.startswith(("governance/", "legal/")):
        return "governance", "L"
    if path.startswith(("collection/", "schemas/", "specification/")):
        return "prior-edition", "H"
    if path.startswith(("tests/", ".github/")):
        return "verification", "J"
    if path.startswith(("bindings/", "sdk/")):
        return "representation", "G"
    if path.endswith(".md"):
        return "documentation", "K"
    return "inherited", "B"


def collect():
    OUT.mkdir(exist_ok=True)
    sha = git("rev-parse", "HEAD")
    repo = os.environ["GITHUB_REPOSITORY"]
    run = os.environ["GITHUB_RUN_ID"]
    link = f"https://github.com/{repo}/actions/runs/{run}"
    context = dict(candidate=sha, tree=git("rev-parse", "HEAD^{tree}"),
                   version=Path("VERSION").read_text().strip(), repository=repo,
                   ref=os.environ["GITHUB_REF"], trigger=os.environ["GITHUB_EVENT_NAME"],
                   run=link, job=os.environ["GITHUB_JOB"], verdict="NO-GO",
                   review="Project-authored evidence collection. No independent sign-off.",
                   reference="b3ca6031bb3332088b571b04a903b5566852548c")
    save("01-summary", context)
    inspection = read("tree-audit.json")["files"]
    files = []
    for path in git("ls-files", "-z").rstrip("\0").split("\0"):
        kind, area = lane(path)
        files.append(dict(repository=repo, path=path, classification=kind, lane=area,
                          finding=area + "-01", clause=None, owner=None, scope="tracked",
                          evidence=f"https://github.com/{repo}/blob/{sha}/{path}",
                          status="FLAGGED" if inspection[path]["issues"] else "MACHINE_CHECKED",
                          inspection=inspection[path], substantive_review="NOT_ASSESSED"))
    save("02-files", files)
    issues = read("edition5/review-findings.json")
    save("03-issues", issues)
    records = read("governance/completion-register.json")["rows"]
    save("04-trace", [dict(id=r["id"], kind=r["record_class"], title=r["title"],
          source=r["source"], inherited_evidence=r["evidence"], clause=None,
          method="inherited register reconciliation", result="NOT_ASSESSED",
          independent=False, blocker="B-01", successor="5/" + r["record_class"] + "/" + r["id"])
          for r in records])
    inventory = read("successor.json")
    save("05-ownership", dict(
        authority="4.0 candidate remains public. No approved edition 5 grammar.",
        experiment="edition5/model.py", historical_profiles=read("schemas/profiles.json"),
        profile_dispositions=dispositions(), candidate_profiles=["stream@1", "bounded@1", "monotonic@1", "virtual@1", "lifecycle@1", "observations@1"],
        composition="Exact references and locks only", evolution="Changed paths and quantity domains",
        boundaries=read("edition5/review-boundaries.json"),
        migration=read("migration.json"), index=inventory["successors"]))
    bindings = read("binding-results.json")
    targets = inventory["targets"]
    for key, row in targets.items():
        row.update(level=None, independent=False, promoted=False, blocker="G-01")
        if key in bindings["results"]:
            row.update(level="L2", fidelity="RESTRICTED", direction="round-trip",
                       result=bindings["results"][key], evidence="binding-results.json",
                       scope=bindings["scope"], exclusions=["transport", "delivery", "native peer"])
        elif key in ("HTTP-OPENAPI", "ASYNCAPI", "PROTOBUF"):
            row.update(level="L2", fidelity="RESTRICTED", result="reference only",
                       direction="round-trip" if key == "PROTOBUF" else "export",
                       scope={"PROTOBUF": "same-schema proto2 values", "HTTP-OPENAPI": "3.1.1 reads",
                              "ASYNCAPI": "3.0.0 provider message descriptions"}[key],
                       evidence=link, exclusions=["network", "independent implementation"])
        else:
            row.update(fidelity="NOT_ASSESSED")
    save("06-targets", targets)
    sdk = {"C": "C11 fixed point", "C++": "C++17 fixed point", "Rust": "2021 fixed point",
           "TypeScript": "ES2020 fixed point", "JavaScript": "decoded values", "Python": "source CLI"}
    tree = ast.parse(Path("edition5/author.py").read_text())
    commands = next(ast.literal_eval(k.value) for k in ast.walk(tree)
                    if isinstance(k, ast.keyword) and k.arg == "choices")
    save("07-tooling", dict(sdk={r["id"]: sdk.get(r["title"], "NOT_ASSESSED")
                                 for r in records if r["record_class"] == "language_sdk"},
                            source_commands=commands, platform=os.environ["RUNNER_OS"],
                            compilers=Path("generated/versions.txt").read_text().splitlines(),
                            package=dict(scope="Isolated Python CLI zipapp. No wheel qualification.",
                                         sha256=Path("oaif5.sha256").read_text().split()[0]),
                            generated=read("generated/vectors.json")))
    save("08-conformance", dict(context=context, bindings=bindings,
         tests=Path("review-tests.txt").read_text().splitlines(),
         dependencies=Path("review-packages.txt").read_text().splitlines(),
         external="BLOCKED_EXTERNAL", native_peers=[], independent_implementations=[],
         scope="Preceding portable steps only. Consult run and commit checks for final jobs and skips."))
    save("09-release", dict(release_notes="Unreleased experiment. No production or consumer approval.",
         website="NOT_ASSESSED", rights="BLOCKED_EXTERNAL", owner_approval="missing for edition 5",
         checklist=[i["remedy"] for i in issues], risks=["incomplete semantic coverage",
         "no independent peer proof", "no consumer cutover evidence"]))
    gates = {"G0":"A", "G1":"C", "G2":"F", "G3":"I", "G4":"H", "G5":"G",
             "G6":"J", "G7":"K", "G8":"L", "authority":"A", "trace":"B",
             "semantics":"D", "interoperability":"G", "consumer boundary":"H",
             "findings and CI":"K", "external assessment":"J", "metadata and approval":"L"}
    save("10-gates", {name:dict(status="BLOCKED" if area in "JHL" else "FAIL",
          finding=area + "-01", reason=next(i["actual"] for i in issues if i["id"] == area + "-01"))
          for name, area in gates.items()})
    print("NO-GO", sha, len(files), "files", len(records), "records", len(targets), "targets")


if __name__ == "__main__":
    collect()
