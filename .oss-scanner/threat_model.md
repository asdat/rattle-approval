# Threat model: Rattle Approval

## What this project is

A single pure decision function, `step` in `approval/src/lib.rt`, that decides whether an AI agent's proposed action may be dispatched. An author (the agent or its operator) opens a request bound to one action handle. Two designated reviewers each vote once. Either reviewer can veto until the request closes. Only the author can consume a fully approved request, once, before expiry. Status 3 is the only permit.

The function is proven with native Rattle/AnTT (`approval/proofs/Lib.antt`) and with Z3 over all u64 inputs (`proof/verify.py`), including an induction over arbitrary serialized histories.

## In scope

- `approval/src/lib.rt`: the decision function and its `ensures` clauses.
- `proof/verify.py`, `proof/source.py`, `proof/mir.py`: the Z3 obligations and the two restricted interpreters. A bug that lets a wrong kernel pass (an obligation that is vacuous, an interpreter that diverges from Rust semantics, a MIR pattern that is silently skipped) is in scope.
- `compile.sh`: the contract-stripping step whose output is what Rust and the MIR check see.
- `tests/histories.rs`, `tests/mutations.py`: if they can pass while the property they claim is broken.

## Adversarial inputs

Treat every event field as attacker-chosen, within u64: `id`, `target`, `actor`, `now`, `kind`. The attacker is the author agent or one compromised reviewer, authenticated by the host as themselves.

Interesting attacks:

- Dispatch (status 3) without two distinct reviewer votes, by the wrong actor, after a veto, after expiry, or twice.
- A reviewer voting twice, voting in place of the other reviewer, or the author voting.
- Votes or consumption bound to a different request ID or action handle (vote transplant between requests).
- A veto that is rejected while the request is still open and unexpired.
- A rejected event that still mutates state (timestamp, votes, closure code).
- Malformed stored state (vote bits > 1, unknown closure codes, last > now) that is not rejected.
- Role misconfiguration (zero IDs, author equal to a reviewer, equal reviewers) that still grants.
- Integer edges: 0, 1, u64::MAX for every field.

## Out of scope

- The host: authentication of actor IDs, binding action handles to tool arguments, trusted monotonic time, atomic persistence, rollback protection, concurrency and the dispatcher. These are documented in README.md "Integration boundary".
- `replay.rs`: an offline demo that reads both trusted policy and events from a fixture. Panics or errors on malformed fixtures are not vulnerabilities.
- GitHub Actions workflows, unless a pull request from a fork can run code with write tokens or secrets.
- The Rattle compiler, AnTT, rustc and Z3 themselves (report upstream).

## Severity rubric

- **Critical**: status 3 is returned for an event the README forbids, in a reachable state from a fresh request (e.g. consumption with one vote, consumption after veto, second consumption, author self-approval). Or a proof/check bug that lets such a kernel pass all of CI.
- **High**: a veto by a designated reviewer on an open, unexpired request is rejected; votes transfer between requests or actions; a rejected event mutates state in a way that later enables a permit.
- **Medium**: a property holds only for well-formed state but malformed state is accepted without reaching a permit; an obligation is weaker than its README description without a known exploit; a mutation in `tests/mutations.py` survives.
- **Low**: documentation that misstates the protocol in a way that could lead a host to integrate it unsafely; non-security CI issues.

## Useful proof-of-concept types

- A concrete `step(...)` call (all 15 u64 inputs) with the wrong output, as a Rust snippet using `build/approval.rs` or a line sequence for `build/replay < poc.txt`.
- An event history (open + votes/vetoes/uses) for `replay.rs` whose trace violates a README table row.
- A modified `approval/src/lib.rt` that is wrong yet still passes `./check.sh` (shows a gap in the checker).
- A Z3 model printed by a new negated obligation in `proof/verify.py`.
