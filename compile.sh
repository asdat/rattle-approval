#!/bin/sh
set -eu
mkdir -p build
sed '/^#\[total\]$/d; /^    ensures .*}$/d' approval/src/lib.rt > build/approval.rs
rustc --edition 2024 --crate-type lib -C overflow-checks=yes --emit mir build/approval.rs -o build/approval.mir
