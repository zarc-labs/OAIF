"""CycloneDDS type declarations for the OAIF review slices.

CycloneDDS resolves the annotation of an `IdlStruct` field by looking it up in the
module that declares the class, so the struct has to live at module scope with its
field types imported there. Importing this module requires the pinned middleware;
the portable normative checker does not import it. DDS execution stays optional.

The registered type name and the field names below are the OMG IDL identifiers that
the pinned middleware derives from this class, so they are checked against the same
reserved-word set the IDL model projection uses. Checking at import time means a
renamed field that collides with an IDL reserved word or with the OAIF review
enclosing scope fails here, in the declaration, rather than in the middle of a
sample exchange.
"""
import dataclasses

from cyclonedds.idl import IdlStruct
from cyclonedds.idl.types import uint32

from .models import check_idl_identifier

IDL_TYPE_NAME = "OaifReviewObservation"


@dataclasses.dataclass
class Observation(IdlStruct, typename=IDL_TYPE_NAME):
    count: uint32


def idl_identifiers():
    """Every OMG IDL identifier this declaration registers, as (location, name)."""
    return (("typename", IDL_TYPE_NAME),
            *[(f"field.{f.name}", f.name) for f in dataclasses.fields(Observation)])


def check_declaration():
    """Refuse a declared identifier that is reserved or not a legal IDL name."""
    for where, name in idl_identifiers():
        check_idl_identifier(name, "dds_types." + where)
    return {"status": "IDL_NAMES_ARE_UNRESERVED", "names": [n for _, n in idl_identifiers()],
            "native_tool_conformance": "NOT_ASSESSED"}


check_declaration()
