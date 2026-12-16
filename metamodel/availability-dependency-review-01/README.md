# Availability/dependency composition review increment 01 — 2026-12-16

Review only (Programme D track D05). The 90 candidate requirements and 13 registered draft contracts remain unchanged. No freeze, normative admission, certification or release authorization.

This pair completes the D05 availability and dependency slice of plan §6.5: declared mandatory dependencies, intrinsic availability flags, recursive effective availability with cycle detection (including self-dependency), and governed invoke outcomes distinguishing UNKNOWN_SERVICE, DUPLICATE_REQUEST, DEADLINE_EXCEEDED (inclusive logical deadline), UNAVAILABLE, DEPENDENCY_MISSING, DEPENDENCY_UNAVAILABLE and CYCLIC_DEPENDENCY, with the deepest distinct cause propagating transitively.

Synthetic in-memory semantics only: no resource admission, scheduling, health monitoring, measured availability, automatic recovery, restart or dependency-failure policy. Logical integer request times only; no physical clock or qualification claim. Gap G11 remains OPEN_REVIEW_REQUIRED; requirements C019/C020/C075/C088 are candidate links only.

Executed 2 graph replays (22 steps) in both language implementations (Python `metamodel/availability_dependency_model.py` and Node `metamodel/availability_dependency_model.mjs`); refusals verified to leave the graph unmutated. Track-level vectors: `test-vectors/d05-dependency-unavailability-v1.json`. Independent external mapping review remains outstanding. Run `node metamodel/check_availability_dependency_review.mjs`.