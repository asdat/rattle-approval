#!/bin/sh
# Offline test entry point: symbolic suite, then the native Rattle proof when the image has it.
set -eu
cd "$(dirname "$0")/.."
mkdir -p build
./check.sh > build/results.txt
diff -u VERIFICATION.txt build/results.txt
echo "Symbolic checks match VERIFICATION.txt"
if [ "${RATTLE_NATIVE:-1}${RATTLE_PROVE:-1}" = 11 ]; then
    ./native.sh
    echo "Native Rattle proof passed"
fi
