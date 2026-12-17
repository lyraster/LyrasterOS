#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail

# Enable dnf5 plugins first so COPR subcommands work on minimal fedora-bootc
dnf -y install dnf5-plugins

# Enable RPM Fusion Free & Nonfree repositories for Fedora $(rpm -E %fedora)
FEDORA_VER="$(rpm -E %fedora)"
dnf5 -y install \
    "https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-${FEDORA_VER}.noarch.rpm" \
    "https://mirrors.rpmfusion.org/nonfree/fedora/rpmfusion-nonfree-release-${FEDORA_VER}.noarch.rpm"

# Enable verified Fedora 44 COPR repositories (x86_64 + aarch64)
COPR_CHROOT="fedora-${FEDORA_VER}-$(uname -m)"
dnf -y copr enable yalter/niri "${COPR_CHROOT}"
dnf -y copr enable lihaohong/yazi "${COPR_CHROOT}"
dnf -y copr enable tofik/nwg-shell "${COPR_CHROOT}"

# Install LyrasterOS desktop, shell, input method, applications, toolchain, and fonts
dnf -y install \
    noctalia \
    niri \
    xwayland-satellite \
    greetd \
    tuigreet \
    xdg-desktop-portal \
    xdg-desktop-portal-gtk \
    xdg-desktop-portal-gnome \
    wl-clipboard \
    cliphist \
    mate-polkit \
    librsvg2-tools \
    pam \
    nwg-displays \
    pavucontrol \
    blueman \
    nm-connection-editor \
    fcitx5 \
    fcitx5-chinese-addons \
    fcitx5-configtool \
    fcitx5-gtk3 \
    fcitx5-gtk4 \
    fcitx5-qt6 \
    firefox \
    nautilus \
    gvfs \
    file-roller \
    loupe \
    gnome-text-editor \
    gnome-calculator \
    gtk4 \
    gtk4-layer-shell \
    libadwaita \
    python3-gobject \
    kitty \
    zsh \
    fish \
    yazi \
    neovim \
    fastfetch \
    btop \
    git \
    ripgrep \
    fd-find \
    distrobox \
    flatpak \
    curl \
    jq \
    python3 \
    unzip \
    file \
    procps-ng \
    xdg-user-dirs \
    firewalld \
    zram-generator-defaults \
    mesa-dri-drivers \
    mesa-vulkan-drivers \
    vulkan-loader \
    linux-firmware \
    NetworkManager \
    NetworkManager-wifi \
    bluez \
    pipewire \
    wireplumber \
    pipewire-pulseaudio \
    pipewire-alsa \
    pipewire-utils \
    brightnessctl \
    power-profiles-daemon \
    switcheroo-control \
    upower \
    qemu-guest-agent \
    spice-vdagent \
    plymouth \
    plymouth-plugin-script \
    xorriso \
    cpio \
    glibc-langpack-en \
    glibc-langpack-zh \
    glibc-langpack-ja \
    glibc-langpack-ko \
    glibc-langpack-fr \
    glibc-langpack-de \
    glibc-langpack-es \
    glibc-langpack-ru \
    glibc-langpack-pt \
    glibc-langpack-ar \
    jetbrains-mono-fonts \
    google-noto-sans-cjk-sc-fonts \
    google-noto-serif-cjk-sc-fonts \
    google-noto-emoji-fonts \
    google-noto-sans-armenian-vf-fonts \
    google-noto-sans-bengali-vf-fonts \
    google-noto-sans-devanagari-vf-fonts \
    google-noto-sans-georgian-vf-fonts \
    google-noto-sans-gujarati-vf-fonts \
    google-noto-sans-gurmukhi-vf-fonts \
    google-noto-sans-hebrew-vf-fonts \
    google-noto-sans-kannada-vf-fonts \
    google-noto-sans-khmer-vf-fonts \
    google-noto-sans-malayalam-vf-fonts \
    google-noto-sans-myanmar-vf-fonts \
    google-noto-sans-oriya-vf-fonts \
    google-noto-sans-sinhala-vf-fonts \
    google-noto-sans-tamil-vf-fonts \
    google-noto-sans-telugu-vf-fonts \
    google-noto-sans-thai-vf-fonts \
    fontawesome-6-free-fonts \
    adwaita-icon-theme \
    papirus-icon-theme

# Multi-arch hardware video codecs & media pipeline (RPM Fusion Free + Fedora)
# Note on Fedora 44:
# - RPM Fusion `ffmpeg` pulls `ffmpeg-libs`, which replaces `ffmpeg-free`/`libavcodec-free`
#   and provides full `libavcodec-freeworld` (H.264/HEVC/AV1/AAC/AC-3/DTS).
# - Mesa 26 dropped VDPAU (`mesa-vdpau-drivers*`) and merged `mesa-va-drivers` into
#   `mesa-dri-drivers`; `mesa-va-drivers-freeworld` installs alongside `mesa-dri-drivers`
#   and obsoletes `mesa-vdpau-drivers-freeworld`.
dnf5 -y install --allowerasing \
    ffmpeg \
    mesa-va-drivers-freeworld \
    gstreamer1-plugins-good \
    gstreamer1-plugins-bad-free \
    gstreamer1-plugins-bad-freeworld \
    gstreamer1-plugins-ugly \
    gstreamer1-plugin-libav \
    libva-utils

# x86_64-only Intel VA-API driver and Steam controller udev rules
if [ "$(uname -m)" = "x86_64" ]; then
    dnf5 -y install \
        intel-media-driver \
        steam-devices
fi

# Keep DNF metadata warm for 05-clash-verge.sh (which runs dnf5 clean all)
