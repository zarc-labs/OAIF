"""Build the committed OEM interface evaluation register (mission section 9).

The mission's section 5 refuses to keep ``REGIONAL-OEM`` as one undifferentiated placeholder and
section 9 names the ecosystems this assessment has to cover, each with eleven recorded fields. This
tool turns the source measurements taken on 2026-12-20 into that record: one entry per named
organization, plus one entry per region family the predecessor row claimed and no named
organization covers.

Every field value comes from a closed vocabulary this file defines. A sentence a reader could
misread as compatibility is not available to write: an organization whose publisher page loads a
browser application and names no interface records ``NAMED_SURFACE_LISTS_NO_INTERFACE``, not a
platform name, and an organization whose endpoint refused this host records
``SOURCE_NOT_ACCESSIBLE_THIS_SESSION`` with the measured status code, not an assumption about what
the page would have said. Where no public document was reachable, the missing record is the
finding rather than a gap to fill in.

The measurements were taken with HTTP requests from this host on 2026-12-20 plus the package-index
scan the predecessor catalog row records. Nothing here opens a vendor account, accepts a click-
through agreement, or reads a non-public specification, so the register states no rights
determination: the rights vocabulary has no value that means cleared.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT_NAME = "oem-interface-evaluation.json"

FAMILY = "oaif.oem-interface-evaluation/2026-12-20"
ASSESSMENT_DATE = "2026-12-20"
MISSION_DOC = "governance/missions/oaif-3.0.0-global-sdv-mission.md"
CATALOG_DOC = "bindings/catalog.json"
PREDECESSOR_ID = "REGIONAL-OEM"
RECORD_PREFIX = "OEMIF-"

# --- closed vocabularies ---------------------------------------------------------------------
# The eleven fields section 9 demands, in the order the mission lists them. The register is
# worthless as an assessment if a reader has to guess which key answers which demand.
SECTION_9_FIELDS = (
    "organization", "technology_or_platform", "exact_version", "public_authoritative_source",
    "relevant_interface_semantics", "existing_oaif_coverage", "missing_oaif_coverage",
    "implementation_approach", "verification_approach", "rights_and_licensing_constraints",
    "actual_qualification_state",
)

MISSION_GROUPS = (
    "EUROPE", "NORTH AMERICA", "JAPAN", "KOREA", "CHINA", "INDIA",
    "COMMERCIAL AND SPECIALTY VEHICLES", "TIER 1", "SEMICONDUCTOR AND COMPUTING",
    "ENGINEERING AND TOOLCHAIN", "OPERATING SYSTEMS AND MIDDLEWARE",
)
# Groups whose name is a place contribute that place to the entry's regions; the four remaining
# groups name capabilities, not territories, so their entries claim the global scope only.
GROUP_REGION = {
    "EUROPE": "Europe", "NORTH AMERICA": "North America", "JAPAN": "Japan", "KOREA": "South Korea",
    "CHINA": "China", "INDIA": "India",
}
REGION_FAMILIES = ("Africa", "Latin America", "Middle East", "Oceania", "Southeast Asia")
# The group label for the records that carry the mission's closing scope rather than a named list:
# the five regions no organization stands for, the unnamed emerging ecosystems, and the package
# index scan whose subject is a measurement rather than a vendor.
CLOSING_SCOPE = "SECTION 9 CLOSING SCOPE"

# What this session actually managed to read. A 200 whose body is a browser shell is a different
# measurement from a 200 whose text was read, and both differ from a refusal.
ASSESSMENT_STATES = (
    "PUBLIC_SOURCE_READ_THIS_SESSION",
    "SOURCE_SERVES_BROWSER_RUNTIME_THIS_SESSION",
    "SOURCE_REFUSED_THIS_SESSION",
    "SOURCE_NOT_FOUND_THIS_SESSION",
    "SOURCE_UNREACHABLE_THIS_SESSION",
    "SOURCE_MEASURED_IN_EARLIER_RECORD_ONLY",
)
STATUS_TO_STATE = {200: "PUBLIC_SOURCE_READ_THIS_SESSION", 403: "SOURCE_REFUSED_THIS_SESSION",
                   404: "SOURCE_NOT_FOUND_THIS_SESSION", 0: "SOURCE_UNREACHABLE_THIS_SESSION"}
# Two measurements need a state the status code alone would not give them: a documentation host that
# answers 200 with a bot-verification interstitial withheld its content just as effectively as a 403,
# and a portal that answers 200 while its readable body is a script shell.
STATUS_OVERRIDES = {
    "ROS2": ("SOURCE_REFUSED_THIS_SESSION",
             "http 200 carrying a bot-verification interstitial rather than the requested document"),
}
# Section 9 asks for an exact version "where available". These three sentinels are the honest
# answers when it is not; anything else has to read as an edition token, which the gate checks.
VERSION_NOT_NAMED = "NOT_ESTABLISHED"
VERSION_PAGE_NAMES_NONE = "NO_EDITION_NAMED_ON_FETCHED_PAGE"
VERSION_SOURCE_CLOSED = "SOURCE_NOT_ACCESSIBLE_THIS_SESSION"
EDITION_TOKEN = re.compile(r"(?<![\w.-])[A-Za-z]*\d[\w.+-]*")

# The interface-semantics field is where an invented compatibility claim would appear, so the
# vocabulary describes only what the fetched document showed.
SEMANTICS_STATES = (
    "PUBLISHED_SPECIFICATION_EDITION_OBSERVED",
    "NAMED_PRODUCT_FAMILY_NO_TRANSPORT_READ",
    "NAMED_SURFACE_LISTS_NO_INTERFACE",
    "NO_INTERFACE_SEMANTICS_OBSERVED",
    "PACKAGE_ARTIFACT_OBSERVED_IN_SCAN",
    "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
)
COVERAGE_STATES = ("NO_COVERAGE_ESTABLISHED", "CATALOG_ROW_BOUND", "EXECUTABLE_SLICE_BOUND")
MISSING_STATES = ("NO_INTERFACE_DEFINITION_AND_NO_SLICE", "BOUND_ROW_WITHOUT_SLICE",
                  "SLICE_BOUND_BUT_QUALIFICATION_OPEN")
IMPLEMENTATION_STATES = ("NOT_SELECTED_PENDING_INTERFACE_DEFINITION",
                         "NOT_SELECTED_SOURCE_NOT_ACCESSIBLE",
                         "PUBLISHED_SPECIFICATION_READER", "EXISTING_TARGET_EXTENSION")
VERIFICATION_STATES = ("NOT_SELECTED_PENDING_INTERFACE_DEFINITION",
                       "SLICE_AND_DEVICE_EXERCISE_AFTER_ACCESS",
                       "SPEC_READER_CONFORMANCE_PLUS_DEVICE_EXERCISE")
# No value in this vocabulary means cleared, licensed or approved, because this session obtained no
# document that could say so.
RIGHTS_STATES = ("NOT_RECORDED", "NO_TERMS_DOCUMENT_READ_THIS_SESSION",
                 "SOURCE_NOT_ACCESSIBLE_THIS_SESSION")
QUALIFICATION_STATES = ("NOT_QUALIFIED_NO_SLICE_RECORDED", "NOT_QUALIFIED_SLICE_BOUND")
RECORD_KINDS = ("ORGANIZATION", "REGION_FAMILY", "EVIDENCE_RECORD")

# Targets already listed in bindings/catalog.json, so their organizations are linked rather than
# duplicated by a new row. Read off the catalog at build time, never asserted here.
LINKED_TARGETS = {
    "AUTOSAR": ("AUTOSAR-CLASSIC", "AUTOSAR-ADAPTIVE", "AUTOSAR-FO"),
    "DDS": ("DDS",),
    "ZENOH": ("ZENOH",),
    "ROS2": ("ROS2",),
    "ECLIPSE-SDV": ("SCORE", "ECLIPSE-AAF", "UPROTOCOL"),
    "ARM": ("SOAFEE",),
}

# Which catalog row carries this organization's finding. Every organization in the register maps to
# exactly one of these, which is how the predecessor's single placeholder is replaced without any
# named organization or claimed region disappearing from the catalog.
FAMILY_ROWS = {
    "EUROPE": "OEMIF-EU-PASSENGER-OEM",
    "NORTH AMERICA": "OEMIF-NA-PASSENGER-OEM",
    "JAPAN": "OEMIF-JP-PASSENGER-OEM",
    "KOREA": "OEMIF-KR-PASSENGER-OEM",
    "CHINA": "OEMIF-CN-PASSENGER-OEM",
    "INDIA": "OEMIF-IN-PASSENGER-OEM",
    "COMMERCIAL AND SPECIALTY VEHICLES": "OEMIF-COMMERCIAL-VEHICLE",
    "TIER 1": "OEMIF-TIER1-SUPPLIER",
    "SEMICONDUCTOR AND COMPUTING": "OEMIF-SILICON-COMPUTING",
    "ENGINEERING AND TOOLCHAIN": "OEMIF-ENGINEERING-TOOLCHAIN",
    "OPERATING SYSTEMS AND MIDDLEWARE": "OEMIF-OS-MIDDLEWARE",
    "Africa": "OEMIF-AFRICA-ECOSYSTEM",
    "Latin America": "OEMIF-LATIN-AMERICA-ECOSYSTEM",
    "Middle East": "OEMIF-MIDDLE-EAST-ECOSYSTEM",
    "Oceania": "OEMIF-OCEANIA-ECOSYSTEM",
    "Southeast Asia": "OEMIF-SOUTHEAST-ASIA-ECOSYSTEM",
    "global": "OEMIF-GLOBAL-EMERGING-ECOSYSTEM",
    "scan": "OEMIF-PACKAGE-INDEX-EVIDENCE",
}


class BuildError(RuntimeError):
    """The table contradicts itself, so no register may be written."""


def org(key: str, name: str, group: str, url: str, status: int, size: int, title: str | None,
        platform: str | None, version: str, semantics: str, detail: str,
        attempts: tuple[Any, ...] = (),
        implementation: str | None = None, verification: str | None = None,
        status_note: str | None = None) -> dict[str, Any]:
    """One section 9 organization plus what this session measured at its publisher endpoint."""
    # A single attempt written without its trailing comma arrives as the tuple of its own fields,
    # so it is wrapped rather than silently flattened into the attempt list.
    if attempts and not isinstance(attempts[0], (tuple, list)):
        attempts = (attempts,)
    return {
        "key": key, "organization": name, "group": group, "url": url, "status": status,
        "size": size, "title": title, "platform": platform, "version": version,
        "semantics": semantics, "detail": detail, "attempts": list(attempts),
        "implementation": implementation, "verification": verification,
        "status_note": status_note,
    }


# The table. ``version`` is an edition token only where this session read that token in the
# fetched document; ``platform`` names what the fetched document actually called itself.
# status 0 is a connection that never completed: no code, no body.
ORGANIZATIONS: list[dict[str, Any]] = [
    # --- EUROPE ---------------------------------------------------------------------------
    org("BMW", "BMW", "EUROPE", "https://www.bmw-group.com/", 0, 0, None, None,
        VERSION_SOURCE_CLOSED, "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "Four candidate publisher endpoints (bmw-group.com, bmw.com/en/index.html, bmwgroup.com, "
        "bmwgroup-worldwide.com) all ended without a response from this host, so no document was "
        "read and no interface identity could be transcribed.",
        attempts=(("https://www.bmw.com/en/index.html", 0, 0, None),
                  ("https://www.bmwgroup.com/", 0, 0, None),
                  ("https://www.bmwgroup-worldwide.com/", 0, 0, None))),
    org("MERCEDES-BENZ", "Mercedes-Benz", "EUROPE", "https://developer.mercedes-benz.com/", 200,
        4159, "Mercedes-Benz /developers | The API platform by Mercedes-Benz",
        "developer portal self-described as the API platform by Mercedes-Benz",
        VERSION_PAGE_NAMES_NONE, "NAMED_SURFACE_LISTS_NO_INTERFACE",
        "The fetched document carries the phrases API platform and API products available to "
        "encourage the development of innovati, then stops: the readable body is a script shell "
        "that lists no product, no edition and no access terms.",
        attempts=(("https://developer.mercedes-benz.com/", 200, 3955, None))),
    org("VOLKSWAGEN-GROUP", "Volkswagen Group", "EUROPE", "https://www.volkswagenag.com/en.html",
        200, 60482, "Mobility for Generations | Volkswagen Group", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate document that answered names no vehicle interface; the group's other "
        "candidate endpoint returned nothing to this host.",
        attempts=(("https://group.volkswagen.com/", 0, 0, None))),
    org("AUDI", "Audi", "EUROPE", "https://www.audi.com/", 200, 70211, "Discover Audi | audi.com",
        None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The brand home page names no interface. A near-miss host found during the sweep, "
        "audi-mediaservices.com, answers 200 with a festival packing-list shop, which is a name "
        "collision rather than an Audi engineering surface.",
        attempts=(("https://www.audi-mediaservices.com/", 200, 38251,
                   "Shop Festival - Packing Lists, Gear and Outfits for Festival Season"))),
    org("PORSCHE", "Porsche", "EUROPE", "https://www.porsche.com/", 403, 369, "Access Denied", None,
        VERSION_SOURCE_CLOSED, "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "The corporate site refused this host; the media portal answered instead and describes "
        "itself as The Media Portal by Porsche, which publishes no vehicle interface.",
        attempts=(("https://newsroom.porsche.com/en/", 200, 367454,
                   "Porsche Newsroom - The Media Portal by Porsche"))),
    org("STELLANTIS", "Stellantis", "EUROPE", "https://www.stellantis.com/", 403, 370,
        "Access Denied", None, VERSION_SOURCE_CLOSED, "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "Two paths on the corporate host, including the innovation path, both refused this "
        "connection, so no document was read.",
        attempts=(("https://www.stellantis.com/en", 403, 372, "Access Denied"),
                  ("https://www.stellantis.com/en/innovation", 403, 403, "Access Denied"))),
    org("RENAULT", "Renault", "EUROPE", "https://www.renaultgroup.com/", 200, 345817,
        "Renault Group, constructeur automobile - Renault Group", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The group site names no interface, edition or developer surface in the fetched document."),
    org("VOLVO-CARS", "Volvo Cars", "EUROPE", "https://developer.volvocars.com/", 403, 373,
        "Access Denied", None, VERSION_SOURCE_CLOSED, "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "The developer host, the apis path beneath it and the corporate root all returned an "
        "access-denied document, so the interface catalogue this row would transcribe was never "
        "read.",
        attempts=(("https://www.volvocars.com/", 403, 367, "Access Denied"),
                  ("https://developer.volvocars.com/apis", 403, 367, "Access Denied"))),
    org("POLESTAR", "Polestar", "EUROPE", "https://www.polestar.com/", 200, 320651,
        "Polestar - Elektroautos | Polestar DE", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The fetched document is a model catalogue in German; it names no interface or edition."),
    org("JLR", "JLR", "EUROPE", "https://www.jaguarlandrover.com/", 200, 42246,
        "JLR Corporate Website", None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate host answered with a page that names no interface; jlr.com resolves to the "
        "same document.",
        attempts=(("https://www.jlr.com/", 200, 42246, "JLR Corporate Website"))),
    # --- NORTH AMERICA --------------------------------------------------------------------
    org("GM", "General Motors", "NORTH AMERICA", "https://developer.gm.com/", 200, 3137,
        "GM Developers", "developer portal describing itself as APIs, documentation, and partner "
        "resources", VERSION_PAGE_NAMES_NONE, "NAMED_SURFACE_LISTS_NO_INTERFACE",
        "The 3137-byte document that answered promises APIs, documentation, and partner resources "
        "and lists none; the apis path returned the same bytes, so no interface name was readable.",
        attempts=(("https://developer.gm.com/apis", 200, 2983, "GM Developers"))),
    org("FORD", "Ford", "NORTH AMERICA", "https://developer.ford.com/", 200, 12774,
        "Ford Developer Marketplace", "developer surface named Ford Developer Marketplace",
        VERSION_PAGE_NAMES_NONE, "NAMED_SURFACE_LISTS_NO_INTERFACE",
        "The fetched document is an application shell whose own text says to enable JavaScript to "
        "continue; no API, edition or access condition is readable from it.",
        attempts=(("https://developer.ford.com/apis", 200, 12701, "Ford Developer Marketplace"))),
    org("TESLA", "Tesla", "NORTH AMERICA", "https://developer.tesla.com/", 403, 371,
        "Access Denied", "tesla-protocol 6.3.2, a public package index project recorded by the "
        "predecessor measurement", "6.3.2", "PACKAGE_ARTIFACT_OBSERVED_IN_SCAN",
        "Three endpoints refused this host (developer root, developer docs, support/tesla-api), so "
        "the only artifact with a version token is the package name the wave-4 index scan recorded, "
        "whose own text carries no statement of authorisation.",
        attempts=(("https://developer.tesla.com/docs", 403, 390, "Access Denied"),
                  ("https://www.tesla.com/support/tesla-api", 403, 390, "Access Denied"))),
    org("RIVIAN", "Rivian", "NORTH AMERICA", "https://rivian.com/", 200, 260049,
        "Rivian: Electric Vehicles Designed For Adventure", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The fetched document is a consumer vehicle site; no developer surface appeared in it."),
    org("LUCID", "Lucid", "NORTH AMERICA", "https://lucidmotors.com/", 200, 392599,
        "Home | Lucid Motors", None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The root answered; the technology path that would carry an interface description returned "
        "a not-found document.",
        attempts=(("https://lucidmotors.com/technology", 404, 0, None))),
    # --- JAPAN ----------------------------------------------------------------------------
    org("TOYOTA", "Toyota", "JAPAN", "https://global.toyota/en/", 200, 17053,
        "Toyota Motor Corporation Official Global Website",
        "Connected Services (phrase observed in the retrieved connected-services document)",
        VERSION_PAGE_NAMES_NONE, "NAMED_PRODUCT_FAMILY_NO_TRANSPORT_READ",
        "The corporate site names no interface. The connected-services path answered 404 while its "
        "retrieved body repeated the phrase Connected Services, which is a named surface without a "
        "readable definition.",
        attempts=(("https://www.toyota.com/connected/entune/", 404, 4658, "Connected Services"),
                  ("https://global.toyota/", 200, 18034, None))),
    org("WOVEN-BY-TOYOTA", "Woven by Toyota", "JAPAN", "https://www.woven-planet.global/", 0, 0,
        None, None, VERSION_SOURCE_CLOSED, "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "Both candidate hosts ended without a response, so no document exists to transcribe an "
        "interface identity from.",
        attempts=(("https://www.wovenbytoyota.com/", 0, 0, None))),
    org("HONDA", "Honda", "JAPAN", "https://www.honda.com/", 403, 365, "Access Denied", None,
        VERSION_SOURCE_CLOSED, "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "The corporate root and the innovation path both refused this connection.",
        attempts=(("https://www.honda.com/innovation/", 403, 380, "Access Denied"))),
    org("NISSAN", "Nissan", "JAPAN", "https://www.nissan-global.com/", 200, 52216,
        "Nissan Motor Corporation Global Website", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The global site names no interface, edition or developer surface in the fetched document."),
    org("MAZDA", "Mazda", "JAPAN", "https://www.mazda.com/", 200, 91594,
        "MAZDA MOTOR CORPORATION GLOBAL WEBSITE", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate document names no interface."),
    org("SUBARU", "Subaru", "JAPAN", "https://www.subaru.com/", 200, 557808,
        "Subaru Cars, SUVs, Crossovers & Hybrids | Subaru of America", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The regional sales site names no interface; the Japanese corporate host answered with a "
        "document whose title this host could not decode.",
        attempts=(("https://www.subaru.jp/", 200, 59765, None))),
    org("SUZUKI", "Suzuki", "JAPAN", "https://www.suzuki.com/", 200, 14543, "Suzuki USA", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The regional site names no interface; the global corporate host returned nothing to this "
        "client.",
        attempts=(("https://www.globalsuzuki.com/", 0, 0, None))),
    org("MITSUBISHI-MOTORS", "Mitsubishi Motors", "JAPAN", "https://www.mitsubishi-motors.com/en/",
        200, 26378, "Global Website- MITSUBISHI MOTORS", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The English corporate document names no interface; the unlocalized twin answered with "
        "bytes this host could not decode as a title."),
    org("ISUZU", "Isuzu", "JAPAN", "https://www.isuzu.co.jp/world/", 200, 22822,
        "ISUZU MOTORS LIMITED", None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The world site names no interface."),
    org("HINO", "Hino", "JAPAN", "https://www.hino-global.com/", 200, 80053, "HINO MOTORS", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The global site names no interface."),
    # --- KOREA ----------------------------------------------------------------------------
    org("HYUNDAI", "Hyundai", "KOREA", "https://www.hyundai.com/worldwide/en", 200, 104695,
        "Hyundai Motor Company Official Website - Hyundai Worldwide",
        "Bluelink (phrase observed in the retrieved connected-car document)", VERSION_PAGE_NAMES_NONE,
        "NAMED_PRODUCT_FAMILY_NO_TRANSPORT_READ",
        "The worldwide site names no interface. The connected-car path on the corporate host and "
        "the regional technology path both answered 404, and the retrieved 404 body repeats Bluelink "
        "and Bluelink+ without defining a message surface.",
        attempts=(("https://www.hyundai.com/worldwide/en/innovations/hyundai-connected-car-0000000",
                   404, 66961, None),
                  ("https://www.hyundaiusa.com/us/en/technology/bluelink", 404, 0, "Bluelink+"))),
    org("KIA", "Kia", "KOREA", "https://www.kia.com/global", 404, 59102, "Country Selector", None,
        VERSION_SOURCE_CLOSED, "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "Three candidate global paths answered 404 with a country-selector document, so no interface "
        "page was reached.",
        attempts=(("https://www.kia.com/global/en", 404, 59102, "Country Selector"),
                  ("https://www.kia.com/global/en.html", 404, 46422, "Country Selector"))),
    org("GENESIS", "Genesis", "KOREA", "https://www.genesis.com/", 200, 260881,
        "Genesis", None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The brand site served a German-language model catalogue that names no interface."),
    org("HYUNDAI-MOBIS", "Hyundai Mobis", "KOREA", "https://www.mobis.com/", 200, 2185, None, None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The root returned a 2185-byte document whose title this host could not decode; the English "
        "path answered 404 with a further undecodable title.",
        attempts=(("https://www.mobis.com/en/", 404, 2768, None))),
    org("PLEOS", "Pleos", "KOREA", "https://www.pleos.com/", 0, 0, None, None,
        VERSION_SOURCE_CLOSED, "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "Both candidate brand hosts ended without a response, so the software-defined-vehicle "
        "platform the mission names has no document behind it in this record.",
        attempts=(("https://www.pleos.ai/", 0, 0, None))),
    # --- CHINA ----------------------------------------------------------------------------
    org("BYD", "BYD", "CHINA", "https://www.bydglobal.com/", 200, 145785, None, None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The global site answered with a document whose title this host could not decode; it names "
        "no interface."),
    org("GEELY", "Geely", "CHINA", "https://www.geely.com/", 200, 312264, "Geely Global", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The global site names no interface."),
    org("NIO", "NIO", "CHINA", "https://www.nio.com/", 200, 193789, "NIO - Home", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The root answered; the developers path returned a page-not-found document.",
        attempts=(("https://www.nio.com/developers", 404, 193789, "NIO - Page Not Found"))),
    org("XPENG", "XPeng", "CHINA", "https://www.xpeng.com/", 200, 422868,
        "XPENG - Smart Electric Vehicles, SUVs & MPVs", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The root answered; the technology path returned a 404-labelled document.",
        attempts=(("https://www.xpeng.com/technology", 404, 0, "XPENG (GO)-404"))),
    org("XIAOMI", "Xiaomi", "CHINA", "https://www.mi.com/global/", 200, 234073, "Xiaomi Global",
        None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The global consumer site names no vehicle interface."),
    org("SAIC", "SAIC Motor", "CHINA", "https://www.saicmotor.com/", 200, 30938, None, None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate document names no interface and its title was not decodable on this host."),
    org("CHANGAN", "Changan", "CHINA", "https://www.changan.com.cn/", 200, 34387, None, None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate document names no interface and its title was not decodable on this host."),
    org("CHERY", "Chery", "CHINA", "https://www.cheryinternational.com/", 200, 875,
        "Chery international", None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The international root is an 875-byte document that names no interface; the English path "
        "answered 404.",
        attempts=(("https://www.cheryinternational.com/en/", 404, 1333, "404"))),
    org("GREAT-WALL", "Great Wall Motor", "CHINA", "https://www.gwm.global/", 200, 114, None, None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The global root returned 114 bytes carrying no title and no interface. A near-miss host "
        "found during the sweep, gwm.co.uk, answers 200 as a parked domain-for-sale page, which is a "
        "name collision rather than a manufacturer document.",
        attempts=(("https://www.gwm.co.uk/", 200, 12847, "GWM.CO.UK - For Sale"))),
    org("LI-AUTO", "Li Auto", "CHINA", "https://www.liauto.com/", 200, 32303,
        "Li Auto | Premium Smart Electric Vehicles (REV) | Official Site", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The official site names no interface."),
    org("HUAWEI", "Huawei", "CHINA", "https://www.huawei.com/en/", 200, 124180,
        "Huawei - Building a Fully Connected, Intelligent World", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate root names no automotive vehicle interface in the fetched document."),
    # --- INDIA ----------------------------------------------------------------------------
    org("TATA-MOTORS", "Tata Motors", "INDIA", "https://www.tatamotors.com/", 403, 4574,
        "Attention Required! | Cloudflare", None, VERSION_SOURCE_CLOSED,
        "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "The corporate root returned an interstitial challenge rather than a document, so nothing "
        "was read."),
    org("MAHINDRA", "Mahindra", "INDIA", "https://www.mahindra.com/", 200, 213570,
        "The Mahindra Group Official Website | Together We Rise", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The group site names no vehicle interface."),
    org("MARUTI-SUZUKI", "Maruti Suzuki", "INDIA", "https://www.marutisuzuki.com/", 200, 33655,
        "Maruti Suzuki India Corporate - Discover Arena, NEXA cars, Commercial and True Value",
        None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate site names no interface; the older corporate path answered the same "
        "document.",
        attempts=(("https://www.marutisuzuki.com/corporate", 200, 0, None))),
    org("ASHOK-LEYLAND", "Ashok Leyland", "INDIA", "https://www.ashokleyland.com/", 200, 189668,
        "Ashok Leyland: Trucks, Buses & Light Commercial Vehicles in India", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The commercial vehicle site names no interface."),
    org("EICHER", "Eicher", "INDIA", "https://www.eichertrucks.com/", 200, 114, None, None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The root returned 114 bytes carrying no title and no interface; the older corporate host "
        "returned nothing at all.",
        attempts=(("https://www.eichertrucksandpolycabs.com/", 0, 0, None))),
    org("ATHER", "Ather", "INDIA", "https://www.atherenergy.com/", 200, 753828,
        "Ather Electric Scooter in India | Price, Colours & Features (2026)", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The two-wheeler site names no interface."),
    # --- COMMERCIAL AND SPECIALTY VEHICLES --------------------------------------------------
    org("DAIMLER-TRUCK", "Daimler Truck", "COMMERCIAL AND SPECIALTY VEHICLES",
        "https://www.daimlertruck.com/", 200, 110651, "Home | Daimler Truck", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate root names no interface; its truck operating-system surface was not read."),
    org("VOLVO-GROUP", "Volvo Group", "COMMERCIAL AND SPECIALTY VEHICLES",
        "https://www.volvogroup.com/", 200, 166217, "Home | Volvo Group", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate root names no interface."),
    org("CORETURA", "Coretura", "COMMERCIAL AND SPECIALTY VEHICLES", "https://www.coretura.com/",
        200, 71710, "The future of commercial vehicles is digital - Coretura",
        "Coretura software-defined commercial vehicle platform", VERSION_PAGE_NAMES_NONE,
        "NAMED_PRODUCT_FAMILY_NO_TRANSPORT_READ",
        "The fetched document names the platform as a digital commercial-vehicle offering but defines "
        "no interface, edition or access route."),
    org("TRATON", "TRATON", "COMMERCIAL AND SPECIALTY VEHICLES", "https://traton.com/", 200, 94664,
        "Shaping the future of transportation | TRATON", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The group root names no interface; the alternate corporate host returned nothing to this "
        "client.",
        attempts=(("https://www.traton.eu/", 0, 0, None))),
    org("PACCAR", "PACCAR", "COMMERCIAL AND SPECIALTY VEHICLES", "https://www.paccar.com/", 200,
        30544, "PACCAR Inc", None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate root names no interface."),
    org("IVECO", "Iveco", "COMMERCIAL AND SPECIALTY VEHICLES", "https://www.iveco.com/", 200,
        1740517, "IVECO Nutzfahrzeuge, Lkw, Transporter und Lastwagen | Iveco", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The fetched document is a German-language commercial vehicle catalogue; it names no "
        "interface."),
    org("CATERPILLAR", "Caterpillar", "COMMERCIAL AND SPECIALTY VEHICLES", "https://www.cat.com/",
        200, 638903, "Cat Ausrustung, Ersatzteile, Service und Support | Cat | Caterpillar", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The equipment site names no machine interface in the fetched document."),
    org("DEERE", "John Deere", "COMMERCIAL AND SPECIALTY VEHICLES", "https://www.deere.com/", 200,
        145605, "Home | John Deere US", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The equipment site names no machine interface in the fetched document."),
    org("KOMATSU", "Komatsu", "COMMERCIAL AND SPECIALTY VEHICLES", "https://www.komatsu.com/", 200,
        215429, "Construction, Mining and Industrial Equipment | Komatsu", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The equipment site names no interface; the alternate host returned nothing.",
        attempts=(("https://www2.komatsu.com/", 0, 0, None))),
    # --- TIER 1 ---------------------------------------------------------------------------
    org("BOSCH", "Bosch", "TIER 1", "https://www.bosch-mobility.com/", 200, 236297,
        "Bosch Mobility", None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The mobility site names no interface, edition or developer surface in the fetched document."),
    org("ETAS", "ETAS", "TIER 1", "https://www.etas.com/", 200, 138480,
        "ETAS | Driving innovation in automotive software", None, VERSION_PAGE_NAMES_NONE,
        "NAMED_SURFACE_LISTS_NO_INTERFACE",
        "The corporate root answered. The product path this row probed for a bus interface returned "
        "a document titled Oops. Something is missing, so the product listing was not readable.",
        attempts=(("https://www.etas.com/en/products/isobus.php", 200, 51344,
                   "Oops. Something is missing.")),
        implementation="EXISTING_TARGET_EXTENSION"),
    org("ZF", "ZF", "TIER 1", "https://www.zf.com/", 200, 68964,
        "Homepage ZF Friedrichshafen AG - ZF", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED", "The corporate root names no interface."),
    org("APTIV", "Aptiv", "TIER 1", "https://www.aptiv.com/", 200, 131576,
        "Aptiv | Home - Global Technology Company", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED", "The corporate root names no interface."),
    org("AUMOVIO", "AUMOVIO", "TIER 1", "https://www.aumovio.com/", 200, 186719,
        "Homepage | AUMOVIO", None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate root names no interface."),
    org("DENSO", "Denso", "TIER 1", "https://www.denso.com/global/en/", 403, 385, "Access Denied",
        None, VERSION_SOURCE_CLOSED, "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "Both the corporate root and the global English path refused this connection.",
        attempts=(("https://www.denso.com/", 403, 367, "Access Denied"),)),
    org("FORVIA", "Forvia", "TIER 1", "https://www.forvia.com/en", 403, 370, "Access Denied", None,
        VERSION_SOURCE_CLOSED, "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "The group site refused this connection, so nothing was read."),
    org("VALEO", "Valeo", "TIER 1", "https://www.valeo.com/en/", 200, 223041,
        "Valeo | Smart Technology for a Smarter Vehicles & Mobility", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED", "The group site names no interface."),
    org("MAGNA", "Magna", "TIER 1", "https://www.magna.com/", 200, 78611,
        "Magna International - Forward. For all.", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED", "The corporate root names no interface."),
    org("AISIN", "Aisin", "TIER 1", "https://www.aisin.com/", 200, 45747,
        "AISIN CORPORATION Global Website", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED", "The global site names no interface."),
    org("VISTEON", "Visteon", "TIER 1", "https://www.visteon.com/", 200, 124460,
        "Visteon Corporation | Automotive Technology", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED", "The corporate root names no interface."),
    org("HARMAN", "Harman", "TIER 1", "https://www.harman.com/", 200, 60876,
        "HARMAN International", None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate root names no interface."),
    # --- SEMICONDUCTOR AND COMPUTING -------------------------------------------------------
    org("NVIDIA", "NVIDIA", "SEMICONDUCTOR AND COMPUTING", "https://developer.nvidia.com/drive",
        200, 47820, "Autonomous AI Solutions | NVIDIA Developer",
        "NVIDIA DRIVE developer hub", VERSION_PAGE_NAMES_NONE,
        "NAMED_SURFACE_LISTS_NO_INTERFACE",
        "The developer hub answered and presents itself as the autonomous AI solution surface, but "
        "the fetched document defines no message, edition or ABI; the SDK download sits behind an "
        "agreement this assessment did not accept.",
        implementation="EXISTING_TARGET_EXTENSION"),
    org("QUALCOMM", "Qualcomm", "SEMICONDUCTOR AND COMPUTING", "https://www.qualcomm.com/automotive",
        200, 13289,
        "Qualcomm Automotive Technologies | Connected Intelligent Car Solutions | Qualcomm",
        "Snapdragon Digital Chassis, Snapdragon Ride, Snapdragon Cockpit and Snapdragon Auto "
        "Connectivity platforms", VERSION_PAGE_NAMES_NONE,
        "NAMED_PRODUCT_FAMILY_NO_TRANSPORT_READ",
        "The fetched document names four Snapdragon platform families for vehicles and defines no "
        "interface, edition or access route for any of them."),
    org("NXP", "NXP", "SEMICONDUCTOR AND COMPUTING", "https://www.nxp.com/", 404, 745,
        "Page not available", None, VERSION_SOURCE_CLOSED, "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "The corporate root, the automotive path and the design-product path all answered 404, so no "
        "product document was read.",
        attempts=(("https://www.nxp.com/automotive", 404, 745, "Page not available"),
                  ("https://www.nxp.com/design/products/automotive:MC_AUTOMOTIVE", 404, 674,
                   "Page not available"))),
    org("INFINEON", "Infineon", "SEMICONDUCTOR AND COMPUTING", "https://www.infineon.com/", 200,
        1574451, "Semiconductor & System Solutions | Infineon Technologies", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate root names no vehicle interface."),
    org("RENESAS", "Renesas", "SEMICONDUCTOR AND COMPUTING", "https://www.renesas.com/", 200,
        258518, "Semiconductor & Embedded System Solutions | Renesas", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate root names no vehicle interface."),
    org("TEXAS-INSTRUMENTS", "Texas Instruments", "SEMICONDUCTOR AND COMPUTING",
        "https://www.ti.com/", 200, 818723, "The world leader in semiconductor innovation | TI.com",
        None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate root names no vehicle interface."),
    org("AMD", "AMD", "SEMICONDUCTOR AND COMPUTING", "https://www.amd.com/en/products/embedded.html",
        200, 261022, "x86 Embedded Processors", "x86 embedded processor family",
        VERSION_PAGE_NAMES_NONE, "NAMED_PRODUCT_FAMILY_NO_TRANSPORT_READ",
        "The fetched document names the embedded processor family and defines no interface; the "
        "accelerator side of this vendor is already a listed target of this repository.",
        implementation="EXISTING_TARGET_EXTENSION"),
    org("INTEL", "Intel", "SEMICONDUCTOR AND COMPUTING", "https://www.intel.com/", 403, 367,
        "Access Denied", None, VERSION_SOURCE_CLOSED, "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "The corporate root and the automotive technology path both refused this connection.",
        attempts=(("https://www.intel.com/content/www/us/en/developer/topic-technology/"
                   "automotive.html", 403, 459, "Access Denied"),)),
    org("ARM", "Arm", "SEMICONDUCTOR AND COMPUTING", "https://www.arm.com/architecture/cpu", 200,
        421773, "Arm CPU architecture", "Arm CPU architecture", VERSION_PAGE_NAMES_NONE,
        "NAMED_SURFACE_LISTS_NO_INTERFACE",
        "The architecture page names the instruction-set surface and no vehicle interface; the "
        "automotive deployment profile this repository lists is the linked target here.",
        implementation="EXISTING_TARGET_EXTENSION"),
    org("RISC-V", "RISC-V", "SEMICONDUCTOR AND COMPUTING", "https://riscv.org/specifications/"
        "ratified/", 200, 170948, "Ratified Specifications - RISC-V International",
        "ratified RISC-V specification set", VERSION_NOT_NAMED,
        "PUBLISHED_SPECIFICATION_EDITION_OBSERVED",
        "The fetched document is the ratified-specification index, which establishes a public "
        "specification surface without this session reading an edition number from it."),
    org("MOBILEYE", "Mobileye", "SEMICONDUCTOR AND COMPUTING", "https://www.mobileye.com/", 200,
        123231, "Mobileye | Driver Assist and Autonomous Driving Technologies", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate root names no interface."),
    org("STMICROELECTRONICS", "STMicroelectronics", "SEMICONDUCTOR AND COMPUTING",
        "https://www.st.com/", 0, 0, None, None, VERSION_SOURCE_CLOSED,
        "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "Both candidate paths on the publisher host ended without a response from this client, so no "
        "automotive product document was read.",
        attempts=(("https://www.st.com/content/st_com/en.html", 0, 0, None),
                  ("https://www.st.com/en/technologies/automotive.html", 0, 0, None))),
    # --- ENGINEERING AND TOOLCHAIN ---------------------------------------------------------
    org("VECTOR", "Vector", "ENGINEERING AND TOOLCHAIN",
        "https://www.vector.com/int/en/products/products-a-z/", 200, 244527, "Portfolio | Vector",
        "product portfolio page (A to Z listing)", VERSION_PAGE_NAMES_NONE,
        "NAMED_SURFACE_LISTS_NO_INTERFACE",
        "The fetched product portfolio names tool products and defines no interface grammar, edition "
        "or rights term for any of them."),
    org("ELEKTROBIT", "Elektrobit", "ENGINEERING AND TOOLCHAIN", "https://www.elektrobit.com/", 200,
        272711, "Elektrobit Automotive Software Developer - Elektrobit", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate root names no interface."),
    org("DSPACE", "dSPACE", "ENGINEERING AND TOOLCHAIN", "https://www.dspace.com/", 200, 67358,
        "Home - dSPACE", None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate root names no interface."),
    org("MATHWORKS", "MathWorks", "ENGINEERING AND TOOLCHAIN",
        "https://www.mathworks.com/products/vehicle-network.html", 403, 410, "Access Denied", None,
        VERSION_SOURCE_CLOSED, "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "Two product paths refused this connection, so no product document was read.",
        attempts=(("https://www.mathworks.com/products/autosar.html", 403, 398, "Access Denied"),)),
    org("SIEMENS", "Siemens", "ENGINEERING AND TOOLCHAIN",
        "https://www.siemens.com/global/en/industries/automotive.html", 200, 101675,
        "Automotive industry | Siemens", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The industry page names no interface; the alternate products path answered 404.",
        attempts=(("https://www.siemens.com/global/en/products/industries/automotive.html", 404,
                   17388, "Sorry, this page is not available. | Siemens"),)),
    org("LAUTERBACH", "Lauterbach", "ENGINEERING AND TOOLCHAIN", "https://www.lauterbach.com/", 200,
        314219, "Lauterbach TRACE32 Debug- and Trace Solutions", "TRACE32 debug and trace suite",
        VERSION_PAGE_NAMES_NONE, "NAMED_PRODUCT_FAMILY_NO_TRANSPORT_READ",
        "The fetched document names the product family and no interface; the alternate host returned "
        "a 1198-byte document with no title.",
        attempts=(("https://www2.lauterbach.com/", 200, 1198, None),)),
    org("SYNOPSYS", "Synopsys", "ENGINEERING AND TOOLCHAIN", "https://www.synopsys.com/", 200,
        231994, "Synopsys | EDA Tools, Semiconductor IP & Systems Verification", None,
        VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate root names no interface."),
    org("CADENCE", "Cadence", "ENGINEERING AND TOOLCHAIN", "https://www.cadence.com/", 200, 667552,
        "Cadence | Design for AI and AI for Design | Cadence", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED", "The corporate root names no interface."),
    org("ANSYS", "Ansys", "ENGINEERING AND TOOLCHAIN", "https://www.ansys.com/", 200, 1100918,
        "Ansys | Engineering Simulation Software", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED", "The corporate root names no interface."),
    org("APPLIED-INTUITION", "Applied Intuition", "ENGINEERING AND TOOLCHAIN",
        "https://www.appliedintuition.com/", 200, 215696,
        "Applied Intuition | Physical AI that moves the world", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED", "The corporate root names no interface."),
    org("IPG-AUTOMOTIVE", "IPG Automotive", "ENGINEERING AND TOOLCHAIN",
        "https://www.ipg-automotive.com/", 200, 221401,
        "IPG Automotive | Solutions for Virtual Vehicle Development", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED", "The corporate root names no interface."),
    org("AVL", "AVL", "ENGINEERING AND TOOLCHAIN", "https://www.avl.com/", 200, 376253,
        "AVL Home | AVL", None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate root names no interface."),
    org("FEV", "FEV", "ENGINEERING AND TOOLCHAIN", "https://www.fev.com/", 200, 142386,
        "FEV - FeelEVolution", None, VERSION_PAGE_NAMES_NONE, "NO_INTERFACE_SEMANTICS_OBSERVED",
        "The corporate root names no interface; the alternate host returned nothing.",
        attempts=(("https://www.fev.eu/", 0, 0, None),)),
    org("MODELON", "Modelon", "ENGINEERING AND TOOLCHAIN", "https://www.modelon.com/", 200, 335706,
        "Systems Simulation Software for Engineers | Modelon", None, VERSION_PAGE_NAMES_NONE,
        "NO_INTERFACE_SEMANTICS_OBSERVED", "The corporate root names no interface."),
    # --- OPERATING SYSTEMS AND MIDDLEWARE ---------------------------------------------------
    org("LINUX", "Linux kernel", "OPERATING SYSTEMS AND MIDDLEWARE", "https://www.kernel.org/", 200,
        19371, "The Linux Kernel Archives", "Linux kernel archive", VERSION_PAGE_NAMES_NONE,
        "NAMED_SURFACE_LISTS_NO_INTERFACE",
        "The archive labels a latest release but this session read no edition token from the "
        "fetched document, and it names no in-vehicle interface contract.",
        implementation="PUBLISHED_SPECIFICATION_READER",
        verification="SPEC_READER_CONFORMANCE_PLUS_DEVICE_EXERCISE"),
    org("UBUNTU", "Ubuntu", "OPERATING SYSTEMS AND MIDDLEWARE", "https://ubuntu.com/core", 200,
        155502, "Ubuntu Core | Ubuntu", "Ubuntu Core", VERSION_PAGE_NAMES_NONE,
        "NAMED_PRODUCT_FAMILY_NO_TRANSPORT_READ",
        "The fetched document names the platform and carries version-shaped strings that this "
        "session could not attribute to an interface edition.",
        implementation="PUBLISHED_SPECIFICATION_READER",
        verification="SPEC_READER_CONFORMANCE_PLUS_DEVICE_EXERCISE"),
    org("QNX", "QNX", "OPERATING SYSTEMS AND MIDDLEWARE", "https://qnx.software/", 200, 26311,
        "QNX | Embedded Software for Physical AI & Safety-Critical Systems", "QNX OS",
        VERSION_PAGE_NAMES_NONE, "NAMED_PRODUCT_FAMILY_NO_TRANSPORT_READ",
        "The product path returned a 2653-byte document naming no release, so the interface surface "
        "and its edition stay unrecorded here.",
        attempts=(("https://qnx.software/en/software/products-and-solutions/qnx-os", 200, 2653,
                   None),)),
    org("VXWORKS", "VxWorks", "OPERATING SYSTEMS AND MIDDLEWARE",
        "https://www.windriver.com/products/vxworks", 200, 188440,
        "VxWorks RTOS | Real-Time Operating System | Wind River", "VxWorks, including VxWorks 653",
        "653", "PUBLISHED_SPECIFICATION_EDITION_OBSERVED",
        "The fetched product document repeatedly names VxWorks 653, which is a profile designation "
        "rather than a released version number; no partitioning interface definition was read.",
        implementation="PUBLISHED_SPECIFICATION_READER",
        verification="SPEC_READER_CONFORMANCE_PLUS_DEVICE_EXERCISE"),
    org("INTEGRITY", "INTEGRITY", "OPERATING SYSTEMS AND MIDDLEWARE",
        "https://www.ghs.com/products/rtos/integrity.html", 200, 41449,
        "INTEGRITY Real-time Operating System", "INTEGRITY RTOS", VERSION_PAGE_NAMES_NONE,
        "NAMED_PRODUCT_FAMILY_NO_TRANSPORT_READ",
        "The product page names the operating system and no release; the older path convention "
        "answered 404.",
        attempts=(("https://www.ghs.com/products/rtos_integrity.html", 404, 226, "404 Not Found"),)),
    org("ZEPHYR", "Zephyr", "OPERATING SYSTEMS AND MIDDLEWARE", "https://www.zephyrproject.org/",
        200, 230868, "Zephyr Project", "Zephyr project", "v4.4.0",
        "PUBLISHED_SPECIFICATION_EDITION_OBSERVED",
        "The fetched document labels v4.4.0 the current release and links v3.7.0 while its asset "
        "paths carry a 6.0.0 label, so the release the page calls current is not the newest "
        "identifier the same document contains.",
        implementation="PUBLISHED_SPECIFICATION_READER",
        verification="SPEC_READER_CONFORMANCE_PLUS_DEVICE_EXERCISE"),
    org("FREERTOS", "FreeRTOS", "OPERATING SYSTEMS AND MIDDLEWARE", "https://www.freertos.org/",
        200, 1212520, "FreeRTOS", "FreeRTOS kernel and ports", VERSION_PAGE_NAMES_NONE,
        "NAMED_SURFACE_LISTS_NO_INTERFACE",
        "The fetched document describes kernel ports aligning with architectures and names no "
        "edition, so the port surface that would carry a vehicle interface stays unrecorded.",
        implementation="PUBLISHED_SPECIFICATION_READER",
        verification="SPEC_READER_CONFORMANCE_PLUS_DEVICE_EXERCISE"),
    org("AUTOSAR", "AUTOSAR", "OPERATING SYSTEMS AND MIDDLEWARE",
        "https://www.autosar.org/standards/classic-platform", 200, 271999,
        "AUTOSAR (Automotive Open System Architecture)", "AUTOSAR Classic, Adaptive and Foundation "
        "standards", "R26-11", "PUBLISHED_SPECIFICATION_EDITION_OBSERVED",
        "The Classic page names release R26-11 six times and the Adaptive page names R26-11 beside "
        "one R24-11 reference, so the edition is observed rather than inferred.",
        implementation="PUBLISHED_SPECIFICATION_READER",
        verification="SPEC_READER_CONFORMANCE_PLUS_DEVICE_EXERCISE"),
    org("ECLIPSE-SDV", "Eclipse SDV", "OPERATING SYSTEMS AND MIDDLEWARE", "https://www.eclipse.org/"
        "sdv/", 404, 9535, "404 File not found | The Eclipse Foundation", None,
        VERSION_SOURCE_CLOSED, "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "Three candidate paths for the working group answered 404 with the foundation's not-found "
        "document, so this session read no Eclipse SDV interface page even though the foundation "
        "hosts three listed targets in this repository.",
        attempts=(("https://www.eclipse.org/projects/group.php?project_group=automotive", 404, 9535,
                   "404 File not found | The Eclipse Foundation"),
                  ("https://www.eclipse.org/community/automotive/", 404, 8454,
                   "404 File not found | The Eclipse Foundation"),
                  ("https://www.eclipse.org/projects/profiles.php", 404, 8454, None))),
    org("DDS", "OMG DDS", "OPERATING SYSTEMS AND MIDDLEWARE", "https://www.omg.org/spec/DDS/1.4/",
        200, 81107, "About the Data Distribution Service Specification Version 1.4",
        "Data Distribution Service specification", "1.4",
        "PUBLISHED_SPECIFICATION_EDITION_OBSERVED",
        "The fetched specification page states Version 1.4 in its own title and headings, which is "
        "the edition this repository's bound slice names.",
        implementation="PUBLISHED_SPECIFICATION_READER",
        verification="SPEC_READER_CONFORMANCE_PLUS_DEVICE_EXERCISE"),
    org("ZENOH", "Zenoh", "OPERATING SYSTEMS AND MIDDLEWARE", "https://zenoh.io/", 200, 31465,
        "Zenoh - The Zero Overhead, Pub/Sub, Store, Query, and Compute Protocol.", "Zenoh protocol",
        VERSION_NOT_NAMED, "PUBLISHED_SPECIFICATION_EDITION_OBSERVED",
        "The fetched document describes the protocol surface and carries version-shaped strings "
        "(0.165.0, 7.5.0, 114.64.0) that it does not label as a protocol release, so no edition is "
        "recorded.",
        implementation="PUBLISHED_SPECIFICATION_READER",
        verification="SPEC_READER_CONFORMANCE_PLUS_DEVICE_EXERCISE"),
    org("ROS2", "ROS 2", "OPERATING SYSTEMS AND MIDDLEWARE",
        "https://docs.ros.org/en/rolling/index.html", 200, 8403, "Making sure you're not a bot!",
        None, VERSION_SOURCE_CLOSED, "SOURCE_NOT_ACCESSIBLE_THIS_SESSION",
        "The documentation host answered 200 with a bot-verification interstitial instead of a "
        "release page, and the releases path returned numeric strings this session could not read as "
        "an edition, so the interface set stays unrecorded from this measurement.",
        attempts=(("https://docs.ros.org/en/rolling/The-ROS2-Project/Releases.html", 200, 7160,
                   None),)),
]

# Region families the predecessor row claimed and no named organization above covers. Section 5
# forbids silently removing scope, so each keeps its own record with the honest state: no source
# was located for it in this session either.
REGION_FAMILY_NOTE = {
    "Africa": ("No organization in the mission's section 9 list is located in Africa, and no African "
               "manufacturer, tier supplier or standards body was identified from a public "
               "authoritative source read this session."),
    "Latin America": ("No organization in the mission's section 9 list is located in Latin America, "
                      "and no regional manufacturer, tier supplier or standards body was identified "
                      "from a public authoritative source read this session."),
    "Middle East": ("No organization in the mission's section 9 list is located in the Middle East, "
                    "and no regional manufacturer, tier supplier or standards body was identified "
                    "from a public authoritative source read this session."),
    "Oceania": ("No organization in the mission's section 9 list is located in Oceania, and no "
                "regional manufacturer, tier supplier or standards body was identified from a public "
                "authoritative source read this session."),
    "Southeast Asia": ("No organization in the mission's section 9 list is located in Southeast "
                       "Asia, and no regional manufacturer, tier supplier or standards body was "
                       "identified from a public authoritative source read this session."),
    "global": ("The mission closes section 9 by extending the assessment to all other relevant "
               "regions, suppliers, standards organizations and emerging automotive ecosystems. No "
               "named organization stands for that clause, and this session located no public "
               "authoritative source that enumerates it."),
}
# The register path is the only document that states what these six rows cover, because no external
# source was read for them.
REGISTER_REFERENCE = ("https://github.com/zarc-labs/OAIF/blob/main/research/"
                      "oem-interface-evaluation-2026-12-20/oem-interface-evaluation.json")

SCAN_REFERENCE = "https://pypi.org/simple/"
SCAN_DETAIL = (
    "The wave-4 measurement this repository carries scanned the full public package index name "
    "index: 970,681 project names from a 50,179,957-byte fetch of pypi.org/simple, of which 118 "
    "carry a manufacturer brand token drawn from tesla, ford, bmw, hyundai, kia, toyota, volvo, "
    "porsche, nissan, honda, gm, stellantis, byd, vw, volkswagen, mercedes, teslemetry and "
    "carconnectivity. Every branded project fetched in the recorded environment is either an "
    "unofficial client for a hosted account service or a name collision. The closest genuinely "
    "offline artifact, tesla-protocol 6.3.2, is a pure wheel of 358,903 bytes whose protobuf "
    "bindings resolve beside this runner, and whose 505-character description and 27 releases "
    "contain zero occurrences of unofficial, authorized, proprietary or any rights statement.")

# --- derived per-entry text ------------------------------------------------------------------

SEMANTICS_LEAD = {
    "PUBLISHED_SPECIFICATION_EDITION_OBSERVED": "A public specification page was read and it names "
                                                "its own edition:",
    "NAMED_PRODUCT_FAMILY_NO_TRANSPORT_READ": "The fetched document names a product family but "
                                              "defines no message, transport or ABI:",
    "NAMED_SURFACE_LISTS_NO_INTERFACE": "The fetched document is an interface or product surface "
                                        "that lists no interface definition:",
    "NO_INTERFACE_SEMANTICS_OBSERVED": "The fetched document names no interface semantics at all:",
    "PACKAGE_ARTIFACT_OBSERVED_IN_SCAN": "No publisher document was readable; the only artifact "
                                         "carrying a version token is a public index project:",
    "SOURCE_NOT_ACCESSIBLE_THIS_SESSION": "Nothing was read, so no interface semantics are "
                                          "recorded for this organization:",
}
def coverage_tokens(key: str) -> list[str]:
    """The catalog targets that already stand for this organization, read from the register."""
    catalog = json.loads((REPO / CATALOG_DOC).read_bytes().decode("utf-8"))
    rows = {entry["id"]: entry for entry in catalog["entries"]}
    tokens = []
    for target in LINKED_TARGETS.get(key, ()):
        entry = rows.get(target)
        if entry is None:
            raise BuildError(f"{key} links {target}, which the catalog does not list")
        state = "EXECUTABLE_SLICE_BOUND" if entry["state"] == "EXECUTABLE_SLICE" \
            else "CATALOG_ROW_BOUND"
        tokens.append(f"{state}:{target}")
    return tokens or ["NO_COVERAGE_ESTABLISHED"]


def missing_tokens(tokens: list[str]) -> list[str]:
    if tokens == ["NO_COVERAGE_ESTABLISHED"]:
        return ["NO_INTERFACE_DEFINITION_AND_NO_SLICE"]
    if any(t.startswith("EXECUTABLE_SLICE_BOUND:") for t in tokens):
        return ["SLICE_BOUND_BUT_QUALIFICATION_OPEN"]
    return ["BOUND_ROW_WITHOUT_SLICE"]


def source_record(url: str, status: int, size: int, title: str | None,
                  attempts: list, note: str | None) -> dict[str, Any]:
    """What this session saw at the publisher endpoint, stated as a measurement."""
    return {
        "url": url,
        "http_status": status if status else None,
        "connection_completed": bool(status),
        "bytes_retrieved": size,
        "observed_page_title": title,
        "status_note": note,
        "fetched": ASSESSMENT_DATE,
        "additional_attempts": [{"url": u, "http_status": s if s else None, "bytes_retrieved": n,
                                 "observed_page_title": rest[0] if rest else None}
                                for (u, s, n, *rest) in attempts],
    }


def organization_entry(row: dict[str, Any]) -> dict[str, Any]:
    group = row["group"]
    region = GROUP_REGION.get(group, "global")
    status = row["status"]
    state = STATUS_TO_STATE[status]
    note = row["status_note"]
    override = STATUS_OVERRIDES.get(row["key"])
    if override:
        state, note = override
    elif state == "PUBLIC_SOURCE_READ_THIS_SESSION" and row["key"] in ("MERCEDES-BENZ", "FORD"):
        state = "SOURCE_SERVES_BROWSER_RUNTIME_THIS_SESSION"
        note = ("http 200 whose readable body is a browser application shell; the title and the "
                "strings quoted here were taken from that document")
    tokens = coverage_tokens(row["key"])
    semantics = row["semantics"]
    implementation = row["implementation"] or (
        "NOT_SELECTED_SOURCE_NOT_ACCESSIBLE" if semantics == "SOURCE_NOT_ACCESSIBLE_THIS_SESSION"
        else "NOT_SELECTED_PENDING_INTERFACE_DEFINITION")
    verification = row["verification"] or (
        "SPEC_READER_CONFORMANCE_PLUS_DEVICE_EXERCISE"
        if implementation == "PUBLISHED_SPECIFICATION_READER"
        else "SLICE_AND_DEVICE_EXERCISE_AFTER_ACCESS"
        if implementation == "EXISTING_TARGET_EXTENSION"
        else "NOT_SELECTED_PENDING_INTERFACE_DEFINITION")
    if semantics == "SOURCE_NOT_ACCESSIBLE_THIS_SESSION":
        rights = "SOURCE_NOT_ACCESSIBLE_THIS_SESSION"
    elif semantics in ("NAMED_SURFACE_LISTS_NO_INTERFACE", "NO_INTERFACE_SEMANTICS_OBSERVED",
                       "NAMED_PRODUCT_FAMILY_NO_TRANSPORT_READ"):
        rights = "NO_TERMS_DOCUMENT_READ_THIS_SESSION"
    else:
        rights = "NOT_RECORDED"
    qualification = "NOT_QUALIFIED_SLICE_BOUND" if any(t.startswith("EXECUTABLE_SLICE_BOUND:")
                                                       for t in tokens) \
        else "NOT_QUALIFIED_NO_SLICE_RECORDED"
    fields = {
        "organization": row["organization"],
        "technology_or_platform": row["platform"] or "NOT_ESTABLISHED",
        "exact_version": row["version"],
        "public_authoritative_source": source_record(row["url"], status, row["size"], row["title"],
                                                     row["attempts"], note),
        "relevant_interface_semantics": {"state": semantics,
                                         "detail": f"{SEMANTICS_LEAD[semantics]} {row['detail']}"},
        "existing_oaif_coverage": tokens,
        "missing_oaif_coverage": missing_tokens(tokens),
        "implementation_approach": {"state": implementation, "detail": implementation_detail(
            implementation, row, group)},
        "verification_approach": {"state": verification, "detail": verification_detail(
            verification, row)},
        "rights_and_licensing_constraints": {"state": rights, "detail": rights_detail(rights, row)},
        "actual_qualification_state": {"state": qualification, "detail": qualification_detail(
            qualification, tokens, row)},
    }
    return {
        "record_id": RECORD_PREFIX + row["key"],
        "record_kind": "ORGANIZATION",
        "mission_group": group,
        "regions": [region, "global"] if region != "global" else ["global"],
        "assessment_state": state,
        "catalog_row": FAMILY_ROWS[group],
        "section_9_fields": fields,
    }


def implementation_detail(state: str, row: dict[str, Any], group: str) -> str:
    who = row["organization"]
    if state == "NOT_SELECTED_SOURCE_NOT_ACCESSIBLE":
        return (f"No interface definition for {who} was readable in this session, so no binding "
                f"strategy is selectable; the row stays a research target rather than an "
                f"implementation plan.")
    if state == "NOT_SELECTED_PENDING_INTERFACE_DEFINITION":
        return (f"A binding for {who} waits on an interface definition this assessment did not "
                f"obtain; nothing in the {group} record supports choosing a profile family yet.")
    if state == "PUBLISHED_SPECIFICATION_READER":
        return (f"{who} publishes a readable specification surface, so the candidate approach is a "
                f"repository-authored reader of that document rather than a vendored implementation.")
    return (f"{who} already has a bound target in this register, so the approach is to extend that "
            f"target rather than to open a second one beside it.")


def verification_detail(state: str, row: dict[str, Any]) -> str:
    who = row["organization"]
    if state == "NOT_SELECTED_PENDING_INTERFACE_DEFINITION":
        return (f"No verification method is recorded for {who}: an acceptance and refusal case "
                f"cannot be authored before an interface definition exists to state it against.")
    if state == "SPEC_READER_CONFORMANCE_PLUS_DEVICE_EXERCISE":
        return (f"Verification for {who} needs a conformance pass over the published document plus "
                f"one host-side and one device-side exchange recorded beside the edition it ran "
                f"against.")
    return (f"Verification for {who} needs a bound slice exercised on a host and on target hardware, "
            f"with the edition and access basis recorded in the same run.")


def rights_detail(state: str, row: dict[str, Any]) -> str:
    who = row["organization"]
    if state == "SOURCE_NOT_ACCESSIBLE_THIS_SESSION":
        return (f"No term of use for {who} was reachable from this host, so this register records no "
                f"rights position in either direction.")
    if state == "NO_TERMS_DOCUMENT_READ_THIS_SESSION":
        return (f"The fetched {who} document carries no redistribution, interoperability or access "
                f"term this session read, so no rights position is recorded.")
    return (f"No rights term was transcribed for {who}: a public specification page is a document, "
            f"not a clearance, and this repository holds no written permission.")


def qualification_detail(state: str, tokens: list[str], row: dict[str, Any]) -> str:
    who = row["organization"]
    if state == "NOT_QUALIFIED_SLICE_BOUND":
        return (f"{who} has a bound reference slice ({', '.join(t.split(':', 1)[1] for t in tokens)}), "
                f"which is an exercise inside this repository and not a qualification; no external "
                f"party has assessed it.")
    return (f"{who} has no slice in this register, so its qualification state is unassessed by the "
            f"reference tool and nothing in this record qualifies it.")


def region_entry(region: str) -> dict[str, Any]:
    """A region the predecessor claimed and no section 9 organization carries."""
    note = REGION_FAMILY_NOTE[region]
    fields = {
        "organization": f"{region} automotive ecosystem (region family)",
        "technology_or_platform": "NOT_ESTABLISHED",
        "exact_version": VERSION_NOT_NAMED,
        "public_authoritative_source": {
            "url": REGISTER_REFERENCE, "http_status": None, "connection_completed": None,
            "bytes_retrieved": None,
            "observed_page_title": "this register: the only document that states the scope",
            "status_note": "no external publisher source was located for this scope in this session",
            "fetched": ASSESSMENT_DATE, "additional_attempts": [],
        },
        "relevant_interface_semantics": {"state": "NO_INTERFACE_SEMANTICS_OBSERVED",
                                         "detail": f"{note} The predecessor row listed {region} among "
                                                   "twelve regions in one undifferentiated entry, "
                                                   "which is the placeholder section 5 refuses."},
        "existing_oaif_coverage": ["NO_COVERAGE_ESTABLISHED"],
        "missing_oaif_coverage": ["NO_INTERFACE_DEFINITION_AND_NO_SLICE"],
        "implementation_approach": {"state": "NOT_SELECTED_PENDING_INTERFACE_DEFINITION",
                                    "detail": f"No named organization carries {region}, so no "
                                              f"interface definition exists to select a binding "
                                              f"strategy from."},
        "verification_approach": {"state": "NOT_SELECTED_PENDING_INTERFACE_DEFINITION",
                                  "detail": f"Nothing is verifiable for {region} until an organization "
                                            f"and its interface identity are named in a later record."},
        "rights_and_licensing_constraints": {"state": "NOT_RECORDED",
                                             "detail": f"No rights term exists to read for a region "
                                                       f"that names no organization."},
        "actual_qualification_state": {"state": "NOT_QUALIFIED_NO_SLICE_RECORDED",
                                       "detail": f"{region} keeps its scope from the predecessor row "
                                                 f"with no slice and no qualification recorded, which "
                                                 f"is the honest state rather than a removed line."},
    }
    return {
        "record_id": FAMILY_ROWS[region],
        "record_kind": "REGION_FAMILY",
        "mission_group": CLOSING_SCOPE if region == "global" else region,
        "regions": [region] if region != "global" else ["global"],
        "assessment_state": "SOURCE_MEASURED_IN_EARLIER_RECORD_ONLY",
        "catalog_row": FAMILY_ROWS[region],
        "section_9_fields": fields,
    }


def scan_entry() -> dict[str, Any]:
    """The package-index measurement, kept as its own record instead of pasted per organization."""
    fields = {
        "organization": "public package index name scan (evidence record)",
        "technology_or_platform": "Python Package Index project-name index",
        "exact_version": "6.3.2",
        "public_authoritative_source": {
            "url": SCAN_REFERENCE, "http_status": 200, "connection_completed": True,
            "bytes_retrieved": 50179957,
            "observed_page_title": "Simple index",
            "status_note": "the wave-4 sweep recorded these bytes; this session opened no new "
                           "index fetch",
            "fetched": "recorded by the wave-4 sweep this repository carries",
            "additional_attempts": [],
        },
        "relevant_interface_semantics": {"state": "PACKAGE_ARTIFACT_OBSERVED_IN_SCAN",
                                         "detail": SCAN_DETAIL},
        "existing_oaif_coverage": ["NO_COVERAGE_ESTABLISHED"],
        "missing_oaif_coverage": ["NO_INTERFACE_DEFINITION_AND_NO_SLICE"],
        "implementation_approach": {"state": "NOT_SELECTED_PENDING_INTERFACE_DEFINITION",
                                    "detail": "An index scan names projects, not interfaces, so it "
                                              "selects no binding strategy; it states which brand "
                                              "tokens exist as unofficial clients."},
        "verification_approach": {"state": "NOT_SELECTED_PENDING_INTERFACE_DEFINITION",
                                  "detail": "The scan is reproducible against the same index and "
                                            "verifies nothing about a vehicle interface; no OEM "
                                            "service was contacted."},
        "rights_and_licensing_constraints": {"state": "NOT_RECORDED",
                                             "detail": "The scanned artifact whose text was read "
                                                       "carries zero occurrences of any rights term, "
                                                       "so no position is recorded from it."},
        "actual_qualification_state": {"state": "NOT_QUALIFIED_NO_SLICE_RECORDED",
                                       "detail": "The scan supports an absence statement only: it "
                                                 "qualifies nothing and claims no worldwide absence."},
    }
    return {
        "record_id": FAMILY_ROWS["scan"], "record_kind": "EVIDENCE_RECORD",
        "mission_group": CLOSING_SCOPE, "regions": ["global"],
        "assessment_state": "SOURCE_MEASURED_IN_EARLIER_RECORD_ONLY",
        "catalog_row": FAMILY_ROWS["scan"], "section_9_fields": fields,
    }


def predecessor_record() -> dict[str, Any]:
    """The row this register replaces, carried forward so the split cannot lose its proof.

    While ``bindings/catalog.json`` still lists the placeholder the builder reads it from there, so
    the kept copy cannot be authored wrongly. Once the split lands the committed register itself is
    the record: the builder reads its own previous output rather than paraphrasing a scope statement
    it no longer has a source for. A regenerated register that dropped the predecessor's twelve
    regions would fail ``test_oem_interface_evaluation``.
    """
    catalog = json.loads((REPO / CATALOG_DOC).read_bytes().decode("utf-8"))
    live = next((entry for entry in catalog["entries"] if entry["id"] == PREDECESSOR_ID), None)
    if live is not None:
        return live
    if (HERE / OUT_NAME).is_file():
        kept = json.loads((HERE / OUT_NAME).read_bytes().decode("utf-8")).get("predecessor_record")
        if isinstance(kept, dict) and kept.get("id") == PREDECESSOR_ID and kept.get("regions"):
            return kept
    raise BuildError(f"neither {CATALOG_DOC} nor the committed register carries {PREDECESSOR_ID}, "
                     f"so the region preservation proof would have no source")


def catalog_rows(entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The eighteen binding-catalog targets that replace the predecessor row.

    Each states the six control points section 5 names -- interface identity, version, permission
    basis, mapping disposition, evidence, qualification requirement -- in a labelled clause the
    register's own gate can read back.
    """
    members: dict[str, list[dict[str, Any]]] = {}
    for entry in entries:
        members.setdefault(entry["catalog_row"], []).append(entry)
    spec = (
        ("OEMIF-EU-PASSENGER-OEM", "European passenger car OEM interface evaluation surfaces",
         ["Europe", "global"], "https://developer.mercedes-benz.com/",
         "developer surfaces published by Audi, BMW, JLR, Mercedes-Benz, Polestar, Porsche, "
         "Renault, Stellantis, Volvo Cars and Volkswagen Group",
         "no European OEM page read this session states an edition; the corporate and developer "
         "documents name products, not interfaces",
         "no published interface was readable, so no permission basis exists to map from"),
        ("OEMIF-NA-PASSENGER-OEM", "North American passenger and light-truck OEM interface "
         "evaluation surfaces", ["North America", "global"], "https://developer.gm.com/",
         "developer surfaces published by Ford, General Motors, Lucid, Rivian and Tesla",
         "the only version token this assessment holds for the group is the public index project "
         "6.3.2, not an OEM interface edition",
         "two portals answered as application shells and one refused this host entirely, so the "
         "permission basis is unrecorded for every member"),
        ("OEMIF-JP-PASSENGER-OEM", "Japanese passenger and commercial OEM interface evaluation "
         "surfaces", ["Japan", "global"], "https://global.toyota/en/",
         "connected-vehicle surfaces published by Honda, Hino, Isuzu, Mazda, Mitsubishi Motors, "
         "Nissan, Subaru, Suzuki, Toyota and Woven by Toyota",
         "no Japanese OEM page read this session names an interface edition",
         "one member refused this host and another is unreachable from it, so no access term was "
         "read for the group"),
        ("OEMIF-KR-PASSENGER-OEM", "Korean OEM and mobility software interface evaluation surfaces",
         ["South Korea", "global"], "https://www.hyundai.com/worldwide/en",
         "connected-vehicle surfaces published by Genesis, Hyundai, Hyundai Mobis, Kia and Pleos",
         "no Korean OEM page read this session names an interface edition",
         "the group's software platform is unreachable from this host and its second member "
         "returns not-found documents, so no permission basis was read"),
        ("OEMIF-CN-PASSENGER-OEM", "Chinese OEM interface evaluation surfaces",
         ["China", "global"], "https://www.bydglobal.com/",
         "vehicle and cloud surfaces published by BYD, Changan, Chery, Geely, Great Wall Motor, "
         "Huawei, Li Auto, NIO, SAIC Motor, XPeng and Xiaomi",
         "no Chinese OEM page read this session names an interface edition",
         "every fetched document is a corporate or consumer site carrying no interoperability term, "
         "and one member is an ecosystem clause rather than an organization"),
        ("OEMIF-IN-PASSENGER-OEM", "Indian OEM interface evaluation surfaces", ["India", "global"],
         "https://www.mahindra.com/",
         "vehicle and tracking surfaces published by Ashok Leyland, Ather, Eicher, Maruti Suzuki, "
         "Mahindra and Tata Motors",
         "no Indian OEM page read this session names an interface edition",
         "one member returned an interstitial challenge instead of a document and two roots returned "
         "114-byte stubs, so no permission basis was read"),
        ("OEMIF-COMMERCIAL-VEHICLE", "Commercial and specialty vehicle interface evaluation surfaces",
         ["global"], "https://www.daimlertruck.com/",
         "fleet and machine surfaces published by Caterpillar, Coretura, Daimler Truck, Deere, "
         "Iveco, Komatsu, PACCAR, TRATON and Volvo Group",
         "no commercial vehicle page read this session names an interface edition; the agricultural "
         "and off-road families are covered by listed ISOBUS, J1939 and FMS targets instead",
         "the fetched documents are equipment catalogues with no access term, and the mission's "
         "agricultural machinery supplier clause names no organization"),
        ("OEMIF-TIER1-SUPPLIER", "Tier 1 supplier interface evaluation surfaces", ["global"],
         "https://www.bosch-mobility.com/",
         "component and domain-controller surfaces published by AUMOVIO, Aisin, Aptiv, Bosch, "
         "Denso, ETAS, Forvia, Harman, Magna, Visteon and ZF",
         "no supplier page read this session names an interface edition; the fetched documents carry "
         "product names only",
         "two members refused this host, so their access terms were never read, and the remaining "
         "documents state none"),
        ("OEMIF-SILICON-COMPUTING", "Semiconductor and compute platform interface evaluation "
         "surfaces", ["global"], "https://developer.nvidia.com/drive",
         "board and SDK surfaces published by AMD, Arm, Infineon, Intel, Mobileye, NVIDIA, NXP, "
         "Qualcomm, Renesas, RISC-V, STMicroelectronics and Texas Instruments",
         "the ratified RISC-V specification index and the Arm architecture page name no release "
         "number in the fetched documents",
         "SDK download surfaces sit behind agreements this assessment did not accept, and two "
         "members are unreachable or return not-found documents"),
        ("OEMIF-ENGINEERING-TOOLCHAIN", "Engineering and toolchain interface evaluation surfaces",
         ["global"], "https://www.vector.com/int/en/products/products-a-z/",
         "tool and format surfaces published by ANSYS, AVL, Applied Intuition, Cadence, DSPACE, "
         "Elektrobit, ETAS, FEV, IPG Automotive, Lauterbach, MathWorks, Modelon, Siemens, Synopsys "
         "and Vector",
         "no toolchain page read this session names the edition of an exchange format; the "
         "simulation and measurement formats those tools consume are already listed targets",
         "the fetched portfolio and product pages carry no redistribution or interoperability term, "
         "and one member refused this host on both paths"),
        ("OEMIF-OS-MIDDLEWARE", "Operating system and middleware interface evaluation surfaces",
         ["global"], "https://www.autosar.org/standards/classic-platform",
         "platform surfaces published by Eclipse SDV, FreeRTOS, INTEGRITY, Linux, QNX, Ubuntu and "
         "VxWorks",
         "the read editions are VxWorks 653 as a profile designation and Zephyr v4.4.0 labelled "
         "current beside a 6.0.0 asset path; the remaining documents name none",
         "the fetched documents are product and archive pages; the middleware bodies this row names "
         "publish their own terms and this register records none of them"),
        ("OEMIF-AFRICA-ECOSYSTEM", "African automotive ecosystem interface evaluation scope",
         ["Africa"], REGISTER_REFERENCE, "no interface identity: the region names no organization",
         "no version to state for a region that names no organization",
         "no permission basis exists to record for an unnamed counterparty"),
        ("OEMIF-LATIN-AMERICA-ECOSYSTEM", "Latin American automotive ecosystem interface evaluation "
         "scope", ["Latin America"], REGISTER_REFERENCE,
         "no interface identity: the region names no organization",
         "no version to state for a region that names no organization",
         "no permission basis exists to record for an unnamed counterparty"),
        ("OEMIF-MIDDLE-EAST-ECOSYSTEM", "Middle East automotive ecosystem interface evaluation scope",
         ["Middle East"], REGISTER_REFERENCE,
         "no interface identity: the region names no organization",
         "no version to state for a region that names no organization",
         "no permission basis exists to record for an unnamed counterparty"),
        ("OEMIF-OCEANIA-ECOSYSTEM", "Oceanian automotive ecosystem interface evaluation scope",
         ["Oceania"], REGISTER_REFERENCE,
         "no interface identity: the region names no organization",
         "no version to state for a region that names no organization",
         "no permission basis exists to record for an unnamed counterparty"),
        ("OEMIF-SOUTHEAST-ASIA-ECOSYSTEM", "Southeast Asian automotive ecosystem interface "
         "evaluation scope", ["Southeast Asia"], REGISTER_REFERENCE,
         "no interface identity: the region names no organization",
         "no version to state for a region that names no organization",
         "no permission basis exists to record for an unnamed counterparty"),
        ("OEMIF-GLOBAL-EMERGING-ECOSYSTEM", "Global emerging ecosystem and standards body interface "
         "evaluation scope", ["global"], REGISTER_REFERENCE,
         "no interface identity: the mission's closing clause names no organization",
         "no version to state for an unnamed ecosystem",
         "no permission basis exists to record for an unnamed counterparty"),
        ("OEMIF-PACKAGE-INDEX-EVIDENCE", "Public package index evidence for OEM-adjacent interface "
         "packages", ["global"], SCAN_REFERENCE,
         "the package index carries 118 manufacturer-brand project names, of which one offline "
         "artifact (tesla-protocol 6.3.2) was readable",
         "6.3.2 is the artifact edition the scan recorded and it is not an OEM interface edition",
         "the scanned artifact states no rights position, and an unofficial client for a hosted "
         "account service confers no permission on this repository"),
    )
    rows = []
    for (row_id, name, regions, reference, interface, version, permission) in spec:
        members_of = members.get(row_id, [])
        mapping = mapping_clause(row_id, members_of)
        evidence = evidence_clause(row_id, members_of)
        scope = (
            f"No executable OAIF binding qualified in this candidate. Member of the OEM interface "
            f"evaluation family {FAMILY}, record {row_id}, which replaces the single "
            f"{PREDECESSOR_ID} placeholder under mission section 5: interface identity, version, "
            f"permission basis, mapping disposition, evidence and qualification requirement are "
            f"stated per row instead of asserted for twelve regions at once. "
            f"INTERFACE: {interface}. VERSION: {version}. PERMISSION: {permission}. "
            f"MAPPING: {mapping} EVIDENCE: {evidence} Regions are research scope, not a market, "
            f"regulatory or homologation claim, and no row here claims access to a proprietary "
            f"interface.")
        rows.append({
            "id": row_id, "name": name, "layer": "automotive_model", "regions": regions,
            "reference": reference, "state": "PLANNED_NOT_TESTED",
            "evidence_basis": "NO_SLICE_RECORDED", "profile": None, "profile_version": None,
            "scope": scope, "qualification": qualification_clause(row_id, members_of),
            "qualification_state": "NOT_ASSESSED_BY_REFERENCE_TOOL", "exercise_kind": None,
        })
    return rows


def mapping_clause(row_id: str, members: list[dict[str, Any]]) -> str:
    """The mapping disposition this row's evidence supports, which is never a mapping."""
    organizations = [e for e in members if e["record_kind"] == "ORGANIZATION"]
    if not organizations:
        return ("no mapping is proposed: this row carries no organization record with a publisher "
                "document, so there is no semantic surface to place beside an interface. ")
    readable = [e for e in organizations if e["assessment_state"] in
                ("PUBLIC_SOURCE_READ_THIS_SESSION", "SOURCE_SERVES_BROWSER_RUNTIME_THIS_SESSION")]
    return (f"{len(readable)} of {len(organizations)} member records yielded a document this session "
            f"could read, and none of them names an interface definition, so no OAIF core member has "
            f"an admitted mapping here and none is drafted from an organization's name. ")


def evidence_clause(row_id: str, members: list[dict[str, Any]]) -> str:
    organizations = [e for e in members if e["record_kind"] == "ORGANIZATION"]
    if not organizations:
        if row_id == FAMILY_ROWS["scan"]:
            return (f"{SCAN_DETAIL} The scan was run against {SCAN_REFERENCE} and contacted no "
                    f"manufacturer service.")
        return ("the evidence for this row is the absence of a named organization in mission section "
                "9, recorded in this register rather than in an external document, alongside the "
                "predecessor row's own claim of this region.")
    states: dict[str, int] = {}
    for entry in organizations:
        states[entry["assessment_state"]] = states.get(entry["assessment_state"], 0) + 1
    counted = ", ".join(f"{count} {state.lower()}" for state, count in sorted(states.items()))
    editions = sorted({e["section_9_fields"]["exact_version"] for e in organizations
                       if e["section_9_fields"]["exact_version"] not in
                       (VERSION_NOT_NAMED, VERSION_PAGE_NAMES_NONE, VERSION_SOURCE_CLOSED)})
    edition_text = (f" Edition tokens read from a fetched document: {', '.join(editions)}."
                    if editions else " No fetched document in this group named an edition token.")
    return (f"{len(organizations)} member records in the register each carry a measured publisher "
            f"endpoint: {counted}.{edition_text} Every count is an HTTP measurement from this host on "
            f"{ASSESSMENT_DATE}, which says what was reachable and nothing about the organization's "
            f"engineering.")


def qualification_clause(row_id: str, members: list[dict[str, Any]]) -> str:
    """The concrete next action: what has to be obtained before this row can move.

    The register's own catalog gate refuses two rows that share one next action verbatim, so the
    scopes that name no organization state the region they belong to inside the action.
    """
    organizations = [e for e in members if e["record_kind"] == "ORGANIZATION"]
    if row_id == FAMILY_ROWS["scan"]:
        return ("Re-run the index scan against the current package listing and record which brand "
                "names resolve to a genuine offline interface definition rather than an account "
                "client")
    if not organizations:
        scope = next(r for r, row in FAMILY_ROWS.items() if row == row_id)
        return (f"Identify a named {scope} organization in this scope, record the interface document "
                f"and permission basis it publishes, then bind one profile before any mapping is "
                f"claimed for {row_id}")
    who = ", ".join(sorted(e["section_9_fields"]["organization"] for e in organizations)[:3])
    verbs = {
        FAMILY_ROWS["EUROPE"]: "Obtain a written vehicle interface specification from each member",
        FAMILY_ROWS["NORTH AMERICA"]: "Obtain the developer programme terms and an API catalogue "
                                      "listing for each member",
        FAMILY_ROWS["JAPAN"]: "Obtain the connected-vehicle interface document each member publishes "
                              "or confirms that it publishes none",
        FAMILY_ROWS["KOREA"]: "Obtain a reachable publisher endpoint for each member and record the "
                              "interface edition it names",
        FAMILY_ROWS["CHINA"]: "Obtain the account-service contract and message definitions each "
                              "member offers to third-party integrators",
        FAMILY_ROWS["INDIA"]: "Obtain the tracking and telematics interface editions each member "
                              "declares, then record the relation to the listed AIS-140 target",
        FAMILY_ROWS["COMMERCIAL AND SPECIALTY VEHICLES"]: "Obtain the fleet and machine bus "
                                                          "specifications each member publishes, then "
                                                          "record how they meet J1939, FMS and ISOBUS",
        FAMILY_ROWS["TIER 1"]: "Obtain the component and domain-controller API documents "
                               "each member makes available to integration partners",
        FAMILY_ROWS["SEMICONDUCTOR AND COMPUTING"]: "Obtain the board support package interface "
                                                    "document each member distributes, with the "
                                                    "release it belongs to",
        FAMILY_ROWS["ENGINEERING AND TOOLCHAIN"]: "Obtain the exchange-format specification and "
                                                  "version each member's tools read or write",
        FAMILY_ROWS["OPERATING SYSTEMS AND MIDDLEWARE"]: "Record the release and interface contract "
                                                         "each member publishes, then pin the edition "
                                                         "a future slice exercises",
    }
    lead = verbs[row_id]
    return (f"{lead} -- starting with {who} -- together with the written interoperability permission "
            f"that covers it, then bind one profile, record a host exchange and state the edition the "
            f"run used")


def build() -> dict[str, Any]:
    entries = [organization_entry(row) for row in ORGANIZATIONS]
    entries += [region_entry(region) for region in (*REGION_FAMILIES, "global")]
    entries.append(scan_entry())
    ids = [e["record_id"] for e in entries]
    if len(ids) != len(set(ids)):
        raise BuildError(f"record ids repeat: {[i for i in ids if ids.count(i) > 1]}")
    names = [e["section_9_fields"]["organization"].split(" (")[0] for e in entries
             if e["record_kind"] == "ORGANIZATION"]
    if len(names) != len(set(names)):
        raise BuildError(f"an organization is recorded twice: {[n for n in names if names.count(n) > 1]}")
    rows = catalog_rows(entries)
    vocab = {
        "assessment_state": list(ASSESSMENT_STATES),
        "exact_version_sentinel": [VERSION_NOT_NAMED, VERSION_PAGE_NAMES_NONE, VERSION_SOURCE_CLOSED],
        "relevant_interface_semantics": list(SEMANTICS_STATES),
        "existing_oaif_coverage": list(COVERAGE_STATES),
        "missing_oaif_coverage": list(MISSING_STATES),
        "implementation_approach": list(IMPLEMENTATION_STATES),
        "verification_approach": list(VERIFICATION_STATES),
        "rights_and_licensing_constraints": list(RIGHTS_STATES),
        "actual_qualification_state": list(QUALIFICATION_STATES),
        "record_kind": list(RECORD_KINDS),
        "mission_group": [*MISSION_GROUPS, *REGION_FAMILIES, CLOSING_SCOPE],
    }
    for entry in entries:
        validate_entry(entry, vocab)
    organizations = [e for e in entries if e["record_kind"] == "ORGANIZATION"]
    read = [e for e in organizations if e["assessment_state"] in
            ("PUBLIC_SOURCE_READ_THIS_SESSION", "SOURCE_SERVES_BROWSER_RUNTIME_THIS_SESSION")]
    return {
        "format": FAMILY,
        "status": "MEASURED_INTERFACE_EVALUATION",
        "assessment_date": ASSESSMENT_DATE,
        "mission_source": f"{MISSION_DOC} sections 5 and 9",
        "family_identity": FAMILY,
        "family_statement": (
            "A controlled OEM-specific interface evaluation framework: one record per organization "
            "named in mission section 9, eleven fields each, every field value from a closed "
            "vocabulary, and eighteen differentiated binding targets replacing the single "
            "REGIONAL-OEM placeholder. The framework records what a public source showed and what "
            "it did not; it asserts no access to a proprietary interface and no compatibility "
            "inferred from an organization's name."),
        "section_9_fields": list(SECTION_9_FIELDS),
        "vocabularies": vocab,
        "predecessor_record": predecessor_record(),
        "totals": {
            "records": len(entries),
            "organizations": len(organizations),
            "region_family_records": len([e for e in entries if e["record_kind"] == "REGION_FAMILY"]),
            "evidence_records": len([e for e in entries if e["record_kind"] == "EVIDENCE_RECORD"]),
            "publisher_endpoints_recorded": sum(
                1 + len(e["section_9_fields"]["public_authoritative_source"]["additional_attempts"])
                for e in organizations),
            "organizations_by_assessment_state": {
                state: len([e for e in organizations if e["assessment_state"] == state])
                for state in ASSESSMENT_STATES},
            "organizations_with_public_source_read": len(read),
            "organizations_without_public_source_read": len(organizations) - len(read),
            "organizations_naming_an_edition": len([
                e for e in organizations
                if e["section_9_fields"]["exact_version"] not in
                (VERSION_NOT_NAMED, VERSION_PAGE_NAMES_NONE, VERSION_SOURCE_CLOSED)]),
            "organizations_with_existing_coverage": len([
                e for e in organizations
                if e["section_9_fields"]["existing_oaif_coverage"] != ["NO_COVERAGE_ESTABLISHED"]]),
            "organizations_with_no_coverage_established": len([
                e for e in organizations
                if e["section_9_fields"]["existing_oaif_coverage"] == ["NO_COVERAGE_ESTABLISHED"]]),
            "catalog_rows_replacing_predecessor": len(rows),
            "predecessor_regions": len(predecessor_record()["regions"]),
            "predecessor_regions_preserved": len(
                set(predecessor_record()["regions"]) & catalog_regions(rows)),
        },
        "catalog_rows": rows,
        "entries": entries,
    }


def catalog_regions(rows: list[dict[str, Any]]) -> set[str]:
    return {region for row in rows for region in row["regions"]}


def validate_entry(entry: dict[str, Any], vocab: dict[str, list[str]]) -> None:
    """Refuse a record whose fields drift outside the closed vocabulary or overstate coverage."""
    fields = entry["section_9_fields"]
    missing = [name for name in SECTION_9_FIELDS if name not in fields]
    if missing:
        raise BuildError(f"{entry['record_id']} omits section 9 fields {missing}")
    if entry["assessment_state"] not in ASSESSMENT_STATES:
        raise BuildError(f"{entry['record_id']} assessment_state "
                         f"{entry['assessment_state']!r} is outside the vocabulary")
    semantics = fields["relevant_interface_semantics"]["state"]
    if semantics not in SEMANTICS_STATES:
        raise BuildError(f"{entry['record_id']} semantics state {semantics!r} is outside the "
                         f"vocabulary")
    version = fields["exact_version"]
    if version not in (VERSION_NOT_NAMED, VERSION_PAGE_NAMES_NONE, VERSION_SOURCE_CLOSED) \
            and not EDITION_TOKEN.fullmatch(version):
        raise BuildError(f"{entry['record_id']} exact_version {version!r} is neither a sentinel "
                         f"nor an edition token")
    for token in fields["existing_oaif_coverage"]:
        if token.split(":", 1)[0] not in COVERAGE_STATES:
            raise BuildError(f"{entry['record_id']} coverage token {token!r} is outside the "
                             f"vocabulary")
    for token in fields["missing_oaif_coverage"]:
        if token not in MISSING_STATES:
            raise BuildError(f"{entry['record_id']} missing token {token!r} is outside the vocabulary")
    for field, allowed in (("implementation_approach", IMPLEMENTATION_STATES),
                           ("verification_approach", VERIFICATION_STATES),
                           ("rights_and_licensing_constraints", RIGHTS_STATES),
                           ("actual_qualification_state", QUALIFICATION_STATES)):
        state = fields[field]["state"]
        if state not in allowed:
            raise BuildError(f"{entry['record_id']} {field} state {state!r} is outside the vocabulary")
    # The honesty rules the vocabulary exists to enforce.
    if fields["rights_and_licensing_constraints"]["state"].endswith("GRANTED"):
        raise BuildError(f"{entry['record_id']} claims a rights position the vocabulary cannot hold")
    if fields["actual_qualification_state"]["state"] == "NOT_QUALIFIED_SLICE_BOUND" and \
            not any(t.startswith("EXECUTABLE_SLICE_BOUND:")
                    for t in fields["existing_oaif_coverage"]):
        raise BuildError(f"{entry['record_id']} says a slice is bound while its coverage field names "
                         f"none")
    source = fields["public_authoritative_source"]
    if entry["record_kind"] != "ORGANIZATION":
        return
    # A row may only call its semantics unread when the assessment agrees that nothing usable was
    # read: a refusal, a not-found or a connection that never completed.
    if semantics == "SOURCE_NOT_ACCESSIBLE_THIS_SESSION" \
            and not state_not_readable(entry["assessment_state"]):
        raise BuildError(f"{entry['record_id']} records {semantics} beside "
                         f"{entry['assessment_state']}, which states a document was read")
    # An edition may be named only from a document this session retrieved, or from the package index
    # scan the register carries as its own record.
    if version not in (VERSION_NOT_NAMED, VERSION_PAGE_NAMES_NONE, VERSION_SOURCE_CLOSED) \
            and semantics != "PACKAGE_ARTIFACT_OBSERVED_IN_SCAN" \
            and not entry["assessment_state"].endswith(("READ_THIS_SESSION",
                                                        "RUNTIME_THIS_SESSION")):
        raise BuildError(f"{entry['record_id']} names edition {version!r} while its publisher "
                         f"endpoint yielded no document to read it from")
    # A status code that contradicts the stated assessment needs the measurement note that explains
    # it, so an interstitial cannot be recorded as a document that was read.
    if source["http_status"] == 200 \
            and not entry["assessment_state"].endswith(("READ_THIS_SESSION",
                                                        "RUNTIME_THIS_SESSION")) \
            and not source.get("status_note"):
        raise BuildError(f"{entry['record_id']} reports http 200 as "
                         f"{entry['assessment_state']} without the status_note that says why")
    if entry["assessment_state"] == "PUBLIC_SOURCE_READ_THIS_SESSION" \
            and (source["http_status"] != 200 or not source["bytes_retrieved"]):
        raise BuildError(f"{entry['record_id']} claims a source was read beside "
                         f"{source['http_status']!r} at {source['bytes_retrieved']!r} bytes")
    if semantics == "NAMED_SURFACE_LISTS_NO_INTERFACE" \
            and state_not_readable(entry["assessment_state"]):
        raise BuildError(f"{entry['record_id']} says a surface lists no interface although nothing "
                         f"was read from it")


def state_not_readable(state: str) -> bool:
    """True when the assessment records that no usable document was obtained."""
    return state in ("SOURCE_REFUSED_THIS_SESSION", "SOURCE_NOT_FOUND_THIS_SESSION",
                     "SOURCE_UNREACHABLE_THIS_SESSION")


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=HERE / OUT_NAME)
    ap.add_argument("--emit-catalog-fragment", action="store_true",
                    help="print the binding-catalog rows this register authorizes and exit")
    args = ap.parse_args(argv)
    if args.emit_catalog_fragment:
        print(json.dumps(build()["catalog_rows"], indent=2, ensure_ascii=False))
        return 0
    document = build()
    text = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    assert "\r" not in text, "the register must not carry carriage returns"
    args.out.write_bytes(text.encode("utf-8"))
    totals = document["totals"]
    print(f"wrote {args.out}: {len(text.encode('utf-8'))} bytes, sha256 {digest(text)[:16]}, "
          f"{totals['records']} records ({totals['organizations']} organizations, "
          f"{totals['region_family_records']} region families, "
          f"{totals['evidence_records']} evidence record) from "
          f"{totals['publisher_endpoints_recorded']} publisher endpoints, "
          f"{totals['organizations_with_public_source_read']} sources read, "
          f"{totals['organizations_without_public_source_read']} not read, "
          f"{totals['organizations_naming_an_edition']} editions named, "
          f"{totals['catalog_rows_replacing_predecessor']} catalog rows, "
          f"{totals['predecessor_regions_preserved']}/{totals['predecessor_regions']} regions "
          f"preserved")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
