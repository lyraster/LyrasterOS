# LyrasterOS Desktop Edition (`LYR-01 Arpeggio`)

> [← Back to LyrasterOS](../README.md) · [Container Edition (`LYR-EX Amaryllis`) →](../extra/amaryllis/README.md)

An immutable, dual-architecture (`x86_64` / `aarch64`) Fedora 44 `bootc` desktop operating system crafted for the independent label **[Lyraster](https://lyraster.com)**.

`LYR-01 Arpeggio` pairs the **Observatory** (dusk-violet and warm-amber dark) and **Conservatory** (light) visual themes with a clean Wayland desktop built on **Niri**, **Noctalia Shell v5**, and an atomic OCI-native lifecycle tailored for virtual machines (Parallels Desktop on Apple Silicon, UTM, QEMU/KVM) as well as bare-metal UEFI workstations.

- **OCI Image**: `ghcr.io/lyraster/lyrasteros:latest` · `:arpeggio` · `:lyr-01` (Standard) · `:nvidia` · `:arpeggio-nvidia` (NVIDIA Open, `x86_64`)
- **Base**: `quay.io/fedora/fedora-bootc:44` (`linux/amd64` & `linux/arm64`)
- **Releases**: [GitHub Releases](https://github.com/lyraster/LyrasterOS/releases)
- **License**: [GNU GPL v3.0](../LICENSE) (`GPL-3.0-or-later`, code, configs & procedural media) · [ASSETS-LICENSE.md](../ASSETS-LICENSE.md) (brand marks & identity — All Rights Reserved)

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
| **Original Wallpapers** | 4K GPLv3 lossless PNGs | Procedural 3840×2160 Observatory Arc `observatory.png` (dark) and `conservatory.png` (light) synchronized with Noctalia theme switching |
| **Live Dual Themes** | **Observatory** (dark, default) / **Conservatory** (light) | Synchronized live across Noctalia, Niri, Kitty, Yazi, GTK3/GTK4 (Nautilus), and Firefox |
| **Input Method** | **`fcitx5`** + Chinese Pinyin | Preconfigured Wayland `XMODIFIERS`/`QT_IM_MODULES=wayland;fcitx`/`SDL_IM_MODULE` environment with `fcitx5-chinese-addons` (`keyboard-us` + `pinyin`) and silent first-run (`FirstRun=False`, no cloud-pinyin popup) |
| **Typography** | Offline editorial font stack | `Cormorant Garamond`, `DM Sans`, `JetBrains Mono`, `Noto Sans/Serif CJK SC`, `Noto Emoji` |
| **Terminal & Shells** | **Kitty** + **`zsh`** (default) + **`fish`** | Subtle Kitty `0.80` background translucency, dynamic hostname prompts (`@%m` / `prompt_hostname`), rose-red root Bash prompt, Kitty remote-control live recoloring, and `fastfetch` with Lyraster monogram |
| **Desktop & Apps** | Slimmed base + **Lyraster Curated** | Lean base (`firefox`, `nautilus`, `file-roller`, `loupe`, `gnome-text-editor`, `gnome-calculator`, silent `clash-verge` preinstall with `setcap` TUN capabilities & Wayland VM config, plus `steam-devices` on `x86_64`) + **Lyraster Curated** (`lyraster-curated` / `lyraster apps`) offering one-click install of 12 dual-arch apps (`LibreOffice`, `Papers`, `Apostrophe`, `Showtime`, `Amberol`, `Resources`, `Warehouse`, `Flatseal`, `LocalSend`, `Homebrew`, `BoxBuddy`, `VSCodium`) plus `Steam` (`com.valvesoftware.Steam`) on `x86_64` |
| **Settings & Toolchain** | Hardware & dev utilities | `nwg-displays`, `pavucontrol`, `blueman`, `nm-connection-editor`, `yazi`, `neovim`, `btop`, `ripgrep`, `fd-find`, `flatpak` (Flathub), `distrobox` |
| **Browser** | **Firefox** (Wayland native) | `MOZ_ENABLE_WAYLAND=1`, telemetry disabled, blank start page (`about:blank`), **Bing** default search engine |
| **Startup Chime** | `arpeggio.wav` | Gentle ~1.5s synthesized D minor 9 / Lyra arpeggio played via PipeWire on session start (enabled by default; toggleable via `lyraster audio`) |
| **Video Codecs & GPU** | RPM Fusion freeworld + Mesa / Intel / NVIDIA | Multi-arch hardware codecs (`ffmpeg`, `libavcodec-freeworld`, `mesa-va-drivers-freeworld`, GStreamer plugins, `libva-utils`), `intel-media-driver` (`x86_64`), full `virtio-gpu` + Mesa DRI/Vulkan, and optional `nvidia-open` + `libva-nvidia-driver` (`x86_64`) |

### Dual-Theme Palette

| Token | Observatory (Dark — Default) | Conservatory (Light) | Role |
|---|---|---|---|
| Surface (`surface`) | `#0d0b15` | `#f6f3fa` | Root background, Plymouth, Kitty, GTK base |
| Container (`surface_container`) | `#141121` | `#fcfafe` | Launcher, Control Center, cards, popovers |
| Ink (`on_surface`) | `#eee9f6` | `#1e182b` | Primary text and active icons |
| Violet Accent (`primary`) | `#a78bfa` | `#6e4ec2` | Focus ring start, active states |
| Amber Accent (`secondary`) | `#e2a86b` | `#bd8042` | Focus ring end, warm secondary accents |

| ![Observatory dark theme](assets/arpeggio-observatory.png) | ![Conservatory light theme](assets/arpeggio-conservatory.png) |
|---|---|
| <sub>**Fig. 01** · Observatory (Dark) — Kitty (`fastfetch`) + About LyrasterOS.</sub> | <sub>**Fig. 02** · Conservatory (Light) — About LyrasterOS + Lyraster Curated.</sub> |

---

## Installation

Download the latest release artifacts and `SHA256SUMS` from the [GitHub Releases](https://github.com/lyraster/LyrasterOS/releases) page (or from a `build-disk-images.yml` workflow run) and verify integrity before installing:

```bash
sha256sum -c SHA256SUMS --ignore-missing
```

> **Reassembling Split Release Assets**: Because GitHub Releases enforces a 2 GiB single-asset limit, `.iso` and `.qcow2.zst` files downloaded from GitHub Releases are published as `.part00`, `.part01`, etc. Reassemble the full file before verifying or booting:
> ```bash
> # ISO (aarch64 / x86_64)
> cat LyrasterOS-LYR-01-Arpeggio-aarch64.iso.part* > LyrasterOS-LYR-01-Arpeggio-aarch64.iso
> cat LyrasterOS-LYR-01-Arpeggio-x86_64.iso.part* > LyrasterOS-LYR-01-Arpeggio-x86_64.iso
>
> # QCOW2 (aarch64 / x86_64)
> cat LyrasterOS-LYR-01-Arpeggio-aarch64.qcow2.zst.part* > LyrasterOS-LYR-01-Arpeggio-aarch64.qcow2.zst
> cat LyrasterOS-LYR-01-Arpeggio-x86_64.qcow2.zst.part* > LyrasterOS-LYR-01-Arpeggio-x86_64.qcow2.zst
>
> sha256sum -c SHA256SUMS --ignore-missing
> ```

### 1. Parallels Desktop (Apple Silicon)

1. Download and reassemble **`LyrasterOS-LYR-01-Arpeggio-aarch64.iso`**.
2. In Parallels Desktop, choose **New Virtual Machine → Install Windows or another OS from a DVD or image file** and select the `.iso`.
3. Choose **Other Linux (ARM64)** (or Fedora Linux ARM64) with UEFI enabled, allocate at least **4 vCPU**, **4–8 GB RAM**, and **40+ GB** disk space.
4. Boot the VM to start the interactive **Anaconda UEFI installer**.
5. Complete disk partitioning and **create your own user account** (recommended: check **Make this user administrator**).
6. Reboot when installation completes. On first boot, `lyraster-firstboot-autologin` sets your login shell to `/usr/bin/zsh`, configures `greetd` autologin, and boots directly into Niri + Noctalia Shell.

> **Note on Parallels Graphics**: `bootc` mounts `/usr` read-only, so kernel-module DKMS installers such as traditional Parallels Tools are not used. LyrasterOS ships full mainline `virtio-gpu` DRM and Mesa drivers so Niri, Noctalia, and Kitty run smoothly out of the box.

### 2. Bare-Metal UEFI Installation (`x86_64` / `aarch64`)

1. Download and reassemble **`LyrasterOS-LYR-01-Arpeggio-x86_64.iso`** (AMD/Intel 64-bit) or **`LyrasterOS-LYR-01-Arpeggio-aarch64.iso`** (ARM64 UEFI).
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

1. Download and reassemble **`LyrasterOS-LYR-01-Arpeggio-aarch64.qcow2.zst`** (Apple Silicon / ARM64) or **`LyrasterOS-LYR-01-Arpeggio-x86_64.qcow2.zst`** (`x86_64`).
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
| `lyraster switcher [arcade\|cascade]` | Toggles Niri's compositor-native in-place 3D window switcher in **Arcade** or **Cascade** mode (`niri msg action toggle-arcade\|toggle-cascade`, sticky & VM-safe) |
| `lyraster apps` | Opens **Lyraster Curated** (`lyraster-curated`), the native GTK4 one-click installer for curated apps (12 dual-arch + `Steam` on `x86_64`) |
| `lyraster install [list\|<id>]` | Lists curated apps for the current architecture (`list`) or installs a curated app by ID from the terminal |
| `lyraster remove <id>` | Uninstalls a curated app by ID |
| `lyraster theme [observatory\|conservatory\|toggle] [--no-noctalia]` | Switches theme atomically across Noctalia (mode + built-in wallpaper), Niri focus/border colors, running Kitty sockets, and GTK3/GTK4 (`gtk.css` + `gsettings`) |
| `lyraster theme-sync <dark\|light>` | Hook handler invoked by Noctalia `theme_mode_changed` to keep Niri/Kitty/GTK and built-in wallpapers in sync |
| `lyraster update` | Runs `sudo bootc upgrade` with status output and reboot prompt when a new image is staged |
| `lyraster nvidia [on\|off\|status]` | Atomically switches between the standard and NVIDIA Open (`x86_64`) OCI image (`:arpeggio-nvidia` / `:nvidia`), or inspects current GPU variant status |
| `lyraster autologin [on [user]\|off\|status]` | Enables, disables, or inspects `greetd` `[initial_session]` autologin via `/usr/libexec/lyraster-niri-session` (note: autologin uses a passwordless default keyring; disabling autologin prints steps to switch back to an encrypted login keyring) |
| `lyraster audio [on\|off\|test]` | Controls startup Arpeggio chime (`~/.config/lyraster/audio`) or plays `/usr/share/lyraster/audio/arpeggio.wav` via PipeWire |
| `lyraster dev-shell [--force]` | Copies `/etc/xdg/noctalia/config.toml` to `~/.config/noctalia/config.toml` (updating `~/.config/lyraster/noctalia-config.sha256`) for live shell customization while preserving `~/.config/noctalia/palettes/` |

---

## NVIDIA Open Variant (`x86_64`)

For `x86_64` workstations and laptops with modern NVIDIA GPUs (**Turing GTX 16xx** and **RTX 20 / 30 / 40 / 50 series**), LyrasterOS publishes a dedicated `nvidia-open` child OCI image pre-built with open kernel modules, `egl-wayland`, `xorg-x11-drv-nvidia-cuda-libs`, `xorg-x11-drv-nvidia-power`, `libva-nvidia-driver` (hybrid-safe dynamic VA-API + `NVD_BACKEND=direct`), `prime-run`, and `bootc` kernel arguments blacklisting `nouveau`:

- **Symmetric OCI Tags**: `ghcr.io/lyraster/lyrasteros:nvidia` (rolling) · `ghcr.io/lyraster/lyrasteros:arpeggio-nvidia` (codename-pinned)

Install the standard ISO first, then switch atomically in one command:

```bash
lyraster nvidia status   # Check active GPU variant and booted image ref
lyraster nvidia on       # Switch to :arpeggio-nvidia (or :nvidia) via bootc switch
lyraster nvidia off      # Switch back to :arpeggio (or :latest)
```

> **UEFI Secure Boot**: Because the `nvidia-open` kernel modules are compiled as out-of-tree `akmod` modules, ensure **Secure Boot is disabled** in your UEFI/BIOS before rebooting into the NVIDIA Open image.

### Multi-GPU & Hybrid Laptops (Optimus / Dual-GPU)

- **Standard Multi-GPU Offload (`switcheroo-control`)**: Enabled on all LyrasterOS Desktop images (`Intel + AMD`, `AMD + AMD`, `Intel/AMD + NVIDIA`, and dual-dGPU systems) for standard desktop and Steam GPU switching.
- **Automatic Hybrid-Safe VA-API**: On the `nvidia-open` variant, `/usr/lib/systemd/user-environment-generators/20-lyraster-gpu` sets `LIBVA_DRIVER_NAME=nvidia` only on pure-NVIDIA machines. On hybrid laptops (Intel/AMD iGPU + NVIDIA dGPU), VA-API stays on `iHD`/`radeonsi` so video playback never wakes a sleeping dGPU.
- **RTD3 Sleep & Wayland Suspend/Resume**: `lyraster-nvidia.conf` enables runtime D3 power management (`NVreg_DynamicPowerManagement=0x02`) and VRAM preservation (`NVreg_PreserveVideoMemoryAllocations=1`), backed by `nvidia-suspend.service`, `nvidia-resume.service`, `nvidia-hibernate.service`, and `nvidia-powerd.service`.
- **On-Demand dGPU Offload (`prime-run`)**: Prefix heavy apps with `prime-run <command>`, or set Steam **Launch Options** to `prime-run %command%` to run games on the NVIDIA dGPU with OpenGL, Vulkan, and NVDEC VA-API offload.
- **Dual-dGPU Primary Compositor Selection**: To pin Niri's primary rendering device on a dual-dGPU desktop, add the target render node to `~/.config/niri/config.kdl`:
  ```kdl
  debug {
      render-drm-device "/dev/dri/renderD129"
  }
  ```

---

## Motion, Glass & Compositor-Native 3D Window Switcher (`Arcade` & `Cascade`)

LyrasterOS aligns compositor motion and surface optics with the [`lyraster.com`](https://lyraster.com) visual language:

- **Zero-Bounce Motion Constitution**: Niri 26.04 uses critically damped (`damping-ratio=1.0`) springs for view, workspace, window, and overview transitions, paired with `cubic-bezier(0.16, 1.0, 0.3, 1.0)` open/close shaders (fast launch, silky exponential-out settle, zero overshoot) and `fade` transitions in Noctalia Shell.
- **Restrained Native Glass**: Niri's native `blur` applies cleanly to translucent Kitty terminals (`background-effect { blur true; xray true; }`), paired with soft dual-theme elevation shadows in `observatory.kdl` and `conservatory.kdl`.
- **Compositor-Native In-Place 3D Switcher (Niri 26.04)**: Built directly into Niri's GPU renderer — real live windows fly smoothly off their on-screen tiled slots over the live wallpaper and Noctalia top bar (zero separate overlay backdrop, zero screenshots, zero clipboard pollution) as **100% opaque** depth-dimmed 3D cards with an analytical inverse-homography GLSL shader and live `V`-key 3D morphing:
  - **Arcade** (`Alt + Tab` / `Super + [`): Uniform `16:10` Cover Flow frames with centered `0°` focus card and dramatic `±38°–46°` flanking arc.
  - **Cascade** (`Super + Tab` / `Super + ]`): Uniform `+28°` diagonal Flip 3D depth stack receding front-left to back-right-up.
  - **VM-Safe Sticky Controls**: `Super + [` (`toggle-arcade`), `Super + ]` (`toggle-cascade`), and `lyraster switcher [arcade|cascade]` stay open without relying on modifier key-up events (immune to Parallels/UTM/QEMU host key capture); cycle with `Tab` / `Shift+Tab` / Arrows / `H` / `L` / scroll wheel, press `V` to morph live between `Arcade` and `Cascade`, `Enter` or click to focus, `Esc` to cancel.

![Arcade 3D Window Switcher](assets/arpeggio-arcade.png)

<sub>**Fig. 03** · Compositor-native 3D `Arcade` Cover Flow with live `V`-key morph to `Cascade`.</sub>

---

## Keyboard Shortcuts

All default bindings are defined in `/usr/share/lyraster/niri/base.kdl` (`Super` maps to `Command ⌘` on Mac/Parallels or `Win` on PC keyboards).

| Shortcut | Action |
|---|---|
| `Super + Return` | Open **Kitty** terminal (`zsh`) |
| `Super + Space` / `Super + D` | Toggle **Noctalia Launcher** |
| `Alt + Tab` / `Alt + Shift + Tab` | 3D Window Switcher — **Arcade** (hold-release) |
| `Super + Tab` / `Super + Shift + Tab` | 3D Window Switcher — **Cascade** (hold-release) |
| `Super + [` / `Super + ]` | 3D Window Switcher — **Arcade** / **Cascade** (VM-safe sticky toggle; press `V` inside to morph) |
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

## Design & Security Notes

`LYR-01 Arpeggio` intentionally favors frictionless first-boot setup for virtual machines and personal workstations. If you deploy it on a daily-driver bare-metal machine, review these deliberate defaults:

- **Autologin & Default Keyring**: First boot configures `greetd` autologin and seeds a passwordless `Default_keyring.keyring` so `gnome-keyring` never interrupts the first desktop session. For multi-user or daily bare-metal workstations, disable autologin (`lyraster autologin off`), remove `~/.local/share/keyrings/Default_keyring.keyring` and `default`, and re-login through `tuigreet` to switch to a password-encrypted login keyring.
- **Password Policy & QCOW2 Default Credentials**: `/etc/security/pwquality.conf.d/99-lyraster.conf` relaxes password complexity checks (`minlen = 1`, `enforcing = 0`) for convenient local/VM testing, and pre-built `.qcow2` images ship with default credentials (`vega` / `vega-arpeggio`). Always set a strong passphrase with `passwd` on any networked or bare-metal install.
- **Silent Clash Verge Rev Preinstall**: Clash Verge Rev is preinstalled without autostart or enabled background services; `verge-mihomo` carries `cap_net_admin,cap_net_bind_service+ep` on immutable `/usr` so TUN mode works without runtime `/usr` writes.
- **Browser Defaults**: Firefox disables telemetry and start-page noise (`about:blank`) and sets **Bing** as the default search engine so web search works out of the box even in network environments without a proxy; you can change it freely in Firefox settings (`Locked: false`).

---

## Local ARM64 Build

From the repository root (on Apple Silicon macOS with Podman machine), build the local ARM64 OCI image and UEFI ISO:

```bash
./scripts/build-local-arm64.sh image   # Build OCI image + bootc container lint
./scripts/build-local-arm64.sh iso     # Build & rebrand dist/LyrasterOS-LYR-01-Arpeggio-aarch64.iso
./scripts/build-local-arm64.sh all     # Build both OCI image and ISO
```
