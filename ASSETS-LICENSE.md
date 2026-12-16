# Assets & Brand License

This repository separates **original source code & system configurations**, **third-party upstream components & fonts**, and **non-code brand, visual & audio assets**.

## 1. Original Source Code & System Configurations — GNU GPL v3.0

All original source code, build scripts, and system/desktop configurations in this repository are licensed under the [GNU General Public License v3.0 or later (`GPL-3.0-or-later`)](LICENSE):

- `Containerfile`, `build_files/*.sh`, `build_files/generate-wallpapers.py`, `bib/*.toml`, `scripts/*.sh`, `tests/*`, and `.github/workflows/*`
- System, desktop, and CLI scripts and configuration files under `system_files/` (`lyraster`, `lyraster-curated`, `lyraster-about`, `lyraster-niri-session`, `lyraster-firstboot-autologin`, `lyraster-session-init`, Niri/Noctalia/Kitty/shell/Plymouth script configs, Noctalia Luau plugin code, `curated-apps.json`, and `.desktop` entries)
- Container & machine edition build files, scripts, tests, Cloud-init templates, and terminal/shell configurations under `extra/amaryllis/` (`LYR-EX Amaryllis`)

## 2. Third-Party Upstream Components & Fonts

Third-party upstream packages, software, and typefaces included or installed during image builds — including Fedora 44 `bootc`, Alpine Linux 3.22 (`extra/amaryllis/`), Niri, Noctalia Shell, Clash Verge Rev, Noto / Cormorant Garamond / DM Sans / JetBrains Mono fonts, and other upstream packages — remain under their respective upstream open-source licenses.

## 3. Non-Code Brand, Visual & Audio Assets — All Rights Reserved

The following files and brand elements are **not** covered by the GNU GPL v3.0 code license and remain **All Rights Reserved** by Lyraster / Nanagokyuu:

- Brand logos, marks, wordmarks, and ASCII monogram (including `logo.ascii` shared by `LYR-EX Amaryllis`): `system_files/usr/share/lyraster/branding/brand-full.svg`, `system_files/usr/share/lyraster/branding/monogram.svg`, `system_files/usr/share/lyraster/branding/monogram-bar.svg`, `system_files/usr/share/lyraster/branding/wordmark.svg`, `system_files/usr/share/lyraster/branding/logo.ascii`, `system_files/usr/share/lyraster/branding/app-icon.png`
- Application icons derived from Lyraster marks: `system_files/usr/share/icons/hicolor/*/apps/com.lyraster.Curated.png`
- Official LyrasterOS artwork & rendered wallpapers: `system_files/usr/share/lyraster/wallpapers/observatory.png`, `system_files/usr/share/lyraster/wallpapers/conservatory.png`, and branded Plymouth / Anaconda installer visual assets
- Original audio identity: `arpeggio.wav` startup chime
- Brand names, codenames, and official project identity (`Lyraster`, `LyrasterOS`, `LYR-01 Arpeggio`, `LYR-EX Amaryllis`, `lyraster.com`)

You may not redistribute, reuse, modify, or imply official affiliation with Lyraster without explicit prior written permission.

## 4. Requirements for Forks & Derivative Distributions

If you fork this repository or reuse the GNU GPL v3.0 source code to build a derivative distribution, you must:

1. Comply with the terms of the [GNU GPL v3.0](LICENSE) for all covered source code and scripts, and honor all applicable third-party upstream licenses.
2. Remove and replace all All-Rights-Reserved brand marks, application icons, rendered wallpapers, audio chime, and branded visual assets listed in Section 3.
3. Replace OS, installer, bootloader, and distribution identifiers before redistributing:
   - OS identity and version branding (`LyrasterOS`, `LYR-01 Arpeggio`, `LYR-EX Amaryllis`, `LYRASTEROS-LYR-01`)
   - Project domains, URLs, and container registry references (`lyraster.com`, `ghcr.io/lyraster/lyrasteros`)
   - Plymouth boot splash, Anaconda installer artwork/product stamps, and desktop branding

## Contact

For permission inquiries regarding brand, visual, or audio assets, please contact: `contact@lyraster.com` (or `nanagokyuu@lyraster.com`).

---

## 简体中文说明

本仓库对**原创源代码与系统配置**、**第三方上游组件与字体**以及**非代码品牌、视觉与音频资产**实行分层授权：

- **原创源代码与系统配置**：采用 [GNU GPL v3.0（`GPL-3.0-or-later`）](LICENSE) 开源许可，涵盖 `Containerfile`、`build_files/`、`bib/`、`scripts/`、`tests/`、`.github/workflows/`、`system_files/` 下的 CLI/桌面/会话脚本与桌面配置，以及 `extra/amaryllis/`（`LYR-EX Amaryllis` 容器版）下的构建脚本与终端配置等。
- **第三方上游组件与字体**：Fedora 44 `bootc`、Alpine Linux 3.22、Niri、Noctalia Shell、Clash Verge Rev、Noto / Cormorant Garamond / DM Sans / JetBrains Mono 字体及其他上游软件包均继续遵循其各自原有的开源许可协议。
- **非代码品牌、视觉与音频资产**（Lyraster 标志、徽标、字标与 ASCII 单字标 `logo.ascii`、`com.lyraster.Curated.png` 应用图标、`observatory.png` / `conservatory.png` 官方壁纸及 Plymouth / Anaconda 品牌视觉资产、`arpeggio.wav` 启动音效，以及 `Lyraster` / `LyrasterOS` / `LYR-01 Arpeggio` / `LYR-EX Amaryllis` / `lyraster.com` 品牌标识）：由 Lyraster / Nanagokyuu **保留所有权利（All Rights Reserved）**，不包含在 GPL v3.0 授权范围内，未经事先书面许可不得复用、修改、再分发或暗示与 Lyraster 存在官方关联。
- **Fork 与衍生发行版要求**：基于本仓库代码制作衍生系统时，须遵守 GNU GPL v3.0 及上游许可条款，并在再分发前完整移除并替换第 3 节所列的全部品牌标志、图标、壁纸、启动音效及系统/安装器/引导标识（`LyrasterOS`、`LYR-01 Arpeggio`、`LYR-EX Amaryllis`、`LYRASTEROS-LYR-01`、`lyraster.com`、`ghcr.io/lyraster/lyrasteros`）。
- 资产与品牌授权咨询请联系：`contact@lyraster.com`（或 `nanagokyuu@lyraster.com`）。
