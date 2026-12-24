# syntax=docker/dockerfile:1.7
# Offline test image for OSS Scanner. Build from the repository root:
#   docker build -f .oss-scanner/Dockerfile -t oss-rattle-approval .
#   docker run --rm --network none oss-rattle-approval
#
# The native Rattle proof needs the pinned compiler (Linux x86-64 with AVX2).
# Supply it in one of three ways, in this order of preference:
#   1. --build-context rattle-compiler=<dir containing an executable named rattle>
#   2. --build-arg RATTLE_BINARY_URL=https://...  (raw executable)
#   3. --build-arg RATTLE_BOOTSTRAP=1             (full bootstrap: hours, ~32 GiB RAM)
# Every path must match RATTLE_SHA256, the digest pinned by asdat/setup-rattle v1.1.0.
# Without a compiler, build with --build-arg RATTLE_NATIVE=0 to get the symbolic suite only.
# The native proof of the Rattle standard library needs several GiB of RAM; on small
# Docker VMs pass --build-arg BAZEL_JOBS=1 to run one proof action at a time, or
# --build-arg RATTLE_PROVE=0 to install the toolchain but skip the native proof
# (at build time and in run-tests.sh). The default runs everything.

FROM scratch AS rattle-compiler

FROM --platform=linux/amd64 ubuntu:24.04
ARG RATTLE_REV=3237c1496bb7566637d2bacf51c67d8c984d4e56
ARG RATTLE_SHA256=f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0
ARG RATTLE_BINARY_URL=
ARG RATTLE_BOOTSTRAP=0
ARG RATTLE_NATIVE=1
ARG BAZEL_JOBS=
ARG RATTLE_PROVE=1
ARG BAZEL_VERSION=9.3.1
ARG BAZEL_SHA256=7f775b54bbec487efaf0f49ccda1d2ed02cd34f582edfdd6aeeec76e39ef585c
ARG RUSTUP_SHA256=20a06e644b0d9bd2fbdbfd52d42540bdde820ea7df86e92e533c073da0cdd43c
ARG RUST_VERSION=1.92.0
ARG Z3_WHEEL_SHA256=7e103a6f203f505b8b8b8e5c931cc407c95b61556512d4921c1ddc0b3f41b08e

ENV DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      bash build-essential ca-certificates curl diffutils git python3 python3-venv unzip zip \
 && rm -rf /var/lib/apt/lists/*

RUN curl --fail --silent --show-error --location --proto '=https' \
      -o /usr/local/bin/bazel \
      "https://github.com/bazelbuild/bazel/releases/download/${BAZEL_VERSION}/bazel-${BAZEL_VERSION}-linux-x86_64" \
 && echo "${BAZEL_SHA256}  /usr/local/bin/bazel" | sha256sum -c - \
 && chmod 755 /usr/local/bin/bazel

RUN useradd --create-home --shell /bin/bash scanner
USER scanner
WORKDIR /home/scanner
ENV PATH=/home/scanner/.cargo/bin:/home/scanner/venv/bin:$PATH \
    RUSTUP_TOOLCHAIN=${RUST_VERSION} \
    RATTLE_HOME=/home/scanner/rattle-src/rattle

RUN curl --fail --silent --show-error --location --proto '=https' -o rustup-init \
      https://static.rust-lang.org/rustup/archive/1.28.2/x86_64-unknown-linux-gnu/rustup-init \
 && echo "${RUSTUP_SHA256}  rustup-init" | sha256sum -c - \
 && chmod +x rustup-init \
 && ./rustup-init -y --profile minimal --default-toolchain "${RUST_VERSION}" --no-modify-path \
 && rm rustup-init \
 && rustup target add x86_64-unknown-linux-musl

RUN python3 -m venv venv \
 && printf 'z3-solver==4.15.4.0 --hash=sha256:%s\n' "${Z3_WHEEL_SHA256}" > z3.txt \
 && pip install --no-cache-dir --only-binary=:all: --require-hashes -r z3.txt \
 && rm z3.txt

# Pinned Rattle sources and standard library, same revision as asdat/setup-rattle.
RUN git init -q rattle-src \
 && git -C rattle-src fetch --quiet --depth=1 https://github.com/anthropics/rattle.git "${RATTLE_REV}" \
 && git -C rattle-src checkout --quiet --detach FETCH_HEAD \
 && test "$(git -C rattle-src rev-parse HEAD)" = "${RATTLE_REV}"

RUN --mount=type=bind,from=rattle-compiler,target=/mnt/compiler \
    set -eu; \
    if [ "${RATTLE_NATIVE}" != 1 ]; then echo "Skipping the native Rattle compiler"; exit 0; fi; \
    out="${RATTLE_HOME}/build/rattle"; mkdir -p "${RATTLE_HOME}/build"; \
    if [ -f /mnt/compiler/rattle ]; then \
      cp /mnt/compiler/rattle "$out"; \
    elif [ -n "${RATTLE_BINARY_URL}" ]; then \
      curl --fail --silent --show-error --location --proto '=https' --proto-redir '=https' -o "$out" "${RATTLE_BINARY_URL}"; \
    elif [ "${RATTLE_BOOTSTRAP}" = 1 ]; then \
      (cd "${RATTLE_HOME}" && ./bootstrap.sh); \
    else \
      echo "No Rattle compiler supplied. See the header of .oss-scanner/Dockerfile." >&2; exit 1; \
    fi; \
    echo "${RATTLE_SHA256}  $out" | sha256sum -c -; \
    chmod 755 "$out"; \
    if [ -n "${BAZEL_JOBS}" ]; then printf 'build --jobs=%s\n' "${BAZEL_JOBS}" >> "${RATTLE_HOME}/user.bazelrc"; fi

COPY --chown=scanner:scanner . /home/scanner/src
WORKDIR /home/scanner/src

# Warm every cache once so tests run with --network none.
RUN mkdir -p build \
 && ./check.sh > build/results.txt \
 && diff -u VERIFICATION.txt build/results.txt \
 && if [ "${RATTLE_NATIVE}${RATTLE_PROVE}" = 11 ]; then ./native.sh; fi

ENV RATTLE_NATIVE=${RATTLE_NATIVE} RATTLE_PROVE=${RATTLE_PROVE}
CMD ["sh", ".oss-scanner/run-tests.sh"]
