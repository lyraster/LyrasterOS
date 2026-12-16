#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Preinstall pinned Clash Verge Rev (x86_64 + aarch64), silent by default,
# with SHA-256 verification, minimal TUN capabilities on verge-mihomo, and WebKitGTK VM fix.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=build_files/sources.env
source "${SCRIPT_DIR}/sources.env"

ARCH="$(uname -m)"
case "$ARCH" in
    x86_64)
        RPM_URL="${CLASH_VERGE_RPM_X86_64_URL}"
        RPM_SHA256="${CLASH_VERGE_RPM_X86_64_SHA256}"
        ;;
    aarch64)
        RPM_URL="${CLASH_VERGE_RPM_AARCH64_URL}"
        RPM_SHA256="${CLASH_VERGE_RPM_AARCH64_SHA256}"
        ;;
    *)
        echo "Unsupported architecture for Clash Verge Rev: ${ARCH}" >&2
        exit 1
        ;;
esac

RPM_PATH="/tmp/clash-verge.rpm"
trap 'rm -f "${RPM_PATH}"' EXIT

echo "Downloading Clash Verge Rev ${CLASH_VERGE_VERSION} (${ARCH}): ${RPM_URL}"
curl -fsSL --retry 5 --retry-all-errors --retry-delay 2 \
    -o "$RPM_PATH" "$RPM_URL"

printf '%s  %s\n' "$RPM_SHA256" "$RPM_PATH" | sha256sum -c -

dnf5 install -y "$RPM_PATH"
rm -f "$RPM_PATH"
dnf5 clean all

# Keep Clash Verge silent by default (no XDG autostart, no enabled service)
rm -f /etc/xdg/autostart/*clash* /etc/xdg/autostart/*Clash* 2>/dev/null || true

# Grant minimal network TUN capabilities directly on immutable /usr core binaries so
# bootc systems never need runtime writes to /usr for TUN mode.
MIHOMO_FOUND=0
for core_bin in /usr/bin/verge-mihomo /usr/bin/verge-mihomo-alpha; do
    if [ -f "$core_bin" ]; then
        setcap 'cap_net_admin,cap_net_bind_service+ep' "$core_bin"
        MIHOMO_FOUND=1
    fi
done

if [ "$MIHOMO_FOUND" -ne 1 ]; then
    echo "Expected verge-mihomo binary not found after Clash Verge Rev install" >&2
    exit 1
fi

# Patch Clash Verge desktop launcher to disable WebKitGTK DMABUF renderer so
# Tauri never renders a blank white window inside Parallels/QEMU Wayland VMs.
DESKTOP_PATCHED=0
while IFS= read -r -d '' desktop_file; do
    if ! grep -q 'WEBKIT_DISABLE_DMABUF_RENDERER=1' "$desktop_file"; then
        sed -i -E 's|^Exec=(.*)$|Exec=env WEBKIT_DISABLE_DMABUF_RENDERER=1 \1|' "$desktop_file"
    fi
    if grep -q '^Exec=env WEBKIT_DISABLE_DMABUF_RENDERER=1 ' "$desktop_file"; then
        DESKTOP_PATCHED=1
    fi
done < <(find /usr/share/applications -maxdepth 1 -type f -iname '*clash*verge*.desktop' -print0)

if [ "$DESKTOP_PATCHED" -ne 1 ]; then
    echo "Failed to locate and patch Clash Verge .desktop launcher" >&2
    exit 1
fi
