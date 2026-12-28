# Security

OAIF is a contract specification and offline validator. It does not process
telemetry, connect to vehicles, load native libraries, contact external
services, or provide a production runtime.

Security-relevant contract behavior includes bounded input parsing, closed
schemas, explicit trust and authority facets, deterministic canonicalization,
and refusal of unsupported declarations. These checks do not certify the
security of an external implementation.

Report suspected vulnerabilities using [GitHub private vulnerability reporting](https://github.com/zarc-labs/OAIF/security/advisories/new) when enabled. If it is unavailable, request a private contact from the maintainers through the public issue tracker without including vulnerability details. Ordinary specification questions can use the issue tracker. Do not include secrets, proprietary supplier documents or real vehicle data in public issues.
