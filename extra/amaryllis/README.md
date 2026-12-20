# LyrasterOS Container Edition (`LYR-EX Amaryllis`)

> [← Back to LyrasterOS](../../README.md) · [Desktop Edition (`LYR-01 Arpeggio`) →](../../docs/arpeggio.md)

The lightweight, dual-architecture (`linux/amd64` & `linux/arm64`) **Alpine Linux 3.22** container and machine edition of **[LyrasterOS](../../README.md)**.

`LYR-EX Amaryllis` brings the pure-terminal **Observatory** aesthetic, modern CLI/TUI tooling, and pragmatic glibc compatibility (`gcompat` + `libstdc++` + `libgcc`) to Docker, OrbStack, Distrobox, Podman, and Apple `container` — with an empty `ENTRYPOINT` so it behaves cleanly everywhere.

- **OCI Image**: `ghcr.io/lyraster/lyrasteros:amaryllis` · `ghcr.io/lyraster/lyrasteros:lyr-ex`
- **Base**: `alpine:3.22` (`linux/amd64` & `linux/arm64`)
- **Terminal Stack**: `zsh` (default), `fish`, `bash`, `fastfetch`, `yazi`, `neovim`, `btop`, `ripgrep`, `fd`, `fzf`, `jq`, `tmux`
- **Compat Layer**: `gcompat`, `libstdc++`, `libgcc`, `libatomic`, `musl-locales`, `ca-certificates`
- **Users**: default `root` (rose-red `#e57a8a` prompt) + preconfigured non-root `vega` (`uid=1000`, `wheel` passwordless `sudo`, Observatory violet/amber prompt)

<img src="../../docs/assets/amaryllis-terminal.png" alt="LyrasterOS LYR-EX Amaryllis running in Apple container machine" width="680">

<sub>**Fig. 01** · `LYR-EX Amaryllis` running inside Apple `container machine` — `fastfetch`, `lyraster doctor`, and the Observatory dual-line prompt.</sub>

---

## Quick Start

### 1. Docker / OrbStack Docker / Podman

```bash
# Interactive root shell (zsh)
docker run -it --rm ghcr.io/lyraster/lyrasteros:amaryllis

# Interactive non-root shell as vega (passwordless sudo via wheel)
docker run -it --rm -u vega ghcr.io/lyraster/lyrasteros:amaryllis

# Or with Podman:
podman run -it --rm ghcr.io/lyraster/lyrasteros:amaryllis
```

### 2. OrbStack Linux Machine (Cloud-init)

Provision a native OrbStack Alpine Linux machine with the `LYR-EX Amaryllis` shell environment directly from this repository:

```bash
orb create alpine amaryllis --user-data extra/amaryllis/orbstack/cloud-init.yaml
```

> **Note**: `orbstack/cloud-init.yaml` provisions a lightweight base profile (`gcompat`, `vega`, `zsh`/`fish`/`bash`, Observatory prompts, and `/etc/os-release`) without the OCI image's `lyraster` CLI or bundled `fastfetch`/`btop`/`yazi`/`nvim`/`tmux` theme configs. For the complete Amaryllis experience, run `ghcr.io/lyraster/lyrasteros:amaryllis` via OrbStack Docker or Distrobox.

### 3. Distrobox (including inside `LYR-01 Arpeggio`)

```bash
distrobox create --image ghcr.io/lyraster/lyrasteros:amaryllis --name amaryllis
distrobox enter amaryllis
```

### 4. Apple `container` & `container machine` (macOS Apple Silicon)

```bash
# Ephemeral interactive shell
container run -it --rm ghcr.io/lyraster/lyrasteros:amaryllis

# Persistent Linux machine (host-mirrored user defaults to /bin/zsh + Observatory dotfiles)
container machine create ghcr.io/lyraster/lyrasteros:amaryllis --name amaryllis
container machine run -n amaryllis
container machine run -n amaryllis -- lyraster info
```

> **Upgrading an existing `container machine`**: Machines created with an earlier image keep their existing `/etc/passwd` shell entry; run `sudo usermod -s /bin/zsh "$USER"` once inside the machine (or recreate it) to switch from `/bin/sh` to `/bin/zsh`.

---

## `lyraster` Container CLI

| Command | Description |
|---|---|
| `lyraster info` | Displays the Lyraster ASCII monogram, `OS: LyrasterOS`, `Version: LYR-EX Amaryllis`, detected runtime (`Apple Container` / `OrbStack` / `Distrobox` / `Podman` / `Docker` / `Linux`), architecture, kernel, user, and glibc compat summary |
| `lyraster doctor` | Verifies `gcompat` (`libgcompat.so.0` & dynamic loader), `libstdc++`, `ca-certificates`, `musl-locales`, `shadow`, `sudo`, shells (`zsh`/`fish`), and TUI tools (`fastfetch`/`nvim`/`yazi`/`btop`) |
| `lyraster mirror [status\|official\|tuna\|ustc\|aliyun]` | Displays or switches `/etc/apk/repositories` mirror while preserving the installed Alpine branch |
| `lyraster setup [list\|c\|python\|node\|go\|rust]` | Lists or installs optional development toolchains via `apk add` (`c`, `python`, `node`, `go`, `rust`) |

---

## Local Build

From the repository root, build `lyrasteros:amaryllis` locally (auto-detects Apple `container`, falling back to `podman` or `docker`):

```bash
./extra/amaryllis/scripts/build-local-amaryllis.sh
```

---

## License

- **Original source code, Containerfile, build scripts, and shell/TUI configurations** are licensed under the [GNU General Public License v3.0 or later (`GPL-3.0-or-later`)](../../LICENSE).
- **Third-party upstream packages** (Alpine Linux 3.22, `gcompat`, `zsh`, `fish`, `neovim`, `yazi`, `btop`, `fastfetch`, and others) remain under their respective upstream open-source licenses.
- **Lyraster brand identity, codenames (`Lyraster`, `LyrasterOS`, `LYR-EX Amaryllis`), and ASCII monogram (`logo.ascii`)** are **All Rights Reserved** and are not covered by GNU GPL v3.0. See [ASSETS-LICENSE.md](../../ASSETS-LICENSE.md) for full details.
