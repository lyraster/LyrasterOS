#!/usr/bin/env bash
set -euo pipefail

# Enable dnf5 plugins first so COPR subcommands work on minimal fedora-bootc
dnf -y install dnf5-plugins

# Enable verified Fedora 44 COPR repositories (x86_64 + aarch64)
COPR_CHROOT="fedora-$(rpm -E %fedora)-$(uname -m)"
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

# Keep DNF metadata warm for 05-clash-verge.sh (which runs dnf5 clean all)
