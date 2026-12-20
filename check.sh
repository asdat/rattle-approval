#!/bin/sh
set -eu
cd "$(dirname "$0")"
./compile.sh
rustc --edition 2024 -C overflow-checks=yes tests/histories.rs -o build/histories
build/histories
"${PYTHON:-python3}" proof/verify.py
rustc --edition 2024 -C overflow-checks=yes replay.rs -o build/replay
build/replay < tests/team.txt > build/team.out
build/replay < tests/limits.txt > build/limits.out
for name in team limits; do
    diff -u "tests/$name.expected" "build/$name.out"
    echo "$name replay passed"
done
"${PYTHON:-python3}" tests/mutations.py
if printf '%s\n' 'open 1 77 10 20 30 0 100' 'open 1 88 10 20 30 0 200' | build/replay 2>build/invalid.err; then
    echo "accepted duplicate request" >&2
    exit 1
fi
grep -q 'duplicate request ID' build/invalid.err
echo "Duplicate ID check passed"
