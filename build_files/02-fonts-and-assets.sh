#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=build_files/sources.env
source "${SCRIPT_DIR}/sources.env"

# Download pinned offline Google Fonts matching lyraster.com typography with SHA-256 verification
mkdir -p /usr/share/fonts/lyraster
curl -fsSL --retry 5 --retry-all-errors --retry-delay 2 \
    "${CORMORANT_REG_URL}" \
    -o "/usr/share/fonts/lyraster/CormorantGaramond[wght].ttf"
curl -fsSL --retry 5 --retry-all-errors --retry-delay 2 \
    "${CORMORANT_ITALIC_URL}" \
    -o "/usr/share/fonts/lyraster/CormorantGaramond-Italic[wght].ttf"
curl -fsSL --retry 5 --retry-all-errors --retry-delay 2 \
    "${DMSANS_URL}" \
    -o "/usr/share/fonts/lyraster/DMSans[opsz,wght].ttf"

sha256sum -c - <<EOF
${CORMORANT_REG_SHA256}  /usr/share/fonts/lyraster/CormorantGaramond[wght].ttf
${CORMORANT_ITALIC_SHA256}  /usr/share/fonts/lyraster/CormorantGaramond-Italic[wght].ttf
${DMSANS_SHA256}  /usr/share/fonts/lyraster/DMSans[opsz,wght].ttf
EOF

fc-cache -fv

# Render Plymouth PNG assets from canonical brand SVGs (single monogram + wordmark-only + LUKS lock prompt)
mkdir -p /usr/share/plymouth/themes/lyraster
rsvg-convert -w 96 -h 96 \
    /usr/share/lyraster/branding/monogram.svg \
    -o /usr/share/plymouth/themes/lyraster/monogram.png
rsvg-convert -w 220 \
    /usr/share/lyraster/branding/wordmark.svg \
    -o /usr/share/plymouth/themes/lyraster/wordmark.png

# Pre-render minimalist LUKS disk-unlock prompt box + padlock icon (no Pango required in initramfs)
rsvg-convert -w 320 -h 56 /dev/stdin \
    -o /usr/share/plymouth/themes/lyraster/lock-prompt.png <<'SVGEOF'
<svg xmlns="http://www.w3.org/2000/svg" width="320" height="56" viewBox="0 0 320 56">
  <rect x="1" y="1" width="318" height="54" rx="12" ry="12" fill="#141121" stroke="#a78bfa" stroke-opacity="0.55" stroke-width="1.5"/>
  <g transform="translate(18, 17)" fill="none" stroke="#c4b5fd" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
    <rect x="3" y="10" width="14" height="10" rx="2"/>
    <path d="M6 10V7a4 4 0 0 1 8 0v3"/>
    <circle cx="10" cy="15" r="1" fill="#e2a86b" stroke="none"/>
  </g>
</svg>
SVGEOF

# Synthesize gentle 1.5s D minor 9 / Lyra startup arpeggio chime (44.1 kHz, 16-bit mono)
mkdir -p /usr/share/lyraster/audio
python3 - << 'PYEOF'
import math
import struct
import wave

SAMPLE_RATE = 44100
DURATION = 1.5
NUM_SAMPLES = int(SAMPLE_RATE * DURATION)

# D4, A4, E5, F5, A5 (D minor 9 / Lyra voicing)
NOTES = [
    (0.00, 293.66),
    (0.14, 440.00),
    (0.28, 659.25),
    (0.42, 698.46),
    (0.56, 880.00),
]

buf = [0.0] * NUM_SAMPLES
for i in range(NUM_SAMPLES):
    t = i / SAMPLE_RATE
    val = 0.0
    for onset, freq in NOTES:
        if t < onset:
            continue
        dt = t - onset
        attack = 1.0 - math.exp(-dt / 0.015)
        decay = math.exp(-dt / 0.42)
        env = attack * decay
        tone = math.sin(2.0 * math.pi * freq * dt) + 0.22 * math.sin(2.0 * math.pi * (2.0 * freq) * dt)
        val += env * tone

    # Smooth tail fade-out over the last 150 ms to avoid end-of-file click
    remaining = DURATION - t
    if remaining < 0.15:
        val *= max(0.0, remaining / 0.15)

    buf[i] = val

peak = max(abs(x) for x in buf) or 1.0
scale = (0.75 * 32767.0) / peak

with wave.open("/usr/share/lyraster/audio/arpeggio.wav", "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(SAMPLE_RATE)
    pcm = bytearray()
    for x in buf:
        sample = max(-32767, min(32767, int(round(x * scale))))
        pcm.extend(struct.pack("<h", sample))
    wf.writeframes(bytes(pcm))
PYEOF

# Wire Noctalia dark/light wallpaper directory symlinks
mkdir -p /usr/share/lyraster/wallpapers/dark /usr/share/lyraster/wallpapers/light
ln -sfn ../observatory.png /usr/share/lyraster/wallpapers/dark/observatory.png
ln -sfn ../conservatory.png /usr/share/lyraster/wallpapers/light/conservatory.png
