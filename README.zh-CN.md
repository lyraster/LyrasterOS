# LyrasterOS

`◆ α LYRAE — IMMUTABLE OPERATING SYSTEM FAMILY` · [English](README.md) · **简体中文**

为独立厂牌 **[Lyraster](https://lyraster.com)** 打造的不可变、双架构（`x86_64` / `aarch64`）Linux 操作系统家族。

`ghcr.io/lyraster/lyrasteros` · [GitHub Releases ↗](https://github.com/lyraster/LyrasterOS/releases) · [lyraster.com ↗](https://lyraster.com) · [GPL-3.0-or-later](LICENSE) 与 [品牌资产条款](ASSETS-LICENSE.md)

---

![LyrasterOS — 合成器原生 3D Arcade 窗口切换器](docs/assets/arpeggio-arcade.png)

<sub>**Fig. 01** · `LYR-01 Arpeggio` — Niri 26.04 合成器原生 3D 窗口切换器（`Arcade` Cover Flow，按 `V` 实时变形为 `Cascade`），直接渲染在 Observatory 实时壁纸与 Noctalia Shell 顶栏之上。</sub>

| ![LyrasterOS — Observatory 暗色主题](docs/assets/arpeggio-observatory.png) | ![LyrasterOS — Conservatory 亮色主题](docs/assets/arpeggio-conservatory.png) |
|---|---|
| <sub>**Fig. 02** · **Observatory**（暗色，默认）— 原生模糊 Kitty（`fastfetch`）与 GTK4「关于 LyrasterOS」双栏平铺。</sub> | <sub>**Fig. 03** · **Conservatory**（亮色）— `Super + Shift + T` 实时同步切换 Noctalia、Niri、Kitty 与 GTK4（`Lyraster 精选`）。</sub> |

---

## I · 版本家族

| 版本 | 编号与代号 | 基础系统 | OCI 镜像标签 | 详细文档 |
|---|---|---|---|---|
| **桌面版（Desktop Edition）** | `LYR-01 Arpeggio` | Fedora 44 `bootc` | `:latest`, `:arpeggio`, `:lyr-01`（标准版）· `:nvidia`, `:arpeggio-nvidia`（NVIDIA Open，`x86_64`） | **[docs/arpeggio.md](docs/arpeggio.md)** |
| **容器版（Container Edition）** | `LYR-EX Amaryllis` | Alpine Linux 3.22（约 56 MB） | `:amaryllis`, `:lyr-ex` | **[extra/amaryllis/README.md](extra/amaryllis/README.md)** |

### 桌面版 — `LYR-01 Arpeggio`

- **不可变与原子更新**：基于 Fedora 44 `bootc`（只读 `/usr`），支持原子 OTA 升级与回滚（`lyraster update`）、完整 RPM Fusion 硬件视频编解码、可选 `x86_64` NVIDIA Open 变体（`lyraster nvidia on`，兼容双显卡笔记本），并在 [GitHub Releases](https://github.com/lyraster/LyrasterOS/releases) 提供完成品牌定制的 UEFI ISO 与 QCOW2 镜像。
- **合成器与桌面体验**：横向滚动平铺合成器 **Niri**（内置原生 3D `Arcade` / `Cascade` 切换器与无回弹动效规范）搭配 **Noctalia Shell v5**、定制 Plymouth 启动画面、合成的 1.5 秒 D minor 9 启动琶音（`arpeggio.wav`）、**Observatory** / **Conservatory** 双主题实时联动，首次进入桌面零弹窗干扰。
- **精简底座 + 精选应用**：保持精简的原生 Wayland 底座，同时内置 GTK4 应用安装器 **Lyraster 精选**（`lyraster apps`），一键装卸 12 款双架构精选应用及 `x86_64` 版 `Steam`。→ **[完整文档（English）](docs/arpeggio.md)**

### 容器版 — `LYR-EX Amaryllis`

- **轻量且实用**：约 56 MB 的 Alpine Linux 3.22 双架构镜像，预装 `gcompat` + `libstdc++` 兼容层，保持空 `ENTRYPOINT` 以便在各类容器运行时中透明使用。
- **Observatory 终端工作流**：开箱配置 `zsh` / `fish` / `bash`、`fastfetch`、`yazi`、`neovim`、`btop`、`tmux` 与容器感知双行提示符，内置 `root` 与 `vega`（`wheel` 免密 `sudo`）。
- **多运行时就绪**：适配 Docker、OrbStack、Distrobox、Podman 与 Apple `container`。→ **[完整文档（English）](extra/amaryllis/README.md)**

<img src="docs/assets/amaryllis-terminal.png" alt="LyrasterOS — LYR-EX Amaryllis 容器终端实机" width="640">

<sub>**Fig. 04** · `LYR-EX Amaryllis` 运行于 Apple `container machine` — `fastfetch`、`lyraster doctor` 全项通过与 Observatory 双行提示符。</sub>

---

## II · 快速开始

**桌面版（`LYR-01 Arpeggio`）** — 从 [GitHub Releases](https://github.com/lyraster/LyrasterOS/releases) 下载 `.iso`（支持 Parallels Desktop / 物理机 UEFI 安装）或 `.qcow2.zst`（UTM / QEMU / KVM），安装后通过原子 OTA 保持更新：

```bash
lyraster update
```

如在配备 Turing（GTX 16xx）或 RTX 20 / 30 / 40 / 50 系列显卡的 `x86_64` 设备上使用，可一键原子切换至 NVIDIA Open 变体：

```bash
lyraster nvidia on
```

**容器版（`LYR-EX Amaryllis`）** — 使用 Docker、OrbStack、Podman 或 Distrobox 直接拉取运行：

```bash
docker run -it --rm ghcr.io/lyraster/lyrasteros:amaryllis
# 以非 root 用户 vega 启动（支持免密 sudo）：
docker run -it --rm -u vega ghcr.io/lyraster/lyrasteros:amaryllis
```

---

## III · 仓库结构

```text
.
├── Containerfile                 # Fedora 44 bootc 桌面版镜像（LYR-01 Arpeggio）
├── Containerfile.nvidia          # x86_64 NVIDIA Open 子镜像（:nvidia / :arpeggio-nvidia）
├── build_files/                  # 声明式桌面构建脚本、锁定源清单与资产生成器
├── patches/niri/                 # Niri 合成器原生 3D Arcade / Cascade 切换器补丁
├── bib/                          # bootc-image-builder 配置（iso.toml, vm.toml）
├── docs/                         # 桌面版完整文档（arpeggio.md）与 16:9 实机预览图
├── extra/amaryllis/              # 容器版镜像与配置（LYR-EX Amaryllis，Alpine 3.22）
├── scripts/                      # 本地 ARM64 构建脚本与 ISO 品牌定制脚本
├── system_files/                 # 桌面版根文件系统覆盖层（Niri, Noctalia, CLI, Plymouth, dotfiles）
├── system_files_nvidia/          # NVIDIA Open 覆盖层（内核参数、混合显卡 VA-API 生成器、prime-run）
├── tests/                        # 静态契约校验与 Shell / 运行时回归测试套件
├── LICENSE                       # GNU GPL v3.0 开源协议（源代码与系统配置）
└── ASSETS-LICENSE.md             # 品牌标志与视觉身份资产版权说明
```

---

## IV · 许可与衍生发行版说明

- **原创源代码、系统配置、程序生成壁纸与合成启动音效**：采用 [GNU General Public License v3.0 或更高版本（`GPL-3.0-or-later`）](LICENSE)。
- **第三方上游软件包与字体**：继续遵循其各自的开源许可协议。
- **品牌标志、图标与品牌身份资产**：**保留所有权利（All Rights Reserved）** — 详见 [ASSETS-LICENSE.md](ASSETS-LICENSE.md)。

若你依据 GNU GPL v3.0 Fork 本仓库制作衍生发行版，在再分发前请完整移除并替换全部 Lyraster 品牌标志、应用图标及系统/安装器/镜像仓库标识（`LyrasterOS`、`LYR-01 Arpeggio`、`LYR-EX Amaryllis`、`LYRASTEROS-LYR-01`、`lyraster.com`、`ghcr.io/lyraster/lyrasteros`）。
