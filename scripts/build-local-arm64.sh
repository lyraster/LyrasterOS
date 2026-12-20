#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE_REF="${IMAGE_REF:-localhost/lyrasteros:lyr-01}"
NIRI_BUILDER_REF="${NIRI_BUILDER_REF:-localhost/lyrasteros-niri-builder:lyr-01}"
BIB_IMAGE="${BIB_IMAGE:-ghcr.io/osbuild/bootc-image-builder:latest}"
ISO_NAME="LyrasterOS-LYR-01-Arpeggio-aarch64.iso"
QCOW2_NAME="LyrasterOS-LYR-01-Arpeggio-aarch64.qcow2"

usage() {
  cat <<'EOF'
Usage: ./scripts/build-local-arm64.sh <command>

Commands:
  setup   Initialize & start a rootful arm64 Podman Linux VM on macOS (one-time)
  niri    Fast incremental build of patched arm64 niri binary (~25s on cache hit)
  image   Build arm64 bootc OCI image locally and run `bootc container lint`
  iso     Build local arm64 UEFI installer ISO into dist/ (for Parallels Desktop)
  qcow2   Build local arm64 QCOW2 disk image into dist/
  all     Run `image` followed by `iso`
EOF
}

require_podman() {
  if ! command -v podman >/dev/null 2>&1; then
    echo "Error: podman is not installed. Run: brew install podman" >&2
    exit 1
  fi
}

resolve_container_host() {
  if [ -z "${CONTAINER_HOST:-}" ] && ! podman info >/dev/null 2>&1; then
    local sock
    sock="$(podman machine inspect --format '{{.ConnectionInfo.PodmanSocket.Path}}' 2>/dev/null || true)"
    if [ -n "$sock" ] && [ -S "$sock" ]; then
      export CONTAINER_HOST="unix://${sock}"
    fi
  fi
}

ensure_rootful() {
  require_podman
  resolve_container_host
  if ! podman info >/dev/null 2>&1; then
    echo "Podman machine is not running. Starting..."
    podman machine start
    resolve_container_host
  fi
  local rootless
  rootless="$(podman info --format '{{.Host.Security.Rootless}}' 2>/dev/null || echo true)"
  if [ "$rootless" = "true" ]; then
    echo "Error: Podman machine must be rootful for bootc-image-builder." >&2
    echo "Run:" >&2
    echo "  podman machine stop && podman machine set --rootful && podman machine start" >&2
    exit 1
  fi
}

cmd_setup() {
  require_podman
  if ! podman machine inspect >/dev/null 2>&1; then
    podman machine init --rootful --cpus 4 --memory 6144 --disk-size 60
  else
    podman machine stop >/dev/null 2>&1 || true
    podman machine set --rootful --cpus 4 --memory 6144 --disk-size 60
  fi
  podman machine start
  resolve_container_host
  podman info --format 'Podman ready (rootless={{.Host.Security.Rootless}}, arch={{.Host.Arch}})'
}

cmd_niri() {
  local out_path="${1:-${ROOT_DIR}/dist/niri-aarch64}"
  ensure_rootful
  cd "$ROOT_DIR"
  mkdir -p "$(dirname "$out_path")"

  echo "==> Building incremental arm64 niri-builder target: ${NIRI_BUILDER_REF}"
  podman build \
    --platform linux/arm64 \
    --target niri-builder \
    --tag "${NIRI_BUILDER_REF}" \
    -f Containerfile \
    .

  local cid
  cid="$(podman create --platform linux/arm64 "${NIRI_BUILDER_REF}" /bin/true)"
  trap 'podman rm -f "${cid}" >/dev/null 2>&1 || true' RETURN
  podman cp "${cid}:/out/niri" "${out_path}"
  chmod +x "${out_path}"
  echo "==> Extracted patched arm64 niri binary: ${out_path}"
  ls -lh "${out_path}"
  shasum -a 256 "${out_path}"
}

cmd_image() {
  ensure_rootful
  cd "$ROOT_DIR"
  echo "==> Building local arm64 OCI image: ${IMAGE_REF}"
  podman build \
    --platform linux/arm64 \
    --tag "${IMAGE_REF}" \
    -f Containerfile \
    .

  echo "==> Running bootc container lint"
  podman run --rm --platform linux/arm64 "${IMAGE_REF}" bootc container lint
}

run_bib() {
  local disk_type="$1"
  local bib_config="$2"
  ensure_rootful
  cd "$ROOT_DIR"

  if ! podman image exists "${IMAGE_REF}"; then
    echo "Local image ${IMAGE_REF} not found; building it first..."
    cmd_image
  fi

  rm -rf "${ROOT_DIR}/output/${disk_type}"
  mkdir -p "${ROOT_DIR}/output/${disk_type}" "${ROOT_DIR}/dist"

  echo "==> Running bootc-image-builder (${disk_type}) locally on arm64"
  podman run --rm --privileged \
    --platform linux/arm64 \
    --security-opt label=type:unconfined_t \
    -v /var/lib/containers/storage:/var/lib/containers/storage \
    -v "${ROOT_DIR}/bib:/bib:ro" \
    -v "${ROOT_DIR}/output/${disk_type}:/output" \
    "${BIB_IMAGE}" \
    --type "${disk_type}" \
    --local \
    --rootfs xfs \
    --config "/bib/${bib_config}" \
    "${IMAGE_REF}"
}

cmd_iso() {
  run_bib "anaconda-iso" "iso.toml"
  echo "==> Rebranding ISO (removing upstream Fedora metadata & sidebar)"
  podman run --rm \
    --platform linux/arm64 \
    -v "${ROOT_DIR}/scripts:/scripts:ro" \
    -v "${ROOT_DIR}/output/anaconda-iso:/in:ro" \
    -v "${ROOT_DIR}/dist:/dist" \
    "${IMAGE_REF}" \
    bash /scripts/rebrand-iso.sh /in/bootiso/install.iso "/dist/${ISO_NAME}" aarch64
  echo "==> Local ARM64 ISO ready: ${ROOT_DIR}/dist/${ISO_NAME}"
  ls -lh "${ROOT_DIR}/dist/${ISO_NAME}"
}

cmd_qcow2() {
  run_bib "qcow2" "vm.toml"
  mv -f "${ROOT_DIR}/output/qcow2/disk.qcow2" "${ROOT_DIR}/dist/${QCOW2_NAME}"
  echo "==> Local ARM64 QCOW2 ready: ${ROOT_DIR}/dist/${QCOW2_NAME}"
  ls -lh "${ROOT_DIR}/dist/${QCOW2_NAME}"
}

case "${1:-}" in
  setup) cmd_setup ;;
  niri)  cmd_niri "${2:-}" ;;
  image) cmd_image ;;
  iso)   cmd_iso ;;
  qcow2) cmd_qcow2 ;;
  all)   cmd_image; cmd_iso ;;
  *)     usage; exit 1 ;;
esac
