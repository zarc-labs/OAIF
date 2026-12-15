# Combined semantic review campaign

Review only. This integration preserves the existing 13 registered OAIF
contracts and the original release gates. It consolidates PRs #85–91,
including the stacked structured type extension, without changing ZARC or
Studio authority, production pins or normative admission. The seven source
branch histories are parents of the integration commit. See
governance/semantic-review-integration.json for the selected source and
artifact pins.

The campaign composes the existing quantity, floating-point, portable
type, outcome and dependency engines; it does not duplicate them. Eleven
explicit vectors cover exact conversion, rounding, affine temperature,
inexact refusal, unavailable input, incompatible quantities, domain and
overflow. Five successful paths carry an explicit exact physical rational
and a float bit representation through a restricted canonical JSON
record; exact paths additionally compare decoded floating magnitude to
the physical rational. Inexact paths retain the original value and the
inexact flag. The example packet is not an admitted wire contract. The
test uses a local extension of the existing type catalogue, not a new
general quantity or float kind.

The runner checks actual SHA-1 Git blob identities and computes SHA-256
over the corresponding file bytes, then uses those SHA-256 digests in a
synthetic four-contract negotiation. A matching digest does not establish
external authenticity, semantic equivalence or rights clearance. Two
structural compatibility cases and three dependency negotiation cases
include digest and representation mismatch refusal. The Python test
independently compares SHA-256 with exact Git commit bytes, reproduces
canonical packet JSON and compares the Python and JavaScript outcome
consumers. This is cross-language review evidence, not independent
organizational qualification or a full second numeric implementation.

Run node conformance/check-semantic-integration.mjs from a clean Git
checkout for a revision-labelled JSON report, or run the standard unittest
discovery. The runner refuses tracked changes. The existing registered
conformance runner remains intact, and no registered coverage is claimed
for this separate experiment. Production qualification, DCO, independent
review, rights, cross-product acceptance, normative admission and release
authorization remain outstanding.
