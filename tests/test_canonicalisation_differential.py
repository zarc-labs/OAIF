"""Differential cross-check: two canonicalisations of the conformance corpus.

This module holds a SECOND implementation of the ``oaif-canonical-json/1`` profile -- its own strict
JSON reader and its own byte emitter -- and runs both implementations over every vector in
``conformance/vectors/``, asserting they agree. The second arm is deliberately built differently from
the shipped one on every axis the profile constrains: a UTF-8-octet sort key instead of the
serializer's code-point comparison; a single regular-expression substitution instead of the
serializer's escaper; digit assembly by repeated ``divmod`` instead of ``str``; an explicit work stack
instead of recursive descent; and its own UTF-8 validator instead of the codec. It is written against
the six ``normalization_rules`` the corpus itself declares plus the reading pipeline its README
states, not against ``oaif.contract.canonical``.

WHAT THIS IS NOT. Both arms in this file were written by the same author, in the same repository,
against the same reading of the same six rules. Their agreement is a bug-catching cross-check: it can
show that one arm disagrees with the fixed ``expected`` bytes, and it can show that two routes to a
rule land on different bytes. It cannot show that the profile is correctly understood, because a
shared misreading agrees with itself. OAIF-QA-004 therefore REMAINS OPEN on its independence limb:
closing that limb needs a canonicaliser written and maintained by someone else, in another codebase,
scoring their own implementation against ``conformance/``. Nothing recorded here is independent
verification, no external verifier is named anywhere in this lane, and no gate value moves.
``test_cdiff_agreement_leaves_the_independence_limb_open`` exists so that limitation stays attached to
the evidence rather than living only in this docstring.

COVERAGE BOUNDARY, stated rather than implied. ``conformance/`` declares two readers. This module's
reader implements ``strict-json`` only, so the 2 ``restricted-yaml`` ACCEPT vectors are cross-checked
on the canonicalise limb with their tree taken from the shipped reader; their read limb is not
doubled. ``conformance/README.md`` authorises exactly that ("an implementation that only reads RFC
8259 JSON may skip those two knowingly"), and the coverage census method measures that split from the
files instead of trusting this paragraph.

Agreement across 35 vectors qualifies nothing. It is not a certification, an approval, an admission
or a release decision, and it does not make the corpus independent of this repository.
"""
import hashlib
import inspect
import json
import pathlib
import re
import tempfile
import unittest

from oaif.contract import MAX_BYTES, MAX_DEPTH, MAX_NODES, SAFE_INT
from oaif.contract import InvalidContract, canonical, load

ROOT = pathlib.Path(__file__).resolve().parents[1]
VECTORS = ROOT / "conformance" / "vectors"

# The second arm's own reading of the ceilings. They are re-declared rather than imported on purpose:
# an arm that borrows the limit it is meant to cross-check cannot disagree with it, so these are this
# module's numbers and test_cdiff_the_two_arms_enforce_the_same_profile_constants compares them with
# the shipped module's. A drift in the number itself then reads as a red assertion naming a constant
# instead of a differential that quietly stopped covering the case.
ALT_MAX_BYTES = 1_048_576
ALT_MAX_DEPTH = 48
ALT_MAX_NODES = 50_000
ALT_SAFE_INT = (1 << 53) - 1
ALT_INTEGER_TOKEN_RX = re.compile(r"-?(?:0|[1-9][0-9]*)\Z")

WHITESPACE = " \t\n\r"
DIGITS = "0123456789"
HEX = "0123456789abcdefABCDEF"

# Rule 3 ("utf8-no-ascii-escaping-beyond-json-required") read together with rule 2 closes the escape
# set: REVERSE SOLIDUS and QUOTATION MARK always, the C0 range as the short form where JSON names one
# and as a LOWER-CASE \u00XX otherwise, and nothing else -- so U+007F, U+2028, U+2029 and "&<>" stay
# raw UTF-8. OAIF-CAN-005..009 and OAIF-CAN-011 pin precisely that stance.
SHORT_FORMS = {0x22: '"', 0x5C: "\\", 0x08: "\b", 0x09: "\t",
               0x0A: "\n", 0x0C: "\f", 0x0D: "\r"}
EMIT_ESCAPES = {'"': '\\"', "\\": "\\\\", "\b": "\\b", "\t": "\\t",
                "\n": "\\n", "\f": "\\f", "\r": "\\r"}
ESCAPE_RX = re.compile(r'["\\\x00-\x1F]')
# An escape already present in a vector's pinned canonical text, which is what the escape clause of
# the coverage census counts. ESCAPE_RX cannot be used for that: every JSON document contains the
# quotation mark that delimits a name, so it matches all 22 ACCEPT vectors and proves nothing.
PINNED_ESCAPE_RX = re.compile(r'\\(?:u[0-9A-Fa-f]{4}|["\\/bfnrt])')
NODE = "node"
TEXT = "text"


class CrossCheckRefusal(Exception):
    """A refusal by the second arm, carrying the condition it detected rather than prose."""

    def __init__(self, cause, detail):
        self.cause = cause
        super().__init__(f"cross-check: {cause}: {detail}")


def byte_order(key):
    """Rule 1's sort key, taken as the key's UTF-8 octets.

    The reference tool sorts with Python string comparison (code-point order) and the other in-tree
    arm sorts by a list of ``ord`` values. Octet order is a third route. It equals code-point order
    only because UTF-8 was designed to preserve it, which is the claim the corpus pins; a lone
    surrogate in a key would break the equivalence, and ``quote_text`` refuses one first.
    """
    return key.encode("utf-8")


def render_integer(value):
    """A decimal rendering assembled digit by digit, not taken from ``str`` or ``format``."""
    if abs(value) > ALT_SAFE_INT:
        raise CrossCheckRefusal("integer-beyond-safe-range",
                                f"{value} is outside +/-2^53-1; use a quoted exact string")
    negative = value < 0
    magnitude = -value if negative else value
    if magnitude == 0:
        digits = "0"
    else:
        parts = []
        while magnitude:
            magnitude, remainder = divmod(magnitude, 10)
            parts.append(DIGITS[remainder])
        digits = "".join(reversed(parts))
    return ("-" + digits) if negative else digits


def lone_surrogate(text):
    """The first unpaired surrogate in ``text``, or None. Mirrors the tree limit, independently."""
    for char in text:
        if 0xD800 <= ord(char) <= 0xDFFF:
            return char
    return None


def quote_text(text):
    """The canonical string form of ``text``, produced by one regex substitution."""
    stray = lone_surrogate(text)
    if stray is not None:
        raise CrossCheckRefusal("lone-surrogate-escape",
                                f"U+{ord(stray):04X} has no UTF-8 encoding")
    escaped = ESCAPE_RX.sub(
        lambda hit: EMIT_ESCAPES.get(hit.group(), "\\u%04x" % ord(hit.group())), text)
    return '"' + escaped + '"'


def alt_canonical(tree):
    """The second emitter: an explicit stack over a list of fragments, joined once.

    Nothing here recurses and nothing serialises, so every ordering, separator and escaping decision
    this arm makes is its own. The only subtle part is the LIFO order: each container pushes its
    closing delimiter first and then its children in reverse, so they pop left to right.
    """
    if type(tree) is not dict:
        raise CrossCheckRefusal("top-level-not-an-object",
                                f"the profile emits an object, saw {type(tree).__name__}")
    fragments = []
    stack = [(NODE, tree)]
    while stack:
        tag, payload = stack.pop()
        if tag == TEXT:
            fragments.append(payload)
        elif payload is None:
            fragments.append("null")
        elif payload is True:
            fragments.append("true")
        elif payload is False:
            fragments.append("false")
        elif type(payload) is str:
            fragments.append(quote_text(payload))
        elif type(payload) is int:
            fragments.append(render_integer(payload))
        elif type(payload) is list:
            fragments.append("[")
            stack.append((TEXT, "]"))
            for index in range(len(payload) - 1, -1, -1):
                stack.append((NODE, payload[index]))
                if index:
                    stack.append((TEXT, ","))
        elif type(payload) is dict:
            fragments.append("{")
            stack.append((TEXT, "}"))
            keys = sorted(payload, key=byte_order)
            for index in range(len(keys) - 1, -1, -1):
                key = keys[index]
                stack.append((NODE, payload[key]))
                stack.append((TEXT, ":"))
                stack.append((TEXT, quote_text(key)))
                if index:
                    stack.append((TEXT, ","))
        else:
            raise CrossCheckRefusal("unsupported-structural-value",
                                    f"{type(payload).__name__} is outside the profile")
    return "".join(fragments).encode("utf-8")


# The second arm's reader. Deliberately not a reuse of the shipped scanner: the byte decoding, the
# structural walk, the number classification and the surrogate pairing are each re-derived, so a
# document the reference tool refuses for one reason and this arm for another surfaces as a cause
# mismatch instead of hiding behind a shared parser. ``conformance/README.md`` states the pipeline
# this walks: "strict JSON ... that rejects duplicate names, non-integer number tokens, nonstandard
# constants, integer tokens beyond 2^53-1, lone surrogates, a byte order mark, non-UTF-8 input and
# excess nesting; then the tree limits".
def decode_utf8(payload):
    """Decode UTF-8 without the codec, so the non-UTF-8 refusal here is this arm's own detection.

    The constraints are the standard ones: no continuation byte may lead a sequence, the length must
    match the lead, and the tail ranges exclude overlong forms, encoded surrogates and anything above
    U+10FFFF -- E0 takes A0..BF, ED takes 80..9F, F0 takes 90..BF and F4 takes 80..8F.
    """
    if len(payload) > ALT_MAX_BYTES:
        raise CrossCheckRefusal("document-too-large",
                                f"{len(payload)} bytes exceeds the {ALT_MAX_BYTES} ceiling")
    chars = []
    index = 0
    size = len(payload)
    while index < size:
        lead = payload[index]
        if lead < 0x80:
            chars.append(chr(lead))
            index += 1
            continue
        if lead < 0xC2 or lead > 0xF4:
            raise CrossCheckRefusal("not-utf-8",
                                    f"'utf-8' codec can't decode byte 0x{lead:02x} in position "
                                    f"{index}: invalid start byte")
        width = 2 if lead < 0xE0 else (3 if lead < 0xF0 else 4)
        if index + width > size:
            raise CrossCheckRefusal("not-utf-8",
                                    f"'utf-8' codec can't decode byte 0x{lead:02x} in position "
                                    f"{index}: unexpected end of data")
        code = lead & (0xFF >> (width + 1))
        for offset in range(1, width):
            byte = payload[index + offset]
            low, high = 0x80, 0xBF
            if offset == 1:
                if lead == 0xE0:
                    low = 0xA0
                elif lead == 0xED:
                    high = 0x9F
                elif lead == 0xF0:
                    low = 0x90
                elif lead == 0xF4:
                    high = 0x8F
            if not low <= byte <= high:
                raise CrossCheckRefusal("not-utf-8",
                                        f"'utf-8' codec can't decode byte 0x{byte:02x} in position "
                                        f"{index + offset}: invalid continuation byte")
            code = (code << 6) | (byte & 0x3F)
        chars.append(chr(code))
        index += width
    return "".join(chars)


def skip_space(text, pos):
    while pos < len(text) and text[pos] in WHITESPACE:
        pos += 1
    return pos


def read_string(text, pos):
    """Read one JSON string, pairing surrogate escapes and refusing an unpaired or invalid one."""
    out = []
    pos += 1
    size = len(text)
    while pos < size:
        char = text[pos]
        if char == '"':
            return "".join(out), pos + 1
        if ord(char) < 0x20:
            raise CrossCheckRefusal("control-character-in-string",
                                    f"U+{ord(char):04X} at offset {pos} must be escaped")
        if char == "\\":
            pos += 1
            if pos >= size:
                raise CrossCheckRefusal("truncated-escape", "the document ends inside an escape")
            mark = text[pos]
            pos += 1
            if mark in ('"', "\\", "/", "b", "f", "n", "r", "t"):
                out.append({"b": "\b", "f": "\f", "n": "\n", "r": "\r", "t": "\t"}.get(mark, mark))
                continue
            if mark != "u":
                raise CrossCheckRefusal("undefined-escape",
                                        f"\\{mark} is not an escape JSON defines")
            if pos + 4 > size or any(c not in HEX for c in text[pos:pos + 4]):
                raise CrossCheckRefusal("truncated-escape", f"an incomplete u-form at offset {pos}")
            code = int(text[pos:pos + 4], 16)
            pos += 4
            if 0xDC00 <= code <= 0xDFFF:
                raise CrossCheckRefusal("lone-surrogate-escape",
                                        f"U+{code:04X} is a low surrogate with no high pair")
            if 0xD800 <= code <= 0xDBFF:
                if text[pos:pos + 2] != "\\u" or pos + 6 > size:
                    raise CrossCheckRefusal("lone-surrogate-escape",
                                            f"U+{code:04X} is not followed by a low surrogate")
                low = int(text[pos + 2:pos + 6], 16)
                if not 0xDC00 <= low <= 0xDFFF:
                    raise CrossCheckRefusal("lone-surrogate-escape",
                                            f"U+{code:04X} is followed by U+{low:04X}, which is not "
                                            "a low surrogate")
                pos += 6
                code = 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00)
            out.append(chr(code))
            continue
        out.append(char)
        pos += 1
    raise CrossCheckRefusal("unterminated-string", "the document ends inside a string")


def read_number(text, pos):
    """Classify one numeric token against this profile's integer-only domain."""
    start = pos
    size = len(text)
    if text.startswith("-Infinity", pos):
        raise CrossCheckRefusal("number-outside-the-integer-domain",
                                "-Infinity is not a value this profile admits")
    while pos < size and text[pos] in "-+.eE" + DIGITS:
        pos += 1
    token = text[start:pos]
    if any(char in token for char in ".eE"):
        raise CrossCheckRefusal("number-outside-the-integer-domain",
                                f"{token!r} is a fractional or exponent token; exact quantities "
                                "are quoted strings")
    if token == "-0" or len(token) > 17 or not ALT_INTEGER_TOKEN_RX.match(token):
        raise CrossCheckRefusal("noncanonical-integer-token",
                                f"{token!r} is not a canonical integer token within 17 characters")
    value = int(token)
    if abs(value) > ALT_SAFE_INT:
        raise CrossCheckRefusal("integer-beyond-safe-range",
                                f"{token} is outside +/-2^53-1; use a quoted exact string")
    return value, pos


def read_value(text, pos, opened):
    """One parse step. ``opened`` is the number of containers already open above this value."""
    if pos >= len(text):
        raise CrossCheckRefusal("no-value-at-position", "the document ends where a value was due")
    char = text[pos]
    if char in "{[":
        if opened + 1 > ALT_MAX_DEPTH:
            raise CrossCheckRefusal("nesting-ceiling-exceeded",
                                    f"container level {opened + 1} exceeds the ceiling of "
                                    f"{ALT_MAX_DEPTH}")
        return read_container(text, pos, opened + 1)
    if char == '"':
        return read_string(text, pos)
    if text.startswith("true", pos):
        return True, pos + 4
    if text.startswith("false", pos):
        return False, pos + 5
    if text.startswith("null", pos):
        return None, pos + 4
    if text.startswith("NaN", pos) or text.startswith("Infinity", pos):
        raise CrossCheckRefusal("number-outside-the-integer-domain",
                                "a non-finite literal is not a value this profile admits")
    if char == "-" or char in DIGITS:
        return read_number(text, pos)
    raise CrossCheckRefusal("no-value-at-position", f"unexpected {char!r} at offset {pos}")


def read_container(text, pos, level):
    """Read one object or array. ``level`` is this container's own 1-based nesting level."""
    object_form = text[pos] == "{"
    closing = "}" if object_form else "]"
    result = {} if object_form else []
    pos = skip_space(text, pos + 1)
    if pos < len(text) and text[pos] == closing:
        return result, pos + 1
    while True:
        pos = skip_space(text, pos)
        if object_form:
            if pos >= len(text) or text[pos] != '"':
                raise CrossCheckRefusal("name-must-be-a-string",
                                        f"a name must be a quoted string at offset {pos}")
            key, pos = read_string(text, pos)
            pos = skip_space(text, pos)
            if pos >= len(text) or text[pos] != ":":
                raise CrossCheckRefusal("colon-expected", f"a colon is due at offset {pos}")
            value, pos = read_value(text, skip_space(text, pos + 1), level)
            if key in result:
                raise CrossCheckRefusal("duplicate-key", f"{key!r} is named twice in one object")
            result[key] = value
        else:
            value, pos = read_value(text, pos, level)
            result.append(value)
        pos = skip_space(text, pos)
        if pos < len(text) and text[pos] == ",":
            pos += 1
            continue
        if pos < len(text) and text[pos] == closing:
            return result, pos + 1
        raise CrossCheckRefusal("delimiter-expected",
                                f"a comma or {closing!r} is due at offset {pos}")


def alt_read(payload):
    """The second arm's strict JSON read, with the top level constrained as the profile requires."""
    text = decode_utf8(payload)
    if text.startswith("\ufeff"):
        raise CrossCheckRefusal("byte-order-mark",
                                "a leading U+FEFF is not stripped before parsing")
    value, pos = read_value(text, skip_space(text, 0), 0)
    pos = skip_space(text, pos)
    if pos != len(text):
        raise CrossCheckRefusal("content-after-the-top-level-value",
                                f"a second value begins at offset {pos}")
    if type(value) is not dict:
        raise CrossCheckRefusal("top-level-not-an-object",
                                f"the top level is {type(value).__name__}, not an object")
    return value


# ---------------------------------------------------------------------------
# Corpus plumbing: the one place the two arms are joined to the fixtures.
# ---------------------------------------------------------------------------
def vector_files():
    return sorted(VECTORS.glob("*.json"))


def corpus():
    """Every shipped vector as (path, document), read from disk on each call."""
    return [(path, json.loads(path.read_bytes().decode("utf-8"))) for path in vector_files()]


def payload_of(vector):
    """The document bytes a vector declares, by its own input mode."""
    source = vector["input"]
    mode = source["mode"]
    if mode == "inline_text":
        return source["text"].encode("utf-8")
    if mode == "inline_hex":
        return bytes.fromhex(source["hex"])
    if mode == "tracked_file":
        return (ROOT / source["path"]).read_bytes()
    raise AssertionError(f"{vector['vector']} names an input mode neither arm can replay: {mode!r}")


def reference_suffix(vector):
    """The file suffix a reader label implies, which is how the reference tool picks its parser."""
    suffixes = {"strict-json": (".json",), "restricted-yaml": (".yaml", ".yml")}
    return suffixes[vector["reader"]]


def reference_tree(vector):
    """The reference arm's tree, routed by the vector's declared ``reader``.

    The shipped tool selects its parser from a file suffix, so an inline payload is written to a file
    whose suffix comes from the label rather than from the input mode. That is what makes a wrong
    label visible to this arm: ``tests/test_conformance_vectors.py`` says in its own words that its
    regeneration branches on the mode, so the label is untested there.
    """
    if vector["input"]["mode"] == "tracked_file":
        return load(ROOT / vector["input"]["path"])
    with tempfile.TemporaryDirectory() as scratch:
        handle = pathlib.Path(scratch) / f"document{reference_suffix(vector)[0]}"
        handle.write_bytes(payload_of(vector))
        return load(handle)


def reference_bytes(vector):
    return canonical(reference_tree(vector))


def cross_check_tree(vector):
    """The second arm's tree, plus which read limb it came from.

    ``read_route`` is "independent" where this module's own reader parsed the bytes and
    "shared-yaml-read" where the tree had to come from the shipped reader, so no caller can mistake
    the yaml pair's canonicalise-only comparison for a doubled read.
    """
    if vector["reader"] == "strict-json":
        return alt_read(payload_of(vector)), "independent"
    return load(ROOT / vector["input"]["path"]), "shared-yaml-read"


# A refuse vector carries no error code. Its refusal block is exactly message_contains,
# reference_message and stage, and conformance/README.md step 5 says of the wording: "The requirement
# is refusal, not an identical error string." The reference arm is therefore checked against its own
# recorded phrase and this arm against the condition that phrase names. This table transcribes the
# corpus's message_contains values -- which are fixed by the corpus, and which
# test_cdiff_refuse_vectors_are_refused_by_both_for_the_named_cause requires to be exactly the keys
# here -- into the cause tokens this arm raises. The cross-check is about which condition each arm
# detects, not about whether two programs wrote the same sentence.
CAUSE_BY_REFERENCE_PHRASE = {
    "duplicate key": "duplicate-key",
    "non-integer or non-finite": "number-outside-the-integer-domain",
    "integer token exceeds interoperable range": "integer-beyond-safe-range",
    "noncanonical or oversized integer token": "noncanonical-integer-token",
    "Extra data": "content-after-the-top-level-value",
    "invalid Unicode surrogate": "lone-surrogate-escape",
    "BOM": "byte-order-mark",
    "codec can't decode": "not-utf-8",
    "top-level document must be an object": "top-level-not-an-object",
    "nesting limit exceeded": "nesting-ceiling-exceeded",
}

YAML_READER = "restricted-yaml"
JSON_READER = "strict-json"


def walk_nodes(tree):
    """Every value in a document with its depth, walked by a stack rather than by recursion."""
    stack = [(tree, 0)]
    while stack:
        node, depth = stack.pop()
        yield node, depth
        if type(node) is dict:
            stack.extend((value, depth + 1) for value in node.values())
        elif type(node) is list:
            stack.extend((value, depth + 1) for value in node)


def keys_of(tree):
    """Every object name in a document, by the same stack walk as ``walk_nodes``."""
    for node, _depth in walk_nodes(tree):
        if type(node) is dict:
            for key in node:
                yield key


class CanonicalisationDifferential(unittest.TestCase):
    """Both arms over every vector: agree on the bytes, agree on the cause, say what is not covered."""

    def setUp(self):
        self.vectors = corpus()
        self.assertTrue(self.vectors, "no conformance vectors were found to cross-check")

    def test_cdiff_the_two_arms_take_different_routes_and_share_no_serializer(self):
        """The cross-check is a second implementation, not the shipped one wearing a new name.

        Reading sources is a weak guarantee and is stated as one: what this can show is that the
        second arm calls no JSON serializer and no shipped helper, so any agreement below is between
        two pieces of code rather than a tautology. It cannot show the arms were written by different
        maintainers -- that is the limb this lane leaves open.
        """
        writer = "".join(inspect.getsource(function) for function in
                         (alt_canonical, quote_text, render_integer, byte_order, lone_surrogate))
        reader = "".join(inspect.getsource(function) for function in
                         (alt_read, decode_utf8, read_string, read_number, read_container))
        delegated = [r"(?<![A-Za-z0-9_])canonical\(", r"(?<![A-Za-z0-9_])load\(",
                     r"json\.dumps", r"json\.loads", r"json\.dump\b", r"ensure_ascii",
                     r"sort_keys", r"allow_nan", r"independent_canonical"]
        for region, name in ((writer, "emitter"), (reader, "reader")):
            with self.subTest(arm=name):
                for pattern in delegated:
                    self.assertIsNone(re.search(pattern, region),
                                      f"the second arm's {name} delegates to the shipped path "
                                      f"(matched {pattern!r}); a refactor is not a cross-check")
        # Positive control: the same patterns DO occur in the shipped arm, so the scan above is
        # looking at text that could contain them rather than reporting on a scan blind everywhere.
        reference = inspect.getsource(canonical) + inspect.getsource(load)
        for pattern in (r"json\.dumps", r"sort_keys", r"ensure_ascii", r"json\.loads"):
            self.assertRegex(reference, pattern,
                             f"the delegation scan no longer sees {pattern!r} in the shipped path, "
                             "so its silence about the second arm would mean nothing")
        # Negative control: a marker present in neither arm is not reported as present by accident.
        self.assertIsNone(re.search(r"independent_canonical", writer + reader))
        # And the routes are named, so an edit that collapses both arms onto one technique trips a
        # second assertion instead of quietly making them the same program.
        self.assertIn("ESCAPE_RX.sub", inspect.getsource(quote_text))
        self.assertIn("divmod", inspect.getsource(render_integer))
        self.assertIn("encode(\"utf-8\")", inspect.getsource(byte_order))
        self.assertIn("stack.pop()", inspect.getsource(alt_canonical))
        self.assertIn("while index < size", inspect.getsource(decode_utf8))

    def test_cdiff_the_two_arms_enforce_the_same_profile_constants(self):
        """The ceilings this arm re-declares still equal the shipped module's, measured not assumed.

        If the reference tool's depth, byte or range limit moved without the corpus moving with it,
        the two arms would disagree about which documents are admissible; the first sign of that
        should be an assertion naming the constant, not a differential that silently stops covering
        the case.
        """
        self.assertEqual(ALT_MAX_DEPTH, MAX_DEPTH)
        self.assertEqual(ALT_SAFE_INT, SAFE_INT)
        self.assertEqual(ALT_MAX_BYTES, MAX_BYTES)
        # Declared for the record and equal to the shipped value, but NOT enforced by this arm: the
        # node ceiling is the one limit here the cross-check does not double. Saying it in an
        # assertion rather than only in prose keeps the gap measured.
        self.assertEqual(ALT_MAX_NODES, MAX_NODES)
        # Positive controls: the equalities are between live values, and a one-step change moves them.
        self.assertNotEqual(ALT_MAX_DEPTH + 1, MAX_DEPTH)
        self.assertNotEqual(ALT_SAFE_INT - 1, SAFE_INT)
        # A measured gap, not a comment: the corpus never approaches either ceiling except in the one
        # refuse vector that exists to cross it, so no ACCEPT vector's acceptance depends on where
        # ALT_MAX_NODES and MAX_NODES sit. ALT_MAX_NODES is declared but not enforced by this arm.
        deepest = 0
        for _, vector in self.vectors:
            if vector["outcome"] != "ACCEPT":
                continue
            for _node, depth in walk_nodes(json.loads(vector["expected"]["canonical_text"])):
                deepest = max(deepest, depth)
        self.assertLess(deepest, ALT_MAX_DEPTH,
                        "an ACCEPT vector is at or past the nesting ceiling, so the ceiling is now "
                        "load-bearing for agreement and must be cross-checked as such")
        self.assertLess(deepest, MAX_NODES)

    def test_cdiff_the_two_arms_decode_the_same_utf8(self):
        """This arm's byte validator and the codec agree on every payload the corpus ships.

        Without this, OAIF-REF-011's "not-utf-8" cause would be an assertion about code this lane
        wrote and never checked. Every strict-json payload is decoded twice, once by the codec and
        once by ``decode_utf8``, and the two results or two refusals must match.
        """
        codec_only_failure = 0
        arm_only_failure = 0
        both_decoded = 0
        for _, vector in self.vectors:
            if vector["reader"] != JSON_READER:
                continue
            payload = payload_of(vector)
            with self.subTest(vector=vector["vector"]):
                try:
                    expected = payload.decode("utf-8", errors="strict")
                    codec_failed = False
                except UnicodeError:
                    expected = None
                    codec_failed = True
                    codec_only_failure += 1
                try:
                    actual = decode_utf8(payload)
                    arm_failed = False
                except CrossCheckRefusal as refusal:
                    self.assertEqual(refusal.cause, "not-utf-8",
                                     f"a decode failure reported as {refusal.cause!r}")
                    actual = None
                    arm_failed = True
                    arm_only_failure += 1
                self.assertEqual(codec_failed, arm_failed,
                                 f"the codec and this arm's validator disagree about whether these "
                                 f"{len(payload)} bytes are UTF-8 at all")
                if not codec_failed:
                    both_decoded += 1
                    self.assertEqual(actual, expected,
                                     "the two decoders accepted the same bytes but produced "
                                     "different text")
        self.assertGreater(both_decoded, 0, "no payload was decoded by both routes")
        self.assertEqual((codec_only_failure, arm_only_failure), (1, 1),
                         "the corpus stopped carrying exactly one non-UTF-8 payload, so this "
                         "method's control on the decode limb is stale")

    def test_cdiff_accept_vectors_agree_on_every_parsed_tree(self):
        """Where both arms read the document, they must build the same tree before either emits."""
        doubled = 0
        shared = 0
        for _, vector in self.vectors:
            if vector["outcome"] != "ACCEPT":
                continue
            tree, route = cross_check_tree(vector)
            if route != "independent":
                shared += 1
                continue
            doubled += 1
            with self.subTest(vector=vector["vector"], stage="parsed tree"):
                self.assertEqual(tree, reference_tree(vector),
                                 "the two readers parsed the same bytes into different trees, so any "
                                 "byte agreement after this would be a coincidence")
        self.assertEqual((doubled, shared), (20, 2),
                         "the ACCEPT read limb stopped being 20 doubled and 2 shared; reconcile the "
                         "module docstring and the coverage census with the measured split")

    def test_cdiff_accept_vectors_agree_on_the_emitted_bytes(self):
        """The centre of the lane: two emitters, 22 ACCEPT vectors, one byte string each."""
        checked = 0
        for _, vector in self.vectors:
            if vector["outcome"] != "ACCEPT":
                continue
            checked += 1
            with self.subTest(vector=vector["vector"]):
                tree, _route = cross_check_tree(vector)
                reference = reference_bytes(vector)
                cross_check = alt_canonical(tree)
                self.assertEqual(
                    cross_check, reference,
                    "the two canonicalisers disagree: the reference arm emitted "
                    f"{reference!r} and the cross-check arm emitted {cross_check!r}. Neither arm is "
                    "authoritative -- conformance/vectors is. Compare both with the pinned expected "
                    "bytes before believing either, and do not relax an arm to match the other.")
                self.assertEqual(cross_check.decode("utf-8"),
                                 vector["expected"]["canonical_text"],
                                 "both arms disagree with the corpus's fixed text: the corpus is the "
                                 "record to adjudicate against, not either implementation")
        self.assertEqual(checked, sum(1 for _, v in self.vectors if v["outcome"] == "ACCEPT"))

    def test_cdiff_accept_vectors_match_their_pinned_digest_from_both_arms(self):
        """Each ACCEPT vector's fixed expected block matches the cross-check arm directly too.

        Agreement between the arms can be a shared error. This pins the second arm to all four fixed
        values a vector carries, so a vector whose text, hex, octet count and digest describe
        different bytes cannot pass the lane, and neither can an arm that emits one byte elsewhere.
        """
        for _, vector in self.vectors:
            if vector["outcome"] != "ACCEPT":
                continue
            with self.subTest(vector=vector["vector"]):
                tree, _route = cross_check_tree(vector)
                blob = alt_canonical(tree)
                expected = vector["expected"]
                self.assertEqual(blob.hex(), expected["canonical_hex"])
                self.assertEqual(hashlib.sha256(blob).hexdigest(), expected["sha256"])
                self.assertEqual(len(blob), expected["octets"])
                self.assertNotEqual(blob[-1:], b"\n",
                                    "rule 5 leaves no trailing newline in the digest input")
                self.assertEqual(expected["sha256"], expected["sha256"].lower(),
                                 "rule 6 records the digest as lower-case hex")
                self.assertEqual(reference_bytes(vector), blob,
                                 "the arms diverged on a vector the corpus already pins; the corpus "
                                 "decides, not either arm")

    def test_cdiff_refuse_vectors_are_refused_by_both_for_the_named_cause(self):
        """Both arms refuse every REFUSE vector, and for the condition that vector records.

        A refuse vector names no error code: its refusal block is exactly message_contains,
        reference_message and stage. So the reference arm is checked against the wording it recorded
        and this arm against the condition that wording names. An arm that accepted one of these
        documents, or refused it for some other reason, fails here.
        """
        phrases = {vector["expected"]["refusal"]["message_contains"]
                   for _, vector in self.vectors if vector["outcome"] == "REFUSE"}
        self.assertEqual(phrases, set(CAUSE_BY_REFERENCE_PHRASE),
                         "the cause table and the refuse vectors no longer name the same set of "
                         "conditions; add or drop a cause to match the corpus, never a vector")
        refused = 0
        for _, vector in self.vectors:
            if vector["outcome"] != "REFUSE":
                continue
            refused += 1
            refusal = vector["expected"]["refusal"]
            expected_cause = CAUSE_BY_REFERENCE_PHRASE[refusal["message_contains"]]
            self.assertEqual(refusal["stage"], "read-or-canonicalise",
                             "this method asserts a refusal anywhere across read-or-canonicalise; a "
                             "narrower stage would need a narrower claim than this one makes")
            with self.subTest(vector=vector["vector"]):
                with self.assertRaises(InvalidContract) as caught:
                    reference_bytes(vector)
                self.assertIn(refusal["message_contains"], str(caught.exception),
                              "the reference arm refused, but not with the wording the vector "
                              "records: the corpus and the shipped tool no longer agree")
                with self.assertRaises(CrossCheckRefusal) as second:
                    alt_read(payload_of(vector))
                self.assertEqual(second.exception.cause, expected_cause,
                                 f"the cross-check arm detected {second.exception.cause!r} where the "
                                 f"vector records {expected_cause!r} (message_contains "
                                 f"{refusal['message_contains']!r})")
        self.assertEqual(refused, sum(1 for _, v in self.vectors if v["outcome"] == "REFUSE"))

    def test_cdiff_reader_labels_match_the_route_both_arms_take(self):
        """Each vector is read by the parser its own ``reader`` field declares.

        The reference tool picks a parser from a file suffix and the existing corpus suite says its
        regeneration branches on the input mode, so a vector could mislabel its parser and stay green
        there. This arm routes on ``reader``, which makes the label load-bearing here.
        """
        labels = set()
        for path, vector in self.vectors:
            labels.add(vector["reader"])
            with self.subTest(vector=vector["vector"]):
                self.assertIn(vector["reader"], (JSON_READER, YAML_READER),
                              "a vector declares a reader outside the corpus vocabulary")
                if vector["input"]["mode"] == "tracked_file":
                    source = pathlib.PurePosixPath(vector["input"]["path"])
                    self.assertIn(source.suffix.lower(), reference_suffix(vector),
                                  f"{vector['vector']} declares {vector['reader']!r} but its tracked "
                                  f"input {source.name} is read by suffix as something else")
                if vector["reader"] == YAML_READER:
                    # The vector DOCUMENT is plain JSON either way; only its input is yaml.
                    self.assertEqual(path.suffix.lower(), ".json")
        self.assertEqual(labels, {JSON_READER, YAML_READER},
                         "the corpus gained or lost a reader vocabulary member")
        # Positive control: the routing predicate distinguishes the two labels it is handed, so the
        # suffix assertion above could have failed rather than only ever passing.
        self.assertNotEqual(reference_suffix({"reader": JSON_READER}),
                            reference_suffix({"reader": YAML_READER}))
        yaml_vectors = [v for _, v in self.vectors if v["reader"] == YAML_READER]
        self.assertTrue(all(v["outcome"] == "ACCEPT" for v in yaml_vectors),
                        "a refuse vector now depends on the yaml reader, which this arm does not "
                        "implement: the refuse limb above would be asserting less than it says")

    def test_cdiff_coverage_census_names_what_the_agreement_does_not_reach(self):
        """How much of the profile the two arms actually compared, counted from the files.

        An agreement over 35 vectors is worth only its coverage, so the coverage is asserted with
        floors saying which clause has how many witnesses. Falling below a floor means the corpus
        stopped exercising a rule -- a different finding from a disagreement, and one that has to
        read as one rather than as a passing differential.
        """
        census = {"ACCEPT": 0, "REFUSE": 0}
        rules = set()
        witnesses = {name: 0 for name in
                     ("escape", "bool", "null", "non-ascii-key", "non-ascii-value",
                      "empty-container", "array", "negative", "large-integer", "non-bmp")}
        for _, vector in self.vectors:
            census[vector["outcome"]] += 1
            rules.update(vector["normalization_rules"])
            if vector["outcome"] != "ACCEPT":
                continue
            text = vector["expected"]["canonical_text"]
            tree = json.loads(text)
            if any(ord(char) > 0x7F for key in keys_of(tree) for char in key):
                witnesses["non-ascii-key"] += 1
            for value in walk_nodes(tree):
                node = value[0]
                if type(node) is str:
                    if any(ord(char) > 0x7F for char in node):
                        witnesses["non-ascii-value"] += 1
                    if any(ord(char) >= 0x10000 for char in node):
                        witnesses["non-bmp"] += 1
                elif type(node) is bool:
                    witnesses["bool"] += 1
                elif node is None:
                    witnesses["null"] += 1
                elif type(node) is int:
                    if node < 0:
                        witnesses["negative"] += 1
                    if abs(node) > 0xFFFF:
                        witnesses["large-integer"] += 1
                elif type(node) in (list, dict):
                    if not node:
                        witnesses["empty-container"] += 1
                    if type(node) is list:
                        witnesses["array"] += 1
            if PINNED_ESCAPE_RX.search(text):
                witnesses["escape"] += 1
        self.assertEqual(census, {"ACCEPT": 22, "REFUSE": 13},
                         "the corpus stopped being 22 accept and 13 refuse vectors")
        self.assertEqual(rules, {"object-keys-sorted-by-code-point",
                                 "compact-separators-no-insignificant-whitespace",
                                 "utf8-no-ascii-escaping-beyond-json-required",
                                 "array-order-preserved",
                                 "digest-input-has-no-trailing-newline",
                                 "sha256-lowercase-hex"},
                         "the corpus no longer declares the six rules this module derives its arm from")
        for clause, floor in (("escape", 2), ("bool", 1), ("null", 1), ("non-ascii-key", 1),
                              ("non-ascii-value", 2), ("empty-container", 1), ("array", 2),
                              ("non-bmp", 1), ("large-integer", 1), ("negative", 1)):
            with self.subTest(clause=clause):
                self.assertGreaterEqual(witnesses[clause], floor,
                                        f"the corpus no longer exercises {clause} strongly enough "
                                        "for the byte agreement above to mean what it says")
        # The sign branch of render_integer is pinned by OAIF-CAN-014 alone, which also carries the
        # 2^53-1 boundary. Below is the probe that shows the same branch on the other side of zero,
        # so a regression there is caught even though the corpus witness is a single vector.
        self.assertEqual("/".join((render_integer(-7), render_integer(0), render_integer(10),
                                   render_integer(ALT_SAFE_INT), render_integer(-ALT_SAFE_INT))),
                         "-7/0/10/9007199254740991/-9007199254740991")
        # Positive and negative control on the witness counter itself, so a floor that passes because
        # the counter cannot count is caught rather than shipped.
        self.assertGreater(witnesses["escape"], 0)
        self.assertIsNone(PINNED_ESCAPE_RX.search('{"a":"plain"}'))
        self.assertEqual(PINNED_ESCAPE_RX.search('{"a":"\\u001f"}').group(), "\\u001f")

    def test_cdiff_agreement_leaves_the_independence_limb_open(self):
        """Keep the limit of this lane attached to the evidence, not only to this docstring.

        Both arms here share an author and a repository, which is exactly what the register's pending
        clause is about. This asserts the sentences that say so survive, and that this module records
        no external verifier and moves no gate, so it cannot be read later as having closed the
        independence limb of OAIF-QA-004.
        """
        requirements = (ROOT / "specification" / "requirements.md").read_text(encoding="utf-8")
        readme = (ROOT / "conformance" / "README.md").read_text(encoding="utf-8")
        self.assertIn("independent cross-language reproduction remains pending", requirements,
                      "the register no longer records the independence limb as pending; this lane "
                      "did not change that status and must not be read as having done so")
        self.assertIn("the second canonicaliser is written in this repository by the same author",
                      requirements, "the same-author limit on in-tree canonicalisers was removed")
        self.assertIn("qualifies nothing", requirements,
                      "the trace row's own limit on what matching vectors shows was removed")
        self.assertIn("Not a qualification, a conformance certificate, an approval or an admission "
                      "decision", readme,
                      "the corpus README no longer states what it is not")
        # Positive control: this module's own citation is in the row that carries the disclaimer, so
        # the guard is reading the cell it claims to guard.
        self.assertIn("test_cdiff_agreement_leaves_the_independence_limb_open", requirements)
        self.assertIn("test_cdiff_accept_vectors_agree_on_the_emitted_bytes", requirements)
        self.assertIn("establishes no independence", requirements,
                      "the sentence this lane added to the trace row, saying the cross-check proves "
                      "no independence, was removed; the row would then overstate this module")
        # The gate this lane must not move still reads as it did before: BLOCKED, stated once in the
        # snapshot sentence. An edit that flipped or duplicated it turns this red.
        snapshot = (ROOT / "governance" / "verification.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"completion gate stays\s+([A-Z][A-Z_]*)", snapshot), ["BLOCKED"],
                         "this lane changed the recorded completion gate; it is not authorised to")
        # And the module's own stated limit survives: a reader of this file alone must still be told
        # same-author agreement is a cross-check and that the independence limb is unresolved.
        own = pathlib.Path(__file__).read_text(encoding="utf-8")
        self.assertIn("same author", own)
        self.assertIn("REMAINS OPEN on its independence limb", own)


if __name__ == "__main__":
    unittest.main()
