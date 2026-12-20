#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Static and structural validation suite for LyrasterOS (LYR-EX Amaryllis)."""

from __future__ import annotations

import argparse
import dataclasses
import json
import re
import stat
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Callable

REPO_ROOT = Path(__file__).resolve().parents[3]
AMARYLLIS_DIR = REPO_ROOT / "extra/amaryllis"


@dataclasses.dataclass
class CheckResult:
    category: str
    name: str
    passed: bool
    detail: str = ""


class Validator:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.results: list[CheckResult] = []

    def p(self, rel: str) -> Path:
        return self.root / rel

    def read_text(self, rel: str) -> str:
        path = self.p(rel)
        assert path.is_file(), f"Missing file: {rel}"
        return path.read_text(encoding="utf-8")

    def check(self, category: str, name: str, fn: Callable[[], str | None]) -> None:
        try:
            detail = fn()
            self.results.append(CheckResult(category, name, True, detail or "OK"))
        except AssertionError as exc:
            self.results.append(CheckResult(category, name, False, str(exc) or "Assertion failed"))
        except Exception as exc:
            self.results.append(CheckResult(category, name, False, f"{type(exc).__name__}: {exc}"))


def strip_jsonc_comments(text: str) -> str:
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


def run_all_checks(root: Path) -> list[CheckResult]:
    v = Validator(root)

    required_files = [
        ".github/workflows/build-amaryllis.yml",
        "extra/amaryllis/Containerfile",
        "extra/amaryllis/README.md",
        "extra/amaryllis/build_files/01-packages.sh",
        "extra/amaryllis/build_files/02-configure.sh",
        "extra/amaryllis/orbstack/cloud-init.yaml",
        "extra/amaryllis/scripts/build-local-amaryllis.sh",
        "extra/amaryllis/system_files/etc/ashrc",
        "extra/amaryllis/system_files/etc/issue",
        "extra/amaryllis/system_files/etc/motd",
        "extra/amaryllis/system_files/etc/os-release",
        "extra/amaryllis/system_files/etc/profile.d/00-lyraster-env.sh",
        "extra/amaryllis/system_files/etc/profile.d/10-lyraster-root-prompt.sh",
        "extra/amaryllis/system_files/etc/zsh/zshenv",
        "extra/amaryllis/system_files/etc/skel/.bashrc",
        "extra/amaryllis/system_files/etc/skel/.tmux.conf",
        "extra/amaryllis/system_files/etc/skel/.config/btop/btop.conf",
        "extra/amaryllis/system_files/usr/share/btop/themes/lyraster_observatory.theme",
        "extra/amaryllis/system_files/etc/skel/.config/fastfetch/config.jsonc",
        "extra/amaryllis/system_files/etc/skel/.config/fish/config.fish",
        "extra/amaryllis/system_files/etc/skel/.config/nvim/init.lua",
        "extra/amaryllis/system_files/etc/skel/.config/yazi/yazi.toml",
        "extra/amaryllis/system_files/etc/skel/.zshrc",
        "extra/amaryllis/system_files/usr/bin/lyraster",
        "extra/amaryllis/tests/validate_amaryllis.py",
        # Shared repo assets consumed by Containerfile
        "system_files/usr/share/lyraster/branding/logo.ascii",
        "system_files/usr/share/lyraster/yazi/observatory.toml",
    ]

    def check_required_files() -> str:
        missing = [rel for rel in required_files if not v.p(rel).is_file()]
        assert not missing, f"Missing required files: {missing}"
        return f"All {len(required_files)} required Amaryllis files present"

    v.check("completeness", "all_required_files_exist", check_required_files)

    # Shell syntax & executable bits
    exec_scripts = [
        ("extra/amaryllis/build_files/01-packages.sh", "sh"),
        ("extra/amaryllis/build_files/02-configure.sh", "bash"),
        ("extra/amaryllis/scripts/build-local-amaryllis.sh", "bash"),
        ("extra/amaryllis/system_files/usr/bin/lyraster", "bash"),
    ]
    for rel, shell_bin in exec_scripts:
        def make_exec_check(script_rel: str, interp: str) -> Callable[[], str]:
            def _check() -> str:
                path = v.p(script_rel)
                assert path.is_file(), f"Missing script: {script_rel}"
                assert path.stat().st_mode & stat.S_IXUSR, f"Script lacks +x: {script_rel}"
                txt = path.read_text(encoding="utf-8")
                assert "SPDX-License-Identifier: GPL-3.0-or-later" in txt, (
                    f"{script_rel} must carry GPL-3.0-or-later SPDX header"
                )
                proc = subprocess.run([interp, "-n", str(path)], capture_output=True, text=True, check=False)
                assert proc.returncode == 0, f"{interp} -n failed for {script_rel}: {proc.stderr.strip()}"
                return f"{interp} -n passed, +x set, SPDX header present"

            return _check

        v.check("shell", f"syntax_and_exec:{rel}", make_exec_check(rel, shell_bin))

    for prof_rel in (
        "extra/amaryllis/system_files/etc/ashrc",
        "extra/amaryllis/system_files/etc/profile.d/00-lyraster-env.sh",
        "extra/amaryllis/system_files/etc/profile.d/10-lyraster-root-prompt.sh",
        "extra/amaryllis/system_files/etc/skel/.bashrc",
    ):
        def make_prof_check(script_rel: str) -> Callable[[], str]:
            def _check() -> str:
                path = v.p(script_rel)
                for interp in ("sh", "bash"):
                    proc = subprocess.run([interp, "-n", str(path)], capture_output=True, text=True, check=False)
                    assert proc.returncode == 0, f"{interp} -n failed for {script_rel}: {proc.stderr.strip()}"
                return "sh -n and bash -n passed"

            return _check

        v.check("shell", f"profile_syntax:{prof_rel}", make_prof_check(prof_rel))

    def check_containerfile_and_build() -> str:
        cf = v.read_text("extra/amaryllis/Containerfile")
        assert re.search(r"^\s*FROM\s+alpine:", cf, re.MULTILINE), "Containerfile must use FROM alpine:..."
        assert not re.search(r"^\s*ENTRYPOINT\b", cf, re.MULTILINE), (
            "Containerfile MUST NOT set ENTRYPOINT (required for Distrobox / container machine / FROM)"
        )
        assert 'CMD ["/bin/zsh", "-l"]' in cf, 'Containerfile must set CMD ["/bin/zsh", "-l"]'
        assert re.search(r'org\.opencontainers\.image\.licenses\s*=\s*"GPL-3\.0-or-later"', cf), (
            'Containerfile must label org.opencontainers.image.licenses="GPL-3.0-or-later"'
        )
        assert "system_files/usr/share/lyraster/branding/logo.ascii" in cf, (
            "Containerfile must copy canonical logo.ascii from repo root"
        )
        assert "observatory.toml" in cf and "system_files/etc/skel/.config/yazi/yazi.toml" not in cf, (
            "Containerfile must copy shared Yazi Observatory theme without overwriting Amaryllis container-native yazi.toml"
        )
        assert "LANG=C.UTF-8" in cf and "LC_ALL=" not in cf and "ENV=/etc/ashrc" in cf, (
            "Containerfile must set LANG=C.UTF-8 and ENV=/etc/ashrc without forcing LC_ALL="
        )
        env_sh = v.read_text("extra/amaryllis/system_files/etc/profile.d/00-lyraster-env.sh")
        assert (
            "LANG=" in env_sh
            and "LC_ALL=" not in env_sh
            and "ENV=" in env_sh
            and "/etc/ashrc" in env_sh
            and "xterm-256color" in env_sh
        ), "00-lyraster-env.sh must set LANG, ENV=/etc/ashrc, and bare xterm->xterm-256color without forcing LC_ALL="

        p1 = v.read_text("extra/amaryllis/build_files/01-packages.sh")
        tokens = set(re.findall(r"[A-Za-z0-9_+.-]+", p1))
        for pkg in (
            "gcompat", "libstdc++", "libgcc", "libatomic",
            "shadow", "sudo", "util-linux", "procps-ng",
            "bash", "zsh", "fish", "fastfetch", "neovim", "yazi", "btop",
            "ca-certificates", "musl-locales", "git", "ripgrep", "fd", "fzf", "jq", "tmux",
            "bc", "bzip2", "lsof", "musl-utils", "iproute2", "rsync", "tree",
        ):
            assert pkg in tokens, f"01-packages.sh missing required package: {pkg}"

        p2 = v.read_text("extra/amaryllis/build_files/02-configure.sh")
        for needle in (
            "/etc/sudoers.d/wheel",
            "NOPASSWD: ALL",
            "visudo -cf",
            "vega",
            "usermod -s /bin/zsh root",
            "/etc/shells",
            "useradd -D -s /bin/zsh",
            "/etc/ashrc",
        ):
            assert needle in p2, f"02-configure.sh missing required configuration: {needle!r}"
        return "Containerfile (Alpine, no ENTRYPOINT, zsh CMD, ENV=/etc/ashrc), 01-packages.sh, and 02-configure.sh (useradd -D /bin/zsh, /etc/shells, vega+wheel) verified"

    v.check("contracts", "containerfile_and_build_scripts", check_containerfile_and_build)

    def check_os_release() -> str:
        txt = v.read_text("extra/amaryllis/system_files/etc/os-release")
        for pat, desc in (
            (r'^NAME="LyrasterOS"\s*$', 'NAME="LyrasterOS"'),
            (r'^PRETTY_NAME="LyrasterOS"\s*$', 'PRETTY_NAME="LyrasterOS"'),
            (r'^VERSION="LYR-EX Amaryllis"\s*$', 'VERSION="LYR-EX Amaryllis"'),
            (r'^VERSION_ID="LYR-EX"\s*$', 'VERSION_ID="LYR-EX"'),
            (r'^ID=lyrasteros\s*$', "ID=lyrasteros"),
            (r'^ID_LIKE=alpine\s*$', "ID_LIKE=alpine"),
        ):
            assert re.search(pat, txt, re.MULTILINE), f"etc/os-release must set {desc}"
        return "etc/os-release enforces LyrasterOS / LYR-EX Amaryllis / ID=lyrasteros / ID_LIKE=alpine"

    v.check("contracts", "os_release", check_os_release)

    def check_lyraster_cli() -> str:
        cli = v.read_text("extra/amaryllis/system_files/usr/bin/lyraster")
        for subcmd in ("cmd_info", "cmd_doctor", "cmd_mirror", "cmd_setup"):
            assert subcmd in cli, f"Amaryllis lyraster CLI missing {subcmd}"
        for mirror in ("official", "tuna", "ustc", "aliyun"):
            assert mirror in cli, f"Amaryllis lyraster mirror missing preset {mirror}"
        for tc in ("build-base", "python3", "nodejs", "cargo"):
            assert tc in cli, f"Amaryllis lyraster setup missing toolchain package {tc}"
        idx_podman = cli.find("/run/.containerenv")
        idx_docker = cli.find("/.dockerenv")
        idx_apple = cli.find("/sbin/vminitd")
        assert 0 < idx_podman < idx_apple and 0 < idx_docker < idx_apple, (
            "lyraster detect_runtime() must check Podman and Docker before Apple Container"
        )
        assert "tr '\\0' ' ' </proc/1/cmdline" in cli, (
            "lyraster detect_runtime() must handle NUL bytes in /proc/1/cmdline safely"
        )
        assert "mktemp" in cli and 'mv -f "$tmp" "$target"' in cli, (
            "lyraster cmd_mirror() must write /etc/apk/repositories atomically via mktemp + mv -f"
        )
        return "Amaryllis lyraster CLI implements info, doctor, atomic mirror, setup, and safe runtime detection"

    v.check("contracts", "lyraster_cli", check_lyraster_cli)

    def check_tui_configs() -> str:
        ff_raw = v.read_text("extra/amaryllis/system_files/etc/skel/.config/fastfetch/config.jsonc")
        ff = json.loads(strip_jsonc_comments(ff_raw))
        assert ff.get("logo", {}).get("source") == "/usr/share/lyraster/branding/logo.ascii", (
            "fastfetch must use /usr/share/lyraster/branding/logo.ascii"
        )
        assert ff.get("display", {}).get("disableLinewrap") is True, "fastfetch disableLinewrap must be true"
        mods = ff.get("modules", [])
        keys = [m.get("key") for m in mods if isinstance(m, dict)]
        types = {m if isinstance(m, str) else m.get("type") for m in mods}
        assert "Version" in keys and "Runtime" in keys, f"fastfetch must define Version and Runtime modules, got {keys}"
        for forbidden in ("wm", "gpu", "theme"):
            assert forbidden not in types, f"Container fastfetch should not include desktop module {forbidden!r}"

        btop_cfg = v.read_text("extra/amaryllis/system_files/etc/skel/.config/btop/btop.conf")
        assert (
            'color_theme = "/usr/share/btop/themes/lyraster_observatory.theme"' in btop_cfg
            and "~/" not in btop_cfg
            and "theme_background = False" in btop_cfg
        ), "btop.conf must use absolute /usr/share/btop/themes/lyraster_observatory.theme (no tilde) and theme_background = False"
        assert not v.p("extra/amaryllis/system_files/etc/skel/.config/btop/themes/lyraster_observatory.theme").exists(), (
            "Old tilde-path .config/btop/themes/lyraster_observatory.theme must be removed"
        )
        btop_theme = v.read_text("extra/amaryllis/system_files/usr/share/btop/themes/lyraster_observatory.theme")
        assert "#a78bfa" in btop_theme.lower() and "#e2a86b" in btop_theme.lower(), (
            "btop theme must use Observatory violet (#a78bfa) and amber (#e2a86b)"
        )

        nvim_lua = v.read_text("extra/amaryllis/system_files/etc/skel/.config/nvim/init.lua")
        assert "SPDX-License-Identifier: GPL-3.0-or-later" in nvim_lua and "termguicolors = true" in nvim_lua, (
            "nvim/init.lua must carry GPL-3.0-or-later and enable termguicolors"
        )

        zshrc = v.read_text("extra/amaryllis/system_files/etc/skel/.zshrc")
        assert (
            "_lyraster_host" in zshrc
            and "_lyraster_git_branch" in zshrc
            and "CONTAINER_ID" in zshrc
            and "xterm-256color" in zshrc
            and "@${_LYR_HOST}" in zshrc
            and "lyrasteros" in zshrc
            and "EUID == 0" in zshrc
            and "#e57a8a" in zshrc.lower()
            and "%(?.%F{#a78bfa}.%F{#e57a8a})❯" in zshrc
        ), "Amaryllis .zshrc must use smart _lyraster_host (with CONTAINER_ID), _lyraster_git_branch, UID-aware prompt, and xterm-256color upgrade"
        fishrc = v.read_text("extra/amaryllis/system_files/etc/skel/.config/fish/config.fish")
        assert (
            "_lyraster_host" in fishrc
            and "_lyraster_git_branch" in fishrc
            and "CONTAINER_ID" in fishrc
            and "xterm-256color" in fishrc
            and "prompt_hostname" in fishrc
            and "lyrasteros" in fishrc
            and "e57a8a" in fishrc.lower()
            and "fish_right_prompt" in fishrc
        ), "Amaryllis config.fish must use smart _lyraster_host (with CONTAINER_ID), _lyraster_git_branch, UID-aware prompt, and fish_right_prompt"
        root_sh = v.read_text("extra/amaryllis/system_files/etc/profile.d/10-lyraster-root-prompt.sh")
        assert (
            "lyrasteros" in root_sh
            and "CONTAINER_ID" in root_sh
            and "229;122;138" in root_sh
            and "123;113;150" in root_sh
            and "/etc/ashrc" in root_sh
        ), "10-lyraster-root-prompt.sh must support CONTAINER_ID, UUID/hex collapse, 2-line rose-red/violet hierarchy, and /etc/ashrc fallback"
        ashrc = v.read_text("extra/amaryllis/system_files/etc/ashrc")
        assert (
            "SPDX-License-Identifier: GPL-3.0-or-later" in ashrc
            and "CONTAINER_ID" in ashrc
            and "lyrasteros" in ashrc
            and "229;122;138" in ashrc
            and "167;139;250" in ashrc
            and "xterm-256color" in ashrc
        ), "etc/ashrc must carry SPDX header, CONTAINER_ID + UUID folding, Observatory root/user prompt, and xterm-256color upgrade"

        motd = v.read_text("extra/amaryllis/system_files/etc/motd")
        assert motd.strip() == "" and "alpine" not in motd.lower(), (
            "etc/motd must be empty with zero Alpine leftovers"
        )
        issue = v.read_text("extra/amaryllis/system_files/etc/issue")
        assert "LyrasterOS (LYR-EX Amaryllis)" in issue and "alpine" not in issue.lower(), (
            "etc/issue must display LyrasterOS (LYR-EX Amaryllis) branding with zero Alpine wording"
        )

        zshenv = v.read_text("extra/amaryllis/system_files/etc/zsh/zshenv")
        assert (
            'LANG="${LANG:-C.UTF-8}"' in zshenv
            and "LC_ALL=" not in zshenv
            and "xterm-256color" in zshenv
            and "COLORTERM=" in zshenv
            and "EDITOR=" in zshenv
        ), "etc/zsh/zshenv must export fallback LANG=C.UTF-8, COLORTERM, EDITOR, and xterm-256color without forcing LC_ALL="

        tmux_conf = v.read_text("extra/amaryllis/system_files/etc/skel/.tmux.conf")
        for needle in (
            "SPDX-License-Identifier: GPL-3.0-or-later",
            'default-terminal "tmux-256color"',
            "xterm-256color:RGB",
            "mouse on",
            "base-index 1",
            "pane-base-index 1",
            "escape-time 10",
            "#141121",
            "#a78bfa",
            "#e2a86b",
            "#eee9f6",
        ):
            assert needle in tmux_conf, f"Amaryllis .tmux.conf missing {needle!r}"

        yazi_raw = v.read_text("extra/amaryllis/system_files/etc/skel/.config/yazi/yazi.toml")
        assert "xdg-open" not in yazi_raw.lower(), "Amaryllis yazi.toml must NOT reference xdg-open"
        yazi_cfg = tomllib.loads(yazi_raw)
        opener = yazi_cfg.get("opener", {})
        assert any("nvim" in str(item.get("run", "")) for item in opener.get("edit", [])), (
            "Amaryllis yazi.toml edit opener must invoke nvim"
        )
        assert any("less" in str(item.get("run", "")) for item in opener.get("open", [])), (
            "Amaryllis yazi.toml open opener must invoke less"
        )
        return "Fastfetch, btop, Neovim, tmux, container-native Yazi, /etc/motd, /etc/issue, /etc/zsh/zshenv, /etc/ashrc, and 2-line prompts verified"

    v.check("structured", "tui_and_shell_configs", check_tui_configs)

    def check_yaml_and_ci() -> str:
        ci_path = v.p(".github/workflows/build-amaryllis.yml")
        ci_yml = load_yaml_file(ci_path)
        ci_text = ci_path.read_text(encoding="utf-8")
        # PyYAML may parse `on:` as boolean True
        triggers = ci_yml.get("on", ci_yml.get(True, {}))
        assert isinstance(triggers, dict), "build-amaryllis.yml missing triggers"
        assert "workflow_dispatch" in triggers, "build-amaryllis.yml must support workflow_dispatch"
        push_cfg = triggers.get("push", {})
        assert "branches" not in push_cfg, "build-amaryllis.yml must NOT auto-run on push to main"
        assert "LYR-EX*" in push_cfg.get("tags", []), "build-amaryllis.yml must trigger on LYR-EX* tags"
        for needle in (
            "validate_amaryllis.py",
            "extra/amaryllis/Containerfile",
            "linux/amd64",
            "linux/arm64",
            "lyraster doctor",
            ":amaryllis",
            ":lyr-ex",
        ):
            assert needle in ci_text, f"build-amaryllis.yml missing {needle!r}"

        main_ci_yml = load_yaml_file(v.p(".github/workflows/build-image.yml"))
        main_triggers = main_ci_yml.get("on", main_ci_yml.get(True, {}))
        main_tags = main_triggers.get("push", {}).get("tags", [])
        assert "!LYR-EX*" in main_tags, (
            f".github/workflows/build-image.yml push.tags must exclude '!LYR-EX*', got {main_tags!r}"
        )

        cloud_path = v.p("extra/amaryllis/orbstack/cloud-init.yaml")
        cloud_yml = load_yaml_file(cloud_path)
        pkgs = cloud_yml.get("packages", [])
        assert "gcompat" in pkgs and "libstdc++" in pkgs, "cloud-init.yaml must install gcompat and libstdc++"
        assert any(isinstance(u, dict) and u.get("name") == "vega" for u in cloud_yml.get("users", [])), (
            "cloud-init.yaml must configure user vega"
        )
        return "build-amaryllis.yml and orbstack/cloud-init.yaml valid YAML and satisfy dual-arch & OrbStack contracts"

    v.check("structured", "ci_and_cloud_init_yaml", check_yaml_and_ci)

    def check_docs_and_licensing() -> str:
        am_readme = v.read_text("extra/amaryllis/README.md")
        for needle in ("LYR-EX Amaryllis", "container run", "container machine", "distrobox", "orb create", "ASSETS-LICENSE.md"):
            assert needle in am_readme, f"extra/amaryllis/README.md missing {needle!r}"
        root_readme = v.read_text("README.md")
        assert "LYR-EX Amaryllis" in root_readme and "extra/amaryllis/README.md" in root_readme, (
            "Root README.md must link to LYR-EX Amaryllis edition"
        )
        assets_lic = v.read_text("ASSETS-LICENSE.md")
        assert "LYR-EX Amaryllis" in assets_lic and "extra/amaryllis/" in assets_lic, (
            "ASSETS-LICENSE.md must cover LYR-EX Amaryllis under extra/amaryllis/"
        )
        return "Amaryllis README, root README edition link, and ASSETS-LICENSE.md coverage verified"

    v.check("docs", "docs_and_licensing", check_docs_and_licensing)

    return v.results


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate LyrasterOS (LYR-EX Amaryllis) contracts.")
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="Repository root path")
    args = parser.parse_args()

    results = run_all_checks(args.root.resolve())
    passed = sum(1 for r in results if r.passed)
    failed = sum(1 for r in results if not r.passed)
    for r in results:
        tag = "PASS" if r.passed else "FAIL"
        print(f"[{tag}] ({r.category}) {r.name}: {r.detail}")
    print(f"\nSummary: {passed}/{len(results)} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
