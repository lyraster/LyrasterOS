#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Preinstall Clash Verge Rev (x86_64 + aarch64), silent by default,
# with bootc-ready TUN capabilities on verge-mihomo and WebKitGTK VM fix.
set -euo pipefail

ARCH="$(uname -m)"
case "$ARCH" in
    x86_64|aarch64) ;;
    *)
        echo "Unsupported architecture for Clash Verge Rev: ${ARCH}" >&2
        exit 1
        ;;
esac

REPO="clash-verge-rev/clash-verge-rev"
RPM_PATH="/tmp/clash-verge.rpm"
trap 'rm -f "${RPM_PATH}"' EXIT

resolve_rpm_url() {
    local api_json=""
    local url=""

    # Primary: GitHub Releases API
    if api_json="$(curl -fsSL --retry 5 --retry-all-errors --retry-delay 2 \
        -H "Accept: application/vnd.github+json" \
        -H "User-Agent: LyrasterOS-Builder" \
        "https://api.github.com/repos/${REPO}/releases/latest" 2>/dev/null)"; then
        url="$(printf '%s' "$api_json" | jq -r --arg arch "$ARCH" '
            .assets[]?
            | select(.name | endswith("." + $arch + ".rpm"))
            | .browser_download_url
        ' | head -n 1)"
        if [ -n "$url" ] && [ "$url" != "null" ]; then
            printf '%s\n' "$url"
            return 0
        fi
    fi

    # Fallback: resolve latest tag via GitHub web redirect (avoids API rate limits)
    local effective_url tag ver
    effective_url="$(curl -fsSLI --retry 5 --retry-all-errors --retry-delay 2 \
        -o /dev/null -w '%{url_effective}' \
        "https://github.com/${REPO}/releases/latest")"
    tag="${effective_url##*/}"
    ver="${tag#v}"
    if [ -n "$tag" ] && [ -n "$ver" ] && [ "$tag" != "latest" ]; then
        printf 'https://github.com/%s/releases/download/%s/Clash.Verge-%s-1.%s.rpm\n' \
            "$REPO" "$tag" "$ver" "$ARCH"
        return 0
    fi

    return 1
}

RPM_URL="$(resolve_rpm_url)"
if [ -z "$RPM_URL" ]; then
    echo "Failed to resolve latest Clash Verge Rev RPM URL for ${ARCH}" >&2
    exit 1
fi

echo "Downloading Clash Verge Rev (${ARCH}): ${RPM_URL}"
curl -fsSL --retry 5 --retry-all-errors --retry-delay 2 \
    -o "$RPM_PATH" "$RPM_URL"

dnf5 install -y "$RPM_PATH"
rm -f "$RPM_PATH"
dnf5 clean all

# Keep Clash Verge silent by default (no XDG autostart, no enabled service)
rm -f /etc/xdg/autostart/*clash* /etc/xdg/autostart/*Clash* 2>/dev/null || true

# Grant TUN capabilities directly on immutable /usr core binaries so bootc systems
# never need runtime writes to /usr for TUN mode.
MIHOMO_FOUND=0
for core_bin in /usr/bin/verge-mihomo /usr/bin/verge-mihomo-alpha; do
    if [ -f "$core_bin" ]; then
        setcap 'cap_net_admin,cap_net_bind_service,cap_dac_override+ep' "$core_bin"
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

# Refresh hicolor icon cache after installing Clash Verge icons
gtk-update-icon-cache -f /usr/share/icons/hicolor || true
gtk4-update-icon-cache -f /usr/share/icons/hicolor || true
