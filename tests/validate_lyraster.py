#!/usr/bin/env python3
"""
Black-box acceptance and structural validation suite for LyrasterOS (LYR-01 Arpeggio) v2.0.
Derived strictly from ORIGINAL_REQUEST.md and SPEC.md.
"""

from __future__ import annotations

import argparse
import configparser
import dataclasses
import hashlib
import json
import os
import py_compile
import re
import stat
import struct
import subprocess
import sys
import tempfile
import tomllib
import wave
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path
from typing import Callable

REPO_ROOT = Path(__file__).resolve().parent.parent

EXPECTED_LOGO_ASCII = "\n".join(
    [
        " ▄▄▄▄▄▄▄▄▄   ▄▄▄▄▄▄▄▄▄▄▄▄▄",
        "    ███                  █",
        "    ███                  █",
        "    ███        ▄█▄       █",
        "    ███       █████      █",
        "    ███        ▀█▀       █",
        "    ███                  █",
        "    ███                  █",
        "    ███          ▄█      █",
        "    ███        ▄███      █",
        " ▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀  ▀▀▀▀▀",
    ]
)

HEX6_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


@dataclasses.dataclass
class CheckResult:
    name: str
    passed: bool
    detail: str = ""
    category: str = "general"


class Validator:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.results: list[CheckResult] = []

    def record(self, category: str, name: str, passed: bool, detail: str = "") -> None:
        self.results.append(CheckResult(name=name, passed=passed, detail=detail, category=category))

    def check(self, category: str, name: str, fn: Callable[[], str | None]) -> None:
        try:
            detail = fn()
            self.record(category, name, True, detail or "OK")
        except AssertionError as exc:
            self.record(category, name, False, str(exc) or "Assertion failed")
        except Exception as exc:
            self.record(category, name, False, f"{type(exc).__name__}: {exc}")

    def p(self, rel: str) -> Path:
        return self.root / rel

    def read_text(self, rel: str) -> str:
        path = self.p(rel)
        assert path.is_file(), f"Missing file: {rel}"
        return path.read_text(encoding="utf-8")


def strip_jsonc_comments(text: str) -> str:
    """Remove // line comments and /* */ block comments outside JSON string literals."""
    out: list[str] = []
    i = 0
    n = len(text)
    in_string = False
    escaped = False

    while i < n:
        ch = text[i]
        if in_string:
            out.append(ch)
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
            i += 1
            continue

        if ch == '"':
            in_string = True
            out.append(ch)
            i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "/":
            i += 2
            while i < n and text[i] not in ("\n", "\r"):
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            i += 2
            while i + 1 < n and not (text[i] == "*" and text[i + 1] == "/"):
                i += 1
            i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def load_yaml_file(path: Path) -> dict:
    try:
        import yaml  # type: ignore

        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert isinstance(data, dict), f"{path} did not parse into a YAML mapping"
        return data
    except ImportError:
        proc = subprocess.run(
            [
                "ruby",
                "-ryaml",
                "-rjson",
                "-e",
                "puts JSON.generate(YAML.safe_load(File.read(ARGV[0]), aliases: true))",
                str(path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"YAML parse failed via ruby: {proc.stderr.strip()}"
        data = json.loads(proc.stdout)
        assert isinstance(data, dict), f"{path} did not parse into a YAML mapping"
        return data


def read_png_info_and_mean(path: Path) -> tuple[int, int, int, int, float]:
    """Return (width, height, bit_depth, color_type, mean_rgb) for a PNG file."""
    raw = path.read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n", f"{path} missing PNG signature"

    pos = 8
    width = height = bit_depth = color_type = 0
    idat_chunks: list[bytes] = []
    while pos + 8 <= len(raw):
        length = struct.unpack(">I", raw[pos : pos + 4])[0]
        ctype = raw[pos + 4 : pos + 8]
        cdata = raw[pos + 8 : pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _comp, _filt, _inter = struct.unpack(">IIBBBBB", cdata)
        elif ctype == b"IDAT":
            idat_chunks.append(cdata)
        elif ctype == b"IEND":
            break

    assert width > 0 and height > 0, f"{path} invalid dimensions {width}x{height}"

    try:
        import numpy as np  # type: ignore
        from PIL import Image  # type: ignore

        with Image.open(path) as img:
            assert img.mode == "RGB", f"{path} expected RGB mode, got {img.mode}"
            assert img.size == (width, height)
            mean_rgb = float(np.asarray(img, dtype=np.float64).mean())
        return width, height, bit_depth, color_type, mean_rgb
    except ImportError:
        # Pure-stdlib fallback for small PNGs (filter type 0/1/2/3/4)
        assert bit_depth == 8 and color_type == 2, f"{path} expected 8-bit RGB, got depth={bit_depth} type={color_type}"
        decompressed = zlib.decompress(b"".join(idat_chunks))
        stride = width * 3
        prev = bytearray(stride)
        total = 0
        count = 0
        offset = 0
        for _ in range(height):
            ftype = decompressed[offset]
            offset += 1
            row = bytearray(decompressed[offset : offset + stride])
            offset += stride
            if ftype == 1:
                for i in range(3, stride):
                    row[i] = (row[i] + row[i - 3]) & 0xFF
            elif ftype == 2:
                for i in range(stride):
                    row[i] = (row[i] + prev[i]) & 0xFF
            elif ftype == 3:
                for i in range(stride):
                    a = row[i - 3] if i >= 3 else 0
                    row[i] = (row[i] + ((a + prev[i]) >> 1)) & 0xFF
            elif ftype == 4:
                for i in range(stride):
                    a = row[i - 3] if i >= 3 else 0
                    b = prev[i]
                    c = prev[i - 3] if i >= 3 else 0
                    p = a + b - c
                    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                    pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                    row[i] = (row[i] + pr) & 0xFF
            total += sum(row)
            count += stride
            prev = row
        return width, height, bit_depth, color_type, total / float(count)


def run_all_checks(root: Path) -> list[CheckResult]:
    v = Validator(root)

    # ------------------------------------------------------------------
    # 1. Repository Completeness & Legacy Quickshell Absence
    # ------------------------------------------------------------------
    required_files = [
        ".gitignore",
        ".containerignore",
        "Containerfile",
        "Containerfile.nvidia",
        "README.md",
        "docs/arpeggio.md",
        "LICENSE",
        "ASSETS-LICENSE.md",
        "build_files/00-build-niri.sh",
        "build_files/01-packages.sh",
        "build_files/02-fonts-and-assets.sh",
        "build_files/03-system-setup.sh",
        "build_files/05-clash-verge.sh",
        "build_files/06-nvidia-open.sh",
        "build_files/sources.env",
        "build_files/generate-wallpapers.py",
        "patches/niri/0001-lyraster-switcher3d.patch",
        "scripts/build-local-arm64.sh",
        "scripts/rebrand-iso.sh",
        "bib/iso.toml",
        "bib/vm.toml",
        ".github/workflows/build-image.yml",
        ".github/workflows/build-nvidia.yml",
        ".github/workflows/build-disk-images.yml",
        "system_files_nvidia/usr/bin/prime-run",
        "system_files_nvidia/usr/lib/bootc/kargs.d/20-nvidia.toml",
        "system_files_nvidia/usr/lib/modprobe.d/lyraster-nvidia.conf",
        "system_files_nvidia/usr/lib/environment.d/20-lyraster-nvidia.conf",
        "system_files_nvidia/usr/lib/systemd/user-environment-generators/20-lyraster-gpu",
        # System files & branding
        "system_files/usr/lib/os-release",
        "system_files/usr/lib/tmpfiles.d/lyraster.conf",
        "system_files/usr/lib/environment.d/lyraster.conf",
        "system_files/etc/security/pwquality.conf.d/99-lyraster.conf",
        "system_files/etc/greetd/config.toml",
        "system_files/etc/profile.d/lyraster-root-prompt.sh",
        "system_files/usr/share/lyraster/branding/brand-full.svg",
        "system_files/usr/share/lyraster/branding/monogram.svg",
        "system_files/usr/share/lyraster/branding/wordmark.svg",
        "system_files/usr/share/lyraster/branding/logo.ascii",
        "system_files/usr/share/lyraster/branding/tokens.json",
        "system_files/usr/share/lyraster/branding/app-icon.png",
        "system_files/usr/share/icons/hicolor/512x512/apps/com.lyraster.Curated.png",
        "system_files/usr/share/icons/hicolor/256x256/apps/com.lyraster.Curated.png",
        "system_files/usr/share/icons/hicolor/128x128/apps/com.lyraster.Curated.png",
        "system_files/usr/share/lyraster/wallpapers/observatory.png",
        "system_files/usr/share/lyraster/wallpapers/conservatory.png",
        "system_files/usr/share/plymouth/themes/lyraster/lyraster.plymouth",
        "system_files/usr/share/plymouth/themes/lyraster/lyraster.script",
        "system_files/usr/libexec/lyraster-os-release-sync",
        "system_files/usr/libexec/lyraster-firstboot-autologin",
        "system_files/usr/libexec/lyraster-session-init",
        "system_files/usr/libexec/lyraster-niri-session",
        "system_files/usr/share/lyraster/os-release",
        "system_files/usr/lib/systemd/system/lyraster-os-release-sync.service",
        "system_files/usr/lib/systemd/system/lyraster-firstboot-autologin.service",
        "system_files/usr/lib/systemd/system/greetd.service.d/10-lyraster.conf",
        "system_files/usr/lib/systemd/user/lyraster-desktop.target",
        "system_files/usr/lib/systemd/user/lyraster-noctalia.service",
        "system_files/usr/lib/systemd/user/lyraster-fcitx5.service",
        "system_files/usr/lib/systemd/user/lyraster-polkit-agent.service",
        "system_files/usr/lib/systemd/user/lyraster-cliphist.service",
        "system_files/usr/bin/lyraster",
        "system_files/usr/bin/lyraster-curated",
        "system_files/usr/bin/lyraster-about",
        "system_files/usr/share/lyraster/curated-apps.json",
        "system_files/usr/share/lyraster/flathub.flatpakrepo",
        "system_files/usr/share/applications/com.lyraster.Curated.desktop",
        "system_files/usr/lib64/firefox/distribution/policies.json",
        "system_files/etc/fonts/local.conf",
        "system_files/etc/xdg/noctalia/config.toml",
        "system_files/etc/xdg/noctalia/palettes/Lyraster.json",
        "system_files/etc/xdg/xdg-desktop-portal/niri-portals.conf",
        "system_files/usr/share/lyraster/noctalia-plugins/about/plugin.toml",
        "system_files/usr/share/lyraster/noctalia-plugins/about/shortcut.luau",
        "system_files/usr/share/lyraster/gtk/gtk4.css",
        "system_files/usr/share/lyraster/gtk/observatory.css",
        "system_files/usr/share/lyraster/gtk/conservatory.css",
        "system_files/usr/share/lyraster/niri/base.kdl",
        "system_files/usr/share/lyraster/niri/themes/observatory.kdl",
        "system_files/usr/share/lyraster/niri/themes/conservatory.kdl",
        "system_files/usr/share/lyraster/kitty/base.conf",
        "system_files/usr/share/lyraster/kitty/observatory.conf",
        "system_files/usr/share/lyraster/kitty/conservatory.conf",
        "system_files/usr/share/lyraster/yazi/observatory.toml",
        "system_files/usr/share/lyraster/yazi/conservatory.toml",
        "system_files/etc/skel/.config/niri/config.kdl",
        "system_files/etc/skel/.config/noctalia/config.toml",
        "system_files/etc/skel/.config/noctalia/palettes/Lyraster.json",
        "system_files/etc/skel/.config/fcitx5/profile",
        "system_files/etc/skel/.config/fcitx5/conf/pinyin.conf",
        "system_files/etc/skel/.config/kitty/kitty.conf",
        "system_files/etc/skel/.config/gtk-3.0/settings.ini",
        "system_files/etc/skel/.bashrc",
        "system_files/etc/skel/.zshrc",
        "system_files/etc/skel/.config/fish/config.fish",
        "system_files/etc/skel/.config/fastfetch/config.jsonc",
        "system_files/etc/skel/.config/yazi/yazi.toml",
        "system_files/etc/skel/.config/yazi/theme.toml",
    ]

    def check_repo_completeness() -> str:
        missing = [rel for rel in required_files if not v.p(rel).is_file()]
        assert not missing, f"Missing {len(missing)} required files: {missing}"
        return f"All {len(required_files)} required repository files present"

    v.check("completeness", "all_required_files_exist", check_repo_completeness)

    def check_quickshell_removed_and_no_stale_refs() -> str:
        qs_dir = v.p("system_files/usr/share/lyraster/quickshell")
        assert not qs_dir.exists(), f"Legacy QML shell directory still exists: {qs_dir}"

        stale_patterns = (
            ("quickshell", re.compile(r"\bquickshell\b", re.IGNORECASE)),
            ("Wallpaper.qml", re.compile(r"Wallpaper\.qml")),
            ("IpcHandler", re.compile(r"\bIpcHandler\b")),
            ("qs -c lyraster", re.compile(r"\bqs\s+-c\s+lyraster\b")),
            ("legacy named workspaces", re.compile(r"I · Lyric|II · Lyra|III · Vega|IV · Aster|V · Shion")),
        )
        scan_roots = ("build_files", "scripts", "system_files", "bib", "Containerfile", "README.md")
        hits: list[str] = []
        for entry in scan_roots:
            p = v.p(entry)
            files = [p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file())
            for f in files:
                if f.suffix in {".png", ".jpg", ".pyc", ".svg"} or f.name == ".DS_Store":
                    continue
                txt = f.read_text(encoding="utf-8", errors="ignore")
                rel = f.relative_to(v.root)
                for label, pat in stale_patterns:
                    if pat.search(txt):
                        hits.append(f"{rel} ({label})")
        assert not hits, f"Found stale QML/legacy references in active files: {hits}"
        return "quickshell/ absent and zero stale QML/legacy workspace references across active files"

    v.check("completeness", "quickshell_absent_and_no_stale_refs", check_quickshell_removed_and_no_stale_refs)

    def check_license_and_readme() -> str:
        lic = v.read_text("LICENSE")
        for needle in (
            "GNU GENERAL PUBLIC LICENSE",
            "Version 3, 29 June 2007",
            "https://www.gnu.org/licenses/",
        ):
            assert needle in lic, f"LICENSE missing expected GPLv3 text: {needle!r}"
        assert len(lic.encode("utf-8")) >= 30000 and len(lic.splitlines()) >= 600, (
            f"LICENSE does not appear to be full GPLv3 text (bytes={len(lic.encode('utf-8'))}, lines={len(lic.splitlines())})"
        )

        readme = v.read_text("README.md")
        first_line = readme.splitlines()[0].strip() if readme.splitlines() else ""
        assert first_line == "# LyrasterOS", f"README.md H1 must be '# LyrasterOS', got {first_line!r}"
        for needle in (
            "LyrasterOS",
            "LYR-01 Arpeggio",
            "LYR-EX Amaryllis",
            ":arpeggio",
            ":nvidia",
            ":arpeggio-nvidia",
            "docs/arpeggio.md",
            "extra/amaryllis/README.md",
            "lyraster update",
            "lyraster nvidia",
        ):
            assert needle in readme, f"README.md missing expected documentation term: {needle!r}"
        assert "GPLv3" in readme or "GPL-3.0" in readme, "README.md must reference GPLv3 / GPL-3.0"
        assert "ASSETS-LICENSE.md" in readme and "All Rights Reserved" in readme, (
            "README.md must reference ASSETS-LICENSE.md and All Rights Reserved for brand/visual assets"
        )

        arpeggio_doc = v.read_text("docs/arpeggio.md")
        for needle in (
            "LyrasterOS",
            "LYR-01",
            "Arpeggio",
            "Noctalia",
            "fcitx5",
            "vega",
            "vega-arpeggio",
            "lyraster update",
            "lyraster nvidia",
            "lyraster dev-shell",
            "intel-media-driver",
            "steam-devices",
            "Steam",
            "nvidia-open",
            ":arpeggio-nvidia",
            "switcheroo-control",
            "prime-run",
            "20-lyraster-gpu",
            "NVreg_DynamicPowerManagement",
            "render-drm-device",
            "Arcade",
            "Cascade",
            "toggle-arcade",
            "toggle-cascade",
            "lyraster switcher",
            "0.16, 1.0, 0.3, 1.0",
        ):
            assert needle in arpeggio_doc, f"docs/arpeggio.md missing expected documentation term: {needle!r}"

        assets_lic = v.read_text("ASSETS-LICENSE.md")
        for needle in (
            "All Rights Reserved",
            "GPL-3.0-or-later",
            "observatory.png",
            "conservatory.png",
            "com.lyraster.Curated.png",
            "arpeggio.wav",
            "contact@lyraster.com",
        ):
            assert needle in assets_lic, f"ASSETS-LICENSE.md missing expected term: {needle!r}"

        cf = v.read_text("Containerfile")
        assert re.search(r'org\.opencontainers\.image\.licenses\s*=\s*"GPL-3\.0-or-later"', cf), (
            'Containerfile must label org.opencontainers.image.licenses="GPL-3.0-or-later"'
        )
        return "LICENSE (GPLv3), ASSETS-LICENSE.md (All Rights Reserved), README.md, and Containerfile label verified"

    v.check("completeness", "license_and_readme_content", check_license_and_readme)

    # ------------------------------------------------------------------
    # 2. Shell Syntax (`bash -n`), Python Compile & Executable Bits (`+x`)
    # ------------------------------------------------------------------
    shell_scripts = [
        "build_files/00-build-niri.sh",
        "build_files/01-packages.sh",
        "build_files/02-fonts-and-assets.sh",
        "build_files/03-system-setup.sh",
        "build_files/05-clash-verge.sh",
        "build_files/06-nvidia-open.sh",
        "system_files_nvidia/usr/bin/prime-run",
        "system_files_nvidia/usr/lib/systemd/user-environment-generators/20-lyraster-gpu",
        "scripts/build-local-arm64.sh",
        "scripts/rebrand-iso.sh",
        "system_files/usr/bin/lyraster",
        "system_files/usr/libexec/lyraster-os-release-sync",
        "system_files/usr/libexec/lyraster-firstboot-autologin",
        "system_files/usr/libexec/lyraster-session-init",
        "system_files/usr/libexec/lyraster-niri-session",
    ]

    for rel in shell_scripts:
        def make_shell_check(script_rel: str) -> Callable[[], str]:
            def _check() -> str:
                path = v.p(script_rel)
                assert path.is_file(), f"Missing script: {script_rel}"
                mode = path.stat().st_mode
                assert mode & stat.S_IXUSR, f"Script lacks executable bit (+x): {script_rel}"
                proc = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True, check=False)
                assert proc.returncode == 0, f"bash -n failed for {script_rel}: {proc.stderr.strip()}"
                return "bash -n passed & +x set"

            return _check

        v.check("shell", f"bash_syntax_and_exec:{rel}", make_shell_check(rel))

    def check_wallpaper_generator_script() -> str:
        rel = "build_files/generate-wallpapers.py"
        path = v.p(rel)
        assert path.is_file(), f"Missing script: {rel}"
        assert path.stat().st_mode & stat.S_IXUSR, f"{rel} lacks executable bit (+x)"
        txt = path.read_text(encoding="utf-8")
        assert "SPDX-License-Identifier: GPL-3.0-or-later" in txt, (
            f"{rel} must carry '# SPDX-License-Identifier: GPL-3.0-or-later'"
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            cfile = Path(tmpdir) / "gen.pyc"
            py_compile.compile(str(path), cfile=str(cfile), doraise=True)
        return "generate-wallpapers.py compiles cleanly, has +x, and GPL-3.0-or-later SPDX header"

    v.check("shell", "python_syntax_and_exec:build_files/generate-wallpapers.py", check_wallpaper_generator_script)

    for py_rel in (
        "system_files/usr/bin/lyraster-curated",
        "system_files/usr/bin/lyraster-about",
    ):
        def make_py_exec_check(script_rel: str) -> Callable[[], str]:
            def _check() -> str:
                path = v.p(script_rel)
                assert path.is_file(), f"Missing script: {script_rel}"
                assert path.stat().st_mode & stat.S_IXUSR, f"{script_rel} lacks executable bit (+x)"
                txt = path.read_text(encoding="utf-8")
                assert "SPDX-License-Identifier: GPL-3.0-or-later" in txt, (
                    f"{script_rel} must carry GPL-3.0-or-later SPDX header"
                )
                with tempfile.TemporaryDirectory() as tmpdir:
                    cfile = Path(tmpdir) / "mod.pyc"
                    py_compile.compile(str(path), cfile=str(cfile), doraise=True)
                return f"{script_rel} compiles cleanly, has +x, and GPL-3.0-or-later SPDX header"

            return _check

        v.check("shell", f"python_syntax_and_exec:{py_rel}", make_py_exec_check(py_rel))

    for prof_rel in (
        "system_files/etc/profile.d/lyraster-root-prompt.sh",
        "system_files/etc/skel/.bashrc",
    ):
        def make_profile_check(script_rel: str) -> Callable[[], str]:
            def _check() -> str:
                path = v.p(script_rel)
                assert path.is_file(), f"Missing file: {script_rel}"
                for sh_bin in ("sh", "bash"):
                    proc = subprocess.run([sh_bin, "-n", str(path)], capture_output=True, text=True, check=False)
                    assert proc.returncode == 0, f"{sh_bin} -n failed for {script_rel}: {proc.stderr.strip()}"
                return f"{script_rel} passes sh -n and bash -n"

            return _check

        v.check("shell", f"profile_syntax:{prof_rel}", make_profile_check(prof_rel))

    # ------------------------------------------------------------------
    # 3. Structured File Parsing (JSON, JSONC, TOML, YAML, INI)
    # ------------------------------------------------------------------
    def check_tokens_json() -> str:
        raw = v.read_text("system_files/usr/share/lyraster/branding/tokens.json")
        data = json.loads(raw)
        assert isinstance(data, dict), "tokens.json root must be an object"
        themes = data.get("themes", data)
        assert isinstance(themes, dict), "tokens.json themes section must be an object"
        assert "observatory" in themes and "conservatory" in themes, (
            "tokens.json must define both 'observatory' and 'conservatory'"
        )
        obs = themes["observatory"]
        con = themes["conservatory"]
        assert isinstance(obs, dict) and isinstance(con, dict), "Theme sections must be objects"

        expected_obs = {
            "bg": "#0d0b15",
            "surface": "#141121",
            "ink": "#eee9f6",
            "violet": "#a78bfa",
            "amber": "#e2a86b",
        }
        expected_con = {
            "bg": "#f6f3fa",
            "surface": "#fcfafe",
            "ink": "#1e182b",
            "violet": "#6e4ec2",
            "amber": "#bd8042",
        }
        for k, val in expected_obs.items():
            assert str(obs.get(k, "")).lower() == val, f"observatory.{k} expected {val}, got {obs.get(k)!r}"
        for k, val in expected_con.items():
            assert str(con.get(k, "")).lower() == val, f"conservatory.{k} expected {val}, got {con.get(k)!r}"

        required_keys = [
            "bg", "surface", "surfaceTint", "ink", "inkSoft", "muted", "faint",
            "hairline", "hairlineSoft", "hairlineStrong", "violet", "violetDeep",
            "amber", "logoMark", "logoWordmark", "pulse", "glowA", "glowB",
        ]
        for theme_name, theme_obj in (("observatory", obs), ("conservatory", con)):
            missing_keys = [k for k in required_keys if k not in theme_obj]
            assert not missing_keys, f"{theme_name} missing tokens: {missing_keys}"
        return "observatory & conservatory tokens match canonical lyraster.com palette"

    v.check("structured", "tokens_json", check_tokens_json)

    def check_noctalia_config_and_palettes() -> str:
        cfg_raw = v.read_text("system_files/etc/xdg/noctalia/config.toml")
        skel_cfg_raw = v.read_text("system_files/etc/skel/.config/noctalia/config.toml")
        assert cfg_raw == skel_cfg_raw, (
            "etc/xdg/noctalia/config.toml and etc/skel/.config/noctalia/config.toml must match"
        )
        cfg = tomllib.loads(cfg_raw)

        assert cfg.get("shell", {}).get("font_family") == "DM Sans", "Noctalia shell.font_family must be DM Sans"
        panel = cfg.get("shell", {}).get("panel", {})
        assert panel.get("open_near_click_control_center") is True, (
            "Noctalia [shell.panel] must set open_near_click_control_center = true"
        )
        assert panel.get("control_center_position") == "top_right", (
            f"Noctalia [shell.panel] control_center_position expected 'top_right', got {panel.get('control_center_position')!r}"
        )
        assert panel.get("open_near_click_launcher") is True, (
            "Noctalia [shell.panel] must set open_near_click_launcher = true"
        )
        assert panel.get("launcher_placement") == "attached", (
            f"Noctalia [shell.panel] launcher_placement expected 'attached', got {panel.get('launcher_placement')!r}"
        )
        assert panel.get("launcher_position") == "top_left", (
            f"Noctalia [shell.panel] launcher_position expected 'top_left', got {panel.get('launcher_position')!r}"
        )
        theme = cfg.get("theme", {})
        assert theme.get("source") == "custom", f"Noctalia theme.source expected 'custom', got {theme.get('source')!r}"
        assert theme.get("custom_palette") == "Lyraster", (
            f"Noctalia theme.custom_palette expected 'Lyraster', got {theme.get('custom_palette')!r}"
        )
        assert theme.get("mode") == "dark", f"Noctalia theme.mode expected 'dark', got {theme.get('mode')!r}"
        assert theme.get("shell_mode") == "follow", "Noctalia theme.shell_mode must be 'follow'"

        bar = cfg.get("bar", {})
        assert bar.get("order") == ["default"], f"Noctalia bar.order expected ['default'], got {bar.get('order')!r}"
        bar_def = bar.get("default", {})
        assert bar_def.get("enabled") is True and bar_def.get("position") == "top", (
            "Noctalia bar.default must be enabled at top"
        )
        assert cfg.get("dock", {}).get("enabled") is False, "Noctalia [dock] enabled MUST be false"
        anim = cfg.get("shell", {}).get("animation", {})
        assert anim.get("enabled") is True and float(anim.get("speed", 0)) == 1.0, (
            f"Noctalia [shell.animation] must set enabled=true, speed=1.0, got {anim!r}"
        )
        backdrop = cfg.get("backdrop", {})
        assert backdrop.get("enabled") is True and abs(float(backdrop.get("blur_intensity", 0)) - 0.78) < 1e-6, (
            f"Noctalia [backdrop] must set enabled=true, blur_intensity=0.78, got {backdrop!r}"
        )

        wp = cfg.get("wallpaper", {})
        assert wp.get("directory") == "/usr/share/lyraster/wallpapers", "Noctalia wallpaper.directory mismatch"
        assert wp.get("directory_dark") == "/usr/share/lyraster/wallpapers/dark", "Noctalia wallpaper.directory_dark mismatch"
        assert wp.get("directory_light") == "/usr/share/lyraster/wallpapers/light", "Noctalia wallpaper.directory_light mismatch"
        assert wp.get("transition") == ["fade"] and float(wp.get("transition_duration", 0)) == 550.0, (
            f"Noctalia [wallpaper] must use fade transition (550.0ms), got {wp!r}"
        )
        assert wp.get("default", {}).get("path") == "/usr/share/lyraster/wallpapers/observatory.png", (
            "Noctalia wallpaper.default.path must be /usr/share/lyraster/wallpapers/observatory.png"
        )
        lockscreen = cfg.get("lockscreen", {})
        assert (
            lockscreen.get("transition") == ["fade"]
            and float(lockscreen.get("transition_duration", 0)) == 550.0
            and abs(float(lockscreen.get("blur_intensity", 0)) - 0.72) < 1e-6
        ), f"Noctalia [lockscreen] must configure fade (550.0ms) & blur_intensity=0.72, got {lockscreen!r}"
        hook_cmd = cfg.get("hooks", {}).get("theme_mode_changed", "")
        assert "/usr/bin/lyraster theme-sync" in hook_cmd, (
            f"Noctalia hooks.theme_mode_changed must invoke /usr/bin/lyraster theme-sync, got {hook_cmd!r}"
        )

        # Verify Control Center About LyrasterOS native local Luau plugin & config wiring
        plugins_sec = cfg.get("plugins", {})
        assert "lyraster/about" in plugins_sec.get("enabled", []), (
            "Noctalia [plugins] enabled must include 'lyraster/about'"
        )
        plugin_sources = plugins_sec.get("source", [])
        assert any(
            isinstance(src, dict)
            and src.get("kind") == "path"
            and src.get("location") == "/usr/share/lyraster/noctalia-plugins"
            and src.get("enabled") is True
            for src in plugin_sources
        ), "Noctalia [[plugins.source]] must register enabled path source /usr/share/lyraster/noctalia-plugins"
        cc_shortcuts = cfg.get("control_center", {}).get("shortcuts", [])
        shortcut_types = [s.get("type") for s in cc_shortcuts if isinstance(s, dict)]
        assert len(shortcut_types) <= 6, (
            f"Noctalia HomeTab hard-clamps control_center.shortcuts to 6 tiles; got {len(shortcut_types)}: {shortcut_types!r}"
        )
        assert "lyraster/about:about" in shortcut_types, (
            f"Noctalia [[control_center.shortcuts]] must include 'lyraster/about:about' within its <=6 slots, got {shortcut_types!r}"
        )

        plugin_manifest = tomllib.loads(
            v.read_text("system_files/usr/share/lyraster/noctalia-plugins/about/plugin.toml")
        )
        assert plugin_manifest.get("id") == "lyraster/about", "plugin.toml id must be 'lyraster/about'"
        assert plugin_manifest.get("license") == "GPL-3.0-or-later", "plugin.toml license must be GPL-3.0-or-later"
        assert int(plugin_manifest.get("plugin_api", 0)) >= 24, "plugin.toml plugin_api must be >= 24"
        assert any(
            isinstance(sc, dict) and sc.get("id") == "about" and sc.get("entry") == "shortcut.luau"
            for sc in plugin_manifest.get("shortcut", [])
        ), "plugin.toml [[shortcut]] must declare id='about', entry='shortcut.luau'"

        plugin_luau = v.read_text("system_files/usr/share/lyraster/noctalia-plugins/about/shortcut.luau")
        assert (
            "SPDX-License-Identifier: GPL-3.0-or-later" in plugin_luau
            and "/usr/bin/lyraster-about" in plugin_luau
            and "关于系统" in plugin_luau
            and '"About"' in plugin_luau
        ), "shortcut.luau missing SPDX header, /usr/bin/lyraster-about spawn, or bilingual label"

        xdg_pal_raw = v.read_text("system_files/etc/xdg/noctalia/palettes/Lyraster.json")
        skel_pal_raw = v.read_text("system_files/etc/skel/.config/noctalia/palettes/Lyraster.json")
        assert xdg_pal_raw == skel_pal_raw, (
            "etc/xdg/noctalia/palettes/Lyraster.json and etc/skel/.config/noctalia/palettes/Lyraster.json must match"
        )

        pal = json.loads(xdg_pal_raw)
        assert pal.get("version") == 2, f"Lyraster.json expected version=2, got {pal.get('version')!r}"
        assert pal.get("base") == "Lyraster", f"Lyraster.json expected base='Lyraster', got {pal.get('base')!r}"

        required_roles = (
            "surface", "surface_container", "hover", "on_surface", "on_surface_container",
            "on_hover", "primary", "on_primary", "secondary", "on_secondary",
            "tertiary", "on_tertiary", "error", "on_error", "outline", "outline_variant",
            "inverse_surface", "inverse_on_surface", "shadow",
        )

        def check_hex_tree(obj: object, prefix: str) -> None:
            if isinstance(obj, dict):
                for k, val in obj.items():
                    check_hex_tree(val, f"{prefix}.{k}")
            elif isinstance(obj, str):
                assert HEX6_RE.match(obj), f"Noctalia palette color {prefix}={obj!r} must be 6-digit #rrggbb hex"

        for mode_key, expected_vals in (
            ("dark", {"surface": "#0d0b15", "surface_container": "#141121", "primary": "#a78bfa", "secondary": "#e2a86b"}),
            ("light", {"surface": "#f6f3fa", "surface_container": "#fcfafe", "primary": "#6e4ec2", "secondary": "#bd8042"}),
        ):
            sec = pal.get(mode_key)
            assert isinstance(sec, dict), f"Lyraster.json missing {mode_key!r} object"
            missing = [r for r in required_roles if r not in sec]
            assert not missing, f"Lyraster.json {mode_key} missing Noctalia v5 roles: {missing}"
            assert isinstance(sec.get("terminal"), dict), f"Lyraster.json {mode_key} missing terminal palette"
            for role, exp in expected_vals.items():
                assert str(sec.get(role, "")).lower() == exp, f"Lyraster.json {mode_key}.{role} expected {exp}, got {sec.get(role)!r}"
            check_hex_tree(sec, mode_key)

        return "Noctalia v5 config.toml & Lyraster.json Format v2 palettes verified"

    v.check("structured", "noctalia_config_and_palettes", check_noctalia_config_and_palettes)

    def check_fcitx5_profile() -> str:
        raw = v.read_text("system_files/etc/skel/.config/fcitx5/profile")
        cp = configparser.ConfigParser(interpolation=None)
        cp.optionxform = str  # preserve case
        cp.read_string(raw)

        assert cp.has_section("Groups/0"), "fcitx5/profile missing [Groups/0]"
        assert cp.get("Groups/0", "Name", fallback=None) == "Default", "fcitx5/profile Groups/0 Name must be Default"
        assert cp.get("Groups/0", "Default Layout", fallback=None) == "us", "fcitx5/profile Default Layout must be us"
        assert cp.get("Groups/0", "DefaultIM", fallback=None) == "pinyin", "fcitx5/profile DefaultIM must be pinyin"

        items = [
            cp.get(sec, "Name", fallback="")
            for sec in cp.sections()
            if sec.startswith("Groups/0/Items/")
        ]
        assert "keyboard-us" in items and "pinyin" in items, (
            f"fcitx5/profile must include keyboard-us and pinyin items, got {items}"
        )
        assert cp.has_section("GroupOrder") and cp.get("GroupOrder", "0", fallback=None) == "Default", (
            "fcitx5/profile must define [GroupOrder] 0=Default"
        )
        return "fcitx5/profile valid INI with Default group, keyboard-us, and pinyin"

    v.check("structured", "fcitx5_profile_ini", check_fcitx5_profile)

    def check_firefox_policies() -> str:
        raw = v.read_text("system_files/usr/lib64/firefox/distribution/policies.json")
        data = json.loads(raw)
        policies = data.get("policies", {})
        assert isinstance(policies, dict), "policies.json missing 'policies' object"
        assert policies.get("Homepage", {}).get("URL") == "about:blank", (
            f"Expected Homepage.URL == 'about:blank', got {policies.get('Homepage')}"
        )
        assert policies.get("SearchEngines", {}).get("Default") == "Bing", (
            f"Expected SearchEngines.Default == 'Bing', got {policies.get('SearchEngines')}"
        )
        assert policies.get("NewTabPage") is False, f"Expected NewTabPage == false, got {policies.get('NewTabPage')!r}"
        assert policies.get("OverrideFirstRunPage") == "", (
            f"Expected OverrideFirstRunPage == '', got {policies.get('OverrideFirstRunPage')!r}"
        )
        return "Firefox policies: about:blank, Bing default search, NewTabPage=false"

    v.check("structured", "firefox_policies_json", check_firefox_policies)

    def check_fastfetch_jsonc() -> str:
        raw = v.read_text("system_files/etc/skel/.config/fastfetch/config.jsonc")
        stripped = strip_jsonc_comments(raw)
        data = json.loads(stripped)
        assert isinstance(data, dict), "fastfetch config.jsonc must parse to JSON object"
        assert data.get("logo", {}).get("source") == "/usr/share/lyraster/branding/logo.ascii", (
            "fastfetch logo.source must be /usr/share/lyraster/branding/logo.ascii"
        )
        assert data.get("display", {}).get("disableLinewrap") is True, (
            "fastfetch display.disableLinewrap must be true so tiled windows never wrap through the ASCII logo"
        )
        modules = data.get("modules", [])
        assert isinstance(modules, list) and modules, "fastfetch config must define modules list"
        mod_types = {m if isinstance(m, str) else m.get("type") for m in modules}
        assert "os" in mod_types, "fastfetch modules must include 'os'"
        assert "packages" in mod_types and "disk" in mod_types, "fastfetch modules must include 'packages' and 'disk'"

        custom_keys = [m.get("key") for m in modules if isinstance(m, dict)]
        assert "Distro" not in custom_keys, "fastfetch modules must NOT contain duplicate 'Distro' entry"
        version_mod = next((m for m in modules if isinstance(m, dict) and m.get("key") == "Version"), None)
        assert version_mod is not None and (
            version_mod.get("format") == "LYR-01 Arpeggio"
            or (version_mod.get("type") == "command" and "os-release" in str(version_mod.get("text", "")))
        ), f"fastfetch must define dynamic os-release Version module, got {version_mod!r}"
        return "fastfetch config.jsonc valid (OS, dynamic Version, packages, disk, no duplicate Distro)"

    v.check("structured", "fastfetch_config_jsonc", check_fastfetch_jsonc)

    def check_bib_iso_toml() -> str:
        raw = v.read_text("bib/iso.toml")
        data = tomllib.loads(raw)
        installer = data.get("customizations", {}).get("installer", {})
        modules = installer.get("modules", {}).get("enable", [])
        assert "org.fedoraproject.Anaconda.Modules.Localization" in modules, (
            "bib/iso.toml must enable Localization module"
        )
        assert "org.fedoraproject.Anaconda.Modules.Timezone" in modules, (
            "bib/iso.toml must enable Timezone module"
        )
        ks = installer.get("kickstart", {})
        ks_contents = ks.get("contents", "")
        assert "%anaconda" not in ks_contents, (
            "bib/iso.toml must NOT use legacy %anaconda section (removed in Fedora 44 pykickstart)"
        )
        assert "%post --erroronfail" not in ks_contents and "%post" in ks_contents, (
            "bib/iso.toml kickstart must use %post (not %post --erroronfail)"
        )
        assert "restorecon /etc/fstab" in ks_contents, (
            "bib/iso.toml %post must restorecon /etc/fstab after rewriting it"
        )
        rebrand_txt = v.read_text("scripts/rebrand-iso.sh")
        assert "etc/security/pwquality.conf" in rebrand_txt, (
            "scripts/rebrand-iso.sh must relax etc/security/pwquality.conf inside product.img"
        )
        assert "user" not in data.get("customizations", {}), (
            "bib/iso.toml MUST NOT define customizations.user"
        )
        return "bib/iso.toml valid TOML with Localization/Timezone modules (no %anaconda) & product.img pwquality"

    v.check("structured", "bib_iso_toml", check_bib_iso_toml)

    def check_bib_vm_toml() -> str:
        raw = v.read_text("bib/vm.toml")
        data = tomllib.loads(raw)
        users = data.get("customizations", {}).get("user", [])
        assert isinstance(users, list) and users, "bib/vm.toml must define [[customizations.user]]"
        vega = next((u for u in users if u.get("name") == "vega"), None)
        assert vega is not None, "bib/vm.toml must define user 'vega'"
        assert "wheel" in vega.get("groups", []), "vega must belong to 'wheel' group"
        assert vega.get("shell") == "/usr/bin/zsh", f"vega shell must be /usr/bin/zsh, got {vega.get('shell')!r}"
        pw_hash = vega.get("password", "")
        assert isinstance(pw_hash, str) and pw_hash.startswith("$6$"), (
            f"vega password must be SHA-512 ($6$) crypt hash, got {pw_hash!r}"
        )
        parts = pw_hash.split("$")
        assert len(parts) >= 4, f"Malformed $6$ crypt hash: {pw_hash!r}"
        salt = parts[2]
        proc = subprocess.run(
            ["openssl", "passwd", "-6", "-salt", salt, "vega-arpeggio"],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            assert proc.stdout.strip() == pw_hash, (
                f"bib/vm.toml password hash does not verify against 'vega-arpeggio' (got {proc.stdout.strip()})"
            )
        arpeggio_doc = v.read_text("docs/arpeggio.md")
        assert "vega" in arpeggio_doc and "vega-arpeggio" in arpeggio_doc, (
            "docs/arpeggio.md must document 'vega' and password 'vega-arpeggio'"
        )
        return "bib/vm.toml defines vega (wheel, /usr/bin/zsh, verified $6$ hash) & docs/arpeggio.md documents it"

    v.check("structured", "bib_vm_toml", check_bib_vm_toml)

    def check_workflows_yaml() -> str:
        img_path = v.p(".github/workflows/build-image.yml")
        nvidia_path = v.p(".github/workflows/build-nvidia.yml")
        disk_path = v.p(".github/workflows/build-disk-images.yml")
        img_yml = load_yaml_file(img_path)
        nvidia_yml = load_yaml_file(nvidia_path)
        disk_yml = load_yaml_file(disk_path)
        img_text = img_path.read_text(encoding="utf-8")
        nvidia_text = nvidia_path.read_text(encoding="utf-8")
        disk_text = disk_path.read_text(encoding="utf-8")

        for label, yml, text in (("build-image.yml", img_yml, img_text), ("build-disk-images.yml", disk_yml, disk_text)):
            assert "jobs" in yml and isinstance(yml["jobs"], dict), f"{label} missing jobs"
            if label == "build-image.yml":
                assert "ubuntu-latest" in text, f"{label} missing x86_64 runner ubuntu-latest"
            else:
                assert "ubuntu-24.04" in text or "ubuntu-latest" in text, (
                    f"{label} missing x86_64 runner (ubuntu-24.04 or ubuntu-latest)"
                )
            assert "ubuntu-24.04-arm" in text, f"{label} missing aarch64 runner ubuntu-24.04-arm"
            wf_env = yml.get("env", {}) if isinstance(yml.get("env"), dict) else {}
            resolved_image = (
                f"{wf_env.get('REGISTRY', '')}/{wf_env.get('IMAGE_NAME', '')}"
                if "REGISTRY" in wf_env and "IMAGE_NAME" in wf_env
                else ""
            )
            has_ghcr_ref = (
                "ghcr.io/lyraster/lyrasteros" in text
                or (
                    resolved_image == "ghcr.io/lyraster/lyrasteros"
                    and "${{ env.REGISTRY }}/${{ env.IMAGE_NAME }}" in text
                )
            )
            assert has_ghcr_ref, f"{label} missing ghcr.io/lyraster/lyrasteros"

        assert ":latest" in img_text, "build-image.yml must publish :latest tag"
        assert "tests/run_checks.sh" in img_text, "build-image.yml must run tests/run_checks.sh before building"
        assert ":${tag_lower}" in img_text, "build-image.yml must publish release tags dynamically via ${tag_lower}"
        assert "codename_tag" in img_text and ":${codename_tag}" in img_text and "VERSION_CODENAME" in img_text, (
            "build-image.yml must support symmetric codename tag publishing (codename_tag / VERSION_CODENAME)"
        )
        assert 'IMAGE_NAME }}:lyr-01"' not in img_text, (
            "build-image.yml must NOT unconditionally overwrite :lyr-01 on every run"
        )
        assert "podman manifest" in img_text, "build-image.yml must create/push multi-arch podman manifest"
        assert "linux/amd64" in img_text and "linux/arm64" in img_text, (
            "build-image.yml must build linux/amd64 and linux/arm64"
        )
        containerfile_text = v.read_text("Containerfile")
        assert "bootc container lint" in containerfile_text or "bootc container lint" in img_text, (
            "bootc container lint must be executed in Containerfile or build-image.yml"
        )

        # Verify NVIDIA Open x86_64 child workflow
        assert "jobs" in nvidia_yml and isinstance(nvidia_yml["jobs"], dict), "build-nvidia.yml missing jobs"
        on_section = nvidia_yml.get("on", nvidia_yml.get(True, {}))
        assert isinstance(on_section, dict) and list(on_section.keys()) == ["workflow_dispatch"], (
            f"build-nvidia.yml must trigger ONLY on workflow_dispatch, got {on_section!r}"
        )
        for needle in (
            "tests/run_checks.sh",
            "Containerfile.nvidia",
            "--platform linux/amd64",
            "bootc container lint",
            "nvidia*.ko*",
            "/usr/share/lyraster/gpu-variant",
            "xorg-x11-drv-nvidia-power",
            "libva-nvidia-driver",
            "/usr/bin/prime-run",
            "/usr/lib/systemd/user-environment-generators/20-lyraster-gpu",
            "nvidia-suspend.service",
            ":${codename_lower}",
            ":nvidia",
        ):
            assert needle in nvidia_text, f"build-nvidia.yml missing expected contract {needle!r}"

        assert "ghcr.io/osbuild/bootc-image-builder" in disk_text, (
            "build-disk-images.yml must use ghcr.io/osbuild/bootc-image-builder"
        )
        assert "anaconda-iso" in disk_text and "qcow2" in disk_text, (
            "build-disk-images.yml must build both anaconda-iso and qcow2"
        )
        assert "iso.toml" in disk_text and "vm.toml" in disk_text, (
            "build-disk-images.yml must reference iso.toml and vm.toml"
        )
        assert "--rootfs xfs" in disk_text and "--local" in disk_text, (
            "build-disk-images.yml must pass --local --rootfs xfs to bootc-image-builder"
        )
        assert "!contains(inputs.image_tag || '', 'nvidia')" in disk_text, (
            "build-disk-images.yml must skip aarch64 jobs when inputs.image_tag contains 'nvidia'"
        )
        assert not re.search(r"podman\s+run[^\n]*\s-it(\s|$)", disk_text), (
            "build-disk-images.yml must not pass -it to podman run in CI"
        )
        has_prefix = (
            "LyrasterOS-LYR-01-Arpeggio-" in disk_text
            or ("LYR-01-Arpeggio" in disk_text and "ARTIFACT_PREFIX" in disk_text)
        )
        has_literal_4 = all(
            fname in disk_text
            for fname in (
                "LyrasterOS-LYR-01-Arpeggio-aarch64.iso",
                "LyrasterOS-LYR-01-Arpeggio-x86_64.iso",
                "LyrasterOS-LYR-01-Arpeggio-aarch64.qcow2.zst",
                "LyrasterOS-LYR-01-Arpeggio-x86_64.qcow2.zst",
            )
        )
        has_matrix_4 = (
            has_prefix
            and ("x86_64" in disk_text and "aarch64" in disk_text)
            and (".iso" in disk_text and ".qcow2.zst" in disk_text)
        )
        assert has_literal_4 or has_matrix_4, (
            "build-disk-images.yml must produce the 4 dual-arch ISO and QCOW2 artifacts"
        )
        assert "SHA256SUMS" in disk_text, "build-disk-images.yml must generate SHA256SUMS"
        return "All 3 GitHub Actions workflows (image, nvidia, disk-images) valid YAML and satisfy GHCR & BIB contracts"

    v.check("structured", "github_workflows_yaml", check_workflows_yaml)

    # ------------------------------------------------------------------
    # 4. Cross-Component Contracts
    # ------------------------------------------------------------------
    def check_containerfile_and_build_scripts() -> str:
        cf = v.read_text("Containerfile")
        assert re.search(r"^\s*ARG\s+FEDORA_VERSION=44\b", cf, re.MULTILINE), (
            "Containerfile must set ARG FEDORA_VERSION=44"
        )
        assert "FROM quay.io/fedora/fedora-bootc:${FEDORA_VERSION} AS niri-builder" in cf, (
            "Containerfile must build patched Niri in isolated multi-stage niri-builder stage"
        )
        for stage_step in (
            "/tmp/build_files/00-build-niri.sh deps",
            "/tmp/build_files/00-build-niri.sh prepare",
            "/tmp/build_files/00-build-niri.sh build",
            "COPY build_files/01-packages.sh /tmp/build_files/01-packages.sh",
            "COPY --from=niri-builder /out/niri /usr/bin/niri",
        ):
            assert stage_step in cf, f"Containerfile missing 3-layer cache step: {stage_step!r}"
        assert cf.index("COPY --from=niri-builder /out/niri /usr/bin/niri") > cf.index("03-system-setup.sh"), (
            "Containerfile must overlay /out/niri AFTER 03-system-setup.sh so patch edits skip Stage 2"
        )
        assert "FROM quay.io/fedora/fedora-bootc:${FEDORA_VERSION}" in cf, (
            "Containerfile must use FROM quay.io/fedora/fedora-bootc:${FEDORA_VERSION}"
        )
        assert "bootc container lint" in cf, "Containerfile must end with RUN bootc container lint"
        assert "COPY system_files/ /" in cf or "COPY system_files /" in cf, (
            "Containerfile must COPY system_files/ to /"
        )
        assert "05-clash-verge.sh" in cf, "Containerfile must invoke build_files/05-clash-verge.sh"
        assert "/usr/bin/lyraster-switcher" not in cf, (
            "Containerfile must not reference removed external /usr/bin/lyraster-switcher"
        )
        for exec_bin in (
            "/usr/bin/lyraster-about",
            "/usr/bin/lyraster-curated",
            "/usr/libexec/lyraster-os-release-sync",
            "/usr/libexec/lyraster-niri-session",
        ):
            assert exec_bin in cf, f"Containerfile must chmod +x {exec_bin}"
        cignore = v.read_text(".containerignore")
        assert len(cignore.strip()) > 0, ".containerignore must exist and be non-empty"
        assert ".DS_Store" in cignore, ".containerignore must exclude .DS_Store"

        p1 = v.read_text("build_files/01-packages.sh")
        assert "dnf5-plugins" in p1, "01-packages.sh must install dnf5-plugins before copr enable"
        assert "rpmfusion-free-release" in p1 and "rpmfusion-nonfree-release" in p1, (
            "01-packages.sh must enable RPM Fusion Free & Nonfree release repositories"
        )
        for copr in ("yalter/niri", "lihaohong/yazi", "tofik/nwg-shell"):
            assert copr in p1, f"01-packages.sh missing COPR repo {copr}"
        assert "errornointernet/quickshell" not in p1 and not re.search(r"\bquickshell\b", p1), (
            "01-packages.sh must not reference quickshell or errornointernet/quickshell"
        )
        required_pkgs = (
            "noctalia", "niri", "xwayland-satellite", "greetd", "tuigreet",
            "xdg-desktop-portal", "xdg-desktop-portal-gtk", "xdg-desktop-portal-gnome",
            "wl-clipboard", "cliphist", "mate-polkit", "librsvg2-tools", "pam",
            "nwg-displays", "pavucontrol", "blueman", "nm-connection-editor",
            "fcitx5", "fcitx5-chinese-addons", "fcitx5-configtool", "fcitx5-gtk3", "fcitx5-gtk4", "fcitx5-qt6",
            "firefox", "nautilus", "gvfs", "file-roller", "loupe",
            "gnome-text-editor", "gnome-calculator", "gtk4", "libadwaita", "python3-gobject",
            "kitty", "zsh", "fish", "yazi", "neovim", "fastfetch", "btop", "git", "ripgrep", "fd-find",
            "distrobox", "flatpak", "plymouth-plugin-script", "pipewire-utils", "xorriso", "cpio",
            "firewalld", "zram-generator-defaults", "xdg-user-dirs", "procps-ng", "file",
            "switcheroo-control",
            "glibc-langpack-en", "glibc-langpack-zh", "glibc-langpack-ja", "glibc-langpack-ko",
            "google-noto-sans-bengali-vf-fonts", "google-noto-sans-devanagari-vf-fonts",
            # Multi-arch hardware video codecs (RPM Fusion Free + Fedora)
            "ffmpeg", "mesa-va-drivers-freeworld",
            "gstreamer1-plugins-good", "gstreamer1-plugins-bad-free",
            "gstreamer1-plugins-bad-freeworld", "gstreamer1-plugins-ugly",
            "gstreamer1-plugin-libav", "libva-utils",
            # x86_64-only Intel VA-API driver and Steam udev rules
            "intel-media-driver", "steam-devices",
        )
        tokens = set(re.findall(r"[A-Za-z0-9_+.-]+", p1))
        missing_pkgs = [pkg for pkg in required_pkgs if pkg not in tokens]
        assert not missing_pkgs, f"01-packages.sh missing required packages: {missing_pkgs}"
        assert 'if [ "$(uname -m)" = "x86_64" ]; then' in p1, (
            "01-packages.sh must gate intel-media-driver and steam-devices to x86_64 only"
        )
        for slimmed in ("libreoffice-writer", "gnome-software", "showtime", "papers", "gnome-system-monitor", "gtk4-layer-shell"):
            assert slimmed not in tokens, f"01-packages.sh should not include {slimmed}"

        # Verify Lyraster Curated (Lyraster 精选) catalog (12 multi-arch + Steam x86_64), GTK4 apps, icons & desktop entries
        curated_catalog = json.loads(v.read_text("system_files/usr/share/lyraster/curated-apps.json"))
        curated_apps_by_id = {
            app["id"]: app
            for grp in curated_catalog.get("groups", [])
            for app in grp.get("apps", [])
        }
        expected_base_curated = (
            "libreoffice", "papers", "apostrophe",
            "showtime", "amberol",
            "resources", "warehouse", "flatseal", "localsend",
            "homebrew", "boxbuddy", "vscodium",
        )
        assert len(curated_apps_by_id) == 13, (
            f"curated-apps.json expected 13 apps (12 multi-arch + steam x86_64), got {len(curated_apps_by_id)}: {sorted(curated_apps_by_id)}"
        )
        for cid in expected_base_curated:
            assert cid in curated_apps_by_id, f"curated-apps.json missing curated app '{cid}'"
            assert not curated_apps_by_id[cid].get("arches"), f"base app '{cid}' should be available on all arches"
        assert "steam" in curated_apps_by_id, "curated-apps.json missing x86_64 app 'steam'"
        steam_app = curated_apps_by_id["steam"]
        assert steam_app.get("ref") == "com.valvesoftware.Steam", f"steam ref mismatch: {steam_app!r}"
        assert steam_app.get("arches") == ["x86_64"], f"steam must set arches=['x86_64'], got {steam_app.get('arches')!r}"
        paren_chars = ("(", ")", "（", "）")
        for grp in curated_catalog.get("groups", []):
            for field in ("title_zh", "title_en"):
                val = str(grp.get(field, ""))
                assert not any(ch in val for ch in paren_chars), (
                    f"curated-apps.json group {grp.get('id')}.{field} must not contain parentheses: {val!r}"
                )
            for app in grp.get("apps", []):
                for field in ("name", "summary_zh", "summary_en"):
                    val = str(app.get(field, ""))
                    assert not any(ch in val for ch in paren_chars), (
                        f"curated-apps.json app {app.get('id')}.{field} must not contain parentheses: {val!r}"
                    )
        curated_py = v.read_text("system_files/usr/bin/lyraster-curated")
        assert (
            "Adw" in curated_py
            and "GPL-3.0-or-later" in curated_py
            and "help-about-symbolic" in curated_py
            and "GLib.markup_escape_text" in curated_py
            and "_FLATPAK_LOCK" in curated_py
            and "HOMEBREW_INSTALL_SHA256" in curated_py
            and 'env["HOMEBREW_NO_SUDO"] = "1"' in curated_py
            and "LYRASTER_ARCH" in curated_py
            and "filter_catalog_for_arch" in curated_py
        ), "lyraster-curated missing Adw, markup escaping, Flatpak lock, Homebrew hardening, or arch filtering"
        curated_desktop = v.read_text("system_files/usr/share/applications/com.lyraster.Curated.desktop")
        assert (
            "Lyraster 精选" in curated_desktop
            and "/usr/bin/lyraster-curated" in curated_desktop
            and "Icon=com.lyraster.Curated" in curated_desktop
            and "Comment=Curated apps and tools for LyrasterOS" in curated_desktop
            and "Comment[zh_CN]=LyrasterOS 精选应用与工具" in curated_desktop
        ), "com.lyraster.Curated.desktop missing required fields, clean Comment, or Icon=com.lyraster.Curated"
        assert "homebrew" not in curated_desktop.lower() and "flatpak" not in curated_desktop.lower(), (
            "com.lyraster.Curated.desktop must not mention Homebrew or Flatpak"
        )

        about_py = v.read_text("system_files/usr/bin/lyraster-about")
        assert (
            "Adw" in about_py
            and "GPL-3.0-or-later" in about_py
            and "--text" in about_py
            and "All Rights Reserved" in about_py
            and "保留所有权利" in about_py
            and "Lyraster官网" in about_py
            and "Lyraster Official Site" in about_py
            and "go-next-symbolic" in about_py
            and "external-link-symbolic" not in about_py
        ), "lyraster-about must use Adw, GPL-3.0-or-later, --text, layered license, Lyraster官网/Official Site, and go-next-symbolic"
        assert not v.p("system_files/usr/share/applications/com.lyraster.About.desktop").exists(), (
            "com.lyraster.About.desktop must NOT exist (About is accessed inside Lyraster Curated and via CLI)"
        )

        assert not v.p("system_files/usr/bin/lyraster-switcher").exists(), (
            "Removed external system_files/usr/bin/lyraster-switcher must NOT exist"
        )
        assert not v.p("system_files/usr/lib/systemd/user/lyraster-switcher.service").exists(), (
            "Removed external system_files/usr/lib/systemd/user/lyraster-switcher.service must NOT exist"
        )

        p0 = v.read_text("build_files/00-build-niri.sh")
        for needle in (
            "SPDX-License-Identifier: GPL-3.0-or-later",
            "sources.env",
            "NIRI_TARBALL_SHA256",
            "sha256sum -c",
            "patch -p1 --batch --forward",
            "cargo build --release --locked",
            "strip --strip-debug /out/niri",
            "cmd_deps()",
            "cmd_prepare()",
            "cmd_build()",
            "/out/niri",
        ):
            assert needle in p0, f"00-build-niri.sh missing expected contract {needle!r}"

        build_local = v.read_text("scripts/build-local-arm64.sh")
        assert "cmd_niri()" in build_local and "--target niri-builder" in build_local, (
            "scripts/build-local-arm64.sh must expose fast incremental 'niri' subcommand targeting niri-builder"
        )

        niri_patch = v.read_text("patches/niri/0001-lyraster-switcher3d.patch")
        for needle in (
            "perspective_card.frag",
            "src/ui/switcher3d.rs",
            "ProgramType::PerspectiveCard",
            "CubicBezier(0.22, 0.88, 0.32, 1.0)",
            "CubicBezier(0.20, 0.72, 0.28, 1.0)",
            "OPEN_DURATION_MS: u64 = 360",
            "CLOSE_DURATION_MS: u64 = 320",
            "STEP_DURATION_MS: u64 = 340",
            "CASCADE_PULL_DURATION_MS: u64 = 340",
            "MORPH_DURATION_MS: u64 = 420",
            "CAMERA_FOLLOW_DURATION_MS: u64 = 320",
            "LINEAR_WRAP_DURATION_MS: u64 = 420",
            "SWAP_COMP_DURATION_MS: u64 = 280",
            "u_uv_rect",
            "u_plate_alpha",
            "compute_window_uv_rect",
            "lyraster_gentle_curve",
            "compute_arcade_pose_at_d_unclamped",
            "compute_cascade_pose_at_slot_unclamped",
            "compute_cascade_pose_with_pull",
            "CASCADE_DRAG_PULL_OUT_MULT: f64 = 0.16",
            "CASCADE_RECEDE_MULT: f64 = 0.68",
            "CASCADE_RECEDE_OPEN_MS: u64 = 240",
            "CASCADE_RECEDE_CLOSE_MS: u64 = 280",
            "CASCADE_RECEDE_CLEAR_T: f64 = 0.88",
            "cascade_recede_hold_until_settle",
            "compute_cascade_groove_4dof_swap_reanchor",
            "adjust_cascade_edge_pan_anchor_x",
            "ARCADE_FOV_WIDTH_MULT: f64 = 1.55",
            "effective_fov_d",
            "effective_fov_d_with_wing",
            "ARCADE_WING_EXPAND_MS: u64 = 280",
            "resolve_arcade_slot_drop_focus_idx",
            "ArcadeExpandedWingLayout",
            "compute_arcade_expanded_wing_layout",
            "compute_arcade_expanded_wing_pose",
            "compute_arcade_stage_pose_with_wing",
            "compute_cascade_max_inner_world_dx",
            "apply_cascade_groove_drag_to_pose_signed",
            "compute_cascade_groove_4dof_swap_reanchor_signed",
            "collapse_arcade_wing",
            "pointer_button_down_with_code",
            "hovering_hero_center",
            "resolve_hud_hint",
            "resolve_hud_display_index",
            "resolve_post_reorder_focus_idx",
            "matches_pressed_button",
            "adjust_indices_on_remove",
            "adjust_drag_orig_on_remove",
            "compute_restored_order_from_orig",
            "orig_order",
            "compute_edge_pan_scroll_delta",
            "advance_drag_edge_pan",
            "keep_front_while_settling",
            "sync_cascade_pull_anims",
            "cascade_camera_slot",
            "cascade_visual_center_dx",
            "CASCADE_PULL_OUT_MULT: f64 = 0.12",
            "apply_cascade_neighbor_pull_suppression",
            "apply_cascade_pull_hold_to_pose",
            "release_cascade_pull_holds",
            "release_single_cascade_pull_hold",
            "blend_open_close_pose",
            "compute_morphed_stage_pose",
            "CASCADE_STEP_X_MULT: f64 = 0.30",
            "cascade_drag_slot_span",
            "accumulate_finger_scroll",
            "handle_finger_scroll",
            "AxisSource::Finger",
            "window_mru_ui.is_open() || self.niri.switcher3d.active_output().is_some()",
            "compute_post_swap_camera_target",
            "should_recess_displaced_flank",
            "apply_flank_recess_blend",
            "unclamped: bool",
            "struct SlotOffset",
            "SLOT_OFFSET_DURATION_MS: u64 = 320",
            "DROP_SETTLE_DURATION_MS: u64 = 300",
            "set_arcade_size_override",
            "arcade_configure_size",
            "u_prev_tex",
            "u_crossfade",
            "u_plate_color",
            "ARCADE_ANGLE_DEG: f64 = 46.0",
            "ARCADE_STEP1_X_MULT: f64 = 0.54",
            "CASCADE_ANGLE_DEG: f64 = 38.0",
            "cascade_uniform_card_size",
            "switcher3d_active",
            "is_active_on",
            "reorder_columns_by",
            "original_desktop_size",
            "resolve_hud_title",
            "can_start_crossfade",
            "DRAG_THRESHOLD_PX",
            "pointer_button_down",
            "drop_settle",
            "u_exit_alpha",
            "u_is_light",
            "depth_dim_for_theme",
            "snap_view_animations_for_output",
            "OffscreenCommitSig",
            "compute_4dof_swap_reanchor",
            "try_swap_visual_slot",
            "finish_or_cancel_drag",
            "can_trigger_arcade_reflow",
            "hud_target_index",
            "drag_card_active_highlight",
            "resolve_arcade_configure_size",
            "force_close_switcher3d",
            "should_close_on_output_resize",
            "queue_redraw_switcher3d_output",
            "should_block_out",
            "transition_request_size_once_on_arcade_restore",
            "drag_rail_slot_span",
            "compute_fractional_scroll_settle_target",
            "apply_drop_settle_to_pose",
            "fold_regrab_compensation",
            "ArcadeNext",
            "ArcadePrev",
            "CascadeNext",
            "CascadePrev",
            "ToggleArcade",
            "ToggleCascade",
        ):
            assert needle in niri_patch, f"0001-lyraster-switcher3d.patch missing expected contract {needle!r}"
        assert "CASCADE_EXIT_RIGHT_MAX_D" not in niri_patch, (
            "0001-lyraster-switcher3d.patch must NOT hide right-edge Cascade cards (CASCADE_EXIT_RIGHT_MAX_D must be absent)"
        )
        assert "CASCADE_DRAG_TIEBREAK_Z_FRAC" not in niri_patch, (
            "0001-lyraster-switcher3d.patch must NOT use CASCADE_DRAG_TIEBREAK_Z_FRAC (R9-1: zero nudge/release Z-flip)"
        )
        assert "CASCADE_SPREAD_OPEN_MS" not in niri_patch, (
            "0001-lyraster-switcher3d.patch must NOT contain removed flat Drag-Spread Shelf (CASCADE_SPREAD_OPEN_MS)"
        )
        assert (
            "ARCADE_FLANK_YIELD_OPEN_MS" not in niri_patch
            and "arcade_flank_yield" not in niri_patch
            and "apply_arcade_sticky_drag_to_pose" not in niri_patch
        ), "0001-lyraster-switcher3d.patch must NOT contain removed legacy Arcade flank-yield / flattening drag code"
        assert (
            "ARCADE_DRAW_SCALE" not in niri_patch
            and "apply_arcade_draw_lane_to_pose" not in niri_patch
        ), "0001-lyraster-switcher3d.patch must NOT contain removed Plan A split-lane Arcade drag code"
        assert (
            "ARCADE_WING_FRONT_SORT_DEPTH" not in niri_patch
            and "ARCADE_HERO_GROOVE_RECEDE_Z_FRAC" not in niri_patch
            and "arcade_rail_screen_x" not in niri_patch
            and "arcade_screen_x_to_u" not in niri_patch
            and "ARCADE_BG_DOF_Z_FRAC" not in niri_patch
            and "desired_arcade_wing_reveal" not in niri_patch
            and "compute_arcade_groove_drag_pose" not in niri_patch
        ), "0001-lyraster-switcher3d.patch must NOT contain removed legacy Arcade absolute-X rail-drag / DoF code"
        assert (
            "pointer_right_button_down" not in niri_patch
            and "cancel_picked_drag" not in niri_patch
            and "drop_picked_card" not in niri_patch
            and "is_picked_mode" not in niri_patch
            and "is_left_pointer_active" not in niri_patch
        ), "0001-lyraster-switcher3d.patch must NOT contain removed right-click / two-finger Pick & Drop APIs"

        # Verify hicolor icons & app-icon.png dimensions
        for icon_rel, expected_dim in (
            ("system_files/usr/share/icons/hicolor/128x128/apps/com.lyraster.Curated.png", 128),
            ("system_files/usr/share/icons/hicolor/256x256/apps/com.lyraster.Curated.png", 256),
            ("system_files/usr/share/icons/hicolor/512x512/apps/com.lyraster.Curated.png", 512),
            ("system_files/usr/share/lyraster/branding/app-icon.png", 512),
        ):
            raw_icon = v.p(icon_rel).read_bytes()
            assert raw_icon[:8] == b"\x89PNG\r\n\x1a\n", f"{icon_rel} is not a valid PNG"
            iw, ih = struct.unpack(">II", raw_icon[16:24])
            assert (iw, ih) == (expected_dim, expected_dim), (
                f"{icon_rel} expected {expected_dim}x{expected_dim}, got {iw}x{ih}"
            )

        p3 = v.read_text("build_files/03-system-setup.sh")
        assert "plymouth-set-default-theme lyraster" in p3, "03-system-setup.sh must set plymouth theme lyraster"
        assert "--no-hostonly" in p3 and "dracut" in p3, "03-system-setup.sh must regenerate initramfs with dracut --no-hostonly"
        assert "/usr/share/lyraster/flathub.flatpakrepo" in p3 and "sha256sum -c" in p3, (
            "03-system-setup.sh must verify vendored /usr/share/lyraster/flathub.flatpakrepo with sha256sum -c"
        )
        assert "curl" not in p3, (
            "03-system-setup.sh must verify the vendored flathub.flatpakrepo offline (no curl at build time)"
        )
        assert "flatpak remote-add" not in p3, (
            "03-system-setup.sh must NOT run flatpak remote-add (violates bootc lint /var hygiene)"
        )
        assert "firewalld.service" in p3 and "lyraster-os-release-sync.service" in p3 and "switcheroo-control.service" in p3, (
            "03-system-setup.sh must enable firewalld.service, switcheroo-control.service, and lyraster-os-release-sync.service"
        )
        assert "lyraster-switcher.service" not in p3, (
            "03-system-setup.sh must not reference removed lyraster-switcher.service"
        )
        assert "systemctl mask rpm-ostree-countme.timer rpm-ostree-countme.service" in p3, (
            "03-system-setup.sh must mask rpm-ostree-countme.timer and rpm-ostree-countme.service"
        )
        assert "SHELL=/usr/bin/zsh" in p3, "03-system-setup.sh must set SHELL=/usr/bin/zsh in /etc/default/useradd"
        assert "graphical.target" in p3, "03-system-setup.sh must set default graphical.target"
        assert "gtk-update-icon-cache" in p3 or "gtk4-update-icon-cache" in p3, (
            "03-system-setup.sh must refresh hicolor icon cache"
        )

        sources_env = v.read_text("build_files/sources.env")
        for key in (
            "CLASH_VERGE_RPM_X86_64_SHA256",
            "CLASH_VERGE_RPM_AARCH64_SHA256",
            "CORMORANT_REG_SHA256",
            "DMSANS_SHA256",
            "FLATHUB_REPO_SHA256",
            "HOMEBREW_INSTALL_SHA256",
            "NIRI_TARBALL_SHA256",
        ):
            assert re.search(rf'^{key}="[0-9a-f]{{64}}"$', sources_env, re.MULTILINE), (
                f"build_files/sources.env missing valid 64-hex SHA-256 for {key}"
            )
        m_flathub = re.search(r'^FLATHUB_REPO_SHA256="([0-9a-f]{64})"$', sources_env, re.MULTILINE)
        assert m_flathub is not None
        actual_flathub_sha = hashlib.sha256(
            v.p("system_files/usr/share/lyraster/flathub.flatpakrepo").read_bytes()
        ).hexdigest()
        assert actual_flathub_sha == m_flathub.group(1), (
            f"vendored flathub.flatpakrepo SHA-256 mismatch: {actual_flathub_sha} != {m_flathub.group(1)}"
        )

        p5 = v.read_text("build_files/05-clash-verge.sh")
        for needle in (
            "sources.env",
            "sha256sum -c",
            "verge-mihomo",
            "setcap",
            "cap_net_admin,cap_net_bind_service+ep",
            "WEBKIT_DISABLE_DMABUF_RENDERER=1",
        ):
            assert needle in p5, f"05-clash-verge.sh missing expected Clash Verge Rev contract {needle!r}"
        assert "cap_dac_override" not in p5, (
            "05-clash-verge.sh MUST NOT grant cap_dac_override on verge-mihomo (privilege escalation risk)"
        )
        return "Containerfile, build_files/01..05 (incl. RPM Fusion codecs), sources.env SHA-256, 13 curated apps, About app, and icons verified"

    v.check("contracts", "containerfile_and_build_scripts", check_containerfile_and_build_scripts)

    def check_nvidia_open_variant() -> str:
        cf_nv = v.read_text("Containerfile.nvidia")
        for needle in (
            "SPDX-License-Identifier: GPL-3.0-or-later",
            "ARG BASE_IMAGE=ghcr.io/lyraster/lyrasteros:arpeggio",
            "FROM ${BASE_IMAGE}",
            'org.opencontainers.image.licenses="GPL-3.0-or-later"',
            "COPY system_files_nvidia/ /",
            "/usr/bin/prime-run",
            "/usr/lib/systemd/user-environment-generators/20-lyraster-gpu",
            "build_files/06-nvidia-open.sh",
            "bootc container lint",
        ):
            assert needle in cf_nv, f"Containerfile.nvidia missing expected contract {needle!r}"

        kargs_toml = tomllib.loads(v.read_text("system_files_nvidia/usr/lib/bootc/kargs.d/20-nvidia.toml"))
        kargs_list = kargs_toml.get("kargs", [])
        for karg in (
            "rd.driver.blacklist=nouveau",
            "modprobe.blacklist=nouveau",
            "nvidia-drm.modeset=1",
            "nvidia-drm.fbdev=1",
        ):
            assert karg in kargs_list, f"20-nvidia.toml missing kernel argument {karg!r}"

        modprobe_nv = v.read_text("system_files_nvidia/usr/lib/modprobe.d/lyraster-nvidia.conf")
        for needle in (
            "blacklist nouveau",
            "options nouveau modeset=0",
            "options nvidia-drm modeset=1 fbdev=1",
            "NVreg_PreserveVideoMemoryAllocations=1",
            "NVreg_TemporaryFilePath=/var/tmp",
            "NVreg_DynamicPowerManagement=0x02",
        ):
            assert needle in modprobe_nv, f"lyraster-nvidia.conf missing {needle!r}"

        env_nv = v.read_text("system_files_nvidia/usr/lib/environment.d/20-lyraster-nvidia.conf")
        assert "NVD_BACKEND=direct" in env_nv, "20-lyraster-nvidia.conf must set NVD_BACKEND=direct"
        non_comment_env = "\n".join(
            line for line in env_nv.splitlines() if not line.lstrip().startswith("#")
        )
        assert "LIBVA_DRIVER_NAME=" not in non_comment_env, (
            "20-lyraster-nvidia.conf must NOT statically set LIBVA_DRIVER_NAME= (breaks hybrid Optimus VA-API)"
        )

        gpu_gen = v.read_text("system_files_nvidia/usr/lib/systemd/user-environment-generators/20-lyraster-gpu")
        for needle in (
            "SPDX-License-Identifier: GPL-3.0-or-later",
            "LYRASTER_DRM_SYSFS_DIR",
            "0x10de",
            "LIBVA_DRIVER_NAME=nvidia",
        ):
            assert needle in gpu_gen, f"20-lyraster-gpu missing {needle!r}"

        prime_run = v.read_text("system_files_nvidia/usr/bin/prime-run")
        for needle in (
            "SPDX-License-Identifier: GPL-3.0-or-later",
            "__NV_PRIME_RENDER_OFFLOAD=1",
            "__NV_PRIME_RENDER_OFFLOAD_PROVIDER=NVIDIA-G0",
            "__GLX_VENDOR_LIBRARY_NAME=nvidia",
            "__VK_LAYER_NV_optimus=NVIDIA_only",
            "LIBVA_DRIVER_NAME=nvidia",
            "NVD_BACKEND=direct",
        ):
            assert needle in prime_run, f"prime-run missing {needle!r}"

        p6 = v.read_text("build_files/06-nvidia-open.sh")
        for needle in (
            "SPDX-License-Identifier: GPL-3.0-or-later",
            'if [ "$ARCH" != "x86_64" ]; then',
            "%_with_kmod_nvidia_open 1",
            "/etc/rpm/macros.nvidia-kmod",
            "akmod-nvidia",
            "xorg-x11-drv-nvidia",
            "xorg-x11-drv-nvidia-cuda-libs",
            "xorg-x11-drv-nvidia-power",
            "egl-wayland",
            "libva-nvidia-driver",
            "nvidia-suspend.service",
            "nvidia-resume.service",
            "nvidia-hibernate.service",
            "nvidia-powerd.service",
            "akmods --force --kernels",
            "nvidia*.ko*",
            "depmod -a",
            "dracut --no-hostonly",
            "/usr/share/lyraster/gpu-variant",
        ):
            assert needle in p6, f"06-nvidia-open.sh missing expected NVIDIA Open contract {needle!r}"
        return "Containerfile.nvidia, 06-nvidia-open.sh, hybrid VA-API generator, prime-run, RTD3/suspend, kargs.d, and env verified"

    v.check("contracts", "nvidia_open_variant", check_nvidia_open_variant)

    def check_os_release() -> str:
        txt = v.read_text("system_files/usr/lib/os-release")
        assert re.search(r'^NAME="LyrasterOS"\s*$', txt, re.MULTILINE), 'os-release must set NAME="LyrasterOS"'
        assert re.search(r'^PRETTY_NAME="LyrasterOS"\s*$', txt, re.MULTILINE), (
            'os-release must set PRETTY_NAME="LyrasterOS"'
        )
        assert re.search(r'^VERSION="LYR-01 Arpeggio"\s*$', txt, re.MULTILINE), (
            'os-release must set VERSION="LYR-01 Arpeggio"'
        )
        assert re.search(r'^VERSION_CODENAME="Arpeggio"\s*$', txt, re.MULTILINE), (
            'os-release must set VERSION_CODENAME="Arpeggio"'
        )
        assert re.search(r'^ID=["\']?fedora["\']?\s*$', txt, re.MULTILINE), (
            "os-release must keep ID=fedora for bootc-image-builder compatibility"
        )
        assert re.search(r'^VERSION_ID=["\']?44["\']?\s*$', txt, re.MULTILINE), (
            "os-release must keep VERSION_ID=44 for bootc-image-builder compatibility"
        )
        return "os-release enforces NAME/PRETTY_NAME='LyrasterOS', VERSION='LYR-01 Arpeggio', ID=fedora, VERSION_ID=44"

    v.check("contracts", "os_release", check_os_release)

    def check_svgs_and_ascii() -> str:
        mono_raw = v.read_text("system_files/usr/share/lyraster/branding/monogram.svg")
        full_raw = v.read_text("system_files/usr/share/lyraster/branding/brand-full.svg")
        word_raw = v.read_text("system_files/usr/share/lyraster/branding/wordmark.svg")
        for name, raw, expected_vb in (
            ("monogram.svg", mono_raw, "0 0 48 48"),
            ("brand-full.svg", full_raw, "0 0 174 48"),
        ):
            assert "var(--" not in raw, f"{name} contains unresolved CSS var(--...)"
            root_el = ET.fromstring(raw)
            assert root_el.attrib.get("viewBox") == expected_vb, (
                f"{name} viewBox expected {expected_vb!r}, got {root_el.attrib.get('viewBox')!r}"
            )
            paths = root_el.findall(".//{http://www.w3.org/2000/svg}path") + root_el.findall(".//path")
            assert len(paths) >= 3, f"{name} expected at least 3 SVG paths, got {len(paths)}"

        assert "var(--" not in word_raw, "wordmark.svg contains unresolved CSS var(--...)"
        ET.fromstring(word_raw)

        logo_ascii = v.read_text("system_files/usr/share/lyraster/branding/logo.ascii").rstrip("\r\n")
        assert "L Y R A S T E R O S" not in logo_ascii, "logo.ascii must not include spaced wordmark text"
        assert logo_ascii == EXPECTED_LOGO_ASCII, (
            f"logo.ascii does not match exact 11-line pure-character monogram ({len(logo_ascii.splitlines())} lines)"
        )
        return "monogram.svg, brand-full.svg, wordmark.svg, and exact 11-line pure monogram logo.ascii valid"

    v.check("contracts", "branding_svgs_and_ascii", check_svgs_and_ascii)

    def check_plymouth() -> str:
        ply = v.read_text("system_files/usr/share/plymouth/themes/lyraster/lyraster.plymouth")
        scr = v.read_text("system_files/usr/share/plymouth/themes/lyraster/lyraster.script")
        assert "ModuleName=script" in ply, "lyraster.plymouth must use ModuleName=script"
        assert "lyraster.script" in ply, "lyraster.plymouth must reference lyraster.script"
        has_bg = (
            "#0d0b15" in scr.lower()
            or ("0.051" in scr and "0.043" in scr and "0.082" in scr)
            or ("0.05098" in scr and "0.04314" in scr and "0.08235" in scr)
        )
        assert has_bg, "lyraster.script must set #0d0b15 background"
        assert "monogram.png" in scr and "wordmark.png" in scr and "lock-prompt.png" in scr, (
            "lyraster.script must reference monogram.png, wordmark.png, and lock-prompt.png (LUKS prompt)"
        )
        return "Plymouth theme & script reference #0d0b15 canvas, monogram.png, wordmark.png, and lock-prompt.png"

    v.check("contracts", "plymouth_theme", check_plymouth)

    def check_wallpapers_4k_and_generator() -> str:
        obs_path = v.p("system_files/usr/share/lyraster/wallpapers/observatory.png")
        con_path = v.p("system_files/usr/share/lyraster/wallpapers/conservatory.png")

        ow, oh, obd, octype, omean = read_png_info_and_mean(obs_path)
        cw, ch, cbd, cctype, cmean = read_png_info_and_mean(con_path)

        assert (ow, oh) == (3840, 2160) and obd == 8 and octype == 2, (
            f"observatory.png expected 3840x2160 8-bit RGB, got {ow}x{oh} depth={obd} type={octype}"
        )
        assert (cw, ch) == (3840, 2160) and cbd == 8 and cctype == 2, (
            f"conservatory.png expected 3840x2160 8-bit RGB, got {cw}x{ch} depth={cbd} type={cctype}"
        )
        assert omean < 45.0, f"observatory.png dark mean expected < 45, got {omean:.2f}"
        assert cmean > 165.0, f"conservatory.png light mean expected > 165, got {cmean:.2f}"

        # Smoke test pure-stdlib fallback at small dims (64x36)
        gen_path = v.p("build_files/generate-wallpapers.py")
        with tempfile.TemporaryDirectory() as tmpdir:
            smoke_out = Path(tmpdir) / "wp"
            code = (
                "import runpy, sys\n"
                "gen, out = sys.argv[1], sys.argv[2]\n"
                "sys.modules['numpy'] = None\n"
                "sys.modules['PIL'] = None\n"
                "sys.argv = [gen, '--out-dir', out, '--width', '64', '--height', '36']\n"
                "runpy.run_path(gen, run_name='__main__')\n"
            )
            proc = subprocess.run(
                [sys.executable, "-c", code, str(gen_path), str(smoke_out)],
                capture_output=True,
                text=True,
                check=False,
            )
            assert proc.returncode == 0, f"generate-wallpapers.py stdlib fallback failed: {proc.stderr.strip()}"
            assert "stdlib" in proc.stdout, f"Expected stdlib backend in smoke output, got {proc.stdout!r}"
            sw_o, sh_o, _, _, smean_o = read_png_info_and_mean(smoke_out / "observatory.png")
            sw_c, sh_c, _, _, smean_c = read_png_info_and_mean(smoke_out / "conservatory.png")
            assert (sw_o, sh_o) == (64, 36) and smean_o < 45.0
            assert (sw_c, sh_c) == (64, 36) and smean_c > 165.0

        return (
            f"4K RGB PNGs verified (observatory mean={omean:.1f}, conservatory mean={cmean:.1f}) "
            "& 64x36 stdlib fallback passed"
        )

    v.check("contracts", "wallpapers_4k_and_generator", check_wallpapers_4k_and_generator)

    def check_arpeggio_synthesis_and_assets_script() -> str:
        script = v.read_text("build_files/02-fonts-and-assets.sh")
        assert "arpeggio.wav" in script, "02-fonts-and-assets.sh does not mention arpeggio.wav"
        assert "CormorantGaramond" in script and "DMSans" in script, (
            "02-fonts-and-assets.sh must download Cormorant Garamond and DM Sans fonts"
        )
        assert "monogram.png" in script and "wordmark.png" in script and "lock-prompt.png" in script, (
            "02-fonts-and-assets.sh must render monogram.png, wordmark.png, and lock-prompt.png via rsvg-convert"
        )
        assert "sha256sum -c" in script, "02-fonts-and-assets.sh must verify SHA-256 checksums for downloaded fonts"
        assert "wallpapers/dark/observatory.png" in script and "wallpapers/light/conservatory.png" in script, (
            "02-fonts-and-assets.sh must wire Noctalia dark/light wallpaper symlinks"
        )

        m = re.search(
            r"python3\s+-\s+<<\s*['\"]?([A-Za-z0-9_]+)['\"]?\s*\n(.*?)\n\1\b",
            script,
            re.DOTALL,
        )
        if not m:
            m = re.search(
                r"python3\s+<<\s*['\"]?([A-Za-z0-9_]+)['\"]?\s*\n(.*?)\n\1\b",
                script,
                re.DOTALL,
            )
        assert m is not None, "Could not locate Python heredoc for arpeggio.wav synthesis in 02-fonts-and-assets.sh"
        py_code = m.group(2)
        assert "arpeggio.wav" in py_code, "Located Python heredoc does not reference arpeggio.wav"

        with tempfile.TemporaryDirectory() as tmpdir:
            out_wav = Path(tmpdir) / "arpeggio.wav"
            patched_code = py_code.replace("/usr/share/lyraster/audio/arpeggio.wav", str(out_wav))
            patched_code = patched_code.replace("/usr/share/lyraster/audio", tmpdir)
            runner = Path(tmpdir) / "synth.py"
            runner.write_text(patched_code, encoding="utf-8")
            proc = subprocess.run([sys.executable, str(runner)], capture_output=True, text=True, check=False)
            assert proc.returncode == 0, f"arpeggio.wav synthesis script failed: {proc.stderr.strip()}"
            assert out_wav.is_file() and out_wav.stat().st_size > 1000, "Synthesized arpeggio.wav missing or tiny"
            with wave.open(str(out_wav), "rb") as wf:
                channels = wf.getnchannels()
                sampwidth = wf.getsampwidth()
                rate = wf.getframerate()
                frames = wf.getnframes()
                duration = frames / float(rate)
                assert rate == 44100, f"Expected 44100 Hz sample rate, got {rate}"
                assert sampwidth == 2, f"Expected 16-bit (2 byte) PCM, got {sampwidth}"
                assert channels in (1, 2), f"Unexpected channel count: {channels}"
                assert 1.0 <= duration <= 2.2, f"Expected ~1.5s arpeggio WAV, got {duration:.3f}s"
                pcm = wf.readframes(min(frames, 44100))
                assert any(b != 0 for b in pcm), "Synthesized WAV appears completely silent"
        return f"Extracted arpeggio.wav synthesis ({rate} Hz, {sampwidth*8}-bit, {duration:.2f}s) & wallpaper symlinks verified"

    v.check("contracts", "arpeggio_wav_synthesis", check_arpeggio_synthesis_and_assets_script)

    def check_niri_configs() -> str:
        base = v.read_text("system_files/usr/share/lyraster/niri/base.kdl")
        obs = v.read_text("system_files/usr/share/lyraster/niri/themes/observatory.kdl")
        con = v.read_text("system_files/usr/share/lyraster/niri/themes/conservatory.kdl")
        skel = v.read_text("system_files/etc/skel/.config/niri/config.kdl")

        assert 'spawn-at-startup "xwayland-satellite"' not in base, (
            "niri/base.kdl must rely on Niri 25.08+ built-in xwayland-satellite integration (no manual spawn-at-startup)"
        )
        assert re.search(r"hotkey-overlay\s*\{[^}]*skip-at-startup", base, re.DOTALL), (
            "niri/base.kdl must set skip-at-startup inside hotkey-overlay"
        )
        assert "Mod+Shift+Slash { show-hotkey-overlay; }" in base, (
            "niri/base.kdl must bind Mod+Shift+Slash to show-hotkey-overlay"
        )
        assert not re.search(r'^\s*workspace\s+"', base, re.MULTILINE), (
            "niri/base.kdl must use dynamic workspaces (no hardcoded workspace \"...\" declarations)"
        )
        for ws_idx in range(1, 10):
            assert f"Mod+{ws_idx}" in base and f"focus-workspace {ws_idx};" in base, (
                f"niri/base.kdl missing Mod+{ws_idx} focus-workspace {ws_idx}"
            )
            assert f"Mod+Shift+{ws_idx}" in base and f"move-column-to-workspace {ws_idx};" in base, (
                f"niri/base.kdl missing Mod+Shift+{ws_idx} move-column-to-workspace {ws_idx}"
            )

        assert re.search(
            r'window-rule\s*\{[^}]*match\s+app-id="\^kitty\$"[^}]*draw-border-with-background\s+false[^}]*background-effect\s*\{[^}]*blur\s+true[^}]*xray\s+true',
            base,
            re.DOTALL,
        ), "niri/base.kdl must set draw-border-with-background false and background-effect { blur true; xray true; } for ^kitty$"
        assert 'background-color "transparent"' in base, (
            'niri/base.kdl must set background-color "transparent"'
        )
        assert 'match namespace="^noctalia-backdrop"' in base and "place-within-backdrop true" in base, (
            "niri/base.kdl must define layer-rule matching ^noctalia-backdrop with place-within-backdrop true"
        )
        assert "lyraster-switcher" not in base, (
            "niri/base.kdl must use compositor-native switcher actions (no external lyraster-switcher refs)"
        )
        assert re.search(r'blur\s*\{[^}]*passes\s+3[^}]*offset\s+3\.0', base, re.DOTALL), (
            "niri/base.kdl must configure global Niri 26.04 blur block"
        )
        assert "slowdown 1.0" in base, "niri/base.kdl must set animations slowdown 1.0"
        for spring_name in (
            "horizontal-view-movement",
            "workspace-switch",
            "window-movement",
            "window-resize",
            "overview-open-close",
        ):
            assert re.search(
                rf"{spring_name}\s*\{{[^}}]*damping-ratio=1\.0",
                base,
                re.DOTALL,
            ), f"niri/base.kdl {spring_name} must use critically damped damping-ratio=1.0 (zero bounce)"
        assert 'curve "cubic-bezier" 0.16 1.0 0.3 1.0' in base and "open_color" in base and "close_color" in base, (
            "niri/base.kdl must configure cubic-bezier(0.16, 1.0, 0.3, 1.0) window-open/close shaders"
        )
        for switcher_bind in (
            "Alt+Tab repeat=false { arcade-next; }",
            "Alt+Shift+Tab repeat=false { arcade-prev; }",
            "Mod+Tab repeat=false { cascade-next; }",
            "Mod+Shift+Tab repeat=false { cascade-prev; }",
            "Mod+BracketLeft repeat=false { toggle-arcade; }",
            "Mod+BracketRight repeat=false { toggle-cascade; }",
        ):
            assert switcher_bind in base, f"niri/base.kdl missing native switcher bind: {switcher_bind}"
        for noctalia_bind in (
            '"noctalia" "msg" "panel-toggle" "launcher"',
            '"noctalia" "msg" "panel-toggle" "control-center"',
            '"noctalia" "msg" "settings-toggle"',
            '"noctalia" "msg" "panel-toggle" "clipboard"',
            '"noctalia" "msg" "session" "lock"',
        ):
            assert noctalia_bind in base, f"niri/base.kdl missing Noctalia IPC bind {noctalia_bind}"

        for name, theme_kdl, expected_shadow in (
            ("observatory.kdl", obs, "#00000066"),
            ("conservatory.kdl", con, "#2619441f"),
        ):
            theme_no_comments = strip_jsonc_comments(theme_kdl)
            assert "background-color" not in theme_no_comments, (
                f"{name} must NOT set background-color"
            )
            assert "focus-ring" in theme_no_comments, f"{name} must theme focus-ring"
            assert "shadow" in theme_no_comments and expected_shadow in theme_no_comments.lower(), (
                f"{name} must configure restrained dual-theme shadow ({expected_shadow})"
            )
            assert "Noctalia" in theme_kdl, f"{name} comment should reference Noctalia wallpaper layer"

        assert "/usr/share/lyraster/niri/base.kdl" in skel, "skel niri config.kdl must include base.kdl"
        assert re.search(r'include\s+optional=true\s+"[^"]*niri-theme\.kdl"', skel), (
            "skel niri config.kdl must use 'include optional=true' for niri-theme.kdl"
        )
        return "Niri dynamic workspaces (Mod+1..9), ^noctalia-backdrop, Noctalia IPC binds, and themes verified"

    v.check("contracts", "niri_kdl_contracts", check_niri_configs)

    def check_lyraster_cli() -> str:
        cli = v.read_text("system_files/usr/bin/lyraster")
        for subcmd in ("info", "about", "switcher", "apps", "install", "remove", "theme", "theme-sync", "update", "nvidia", "autologin", "audio", "dev-shell"):
            assert subcmd in cli, f"lyraster CLI missing subcommand {subcmd!r}"
        assert "/usr/bin/lyraster-about" in cli, "lyraster about must invoke /usr/bin/lyraster-about"
        assert (
            'niri msg action "$action"' in cli
            and "toggle-arcade" in cli
            and "toggle-cascade" in cli
            and "lyraster-switcher" not in cli
        ), "lyraster switcher must invoke niri msg action toggle-arcade|toggle-cascade directly"
        assert (
            "set_gtk_prefer_dark" in cli
            and "unset_gtk_prefer_dark" in cli
            and "gtk-3.0/settings.ini" in cli
            and "gtk-4.0/settings.ini" in cli
            and "gtk/gtk4.css" in cli
        ), "lyraster theme must update gtk-3.0/settings.ini, strip gtk-4.0/settings.ini static lock, and symlink responsive gtk4.css"
        assert "/usr/libexec/lyraster-niri-session" in cli, (
            "lyraster autologin must configure greetd with /usr/libexec/lyraster-niri-session"
        )
        assert "read_os_release_field" in cli and "OS:      %s" in cli and "Version: %s" in cli, (
            "lyraster info must dynamically read OS NAME and VERSION from os-release"
        )
        assert "/tmp/kitty-" not in cli and "XDG_RUNTIME_DIR" in cli, (
            "lyraster theme must only address user-owned Kitty sockets in XDG_RUNTIME_DIR (not /tmp)"
        )
        assert "status --json" in cli and ".status.staged" in cli, (
            "lyraster update must check staged status via privileged bootc status --json"
        )
        assert "bootc switch" in cli and "gpu-variant" in cli and "Secure Boot" in cli, (
            "lyraster nvidia must use bootc switch, read gpu-variant, and print Secure Boot note"
        )
        assert "--no-noctalia" in cli, "lyraster theme must support --no-noctalia flag"
        assert "--no-transition" in cli and "do-screen-transition --delay-ms 120" in cli and "lyraster-no-transition-once" in cli, (
            "lyraster theme/theme-sync must support --no-transition, one-shot login suppression, and niri do-screen-transition --delay-ms 120"
        )
        assert "noctalia msg theme-mode-set" in cli, "lyraster theme must invoke noctalia msg theme-mode-set"
        assert "noctalia msg wallpaper-get" in cli and "noctalia msg wallpaper-set" in cli, (
            "lyraster CLI must query/set Noctalia wallpaper while preserving custom wallpapers"
        )
        assert "niri msg action load-config-file" in cli, "lyraster theme must reload Niri config"
        assert "arpeggio.wav" in cli, "lyraster audio test must reference arpeggio.wav"
        assert "bootc upgrade" in cli, "lyraster update must invoke bootc upgrade"
        assert "/etc/xdg/noctalia" in cli and "config.toml" in cli, (
            "lyraster dev-shell must copy /etc/xdg/noctalia/config.toml"
        )
        return "lyraster CLI implements all 13 subcommands (incl. switcher/nvidia/about/apps), Noctalia IPC, and locale-safe autologin"

    v.check("contracts", "lyraster_cli", check_lyraster_cli)

    def check_session_firstboot_and_env() -> str:
        sinit = v.read_text("system_files/usr/libexec/lyraster-session-init")
        assert "observatory" in sinit, "lyraster-session-init must default theme to observatory"
        assert "arpeggio.wav" in sinit, "lyraster-session-init must play arpeggio.wav"
        assert "Lyraster.json" in sinit and "fcitx5/profile" in sinit, (
            "lyraster-session-init must seed Lyraster.json palette and fcitx5/profile"
        )
        assert "--no-noctalia" in sinit and "--no-transition" in sinit and "lyraster-no-transition-once" in sinit, (
            "lyraster-session-init must run lyraster theme/theme-sync with --no-transition and one-shot suppression"
        )
        assert "lyraster-desktop.target" in sinit and "sync_managed_config" in sinit, (
            "lyraster-session-init must supervise daemons via lyraster-desktop.target and sync Noctalia templates safely"
        )
        assert "running|degraded|starting" in sinit, (
            "lyraster-session-init must accept running|degraded|starting from systemctl --user is-system-running"
        )
        for imp_var in ("WAYLAND_DISPLAY", "LANG", "LC_ALL", "QT_IM_MODULES", "XMODIFIERS", "SDL_IM_MODULE"):
            assert imp_var in sinit, f"lyraster-session-init must import {imp_var} into systemd user environment"
        assert 'RUNTIME_DIR="${XDG_RUNTIME_DIR:-/tmp}"' not in sinit, (
            "lyraster-session-init must not fall back to predictable /tmp filenames when XDG_RUNTIME_DIR is unset"
        )
        assert "flathub.flatpakrepo" in sinit, (
            "lyraster-session-init must seed unified --user Flathub offline from /usr/share/lyraster/flathub.flatpakrepo"
        )
        assert "fcitx5 -d" in sinit and "noctalia" in sinit, (
            "lyraster-session-init must keep non-systemd fallback for fcitx5 and noctalia"
        )
        assert "polkit-mate-authentication-agent-1" in sinit, (
            "lyraster-session-init must start polkit-mate-authentication-agent-1"
        )
        assert "/etc/locale.conf" in sinit, "lyraster-session-init must load /etc/locale.conf"
        assert "conf/pinyin.conf" in sinit, (
            "lyraster-session-init must seed fcitx5/conf/pinyin.conf when absent"
        )

        pinyin_conf = v.read_text("system_files/etc/skel/.config/fcitx5/conf/pinyin.conf")
        assert "FirstRun=False" in pinyin_conf and "CloudPinyinEnabled=False" in pinyin_conf, (
            "etc/skel/.config/fcitx5/conf/pinyin.conf must set FirstRun=False and CloudPinyinEnabled=False"
        )

        niri_wrap = v.read_text("system_files/usr/libexec/lyraster-niri-session")
        assert "/etc/locale.conf" in niri_wrap and "import-environment" in niri_wrap and "/usr/bin/niri-session -l" in niri_wrap, (
            "lyraster-niri-session must load /etc/locale.conf, import locale into systemd/dbus, and exec /usr/bin/niri-session -l"
        )
        assert "Default_keyring.keyring" in niri_wrap and "display-name=Default keyring" in niri_wrap, (
            "lyraster-niri-session must initialize passwordless Default_keyring.keyring on first boot"
        )

        greetd_base = v.read_text("system_files/etc/greetd/config.toml")
        assert "/usr/libexec/lyraster-niri-session" in greetd_base, (
            "etc/greetd/config.toml must launch /usr/libexec/lyraster-niri-session"
        )

        osr_runtime = v.read_text("system_files/usr/share/lyraster/os-release")
        assert 'PRETTY_NAME="LyrasterOS"' in osr_runtime and 'VERSION="LYR-01 Arpeggio"' in osr_runtime and "ID=lyrasteros" in osr_runtime, (
            "usr/share/lyraster/os-release must define LyrasterOS runtime identity"
        )
        osr_sync = v.read_text("system_files/usr/libexec/lyraster-os-release-sync")
        assert "/usr/share/lyraster/os-release" in osr_sync and "/etc/os-release" in osr_sync, (
            "lyraster-os-release-sync must sync /usr/share/lyraster/os-release -> /etc/os-release on every boot"
        )
        osr_unit = v.read_text("system_files/usr/lib/systemd/system/lyraster-os-release-sync.service")
        assert "Before=greetd.service" in osr_unit, "os-release sync unit must order Before=greetd.service"

        fb = v.read_text("system_files/usr/libexec/lyraster-firstboot-autologin")
        assert "usermod -s /usr/bin/zsh" in fb, "lyraster-firstboot-autologin must set default bash user shell to /usr/bin/zsh"
        assert "/usr/libexec/lyraster-niri-session" in fb and "tuigreet" in fb and "/etc/greetd/config.toml" in fb, (
            "lyraster-firstboot-autologin must configure greetd /usr/libexec/lyraster-niri-session autologin with tuigreet fallback"
        )
        assert "/etc/fstab" in fb and "OSTREE_MARKER" in fb, (
            "lyraster-firstboot-autologin must guard fallback /etc/fstab cleanup with OSTREE_MARKER"
        )

        unit = v.read_text("system_files/usr/lib/systemd/system/lyraster-firstboot-autologin.service")
        assert "Before=greetd.service" in unit, "firstboot unit must order Before=greetd.service"
        assert "ConditionPathExists=!/var/lib/lyraster/autologin-configured" in unit, (
            "firstboot unit must use ConditionPathExists=!/var/lib/lyraster/autologin-configured"
        )

        greetd_dropin = v.read_text("system_files/usr/lib/systemd/system/greetd.service.d/10-lyraster.conf")
        assert (
            "plymouth-quit.service" in greetd_dropin
            and "lyraster-os-release-sync.service" in greetd_dropin
            and "lyraster-firstboot-autologin.service" in greetd_dropin
        ), "greetd drop-in must order After=plymouth-quit, lyraster-os-release-sync, and lyraster-firstboot-autologin"

        tmpf = v.read_text("system_files/usr/lib/tmpfiles.d/lyraster.conf")
        assert "/var/lib/lyraster" in tmpf and "/var/home/linuxbrew" in tmpf, (
            "tmpfiles.d/lyraster.conf must declare /var/lib/lyraster and /var/home/linuxbrew"
        )
        assert "/var/home/linuxbrew/.linuxbrew" not in tmpf, (
            "tmpfiles.d/lyraster.conf must NOT pre-create root-owned /var/home/linuxbrew/.linuxbrew"
        )
        assert "/var/roothome/.bashrc" in tmpf, (
            "tmpfiles.d/lyraster.conf must seed /var/roothome/.bashrc so non-login root su sources /etc/profile.d/"
        )

        root_prompt = v.read_text("system_files/etc/profile.d/lyraster-root-prompt.sh")
        assert (
            "BASH_VERSION" in root_prompt
            and "229;122;138" in root_prompt
            and "\\u@\\h" in root_prompt
            and "CONTAINER_ID" in root_prompt
        ), "lyraster-root-prompt.sh must set rose-red (229;122;138) interactive root Bash prompt with \\u@\\h and CONTAINER_ID awareness"

        envf = v.read_text("system_files/usr/lib/environment.d/lyraster.conf")
        for var in ("MOZ_ENABLE_WAYLAND=1", "XMODIFIERS=@im=fcitx", "QT_IM_MODULES=wayland;fcitx", "SDL_IM_MODULE=fcitx"):
            assert var in envf, f"environment.d/lyraster.conf missing {var!r}"
        assert "QT_IM_MODULE=fcitx" not in envf, (
            "environment.d/lyraster.conf must use QT_IM_MODULES=wayland;fcitx instead of legacy global QT_IM_MODULE=fcitx"
        )
        assert "GTK_IM_MODULE=" not in envf, (
            "environment.d/lyraster.conf must omit global GTK_IM_MODULE so GTK3/4 use native text-input-v3"
        )

        pwq = v.read_text("system_files/etc/security/pwquality.conf.d/99-lyraster.conf")
        assert "minlen = 1" in pwq and "enforcing = 0" in pwq, (
            "99-lyraster.conf must relax pwquality (minlen=1, enforcing=0)"
        )
        return "Firstboot (os-release, zsh, fstab), session-init (fcitx5/noctalia/arpeggio), greetd, and env verified"

    v.check("contracts", "session_init_firstboot_and_env", check_session_firstboot_and_env)

    def check_rebrand_iso_contract() -> str:
        rb = v.read_text("scripts/rebrand-iso.sh")
        for needle in (
            'NEW_VOLID="${NEW_VOLID:-LYRASTEROS-${OS_VERSION_ID}}"',
            "Product=LyrasterOS",
            "Version=${OS_VERSION}",
            "Install LyrasterOS",
            "Verify & install LyrasterOS",
            "Rescue a LyrasterOS system",
            "family = LyrasterOS",
            "version = {os_version_id}",
            "sidebar-bg.png",
            "topbar-bg.png",
        ):
            assert needle in rb, f"scripts/rebrand-iso.sh missing expected rebrand contract {needle!r}"
        return "scripts/rebrand-iso.sh implements parameterized volume ID, .buildstamp, GRUB, .treeinfo, .discinfo, and pixmaps"

    v.check("contracts", "rebrand_iso_script", check_rebrand_iso_contract)

    def check_kitty_gtk_fonts_dotfiles() -> str:
        kbase = v.read_text("system_files/usr/share/lyraster/kitty/base.conf")
        assert (
            "allow_remote_control socket-only" in kbase
            and "listen_on unix:${XDG_RUNTIME_DIR}/kitty-{kitty_pid}.sock" in kbase
            and "kitty-theme.conf" in kbase
        ), "kitty/base.conf must use socket-only remote control, XDG_RUNTIME_DIR socket, and include kitty-theme.conf"
        assert "allow_remote_control yes" not in kbase and "/tmp/kitty-" not in kbase, (
            "kitty/base.conf must not use unsafe allow_remote_control yes or shared /tmp socket"
        )
        assert "background_opacity 0.80" in kbase and "dynamic_background_opacity yes" in kbase, (
            "kitty/base.conf must configure background_opacity 0.80 and dynamic_background_opacity yes"
        )
        kskel = v.read_text("system_files/etc/skel/.config/kitty/kitty.conf")
        assert "/usr/share/lyraster/kitty/base.conf" in kskel, "skel kitty.conf must include base.conf"

        gobs = v.read_text("system_files/usr/share/lyraster/gtk/observatory.css")
        gcon = v.read_text("system_files/usr/share/lyraster/gtk/conservatory.css")
        assert "#0d0b15" in gobs.lower() and "#f6f3fa" in gcon.lower(), (
            "GTK CSS files must match Observatory (#0d0b15) and Conservatory (#f6f3fa) palettes"
        )
        for css_name, css_txt in (("observatory.css", gobs), ("conservatory.css", gcon)):
            for var in (":root", "--window-bg-color:", "--headerbar-bg-color:", "--card-bg-color:", "--accent-bg-color:", "@define-color window_bg_color"):
                assert var in css_txt, f"{css_name} missing Libadwaita/GTK3 token {var!r}"
            assert "window,\n.background" not in css_txt, f"{css_name} must not force blunt window/.background override"

        gtk4_css = v.read_text("system_files/usr/share/lyraster/gtk/gtk4.css")
        for needle in (
            "@media (prefers-color-scheme: dark)",
            "@media (prefers-color-scheme: light)",
            "--window-bg-color: #0d0b15;",
            "--window-bg-color: #f6f3fa;",
            "--accent-bg-color: #a78bfa;",
            "--accent-bg-color: #6e4ec2;",
            ".lyraster-version-pill",
            "#ece6f5",
            "#482c8f",
            "#191529",
            "#c4b5fd",
        ):
            assert needle in gtk4_css, f"gtk4.css missing responsive live-theme rule {needle!r}"

        skel_gtk4_css = v.p("system_files/etc/skel/.config/gtk-4.0/gtk.css")
        assert skel_gtk4_css.is_symlink() and os.readlink(skel_gtk4_css) == "/usr/share/lyraster/gtk/gtk4.css", (
            "etc/skel/.config/gtk-4.0/gtk.css must symlink to /usr/share/lyraster/gtk/gtk4.css"
        )
        assert not v.p("system_files/etc/skel/.config/gtk-4.0/settings.ini").exists(), (
            "etc/skel/.config/gtk-4.0/settings.ini must NOT exist (static prefer-dark locks live portal switching)"
        )

        ini3_cp = configparser.ConfigParser(interpolation=None)
        ini3_cp.read_string(v.read_text("system_files/etc/skel/.config/gtk-3.0/settings.ini"))
        assert ini3_cp.get("Settings", "gtk-application-prefer-dark-theme", fallback=None) == "1", (
            "system_files/etc/skel/.config/gtk-3.0/settings.ini must set [Settings] gtk-application-prefer-dark-theme=1"
        )

        portal_cp = configparser.ConfigParser(interpolation=None)
        portal_cp.optionxform = str
        portal_cp.read_string(v.read_text("system_files/etc/xdg/xdg-desktop-portal/niri-portals.conf"))
        assert portal_cp.get("preferred", "org.freedesktop.impl.portal.Settings", fallback=None) == "gtk;gnome;", (
            "niri-portals.conf must route org.freedesktop.impl.portal.Settings=gtk;gnome;"
        )
        assert portal_cp.get("preferred", "org.freedesktop.impl.portal.ScreenCast", fallback=None) == "gnome;", (
            "niri-portals.conf must keep ScreenCast=gnome;"
        )

        fonts = v.read_text("system_files/etc/fonts/local.conf")
        for fam in ("Cormorant Garamond", "DM Sans", "JetBrains Mono"):
            assert fam in fonts, f"/etc/fonts/local.conf missing font family {fam!r}"

        zshrc = v.read_text("system_files/etc/skel/.zshrc")
        assert "@%m" in zshrc and "@lyrasteros" not in zshrc and "CONTAINER_ID" in zshrc, (
            ".zshrc must use dynamic hostname @%m, support Distrobox CONTAINER_ID, and never hardcode @lyrasteros"
        )
        assert 'mkdir -p "${XDG_CACHE_HOME:-$HOME/.cache}"' in zshrc, (
            ".zshrc must create cache directory before compinit -d"
        )
        bashrc = v.read_text("system_files/etc/skel/.bashrc")
        assert (
            "/etc/bashrc" in bashrc
            and "CONTAINER_ID" in bashrc
            and "@\\h" in bashrc
            and 'if [ "$(id -u)" -ne 0 ]; then' in bashrc
        ), "etc/skel/.bashrc must source /etc/bashrc, support CONTAINER_ID, and preserve root prompt"
        fishrc = v.read_text("system_files/etc/skel/.config/fish/config.fish")
        assert "prompt_hostname" in fishrc and "@lyrasteros" not in fishrc and "CONTAINER_ID" in fishrc, (
            "config.fish must use dynamic prompt_hostname, support Distrobox CONTAINER_ID, and never hardcode @lyrasteros"
        )
        return "Kitty (socket-only + XDG_RUNTIME_DIR), GTK4/3 CSS, fontconfig local.conf, and adaptive skel dotfiles verified"

    v.check("contracts", "kitty_gtk_fonts_dotfiles", check_kitty_gtk_fonts_dotfiles)

    return v.results


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate LyrasterOS static & structural contracts.")
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="Repository root path")
    parser.add_argument("--json", action="store_true", help="Output JSON report")
    args = parser.parse_args()

    results = run_all_checks(args.root.resolve())
    passed = sum(1 for r in results if r.passed)
    failed = sum(1 for r in results if not r.passed)

    if args.json:
        print(
            json.dumps(
                {
                    "total": len(results),
                    "passed": passed,
                    "failed": failed,
                    "results": [dataclasses.asdict(r) for r in results],
                },
                indent=2,
            )
        )
    else:
        for r in results:
            status = "PASS" if r.passed else "FAIL"
            print(f"[{status}] ({r.category}) {r.name}: {r.detail}")
        print(f"\nSummary: {passed}/{len(results)} passed, {failed} failed")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
