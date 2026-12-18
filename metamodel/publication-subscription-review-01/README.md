# Publication/subscription review increment 01 — 2026-12-16

Review only (Programme D track D05). The 90 candidate requirements and 13 registered draft contracts remain unchanged. No freeze, normative admission, certification or release authorization.

This pair completes the D05 publication/subscription slice of plan §6.5 with a bounded local broker experiment: topic logs, per (subscriber, topic) subscriptions, FIFO polling, capacity-bounded undelivered entries, strictly increasing per-topic publication sequences (duplicate or regressing sequences are DUPLICATE_PUBLICATION), late subscribers seeing only future entries, and terminal subscriber close with discarded-count reporting.

Synthetic in-memory semantics only: no transport, wire protocol, broker implementation, remote delivery, retry, durable storage, exactly-once, cross-topic ordering or flow control beyond the local pending bound. Acceptance means local enqueue only. Gap G11 remains OPEN_REVIEW_REQUIRED; requirements C023/C084/C086/C087 are candidate links only.

Executed 3 broker replays (24 steps) and 3 invalid initializations in both language implementations (Python `metamodel/publication_subscription_model.py` and Node `metamodel/publication_subscription_model.mjs`); refusals verified to leave the broker unmutated. Interop-level publication/subscription exchange is exercised by `conformance/stateful-service-interop/` participants against `test-vectors/d05-interop-scenario-v1.json`. Independent external mapping review remains outstanding. Run `node metamodel/check_publication_subscription_review.mjs`.