"""CycloneDDS type declarations for the OAIF review slices.

CycloneDDS resolves the annotation of an `IdlStruct` field by looking it up in the
module that declares the class, so the struct has to live at module scope with its
field types imported there. The pinned middleware is imported only when a DDS
exercise runs, matching the other optional SDK slices.
"""
import dataclasses

from cyclonedds.idl import IdlStruct
from cyclonedds.idl.types import uint32


@dataclasses.dataclass
class Observation(IdlStruct, typename="OaifReviewObservation"):
    count: uint32
