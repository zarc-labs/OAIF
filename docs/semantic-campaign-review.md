# Supplemental semantic review campaign

This review-only campaign runs the existing 20 supplemental semantic and metamodel
unittest suites. The registered draft profile runner remains unchanged and is the
source of registered profile-level review evidence. Supplemental success is not
normative admission, independent qualification, a product execution result, or
an approval to redistribute any artifact.

From a clean tracked OAIF Git checkout with the full required history, install
the verification dependencies as described in the README and run:

```sh
python -m conformance.run_semantic_review --output semantic-review-report.json
```

The runner uses an isolated detached Git worktree to reproduce the exact commit
and historical source pins. It records the complete tracked Git blob inventory,
the exact test suite paths and identities, individual actual execution results,
and nonempty test counts. It refuses dirty tracked source or incomplete suite
inventory. The standalone review workflow includes the resulting report in its
existing review-only artifact. The report is not a trusted signature or proof
of implementation independence. Additional release qualification and all legal,
independent, consumer and publication gates remain unchanged.
