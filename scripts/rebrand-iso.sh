#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo "Usage: $0 <input.iso> <output.iso> [arch]" >&2
  exit 1
fi

IN_ISO="$1"
OUT_ISO="$2"
ARCH="${3:-$(uname -m)}"

read_os_release_var() {
  local key="$1"
  local fallback="$2"
  local f line val
  for f in /usr/share/lyraster/os-release /etc/os-release /usr/lib/os-release; do
    [ -r "$f" ] || continue
    line="$(grep -m1 "^${key}=" "$f" 2>/dev/null || true)"
    if [ -n "$line" ]; then
      val="${line#*=}"
      val="${val#\"}"
      val="${val%\"}"
      if [ -n "$val" ]; then
        printf '%s\n' "$val"
        return 0
      fi
    fi
  done
  printf '%s\n' "$fallback"
}

OS_VERSION="${OS_VERSION:-$(read_os_release_var VERSION "LYR-01 Arpeggio")}"
OS_VERSION_ID="${OS_VERSION_ID:-$(read_os_release_var IMAGE_VERSION "LYR-01")}"
NEW_VOLID="${NEW_VOLID:-LYRASTEROS-${OS_VERSION_ID}}"
BRAND_SVG="${BRAND_SVG:-/usr/share/lyraster/branding/brand-full.svg}"

if [ ! -f "$IN_ISO" ]; then
  echo "Error: input ISO not found: $IN_ISO" >&2
  exit 1
fi

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

# 1. Inspect existing ISO Volume ID so bootloader LABEL= references stay consistent
OLD_VOLID="$(xorriso -indev "$IN_ISO" -pvd_info 2>/dev/null | awk -F': ' '/^Volume Id/ {print $2; exit}' | sed 's/^[[:space:]]*//; s/[[:space:]]*$//')"
echo "==> Rebranding ISO (${ARCH}): '${OLD_VOLID:-unknown}' -> '${NEW_VOLID}'"

# 2. Build Anaconda product.img overlay (replaces Fedora sidebar, topbar, logo, version stamp & pwquality)
PROD="${WORK}/product"
mkdir -p "${PROD}/usr/share/anaconda/pixmaps" "${PROD}/etc/security/pwquality.conf.d"

# Relax libpwquality inside the Anaconda installer runtime (Fedora 44 removed kickstart %anaconda)
cat > "${PROD}/etc/security/pwquality.conf" <<'EOF'
minlen = 1
difok = 0
dcredit = 0
ucredit = 0
lcredit = 0
ocredit = 0
minclass = 0
maxrepeat = 0
dictcheck = 0
usercheck = 0
enforcing = 0
EOF
cp "${PROD}/etc/security/pwquality.conf" "${PROD}/etc/security/pwquality.conf.d/99-lyraster.conf"

cat > "${PROD}/.buildstamp" <<EOF
[Main]
Product=LyrasterOS
Version=${OS_VERSION}
BugURL=https://github.com/lyraster/LyrasterOS/issues
IsFinal=True
UUID=${NEW_VOLID}-${ARCH}
EOF

# Render Observatory dusk sidebar-bg.png (220x900) and topbar-bg.png (1920x64) with pure Python
python3 - "${PROD}/usr/share/anaconda/pixmaps/sidebar-bg.png" "${PROD}/usr/share/anaconda/pixmaps/topbar-bg.png" <<'PYEOF'
import math
import struct
import sys
import zlib

def write_png(path, w, h, rgb_rows):
    def chunk(tag, data):
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = bytearray()
    for row in rgb_rows:
        raw.append(0)
        raw.extend(row)
    ihdr = struct.pack("!IIBBBBB", w, h, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(data)

def clamp(v):
    return 0 if v < 0 else (255 if v > 255 else int(v))

# Sidebar: 220x900 Observatory (#0d0b15) + soft violet & warm amber glows + 1px hairline on right edge
sw, sh = 220, 900
srows = []
for y in range(sh):
    row = bytearray(sw * 3)
    ny = y / float(sh)
    for x in range(sw):
        nx = x / float(sw)
        r, g, b = 13.0, 11.0, 21.0
        # Top-right dusk violet glow
        d1 = math.hypot((nx - 0.92) * 1.1, (ny - 0.14) * 2.2)
        g1 = max(0.0, 1.0 - d1) ** 2 * 0.28
        r += (139.0 - r) * g1
        g += (92.0 - g) * g1
        b += (246.0 - b) * g1
        # Bottom-left warm amber glow
        d2 = math.hypot((nx - 0.12) * 1.2, (ny - 0.86) * 2.2)
        g2 = max(0.0, 1.0 - d2) ** 2 * 0.16
        r += (226.0 - r) * g2
        g += (168.0 - g) * g2
        b += (107.0 - b) * g2
        # Right 1px hairline
        if x == sw - 1:
            r = r * 0.84 + 214.0 * 0.16
            g = g * 0.84 + 199.0 * 0.16
            b = b * 0.84 + 245.0 * 0.16
        idx = x * 3
        row[idx] = clamp(r)
        row[idx + 1] = clamp(g)
        row[idx + 2] = clamp(b)
    srows.append(row)
write_png(sys.argv[1], sw, sh, srows)

# Topbar: 1920x64 Observatory (#0d0b15) + subtle violet dusk gradient + 1px bottom hairline
tw, th = 1920, 64
trows = []
for y in range(th):
    row = bytearray(tw * 3)
    is_bottom = (y == th - 1)
    for x in range(tw):
        nx = x / float(tw)
        r, g, b = 13.0, 11.0, 21.0
        glow = max(0.0, 1.0 - abs(nx - 0.85) * 2.5) * 0.14
        r += (139.0 - r) * glow
        g += (92.0 - g) * glow
        b += (246.0 - b) * glow
        if is_bottom:
            r = r * 0.84 + 214.0 * 0.16
            g = g * 0.84 + 199.0 * 0.16
            b = b * 0.84 + 245.0 * 0.16
        idx = x * 3
        row[idx] = clamp(r)
        row[idx + 1] = clamp(g)
        row[idx + 2] = clamp(b)
    trows.append(row)
write_png(sys.argv[2], tw, th, trows)
PYEOF

rsvg-convert -w 176 "$BRAND_SVG" -o "${PROD}/usr/share/anaconda/pixmaps/sidebar-logo.png"
cp "${PROD}/usr/share/anaconda/pixmaps/sidebar-logo.png" \
   "${PROD}/usr/share/anaconda/pixmaps/fedora_logo_darkbackground.png"

# Bundle lightweight Noto multi-script VF fonts into installer runtime so all languages
# (including Assamese, Bangla, Indic, Southeast Asian, etc.) render without missing-glyph boxes
if [ -d /usr/share/fonts/google-noto-vf ]; then
  mkdir -p "${PROD}/usr/share/fonts/lyraster-installer"
  for font_glob in \
    "NotoSansArmenian*.ttf" "NotoSansBengali*.ttf" "NotoSansDevanagari*.ttf" \
    "NotoSansGeorgian*.ttf" "NotoSansGujarati*.ttf" "NotoSansGurmukhi*.ttf" \
    "NotoSansHebrew*.ttf" "NotoSansKannada*.ttf" "NotoSansKhmer*.ttf" \
    "NotoSansMalayalam*.ttf" "NotoSansMyanmar*.ttf" "NotoSansOriya*.ttf" \
    "NotoSansSinhala*.ttf" "NotoSansTamil*.ttf" "NotoSansTelugu*.ttf" \
    "NotoSansThai*.ttf"
  do
    cp /usr/share/fonts/google-noto-vf/${font_glob} "${PROD}/usr/share/fonts/lyraster-installer/" 2>/dev/null || true
  done
fi

(
  cd "$PROD"
  find . -print0 | cpio --null -o --format=newc --quiet | gzip -9 > "${WORK}/product.img"
)

# 3. Extract and rebrand bootloader configs and ISO metadata (.treeinfo / .discinfo)
XORRISO_ARGS=(
  -indev "$IN_ISO"
  -outdev "$OUT_ISO"
  -volid "$NEW_VOLID"
  -map "${WORK}/product.img" /images/product.img
)

rebrand_iso_file() {
  local iso_path="$1"
  local local_file="${WORK}/extracted_$(echo "$iso_path" | tr '/' '_')"
  if xorriso -osirrox on -indev "$IN_ISO" -extract "$iso_path" "$local_file" >/dev/null 2>&1; then
    chmod u+w "$local_file"
    python3 - "$local_file" "$OLD_VOLID" "$NEW_VOLID" "$iso_path" "$OS_VERSION_ID" <<'PYEOF'
import re
import sys

path, old_vol, new_vol, iso_path, os_version_id = sys.argv[1:6]
with open(path, "r", encoding="utf-8", errors="replace") as f:
    text = f.read()

if old_vol:
    text = text.replace(old_vol, new_vol)
    # Also replace URL/grub-escaped spaces (\x20) if present
    text = text.replace(old_vol.replace(" ", r"\x20"), new_vol)

if iso_path.endswith("grub.cfg") or iso_path.endswith("isolinux.cfg"):
    text = re.sub(
        r"Test\s+this\s+media\s*&\s*install\s+(?:Fedora|LyrasterOS)[^\n'\"]*",
        "Verify & install LyrasterOS",
        text,
    )
    text = re.sub(
        r"Install\s+(?:Fedora|LyrasterOS)[^\n'\"]*\bin\s+basic\s+graphics\s+mode",
        "Install LyrasterOS in basic graphics mode",
        text,
    )
    text = re.sub(
        r"Install\s+(?:Fedora|LyrasterOS)(?!\s+in\s+basic\s+graphics\s+mode)[^\n'\"]*",
        "Install LyrasterOS",
        text,
    )
    text = re.sub(r"Rescue\s+a\s+(?:Fedora|LyrasterOS)[^\n'\"]*", "Rescue a LyrasterOS system", text)
    text = re.sub(r"(?:Fedora(?:\s+Linux)?|LyrasterOS)\s+[0-9]+", "LyrasterOS", text)
    text = re.sub(r"\b(CD)?LABEL=[^\s'\":]+", lambda m: f"{m.group(1) or ''}LABEL={new_vol}", text)
elif iso_path == "/.treeinfo":
    text = re.sub(r"(?m)^family\s*=.*$", "family = LyrasterOS", text)
    text = re.sub(r"(?m)^name\s*=.*$", "name = LyrasterOS", text)
    text = re.sub(r"(?m)^short\s*=.*$", "short = LyrasterOS", text)
    text = re.sub(r"(?m)^version\s*=.*$", f"version = {os_version_id}", text)
elif iso_path == "/.discinfo":
    lines = text.splitlines()
    if len(lines) >= 2:
        lines[1] = "LyrasterOS"
    text = "\n".join(lines) + "\n"
elif iso_path == "/osbuild.ks":
    # Strip legacy %anaconda blocks removed in modern Fedora pykickstart
    text = re.sub(r"(?ms)^%anaconda\b.*?^%end\s*\n?", "", text)

with open(path, "w", encoding="utf-8") as f:
    f.write(text)
PYEOF
    XORRISO_ARGS+=(-map "$local_file" "$iso_path")
  fi
}

for candidate in \
  /EFI/BOOT/grub.cfg \
  /boot/grub2/grub.cfg \
  /isolinux/isolinux.cfg \
  /.treeinfo \
  /.discinfo \
  /osbuild.ks
do
  rebrand_iso_file "$candidate"
done

XORRISO_ARGS+=(-boot_image any replay)

rm -f "$OUT_ISO"
xorriso "${XORRISO_ARGS[@]}" >/dev/null
echo "==> Rebranded ISO written to: ${OUT_ISO}"
