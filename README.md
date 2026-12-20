# Rattle Approval

[![Native Rattle](https://github.com/asdat/rattle-approval/actions/workflows/native.yml/badge.svg)](https://github.com/asdat/rattle-approval/actions/workflows/native.yml)
[![Symbolic checks](https://github.com/asdat/rattle-approval/actions/workflows/check.yml/badge.svg)](https://github.com/asdat/rattle-approval/actions/workflows/check.yml)

Two reviewers approve an agent's proposed action. One spots a mistake before dispatch. Can they still stop it?

Yes. In [the Rattle decision function](approval/src/lib.rt), either designated reviewer can veto an open request, even after both have voted. Only the author can consume an approved request. A veto or successful use closes it permanently.

## Replay two requests

Use a POSIX shell and Rust 1.92.0. The offline demo prints decisions without calling any external tools.

```sh
./compile.sh
rustc --edition 2024 -C overflow-checks=yes replay.rs -o build/replay
build/replay < tests/team.txt
```

[The example](tests/team.txt) opens requests 41 and 42 for action 900. Each has its own votes. Author 10 needs approvals from reviewers 20 and 30.

| Request | Event | Decision |
| --- | --- | --- |
| 41 | Author votes for their own request | DENY |
| 41 | Reviewer 30 votes twice | VOTED, then DENY |
| 41 | Reviewer 20 votes | VOTED |
| 41 | Author tries action 901 instead | DENY |
| 42 | Author tries to reuse the votes from 41 | DENY |
| 41 | Author consumes the approved action twice | PERMIT, then DENY |
| 42 | Both vote, then reviewer 20 vetoes | VOTED, VOTED, VETOED |
| 42 | Author attempts to consume | DENY |

See the [complete trace](tests/team.expected) and [time boundaries](tests/limits.expected). The [CLI](replay.rs) reads unsigned integers after each command. A record key selects stored state. The claimed ID and action are checked independently.

```text
open  key action author reviewer_a reviewer_b start expiry
vote  key claimed_id claimed_action actor now
veto  key claimed_id claimed_action actor now
use   key claimed_id claimed_action actor now
```

## Decision protocol

Keep the first six arguments fixed for the lifetime of a request. Initialize both votes and the closure code to zero and last to the creation time. Pass the four returned state fields into the next call.

```text
step(request, action, author, reviewer_a, reviewer_b, expiry,
     a, b, closed, last, id, target, actor, now, kind)
 -> (next_a, next_b, next_closed, next_last, status)
```

All inputs are u64. The request ID and action handle must be nonzero. The author and both reviewers must have distinct nonzero IDs. Each accepted event matches both stored identifiers and satisfies last ≤ now < expiry. Multiple events may share a timestamp. Commit order decides which happens first.

| Kind | Accepted status | Effect |
| --- | --- | --- |
| 1 Vote | 1 | Set the designated reviewer's own vote once. Either order works. |
| 2 Veto | 2 | Either reviewer closes the request with reason 2. |
| 3 Use | 3 | The author consumes both approvals and closes the request with reason 3. |

Only **status 3** permits dispatch. Check the returned status, never the stored closure code. A replay after consumption returns status 0 while the stored reason stays 3. Rejected events preserve every field, including the last accepted timestamp. Invalid role configurations, malformed vote bits and unknown event kinds fail closed.

## Verification

[Native Rattle and AnTT](.github/workflows/native.yml) check the total function and 15 postconditions, including role separation, request binding, deadline, vote accounting, quorum and terminal state. To reproduce on Linux with Bazelisk available as bazel, run `RATTLE_HOME=/path/to/bootstrapped/rattle ./native.sh`.

[Z3](proof/verify.py) checks 22 negated properties over all u64 inputs. An independent transition table defines exactly which events succeed and their effects. The checker compares symbolic execution of a restricted Rattle source interpreter with checked Rust MIR of the same body after contract removal.

The history proof uses four mathematical counters for accepted votes by A and B, vetoes and uses. All start at zero. Each step preserves agreement between the counters and stored state. Each count is at most one, and vetoes plus uses never exceed one. Immediately before a successful use, both vote counts equal one and both terminal counts are zero. This induction covers arbitrary serialized histories under a fixed policy.

[GitHub Actions](.github/workflows/check.yml) also runs the following regressions and uploads MIR and SMT-LIB queries.

- [An independent event log](tests/histories.rs) checks all 248,832 five-event sequences with four actors and three commands for one fixed policy, binding and timestamp.
- [22 deliberate defects](tests/mutations.py) must each produce a counterexample.
- Two replay fixtures and a duplicate ID check exercise the CLI. See [the expected transcript](VERIFICATION.txt).

Reproduce with Python 3.12 and Rust 1.92.0.

```sh
python3 -m venv build/venv
. build/venv/bin/activate
python3 -m pip install z3-solver==4.15.4.0
./check.sh > build/results.txt
diff -u VERIFICATION.txt build/results.txt
```

## Integration boundary

The host authenticates the three identities and verifies human intent. Different numeric IDs alone cannot prove that two different people voted. Bind each action handle to an immutable tenant, tool and exact arguments. Any change to the action, reviewers or expiry requires a fresh request with empty votes. Never reuse IDs or import caller-supplied state.

Use trusted monotonic time and persist state atomically per request. Prevent rollback and commit consumption before dispatch. A concurrent veto only wins if it commits first. Use an idempotent dispatcher for recovery. The proof covers authorization, while authentication, storage, concurrency, the CLI and external execution remain outside it. Symbolic results rely on the restricted interpreters, compiler and solver.

[More Rattle projects](https://github.com/asdat/awesome-rattle) · [Apache License 2.0](LICENSE)
