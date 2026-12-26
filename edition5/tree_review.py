"""Inspect every tracked blob, classify references and assemble current release inputs."""
import ast
import csv
import hashlib
import io
import json
from pathlib import Path
import posixpath
import re
import subprocess
import xml.etree.ElementTree as ET
import tomllib
from urllib.parse import unquote
from zipfile import ZipFile, ZipInfo

from model import decode

RECORDS = {"governance/normative-status.json", "governance/baseline-4.0.0.json",
           "governance/relocation/review-census-95d7343.csv",
           "governance/relocation/normative-status-ledger-seed.csv"}
PACKAGE = {"LICENSE", "NOTICE", "edition5/README.md", "edition5/exchange.json",
           "edition5/temperature.json", "edition5/traces.json", "edition5/view.json",
           "edition5/stream.json", "edition5/stream-trace.json"}
LINK = re.compile(r"(?<!!)\[[^\]\n]*\]\(([^)\s]+)\)")


def inspect(path, data, tracked):
    text = data.decode("utf-8")
    checks = ["utf8", "size", "sha256", "markers"]
    issues = []
    if not text.strip():
        issues.append("empty")
    if re.search(r"^(?:<{7} |>{7} )", text, re.M):
        issues.append("conflict marker")
    if path.endswith(".py"):
        ast.parse(text, filename=path)
        checks.append("python-ast")
    elif path.endswith(".json"):
        if path == "tck/fixtures/TCK-INVALID_INPUTS/refusal/duplicate-key.json":
            try:
                decode(text)
            except ValueError as exc:
                if str(exc) != "E_DUPLICATE":
                    raise
            else:
                raise ValueError("duplicate-key refusal vector is no longer negative")
            checks.append("expected-duplicate-rejection")
        else:
            decode(text)
            checks.append("json-unique-keys")
    elif path.endswith(".jsonl"):
        for line in text.split("\n"):
            if line.strip():
                decode(line)
        checks.append("json-lines")
    elif path.endswith(".xml"):
        ET.fromstring(data)
        checks.append("xml")
    elif path.endswith((".yaml", ".yml")):
        import yaml
        list(yaml.safe_load_all(text))
        checks.append("yaml")
    elif path.endswith((".mjs", ".js")):
        result = subprocess.run(["node", "--check", path], capture_output=True, timeout=30)
        if result.returncode:
            issues.append("JavaScript syntax failure")
        checks.append("node-syntax")
    elif path.endswith(".toml"):
        tomllib.loads(text)
        checks.append("toml")
    elif path.endswith(".csv"):
        rows = csv.reader(io.StringIO(text), strict=True)
        width = len(next(rows))
        for row in rows:
            if len(row) != width:
                issues.append("CSV width at " + str(rows.line_num))
        checks.append("csv-width")
    elif path.endswith(".md"):
        prose = re.sub(r"`[^`\n]*`", lambda m: " " * len(m[0]), text)
        for match in LINK.finditer(prose):
            dest = unquote(match[1].split("#")[0].split("?")[0])
            if not dest or ":" in dest or dest.startswith("/") or dest.startswith("<"):
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), dest))
            if target not in tracked and not any(p.startswith(target + "/") for p in tracked):
                issues.append("link review line %d %s" % (text.count("\n", 0, match.start())+1, dest))
        checks.append("relative-markdown-links")
    return checks, issues


def audit():
    names = subprocess.check_output(["git", "ls-files", "-z"]).decode().rstrip("\0").split("\0")
    tracked = set(names)
    blobs = {name: Path(name).read_bytes() for name in names}
    register = decode(blobs["governance/normative-status.json"])["rows"]
    retired = decode(blobs["governance/relocation/retired-artifacts.json"])["artifacts"]
    retired_bytes = {entry["sha256"] for entry in retired}
    index = {}
    seen = {}
    for path, data in blobs.items():
        sha = hashlib.sha256(data).hexdigest()
        seen.setdefault(sha, []).append(path)
        try:
            checks, issues = inspect(path, data, tracked)
        except (ValueError, SyntaxError, csv.Error, StopIteration) as error:
            checks, issues = ["format-check"], [str(error)]
        if sha in retired_bytes:
            issues.append("retired blob")
        status = register.get(path, {}).get("status", "pending-classification")
        record = dict(size=len(data), sha256=sha, checks=checks, issues=issues, status=status)
        if status == "historical" or path.startswith(("research/", "governance/")):
            needle = Path(path).name.encode()
            refs = [p for p, content in blobs.items() if p != path and p not in RECORDS and needle in content]
            record["references"] = refs
            record["references_are_exhaustive"] = False
            if status == "historical" or not refs:
                print("USAGE", path, len(refs), ",".join(refs[:4]))
        if issues:
            print("FIND", path, len(issues), str(issues[:2])[:240])
        index[path] = record
    duplicates = [group for group in seen.values() if len(group) > 1]
    print("BLOB-CHECK", len(index), "duplicates", len(duplicates), "flags",
          sum(bool(record["issues"]) for record in index.values()))
    for group in duplicates:
        print("DUPLICATE", group)
    Path("tree-audit.json").write_text(json.dumps(dict(files=index, duplicates=duplicates),
                                                  sort_keys=True, indent=2) + "\n")
    return index


def package(index):
    files = sorted(PACKAGE)
    with ZipFile("oaif5-current.zip", "x") as archive:
        for path in files:
            meta = index[path]
            if meta["issues"] or meta["status"] in ("historical", "pending-classification"):
                raise ValueError("unapproved release input " + path)
            archive.writestr(ZipInfo(path), Path(path).read_bytes())
        for path in ("oaif5.pyz", "oaif5.sha256", "oaif5.schema.json"):
            archive.writestr(ZipInfo(path), Path(path).read_bytes())
    with ZipFile("oaif5-current.zip") as archive:
        if archive.testzip() or set(archive.namelist()) != PACKAGE | {"oaif5.pyz", "oaif5.sha256", "oaif5.schema.json"}:
            raise ValueError("unexpected distribution content")


if __name__ == "__main__":
    package(audit())
