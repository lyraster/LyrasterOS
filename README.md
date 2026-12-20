# LyrasterOS

`◆ α LYRAE — IMMUTABLE OPERATING SYSTEM FAMILY` · **English** · [简体中文](README.zh-CN.md)

An immutable, dual-architecture (`x86_64` / `aarch64`) Linux operating system family crafted for the independent label **[Lyraster](https://lyraster.com)**.

`ghcr.io/lyraster/lyrasteros` · [GitHub Releases ↗](https://github.com/lyraster/LyrasterOS/releases) · [lyraster.com ↗](https://lyraster.com) · [GPL-3.0-or-later](LICENSE) & [Brand Assets](ASSETS-LICENSE.md)

---

![LyrasterOS — Compositor-native 3D Arcade window switcher](docs/assets/arpeggio-arcade.png)

<sub>**Fig. 01** · `LYR-01 Arpeggio` — Niri 26.04 compositor-native 3D window switcher (`Arcade` Cover Flow, live `V` morph to `Cascade`), rendered directly over the Observatory wallpaper and Noctalia Shell top bar.</sub>

| ![LyrasterOS — Observatory dark theme](docs/assets/arpeggio-observatory.png) | ![LyrasterOS — Conservatory light theme](docs/assets/arpeggio-conservatory.png) |
|---|---|
| <sub>**Fig. 02** · **Observatory** (dark, default) — frosted Kitty (`fastfetch`) alongside native GTK4 About LyrasterOS.</sub> | <sub>**Fig. 03** · **Conservatory** (light) — live `Super + Shift + T` switch across Noctalia, Niri, Kitty, and GTK4 (`Lyraster Curated`).</sub> |

---

## I · Editions

| Edition | Version | Base | OCI Tags | Guide |
|---|---|---|---|---|
| **Desktop Edition** | `LYR-01 Arpeggio` | Fedora 44 `bootc` | `:latest`, `:arpeggio`, `:lyr-01` (Standard) · `:nvidia`, `:arpeggio-nvidia` (NVIDIA Open, `x86_64`) | **[docs/arpeggio.md](docs/arpeggio.md)** |
| **Container Edition** | `LYR-EX Amaryllis` | Alpine Linux 3.22 (~56 MB) | `:amaryllis`, `:lyr-ex` | **[extra/amaryllis/README.md](extra/amaryllis/README.md)** |

### Desktop Edition — `LYR-01 Arpeggio`

- **Immutable & Atomic**: Fedora 44 `bootc` workstation with read-only `/usr`, atomic OTA updates (`lyraster update`), full RPM Fusion hardware video codecs, optional `x86_64` NVIDIA Open variant (`lyraster nvidia on`) with hybrid-GPU safety, and rebranded UEFI ISO / QCOW2 images on [GitHub Releases](https://github.com/lyraster/LyrasterOS/releases).
- **Compositor & Shell**: Scrollable-tiling **Niri** (patched with in-place 3D `Arcade` / `Cascade` switcher and zero-bounce motion curves) paired with **Noctalia Shell v5**, custom Plymouth boot splash, synthesized 1.5s D minor 9 startup chime (`arpeggio.wav`), live **Observatory** / **Conservatory** dual themes, and zero first-boot popups.
- **Lean Base + Curated Apps**: Essential Wayland base plus **Lyraster Curated** (`lyraster apps`) — a native GTK4 one-click installer for 12 dual-arch apps and `Steam` on `x86_64`. → **[Full Guide](docs/arpeggio.md)**

### Container Edition — `LYR-EX Amaryllis`

- **Lightweight & Compatible**: Alpine Linux 3.22 (~56 MB) dual-arch OCI image with `gcompat` + `libstdc++` glibc compatibility and an empty `ENTRYPOINT`.
- **Observatory Terminal Stack**: Pre-tuned `zsh` / `fish` / `bash`, `fastfetch`, `yazi`, `neovim`, `btop`, `tmux`, smart container-aware prompts, and `root` + `vega` (`wheel` passwordless `sudo`).
- **Works Everywhere**: Ready for Docker, OrbStack, Distrobox, Podman, and Apple `container`. → **[Full Guide](extra/amaryllis/README.md)**

<img src="docs/assets/amaryllis-terminal.png" alt="LyrasterOS — LYR-EX Amaryllis terminal showcase" width="640">

<sub>**Fig. 04** · `LYR-EX Amaryllis` running inside Apple `container machine` — `fastfetch`, `lyraster doctor`, and the Observatory terminal stack.</sub>

---

## II · Quick Start

**Desktop (`LYR-01 Arpeggio`)** — download `.iso` or `.qcow2.zst` from [GitHub Releases](https://github.com/lyraster/LyrasterOS/releases), then stay updated atomically via OTA:

```bash
lyraster update
```

On `x86_64` machines with Turing / RTX 20–50 series GPUs, switch atomically to the NVIDIA Open image:

```bash
lyraster nvidia on
```

**Container (`LYR-EX Amaryllis`)** — pull and launch with Docker, OrbStack, Podman, or Distrobox:

```bash
docker run -it --rm ghcr.io/lyraster/lyrasteros:amaryllis
# non-root (vega with passwordless sudo):
docker run -it --rm -u vega ghcr.io/lyraster/lyrasteros:amaryllis
```

---

## III · Repository

```text
.
├── Containerfile                 # Fedora 44 bootc desktop image (LYR-01 Arpeggio)
├── Containerfile.nvidia          # x86_64 NVIDIA Open child OCI image (:nvidia / :arpeggio-nvidia)
├── build_files/                  # Declarative desktop build scripts, pinned sources & generators
├── patches/niri/                 # Compositor-native 3D Arcade & Cascade switcher patch
├── bib/                          # bootc-image-builder configs (iso.toml, vm.toml)
├── docs/                         # Desktop Edition guide (arpeggio.md) & 16:9 visual assets
├── extra/amaryllis/              # Container Edition (LYR-EX Amaryllis, Alpine 3.22)
├── scripts/                      # Local ARM64 desktop build & ISO rebranding helpers
├── system_files/                 # Desktop root overlay (Niri, Noctalia, CLI, Plymouth, dotfiles)
├── system_files_nvidia/          # NVIDIA Open overlay (kargs, hybrid VA-API generator, prime-run)
├── tests/                        # Static validation and shell/runtime regression suite
├── LICENSE                       # GNU GPL v3.0 license (source code & system configs)
└── ASSETS-LICENSE.md             # Copyright terms for brand marks & identity assets
```

---

## IV · Licensing & Rebranding

- **Original source code, system configurations, procedural wallpapers & synthesized chime**: [GNU General Public License v3.0 or later (`GPL-3.0-or-later`)](LICENSE).
- **Third-party upstream packages & fonts**: remain under their respective upstream open-source licenses.
- **Brand marks, icons, and brand identity**: **All Rights Reserved** — see [ASSETS-LICENSE.md](ASSETS-LICENSE.md).

If you fork this repository under GNU GPL v3.0 to build a derivative distribution, replace all Lyraster brand marks, icons, and OS/installer/registry identifiers (`LyrasterOS`, `LYR-01 Arpeggio`, `LYR-EX Amaryllis`, `LYRASTEROS-LYR-01`, `lyraster.com`, `ghcr.io/lyraster/lyrasteros`) before redistributing.
