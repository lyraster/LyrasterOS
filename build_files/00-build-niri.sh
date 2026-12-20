#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# 3-step cacheable builder for patched Niri v26.04 (compositor-native 3D Arcade & Cascade).
# Usage: 00-build-niri.sh [deps|prepare|build|all]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_ROOT="/build"
SRC_DIR="${BUILD_ROOT}/niri-src"

setup_cargo_env() {
    export HOME="${BUILD_ROOT}/home"
    export CARGO_HOME="${BUILD_ROOT}/cargo-home"
    export CARGO_TARGET_DIR="${BUILD_ROOT}/target"
    mkdir -p "${HOME}" "${CARGO_HOME}" "${CARGO_TARGET_DIR}" /out
}

load_sources() {
    # shellcheck source=build_files/sources.env
    source "${SCRIPT_DIR}/sources.env"
}

cmd_deps() {
    dnf5 -y install \
        cargo \
        rust \
        gcc \
        gcc-c++ \
        clang \
        pkgconf-pkg-config \
        binutils \
        patch \
        curl \
        tar \
        systemd-devel \
        mesa-libgbm-devel \
        libxkbcommon-devel \
        wayland-devel \
        libinput-devel \
        dbus-devel \
        libseat-devel \
        libdisplay-info-devel \
        pipewire-devel \
        pango-devel \
        cairo-gobject-devel \
        mesa-libEGL
    dnf5 clean all
}

cmd_prepare() {
    load_sources
    setup_cargo_env

    local tarball="${BUILD_ROOT}/niri-${NIRI_VERSION}.tar.gz"
    echo "==> Downloading upstream niri ${NIRI_VERSION}: ${NIRI_TARBALL_URL}"
    curl -fsSL --retry 5 --retry-all-errors --retry-delay 2 \
        -o "${tarball}" "${NIRI_TARBALL_URL}"

    printf '%s  %s\n' "${NIRI_TARBALL_SHA256}" "${tarball}" | sha256sum -c -

    rm -rf "${SRC_DIR}"
    mkdir -p "${SRC_DIR}"
    tar -xzf "${tarball}" --strip-components=1 -C "${SRC_DIR}"
    rm -f "${tarball}"

    echo "==> Pre-compiling upstream niri ${NIRI_VERSION} dependency graph into ${CARGO_TARGET_DIR}"
    cd "${SRC_DIR}"
    export NIRI_BUILD_COMMIT="${NIRI_VERSION}-lyraster"
    cargo build --release --locked
}

cmd_build() {
    load_sources
    setup_cargo_env

    if [ ! -d "${SRC_DIR}" ]; then
        echo "Error: ${SRC_DIR} missing; run '00-build-niri.sh prepare' first." >&2
        exit 1
    fi

    cd "${SRC_DIR}"
    shopt -s nullglob
    for patch_file in /tmp/patches/niri/*.patch; do
        echo "==> Applying patch $(basename "${patch_file}")"
        patch -p1 --batch --forward < "${patch_file}"
    done

    echo "==> Incremental release build of patched niri (${NIRI_VERSION}-lyraster)"
    export NIRI_BUILD_COMMIT="${NIRI_VERSION}-lyraster"
    cargo build --release --locked

    install -Dm755 "${CARGO_TARGET_DIR}/release/niri" /out/niri
    strip --strip-debug /out/niri
    ls -lh /out/niri
    /out/niri --version
}

case "${1:-all}" in
    deps)    cmd_deps ;;
    prepare) cmd_prepare ;;
    build)   cmd_build ;;
    all)     cmd_deps; cmd_prepare; cmd_build ;;
    *)
        echo "Usage: $0 [deps|prepare|build|all]" >&2
        exit 2
        ;;
esac
