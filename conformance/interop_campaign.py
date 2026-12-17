# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Read-only, two-language review campaign; no product execution or authority."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from conformance.stateful import anchor, project
from conformance.envelope import CONTRACT, map_projection, register, consume, freshness
from conformance.envelope_json import encode
from conformance.negotiated import negotiate, admit_encoded

ROOT = Path(__file__).resolve().parents[1]


def pin():
    names = ("specifications/draft-observation-envelope-profile.md",
             "idl/draft-observation-envelope-v1.json",
             "schemas/draft-observation-envelope-v1.json",
             "specifications/draft-envelope-json-profile.md")
    identity = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in names}
    return hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(",",":")).encode()).hexdigest(), identity


def js_consume(raw):
    result = subprocess.run(["node", str(ROOT / "conformance/consume_envelope.mjs")],
                            input=raw, capture_output=True, check=True, timeout=15)
    return json.loads(result.stdout)


def campaign(consumer=js_consume):
    digest, identity = pin()
    registry = {(CONTRACT,"1.0.0"):digest}
    row = dict(revision="1.0.0", digest=digest,
               representations=["canonical-envelope-json"], offered=[], required=[])
    endpoint = dict(contract=CONTRACT,revisions=[row])
    results = []

    def check(name, actual, expected):
        if actual != expected:
            raise ValueError(f"{name}: actual {actual!r}, expected {expected!r}")
        results.append({"case":name,"actual":actual,"expected":expected,"status":"PASS"})

    outcome, context = negotiate(endpoint, endpoint, registry)
    check("negotiate",outcome,"OK")
    incompatible = dict(endpoint, revisions=[dict(row,revision="2.0.0")])
    check("incompatible-revision",negotiate(endpoint,incompatible,registry)[0],"INCOMPATIBLE")
    clock = anchor("clock.a","epoch.a",0,100,10,5,1000,15,20)
    streams = {}
    last = None
    for sequence, local, lost_source, expected in ((0,0,False,"synchronized"),
                                                      (1,6,False,"holdover"),
                                                      (2,21,True,"lost")):
        clock, projected = project(clock,local,lost_source)
        mapped = map_projection(projected)
        record = dict(contract=CONTRACT,revision="1.0.0",producer="producer.a",stream="stream.a",
                      quantity="ratio.a",build="build.a",configuration="config.a",epoch="epoch.a",
                      clock_domain="clock.a",sequence=sequence,clock=mapped,unit="1",
                      status="unavailable" if expected=="lost" else "available")
        if expected != "lost":
            record["value_ppm"] = 500000
        check(f"clock-{sequence}", mapped["quality"], expected)
        if sequence == 0:
            streams, registered = register(streams,record)
            check("explicit-stream-registration",registered,"OK")
        raw = encode(record)
        status, received = admit_encoded(context,raw,registry)
        check(f"canonical-admission-{sequence}",status,"OK")
        check(f"local-value-{sequence}",received,record)
        receipt = consumer(raw)
        expected_receipt = dict(status="OK",producer=record["producer"],stream=record["stream"],
                                epoch=record["epoch"],sequence=sequence,clock=mapped,
                                observation_status=record["status"],value_ppm=record.get("value_ppm"))
        check(f"javascript-receipt-{sequence}",receipt,expected_receipt)
        streams, accepted = consume(streams,received)
        check(f"sequence-{sequence}",accepted,"OK")
        last = record
    check("lost-freshness",freshness(last,"clock.a","epoch.a",122,10),"UNAVAILABLE")
    check("duplicate-sequence",consume(streams,last)[1],"OUT_OF_ORDER")
    raw = encode(last) + b" "
    check("noncanonical-local",admit_encoded(context,raw,registry)[0],"INVALID")
    check("noncanonical-javascript",consumer(raw),{"status":"INVALID"})
    return {"schema":"oaif.review-interoperability-campaign/1","scope":"REVIEW_ONLY",
            "normative_admission":False,"independent_qualification":"NOT RUN",
            "product_execution":"NOT RUN","contract_digest":digest,"inputs_sha256":identity,
            "results":results,"status":"PASS"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    report = campaign()
    raw = json.dumps(report,indent=2,sort_keys=True)+"\n"
    if args.output:
        args.output.write_text(raw,encoding="utf-8",newline="")
    print(f"Review interoperability checks passed: {len(report['results'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
