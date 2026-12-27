# Security

OAIF is a contract specification and offline validator. It does not process
telemetry, connect to vehicles, load native libraries, contact external
services, or provide a production runtime.

Security-relevant contract behavior includes bounded input parsing, closed
schemas, explicit trust and authority facets, deterministic canonicalization,
and refusal of unsupported declarations. These checks do not certify the
security of an external implementation.

Report specification or validator issues through the repository’s supported
security contact. Do not include secrets, proprietary supplier documents, or
real vehicle data in an issue.
