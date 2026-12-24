# Patch guidelines

- Keep fixes narrow. Change the decision function in `approval/src/lib.rt` only as much as the fix needs, and keep the README protocol table accurate.
- Every fix adds a regression that fails before the patch:
  - a new or tightened `ensures` clause in `approval/src/lib.rt` and the matching Z3 obligation in `proof/verify.py`, and
  - a deliberate defect in `tests/mutations.py` that reintroduces the bug and must produce a counterexample, or a fixture line in `tests/*.txt` with its `.expected` output.
- If the transcript changes, regenerate `VERIFICATION.txt` from `./check.sh` output and review the diff.
- Do not add dependencies. The toolchain is pinned: Rust 1.92.0, Python 3.12 with z3-solver 4.15.4.0, Rattle at revision 3237c1496bb7566637d2bacf51c67d8c984d4e56, Bazel 9.3.1.

## Commands

```sh
# Symbolic suite (what CI runs on every push and pull request)
mkdir -p build && ./check.sh > build/results.txt && diff -u VERIFICATION.txt build/results.txt

# Native Rattle + AnTT proof (needs RATTLE_HOME with build/rattle and bazel)
./native.sh

# Both, fully offline, inside the scanner image
docker run --rm --network none oss-rattle-approval
```

Formatting: `rustfmt --edition 2024 replay.rs tests/*.rs` for Rust files. Python follows the existing style (4 spaces, no formatter configured). Rattle sources keep the existing layout; `compile.sh` strips `#[total]` and single-line `ensures ... }` clauses, so keep each `ensures` on one line.
