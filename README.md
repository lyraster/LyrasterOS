# LyrasterOS

An immutable, dual-architecture (`x86_64` / `aarch64`) Linux operating system family crafted for the independent label **[Lyraster](https://lyraster.com)**.

- **Registry**: `ghcr.io/lyraster/lyrasteros` (`linux/amd64` & `linux/arm64`)
- **Releases**: [GitHub Releases](https://github.com/lyraster/LyrasterOS/releases)
- **License**: [GNU GPL v3.0](LICENSE) (`GPL-3.0-or-later`, code, configs & procedural media) · [ASSETS-LICENSE.md](ASSETS-LICENSE.md) (brand marks & identity — All Rights Reserved)

---

## Editions

| Edition | Version | Base | OCI Tags | Documentation |
|---|---|---|---|---|
| **Desktop Edition** | `LYR-01 Arpeggio` | Fedora 44 `bootc` | `:latest`, `:arpeggio`, `:lyr-01` (Standard) · `:nvidia`, `:arpeggio-nvidia` (NVIDIA Open, `x86_64`) | **[docs/arpeggio.md](docs/arpeggio.md)** |
| **Container Edition** | `LYR-EX Amaryllis` | Alpine Linux 3.22 (~56 MB) | `:amaryllis`, `:lyr-ex` | **[extra/amaryllis/README.md](extra/amaryllis/README.md)** |

### Desktop Edition — `LYR-01 Arpeggio`
- Immutable Fedora 44 `bootc` workstation with atomic OTA updates (`lyraster update`), full RPM Fusion hardware video codecs, optional `x86_64` NVIDIA Open image (`lyraster nvidia on`), and UEFI ISO / QCOW2 images on [GitHub Releases](https://github.com/lyraster/LyrasterOS/releases).
- Minimal Wayland desktop pairing **Niri** + **Noctalia Shell v5** with live **Observatory** (dark) & **Conservatory** (light) dual themes and zero first-boot popups.
- Lean base + **Lyraster Curated** (`lyraster apps`) one-click installer for 12 dual-arch apps plus `Steam` on `x86_64`. → **[Full Guide](docs/arpeggio.md)**

### Container Edition — `LYR-EX Amaryllis`
- Lightweight Alpine Linux 3.22 (~56 MB) dual-arch image with `gcompat` + `libstdc++` glibc compatibility and an empty `ENTRYPOINT`.
- Pure-terminal **Observatory** stack (`zsh`/`fish`/`bash`, `fastfetch`, `yazi`, `neovim`, `btop`) with smart hostname prompts and `root` + `vega` (`wheel` passwordless `sudo`).
- Ready for Docker, OrbStack, Distrobox, Podman, and Apple `container`. → **[Full Guide](extra/amaryllis/README.md)**

---

## Quick Start

**Desktop (`LYR-01 Arpeggio`)** — download `.iso` or `.qcow2.zst` from [GitHub Releases](https://github.com/lyraster/LyrasterOS/releases), then stay updated atomically via OTA:

```bash
lyraster update
```

**Container (`LYR-EX Amaryllis`)** — pull and launch with Docker, OrbStack, Podman, or Distrobox:

```bash
docker run -it --rm ghcr.io/lyraster/lyrasteros:amaryllis
# non-root (vega with passwordless sudo):
docker run -it --rm -u vega ghcr.io/lyraster/lyrasteros:amaryllis
```

---

## Repository Structure

```text
.
├── Containerfile                 # Fedora 44 bootc desktop image (LYR-01 Arpeggio)
├── build_files/                  # Declarative desktop build scripts & assets
├── bib/                          # bootc-image-builder configs (iso.toml, vm.toml)
├── docs/arpeggio.md              # Desktop Edition (LYR-01 Arpeggio) full guide
├── extra/amaryllis/              # Container Edition (LYR-EX Amaryllis, Alpine 3.22)
├── scripts/                      # Local ARM64 desktop build & ISO rebranding helpers
├── system_files/                 # Desktop root overlay (Niri, Noctalia, CLI, Plymouth, dotfiles)
├── tests/                        # Static validation and regression test suite
├── LICENSE                       # GNU GPL v3.0 license (source code & system configs)
└── ASSETS-LICENSE.md             # Copyright terms for brand marks & identity assets
```

## Forking & Rebranding

If you fork this repository under GNU GPL v3.0 to build a derivative distribution, replace all Lyraster brand marks, icons, and OS/installer/registry identifiers (`LyrasterOS`, `LYR-01 Arpeggio`, `LYR-EX Amaryllis`, `LYRASTEROS-LYR-01`, `lyraster.com`, `ghcr.io/lyraster/lyrasteros`) before redistributing.

## License

- **Original source code, system configurations, procedural wallpapers & synthesized chime**: [GNU General Public License v3.0 or later (`GPL-3.0-or-later`)](LICENSE).
- **Third-party upstream packages & fonts**: remain under their respective upstream open-source licenses.
- **Brand marks, icons, and brand identity**: **All Rights Reserved** — see [ASSETS-LICENSE.md](ASSETS-LICENSE.md).
