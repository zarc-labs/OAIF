"""Portable, contract-only verification. No provider, device, or simulation runtime."""
from pathlib import Path

from jsonschema import Draft202012Validator

from conformance import corpus, verify
from model import Contract, DIALECT_IDENTITY, record_format, read_json, require

HERE = Path(__file__).resolve().parent


def check():
    index = read_json(HERE / "collection-index.json")
    require(index["format"] == record_format("collection-index"), "wrong collection index format")
    schema = Draft202012Validator(read_json(HERE / "schema.json"))
    schema.check_schema(schema.schema)
    actual = {p.name for p in (HERE / "contracts").glob("*.json")}
    listed = [entry["projection"] for entry in index["documents"]]
    require(len(listed) == len(set(listed)) == len(actual), "collection inventory count mismatch")
    require(set(listed) == {f"contracts/{name}" for name in actual}, "collection inventory paths mismatch")
    members = cases = 0
    for entry in index["documents"]:
        doc = read_json(HERE / entry["projection"])
        schema.validate(doc)
        contract = Contract(doc)
        require(doc["identity"] == entry["identity"], "collection identity mismatch")
        require(doc["revision"] == "4.0.0", "wrong collection revision")
        require(len(doc["interactions"]) == entry["member_count"], "interaction count mismatch")
        members += entry["member_count"]
        cases += verify(contract, corpus(contract))
    study = read_json(HERE / "study-contract.json")
    schema.validate(study)
    declaration = Contract(study)
    fixture = (HERE / "conformance-corpus.jsonl").read_bytes()
    require(fixture == corpus(declaration).encode("utf-8"), "study corpus drift")
    study_cases = verify(declaration, fixture.decode("utf-8"))
    require((members, cases, study_cases) == (410, 820, 34), "collection case census mismatch")
    engineering = read_json(HERE / "engineering-contract.json")
    schema.validate(engineering)
    engineering_contract = Contract(engineering)
    engineering_fixture = (HERE / "engineering-conformance-corpus.jsonl").read_bytes()
    require(engineering_fixture == corpus(engineering_contract).encode("utf-8"), "engineering corpus drift")
    engineering_cases = verify(engineering_contract, engineering_fixture.decode("utf-8"))
    return len(listed), members, cases, study_cases, engineering_cases


if __name__ == "__main__":
    documents, members, cases, study_cases, engineering_cases = check()
    print(f"OAIF {DIALECT_IDENTITY} portable contract check: {documents} indexed declarations, "
          f"{members} members, {cases + study_cases + engineering_cases} value cases; "
          f"no provider execution.")
