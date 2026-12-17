---
name: Bug Report
about: Report a defect in an OAIF specification artifact, vector, tool or test
title: "[bug] "
labels: bug
assignees: ''
---

## Description

A clear and concise description of the bug.

## Environment

- **OS**: [e.g. Ubuntu 24.04, Windows 11]
- **Python version**: [e.g. 3.12, per tests/requirements.txt]
- **Node.js version** (if relevant): [e.g. 22]
- **CMake / C / C++ toolchain** (if relevant): [e.g. CMake 3.31, GCC 14]
- **Git commit or branch**: [e.g. pre-main at abc1234]

## Steps to Reproduce

1. Provide the exact command(s), relevant configuration and the affected artifact path or vector file.
2. Observe ...

## Expected Behavior

What you expected to happen.

## Actual Behavior

What actually happened. Include the observed exit code, relevant sanitized output or logs, and the affected artifact identity (path, revision or candidate) where available. Distinguish checks that failed from checks that were not run.

## Additional Context

Any other context about the problem, including related issues.

OAIF traces changes to candidate requirements. If your report relates to a specific requirement, include the requirement ID (e.g. OAIF-REQ-C026). Do not include product internals, credentials, supplier exports, personal data or vehicle data in a public issue. Report suspected security vulnerabilities through the [private security reporting process](../../SECURITY.md).