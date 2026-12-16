#!/usr/bin/env python3
"""
Empirical Gate 2 regression tests for Noctalia v5.4+ runtime configuration loading.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _make_stub(path: Path, body: str) -> None:
    path.write_text("#!/usr/bin/env bash\n" + body, encoding="utf-8")
    path.chmod(0o755)


class TestNoctaliaRuntimeRegressions(unittest.TestCase):
    def test_session_init_seeds_noctalia_config_toml_and_preserves_existing(self) -> None:
        """Noctalia v5 reads $NOCTALIA_CONFIG_HOME / $XDG_CONFIG_HOME/noctalia, NOT /etc/xdg/noctalia.

        lyraster-session-init must seed ~/.config/noctalia/config.toml from /etc/xdg/noctalia/config.toml
        when absent (and preserve user-modified config.toml when already present).
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            home = root / "home"
            bindir = root / "bin"
            runtime_dir = root / "runtime"
            share = root / "usr/share/lyraster"
            noctalia_xdg = root / "etc/xdg/noctalia"
            skel = root / "etc/skel"

            home.mkdir(parents=True)
            bindir.mkdir(parents=True)
            runtime_dir.mkdir(parents=True)
            (share / "audio").mkdir(parents=True)
            (noctalia_xdg / "palettes").mkdir(parents=True)
            (skel / ".config/fcitx5").mkdir(parents=True)

            shutil.copy2(
                REPO_ROOT / "system_files/etc/xdg/noctalia/config.toml",
                noctalia_xdg / "config.toml",
            )
            shutil.copy2(
                REPO_ROOT / "system_files/etc/xdg/noctalia/palettes/Lyraster.json",
                noctalia_xdg / "palettes/Lyraster.json",
            )
            shutil.copy2(
                REPO_ROOT / "system_files/etc/skel/.config/fcitx5/profile",
                skel / ".config/fcitx5/profile",
            )

            _make_stub(bindir / "lyraster", "exit 0\n")
            _make_stub(bindir / "fcitx5", "exit 0\n")
            _make_stub(bindir / "noctalia", "exit 0\n")
            _make_stub(bindir / "pgrep", "exit 1\n")

            sinit_src = (REPO_ROOT / "system_files/usr/libexec/lyraster-session-init").read_text(encoding="utf-8")
            sinit_patched = (
                sinit_src.replace('NOCTALIA_XDG_DIR="/etc/xdg/noctalia"', f'NOCTALIA_XDG_DIR="{noctalia_xdg}"')
                .replace('SKEL_DIR="/etc/skel"', f'SKEL_DIR="{skel}"')
                .replace("/usr/share/lyraster", str(share))
            )
            sinit = bindir / "lyraster-session-init"
            sinit.write_text(sinit_patched, encoding="utf-8")
            sinit.chmod(0o755)

            env = {
                "HOME": str(home),
                "PATH": f"{bindir}:/usr/bin:/bin",
                "XDG_RUNTIME_DIR": str(runtime_dir),
            }
            res = subprocess.run(["bash", str(sinit)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, res.stderr)

            user_cfg = home / ".config/noctalia/config.toml"
            self.assertTrue(
                user_cfg.is_file(),
                "lyraster-session-init must seed ~/.config/noctalia/config.toml when absent "
                "(Noctalia v5 ignores /etc/xdg/noctalia/config.toml)",
            )
            self.assertEqual(
                user_cfg.read_text(encoding="utf-8"),
                (noctalia_xdg / "config.toml").read_text(encoding="utf-8"),
            )

            # Simulate atomic OTA update of /etc/xdg/noctalia/config.toml when user has NOT edited local copy
            updated_stock = (noctalia_xdg / "config.toml").read_text(encoding="utf-8") + "\n# ota-default-v2\n"
            (noctalia_xdg / "config.toml").write_text(updated_stock, encoding="utf-8")
            res_ota = subprocess.run(["bash", str(sinit)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(res_ota.returncode, 0, res_ota.stderr)
            self.assertIn("# ota-default-v2", user_cfg.read_text(encoding="utf-8"))

            # Existing user customization must be preserved on subsequent OTA updates
            user_cfg.write_text('# user customized\n[shell]\nfont_family = "Inter"\n', encoding="utf-8")
            (noctalia_xdg / "config.toml").write_text(updated_stock + "# ota-default-v3\n", encoding="utf-8")
            res2 = subprocess.run(["bash", str(sinit)], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(res2.returncode, 0, res2.stderr)
            self.assertIn('# user customized', user_cfg.read_text(encoding="utf-8"))
            self.assertNotIn('# ota-default-v3', user_cfg.read_text(encoding="utf-8"))

    def test_noctalia_config_disables_setup_wizard(self) -> None:
        """Noctalia v5 defaults shell.setup_wizard_enabled=true; LyrasterOS must disable it."""
        cfg_path = REPO_ROOT / "system_files/etc/xdg/noctalia/config.toml"
        cfg = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
        self.assertIs(
            cfg.get("shell", {}).get("setup_wizard_enabled"),
            False,
            "system_files/etc/xdg/noctalia/config.toml [shell] must set setup_wizard_enabled = false",
        )


if __name__ == "__main__":
    unittest.main()
