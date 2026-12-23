"""Interface description slices: a REQUIF attribute stamp, a Franca IDL definition.

This module owns 2 of the 50 native profiles: reqif_attribute_u32, franca_idl_u32.

A pass here is a reference-implementation observation made on the host. It is not an
independent, interoperability, hardware or approval claim.
"""

from __future__ import annotations
from oaif.contract import fail
from oaif.wire import checked_value
from tools.native_ceremony import _exchange_slice, _refused, _result, check_plan
from tools.native_evidence import measured


_REQIF_STAMP="2026-12-19T00:00:00"

def reqif_attribute_u32(contract,p,value):
    """Write one uint32 into a ReqIF document and re-read it with the pinned writer and parser."""
    p=check_plan(contract,p,"reqif_attribute_u32");n=checked_value(contract,p,value)
    import io
    from lxml import etree
    from pyreqif import pyreqif as model,rif
    observations=sorted({0,n})
    document=model.doc()
    document.addHeader({"identifier":"oaif-"+p["contract"]["sha256"][:12],"sourceToolId":"oaif-review",
                        "title":"OAIF uint32 review","creationTime":_REQIF_STAMP,"comment":"review only"})
    document.addDatatype({"identifier":"dt-u32","type":"string","longName":"unsigned32",
                          "lastChange":_REQIF_STAMP})
    document.addRequirementType({"identifier":"rt-u32","longName":"unsigned32 type",
                                 "lastChange":_REQIF_STAMP,
                                 "attr-u32":{"identifier":"attr-u32","type":"string","typeRef":"dt-u32",
                                             "lastChange":_REQIF_STAMP,"longName":"value",
                                             "multiValued":False}})
    for candidate in observations:
        document.addRequirement({"identifier":"req-%d"%candidate,"longName":"value-%d"%candidate,
                                 "typeRef":"rt-u32","lastChange":_REQIF_STAMP,
                                 "values":{"attr-u32":{"attributeRef":"attr-u32","type":"string",
                                                       "content":str(candidate)}}})
    stream=io.BytesIO()
    rif.dump(document,stream)
    encoded=stream.getvalue()
    for marker in (b"REQ-IF",b"DATATYPE-DEFINITION-STRING",b"SPEC-OBJECT-TYPE-REF",
                   b"ATTRIBUTE-VALUE-XHTML"):
        if marker not in encoded:
            fail("native","pinned ReqIF writer omitted the %s declaration"%marker.decode("ascii"))
    second=io.BytesIO()
    rif.dump(document,second)
    if second.getvalue()!=encoded:
        fail("native","pinned ReqIF writer is not deterministic for one document")
    stream.seek(0)
    parsed=rif.load(stream)
    if len(list(parsed.requirementList))!=len(observations):
        fail("native","re-parsed ReqIF document does not hold the review requirements")
    recovered={}
    for candidate in observations:
        item=parsed.getReqById("req-%d"%candidate).values[0].toDict()
        if item["attributeRef"]!="attr-u32" or item["type"]!="embeddedDoc":
            fail("native","re-parsed ReqIF attribute is not the pinned embedded value")
        recovered[candidate]="".join(etree.fromstring(item["content"]).itertext())
    if recovered!={candidate:str(candidate) for candidate in observations}:
        fail("native","ReqIF attribute values differ from the observations")
    # The dumped document, whether a second dump of it matched octet for octet, how many requirements
    # the re-parse reported and what it handed back for each are what this slice read off the writer
    # and the parser; the observation is only one of the values it recovered.
    measured("reqif_attribute_u32","the ReqIF document the pinned writer dumped and the parser re-read",n,
        dumped_octets=len(encoded),second_dump_identical=second.getvalue()==encoded,
        parsed_requirement_records=len(list(parsed.requirementList)),
        written_requirement_records=len(observations),
        recovered_identifiers=sorted(recovered),
        recovered_attribute_values=",".join(sorted(recovered.values())))
    return _result(contract,p,n)

_FRANCA="0.1.11"

def _franca_idl_pinned():
    """Refuse any franca-idl other than the pinned Franca IDL parser."""
    import importlib.metadata as metadata
    found=metadata.version("franca-idl")
    if found!=_FRANCA:
        fail("native",f"franca-idl {_FRANCA} is the pinned Franca IDL parser, found {found}")

def _franca_text(n):
    """One review interface and one support type collection carrying the observation in their literals."""
    dec=str(n)
    return ("package oaif.review\n"
            "<** @description: one synthetic uint32 observation **>\n"
            "interface Observation\n"
            "{\n"
            "    version\n"
            "    {\n"
            "        major "+dec+"\n"
            "        minor "+dec+"\n"
            "    }\n"
            "    attribute UInt32 value\n"
            "    attribute UInt32[] values\n"
            "    attribute oaif.review.Observation nested\n"
            "    typedef counterType is UInt32\n"
            "    typedef counterArray is UInt32[]\n"
            "    struct sample\n"
            "    {\n"
            "        UInt32 counter\n"
            "        Boolean available\n"
            "    }\n"
            "    method read\n"
            "    {\n"
            "        in\n"
            "        {\n"
            "            UInt32 request\n"
            "        }\n"
            "        out\n"
            "        {\n"
            "            UInt32 value\n"
            "            availability state\n"
            "        }\n"
            "    }\n"
            "    enumeration availability\n"
            "    {\n"
            "        DECIMAL = "+dec+"\n"
            "        HEXIMAL = 0x"+format(n,"X")+"\n"
            "        BINARY = 0b"+format(n,"b")+"\n"
            "        UNSPECIFIED\n"
            "    }\n"
            "}\n"
            "typeCollection support\n"
            "{\n"
            "    version { major "+dec+" minor "+dec+" }\n"
            "    typedef label is String\n"
            "}\n")

def _franca_read(text):
    """Parse a source string, answering with the file or with the exact refusal the pinned parser gave."""
    from franca_idl import FidlFile
    try:
        return FidlFile.new_from_string(text)
    except Exception as err:
        return f"refused as {type(err).__name__}: {err}"

def _franca_open(path):
    """Parse a path, answering with the file or with the exact refusal the pinned parser gave."""
    from franca_idl import FidlFile
    try:
        return FidlFile(str(path))
    except Exception as err:
        return f"refused as {type(err).__name__}: {err}"

def _franca_first(outcome):
    """The refusal text the pinned parser gave, or the marker that the source was accepted."""
    return outcome if isinstance(outcome,str) else "accepted"

def _franca_idl_exchange(n):
    """Carry one observation through the pinned Franca IDL model: package, version, members, literals and refusals."""
    _franca_idl_pinned()
    import franca_idl
    from franca_idl import FidlFile, load_fidl_project
    import tempfile
    from pathlib import Path
    dec=str(n)
    f=_franca_read(_franca_text(n))
    if isinstance(f,str):
        fail("native",f"the pinned parser refused the review interface, so the observation never reached the model: {f}")
    if sorted(franca_idl.__all__)!=sorted(("_respond_42","load_fidl_project","FidlFile","FidlTypeCollection",
                                            "FidlInterface","FidlVersion","FidlAnnotation","FidlAttribute","FidlStructure",
                                            "FidlVariableDeclaration","FidlTypeDef","FidlMethod","FidlEnumeration",
                                            "FidlEnumValue","FidlImportModel","FidlImportNamespace","FidlPackage")):
        fail("native",f"the pinned module now exports {sorted(franca_idl.__all__)} rather than the reviewed seventeen names")
    if int(franca_idl._respond_42())!=42:
        fail("native","the self-test helper the pinned module still exports no longer answers forty-two")
    if len(f.interfaces)!=1 or f.interfaces[0].name!="Observation":
        fail("native",f"the reviewed interface no longer arrives alone and named Observation; the file reports {[x.name for x in f.interfaces]}")
    if f.package.path!=["oaif","review"]:
        fail("native",f"the dotted package name now splits into {f.package.path} rather than the two segments oaif and review")
    if f.namespaces or f.import_models:
        fail("native",f"a source that declares no imports now reports {len(f.namespaces)} namespaces and {len(f.import_models)} imported models")
    if f.file_path is not None:
        fail("native",f"a source read from text still records a file path: {f.file_path!r}")
    iface=f.interfaces[0]
    if [(a.name,a.contents) for a in iface.annotations]!=[("description"," one synthetic uint32 observation ")]:
        fail("native",f"the annotation block now reads {[(a.name,a.contents) for a in iface.annotations]}; the measured model keeps the spaces around the content text")
    ver=iface.version
    if ver is None or ver.major!=n or ver.minor!=n:
        fail("native",f"the observation does not round-trip through the version block, which reports {None if ver is None else (ver.major,ver.minor)}")
    if type(ver.major) is not int or type(ver.minor) is not int:
        fail("native",f"the version fields now answer {type(ver.major).__name__} and {type(ver.minor).__name__} rather than integers")
    if [a.name for a in iface.attributes]!=["value","values","nested"]:
        fail("native",f"the attribute names now read {[a.name for a in iface.attributes]}")
    if [a.type_name for a in iface.attributes]!=["UInt32","UInt32[]","oaif.review.Observation"]:
        fail("native",f"the attribute types now read {[a.type_name for a in iface.attributes]}")
    if hasattr(iface.attributes[1],"is_array"):
        fail("native","an attribute now carries an array flag; the measured model keeps inline brackets inside the attribute type-name text alone")
    if [(t.name,t.type_name,t.is_array) for t in iface.typedefs]!=[("counterType","UInt32",False),("counterArray","UInt32",True)]:
        fail("native",f"the typedefs now read {[(t.name,t.type_name,t.is_array) for t in iface.typedefs]}; the measured model moves the inline brackets into the flag and keeps the bare type name")
    if [s.name for s in iface.structures]!=["sample"]:
        fail("native",f"the interface now holds the structures {[s.name for s in iface.structures]}")
    if [(c.name,c.type_name,c.is_array) for c in iface.structures[0].contents]!=[("counter","UInt32",False),("available","Boolean",False)]:
        fail("native",f"the structure members now read {[(c.name,c.type_name,c.is_array) for c in iface.structures[0].contents]}")
    if len(iface.methods)!=1 or iface.methods[0].name!="read":
        fail("native",f"the reviewed method no longer arrives alone and named read; the interface reports {[m.name for m in iface.methods]}")
    method=iface.methods[0]
    if [(p.name,p.type_name,p.is_array) for p in method.input_parameters]!=[("request","UInt32",False)]:
        fail("native",f"the input parameters now read {[(p.name,p.type_name,p.is_array) for p in method.input_parameters]}")
    if [(p.name,p.type_name,p.is_array) for p in method.output_parameters]!=[("value","UInt32",False),("state","availability",False)]:
        fail("native",f"the output parameters now read {[(p.name,p.type_name,p.is_array) for p in method.output_parameters]}")
    if [e.name for e in iface.enumerations]!=["availability"]:
        fail("native",f"the enumeration names now read {[e.name for e in iface.enumerations]}")
    values={v.name:v.value for v in iface.enumerations[0].values}
    if list(values)!=["DECIMAL","HEXIMAL","BINARY","UNSPECIFIED"]:
        fail("native",f"the enumeration members now read {list(values)} rather than the four reviewed names")
    if values["DECIMAL"]!=n or values["HEXIMAL"]!=n or values["BINARY"]!=n:
        fail("native",f"the three literal spellings of the observation no longer agree: {values}")
    if values["UNSPECIFIED"] is not None:
        fail("native",f"an enumeration member written without a value now reports {values['UNSPECIFIED']}; the measured model leaves it unset rather than counting from the member before it")
    if type(values["DECIMAL"]) is not int:
        fail("native",f"an enumeration literal now answers {type(values['DECIMAL']).__name__} rather than an integer")
    if len(f.type_collections)!=1:
        fail("native",f"the file now holds {len(f.type_collections)} type collections")
    coll=f.type_collections[0]
    if coll.name!="support" or coll.version is None or coll.version.major!=n or coll.version.minor!=n:
        fail("native",f"the support type collection no longer carries the observation in its version block: {coll.name}, {None if coll.version is None else (coll.version.major,coll.version.minor)}")
    if [(t.name,t.type_name) for t in coll.typedefs]!=[("label","String")]:
        fail("native",f"the type collection typedefs now read {[(t.name,t.type_name) for t in coll.typedefs]}")
    rendered=str(iface)
    if 'name: "Observation"' not in rendered or 'type_name: "UInt32[]"' not in rendered:
        fail("native","the debug text of the parsed interface no longer names it or no longer spells the inline-array attribute type it carries")
    if [a for a in dir(iface) if not a.startswith("_")]!=["annotations","attributes","enumerations","methods","name","structures","typedefs","version"]:
        fail("native",f"the parsed interface now exposes {[a for a in dir(iface) if not a.startswith('_')]} rather than the eight reviewed readers")
    if not _refused(lambda: setattr(iface,"name","altered"),"franca_idl"):
        fail("native","a parsed interface accepted a rewritten name; the measured model hands out read-only views of the parse")
    frozen=None
    try:
        setattr(iface,"name","altered")
    except AttributeError as err:
        frozen=str(err)
    if frozen!="attribute 'name' of 'franca_idl.FidlInterface' objects is not writable":
        fail("native",f"writing through a parsed interface now reports {frozen!r} rather than the reviewed refusal")
    wrong=None
    try:
        FidlFile.new_from_string(5)
    except TypeError as err:
        wrong=str(err)
    if wrong!="argument 'file_string': 'int' object cannot be converted to 'PyString'":
        fail("native",f"a source handed over as a number now reports {wrong!r} rather than the reviewed conversion refusal")
    if _franca_first(_franca_read(""))!='refused as ValueError: Could not parse source string: ""':
        fail("native",f"an empty source is now answered with {_franca_first(_franca_read(''))!r}")
    for label,src in (("a version block holding only a major","interface V { version { major "+dec+" } }"),
                      ("a version block holding only a minor","interface V { version { minor "+dec+" } }"),
                      ("a version block written minor first","interface V { version { minor 1 major 2 } }"),
                      ("an empty version block","interface V { version { } }"),
                      ("a version written in hexadecimal","interface V { version { major 0x10 minor 0 } }"),
                      ("a version written with a leading plus","interface V { version { major +7 minor 1 } }"),
                      ("the lower-case type collection keyword","typecollection T { }"),
                      ("a broadcast member","interface A { broadcast B { out UInt32 x } }"),
                      ("a field member","interface A { field UInt32 x }"),
                      ("a delegate member","interface A { delegate UInt32 x }"),
                      ("an interface extension","interface A { } interface B extends A { }"),
                      ("a fire-and-forget method","interface A { method m { fireandforget { UInt32 x } } }"),
                      ("a version block inside a structure","interface A { struct S { version { major 1 minor 0 } UInt32 x } }"),
                      ("a semicolon after a block","interface A { };"),
                      ("an unclosed block","interface A { "),
                      ("a name starting with a digit","interface 1A { }"),
                      ("an attribute without a name","interface A { attribute UInt32 }"),
                      ("an output block written before the input block","interface A { method m { out { UInt32 b } in { UInt32 a } } }"),
                      ("an import written after an interface",'interface A { }\nimport model "x.fidl"'),
                      ("an import list separated by commas",'import T,U from "x/y.fidl"\ninterface A { }'),
                      ("an unquoted imported model","import model x.fidl\ninterface A { }"),
                      ("an annotation block without a colon","<** @desc **>\ninterface A { }"),
                      ("a marker-style annotation","@md\nhello\ninterface A { }")):
        if not isinstance(_franca_read("package p\n"+src),str):
            fail("native",f"the pinned parser now accepts {label}, which was measured as outside the reviewed subset")
    if not isinstance(_franca_read("interface NoPackage { }"),str):
        fail("native","a source with no package declaration now parses; the measured grammar requires the package line before any block")
    lower=_franca_read("package p\ntypeCollection T { version { major "+dec+" minor "+dec+" } }")
    if isinstance(lower,str) or lower.type_collections[0].name!="T":
        fail("native",f"the camel-cased type collection spelling no longer parses to a named collection: {_franca_first(lower)}")
    noname=_franca_first(_franca_read("package p\ntypeCollection { }"))
    if noname.splitlines()[0]!="refused as ValueError: The Type collection requires a name":
        fail("native",f"a nameless type collection now reports {noname.splitlines()[0]!r} rather than the reviewed refusal")
    if noname.splitlines()[1:3]!=["package p","typeCollection { }"]:
        fail("native",f"the nameless-collection refusal no longer goes on to echo the offending source: {noname.splitlines()[1:3]!r}")
    echoed=_franca_first(_franca_read("package p\ninterface A { };"))
    if echoed!='refused as ValueError: Could not parse source string: "package p\\ninterface A { };"':
        fail("native",f"the grammar refusal no longer quotes the whole source on a single line with the newlines escaped: {echoed!r}")
    for label,major,expected in (("one past the uint32 ceiling",str(2**32),0),
                                 ("six past the uint32 ceiling",str(2**32+6),6),
                                 ("the widest unsigned sixty-four-bit value",str(2**64-1),2**32-1)):
        over=_franca_read("package p\ninterface V { version { major "+major+" minor 0 } }")
        if isinstance(over,str):
            fail("native",f"a version written as {label} is now refused ({over}) rather than narrowed to the stored width")
        if over.interfaces[0].version.major!=expected:
            fail("native",f"a version written as {label} now reads back as {over.interfaces[0].version.major} rather than the measured {expected}")
    overflow=None
    try:
        FidlFile.new_from_string("package p\ninterface V { version { major "+str(2**64)+" minor 0 } }")
    except Exception as err:
        overflow=f"{type(err).__name__}: {err}"
    if overflow!=f"ValueError: Could not convert '{2**64}' to an Integer.":
        fail("native",f"a version wider than sixty-four bits now reports {overflow!r} rather than the reviewed conversion refusal")
    padded=_franca_read("package p\ninterface V { version { major 0000012 minor 0000034 } }")
    if isinstance(padded,str) or (padded.interfaces[0].version.major,padded.interfaces[0].version.minor)!=(12,34):
        fail("native",f"zero-padded version digits now read {_franca_first(padded)} rather than twelve and thirty-four")
    widest=_franca_read("package p\ninterface E { enumeration S { A = 0xFFFFFFFFFFFFFFFF } }")
    if isinstance(widest,str) or widest.interfaces[0].enumerations[0].values[0].value!=2**64-1:
        fail("native",f"the widest enumeration literal now reads {_franca_first(widest)} rather than the full unsigned sixty-four-bit maximum the measured field holds")
    for lit in (str(2**64),"1.5","1e3","-1","0x1FFFFFFFFFFFFFFFF",
                "0b10000000000000000000000000000000000000000000000000000000000000000"):
        refused=_franca_first(_franca_read("package p\ninterface E { enumeration S { A = "+lit+" } }"))
        if refused!="refused as ValueError: Could not convert '"+lit+"' to an Integer.":
            fail("native",f"an enumeration written {lit} now reports {refused!r} rather than the reviewed conversion refusal")
    oddcase=_franca_read("package p\ninterface E { enumeration S { A = 0XFF } }")
    if isinstance(oddcase,str):
        fail("native",f"an enumeration written with a capital hexadecimal marker is now refused ({oddcase}); the measured parser accepts it and loses the value")
    split=[(v.name,v.value) for v in oddcase.interfaces[0].enumerations[0].values]
    if split!=[("A",0),("XFF",None)]:
        fail("native",f"the capital hexadecimal marker now reads back as {split} rather than the measured zero plus a phantom member named XFF holding nothing")
    badhex=_franca_read("package p\ninterface E { enumeration S { A = 0xZZ } }")
    if isinstance(badhex,str) or [(v.name,v.value) for v in badhex.interfaces[0].enumerations[0].values]!=[("A",0),("xZZ",None)]:
        fail("native",f"an unreadable hexadecimal literal now reads {_franca_first(badhex)} rather than the measured zero plus a phantom member holding nothing")
    dotted=_franca_read("package p\ninterface A { attribute NoSuchType x }")
    if isinstance(dotted,str) or dotted.interfaces[0].attributes[0].type_name!="NoSuchType":
        fail("native","an attribute whose type is declared nowhere is now refused; the measured parser records the name without resolving it")
    commented=_franca_read("package p\ninterface A { // line\n/* block */ attribute UInt32 x }")
    if isinstance(commented,str) or [(a.name,a.type_name) for a in commented.interfaces[0].attributes]!=[("x","UInt32")]:
        fail("native",f"the comment forms the reviewed parser skipped now read {_franca_first(commented)}")
    named=_franca_read("package p\ninterface A1_b { }")
    if isinstance(named,str) or named.interfaces[0].name!="A1_b":
        fail("native",f"a name holding digits and an underscore now reads {_franca_first(named)}")
    bare=_franca_read("package p\ninterface A { method m { } }")
    if isinstance(bare,str) or (len(bare.interfaces[0].methods[0].input_parameters),len(bare.interfaces[0].methods[0].output_parameters))!=(0,0):
        fail("native",f"a method with no parameter blocks now reads {_franca_first(bare)} rather than two empty lists")
    half=_franca_read("package p\ninterface A { method m { in { UInt32[] a } } }")
    if isinstance(half,str):
        fail("native",f"an input-only method holding an inline array is now refused: {half}")
    param=half.interfaces[0].methods[0]
    if [(p.name,p.type_name,p.is_array) for p in param.input_parameters]!=[("a","UInt32",True)] or param.output_parameters!=[]:
        fail("native",f"the input-only method now reads {[(p.name,p.type_name,p.is_array) for p in param.input_parameters]} and {param.output_parameters}")
    modelled=_franca_read('package p\nimport model "x/y.fidl"\ninterface A { }')
    if isinstance(modelled,str) or [str(m.file_path) for m in modelled.import_models]!=["x/y.fidl"]:
        fail("native",f"the imported model path now reads {_franca_first(modelled)} rather than the quoted path the source gave")
    scoped=_franca_read('package p\nimport T.* from "x/y.fidl"\ninterface A { }')
    if isinstance(scoped,str) or [(str(ns.from_),ns.imports,ns.wildcard) for ns in scoped.namespaces]!=[("x/y.fidl",["T"],True)]:
        fail("native",f"the wildcard import now reads {_franca_first(scoped)} rather than the measured source path, one name and the wildcard flag")
    for label,src,first in (("two interfaces of one name","interface A { }\ninterface A { }","refused as ValueError: The Interface: 'TODO' already exists!"),
                            ("two attributes of one name","interface A { attribute UInt32 x\nattribute UInt32 x }","refused as ValueError: The attribute: 'TODO' already exists."),
                            ("two typedefs of one name","interface A { typedef T is UInt32\ntypedef T is UInt16 }","refused as ValueError: The typedef: 'TODO' already exists."),
                            ("two enumerations of one name","interface A { enumeration E { A }\nenumeration E { B } }","refused as ValueError: The Enumeration: 'TODO' already exists."),
                            ("two members of one name in one enumeration","interface A { enumeration E { A = 1\nA = 2 } }","refused as ValueError: The Enum Value: 'TODO' already exists."),
                            ("two methods of one name","interface A { method m { }\nmethod m { } }","refused as ValueError: The Method: 'TODO' already exists.")):
        outcome=_franca_first(_franca_read("package p\n"+src))
        if not outcome.startswith(first):
            fail("native",f"{label} now reports {outcome.splitlines()[0]!r} rather than the reviewed placeholder text {first!r}")
    method_dump=_franca_first(_franca_read("package p\ninterface A { method m { }\nmethod m { } }"))
    if method_dump.splitlines()[1:2]!=["First Struct"]:
        fail("native",f"the duplicate-method refusal now opens its dump with {method_dump.splitlines()[1:2]}; the measured text labels the method dumps as structures")
    attribute_dump=_franca_first(_franca_read("package p\ninterface A { attribute UInt32 x\nattribute UInt32 x }"))
    if "type_n:" not in attribute_dump:
        fail("native","the duplicate-attribute dump no longer spells the attribute type field by its internal name, which the parsed reader does not use")
    with tempfile.TemporaryDirectory() as td:
        hold=Path(td)
        written=hold/"observation.fidl"
        written.write_text(_franca_text(n),encoding="utf-8")
        (hold/"loose.txt").write_text("package loose\ninterface NotFranca { }",encoding="utf-8")
        bypath=_franca_open(written)
        if isinstance(bypath,str):
            fail("native",f"the review file written for this observation no longer parses by path: {bypath}")
        if bypath.file_path!=str(written):
            fail("native",f"the file parsed by path reports {bypath.file_path!r} rather than the path it was given")
        if bypath.interfaces[0].version.major!=n or bypath.import_models:
            fail("native","the parse by path and the parse from text no longer carry the same observation")
        if [Path(x.file_path).name for x in load_fidl_project(str(hold))]!=["observation.fidl"]:
            fail("native",f"the project scan of the review directory now returns {[Path(x.file_path).name for x in load_fidl_project(str(hold))]} rather than the single Franca source in it")
        loose=_franca_open(hold/"loose.txt")
        if isinstance(loose,str) or [x.name for x in loose.interfaces]!=["NotFranca"]:
            fail("native",f"a source named outside the extension the project scan filters on now reads {_franca_first(loose)}")
        missing=_franca_first(_franca_open(hold/"missing.fidl"))
        if 'Could not read file: Os { code: 2, kind: NotFound' not in missing:
            fail("native",f"a missing source file now reports {missing!r} rather than the operating-system not-found text the measured parser carries")
        directory=_franca_first(_franca_open(hold))
        if 'Could not read file: Os { code: 21, kind: IsADirectory' not in directory:
            fail("native",f"a directory handed to the file constructor now reports {directory!r} rather than the measured is-a-directory refusal")
        broken=hold/"broken.fidl"
        broken.write_text("this is not franca",encoding="utf-8")
        scan=None
        try:
            scan=f"accepted as {len(load_fidl_project(str(hold)))} files"
        except Exception as err:
            scan=f"refused as {type(err).__name__}: {err}"
        if scan!=f'refused as ValueError: Could not parse file: "{broken}"':
            fail("native",f"a project holding one unparseable source now answers {scan!r}; the measured scan abandons the whole directory")
        absent=load_fidl_project(str(hold/"nowhere"))
        if absent!=[]:
            fail("native",f"scanning a directory that does not exist now returns {len(absent)} files; the measured scan answers with an empty list rather than a refusal")
    # What the parse itself reports is the observation: how many interfaces and collections the file
    # carries, the package the dotted name split into, the members and literals the interface holds,
    # the width of its debug rendering and whether the parse by path names the file that was written.
    measured("franca_idl_u32","the Franca IDL file the pinned parser built from the review source",n,
        parsed_interfaces=len(f.interfaces),package_path=".".join(f.package.path),
        exported_reader_names=len(franca_idl.__all__),interface_attributes=len(iface.attributes),
        interface_methods=len(iface.methods),enumeration_literals=len(values),
        interface_readers=len([a for a in dir(iface) if not a.startswith("_")]),
        type_collections=len(f.type_collections),debug_text_octets=len(rendered),
        path_parse_names_the_written_file=bypath.file_path==str(written))

def franca_idl_u32(contract,p,value):
    """Carry one observation through the pinned Franca IDL parser: version block, members, literals and refusals."""
    return _exchange_slice(contract,p,value,"franca_idl_u32")
