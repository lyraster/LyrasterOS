#!/usr/bin/env python3
"""
Regression and behavioral sandbox tests for LyrasterOS (LYR-01 Arpeggio) v2.0.
"""

from __future__ import annotations

import hashlib
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import tomllib
import unittest
import wave
import zlib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def sha512_crypt(password: str, salt: str, rounds: int = 5000) -> str:
    b64 = "./0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    pw = password.encode("utf-8")
    sl = salt[:16].encode("utf-8")

    b = hashlib.sha512(pw + sl + pw).digest()
    h_a = hashlib.sha512(pw + sl)
    for _ in range(len(pw) // 64):
        h_a.update(b)
    h_a.update(b[: len(pw) % 64])
    cnt = len(pw)
    while cnt > 0:
        h_a.update(b if (cnt & 1) else pw)
        cnt >>= 1
    a = h_a.digest()

    h_dp = hashlib.sha512()
    for _ in range(len(pw)):
        h_dp.update(pw)
    dp = h_dp.digest()
    p = (dp * ((len(pw) + 63) // 64))[: len(pw)]

    h_ds = hashlib.sha512()
    for _ in range(16 + a[0]):
        h_ds.update(sl)
    ds = h_ds.digest()
    s = (ds * ((len(sl) + 63) // 64))[: len(sl)]

    c = a
    for r in range(rounds):
        hc = hashlib.sha512()
        hc.update(p if (r & 1) else c)
        if r % 3:
            hc.update(s)
        if r % 7:
            hc.update(p)
        hc.update(c if (r & 1) else p)
        c = hc.digest()

    def b64_3(b2: int, b1: int, b0: int, n: int = 4) -> str:
        w = (b2 << 16) | (b1 << 8) | b0
        out = []
        for _ in range(n):
            out.append(b64[w & 0x3F])
            w >>= 6
        return "".join(out)

    encoded = (
        b64_3(c[0], c[21], c[42])
        + b64_3(c[22], c[43], c[1])
        + b64_3(c[44], c[2], c[23])
        + b64_3(c[3], c[24], c[45])
        + b64_3(c[25], c[46], c[4])
        + b64_3(c[47], c[5], c[26])
        + b64_3(c[6], c[27], c[48])
        + b64_3(c[28], c[49], c[7])
        + b64_3(c[50], c[8], c[29])
        + b64_3(c[9], c[30], c[51])
        + b64_3(c[31], c[52], c[10])
        + b64_3(c[53], c[11], c[32])
        + b64_3(c[12], c[33], c[54])
        + b64_3(c[34], c[55], c[13])
        + b64_3(c[56], c[14], c[35])
        + b64_3(c[15], c[36], c[57])
        + b64_3(c[37], c[58], c[16])
        + b64_3(c[59], c[17], c[38])
        + b64_3(c[18], c[39], c[60])
        + b64_3(c[40], c[61], c[19])
        + b64_3(c[62], c[20], c[41])
        + b64_3(0, 0, c[63], 2)
    )
    return f"$6${salt}${encoded}"


def decode_rgb_png_mean(path: Path) -> tuple[int, int, float]:
    raw = path.read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    pos = 8
    w = h = bd = ct = 0
    idat = bytearray()
    while pos + 8 <= len(raw):
        ln = struct.unpack(">I", raw[pos : pos + 4])[0]
        tag = raw[pos + 4 : pos + 8]
        data = raw[pos + 8 : pos + 8 + ln]
        pos += 12 + ln
        if tag == b"IHDR":
            w, h, bd, ct = struct.unpack(">IIBB", data[:10])
        elif tag == b"IDAT":
            idat.extend(data)
        elif tag == b"IEND":
            break
    assert bd == 8 and ct == 2
    dec = zlib.decompress(bytes(idat))
    stride = w * 3
    total = 0
    for row_idx in range(h):
        off = row_idx * (stride + 1)
        assert dec[off] == 0
        total += sum(dec[off + 1 : off + 1 + stride])
    return w, h, total / float(w * h * 3)


def make_stub(path: Path, body: str) -> None:
    path.write_text("#!/usr/bin/env bash\n" + body, encoding="utf-8")
    path.chmod(0o755)


class TestLyrasterRegressions(unittest.TestCase):
    def test_bib_vm_toml_sha512_hash_matches_vega_arpeggio(self) -> None:
        vm = tomllib.loads((REPO_ROOT / "bib/vm.toml").read_text(encoding="utf-8"))
        vega = next(u for u in vm["customizations"]["user"] if u["name"] == "vega")
        pw_hash = vega["password"]
        parts = pw_hash.split("$")
        self.assertEqual(parts[1], "6")
        self.assertEqual(sha512_crypt("vega-arpeggio", parts[2]), pw_hash)

    def test_arpeggio_audio_synthesis_quality(self) -> None:
        script = (REPO_ROOT / "build_files/02-fonts-and-assets.sh").read_text(encoding="utf-8")
        m = re.search(
            r"python3\s+-\s+<<\s*['\"]?([A-Za-z0-9_]+)['\"]?\s*\n(.*?)\n\1\b",
            script,
            re.DOTALL,
        )
        self.assertIsNotNone(m, "Failed to locate arpeggio Python heredoc")
        assert m is not None
        py_code = m.group(2)

        with tempfile.TemporaryDirectory() as tmpdir:
            out_wav = Path(tmpdir) / "arpeggio.wav"
            synth = Path(tmpdir) / "synth.py"
            synth.write_text(
                py_code.replace("/usr/share/lyraster/audio/arpeggio.wav", str(out_wav)),
                encoding="utf-8",
            )
            res = subprocess.run([sys.executable, str(synth)], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, res.stderr)

            raw = out_wav.read_bytes()
            self.assertEqual(raw[:4], b"RIFF")
            self.assertEqual(raw[8:12], b"WAVE")

            with wave.open(str(out_wav), "rb") as wf:
                self.assertEqual(wf.getnchannels(), 1)
                self.assertEqual(wf.getsampwidth(), 2)
                self.assertEqual(wf.getframerate(), 44100)
                nf = wf.getnframes()
                self.assertAlmostEqual(nf / 44100.0, 1.5, places=2)
                samples = struct.unpack(f"<{nf}h", wf.readframes(nf))

            peak = max(abs(s) for s in samples)
            rms = math.sqrt(sum(s * s for s in samples) / len(samples))
            self.assertLess(peak, 32767)
            self.assertGreater(rms, 100.0)
            self.assertLessEqual(max(abs(s) for s in samples[-10:]), 5)

    def test_generate_wallpapers_stdlib_smoke(self) -> None:
        gen_script = REPO_ROOT / "build_files/generate-wallpapers.py"
        with tempfile.TemporaryDirectory() as tmpdir:
            out_dir = Path(tmpdir) / "wallpapers"
            runner = (
                "import runpy, sys\n"
                "gen, out = sys.argv[1], sys.argv[2]\n"
                "sys.modules['numpy'] = None\n"
                "sys.modules['PIL'] = None\n"
                "sys.argv = [gen, '--out-dir', out, '--width', '64', '--height', '36']\n"
                "runpy.run_path(gen, run_name='__main__')\n"
            )
            res = subprocess.run(
                [sys.executable, "-c", runner, str(gen_script), str(out_dir)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("stdlib", res.stdout)

            ow, oh, omean = decode_rgb_png_mean(out_dir / "observatory.png")
            cw, ch, cmean = decode_rgb_png_mean(out_dir / "conservatory.png")
            self.assertEqual((ow, oh), (64, 36))
            self.assertEqual((cw, ch), (64, 36))
            self.assertLess(omean, 45.0)
            self.assertGreater(cmean, 165.0)

    def test_session_init_handles_unset_user_env_and_seeds_noctalia_fcitx5(self) -> None:
        """Regression: lyraster-session-init runs cleanly under set -u with USER unset, seeds configs, and plays arpeggio once."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            home = root / "home"
            bindir = root / "bin"
            runtime_dir = root / "runtime"
            share = root / "usr/share/lyraster"
            noctalia_xdg = root / "etc/xdg/noctalia"
            skel = root / "etc/skel"
            log_file = root / "calls.log"

            home.mkdir(parents=True)
            bindir.mkdir(parents=True)
            runtime_dir.mkdir(parents=True)
            (share / "audio").mkdir(parents=True)
            (share / "audio/arpeggio.wav").write_bytes(b"RIFF")
            (noctalia_xdg / "palettes").mkdir(parents=True)
            (skel / ".config/fcitx5/conf").mkdir(parents=True)

            shutil.copy2(
                REPO_ROOT / "system_files/etc/xdg/noctalia/palettes/Lyraster.json",
                noctalia_xdg / "palettes/Lyraster.json",
            )
            shutil.copy2(
                REPO_ROOT / "system_files/etc/skel/.config/fcitx5/profile",
                skel / ".config/fcitx5/profile",
            )
            shutil.copy2(
                REPO_ROOT / "system_files/etc/skel/.config/fcitx5/conf/pinyin.conf",
                skel / ".config/fcitx5/conf/pinyin.conf",
            )

            make_stub(bindir / "lyraster", f'echo "lyraster $*" >> "{log_file}"\n')
            make_stub(bindir / "fcitx5", f'echo "fcitx5 $*" >> "{log_file}"\n')
            make_stub(bindir / "noctalia", f'echo "noctalia $*" >> "{log_file}"\n')
            make_stub(bindir / "pgrep", "exit 1\n")
            make_stub(
                bindir / "wpctl",
                'if [ "${1:-}" = "status" ]; then echo "Sinks:"; fi\nexit 0\n',
            )
            make_stub(bindir / "pw-play", f'echo "pw-play $*" >> "{log_file}"\n')

            sinit_src = (REPO_ROOT / "system_files/usr/libexec/lyraster-session-init").read_text(encoding="utf-8")
            sinit_patched = (
                sinit_src.replace('NOCTALIA_XDG_DIR="/etc/xdg/noctalia"', f'NOCTALIA_XDG_DIR="{noctalia_xdg}"')
                .replace('SKEL_DIR="/etc/skel"', f'SKEL_DIR="{skel}"')
                .replace("/usr/share/lyraster", str(share))
            )
            sinit = bindir / "lyraster-session-init"
            sinit.write_text(sinit_patched, encoding="utf-8")
            sinit.chmod(0o755)

            minimal_env = {
                "HOME": str(home),
                "PATH": f"{bindir}:/usr/bin:/bin",
                "XDG_RUNTIME_DIR": str(runtime_dir),
            }
            res = subprocess.run(["bash", str(sinit)], env=minimal_env, capture_output=True, text=True, check=False)
            self.assertEqual(
                res.returncode,
                0,
                f"lyraster-session-init failed when USER is unset: stdout={res.stdout!r} stderr={res.stderr!r}",
            )

            # Wait briefly for background audio subshell to write PLAYED_MARKER
            marker = runtime_dir / "lyraster-arpeggio-played"
            for _ in range(30):
                if marker.exists():
                    break
                time.sleep(0.05)

            self.assertTrue(marker.is_file(), "arpeggio played marker was not created")
            self.assertEqual((home / ".config/lyraster/theme").read_text(encoding="utf-8").strip(), "observatory")
            self.assertEqual((home / ".config/lyraster/audio").read_text(encoding="utf-8").strip(), "on")
            self.assertEqual(
                (home / ".config/noctalia/palettes/Lyraster.json").read_text(encoding="utf-8"),
                (noctalia_xdg / "palettes/Lyraster.json").read_text(encoding="utf-8"),
            )
            self.assertEqual(
                (home / ".config/fcitx5/profile").read_text(encoding="utf-8"),
                (skel / ".config/fcitx5/profile").read_text(encoding="utf-8"),
            )
            self.assertEqual(
                (home / ".config/fcitx5/conf/pinyin.conf").read_text(encoding="utf-8"),
                (skel / ".config/fcitx5/conf/pinyin.conf").read_text(encoding="utf-8"),
            )
            # User override on pinyin.conf must be preserved on subsequent runs
            (home / ".config/fcitx5/conf/pinyin.conf").write_text("FirstRun=False\nCloudPinyinEnabled=True\n", encoding="utf-8")

            # Run a second time to ensure arpeggio is NOT replayed in same runtime session
            res2 = subprocess.run(["bash", str(sinit)], env=minimal_env, capture_output=True, text=True, check=False)
            self.assertEqual(res2.returncode, 0)
            self.assertIn("CloudPinyinEnabled=True", (home / ".config/fcitx5/conf/pinyin.conf").read_text(encoding="utf-8"))
            time.sleep(0.1)

            calls = log_file.read_text(encoding="utf-8").splitlines()
            self.assertIn("lyraster theme observatory --no-noctalia --no-transition", calls)
            self.assertIn("fcitx5 -d", calls)
            self.assertTrue(any(c.startswith("noctalia") for c in calls))
            pw_calls = [c for c in calls if c.startswith("pw-play ")]
            self.assertEqual(len(pw_calls), 1, f"Expected arpeggio.wav to play once, got {pw_calls}")

    def test_lyraster_cli_v2_theme_sync_info_audio_dev_shell_sandbox(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            home = root / "home"
            xdg = home / ".config"
            bindir = root / "bin"
            share = root / "usr/share/lyraster"
            noctalia_xdg = root / "etc/xdg/noctalia"
            wp_state = root / "current_wp.txt"
            log_file = root / "cli_calls.log"

            xdg.mkdir(parents=True)
            bindir.mkdir(parents=True)
            (noctalia_xdg / "palettes").mkdir(parents=True)

            shutil.copytree(REPO_ROOT / "system_files/usr/share/lyraster", share)
            (share / "audio").mkdir(parents=True, exist_ok=True)
            (share / "audio/arpeggio.wav").write_bytes(b"RIFF")
            shutil.copy2(REPO_ROOT / "system_files/etc/xdg/noctalia/config.toml", noctalia_xdg / "config.toml")
            shutil.copy2(
                REPO_ROOT / "system_files/etc/xdg/noctalia/palettes/Lyraster.json",
                noctalia_xdg / "palettes/Lyraster.json",
            )

            make_stub(
                bindir / "noctalia",
                f'''echo "noctalia $*" >> "{log_file}"
if [ "${{1:-}}" = "msg" ] && [ "${{2:-}}" = "wallpaper-get" ]; then
  [ -f "{wp_state}" ] && cat "{wp_state}"
  exit 0
fi
if [ "${{1:-}}" = "msg" ] && [ "${{2:-}}" = "wallpaper-set" ]; then
  printf '%s\\n' "${{3:-}}" > "{wp_state}"
  exit 0
fi
exit 0
''',
            )
            make_stub(bindir / "niri", f'echo "niri $*" >> "{log_file}"\n')
            make_stub(bindir / "gsettings", f'echo "gsettings $*" >> "{log_file}"\n')

            cli_src = (REPO_ROOT / "system_files/usr/bin/lyraster").read_text(encoding="utf-8")
            cli = bindir / "lyraster"
            cli.write_text(
                cli_src.replace('BRAND_DIR="/usr/share/lyraster"', f'BRAND_DIR="{share}"').replace(
                    'NOCTALIA_XDG_DIR="/etc/xdg/noctalia"', f'NOCTALIA_XDG_DIR="{noctalia_xdg}"'
                ),
                encoding="utf-8",
            )
            cli.chmod(0o755)

            env = {
                "HOME": str(home),
                "XDG_CONFIG_HOME": str(xdg),
                "PATH": f"{bindir}:/usr/bin:/bin",
                "LYRASTER_OS_RELEASE_FILE": str(share / "os-release"),
            }

            def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
                return subprocess.run([str(cli), *args], env=env, capture_output=True, text=True, check=False)

            # 1. info identity
            info_res = run_cli("info")
            self.assertEqual(info_res.returncode, 0, info_res.stderr)
            self.assertIn("OS:      LyrasterOS", info_res.stdout)
            self.assertIn("Version: LYR-01 Arpeggio", info_res.stdout)

            # 2. theme toggle & symlinks & Noctalia IPC
            self.assertEqual(run_cli("theme").stdout.strip(), "observatory")
            self.assertEqual(run_cli("theme", "toggle").returncode, 0)
            self.assertEqual(run_cli("theme").stdout.strip(), "conservatory")
            self.assertEqual(
                os.readlink(xdg / "lyraster/niri-theme.kdl"),
                str(share / "niri/themes/conservatory.kdl"),
            )
            self.assertEqual(
                os.readlink(xdg / "lyraster/kitty-theme.conf"),
                str(share / "kitty/conservatory.conf"),
            )
            self.assertEqual(
                os.readlink(xdg / "gtk-4.0/gtk.css"),
                str(share / "gtk/gtk4.css"),
            )
            self.assertEqual(
                os.readlink(xdg / "yazi/theme.toml"),
                str(share / "yazi/conservatory.toml"),
            )
            self.assertEqual(wp_state.read_text(encoding="utf-8").strip(), str(share / "wallpapers/conservatory.png"))

            # 3. theme-sync always reconciles GTK/gsettings without looping back into Noctalia
            log_file.write_text("", encoding="utf-8")
            self.assertEqual(run_cli("theme-sync", "light").returncode, 0)
            sync_calls = log_file.read_text(encoding="utf-8")
            self.assertNotIn("noctalia msg theme-mode-set", sync_calls)
            self.assertIn("gsettings set org.gnome.desktop.interface color-scheme prefer-light", sync_calls)

            self.assertEqual(run_cli("theme-sync", "dark").returncode, 0)
            self.assertEqual(run_cli("theme").stdout.strip(), "observatory")
            self.assertEqual(wp_state.read_text(encoding="utf-8").strip(), str(share / "wallpapers/observatory.png"))

            # 4. Custom wallpaper preservation
            custom_wp = "/home/vega/Pictures/custom.png"
            wp_state.write_text(custom_wp + "\n", encoding="utf-8")
            self.assertEqual(run_cli("theme", "conservatory").returncode, 0)
            self.assertEqual(wp_state.read_text(encoding="utf-8").strip(), custom_wp)

            # 5. audio status / off
            self.assertEqual(run_cli("audio", "status").stdout.strip(), "on")
            self.assertEqual(run_cli("audio", "off").returncode, 0)
            self.assertEqual(run_cli("audio", "status").stdout.strip(), "off")

            # 6. dev-shell preserves palettes/, respects --force, and records noctalia-config.sha256
            pal_dir = xdg / "noctalia/palettes"
            pal_dir.mkdir(parents=True)
            (pal_dir / "Lyraster.json").write_text('{"custom": true}\n', encoding="utf-8")
            self.assertEqual(run_cli("dev-shell").returncode, 0)
            self.assertTrue((xdg / "noctalia/config.toml").is_file())
            self.assertEqual((pal_dir / "Lyraster.json").read_text(encoding="utf-8"), '{"custom": true}\n')
            expected_sha = hashlib.sha256((xdg / "noctalia/config.toml").read_bytes()).hexdigest()
            sha_file = xdg / "lyraster/noctalia-config.sha256"
            self.assertTrue(sha_file.is_file(), "dev-shell must record noctalia-config.sha256")
            self.assertEqual(sha_file.read_text(encoding="utf-8").strip(), expected_sha)

            (xdg / "noctalia/config.toml").write_text("# user edit\n", encoding="utf-8")
            sha_file.write_text("stalehash\n", encoding="utf-8")
            self.assertEqual(run_cli("dev-shell").returncode, 0)
            self.assertEqual((xdg / "noctalia/config.toml").read_text(encoding="utf-8"), "# user edit\n")
            self.assertEqual(run_cli("dev-shell", "--force").returncode, 0)
            self.assertIn('custom_palette = "Lyraster"', (xdg / "noctalia/config.toml").read_text(encoding="utf-8"))
            self.assertEqual(sha_file.read_text(encoding="utf-8").strip(), expected_sha)

    def test_firstboot_autologin_fstab_cleanup_and_zsh_sandbox(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            etc = root / "etc"
            greetd_dir = etc / "greetd"
            state_dir = root / "var/lib/lyraster"
            bindir = root / "bin"
            log_file = root / "firstboot_calls.log"

            greetd_dir.mkdir(parents=True)
            state_dir.mkdir(parents=True)
            bindir.mkdir(parents=True)

            passwd_file = etc / "passwd"
            passwd_file.write_text(
                "root:x:0:0:root:/root:/bin/bash\n"
                "greetd:x:990:990:greetd:/:/sbin/nologin\n"
                "vega:x:1000:1000:Vega:/home/vega:/bin/bash\n",
                encoding="utf-8",
            )

            fstab_file = etc / "fstab"
            fstab_file.write_text(
                "# Top-level fstab comment\n"
                "  # / indented comment must stay\n"
                "\n"
                "UUID=1111-AAAA / xfs defaults 0 0\n"
                "UUID=2222-BBBB /boot ext4 defaults 1 2\n"
                "UUID=3333-CCCC /boot/efi vfat umask=0077,shortname=winnt 0 2\n"
                "UUID=4444-DDDD /var xfs defaults 0 0\n",
                encoding="utf-8",
            )

            make_stub(
                bindir / "id",
                'if [ "${1:-}" = "-u" ] && [ "${2:-}" = "greetd" ]; then echo 990; exit 0; fi\n'
                'exec /usr/bin/id "$@"\n',
            )
            make_stub(
                bindir / "getent",
                f'if [ "${{1:-}}" = "passwd" ]; then grep "^${{2:-}}:" "{passwd_file}"; exit $?; fi\nexit 1\n',
            )
            make_stub(bindir / "usermod", f'echo "usermod $*" >> "{log_file}"\n')
            make_stub(bindir / "restorecon", f'echo "restorecon $*" >> "{log_file}"\n')
            make_stub(bindir / "systemctl", f'echo "systemctl $*" >> "{log_file}"\n')

            ostree_marker = root / "run/ostree-booted"
            ostree_marker.parent.mkdir(parents=True, exist_ok=True)
            ostree_marker.write_text("", encoding="utf-8")

            fb_src = (REPO_ROOT / "system_files/usr/libexec/lyraster-firstboot-autologin").read_text(encoding="utf-8")
            # Redirect /etc/* and /var/lib/lyraster paths into sandbox
            fb_patched = (
                fb_src.replace("/etc/greetd/.config.toml.XXXXXX", str(greetd_dir / ".config.toml.XXXXXX"))
                .replace("/etc/greetd/config.toml", str(greetd_dir / "config.toml"))
                .replace("mkdir -p /etc/greetd", f"mkdir -p {greetd_dir}")
                .replace("/var/lib/lyraster", str(state_dir))
                .replace("/etc/passwd", str(passwd_file))
                .replace("/etc/.fstab.XXXXXX", str(etc / ".fstab.XXXXXX"))
                .replace("/etc/fstab", str(fstab_file))
                .replace("/run/systemd/system", str(root / "run/systemd/system"))
            )
            fb_script = bindir / "lyraster-firstboot-autologin"
            fb_script.write_text(fb_patched, encoding="utf-8")
            fb_script.chmod(0o755)

            res = subprocess.run(
                ["bash", str(fb_script)],
                env={
                    "PATH": f"{bindir}:/usr/bin:/bin",
                    "HOME": str(root),
                    "LYRASTER_OSTREE_MARKER": str(ostree_marker),
                },
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"firstboot failed: stdout={res.stdout!r} stderr={res.stderr!r}")

            greetd_conf = (greetd_dir / "config.toml").read_text(encoding="utf-8")
            self.assertIn('user = "vega"', greetd_conf)
            self.assertIn('command = "/usr/libexec/lyraster-niri-session"', greetd_conf)
            self.assertIn(
                'command = "tuigreet --time --remember --cmd /usr/libexec/lyraster-niri-session"',
                greetd_conf,
            )
            self.assertTrue((state_dir / "autologin-configured").is_file())

            calls = log_file.read_text(encoding="utf-8").splitlines()
            self.assertIn("usermod -s /usr/bin/zsh vega", calls)

            new_fstab = fstab_file.read_text(encoding="utf-8")
            self.assertNotIn("UUID=1111-AAAA", new_fstab)
            self.assertIn("# Top-level fstab comment", new_fstab)
            self.assertIn("  # / indented comment must stay", new_fstab)
            self.assertIn("UUID=2222-BBBB /boot ext4 defaults 1 2", new_fstab)
            self.assertIn("UUID=3333-CCCC /boot/efi vfat umask=0077,shortname=winnt 0 2", new_fstab)
            self.assertIn("UUID=4444-DDDD /var xfs defaults 0 0", new_fstab)

            # Custom non-bash shell (e.g. fish) must be preserved
            passwd_file.write_text("vega:x:1000:1000:Vega:/home/vega:/usr/bin/fish\n", encoding="utf-8")
            log_file.write_text("", encoding="utf-8")
            res_fish = subprocess.run(
                ["bash", str(fb_script)],
                env={
                    "PATH": f"{bindir}:/usr/bin:/bin",
                    "HOME": str(root),
                    "LYRASTER_OSTREE_MARKER": str(ostree_marker),
                },
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_fish.returncode, 0, res_fish.stderr)
            self.assertEqual(log_file.read_text(encoding="utf-8").strip(), "")

    def test_os_release_sync_propagates_ota_upgrades(self) -> None:
        """lyraster-os-release-sync replaces symlink on first boot and updates /etc/os-release on OTA upgrade."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            src = root / "usr/share/lyraster/os-release"
            usr_lib = root / "usr/lib/os-release"
            dst = root / "etc/os-release"
            src.parent.mkdir(parents=True)
            usr_lib.parent.mkdir(parents=True)
            dst.parent.mkdir(parents=True)

            shutil.copy2(REPO_ROOT / "system_files/usr/share/lyraster/os-release", src)
            shutil.copy2(REPO_ROOT / "system_files/usr/lib/os-release", usr_lib)
            os.symlink(usr_lib, dst)

            sync_bin = REPO_ROOT / "system_files/usr/libexec/lyraster-os-release-sync"
            env = {
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "LYRASTER_OS_RELEASE_SRC": str(src),
                "LYRASTER_OS_RELEASE_DST": str(dst),
            }
            res1 = subprocess.run(["bash", str(sync_bin)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(res1.returncode, 0, res1.stderr)
            self.assertFalse(dst.is_symlink(), "/etc/os-release symlink must be replaced with regular file")
            self.assertIn('VERSION="LYR-01 Arpeggio"', dst.read_text(encoding="utf-8"))
            self.assertIn("ID=lyrasteros", dst.read_text(encoding="utf-8"))

            # Simulate atomic bootc upgrade to LYR-02
            src.write_text(
                src.read_text(encoding="utf-8").replace("LYR-01", "LYR-02").replace("Arpeggio", "Nocturne"),
                encoding="utf-8",
            )
            res2 = subprocess.run(["bash", str(sync_bin)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(res2.returncode, 0, res2.stderr)
            self.assertIn('VERSION="LYR-02 Nocturne"', dst.read_text(encoding="utf-8"))

    def test_lyraster_update_uses_bootc_status_json_with_sudo(self) -> None:
        """lyraster update must check staged deployment via privileged bootc status --json."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            bindir = root / "bin"
            bindir.mkdir(parents=True)
            log_file = root / "bootc.log"
            staged_flag = root / "staged"

            make_stub(
                bindir / "sudo",
                f'echo "sudo $*" >> "{log_file}"\nexec "$@"\n',
            )
            make_stub(
                bindir / "bootc",
                f'''echo "bootc $*" >> "{log_file}"
if [ "${{1:-}}" = "status" ] && [ "${{2:-}}" = "--json" ]; then
  if [ -f "{staged_flag}" ]; then
    echo '{{"status": {{"staged": {{"image": {{"image": "ghcr.io/lyraster/lyrasteros:lyr-02"}}}}}}}}'
  else
    echo '{{"status": {{"staged": null}}}}'
  fi
fi
exit 0
''',
            )

            cli = REPO_ROOT / "system_files/usr/bin/lyraster"
            env = {"PATH": f"{bindir}:/usr/bin:/bin", "HOME": str(root)}

            staged_flag.write_text("1", encoding="utf-8")
            res_staged = subprocess.run([str(cli), "update"], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(res_staged.returncode, 0, res_staged.stderr)
            self.assertIn("updated deployment is staged", res_staged.stdout)
            calls = log_file.read_text(encoding="utf-8")
            if os.geteuid() != 0:
                self.assertIn("sudo bootc status --json", calls)

            staged_flag.unlink()
            res_clean = subprocess.run([str(cli), "update"], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(res_clean.returncode, 0, res_clean.stderr)
            self.assertIn("System is up to date", res_clean.stdout)

    def test_lyraster_curated_homebrew_readonly_uninstall_and_sha_check(self) -> None:
        """lyraster-curated safely removes read-only git pack files and rejects corrupted Homebrew installer."""
        import importlib.machinery
        import importlib.util

        curated_path = REPO_ROOT / "system_files/usr/bin/lyraster-curated"
        loader = importlib.machinery.SourceFileLoader("lyraster_curated_mod", str(curated_path))
        spec = importlib.util.spec_from_loader("lyraster_curated_mod", loader)
        assert spec is not None
        mod = importlib.util.module_from_spec(spec)
        loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            brew_dir = root / "linuxbrew/.linuxbrew"
            pack_dir = brew_dir / "Homebrew/.git/objects/pack"
            pack_dir.mkdir(parents=True)
            ro_file = pack_dir / "pack-test.idx"
            ro_file.write_bytes(b"pack")
            ro_file.chmod(0o444)
            pack_dir.chmod(0o555)

            old_prefix = os.environ.get("LYRASTER_HOMEBREW_PREFIX")
            os.environ["LYRASTER_HOMEBREW_PREFIX"] = str(brew_dir)
            try:
                ok, err = mod.run_app_action({"id": "homebrew", "kind": "homebrew", "ref": ""}, install=False)
                self.assertTrue(ok, f"remove_tree_safe failed on read-only files: {err}")
                self.assertFalse(brew_dir.exists())

                # Verify tampered curl output fails SHA-256 verification
                bindir = root / "bin"
                bindir.mkdir(parents=True)
                make_stub(
                    bindir / "curl",
                    'out=""\nwhile [ "$#" -gt 0 ]; do\n  if [ "$1" = "-o" ]; then out="$2"; shift 2; continue; fi\n  shift\ndone\necho "tampered" > "$out"\nexit 0\n',
                )
                old_path = os.environ.get("PATH", "")
                os.environ["PATH"] = f"{bindir}:/usr/bin:/bin"
                try:
                    ok2, err2 = mod.run_app_action({"id": "homebrew", "kind": "homebrew", "ref": ""}, install=True)
                    self.assertFalse(ok2)
                    self.assertIn("SHA-256", err2)
                finally:
                    os.environ["PATH"] = old_path
            finally:
                if old_prefix is None:
                    os.environ.pop("LYRASTER_HOMEBREW_PREFIX", None)
                else:
                    os.environ["LYRASTER_HOMEBREW_PREFIX"] = old_prefix

    def test_lyraster_niri_session_handles_fish_shell_safely(self) -> None:
        """lyraster-niri-session must not pass bash printf %q syntax into fish when SHELL=/usr/bin/fish."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            bindir = root / "bin"
            home = root / "home"
            bindir.mkdir(parents=True)
            home.mkdir(parents=True)
            log_file = root / "niri_session.log"

            fake_niri = bindir / "niri-session"
            make_stub(fake_niri, f'echo "niri-session $* LANG=${{LANG:-}}" >> "{log_file}"\n')

            wrap_src = (REPO_ROOT / "system_files/usr/libexec/lyraster-niri-session").read_text(encoding="utf-8")
            wrap_patched = wrap_src.replace("/usr/bin/niri-session", str(fake_niri))
            wrap = bindir / "lyraster-niri-session"
            wrap.write_text(wrap_patched, encoding="utf-8")
            wrap.chmod(0o755)

            env = {
                "PATH": f"{bindir}:/usr/bin:/bin",
                "HOME": str(home),
                "SHELL": "/usr/bin/fish",
            }
            res = subprocess.run(["bash", str(wrap)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, f"niri wrapper failed with fish SHELL: {res.stderr}")
            self.assertIn("niri-session -l", log_file.read_text(encoding="utf-8"))

    def test_session_init_unset_xdg_runtime_dir_avoids_predictable_tmp_paths(self) -> None:
        """When XDG_RUNTIME_DIR is unset, lyraster-session-init must use a private mktemp dir, never /tmp/lyraster-*."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            home = root / "home"
            bindir = root / "bin"
            fake_tmp = root / "shared_tmp"
            home.mkdir(parents=True)
            bindir.mkdir(parents=True)
            fake_tmp.mkdir(parents=True)

            make_stub(bindir / "lyraster", "exit 0\n")
            make_stub(bindir / "fcitx5", "exit 0\n")
            make_stub(bindir / "noctalia", "exit 0\n")
            make_stub(bindir / "pgrep", "exit 1\n")

            sinit = REPO_ROOT / "system_files/usr/libexec/lyraster-session-init"
            env = {
                "HOME": str(home),
                "PATH": f"{bindir}:/usr/bin:/bin",
                "TMPDIR": str(fake_tmp),
            }
            res = subprocess.run(["bash", str(sinit)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertFalse((fake_tmp / "lyraster-noctalia.log").exists())
            self.assertFalse((fake_tmp / "lyraster-arpeggio-played").exists())
            private_dirs = list(fake_tmp.glob("lyraster-runtime.*"))
            self.assertEqual(len(private_dirs), 1)
            self.assertEqual(private_dirs[0].stat().st_mode & 0o777, 0o700)

    def test_lyraster_about_and_curated_cli_bilingual(self) -> None:
        about_bin = REPO_ROOT / "system_files/usr/bin/lyraster-about"
        curated_bin = REPO_ROOT / "system_files/usr/bin/lyraster-curated"
        catalog = REPO_ROOT / "system_files/usr/share/lyraster/curated-apps.json"

        os_release_file = str(REPO_ROOT / "system_files/usr/share/lyraster/os-release")
        env_en = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "LC_ALL": "C.UTF-8",
            "LANG": "C.UTF-8",
            "LYRASTER_OS_RELEASE_FILE": os_release_file,
        }
        res_en = subprocess.run([sys.executable, str(about_bin), "--text"], env=env_en, capture_output=True, text=True, check=False)
        self.assertEqual(res_en.returncode, 0, res_en.stderr)
        self.assertIn("LyrasterOS", res_en.stdout)
        self.assertIn("LYR-01 Arpeggio", res_en.stdout)
        self.assertIn("GNU GPL v3.0", res_en.stdout)
        self.assertIn("All Rights Reserved", res_en.stdout)

        env_zh = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "LC_MESSAGES": "zh_CN.UTF-8",
            "LANG": "zh_CN.UTF-8",
            "LYRASTER_OS_RELEASE_FILE": os_release_file,
        }
        res_zh = subprocess.run([sys.executable, str(about_bin), "--text"], env=env_zh, capture_output=True, text=True, check=False)
        self.assertEqual(res_zh.returncode, 0, res_zh.stderr)
        self.assertIn("操作系统：LyrasterOS", res_zh.stdout)
        self.assertIn("版本：LYR-01 Arpeggio", res_zh.stdout)
        self.assertIn("保留所有权利", res_zh.stdout)

        env_curated = dict(env_en)
        env_curated["LYRASTER_CURATED_CATALOG"] = str(catalog)

        # aarch64 hides x86_64-only Steam (12 apps) and refuses --install steam cleanly
        env_arm = dict(env_curated, LYRASTER_ARCH="aarch64")
        res_arm = subprocess.run(
            [sys.executable, str(curated_bin), "--list"],
            env=env_arm,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res_arm.returncode, 0, res_arm.stderr)
        for app_id in (
            "libreoffice", "papers", "apostrophe", "showtime", "amberol",
            "resources", "warehouse", "flatseal", "localsend", "homebrew", "boxbuddy", "vscodium",
        ):
            self.assertIn(f"  {app_id} ", res_arm.stdout)
        self.assertNotIn("  steam ", res_arm.stdout)
        self.assertNotIn("Gaming", res_arm.stdout)

        res_arm_steam_en = subprocess.run(
            [sys.executable, str(curated_bin), "--install", "steam"],
            env=env_arm,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(res_arm_steam_en.returncode, 0)
        self.assertIn("x86_64", res_arm_steam_en.stderr)

        env_arm_zh = dict(env_zh, LYRASTER_CURATED_CATALOG=str(catalog), LYRASTER_ARCH="aarch64")
        res_arm_steam_zh = subprocess.run(
            [sys.executable, str(curated_bin), "--install", "steam"],
            env=env_arm_zh,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(res_arm_steam_zh.returncode, 0)
        self.assertIn("仅支持 x86_64", res_arm_steam_zh.stderr)

        # x86_64 shows all 13 apps including Steam under Gaming
        env_x86 = dict(env_curated, LYRASTER_ARCH="x86_64")
        res_x86 = subprocess.run(
            [sys.executable, str(curated_bin), "--list"],
            env=env_x86,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res_x86.returncode, 0, res_x86.stderr)
        self.assertIn("Gaming", res_x86.stdout)
        self.assertIn("  steam ", res_x86.stdout)

    def test_lyraster_nvidia_cli_transitions_and_guards(self) -> None:
        """lyraster nvidia enforces x86_64 guard, symmetric tag switches, idempotency, and sudo fallback."""
        cli = REPO_ROOT / "system_files/usr/bin/lyraster"
        os_release_file = str(REPO_ROOT / "system_files/usr/share/lyraster/os-release")

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            bindir = root / "bin"
            home = root / "home"
            bindir.mkdir(parents=True)
            home.mkdir(parents=True)
            switch_log = root / "switch.log"
            ref_file = root / "booted_ref.txt"
            variant_file = root / "gpu-variant"

            # Fake bootc: status --json requires FAKE_SUDO=1 (simulating root-only bootc status)
            make_stub(
                bindir / "bootc",
                f'''if [ "${{1:-}}" = "status" ] && [ "${{2:-}}" = "--json" ]; then
  if [ "${{FAKE_SUDO:-0}}" != "1" ] && [ "$(id -u)" -ne 0 ]; then
    echo "bootc status requires root" >&2
    exit 1
  fi
  ref="$(cat "{ref_file}" 2>/dev/null || true)"
  printf '{{"status":{{"booted":{{"image":{{"image":{{"image":"%s"}}}}}}}}}}\\n' "$ref"
  exit 0
fi
if [ "${{1:-}}" = "switch" ]; then
  echo "switch:$2" >> "{switch_log}"
  exit 0
fi
exit 0
''',
            )
            # Fake sudo: fails on -n (uncached ticket), succeeds interactively and sets FAKE_SUDO=1
            make_stub(
                bindir / "sudo",
                '''if [ "${1:-}" = "-n" ]; then
  exit 1
fi
export FAKE_SUDO=1
exec "$@"
''',
            )

            base_env = {
                "PATH": f"{bindir}:/usr/bin:/bin",
                "HOME": str(home),
                "LYRASTER_OS_RELEASE_FILE": os_release_file,
                "LYRASTER_GPU_VARIANT_FILE": str(variant_file),
            }

            # 1. status on standard image (does not prompt via interactive sudo)
            ref_file.write_text("ghcr.io/lyraster/lyrasteros:arpeggio\n", encoding="utf-8")
            res_st = subprocess.run(["bash", str(cli), "nvidia", "status"], env=dict(base_env, LYRASTER_ARCH="x86_64"), capture_output=True, text=True, check=False)
            self.assertEqual(res_st.returncode, 0, res_st.stderr)
            self.assertIn("nvidia: off (standard)", res_st.stdout)

            # 2. aarch64 refuses `lyraster nvidia on`
            res_arm = subprocess.run(["bash", str(cli), "nvidia", "on"], env=dict(base_env, LYRASTER_ARCH="aarch64"), capture_output=True, text=True, check=False)
            self.assertNotEqual(res_arm.returncode, 0)
            self.assertIn("x86_64", res_arm.stderr)
            self.assertFalse(switch_log.exists())

            # 3. x86_64 :arpeggio -> :arpeggio-nvidia (via interactive sudo status fallback)
            res_on_arp = subprocess.run(["bash", str(cli), "nvidia", "on"], env=dict(base_env, LYRASTER_ARCH="x86_64"), capture_output=True, text=True, check=False)
            self.assertEqual(res_on_arp.returncode, 0, res_on_arp.stderr)
            self.assertIn("Secure Boot", res_on_arp.stdout)
            self.assertEqual(switch_log.read_text(encoding="utf-8").strip().splitlines()[-1], "switch:ghcr.io/lyraster/lyrasteros:arpeggio-nvidia")

            # 4. x86_64 :lyr-01 -> :arpeggio-nvidia
            ref_file.write_text("ghcr.io/lyraster/lyrasteros:lyr-01\n", encoding="utf-8")
            res_on_lyr = subprocess.run(["bash", str(cli), "nvidia", "on"], env=dict(base_env, LYRASTER_ARCH="x86_64"), capture_output=True, text=True, check=False)
            self.assertEqual(res_on_lyr.returncode, 0, res_on_lyr.stderr)
            self.assertEqual(switch_log.read_text(encoding="utf-8").strip().splitlines()[-1], "switch:ghcr.io/lyraster/lyrasteros:arpeggio-nvidia")

            # 5. x86_64 :latest -> :nvidia
            ref_file.write_text("ghcr.io/lyraster/lyrasteros:latest\n", encoding="utf-8")
            res_on_lat = subprocess.run(["bash", str(cli), "nvidia", "on"], env=dict(base_env, LYRASTER_ARCH="x86_64"), capture_output=True, text=True, check=False)
            self.assertEqual(res_on_lat.returncode, 0, res_on_lat.stderr)
            self.assertEqual(switch_log.read_text(encoding="utf-8").strip().splitlines()[-1], "switch:ghcr.io/lyraster/lyrasteros:nvidia")

            # 6. idempotent `on` when already on :arpeggio-nvidia + `status` & `info` GPU line
            variant_file.write_text("nvidia-open\n", encoding="utf-8")
            ref_file.write_text("ghcr.io/lyraster/lyrasteros:arpeggio-nvidia\n", encoding="utf-8")
            before_count = len(switch_log.read_text(encoding="utf-8").strip().splitlines())
            res_idem_on = subprocess.run(["bash", str(cli), "nvidia", "on"], env=dict(base_env, LYRASTER_ARCH="x86_64"), capture_output=True, text=True, check=False)
            self.assertEqual(res_idem_on.returncode, 0, res_idem_on.stderr)
            self.assertIn("already enabled", res_idem_on.stdout)
            self.assertEqual(len(switch_log.read_text(encoding="utf-8").strip().splitlines()), before_count)

            res_st_on = subprocess.run(["bash", str(cli), "nvidia", "status"], env=dict(base_env, LYRASTER_ARCH="x86_64"), capture_output=True, text=True, check=False)
            self.assertEqual(res_st_on.returncode, 0, res_st_on.stderr)
            self.assertIn("nvidia: on (nvidia-open)", res_st_on.stdout)

            res_info = subprocess.run(["bash", str(cli), "info"], env=dict(base_env, LYRASTER_ARCH="x86_64"), capture_output=True, text=True, check=False)
            self.assertEqual(res_info.returncode, 0, res_info.stderr)
            self.assertIn("GPU:     NVIDIA Open (nvidia-open)", res_info.stdout)

            # 7. `off` on :arpeggio-nvidia -> :arpeggio
            res_off_arp = subprocess.run(["bash", str(cli), "nvidia", "off"], env=dict(base_env, LYRASTER_ARCH="x86_64"), capture_output=True, text=True, check=False)
            self.assertEqual(res_off_arp.returncode, 0, res_off_arp.stderr)
            self.assertEqual(switch_log.read_text(encoding="utf-8").strip().splitlines()[-1], "switch:ghcr.io/lyraster/lyrasteros:arpeggio")

            # 8. `off` on :nvidia -> :latest
            ref_file.write_text("ghcr.io/lyraster/lyrasteros:nvidia\n", encoding="utf-8")
            res_off_lat = subprocess.run(["bash", str(cli), "nvidia", "off"], env=dict(base_env, LYRASTER_ARCH="x86_64"), capture_output=True, text=True, check=False)
            self.assertEqual(res_off_lat.returncode, 0, res_off_lat.stderr)
            self.assertEqual(switch_log.read_text(encoding="utf-8").strip().splitlines()[-1], "switch:ghcr.io/lyraster/lyrasteros:latest")

            # 9. idempotent `off` when already standard
            variant_file.unlink()
            ref_file.write_text("ghcr.io/lyraster/lyrasteros:arpeggio\n", encoding="utf-8")
            before_off_count = len(switch_log.read_text(encoding="utf-8").strip().splitlines())
            res_idem_off = subprocess.run(["bash", str(cli), "nvidia", "off"], env=dict(base_env, LYRASTER_ARCH="x86_64"), capture_output=True, text=True, check=False)
            self.assertEqual(res_idem_off.returncode, 0, res_idem_off.stderr)
            self.assertIn("already on standard image", res_idem_off.stdout)
            self.assertEqual(len(switch_log.read_text(encoding="utf-8").strip().splitlines()), before_off_count)

    def test_session_init_systemd_user_accepts_starting_and_degraded(self) -> None:
        """lyraster-session-init must use lyraster-desktop.target when is-system-running returns starting/degraded (exit 1)."""
        for state in ("starting", "degraded"):
            with self.subTest(state=state), tempfile.TemporaryDirectory() as tmpdir:
                root = Path(tmpdir)
                home = root / "home"
                bindir = root / "bin"
                runtime_dir = root / "runtime"
                log_file = root / "sys.log"
                home.mkdir(parents=True)
                bindir.mkdir(parents=True)
                runtime_dir.mkdir(parents=True)

                make_stub(bindir / "lyraster", "exit 0\n")
                make_stub(bindir / "fcitx5", f'echo "direct-fcitx5" >> "{log_file}"\n')
                make_stub(bindir / "noctalia", f'echo "direct-noctalia" >> "{log_file}"\n')
                make_stub(bindir / "pgrep", "exit 1\n")
                make_stub(
                    bindir / "systemctl",
                    f'''echo "systemctl $*" >> "{log_file}"
if [ "${{1:-}}" = "--user" ] && [ "${{2:-}}" = "is-system-running" ]; then
  echo "{state}"
  exit 1
fi
exit 0
''',
                )

                sinit = REPO_ROOT / "system_files/usr/libexec/lyraster-session-init"
                env = {
                    "HOME": str(home),
                    "PATH": f"{bindir}:/usr/bin:/bin",
                    "XDG_RUNTIME_DIR": str(runtime_dir),
                    "WAYLAND_DISPLAY": "wayland-1",
                    "LANG": "zh_CN.UTF-8",
                    "QT_IM_MODULES": "wayland;fcitx",
                }
                res = subprocess.run(["bash", str(sinit)], env=env, capture_output=True, text=True, check=False)
                self.assertEqual(res.returncode, 0, res.stderr)
                calls = log_file.read_text(encoding="utf-8")
                self.assertIn("systemctl --user start --no-block lyraster-desktop.target", calls)
                self.assertIn("systemctl --user import-environment", calls)
                self.assertIn("LANG", calls)
                self.assertIn("QT_IM_MODULES", calls)
                self.assertNotIn("direct-noctalia", calls)
                self.assertNotIn("direct-fcitx5", calls)

    def test_lyraster_curated_rootless_homebrew_hardening(self) -> None:
        """lyraster-curated sets HOMEBREW_NO_SUDO=1, checks parent writability, and removes empty mismatched-owner .linuxbrew."""
        import importlib.machinery
        import importlib.util
        from unittest import mock

        curated_path = REPO_ROOT / "system_files/usr/bin/lyraster-curated"
        loader = importlib.machinery.SourceFileLoader("lyraster_curated_hardening", str(curated_path))
        spec = importlib.util.spec_from_loader("lyraster_curated_hardening", loader)
        assert spec is not None
        mod = importlib.util.module_from_spec(spec)
        loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            bindir = root / "bin"
            bindir.mkdir(parents=True)
            env_log = root / "brew_env.log"

            payload = b"#!/usr/bin/env bash\nprintf 'NO_SUDO=%s NONINT=%s\\n' \"${HOMEBREW_NO_SUDO:-}\" \"${NONINTERACTIVE:-}\" > \"" + str(env_log).encode() + b"\"\n"
            payload_sha = hashlib.sha256(payload).hexdigest()
            payload_file = root / "fake_install.sh"
            payload_file.write_bytes(payload)

            make_stub(
                bindir / "curl",
                f'out=""\nwhile [ "$#" -gt 0 ]; do\n  if [ "$1" = "-o" ]; then out="$2"; shift 2; continue; fi\n  shift\ndone\ncp "{payload_file}" "$out"\nexit 0\n',
            )

            old_prefix = os.environ.get("LYRASTER_HOMEBREW_PREFIX")
            old_path = os.environ.get("PATH", "")
            old_sha = mod.HOMEBREW_INSTALL_SHA256
            os.environ["PATH"] = f"{bindir}:/usr/bin:/bin"
            mod.HOMEBREW_INSTALL_SHA256 = payload_sha
            try:
                # 1. Missing/non-existent parent fails cleanly before downloading
                missing_brew = root / "missing_parent/.linuxbrew"
                os.environ["LYRASTER_HOMEBREW_PREFIX"] = str(missing_brew)
                ok_miss, err_miss = mod.run_app_action({"id": "homebrew", "kind": "homebrew", "ref": ""}, install=True)
                self.assertFalse(ok_miss)
                self.assertIn("no write permission", err_miss)

                # 2. Empty mismatched-owner .linuxbrew is removed and installer receives HOMEBREW_NO_SUDO=1
                brew_dir = root / "linuxbrew/.linuxbrew"
                brew_dir.mkdir(parents=True)
                os.environ["LYRASTER_HOMEBREW_PREFIX"] = str(brew_dir)

                real_stat = Path.stat

                class _FakeStat:
                    def __init__(self, st: os.stat_result, uid: int) -> None:
                        self._st = st
                        self.st_uid = uid

                    def __getattr__(self, name: str):
                        return getattr(self._st, name)

                def fake_stat(self_p: Path, *args, **kwargs):
                    st = real_stat(self_p, *args, **kwargs)
                    if self_p == brew_dir:
                        return _FakeStat(st, os.geteuid() + 1)
                    return st

                with mock.patch.object(Path, "stat", fake_stat):
                    ok_inst, err_inst = mod.run_app_action({"id": "homebrew", "kind": "homebrew", "ref": ""}, install=True)
                self.assertTrue(ok_inst, f"rootless Homebrew install failed: {err_inst}")
                self.assertFalse(brew_dir.exists(), "empty mismatched-owner .linuxbrew should have been removed before install")
                self.assertIn("NO_SUDO=1 NONINT=1", env_log.read_text(encoding="utf-8"))
            finally:
                mod.HOMEBREW_INSTALL_SHA256 = old_sha
                os.environ["PATH"] = old_path
                if old_prefix is None:
                    os.environ.pop("LYRASTER_HOMEBREW_PREFIX", None)
                else:
                    os.environ["LYRASTER_HOMEBREW_PREFIX"] = old_prefix

    def test_nvidia_gpu_generator_and_prime_run(self) -> None:
        """20-lyraster-gpu emits LIBVA_DRIVER_NAME=nvidia only on pure NVIDIA systems; prime-run sets offload env."""
        gpu_gen = REPO_ROOT / "system_files_nvidia/usr/lib/systemd/user-environment-generators/20-lyraster-gpu"
        prime_run = REPO_ROOT / "system_files_nvidia/usr/bin/prime-run"

        def run_gen(cards: dict[str, str | None], connectors: tuple[str, ...] = ()) -> str:
            with tempfile.TemporaryDirectory() as tmpdir:
                sysfs = Path(tmpdir) / "drm"
                sysfs.mkdir()
                for card_name, vendor in cards.items():
                    dev_dir = sysfs / card_name / "device"
                    dev_dir.mkdir(parents=True)
                    if vendor is not None:
                        (dev_dir / "vendor").write_text(f"{vendor}\n", encoding="utf-8")
                for conn in connectors:
                    (sysfs / conn).mkdir()
                res = subprocess.run(
                    ["bash", str(gpu_gen)],
                    env={"PATH": "/usr/bin:/bin", "LYRASTER_DRM_SYSFS_DIR": str(sysfs)},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(res.returncode, 0, res.stderr)
                return res.stdout

        # Pure NVIDIA (+ connector subdir ignored) -> emits LIBVA_DRIVER_NAME=nvidia
        self.assertEqual(
            run_gen({"card0": "0x10de"}, connectors=("card0-DP-1", "card0-HDMI-A-1")),
            "LIBVA_DRIVER_NAME=nvidia\n",
        )
        # Dual NVIDIA (mixed case) -> emits LIBVA_DRIVER_NAME=nvidia
        self.assertEqual(
            run_gen({"card0": "0x10de", "card1": "0x10DE"}),
            "LIBVA_DRIVER_NAME=nvidia\n",
        )
        # Intel + NVIDIA Optimus hybrid -> empty
        self.assertEqual(run_gen({"card0": "0x8086", "card1": "0x10de"}), "")
        # AMD + NVIDIA hybrid -> empty
        self.assertEqual(run_gen({"card0": "0x1002", "card1": "0x10de"}), "")
        # Intel-only -> empty
        self.assertEqual(run_gen({"card0": "0x8086"}), "")
        # Empty DRM dir -> empty
        self.assertEqual(run_gen({}), "")

        # prime-run without args exits 2 with usage
        res_noarg = subprocess.run(["bash", str(prime_run)], capture_output=True, text=True, check=False)
        self.assertEqual(res_noarg.returncode, 2)
        self.assertIn("Usage: prime-run", res_noarg.stderr)

        # prime-run sets all offload env vars and forwards command/args
        res_run = subprocess.run(
            [
                "bash",
                str(prime_run),
                sys.executable,
                "-c",
                "import os, sys; print(os.environ['__NV_PRIME_RENDER_OFFLOAD'], "
                "os.environ['__NV_PRIME_RENDER_OFFLOAD_PROVIDER'], "
                "os.environ['__GLX_VENDOR_LIBRARY_NAME'], "
                "os.environ['__VK_LAYER_NV_optimus'], "
                "os.environ['LIBVA_DRIVER_NAME'], "
                "os.environ['NVD_BACKEND'], sys.argv[1:])",
                "arg1",
                "arg 2",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res_run.returncode, 0, res_run.stderr)
        self.assertIn("1 NVIDIA-G0 nvidia NVIDIA_only nvidia direct ['arg1', 'arg 2']", res_run.stdout)

    def test_desktop_distrobox_container_id_prompt(self) -> None:
        """Desktop skel .bashrc displays @CONTAINER_ID inside Distrobox and @\\h on host."""
        bashrc = REPO_ROOT / "system_files/etc/skel/.bashrc"
        res_host = subprocess.run(
            ["bash", "-ic", f"source '{bashrc}'; printf '%s' \"$PS1\""],
            env={"PATH": "/usr/bin:/bin", "HOME": "/tmp"},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res_host.returncode, 0, res_host.stderr)
        self.assertIn(r"@\h", res_host.stdout)

        res_box = subprocess.run(
            ["bash", "-ic", f"source '{bashrc}'; printf '%s' \"$PS1\""],
            env={"PATH": "/usr/bin:/bin", "HOME": "/tmp", "CONTAINER_ID": "Amaryllis"},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res_box.returncode, 0, res_box.stderr)
        self.assertIn("@Amaryllis", res_box.stdout)

    def test_lyraster_switcher_native_niri_cli_and_dark_mode_sync(self) -> None:
        """lyraster switcher dispatches native Niri 3D actions and theme/theme-sync reconcile GTK settings.ini + gsettings."""
        cli_src = (REPO_ROOT / "system_files/usr/bin/lyraster").read_text(encoding="utf-8")

        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            bindir = root / "bin"
            home = root / "home"
            bindir.mkdir(parents=True)
            home.mkdir(parents=True)
            cli = bindir / "lyraster"
            cli.write_text(
                cli_src.replace("/usr/share/lyraster", str(REPO_ROOT / "system_files/usr/share/lyraster")),
                encoding="utf-8",
            )
            cli.chmod(0o755)
            log_file = root / "calls.log"

            make_stub(bindir / "niri", f'echo "niri $*" >> "{log_file}"\n')
            make_stub(bindir / "gsettings", f'echo "gsettings $*" >> "{log_file}"\n')
            make_stub(bindir / "noctalia", f'echo "noctalia $*" >> "{log_file}"\n')

            env = {
                "PATH": f"{bindir}:/usr/bin:/bin",
                "HOME": str(home),
                "XDG_CONFIG_HOME": str(home / ".config"),
                "LYRASTER_BRAND_DIR": str(REPO_ROOT / "system_files/usr/share/lyraster"),
            }

            # 1. Invalid switcher mode exits non-zero
            res_bad = subprocess.run(["bash", str(cli), "switcher", "bogus"], env=env, capture_output=True, text=True, check=False)
            self.assertNotEqual(res_bad.returncode, 0)
            self.assertIn("arcade", res_bad.stderr)

            # 2. `lyraster switcher arcade|cascade` dispatches native Niri actions
            for mode in ("arcade", "cascade"):
                res_ok = subprocess.run(["bash", str(cli), "switcher", mode], env=env, capture_output=True, text=True, check=False)
                self.assertEqual(res_ok.returncode, 0, res_ok.stderr)
            calls = log_file.read_text(encoding="utf-8")
            self.assertIn("niri msg action toggle-arcade", calls)
            self.assertIn("niri msg action toggle-cascade", calls)

            # 3. `lyraster theme` symlinks responsive gtk4.css, strips static prefer-dark from gtk-4.0/settings.ini,
            #    and updates gtk-3.0/settings.ini while preserving custom keys
            gtk4_ini = home / ".config/gtk-4.0/settings.ini"
            gtk4_ini.parent.mkdir(parents=True, exist_ok=True)
            gtk4_ini.write_text("[Settings]\ngtk-font-name=DM Sans 11\ngtk-application-prefer-dark-theme=1\n", encoding="utf-8")

            res_obs = subprocess.run(["bash", str(cli), "theme", "observatory", "--no-noctalia"], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(res_obs.returncode, 0, res_obs.stderr)
            self.assertEqual(
                os.readlink(home / ".config/gtk-4.0/gtk.css"),
                str(REPO_ROOT / "system_files/usr/share/lyraster/gtk/gtk4.css"),
            )
            ini4_txt = gtk4_ini.read_text(encoding="utf-8")
            self.assertIn("gtk-font-name=DM Sans 11", ini4_txt)
            self.assertNotIn("gtk-application-prefer-dark-theme", ini4_txt)
            self.assertIn("gtk-application-prefer-dark-theme=1", (home / ".config/gtk-3.0/settings.ini").read_text(encoding="utf-8"))

            res_con = subprocess.run(["bash", str(cli), "theme", "conservatory", "--no-noctalia"], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(res_con.returncode, 0, res_con.stderr)
            self.assertIn("gtk-application-prefer-dark-theme=0", (home / ".config/gtk-3.0/settings.ini").read_text(encoding="utf-8"))
            self.assertNotIn("gtk-application-prefer-dark-theme", gtk4_ini.read_text(encoding="utf-8"))

            # 4. `lyraster theme-sync dark` reconciles drifted gtk-3.0 settings.ini + gsettings even when THEME_FILE already says observatory,
            #    and triggers `niri msg action do-screen-transition --delay-ms 120` BEFORE gsettings when NIRI_SOCKET is active
            (home / ".config/lyraster").mkdir(parents=True, exist_ok=True)
            (home / ".config/lyraster/theme").write_text("observatory\n", encoding="utf-8")
            env_niri = dict(env, NIRI_SOCKET="/tmp/fake-niri.sock")
            log_file.write_text("", encoding="utf-8")
            res_sync = subprocess.run(["bash", str(cli), "theme-sync", "dark"], env=env_niri, capture_output=True, text=True, check=False)
            self.assertEqual(res_sync.returncode, 0, res_sync.stderr)
            self.assertIn("gtk-application-prefer-dark-theme=1", (home / ".config/gtk-3.0/settings.ini").read_text(encoding="utf-8"))
            sync_calls = log_file.read_text(encoding="utf-8")
            self.assertIn("niri msg action do-screen-transition --delay-ms 120", sync_calls)
            self.assertIn("gsettings set org.gnome.desktop.interface color-scheme prefer-dark", sync_calls)
            self.assertLess(
                sync_calls.index("niri msg action do-screen-transition --delay-ms 120"),
                sync_calls.index("gsettings set org.gnome.desktop.interface color-scheme prefer-dark"),
                "do-screen-transition must fire BEFORE gsettings color-scheme update",
            )
            self.assertNotIn("noctalia msg theme-mode-set", sync_calls)

            # 5. `lyraster theme conservatory` with NIRI_SOCKET triggers screen transition; `--no-transition` skips it
            log_file.write_text("", encoding="utf-8")
            res_tr = subprocess.run(["bash", str(cli), "theme", "conservatory", "--no-noctalia"], env=env_niri, capture_output=True, text=True, check=False)
            self.assertEqual(res_tr.returncode, 0, res_tr.stderr)
            tr_calls = log_file.read_text(encoding="utf-8")
            self.assertIn("niri msg action do-screen-transition --delay-ms 120", tr_calls)
            self.assertLess(
                tr_calls.index("niri msg action do-screen-transition --delay-ms 120"),
                tr_calls.index("gsettings set org.gnome.desktop.interface color-scheme prefer-light"),
            )

            log_file.write_text("", encoding="utf-8")
            res_notr = subprocess.run(["bash", str(cli), "theme", "observatory", "--no-noctalia", "--no-transition"], env=env_niri, capture_output=True, text=True, check=False)
            self.assertEqual(res_notr.returncode, 0, res_notr.stderr)
            notr_calls = log_file.read_text(encoding="utf-8")
            self.assertNotIn("do-screen-transition", notr_calls)
            self.assertIn("gsettings set org.gnome.desktop.interface color-scheme prefer-dark", notr_calls)

            # 6. `lyraster theme-sync light --no-transition` and one-shot `lyraster-no-transition-once` skip do-screen-transition
            log_file.write_text("", encoding="utf-8")
            res_ts_notr = subprocess.run(["bash", str(cli), "theme-sync", "light", "--no-transition"], env=env_niri, capture_output=True, text=True, check=False)
            self.assertEqual(res_ts_notr.returncode, 0, res_ts_notr.stderr)
            ts_notr_calls = log_file.read_text(encoding="utf-8")
            self.assertNotIn("do-screen-transition", ts_notr_calls)
            self.assertIn("gsettings set org.gnome.desktop.interface color-scheme prefer-light", ts_notr_calls)

            rt_dir = root / "runtime"
            rt_dir.mkdir(parents=True, exist_ok=True)
            once_flag = rt_dir / "lyraster-no-transition-once"
            once_flag.write_text("", encoding="utf-8")
            log_file.write_text("", encoding="utf-8")
            res_once = subprocess.run(
                ["bash", str(cli), "theme-sync", "dark"],
                env=dict(env_niri, XDG_RUNTIME_DIR=str(rt_dir)),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res_once.returncode, 0, res_once.stderr)
            self.assertFalse(once_flag.exists(), "lyraster-no-transition-once must be consumed on first theme-sync")
            self.assertNotIn("do-screen-transition", log_file.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
