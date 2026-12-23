"""Local file representation adapters; no runtime binding or transport claim."""
import csv
import io
import json
from model import canonical, require


def parse(text):
    def pairs(items):
        result = {}
        for k, v in items:
            require(k not in result, "duplicate JSON member")
            result[k] = v
        return result
    return json.loads(text, object_pairs_hook=pairs)


def encode_json(contract, type_name, value):
    contract.value(type_name, value)
    return canonical(value)


def decode_json(contract, type_name, text):
    return contract.value(type_name, parse(text))


def encode_table(contract, type_name, records):
    """OAIF-local CSV table: every present cell is a JSON value, blank means absent."""
    d = contract.declaration()["types"].get(type_name)
    require(d and d["form"] == "struct", "table requires struct")
    names = sorted(d["fields"])
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(names)
    for record in records:
        contract.value(type_name, record)
        writer.writerow([canonical(record[k]) if k in record else "" for k in names])
    return stream.getvalue()


def decode_table(contract, type_name, text):
    d = contract.declaration()["types"].get(type_name)
    require(d and d["form"] == "struct", "table requires struct")
    names = sorted(d["fields"])
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    require(next(reader, None) == names, "unexpected table header")
    rows = []
    for row in reader:
        require(len(row) == len(names), "wrong column count")
        record = {k: parse(v) for k,v in zip(names,row) if v != ""}
        rows.append(contract.value(type_name, record))
    return rows
