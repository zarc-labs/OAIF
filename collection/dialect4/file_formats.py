"""Additional offline OAIF-local file representations.

These codecs preserve the declared value shapes; no third-party automotive
format equivalence or transport binding is asserted.
"""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from model import ModelError, require, canonical
from bindings import parse


def _node(value):
    if value is None:
        return ET.Element("null")
    if type(value) is bool:
        node=ET.Element("boolean")
        node.text="true" if value else "false"
    elif type(value) is str:
        # Encode text as JSON so XML newline normalization cannot change it.
        node=ET.Element("text")
        # XML 1.0 cannot carry every Unicode scalar as literal character data. JSON
        # ASCII escaping preserves even those scalars and prevents newline normalization.
        node.text=json.dumps(value, ensure_ascii=True)
    elif type(value) is list:
        node=ET.Element("sequence")
        for item in value:
            node.append(_node(item))
    elif type(value) is dict:
        node=ET.Element("record")
        for key in sorted(value):
            field=ET.SubElement(node,"field",{"name":json.dumps(key, ensure_ascii=True)})
            field.append(_node(value[key]))
    else:
        raise ValueError("unsupported representation value")
    return node


def _value(node):
    require(not node.attrib and not (node.tail or "").strip(), "unexpected XML metadata")
    if node.tag in ("null","boolean","text"):
        require(len(node)==0,"unexpected XML children")
        if node.tag=="null":
            require(node.text in (None,""),"unexpected null content")
            return None
        if node.tag=="boolean":
            require(node.text in ("true","false"),"invalid boolean")
            return node.text=="true"
        value=parse(node.text or "")
        require(type(value) is str,"invalid text")
        return value
    require(not (node.text or "").strip(),"unexpected mixed content")
    if node.tag=="sequence":
        return [_value(child) for child in node]
    if node.tag=="record":
        result={}
        for field in node:
            require(field.tag=="field" and set(field.attrib)=={"name"} and len(field)==1
                    and not (field.text or "").strip() and not (field.tail or "").strip(),"invalid field")
            key=parse(field.attrib["name"])
            require(type(key) is str and key not in result,"invalid or duplicate field")
            result[key]=_value(field[0])
        return result
    raise ValueError("unknown XML node")


def encode_xml(contract, type_name, value):
    contract.value(type_name,value)
    return ET.tostring(_node(value),encoding="unicode",short_empty_elements=True)


class _NoDoctypeTreeBuilder(ET.TreeBuilder):
    def doctype(self, name, pubid, system):
        raise ModelError("DTD and entity declarations are not part of the local XML representation")


def decode_xml(contract, type_name, text):
    try:
        root = ET.fromstring(text, parser=ET.XMLParser(target=_NoDoctypeTreeBuilder()))
    except ET.ParseError as error:
        raise ModelError("malformed local XML representation") from error
    return contract.value(type_name, _value(root))


def encode_json_lines(contract, type_name, values):
    return "".join(canonical(contract.value(type_name,value))+"\n" for value in values)


def decode_json_lines(contract, type_name, text):
    # One value per line; the only empty file represents zero values.
    if not text:
        return []
    require(text.endswith("\n"),"incomplete record line")
    return [contract.value(type_name,parse(line)) for line in text[:-1].split("\n")]
