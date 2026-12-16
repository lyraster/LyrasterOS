#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate original 4K lossless PNG wallpapers for LyrasterOS (Observatory & Conservatory).

Renders the "Observatory Arc" motif:
- observatory.png: deep obsidian purple-black cosmic canvas with luminous violet/amber glass arc and delicate starlight
- conservatory.png: frosted lavender-purple daylight glass refraction dome with pearlescent violet/amber rim
"""

from __future__ import annotations

import argparse
import math
import random
import struct
import sys
import zlib
from pathlib import Path

try:
    import numpy as np
    from PIL import Image

    HAS_FAST_DEPS = True
except ImportError:
    HAS_FAST_DEPS = False


# Arc geometry constants (normalized aspect-corrected space)
CX1, CY1, R1 = -0.62, 2.28, 2.52
CX2, CY2, R2 = 0.95, -2.35, 2.58


def _hex_tuple(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return (float(int(h[0:2], 16)), float(int(h[2:4], 16)), float(int(h[4:6], 16)))


def _clamp01(v: float) -> float:
    if v <= 0.0:
        return 0.0
    if v >= 1.0:
        return 1.0
    return v


def _smoothstep_scalar(edge0: float, edge1: float, x: float) -> float:
    t = _clamp01((x - edge0) / (edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


def _clamp_u8(val: float) -> int:
    if val <= 0.0:
        return 0
    if val >= 255.0:
        return 255
    return int(round(val))


def _mix_rgb(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    t: float,
) -> tuple[float, float, float]:
    omt = 1.0 - t
    return (a[0] * omt + b[0] * t, a[1] * omt + b[1] * t, a[2] * omt + b[2] * t)


def _add_rgb(
    a: tuple[float, float, float],
    b: tuple[float, float, float],
    w: float,
) -> tuple[float, float, float]:
    return (a[0] + b[0] * w, a[1] + b[1] * w, a[2] + b[2] * w)


def _star_count_for_dims(width: int, height: int) -> int:
    area_ratio = (width * height) / (1920.0 * 1080.0)
    if area_ratio >= 1.0:
        return 110
    return max(6, int(round(110.0 * area_ratio)))


def _write_png_stdlib(path: Path, width: int, height: int, rgb_bytes: bytearray) -> None:
    """Write a 24-bit RGB lossless PNG using only Python stdlib."""

    def chunk(chunk_type: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)

    stride = width * 3
    raw = bytearray((stride + 1) * height)
    for row in range(height):
        src_off = row * stride
        dst_off = row * (stride + 1)
        raw[dst_off] = 0
        raw[dst_off + 1 : dst_off + 1 + stride] = rgb_bytes[src_off : src_off + stride]

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    compressed = zlib.compress(bytes(raw), level=6)

    png_data = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", compressed)
        + chunk(b"IEND", b"")
    )
    path.write_bytes(png_data)


def _generate_stdlib(out_dir: Path, width: int, height: int, seed: int) -> tuple[Path, Path]:
    aspect = width / float(max(1, height))
    inv_w = 2.0 / max(1, width - 1) if width > 1 else 0.0
    inv_h = 2.0 / max(1, height - 1) if height > 1 else 0.0

    # Dark palette
    d_bg0 = _hex_tuple("#07050f")
    d_bg1 = _hex_tuple("#160e2c")
    d_veil2 = _hex_tuple("#6d44cf")
    d_veil2_core = _hex_tuple("#c4b2ff")
    d_cor_wide = _hex_tuple("#5a34b8")
    d_cor_mid = _hex_tuple("#a78bfa")
    d_cor_warm = _hex_tuple("#e5a96b")
    d_dome0 = _hex_tuple("#1c1238")
    d_dome1 = _hex_tuple("#090612")
    d_sheen = _hex_tuple("#8b66e8")
    d_rim = _hex_tuple("#f2ecff")
    d_rim_gold = _hex_tuple("#f0bc82")
    d_star_cool = _hex_tuple("#f0ebff")
    d_star_warm = _hex_tuple("#f3cc9b")

    # Light palette
    l_bg0 = _hex_tuple("#ebe3fa")
    l_bg1 = _hex_tuple("#c9b3f2")
    l_veil2 = _hex_tuple("#8e6ae0")
    l_white = _hex_tuple("#ffffff")
    l_cor_wide = _hex_tuple("#9c7ae6")
    l_cor_warm = _hex_tuple("#f7cfa2")
    l_dome0 = _hex_tuple("#7d58d4")
    l_dome1 = _hex_tuple("#b99fef")
    l_sheen = _hex_tuple("#f5f0ff")
    l_rim_gold = _hex_tuple("#f8d4a6")

    # Float canvas for dark so stars can be composited cleanly before dome & rim
    obs_f = [0.0] * (width * height * 3)
    con_buf = bytearray(width * height * 3)

    # Pre-generate star field for Observatory sky
    star_rng = random.Random(seed)
    scale = max(0.5, width / 1920.0)
    star_count = _star_count_for_dims(width, height)
    stars: list[tuple[int, int, float, int, float, tuple[float, float, float]]] = []
    for _ in range(star_count):
        sx = star_rng.randrange(width)
        sy = star_rng.randrange(height)
        nx = sx * inv_w - 1.0 if width > 1 else 0.0
        ny = sy * inv_h - 1.0 if height > 1 else 0.0
        sd1_s = math.hypot(nx * aspect - CX1, ny - CY1) - R1
        if sd1_s > 0.16:
            br = star_rng.uniform(0.22, 0.78)
            base_r = 1.0 if star_rng.random() < 0.85 else 2.0
            r_f = base_r * scale
            r_px = max(1, int(math.ceil(r_f)))
            col = d_star_cool if star_rng.random() < 0.85 else d_star_warm
            stars.append((sx, sy, br, r_px, r_f + 0.35 * scale, col))

    # First pass: dark sky + corona (before stars), and full light canvas
    grain_rng_light = random.Random(seed + 302)
    sd1_grid = [0.0] * (width * height)
    arc_lit_grid = [0.0] * (width * height)
    arc_warm_grid = [0.0] * (width * height)

    p = 0
    idx = 0
    for y in range(height):
        ny = y * inv_h - 1.0 if height > 1 else 0.0
        for x in range(width):
            nx = x * inv_w - 1.0 if width > 1 else 0.0
            ax = nx * aspect
            ay = ny

            sd1 = math.hypot(ax - CX1, ay - CY1) - R1
            sd2 = math.hypot(ax - CX2, ay - CY2) - R2

            ang1 = math.atan2(ay - CY1, ax - CX1)
            arc_lit = math.exp(-(((ang1 + 1.28) / 0.44) ** 2))
            arc_warm = math.exp(-(((ang1 + 1.02) / 0.28) ** 2))

            ang2 = math.atan2(ay - CY2, ax - CX2)
            arc2_lit = math.exp(-(((ang2 - 1.92) / 0.46) ** 2))

            sd1_grid[p] = sd1
            arc_lit_grid[p] = arc_lit
            arc_warm_grid[p] = arc_warm
            p += 1

            outside = _smoothstep_scalar(-0.02, 0.02, sd1)
            inside = 1.0 - outside

            # --- Dark sky + veils + corona ---
            t_bg_d = _clamp01(0.5 + 0.30 * nx - 0.35 * ny)
            dc = _mix_rgb(d_bg0, d_bg1, t_bg_d)
            d_v2 = math.exp(-((sd2 / 0.22) ** 2)) * arc2_lit
            d_v2c = math.exp(-((sd2 / 0.045) ** 2)) * arc2_lit
            dc = _add_rgb(dc, d_veil2, 0.42 * d_v2)
            dc = _add_rgb(dc, d_veil2_core, 0.28 * d_v2c)

            sd1_pos = sd1 if sd1 > 0.0 else 0.0
            d_cw = math.exp(-sd1_pos * 3.0) * (0.35 + 0.65 * arc_lit) * outside
            d_cm = math.exp(-sd1_pos * 9.5) * (0.25 + 0.75 * arc_lit) * outside
            sd1_warm_pos = (sd1 - 0.015) if (sd1 - 0.015) > 0.0 else 0.0
            d_cwarm = math.exp(-sd1_warm_pos * 14.0) * arc_warm * outside
            dc = _add_rgb(dc, d_cor_wide, 0.68 * d_cw)
            dc = _add_rgb(dc, d_cor_mid, 0.78 * d_cm)
            dc = _add_rgb(dc, d_cor_warm, 0.55 * d_cwarm)

            obs_f[idx] = dc[0]
            obs_f[idx + 1] = dc[1]
            obs_f[idx + 2] = dc[2]

            # --- Light (Conservatory) full pass ---
            t_bg_l = _clamp01(0.5 + 0.32 * nx - 0.36 * ny)
            lc = _mix_rgb(l_bg0, l_bg1, t_bg_l)
            l_v2 = math.exp(-((sd2 / 0.20) ** 2)) * arc2_lit
            l_v2c = math.exp(-((sd2 / 0.038) ** 2)) * arc2_lit
            lc = _mix_rgb(lc, l_veil2, 0.56 * l_v2)
            lc = _mix_rgb(lc, l_white, 0.55 * l_v2c)

            l_cw = math.exp(-sd1_pos * 2.8) * (0.35 + 0.65 * arc_lit) * outside
            l_cm = math.exp(-sd1_pos * 8.5) * (0.30 + 0.70 * arc_lit) * outside
            l_cwarm = math.exp(-sd1_warm_pos * 11.0) * arc_warm * outside
            lc = _mix_rgb(lc, l_cor_wide, 0.55 * l_cw)
            lc = _mix_rgb(lc, l_white, 0.72 * l_cm)
            lc = _mix_rgb(lc, l_cor_warm, 0.52 * l_cwarm)

            l_inner = _clamp01(-sd1 / 0.92)
            l_dome = _mix_rgb(l_dome0, l_dome1, l_inner ** 0.62)
            sphere_shade = _clamp01(0.5 + 0.45 * nx - 0.35 * ny)
            sf = 0.86 + 0.14 * sphere_shade
            l_dome = (l_dome[0] * sf, l_dome[1] * sf, l_dome[2] * sf)
            neg_sd1_pos = -sd1 if sd1 < 0.0 else 0.0
            l_sheen_v = math.exp(-neg_sd1_pos * 13.0) * (0.4 + 0.6 * arc_lit)
            l_dome = _mix_rgb(l_dome, l_sheen, 0.52 * l_sheen_v)
            lc = _mix_rgb(lc, l_dome, inside)

            l_rim = math.exp(-((sd1 / 0.016) ** 2)) * (0.35 + 0.65 * arc_lit)
            l_rim_g = math.exp(-(((sd1 - 0.010) / 0.022) ** 2)) * arc_warm
            lc = _mix_rgb(lc, l_white, 0.95 * l_rim)
            lc = _mix_rgb(lc, l_rim_gold, 0.55 * l_rim_g)

            gn_l = grain_rng_light.gauss(0.0, 1.8)
            con_buf[idx] = _clamp_u8(lc[0] + gn_l)
            con_buf[idx + 1] = _clamp_u8(lc[1] + gn_l)
            con_buf[idx + 2] = _clamp_u8(lc[2] + gn_l)
            idx += 3

    # Composite stars into Observatory sky
    for sx, sy, br, r_px, denom, col in stars:
        y0 = max(0, sy - r_px)
        y1 = min(height, sy + r_px + 1)
        x0 = max(0, sx - r_px)
        x1 = min(width, sx + r_px + 1)
        for yy in range(y0, y1):
            dy = yy - sy
            row_off = yy * width
            for xx in range(x0, x1):
                dd = math.hypot(xx - sx, dy)
                t = _clamp01(1.0 - dd / denom)
                dot = (t * t) * br
                if dot > 0.0:
                    off = (row_off + xx) * 3
                    obs_f[off] += col[0] * dot
                    obs_f[off + 1] += col[1] * dot
                    obs_f[off + 2] += col[2] * dot

    # Second pass for dark: dome body + optical crescent rim + film grain
    grain_rng_dark = random.Random(seed + 301)
    obs_buf = bytearray(width * height * 3)
    for p in range(width * height):
        sd1 = sd1_grid[p]
        arc_lit = arc_lit_grid[p]
        arc_warm = arc_warm_grid[p]
        outside = _smoothstep_scalar(-0.02, 0.02, sd1)
        inside = 1.0 - outside

        off = p * 3
        dc = (obs_f[off], obs_f[off + 1], obs_f[off + 2])

        inner_depth = _clamp01(-sd1 / 0.85)
        dome = _mix_rgb(d_dome0, d_dome1, inner_depth ** 0.65)
        neg_sd1_pos = -sd1 if sd1 < 0.0 else 0.0
        inner_sheen = math.exp(-neg_sd1_pos * 18.0) * (0.35 + 0.65 * arc_lit)
        dome = _add_rgb(dome, d_sheen, 0.45 * inner_sheen)
        dc = _mix_rgb(dc, dome, inside)

        rim = math.exp(-((sd1 / 0.014) ** 2)) * (0.28 + 0.72 * arc_lit)
        rim_gold = math.exp(-(((sd1 - 0.008) / 0.018) ** 2)) * arc_warm
        dc = _add_rgb(dc, d_rim, 0.92 * rim)
        dc = _add_rgb(dc, d_rim_gold, 0.58 * rim_gold)

        gn_d = grain_rng_dark.gauss(0.0, 2.2)
        obs_buf[off] = _clamp_u8(dc[0] + gn_d)
        obs_buf[off + 1] = _clamp_u8(dc[1] + gn_d)
        obs_buf[off + 2] = _clamp_u8(dc[2] + gn_d)

    obs_path = out_dir / "observatory.png"
    con_path = out_dir / "conservatory.png"
    _write_png_stdlib(obs_path, width, height, obs_buf)
    _write_png_stdlib(con_path, width, height, con_buf)
    return obs_path, con_path


def _hex_np(h: str) -> "np.ndarray":
    h = h.lstrip("#")
    return np.array([int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)], dtype=np.float32)


def _smoothstep_np(edge0: float, edge1: float, x: "np.ndarray") -> "np.ndarray":
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _render_arc_fast(mode: str, width: int, height: int, seed: int) -> "np.ndarray":
    x = np.linspace(-1.0, 1.0, width, dtype=np.float32)[None, :]
    y = np.linspace(-1.0, 1.0, height, dtype=np.float32)[:, None]
    aspect = float(width) / float(max(1, height))
    ax = x * aspect
    ay = y

    # Grand off-center sweeping planetary/architectural dome centered below-left
    dist1 = np.sqrt((ax - CX1) ** 2 + (ay - CY1) ** 2)
    sd1 = dist1 - R1  # >0 outside (sky), <0 inside (dome body)

    # Secondary softer opposing harmonic glass arc sweeping across upper-right
    dist2 = np.sqrt((ax - CX2) ** 2 + (ay - CY2) ** 2)
    sd2 = dist2 - R2

    # Angular lighting modulation along the grand arc
    ang1 = np.arctan2(ay - CY1, ax - CX1)
    arc_lit = np.exp(-np.square((ang1 + 1.28) / 0.44))
    arc_warm = np.exp(-np.square((ang1 + 1.02) / 0.28))

    ang2 = np.arctan2(ay - CY2, ax - CX2)
    arc2_lit = np.exp(-np.square((ang2 - 1.92) / 0.46))

    outside = _smoothstep_np(-0.02, 0.02, sd1)
    inside = 1.0 - outside

    if mode == "dark":
        # Obsidian purple-black cosmic canvas
        t_bg = np.clip(0.5 + 0.30 * x - 0.35 * y, 0.0, 1.0)[..., None]
        canvas = _hex_np("#07050f") * (1.0 - t_bg) + _hex_np("#160e2c") * t_bg

        # Distant upper-right soft violet refraction veil
        veil2 = np.exp(-np.square(sd2 / 0.22)) * arc2_lit
        veil2_core = np.exp(-np.square(sd2 / 0.045)) * arc2_lit
        canvas += _hex_np("#6d44cf") * (0.42 * veil2[..., None])
        canvas += _hex_np("#c4b2ff") * (0.28 * veil2_core[..., None])

        # Volumetric atmospheric corona blooming outside the main dome arc (sd1 > 0)
        sd1_pos = np.maximum(sd1, 0.0)
        corona_wide = np.exp(-sd1_pos * 3.0) * (0.35 + 0.65 * arc_lit) * outside
        corona_mid = np.exp(-sd1_pos * 9.5) * (0.25 + 0.75 * arc_lit) * outside
        corona_warm = np.exp(-np.maximum(sd1 - 0.015, 0.0) * 14.0) * arc_warm * outside

        canvas += _hex_np("#5a34b8") * (0.68 * corona_wide[..., None])
        canvas += _hex_np("#a78bfa") * (0.78 * corona_mid[..., None])
        canvas += _hex_np("#e5a96b") * (0.55 * corona_warm[..., None])

        # Subtle delicate starlight in deep sky far from bright bloom (radius scaled to width/1920)
        rng = np.random.default_rng(seed)
        scale = max(0.5, float(width) / 1920.0)
        star_count = _star_count_for_dims(width, height)
        col_cool = _hex_np("#f0ebff")
        col_warm = _hex_np("#f3cc9b")
        for _ in range(star_count):
            sx = int(rng.integers(0, width))
            sy = int(rng.integers(0, height))
            if sd1[sy, sx] > 0.16:
                br = float(rng.uniform(0.22, 0.78))
                base_r = 1.0 if rng.random() < 0.85 else 2.0
                r_f = base_r * scale
                r_px = max(1, int(math.ceil(r_f)))
                col = col_cool if rng.random() < 0.85 else col_warm
                y0, y1 = max(0, sy - r_px), min(height, sy + r_px + 1)
                x0, x1 = max(0, sx - r_px), min(width, sx + r_px + 1)
                yy, xx = np.ogrid[y0:y1, x0:x1]
                dd = np.sqrt((xx - sx) ** 2 + (yy - sy) ** 2)
                dot = np.clip(1.0 - dd / (r_f + 0.35 * scale), 0.0, 1.0) ** 2 * br
                canvas[y0:y1, x0:x1] += col * dot[..., None]

        # Dark obsidian-violet dome body (sd1 < 0) with deep curved interior glass bounce
        inner_depth = np.clip(-sd1 / 0.85, 0.0, 1.0)
        dome = _hex_np("#1c1238") * (1.0 - inner_depth[..., None] ** 0.65) + _hex_np("#090612") * (
            inner_depth[..., None] ** 0.65
        )
        inner_sheen = np.exp(-np.maximum(-sd1, 0.0) * 18.0) * (0.35 + 0.65 * arc_lit)
        dome += _hex_np("#8b66e8") * (0.45 * inner_sheen[..., None])
        canvas = canvas * (1.0 - inside[..., None]) + dome * inside[..., None]

        # Razor-clean optical crescent rim right at sd1 == 0
        rim = np.exp(-np.square(sd1 / 0.014)) * (0.28 + 0.72 * arc_lit)
        rim_gold = np.exp(-np.square((sd1 - 0.008) / 0.018)) * arc_warm
        canvas += _hex_np("#f2ecff") * (0.92 * rim[..., None])
        canvas += _hex_np("#f0bc82") * (0.58 * rim_gold[..., None])
    else:
        # Conservatory Lavender atmosphere with sculptural frosted-glass dome refraction
        t_bg = np.clip(0.5 + 0.32 * x - 0.36 * y, 0.0, 1.0)[..., None]
        canvas = _hex_np("#ebe3fa") * (1.0 - t_bg) + _hex_np("#c9b3f2") * t_bg

        # Upper-right crisp periwinkle-violet prism flare
        veil2 = np.exp(-np.square(sd2 / 0.20)) * arc2_lit
        veil2_core = np.exp(-np.square(sd2 / 0.038)) * arc2_lit
        canvas = canvas * (1.0 - 0.56 * veil2[..., None]) + _hex_np("#8e6ae0") * (0.56 * veil2[..., None])
        canvas = canvas * (1.0 - 0.55 * veil2_core[..., None]) + _hex_np("#ffffff") * (
            0.55 * veil2_core[..., None]
        )

        # Luminous bloom outside main lavender glass arc
        sd1_pos = np.maximum(sd1, 0.0)
        corona_wide = np.exp(-sd1_pos * 2.8) * (0.35 + 0.65 * arc_lit) * outside
        corona_mid = np.exp(-sd1_pos * 8.5) * (0.30 + 0.70 * arc_lit) * outside
        corona_warm = np.exp(-np.maximum(sd1 - 0.015, 0.0) * 11.0) * arc_warm * outside

        canvas = canvas * (1.0 - 0.55 * corona_wide[..., None]) + _hex_np("#9c7ae6") * (
            0.55 * corona_wide[..., None]
        )
        canvas = canvas * (1.0 - 0.72 * corona_mid[..., None]) + _hex_np("#ffffff") * (
            0.72 * corona_mid[..., None]
        )
        canvas = canvas * (1.0 - 0.52 * corona_warm[..., None]) + _hex_np("#f7cfa2") * (
            0.52 * corona_warm[..., None]
        )

        # Sculptural deeper iris-lavender frosted glass dome body (sd1 < 0)
        inner_depth = np.clip(-sd1 / 0.92, 0.0, 1.0)
        dome = _hex_np("#7d58d4") * (1.0 - inner_depth[..., None] ** 0.62) + _hex_np("#b99fef") * (
            inner_depth[..., None] ** 0.62
        )
        sphere_shade = np.clip(0.5 + 0.45 * x - 0.35 * y, 0.0, 1.0)[..., None]
        dome = dome * (0.86 + 0.14 * sphere_shade)
        inner_sheen = np.exp(-np.maximum(-sd1, 0.0) * 13.0) * (0.4 + 0.6 * arc_lit)
        dome = dome * (1.0 - 0.52 * inner_sheen[..., None]) + _hex_np("#f5f0ff") * (
            0.52 * inner_sheen[..., None]
        )
        canvas = canvas * (1.0 - inside[..., None]) + dome * inside[..., None]

        # Crisp pearlescent glass rim along sd1 == 0
        rim = np.exp(-np.square(sd1 / 0.016)) * (0.35 + 0.65 * arc_lit)
        rim_gold = np.exp(-np.square((sd1 - 0.010) / 0.022)) * arc_warm
        canvas = canvas * (1.0 - 0.95 * rim[..., None]) + _hex_np("#ffffff") * (0.95 * rim[..., None])
        canvas = canvas * (1.0 - 0.55 * rim_gold[..., None]) + _hex_np("#f8d4a6") * (
            0.55 * rim_gold[..., None]
        )

    return canvas


def _generate_fast(out_dir: Path, width: int, height: int, seed: int) -> tuple[Path, Path]:
    obs_f = _render_arc_fast("dark", width, height, seed)
    rng_dark = np.random.default_rng(seed + 301)
    obs_noise = rng_dark.standard_normal((height, width), dtype=np.float32) * 2.2
    obs_u8 = np.clip(np.rint(obs_f + obs_noise[..., None]), 0.0, 255.0).astype(np.uint8)

    con_f = _render_arc_fast("light", width, height, seed)
    rng_light = np.random.default_rng(seed + 302)
    con_noise = rng_light.standard_normal((height, width), dtype=np.float32) * 1.8
    con_u8 = np.clip(np.rint(con_f + con_noise[..., None]), 0.0, 255.0).astype(np.uint8)

    obs_path = out_dir / "observatory.png"
    con_path = out_dir / "conservatory.png"
    Image.fromarray(obs_u8, mode="RGB").save(obs_path, format="PNG", compress_level=6)
    Image.fromarray(con_u8, mode="RGB").save(con_path, format="PNG", compress_level=6)
    return obs_path, con_path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate LyrasterOS Observatory & Conservatory lossless PNG wallpapers."
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("system_files/usr/share/lyraster/wallpapers"),
        help="Output directory for observatory.png and conservatory.png",
    )
    parser.add_argument("--width", type=int, default=3840, help="Wallpaper width in pixels")
    parser.add_argument("--height", type=int, default=2160, help="Wallpaper height in pixels")
    parser.add_argument("--seed", type=int, default=202619, help="Deterministic PRNG seed")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.width <= 0 or args.height <= 0:
        print("Error: --width and --height must be positive integers.", file=sys.stderr)
        return 2

    args.out_dir.mkdir(parents=True, exist_ok=True)

    if HAS_FAST_DEPS:
        obs_path, con_path = _generate_fast(args.out_dir, args.width, args.height, args.seed)
        backend = "numpy+PIL"
    else:
        obs_path, con_path = _generate_stdlib(args.out_dir, args.width, args.height, args.seed)
        backend = "stdlib"

    print(
        f"Generated ({backend}, {args.width}x{args.height}, seed={args.seed}): "
        f"{obs_path}, {con_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
