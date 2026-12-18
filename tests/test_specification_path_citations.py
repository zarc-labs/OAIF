# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Gate every repository-relative path cited by a specification draft.

``specifications/*.md`` tells a reviewer which evaluator to run and which
fixture to read. When the 2026-12-18 owner-authorized codename cutover renamed
104 paths (`governance/codename-cutover-decision-2026-12-18.json`), nine such
citations were left pointing at files that no longer exist: the renamed
modules were updated everywhere they were *executed*, but not everywhere they
were *documented*. Nothing noticed, because no gate had ever looked at whether
a path written inside a specification resolves to a tracked file.

This module closes that class. The sweep runs over the committed tree at HEAD,
so an unstaged working directory cannot mask a dangling citation, and a path is
resolved against `git ls-tree HEAD` rather than the filesystem, so a stray
untracked file cannot satisfy one either.

Net-zero-violation rule, in the shape `tests/test_repository_naming.py`
establishes: a citation must either resolve or be listed in
`CITATION_EXCEPTIONS` below with a machine-checkable reason. The reasons are a
closed vocabulary and each carries its own verification, so an entry cannot be
claimed as a free-text excuse:

* ``frozen-specification`` -- the citing document is byte-frozen by
  `governance/semantic-release-scope-review.json`, so repairing the citation
  would change the bytes that `tests/test_semantic_release_scope.py` pins and
  needs an owner-recorded pin refresh. The entry records the pin that justifies
  it; if that pin ever moves, the exemption voids itself and the gate goes red
  until the citation is actually repaired. The entry also records the rename
  successor, which must be the one `docs/codename-rename-map.md` documents and
  must exist at HEAD -- so a repair cannot be pointed at an arbitrary file.
* ``external-repository`` -- the path names a file in another repository. The
  entry records the repository and commit, and the gate requires the citing
  document to state that same ``<repo> at <40-hex>:`` attribution next to the
  citation.

`test_exceptions_do_not_hide_a_repaired_citation` refuses an exemption whose
citation has since been fixed, and `test_positive_control_finds_live_citations`
refuses a sweep that quietly stopped matching anything.
"""
import hashlib
import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPECIFICATIONS = "specifications"
SCOPE_REGISTER = "governance/semantic-release-scope-review.json"
RENAME_MAP = "docs/codename-rename-map.md"

# Extensions that make a slash-separated token a plausible repository path.
CODE_SUFFIXES = {".md", ".json", ".py", ".mjs", ".c", ".cpp", ".cc", ".h", ".hpp",
                 ".txt", ".csv", ".yml", ".yaml", ".cmake", ".in", ".toml",
                 ".rc", ".sh", ".ps1", ".jsonl"}
# Only these roots are cited as Python module paths (``-m unittest tests.x``).
MODULE_ROOTS = ("conformance", "docs", "governance", "tests")

SLASH_CITATION = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.+-]*(?:/[A-Za-z0-9_.+-]+)+")
MODULE_CITATION = re.compile(r"\b(?:%s)\.[A-Za-z0-9_][A-Za-z0-9_.]*\b"
                             % "|".join(MODULE_ROOTS))
EXTERNAL_ANCHOR = re.compile(r"\b([A-Z][A-Za-z0-9-]*) at ([0-9a-f]{40}):")
# ``tests/native/foo.c/.cpp`` is the house shorthand for two sibling files.
C_SIBLINGS = re.compile(r"^(.*)\.c/\.cpp$")

CITATION_KINDS = {"frozen-specification", "external-repository"}

# Every citation that does not resolve at HEAD, with its checked reason.
# Keys are (document, resolved path); the tuple is
# (kind, reason, extra verification fields).
CITATION_EXCEPTIONS = {
    # --- byte-frozen specification drafts -------------------------------------
    # These three documents were content-identically renamed in the 2026-12-18
    # codename cutover and remain pinned in the release-scope register, so the
    # dead names below are quoted from the pre-cutover revision they still
    # carry. Each successor is the rename map's recorded one and exists at HEAD;
    # the citations are repaired only together with an owner pin refresh.
    ("specifications/draft-numeric-semantics.md",
     "conformance/numeric_vectors_d03.py"): (
        "frozen-specification",
        "Pre-cutover reference evaluator; the document is byte-frozen by the "
        "release-scope register, so the citation cannot be repointed without an "
        "owner-recorded pin refresh.",
        {"pin": "08244c4d1866445f89f4fd1c69901be3ee915502",
         "successor": "conformance/numeric_semantics_vectors.py"}),
    ("specifications/draft-numeric-semantics.md",
     "conformance/check-numeric-vectors-d03.mjs"): (
        "frozen-specification",
        "Pre-cutover Node ESM evaluator, cited twice (prose and run command).",
        {"pin": "08244c4d1866445f89f4fd1c69901be3ee915502",
         "successor": "conformance/check-numeric-semantics-vectors.mjs"}),
    ("specifications/draft-numeric-semantics.md",
     "tests/native/d03_numeric_vectors.c"): (
        "frozen-specification",
        "Pre-cutover C11 evaluator, written with the .c/.cpp sibling shorthand.",
        {"pin": "08244c4d1866445f89f4fd1c69901be3ee915502",
         "successor": "tests/native/numeric_semantics_vectors.c"}),
    ("specifications/draft-numeric-semantics.md",
     "tests/native/d03_numeric_vectors.cpp"): (
        "frozen-specification",
        "Pre-cutover C++11 evaluator, written with the .c/.cpp sibling shorthand.",
        {"pin": "08244c4d1866445f89f4fd1c69901be3ee915502",
         "successor": "tests/native/numeric_semantics_vectors.cpp"}),
    ("specifications/draft-numeric-semantics.md",
     "tests/test_d03_numeric_vectors.py"): (
        "frozen-specification",
        "Pre-cutover Python evaluator, cited as the ``-m unittest`` module path.",
        {"pin": "08244c4d1866445f89f4fd1c69901be3ee915502",
         "successor": "tests/test_numeric_semantics_vectors.py"}),
    ("specifications/draft-observation-stream.md",
     "tests/test_d04_epoch_model.py"): (
        "frozen-specification",
        "Pre-cutover epoch-model test, cited as a ``-m unittest`` module path.",
        {"pin": "190b64da2fe5e2a829815b05ac2dee25f371c759",
         "successor": "tests/test_observation_stream_epoch_model.py"}),
    ("specifications/draft-observation-stream.md",
     "tests/test_d04_provenance_idl.py"): (
        "frozen-specification",
        "Pre-cutover provenance IDL test, cited as a ``-m unittest`` module path.",
        {"pin": "190b64da2fe5e2a829815b05ac2dee25f371c759",
         "successor": "tests/test_observation_stream_provenance_idl.py"}),
    ("specifications/draft-observation-envelope-extension.md",
     "tests/test_d04_observation_extensions.py"): (
        "frozen-specification",
        "Pre-cutover extension test, cited as a ``-m unittest`` module path.",
        {"pin": "0c26184687347973c020cb3565c21831c1fd598d",
         "successor": "tests/test_observation_stream_observation_extensions.py"}),
    # --- citations into another repository ------------------------------------
    ("specifications/draft-measurement-diagnostic-profiles.md",
     "src/engineering/simulation/host_resources.py"): (
        "external-repository",
        "Not a path in this repository: the document lists the ZARC sources its "
        "proposal was informed by. The sibling bare filenames in that same list "
        "carry no directory, so only this fully qualified one is a path citation.",
        {"repository": "ZARC",
         "commit": "e4ffab66eacf9847247d71adc8dc61fd8aaafeb2"}),
}


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(ROOT), *args])


def blob_sha(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def tracked_paths():
    return {p.decode("utf-8", "surrogateescape")
            for p in git("ls-tree", "-r", "--name-only", "-z", "HEAD").split(b"\0") if p}


def tracked_directories(paths):
    parents = set()
    for rel in sorted(paths):
        parts = rel.split("/")[:-1]
        for index in range(1, len(parts) + 1):
            parents.add("/".join(parts[:index]))
    return parents


def resolve(token, directories):
    """Expand one raw token into the repository path(s) it names."""
    token = token[2:] if token.startswith("./") else token.rstrip("/")
    siblings = C_SIBLINGS.match(token)
    if siblings:
        return [siblings.group(1) + ".c", siblings.group(1) + ".cpp"]
    if token in directories:
        return [token]
    return [token]


def has_citable_extension(token):
    """Does the last segment end in an extension that marks a repository file?"""
    tail = token.rsplit("/", 1)[-1]
    match = re.search(r"(\.[A-Za-z0-9]+)$", tail)
    return bool(match) and match.group(1) in CODE_SUFFIXES


def citations(text, directories):
    """Every repository-path citation in one document, as (path, lineno, raw)."""
    found = []
    for lineno, line in enumerate(text.splitlines(), 1):
        # URLs are not repository paths, and neither are their path segments.
        for token in SLASH_CITATION.findall(re.sub(r"\S*://\S*", " ", line)):
            raw = token.rstrip(".,;:!?)]'\"")
            if raw.startswith("/") or "*" in raw:
                continue
            if not (has_citable_extension(raw) or raw.rstrip("/") in directories):
                continue
            for path in resolve(raw, directories):
                found.append((path, lineno, raw))
        for raw in MODULE_CITATION.findall(line):
            found.append((raw.replace(".", "/") + ".py", lineno, raw))
    return found


def frozen_specifications():
    """Specification paths whose HEAD bytes still equal their register pin."""
    artifacts = json.loads(git("show", f"HEAD:{SCOPE_REGISTER}"))["artifacts"]
    frozen = {}
    for row in artifacts:
        path = row["path"]
        if not path.startswith(SPECIFICATIONS + "/"):
            continue
        data = git("show", f"HEAD:{path}")
        if blob_sha(data) == row["git_blob"]:
            frozen[path] = row["git_blob"]
    return frozen


def rename_map_successors():
    """Pre-cutover path -> post-cutover path, from the rename map's table."""
    mapping = {}
    for line in (ROOT / RENAME_MAP).read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or "/" not in cells[0] or "/" not in cells[1]:
            continue
        if not has_citable_extension(cells[0]) or not has_citable_extension(cells[1]):
            continue
        mapping[cells[0]] = cells[1]
    return mapping


def external_anchor_lines(text):
    """(repo, commit, lineno) for every ``<Repo> at <sha>:`` attribution."""
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for match in EXTERNAL_ANCHOR.finditer(line):
            out.append((match.group(1), match.group(2), lineno))
    return out


# How far below an attribution a listed external path may sit to be covered.
EXTERNAL_LIST_WINDOW = 8

# Sweep scope is specification drafts, and only specification drafts. Two
# register surfaces named by the release-readiness campaign -- a file-path
# register and a requirement traceability register -- hold historical rows whose
# path values are expected to dangle, and are deliberately *not* path-citation
# gates. Neither is tracked at this revision (there is no `governance/standards/`
# tree in this repository), so this is a forward-looking constraint rather than
# an active exemption: if such a register is added, sweeping it here would need
# its own decision, not a widening of this scope.
SWEEP_SCOPE = SPECIFICATIONS + "/"


def dangling(doc, text, tracked, directories):
    """Unresolved citations in one document, keyed by resolved path.

    A citation may name a tracked file or a tracked directory; a directory is
    not itself a blob, so both sets count as resolving.
    """
    missing = {}
    for path, lineno, raw in citations(text, directories):
        if path in tracked or path in directories:
            continue
        missing.setdefault(path, []).append((lineno, raw))
    return {k: v for k, v in missing.items()}


def verify_exception(doc, path, kind, reason, fields, frozen, successors, text):
    """Return a problem with the *exemption itself*, never with the citation."""
    if not reason.strip():
        return "exemption states no reason"
    if kind == "frozen-specification":
        pin = fields.get("pin")
        successor = fields.get("successor")
        if frozen.get(doc) != pin:
            return (f"pin {pin} no longer freezes {doc}; the release-scope register "
                    f"records {frozen.get(doc)} or no pin, so the dead citation of "
                    f"{path} must be repaired now")
        if not successor:
            return "frozen exemption records no rename successor"
        if successors.get(path) != successor:
            return (f"successor {successor} is not the one {RENAME_MAP} records for "
                    f"{path} ({successors.get(path)})")
        if successor not in tracked_paths_cache[0]:
            return f"successor {successor} does not exist at HEAD"
        return None
    if kind == "external-repository":
        repo = fields.get("repository")
        commit = fields.get("commit")
        if not repo or not commit:
            return "external exemption records no repository and commit"
        hits = [lineno for path_hit, lineno, _ in citations(text, directory_cache[0])
                if path_hit == path]
        for anchor_repo, anchor_commit, anchor_line in external_anchor_lines(text):
            if anchor_repo != repo or anchor_commit != commit:
                continue
            if any(abs(anchor_line - line) <= EXTERNAL_LIST_WINDOW for line in hits):
                return None
        return (f"{doc} cites no '{repo} at {commit}:' attribution within "
                f"{EXTERNAL_LIST_WINDOW} lines of {path}, so the external-repository "
                "reason is unsupported")
    return f"unknown exemption kind {kind!r}"


# Recomputed once per process for the exemption audit; populated in setUpClass.
tracked_paths_cache = [set()]
directory_cache = [set()]


class SpecificationPathCitationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tracked = tracked_paths()
        cls.directories = tracked_directories(cls.tracked)
        tracked_paths_cache[0] = cls.tracked
        directory_cache[0] = cls.directories
        cls.docs = sorted(p for p in cls.tracked if p.startswith(SPECIFICATIONS + "/")
                          and p.endswith(".md"))
        cls.frozen = frozen_specifications()
        cls.successors = rename_map_successors()
        cls.corpus = {}
        for doc in cls.docs:
            text = git("show", f"HEAD:{doc}").decode("utf-8")
            cls.corpus[doc] = (text, dangling(doc, text, cls.tracked, cls.directories))

    # --- the gate -------------------------------------------------------------
    def test_every_cited_path_resolves_or_is_excepted(self):
        self.assertTrue(self.docs, "the sweep found no specification documents at all")
        problems = []
        for doc, (text, missing) in sorted(self.corpus.items()):
            for path, hits in sorted(missing.items()):
                key = (doc, path)
                if key not in CITATION_EXCEPTIONS:
                    where = ", ".join(f"line {n} as {raw!r}" for n, raw in hits)
                    problems.append(f"{doc} cites {path} ({where}) which is not tracked "
                                    "at HEAD and is not excepted")
        self.assertEqual(problems, [], f"{len(problems)} dangling specification citation(s):\n"
                         + "\n".join(problems))

    def test_exemptions_cover_only_real_dangling_citations(self):
        stale = []
        for (doc, path) in sorted(CITATION_EXCEPTIONS):
            self.assertIn(doc, self.corpus, f"exemption names an unknown document {doc}")
            if path in self.tracked:
                stale.append(f"{path} resolves at HEAD; the exemption for it in {doc} "
                             "is dead weight and must be deleted")
            elif path not in self.corpus[doc][1]:
                stale.append(f"{doc} no longer cites {path}; the exemption is stale")
        self.assertEqual(stale, [], "\n".join(stale))

    def test_exemption_reasons_are_verifiable(self):
        errors = []
        for (doc, path), (kind, reason, fields) in sorted(CITATION_EXCEPTIONS.items()):
            self.assertIn(kind, CITATION_KINDS, f"{doc}: {path} uses an unclosed kind")
            problem = verify_exception(doc, path, kind, reason, fields, self.frozen,
                                       self.successors, self.corpus[doc][0])
            if problem:
                errors.append(f"{doc}: {path}: {problem}")
        self.assertEqual(errors, [], "\n".join(errors))

    # --- anti-vacuity ---------------------------------------------------------
    def test_positive_control_finds_live_citations(self):
        # A sweep that matched nothing would pass the gate vacuously. Assert it
        # sees the corpus and resolves live citations inside it. The measured
        # count at the revision this gate was written is 40 resolvable citations
        # across 15 documents; the floor is set well below that so ordinary
        # document edits cannot trip it, while a dead matcher still would.
        self.assertEqual(len(self.docs), 21, "unexpected specification document count")
        live = {(doc, path) for doc, (text, _) in self.corpus.items()
                for path, _, _ in citations(text, self.directories)
                if path in self.tracked or path in self.directories}
        self.assertGreater(len(live), 30,
                           "the sweep resolved too few live citations; the matcher is "
                           "probably broken, which would make the gate vacuous")
        self.assertGreater(len({doc for doc, _ in live}), 10,
                           "only a handful of documents contributed citations")
        for expected in ("specifications/draft-common-outcome-model.md",
                         "specifications/draft-observation-profile.md"):
            self.assertTrue(any(doc == expected for doc, _ in live),
                            f"{expected} contributed no resolvable path citation")
        # The known-dangling set must still be observed, or the exemptions are
        # hiding a matcher regression rather than a genuine citation.
        for (doc, path) in CITATION_EXCEPTIONS:
            self.assertIn(path, self.corpus[doc][1],
                          f"sweep no longer observes {path} in {doc}")

    def test_sweep_detects_a_planted_dangling_citation(self):
        planted = "conformance/this_module_does_not_exist.py"
        text = ("Read `conformance/numeric_semantics_vectors.py` and then "
                f"`{planted}` for the successor.\n")
        found = dangling("specifications/x.md", text, self.tracked, self.directories)
        self.assertIn(planted, found, "the sweep failed to report a planted dead path")
        self.assertNotIn("conformance/numeric_semantics_vectors.py", found,
                         "the sweep reported a live path as dangling")

    def test_sweep_reports_a_renamed_module_as_dangling(self):
        # Regression guard for the exact class this gate exists to catch: the
        # pre-cutover name must fail while the successor passes.
        old = "tests/native/d03_numeric_vectors.c"
        new = "tests/native/numeric_semantics_vectors.c"
        self.assertNotIn(old, self.tracked, f"{old} unexpectedly exists again")
        self.assertIn(new, self.tracked, f"{new} is missing from HEAD")
        text = f"Build {old} then {new}.\n"
        found = dangling("specifications/x.md", text, self.tracked, self.directories)
        self.assertEqual(sorted(found), [old])

    def test_compound_sibling_shorthand_expands_to_two_files(self):
        paths = [p for p, _, _ in
                 citations("see tests/native/d03_numeric_vectors.c/.cpp here", self.directories)]
        self.assertEqual(paths, ["tests/native/d03_numeric_vectors.c",
                                 "tests/native/d03_numeric_vectors.cpp"])

    def test_sweep_is_scoped_to_specification_drafts(self):
        # Guards the deliberate scope limit: historical registers must not be
        # swept as if they were live citations.
        self.assertEqual(len(self.corpus), len(self.docs))
        for doc in self.corpus:
            self.assertTrue(doc.startswith(SWEEP_SCOPE), f"{doc} is outside the sweep scope")
            self.assertTrue(doc.endswith(".md"), f"{doc} is not a Markdown draft")

    def test_url_paths_are_not_treated_as_repository_citations(self):
        text = ("See https://github.com/zarc-labs/OAIF/actions/runs/49399874245 and "
                "conformance/numeric_semantics_vectors.py.\n")
        found = dangling("specifications/x.md", text, self.tracked, self.directories)
        self.assertEqual(sorted(found), [], "a URL path segment was swept as a citation")


if __name__ == "__main__":
    unittest.main()
