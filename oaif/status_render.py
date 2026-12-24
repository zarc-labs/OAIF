"""The HTML of the published candidate surface: templates over derived state and nothing else.

Each audience page is a pure function of the record the derivation produced plus the committed
documents handed to it: no page opens a file, resolves a repository path, reads the host interpreter
or consults the gate record of its own accord. The corpus, the binding catalog, the obligation rows,
the clause join, the gate-value distribution and the provenance file names arrive as arguments for
one reason. A rendered page has to be checkable against the state it claims to render, and a template
that reads whatever the filesystem happens to carry can be compared with nothing. The landing page
and the role views are the surface's generated files, so the names they are served under are declared
here as well: a record cannot advertise a page the renderer does not make.

Every number and string on a page is measured from the arguments, escaped, and emitted without a
timestamp, host or branch value, so a second generation at the same revision on the same interpreter
is byte-identical. The pages carry the record's own limits verbatim and assert no approval of their own:
this module renders what the gate record states, including a decision the record evidences, and it grants
none.
"""
from __future__ import annotations

import html
import re
from typing import Any

from .contract import fail

# The generated page layout, declared with the pages that produce it. The record lists these paths,
# the landing page navigates to them, and the link census in ``role_views`` refuses a target the
# surface does not serve, so the three cannot disagree about what a reader is promised.
INDEX_FILE = "index.html"
VIEWS_DIR = "views"


# Role views are generated pages, not committed files: the surface keeps one generator and the
# record keeps its declared shape, so a new audience is a new path in the manifest rather than a
# new top-level record key or a new tracked source.
ROLE_VIEWS = ("register.html", "managers.html", "architects.html",
              "engineers.html", "suppliers.html", "suggest.html")

VIEW_NAV = (("index.html", "surface"), ("views/register.html", "register"),
            ("views/managers.html", "managers"), ("views/architects.html", "architects"),
            ("views/engineers.html", "engineers"), ("views/suppliers.html", "suppliers"),
            ("views/suggest.html", "suggest"))

REPOSITORY_URL = "https://github.com/zarc-labs/OAIF"

VIEW_LINK_RX = re.compile(r"href=['\"]([^'\"]+)['\"]")

EVIDENCE_TOKEN = re.compile(r"test_[A-Za-z0-9_]+")

VIEW_STYLE = ("body{font:15px/1.5 system-ui,sans-serif;margin:2rem auto;max-width:68rem;"
              "padding:0 1rem}table{border-collapse:collapse;width:100%}td,th{border:1px solid #bbb;"
              "padding:.25rem .5rem;text-align:left;vertical-align:top}code{font-family:ui-monospace,"
              "monospace}h2{margin-top:2rem}.note{border-left:4px solid #b00;padding:.5rem 1rem;"
              "background:#fff4f4}nav{border-bottom:1px solid #ccc;padding-bottom:.5rem;"
              "margin-bottom:1rem;font-size:.9em}")


def landing_page(record: dict[str, Any], provenance: tuple[str, ...]) -> bytes:
    """Render the site landing page from derived state, so the surface has one entry point.

    Every number on the page is measured from the record it is generated from: nothing here is a
    hand-written count, and no timestamp, host or branch value is emitted, so a second generation
    at the same revision on the same interpreter is byte-identical. The page carries the same gate values
    as ``status.json``, unresolved or recorded, and states its own limits; it confers no approval.
    The provenance paths are handed in rather than derived here, because naming the file a verbatim
    claim rests on is a read of the repository, not a rendering. The first two are the gate record and
    the freeze manifest; any further path is a decision record the gate record names, served so the
    page can link the document that settles a settled gate instead of asserting the settlement.
    """
    published = record["published"]
    derived = [item for item in published["files"] if item["path"] != INDEX_FILE]
    counts = {"artifacts": len(derived), "bytes": sum(item["bytes"] for item in derived),
              "gates": len(record["gates"]), "profiles": record["profiles"]["total"],
              "identities": len(published["canonical_schema_ids"])}
    this = record["this_record"]
    esc = html.escape
    gate_rows = "".join(f"<tr><td><code>{esc(str(k))}</code></td><td>{esc(str(v))}</td></tr>"
                        for k, v in sorted(record["gates"].items()))
    artifact_rows = "".join(
        f"<tr><td><a href='/{esc(i['path'])}'><code>{esc(i['path'])}</code></a></td>"
        f"<td><code>{esc(i['sha256'])}</code></td><td>{i['bytes']}</td></tr>" for i in derived)
    identity_items = "".join(f"<li><code>{esc(str(a))}</code></li>"
                             for a in published["canonical_schema_ids"])
    group_rows = "".join(f"<tr><td><code>{esc(str(k))}</code></td><td>{len(v)}</td></tr>"
                         for k, v in sorted(record["profiles"]["groups"].items()))
    binding_rows = "".join(f"<tr><td><code>{esc(str(k))}</code></td><td>{esc(str(v))}</td></tr>"
                           for k, v in sorted(record["bindings"].items()))
    statement_items = "".join(f"<li>{esc(str(s))}</li>" for s in record["statements"])
    gate_file, baseline_file = provenance[0], provenance[1]
    head = ("<!DOCTYPE html>\n<html lang='en'>\n<head>\n<meta charset='utf-8'>\n"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>\n"
            f"<title>OAIF {esc(str(record['candidate_version']))} candidate surface</title>\n"
            "<style>body{font:15px/1.5 system-ui,sans-serif;margin:2rem auto;max-width:62rem;"
            "padding:0 1rem}table{border-collapse:collapse;width:100%}td,th{border:1px solid #bbb;"
            "padding:.25rem .5rem;text-align:left;vertical-align:top}code{font-family:ui-monospace,"
            "monospace}h2{margin-top:2rem}.note{border-left:4px solid #b00;padding:.5rem 1rem;"
            "background:#fff4f4}nav{border-bottom:1px solid #ccc;padding-bottom:.5rem;"
            "margin-bottom:1rem;font-size:.9em}</style>\n</head>\n<body>\n")
    title = (f"<h1>OAIF {esc(str(record['candidate_version']))} candidate surface</h1>\n"
             f"<p>Candidate state <strong>{esc(str(record['candidate_state']))}</strong>; reference "
             f"implementation version <code>{esc(str(record['oaif_version']))}</code>; published "
             f"revision <code>{esc(str(record['commit']))}</code>. Generated by "
             f"<code>{esc(str(this['generated_by']))}</code> with Python "
             f"<code>{esc(this['toolchain']['python_version_banner'])}</code>. Machine-readable "
             "form: <a href='/status.json'><code>status.json</code></a>.</p>\n")
    decision = this.get("normative_admission_decision")
    decision_line = ""
    if isinstance(decision, dict):
        decision_line = (
            f"<p>One settled value is carried from the gate record rather than conferred here: the "
            f"<code>normative_admission</code> gate is recorded "
            f"{esc(str(record['gates']['normative_admission']))} by "
            f"<a href='/{esc(str(decision['record']))}'><code>{esc(str(decision['record']))}</code></a>, "
            f"dated <code>{esc(str(decision['date']))}</code>, actor "
            f"<code>{esc(str(decision['actor']))}</code>. That decision admits the normative "
            "specification set of this candidate only: it authorises no release, no rights clearance, "
            "no independent review, no production or hardware qualification and no consumer cutover."
            "</p>\n")
    note = ("<div class='note'><p>This surface confers no approval of its own. It names no reviewer, "
            "approver or signature; the only decision it carries is the one its gate record evidences "
            f"(<code>human_decision: {esc(str(this['human_decision']))}</code>), and it does "
            "not evaluate the verification verdict "
            f"(<code>{esc(str(this['verification_verdict']))}</code>).</p>{decision_line}</div>\n")
    gates = (f"<h2>Gate record ({counts['gates']} gates, copied verbatim)</h2>\n<p>Values are copied "
             f"unchanged from <a href='/{esc(gate_file)}'><code>{esc(gate_file)}</code></a> at the "
             "published revision. The freeze manifest is served at "
             f"<a href='/{esc(baseline_file)}'><code>{esc(baseline_file)}</code></a>.</p>\n"
             f"<table><thead><tr><th>gate</th><th>value</th></tr></thead><tbody>{gate_rows}"
             "</tbody></table>\n")
    profiles = (f"<h2>Reference implementation ({counts['profiles']} declared profiles)</h2>\n"
                f"<table><thead><tr><th>exercise category</th><th>declared names</th></tr></thead>"
                f"<tbody>{group_rows}</tbody></table>\n"
                "<h2>Binding catalog counts</h2>\n<table><thead><tr><th>measure</th>"
                f"<th>value</th></tr></thead><tbody>{binding_rows}</tbody></table>\n")
    artifacts = (f"<h2>Published artifacts ({counts['artifacts']} repository files, "
                 f"{counts['bytes']} bytes)</h2>\n<p>Each file is pinned by SHA-256 here and in "
                 "<a href='/status.json'><code>status.json</code></a>. A generated file carries "
                 "<code>generated</code> instead of a repository source.</p>\n"
                 "<table><thead><tr><th>site path</th><th>sha256</th><th>bytes</th></tr></thead>"
                 f"<tbody>{artifact_rows}</tbody></table>\n"
                 f"<h2>Canonical schema identities ({counts['identities']})</h2>\n<p>Each declared "
                 "<code>$id</code> is served at the exact address it names:</p>\n"
                 f"<ul>{identity_items}</ul>\n")
    limits = ("<h2>What this record does not assert</h2>\n<p>Nothing published here is: "
              + ", ".join(esc(str(s)) for s in this["records_no"]) + ".</p>\n"
              "<h2>Statements carried by the record</h2>\n<ul>" + statement_items + "</ul>\n")
    # One navigation for the whole surface, so a reader reaches any audience's view from the entry
    # point. The pages themselves are listed with their digests in the artifact table above.
    nav = ("<nav>" + " &middot; ".join(f"<a href='/{esc(path)}'>{esc(label)}</a>"
                                       for path, label in VIEW_NAV) + "</nav>\n")
    return (head + nav + title + note + gates + profiles + artifacts + limits
            + "</body>\n</html>\n").encode("utf-8")


def view_shell(title: str, audience: str, body: str, record: dict[str, Any]) -> bytes:
    """Render one role view inside the shared surface shell.

    The shell carries the navigation, the revision the view was derived from and the record's own
    limits, so no role page can be read as an approval and no page restates another's navigation.
    Every value is escaped and every number is measured, so a second generation at the same
    revision on the same interpreter is byte-identical.
    """
    esc = html.escape
    this = record["this_record"]
    nav = " &middot; ".join(f"<a href='/{esc(path)}'>{esc(label)}</a>" for path, label in VIEW_NAV)
    limits = ", ".join(esc(str(s)) for s in this["records_no"])
    return (
        "<!DOCTYPE html>\n<html lang='en'>\n<head>\n<meta charset='utf-8'>\n"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>\n"
        f"<title>OAIF {esc(str(record['candidate_version']))} &mdash; {esc(title)}</title>\n"
        f"<style>{VIEW_STYLE}</style>\n</head>\n<body>\n"
        f"<nav>{nav}</nav>\n"
        f"<h1>{esc(title)}</h1>\n"
        f"<p>{esc(audience)}</p>\n"
        f"<p>OAIF {esc(str(record['candidate_version']))} candidate; candidate state "
        f"<strong>{esc(str(record['candidate_state']))}</strong>; derived from published revision "
        f"<code>{esc(str(record['commit']))}</code> by "
        f"<code>{esc(str(this['generated_by']))}</code>.</p>\n"
        "<div class='note'><p>This view confers no approval of its own. It names no reviewer, approver "
        "or signature; the only decision the surface carries is the one its gate record evidences "
        f"(<code>human_decision: {esc(str(this['human_decision']))}</code>) and it does "
        "not evaluate the verification verdict "
        f"(<code>{esc(str(this['verification_verdict']))}</code>).</p></div>\n"
        f"{body}"
        f"<h2>What this record does not assert</h2>\n<p>Nothing published here is: {limits}.</p>\n"
        "</body>\n</html>\n").encode("utf-8")


def register_view(record: dict[str, Any], rows: list[dict[str, str]]) -> bytes:
    """The whole committed obligation register, rendered once and deep-linked by every other view."""
    esc = html.escape
    table = "".join(
        f"<tr id='{esc(row['id'])}'><td><code>{esc(row['id'])}</code></td>"
        f"<td>{esc(row['obligation'])}</td><td>{esc(row['evidence'])}</td></tr>"
        for row in rows)
    body = (
        "<p>This is the entire committed obligation register rendered as a table: "
        f"<strong>{len(rows)}</strong> obligations, each carrying its identifier, its proposed "
        "obligation and its evidence column. The source is "
        "<a href='/specification/requirements.md'><code>specification/requirements.md</code></a>, "
        "which stays authoritative; this page restates nothing and adds no obligation.</p>"
        "<p>The evidence column describes evidence scope, never product acceptance. Where that "
        "column records independent or target-level qualification as pending or not run, this view "
        "carries the same words and widens them nowhere.</p>"
        "<p>What an obligation normatively requires is stated separately, as one clause per "
        "identifier, in <a href='/specification/core.md'><code>specification/core.md</code></a> "
        "section 7. <a href='/views/architects.html'>The architect view</a> publishes that join; "
        "<a href='/views/managers.html'>the manager view</a> publishes the gate distribution; "
        "<a href='/views/engineers.html'>the engineer view</a> publishes the derivation corpus; "
        "<a href='/views/suppliers.html'>the supplier view</a> publishes the binding catalog.</p>"
        f"<h2>Obligation register ({len(rows)} rows)</h2>\n"
        "<table><thead><tr><th>identifier</th><th>proposed obligation</th>"
        f"<th>evidence / assessment</th></tr></thead><tbody>{table}</tbody></table>")
    return view_shell("Obligation register",
                      "For every reader: OEM, supplier, vendor, engineer, architect and manager.",
                      body, record)


def managers_view(record: dict[str, Any], counts: dict[str, int]) -> bytes:
    """Gate record as a measured distribution, which no committed file states.

    The verbatim gate table and the catalog and profile counts are already on the surface page and
    are not repeated here. This view adds only how many gates carry each recorded value and how
    many of those record no satisfied state. ``counts`` is that distribution, measured by the
    derivation over the record's own gate values rather than recomputed from the page.
    """
    esc = html.escape
    gates = record["gates"]
    distribution = "".join(f"<tr><td><code>{esc(value)}</code></td><td>{count}</td></tr>"
                           for value, count in counts.items())
    unsatisfied = sum(count for value, count in counts.items()
                      if value.startswith("NOT_") or value == "BLOCKED")
    body = (
        f"<p>The candidate carries <strong>{len(gates)}</strong> gates. Their values are copied "
        "verbatim from "
        "<a href='/governance/release-gates.json'><code>governance/release-gates.json</code></a> "
        "and tabled in full on the <a href='/index.html'>surface page</a>. This view states only "
        "the distribution of those values.</p>"
        f"<p><strong>{unsatisfied}</strong> of {len(gates)} gates carry a value beginning with "
        f"<code>NOT_</code> or equal to <code>BLOCKED</code>. The remaining "
        f"<strong>{len(gates) - unsatisfied}</strong> carry a recorded value. Neither figure is an "
        "approval, a normative admission or a release authorization.</p>"
        "<table><thead><tr><th>recorded value</th><th>gates carrying it</th></tr></thead>"
        f"<tbody>{distribution}</tbody></table>"
        "<h2>What a reader should take from this</h2>"
        "<p>Nothing in this repository certifies or authorizes a release, and a recorded gate value is "
        "not a qualification. Dated 2026-12-24: the earlier sentence here said admission requires a "
        "decision record made outside this repository; the owner decision of that date is recorded "
        "inside it, in the gate record's decisions entry and the admission record it names, and it "
        "admits the normative specification set of this candidate only. Release authorization, rights "
        "clearance, independent review and every qualification gate stay as tabled above. A green "
        "consolidated verification run records only that the repository tests passed on one "
        "revision; it is not independent review, production qualification or "
        "release authorization.</p>"
        "<p>Catalog and profile counts are on the <a href='/index.html'>surface page</a>. To read "
        "what the obligations require, start at "
        "<a href='/views/register.html'>the obligation register</a>.</p>")
    return view_shell("Gate record and adoption",
                      "For managers and OEM executives: what is recorded, and what is still open.",
                      body, record)


def architects_view(record: dict[str, Any], rows: list[dict[str, str]],
                    clauses: dict[str, str]) -> bytes:
    """The join of the obligation register to the normative clause that states it."""
    esc = html.escape
    join = "".join(
        "<tr><td><a href='/views/register.html#"
        f"{esc(row['id'])}'><code>{esc(row['id'])}</code></a></td>"
        f"<td>{esc(clauses[row['id']])}</td>"
        f"<td>{len(EVIDENCE_TOKEN.findall(row['evidence']))}</td></tr>"
        for row in rows)
    modal_counts = {token: sum(1 for clause in clauses.values() if token in clause)
                    for token in ("MUST NOT", "MUST", "MAY")}
    modal_rows = "".join(f"<tr><td><code>{esc(token)}</code></td><td>{count}</td></tr>"
                         for token, count in modal_counts.items())
    body = (
        "<p>Section 7 of <a href='/specification/core.md'>"
        "<code>specification/core.md</code></a> states one normative clause per obligation "
        "identifier, and <a href='/specification/requirements.md'>"
        "<code>specification/requirements.md</code></a> records one evidence column per "
        "identifier. This view publishes the join, which neither file publishes: clause against "
        "identifier against the number of test functions the evidence column cites.</p>"
        "<table><thead><tr><th>identifier</th><th>normative clause</th>"
        "<th>test functions cited as evidence</th></tr></thead>"
        f"<tbody>{join}</tbody></table>"
        "<h2>Modal vocabulary in the clause register</h2>"
        "<p>Counted over the clauses above. A clause containing <code>MUST NOT</code> also "
        "contains <code>MUST</code>, so those two rows are not disjoint.</p>"
        "<table><thead><tr><th>token</th><th>clauses containing it</th></tr></thead>"
        f"<tbody>{modal_rows}</tbody></table>"
        "<p>Meeting a clause is not established by this repository's exit code. Profile "
        "composition and seam rules are stated in "
        "<a href='/specification/profiles.md'><code>specification/profiles.md</code></a> and are "
        "not restated here.</p>"
        "<p>The full evidence column is not reproduced on this page; the register carries it in "
        "full, and each identifier above links to its row.</p>")
    return view_shell("Obligation to clause join",
                      "For architects: what each obligation normatively requires, and what "
                      "evidences it.",
                      body, record)


def engineers_view(record: dict[str, Any], corpus: dict[str, Any]) -> bytes:
    """The derivation corpus and how an implementation is scored against it offline.

    The corpus arrives already read and checked: this page renders the vectors the committed
    manifest carries and scores nothing against them.
    """
    esc = html.escape
    counts = corpus["counts"]
    vectors = "".join(
        f"<tr><td><code>{esc(vector['vector'])}</code></td>"
        f"<td><a href='/conformance/{esc(vector['path'])}'>{esc(vector['outcome'])}</a></td>"
        f"<td><code>{esc(vector['reader'])}</code></td><td>{vector['octets']}</td>"
        f"<td><code>{esc(vector['sha256'])}</code></td></tr>"
        for vector in sorted(corpus["vectors"], key=lambda item: item["vector"]))
    rules = "".join(f"<li>{esc(str(rule))}</li>" for rule in corpus["normalization_rules"])
    body = (
        "<p>Everything here is offline and needs nothing from this repository but the published "
        "bytes. The corpus is "
        "<a href='/conformance/manifest.json'><code>conformance/manifest.json</code></a>, served "
        "with its own README and every vector.</p>"
        f"<p>Corpus <code>{esc(corpus['corpus'])}</code>; status "
        f"<code>{esc(corpus['status'])}</code>; <strong>{counts['total']}</strong> vectors, "
        f"<strong>{counts['accept']}</strong> accepted and <strong>{counts['refuse']}</strong> "
        "refused.</p>"
        f"<p>Digest input is {esc(corpus['digest_input'])}.</p>"
        f"<h2>Normalization rules</h2>\n<ul>{rules}</ul>"
        f"<h2>Disclaimer carried verbatim</h2>\n<p>{esc(corpus['disclaimer'])}</p>"
        f"<h2>Vectors ({counts['total']})</h2>\n"
        "<table><thead><tr><th>vector</th><th>outcome</th><th>reader</th><th>octets</th>"
        f"<th>sha256</th></tr></thead><tbody>{vectors}</tbody></table>"
        "<h2>Where the rest lives</h2>"
        "<p>The authoring checker's command surface is documented in "
        "<a href='/specification/engineering-guide.md'>"
        "<code>specification/engineering-guide.md</code></a>. Review-value validation rules are in "
        "<a href='/specification/review-values.md'>"
        "<code>specification/review-values.md</code></a>. Canonical schema identities and the "
        "SHA-256 of every published artifact are on the <a href='/index.html'>surface page</a> and "
        "are not repeated here.</p>"
        "<p>This view renders the corpus. It scores nothing and asserts that no implementation "
        "conforms to it.</p>")
    return view_shell("Checking an implementation offline",
                      "For engineers and integrators: the published derivation corpus and the "
                      "rules it pins.",
                      body, record)


def view_cell(value: Any) -> str:
    """Render one committed value, carrying a JSON null through verbatim.

    The binding catalog declares ``profile: null`` for entries that are planned and not tested.
    Rendering that as an empty cell would read as an omission the reader cannot see, so the
    committed value is shown instead of being blanked or replaced by an invented label.
    """
    return "<code>null</code>" if value is None else html.escape(str(value))


def suppliers_view(record: dict[str, Any], catalog: dict[str, Any]) -> bytes:
    """The committed binding catalog as delivered, unfiltered, each entry carrying its own state.

    ``catalog`` is the committed document as the reading layer checked it; no entry is chosen,
    relabelled or dropped here, and no row is a qualification.
    """
    rows = "".join(
        "<tr>"
        f"<td><code>{view_cell(entry['id'])}</code></td><td>{view_cell(entry['name'])}</td>"
        f"<td>{view_cell(entry['layer'])}</td><td>{view_cell(entry['state'])}</td>"
        f"<td>{view_cell(entry['evidence_basis'])}</td><td>{view_cell(entry['profile'])}</td>"
        f"<td>{view_cell(entry['qualification_state'])}</td>"
        f"<td>{view_cell(entry['scope'])}</td></tr>"
        for entry in sorted(catalog["entries"], key=lambda item: item["id"]))
    esc = html.escape
    body = (
        f"<p>Scope, carried verbatim: {esc(catalog['scope'])}</p>"
        f"<p>Every one of the <strong>{len(catalog['entries'])}</strong> committed entries is "
        "rendered below. No filtering is applied: a subset chosen by region, layer or profile "
        "would silently drop an obligation a given supplier may own, so the whole register is "
        "published and each entry carries its own state.</p>"
        "<p>A <code>null</code> profile is the value the committed entry carries, shown as "
        "recorded; it is not an omission and no label is substituted for it.</p>"
        "<h2>Binding catalog</h2>\n"
        "<table><thead><tr><th>identifier</th><th>name</th><th>layer</th><th>state</th>"
        "<th>evidence basis</th><th>profile</th><th>qualification state</th><th>scope</th>"
        f"</tr></thead><tbody>{rows}</tbody></table>"
        "<h2>What a supplier is asked to do</h2>"
        "<p>Aggregate catalog counts, including completion and the fully qualified count, are on "
        "the <a href='/index.html'>surface page</a> and are not repeated here. The qualification "
        "and review-value procedures are documented in "
        "<a href='/specification/engineering-guide.md'>"
        "<code>specification/engineering-guide.md</code></a> and "
        "<a href='/specification/review-values.md'>"
        "<code>specification/review-values.md</code></a>. An independent implementation can be "
        "scored against the corpus in <a href='/views/engineers.html'>the engineer view</a>.</p>"
        "<p>No row here implies production certification, and no row is a qualification.</p>")
    return view_shell("What a supplier is expected to deliver",
                      "For suppliers, vendors and tiers: the binding register as committed.",
                      body, record)


def suggest_view(record: dict[str, Any], baseline_file: str) -> bytes:
    """The single participation lane: a suggestion is a proposal, never an edit."""
    esc = html.escape
    body = (
        "<p>A suggestion is a proposal, not an edit. Every tracked file is pinned by SHA-256 in "
        f"<a href='/{esc(baseline_file)}'><code>{esc(baseline_file)}</code></a> and in "
        "<a href='/status.json'><code>status.json</code></a>, so changing a published file changes "
        "the inventory the freeze record pins; the record must be regenerated in the same change "
        "and the surface republished. Nothing is admitted by publishing a page, by commenting on "
        "an issue or by submitting a suggestion.</p>"
        "<h2>How to propose</h2>"
        f"<p>Open an issue at <a href='{esc(REPOSITORY_URL)}/issues'>"
        f"{esc(REPOSITORY_URL)}/issues</a>, or send a pull request against the integration branch. "
        "Use the template below so a reviewer can see which obligation, if any, the proposal "
        "touches.</p>"
        "<h2>Intake template</h2>\n"
        "<pre>role: OEM | supplier | vendor | engineer | architect | manager\n"
        "obligation: OAIF2-NNN, or 'new obligation proposed'\n"
        "proposal: what should change, stated as one obligation\n"
        "rationale: the use case that requires it\n"
        "evidence offered: what you can measure, and on what target\n"
        "impact: which published files, schemas or gates this would touch</pre>"
        "<h2>What happens to a suggestion</h2>"
        "<p>It enters the governance queue. A suggestion changes no gate: an obligation is not admitted "
        "because it was proposed, a page on this site is not a route to admission, and nothing here is "
        "reviewed, approved or adopted by being submitted. Dated 2026-12-24: the earlier sentence asked "
        "for a decision record made outside this repository, and the owner's admission decision for this "
        "candidate is recorded inside it, in the gate record's decisions entry and the admission record it "
        "names; a later suggestion still needs its own owner decision, and release, rights, review and "
        "qualification remain open on the gate table.</p>")
    return view_shell("Proposing a change",
                      "For every reader: one lane for suggestions, whatever the role.",
                      body, record)


def role_views(record: dict[str, Any], rows: list[dict[str, str]],
               clauses: dict[str, str], published: set[str], corpus: dict[str, Any],
               catalog: dict[str, Any], counts: dict[str, int],
               provenance: tuple[str, ...]) -> dict[str, bytes]:
    """Render every role view, and refuse a link to a path the surface does not serve.

    A role view is only useful if a reader can follow it. Each internal link is resolved against
    the paths the surface actually publishes, so a renamed or unpublished target fails the build
    instead of publishing a dead reference. Every input the six pages render is passed in, so the
    whole audience layer is one call over state the derivation already attested.
    """
    views = {
        f"{VIEWS_DIR}/register.html": register_view(record, rows),
        f"{VIEWS_DIR}/managers.html": managers_view(record, counts),
        f"{VIEWS_DIR}/architects.html": architects_view(record, rows, clauses),
        f"{VIEWS_DIR}/engineers.html": engineers_view(record, corpus),
        f"{VIEWS_DIR}/suppliers.html": suppliers_view(record, catalog),
        f"{VIEWS_DIR}/suggest.html": suggest_view(record, provenance[1]),
    }
    if sorted(views) != sorted(f"{VIEWS_DIR}/{name}" for name in ROLE_VIEWS):
        fail("status", "the rendered role views are not the declared set")
    for rel, raw in sorted(views.items()):
        for target in VIEW_LINK_RX.findall(raw.decode("utf-8")):
            if not target.startswith("/"):
                continue
            path = target[1:].split("#", 1)[0].split("?", 1)[0]
            if path and path not in published:
                fail("status", f"{rel}: link to /{path}, which the surface does not serve")
    return views
