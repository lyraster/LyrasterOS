#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Build LyrasterOS (LYR-EX Amaryllis) locally, preferring Apple `container`,
# with clean fallback to `podman` or `docker`.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../.." && pwd)"
CONTAINERFILE="extra/amaryllis/Containerfile"

IMAGE_TAG="${IMAGE_TAG:-lyrasteros:amaryllis}"
RUNTIME="${RUNTIME:-auto}"
EXTRA_ARGS=()

usage() {
    cat <<'EOF'
Usage: build-local-amaryllis.sh [--tag <image:tag>] [--runtime <auto|container|podman|docker>] [-- <extra build args>]

Builds LyrasterOS (LYR-EX Amaryllis) from the repository root context.
EOF
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        -t|--tag)
            IMAGE_TAG="${2:?Missing value for --tag}"
            shift 2
            ;;
        -r|--runtime)
            RUNTIME="${2:?Missing value for --runtime}"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        --)
            shift
            EXTRA_ARGS+=("$@")
            break
            ;;
        *)
            EXTRA_ARGS+=("$1")
            shift
            ;;
    esac
done

detect_runtime() {
    if [ "$RUNTIME" != "auto" ]; then
        printf '%s\n' "$RUNTIME"
        return 0
    fi
    if command -v container >/dev/null 2>&1; then
        printf 'container\n'
    elif command -v podman >/dev/null 2>&1; then
        printf 'podman\n'
    elif command -v docker >/dev/null 2>&1; then
        printf 'docker\n'
    else
        echo "Error: no supported container builder found (need Apple container, podman, or docker)." >&2
        exit 1
    fi
}

CHOSEN_RUNTIME="$(detect_runtime)"
cd "${REPO_ROOT}"

echo "==> Building LyrasterOS LYR-EX Amaryllis (${IMAGE_TAG}) with ${CHOSEN_RUNTIME}"

case "$CHOSEN_RUNTIME" in
    container)
        if ! container builder status >/dev/null 2>&1; then
            echo "==> Starting Apple container builder..."
            container builder start
        fi
        if [ "${#EXTRA_ARGS[@]}" -gt 0 ]; then
            container build --tag "${IMAGE_TAG}" -f "${CONTAINERFILE}" "${EXTRA_ARGS[@]}" .
        else
            container build --tag "${IMAGE_TAG}" -f "${CONTAINERFILE}" .
        fi
        ;;
    podman)
        if [ "$(uname -s)" = "Darwin" ] && [ -z "${CONTAINER_HOST:-}" ]; then
            SOCK="$(podman machine inspect --format '{{.ConnectionInfo.PodmanSocket.Path}}' 2>/dev/null || true)"
            if [ -n "$SOCK" ]; then
                export CONTAINER_HOST="unix://${SOCK}"
            fi
        fi
        if [ "${#EXTRA_ARGS[@]}" -gt 0 ]; then
            podman build -t "${IMAGE_TAG}" -f "${CONTAINERFILE}" "${EXTRA_ARGS[@]}" .
        else
            podman build -t "${IMAGE_TAG}" -f "${CONTAINERFILE}" .
        fi
        ;;
    docker)
        if [ "${#EXTRA_ARGS[@]}" -gt 0 ]; then
            docker build -t "${IMAGE_TAG}" -f "${CONTAINERFILE}" "${EXTRA_ARGS[@]}" .
        else
            docker build -t "${IMAGE_TAG}" -f "${CONTAINERFILE}" .
        fi
        ;;
    *)
        echo "Error: unsupported runtime '${CHOSEN_RUNTIME}' (expected auto, container, podman, or docker)." >&2
        exit 2
        ;;
esac

echo "==> Built image: ${IMAGE_TAG}"
