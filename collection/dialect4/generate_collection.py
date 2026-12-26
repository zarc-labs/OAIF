"""Materialize the admitted 4.0 declaration projection reproducibly."""
import argparse
import json
from pathlib import Path
from model import read_json, record_format
from project import project

HERE=Path(__file__).resolve().parent

def generated():
    manifest=read_json(HERE.parent/"manifest.json")
    files={}
    entries=[]
    for source in manifest["contract_paths"]:
        c=project(read_json(HERE.parent/source))
        doc=c.declaration()
        target="contracts/"+Path(source).name
        files[target]=json.dumps(doc,ensure_ascii=False,indent=2,sort_keys=True)+"\n"
        entries.append({"source":source,"projection":target,"identity":doc["identity"],
                        "member_count":len(doc["interactions"])})
    files["collection-index.json"]=json.dumps({"format":record_format("collection-index"),
      "status":"DRAFT_STRUCTURAL_PROJECTION","source_feature_count":len(manifest["feature_ids"]),
      "documents":entries},ensure_ascii=False,indent=2,sort_keys=True)+"\n"
    return files

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    outputs=generated()
    for target,data in outputs.items():
        p=HERE/target
        if args.check:
            if not p.is_file() or p.read_bytes()!=data.encode("utf-8"):
                raise SystemExit("projection drift: "+target)
        else:
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(data.encode("utf-8"))
    actual={p.relative_to(HERE).as_posix() for p in (HERE/"contracts").glob("*.json")}
    expected={p for p in outputs if p.startswith("contracts/")}
    if actual!=expected:
        raise SystemExit("unindexed projection files")
    print(f"{len(expected)} independent 4.0 documents; {'verified' if args.check else 'generated'}")

if __name__=="__main__": main()
