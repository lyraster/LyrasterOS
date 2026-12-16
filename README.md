# LyrasterOS (`LYR-01 Arpeggio`)

An immutable, dual-architecture (`x86_64` / `aarch64`) Fedora `bootc` desktop operating system crafted for the independent label **[Lyraster](https://lyraster.com)**.

LyrasterOS pairs the **Observatory** (dusk-violet and warm-amber dark) and **Conservatory** (light) visual themes with a clean Wayland desktop built on **Niri**, **Noctalia Shell**, and an atomic OCI-native lifecycle tailored for virtual machines (Parallels Desktop on Apple Silicon, UTM, QEMU/KVM) as well as bare-metal UEFI workstations.

- **OCI Image**: `ghcr.io/lyraster/lyrasteros` (`:latest`, `:lyr-01`)
- **Base**: `quay.io/fedora/fedora-bootc:44`
- **Architectures**: `x86_64` (`linux/amd64`) & `aarch64` (`linux/arm64`)
- **Repository**: `https://github.com/lyraster/LyrasterOS`
- **License**: [GNU General Public License v3.0](LICENSE) (`GPL-3.0-or-later`, code & configs) · [ASSETS-LICENSE.md](ASSETS-LICENSE.md) (brand, visual & audio assets — All Rights Reserved)

---

## Architecture & Desktop Stack

LyrasterOS builds declaratively from a single `Containerfile` into multi-architecture OCI images, which `bootc-image-builder` converts into interactive UEFI `.iso` installers and ready-to-boot `.qcow2.zst` virtual machine disk images.

| Layer | Component | Details |
|---|---|---|
| **Immutable Base** | Fedora 44 `bootc` | Read-only `/usr`, atomic image-based OTA upgrades via `bootc upgrade`, `x86_64` & `aarch64` parity |
| **Boot Splash** | Custom `lyraster` Plymouth | `#0d0b15` observatory canvas, Lyraster monogram + wordmark, hairline progress bar baked into initramfs |
| **Session & Login** | `greetd` + `lyraster-firstboot-autologin` + `lyraster-niri-session` | Automatic login into Niri with full system locale inheritance (`glibc-langpack-*` + `/etc/locale.conf` export), passwordless default keyring init (`Default_keyring.keyring`), zero first-boot popups, and `tuigreet` fallback on logout |
| **Compositor** | **Niri** (scrollable tiling) | Native dynamic numeric workspaces (`Mod + 1..9`), clean 1px focus ring and border geometry, startup hotkey overlay skipped (`skip-at-startup`, on-demand via `Super + Shift + /`) |
| **Desktop Shell** | **Noctalia Shell** (v5) | Minimal borderless top bar, top-left attached Launcher, top-right Control Center with native `lyraster/about` shortcut tile, clipboard history, settings, lock screen, and `noctalia-backdrop` overview integration (Dock off by default) |
| **Original Wallpapers** | 4K original lossless PNGs (All Rights Reserved, see [ASSETS-LICENSE.md](ASSETS-LICENSE.md)) | Procedural 3840×2160 Observatory Arc `observatory.png` (dark) and `conservatory.png` (light) synchronized with Noctalia theme switching |
| **Live Dual Themes** | **Observatory** (dark, default) / **Conservatory** (light) | Synchronized live across Noctalia, Niri, Kitty, Yazi, GTK3/GTK4 (Nautilus), and Firefox |
| **Input Method** | **`fcitx5`** + Chinese Pinyin | Preconfigured Wayland `XMODIFIERS`/`QT_IM_MODULES=wayland;fcitx`/`SDL_IM_MODULE` environment with `fcitx5-chinese-addons` (`keyboard-us` + `pinyin`) and silent first-run (`FirstRun=False`, no cloud-pinyin popup) |
| **Typography** | Offline editorial font stack | `Cormorant Garamond`, `DM Sans`, `JetBrains Mono`, `Noto Sans/Serif CJK SC`, `Noto Emoji` |
| **Terminal & Shells** | **Kitty** + **`zsh`** (default) + **`fish`** | Subtle Kitty `0.80` background translucency, dynamic hostname prompts (`@%m` / `prompt_hostname`), rose-red root Bash prompt, Kitty remote-control live recoloring, and `fastfetch` with Lyraster monogram |
| **Desktop & Apps** | Slimmed base + **Lyraster Curated** | Lean base (`firefox`, `nautilus`, `file-roller`, `loupe`, `gnome-text-editor`, `gnome-calculator`, silent `clash-verge` preinstall with `setcap` TUN capabilities & Wayland VM config) + **Lyraster Curated** (`lyraster-curated` / `lyraster apps`) offering one-click install of 12 dual-arch apps (`LibreOffice`, `Papers`, `Apostrophe`, `Showtime`, `Amberol`, `Resources`, `Warehouse`, `Flatseal`, `LocalSend`, `Homebrew`, `BoxBuddy`, `VSCodium`) |
| **Settings & Toolchain** | Hardware & dev utilities | `nwg-displays`, `pavucontrol`, `blueman`, `nm-connection-editor`, `yazi`, `neovim`, `btop`, `ripgrep`, `fd-find`, `flatpak` (Flathub), `distrobox` |
| **Browser** | **Firefox** (Wayland native) | `MOZ_ENABLE_WAYLAND=1`, telemetry disabled, blank start page (`about:blank`), **Bing** default search engine |
| **Startup Chime** | `arpeggio.wav` | Gentle ~1.5s synthesized D minor 9 / Lyra arpeggio played via PipeWire on session start (enabled by default; toggleable via `lyraster audio`) |
| **VM Graphics** | `virtio-gpu` + Mesa DRI/Vulkan | Full `mesa-dri-drivers` and `mesa-vulkan-drivers` out of the box with low-overhead visuals |

### Dual-Theme Palette

| Token | Observatory (Dark — Default) | Conservatory (Light) | Role |
|---|---|---|---|
| Surface (`surface`) | `#0d0b15` | `#f6f3fa` | Root background, Plymouth, Kitty, GTK base |
| Container (`surface_container`) | `#141121` | `#fcfafe` | Launcher, Control Center, cards, popovers |
| Ink (`on_surface`) | `#eee9f6` | `#1e182b` | Primary text and active icons |
| Violet Accent (`primary`) | `#a78bfa` | `#6e4ec2` | Focus ring start, active states |
| Amber Accent (`secondary`) | `#e2a86b` | `#bd8042` | Focus ring end, warm secondary accents |

---

## Installation

Download the latest release artifacts and `SHA256SUMS` from the [GitHub Releases](https://github.com/lyraster/LyrasterOS/releases) page (or from a `build-disk-images.yml` workflow run) and verify integrity before installing:

```bash
sha256sum -c SHA256SUMS --ignore-missing
```

> **Reassembling Split ISO Releases**: Because GitHub Releases enforces a 2 GiB single-asset limit, `.iso` files downloaded from GitHub Releases are published as `.iso.part00`, `.iso.part01`, etc. Reassemble the full ISO before verifying or booting:
> ```bash
> cat LyrasterOS-LYR-01-Arpeggio-aarch64.iso.part* > LyrasterOS-LYR-01-Arpeggio-aarch64.iso
> # or for x86_64:
> cat LyrasterOS-LYR-01-Arpeggio-x86_64.iso.part* > LyrasterOS-LYR-01-Arpeggio-x86_64.iso
> sha256sum -c SHA256SUMS --ignore-missing
> ```

### 1. Parallels Desktop (Apple Silicon)

1. Download **`LyrasterOS-LYR-01-Arpeggio-aarch64.iso`**.
2. In Parallels Desktop, choose **New Virtual Machine → Install Windows or another OS from a DVD or image file** and select the downloaded `.iso`.
3. Choose **Other Linux (ARM64)** (or Fedora Linux ARM64) with UEFI enabled, allocate at least **4 vCPU**, **4–8 GB RAM**, and **40+ GB** disk space.
4. Boot the VM to start the interactive **Anaconda UEFI installer**.
5. Complete disk partitioning and **create your own user account** (recommended: check **Make this user administrator**).
6. Reboot when installation completes. On first boot, `lyraster-firstboot-autologin` sets your login shell to `/usr/bin/zsh`, configures `greetd` autologin, and boots directly into Niri + Noctalia Shell.

> **Note on Parallels Graphics**: `bootc` mounts `/usr` read-only, so kernel-module DKMS installers such as traditional Parallels Tools are not used. LyrasterOS ships full mainline `virtio-gpu` DRM and Mesa drivers so Niri, Noctalia, and Kitty run smoothly out of the box.

### 2. Bare-Metal UEFI Installation (`x86_64` / `aarch64`)

1. Download **`LyrasterOS-LYR-01-Arpeggio-x86_64.iso`** (for AMD/Intel 64-bit) or **`LyrasterOS-LYR-01-Arpeggio-aarch64.iso`** (for ARM64 UEFI systems).
2. Flash the ISO directly to a USB drive (replace `/dev/sdX` or `/dev/diskN` carefully):
   ```bash
   # Linux
   sudo dd if=LyrasterOS-LYR-01-Arpeggio-x86_64.iso of=/dev/sdX bs=4M status=progress oflag=sync

   # macOS (use raw disk device /dev/rdiskN)
   sudo dd if=LyrasterOS-LYR-01-Arpeggio-x86_64.iso of=/dev/rdiskN bs=4m
   ```
3. Boot the target machine in **UEFI mode** from the USB drive.
4. Follow the interactive Anaconda installer to partition your disk and create your administrator user, then reboot into LyrasterOS.

### 3. UTM / QEMU / KVM (`.qcow2.zst` Images)

Pre-built QCOW2 disk images are ready to boot directly without running an installer.

1. Download **`LyrasterOS-LYR-01-Arpeggio-aarch64.qcow2.zst`** (Apple Silicon / ARM64) or **`LyrasterOS-LYR-01-Arpeggio-x86_64.qcow2.zst`** (x86_64).
2. Decompress the image:
   ```bash
   zstd -d LyrasterOS-LYR-01-Arpeggio-aarch64.qcow2.zst
   ```
3. Import the `.qcow2` disk into **UTM** (Virtualize → Linux, UEFI boot, `virtio-gpu` display) or **QEMU / KVM** (`virt-manager` / `libvirt` with UEFI firmware `OVMF` / `AAVMF`).
4. **Default QCOW2 Credentials** (`wheel` sudo access):
   - **Username**: `vega`
   - **Password**: `vega-arpeggio`
   - **Default Shell**: `/usr/bin/zsh`

Change the password immediately after first login with `passwd`.

---

## Atomic OTA Updates & `lyraster` CLI

Because LyrasterOS is a `bootc` image-based OS, system updates are atomic and reversible. Once installed via `.iso` or `.qcow2`, you do not need to reinstall when new images are published to `ghcr.io/lyraster/lyrasteros`.

```bash
# Check for and stage an atomic OS update from ghcr.io/lyraster/lyrasteros
lyraster update
```

When an update is staged, reboot to activate the new deployment (`bootc status` shows staged and rollback deployments).

### Full `lyraster` CLI Reference

| Command | Description |
|---|---|
| `lyraster info` | Displays the Lyraster ASCII monogram, `OS: LyrasterOS`, `Version: LYR-01 Arpeggio`, active theme, kernel & architecture, and `bootc status` summary |
| `lyraster about [--text]` | Opens the minimalist native GTK4 **About LyrasterOS** window (or prints a plain-text system & hardware summary when `--text` is passed or on a headless TTY) |
| `lyraster apps` | Opens **Lyraster Curated** (`lyraster-curated`), the native GTK4 one-click installer for the 12 curated dual-arch apps |
| `lyraster install [list\|<id>]` | Lists all 12 curated apps (`list`) or installs a curated app by ID from the terminal |
| `lyraster remove <id>` | Uninstalls a curated app by ID |
| `lyraster theme [observatory\|conservatory\|toggle] [--no-noctalia]` | Switches theme atomically across Noctalia (mode + built-in wallpaper), Niri focus/border colors, running Kitty sockets, and GTK3/GTK4 (`gtk.css` + `gsettings`) |
| `lyraster theme-sync <dark\|light>` | Hook handler invoked by Noctalia `theme_mode_changed` to keep Niri/Kitty/GTK and built-in wallpapers in sync |
| `lyraster update` | Runs `sudo bootc upgrade` with status output and reboot prompt when a new image is staged |
| `lyraster autologin [on [user]\|off\|status]` | Enables, disables, or inspects `greetd` `[initial_session]` autologin via `/usr/libexec/lyraster-niri-session` (note: autologin uses a passwordless default keyring; disabling autologin prints steps to switch back to an encrypted login keyring) |
| `lyraster audio [on\|off\|test]` | Controls startup Arpeggio chime (`~/.config/lyraster/audio`) or plays `/usr/share/lyraster/audio/arpeggio.wav` via PipeWire |
| `lyraster dev-shell [--force]` | Copies `/etc/xdg/noctalia/config.toml` to `~/.config/noctalia/config.toml` for live shell customization while preserving `~/.config/noctalia/palettes/` |

---

## Keyboard Shortcuts

All default bindings are defined in `/usr/share/lyraster/niri/base.kdl` (`Super` maps to `Command ⌘` on Mac/Parallels or `Win` on PC keyboards).

| Shortcut | Action |
|---|---|
| `Super + Return` | Open **Kitty** terminal (`zsh`) |
| `Super + Space` / `Super + D` | Toggle **Noctalia Launcher** |
| `Super + /` | Toggle **Noctalia Control Center** |
| `Super + Shift + /` | Show Niri hotkeys overlay |
| `Super + ,` | Toggle **Noctalia Settings** |
| `Super + V` | Toggle **Noctalia Clipboard** |
| `Super + E` | Open **Nautilus** file manager |
| `Super + Shift + E` | Open **Yazi** terminal file manager in Kitty |
| `Super + B` | Open **Firefox** |
| `Super + Q` / `Super + Shift + Q` / `Super + C` / `Alt + F4` | Close focused window |
| `Super + H / J / K / L` | Focus left / down / up / right (Arrow keys also supported) |
| `Super + 1..9` | Switch to dynamic workspace `1..9` |
| `Super + Shift + 1..9` | Move focused column to workspace `1..9` |
| `Super + F` | Maximize column |
| `Super + Shift + F` | Fullscreen window |
| `Super + R` | Cycle preset column widths (`33%` / `50%` / `66%`) |
| `Super + O` | Toggle Niri workspace overview |
| `Super + Shift + T` | Toggle **Observatory ↔ Conservatory** theme live |
| `Super + Shift + L` / `Super + Escape` | Lock screen (`noctalia msg session lock`) |
| `Print` / `Super + Shift + S` | Take screenshot (`~/Pictures/Screenshots/`) |

---

## Customizing Noctalia & Niri (`lyraster dev-shell`)

In a `bootc` image, `/etc/xdg/noctalia/config.toml` and `/usr/share/lyraster/niri/base.kdl` live on the system layer. On login, `lyraster-session-init` seeds `~/.config/noctalia/config.toml` and tracks its stock template checksum (`~/.config/lyraster/noctalia-config.sha256`): unmodified copies automatically receive updated defaults after `lyraster update`, while any user-edited `~/.config/noctalia/config.toml` is preserved.

To edit or reset your local Noctalia configuration without losing the `Lyraster` palette:

```bash
# Ensure ~/.config/noctalia/config.toml exists (use --force to reset to latest defaults)
lyraster dev-shell

# Edit your local Noctalia configuration
nvim ~/.config/noctalia/config.toml
```

You can also invoke Noctalia IPC commands directly:

```bash
noctalia msg panel-toggle launcher
noctalia msg panel-toggle control-center
noctalia msg panel-toggle clipboard
noctalia msg settings-toggle
```

To test Niri rules live, add overrides directly to `~/.config/niri/config.kdl` (which includes `/usr/share/lyraster/niri/base.kdl` and `~/.config/lyraster/niri-theme.kdl`).

---

## Editions — `LYR-EX Amaryllis` (Container Edition)

Alongside the flagship Fedora `bootc` desktop (`LYR-01 Arpeggio`), LyrasterOS ships **`LYR-EX Amaryllis`** — a lightweight, dual-architecture (`linux/amd64` & `linux/arm64`) Alpine Linux 3.22 container and machine image carrying the pure-terminal Observatory stack (`zsh`/`fish`, `fastfetch`, `yazi`, `neovim`, `btop`), `gcompat`/`libstdc++` glibc compatibility, and an empty `ENTRYPOINT` ready for Apple `container` / `container machine`, Docker, Podman, OrbStack, and Distrobox:

- **OCI Image**: `ghcr.io/lyraster/lyrasteros:amaryllis` · `ghcr.io/lyraster/lyrasteros:lyr-ex`
- **Documentation & Quick Start**: [extra/amaryllis/README.md](extra/amaryllis/README.md)

---

## Repository Structure

```text
.
├── Containerfile                 # Fedora 44 bootc image definition
├── build_files/                  # Declarative image build scripts (packages, wallpapers/fonts/assets, system setup)
├── bib/                          # bootc-image-builder configs (iso.toml, vm.toml)
├── extra/amaryllis/              # LYR-EX Amaryllis Alpine 3.22 container & machine edition
├── scripts/                      # Local ARM64 build & ISO rebranding helpers
├── system_files/                 # Overlay files installed into / (Niri, Noctalia, fcitx5, CLI, Plymouth, dotfiles)
├── tests/                        # Static validation and regression test suite
├── LICENSE                       # GNU GPL v3.0 license (source code & system configs)
└── ASSETS-LICENSE.md             # Copyright terms for brand, visual & audio assets
```

## Forking & Rebranding

If you fork this repository under the GNU GPL v3.0 code license to build a derivative distribution, please replace all Lyraster brand, visual, audio, and distribution-specific assets before redistributing:

- Brand marks, wordmarks, icons, and ASCII monogram (`system_files/usr/share/lyraster/branding/*`, `system_files/usr/share/icons/hicolor/*/apps/com.lyraster.Curated.png`)
- Official rendered wallpapers (`system_files/usr/share/lyraster/wallpapers/*.png`), Plymouth & Anaconda installer visual assets, and the `arpeggio.wav` startup chime
- OS, installer, bootloader, domain, and registry identifiers (`LyrasterOS`, `LYR-01 Arpeggio`, `LYRASTEROS-LYR-01`, `lyraster.com`, `ghcr.io/lyraster/lyrasteros`)

## License

- **Original source code & system configurations** are licensed under the [GNU General Public License v3.0 or later (`GPL-3.0-or-later`)](LICENSE).
- **Third-party upstream components & fonts** (Fedora 44 `bootc`, Niri, Noctalia Shell, Clash Verge Rev, Noto / Cormorant Garamond / DM Sans / JetBrains Mono fonts, and other upstream packages) remain under their respective upstream open-source licenses.
- **Brand marks, icons, artwork/wallpapers, `arpeggio.wav` startup chime, and brand identity** are **All Rights Reserved** and are not covered by GNU GPL v3.0. See [ASSETS-LICENSE.md](ASSETS-LICENSE.md) for full details.
