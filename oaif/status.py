"""Derive the published candidate status record from committed repository state.

The public OAIF surface is generated at build time from committed repository state and
nothing else: the declared reference-implementation version
(``oaif.__version__``), the candidate gate record
(``governance/release-gates.json``), the profile and binding-catalog counts
(``oaif.catalog``) and the exact commit the publishing workflow passes in. A cited
directory is enumerated through the repository's tracked-file census
(``oaif.baseline.tracked_paths``), so host-created bytes such as a compiled cache are
not repository content and never reach the surface. Every
governance value is a verbatim copy of a committed gate string, so a recorded
``NOT_GRANTED``, ``NOT_RUN``, ``NOT_RECORDED``, ``NOT_APPROVED``, ``NOT_AUTHORIZED`` or ``BLOCKED``
reaches the published site unchanged, and so does an admitted one. Dated 2026-12-24: the committed
gate record carries ``normative_admission: APPROVED`` together with a ``decisions`` entry naming an
in-tree record path, an actor token and a date, and those three fields reach this record verbatim by
the same rule -- nothing here decides them, and the record still disclaims every outcome the gate
record leaves open. Dated 2026-12-26: the same rule now carries a second settled value, because the
owner decision that reversed the no-tag clause of owner decision G-4 put ``release_authorization:
GRANTED`` beside its own ``decisions`` entry, and that entry's record, actor and date are copied the
same way. Two settled values are not a qualified estate: every gate that record leaves withheld
reaches the page with its withheld value still on it, and nothing in this module turns a grant into a
qualification, a review or a clearance.

This module grants nothing and proves nothing about approval. It records no reviewer, approver or
signature, it copies a decision only from the committed gate record that holds it, and it does not read
the verification
verdict; a green CI run means the consolidated tests passed on one revision, which
admits nothing normative. Those limits are stated inside the emitted record.

The site layout is derived as well, so the published surface cannot drift from the
declared identity scheme:

* every file in ``schemas/`` is published at its repository-relative path, and a
  schema that declares ``$id`` is additionally published at the site path that
  ``$id`` addresses under ``PAGES_BASE_URL``. An ``$id`` that does not address
  that exact file under the published base is a build refusal, not a silent 404,
  so the site cannot advertise an identity it does not serve;
* the governance records the published claim rests on are served beside it: the
  candidate gate record named by ``statements`` and the freeze manifest for the
  candidate version. A reader can therefore compare the published gate values with
  the file the record says they were copied verbatim from. Where the gate record
  evidences a decision, the decision record its ``decisions`` entry names is listed
  in ``this_record.derived_from``, which the published surface has to serve;
* every repository file that an already-published document cites is published too,
  so the candidate specification is not served with dead references. Citations are
  read in both forms the documents use: a relative Markdown link, resolved against
  the citing document, and an inline code path, resolved against the repository
  root; a missing link or an escaping path is listed under ``document_citations``
  rather than dropped, and a cited directory is served file by file at every depth
  over tracked paths only. One form is narrower by authorship than by location: a
  governance record may mark a test source as an identity reference, which pins its
  digest at the built revision and contributes no bytes of its own -- the marker never
  withdraws a module some other citation publishes, so each row states its own `served_by`
  and the `published_by` documents responsible -- see ``IDENTITY_MEANING``;
* ``index.html`` is generated from that same derived state so the site has a landing
  page, and it is listed in the record like any other published artifact.
* under ``views/`` one generated page per audience is rendered from that same state:
  the obligation register, the gate distribution, the obligation-to-clause join, the
  derivation corpus, the binding catalog as delivered, and the single suggestion lane.
  Each is a derived reading that cites the committed file it renders and links to the
  others, so a fact is published once; every internal link is resolved against the
  paths the surface serves, and a dead one refuses the build.
* nothing else reaches the artifact, and each published file is pinned by
  SHA-256 in the record published beside it. A generated file carries
  ``generated`` instead of a repository ``source``.

For a given commit and interpreter the output is deterministic and byte-identical
across runs: no timestamp, host or path value is included. A decision date the record
copies is a committed field of the gate record, read the same way as a gate value, not
a clock reading taken at build time. The one value not read
from a committed file is the interpreter version named by the publishing workflow,
recorded so the publisher of the surface is identifiable.

Three layers hold that surface and only this one derives it. `oaif/status_io.py` is
the only part that reaches the tree or the host: it names the committed files, reads
their bytes and writes or checks a built surface. `oaif/status_render.py` holds the
templates, where each page is a pure function of the state handed to it, so a page is
checkable against the derivation rather than against whatever the tree happened to
carry. This module keeps the derivation, the record, the composition of the two layers
and the module entry point the publishing workflow invokes; it resolves no path, opens
no file and reads no host value of its own. The names of the other two stay reachable
here because callers and the suite resolve the published surface through `oaif.status`,
and a re-export keeps one definition of each instead of a second copy to reconcile.

Usage:
    python -m oaif.status --commit <40-hex>                     # record to stdout
    python -m oaif.status --commit <40-hex> --site <dir>        # write the surface
    python -m oaif.status --commit <40-hex> --check-site <dir>  # prove a written surface
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import PurePosixPath
from posixpath import normpath
from typing import Any

from . import GRAMMAR_MAJOR, __version__
from .baseline import tracked_paths
from .catalog import ALL_PROFILES, PROFILE_GROUPS, summary as catalog_summary
from .contract import (InvalidContract, MAX_BYTES, canonical, fail)
from .status_io import (GATES_FILE, GOVERNANCE_DIR, OBLIGATION_ROW_PREFIX, SCHEMA_DIR, SPEC_DIR,
                        STATUS_FILE, binding_catalog, citation_state, committed_file_names,
                        committed_schema_paths, conformance_corpus, declared_identity,
                        directory_members, gate_record,
                        is_publishable_file, normative_clauses, obligation_rows, provenance_files,
                        read_published, toolchain_identity, verify_site, write_site)
from .status_render import (INDEX_FILE, ROLE_VIEWS, VIEWS_DIR, VIEW_LINK_RX, VIEW_NAV, landing_page,
                            role_views)

# ``tracked_paths`` above is the guarded census the citation closure enumerates through, re-exported
# so the surface provably has one inventory rather than a second walk of its own. The two layers stay
# addressable through `oaif.status` for the same reason: the suite and the publishing workflow resolve
# the generator there, and re-exporting the names keeps one definition of each instead of a copy to
# reconcile. The package carries no ``__all__``, so none is invented here.


PAGES_BASE_URL = "https://zarc-labs.github.io/OAIF"
# The served status record is addressed by the grammar major it speaks, not by the release that
# published it: the same surface serves on a patch release without changing its address.
SITE_FORMAT = "oaif.site-status/" + GRAMMAR_MAJOR

MAX_SITE_BYTES = 10 * MAX_BYTES  # F-11 of 2026-12-24 re-bases 8 to 10; the 4/5 line is now 8,388,608
MAX_SITE_FILES = 512
# Owner decision of 2026-12-25, taken on the standing delegation, closes the limb that F-11 §7 left
# open: the four-fifths margin F-10 added on 2026-12-22 was an assertion in ``tests/test_status.py``
# and nothing more, which is exactly how the Pages job of run 51436563594 deployed a surface that its
# own verdict job had already failed -- publication ran before any test looked at the numbers. The
# margin is therefore also a refusal now, enforced at the one path that writes a site (``--site``).
# ``build()`` deliberately still computes past it: a surface that overshot must remain describable, or
# the mechanism that reports the overshoot is the thing that breaks, and a reader is left with no
# record to read. Caps stay caps (``MAX_SITE_*`` refuse inside ``build``); this adds no bound and
# relaxes none, it makes an existing bound stick at publication.
EARLY_WARNING_FILES = MAX_SITE_FILES * 4 // 5
EARLY_WARNING_BYTES = MAX_SITE_BYTES * 4 // 5
COMMIT_RX = re.compile(r"\A[0-9a-f]{40}\Z")
LINK_RX = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
# A document also names repository files in inline code spans, e.g. `requirements.txt`.
# Those are identifiers of a path in the repository, not document-relative links, so they
# are resolved against the repository root. Only a conservative path shape is considered,
# and a shape that names no committed file is treated as prose rather than a dead link.
CODE_RX = re.compile(r"`([^`\n]+)`")
PATHISH_RX = re.compile(r"\A[A-Za-z0-9][A-Za-z0-9._/-]*\Z")

# An identity reference is the one citation form whose *authoring* changes what it is worth, and it
# exists because a governance record repeatedly names the test source a claim was measured against
# without needing that source served. Owner decision F-11 of 2026-12-24 chose this shape over raising
# `MAX_SITE_FILES`/`MAX_SITE_BYTES` or relaxing the F-10 early-warning ceiling, so no bound, no
# margin and no assertion moved: the record gains a row and the surface loses the bytes only that one
# span would have cost. It loses nothing when another citation still names the module, which is why the
# row carries its own `served_by` and `published_by` rather than resting on the marker's intent: the
# withheld set is a property of the whole surface, measured per build (PRD-038).
#
# The marker is a reserved word inside the code span, `@identity <path>`, and it is deliberately not
# path-shaped: `PATHISH_RX` cannot match it, so an unmarked scan neither publishes it nor reads it as
# a citation, and adding the marker to a span is the whole of the author's act. Everything about the
# form is a refusal rather than a fallback -- a marked span outside `governance/`, a path outside
# `tests/`, a directory, an absent path, a symlink and a malformed marker all fail the build -- so
# the marker cannot narrow a citation the site is required to serve and cannot smuggle a directory
# span past the closure. Markdown links are never identity references: a link is navigation, and the
# standard the record states is that a published claim's governance files are served beside it.
IDENTITY_RX = re.compile(r"\A@identity[ \t]+([^ \t`]+)[ \t]*\Z")
TEST_SOURCE_DIR = "tests"
IDENTITY_MEANING = (
    "A governance record marked `@identity <tests path>` states that its claim was measured against "
    "that test source; the row pins the source by SHA-256 of its committed bytes at the revision this "
    "record names, and the marker itself puts none of those bytes on the surface. Each row states what "
    "the whole surface does with it: `served_by` is `repository` when the mark is the only reference and "
    "no byte of the module is served, and `surface` when some other citation still publishes it, with "
    "those citing records listed in `published_by`. Confirm a row with "
    "`git show <commit>:<path> | sha256sum`. An identity reference attests nothing: it does not say "
    "the named test passed, ran, covers the claim or qualifies anything, and it records no reviewer, "
    "date or decision. Ordinary path spans, Markdown links and every directory citation still publish "
    "as before -- the mark withholds what it marks and withdraws nothing another record cites -- and a "
    "marked span naming anything other than a plain test source file in a governance record refuses the "
    "build."
)


def identity_citations(raw: bytes) -> list[str]:
    """Paths an inline code span marks as identity references, resolved against the root.

    The same span scan the ordinary citation rule uses, filtered to the reserved marker, so one
    grammar decides what a code span says. Each token is normalised here so `identity_refusal` judges
    the path the author meant rather than the spelling they typed; nothing is read from the tree.
    """
    found: list[str] = []
    for token in CODE_RX.findall(raw.decode("utf-8", errors="replace")):
        match = IDENTITY_RX.match(token.strip())
        if match is None:
            continue
        rel = normpath(match.group(1).strip())
        if rel not in found:
            found.append(rel)
    return found


def identity_refusal(doc_rel: str, rel: str) -> str | None:
    """Why an identity-marked citation must be refused, or ``None`` when it is a lawful identity row.

    The bounds are checked in the order that costs nothing: the citing document's class and the
    marked path's shape, then what the reading layer says the path *is*. A directory is refused by
    both the shape test and the state test, because the rule that lets a governance record name a
    test source without serving it must never become a way to withdraw a served tree.
    """
    if not doc_rel.startswith(GOVERNANCE_DIR + "/"):
        return "NOT_A_GOVERNANCE_RECORD"
    parts = rel.split("/")
    if parts[0] != TEST_SOURCE_DIR or len(parts) < 2:
        return "NOT_A_TEST_SOURCE"
    if any(part in ("", ".", "..") for part in parts):
        return "OUTSIDE_REPOSITORY"
    state = citation_state(rel)
    if state == "directory":
        return "TARGET_IS_A_DIRECTORY"
    if state != "file":
        return "TARGET_NOT_IN_REPOSITORY"
    if not is_publishable_file(rel):
        return "TARGET_NOT_A_PLAIN_FILE"
    return None

# What the published record refuses to assert. Dated 2026-12-24: "normative admission" left this tuple,
# because the owner decision of that date is recorded in the gate record this surface copies, and a
# disclaimer of it would be the false statement. Dated 2026-12-26: "release authorization" left it the
# same way, on the owner decision that record's decisions entry names -- and it left for the same reason
# and no wider one, because the surface copies `GRANTED` from that file rather than granting it. Every
# entry that remains is still undecided in governance/release-gates.json: production qualification and
# independent review are NOT_RUN and rights clearance is NOT_RECORDED, so the record keeps disclaiming
# them. A grant authorises a tag; it certifies, qualifies, reviews or clears nothing, it says nothing
# about who decided, and it is not a reviewer, approver or signature.
NOT_ASSERTED = (
    "approval", "acceptance", "certification", "conformance", "independent review",
    "production qualification", "signing or provenance",
)
# The gates this route can publish as settled, each with the affirmative literal the committed record
# carries for it and the token its committed decisions entry earns. The two are not synonyms: the
# admission of 2026-12-24 reads APPROVED, the release grant of 2026-12-26 reads GRANTED, so the value a
# surface must hold is held per gate rather than compared against one word. A gate absent from this
# mapping is separated, and an affirmative value there is a refusal at the publication boundary -- it
# never becomes a token here.
DECISION_VALUES = {"normative_admission": "APPROVED", "release_authorization": "GRANTED"}
DECISION_TOKENS = {"normative_admission": "NORMATIVE_ADMISSION_RECORDED",
                   "release_authorization": "RELEASE_AUTHORIZATION_RECORDED"}
# The lawful values of this_record.human_decision, chosen by what the committed gate record holds. A
# recorded token names a decision, never a person: no name, reviewer, approver or signature exists. When
# both gates are evidenced the token names both, joined in ascending gate order, so withdrawing either
# decision record returns the shorter token instead of keeping a claim nobody made.
HUMAN_DECISION_NONE = "NONE_RECORDED"
DECISION_JOIN = "+"
DECISION_FIELDS = ("record", "date", "actor")


def gate_decisions(document: dict[str, Any]) -> dict[str, Any]:
    """Every decision the committed gate record evidences, each copied verbatim, keyed by gate name.

    A gate and its entry are read together and never assembled from one half: an affirmative value with
    no ``decisions`` object, a decisions object beside a gate that does not carry that gate's affirmative
    value, and an entry that is not an object all contribute nothing. Then ``human_decision`` stays at
    its not-recorded token and the gate's own field publishes ``NOT_RECORDED``, which is the state the
    publication boundary in the Pages publish workflow refuses to serve, so the generator cannot present
    an unsupported decision as a recorded one; it copies, it does not decide. Red cases, each of which
    yields no entry for ``release_authorization``: ``GRANTED`` with no ``decisions`` object at all; a
    ``decisions`` object carrying no ``release_authorization`` key; ``NOT_GRANTED`` beside a complete
    entry; an entry spelled as a string rather than an object.
    """
    gates = document["gates"]
    decisions = document.get("decisions")
    entries = decisions if isinstance(decisions, dict) else {}
    evidenced: dict[str, Any] = {}
    for name, affirmative in DECISION_VALUES.items():
        entry = entries.get(name)
        if gates.get(name) != affirmative or not isinstance(entry, dict):
            continue
        evidenced[name] = {key: entry[key] for key in DECISION_FIELDS if key in entry}
    return evidenced


def decision_records(decisions: dict[str, Any]) -> list[str]:
    """The decision records an evidenced decision names, for ``this_record.derived_from``.

    Deduplicated in ascending gate order, and empty of anything that is not a non-empty string: a field
    a gate carries without a path behind it must not put a blank provenance entry on the surface, and a
    record that evidences two gates is listed once.
    """
    found: list[str] = []
    for name in sorted(decisions):
        rel = decisions[name].get("record") if isinstance(decisions[name], dict) else None
        if isinstance(rel, str) and rel and rel not in found:
            found.append(rel)
    return found


def human_decision(decisions: dict[str, Any]) -> str:
    """The decision token the committed gate record supports for the surface it publishes."""
    if not decisions:
        return HUMAN_DECISION_NONE
    return DECISION_JOIN.join(DECISION_TOKENS[name] for name in sorted(decisions))


def require_commit(commit: str) -> str:
    """Accept only a full lowercase object ID, so the record names one exact revision."""
    if not isinstance(commit, str) or not COMMIT_RX.match(commit):
        fail("status", "commit must be a 40-character lowercase hexadecimal revision")
    return commit


def profile_counts() -> dict[str, Any]:
    """Profile names and counts, derived from the catalog's exercise groups."""
    groups = {kind: sorted(names) for kind, names in PROFILE_GROUPS.items()}
    if len(ALL_PROFILES) != sum(len(names) for names in groups.values()):
        fail("status", "one profile name is declared in two exercise categories")
    return {
        "groups": groups,
        "group_counts": {kind: len(names) for kind, names in groups.items()},
        "total": len(ALL_PROFILES),
        "meaning": "Declared candidate profile names per exercise category. A listed name is an "
                   "exercised reference slice of the checker; it is not a qualified, admitted or "
                   "certified binding.",
    }


def binding_counts() -> dict[str, Any]:
    """Global catalog counts, derived from oaif.catalog.summary() over bindings/catalog.json."""
    summary = catalog_summary()
    counts = {key: summary[key] for key in ("catalog_entries", "executable_slices",
                                            "planned_not_tested", "fully_qualified",
                                            "completion", "qualification")}
    counts["unqualified_entries"] = len(summary["unqualified_ids"])
    return counts


def gate_value_counts(gates: dict[str, Any]) -> dict[str, int]:
    """How many gates carry each recorded value, measured rather than restated."""
    counts: dict[str, int] = {}
    for value in gates.values():
        counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


def site_path_for_identity(artifact_id: str, file_name: str) -> str:
    """Map a declared ``$id`` to the site path that must serve it, or refuse."""
    prefix = PAGES_BASE_URL + "/"
    if not artifact_id.startswith(prefix):
        fail("status", f"canonical identity {artifact_id!r} is outside the published base")
    rel = PurePosixPath(artifact_id[len(prefix):]).as_posix()
    parts = rel.split("/")
    if parts[-1] != file_name or any(part in ("", ".", "..") for part in parts):
        fail("status", f"canonical identity {artifact_id!r} does not address {file_name}")
    return rel


def declared_identities() -> list[tuple[str, str, str]]:
    """(repository path, site path, identity) for every schema that declares an ``$id``.

    The census is of every committed schema in the tree, not of one directory: widened 2026-12-24
    [PRD-140] over `status_io.committed_schema_paths`, because `grammar/contract-manifest.schema.json`
    moved out of `schemas/` on 2026-12-22 keeping its ``$id``, and a `schemas/`-only walk cannot see
    an identity the site does not serve. Two identity shapes follow. An identity under the published
    base is a Pages address and is served at exactly that path, whichever directory holds the file.
    An identity that is an ``http(s)`` URL under some other host is refused outright: it claims to be
    a site address this surface cannot honour. A bare artifact URN -- the `oaif:artifact/...`
    identities under `extensions/schemas/` -- names no site path at all, so it is excluded from the
    published set and counted by `tests/test_status.py` rather than dropped in silence.

    The `schemas/` listing is taken first and for its own sake: an unreadable `schemas/` is a refusal
    of the whole build, and that refusal must not depend on the widened census happening to reach it.
    """
    committed_file_names(SCHEMA_DIR)
    found = []
    for source_rel in committed_schema_paths():
        artifact_id = declared_identity(source_rel)
        if not artifact_id:
            continue
        if artifact_id.startswith(PAGES_BASE_URL + "/"):
            site_rel = site_path_for_identity(artifact_id, PurePosixPath(source_rel).name)
            found.append((source_rel, site_rel, artifact_id))
        elif artifact_id.startswith(("http://", "https://")):
            fail("status", f"{source_rel}: declared identity {artifact_id!r} is an http URL outside "
                           f"the published base {PAGES_BASE_URL}; the site cannot serve it")
    return found


def document_citations(raw: bytes, doc_rel: str) -> list[str]:
    """Repository paths cited by relative Markdown link, normalised against the document."""
    base = PurePosixPath(doc_rel).parent
    seen: list[str] = []
    for target in LINK_RX.findall(raw.decode("utf-8", errors="replace")):
        if "://" in target or target.startswith(("#", "/", "mailto:", "data:")):
            continue
        bare = target.split("#", 1)[0].split("?", 1)[0]
        if not bare:
            continue
        rel = normpath(str(base / bare))
        if rel not in seen:
            seen.append(rel)
    return seen


def inline_code_citations(raw: bytes) -> list[str]:
    """Repository-relative paths named by inline code spans, resolved against the root.

    An inline code span is a path identifier, not a link: ``bindings/README.md`` writing
    `requirements.txt` means the repository-root file, not ``bindings/requirements.txt``.
    Only path-shaped tokens are considered and each is checked for existence by the caller,
    so prose such as `opc.tcp` or `127.0.0.1` neither publishes a file nor reports a gap.
    """
    found: list[str] = []
    for token in CODE_RX.findall(raw.decode("utf-8", errors="replace")):
        token = token.strip()
        if not PATHISH_RX.match(token) or "://" in token:
            continue
        if "/" not in token and "." not in token:
            continue
        rel = normpath(token)
        if rel.startswith("..") or rel.split("/")[0].startswith("."):
            continue
        if rel not in found:
            found.append(rel)
    return found


def surface(candidate_version: str) -> tuple[list[dict[str, Any]], dict[str, bytes], dict[str, str], dict[str, Any]]:
    """Derive the publishable manifest, its exact bytes and the declared identities.

    Only committed repository files enter here, and every one of them is read through
    `oaif/status_io.py`: this walks citations and accumulates bytes, it does not open a path.
    A generated page is not derived here, because a page is rendered from the record and must
    not be mistaken for a file a reader can diff against the tree.
    """
    entries: dict[str, dict[str, Any]] = {}
    blobs: dict[str, bytes] = {}
    identities: dict[str, str] = {}
    citations: dict[str, Any] = {"published": [], "not_published": [], "identity": [],
                                 "identity_meaning": IDENTITY_MEANING}
    # First-seen (document, path) pairs of the marked spans, digested after the closure settles so an
    # identity row states the digest of the bytes the surface ends up serving, when it serves any.
    marked: list[tuple[str, str]] = []
    total = 0

    def publish(site_rel: str, source_rel: str, raw: bytes, artifact_id: str | None = None) -> bool:
        nonlocal total
        known = entries.get(site_rel)
        if known is not None:
            if known["source"] != source_rel:
                fail("status", f"{site_rel}: two repository files claim one published path")
            return False
        if len(entries) + 1 > MAX_SITE_FILES:
            fail("status", f"published file count exceeds {MAX_SITE_FILES}")
        if total + len(raw) > MAX_SITE_BYTES:
            fail("status", f"published surface exceeds {MAX_SITE_BYTES} bytes")
        total += len(raw)
        blobs[site_rel] = raw
        entry = {"path": site_rel, "source": source_rel, "bytes": len(raw),
                 "sha256": hashlib.sha256(raw).hexdigest()}
        if artifact_id:
            entry["canonical_id"] = artifact_id
        entries[site_rel] = entry
        return True

    for directory in (SCHEMA_DIR, SPEC_DIR):
        for name in committed_file_names(directory):
            rel = f"{directory}/{name}"
            if not is_publishable_file(rel):
                fail("status", f"{rel}: only plain files in {directory}/ are publishable")
            publish(rel, rel, read_published(rel))

    # The record states its gate values are copied verbatim from the gate record, so the gate
    # record and the freeze manifest it points at are published beside it: a reader can compare
    # them instead of taking the claim on trust. Named files, never a directory wildcard.
    for rel in provenance_files(candidate_version):
        publish(rel, rel, read_published(rel))

    for source_rel, site_rel, artifact_id in declared_identities():
        # A schema that declares its own repository path as its identity -- a document under
        # `grammar/` or `governance/attributes/` -- reaches here before the citation closure has
        # published it, so its bytes are read rather than expected in `blobs`.
        raw = blobs[source_rel] if source_rel in blobs else read_published(source_rel)
        if publish(site_rel, source_rel, raw, artifact_id):
            identities[site_rel] = artifact_id
        elif entries[site_rel].get("source") == source_rel:
            # Already published from this very file, so this is one document with one path. The
            # identity is still declared and still served: recording it here is what keeps a
            # self-addressing schema out of the "declared but invisible" class PRD-140 found.
            entries[site_rel]["canonical_id"] = artifact_id
            identities[site_rel] = artifact_id

    queue = sorted(path for path in entries if path.endswith(".md"))
    scanned = 0
    seen_pairs: set[tuple[str, str]] = set()
    while queue:
        doc_rel = queue.pop(0)
        scanned += 1
        if scanned > MAX_SITE_FILES:
            fail("status", "document citation closure did not settle")
        text = blobs[doc_rel]
        # An identity-marked span is read before anything else, and every unlawful use of it is a
        # refusal. Nothing here publishes the marked path: the row is digested once the closure
        # settles, so the digest it states is the digest the surface serves when it serves the file.
        for rel in identity_citations(text):
            refusal = identity_refusal(doc_rel, rel)
            if refusal is not None:
                fail("status", f"{doc_rel}: identity citation of {rel!r} is refused ({refusal}); "
                               f"only a plain file under {TEST_SOURCE_DIR}/ cited by a record under "
                               f"{GOVERNANCE_DIR}/ is an identity reference, and a directory never is")
            if (doc_rel, rel) not in marked:
                marked.append((doc_rel, rel))
        # Markdown links are document-relative and a dead one is a gap. Inline code spans name
        # repository paths from the root and a shape that matches no file is prose, not a gap.
        targets = [(rel, True) for rel in document_citations(text, doc_rel)]
        targets += [(rel, False) for rel in inline_code_citations(text)]
        for rel, strict in targets:
            if (doc_rel, rel) in seen_pairs:
                continue
            if strict and (rel.startswith("..") or rel.split("/")[0].startswith(".")):
                seen_pairs.add((doc_rel, rel))
                reason = "OUTSIDE_REPOSITORY" if rel.startswith("..") else "HIDDEN_PATH"
                citations["not_published"].append(
                    {"cited_from": doc_rel, "citation": rel, "reason": reason})
                continue
            if rel in blobs:
                seen_pairs.add((doc_rel, rel))
                citations["published"].append({"cited_from": doc_rel, "citation": rel,
                                               "sha256": entries[rel]["sha256"]})
                continue
            state = citation_state(rel)
            if state == "directory":
                # A cited directory is served file by file, at every depth. The recorded exception
                # disappears only because every tracked member is published, never because the
                # exception was suppressed.
                members, skipped = directory_members(rel)
                seen_pairs.add((doc_rel, rel))
                for item in skipped:
                    citations["not_published"].append({"cited_from": doc_rel, **item})
                if not members:
                    citations["not_published"].append(
                        {"cited_from": doc_rel, "citation": rel,
                         "reason": "DIRECTORY_NOT_PUBLISHED"})
                    continue
                for child in members:
                    publish(child, child, read_published(child))
                    if child.endswith(".md"):
                        queue.append(child)
                    citations["published"].append({"cited_from": doc_rel, "citation": child,
                                                   "via_directory": rel,
                                                   "sha256": entries[child]["sha256"]})
                continue
            if state != "file":
                if strict:
                    seen_pairs.add((doc_rel, rel))
                    citations["not_published"].append(
                        {"cited_from": doc_rel, "citation": rel,
                         "reason": "MISSING_IN_REPOSITORY"})
                continue
            publish(rel, rel, read_published(rel))
            if rel.endswith(".md"):
                queue.append(rel)
            seen_pairs.add((doc_rel, rel))
            citations["published"].append({"cited_from": doc_rel, "citation": rel,
                                           "sha256": entries[rel]["sha256"]})
    for doc_rel, rel in marked:
        entry = entries.get(rel)
        raw = blobs[rel] if rel in blobs else read_published(rel)
        digest = hashlib.sha256(raw).hexdigest()
        if entry is not None and entry["sha256"] != digest:
            # The surface and the identity row would pin one path to two digests. Both come from the
            # same committed bytes, so a mismatch is the tree moving mid-build, not a spelling.
            fail("status", f"{rel}: its identity digest is not the digest the surface serves")
        # Attribution, not inference: the closure has settled, so the documents that put this module on
        # the surface are already listed as published citations (a directory citation appears under its
        # citing document, and the `via_directory` row states the directory). An identity row whose
        # module is served is lawful, but only as a stated fact -- `served_by` without `published_by`
        # left a defeated mark indistinguishable from an unreferenced module, which is how PRD-038's
        # plain span at `governance/verification.md` published a source another record had marked.
        citations["identity"].append({"cited_from": doc_rel, "citation": rel, "sha256": digest,
                                      "served_by": "surface" if entry else "repository",
                                      "published_by": sorted(
                                          {item["cited_from"] for item in citations["published"]
                                           if item["citation"] == rel})})
    return [entries[path] for path in sorted(entries)], blobs, identities, citations


def build(commit: str) -> tuple[dict[str, Any], list[tuple[str, bytes]]]:
    """Return (status record, [(published path, exact bytes)]) for one revision."""
    require_commit(commit)
    gates = gate_record()
    decisions = gate_decisions(gates)
    provenance = provenance_files(gates["candidate_version"])
    files, blobs, identities, citations = surface(gates["candidate_version"])
    record = {
        "format": SITE_FORMAT,
        "oaif_version": __version__,
        "candidate_version": gates["candidate_version"],
        "candidate_state": gates["status"],
        "commit": commit,
        "gates": gates["gates"],
        "profiles": profile_counts(),
        "bindings": binding_counts(),
        "published": {
            "base_url": PAGES_BASE_URL + "/",
            "canonical_schema_ids": [identities[path] for path in sorted(identities)],
            "files": files,
            "file_count": len(files),
            "index_path": INDEX_FILE,
            "status_path": STATUS_FILE,
            "total_bytes": sum(item["bytes"] for item in files),
        },
        "document_citations": citations,
        "this_record": {
            "derived_from": ["oaif/__init__.py", GATES_FILE,
                             provenance[1], "oaif/catalog.py",
                             "bindings/catalog.json", "schemas/", "specification/"]
                            + decision_records(decisions),
            "generated_by": "oaif/status.py from committed repository state at build time",
            "human_decision": human_decision(decisions),
            "normative_admission_decision": decisions.get("normative_admission", "NOT_RECORDED"),
            "release_authorization_decision": decisions.get("release_authorization", "NOT_RECORDED"),
            "records_no": list(NOT_ASSERTED),
            "revision_source": "commit supplied by the publishing workflow",
            "toolchain": toolchain_identity(),
            "verification_verdict": "NOT_EVALUATED_BY_THIS_RECORD",
        },
        "statements": [
            f"OAIF {__version__} is a review candidate; the gate values above are copied "
            f"verbatim from {GATES_FILE} at commit {commit} and are not restated, softened or "
            "reinterpreted here.",
            "A passing consolidated verification verdict records only that the repository tests "
            "ran green on one revision. It is not independent review, production qualification or "
            "release authorization, and it is not what admitted the normative specification set: the "
            f"decisions entry of {GATES_FILE} is.",
            "Dependency and SDK versions named by this repository are exact-pinned test inputs, "
            "not a supply-chain qualification of any package.",
            "No artifact published here is signed, and nothing published here confers an approval: "
            "a settled gate value in this record is the owner's decision copied verbatim from the "
            "gate record, not this surface's act.",
            "The release authorization this surface carries is the owner decision its "
            f"release_authorization_decision field names, recorded in {GATES_FILE} at the date that "
            "entry states. It authorises the release of this candidate; it supplies no evidence for any "
            "other gate, so rights clearance, independent review, every qualification gate and consumer "
            "cutover keep the withheld value this record copies for them, and no page here reads as a "
            "qualified or approved estate.",
        ],
    }
    # The landing page is generated rather than committed, so it carries no repository source.
    # It is rendered from the record above, then added to the manifest before serialisation so
    # status.json describes exactly the built surface, including the page itself.
    # Role views are rendered from the same derived state and joined to the obligation register
    # and the clause register, so a reader reaches every audience's page from one build. They are
    # added to the manifest before the landing page renders, because that page lists every
    # published artifact by path and SHA-256 and must therefore describe the views it links to.
    # The link check runs against the paths this surface will actually serve.
    rows = obligation_rows()
    clauses = normative_clauses(rows)
    published = set(blobs) | {INDEX_FILE, STATUS_FILE} | {f"{VIEWS_DIR}/{name}" for name in ROLE_VIEWS}
    # The audience pages read nothing: the corpus, the catalog and the gate distribution are
    # derived here, so a rendered page is a function of the state this record carries.
    corpus = conformance_corpus()
    catalog = binding_catalog()
    counts = gate_value_counts(record["gates"])
    for rel, raw in role_views(record, rows, clauses, published, corpus, catalog, counts,
                               provenance).items():
        blobs[rel] = raw
        files.append({"bytes": len(raw), "generated": "oaif/status.py", "path": rel,
                      "sha256": hashlib.sha256(raw).hexdigest()})
    index_raw = landing_page(record, provenance)
    blobs[INDEX_FILE] = index_raw
    files.append({"bytes": len(index_raw), "generated": "oaif/status.py", "path": INDEX_FILE,
                  "sha256": hashlib.sha256(index_raw).hexdigest()})
    files.sort(key=lambda item: item["path"])
    total_bytes = sum(item["bytes"] for item in files)
    if len(files) > MAX_SITE_FILES:
        fail("status", f"published file count exceeds {MAX_SITE_FILES}")
    if total_bytes > MAX_SITE_BYTES:
        fail("status", f"published surface exceeds {MAX_SITE_BYTES} bytes")
    record["published"]["file_count"] = len(files)
    record["published"]["total_bytes"] = total_bytes
    payload = canonical(record) + b"\n"
    return record, [(item["path"], blobs[item["path"]]) for item in files] + [(STATUS_FILE, payload)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m oaif.status",
        description="Generate the OAIF candidate status record and Pages surface from committed "
                    "repository state. This asserts no approval of anything.")
    parser.add_argument("--commit", required=True, help="40-hex revision being published")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--site", metavar="DIR", help="write the derived surface into DIR")
    mode.add_argument("--check-site", metavar="DIR", help="prove DIR matches the derived surface")
    args = parser.parse_args(argv)
    try:
        record, files = build(args.commit)
        if args.site:
            # Refuse publication, not description: the same totals above are written into the record
            # whatever this does, so a reader can still see an overshot surface. The message names the
            # margin rather than the cap because that is the bound being crossed, and points at the
            # remedy owner decision F-11 chose -- narrow the prose or mark one citation ``@identity``.
            published = record["published"]
            for bound, measured, ceiling in (("file", published["file_count"], EARLY_WARNING_FILES),
                                             ("byte", published["total_bytes"], EARLY_WARNING_BYTES)):
                if measured > ceiling:
                    fail("status", f"refusing to publish a surface past its early-warning margin: "
                                   f"{measured:,} {bound}s against the {ceiling:,} {bound} margin "
                                   f"(the cap is {MAX_SITE_FILES if bound == 'file' else MAX_SITE_BYTES:,}); "
                                   f"narrow the prose or convert one citation to an @identity reference "
                                   f"-- see governance/owner-decisions-2026-12-24.md")
            write_site(args.site, files)
            print(f"OAIF surface built for {args.commit}: {len(files)} files under {args.site}")
        elif args.check_site:
            count = verify_site(args.check_site, record, files)
            print(f"OAIF surface verified for {args.commit}: {count} files match the record")
        else:
            sys.stdout.buffer.write(canonical(record) + b"\n")
        return 0
    except InvalidContract as exc:
        print(f"OAIF status generation refused: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        # Every site this CLI touches is a filesystem path the caller or the repository
        # supplied, so an unreadable directory, a write into a full or read-only destination
        # and a census that cannot be walked are all reachable here. They are refusals like
        # any other: the documented prefix on stderr and exit 2, never an interpreter
        # traceback that buries the reason under frames.
        print(f"OAIF status generation refused: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    # A refusal message quotes filesystem error text and caller-supplied paths, which the
    # console's locale encoding may not be able to render; the record itself is written to
    # sys.stdout.buffer as bytes and is unaffected. Reconfigure both text streams so a
    # refusal can always be printed instead of raising UnicodeEncodeError from the message.
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
