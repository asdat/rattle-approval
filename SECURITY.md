# Security policy

## Supported versions

Only the latest commit on `main` is supported. There are no tagged releases yet. Fixes land on `main` and are not backported.

## Reporting a vulnerability

Report privately through GitHub: https://github.com/asdat/rattle-approval/security/advisories/new

Please do not open a public issue for a suspected vulnerability. Include:

- the commit you tested,
- the exact `step` inputs (all u64 fields) or the event sequence that breaks a documented guarantee,
- which guarantee in README.md or a `ensures` clause in [approval/src/lib.rt](approval/src/lib.rt) it violates,
- whether `./check.sh` and `./native.sh` still pass with your reproducer added.

## What to expect

- Acknowledgement within 7 days.
- An assessment against [.oss-scanner/threat_model.md](.oss-scanner/threat_model.md) within 14 days.
- For confirmed issues: a fix with a regression test (a fixture line, a history case or a new Z3 obligation) and a GitHub security advisory crediting you unless you ask otherwise.

The decision function is the security boundary. Authentication, storage, concurrency, the replay CLI and tool execution are host responsibilities described in README.md ("Integration boundary" / "Host responsibilities"). Reports about those are welcome as documentation issues, but they are not vulnerabilities in this repository.
